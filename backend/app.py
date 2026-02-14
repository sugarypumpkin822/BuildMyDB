from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
from config import Config
import logging
import os
import json
from datetime import datetime

# Initialize Flask app
app = Flask(__name__)
app.config.from_object(Config)

# Enable CORS for all routes
CORS(app)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Health check endpoint
@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint to verify the API is running"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'version': '1.0.0'
    }), 200

# Main API endpoint
@app.route('/api/chat', methods=['POST'])
def chat():
    """Main chat endpoint for AI model interactions"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        message = data.get('message')
        model = data.get('model', app.config['DEFAULT_MODEL'])
        
        if not message:
            return jsonify({'error': 'Message is required'}), 400
        
        # Log the incoming request
        logger.info(f"Received chat request - Model: {model}, Message length: {len(message)}")
        
        # TODO: Integrate with actual AI model
        # This is a placeholder response
        response = {
            'message': f"Echo: {message}",
            'model': model,
            'timestamp': datetime.utcnow().isoformat(),
            'tokens_used': len(message.split())
        }
        
        return jsonify(response), 200
        
    except Exception as e:
        logger.error(f"Error in chat endpoint: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

# Models endpoint
@app.route('/api/models', methods=['GET'])
def get_models():
    """Get available AI models"""
    try:
        models_config_path = os.path.join(app.config['AI_MODELS_PATH'], 'config.json')
        
        if os.path.exists(models_config_path):
            with open(models_config_path, 'r') as f:
                config = json.load(f)
            return jsonify(config.get('models', {})), 200
        else:
            # Fallback if config file doesn't exist
            return jsonify({
                'default': 'gpt-3.5-turbo',
                'available': ['gpt-3.5-turbo', 'gpt-4']
            }), 200
            
    except Exception as e:
        logger.error(f"Error getting models: {str(e)}")
        return jsonify({'error': 'Failed to retrieve models'}), 500

# Configuration endpoint
@app.route('/api/config', methods=['GET'])
def get_config():
    """Get current configuration"""
    try:
        config_data = {
            'debug': app.config['DEBUG'],
            'default_model': app.config['DEFAULT_MODEL'],
            'max_tokens': app.config['MAX_TOKENS'],
            'temperature': app.config['TEMPERATURE']
        }
        return jsonify(config_data), 200
        
    except Exception as e:
        logger.error(f"Error getting config: {str(e)}")
        return jsonify({'error': 'Failed to retrieve configuration'}), 500

# Error handlers
@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

@app.errorhandler(400)
def bad_request(error):
    return jsonify({'error': 'Bad request'}), 400

# Main application entry point
if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('DEBUG', 'True').lower() == 'true'
    
    logger.info(f"Starting Flask application on port {port}")
    logger.info(f"Debug mode: {debug}")
    
    app.run(
        host='0.0.0.0',
        port=port,
        debug=debug
    )
