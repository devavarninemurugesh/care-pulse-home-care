import streamlit as st
from datetime import datetime
from utils.database import query_to_dataframe, execute_write
from utils.validation import validate_observation_dict
from utils.security import filter_assigned_patients_df, check_patient_access

def render_observation_form():
    st.markdown('<div class="header-title">Daily Observation Form</div>', unsafe_allow_html=True)
    st.markdown('<div class="header-subtitle">Record daily physical metrics, vitals, and care visit notes.</div>', unsafe_allow_html=True)

    user_role = st.session_state.get("role", "Caregiver")
    user_id = st.session_state.get("user_id", "U001")

    # Fetch active patients assigned to user
    all_patients_df = query_to_dataframe("""
        SELECT patient_id, name, assigned_caregiver_id, status 
        FROM patients 
        WHERE status = 'Active' 
        ORDER BY name ASC
    """)

    patients_df = filter_assigned_patients_df(user_id, user_role, all_patients_df)

    if patients_df.empty:
        if user_role == "Caregiver":
            st.warning("No active patients are assigned to you.")
        else:
            st.warning("No active patients found.")
        return

    patient_options = {f"{row['name']} ({row['patient_id']})": row['patient_id'] for _, row in patients_df.iterrows()}

    default_pid = st.session_state.get("selected_patient_id", list(patient_options.values())[0])
    default_idx = 0
    for idx, pid in enumerate(patient_options.values()):
        if pid == default_pid:
            default_idx = idx
            break

    with st.form("manual_observation_form", clear_on_submit=True):
        st.subheader("1. Select Patient & Time")
        c1, c2, c3 = st.columns(3)

        selected_patient_label = c1.selectbox("Patient", list(patient_options.keys()), index=default_idx)
        patient_id = patient_options[selected_patient_label]

        obs_date = c2.date_input("Date", value=datetime.now().date())
        obs_time = c3.time_input("Time", value=datetime.now().time())

        # Authorization Pre-Check
        is_auth, status_code, err_msg = check_patient_access(user_id, user_role, patient_id)
        if not is_auth:
            st.error(f"⛔ {err_msg}")
            st.form_submit_button("Form Disabled", disabled=True)
            return

        st.subheader("2. Vital Signs (Optional)")
        v1, v2, v3, v4 = st.columns(4)
        temp = v1.number_input("Body Temp (°F)", min_value=90.0, max_value=110.0, value=98.6, step=0.1)
        bp = v2.text_input("Blood Pressure", "120/80").strip()
        hr = v3.number_input("Heart Rate (BPM)", min_value=30, max_value=220, value=72)
        spo2 = v4.number_input("SpO2 (%)", min_value=50.0, max_value=100.0, value=98.0, step=0.5)

        st.subheader("3. Daily Activity & Food Intake")
        r1, r2, r3, r4 = st.columns(4)
        mobility = r1.slider("🚶 Walking (0–10)", min_value=0.0, max_value=10.0, value=8.0, step=0.5)
        nutrition = r2.slider("🍛 Food Intake (0–100%)", min_value=0, max_value=100, value=85, step=5)
        activity = r3.slider("⚡ Activity (0–10)", min_value=0.0, max_value=10.0, value=7.5, step=0.5)
        participation = r4.slider("👥 Participation (0–10)", min_value=0.0, max_value=10.0, value=8.0, step=0.5)

        n1, n2, n3 = st.columns(3)
        water = n1.number_input("💧 Water (Liters)", min_value=0.0, max_value=10.0, value=2.0, step=0.25)
        sleep = n2.number_input("😴 Sleep (Hours)", min_value=0.0, max_value=24.0, value=7.5, step=0.5)
        mood = n3.selectbox("😊 Mood / Behavior", ["Normal / Calm", "Cheerful", "Anxious", "Agitated", "Lethargic"])

        symptoms = st.text_input("Symptoms (if any)", placeholder="e.g. Mild headache, joint pain...").strip()

        st.subheader("4. Incident & Notes")
        has_incident = st.checkbox("⚠️ Record an incident during today's visit")
        notes = st.text_area("Notes & Observations", placeholder="Enter specific shift notes...")

        submitted = st.form_submit_button("💾 Save Observation", type="primary")

        if submitted:
            is_auth, status_code, err_msg = check_patient_access(user_id, user_role, patient_id)
            if not is_auth:
                st.error(f"⛔ {err_msg}")
                return

            obs_dict = {
                "patient_id": patient_id,
                "date": obs_date.strftime("%Y-%m-%d"),
                "temperature": temp,
                "heart_rate": hr,
                "spo2": spo2,
                "water_intake": water,
                "sleep_hours": sleep,
                "mobility": mobility,
                "nutrition": nutrition,
                "participation": participation,
                "activity": activity,
                "incident": 1 if has_incident else 0,
                "notes": notes
            }

            is_valid, errors = validate_observation_dict(obs_dict)

            if not is_valid:
                for err in errors:
                    st.error(f"❌ {err}")
            else:
                try:
                    time_str = obs_time.strftime("%H:%M")
                    execute_write("""
                        INSERT OR REPLACE INTO daily_observations
                        (patient_id, caregiver_id, date, observation_time, temperature, blood_pressure,
                         heart_rate, spo2, water_intake, sleep_hours, mood_behavior, symptoms,
                         mobility, nutrition, participation, activity, incident, notes)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        patient_id, user_id, obs_dict["date"], time_str,
                        temp, bp, hr, spo2, water, sleep, mood, symptoms,
                        mobility, nutrition, participation, activity,
                        1 if has_incident else 0, notes
                    ))

                    if has_incident:
                        execute_write("""
                            INSERT INTO incidents (patient_id, date, incident_type, severity, description)
                            VALUES (?, ?, ?, ?, ?)
                        """, (
                            patient_id, obs_dict["date"], "Daily Observation Alert", "Medium",
                            notes if notes else "Incident reported during daily observation entry."
                        ))

                    st.success(f"✅ Daily observation recorded for '{selected_patient_label}' on {obs_dict['date']}!")
                except Exception as e:
                    st.error(f"Failed to save observation: {str(e)}")
