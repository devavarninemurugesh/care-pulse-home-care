import os
import random
import csv
from datetime import datetime, timedelta
import pandas as pd
import numpy as np

random.seed(42)
np.random.seed(42)

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
CSV_PATH = os.path.join(OUTPUT_DIR, "synthetic_data.csv")

PATIENT_PROFILES = [
    {
        "id": "P001", "name": "Eleanor Vance", "age": 78, "gender": "Female",
        "dob": "1948-04-12", "address": "142 Maplewood Ave, Oak Ridge",
        "emergency_name": "David Vance (Son)", "emergency_phone": "555-0142",
        "medical_history": "Hypertension, Mild Osteoarthritis",
        "conditions": "Joint Stiffness, Controlled High Blood Pressure",
        "allergies": "Penicillin", "medications": "Lisinopril 10mg, Acetaminophen 500mg",
        "pattern": "gradual_decline", "caregiver": "U001", "status": "Active"
    },
    {
        "id": "P002", "name": "Arthur Pendelton", "age": 84, "gender": "Male",
        "dob": "1942-09-25", "address": "88 Pine Forest Rd, Oak Ridge",
        "emergency_name": "Sarah Pendelton (Daughter)", "emergency_phone": "555-0188",
        "medical_history": "Type 2 Diabetes, Mild Cataracts",
        "conditions": "Diabetes Type 2",
        "allergies": "Sulfa Drugs", "medications": "Metformin 500mg, Eye drops",
        "pattern": "stable", "caregiver": "U001", "status": "Active"
    },
    {
        "id": "P003", "name": "Clara Oswald", "age": 72, "gender": "Female",
        "dob": "1954-01-15", "address": "304 Birch Lane, Springfield",
        "emergency_name": "Thomas Oswald (Brother)", "emergency_phone": "555-0304",
        "medical_history": "Osteoporosis, History of Minor Fall",
        "conditions": "Osteoporosis",
        "allergies": "None Reported", "medications": "Calcium + Vitamin D, Alendronate",
        "pattern": "sudden_decline", "caregiver": "U002", "status": "Active"
    },
    {
        "id": "P004", "name": "George Miller", "age": 81, "gender": "Male",
        "dob": "1945-06-30", "address": "512 Elm St, Springfield",
        "emergency_name": "Nancy Miller (Wife)", "emergency_phone": "555-0512",
        "medical_history": "Chronic Bronchitis, Mild Hearing Loss",
        "conditions": "COPD Mild",
        "allergies": "Dust Mites", "medications": "Albuterol Inhaler",
        "pattern": "noisy", "caregiver": "U002", "status": "Active"
    },
    {
        "id": "P005", "name": "Martha Jones", "age": 86, "gender": "Female",
        "dob": "1940-11-08", "address": "720 Willow Way, Riverdale",
        "emergency_name": "Dr. Keith Jones (Son)", "emergency_phone": "555-0720",
        "medical_history": "Atrial Fibrillation",
        "conditions": "Arrhythmia",
        "allergies": "Aspirin", "medications": "Eliquis 5mg, Metoprolol 25mg",
        "pattern": "missing_data", "caregiver": "U001", "status": "Active"
    },
    {
        "id": "P006", "name": "Harold Finch", "age": 89, "gender": "Male",
        "dob": "1937-03-03", "address": "129 Sycamore Blvd, Riverdale",
        "emergency_name": "Grace Hendricks (Niece)", "emergency_phone": "555-0129",
        "medical_history": "Lumbar Spine Degeneration",
        "conditions": "Chronic Back Pain",
        "allergies": "Latex", "medications": "Gabapentin 300mg",
        "pattern": "stale", "caregiver": "U003", "status": "Active"
    },
    {
        "id": "P007", "name": "Rose Tyler", "age": 75, "gender": "Female",
        "dob": "1951-08-19", "address": "405 Cedar Heights, Oak Ridge",
        "emergency_name": "Jackie Tyler (Mother)", "emergency_phone": "555-0405",
        "medical_history": "Post Knee Replacement Surgery",
        "conditions": "Rehab Status",
        "allergies": "Codeine", "medications": "Ibuprofen 400mg",
        "pattern": "recovering", "caregiver": "U003", "status": "Active"
    },
    {
        "id": "P008", "name": "Walter Bishop", "age": 83, "gender": "Male",
        "dob": "1943-05-14", "address": "901 Harvard St, Springfield",
        "emergency_name": "Peter Bishop (Son)", "emergency_phone": "555-0901",
        "medical_history": "Vascular Dementia (Early Stage)",
        "conditions": "Cognitive Decline",
        "allergies": "None Reported", "medications": "Donepezil 10mg",
        "pattern": "gradual_decline", "caregiver": "U001", "status": "Active"
    }
]

# Populate additional profiles to 50
genders = ["Male", "Female"]
for i in range(9, 51):
    pid = f"P{i:03d}"
    patterns = ["stable", "gradual_decline", "noisy", "recovering", "sudden_decline"]
    gen = genders[i % 2]
    PATIENT_PROFILES.append({
        "id": pid,
        "name": f"Synthetic Resident {i}",
        "age": random.randint(70, 95),
        "gender": gen,
        "dob": f"{2026 - random.randint(70, 95)}-0{random.randint(1,9)}-15",
        "address": f"{100 + i} Community Ave, Care Center",
        "emergency_name": f"Family Contact {i}",
        "emergency_phone": f"555-0{100+i}",
        "medical_history": "General Senior Wellness History",
        "conditions": "Age-related Mobility Support",
        "allergies": "None Reported",
        "medications": "Multivitamins, Calcium",
        "pattern": random.choice(patterns),
        "caregiver": f"U00{(i % 3) + 1}",
        "status": "Active" if i != 15 else "Inactive"
    })

