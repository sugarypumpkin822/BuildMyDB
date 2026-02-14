"""
Chat Service Module
Handles AI chat interactions and conversation management without authentication.
"""

import logging
import json
from typing import Dict, Any, List, Optional
from datetime import datetime
import uuid

from .ai_service import AIService
from .database_service import DatabaseService

logger = logging.getLogger(__name__)


class ChatService:
    """Service class for handling AI chat interactions."""
    
    def __init__(self):
        self.ai_service = AIService()
        self.db_service = DatabaseService()
        self.conversations = {}  # In-memory conversation storage
        self.default_context = self._load_default_context()
    
    def _load_default_context(self) -> str:
        """Load default context for AI conversations."""
        return """
        You are an AI assistant specialized in SQL database queries. You can help users:
        1. Convert natural language to SQL queries
        2. Explain SQL queries in plain English
        3. Validate SQL syntax and logic
        4. Provide database schema information
        5. Suggest query optimizations
        
        Always provide clear, accurate, and helpful responses.
        """
    
    def create_conversation(self, conversation_id: Optional[str] = None) -> str:
        """
        Create a new conversation session.
        
        Args:
            conversation_id: Optional custom conversation ID
            
        Returns:
            Conversation ID
        """
        if not conversation_id:
            conversation_id = str(uuid.uuid4())
        
        self.conversations[conversation_id] = {
            "id": conversation_id,
            "created_at": datetime.now().isoformat(),
            "messages": [],
            "context": self.default_context,
            "metadata": {
                "query_count": 0,
                "successful_queries": 0,
                "failed_queries": 0
            }
        }
        
        logger.info(f"Created conversation: {conversation_id}")
        return conversation_id
    
    def get_conversation(self, conversation_id: str) -> Optional[Dict[str, Any]]:
        """Get conversation by ID."""
        return self.conversations.get(conversation_id)
    
    def add_message(self, conversation_id: str, role: str, content: str, 
                   metadata: Optional[Dict[str, Any]] = None) -> bool:
        """
        Add message to conversation.
        
        Args:
            conversation_id: Conversation ID
            role: Message role ('user', 'assistant', 'system')
            content: Message content
            metadata: Optional metadata
            
        Returns:
            Success status
        """
        if conversation_id not in self.conversations:
            logger.warning(f"Conversation {conversation_id} not found")
            return False
        
        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
            "metadata": metadata or {}
        }
        
        self.conversations[conversation_id]["messages"].append(message)
        return True
    
    def process_chat_message(self, conversation_id: str, message: str, 
                           context_type: str = "general") -> Dict[str, Any]:
        """
        Process a chat message and generate response.
        
        Args:
            conversation_id: Conversation ID
            message: User message
            context_type: Type of context ('general', 'sql_generation', 'explain')
            
        Returns:
            Chat response with generated content
        """
        try:
            # Ensure conversation exists
            if conversation_id not in self.conversations:
                conversation_id = self.create_conversation(conversation_id)
            
            # Add user message
            self.add_message(conversation_id, "user", message)
            
            # Process based on context type
            if context_type == "sql_generation":
                response = self._handle_sql_generation(conversation_id, message)
            elif context_type == "explain":
                response = self._handle_sql_explanation(conversation_id, message)
            elif context_type == "schema":
                response = self._handle_schema_request(conversation_id, message)
            else:
                response = self._handle_general_chat(conversation_id, message)
            
            # Add assistant response
            self.add_message(conversation_id, "assistant", response["content"], response.get("metadata"))
            
            # Update conversation metadata
            self._update_conversation_stats(conversation_id, response.get("success", True))
            
            return {
                "conversation_id": conversation_id,
                "response": response,
                "message_count": len(self.conversations[conversation_id]["messages"])
            }
            
        except Exception as e:
            logger.error(f"Failed to process chat message: {e}")
            return {
                "conversation_id": conversation_id,
                "response": {
                    "content": "I apologize, but I encountered an error processing your message. Please try again.",
                    "type": "error",
                    "success": False
                }
            }
    
    def _handle_sql_generation(self, conversation_id: str, message: str) -> Dict[str, Any]:
        """Handle SQL generation requests."""
        try:
            # Get database schema for context
            schema = self.db_service.get_table_schema()
            schema_context = self._format_schema_for_ai(schema)
            
            # Generate SQL using AI service
            result = self.ai_service.generate_sql(message, schema_context)
            
            if result["success"]:
                # Validate the generated SQL
                validation = self.db_service.validate_query(result["sql"])
                
                response_content = f"Here's the SQL query for your request:\n\n```sql\n{result['sql']}\n```"
                
                if result.get("explanation"):
                    response_content += f"\n\n**Explanation:** {result['explanation']}"
                
                if not validation["valid"]:
                    response_content += f"\n\n⚠️ **Warning:** {validation['message']}"
                
                if result.get("warnings"):
                    for warning in result["warnings"]:
                        response_content += f"\n\n⚠️ **Warning:** {warning}"
                
                return {
                    "content": response_content,
                    "type": "sql_generation",
                    "success": True,
                    "metadata": {
                        "sql": result["sql"],
                        "confidence": result.get("confidence"),
                        "validation": validation
                    }
                }
            else:
                return {
                    "content": f"I couldn't generate SQL for your request. Error: {result.get('error', 'Unknown error')}",
                    "type": "error",
                    "success": False
                }
                
        except Exception as e:
            logger.error(f"SQL generation failed: {e}")
            return {
                "content": "I encountered an error while generating SQL. Please try rephrasing your request.",
                "type": "error",
                "success": False
            }
    
    def _handle_sql_explanation(self, conversation_id: str, message: str) -> Dict[str, Any]:
        """Handle SQL explanation requests."""
        try:
            # Extract SQL from message if it contains code blocks
            sql_query = self._extract_sql_from_message(message)
            
            if not sql_query:
                return {
                    "content": "I don't see any SQL query in your message. Please provide the SQL query you'd like me to explain.",
                    "type": "error",
                    "success": False
                }
            
            # Get explanation from AI service
            result = self.ai_service.explain_sql(sql_query)
            
            if result["success"]:
                response_content = f"**SQL Query Explanation:**\n\n{result['explanation']}"
                
                if result.get("breakdown"):
                    response_content += f"\n\n**Step-by-step breakdown:**\n{result['breakdown']}"
                
                if result.get("performance_notes"):
                    response_content += f"\n\n**Performance Notes:** {result['performance_notes']}"
                
                return {
                    "content": response_content,
                    "type": "sql_explanation",
                    "success": True,
                    "metadata": {
                        "sql": sql_query,
                        "complexity": result.get("complexity")
                    }
                }
            else:
                return {
                    "content": f"I couldn't explain the SQL query. Error: {result.get('error', 'Unknown error')}",
                    "type": "error",
                    "success": False
                }
                
        except Exception as e:
            logger.error(f"SQL explanation failed: {e}")
            return {
                "content": "I encountered an error while explaining the SQL query. Please try again.",
                "type": "error",
                "success": False
            }
    
    def _handle_schema_request(self, conversation_id: str, message: str) -> Dict[str, Any]:
        """Handle database schema information requests."""
        try:
            # Determine what schema information is requested
            schema_type = self._determine_schema_request_type(message)
            
            if schema_type == "full":
                schema = self.db_service.get_table_schema()
                formatted_schema = self._format_schema_for_display(schema)
                
                response_content = "**Database Schema:**\n\n" + formatted_schema
                
            elif schema_type == "tables":
                tables = self.db_service.get_table_names()
                response_content = f"**Available Tables:** {', '.join(tables)}"
                
            elif schema_type == "columns":
                # Try to extract table name from message
                table_name = self._extract_table_name_from_message(message)
                if table_name:
                    columns = self.db_service.get_table_columns(table_name)
                    if columns:
                        formatted_columns = self._format_columns_for_display(table_name, columns)
                        response_content = f"**Columns for table '{table_name}':**\n\n{formatted_columns}"
                    else:
                        response_content = f"Table '{table_name}' not found in the database."
                else:
                    response_content = "Please specify which table's columns you'd like to see."
            else:
                response_content = "I can help you with database schema information. You can ask for:\n- Full schema\n- List of tables\n- Columns for a specific table"
            
            return {
                "content": response_content,
                "type": "schema_info",
                "success": True,
                "metadata": {"schema_type": schema_type}
            }
            
        except Exception as e:
            logger.error(f"Schema request failed: {e}")
            return {
                "content": "I encountered an error retrieving schema information. Please try again.",
                "type": "error",
                "success": False
            }
    
    def _handle_general_chat(self, conversation_id: str, message: str) -> Dict[str, Any]:
        """Handle general chat interactions."""
        try:
            # Get conversation history for context
            conversation = self.conversations[conversation_id]
            messages = conversation["messages"]
            
            # Build context for AI
            context = self._build_conversation_context(messages)
            
            # Generate response using AI service
            result = self.ai_service.generate_response(message, context)
            
            if result["success"]:
                return {
                    "content": result["response"],
                    "type": "general",
                    "success": True,
                    "metadata": {
                        "confidence": result.get("confidence"),
                        "context_length": len(context)
                    }
                }
            else:
                return {
                    "content": "I apologize, but I couldn't generate a proper response. Please try rephrasing your question.",
                    "type": "error",
                    "success": False
                }
                
        except Exception as e:
            logger.error(f"General chat failed: {e}")
            return {
                "content": "I encountered an error. Please try again.",
                "type": "error",
                "success": False
            }
    
    def _extract_sql_from_message(self, message: str) -> Optional[str]:
        """Extract SQL query from message text."""
        # Look for SQL in code blocks
        if "```sql" in message.lower():
            parts = message.lower().split("```sql")
            if len(parts) > 1:
                sql_part = parts[1].split("```")[0]
                return sql_part.strip()
        
        # Look for SQL in backticks
        if "`" in message:
            parts = message.split("`")
            for part in parts:
                if any(keyword in part.lower() for keyword in ["select", "insert", "update", "delete", "create", "alter"]):
                    return part.strip()
        
        # Check if entire message looks like SQL
        sql_keywords = ["select", "from", "where", "insert", "update", "delete", "create", "alter"]
        if any(keyword in message.lower() for keyword in sql_keywords):
            return message.strip()
        
        return None
    
    def _determine_schema_request_type(self, message: str) -> str:
        """Determine what type of schema information is requested."""
        message_lower = message.lower()
        
        if any(phrase in message_lower for phrase in ["full schema", "entire schema", "all tables", "database structure"]):
            return "full"
        elif any(phrase in message_lower for phrase in ["table names", "what tables", "list tables", "show tables"]):
            return "tables"
        elif any(phrase in message_lower for phrase in ["columns", "fields", "attributes"]):
            return "columns"
        else:
            return "general"
    
    def _extract_table_name_from_message(self, message: str) -> Optional[str]:
        """Extract table name from user message."""
        # Simple extraction - look for table name after common phrases
        message_lower = message.lower()
        patterns = [
            "table ",
            "from ",
            "in ",
            "for ",
            "of "
        ]
        
        for pattern in patterns:
            if pattern in message_lower:
                parts = message_lower.split(pattern)
                if len(parts) > 1:
                    # Get the word after the pattern
                    next_part = parts[1].split()[0] if parts[1].split() else ""
                    # Remove common punctuation
                    table_name = next_part.strip(".,!?;:\"'")
                    if table_name:
                        return table_name
        
        return None
    
    def _format_schema_for_ai(self, schema: Dict[str, Any]) -> str:
        """Format database schema for AI context."""
        if not schema:
            return "No schema information available."
        
        formatted = "Available tables and columns:\n\n"
        
        for table_name, table_info in schema.items():
            formatted += f"Table: {table_name}\n"
            if "columns" in table_info:
                for column in table_info["columns"]:
                    col_name = column.get("name", "unknown")
                    col_type = column.get("type", "unknown")
                    nullable = " (nullable)" if column.get("nullable") else " (not null)"
                    primary_key = " [PRIMARY KEY]" if column.get("primary_key") else ""
                    formatted += f"  - {col_name}: {col_type}{nullable}{primary_key}\n"
            formatted += "\n"
        
        return formatted
    
    def _format_schema_for_display(self, schema: Dict[str, Any]) -> str:
        """Format database schema for user display."""
        if not schema:
            return "No schema information available."
        
        formatted = ""
        
        for table_name, table_info in schema.items():
            formatted += f"### {table_name}\n\n"
            
            if "columns" in table_info:
                formatted += "| Column | Type | Nullable | Key |\n"
                formatted += "|--------|------|----------|-----|\n"
                
                for column in table_info["columns"]:
                    col_name = column.get("name", "unknown")
                    col_type = column.get("type", "unknown")
                    nullable = "Yes" if column.get("nullable") else "No"
                    key = "PK" if column.get("primary_key") else ""
                    formatted += f"| {col_name} | {col_type} | {nullable} | {key} |\n"
            
            formatted += "\n"
        
        return formatted
    
    def _format_columns_for_display(self, table_name: str, columns: List[Dict[str, Any]]) -> str:
        """Format table columns for user display."""
        if not columns:
            return "No columns found."
        
        formatted = "| Column | Type | Nullable | Key |\n"
        formatted += "|--------|------|----------|-----|\n"
        
        for column in columns:
            col_name = column.get("name", "unknown")
            col_type = column.get("type", "unknown")
            nullable = "Yes" if column.get("nullable") else "No"
            key = "PK" if column.get("primary_key") else ""
            formatted += f"| {col_name} | {col_type} | {nullable} | {key} |\n"
        
        return formatted
    
    def _build_conversation_context(self, messages: List[Dict[str, Any]]) -> str:
        """Build conversation context from message history."""
        if not messages:
            return self.default_context
        
        context = self.default_context + "\n\nConversation history:\n"
        
        # Include last 10 messages for context
        recent_messages = messages[-10:]
        
        for msg in recent_messages:
            role = msg.get("role", "unknown")
            content = msg.get("content", "")
            # Truncate very long messages
            if len(content) > 500:
                content = content[:500] + "..."
            context += f"\n{role.title()}: {content}"
        
        return context
    
    def _update_conversation_stats(self, conversation_id: str, success: bool) -> None:
        """Update conversation statistics."""
        if conversation_id in self.conversations:
            metadata = self.conversations[conversation_id]["metadata"]
            metadata["query_count"] += 1
            
            if success:
                metadata["successful_queries"] += 1
            else:
                metadata["failed_queries"] += 1
    
    def get_conversation_history(self, conversation_id: str, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Get conversation message history.
        
        Args:
            conversation_id: Conversation ID
            limit: Optional limit on number of messages
            
        Returns:
            List of messages
        """
        if conversation_id not in self.conversations:
            return []
        
        messages = self.conversations[conversation_id]["messages"]
        
        if limit:
            return messages[-limit:]
        
        return messages
    
    def delete_conversation(self, conversation_id: str) -> bool:
        """
        Delete a conversation.
        
        Args:
            conversation_id: Conversation ID
            
        Returns:
            Success status
        """
        if conversation_id in self.conversations:
            del self.conversations[conversation_id]
            logger.info(f"Deleted conversation: {conversation_id}")
            return True
        
        return False
    
    def get_conversation_stats(self, conversation_id: str) -> Optional[Dict[str, Any]]:
        """Get conversation statistics."""
        if conversation_id not in self.conversations:
            return None
        
        conversation = self.conversations[conversation_id]
        metadata = conversation["metadata"]
        
        return {
            "conversation_id": conversation_id,
            "created_at": conversation["created_at"],
            "message_count": len(conversation["messages"]),
            "query_count": metadata["query_count"],
            "successful_queries": metadata["successful_queries"],
            "failed_queries": metadata["failed_queries"],
            "success_rate": (
                metadata["successful_queries"] / metadata["query_count"] 
                if metadata["query_count"] > 0 else 0
            )
        }
    
    def list_conversations(self) -> List[Dict[str, Any]]:
        """List all active conversations with basic info."""
        conversations = []
        
        for conv_id, conv_data in self.conversations.items():
            conversations.append({
                "id": conv_id,
                "created_at": conv_data["created_at"],
                "message_count": len(conv_data["messages"]),
                "last_activity": (
                    conv_data["messages"][-1]["timestamp"] 
                    if conv_data["messages"] else conv_data["created_at"]
                )
            })
        
        # Sort by last activity (most recent first)
        conversations.sort(key=lambda x: x["last_activity"], reverse=True)
        return conversations
    
    def update_conversation_context(self, conversation_id: str, new_context: str) -> bool:
        """
        Update conversation context.
        
        Args:
            conversation_id: Conversation ID
            new_context: New context string
            
        Returns:
            Success status
        """
        if conversation_id not in self.conversations:
            return False
        
        self.conversations[conversation_id]["context"] = new_context
        logger.info(f"Updated context for conversation: {conversation_id}")
        return True
    
    def execute_sql_with_chat(self, conversation_id: str, sql_query: str, 
                             explain_results: bool = True) -> Dict[str, Any]:
        """
        Execute SQL query and provide chat-friendly response.
        
        Args:
            conversation_id: Conversation ID
            sql_query: SQL query to execute
            explain_results: Whether to include result explanation
            
        Returns:
            Execution results with chat response
        """
        try:
            # Execute the query
            result = self.db_service.execute_query(sql_query)
            
            if result["success"]:
                # Format results for chat
                response_content = f"**Query executed successfully!**\n\n"
                
                if result.get("data"):
                    row_count = len(result["data"])
                    response_content += f"**Results:** {row_count} row(s) returned\n\n"
                    
                    # Show preview of results (first 5 rows)
                    if row_count > 0:
                        preview_data = result["data"][:5]
                        formatted_preview = self._format_results_for_display(preview_data)
                        response_content += f"**Preview:**\n{formatted_preview}"
                        
                        if row_count > 5:
                            response_content += f"\n\n*Showing first 5 of {row_count} rows*"
                
                if explain_results and result.get("data"):
                    # Generate explanation of results
                    explanation = self.ai_service.explain_query_results(sql_query, result["data"])
                    if explanation.get("success"):
                        response_content += f"\n\n**Analysis:** {explanation['explanation']}"
                
                # Add query to conversation
                self.add_message(conversation_id, "user", f"Execute: {sql_query}")
                self.add_message(conversation_id, "assistant", response_content)
                
                return {
                    "conversation_id": conversation_id,
                    "response": {
                        "content": response_content,
                        "type": "sql_execution",
                        "success": True,
                        "metadata": {
                            "sql": sql_query,
                            "row_count": len(result.get("data", [])),
                            "execution_time": result.get("execution_time")
                        }
                    },
                    "data": result["data"]
                }
            else:
                error_message = f"**Query failed:** {result.get('error', 'Unknown error')}"
                
                self.add_message(conversation_id, "user", f"Execute: {sql_query}")
                self.add_message(conversation_id, "assistant", error_message)
                
                return {
                    "conversation_id": conversation_id,
                    "response": {
                        "content": error_message,
                        "type": "error",
                        "success": False
                    }
                }
                
        except Exception as e:
            logger.error(f"SQL execution with chat failed: {e}")
            error_message = "I encountered an error while executing the query."
            
            return {
                "conversation_id": conversation_id,
                "response": {
                    "content": error_message,
                    "type": "error",
                    "success": False
                }
            }
    
    def _format_results_for_display(self, data: List[Dict[str, Any]]) -> str:
        """Format query results for chat display."""
        if not data:
            return "No data returned."
        
        # Get column names from first row
        columns = list(data[0].keys())
        
        # Create markdown table
        formatted = "| " + " | ".join(columns) + " |\n"
        formatted += "|" + "|".join([" --- " for _ in columns]) + "|\n"
        
        for row in data:
            formatted_row = []
            for col in columns:
                value = row.get(col, "")
                # Handle None values and convert to string
                if value is None:
                    value = "NULL"
                else:
                    value = str(value)
                # Truncate long values
                if len(value) > 50:
                    value = value[:47] + "..."
                formatted_row.append(value)
            formatted += "| " + " | ".join(formatted_row) + " |\n"
        
        return formatted
    
    def get_chat_suggestions(self, conversation_id: str) -> List[str]:
        """
        Get suggested next questions based on conversation context.
        
        Args:
            conversation_id: Conversation ID
            
        Returns:
            List of suggested questions
        """
        if conversation_id not in self.conversations:
            return self._get_default_suggestions()
        
        conversation = self.conversations[conversation_id]
        messages = conversation["messages"]
        
        if not messages:
            return self._get_default_suggestions()
        
        # Analyze recent messages to suggest relevant follow-ups
        last_message = messages[-1]
        
        if last_message.get("metadata", {}).get("sql"):
            return [
                "Can you explain this query step by step?",
                "How can I optimize this query?",
                "What are the performance implications?",
                "Can you modify this query to include additional filters?"
            ]
        elif "schema" in last_message.get("type", ""):
            return [
                "Show me a sample query for this table",
                "What are the relationships between these tables?",
                "Generate a query to find specific data",
                "Explain the purpose of each column"
            ]
        else:
            return self._get_default_suggestions()
    
    def _get_default_suggestions(self) -> List[str]:
        """Get default chat suggestions."""
        return [
            "Show me the database schema",
            "Generate a SQL query to find...",
            "Explain this SQL query",
            "What tables are available?",
            "Help me optimize a query"
        ]
    
    def export_conversation(self, conversation_id: str, format: str = "json") -> Optional[str]:
        """
        Export conversation in specified format.
        
        Args:
            conversation_id: Conversation ID
            format: Export format ('json', 'text')
            
        Returns:
            Exported conversation data
        """
        if conversation_id not in self.conversations:
            return None
        
        conversation = self.conversations[conversation_id]
        
        if format == "json":
            return json.dumps(conversation, indent=2)
        
        elif format == "text":
            formatted = f"Conversation {conversation_id}\n"
            formatted += f"Created: {conversation['created_at']}\n"
            formatted += "=" * 50 + "\n\n"
            
            for msg in conversation["messages"]:
                role = msg["role"].title()
                content = msg["content"]
                timestamp = msg["timestamp"]
                formatted += f"{role} ({timestamp}):\n{content}\n\n"
            
            return formatted
        
        return None
    
    def search_conversations(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Search conversations by content.
        
        Args:
            query: Search query
            limit: Maximum number of results
            
        Returns:
            List of matching conversations with highlights
        """
        results = []
        query_lower = query.lower()
        
        for conv_id, conv_data in self.conversations.items():
            matches = []
            
            for i, message in enumerate(conv_data["messages"]):
                content = message["content"].lower()
                if query_lower in content:
                    # Find context around the match
                    start = max(0, content.find(query_lower) - 50)
                    end = min(len(content), content.find(query_lower) + len(query_lower) + 50)
                    context = message["content"][start:end]
                    
                    matches.append({
                        "message_index": i,
                        "role": message["role"],
                        "context": context,
                        "timestamp": message["timestamp"]
                    })
            
            if matches:
                results.append({
                    "conversation_id": conv_id,
                    "created_at": conv_data["created_at"],
                    "match_count": len(matches),
                    "matches": matches[:3]  # Limit matches per conversation
                })
        
        # Sort by match count and recency
        results.sort(key=lambda x: (x["match_count"], x["created_at"]), reverse=True)
        return results[:limit]
    
    def cleanup_old_conversations(self, max_age_hours: int = 24) -> int:
        """
        Clean up conversations older than specified age.
        
        Args:
            max_age_hours: Maximum age in hours
            
        Returns:
            Number of conversations deleted
        """
        current_time = datetime.now()
        deleted_count = 0
        
        conversations_to_delete = []
        
        for conv_id, conv_data in self.conversations.items():
            created_at = datetime.fromisoformat(conv_data["created_at"])
            age_hours = (current_time - created_at).total_seconds() / 3600
            
            if age_hours > max_age_hours:
                conversations_to_delete.append(conv_id)
        
        for conv_id in conversations_to_delete:
            del self.conversations[conv_id]
            deleted_count += 1
        
        if deleted_count > 0:
            logger.info(f"Cleaned up {deleted_count} old conversations")
        
        return deleted_count
