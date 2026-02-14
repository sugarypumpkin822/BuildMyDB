"""
AI Service Module
Handles AI model operations and SQL generation without authentication.
"""

import os
import json
import logging
from typing import Optional, Dict, Any, List
from pathlib import Path

logger = logging.getLogger(__name__)


class AIService:
    """Service class for AI model operations."""
    
    def __init__(self):
        self.model = None
        self.model_path = self._get_model_path()
        self.config = self._load_config()
        self.is_loaded = False
    
    def _get_model_path(self) -> Path:
        """Get the path to the sqlgen.bin model file."""
        # Look for sqlgen.bin in the ai-sql-database-app directory
        current_dir = Path(__file__).parent.parent.parent
        model_path = current_dir / "ai_models" / "sqlgen.bin"
        
        # If not found, try alternative locations
        if not model_path.exists():
            alt_paths = [
                current_dir / "sqlgen.bin",
                current_dir / "backend" / "models" / "sqlgen.bin",
                Path("./sqlgen.bin"),
                Path("./ai_models/sqlgen.bin")
            ]
            
            for path in alt_paths:
                if path.exists():
                    model_path = path
                    break
        
        return model_path
    
    def _load_config(self) -> Dict[str, Any]:
        """Load AI model configuration."""
        config_path = self.model_path.parent / "config.json"
        
        default_config = {
            "max_tokens": 512,
            "temperature": 0.1,
            "top_p": 0.9,
            "model_type": "sql_generation",
            "context_length": 2048
        }
        
        if config_path.exists():
            try:
                with open(config_path, 'r') as f:
                    config = json.load(f)
                    return {**default_config, **config}
            except Exception as e:
                logger.warning(f"Failed to load config: {e}. Using defaults.")
        
        return default_config
    
    def load_model(self) -> bool:
        """Load the AI model from sqlgen.bin."""
        try:
            if not self.model_path.exists():
                logger.error(f"Model file not found at {self.model_path}")
                return False
            
            # Mock model loading - replace with actual model loading logic
            # This would typically involve loading a TensorFlow, PyTorch, or ONNX model
            logger.info(f"Loading model from {self.model_path}")
            
            # For demonstration, we'll simulate loading
            self.model = {
                "path": str(self.model_path),
                "loaded": True,
                "config": self.config
            }
            
            self.is_loaded = True
            logger.info("Model loaded successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            return False
    
    def generate_sql(self, natural_query: str, schema_context: Optional[str] = None) -> Dict[str, Any]:
        """
        Generate SQL from natural language query.
        
        Args:
            natural_query: Natural language description of the query
            schema_context: Optional database schema context
            
        Returns:
            Dictionary containing generated SQL and metadata
        """
        if not self.is_loaded:
            if not self.load_model():
                return {
                    "success": False,
                    "error": "Model not available",
                    "sql": None
                }
        
        try:
            # Process the query
            processed_query = self._preprocess_query(natural_query)
            
            # Generate SQL (mock implementation)
            sql_result = self._generate_sql_internal(processed_query, schema_context)
            
            return {
                "success": True,
                "sql": sql_result["sql"],
                "confidence": sql_result["confidence"],
                "explanation": sql_result["explanation"],
                "warnings": sql_result.get("warnings", [])
            }
            
        except Exception as e:
            logger.error(f"SQL generation failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "sql": None
            }
    
    def _preprocess_query(self, query: str) -> str:
        """Preprocess the natural language query."""
        # Clean and normalize the query
        cleaned_query = query.strip()
        
        # Remove extra whitespace
        cleaned_query = ' '.join(cleaned_query.split())
        
        return cleaned_query
    
    def _generate_sql_internal(self, query: str, schema_context: Optional[str] = None) -> Dict[str, Any]:
        """
        Internal SQL generation logic.
        Replace this with actual model inference.
        """
        # Mock implementation - replace with actual model inference
        mock_responses = {
            "show all users": {
                "sql": "SELECT * FROM users;",
                "confidence": 0.95,
                "explanation": "Selects all columns from the users table"
            },
            "count users": {
                "sql": "SELECT COUNT(*) FROM users;",
                "confidence": 0.98,
                "explanation": "Counts total number of users"
            },
            "get user by id": {
                "sql": "SELECT * FROM users WHERE id = ?;",
                "confidence": 0.92,
                "explanation": "Selects user by ID parameter"
            }
        }
        
        # Find best match (simplified)
        query_lower = query.lower()
        for key, response in mock_responses.items():
            if key in query_lower:
                return response
        
        # Default response
        return {
            "sql": f"-- Generated from: {query}\nSELECT * FROM table_name;",
            "confidence": 0.7,
            "explanation": "Generic query generated - please review and modify as needed"
        }
    
    def validate_sql(self, sql: str) -> Dict[str, Any]:
        """
        Validate generated SQL for potential issues.
        
        Args:
            sql: SQL query to validate
            
        Returns:
            Validation results
        """
        issues = []
        
        # Basic SQL validation
        if not sql.strip():
            issues.append("Empty SQL query")
        
        if not sql.strip().endswith(';'):
            issues.append("SQL query should end with semicolon")
        
        # Check for common issues
        sql_lower = sql.lower()
        if 'drop' in sql_lower and 'table' in sql_lower:
            issues.append("Potentially dangerous DROP TABLE statement detected")
        
        if 'delete' in sql_lower and 'where' not in sql_lower:
            issues.append("DELETE without WHERE clause detected")
        
        return {
            "is_valid": len(issues) == 0,
            "issues": issues,
            "severity": "high" if any("dangerous" in issue for issue in issues) else "low"
        }
    
    def explain_sql(self, sql: str) -> str:
        """
        Generate explanation for SQL query.
        
        Args:
            sql: SQL query to explain
            
        Returns:
            Human-readable explanation
        """
        try:
            sql_lower = sql.lower().strip()
            
            # Basic SQL explanation
            if sql_lower.startswith('select'):
                return self._explain_select_query(sql)
            elif sql_lower.startswith('insert'):
                return "This query inserts new data into a table"
            elif sql_lower.startswith('update'):
                return "This query updates existing data in a table"
            elif sql_lower.startswith('delete'):
                return "This query deletes data from a table"
            else:
                return "This is a database query"
                
        except Exception as e:
            logger.error(f"Failed to explain SQL: {e}")
            return "Unable to generate explanation for this query"
    
    def _explain_select_query(self, sql: str) -> str:
        """Generate explanation for SELECT queries."""
        explanation_parts = []
        sql_lower = sql.lower()
        
        if '*' in sql:
            explanation_parts.append("Selects all columns")
        else:
            explanation_parts.append("Selects specific columns")
        
        if 'from' in sql_lower:
            from_index = sql_lower.find('from')
            from_part = sql[from_index:].split()[1]
            explanation_parts.append(f"from the {from_part} table")
        
        if 'where' in sql_lower:
            explanation_parts.append("with filtering conditions")
        
        if 'order by' in sql_lower:
            explanation_parts.append("sorted by specified columns")
        
        if 'limit' in sql_lower:
            explanation_parts.append("with result limit")
        
        return " ".join(explanation_parts) + "."
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the loaded model."""
        return {
            "is_loaded": self.is_loaded,
            "model_path": str(self.model_path),
            "model_exists": self.model_path.exists(),
            "config": self.config,
            "model_info": self.model if self.is_loaded else None
        }
    
    def unload_model(self) -> bool:
        """Unload the model to free memory."""
        try:
            self.model = None
            self.is_loaded = False
            logger.info("Model unloaded successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to unload model: {e}")
            return False
