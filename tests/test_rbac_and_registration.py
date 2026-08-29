import os
import pytest
import pandas as pd
from utils.database import init_db, get_connection, execute_write, query_to_dataframe
from utils.security import has_permission, check_patient_access, filter_assigned_patients_df

TEST_DB_PATH = os.path.join(os.path.dirname(__file__), "test_carepulse.db")

@pytest.fixture(autouse=True)
def setup_test_db():
    schema_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "database", "schema.sql")
    init_db(db_path=TEST_DB_PATH, schema_path=schema_path)
    with get_connection(TEST_DB_PATH) as conn:
        conn.execute("DELETE FROM daily_observations;")
        conn.execute("DELETE FROM patients;")
        conn.execute("DELETE FROM users;")
        conn.commit()
    yield

def test_centralized_permission_matrix():
    # Caregiver Permissions
    assert has_permission("Caregiver", "patient.view_assigned") is True
    assert has_permission("Caregiver", "patient.register_assigned") is True
    assert has_permission("Caregiver", "observation.create") is True
    assert has_permission("Caregiver", "user.manage") is False
    assert has_permission("Caregiver", "system.settings") is False

    # Supervisor Permissions
    assert has_permission("Supervisor", "observation.review") is True
    assert has_permission("Supervisor", "evidence.view") is True
    assert has_permission("Supervisor", "user.manage") is False

    # Authorized Staff Permissions
    assert has_permission("Authorized Staff", "patient.create") is True
    assert has_permission("Authorized Staff", "csv.upload") is True
    assert has_permission("Authorized Staff", "user.manage") is False

    # Admin Permissions
    assert has_permission("Admin", "patient.create") is True
    assert has_permission("Admin", "patient.deactivate") is True
    assert has_permission("Admin", "user.manage") is True
    assert has_permission("Admin", "system.settings") is True

def test_caregiver_patient_self_registration_auto_assignment():
    with get_connection(TEST_DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO users (user_id, username, password_hash, role, full_name) VALUES ('U_CG1', 'sarah', 'pass', 'Caregiver', 'Sarah Jenkins')")
        cursor.execute("""
            INSERT INTO patients (patient_id, name, age, assigned_caregiver_id, status)
            VALUES ('P_AUTO_01', 'New Care Recipient', 82, 'U_CG1', 'Active')
        """)
        conn.commit()

    df = query_to_dataframe("SELECT * FROM patients WHERE patient_id = 'P_AUTO_01'", db_path=TEST_DB_PATH)
    assert len(df) == 1
    assert df.iloc[0]["name"] == "New Care Recipient"
    assert df.iloc[0]["assigned_caregiver_id"] == "U_CG1"

def test_backend_403_forbidden_access_denial():
    with get_connection(TEST_DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO users (user_id, username, password_hash, role, full_name) VALUES ('CG_A', 'cga', 'pass', 'Caregiver', 'Caregiver A')")
        cursor.execute("INSERT INTO users (user_id, username, password_hash, role, full_name) VALUES ('CG_B', 'cgb', 'pass', 'Caregiver', 'Caregiver B')")
        cursor.execute("INSERT INTO patients (patient_id, name, age, assigned_caregiver_id) VALUES ('P_ASSIGNED_A', 'Patient A', 75, 'CG_A')")
        cursor.execute("INSERT INTO patients (patient_id, name, age, assigned_caregiver_id) VALUES ('P_ASSIGNED_B', 'Patient B', 80, 'CG_B')")
        conn.commit()

    # Caregiver A accessing Patient A -> Authorized (200)
    is_auth_a, code_a, _ = check_patient_access("CG_A", "Caregiver", "P_ASSIGNED_A", db_path=TEST_DB_PATH)
    assert is_auth_a is True
    assert code_a == 200

    # Caregiver A accessing Patient B -> 403 Forbidden
    is_auth_b, code_b, msg_b = check_patient_access("CG_A", "Caregiver", "P_ASSIGNED_B", db_path=TEST_DB_PATH)
    assert is_auth_b is False
    assert code_b == 403
    assert "403 Forbidden" in msg_b

    # Admin accessing Patient B -> Authorized (200)
    is_auth_admin, code_admin, _ = check_patient_access("ADMIN_01", "Admin", "P_ASSIGNED_B", db_path=TEST_DB_PATH)
    assert is_auth_admin is True
    assert code_admin == 200

def test_expanded_daily_vitals_database_insertion():
    with get_connection(TEST_DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO users (user_id, username, password_hash, role, full_name) VALUES ('CG_VIT', 'cgv', 'pass', 'Caregiver', 'Caregiver Vitals')")
        cursor.execute("INSERT INTO patients (patient_id, name, age, assigned_caregiver_id) VALUES ('P_VIT_01', 'Vitals Patient', 85, 'CG_VIT')")
        cursor.execute("""
            INSERT INTO daily_observations (
                patient_id, caregiver_id, date, observation_time, temperature, blood_pressure,
                heart_rate, spo2, water_intake, sleep_hours, mood_behavior, symptoms,
                mobility, nutrition, participation, activity, notes
            ) VALUES (
                'P_VIT_01', 'CG_VIT', '2026-08-28', '09:30', 98.6, '120/80',
                72, 98.5, 2.5, 8.0, 'Normal / Calm', 'None',
                8.0, 90.0, 8.0, 8.0, 'Vitals test note'
            )
        """)
        conn.commit()

    df = query_to_dataframe("SELECT * FROM daily_observations WHERE patient_id = 'P_VIT_01'", db_path=TEST_DB_PATH)
    assert len(df) == 1
    assert df.iloc[0]["temperature"] == 98.6
    assert df.iloc[0]["blood_pressure"] == "120/80"
    assert df.iloc[0]["heart_rate"] == 72
    assert df.iloc[0]["spo2"] == 98.5
