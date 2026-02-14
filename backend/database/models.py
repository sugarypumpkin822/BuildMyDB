"""
Database models for the SQLGen application
Defines table structures and data access methods
"""

import uuid
import json
from datetime import datetime
from typing import Optional, List, Dict, Any
from dataclasses import dataclass, asdict
from .connection import get_db_connection

@dataclass
class User:
    """User model for authentication and session management"""
    id: str
    username: str
    email: str
    created_at: datetime
    last_login: Optional[datetime] = None
    is_active: bool = True
    preferences: Optional[Dict[str, Any]] = None
    
    def __post_init__(self):
        if not self.id:
            self.id = str(uuid.uuid4())
        if isinstance(self.created_at, str):
            self.created_at = datetime.fromisoformat(self.created_at.replace('Z', '+00:00'))
        if isinstance(self.last_login, str) and self.last_login:
            self.last_login = datetime.fromisoformat(self.last_login.replace('Z', '+00:00'))
        if isinstance(self.preferences, str):
            self.preferences = json.loads(self.preferences) if self.preferences else {}
    
    @classmethod
    def create(cls, username: str, email: str, preferences: Dict[str, Any] = None) -> 'User':
        """Create a new user"""
        user = cls(
            id=str(uuid.uuid4()),
            username=username,
            email=email,
            created_at=datetime.utcnow(),
            preferences=preferences or {}
        )
        user.save()
        return user
    
    def save(self):
        """Save user to database"""
        db = get_db_connection()
        
        query = """
        INSERT OR REPLACE INTO users 
        (id, username, email, created_at, last_login, is_active, preferences)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        
        db.execute_update(query, (
            self.id,
            self.username,
            self.email,
            self.created_at.isoformat(),
            self.last_login.isoformat() if self.last_login else None,
            self.is_active,
            json.dumps(self.preferences) if self.preferences else None
        ))
    
    @classmethod
    def find_by_id(cls, user_id: str) -> Optional['User']:
        """Find user by ID"""
        db = get_db_connection()
        result = db.execute_query("SELECT * FROM users WHERE id = ?", (user_id,))
        
        if result:
            row = result[0]
            return cls(**dict(row))
        return None
    
    @classmethod
    def find_by_username(cls, username: str) -> Optional['User']:
        """Find user by username"""
        db = get_db_connection()
        result = db.execute_query("SELECT * FROM users WHERE username = ?", (username,))
        
        if result:
            row = result[0]
            return cls(**dict(row))
        return None
    
    def update_last_login(self):
        """Update last login timestamp"""
        self.last_login = datetime.utcnow()
        self.save()


@dataclass
class Conversation:
    """Conversation model for chat sessions"""
    id: str
    user_id: str
    title: str
    created_at: datetime
    updated_at: datetime
    is_active: bool = True
    metadata: Optional[Dict[str, Any]] = None
    
    def __post_init__(self):
        if not self.id:
            self.id = str(uuid.uuid4())
        if isinstance(self.created_at, str):
            self.created_at = datetime.fromisoformat(self.created_at.replace('Z', '+00:00'))
        if isinstance(self.updated_at, str):
            self.updated_at = datetime.fromisoformat(self.updated_at.replace('Z', '+00:00'))
        if isinstance(self.metadata, str):
            self.metadata = json.loads(self.metadata) if self.metadata else {}
    
    @classmethod
    def create(cls, user_id: str, title: str, metadata: Dict[str, Any] = None) -> 'Conversation':
        """Create a new conversation"""
        now = datetime.utcnow()
        conversation = cls(
            id=str(uuid.uuid4()),
            user_id=user_id,
            title=title,
            created_at=now,
            updated_at=now,
            metadata=metadata or {}
        )
        conversation.save()
        return conversation
    
    def save(self):
        """Save conversation to database"""
        db = get_db_connection()
        
        query = """
        INSERT OR REPLACE INTO conversations 
        (id, user_id, title, created_at, updated_at, is_active, metadata)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        
        db.execute_update(query, (
            self.id,
            self.user_id,
            self.title,
            self.created_at.isoformat(),
            self.updated_at.isoformat(),
            self.is_active,
            json.dumps(self.metadata) if self.metadata else None
        ))
    
    @classmethod
    def find_by_id(cls, conversation_id: str) -> Optional['Conversation']:
        """Find conversation by ID"""
        db = get_db_connection()
        result = db.execute_query("SELECT * FROM conversations WHERE id = ?", (conversation_id,))
        
        if result:
            row = result[0]
            return cls(**dict(row))
        return None
    
    @classmethod
    def find_by_user(cls, user_id: str, limit: int = 50) -> List['Conversation']:
        """Find conversations by user ID"""
        db = get_db_connection()
        result = db.execute_query(
            "SELECT * FROM conversations WHERE user_id = ? AND is_active = 1 ORDER BY updated_at DESC LIMIT ?",
            (user_id, limit)
        )
        
        return [cls(**dict(row)) for row in result]
    
    def get_messages(self) -> List['Message']:
        """Get all messages in this conversation"""
        return Message.find_by_conversation(self.id)
    
    def update_timestamp(self):
        """Update the updated_at timestamp"""
        self.updated_at = datetime.utcnow()
        self.save()


