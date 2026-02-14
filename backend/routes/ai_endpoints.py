"""
AI model endpoints for SQL generation and natural language processing.
Handles all AI-related API endpoints including the sqlgen.bin model.
"""

from flask import Blueprint, jsonify, request
from datetime import datetime
import os
import sys

# Add the backend directory to Python path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

ai_bp = Blueprint('ai', __name__)

@ai_bp.route('/model/status', methods=['GET'])
def get_model_status():
    """Get the current status of the AI model."""
    try:
        from ..services.ai_service import AIService
        ai_service = AIService()
        
        status = {
            'loaded': ai_service.is_model_loaded(),
            'model_path': ai_service.get_model_path(),
            'model_size': ai_service.get_model_size(),
            'load_time': ai_service.get_load_time(),
            'timestamp': datetime.utcnow().isoformat()
        }
        
        return jsonify({
            'success': True,
            'status': status
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }), 500

@ai_bp.route('/model/load', methods=['POST'])
def load_model():
    """Load the sqlgen.bin AI model."""
    try:
        from ..services.ai_service import AIService
        ai_service = AIService()
        
        # Check if model is already loaded
        if ai_service.is_model_loaded():
            return jsonify({
                'success': True,
                'message': 'Model is already loaded',
                'timestamp': datetime.utcnow().isoformat()
            })
        
        # Load the model
        load_result = ai_service.load_model()
        
        return jsonify({
            'success': True,
            'message': 'Model loaded successfully',
            'load_time': load_result.get('load_time'),
            'model_info': load_result.get('model_info'),
            'timestamp': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }), 500

@ai_bp.route('/generate-sql', methods=['POST'])
def generate_sql():
    """Generate SQL query from natural language description."""
    try:
        data = request.get_json()
        if not data or 'query' not in data:
            return jsonify({
                'success': False,
                'error': 'Natural language query is required',
                'timestamp': datetime.utcnow().isoformat()
            }), 400
        
        natural_query = data['query']
        context = data.get('context', {})  # Database schema context
        
        from ..services.ai_service import AIService
        ai_service = AIService()
        
        # Check if model is loaded
        if not ai_service.is_model_loaded():
            return jsonify({
                'success': False,
                'error': 'AI model is not loaded. Please load the model first.',
                'timestamp': datetime.utcnow().isoformat()
            }), 503
        
        # Generate SQL query
        result = ai_service.generate_sql(natural_query, context)
        
        return jsonify({
            'success': True,
            'natural_query': natural_query,
            'generated_sql': result['sql'],
            'confidence': result.get('confidence'),
            'explanation': result.get('explanation'),
            'suggestions': result.get('suggestions', []),
            'generation_time': result.get('generation_time'),
            'timestamp': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }), 500

@ai_bp.route('/optimize-sql', methods=['POST'])
def optimize_sql():
    """Optimize an existing SQL query using AI."""
    try:
        data = request.get_json()
        if not data or 'sql' not in data:
            return jsonify({
                'success': False,
                'error': 'SQL query is required',
                'timestamp': datetime.utcnow().isoformat()
            }), 400
        
        sql_query = data['sql']
        context = data.get('context', {})
        
        from ..services.ai_service import AIService
        ai_service = AIService()
        
        # Check if model is loaded
        if not ai_service.is_model_loaded():
            return jsonify({
                'success': False,
                'error': 'AI model is not loaded. Please load the model first.',
                'timestamp': datetime.utcnow().isoformat()
            }), 503
        
        # Optimize SQL query
        result = ai_service.optimize_sql(sql_query, context)
        
        return jsonify({
            'success': True,
            'original_sql': sql_query,
            'optimized_sql': result['optimized_sql'],
            'optimizations': result.get('optimizations', []),
            'performance_gain': result.get('performance_gain'),
            'explanation': result.get('explanation'),
            'timestamp': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }), 500

