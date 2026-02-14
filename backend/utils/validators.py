"""
Input validation utilities for AI SQL Database Application.

This module provides comprehensive validation for user inputs, SQL queries,
and other data to ensure security and proper formatting.
"""

import re
import logging
from typing import List, Dict, Any, Optional, Union, Tuple
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class ValidationLevel(Enum):
    """Validation strictness levels."""
    PERMISSIVE = "permissive"
    STANDARD = "standard"
    STRICT = "strict"


class SecurityLevel(Enum):
    """Security check levels."""
    BASIC = "basic"
    MODERATE = "moderate"
    HIGH = "high"


@dataclass
class ValidationResult:
    """Result of validation check."""
    is_valid: bool
    errors: List[str]
    warnings: List[str]
    sanitized_input: Optional[str] = None
    security_score: int = 0  # 0-100, higher is safer


class InputValidator:
    """
    Comprehensive input validator for SQL and user inputs.
    
    Provides validation at multiple security and strictness levels.
    """
    
    def __init__(self, 
                 validation_level: ValidationLevel = ValidationLevel.STANDARD,
                 security_level: SecurityLevel = SecurityLevel.MODERATE):
        """
        Initialize validator with specified levels.
        
        Args:
            validation_level: How strict to be with validation
            security_level: How thorough security checks should be
        """
        self.validation_level = validation_level
        self.security_level = security_level
        
        # Dangerous SQL patterns
        self.dangerous_patterns = [
            r'\bDROP\s+(?:TABLE|DATABASE|SCHEMA)\b',
            r'\bDELETE\s+FROM\s+\w+\s*(?:;|$)',  # DELETE without WHERE
            r'\bTRUNCATE\s+TABLE\b',
            r'\bALTER\s+TABLE\b.*\bDROP\b',
            r'\bEXEC\s*\(',
            r'\bEXECUTE\s*\(',
            r'\bSP_\w+',  # Stored procedures
            r'\bXP_\w+',  # Extended procedures
            r'--\s*[^\r\n]*',  # SQL comments (can hide malicious code)
            r'/\*.*?\*/',  # Block comments
            r'\bUNION\s+SELECT\b.*\bINTO\s+OUTFILE\b',  # File operations
            r'\bLOAD_FILE\s*\(',
            r'\bINTO\s+OUTFILE\b',
            r'\bINTO\s+DUMPFILE\b'
        ]
        
        # SQL injection patterns
        self.injection_patterns = [
            r"'\s*;\s*--",
            r"'\s*;\s*DROP",
            r"'\s*OR\s+'1'\s*=\s*'1",
            r"'\s*OR\s+1\s*=\s*1",
            r"'\s*UNION\s+SELECT",
            r"\bOR\s+1=1\b",
            r"\bAND\s+1=0\b",
            r"'\s*OR\s*'.*?'\s*=\s*'",
            r'"\s*OR\s*".*?"\s*=\s*"',
            r'\bHAVING\s+1=1\b',
            r'\bUNION\s+ALL\s+SELECT\b'
        ]
        
        # Allowed SQL keywords based on security level
        self.allowed_keywords = {
            SecurityLevel.BASIC: {
                'SELECT', 'FROM', 'WHERE', 'AND', 'OR', 'ORDER', 'BY', 'LIMIT',
                'GROUP', 'HAVING', 'AS', 'DISTINCT', 'COUNT', 'SUM', 'AVG', 'MAX', 'MIN'
            },
            SecurityLevel.MODERATE: {
                'SELECT', 'FROM', 'WHERE', 'AND', 'OR', 'ORDER', 'BY', 'LIMIT',
                'GROUP', 'HAVING', 'AS', 'DISTINCT', 'COUNT', 'SUM', 'AVG', 'MAX', 'MIN',
                'JOIN', 'INNER', 'LEFT', 'RIGHT', 'OUTER', 'ON', 'UNION', 'CASE', 'WHEN',
                'THEN', 'ELSE', 'END', 'IN', 'NOT', 'LIKE', 'BETWEEN', 'IS', 'NULL'
            },
            SecurityLevel.HIGH: {
                'SELECT', 'FROM', 'WHERE', 'AND', 'OR', 'ORDER', 'BY', 'LIMIT',
                'GROUP', 'HAVING', 'AS', 'DISTINCT', 'COUNT', 'SUM', 'AVG', 'MAX', 'MIN',
                'JOIN', 'INNER', 'LEFT', 'RIGHT', 'OUTER', 'ON', 'UNION', 'CASE', 'WHEN',
                'THEN', 'ELSE', 'END', 'IN', 'NOT', 'LIKE', 'BETWEEN', 'IS', 'NULL',
                'INSERT', 'INTO', 'VALUES', 'UPDATE', 'SET', 'CREATE', 'TABLE', 'INDEX'
            }
        }
    
    def validate_user_input(self, user_input: str) -> ValidationResult:
        """
        Validate user's natural language input.
        
        Args:
            user_input: User's input string
            
        Returns:
            ValidationResult object
        """
        errors = []
        warnings = []
        
        if not user_input or not user_input.strip():
            errors.append("Input cannot be empty")
            return ValidationResult(False, errors, warnings)
        
        input_text = user_input.strip()
        
        # Length validation
        if len(input_text) > 5000:
            errors.append("Input too long (maximum 5000 characters)")
        elif len(input_text) > 2000:
            warnings.append("Input is quite long, consider being more concise")
        
        # Check for potential injection attempts in natural language
        suspicious_patterns = [
            r'<script\b[^<]*(?:(?!<\/script>)<[^<]*)*<\/script>',
            r'javascript:',
            r'vbscript:',
            r'on\w+\s*=',
            r'expression\s*\(',
            r'@import',
            r'document\.',
            r'window\.',
            r'eval\s*\('
        ]
        
        for pattern in suspicious_patterns:
            if re.search(pattern, input_text, re.IGNORECASE):
                errors.append("Input contains potentially malicious content")
                break
        
        # Sanitize input
        sanitized = self._sanitize_user_input(input_text)
        
        # Calculate security score
        security_score = self._calculate_security_score(input_text, "user_input")
        
        is_valid = len(errors) == 0
        
        return ValidationResult(
            is_valid=is_valid,
            errors=errors,
            warnings=warnings,
            sanitized_input=sanitized,
            security_score=security_score
        )
    
    def validate_sql_query(self, query: str, allow_modifications: bool = False) -> ValidationResult:
        """
        Validate a SQL query for safety and correctness.
        
        Args:
            query: SQL query to validate
            allow_modifications: Whether to allow INSERT/UPDATE/DELETE operations
            
        Returns:
            ValidationResult object
        """
        errors = []
        warnings = []
        
        if not query or not query.strip():
            errors.append("SQL query cannot be empty")
            return ValidationResult(False, errors, warnings)
        
        query_clean = query.strip()
        query_upper = query_clean.upper()
        
        # Check for dangerous patterns
        for pattern in self.dangerous_patterns:
            if re.search(pattern, query_upper):
                errors.append(f"Query contains dangerous operation: {pattern}")
        
        # Check for SQL injection patterns
        for pattern in self.injection_patterns:
            if re.search(pattern, query, re.IGNORECASE):
                errors.append("Query contains potential SQL injection pattern")
        
        # Check against allowed keywords
        allowed_keywords = self.allowed_keywords[self.security_level]
        query_keywords = re.findall(r'\b[A-Z]{2,}\b', query_upper)
        
        for keyword in query_keywords:
            if keyword not in allowed_keywords and keyword not in ['AND', 'OR', 'NOT']:
                if self.security_level == SecurityLevel.HIGH:
                    errors.append(f"Keyword '{keyword}' not allowed at current security level")
                else:
                    warnings.append(f"Keyword '{keyword}' requires elevated permissions")
        
        # Check for modification operations
        modification_keywords = ['INSERT', 'UPDATE', 'DELETE', 'DROP', 'ALTER', 'TRUNCATE', 'CREATE']
        has_modifications = any(keyword in query_upper for keyword in modification_keywords)
        
        if has_modifications and not allow_modifications:
            errors.append("Modification operations not allowed")
        
        # Syntax validation
        syntax_valid, syntax_errors = self._validate_sql_syntax(query_clean)
        if not syntax_valid:
            errors.extend(syntax_errors)
        
        # Check query length
        if len(query_clean) > 10000:
            errors.append("Query too long (maximum 10000 characters)")
        elif len(query_clean) > 5000:
            warnings.append("Query is quite long")
        
        # Sanitize query
        sanitized = self._sanitize_sql_query(query_clean)
        
        # Calculate security score
        security_score = self._calculate_security_score(query_clean, "sql")
        
        is_valid = len(errors) == 0
        
        return ValidationResult(
            is_valid=is_valid,
            errors=errors,
            warnings=warnings,
            sanitized_input=sanitized,
            security_score=security_score
        )
    
    def is_safe_query(self, query: str) -> bool:
        """
        Quick check if a query is safe to execute.
        
        Args:
            query: SQL query to check
            
        Returns:
            True if query appears safe, False otherwise
        """
        if not query:
            return False
        
        result = self.validate_sql_query(query)
        return result.is_valid and result.security_score >= 70
    
    def _sanitize_user_input(self, text: str) -> str:
        """Sanitize user input text."""
        if not text:
            return ""
        
        # Remove HTML tags
        text = re.sub(r'<[^>]+>', '', text)
        
        # Remove script-like content
        text = re.sub(r'<script\b[^<]*(?:(?!<\/script>)<[^<]*)*<\/script>', '', text, flags=re.IGNORECASE)
        
        # Normalize whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove null bytes and control characters
        text = ''.join(char for char in text if ord(char) >= 32 or char in '\t\n\r')
        
        return text.strip()
    
    def _sanitize_sql_query(self, query: str) -> str:
        """Sanitize SQL query."""
        if not query:
            return ""
        
        # Remove comments (potential hiding place for malicious code)
        query = re.sub(r'--[^\r\n]*', '', query)
        query = re.sub(r'/\*.*?\*/', '', query, flags=re.DOTALL)
        
        # Normalize whitespace
        query = re.sub(r'\s+', ' ', query)
        
        # Remove multiple semicolons (prevent query chaining)
        query = re.sub(r';+', ';', query)
        
        return query.strip()
    
    def _validate_sql_syntax(self, query: str) -> Tuple[bool, List[str]]:
        """Validate basic SQL syntax."""
        errors = []
        
        # Check balanced parentheses
        paren_count = 0
        for char in query:
            if char == '(':
                paren_count += 1
            elif char == ')':
                paren_count -= 1
                if paren_count < 0:
                    errors.append("Unmatched closing parenthesis")
                    break
        
        if paren_count > 0:
            errors.append("Unmatched opening parenthesis")
        
        # Check balanced quotes
        in_single_quote = False
        in_double_quote = False
        escape_next = False
        
        for i, char in enumerate(query):
            if escape_next:
                escape_next = False
                continue
            
            if char == '\\':
                escape_next = True
                continue
            
            if char == "'" and not in_double_quote:
                in_single_quote = not in_single_quote
            elif char == '"' and not in_single_quote:
                in_double_quote = not in_double_quote
        
        if in_single_quote:
            errors.append("Unmatched single quote")
        if in_double_quote:
            errors.append("Unmatched double quote")
        
        return len(errors) == 0, errors
    
    def _calculate_security_score(self, text: str, input_type: str) -> int:
        """
        Calculate security score for input (0-100, higher is safer).
        
        Args:
            text: Input text to score
            input_type: Type of input ("sql", "user_input", etc.)
            
        Returns:
            Security score (0-100)
        """
        if not text:
            return 0
        
        score = 100
        text_upper = text.upper()
        
        # Deduct points for dangerous patterns
        for pattern in self.dangerous_patterns:
            if re.search(pattern, text_upper):
                score -= 25
        
        # Deduct points for injection patterns
        for pattern in self.injection_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                score -= 20
        
        # Deduct points for suspicious characters
        suspicious_chars = ['<', '>', '&', '"', "'"]
        for char in suspicious_chars:
            if char in text:
                score -= 5
        
        # Deduct points for excessive length
        if len(text) > 1000:
            score -= 10
        if len(text) > 5000:
            score -= 20
        
        # SQL-specific checks
        if input_type == "sql":
            # Multiple statements
            if text.count(';') > 1:
                score -= 15
            
            # Potentially risky keywords
            risky_keywords = ['UNION', 'EXEC', 'EXECUTE', 'SP_', 'XP_']
            for keyword in risky_keywords:
                if keyword in text_upper:
                    score -= 10
        
        return max(0, min(100, score))


