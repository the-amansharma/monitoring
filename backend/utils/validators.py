"""
Input validation utilities
"""
from urllib.parse import urlparse
import re


def validate_url(url):
    """
    Validate URL format
    Returns: (is_valid, error_message)
    """
    if not url or not isinstance(url, str):
        return False, "URL is required and must be a string"
    
    url = url.strip()
    
    # Add scheme if missing
    if not url.startswith(('http://', 'https://')):
        url = 'https://' + url
    
    try:
        parsed = urlparse(url)
        if not parsed.scheme or not parsed.netloc:
            return False, "Invalid URL format"
        
        if parsed.scheme not in ('http', 'https'):
            return False, "URL must use http or https protocol"
        
        return True, url  # Return normalized URL
    except Exception as e:
        return False, f"Invalid URL: {str(e)}"


def validate_phone_number(phone):
    """Validate phone number format"""
    if not phone:
        return True, None  # Optional field
    
    # Remove all non-digit characters
    digits_only = re.sub(r'\D', '', phone)
    
    if len(digits_only) < 7 or len(digits_only) > 15:
        return False, "Phone number must be 7-15 digits"
    
    return True, digits_only


def validate_email(email):
    """Validate email format"""
    if not email:
        return True, None  # Optional field
    
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    if not re.match(pattern, email):
        return False, "Invalid email format"
    
    return True, email


def sanitize_string(value, max_length=None):
    """Sanitize string input"""
    if not isinstance(value, str):
        return None
    
    value = value.strip()
    
    if max_length and len(value) > max_length:
        value = value[:max_length]
    
    return value

