"""
Background monitoring service
"""
import time
import threading
from datetime import datetime
from models import db, Website, SystemSettings
from utils.logger import logger
from services.monitoring_service import check_multiple_sites, perform_site_check
from services.notification_service import trigger_status_notifications, check_ssl_alerts
from config import Config

# Import broadcast function from routes (will be set after routes are loaded)
_broadcast_sse_func = None

def set_broadcast_function(func):
    """Set the broadcast function from routes"""
    global _broadcast_sse_func
    _broadcast_sse_func = func

def broadcast_sse(data):
    """Broadcast to SSE clients"""
    if _broadcast_sse_func:
        _broadcast_sse_func(data)


class BackgroundMonitor:
    """Background monitoring thread"""
    
    def __init__(self):
        self.running = False
        self.thread = None
        self.last_checked_times = {}
        self.app = None
    
    def set_app(self, app):
        """Set the Flask app instance"""
        self.app = app
    
    def start(self):
        """Start background monitoring"""
        if self.running:
            logger.warning("Background monitor is already running")
            return
        
        if not self.app:
            logger.error("Flask app not set for background monitor")
            return
        
        self.running = True
        self.thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.thread.start()
        logger.info("Background monitor started")
    
    def stop(self):
        """Stop background monitoring gracefully"""
        if not self.running:
            return
        
        logger.info("Stopping background monitor...")
        self.running = False
        
        if self.thread and self.thread.is_alive():
            # Wait for thread to finish, with timeout
            self.thread.join(timeout=10)
            if self.thread.is_alive():
                logger.warning("Background monitor thread did not stop within timeout")
        
        logger.info("Background monitor stopped")
    
    def _monitor_loop(self):
        """Main monitoring loop"""
        while self.running:
            try:
                # Use application context for all database operations
                with self.app.app_context():
                    # Get global monitor interval from settings
                    interval = SystemSettings.get_setting('global_monitor_interval', Config.DEFAULT_MONITOR_INTERVAL)
                    try:
                        interval = int(interval)
                    except (ValueError, TypeError):
                        interval = Config.DEFAULT_MONITOR_INTERVAL
                    
                    # Get all websites with auto_monitor enabled
                    websites = Website.query.filter_by(auto_monitor=True).all()
                    
                    if websites:
                        now_ts = time.time()
                        due_sites = []
                        
                        for website in websites:
                            last_check_ts = self.last_checked_times.get(website.id, 0)
                            # Check if enough time has passed since last check (or never checked)
                            if now_ts - last_check_ts >= interval:
                                due_sites.append(website)
                        
                        if due_sites:
                            logger.info(f"Auto-monitoring: Checking {len(due_sites)} of {len(websites)} websites (interval: {interval}s)")
                            
                            # Perform checks
                            for website in due_sites:
                                try:
                                    previous_status = website.status
                                    
                                    # Perform check
                                    perform_site_check(website, check_ssl=True)
                                    
                                    # IMPORTANT: Refresh website object to get updated last_checked
                                    db.session.refresh(website)
                                    
                                    # Trigger notifications
                                    trigger_status_notifications(website, previous_status, website.status)
                                    check_ssl_alerts(website)
                                    
                                    # Get latest response time from most recent check
                                    from models import CheckHistory
                                    latest_check = CheckHistory.query.filter_by(website_id=website.id)\
                                        .order_by(CheckHistory.checked_at.desc())\
                                        .first()
                                    
                                    # Broadcast update via SSE - refresh ensures latest data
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
                                    
                                    # Broadcast update via SSE
                                    broadcast_sse(website_dict)
                                    
                                    # Update last checked time
                                    self.last_checked_times[website.id] = now_ts
                                    
                                except Exception as e:
                                    logger.error(f"Error checking website {website.id}: {e}", exc_info=True)
                                    # Still update last_checked_times even on error
                                    self.last_checked_times[website.id] = now_ts
                    else:
                        # Log if no websites to monitor (for debugging)
                        if len(Website.query.all()) > 0:
                            logger.debug(f"No websites with auto_monitor enabled (total websites: {len(Website.query.all())})")
                
                # Sleep for a shorter period to check more frequently (check every 5 seconds)
                # This allows the interval to be more responsive to changes
                time.sleep(min(5, interval))
                
            except Exception as e:
                logger.error(f"Background monitor error: {e}", exc_info=True)
                time.sleep(5)  # Short sleep on error


# Global monitor instance
background_monitor = BackgroundMonitor()
