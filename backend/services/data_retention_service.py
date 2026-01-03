"""
Data retention service for automatic cleanup of old check history
"""
from datetime import datetime, timedelta
from models import db, CheckHistory, SystemSettings
from utils.logger import logger
from config import Config


def cleanup_old_history(retention_days=None):
    """
    Clean up old check history records
    
    Args:
        retention_days: Number of days to retain (defaults to system setting or 90 days)
    
    Returns:
        dict: Statistics about the cleanup operation
    """
    try:
        # Get retention period from settings or use default
        if retention_days is None:
            retention_days_str = SystemSettings.get_setting('data_retention_days', '90')
            try:
                retention_days = int(retention_days_str)
            except (ValueError, TypeError):
                retention_days = 90  # Default to 90 days
                logger.warning(f"Invalid retention_days setting, using default: {retention_days}")
        
        # Calculate cutoff date
        cutoff_date = datetime.utcnow() - timedelta(days=retention_days)
        
        # Count records to be deleted
        records_to_delete = CheckHistory.query.filter(
            CheckHistory.checked_at < cutoff_date
        ).count()
        
        if records_to_delete == 0:
            logger.info(f"No old check history records to clean up (retention: {retention_days} days)")
            return {
                'success': True,
                'deleted_count': 0,
                'retention_days': retention_days,
                'cutoff_date': cutoff_date.isoformat(),
                'message': 'No records to clean up'
            }
        
        # Delete old records
        deleted = CheckHistory.query.filter(
            CheckHistory.checked_at < cutoff_date
        ).delete(synchronize_session=False)
        
        db.session.commit()
        
        logger.info(f"Cleaned up {deleted} old check history records (older than {retention_days} days)")
        
        return {
            'success': True,
            'deleted_count': deleted,
            'retention_days': retention_days,
            'cutoff_date': cutoff_date.isoformat(),
            'message': f'Successfully deleted {deleted} records'
        }
    
    except Exception as e:
        logger.error(f"Error cleaning up old check history: {e}", exc_info=True)
        db.session.rollback()
        return {
            'success': False,
            'error': str(e),
            'message': 'Failed to clean up old check history'
        }


def get_retention_stats():
    """
    Get statistics about data retention
    
    Returns:
        dict: Statistics about check history data
    """
    try:
        total_records = CheckHistory.query.count()
        
        # Get retention setting
        retention_days_str = SystemSettings.get_setting('data_retention_days', '90')
        try:
            retention_days = int(retention_days_str)
        except (ValueError, TypeError):
            retention_days = 90
        
        cutoff_date = datetime.utcnow() - timedelta(days=retention_days)
        
        # Count records that would be deleted
        records_to_delete = CheckHistory.query.filter(
            CheckHistory.checked_at < cutoff_date
        ).count()
        
        # Get oldest and newest records
        oldest_record = CheckHistory.query.order_by(CheckHistory.checked_at.asc()).first()
        newest_record = CheckHistory.query.order_by(CheckHistory.checked_at.desc()).first()
        
        return {
            'total_records': total_records,
            'retention_days': retention_days,
            'records_to_delete': records_to_delete,
            'records_to_keep': total_records - records_to_delete,
            'cutoff_date': cutoff_date.isoformat(),
            'oldest_record_date': oldest_record.checked_at.isoformat() if oldest_record else None,
            'newest_record_date': newest_record.checked_at.isoformat() if newest_record else None
        }
    
    except Exception as e:
        logger.error(f"Error getting retention stats: {e}", exc_info=True)
        return {
            'error': str(e)
        }







