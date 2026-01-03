"""
Script to create a default user
Run this: python create_user.py
"""
import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app
from models.db import db
from models.user import User

def create_default_user():
    """Create a default admin user"""
    app = create_app()
    
    with app.app_context():
        # Check if user already exists
        existing_user = User.query.filter_by(username='admin').first()
        if existing_user:
            print("❌ User 'admin' already exists!")
            return
        
        # Create new user
        user = User(username='admin', email='admin@example.com')
        user.set_password('admin123')
        user.is_active = True
        
        db.session.add(user)
        db.session.commit()
        
        print("✅ Default user created successfully!")
        print("   Username: admin")
        print("   Password: admin123")
        print("\n⚠️  Please change the password after first login!")

if __name__ == '__main__':
    create_default_user()

