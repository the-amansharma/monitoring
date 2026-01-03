"""
SSL Certificate checking service
"""
import ssl
import socket
from datetime import datetime
from urllib.parse import urlparse
from utils.logger import logger


def check_ssl_certificate(url):
    """
    Check SSL certificate expiry for a given URL
    
    Args:
        url: Website URL (e.g., https://example.com)
    
    Returns:
        dict with keys:
            - expiry_date: datetime or None
            - days_until_expiry: int or None
            - is_valid: bool
            - error: str or None
            - issuer: str or None
    """
    result = {
        'expiry_date': None,
        'days_until_expiry': None,
        'is_valid': False,
        'error': None,
        'issuer': None
    }
    
    try:
        # Parse URL
        parsed = urlparse(url)
        hostname = parsed.hostname or parsed.netloc
        
        if not hostname:
            result['error'] = "Invalid URL: no hostname"
            return result
        
        # Remove port if present in hostname
        if ':' in hostname:
            hostname = hostname.split(':')[0]
        
        # Get port from URL or use default
        port = parsed.port or (443 if parsed.scheme == 'https' else 80)
        
        # Only check SSL for HTTPS
        if parsed.scheme != 'https':
            result['error'] = "URL is not HTTPS"
            result['is_valid'] = True  # Not an error, just not HTTPS
            return result
        
        # Create SSL context
        context = ssl.create_default_context()
        
        # Connect and get certificate
        with socket.create_connection((hostname, port), timeout=10) as sock:
            with context.wrap_socket(sock, server_hostname=hostname) as ssock:
                cert = ssock.getpeercert()
                
                # Get expiry date
                expiry_str = cert.get('notAfter')
                if expiry_str:
                    # Parse date string (format: 'Dec 31 23:59:59 2024 GMT')
                    expiry_date = datetime.strptime(expiry_str, '%b %d %H:%M:%S %Y %Z')
                    result['expiry_date'] = expiry_date
                    
                    # Calculate days until expiry
                    days_until = (expiry_date - datetime.utcnow()).days
                    result['days_until_expiry'] = days_until
                    result['is_valid'] = days_until > 0
                
                # Get issuer
                issuer = cert.get('issuer')
                if issuer:
                    # issuer is a tuple of tuples, extract common name
                    issuer_dict = dict(x[0] for x in issuer)
                    result['issuer'] = issuer_dict.get('commonName', 'Unknown')
        
        logger.info(f"SSL check successful for {hostname}: {result['days_until_expiry']} days until expiry")
        
    except ssl.SSLError as e:
        result['error'] = f"SSL Error: {str(e)}"
        logger.warning(f"SSL error for {url}: {e}")
    except socket.timeout:
        result['error'] = "Connection timeout"
        logger.warning(f"SSL check timeout for {url}")
    except socket.gaierror as e:
        result['error'] = f"DNS resolution failed: {str(e)}"
        logger.warning(f"DNS error for {url}: {e}")
    except Exception as e:
        result['error'] = f"Unexpected error: {str(e)}"
        logger.error(f"SSL check error for {url}: {e}", exc_info=True)
    
    return result


def get_ssl_status(days_until_expiry):
    """
    Get SSL status based on days until expiry
    
    Returns: 'valid', 'expiring_soon', 'critical', 'expired', 'unknown'
    """
    if days_until_expiry is None:
        return 'unknown'
    
    if days_until_expiry < 0:
        return 'expired'
    elif days_until_expiry <= 7:
        return 'critical'
    elif days_until_expiry <= 14:
        return 'expiring_soon'
    elif days_until_expiry <= 30:
        return 'expiring_soon'
    else:
        return 'valid'

