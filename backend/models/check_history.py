"""
Check history model for storing monitoring results
"""
from datetime import datetime
from .db import db


class CheckHistory(db.Model):
    """Check history model for storing monitoring results"""
    __tablename__ = 'check_history'
    
    id = db.Column(db.Integer, primary_key=True)
    website_id = db.Column(db.Integer, db.ForeignKey('websites.id'), nullable=False, index=True)
    status = db.Column(db.String(20), nullable=False)  # up, down, high_latency
    response_time_ms = db.Column(db.Integer, nullable=False)
    http_code = db.Column(db.Integer, nullable=True)
    error_message = db.Column(db.Text, nullable=True)
    ssl_expiry_days = db.Column(db.Integer, nullable=True)  # Days until SSL expires
    checked_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'website_id': self.website_id,
            'time': self.checked_at.strftime('%Y-%m-%d %H:%M:%S') if self.checked_at else None,
            'status': self.status,
            'ms': self.response_time_ms,
            'code': self.http_code,
            'error': self.error_message or 'OK',
            'ssl_expiry_days': self.ssl_expiry_days
        }
    
    def __repr__(self):
        return f'<CheckHistory {self.website_id} - {self.status} - {self.checked_at}>'

