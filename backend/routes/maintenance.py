"""
Maintenance routes for data retention and backups
"""
from flask import Blueprint, request, jsonify, send_file
from flask_jwt_extended import jwt_required, get_jwt_identity
from pathlib import Path
from models import db, SystemSettings
from utils.logger import logger
from services.data_retention_service import cleanup_old_history, get_retention_stats
from services.backup_service import create_backup, list_backups, restore_backup
from config import Config

maintenance_bp = Blueprint('maintenance', __name__, url_prefix='/api/maintenance')


def get_user_id():
    """Helper to get user_id as int from JWT token"""
    user_id_str = get_jwt_identity()
    try:
        return int(user_id_str) if user_id_str else None
    except (ValueError, TypeError):
        return None


@maintenance_bp.route('/cleanup', methods=['POST'])
@jwt_required()
def run_cleanup():
    """Manually trigger data cleanup"""
    try:
        user_id = get_user_id()
        if not user_id:
            return jsonify({'error': 'Invalid user ID'}), 401
        
        data = request.get_json() or {}
        retention_days = data.get('retention_days')
        
        result = cleanup_old_history(retention_days=retention_days)
        
        if result.get('success'):
            return jsonify(result), 200
        else:
            return jsonify(result), 500
    
    except Exception as e:
        logger.error(f"Cleanup error: {e}", exc_info=True)
        return jsonify({'error': 'Failed to run cleanup'}), 500


@maintenance_bp.route('/cleanup/stats', methods=['GET'])
@jwt_required()
def get_cleanup_stats():
    """Get data retention statistics"""
    try:
        stats = get_retention_stats()
        return jsonify(stats), 200
    
    except Exception as e:
        logger.error(f"Get cleanup stats error: {e}", exc_info=True)
        return jsonify({'error': 'Failed to get cleanup stats'}), 500


@maintenance_bp.route('/cleanup/settings', methods=['GET'])
@jwt_required()
def get_cleanup_settings():
    """Get cleanup configuration"""
    try:
        retention_days = SystemSettings.get_setting('data_retention_days', '90')
        cleanup_enabled = SystemSettings.get_setting('cleanup_enabled', 'true')
        cleanup_interval_hours = SystemSettings.get_setting('cleanup_interval_hours', '24')
        
        return jsonify({
            'data_retention_days': retention_days,
            'cleanup_enabled': cleanup_enabled.lower() == 'true',
            'cleanup_interval_hours': cleanup_interval_hours
        }), 200
    
    except Exception as e:
        logger.error(f"Get cleanup settings error: {e}", exc_info=True)
        return jsonify({'error': 'Failed to get cleanup settings'}), 500


@maintenance_bp.route('/cleanup/settings', methods=['PUT'])
@jwt_required()
def update_cleanup_settings():
    """Update cleanup configuration"""
    try:
        data = request.get_json() or {}
        
        if 'data_retention_days' in data:
            retention_days = data['data_retention_days']
            try:
                retention_days = int(retention_days)
                if retention_days < 1:
                    return jsonify({'error': 'Retention days must be at least 1'}), 400
                SystemSettings.set_setting('data_retention_days', str(retention_days))
            except (ValueError, TypeError):
                return jsonify({'error': 'Invalid retention_days value'}), 400
        
        if 'cleanup_enabled' in data:
            SystemSettings.set_setting('cleanup_enabled', str(data['cleanup_enabled']).lower())
        
        if 'cleanup_interval_hours' in data:
            interval = data['cleanup_interval_hours']
            try:
                interval = int(interval)
                if interval < 1:
                    return jsonify({'error': 'Interval must be at least 1 hour'}), 400
                SystemSettings.set_setting('cleanup_interval_hours', str(interval))
            except (ValueError, TypeError):
                return jsonify({'error': 'Invalid interval value'}), 400
        
        logger.info("Cleanup settings updated")
        return jsonify({'message': 'Settings updated successfully'}), 200
    
    except Exception as e:
        logger.error(f"Update cleanup settings error: {e}", exc_info=True)
        return jsonify({'error': 'Failed to update settings'}), 500


@maintenance_bp.route('/backup', methods=['POST'])
@jwt_required()
def run_backup():
    """Manually trigger database backup"""
    try:
        user_id = get_user_id()
        if not user_id:
            return jsonify({'error': 'Invalid user ID'}), 401
        
        data = request.get_json() or {}
        compress = data.get('compress', True)
        
        result = create_backup(compress=compress)
        
        if result.get('success'):
            return jsonify(result), 200
        else:
            return jsonify(result), 500
    
    except Exception as e:
        logger.error(f"Backup error: {e}", exc_info=True)
        return jsonify({'error': 'Failed to create backup'}), 500


@maintenance_bp.route('/backup/list', methods=['GET'])
@jwt_required()
def list_backup_files():
    """List all available backups"""
    try:
        backups = list_backups()
        return jsonify({'backups': backups}), 200
    
    except Exception as e:
        logger.error(f"List backups error: {e}", exc_info=True)
        return jsonify({'error': 'Failed to list backups'}), 500