@ai_bp.route('/explain-sql', methods=['POST'])
def explain_sql():
    """Explain what a SQL query does in natural language."""
    try:
        data = request.get_json()
        if not data or 'sql' not in data:
            return jsonify({
                'success': False,
                'error': 'SQL query is required',
                'timestamp': datetime.utcnow().isoformat()
            }), 400
        
        sql_query = data['sql']
        
        from ..services.ai_service import AIService
        ai_service = AIService()
        
        # Check if model is loaded
        if not ai_service.is_model_loaded():
            return jsonify({
                'success': False,
                'error': 'AI model is not loaded. Please load the model first.',
                'timestamp': datetime.utcnow().isoformat()
            }), 503
        
        # Explain SQL query
        result = ai_service.explain_sql(sql_query)
        
        return jsonify({
            'success': True,
            'sql_query': sql_query,
            'explanation': result['explanation'],
            'breakdown': result.get('breakdown', []),
            'complexity': result.get('complexity'),
            'timestamp': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }), 500

@ai_bp.route('/chat', methods=['POST'])
def ai_chat():
    """Interactive chat with the AI for database queries and assistance."""
    try:
        data = request.get_json()
        if not data or 'message' not in data:
            return jsonify({
                'success': False,
                'error': 'Message is required',
                'timestamp': datetime.utcnow().isoformat()
            }), 400
        
        message = data['message']
        conversation_id = data.get('conversation_id')
        context = data.get('context', {})
        
        from ..services.chat_service import ChatService
        chat_service = ChatService()
        
        # Process chat message
        result = chat_service.process_message(message, conversation_id, context)
        
        return jsonify({
            'success': True,
            'message': message,
            'response': result['response'],
            'conversation_id': result['conversation_id'],
            'suggested_actions': result.get('suggested_actions', []),
            'generated_sql': result.get('generated_sql'),
            'response_type': result.get('response_type'),
            'timestamp': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }), 500

@ai_bp.route('/chat/history/<conversation_id>', methods=['GET'])
def get_chat_history(conversation_id):
    """Get chat history for a specific conversation."""
    try:
        from ..services.chat_service import ChatService
        chat_service = ChatService()
        
        history = chat_service.get_conversation_history(conversation_id)
        
        return jsonify({
            'success': True,
            'conversation_id': conversation_id,
            'history': history,
            'message_count': len(history),
            'timestamp': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e),
            'conversation_id': conversation_id,
            'timestamp': datetime.utcnow().isoformat()
        }), 500

@ai_bp.route('/validate-sql', methods=['POST'])
def validate_sql():
    """Validate SQL query syntax and structure using AI."""
    try:
        data = request.get_json()
        if not data or 'sql' not in data:
            return jsonify({
                'success': False,
                'error': 'SQL query is required',
                'timestamp': datetime.utcnow().isoformat()
            }), 400
        
        sql_query = data['sql']
        
        from ..services.ai_service import AIService
        from ..utils.validators import validate_sql_query
        
        # Basic syntax validation
        is_valid, syntax_error = validate_sql_query(sql_query)
        
        # AI-powered validation if basic validation passes
        ai_validation = {}
        if is_valid:
            ai_service = AIService()
            if ai_service.is_model_loaded():
                ai_validation = ai_service.validate_sql(sql_query)
        
        return jsonify({
            'success': True,
            'sql_query': sql_query,
            'is_valid': is_valid,
            'syntax_error': syntax_error if not is_valid else None,
            'ai_validation': ai_validation,
            'warnings': ai_validation.get('warnings', []),
            'suggestions': ai_validation.get('suggestions', []),
            'timestamp': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }), 500

@ai_bp.route('/schema-analysis', methods=['POST'])
def analyze_schema():
    """Analyze database schema and provide AI-powered insights."""
    try:
        data = request.get_json()
        schema = data.get('schema')
        
        # Get schema if not provided
        if not schema:
            from ..services.database_service import DatabaseService
            db_service = DatabaseService()
            schema = db_service.get_schema()
        
        from ..services.ai_service import AIService
        ai_service = AIService()
        
        if not ai_service.is_model_loaded():
            return jsonify({
                'success': False,
                'error': 'AI model is not loaded. Please load the model first.',
                'timestamp': datetime.utcnow().isoformat()
            }), 503
        
        # Analyze schema
        analysis = ai_service.analyze_schema(schema)
        
        return jsonify({
            'success': True,
            'schema_analysis': analysis,
            'recommendations': analysis.get('recommendations', []),
            'potential_issues': analysis.get('potential_issues', []),
            'optimization_suggestions': analysis.get('optimization_suggestions', []),
            'timestamp': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }), 500
