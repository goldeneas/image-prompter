import sqlite3
import json
from typing import Dict, Any, List

class DatabaseManager:
    def __init__(self, db_path: str = "database.db"):
        self.db_path = db_path
        self._initialize_db()

    def _get_connection(self):
        return sqlite3.connect(self.db_path)

    def _initialize_db(self):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Instances table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS instances (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    external_id TEXT UNIQUE NOT NULL,
                    provider TEXT NOT NULL,
                    ip TEXT,
                    port TEXT,
                    status TEXT NOT NULL,
                    cost_per_hour REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Jobs table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS jobs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    instance_id INTEGER,
                    interface_source TEXT NOT NULL,
                    status TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(instance_id) REFERENCES instances(id)
                )
            ''')
            
            # Generations table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS generations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    job_id INTEGER,
                    character TEXT NOT NULL,
                    series TEXT NOT NULL,
                    prompt TEXT NOT NULL,
                    image_path TEXT NOT NULL,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(job_id) REFERENCES jobs(id)
                )
            ''')
            conn.commit()

    def add_instance(self, external_id: str, provider: str, cost_per_hour: float) -> int:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO instances (external_id, provider, status, cost_per_hour) VALUES (?, ?, ?, ?)",
                (external_id, provider, "PROVISIONING", cost_per_hour)
            )
            conn.commit()
            return cursor.lastrowid

    def update_instance(self, instance_id: int, status: str, ip: str = None, port: str = None):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            query = "UPDATE instances SET status = ?"
            params = [status]
            
            if ip:
                query += ", ip = ?"
                params.append(ip)
            if port:
                query += ", port = ?"
                params.append(port)
                
            query += " WHERE id = ?"
            params.append(instance_id)
            
            cursor.execute(query, tuple(params))
            conn.commit()

    def create_job(self, interface_source: str, payload: Dict[str, Any]) -> int:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO jobs (interface_source, status, payload) VALUES (?, ?, ?)",
                (interface_source, "QUEUED", json.dumps(payload))
            )
            conn.commit()
            return cursor.lastrowid

    def update_job(self, job_id: int, status: str, instance_id: int = None):
         with self._get_connection() as conn:
            cursor = conn.cursor()
            query = "UPDATE jobs SET status = ?"
            params = [status]
            if instance_id:
                query += ", instance_id = ?"
                params.append(instance_id)
            query += " WHERE id = ?"
            params.append(job_id)
            cursor.execute(query, tuple(params))
            conn.commit()

    def add_generation(self, job_id: int, character: str, series: str, prompt: str, image_path: str):
         with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO generations (job_id, character, series, prompt, image_path) VALUES (?, ?, ?, ?, ?)",
                (job_id, character, series, prompt, image_path)
            )
            conn.commit()

    def get_hanging_instances(self) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM instances WHERE status != 'DESTROYED'")
            return [dict(row) for row in cursor.fetchall()]