@dataclass
class Message:
    """Message model for individual chat messages"""
    id: str
    conversation_id: str
    content: str
    role: str  # 'user', 'assistant', 'system'
    created_at: datetime
    tokens_used: Optional[int] = None
    model_used: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    
    def __post_init__(self):
        if not self.id:
            self.id = str(uuid.uuid4())
        if isinstance(self.created_at, str):
            self.created_at = datetime.fromisoformat(self.created_at.replace('Z', '+00:00'))
        if isinstance(self.metadata, str):
            self.metadata = json.loads(self.metadata) if self.metadata else {}
    
    @classmethod
    def create(cls, conversation_id: str, content: str, role: str, 
               tokens_used: int = None, model_used: str = None, 
               metadata: Dict[str, Any] = None) -> 'Message':
        """Create a new message"""
        message = cls(
            id=str(uuid.uuid4()),
            conversation_id=conversation_id,
            content=content,
            role=role,
            created_at=datetime.utcnow(),
            tokens_used=tokens_used,
            model_used=model_used,
            metadata=metadata or {}
        )
        message.save()
        return message
    
    def save(self):
        """Save message to database"""
        db = get_db_connection()
        
        query = """
        INSERT OR REPLACE INTO messages 
        (id, conversation_id, content, role, created_at, tokens_used, model_used, metadata)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """
        
        db.execute_update(query, (
            self.id,
            self.conversation_id,
            self.content,
            self.role,
            self.created_at.isoformat(),
            self.tokens_used,
            self.model_used,
            json.dumps(self.metadata) if self.metadata else None
        ))
    
    @classmethod
    def find_by_conversation(cls, conversation_id: str) -> List['Message']:
        """Find all messages in a conversation"""
        db = get_db_connection()
        result = db.execute_query(
            "SELECT * FROM messages WHERE conversation_id = ? ORDER BY created_at ASC",
            (conversation_id,)
        )
        
        return [cls(**dict(row)) for row in result]
    
    @classmethod
    def find_by_id(cls, message_id: str) -> Optional['Message']:
        """Find message by ID"""
        db = get_db_connection()
        result = db.execute_query("SELECT * FROM messages WHERE id = ?", (message_id,))
        
        if result:
            row = result[0]
            return cls(**dict(row))
        return None


