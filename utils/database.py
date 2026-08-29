import os
import sqlite3
import pandas as pd
from typing import List, Tuple, Dict, Any, Optional

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "database", "carepulse.db")
SCHEMA_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "database", "schema.sql")

def get_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    """Creates and returns a connection to the SQLite database with FK enabled."""
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.row_factory = sqlite3.Row
    return conn

def init_db(db_path: str = DB_PATH, schema_path: str = SCHEMA_PATH) -> None:
    """Initializes the database schema and performs column migrations if needed."""
    with open(schema_path, "r", encoding="utf-8") as f:
        schema_sql = f.read()
    
    with get_connection(db_path) as conn:
        conn.executescript(schema_sql)
        
        # Check and migrate patients table columns
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(patients);")
        columns = [row["name"] for row in cursor.fetchall()]

        patient_migrations = [
            ("dob", "ALTER TABLE patients ADD COLUMN dob DATE;"),
            ("gender", "ALTER TABLE patients ADD COLUMN gender TEXT DEFAULT 'Other';"),
            ("address", "ALTER TABLE patients ADD COLUMN address TEXT;"),
            ("emergency_contact_name", "ALTER TABLE patients ADD COLUMN emergency_contact_name TEXT;"),
            ("emergency_contact_phone", "ALTER TABLE patients ADD COLUMN emergency_contact_phone TEXT;"),
            ("medical_history", "ALTER TABLE patients ADD COLUMN medical_history TEXT;"),
            ("existing_conditions", "ALTER TABLE patients ADD COLUMN existing_conditions TEXT;"),
            ("allergies", "ALTER TABLE patients ADD COLUMN allergies TEXT;"),
            ("current_medications", "ALTER TABLE patients ADD COLUMN current_medications TEXT;"),
            ("status", "ALTER TABLE patients ADD COLUMN status TEXT DEFAULT 'Active';")
        ]

        for col_name, alter_sql in patient_migrations:
            if col_name not in columns:
                cursor.execute(alter_sql)

        # Check and migrate daily_observations table columns
        cursor.execute("PRAGMA table_info(daily_observations);")
        obs_columns = [row["name"] for row in cursor.fetchall()]

        obs_migrations = [
            ("caregiver_id", "ALTER TABLE daily_observations ADD COLUMN caregiver_id TEXT;"),
            ("observation_time", "ALTER TABLE daily_observations ADD COLUMN observation_time TIME DEFAULT '10:00';"),
            ("temperature", "ALTER TABLE daily_observations ADD COLUMN temperature REAL;"),
            ("blood_pressure", "ALTER TABLE daily_observations ADD COLUMN blood_pressure TEXT;"),
            ("heart_rate", "ALTER TABLE daily_observations ADD COLUMN heart_rate INTEGER;"),
            ("spo2", "ALTER TABLE daily_observations ADD COLUMN spo2 REAL;"),
            ("water_intake", "ALTER TABLE daily_observations ADD COLUMN water_intake REAL;"),
            ("sleep_hours", "ALTER TABLE daily_observations ADD COLUMN sleep_hours REAL;"),
            ("mood_behavior", "ALTER TABLE daily_observations ADD COLUMN mood_behavior TEXT;"),
            ("symptoms", "ALTER TABLE daily_observations ADD COLUMN symptoms TEXT;")
        ]

        for col_name, alter_sql in obs_migrations:
            if col_name not in obs_columns:
                cursor.execute(alter_sql)

        conn.commit()

def execute_query(query: str, params: Tuple[Any, ...] = (), db_path: str = DB_PATH) -> List[sqlite3.Row]:
    """Executes a SELECT query and returns rows."""
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        return cursor.fetchall()

def execute_write(query: str, params: Tuple[Any, ...] = (), db_path: str = DB_PATH) -> int:
    """Executes an INSERT/UPDATE/DELETE query and returns lastrowid or affected count."""
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        conn.commit()
        return cursor.lastrowid

def execute_batch(query: str, param_list: List[Tuple[Any, ...]], db_path: str = DB_PATH) -> int:
    """Executes executemany for efficient bulk inserts."""
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.executemany(query, param_list)
        conn.commit()
        return cursor.rowcount

def query_to_dataframe(query: str, params: Tuple[Any, ...] = (), db_path: str = DB_PATH) -> pd.DataFrame:
    """Executes a query and returns result as a Pandas DataFrame."""
    with get_connection(db_path) as conn:
        return pd.read_sql_query(query, conn, params=params)
