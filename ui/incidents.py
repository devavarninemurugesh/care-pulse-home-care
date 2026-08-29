import streamlit as st
from datetime import datetime
from utils.database import query_to_dataframe, execute_write
from utils.security import filter_assigned_patients_df, check_patient_access

def render_incidents():
    st.markdown('<div class="header-title">Incidents Log</div>', unsafe_allow_html=True)
    st.markdown('<div class="header-subtitle">Record and review care events, falls, or mobility concerns for safety tracking.</div>', unsafe_allow_html=True)

    user_role = st.session_state.get("role", "Caregiver")
    user_id = st.session_state.get("user_id", "U001")

    # Fetch patients accessible to current user
    all_patients_df = query_to_dataframe("""
        SELECT patient_id, name, assigned_caregiver_id 
        FROM patients 
        ORDER BY name ASC
    """)
    patients_df = filter_assigned_patients_df(user_id, user_role, all_patients_df)

    if patients_df.empty:
        if user_role == "Caregiver":
            st.info("ℹ️ No patients are currently assigned to you.")
        else:
            st.warning("No patients found.")
        return

    patient_map = {f"{row['name']} ({row['patient_id']})": row['patient_id'] for _, row in patients_df.iterrows()}

    tab1, tab2 = st.tabs(["➕ Record Incident", "📋 Incident History Log"])

    with tab1:
        with st.form("new_incident_form", clear_on_submit=True):
            col1, col2 = st.columns(2)
            selected_patient = col1.selectbox("Patient", list(patient_map.keys()))
            pid = patient_map[selected_patient]

            # Pre-check access permissions
            is_auth, code, msg = check_patient_access(user_id, user_role, pid)
            if not is_auth:
                st.error(f"⛔ {msg}")
                st.form_submit_button("Form Disabled", disabled=True)
            else:
                inc_date = col2.date_input("Incident Date", value=datetime.now().date())

                col3, col4 = st.columns(2)
                inc_type = col3.selectbox("Incident Type", ["Fall / Stumble", "Meal Refusal", "Mobility Limitation", "Behavioral / Mood", "Medication Delay", "Other"])
                severity = col4.selectbox("Severity Level", ["Low", "Medium", "High", "Critical"])

                description = st.text_area("Incident Details", placeholder="Describe what occurred and actions taken...").strip()

                submitted = st.form_submit_button("🚨 Save Incident Report", type="primary")

                if submitted:
                    is_auth, code, msg = check_patient_access(user_id, user_role, pid)
                    if not is_auth:
                        st.error(f"⛔ {msg}")
                    elif not description:
                        st.error("Please provide details of the incident.")
                    else:
                        try:
                            execute_write("""
                                INSERT INTO incidents (patient_id, date, incident_type, severity, description)
                                VALUES (?, ?, ?, ?, ?)
                            """, (pid, inc_date.strftime("%Y-%m-%d"), inc_type, severity, description))
                            
                            st.success(f"✅ Incident report logged for '{selected_patient}' on {inc_date}.")
                        except Exception as e:
                            st.error(f"Failed to log incident: {str(e)}")

    with tab2:
        # Query incidents strictly filtered by role patient permissions
        if user_role == "Caregiver":
            query = """
                SELECT i.incident_id, p.name as patient_name, i.patient_id, i.date, i.incident_type, i.severity, i.description, i.created_at
                FROM incidents i
                JOIN patients p ON i.patient_id = p.patient_id
                WHERE p.assigned_caregiver_id = ?
                ORDER BY i.date DESC
            """
            incidents_df = query_to_dataframe(query, (user_id,))
        else:
            query = """
                SELECT i.incident_id, p.name as patient_name, i.patient_id, i.date, i.incident_type, i.severity, i.description, i.created_at
                FROM incidents i
                JOIN patients p ON i.patient_id = p.patient_id
                ORDER BY i.date DESC
            """
            incidents_df = query_to_dataframe(query)

        if incidents_df.empty:
            st.info("No incident records found.")
        else:
            sev_filter = st.selectbox("Filter by Severity", ["All Severities", "Low", "Medium", "High", "Critical"])
            filtered_inc = incidents_df.copy()
            if sev_filter != "All Severities":
                filtered_inc = filtered_inc[filtered_inc["severity"] == sev_filter]

            st.dataframe(filtered_inc, use_container_width=True, hide_index=True)
