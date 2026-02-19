import json
import re
from typing import Optional, Dict, Any, List

from openai import AsyncOpenAI

from app.core.config import get_settings

settings = get_settings()


class AIService:
    def __init__(self):
        self.client = None
        if settings.openai_api_key:
            self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        elif settings.groq_api_key:
            self.client = AsyncOpenAI(
                api_key=settings.groq_api_key,
                base_url="https://api.groq.com/openai/v1",
            )
    
    def _get_duckdb_schema(self) -> str:
        """Get DuckDB schema for AI context"""
        return """
        DuckDB Analytics Tables:
        
        Table: analytics_tasks
        Columns:
        - task_id (VARCHAR): UUID of the task
        - client_id (VARCHAR): UUID of the client
        - client_name (VARCHAR): Name of the company
        - task_type (VARCHAR): GST, Income Tax, ROC, Audit
        - task_name (VARCHAR): Name of the task
        - due_date (DATE): Due date for the task
        - frequency (VARCHAR): Monthly, Quarterly, Annual, One-time
        - priority (VARCHAR): Low, Medium, High, Critical
        - status (VARCHAR): Pending, In Progress, Completed, Overdue
        - assigned_to (VARCHAR): UUID of the assigned staff
        - assigned_to_name (VARCHAR): Name of the assigned staff
        - completed_at (TIMESTAMP): When the task was completed
        - created_at (TIMESTAMP): When the task was created
        """
    
    async def chat(
        self,
        message: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Process chat message and return response"""
        if not self.client:
            return {
                "response": "AI service is not configured. Please set OPENAI_API_KEY or GROQ_API_KEY.",
                "query_result": None,
            }
        
        # Check if message is asking for data/query
        is_query = self._is_query_request(message)
        
        if is_query:
            return await self._handle_query_request(message, context)
        else:
            return await self._handle_general_message(message, context)
    
    def _is_query_request(self, message: str) -> bool:
        """Determine if the message is asking for data/query"""
        query_keywords = [
            "show", "list", "get", "find", "display", "what",
            "how many", "count", "total", "pending", "overdue",
            "completed", "upcoming", "next week", "this month",
            "which", "who", "where",
        ]
        message_lower = message.lower()
        return any(keyword in message_lower for keyword in query_keywords)
    
    async def _handle_query_request(
        self,
        message: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Convert natural language to SQL and execute"""
        from app.services.analytics_service import duckdb_service
        
        # Generate SQL from natural language
        sql_query = await self._generate_sql(message)
        
        if not sql_query:
            return {
                "response": "I couldn't understand that query. Try asking about tasks, clients, or staff workload.",
                "query_result": None,
            }
        
        try:
            # Execute the query
            result = duckdb_service.execute_query(sql_query)
            
            # Generate human-readable response
            response = self._generate_response(message, result)
            
            return {
                "response": response,
                "query_result": result,
            }
        except Exception as e:
            return {
                "response": f"I encountered an error processing your query: {str(e)}",
                "query_result": None,
            }
    
    async def _generate_sql(self, message: str) -> Optional[str]:
        """Generate SQL query from natural language"""
        schema = self._get_duckdb_schema()
        
        system_prompt = f"""You are a SQL expert. Convert natural language questions into DuckDB SQL queries.
        
{schema}

Rules:
1. Only generate SELECT queries
2. Use proper SQL syntax for DuckDB
3. Return ONLY the SQL query, nothing else
4. If the question cannot be answered with the schema, return a relevant query
5. Use meaningful aliases and formatting

Example conversions:
- "Show pending GST tasks" -> SELECT * FROM analytics_tasks WHERE task_type = 'GST' AND status = 'Pending'
- "Overdue tasks this month" -> SELECT * FROM analytics_tasks WHERE status = 'Overdue' AND due_date >= DATE_TRUNC('month', CURRENT_DATE)
- "Staff with most tasks" -> SELECT assigned_to_name, COUNT(*) as task_count FROM analytics_tasks GROUP BY assigned_to_name ORDER BY task_count DESC LIMIT 5
"""

        try:
            response = await self.client.chat.completions.create(
                model="llama-3.1-70b-versatile" if "groq" in str(self.client.base_url) else "gpt-4",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": message},
                ],
                max_tokens=500,
            )
            
            sql = response.choices[0].message.content.strip()
            
            # Clean up the response
            sql = re.sub(r"^```sql\n?", "", sql)
            sql = re.sub(r"\n?```$", "", sql)
            
            return sql
        except Exception:
            # Fallback to simple pattern matching
            return self._fallback_sql_generation(message)
    
    def _fallback_sql_generation(self, message: str) -> Optional[str]:
        """Fallback SQL generation for common patterns"""
        message_lower = message.lower()
        
        if "pending" in message_lower and "gst" in message_lower:
            return "SELECT * FROM analytics_tasks WHERE task_type = 'GST' AND status = 'Pending' ORDER BY due_date"
        elif "overdue" in message_lower:
            return "SELECT * FROM analytics_tasks WHERE status = 'Overdue' ORDER BY due_date DESC"
        elif "pending" in message_lower:
            return "SELECT * FROM analytics_tasks WHERE status = 'Pending' ORDER BY due_date"
        elif "completed" in message_lower:
            return "SELECT * FROM analytics_tasks WHERE status = 'Completed' ORDER BY completed_at DESC"
        elif "staff" in message_lower or "team" in message_lower:
            return """SELECT assigned_to_name, COUNT(*) as task_count, 
                      COUNT(*) FILTER (WHERE status = 'Completed') as completed
                      FROM analytics_tasks 
                      GROUP BY assigned_to_name ORDER BY task_count DESC"""
        
        return "SELECT * FROM analytics_tasks ORDER BY due_date LIMIT 20"
    
    def _generate_response(self, message: str, result: Dict[str, Any]) -> str:
        """Generate a human-readable response from query results"""
        if not result.get("rows"):
            return "No results found for your query."
        
        rows = result["rows"]
        count = len(rows)
        
        # Generate summary
        if count == 1:
            return f"I found 1 result: {json.dumps(rows[0], indent=2)}"
        else:
            # Create a summary based on columns
            columns = result.get("columns", [])
            if "assigned_to_name" in columns:
                names = [r.get("assigned_to_name", "Unknown") for r in rows[:5]]
                return f"I found {count} results. Here are the first few: {', '.join(names)}"
            elif "client_name" in columns:
                names = [r.get("client_name", "Unknown") for r in rows[:5]]
                return f"I found {count} results. Here are the first few: {', '.join(names)}"
            
            return f"I found {count} results. Would you like me to display them in a table?"
    
    async def _handle_general_message(
        self,
        message: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Handle general conversation"""
        if not self.client:
            return {
                "response": "AI service is not configured.",
                "query_result": None,
            }
        
        system_prompt = """You are a helpful assistant for a Compliance Operations Platform.
        
You can help users:
- Understand compliance requirements for Indian businesses
- Explain different task types (GST, Income Tax, ROC, Audit)
- Answer questions about the platform features
- Guide users through the interface

Keep responses concise and professional."""

        try:
            response = await self.client.chat.completions.create(
                model="llama-3.1-70b-versatile" if "groq" in str(self.client.base_url) else "gpt-4",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": message},
                ],
                max_tokens=500,
            )
            
            return {
                "response": response.choices[0].message.content,
                "query_result": None,
            }
        except Exception as e:
            return {
                "response": f"I'm sorry, I encountered an error: {str(e)}",
                "query_result": None,
            }


ai_service = AIService()
