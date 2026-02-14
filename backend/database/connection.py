"""
Database connection management
Handles SQLite/PostgreSQL connections with connection pooling
"""

import sqlite3
import psycopg2
import psycopg2.pool
import logging
import threading
import os
from contextlib import contextmanager
from typing import Optional, Dict, Any, Union
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

class DatabaseConnection:
    """Database connection manager with support for SQLite and PostgreSQL"""
    
    def __init__(self, database_url: str):
        self.database_url = database_url
        self.db_type = self._detect_db_type(database_url)
        self.connection_pool = None
        self._local = threading.local()
        
        if self.db_type == 'postgresql':
            self._setup_postgres_pool()
    
    def _detect_db_type(self, database_url: str) -> str:
        """Detect database type from URL"""
        if database_url.startswith('sqlite'):
            return 'sqlite'
        elif database_url.startswith('postgresql') or database_url.startswith('postgres'):
            return 'postgresql'
        else:
            # Default to SQLite for simple paths
            return 'sqlite'
    
    def _setup_postgres_pool(self):
        """Setup PostgreSQL connection pool"""
        try:
            parsed = urlparse(self.database_url)
            pool_config = {
                'host': parsed.hostname,
                'port': parsed.port or 5432,
                'database': parsed.path.lstrip('/'),
                'user': parsed.username,
                'password': parsed.password,
                'minconn': 1,
                'maxconn': 20
            }
            
            self.connection_pool = psycopg2.pool.ThreadedConnectionPool(**pool_config)
            logger.info("PostgreSQL connection pool created successfully")
            
        except Exception as e:
            logger.error(f"Failed to create PostgreSQL pool: {str(e)}")
            raise
    
    def get_connection(self):
        """Get database connection"""
        if self.db_type == 'sqlite':
            return self._get_sqlite_connection()
        elif self.db_type == 'postgresql':
            return self._get_postgres_connection()
    
    def _get_sqlite_connection(self):
        """Get SQLite connection"""
        if not hasattr(self._local, 'connection') or self._local.connection is None:
            if self.database_url.startswith('sqlite:///'):
                db_path = self.database_url[10:]  # Remove 'sqlite:///'
            else:
                db_path = self.database_url
            
            # Create directory if it doesn't exist
            os.makedirs(os.path.dirname(db_path) if os.path.dirname(db_path) else '.', exist_ok=True)
            
            self._local.connection = sqlite3.connect(
                db_path,
                check_same_thread=False,
                timeout=30.0
            )
            self._local.connection.row_factory = sqlite3.Row
            # Enable foreign keys
            self._local.connection.execute('PRAGMA foreign_keys = ON')
            
        return self._local.connection
    
    def _get_postgres_connection(self):
        """Get PostgreSQL connection from pool"""
        if not hasattr(self._local, 'connection') or self._local.connection is None:
            self._local.connection = self.connection_pool.getconn()
            # Set autocommit to False for transaction control
            self._local.connection.autocommit = False
            
        return self._local.connection
    
    def return_connection(self, connection):
        """Return connection to pool (for PostgreSQL)"""
        if self.db_type == 'postgresql' and self.connection_pool:
            self.connection_pool.putconn(connection)
            if hasattr(self._local, 'connection'):
                self._local.connection = None
    
    def close_connection(self):
        """Close current thread's connection"""
        if hasattr(self._local, 'connection') and self._local.connection:
            if self.db_type == 'sqlite':
                self._local.connection.close()
            elif self.db_type == 'postgresql':
                self.return_connection(self._local.connection)
            self._local.connection = None
    
    def execute_query(self, query: str, params: tuple = None) -> list:
        """Execute SELECT query and return results"""
        connection = self.get_connection()
        cursor = connection.cursor()
        
        try:
            cursor.execute(query, params or ())
            
            if self.db_type == 'sqlite':
                return cursor.fetchall()
            else:
                # PostgreSQL - convert to dict-like objects
                columns = [desc[0] for desc in cursor.description]
                return [dict(zip(columns, row)) for row in cursor.fetchall()]
                
        except Exception as e:
            logger.error(f"Query execution failed: {str(e)}")
            raise
        finally:
            cursor.close()
    
    def execute_update(self, query: str, params: tuple = None) -> int:
        """Execute INSERT/UPDATE/DELETE query and return affected rows"""
        connection = self.get_connection()
        cursor = connection.cursor()
        
        try:
            cursor.execute(query, params or ())
            affected_rows = cursor.rowcount
            connection.commit()
            return affected_rows
            
        except Exception as e:
            connection.rollback()
            logger.error(f"Update execution failed: {str(e)}")
            raise
        finally:
            cursor.close()
    
    def execute_many(self, query: str, params_list: list) -> int:
        """Execute query with multiple parameter sets"""
        connection = self.get_connection()
        cursor = connection.cursor()
        
        try:
            cursor.executemany(query, params_list)
            affected_rows = cursor.rowcount
            connection.commit()
            return affected_rows
            
        except Exception as e:
            connection.rollback()
            logger.error(f"Batch execution failed: {str(e)}")
            raise
        finally:
            cursor.close()
    
    @contextmanager
    def transaction(self):
        """Context manager for database transactions"""
        connection = self.get_connection()
        cursor = connection.cursor()
        
        try:
            yield cursor
            connection.commit()
        except Exception as e:
            connection.rollback()
            logger.error(f"Transaction failed: {str(e)}")
            raise
        finally:
            cursor.close()
    
    def close_all_connections(self):
        """Close all connections and pool"""
        self.close_connection()
        
        if self.db_type == 'postgresql' and self.connection_pool:
            self.connection_pool.closeall()
            logger.info("PostgreSQL connection pool closed")


# Global database connection instance
_db_connection: Optional[DatabaseConnection] = None

def initialize_database(database_url: str):
    """Initialize global database connection"""
    global _db_connection
    _db_connection = DatabaseConnection(database_url)
    logger.info(f"Database initialized with {_db_connection.db_type}")

def get_db_connection() -> DatabaseConnection:
    """Get global database connection"""
    if _db_connection is None:
        raise RuntimeError("Database not initialized. Call initialize_database() first.")
    return _db_connection

def close_database():
    """Close global database connection"""
    global _db_connection
    if _db_connection:
        _db_connection.close_all_connections()
        _db_connection = None
        logger.info("Database connection closed")