@maintenance_bp.route('/backup/download/<path:filename>', methods=['GET'])
@jwt_required()
def download_backup(filename):
    """Download a backup file"""
    try:
        backup_dir = SystemSettings.get_setting('backup_directory', './backups')
        backup_path = Path(backup_dir) / filename
        
        # Security check: ensure file is in backup directory
        backup_path = backup_path.resolve()
        backup_dir_path = Path(backup_dir).resolve()
        
        if not str(backup_path).startswith(str(backup_dir_path)):
            return jsonify({'error': 'Invalid backup file'}), 400
        
        if not backup_path.exists():
            return jsonify({'error': 'Backup file not found'}), 404
        
        return send_file(
            backup_path,
            as_attachment=True,
            download_name=filename
        )
    
    except Exception as e:
        logger.error(f"Download backup error: {e}", exc_info=True)
        return jsonify({'error': 'Failed to download backup'}), 500


@maintenance_bp.route('/backup/restore', methods=['POST'])
@jwt_required()
def restore_backup_file():
    """Restore database from backup"""
    try:
        user_id = get_user_id()
        if not user_id:
            return jsonify({'error': 'Invalid user ID'}), 401
        
        data = request.get_json() or {}
        backup_filename = data.get('backup_filename')
        
        if not backup_filename:
            return jsonify({'error': 'backup_filename is required'}), 400
        
        # Get backup path
        backup_dir = SystemSettings.get_setting('backup_directory', './backups')
        backup_path = Path(backup_dir) / backup_filename
        
        # Security check
        backup_path = backup_path.resolve()
        backup_dir_path = Path(backup_dir).resolve()
        
        if not str(backup_path).startswith(str(backup_dir_path)):
            return jsonify({'error': 'Invalid backup file'}), 400
        
        if not backup_path.exists():
            return jsonify({'error': 'Backup file not found'}), 404
        
        # Import app for restore function
        from app import app
        
        result = restore_backup(str(backup_path), app)
        
        if result.get('success'):
            logger.warning(f"Database restored by user {user_id} from {backup_filename}")
            return jsonify(result), 200
        else:
            return jsonify(result), 500
    
    except Exception as e:
        logger.error(f"Restore backup error: {e}", exc_info=True)
        return jsonify({'error': 'Failed to restore backup'}), 500


@maintenance_bp.route('/backup/settings', methods=['GET'])
@jwt_required()
def get_backup_settings():
    """Get backup configuration"""
    try:
        backup_enabled = SystemSettings.get_setting('backup_enabled', 'true')
        backup_interval_hours = SystemSettings.get_setting('backup_interval_hours', '24')
        backup_directory = SystemSettings.get_setting('backup_directory', './backups')
        max_backups = SystemSettings.get_setting('max_backups', '10')
        
        return jsonify({
            'backup_enabled': backup_enabled.lower() == 'true',
            'backup_interval_hours': backup_interval_hours,
            'backup_directory': backup_directory,
            'max_backups': max_backups
        }), 200
    
    except Exception as e:
        logger.error(f"Get backup settings error: {e}", exc_info=True)
        return jsonify({'error': 'Failed to get backup settings'}), 500


@maintenance_bp.route('/backup/settings', methods=['PUT'])
@jwt_required()
def update_backup_settings():
    """Update backup configuration"""
    try:
        data = request.get_json() or {}
        
        if 'backup_enabled' in data:
            SystemSettings.set_setting('backup_enabled', str(data['backup_enabled']).lower())
        
        if 'backup_interval_hours' in data:
            interval = data['backup_interval_hours']
            try:
                interval = int(interval)
                if interval < 1:
                    return jsonify({'error': 'Interval must be at least 1 hour'}), 400
                SystemSettings.set_setting('backup_interval_hours', str(interval))
            except (ValueError, TypeError):
                return jsonify({'error': 'Invalid interval value'}), 400
        
        if 'backup_directory' in data:
            backup_dir = data['backup_directory']
            # Validate directory path
            try:
                Path(backup_dir).mkdir(parents=True, exist_ok=True)
                SystemSettings.set_setting('backup_directory', backup_dir)
            except Exception as e:
                return jsonify({'error': f'Invalid backup directory: {str(e)}'}), 400
        
        if 'max_backups' in data:
            max_backups = data['max_backups']
            try:
                max_backups = int(max_backups)
                if max_backups < 1:
                    return jsonify({'error': 'Max backups must be at least 1'}), 400
                SystemSettings.set_setting('max_backups', str(max_backups))
            except (ValueError, TypeError):
                return jsonify({'error': 'Invalid max_backups value'}), 400
        
        logger.info("Backup settings updated")
        return jsonify({'message': 'Settings updated successfully'}), 200
    
    except Exception as e:
        logger.error(f"Update backup settings error: {e}", exc_info=True)
        return jsonify({'error': 'Failed to update settings'}), 500

