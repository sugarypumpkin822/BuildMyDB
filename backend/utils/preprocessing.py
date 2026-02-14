"""
Data preprocessing utilities for AI SQL generation.

This module handles preprocessing of user inputs, SQL queries, and AI responses
to ensure proper formatting and compatibility with the AI model.
"""

import re
import logging
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class QueryType(Enum):
    """Enum for different types of SQL queries."""
    SELECT = "SELECT"
    INSERT = "INSERT"
    UPDATE = "UPDATE"
    DELETE = "DELETE"
    CREATE = "CREATE"
    DROP = "DROP"
    ALTER = "ALTER"
    UNKNOWN = "UNKNOWN"


@dataclass
class ProcessedQuery:
    """Container for processed query information."""
    original: str
    cleaned: str
    tokens: List[str]
    query_type: QueryType
    tables: List[str]
    columns: List[str]
    has_conditions: bool
    estimated_complexity: int


class SQLPreprocessor:
    """
    Preprocessor for SQL queries and user inputs.
    
    Handles cleaning, tokenization, and analysis of SQL-related text.
    """
    
    def __init__(self):
        """Initialize the preprocessor with common patterns."""
        # SQL keywords and patterns
        self.sql_keywords = {
            'SELECT', 'FROM', 'WHERE', 'JOIN', 'INNER', 'LEFT', 'RIGHT', 'OUTER',
            'GROUP', 'BY', 'ORDER', 'HAVING', 'LIMIT', 'OFFSET', 'INSERT', 'INTO',
            'VALUES', 'UPDATE', 'SET', 'DELETE', 'CREATE', 'TABLE', 'DROP', 'ALTER',
            'ADD', 'COLUMN', 'INDEX', 'PRIMARY', 'KEY', 'FOREIGN', 'REFERENCES',
            'NOT', 'NULL', 'UNIQUE', 'DEFAULT', 'AUTO_INCREMENT', 'TIMESTAMP'
        }
        
        # Patterns for cleaning
        self.comment_pattern = re.compile(r'--.*?$|/\*.*?\*/', re.MULTILINE | re.DOTALL)
        self.whitespace_pattern = re.compile(r'\s+')
        self.table_pattern = re.compile(r'(?:FROM|JOIN|INTO|UPDATE)\s+([a-zA-Z_][a-zA-Z0-9_]*)', re.IGNORECASE)
        self.column_pattern = re.compile(r'SELECT\s+(.*?)\s+FROM', re.IGNORECASE | re.DOTALL)
    
    def clean_sql_query(self, query: str) -> str:
        """
        Clean and normalize a SQL query.
        
        Args:
            query: Raw SQL query string
            
        Returns:
            Cleaned and normalized query
        """
        if not query:
            return ""
        
        # Remove comments
        cleaned = self.comment_pattern.sub('', query)
        
        # Normalize whitespace
        cleaned = self.whitespace_pattern.sub(' ', cleaned)
        
        # Remove leading/trailing whitespace
        cleaned = cleaned.strip()
        
        # Ensure query ends with semicolon if it's a complete statement
        if cleaned and not cleaned.endswith(';') and self._is_complete_query(cleaned):
            cleaned += ';'
        
        return cleaned
    
    def tokenize_query(self, query: str) -> List[str]:
        """
        Tokenize a SQL query into meaningful tokens.
        
        Args:
            query: SQL query string
            
        Returns:
            List of tokens
        """
        if not query:
            return []
        
        # Clean the query first
        cleaned = self.clean_sql_query(query)
        
        # Split on common delimiters but preserve them
        tokens = re.findall(r'\w+|[(),;=<>!]+|\'[^\']*\'|"[^"]*"', cleaned)
        
        return [token.strip() for token in tokens if token.strip()]
    
    def detect_query_type(self, query: str) -> QueryType:
        """
        Detect the type of SQL query.
        
        Args:
            query: SQL query string
            
        Returns:
            QueryType enum value
        """
        if not query:
            return QueryType.UNKNOWN
        
        query_upper = query.strip().upper()
        
        if query_upper.startswith('SELECT'):
            return QueryType.SELECT
        elif query_upper.startswith('INSERT'):
            return QueryType.INSERT
        elif query_upper.startswith('UPDATE'):
            return QueryType.UPDATE
        elif query_upper.startswith('DELETE'):
            return QueryType.DELETE
        elif query_upper.startswith('CREATE'):
            return QueryType.CREATE
        elif query_upper.startswith('DROP'):
            return QueryType.DROP
        elif query_upper.startswith('ALTER'):
            return QueryType.ALTER
        else:
            return QueryType.UNKNOWN
    
    def extract_tables(self, query: str) -> List[str]:
        """
        Extract table names from a SQL query.
        
        Args:
            query: SQL query string
            
        Returns:
            List of table names
        """
        matches = self.table_pattern.findall(query)
        return list(set(matches))  # Remove duplicates
    
    def extract_columns(self, query: str) -> List[str]:
        """
        Extract column names from a SELECT query.
        
        Args:
            query: SQL query string
            
        Returns:
            List of column names
        """
        match = self.column_pattern.search(query)
        if not match:
            return []
        
        columns_str = match.group(1)
        
        # Handle SELECT *
        if '*' in columns_str:
            return ['*']
        
        # Split by comma and clean
        columns = [col.strip() for col in columns_str.split(',')]
        
        # Extract just the column names (remove aliases, functions, etc.)
        clean_columns = []
        for col in columns:
            # Remove AS aliases
            col = re.sub(r'\s+AS\s+\w+', '', col, flags=re.IGNORECASE)
            # Extract column name from function calls
            col_match = re.search(r'([a-zA-Z_][a-zA-Z0-9_]*)', col)
            if col_match:
                clean_columns.append(col_match.group(1))
        
        return clean_columns
    
    def estimate_complexity(self, query: str) -> int:
        """
        Estimate query complexity on a scale of 1-10.
        
        Args:
            query: SQL query string
            
        Returns:
            Complexity score (1-10)
        """
        if not query:
            return 1
        
        complexity = 1
        query_upper = query.upper()
        
        # Base complexity by query type
        if 'SELECT' in query_upper:
            complexity += 1
        if any(keyword in query_upper for keyword in ['JOIN', 'UNION', 'SUBQUERY']):
            complexity += 2
        if any(keyword in query_upper for keyword in ['GROUP BY', 'HAVING']):
            complexity += 2
        if 'ORDER BY' in query_upper:
            complexity += 1
        if any(keyword in query_upper for keyword in ['CASE', 'WHEN']):
            complexity += 2
        
        # Count number of conditions
        condition_count = len(re.findall(r'\bWHERE\b|\bAND\b|\bOR\b', query_upper))
        complexity += min(condition_count, 3)
        
        return min(complexity, 10)
    
    def process_query(self, query: str) -> ProcessedQuery:
        """
        Fully process a SQL query.
        
        Args:
            query: Raw SQL query string
            
        Returns:
            ProcessedQuery object with all analysis
        """
        cleaned = self.clean_sql_query(query)
        tokens = self.tokenize_query(cleaned)
        query_type = self.detect_query_type(cleaned)
        tables = self.extract_tables(cleaned)
        columns = self.extract_columns(cleaned)
        has_conditions = 'WHERE' in cleaned.upper()
        complexity = self.estimate_complexity(cleaned)
        
        return ProcessedQuery(
            original=query,
            cleaned=cleaned,
            tokens=tokens,
            query_type=query_type,
            tables=tables,
            columns=columns,
            has_conditions=has_conditions,
            estimated_complexity=complexity
        )
    
    def _is_complete_query(self, query: str) -> bool:
        """Check if a query appears to be complete."""
        query_upper = query.upper().strip()
        
        # Basic completeness check
        if not query_upper:
            return False
        
        # Check for basic SQL structure
        sql_starters = ['SELECT', 'INSERT', 'UPDATE', 'DELETE', 'CREATE', 'DROP', 'ALTER']
        
        return any(query_upper.startswith(starter) for starter in sql_starters)


