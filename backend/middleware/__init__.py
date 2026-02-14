"""
Middleware package for AI SQL Database Application

This package contains middleware components for authentication and CORS handling.
"""

from .auth import AuthMiddleware, authenticate_request, require_auth
from .cors import CORSMiddleware, setup_cors

__all__ = [
    'AuthMiddleware',
    'authenticate_request', 
    'require_auth',
    'CORSMiddleware',
    'setup_cors'
]
