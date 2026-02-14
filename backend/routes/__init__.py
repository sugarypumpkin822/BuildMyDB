"""
Routes package initialization.
Registers all route blueprints for the AI SQL Database application.
"""

from flask import Blueprint
from .api import api_bp
from .database import database_bp
from .ai_endpoints import ai_bp

def register_routes(app):
    """Register all route blueprints with the Flask application."""
    app.register_blueprint(api_bp, url_prefix='/api/v1')
    app.register_blueprint(database_bp, url_prefix='/api/v1/database')
    app.register_blueprint(ai_bp, url_prefix='/api/v1/ai')