def preprocess_user_input(user_input: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Preprocess user input for AI model consumption.
    
    Args:
        user_input: Raw user input string
        context: Optional context information (database schema, previous queries, etc.)
        
    Returns:
        Dictionary containing preprocessed input and metadata
    """
    if not user_input:
        return {
            "original": "",
            "processed": "",
            "tokens": [],
            "intent": "unknown",
            "requires_sql": False
        }
    
    # Clean and normalize input
    processed = user_input.strip()
    processed = re.sub(r'\s+', ' ', processed)  # Normalize whitespace
    
    # Determine if input requires SQL generation
    sql_indicators = [
        'select', 'show', 'find', 'get', 'list', 'count', 'sum', 'average',
        'max', 'min', 'group', 'order', 'filter', 'where', 'table', 'database'
    ]
    
    requires_sql = any(indicator in processed.lower() for indicator in sql_indicators)
    
    # Determine intent
    intent = "sql_generation" if requires_sql else "conversation"
    
    # Basic tokenization
    tokens = processed.split()
    
    result = {
        "original": user_input,
        "processed": processed,
        "tokens": tokens,
        "intent": intent,
        "requires_sql": requires_sql,
        "length": len(processed),
        "word_count": len(tokens)
    }
    
    # Add context if provided
    if context:
        result["context"] = context
    
    return result


def clean_sql_query(query: str) -> str:
    """
    Convenience function to clean a SQL query.
    
    Args:
        query: Raw SQL query
        
    Returns:
        Cleaned SQL query
    """
    preprocessor = SQLPreprocessor()
    return preprocessor.clean_sql_query(query)


def tokenize_query(query: str) -> List[str]:
    """
    Convenience function to tokenize a SQL query.
    
    Args:
        query: SQL query string
        
    Returns:
        List of tokens
    """
    preprocessor = SQLPreprocessor()
    return preprocessor.tokenize_query(query)


def format_ai_response(response: str, query_type: str = "sql") -> Dict[str, Any]:
    """
    Format AI model response for frontend consumption.
    
    Args:
        response: Raw response from AI model
        query_type: Type of query/response
        
    Returns:
        Formatted response dictionary
    """
    if not response:
        return {
            "success": False,
            "message": "Empty response from AI model",
            "sql": "",
            "explanation": ""
        }
    
    try:
        # Extract SQL from response if present
        sql_match = re.search(r'```sql\s*(.*?)\s*```', response, re.DOTALL | re.IGNORECASE)
        if sql_match:
            sql_query = sql_match.group(1).strip()
        else:
            # Try to find SQL without code blocks
            sql_query = _extract_sql_from_text(response)
        
        # Extract explanation (text outside SQL blocks)
        explanation = re.sub(r'```sql.*?```', '', response, flags=re.DOTALL | re.IGNORECASE).strip()
        
        # Clean up explanation
        explanation = re.sub(r'\n\s*\n', '\n\n', explanation)  # Normalize line breaks
        
        return {
            "success": True,
            "sql": sql_query,
            "explanation": explanation,
            "response_type": query_type,
            "formatted_at": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Failed to format AI response: {e}")
        return {
            "success": False,
            "message": f"Failed to format response: {str(e)}",
            "raw_response": response
        }


def _extract_sql_from_text(text: str) -> str:
    """
    Attempt to extract SQL query from plain text.
    
    Args:
        text: Text potentially containing SQL
        
    Returns:
        Extracted SQL query or empty string
    """
    # Look for lines that start with SQL keywords
    lines = text.split('\n')
    sql_lines = []
    
    for line in lines:
        line = line.strip()
        if line and any(line.upper().startswith(kw) for kw in ['SELECT', 'INSERT', 'UPDATE', 'DELETE', 'CREATE', 'DROP', 'ALTER']):
            sql_lines.append(line)
        elif sql_lines and line and not line.startswith('#') and not line.startswith('//'):
            # Continue collecting if we're in a SQL block
            sql_lines.append(line)
        elif sql_lines:
            # Stop collecting if we hit a clear break
            break
    
    return ' '.join(sql_lines)


def prepare_model_input(
    user_query: str,
    schema_info: Optional[Dict[str, Any]] = None,
    previous_context: Optional[List[str]] = None,
    max_length: int = 2048
) -> str:
    """
    Prepare input for the AI model by combining user query with context.
    
    Args:
        user_query: User's natural language query
        schema_info: Database schema information
        previous_context: Previous queries/responses for context
        max_length: Maximum length of prepared input
        
    Returns:
        Formatted input string for the AI model
    """
    parts = []
    
    # Add schema information if available
    if schema_info:
        schema_text = _format_schema_for_model(schema_info)
        if schema_text:
            parts.append(f"Database Schema:\n{schema_text}")
    
    # Add previous context if available
    if previous_context:
        context_text = _format_context_for_model(previous_context)
        if context_text:
            parts.append(f"Previous Context:\n{context_text}")
    
    # Add the main user query
    parts.append(f"User Query: {user_query}")
    parts.append("Generate SQL:")
    
    # Combine all parts
    full_input = '\n\n'.join(parts)
    
    # Truncate if too long
    if len(full_input) > max_length:
        # Prioritize user query and schema, trim context if needed
        essential = f"Database Schema:\n{_format_schema_for_model(schema_info) if schema_info else ''}\n\nUser Query: {user_query}\nGenerate SQL:"
        
        if len(essential) <= max_length:
            full_input = essential
        else:
            # Even essential parts are too long, truncate schema
            full_input = f"User Query: {user_query}\nGenerate SQL:"
    
    return full_input


def _format_schema_for_model(schema_info: Dict[str, Any]) -> str:
    """Format database schema information for model input."""
    if not schema_info:
        return ""
    
    parts = []
    
    # Format tables and columns
    if 'tables' in schema_info:
        for table_name, table_info in schema_info['tables'].items():
            table_desc = f"Table: {table_name}"
            
            if 'columns' in table_info:
                columns = []
                for col_name, col_info in table_info['columns'].items():
                    col_type = col_info.get('type', 'UNKNOWN')
                    col_desc = f"{col_name} ({col_type})"
                    
                    if col_info.get('primary_key'):
                        col_desc += " PRIMARY KEY"
                    if col_info.get('nullable', True) is False:
                        col_desc += " NOT NULL"
                    
                    columns.append(col_desc)
                
                table_desc += f"\nColumns: {', '.join(columns)}"
            
            parts.append(table_desc)
    
    return '\n\n'.join(parts)


def _format_context_for_model(context: List[str]) -> str:
    """Format previous context for model input."""
    if not context:
        return ""
    
    # Take only the most recent
