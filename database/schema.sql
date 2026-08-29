-- Schema for CARE PULSE Home-Care Monitoring Database

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    user_id TEXT PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('Caregiver', 'Supervisor', 'Authorized Staff', 'Admin')),
    full_name TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS patients (
    patient_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    age INTEGER NOT NULL CHECK(age > 0 AND age < 130),
    dob DATE,
    gender TEXT DEFAULT 'Other' CHECK(gender IN ('Male', 'Female', 'Other', 'Prefer not to say')),
    address TEXT,
    emergency_contact_name TEXT,
    emergency_contact_phone TEXT,
    medical_history TEXT,
    existing_conditions TEXT,
    allergies TEXT,
    current_medications TEXT,
    care_plan TEXT DEFAULT 'Standard Daily Care',
    assigned_caregiver_id TEXT,
    status TEXT DEFAULT 'Active' CHECK(status IN ('Active', 'Inactive', 'Discharged')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (assigned_caregiver_id) REFERENCES users(user_id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS daily_observations (
    observation_id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id TEXT NOT NULL,
    caregiver_id TEXT,
    date DATE NOT NULL,
    observation_time TIME DEFAULT '10:00',
    temperature REAL,
    blood_pressure TEXT,
    heart_rate INTEGER,
    spo2 REAL,
    water_intake REAL,
    sleep_hours REAL,
    mood_behavior TEXT,
    symptoms TEXT,
    mobility REAL CHECK(mobility IS NULL OR (mobility >= 0 AND mobility <= 10)),
    nutrition REAL CHECK(nutrition IS NULL OR (nutrition >= 0 AND nutrition <= 100)),
    participation REAL CHECK(participation IS NULL OR (participation >= 0 AND participation <= 10)),
    activity REAL CHECK(activity IS NULL OR (activity >= 0 AND activity <= 10)),
    incident INTEGER DEFAULT 0 CHECK(incident IN (0, 1)),
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id) ON DELETE CASCADE,
    FOREIGN KEY (caregiver_id) REFERENCES users(user_id) ON DELETE SET NULL,
    UNIQUE(patient_id, date)
);

CREATE TABLE IF NOT EXISTS incidents (
    incident_id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id TEXT NOT NULL,
    date DATE NOT NULL,
    incident_type TEXT NOT NULL,
    severity TEXT NOT NULL CHECK(severity IN ('Low', 'Medium', 'High', 'Critical')),
    description TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS visits (
    visit_id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id TEXT NOT NULL,
    caregiver_id TEXT NOT NULL,
    visit_date DATE NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('Scheduled', 'Completed', 'Missed', 'Cancelled')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id) ON DELETE CASCADE,
    FOREIGN KEY (caregiver_id) REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS staff_reviews (
    review_id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status TEXT NOT NULL CHECK(status IN ('Pending Review', 'Reviewed', 'No Further Action', 'Follow-up Required')),
    notes TEXT NOT NULL,
    reviewer_id TEXT NOT NULL,
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id) ON DELETE CASCADE,
    FOREIGN KEY (reviewer_id) REFERENCES users(user_id) ON DELETE CASCADE
);

-- Indexes for efficient querying of large datasets (5,000+ to 10,000+ records)
CREATE INDEX IF NOT EXISTS idx_obs_patient_date ON daily_observations(patient_id, date DESC);
CREATE INDEX IF NOT EXISTS idx_obs_date ON daily_observations(date DESC);
CREATE INDEX IF NOT EXISTS idx_incidents_patient ON incidents(patient_id, date DESC);
CREATE INDEX IF NOT EXISTS idx_reviews_patient ON staff_reviews(patient_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_patients_caregiver ON patients(assigned_caregiver_id);