NOTES_POOL = {
    "normal": [
        "Patient in good spirits today. Enjoyed morning walk.",
        "Ate all meals. Participated nicely in afternoon reading.",
        "Routines completed smoothly. No concerns noted."
    ],
    "decline": [
        "Noticed patient walked with slower pace and shorter steps.",
        "Left half of dinner untouched. Complained of tiredness.",
        "Reluctant to join group session today, stayed in room."
    ],
    "sudden": [
        "Stumbled slightly near hallway. Staff assisted quickly.",
        "Refused lunch completely. Expressed discomfort moving."
    ],
    "improving": [
        "Walked 15 minutes longer than yesterday with minimal support.",
        "Finished full breakfast and lunch. Great progress!"
    ]
}

def generate_daily_observation(patient: dict, date: datetime, day_idx: int, total_days: int) -> dict:
    pattern = patient["pattern"]
    progress = day_idx / max(total_days, 1)

    mobility = round(min(10.0, max(0.0, float(np.random.normal(8.2, 0.5)))), 1)
    nutrition = round(min(100.0, max(0.0, float(np.random.normal(87.0, 4.0)))), 1)
    participation = round(min(10.0, max(0.0, float(np.random.normal(8.0, 0.6)))), 1)
    activity = round(min(10.0, max(0.0, float(np.random.normal(7.8, 0.6)))), 1)
    incident = 1 if random.random() < 0.02 else 0
    note_type = "normal"

    if pattern == "gradual_decline":
        decline_factor = progress * 3.5
        mobility = round(min(10.0, max(1.0, float(np.random.normal(8.5 - decline_factor, 0.5)))), 1)
        nutrition = round(min(100.0, max(20.0, float(np.random.normal(90.0 - (decline_factor * 7.5), 4.0)))), 1)
        participation = round(min(10.0, max(1.0, float(np.random.normal(8.5 - decline_factor, 0.6)))), 1)
        activity = round(min(10.0, max(1.0, float(np.random.normal(8.0 - decline_factor, 0.5)))), 1)
        if progress > 0.6 and random.random() < 0.08:
            incident = 1
        note_type = "decline" if progress > 0.4 else "normal"

    elif pattern == "sudden_decline":
        if progress > 0.65:
            mobility = round(min(10.0, max(1.0, float(np.random.normal(4.5, 0.8)))), 1)
            nutrition = round(min(100.0, max(30.0, float(np.random.normal(55.0, 6.0)))), 1)
            participation = round(min(10.0, max(1.0, float(np.random.normal(4.0, 0.8)))), 1)
            activity = round(min(10.0, max(1.0, float(np.random.normal(3.8, 0.7)))), 1)
            incident = 1 if day_idx == int(total_days * 0.66) else (1 if random.random() < 0.1 else 0)
            note_type = "sudden"

    elif pattern == "noisy":
        mobility = round(min(10.0, max(2.0, float(np.random.normal(6.5, 1.8)))), 1)
        nutrition = round(min(100.0, max(30.0, float(np.random.normal(70.0, 15.0)))), 1)
        participation = round(min(10.0, max(2.0, float(np.random.normal(6.0, 1.8)))), 1)
        activity = round(min(10.0, max(2.0, float(np.random.normal(6.0, 1.7)))), 1)

    elif pattern == "recovering":
        improve_factor = progress * 3.0
        mobility = round(min(10.0, max(2.0, float(np.random.normal(4.5 + improve_factor, 0.5)))), 1)
        nutrition = round(min(100.0, max(40.0, float(np.random.normal(60.0 + (improve_factor * 8.0), 4.0)))), 1)
        participation = round(min(10.0, max(2.0, float(np.random.normal(4.5 + improve_factor, 0.5)))), 1)
        activity = round(min(10.0, max(2.0, float(np.random.normal(4.0 + improve_factor, 0.5)))), 1)
        note_type = "improving"

    elif pattern == "missing_data":
        if random.random() < 0.25:
            return None

    elif pattern == "stale":
        if day_idx >= (total_days - 5):
            return None

    note = random.choice(NOTES_POOL[note_type])
    return {
        "patient_id": patient["id"],
        "caregiver_id": patient["caregiver"],
        "date": date.strftime("%Y-%m-%d"),
        "mobility": mobility,
        "nutrition": nutrition,
        "participation": participation,
        "activity": activity,
        "incident": incident,
        "notes": note
    }

def generate_csv_data(num_days: int = 110) -> str:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=num_days)

    records = []
    for patient in PATIENT_PROFILES:
        for day_idx in range(num_days):
            current_date = start_date + timedelta(days=day_idx)
            obs = generate_daily_observation(patient, current_date, day_idx, num_days)
            if obs:
                records.append(obs)

    fieldnames = ["patient_id", "caregiver_id", "date", "mobility", "nutrition", "participation", "activity", "incident", "notes"]
    with open(CSV_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)

    print(f"Generated {len(records)} observation records into {CSV_PATH}")
    return CSV_PATH

if __name__ == "__main__":
    generate_csv_data(num_days=110)
