"""
Configuration management for the application
"""
import os
import sys
from datetime import timedelta
from dotenv import load_dotenv

# Load .env file from the same directory as this file
env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env')
load_dotenv(dotenv_path=env_path)


def validate_production_config():
    """Validate required environment variables for production"""
    required_vars = [
        'DB_HOST',
        'DB_USER',
        'DB_PASSWORD',
        'DB_NAME',
        'JWT_SECRET_KEY',
        'SECRET_KEY'
    ]
    
    missing_vars = []
    for var in required_vars:
        value = os.getenv(var)
        if not value or value in ['', 'change-this-secret-key-in-production']:
            missing_vars.append(var)
    
    if missing_vars:
        print(f"ERROR: Missing or invalid required environment variables: {', '.join(missing_vars)}")
        print("Please set these variables in your .env file or environment.")
        sys.exit(1)
    
    # Validate JWT secret key strength in production
    jwt_secret = os.getenv('JWT_SECRET_KEY', '')
    if len(jwt_secret) < 32:
        print("WARNING: JWT_SECRET_KEY should be at least 32 characters long for production.")
    
    secret_key = os.getenv('SECRET_KEY', '')
    if len(secret_key) < 32:
        print("WARNING: SECRET_KEY should be at least 32 characters long for production.")


class Config:
    """Base configuration"""
    # Database
    DB_HOST = os.getenv('DB_HOST', 'localhost')
    DB_PORT = int(os.getenv('DB_PORT', 3306))
    DB_USER = os.getenv('DB_USER', 'root')
    DB_PASSWORD = os.getenv('DB_PASSWORD', '')
    DB_NAME = os.getenv('DB_NAME', 'web_monitor')
    
    SQLALCHEMY_DATABASE_URI = (
        f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_pre_ping': True,
        'pool_recycle': 300,
        'pool_size': 10,
        'max_overflow': 20
    }
    
    # JWT
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', 'change-this-secret-key-in-production')
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(seconds=int(os.getenv('JWT_ACCESS_TOKEN_EXPIRES', 86400)))
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(seconds=int(os.getenv('JWT_REFRESH_TOKEN_EXPIRES', 604800)))
    
    # Application
    SECRET_KEY = os.getenv('SECRET_KEY', JWT_SECRET_KEY)
    PORT = int(os.getenv('PORT', 5000))
    DEBUG = os.getenv('FLASK_DEBUG', 'False').lower() == 'true'
    
    # WhatsApp API
    WHATSAPP_API_URL = os.getenv('WHATSAPP_API_URL', '')
    WHATSAPP_USER_ID = os.getenv('WHATSAPP_USER_ID', '')
    
    # Monitoring Configuration
    DEFAULT_MONITOR_INTERVAL = int(os.getenv('DEFAULT_MONITOR_INTERVAL', 30))
    MAX_RETRIES = int(os.getenv('MAX_RETRIES', 2))
    DEGRADED_MS = int(os.getenv('DEGRADED_MS', 3000))
    MAX_HISTORY = int(os.getenv('MAX_HISTORY', 50))
    
    # Data Retention Configuration
    DEFAULT_RETENTION_DAYS = int(os.getenv('DEFAULT_RETENTION_DAYS', 90))
    CLEANUP_INTERVAL_HOURS = int(os.getenv('CLEANUP_INTERVAL_HOURS', 24))
    
    # Backup Configuration
    BACKUP_DIRECTORY = os.getenv('BACKUP_DIRECTORY', './backups')
    MAX_BACKUPS = int(os.getenv('MAX_BACKUPS', 10))
    BACKUP_INTERVAL_HOURS = int(os.getenv('BACKUP_INTERVAL_HOURS', 24))
    
    # CORS
    CORS_ORIGINS = os.getenv('CORS_ORIGINS', '*').split(',')
    
    # Rate Limiting
    RATELIMIT_STORAGE_URL = os.getenv('RATELIMIT_STORAGE_URL', 'memory://')


class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True


class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False


config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}

