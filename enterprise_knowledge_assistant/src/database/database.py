"""
Database module.

SQLite database operations for enterprise data management.
"""

import sqlite3
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
import logging
from datetime import datetime
import json

logger = logging.getLogger(__name__)


class EnterpriseDatabase:
    """SQLite database manager for enterprise data."""

    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._create_tables()
        self._seed_sample_data()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _create_tables(self):
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()

                cursor.execute("""
                CREATE TABLE IF NOT EXISTS employees (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    employee_id TEXT UNIQUE NOT NULL,
                    first_name TEXT NOT NULL,
                    last_name TEXT NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    department_id INTEGER,
                    position TEXT,
                    hire_date DATE,
                    status TEXT DEFAULT 'active',
                    manager_id INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (department_id) REFERENCES departments (id),
                    FOREIGN KEY (manager_id) REFERENCES employees (id)
                )""")

                cursor.execute("""
                CREATE TABLE IF NOT EXISTS departments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    description TEXT,
                    manager_id INTEGER,
                    budget DECIMAL(12,2),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (manager_id) REFERENCES employees (id)
                )""")

                cursor.execute("""
                CREATE TABLE IF NOT EXISTS projects (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    description TEXT,
                    status TEXT DEFAULT 'planning',
                    priority TEXT DEFAULT 'medium',
                    start_date DATE,
                    end_date DATE,
                    budget DECIMAL(12,2),
                    department_id INTEGER,
                    project_manager_id INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (department_id) REFERENCES departments (id),
                    FOREIGN KEY (project_manager_id) REFERENCES employees (id)
                )""")

                cursor.execute("""
                CREATE TABLE IF NOT EXISTS tickets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ticket_number TEXT UNIQUE NOT NULL,
                    title TEXT NOT NULL,
                    description TEXT,
                    category TEXT,
                    priority TEXT DEFAULT 'medium',
                    status TEXT DEFAULT 'open',
                    requester_id INTEGER,
                    assignee_id INTEGER,
                    department_id INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    resolved_at TIMESTAMP,
                    FOREIGN KEY (requester_id) REFERENCES employees (id),
                    FOREIGN KEY (assignee_id) REFERENCES employees (id),
                    FOREIGN KEY (department_id) REFERENCES departments (id)
                )""")

                cursor.execute("""
                CREATE TABLE IF NOT EXISTS audit_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    action TEXT NOT NULL,
                    table_name TEXT,
                    record_id INTEGER,
                    old_values TEXT,
                    new_values TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    ip_address TEXT,
                    user_agent TEXT,
                    FOREIGN KEY (user_id) REFERENCES employees (id)
                )""")

                cursor.execute("""
                CREATE TABLE IF NOT EXISTS query_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    query_text TEXT NOT NULL,
                    query_type TEXT,
                    response_summary TEXT,
                    execution_time REAL,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES employees (id)
                )""")

                conn.commit()
                logger.info("Database tables created successfully")

        except Exception as e:
            logger.error(f"Error creating tables: {e}")

    def _seed_sample_data(self):
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()

                cursor.execute("SELECT COUNT(*) FROM departments")
                if cursor.fetchone()[0] > 0:
                    return

                departments = [
                    ('Human Resources', 'Manages employee relations and policies', None, 500000.00),
                    ('Information Technology', 'Manages technology infrastructure and systems', None, 1200000.00),
                    ('Finance', 'Manages financial operations and reporting', None, 800000.00),
                    ('Marketing', 'Manages marketing campaigns and brand strategy', None, 600000.00),
                    ('Operations', 'Manages day-to-day business operations', None, 900000.00),
                    ('Legal', 'Manages legal compliance and contracts', None, 400000.00)
                ]
                cursor.executemany(
                    "INSERT INTO departments (name, description, manager_id, budget) VALUES (?, ?, ?, ?)",
                    departments
                )

                employees = [
                    ('EMP001', 'John', 'Smith', 'john.smith@company.com', 1, 'HR Director', '2020-01-15', 'active', None),
                    ('EMP002', 'Sarah', 'Johnson', 'sarah.johnson@company.com', 2, 'IT Manager', '2019-03-22', 'active', None),
                    ('EMP003', 'Michael', 'Brown', 'michael.brown@company.com', 3, 'Finance Manager', '2021-06-10', 'active', None),
                    ('EMP004', 'Emily', 'Davis', 'emily.davis@company.com', 4, 'Marketing Manager', '2020-09-05', 'active', None),
                    ('EMP005', 'David', 'Wilson', 'david.wilson@company.com', 5, 'Operations Manager', '2019-11-18', 'active', None),
                    ('EMP006', 'Lisa', 'Martinez', 'lisa.martinez@company.com', 6, 'Legal Counsel', '2022-02-14', 'active', None),
                    ('EMP007', 'James', 'Anderson', 'james.anderson@company.com', 2, 'Senior Developer', '2021-04-12', 'active', 2),
                    ('EMP008', 'Jennifer', 'Taylor', 'jennifer.taylor@company.com', 1, 'HR Specialist', '2022-01-08', 'active', 1),
                    ('EMP009', 'Robert', 'Thomas', 'robert.thomas@company.com', 3, 'Financial Analyst', '2021-08-20', 'active', 3),
                    ('EMP010', 'Amanda', 'Garcia', 'amanda.garcia@company.com', 4, 'Marketing Specialist', '2022-03-15', 'active', 4)
                ]
                cursor.executemany(
                    "INSERT INTO employees (employee_id, first_name, last_name, email, department_id, position, hire_date, status, manager_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    employees
                )

                projects = [
                    ('Digital Transformation Initiative', 'Modernize legacy systems and processes', 'active', 'high', '2023-01-01', '2024-12-31', 2500000.00, 2, 2),
                    ('Employee Wellness Program', 'Implement comprehensive wellness program', 'planning', 'medium', '2024-01-01', '2024-06-30', 150000.00, 1, 1),
                    ('Financial System Upgrade', 'Upgrade ERP and financial reporting systems', 'active', 'high', '2023-06-01', '2024-03-31', 800000.00, 3, 3),
                    ('Brand Refresh Campaign', 'Update company branding and marketing materials', 'completed', 'medium', '2023-01-01', '2023-08-31', 300000.00, 4, 4),
                    ('Process Optimization', 'Streamline operational processes', 'active', 'medium', '2023-09-01', '2024-06-30', 500000.00, 5, 5)
                ]
                cursor.executemany(
                    "INSERT INTO projects (name, description, status, priority, start_date, end_date, budget, department_id, project_manager_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    projects
                )

                tickets = [
                    ('TKT-2024-001', 'Password Reset Request', 'Need password reset for email account', 'IT Support', 'low', 'resolved', 8, 7, 2, datetime.now()),
                    ('TKT-2024-002', 'New Employee Onboarding', 'Setup for new marketing hire', 'HR', 'medium', 'open', 1, 8, 1, None),
                    ('TKT-2024-003', 'Budget Report Access', 'Need access to quarterly budget reports', 'Finance', 'medium', 'in_progress', 4, 9, 3, None),
                    ('TKT-2024-004', 'Software License Renewal', 'Renew Adobe Creative Suite licenses', 'IT Support', 'high', 'open', 4, 7, 2, None),
                    ('TKT-2024-005', 'Meeting Room Booking Issue', 'Unable to book conference room through system', 'Facilities', 'low', 'open', 5, 5, 5, None)
                ]
                cursor.executemany(
                    "INSERT INTO tickets (ticket_number, title, description, category, priority, status, requester_id, assignee_id, department_id, resolved_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    tickets
                )

                conn.commit()
                logger.info("Sample data seeded successfully")

        except Exception as e:
            logger.error(f"Error seeding sample data: {e}")

    def get_employees(self, department_id: int = None, status: str = None) -> List[Dict[str, Any]]:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                query = """
                SELECT e.*, d.name as department_name,
                       m.first_name || ' ' || m.last_name as manager_name
                FROM employees e
                LEFT JOIN departments d ON e.department_id = d.id
                LEFT JOIN employees m ON e.manager_id = m.id
                WHERE 1=1"""
                params = []
                if department_id:
                    query += " AND e.department_id = ?"
                    params.append(department_id)
                if status:
                    query += " AND e.status = ?"
                    params.append(status)
                query += " ORDER BY e.last_name, e.first_name"
                cursor.execute(query, params)
                return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Error getting employees: {e}")
            return []

    def get_employee_by_id(self, employee_id: str) -> Optional[Dict[str, Any]]:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                SELECT e.*, d.name as department_name,
                       m.first_name || ' ' || m.last_name as manager_name
                FROM employees e
                LEFT JOIN departments d ON e.department_id = d.id
                LEFT JOIN employees m ON e.manager_id = m.id
                WHERE e.employee_id = ?""", (employee_id,))
                row = cursor.fetchone()
                return dict(row) if row else None
        except Exception as e:
            logger.error(f"Error getting employee {employee_id}: {e}")
            return None

    def get_departments(self) -> List[Dict[str, Any]]:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                SELECT d.*, e.first_name || ' ' || e.last_name as manager_name,
                       (SELECT COUNT(*) FROM employees WHERE department_id = d.id AND status = 'active') as employee_count
                FROM departments d
                LEFT JOIN employees e ON d.manager_id = e.id
                ORDER BY d.name""")
                return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Error getting departments: {e}")
            return []

    def get_projects(self, status: str = None, department_id: int = None) -> List[Dict[str, Any]]:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                query = """
                SELECT p.*, d.name as department_name,
                       e.first_name || ' ' || e.last_name as project_manager_name
                FROM projects p
                LEFT JOIN departments d ON p.department_id = d.id
                LEFT JOIN employees e ON p.project_manager_id = e.id
                WHERE 1=1"""
                params = []
                if status:
                    query += " AND p.status = ?"
                    params.append(status)
                if department_id:
                    query += " AND p.department_id = ?"
                    params.append(department_id)
                query += " ORDER BY p.priority DESC, p.start_date DESC"
                cursor.execute(query, params)
                return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Error getting projects: {e}")
            return []

    def get_tickets(self, status: str = None, assignee_id: int = None) -> List[Dict[str, Any]]:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                query = """
                SELECT t.*,
                       r.first_name || ' ' || r.last_name as requester_name,
                       a.first_name || ' ' || a.last_name as assignee_name,
                       d.name as department_name
                FROM tickets t
                LEFT JOIN employees r ON t.requester_id = r.id
                LEFT JOIN employees a ON t.assignee_id = a.id
                LEFT JOIN departments d ON t.department_id = d.id
                WHERE 1=1"""
                params = []
                if status:
                    query += " AND t.status = ?"
                    params.append(status)
                if assignee_id:
                    query += " AND t.assignee_id = ?"
                    params.append(assignee_id)
                query += " ORDER BY t.priority DESC, t.created_at DESC"
                cursor.execute(query, params)
                return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Error getting tickets: {e}")
            return []

    def log_action(self, user_id: int, action: str, table_name: str = None,
                   record_id: int = None, old_values: Dict = None,
                   new_values: Dict = None, ip_address: str = None, user_agent: str = None):
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                INSERT INTO audit_logs (user_id, action, table_name, record_id, old_values, new_values, ip_address, user_agent)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)""", (
                    user_id, action, table_name, record_id,
                    json.dumps(old_values) if old_values else None,
                    json.dumps(new_values) if new_values else None,
                    ip_address, user_agent
                ))
                conn.commit()
        except Exception as e:
            logger.error(f"Error logging action: {e}")

    def log_query(self, user_id: int, query_text: str, query_type: str = None,
                  response_summary: str = None, execution_time: float = None):
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                INSERT INTO query_history (user_id, query_text, query_type, response_summary, execution_time)
                VALUES (?, ?, ?, ?, ?)""", (user_id, query_text, query_type, response_summary, execution_time))
                conn.commit()
        except Exception as e:
            logger.error(f"Error logging query: {e}")

    def get_dashboard_metrics(self) -> Dict[str, Any]:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM employees WHERE status = 'active'")
                active_employees = cursor.fetchone()[0]
                cursor.execute("SELECT COUNT(*) FROM departments")
                total_departments = cursor.fetchone()[0]
                cursor.execute("SELECT COUNT(*) FROM projects WHERE status = 'active'")
                active_projects = cursor.fetchone()[0]
                cursor.execute("SELECT COUNT(*) FROM tickets WHERE status != 'resolved'")
                open_tickets = cursor.fetchone()[0]
                cursor.execute("SELECT COUNT(*) FROM query_history WHERE date(timestamp) = date('now')")
                today_queries = cursor.fetchone()[0]
                return {
                    "active_employees": active_employees,
                    "total_departments": total_departments,
                    "active_projects": active_projects,
                    "open_tickets": open_tickets,
                    "today_queries": today_queries
                }
        except Exception as e:
            logger.error(f"Error getting dashboard metrics: {e}")
            return {}

    def execute_custom_query(self, query: str, params: Tuple = ()) -> List[Dict[str, Any]]:
        try:
            if not query.strip().lower().startswith('select'):
                raise ValueError("Only SELECT queries are allowed")
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(query, params)
                return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Error executing custom query: {e}")
            return []

    def get_database_schema(self) -> Dict[str, List[str]]:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
                tables = [row[0] for row in cursor.fetchall()]
                schema = {}
                for table in tables:
                    cursor.execute(f"PRAGMA table_info({table})")
                    schema[table] = [row[1] for row in cursor.fetchall()]
                return schema
        except Exception as e:
            logger.error(f"Error getting database schema: {e}")
            return {}
