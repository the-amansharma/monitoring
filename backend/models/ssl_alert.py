"""
SSL Alert model for tracking SSL certificate expiry alerts
"""
from datetime import datetime
from .db import db


class SSLAlert(db.Model):
    """SSL Alert model for tracking SSL certificate expiry alerts"""
    __tablename__ = 'ssl_alerts'
    
    id = db.Column(db.Integer, primary_key=True)
    website_id = db.Column(db.Integer, db.ForeignKey('websites.id'), nullable=False, index=True)
    days_until_expiry = db.Column(db.Integer, nullable=False)
    notified_at = db.Column(db.DateTime, nullable=True)
    resolved_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'website_id': self.website_id,
            'days_until_expiry': self.days_until_expiry,
            'notified_at': self.notified_at.isoformat() if self.notified_at else None,
            'resolved_at': self.resolved_at.isoformat() if self.resolved_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
    
    def __repr__(self):
        return f'<SSLAlert {self.website_id} - {self.days_until_expiry} days>'

