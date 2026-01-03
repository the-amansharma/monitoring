"""
Monitoring routes
"""
from flask import Blueprint, request, jsonify, Response, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity, verify_jwt_in_request, decode_token
from queue import Queue
import json
import threading
from models import db, Website
from utils.logger import logger
from services.monitoring_service import check_multiple_sites
from config import Config

monitoring_bp = Blueprint('monitoring', __name__, url_prefix='/api')

# SSE queues for real-time updates
sse_queues = []
sse_lock = threading.Lock()


def broadcast_sse(data):
    """Broadcast data to all SSE clients"""
    message = json.dumps(data)
    with sse_lock:
        for queue in sse_queues[:]:  # Copy list to avoid modification during iteration
            try:
                queue.put(message)
            except Exception as e:
                logger.warning(f"Error broadcasting SSE: {e}")
                sse_queues.remove(queue)


@monitoring_bp.route('/updates', methods=['GET'])
def sse_updates():
    """SSE endpoint for real-time updates"""
    # Get token from query parameter (EventSource doesn't support custom headers)
    token = request.args.get('token')
    if not token:
        return jsonify({'error': 'Token required'}), 401
    
    # Verify token manually - handle both string and integer subjects
    try:
        with current_app.app_context():
            decoded = decode_token(token)
            user_id = decoded.get('sub')
            if user_id is None:
                return jsonify({'error': 'Invalid token'}), 401
            # Convert to int if it's a string (for consistency)
            try:
                user_id = int(user_id) if isinstance(user_id, str) else user_id
            except (ValueError, TypeError):
                logger.warning(f"Invalid user_id in token: {user_id}")
                return jsonify({'error': 'Invalid token'}), 401
    except Exception as e:
        logger.warning(f"SSE token verification failed: {e}")
        return jsonify({'error': 'Invalid token'}), 401
    
    def stream():
        queue = Queue()
        with sse_lock:
            sse_queues.append(queue)
        
        try:
            while True:
                message = queue.get()
                yield f"data: {message}\n\n"
        except GeneratorExit:
            with sse_lock:
                if queue in sse_queues:
                    sse_queues.remove(queue)
    
    return Response(stream(), mimetype='text/event-stream')


@monitoring_bp.route('/check-all', methods=['POST'])
@jwt_required()
def check_all_websites():
    """Manually check all websites for current user"""
    try:
        user_id = get_user_id()
        if not user_id:
            return jsonify({'error': 'Invalid user ID'}), 401
        websites = Website.query.filter_by(user_id=user_id, auto_monitor=True).all()
        
        if not websites:
            return jsonify({'message': 'No websites to check'}), 200
        
        # Perform checks
        check_multiple_sites(websites, max_workers=10)
        
        # Broadcast updates
        for website in websites:
            website_dict = website.to_dict(include_history=False)
            broadcast_sse(website_dict)
        
        return jsonify({
            'message': f'Checked {len(websites)} websites',
            'count': len(websites)
        }), 200
    
    except Exception as e:
        logger.error(f"Check all error: {e}", exc_info=True)
        return jsonify({'error': 'Failed to check websites'}), 500


@monitoring_bp.route('/stats', methods=['GET'])
@jwt_required()
def get_stats():
    """Get dashboard statistics"""
    try:
        user_id = get_user_id()
        if not user_id:
            return jsonify({'error': 'Invalid user ID'}), 401
        websites = Website.query.filter_by(user_id=user_id).all()
        
        total_sites = len(websites)
        sites_down = sum(1 for w in websites if w.status == 'down')
        sites_up = sum(1 for w in websites if w.status == 'up')
        sites_high_latency = sum(1 for w in websites if w.status == 'high_latency')
        
        # Calculate average response time
        from models import CheckHistory
        recent_checks = CheckHistory.query.join(Website)\
            .filter(Website.user_id == user_id)\
            .order_by(CheckHistory.checked_at.desc())\
            .limit(100)\
            .all()
        
        avg_response_time = 0
        if recent_checks:
            avg_response_time = sum(c.response_time_ms for c in recent_checks) / len(recent_checks)
        
        # SSL expiring soon
        from datetime import datetime, timedelta
        ssl_expiring_soon = sum(1 for w in websites 
                               if w.ssl_expiry_date 
                               and 0 < (w.ssl_expiry_date - datetime.utcnow()).days <= 30)
        
        # Average uptime
        avg_uptime = 0
        if websites:
            avg_uptime = sum(w.uptime for w in websites) / len(websites)
        
        return jsonify({
            'total_sites': total_sites,
            'sites_up': sites_up,
            'sites_down': sites_down,
            'sites_high_latency': sites_high_latency,
            'avg_response_time_ms': round(avg_response_time, 2),
            'avg_uptime': round(avg_uptime, 2),
            'ssl_expiring_soon': ssl_expiring_soon
        }), 200
    
    except Exception as e:
        logger.error(f"Get stats error: {e}", exc_info=True)
        return jsonify({'error': 'Failed to get statistics'}), 500

