"""
Database package initialization
Provides database connection and model access
"""

from .connection import DatabaseConnection, get_db_connection
from .models import User, Conversation, Message, SQLQuery, ModelUsage
from .migrations import run_migrations, create_tables
from .utils import DatabaseUtils, QueryBuilder

__all__ = [
    'DatabaseConnection',
    'get_db_connection',
    'User',
    'Conversation', 
    'Message',
    'SQLQuery',
    'ModelUsage',
    'run_migrations',
    'create_tables',
    'DatabaseUtils',
    'QueryBuilder'
]

__version__ = '1.0.0'
