import os
import sys
import csv
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash

# Add parent directory to sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from utils.database import init_db, get_connection
from scripts.generate_data import generate_csv_data, PATIENT_PROFILES, CSV_PATH

def seed_database():
    """Initializes schema and seeds DB with users, patient profiles, observations, incidents, and reviews."""
    print("Initializing SQLite database schema...")
    init_db()

    with get_connection() as conn:
        cursor = conn.cursor()

        # 1. Seed Users
        users = [
            ("U001", "caregiver", generate_password_hash("caregiver123"), "Caregiver", "Sarah Jenkins (Caregiver)"),
            ("U002", "supervisor", generate_password_hash("supervisor123"), "Supervisor", "Marcus Vance (Supervisor)"),
            ("U003", "staff", generate_password_hash("staff123"), "Authorized Staff", "Dr. Aris Thorne (Authorized Staff)"),
            ("U004", "admin", generate_password_hash("admin123"), "Admin", "System Admin")
        ]
        cursor.executemany("""
            INSERT OR REPLACE INTO users (user_id, username, password_hash, role, full_name)
            VALUES (?, ?, ?, ?, ?)
        """, users)

        # 2. Seed Patients with expanded profile fields
        patients = []
        care_plans = [
            "Daily Mobility Support & High-Protein Diet",
            "Fall Prevention & Cognitive Engagement",
            "Post-Rehab Recovery Plan",
            "General Home Care & Vital Signs Monitoring",
            "Hydration & Physical Therapy Protocol"
        ]
        for p in PATIENT_PROFILES:
            plan = care_plans[hash(p["id"]) % len(care_plans)]
            patients.append((
                p["id"],
                p["name"],
                p["age"],
                p.get("dob", "1945-01-01"),
                p.get("gender", "Other"),
                p.get("address", "100 Home Care Way"),
                p.get("emergency_name", "Family Emergency Contact"),
                p.get("emergency_phone", "555-0100"),
                p.get("medical_history", "Standard Home Care History"),
                p.get("conditions", "Age-related mobility management"),
                p.get("allergies", "None Known"),
                p.get("medications", "Daily Vitamin Supplements"),
                plan,
                p["caregiver"],
                p.get("status", "Active")
            ))

        cursor.executemany("""
            INSERT OR REPLACE INTO patients 
            (patient_id, name, age, dob, gender, address, emergency_contact_name, emergency_contact_phone,
             medical_history, existing_conditions, allergies, current_medications, care_plan, assigned_caregiver_id, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, patients)

        conn.commit()

    # 3. Generate CSV if missing
    if not os.path.exists(CSV_PATH):
        print("Generating synthetic CSV dataset...")
        generate_csv_data(num_days=110)

    # 4. Ingest CSV observations into daily_observations table
    print(f"Ingesting records from {CSV_PATH} into SQLite...")
    obs_list = []
    incidents_list = []

    with open(CSV_PATH, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            p_id = row["patient_id"]
            c_id = row.get("caregiver_id", "U001")
            d_str = row["date"]
            mob = float(row["mobility"]) if row["mobility"] != "" else None
            nut = float(row["nutrition"]) if row["nutrition"] != "" else None
            part = float(row["participation"]) if row["participation"] != "" else None
            act = float(row["activity"]) if row["activity"] != "" else None
            inc = int(row["incident"]) if row["incident"] != "" else 0
            notes = row["notes"]

            obs_list.append((p_id, c_id, d_str, "10:00", mob, nut, part, act, inc, notes))

            if inc == 1:
                incidents_list.append((
                    p_id,
                    d_str,
                    "Observation Incident Alert",
                    "Medium" if mob and mob > 5 else "High",
                    f"Caregiver reported incident on {d_str}: {notes}"
                ))

    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM daily_observations;")
        cursor.execute("DELETE FROM incidents;")

        cursor.executemany("""
            INSERT OR REPLACE INTO daily_observations 
            (patient_id, caregiver_id, date, observation_time, mobility, nutrition, participation, activity, incident, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, obs_list)

        cursor.executemany("""
            INSERT INTO incidents (patient_id, date, incident_type, severity, description)
            VALUES (?, ?, ?, ?, ?)
        """, incidents_list)

        # 5. Seed sample staff reviews
        sample_reviews = [
            ("P001", "Pending Review", "Recent downward trend noted in walking and nutrition over past 14 days. Staff evaluation scheduled.", "U003"),
            ("P003", "Follow-up Required", "Sudden drop in activity following fall incident. Physical therapy review initiated.", "U003"),
            ("P008", "Reviewed", "Gradual change reviewed with family caregiver. Adjusted care plan to include lighter daily walks.", "U003")
        ]
        cursor.executemany("""
            INSERT INTO staff_reviews (patient_id, status, notes, reviewer_id)
            VALUES (?, ?, ?, ?)
        """, sample_reviews)

        conn.commit()

    print("Database seeding completed successfully!")

if __name__ == "__main__":
    seed_database()
