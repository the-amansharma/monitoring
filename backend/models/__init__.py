"""
Database models for the web monitoring system
"""
from .db import db
from .user import User
from .website import Website, WebsiteNotification
from .check_history import CheckHistory
from .ssl_alert import SSLAlert
from .system_settings import SystemSettings

__all__ = ['db', 'User', 'Website', 'WebsiteNotification', 'CheckHistory', 'SSLAlert', 'SystemSettings']