def validate_sql_query(query: str, 
                      allow_modifications: bool = False,
                      security_level: SecurityLevel = SecurityLevel.MODERATE) -> ValidationResult:
    """
    Validate a SQL query.
    
    Args:
        query: SQL query to validate
        allow_modifications: Whether to allow INSERT/UPDATE/DELETE
        security_level: Security level for validation
        
    Returns:
        ValidationResult object
    """
    validator = InputValidator(security_level=security_level)
    return validator.validate_sql_query(query, allow_modifications)


def validate_user_input(user_input: str,
                       validation_level: ValidationLevel = ValidationLevel.STANDARD) -> ValidationResult:
    """
    Validate user's natural language input.
    
    Args:
        user_input: User input to validate
        validation_level: Validation strictness level
        
    Returns:
        ValidationResult object
    """
    validator = InputValidator(validation_level=validation_level)
    return validator.validate_user_input(user_input)


def sanitize_input(text: str, input_type: str = "general") -> str:
    """
    Sanitize input text for safe processing.
    
    Args:
        text: Text to sanitize
        input_type: Type of input ("sql", "user_input", "general")
        
    Returns:
        Sanitized text
    """
    if not text:
        return ""
    
    if input_type == "sql":
        validator = InputValidator()
        return validator._sanitize_sql_query(text)
    else:
        validator = InputValidator()
        return validator._sanitize_user_input(text)


