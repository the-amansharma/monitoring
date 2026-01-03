"""
Website model for monitoring
"""
from datetime import datetime
from .db import db


class Website(db.Model):
    """Website model for monitoring"""
    __tablename__ = 'websites'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    url = db.Column(db.String(500), nullable=False, index=True)
    ssl_expiry_date = db.Column(db.DateTime, nullable=True)
    auto_monitor = db.Column(db.Boolean, default=True, nullable=False)
    status = db.Column(db.String(20), default='unknown', nullable=False)  # up, down, high_latency, unknown
    uptime = db.Column(db.Float, default=100.0, nullable=False)
    last_checked = db.Column(db.DateTime, nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    check_history = db.relationship('CheckHistory', backref='website', lazy=True, cascade='all, delete-orphan', order_by='desc(CheckHistory.checked_at)')
    ssl_alerts = db.relationship('SSLAlert', backref='website', lazy=True, cascade='all, delete-orphan')
    notifications = db.relationship('WebsiteNotification', backref='website', lazy=True, uselist=False, cascade='all, delete-orphan')
    
    def to_dict(self, include_history=False, history_limit=50):
        """Convert to dictionary
        
        Note: include_history parameter is kept for backward compatibility but 
        history is no longer included. Check history is only used for uptime calculation.
        """
        data = {
            'id': self.id,
            'name': self.name,
            'url': self.url,
            'ssl_expiry_date': self.ssl_expiry_date.isoformat() if self.ssl_expiry_date else None,
            'auto_monitor': self.auto_monitor,
            'status': self.status,
            'uptime': self.uptime,
            'last_checked': self.last_checked.isoformat() if self.last_checked else None,
            'user_id': self.user_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
        
        # History is no longer included - check_history is only used for uptime calculation
        
        # Add SSL info
        if self.ssl_expiry_date:
            days_until_expiry = (self.ssl_expiry_date - datetime.utcnow()).days
            data['ssl_days_until_expiry'] = days_until_expiry
            data['ssl_status'] = self.get_ssl_status()
        else:
            data['ssl_days_until_expiry'] = None
            data['ssl_status'] = 'unknown'
        
        # Add notification settings if exists
        if self.notifications:
            data['notificationsEnabled'] = self.notifications.enabled
            data['notificationPhone'] = self.notifications.phone_number
            data['notificationEmail'] = self.notifications.email
        else:
            data['notificationsEnabled'] = False
            data['notificationPhone'] = None
            data['notificationEmail'] = None
        
        return data
    
    def get_ssl_status(self):
        """Get SSL status based on expiry date"""
        if not self.ssl_expiry_date:
            return 'unknown'
        
        days_until_expiry = (self.ssl_expiry_date - datetime.utcnow()).days
        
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
    
    def __repr__(self):
        return f'<Website {self.name} - {self.url}>'


class WebsiteNotification(db.Model):
    """Notification settings for websites"""
    __tablename__ = 'website_notifications'
    
    id = db.Column(db.Integer, primary_key=True)
    website_id = db.Column(db.Integer, db.ForeignKey('websites.id'), unique=True, nullable=False)
    enabled = db.Column(db.Boolean, default=False, nullable=False)
    phone_number = db.Column(db.String(20), nullable=True)
    email = db.Column(db.String(120), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    def __repr__(self):
        return f'<WebsiteNotification {self.website_id}>'

