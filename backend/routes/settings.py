"""
System settings routes
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from models import db, SystemSettings
from utils.logger import logger
from config import Config

settings_bp = Blueprint('settings', __name__, url_prefix='/api/settings')


@settings_bp.route('', methods=['GET'])
@jwt_required()
def get_settings():
    """Get system settings"""
    try:
        settings = SystemSettings.query.all()
        settings_dict = {s.key: s.value for s in settings}
        
        # Add default settings if not in database
        if 'global_monitor_interval' not in settings_dict:
            settings_dict['global_monitor_interval'] = Config.DEFAULT_MONITOR_INTERVAL
        
        return jsonify(settings_dict), 200
    
    except Exception as e:
        logger.error(f"Get settings error: {e}", exc_info=True)
        return jsonify({'error': 'Failed to get settings'}), 500


@settings_bp.route('', methods=['PUT'])
@jwt_required()
def update_settings():
    """Update system settings"""
    try:
        data = request.get_json() or {}
        
        for key, value in data.items():
            SystemSettings.set_setting(key, str(value))
        
        logger.info(f"Settings updated: {list(data.keys())}")
        
        return jsonify({'message': 'Settings updated successfully'}), 200
    
    except Exception as e:
        logger.error(f"Update settings error: {e}", exc_info=True)
        db.session.rollback()
        return jsonify({'error': 'Failed to update settings'}), 500


@settings_bp.route('/global-interval', methods=['POST'])
@jwt_required()
def set_global_interval():
    """Set global monitoring interval"""
    try:
        data = request.get_json() or {}
        interval = data.get('interval')
        
        if not isinstance(interval, (int, float)) or interval <= 0:
            return jsonify({'error': 'Invalid interval'}), 400
        
        SystemSettings.set_setting('global_monitor_interval', str(int(interval)))
        
        logger.info(f"Global monitor interval set to {interval} seconds")
        
        return jsonify({
            'success': True,
            'interval': int(interval)
        }), 200
    
    except Exception as e:
        logger.error(f"Set interval error: {e}", exc_info=True)
        return jsonify({'error': 'Failed to set interval'}), 500

