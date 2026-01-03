"""
Core monitoring service
"""
import time
import requests
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
from http.client import responses
from models import db, Website, CheckHistory
from utils.logger import logger
from utils.helpers import now_utc, calculate_uptime
from services.ssl_service import check_ssl_certificate
from config import Config


HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; WebMonitor/1.0)"}


def check_website(url, retries=Config.MAX_RETRIES, timeout=15):
    """
    Check website status with retries
    
    Returns:
        dict with keys: status, response_time, code, error
    """
    last_error, last_response_time, last_code = None, 0, 0
    
    for attempt in range(retries):
        start = time.time()
        try:
            res = requests.get(url, timeout=timeout, headers=HEADERS, allow_redirects=True)
            elapsed = int((time.time() - start) * 1000)
            last_response_time = elapsed
            last_code = res.status_code
            
            if res.status_code >= 400:
                return {
                    "status": "down",
                    "response_time": elapsed,
                    "code": res.status_code,
                    "error": f"HTTP {res.status_code} ({responses.get(res.status_code, 'Unknown')})"
                }
            
            if elapsed > Config.DEGRADED_MS:
                return {
                    "status": "high_latency",
                    "response_time": elapsed,
                    "code": res.status_code,
                    "error": f"High latency (> {Config.DEGRADED_MS} ms)"
                }
            
            return {
                "status": "up",
                "response_time": elapsed,
                "code": res.status_code,
                "error": "OK"
            }
        
        except requests.exceptions.Timeout:
            last_error = "Connection timeout"
        except requests.exceptions.ConnectionError as e:
            last_error = f"Connection error: {str(e)}"
        except requests.exceptions.RequestException as e:
            last_error = f"Request failed: {str(e)}"
        except Exception as e:
            last_error = f"Unexpected error: {str(e)}"
        
        if attempt < retries - 1:
            time.sleep(0.5)
    
    return {
        "status": "down",
        "response_time": last_response_time,
        "code": last_code,
        "error": last_error or "Unreachable"
    }


def perform_site_check(website, check_ssl=True):
    """
    Perform a complete check on a website including SSL
    
    Args:
        website: Website model instance
        check_ssl: Whether to check SSL certificate
    
    Returns:
        CheckHistory instance
    """
    # Check website status
    result = check_website(website.url)
    
    # Check SSL if enabled and URL is HTTPS
    ssl_expiry_days = None
    if check_ssl and website.url.startswith('https://'):
        try:
            ssl_result = check_ssl_certificate(website.url)
            if ssl_result.get('days_until_expiry') is not None:
                ssl_expiry_days = ssl_result['days_until_expiry']
            
            # Update website SSL expiry date if auto-detected
            if ssl_result.get('expiry_date') and not website.ssl_expiry_date:
                website.ssl_expiry_date = ssl_result['expiry_date']
        except Exception as e:
            logger.warning(f"SSL check failed for {website.url}: {e}")
    
    # Create check history record
    check_history = CheckHistory(
        website_id=website.id,
        status=result["status"],
        response_time_ms=result["response_time"],
        http_code=result.get("code"),
        error_message=result.get("error"),
        ssl_expiry_days=ssl_expiry_days,
        checked_at=now_utc()
    )
    
    db.session.add(check_history)
    
    # Update website status
    website.status = result["status"]
    website.last_checked = now_utc()
    
    # Calculate uptime from recent history
    recent_history = CheckHistory.query.filter_by(website_id=website.id)\
        .order_by(CheckHistory.checked_at.desc())\
        .limit(Config.MAX_HISTORY)\
        .all()
    
    website.uptime = calculate_uptime(recent_history)
    
    db.session.commit()
    
    logger.info(f"Checked {website.name} ({website.url}): {result['status']} - {result['response_time']}ms")
    
    return check_history


def check_multiple_sites(websites, max_workers=10):
    """
    Check multiple websites concurrently
    
    Args:
        websites: List of Website model instances
        max_workers: Maximum number of concurrent checks
    
    Returns:
        List of CheckHistory instances
    """
    results = []
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(perform_site_check, site): site for site in websites}
        
        for future in futures:
            try:
                check_history = future.result()
                results.append(check_history)
            except Exception as e:
                site = futures[future]
                logger.error(f"Error checking {site.url}: {e}", exc_info=True)
    
    return results

