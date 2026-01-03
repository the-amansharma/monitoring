"""
Helper utility functions
"""
from datetime import datetime, timezone, timedelta

# Try to use zoneinfo, fallback to UTC offset if not available
try:
    from zoneinfo import ZoneInfo
    IST = ZoneInfo("Asia/Kolkata")
except (ImportError, Exception):
    # Fallback: IST is UTC+5:30
    IST = timezone(timedelta(hours=5, minutes=30))


def now_india():
    """Return current time in IST as formatted string"""
    return datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S")


def now_utc():
    """Return current UTC datetime"""
    return datetime.utcnow()


def format_datetime(dt, format_str='%Y-%m-%d %H:%M:%S'):
    """Format datetime to string"""
    if not dt:
        return None
    if isinstance(dt, str):
        return dt
    return dt.strftime(format_str)


def parse_datetime(date_string, format_str='%Y-%m-%d'):
    """Parse datetime string"""
    if not date_string:
        return None
    try:
        return datetime.strptime(date_string, format_str)
    except ValueError:
        return None


def calculate_uptime(history):
    """Calculate uptime percentage from check history"""
    if not history or len(history) == 0:
        return 100.0
    
    total_checks = len(history)
    up_checks = sum(1 for h in history if h.status == 'up')
    
    if total_checks == 0:
        return 100.0
    
    return round((up_checks / total_checks) * 100, 2)


def days_until_expiry(expiry_date):
    """Calculate days until expiry"""
    if not expiry_date:
        return None
    
    if isinstance(expiry_date, str):
        expiry_date = parse_datetime(expiry_date)
    
    if not expiry_date:
        return None
    
    delta = expiry_date - now_utc()
    return delta.days

