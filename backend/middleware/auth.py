"""
Authentication Middleware for AI SQL Database Application

Handles user authentication, session management, and request authorization.
Supports both token-based and session-based authentication.
"""

import os
import jwt
import hashlib
from datetime import datetime, timedelta
from functools import wraps
from flask import request, jsonify, session, current_app
from typing import Optional, Dict, Any, Callable
import secrets


class AuthMiddleware:
    """Authentication middleware for handling user sessions and JWT tokens"""
    
    def __init__(self, app=None, secret_key: Optional[str] = None):
        self.app = app
        self.secret_key = secret_key or os.getenv('SECRET_KEY', secrets.token_hex(32))
        self.token_expiry_hours = int(os.getenv('TOKEN_EXPIRY_HOURS', '24'))
        self.session_timeout_minutes = int(os.getenv('SESSION_TIMEOUT_MINUTES', '30'))
        
        if app:
            self.init_app(app)
    
    def init_app(self, app):
        """Initialize the middleware with Flask app"""
        app.config.setdefault('SECRET_KEY', self.secret_key)
        app.config.setdefault('SESSION_PERMANENT', False)
        
        # Register middleware
        app.before_request(self._before_request)
        app.after_request(self._after_request)
    
    def _before_request(self):
        """Process request before handling"""
        # Skip auth for public endpoints
        public_endpoints = ['/health', '/api/public', '/']
        if request.endpoint in public_endpoints or request.path in public_endpoints:
            return
        
        # Update session activity
        if 'user_id' in session:
            session['last_activity'] = datetime.utcnow().isoformat()
    
    def _after_request(self, response):
        """Process response after handling"""
        # Add security headers
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['X-XSS-Protection'] = '1; mode=block'
        return response
    
    def generate_token(self, user_id: str, user_data: Dict[str, Any] = None) -> str:
        """Generate JWT token for user"""
        payload = {
            'user_id': user_id,
            'exp': datetime.utcnow() + timedelta(hours=self.token_expiry_hours),
            'iat': datetime.utcnow(),
            'data': user_data or {}
        }
        
        return jwt.encode(payload, self.secret_key, algorithm='HS256')
    
    def verify_token(self, token: str) -> Optional[Dict[str, Any]]:
        """Verify and decode JWT token"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=['HS256'])
            return payload
        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None
    
    def hash_password(self, password: str) -> str:
        """Hash password using SHA-256 with salt"""
        salt = os.getenv('PASSWORD_SALT', 'ai_sql_app_salt')
        return hashlib.sha256((password + salt).encode()).hexdigest()
    
    def verify_password(self, password: str, hashed: str) -> bool:
        """Verify password against hash"""
        return self.hash_password(password) == hashed
    
    def create_session(self, user_id: str, user_data: Dict[str, Any] = None):
        """Create user session"""
        session.permanent = True
        session['user_id'] = user_id
        session['created_at'] = datetime.utcnow().isoformat()
        session['last_activity'] = datetime.utcnow().isoformat()
        session['user_data'] = user_data or {}
    
    def destroy_session(self):
        """Destroy user session"""
        session.clear()
    
    def is_session_valid(self) -> bool:
        """Check if current session is valid"""
        if 'user_id' not in session:
            return False
        
        if 'last_activity' not in session:
            return False
        
        last_activity = datetime.fromisoformat(session['last_activity'])
        timeout = timedelta(minutes=self.session_timeout_minutes)
        
        return datetime.utcnow() - last_activity < timeout


def authenticate_request() -> Optional[Dict[str, Any]]:
    """
    Authenticate current request using token or session
    Returns user data if authenticated, None otherwise
    """
    # Check for Bearer token
    auth_header = request.headers.get('Authorization')
    if auth_header and auth_header.startswith('Bearer '):
        token = auth_header.split(' ')[1]
        auth_middleware = AuthMiddleware()
        payload = auth_middleware.verify_token(token)
        if payload:
            return {
                'user_id': payload['user_id'],
                'auth_method': 'token',
                'data': payload.get('data', {})
            }
    
    # Check for session
    auth_middleware = AuthMiddleware()
    if auth_middleware.is_session_valid():
        return {
            'user_id': session['user_id'],
            'auth_method': 'session',
            'data': session.get('user_data', {})
        }
    
    return None


def require_auth(f: Callable) -> Callable:
    """
    Decorator to require authentication for routes
    
    Usage:
        @app.route('/protected')
        @require_auth
        def protected_route():
            return jsonify({'message': 'Access granted'})
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user = authenticate_request()
        if not user:
            return jsonify({
                'error': 'Authentication required',
                'message': 'Please provide valid authentication credentials'
            }), 401
        
        # Add user info to request context
        request.user = user
        return f(*args, **kwargs)
    
    return decorated_function


def require_admin(f: Callable) -> Callable:
    """
    Decorator to require admin privileges
    
    Usage:
        @app.route('/admin')
        @require_admin
        def admin_route():
            return jsonify({'message': 'Admin access granted'})
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user = authenticate_request()
        if not user:
            return jsonify({
                'error': 'Authentication required',
                'message': 'Please provide valid authentication credentials'
            }), 401
        
        # Check admin privileges
        user_data = user.get('data', {})
        if not user_data.get('is_admin', False):
            return jsonify({
                'error': 'Admin access required',
                'message': 'Insufficient privileges'
            }), 403
        
        request.user = user
        return f(*args, **kwargs)
    
    return decorated_function


class RateLimiter:
    """Simple rate limiting for API endpoints"""
    
    def __init__(self):
        self.requests = {}
        self.window_size = int(os.getenv('RATE_LIMIT_WINDOW', '60'))  # seconds
        self.max_requests = int(os.getenv('RATE_LIMIT_MAX', '100'))
    
    def is_allowed(self, identifier: str) -> bool:
        """Check if request is within rate limit"""
        now = datetime.utcnow()
        
        if identifier not in self.requests:
            self.requests[identifier] = []
        
        # Remove old requests outside window
        self.requests[identifier] = [
            req_time for req_time in self.requests[identifier]
            if now - req_time < timedelta(seconds=self.window_size)
        ]
        
        # Check if under limit
        if len(self.requests[identifier]) >= self.max_requests:
            return False
        
        # Add current request
        self.requests[identifier].append(now)
        return True


def rate_limit(identifier_func: Callable = None):
    """
    Rate limiting decorator
    
    Usage:
        @app.route('/api/data')
        @rate_limit(lambda: request.remote_addr)
        def get_data():
            return jsonify({'data': 'some data'})
    """
    limiter = RateLimiter()
    
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Default to IP address if no identifier function provided
            identifier = request.remote_addr
            if identifier_func:
                identifier = identifier_func()
            
            if not limiter.is_allowed(identifier):
                return jsonify({
                    'error': 'Rate limit exceeded',
                    'message': 'Too many requests. Please try again later.'
                }), 429
            
            return f(*args, **kwargs)
        
        return decorated_function
    return decorator
