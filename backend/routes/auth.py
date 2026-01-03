"""
Authentication routes
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, create_refresh_token, jwt_required, get_jwt_identity
from models import db, User
from utils.logger import logger
from utils.validators import sanitize_string

auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')

# Rate limiting will be applied via app.limiter after blueprint registration


@auth_bp.route('/register', methods=['POST'])
def register():
    """Register a new user"""
    try:
        data = request.get_json() or {}
        username = sanitize_string(data.get('username'))
        password = data.get('password')
        email = sanitize_string(data.get('email'))
        
        if not username or not password:
            return jsonify({'success': False, 'message': 'Username and password are required'}), 400
        
        # Check if user exists
        if User.query.filter_by(username=username).first():
            return jsonify({'success': False, 'message': 'Username already exists'}), 400
        
        # Create new user
        user = User(username=username, email=email)
        user.set_password(password)
        
        db.session.add(user)
        db.session.commit()
        
        logger.info(f"New user registered: {username}")
        
        return jsonify({
            'success': True,
            'message': 'User registered successfully',
            'user': user.to_dict()
        }), 201
    
    except Exception as e:
        logger.error(f"Registration error: {e}", exc_info=True)
        db.session.rollback()
        return jsonify({'success': False, 'message': 'Registration failed'}), 500


@auth_bp.route('/login', methods=['POST'])
def login():
    """Login and get JWT token - Rate limited to 10 per minute"""
    try:
        data = request.get_json() or {}
        username = sanitize_string(data.get('username'))
        password = data.get('password')
        
        if not username or not password:
            return jsonify({'success': False, 'message': 'Username and password are required'}), 400
        
        # Find user
        user = User.query.filter_by(username=username).first()
        
        if not user or not user.check_password(password):
            return jsonify({'success': False, 'message': 'Invalid credentials'}), 401
        
        if not user.is_active:
            return jsonify({'success': False, 'message': 'Account is disabled'}), 403
        
        # Create tokens - convert user.id to string for consistency
        # Flask-JWT-Extended accepts both, but string is more standard
        access_token = create_access_token(identity=str(user.id))
        refresh_token = create_refresh_token(identity=str(user.id))
        
        logger.info(f"User logged in: {username}")
        
        return jsonify({
            'success': True,
            'message': 'Login successful',
            'access_token': access_token,
            'refresh_token': refresh_token,
            'user': user.to_dict()
        }), 200
    
    except Exception as e:
        logger.error(f"Login error: {e}", exc_info=True)
        return jsonify({'success': False, 'message': 'Login failed'}), 500


@auth_bp.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)
def refresh():
    """Refresh access token"""
    try:
        user_id_str = get_jwt_identity()
        # Convert to int for database query
        try:
            user_id = int(user_id_str) if user_id_str else None
        except (ValueError, TypeError):
            return jsonify({'success': False, 'message': 'Invalid user ID'}), 401
        
        user = User.query.get(user_id)
        
        if not user or not user.is_active:
            return jsonify({'success': False, 'message': 'User not found or inactive'}), 401
        
        new_token = create_access_token(identity=str(user_id))
        
        return jsonify({
            'success': True,
            'access_token': new_token
        }), 200
    
    except Exception as e:
        logger.error(f"Token refresh error: {e}", exc_info=True)
        return jsonify({'success': False, 'message': 'Token refresh failed'}), 500


@auth_bp.route('/me', methods=['GET'])
@jwt_required()
def get_current_user():
    """Get current user information"""
    try:
        user_id_str = get_jwt_identity()
        # Convert to int for database query
        try:
            user_id = int(user_id_str) if user_id_str else None
        except (ValueError, TypeError):
            return jsonify({'success': False, 'message': 'Invalid user ID'}), 401
        
        user = User.query.get(user_id)
        
        if not user:
            return jsonify({'success': False, 'message': 'User not found'}), 404
        
        return jsonify({
            'success': True,
            'user': user.to_dict()
        }), 200
    
    except Exception as e:
        logger.error(f"Get user error: {e}", exc_info=True)
        return jsonify({'success': False, 'message': 'Failed to get user'}), 500

