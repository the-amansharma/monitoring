"""
Main Flask application
"""
import os
import sys
import signal
import atexit
from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_migrate import Migrate
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import config
from models import db
from routes.auth import auth_bp
from routes.websites import websites_bp
from routes.monitoring import monitoring_bp
from routes.settings import settings_bp
from routes.maintenance import maintenance_bp
from services.background_monitor import background_monitor
from services.maintenance_scheduler import maintenance_scheduler
from utils.logger import logger


def create_app(config_name=None):
    """Application factory"""
    app = Flask(__name__)
    
    # Load configuration
    config_name = config_name or os.getenv('FLASK_ENV', 'development')
    app.config.from_object(config.get(config_name, config['default']))
    
    # Validate production configuration
    if config_name == 'production':
        from config import validate_production_config
        validate_production_config()
    
    # Set request timeout
    app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 3600
    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max request size
    
    # Initialize extensions
    db.init_app(app)
    
    # Configure CORS with security
    cors_origins = app.config.get('CORS_ORIGINS', ['*'])
    if '*' in cors_origins and config_name == 'production':
        logger.warning("CORS is set to '*' in production. Consider restricting origins.")
    CORS(app, supports_credentials=True, origins=cors_origins)
    
    # Initialize rate limiter
    limiter = Limiter(
        app=app,
        key_func=get_remote_address,
        default_limits=["200 per day", "50 per hour"],
        storage_uri=app.config.get('RATELIMIT_STORAGE_URL', 'memory://'),
        strategy="fixed-window"
    )
    app.limiter = limiter
    
    jwt = JWTManager(app)
    migrate = Migrate(app, db)
    
    # Security headers middleware
    @app.after_request
    def set_security_headers(response):
        """Add security headers to all responses"""
        if config_name == 'production':
            response.headers['X-Content-Type-Options'] = 'nosniff'
            response.headers['X-Frame-Options'] = 'DENY'
            response.headers['X-XSS-Protection'] = '1; mode=block'
            response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
            response.headers['Content-Security-Policy'] = "default-src 'self'"
        return response
    
    # JWT error handlers
    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return jsonify({'error': 'Token has expired'}), 401
    
    @jwt.invalid_token_loader
    def invalid_token_callback(error):
        return jsonify({'error': 'Invalid token'}), 401
    
    @jwt.unauthorized_loader
    def missing_token_callback(error):
        return jsonify({'error': 'Authorization token is missing'}), 401
    
    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(websites_bp)
    app.register_blueprint(monitoring_bp)
    app.register_blueprint(settings_bp)
    app.register_blueprint(maintenance_bp)
    
    # Apply rate limiting to specific auth routes
    # Note: Rate limiting is applied via default_limits, but we can add specific limits here
    # For blueprint-specific limits, they should be added in the route files using app.limiter
    
    # Set broadcast function for background monitor
    from routes.monitoring import broadcast_sse
    from services.background_monitor import set_broadcast_function
    set_broadcast_function(broadcast_sse)
    
    # Global error handlers
    @app.errorhandler(400)
    def bad_request(error):
        """Handle 400 Bad Request errors"""
        return jsonify({'error': 'Bad request', 'message': str(error)}), 400
    
    @app.errorhandler(404)
    def not_found(error):
        """Handle 404 Not Found errors"""
        return jsonify({'error': 'Resource not found'}), 404
    
    @app.errorhandler(413)
    def request_entity_too_large(error):
        """Handle 413 Request Entity Too Large errors"""
        return jsonify({'error': 'Request too large. Maximum size is 16MB'}), 413
    
    @app.errorhandler(429)
    def ratelimit_handler(error):
        """Handle 429 Rate Limit errors"""
        return jsonify({
            'error': 'Rate limit exceeded',
            'message': 'Too many requests. Please try again later.'
        }), 429
    
    @app.errorhandler(500)
    def internal_error(error):
        """Handle 500 Internal Server errors"""
        logger.error(f"Internal server error: {error}", exc_info=True)
        if config_name == 'production':
            return jsonify({'error': 'Internal server error'}), 500
        return jsonify({'error': 'Internal server error', 'message': str(error)}), 500
    
    @app.errorhandler(Exception)
    def handle_exception(e):
        """Handle all unhandled exceptions"""
        logger.error(f"Unhandled exception: {e}", exc_info=True)
        if config_name == 'production':
            return jsonify({'error': 'An error occurred'}), 500
        return jsonify({'error': str(e)}), 500
    
    # Health check endpoint (no rate limiting)
    @app.route('/health', methods=['GET'])
    @app.limiter.exempt
    def health_check():
        """Health check endpoint"""
        try:
            # Check database connection
            db.session.execute(db.text('SELECT 1'))
            return jsonify({
                'status': 'healthy',
                'service': 'web-monitor',
                'database': 'connected'
            }), 200
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return jsonify({
                'status': 'unhealthy',
                'service': 'web-monitor',
                'database': 'disconnected',
                'error': str(e) if config_name != 'production' else None
            }), 503
    
    # Initialize database
    with app.app_context():
        try:
            db.create_all()
            logger.info("Database tables created/verified")
            
            # Initialize default settings if they don't exist
            from models import SystemSettings
            from config import Config
            if not SystemSettings.get_setting('global_monitor_interval'):
                SystemSettings.set_setting('global_monitor_interval', str(Config.DEFAULT_MONITOR_INTERVAL))
                logger.info(f"Initialized global_monitor_interval to {Config.DEFAULT_MONITOR_INTERVAL} seconds")
        except Exception as e:
            logger.error(f"Database initialization error: {e}", exc_info=True)
    
    # Start background monitor
    try:
        background_monitor.set_app(app)
        background_monitor.start()
    except Exception as e:
        logger.error(f"Failed to start background monitor: {e}", exc_info=True)
    
    # Start maintenance scheduler
    try:
        maintenance_scheduler.set_app(app)
        maintenance_scheduler.start()
    except Exception as e:
        logger.error(f"Failed to start maintenance scheduler: {e}", exc_info=True)
    
    # Graceful shutdown handler
    shutdown_in_progress = False
    
    def shutdown_handler(signum=None, frame=None):
        """Handle graceful shutdown"""
        nonlocal shutdown_in_progress
        if shutdown_in_progress:
            logger.warning("Shutdown already in progress, forcing exit...")
            sys.exit(1)
        
        shutdown_in_progress = True
        logger.info("Shutting down application...")
        
        try:
            # Stop background services
            background_monitor.stop()
            maintenance_scheduler.stop()
            logger.info("Background services stopped")
            
            # Close database connections
            db.session.remove()
            db.engine.dispose()
            logger.info("Database connections closed")
        except Exception as e:
            logger.error(f"Error during shutdown: {e}", exc_info=True)
        finally:
            logger.info("Application shutdown complete")
            sys.exit(0)
    
    # Register shutdown handlers (only on main process)
    if os.getenv('WERKZEUG_RUN_MAIN') != 'true':  # Avoid duplicate handlers in reloader
        try:
            signal.signal(signal.SIGTERM, shutdown_handler)
            signal.signal(signal.SIGINT, shutdown_handler)
        except (ValueError, OSError):
            # Signals may not be available on all platforms
            pass
        atexit.register(shutdown_handler)
    
    logger.info(f"Application initialized in {config_name} mode")
    
    return app


# Create app instance
app = create_app()

if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=app.config.get('DEBUG', False))
