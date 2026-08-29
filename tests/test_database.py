import os
import gc
import pytest
import sqlite3
import pandas as pd
from datetime import datetime, timedelta
from utils.database import init_db, get_connection, execute_batch, query_to_dataframe

TEST_DB_PATH = os.path.join(os.path.dirname(__file__), "test_carepulse.db")

@pytest.fixture(autouse=True)
def setup_test_db():
    schema_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "database", "schema.sql")
    init_db(db_path=TEST_DB_PATH, schema_path=schema_path)
    with get_connection(TEST_DB_PATH) as conn:
        conn.execute("DELETE FROM daily_observations;")
        conn.execute("DELETE FROM incidents;")
        conn.execute("DELETE FROM staff_reviews;")
        conn.execute("DELETE FROM patients;")
        conn.commit()
    yield

def test_database_schema_and_patient_crud():
    with get_connection(TEST_DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO patients (patient_id, name, age) VALUES ('P999', 'Test Patient', 80)")
        conn.commit()

    df = query_to_dataframe("SELECT * FROM patients WHERE patient_id = 'P999'", db_path=TEST_DB_PATH)
    assert len(df) == 1
    assert df.iloc[0]["name"] == "Test Patient"

def test_large_dataset_performance_5000_records():
    # Insert 50 test patients
    patients = [(f"P_PERF_{p_idx:03d}", f"Perf Patient {p_idx}", 75) for p_idx in range(50)]
    execute_batch("INSERT INTO patients (patient_id, name, age) VALUES (?, ?, ?)", patients, db_path=TEST_DB_PATH)

    # Insert 5,000 synthetic observations and benchmark execution speed
    start_date = datetime.now().date() - timedelta(days=100)
    records = []

    for p_idx in range(50):
        pid = f"P_PERF_{p_idx:03d}"
        for d_idx in range(100):
            d_str = (start_date + timedelta(days=d_idx)).strftime("%Y-%m-%d")
            records.append((pid, d_str, 8.0, 85.0, 8.0, 8.0, 0, "Bulk test note"))

    assert len(records) == 5000

    start_time = datetime.now()
    execute_batch("""
        INSERT INTO daily_observations (patient_id, date, mobility, nutrition, participation, activity, incident, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, records, db_path=TEST_DB_PATH)

    duration = (datetime.now() - start_time).total_seconds()
    assert duration < 2.0  # Bulk insertion should complete under 2 seconds

    df = query_to_dataframe("SELECT COUNT(*) as cnt FROM daily_observations", db_path=TEST_DB_PATH)
    assert df.iloc[0]["cnt"] == 5000
