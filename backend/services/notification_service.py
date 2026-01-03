"""
Notification service for alerts
"""
import requests
from datetime import datetime
from models import db, Website, SSLAlert
from utils.logger import logger
from config import Config
from .ssl_service import get_ssl_status


def send_whatsapp(phone_number, site_name, status, error, api_url=None, user_id=None):
    """
    Send WhatsApp notification via configured API
    
    Args:
        phone_number: Phone number to send to
        site_name: Name of the website
        status: Status (up, down, high_latency)
        error: Error message
        api_url: WhatsApp API URL (optional, uses config if not provided)
        user_id: WhatsApp user ID (optional, uses config if not provided)
    """
    if not phone_number:
        logger.info("No phone number provided for WhatsApp notification.")
        return False
    
    api_url = api_url or Config.WHATSAPP_API_URL
    user_id = user_id or Config.WHATSAPP_USER_ID
    
    if not api_url or not user_id:
        logger.warning("WhatsApp API not configured")
        return False
    
    msg = f"⚠️ Site Alert!\nSite: {site_name}\nStatus: {status}\nError: {error}"
    payload = [{
        "user_id": user_id,
        "phone_number": phone_number,
        "message": msg,
        "image_url": "",
        "message_priority": 1
    }]
    
    try:
        logger.info(f"[WhatsApp] Sending message for site {site_name}.")
        response = requests.post(api_url, json=payload, timeout=10)
        response.raise_for_status()
        logger.info(f"[WhatsApp] Message sent for site {site_name}.")
        return True
    except Exception as e:
        logger.error(f"[WhatsApp] Failed to send message: {e}")
        return False


def trigger_status_notifications(website, previous_status, current_status):
    """
    Trigger notifications based on status changes
    
    Args:
        website: Website model instance
        previous_status: Previous status
        current_status: Current status
    """
    if not website.notifications or not website.notifications.enabled:
        return
    
    # Only notify on status changes
    if previous_status == current_status:
        return
    
    phone_number = website.notifications.phone_number
    
    # Get last error from check history
    last_check = website.check_history[0] if website.check_history else None
    error = last_check.error_message if last_check else "Unknown Error"
    
    # Notify on down status
    if current_status == "down" and previous_status != "down":
        logger.info(f"[Notification] Site {website.name} is DOWN.")
        send_whatsapp(
            phone_number,
            website.name or website.url,
            current_status,
            error
        )
    
    # Notify on recovery
    elif current_status in ("up", "high_latency") and previous_status == "down":
        msg = (
            f"✅ Site Recovery Alert!\n\n"
            f"Site: {website.name or website.url}\n"
            f"Status: ONLINE\n"
            f"Previous Issue: {previous_status.upper()}\n"
            f"Last Checked: {website.last_checked.strftime('%Y-%m-%d %H:%M:%S') if website.last_checked else 'N/A'}\n\n"
            f"The site is back to normal and reachable."
        )
        
        try:
            payload = {
                "user_id": Config.WHATSAPP_USER_ID,
                "phone": phone_number,
                "message": msg
            }
            response = requests.post(Config.WHATSAPP_API_URL, json=payload, timeout=10)
            response.raise_for_status()
            logger.info(f"[WhatsApp] Recovery message sent for site {website.name}")
        except Exception as e:
            logger.error(f"[WhatsApp] Failed recovery message for site {website.name}: {e}")


def check_ssl_alerts(website):
    """
    Check and create SSL alerts if certificate is expiring soon
    
    Args:
        website: Website model instance
    """
    if not website.ssl_expiry_date:
        return
    
    days_until_expiry = (website.ssl_expiry_date - datetime.utcnow()).days
    
    # Alert thresholds: 30, 14, 7 days
    alert_thresholds = [30, 14, 7]
    
    for threshold in alert_thresholds:
        if days_until_expiry <= threshold:
            # Check if alert already exists for this threshold
            existing_alert = SSLAlert.query.filter_by(
                website_id=website.id,
                days_until_expiry=threshold
            ).filter(SSLAlert.resolved_at.is_(None)).first()
            
            if not existing_alert:
                # Create new alert
                alert = SSLAlert(
                    website_id=website.id,
                    days_until_expiry=days_until_expiry
                )
                db.session.add(alert)
                db.session.commit()
                
                # Send notification if enabled
                if website.notifications and website.notifications.enabled:
                    phone_number = website.notifications.phone_number
                    if phone_number:
                        msg = (
                            f"🔒 SSL Certificate Alert!\n\n"
                            f"Site: {website.name or website.url}\n"
                            f"SSL Certificate expires in {days_until_expiry} days\n"
                            f"Expiry Date: {website.ssl_expiry_date.strftime('%Y-%m-%d')}\n\n"
                            f"Please renew the certificate soon!"
                        )
                        send_whatsapp(
                            phone_number,
                            website.name or website.url,
                            "ssl_expiring",
                            f"SSL expires in {days_until_expiry} days"
                        )
                
                logger.warning(f"SSL alert created for {website.name}: {days_until_expiry} days until expiry")
                break  # Only create one alert at a time