def is_safe_query(query: str, allow_modifications: bool = False) -> bool:
    """
    Quick safety check for SQL queries.
    
    Args:
        query: SQL query to check
        allow_modifications: Whether modifications are allowed
        
    Returns:
        True if query is safe, False otherwise
    """
    result = validate_sql_query(query, allow_modifications)
    return result.is_valid and result.security_score >= 70


class DatabaseValidator:
    """Validator for database-specific operations."""
    
    def __init__(self, allowed_tables: Optional[List[str]] = None):
        """
        Initialize database validator.
        
        Args:
            allowed_tables: List of allowed table names
        """
        self.allowed_tables = set(allowed_tables) if allowed_tables else None
    
    def validate_table_name(self, table_name: str) -> ValidationResult:
        """
        Validate table name.
        
        Args:
            table_name: Name of table to validate
            
        Returns:
            ValidationResult object
        """
        errors = []
        warnings = []
        
        if not table_name:
            errors.append("Table name cannot be empty")
            return ValidationResult(False, errors, warnings)
        
        # Check format
        if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', table_name):
            errors.append("Invalid table name format (must start with letter/underscore, contain only alphanumeric/underscore)")
        
        # Check length
        if len(table_name) > 64:
            errors.append("Table name too long (maximum 64 characters)")
        
        # Check against allowed tables
        if self.allowed_tables and table_name.lower() not in {t.lower() for t in self.allowed_tables}:
            errors.append(f"Table '{table_name}' not in allowed tables list")
        
        # Check for reserved words
        reserved_words = {'USER', 'ORDER', 'GROUP', 'TABLE', 'INDEX', 'KEY', 'VALUE'}
        if table_name.upper() in reserved_words:
            warnings.append(f"Table name '{table_name}' is a reserved word")
        
        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            sanitized_input=table_name.lower(),
            security_score=90 if len(errors) == 0 else 30
        )
    
    def validate_column_name(self, column_name: str) -> ValidationResult:
        """
        Validate column name.
        
        Args:
            column_name: Name of column to validate
            
        Returns:
            ValidationResult object
        """
        errors = []
        warnings = []
        
        if not column_name:
            errors.append("Column name cannot be empty")
            return ValidationResult(False, errors, warnings)
        
        # Check format
        if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', column_name):
            errors.append("Invalid column name format")
        
        # Check length
        if len(column_name) > 64:
            errors.append("Column name too long (maximum 64 characters)")
        
        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            sanitized_input=column_name.lower(),
            security_score=95 if len(errors) == 0 else 40
        )


