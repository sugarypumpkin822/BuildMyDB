"""
Main API routes for the AI SQL Database application.
Handles general API endpoints and health checks.
"""

from flask import Blueprint, jsonify, request
from datetime import datetime
import os
import sys

# Add the backend directory to Python path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

api_bp = Blueprint('api', __name__)

@api_bp.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint to verify the API is running."""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'service': 'AI SQL Database API',
        'version': '1.0.0'
    })

@api_bp.route('/status', methods=['GET'])
def get_status():
    """Get detailed application status including AI model and database status."""
    try:
        # Check AI model status
        from ..services.ai_service import AIService
        ai_service = AIService()
        model_loaded = ai_service.is_model_loaded()
        
        # Check database connection
        from ..services.database_service import DatabaseService
        db_service = DatabaseService()
        db_connected = db_service.test_connection()
        
        return jsonify({
            'status': 'operational' if model_loaded and db_connected else 'degraded',
            'components': {
                'ai_model': 'loaded' if model_loaded else 'not_loaded',
                'database': 'connected' if db_connected else 'disconnected'
            },
            'timestamp': datetime.utcnow().isoformat()
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }), 500

@api_bp.route('/info', methods=['GET'])
def get_app_info():
    """Get application information and capabilities."""
    return jsonify({
        'name': 'AI SQL Database Application',
        'version': '1.0.0',
        'description': 'AI-powered SQL query generation and database interaction tool',
        'capabilities': [
            'Natural language to SQL conversion',
            'Database schema analysis',
            'Query optimization suggestions',
            'Interactive AI chat interface'
        ],
        'endpoints': {
            'health': '/api/v1/health',
            'status': '/api/v1/status',
            'database': '/api/v1/database/*',
            'ai': '/api/v1/ai/*'
        }
    })

@api_bp.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    return jsonify({
        'error': 'Endpoint not found',
        'message': 'The requested API endpoint does not exist',
        'timestamp': datetime.utcnow().isoformat()
    }), 404

@api_bp.errorhandler(500)
def internal_error(error):
    """Handle 500 errors."""
    return jsonify({
        'error': 'Internal server error',
        'message': 'An unexpected error occurred',
        'timestamp': datetime.utcnow().isoformat()
    }), 500
