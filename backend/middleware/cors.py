"""
CORS (Cross-Origin Resource Sharing) Middleware for AI SQL Database Application

Handles cross-origin requests to allow frontend-backend communication
across different domains and ports.
"""

import os
from flask import Flask, request, jsonify
from flask_cors import CORS
from typing import List, Optional, Dict, Any


class CORSMiddleware:
    """CORS middleware for handling cross-origin requests"""
    
    def __init__(self, app: Optional[Flask] = None):
        self.app = app
        self.allowed_origins = self._get_allowed_origins()
        self.allowed_methods = self._get_allowed_methods()
        self.allowed_headers = self._get_allowed_headers()
        self.expose_headers = self._get_expose_headers()
        self.max_age = int(os.getenv('CORS_MAX_AGE', '86400'))  # 24 hours
        self.supports_credentials = os.getenv('CORS_SUPPORTS_CREDENTIALS', 'true').lower() == 'true'
        
        if app:
            self.init_app(app)
    
    def init_app(self, app: Flask):
        """Initialize CORS middleware with Flask app"""
        self.app = app
        
        # Configure Flask-CORS
        CORS(app, 
             origins=self.allowed_origins,
             methods=self.allowed_methods,
             allow_headers=self.allowed_headers,
             expose_headers=self.expose_headers,
             supports_credentials=self.supports_credentials,
             max_age=self.max_age,
             send_wildcard=False,
             vary_header=True)
        
        # Add custom CORS handling for preflight requests
        app.before_request(self._handle_preflight)
        app.after_request(self._add_cors_headers)
    
    def _get_allowed_origins(self) -> List[str]:
        """Get allowed origins from environment or use defaults"""
        origins_env = os.getenv('CORS_ALLOWED_ORIGINS', '')
        
        if origins_env:
            return [origin.strip() for origin in origins_env.split(',')]
        
        # Default allowed origins for development
        return [
            'http://localhost:3000',    # React development server
            'http://localhost:5000',    # Flask development server
            'http://127.0.0.1:3000',
            'http://127.0.0.1:5000',
            'http://localhost:8080',    # Alternative development port
            'http://127.0.0.1:8080'
        ]
    
    def _get_allowed_methods(self) -> List[str]:
        """Get allowed HTTP methods"""
        methods_env = os.getenv('CORS_ALLOWED_METHODS', '')
        
        if methods_env:
            return [method.strip().upper() for method in methods_env.split(',')]
        
        return ['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS', 'PATCH', 'HEAD']
    
    def _get_allowed_headers(self) -> List[str]:
        """Get allowed request headers"""
        headers_env = os.getenv('CORS_ALLOWED_HEADERS', '')
        
        if headers_env:
            return [header.strip() for header in headers_env.split(',')]
        
        return [
            'Accept',
            'Accept-Language',
            'Authorization',
            'Content-Type',
            'Origin',
            'User-Agent',
            'X-Requested-With',
            'X-CSRF-Token',
            'X-API-Key'
        ]
    
    def _get_expose_headers(self) -> List[str]:
        """Get headers to expose to the client"""
        headers_env = os.getenv('CORS_EXPOSE_HEADERS', '')
        
        if headers_env:
            return [header.strip() for header in headers_env.split(',')]
        
        return [
            'Content-Length',
            'Content-Type',
            'X-Total-Count',
            'X-Page-Count',
            'X-Rate-Limit-Remaining',
            'X-Rate-Limit-Reset'
        ]
    
    def _handle_preflight(self):
        """Handle CORS preflight requests"""
        if request.method == 'OPTIONS':
            origin = request.headers.get('Origin')
            
            # Check if origin is allowed
            if self._is_origin_allowed(origin):
                response = jsonify({'status': 'OK'})
                response.status_code = 200
                return response
            else:
                return jsonify({'error': 'Origin not allowed'}), 403
    
    def _add_cors_headers(self, response):
        """Add CORS headers to response"""
        origin = request.headers.get('Origin')
        
        if self._is_origin_allowed(origin):
            response.headers['Access-Control-Allow-Origin'] = origin
            response.headers['Access-Control-Allow-Methods'] = ', '.join(self.allowed_methods)
            response.headers['Access-Control-Allow-Headers'] = ', '.join(self.allowed_headers)
            response.headers['Access-Control-Expose-Headers'] = ', '.join(self.expose_headers)
            response.headers['Access-Control-Max-Age'] = str(self.max_age)
            
            if self.supports_credentials:
                response.headers['Access-Control-Allow-Credentials'] = 'true'
            
            # Add Vary header for caching
            vary_header = response.headers.get('Vary', '')
            if 'Origin' not in vary_header:
                response.headers['Vary'] = f"{vary_header}, Origin".strip(', ')
        
        return response
    
    def _is_origin_allowed(self, origin: str) -> bool:
        """Check if origin is in allowed list"""
        if not origin:
            return False
        
        # Check exact matches
        if origin in self.allowed_origins:
            return True
        
        # Check wildcard patterns
        for allowed_origin in self.allowed_origins:
            if allowed_origin == '*':
                return True
            if allowed_origin.endswith('*'):
                prefix = allowed_origin[:-1]
                if origin.startswith(prefix):
                    return True
        
        return False
    
    def add_allowed_origin(self, origin: str):
        """Dynamically add an allowed origin"""
        if origin not in self.allowed_origins:
            self.allowed_origins.append(origin)
    
    def remove_allowed_origin(self, origin: str):
        """Dynamically remove an allowed origin"""
        if origin in self.allowed_origins:
            self.allowed_origins.remove(origin)