def validate_api_parameters(params: Dict[str, Any], 
                          required_params: List[str],
                          optional_params: Optional[List[str]] = None) -> ValidationResult:
    """
    Validate API parameters.
    
    Args:
        params: Parameters dictionary
        required_params: List of required parameter names
        optional_params: List of optional parameter names
        
    Returns:
        ValidationResult object
    """
    errors = []
    warnings = []
    optional_params = optional_params or []
    
    # Check required parameters
    for param in required_params:
        if param not in params:
            errors.append(f"Missing required parameter: {param}")
        elif params[param] is None:
            errors.append(f"Required parameter '{param}' cannot be null")
    
    # Check for unexpected parameters
    all_allowed = set(required_params + optional_params)
    for param in params:
        if param not in all_allowed:
            warnings.append(f"Unexpected parameter: {param}")
    
    # Validate parameter values
    sanitized_params = {}
    for param, value in params.items():
        if isinstance(value, str):
            sanitized_params[param] = sanitize_input(value)
        else:
            sanitized_params[param] = value
    
    return ValidationResult(
        is_valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        sanitized_input=sanitized_params,
        security_score=85 if len(errors) == 0 else 30
    )


def validate_json_data(data: Any, schema: Optional[Dict[str, Any]] = None) -> ValidationResult:
    """
    Validate JSON data structure.
    
    Args:
        data: JSON data to validate
        schema: Optional schema definition for validation
        
    Returns:
        ValidationResult object
    """
    errors = []
    warnings = []
    
    if data is None:
        errors.append("Data cannot be null")
        return ValidationResult(False, errors, warnings)
    
    # Basic type checking
    if not isinstance(data, (dict, list, str, int, float, bool)):
        errors.append("Invalid data type for JSON")
    
    # Schema validation if provided
    if schema and isinstance(data, dict):
        for field, field_type in schema.items():
            if field in data:
                if not isinstance(data[field], field_type):
                    errors.append(f"Field '{field}' must be of type {field_type.__name__}")
            else:
                warnings.append(f"Optional field '{field}' not provided")
    
    return ValidationResult(
        is_valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        security_score=80 if len(errors) == 0 else 50
    )


def create_validation_summary(results: List[ValidationResult]) -> Dict[str, Any]:
    """
    Create a summary of multiple validation results.
    
    Args:
        results: List of ValidationResult objects
        
    Returns:
        Summary dictionary
    """
    total_results = len(results)
    valid_results = sum(1 for r in results if r.is_valid)
    
    all_errors = []
    all_warnings = []
    security_scores = []
    
    for result in results:
        all_errors.extend(result.errors)
        all_warnings.extend(result.warnings)
        security_scores.append(result.security_score)
    
    avg_security_score = sum(security_scores) / len(security_scores) if security_scores else 0
    
    return {
        "total_validations": total_results,
        "valid_count": valid_results,
        "invalid_count": total_results - valid_results,
        "success_rate": (valid_results / total_results * 100) if total_results > 0 else 0,
        "total_errors": len(all_errors),
        "total_warnings": len(all_warnings),
        "average_security_score": round(avg_security_score, 2),
        "all_errors": all_errors,
        "all_warnings": all_warnings,
        "overall_valid": valid_results == total_results
    }
