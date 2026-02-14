"""
Database Service Module
Handles all database operations without authentication requirements.
"""

import logging
import sqlite3
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path
import json
from datetime import datetime

logger = logging.getLogger(__name__)


class DatabaseService:
    """Service class for database operations."""
    
    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or self._get_default_db_path()
        self.connection = None
        self._ensure_database_exists()
    
    def _get_default_db_path(self) -> str:
        """Get default database path."""
        current_dir = Path(__file__).parent.parent.parent
        db_dir = current_dir / "database"
        db_dir.mkdir(exist_ok=True)
        return str(db_dir / "app.db")
    
    def _ensure_database_exists(self):
        """Ensure database file exists and create if necessary."""
        try:
            db_path = Path(self.db_path)
            if not db_path.exists():
                db_path.parent.mkdir(parents=True, exist_ok=True)
                self._initialize_database()
        except Exception as e:
            logger.error(f"Failed to ensure database exists: {e}")
    
    def _initialize_database(self):
        """Initialize database with default schema."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Create default tables
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS users (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        username TEXT UNIQUE NOT NULL,
                        email TEXT UNIQUE NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS queries (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        natural_query TEXT NOT NULL,
                        generated_sql TEXT NOT NULL,
                        executed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        execution_time REAL,
                        status TEXT DEFAULT 'pending'
                    )
                """)
                
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS query_results (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        query_id INTEGER,
                        result_data TEXT,
                        row_count INTEGER,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (query_id) REFERENCES queries (id)
                    )
                """)
                
                conn.commit()
                logger.info("Database initialized successfully")
                
        except Exception as e:
            logger.error(f"Failed to initialize database: {e}")
            raise
    
    def get_connection(self) -> sqlite3.Connection:
        """Get database connection."""
        if self.connection is None or self._is_connection_closed():
            self.connection = sqlite3.connect(self.db_path, check_same_thread=False)
            self.connection.row_factory = sqlite3.Row  # Enable column access by name
        return self.connection
    
    def _is_connection_closed(self) -> bool:
        """Check if connection is closed."""
        try:
            self.connection.execute("SELECT 1")
            return False
        except:
            return True
    
    def execute_query(self, sql: str, params: Optional[tuple] = None) -> Dict[str, Any]:
        """
        Execute SQL query and return results.
        
        Args:
            sql: SQL query to execute
            params: Optional parameters for parameterized queries
            
        Returns:
            Dictionary containing query results and metadata
        """
        start_time = datetime.now()
        
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            if params:
                cursor.execute(sql, params)
            else:
                cursor.execute(sql)
            
            # Determine query type
            sql_lower = sql.lower().strip()
            is_select = sql_lower.startswith('select')
            
            if is_select:
                rows = cursor.fetchall()
                columns = [description[0] for description in cursor.description]
                data = [dict(zip(columns, row)) for row in rows]
                row_count = len(data)
            else:
                conn.commit()
                data = None
                row_count = cursor.rowcount
                columns = []
            
            execution_time = (datetime.now() - start_time).total_seconds()
            
            # Log successful query
            self._log_query(sql, execution_time, 'success', row_count)
            
            return {
                "success": True,
                "data": data,
                "columns": columns,
                "row_count": row_count,
                "execution_time": execution_time,
                "query_type": self._get_query_type(sql)
            }
            
        except Exception as e:
            execution_time = (datetime.now() - start_time).total_seconds()
            error_msg = str(e)
            
            # Log failed query
            self._log_query(sql, execution_time, 'error', 0, error_msg)
            
            logger.error(f"Query execution failed: {error_msg}")
            return {
                "success": False,
                "error": error_msg,
                "data": None,
                "columns": [],
                "row_count": 0,
                "execution_time": execution_time
            }
    
    def _get_query_type(self, sql: str) -> str:
        """Determine the type of SQL query."""
        sql_lower = sql.lower().strip()
        
        if sql_lower.startswith('select'):
            return 'SELECT'
        elif sql_lower.startswith('insert'):
            return 'INSERT'
        elif sql_lower.startswith('update'):
            return 'UPDATE'
        elif sql_lower.startswith('delete'):
            return 'DELETE'
        elif sql_lower.startswith('create'):
            return 'CREATE'
        elif sql_lower.startswith('drop'):
            return 'DROP'
        elif sql_lower.startswith('alter'):
            return 'ALTER'
        else:
            return 'OTHER'
    
    def _log_query(self, sql: str, execution_time: float, status: str, 
                  row_count: int, error_msg: Optional[str] = None):
        """Log query execution details."""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO queries (natural_query, generated_sql, execution_time, status)
                VALUES (?, ?, ?, ?)
            """, ('', sql, execution_time, status))
            
            query_id = cursor.lastrowid
            
            if status == 'success' and row_count > 0:
                cursor.execute("""
                    INSERT INTO query_results (query_id, result_data, row_count)
                    VALUES (?, ?, ?)
                """, (query_id, error_msg or 'Success', row_count))
            
            conn.commit()
            
        except Exception as e:
            logger.warning(f"Failed to log query: {e}")
    
    def get_table_schema(self, table_name: Optional[str] = None) -> Dict[str, Any]:
        """
        Get database schema information.
        
        Args:
            table_name: Optional specific table name
            
        Returns:
            Schema information for tables
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            if table_name:
                # Get specific table schema
                cursor.execute("PRAGMA table_info(?)", (table_name,))
                columns = cursor.fetchall()
                
                return {
                    "table": table_name,
                    "columns": [
                        {
                            "name": col[1],
                            "type": col[2],
                            "nullable": not col[3],
                            "default": col[4],
                            "primary_key": bool(col[5])
                        }
                        for col in columns
                    ]
                }
            else:
                # Get all tables
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                tables = cursor.fetchall()
                
                schema = {}
                for table in tables:
                    table_name = table[0]
                    cursor.execute(f"PRAGMA table_info({table_name})")
                    columns = cursor.fetchall()
                    
                    schema[table_name] = [
                        {
                            "name": col[1],
                            "type": col[2],
                            "nullable": not col[3],
                            "default": col[4],
                            "primary_key": bool(col[5])
                        }
                        for col in columns
                    ]
                
                return schema
                
        except Exception as e:
            logger.error(f"Failed to get schema: {e}")
            return {}
    
    def get_table_list(self) -> List[str]:
        """Get list of all tables in the database."""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = cursor.fetchall()
            
            return [table[0] for table in tables]
            
        except Exception as e:
            logger.error(f"Failed to get table list: {e}")
            return []
    
    def get_table_sample(self, table_name: str, limit: int = 5) -> Dict[str, Any]:
        """
        Get sample data from a table.
        
        Args:
            table_name: Name of the table
            limit: Number of sample rows
            
        Returns:
            Sample data from the table
        """
        try:
            sql = f"SELECT * FROM {table_name} LIMIT ?"
            return self.execute_query(sql, (limit,))
            
        except Exception as e:
            logger.error(f"Failed to get table sample: {e}")
            return {
                "success": False,
                "error": str(e),
                "data": None
            }
    
    def validate_query(self, sql: str) -> Dict[str, Any]:
        """
        Validate SQL query without executing it.
        
        Args:
            sql: SQL query to validate
            
        Returns:
            Validation results
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Use EXPLAIN to validate without executing
            cursor.execute(f"EXPLAIN {sql}")
            
            return {
                "valid": True,
                "message": "Query syntax is valid"
            }
            
        except Exception as e:
            return {
                "valid": False,
                "message": str(e)
            }
    
    def get_query_history(self, limit: int = 100) -> List[Dict[str, Any]]:
        """
        Get recent query history.
        
        Args:
            limit: Maximum number of queries to return
            
        Returns:
            List of recent queries
        """
        try:
            sql = """
                SELECT id, natural_query, generated_sql, executed_at, 
                       execution_time, status
                FROM queries 
                ORDER BY executed_at DESC 
                LIMIT ?
            """
            
            result = self.execute_query(sql, (limit,))
            return result.get("data", [])
            
        except Exception as e:
            logger.error(f"Failed to get query history: {e}")
            return []
    
    def backup_database(self, backup_path: Optional[str] = None) -> Dict[str, Any]:
        """
        Create database backup.
        
        Args:
            backup_path: Optional custom backup path
            
        Returns:
            Backup operation result
        """
        try:
            if not backup_path:
                backup_dir = Path(self.db_path).parent / "backup"
                backup_dir.mkdir(exist_ok=True)
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                backup_path = backup_dir / f"backup_{timestamp}.sql"
            
            source_conn = self.get_connection()
            
            with open(backup_path, 'w') as f:
                for line in source_conn.iterdump():
                    f.write(f"{line}\n")
            
            return {
                "success": True,
                "backup_path": str(backup_path),
                "message": "Database backed up successfully"
            }
            
        except Exception as e:
            logger.error(f"Backup failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def close_connection(self):
        """Close database connection."""
        if self.connection:
            try:
                self.connection.close()
                self.connection = None
                logger.info("Database connection closed")
            except Exception as e:
                logger.error(f"Failed to close connection: {e}")
    
    def __del__(self):
        """Destructor to ensure connection is closed."""
        self.close_connection()