@dataclass
class SQLQuery:
    """SQL Query model for storing generated queries and their metadata"""
    id: str
    user_id: str
    conversation_id: Optional[str]
    input_text: str
    generated_sql: str
    execution_status: str  # 'pending', 'success', 'error'
    execution_result: Optional[str] = None
    execution_time_ms: Optional[float] = None
    created_at: datetime = None
    model_used: str = 'sqlgen'
    confidence_score: Optional[float] = None
    metadata: Optional[Dict[str, Any]] = None
    
    def __post_init__(self):
        if not self.id:
            self.id = str(uuid.uuid4())
        if self.created_at is None:
            self.created_at = datetime.utcnow()
        if isinstance(self.created_at, str):
            self.created_at = datetime.fromisoformat(self.created_at.replace('Z', '+00:00'))
        if isinstance(self.metadata, str):
            self.metadata = json.loads(self.metadata) if self.metadata else {}
    
    @classmethod
    def create(cls, user_id: str, input_text: str, generated_sql: str,
               conversation_id: str = None, confidence_score: float = None,
               metadata: Dict[str, Any] = None) -> 'SQLQuery':
        """Create a new SQL query record"""
        query = cls(
            id=str(uuid.uuid4()),
            user_id=user_id,
            conversation_id=conversation_id,
            input_text=input_text,
            generated_sql=generated_sql,
            execution_status='pending',
            created_at=datetime.utcnow(),
            confidence_score=confidence_score,
            metadata=metadata or {}
        )
        query.save()
        return query
    
    def save(self):
        """Save SQL query to database"""
        db = get_db_connection()
        
        query = """
        INSERT OR REPLACE INTO sql_queries 
        (id, user_id, conversation_id, input_text, generated_sql, execution_status,
         execution_result, execution_time_ms, created_at, model_used, confidence_score, metadata)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        
        db.execute_update(query, (
            self.id,
            self.user_id,
            self.conversation_id,
            self.input_text,
            self.generated_sql,
            self.execution_status,
            self.execution_result,
            self.execution_time_ms,
            self.created_at.isoformat(),
            self.model_used,
            self.confidence_score,
            json.dumps(self.metadata) if self.metadata else None
        ))
    
    @classmethod
    def find_by_user(cls, user_id: str, limit: int = 100) -> List['SQLQuery']:
        """Find SQL queries by user ID"""
        db = get_db_connection()
        result = db.execute_query(
            "SELECT * FROM sql_queries WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
            (user_id, limit)
        )
        
        return [cls(**dict(row)) for row in result]
    
    def update_execution_result(self, status: str, result: str = None, execution_time: float = None):
        """Update execution results"""
        self.execution_status = status
        self.execution_result = result
        self.execution_time_ms = execution_time
        self.save()


@dataclass
class ModelUsage:
    """Model usage statistics and tracking"""
    id: str
    user_id: Optional[str]
    model_name: str
    tokens_used: int
    request_type: str  # 'chat', 'sql_generation', 'completion'
    response_time_ms: float
    success: bool
    created_at: datetime
    cost: Optional[float] = None
    metadata: Optional[Dict[str, Any]] = None
    
    def __post_init__(self):
        if not self.id:
            self.id = str(uuid.uuid4())
        if isinstance(self.created_at, str):
            self.created_at = datetime.fromisoformat(self.created_at.replace('Z', '+00:00'))
        if isinstance(self.metadata, str):
            self.metadata = json.loads(self.metadata) if self.metadata else {}
    
    @classmethod
    def record_usage(cls, model_name: str, tokens_used: int, request_type: str,
                     response_time_ms: float, success: bool, user_id: str = None,
                     cost: float = None, metadata: Dict[str, Any] = None) -> 'ModelUsage':
        """Record model usage"""
        usage = cls(
            id=str(uuid.uuid4()),
            user_id=user_id,
            model_name=model_name,
            tokens_used=tokens_used,
            request_type=request_type,
            response_time_ms=response_time_ms,
            success=success,
            created_at=datetime.utcnow(),
            cost=cost,
            metadata=metadata or {}
        )
        usage.save()
        return usage
    
    def save(self):
        """Save model usage to database"""
        db = get_db_connection()
        
        query = """
        INSERT INTO model_usage 
        (id, user_id, model_name, tokens_used, request_type, response_time_ms, 
         success, created_at, cost, metadata)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        
        db.execute_update(query, (
            self.id,
            self.user_id,
            self.model_name,
            self.tokens_used,
            self.request_type,
            self.response_time_ms,
            self.success,
            self.created_at.isoformat(),
            self.cost,
            json.dumps(self.metadata) if self.metadata else None
        ))
    
    @classmethod
    def get_usage_stats(cls, user_id: str = None, model_name: str = None, 
                       days: int = 30) -> Dict[str, Any]:
        """Get usage statistics"""
        db = get_db_connection()
        
        where_conditions = ["created_at >= datetime('now', '-{} days')".format(days)]
        params = []
        
        if user_id:
            where_conditions.append("user_id = ?")
            params.append(user_id)
        
        if model_name:
            where_conditions.append("model_name = ?")
            params.append(model_name)
        
        where_clause = " AND ".join(where_conditions)
        
        query = f"""
        SELECT 
            COUNT(*) as total_requests,
            SUM(tokens_used) as total_tokens,
            AVG(response_time_ms) as avg_response_time,
            SUM(CASE WHEN success = 1 THEN 1 ELSE 0 END) as successful_requests,
            SUM(cost) as total_cost
        FROM model_usage 
        WHERE {where_clause}
        """
        
        result = db.execute_query(query, tuple(params))
        
        if result:
            row = dict(result[0])
            row['success_rate'] = (row['successful_requests'] / row['total_requests'] * 100) if row['total_requests'] > 0 else 0
            return row
        
        return {
            'total_requests': 0,
            'total_tokens': 0,
            'avg_response_time': 0,
            'successful_requests': 0,
            'total_cost': 0,
            'success_rate': 0
        }
