"""
Website CRUD routes
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
from models import db, Website, WebsiteNotification, CheckHistory
from utils.logger import logger
from utils.validators import validate_url, validate_phone_number, sanitize_string
from utils.helpers import parse_datetime
from services.monitoring_service import perform_site_check
from services.ssl_service import check_ssl_certificate

websites_bp = Blueprint('websites', __name__, url_prefix='/api/websites')


def get_user_id():
    """Helper to get user_id as int from JWT token"""
    user_id_str = get_jwt_identity()
    try:
        return int(user_id_str) if user_id_str else None
    except (ValueError, TypeError):
        return None


@websites_bp.route('', methods=['GET'])
@jwt_required()
def get_websites():
    """Get all websites for current user"""
    try:
        user_id = get_user_id()
        if not user_id:
            return jsonify({'error': 'Invalid user ID'}), 401
        
        websites = Website.query.filter_by(user_id=user_id).all()
        
        # Build response with latest response time for each website
        result = []
        for website in websites:
            website_dict = website.to_dict(include_history=False)
            
            # Get latest response time from most recent check
            latest_check = CheckHistory.query.filter_by(website_id=website.id)\
                .order_by(CheckHistory.checked_at.desc())\
                .first()
            
            if latest_check:
                website_dict['latest_response_time'] = latest_check.response_time_ms
                website_dict['latest_error'] = latest_check.error_message
                website_dict['latest_http_code'] = latest_check.http_code
            else:
                website_dict['latest_response_time'] = 0
                website_dict['latest_error'] = None
                website_dict['latest_http_code'] = None
            
            result.append(website_dict)
        
        return jsonify(result), 200
    
    except Exception as e:
        logger.error(f"Get websites error: {e}", exc_info=True)
        return jsonify({'error': 'Failed to get websites'}), 500


@websites_bp.route('', methods=['POST'])
@jwt_required()
def add_website():
    """Add a new website"""
    try:
        user_id = get_user_id()
        if not user_id:
            logger.error("Invalid or missing user_id from JWT token")
            return jsonify({'error': 'Authentication failed'}), 401
        
        data = request.get_json() or {}
        logger.debug(f"Add website request data: {data}, user_id: {user_id}")
        
        name = sanitize_string(data.get('name'), max_length=200)
        url = data.get('url')
        ssl_expiry_date_str = data.get('ssl_expiry_date')
        auto_detect_ssl = data.get('auto_detect_ssl', False)
        
        # Validate inputs
        if not name or not url:
            return jsonify({'error': 'Name and URL are required'}), 400
        
        # Validate URL
        is_valid, url_result = validate_url(url)
        if not is_valid:
            return jsonify({'error': url_result}), 400
        
        url = url_result  # Use normalized URL
        
        # Check for duplicate URL for this user
        existing = Website.query.filter_by(url=url, user_id=user_id).first()
        if existing:
            return jsonify({'error': 'A website with this URL already exists'}), 400
        
        # Parse SSL expiry date if provided
        ssl_expiry_date = None
        if ssl_expiry_date_str:
            ssl_expiry_date = parse_datetime(ssl_expiry_date_str)
            if not ssl_expiry_date:
                return jsonify({'error': 'Invalid SSL expiry date format. Use YYYY-MM-DD'}), 400
        
        # Create website
        website = Website(
            name=name,
            url=url,
            ssl_expiry_date=ssl_expiry_date,
            auto_monitor=data.get('auto_monitor', True),
            user_id=user_id
        )
        
        db.session.add(website)
        db.session.flush()  # Get website ID
        
        # Auto-detect SSL if requested and URL is HTTPS
        if auto_detect_ssl and url.startswith('https://'):
            try:
                ssl_result = check_ssl_certificate(url)
                if ssl_result.get('expiry_date'):
                    website.ssl_expiry_date = ssl_result['expiry_date']
            except Exception as e:
                logger.warning(f"SSL auto-detection failed for {url}: {e}")
        
        # Create notification settings if provided
        if data.get('notificationsEnabled') or data.get('notificationPhone'):
            phone_number = data.get('notificationPhone')
            if phone_number:
                is_valid_phone, phone_result = validate_phone_number(phone_number)
                if not is_valid_phone:
                    db.session.rollback()
                    return jsonify({'error': phone_result}), 400
                phone_number = phone_result
            
            notification = WebsiteNotification(
                website_id=website.id,
                enabled=data.get('notificationsEnabled', False),
                phone_number=phone_number,
                email=data.get('notificationEmail')
            )
            db.session.add(notification)
        
        db.session.commit()
        
        # Perform initial check
        try:
            perform_site_check(website, check_ssl=True)
        except Exception as e:
            logger.warning(f"Initial check failed for {website.url}: {e}")
        
        logger.info(f"Website added: {name} ({url}) by user {user_id}")
        
        return jsonify(website.to_dict(include_history=False)), 201
    
    except Exception as e:
        logger.error(f"Add website error: {e}", exc_info=True)
        db.session.rollback()
        # Check for specific database errors
        error_msg = str(e)
        if 'IntegrityError' in error_msg or 'UNIQUE constraint' in error_msg:
            return jsonify({'error': 'A website with this URL already exists'}), 400
        elif 'ForeignKey' in error_msg or 'user_id' in error_msg.lower():
            return jsonify({'error': 'Invalid user'}), 401
        return jsonify({'error': f'Failed to add website: {error_msg}'}), 500


@websites_bp.route('/<int:website_id>', methods=['GET'])
@jwt_required()
def get_website(website_id):
    """Get a specific website"""
    try:
        user_id = get_user_id()
        if not user_id:
            return jsonify({'error': 'Invalid user ID'}), 401
        website = Website.query.filter_by(id=website_id, user_id=user_id).first()
        
        if not website:
            return jsonify({'error': 'Website not found'}), 404
        
        return jsonify(website.to_dict(include_history=False)), 200
    
    except Exception as e:
        logger.error(f"Get website error: {e}", exc_info=True)
        return jsonify({'error': 'Failed to get website'}), 500


@websites_bp.route('/<int:website_id>', methods=['PUT'])
@jwt_required()
def update_website(website_id):
    """Update a website"""
    try:
        user_id = get_user_id()
        if not user_id:
            return jsonify({'error': 'Invalid user ID'}), 401
        website = Website.query.filter_by(id=website_id, user_id=user_id).first()
        
        if not website:
            return jsonify({'error': 'Website not found'}), 404
        
        data = request.get_json() or {}
        
        # Update fields
        if 'name' in data:
            website.name = sanitize_string(data['name'], max_length=200)
        
        if 'url' in data:
            is_valid, url_result = validate_url(data['url'])
            if not is_valid:
                return jsonify({'error': url_result}), 400
            website.url = url_result
        
        if 'ssl_expiry_date' in data:
            if data['ssl_expiry_date']:
                website.ssl_expiry_date = parse_datetime(data['ssl_expiry_date'])
            else:
                website.ssl_expiry_date = None
        
        if 'auto_monitor' in data:
            website.auto_monitor = bool(data['auto_monitor'])
        
        # Update notification settings
        if 'notificationsEnabled' in data or 'notificationPhone' in data:
            notification = website.notifications
            if not notification:
                notification = WebsiteNotification(website_id=website.id)
                db.session.add(notification)
            
            if 'notificationsEnabled' in data:
                notification.enabled = bool(data['notificationsEnabled'])
            
            if 'notificationPhone' in data:
                phone_number = data['notificationPhone']
                if phone_number:
                    is_valid_phone, phone_result = validate_phone_number(phone_number)
                    if not is_valid_phone:
                        return jsonify({'error': phone_result}), 400
                    notification.phone_number = phone_result
                else:
                    notification.phone_number = None
        
        db.session.commit()
        
        logger.info(f"Website updated: {website_id} by user {user_id}")
        
        return jsonify(website.to_dict()), 200
    
    except Exception as e:
        logger.error(f"Update website error: {e}", exc_info=True)
        db.session.rollback()
        return jsonify({'error': 'Failed to update website'}), 500


@websites_bp.route('/<int:website_id>', methods=['DELETE'])
@jwt_required()
def delete_website(website_id):
    """Delete a website"""
    try:
        user_id = get_user_id()
        if not user_id:
            return jsonify({'error': 'Invalid user ID'}), 401
        website = Website.query.filter_by(id=website_id, user_id=user_id).first()
        
        if not website:
            return jsonify({'error': 'Website not found'}), 404
        
        website_name = website.name
        db.session.delete(website)
        db.session.commit()
        
        logger.info(f"Website deleted: {website_name} ({website_id}) by user {user_id}")
        
        return jsonify({'message': 'Website deleted successfully'}), 200
    
    except Exception as e:
        logger.error(f"Delete website error: {e}", exc_info=True)
        db.session.rollback()
        return jsonify({'error': 'Failed to delete website'}), 500


@websites_bp.route('/<int:website_id>/check', methods=['POST'])
@jwt_required()
def manual_check(website_id):
    """Manually check a website"""
    try:
        user_id = get_user_id()
        if not user_id:
            return jsonify({'error': 'Invalid user ID'}), 401
        website = Website.query.filter_by(id=website_id, user_id=user_id).first()
        
        if not website:
            return jsonify({'error': 'Website not found'}), 404
        
        # Perform check
        previous_status = website.status
        perform_site_check(website, check_ssl=True)
        
        # IMPORTANT: Refresh website to get updated last_checked
        db.session.refresh(website)
        
        # Trigger notifications if status changed
        from services.notification_service import trigger_status_notifications, check_ssl_alerts
        trigger_status_notifications(website, previous_status, website.status)
        check_ssl_alerts(website)
        
        # Get latest response time from most recent check
        latest_check = CheckHistory.query.filter_by(website_id=website.id)\
            .order_by(CheckHistory.checked_at.desc())\
            .first()
        
        # Return updated website data (no history needed)
        website_dict = website.to_dict(include_history=False)
        website_dict['last_checked'] = website.last_checked.isoformat() if website.last_checked else None
        
        # Add latest response time and error info
        if latest_check:
            website_dict['latest_response_time'] = latest_check.response_time_ms
            website_dict['latest_error'] = latest_check.error_message
            website_dict['latest_http_code'] = latest_check.http_code
        else:
            website_dict['latest_response_time'] = 0
            website_dict['latest_error'] = None
            website_dict['latest_http_code'] = None
        
        return jsonify(website_dict), 200
    
    except Exception as e:
        logger.error(f"Manual check error: {e}", exc_info=True)
        db.session.rollback()
        return jsonify({'error': 'Failed to check website'}), 500


@websites_bp.route('/<int:website_id>/history', methods=['GET'])
@jwt_required()
def get_history(website_id):
    """Get check history for a website"""
    try:
        user_id = get_user_id()
        if not user_id:
            return jsonify({'error': 'Invalid user ID'}), 401
        website = Website.query.filter_by(id=website_id, user_id=user_id).first()
        
        if not website:
            return jsonify({'error': 'Website not found'}), 404
        
        limit = int(request.args.get('limit', 100))
        history = CheckHistory.query.filter_by(website_id=website_id)\
            .order_by(CheckHistory.checked_at.desc())\
            .limit(limit)\
            .all()
        
        return jsonify([h.to_dict() for h in history]), 200
    
    except Exception as e:
        logger.error(f"Get history error: {e}", exc_info=True)
        return jsonify({'error': 'Failed to get history'}), 500


@websites_bp.route('/<int:website_id>/ssl', methods=['GET'])
@jwt_required()
def get_ssl_info(website_id):
    """Get SSL certificate information"""
    try:
        user_id = get_user_id()
        if not user_id:
            return jsonify({'error': 'Invalid user ID'}), 401
        website = Website.query.filter_by(id=website_id, user_id=user_id).first()
        
        if not website:
            return jsonify({'error': 'Website not found'}), 404
        
        if not website.url.startswith('https://'):
            return jsonify({'error': 'Website is not HTTPS'}), 400
        
        ssl_result = check_ssl_certificate(website.url)
        
        return jsonify({
            'expiry_date': ssl_result['expiry_date'].isoformat() if ssl_result.get('expiry_date') else None,
            'days_until_expiry': ssl_result.get('days_until_expiry'),
            'is_valid': ssl_result.get('is_valid', False),
            'issuer': ssl_result.get('issuer'),
            'error': ssl_result.get('error')
        }), 200
    
    except Exception as e:
        logger.error(f"Get SSL info error: {e}", exc_info=True)
        return jsonify({'error': 'Failed to get SSL information'}), 500

