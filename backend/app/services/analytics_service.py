import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Dict, Any, List

import duckdb

from app.core.config import get_settings

settings = get_settings()


class DuckDBService:
    def __init__(self):
        self.db_path = settings.duckdb_path
        self._ensure_db_dir()
        self._init_database()
    
    def _ensure_db_dir(self):
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
    
    def _init_database(self):
        """Initialize DuckDB with analytics tables"""
        conn = duckdb.connect(self.db_path)
        try:
            # Create analytics tables
            conn.execute("""
                CREATE TABLE IF NOT EXISTS analytics_tasks (
                    task_id VARCHAR,
                    client_id VARCHAR,
                    client_name VARCHAR,
                    task_type VARCHAR,
                    task_name VARCHAR,
                    due_date DATE,
                    frequency VARCHAR,
                    priority VARCHAR,
                    status VARCHAR,
                    assigned_to VARCHAR,
                    assigned_to_name VARCHAR,
                    completed_at TIMESTAMP,
                    created_at TIMESTAMP
                )
            """)
            
            conn.execute("CREATE SEQUENCE IF NOT EXISTS seq_analytics_tasks")
            
            conn.commit()
        finally:
            conn.close()
    
    def sync_tasks(self, tasks_data: List[Dict[str, Any]]):
        """Sync tasks from PostgreSQL to DuckDB"""
        conn = duckdb.connect(self.db_path)
        try:
            # Clear and reload
            conn.execute("DELETE FROM analytics_tasks")
            
            for task in tasks_data:
                conn.execute("""
                    INSERT INTO analytics_tasks 
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, [
                    str(task.get("id", "")),
                    str(task.get("client_id", "")),
                    task.get("client_name", ""),
                    task.get("task_type", ""),
                    task.get("task_name", ""),
                    task.get("due_date"),
                    task.get("frequency", ""),
                    task.get("priority", ""),
                    task.get("status", ""),
                    str(task.get("assigned_to", "")),
                    task.get("assigned_to_name", ""),
                    task.get("completed_at"),
                    task.get("created_at"),
                ])
            
            conn.commit()
        finally:
            conn.close()
    
    def get_task_heatmap(self, days: int = 30) -> List[Dict[str, Any]]:
        """Get task completion heatmap data"""
        conn = duckdb.connect(self.db_path)
        try:
            result = conn.execute(f"""
                SELECT 
                    DATE_TRUNC('day', due_date) as date,
                    COUNT(*) FILTER (WHERE status = 'Completed') as completed,
                    COUNT(*) FILTER (WHERE status = 'Overdue') as overdue,
                    COUNT(*) FILTER (WHERE status IN ('Pending', 'In Progress')) as pending
                FROM analytics_tasks
                WHERE due_date >= CURRENT_DATE - INTERVAL '{days} days'
                GROUP BY DATE_TRUNC('day', due_date)
                ORDER BY date
            """).fetchall()
            
            return [
                {
                    "date": str(row[0]),
                    "completed": row[1],
                    "overdue": row[2],
                    "pending": row[3],
                }
                for row in result
            ]
        finally:
            conn.close()
    
    def get_staff_load(self) -> List[Dict[str, Any]]:
        """Get staff workload distribution"""
        conn = duckdb.connect(self.db_path)
        try:
            result = conn.execute("""
                SELECT 
                    assigned_to as staff_id,
                    assigned_to_name as staff_name,
                    COUNT(*) as total_tasks,
                    COUNT(*) FILTER (WHERE status = 'Completed') as completed_tasks,
                    COUNT(*) FILTER (WHERE status IN ('Pending', 'In Progress')) as pending_tasks,
                    COUNT(*) FILTER (WHERE status = 'Overdue') as overdue_tasks
                FROM analytics_tasks
                WHERE assigned_to IS NOT NULL AND assigned_to_name IS NOT NULL
                GROUP BY assigned_to, assigned_to_name
                ORDER BY total_tasks DESC
            """).fetchall()
            
            return [
                {
                    "staff_id": row[0],
                    "staff_name": row[1],
                    "total_tasks": row[2],
                    "completed_tasks": row[3],
                    "pending_tasks": row[4],
                    "overdue_tasks": row[5],
                }
                for row in result
            ]
        finally:
            conn.close()
    
    def get_liquidity_risk(self) -> List[Dict[str, Any]]:
        """Get liquidity/risk data for upcoming penalties"""
        conn = duckdb.connect(self.db_path)
        try:
            # Penalty amounts (in INR) - can be configured
            penalty_map = {
                "GST": 20000,
                "Income Tax": 50000,
                "ROC": 10000,
                "Audit": 25000,
            }
            
            result = conn.execute("""
                SELECT 
                    DATE_TRUNC('month', due_date)::VARCHAR as month,
                    SUM(CASE 
                        WHEN task_type = 'GST' THEN 20000
                        WHEN task_type = 'Income Tax' THEN 50000
                        WHEN task_type = 'ROC' THEN 10000
                        WHEN task_type = 'Audit' THEN 25000
                        ELSE 10000
                    END) FILTER (WHERE status IN ('Pending', 'Overdue')) as penalty_amount,
                    COUNT(*) FILTER (WHERE status IN ('Pending', 'Overdue')) as task_count
                FROM analytics_tasks
                WHERE due_date >= CURRENT_DATE AND due_date <= CURRENT_DATE + INTERVAL '6 months'
                GROUP BY DATE_TRUNC('month', due_date)
                ORDER BY month
            """).fetchall()
            
            return [
                {
                    "month": row[0],
                    "penalty_amount": float(row[1] or 0),
                    "task_count": row[2],
                }
                for row in result
            ]
        finally:
            conn.close()
    
    def execute_query(self, query: str) -> Dict[str, Any]:
        """Execute a custom SQL query on DuckDB"""
        conn = duckdb.connect(self.db_path)
        try:
            # Only allow SELECT queries for safety
            query = query.strip().upper()
            if not query.startswith("SELECT"):
                raise ValueError("Only SELECT queries are allowed")
            
            result = conn.execute(query)
            columns = [desc[0] for desc in result.description] if result.description else []
            rows = [dict(zip(columns, row)) for row in result.fetchall()]
            
            return {
                "columns": columns,
                "rows": rows,
            }
        finally:
            conn.close()


duckdb_service = DuckDBService()
