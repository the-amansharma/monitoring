"""
Maintenance scheduler for automated tasks (cleanup, backups)
"""
import time
import threading
from datetime import datetime, timedelta
from models import db, SystemSettings
from utils.logger import logger
from services.data_retention_service import cleanup_old_history
from services.backup_service import create_backup
from config import Config


class MaintenanceScheduler:
    """Scheduler for maintenance tasks"""
    
    def __init__(self):
        self.running = False
        self.thread = None
        self.app = None
        self.last_cleanup_time = None
        self.last_backup_time = None
    
    def set_app(self, app):
        """Set the Flask app instance"""
        self.app = app
    
    def start(self):
        """Start maintenance scheduler"""
        if self.running:
            logger.warning("Maintenance scheduler is already running")
            return
        
        if not self.app:
            logger.error("Flask app not set for maintenance scheduler")
            return
        
        self.running = True
        self.thread = threading.Thread(target=self._scheduler_loop, daemon=True)
        self.thread.start()
        logger.info("Maintenance scheduler started")
    
    def stop(self):
        """Stop maintenance scheduler"""
        self.running = False
        if self.thread:
            self.thread.join(timeout=5)
        logger.info("Maintenance scheduler stopped")
    
    def _scheduler_loop(self):
        """Main scheduler loop"""
        while self.running:
            try:
                with self.app.app_context():
                    # Run cleanup task
                    self._run_cleanup_task()
                    
                    # Run backup task
                    self._run_backup_task()
                
                # Sleep for 1 hour, then check again
                time.sleep(3600)  # 1 hour
                
            except Exception as e:
                logger.error(f"Maintenance scheduler error: {e}", exc_info=True)
                time.sleep(300)  # Sleep 5 minutes on error
    
    def _run_cleanup_task(self):
        """Run data cleanup task"""
        try:
            # Get cleanup interval (default: daily)
            cleanup_interval_hours = SystemSettings.get_setting('cleanup_interval_hours', '24')
            try:
                cleanup_interval_hours = int(cleanup_interval_hours)
            except (ValueError, TypeError):
                cleanup_interval_hours = 24
            
            # Check if cleanup is enabled
            cleanup_enabled = SystemSettings.get_setting('cleanup_enabled', 'true').lower() == 'true'
            if not cleanup_enabled:
                return
            
            # Check if it's time to run cleanup
            should_run = False
            if self.last_cleanup_time is None:
                should_run = True
            else:
                hours_since_last = (datetime.utcnow() - self.last_cleanup_time).total_seconds() / 3600
                if hours_since_last >= cleanup_interval_hours:
                    should_run = True
            
            if should_run:
                logger.info("Running scheduled data cleanup...")
                result = cleanup_old_history()
                if result.get('success'):
                    self.last_cleanup_time = datetime.utcnow()
                    logger.info(f"Data cleanup completed: {result.get('message')}")
                else:
                    logger.error(f"Data cleanup failed: {result.get('error')}")
        
        except Exception as e:
            logger.error(f"Error in cleanup task: {e}", exc_info=True)
    
    def _run_backup_task(self):
        """Run database backup task"""
        try:
            # Get backup interval (default: daily)
            backup_interval_hours = SystemSettings.get_setting('backup_interval_hours', '24')
            try:
                backup_interval_hours = int(backup_interval_hours)
            except (ValueError, TypeError):
                backup_interval_hours = 24
            
            # Check if backup is enabled
            backup_enabled = SystemSettings.get_setting('backup_enabled', 'true').lower() == 'true'
            if not backup_enabled:
                return
            
            # Check if it's time to run backup
            should_run = False
            if self.last_backup_time is None:
                should_run = True
            else:
                hours_since_last = (datetime.utcnow() - self.last_backup_time).total_seconds() / 3600
                if hours_since_last >= backup_interval_hours:
                    should_run = True
            
            if should_run:
                logger.info("Running scheduled database backup...")
                result = create_backup()
                if result.get('success'):
                    self.last_backup_time = datetime.utcnow()
                    logger.info(f"Database backup completed: {result.get('message')}")
                else:
                    logger.error(f"Database backup failed: {result.get('error')}")
        
        except Exception as e:
            logger.error(f"Error in backup task: {e}", exc_info=True)


# Global scheduler instance
maintenance_scheduler = MaintenanceScheduler()