def setup_cors(app: Flask, 
               origins: Optional[List[str]] = None,
               methods: Optional[List[str]] = None,
               headers: Optional[List[str]] = None) -> CORSMiddleware:
    """
    Setup CORS middleware with custom configuration
    
    Args:
        app: Flask application instance
        origins: List of allowed origins
        methods: List of allowed HTTP methods
        headers: List of allowed headers
    
    Returns:
        Configured CORSMiddleware instance
    """
    cors_middleware = CORSMiddleware(app)
    
    if origins:
        cors_middleware.allowed_origins = origins
    
    if methods:
        cors_middleware.allowed_methods = methods
    
    if headers:
        cors_middleware.allowed_headers = headers
    
    return cors_middleware


def cors_error_handler(app: Flask):
    """Add error handlers for CORS-related errors"""
    
    @app.errorhandler(403)
    def handle_cors_error(error):
        """Handle CORS origin not allowed errors"""
        return jsonify({
            'error': 'CORS Error',
            'message': 'Origin not allowed by CORS policy',
            'code': 403
        }), 403
    
    @app.errorhandler(405)
    def handle_method_not_allowed(error):
        """Handle method not allowed errors with CORS headers"""
        origin = request.headers.get('Origin')
        response = jsonify({
            'error': 'Method Not Allowed',
            'message': f'Method {request.method} not allowed for this endpoint',
            'allowed_methods': ['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS']
        })
        
        # Add CORS headers if origin is allowed
        cors_middleware = CORSMiddleware()
        if cors_middleware._is_origin_allowed(origin):
            response.headers['Access-Control-Allow-Origin'] = origin
            response.headers['Access-Control-Allow-Methods'] = ', '.join(cors_middleware.allowed_methods)
        
        return response, 405


class SecurityHeadersMiddleware:
    """Additional security headers middleware"""
    
    def __init__(self, app: Optional[Flask] = None):
        self.app = app
        if app:
            self.init_app(app)
    
    def init_app(self, app: Flask):
        """Initialize security headers middleware"""
        app.after_request(self._add_security_headers)
    
    def _add_security_headers(self, response):
        """Add security headers to response"""
        # Content Security Policy
        csp_policy = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' 'unsafe-eval'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: https:; "
            "connect-src 'self' ws: wss:; "
            "font-src 'self' data:; "
            "object-src 'none'; "
            "media-src 'self'; "
            "frame-src 'none';"
        )
        
        response.headers['Content-Security-Policy'] = csp_policy
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['X-XSS-Protection'] = '1; mode=block'
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
        
        return response


def setup_security_middleware(app: Flask) -> SecurityHeadersMiddleware:
    """Setup security headers middleware"""
    return SecurityHeadersMiddleware(app)
