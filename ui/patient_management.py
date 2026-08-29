import streamlit as st
import pandas as pd
from datetime import datetime
from utils.database import query_to_dataframe, execute_write
from utils.security import (
    has_permission,
    can_access_patient,
    filter_assigned_patients_df
)

def render_patient_management():
    user_role = st.session_state.get("role", "Admin")
    user_id = st.session_state.get("user_id", "U004")

    page_title = "My Assigned Patients" if user_role == "Caregiver" else "Patient Management & Profiles"
    st.markdown(f'<div class="header-title">{page_title}</div>', unsafe_allow_html=True)
    st.markdown('<div class="header-subtitle">View patient demographic profiles, emergency contacts, medical history, and care assignments.</div>', unsafe_allow_html=True)

    # Fetch Caregiver Options for Admin/Staff assignment
    caregivers_df = query_to_dataframe("SELECT user_id, full_name FROM users WHERE role = 'Caregiver' ORDER BY full_name ASC")
    caregiver_options = {"Unassigned": None}
    for _, c in caregivers_df.iterrows():
        caregiver_options[c["full_name"]] = c["user_id"]

    # 1. PATIENT REGISTRATION FORM (Admin, Staff, or Caregiver Self-Registration)
    can_register = has_permission(user_role, "patient.create") or has_permission(user_role, "patient.register_assigned")

    if can_register:
        with st.expander("➕ Register New Patient Profile", expanded=False):
            with st.form("register_patient_form", clear_on_submit=True):
                st.subheader("Patient Demographic & Administrative Information")
                c1, c2, c3 = st.columns(3)

                # Auto-generate or input Patient ID
                default_pid = f"P{int(datetime.now().timestamp()) % 100000:03d}"
                pid = c1.text_input("Patient ID (Unique)", default_pid).strip().upper()
                name = c2.text_input("Full Name", "").strip()
                age = c3.number_input("Age", min_value=1, max_value=120, value=75)

                c4, c5, c6 = st.columns(3)
                dob = c4.date_input("Date of Birth", value=datetime(1950, 1, 1).date())
                gender = c5.selectbox("Gender", ["Female", "Male", "Other", "Prefer not to say"])
                status = c6.selectbox("Status", ["Active", "Inactive"])

                address = st.text_input("Home Address", "").strip()

                st.subheader("Emergency Contact Details")
                e1, e2 = st.columns(2)
                em_name = e1.text_input("Emergency Contact Name & Relationship", "").strip()
                em_phone = e2.text_input("Emergency Contact Phone Number", "").strip()

                st.subheader("Medical Background & Care Protocol")
                m1, m2 = st.columns(2)
                medical_history = m1.text_area("Medical History", placeholder="e.g. Hypertension, History of Knee Replacement").strip()
                existing_conditions = m2.text_area("Existing Conditions", placeholder="e.g. Type 2 Diabetes, Mild Memory Impairment").strip()

                m3, m4 = st.columns(2)
                allergies = m3.text_input("Allergies", placeholder="e.g. Penicillin, Latex, None Known").strip()
                medications = m4.text_area("Current Medications", placeholder="e.g. Lisinopril 10mg, Metformin 500mg").strip()

                care_plan = st.text_input("Care Plan Overview", "Standard Daily Home Care Protocol").strip()

                # Caregiver Auto-Assignment Rule
                if user_role == "Caregiver":
                    assigned_cg_id = user_id
                    st.info(f"ℹ️ **Caregiver Auto-Assignment:** This patient will be automatically assigned to you (`{st.session_state.full_name}`).")
                else:
                    assigned_cg_label = st.selectbox("Assign Caregiver", list(caregiver_options.keys()))
                    assigned_cg_id = caregiver_options[assigned_cg_label]

                submitted = st.form_submit_button("💾 Register Patient Profile", type="primary")

                if submitted:
                    if not pid or not name:
                        st.error("Patient ID and Full Name are required fields.")
                    else:
                        check_df = query_to_dataframe("SELECT patient_id FROM patients WHERE patient_id = ?", (pid,))
                        if not check_df.empty:
                            st.error(f"Patient ID '{pid}' already exists in database.")
                        else:
                            try:
                                execute_write("""
                                    INSERT INTO patients (
                                        patient_id, name, age, dob, gender, address,
                                        emergency_contact_name, emergency_contact_phone,
                                        medical_history, existing_conditions, allergies,
                                        current_medications, care_plan, assigned_caregiver_id, status
                                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                                """, (
                                    pid, name, age, dob.strftime("%Y-%m-%d"), gender, address,
                                    em_name, em_phone, medical_history, existing_conditions,
                                    allergies, medications, care_plan, assigned_cg_id, status
                                ))

                                st.success(f"🎉 Patient '{name}' ({pid}) successfully registered!")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Error registering patient: {str(e)}")

    st.markdown("---")

    # 2. PATIENT ROSTER TABLE & MANAGEMENT GRID
    all_patients_df = query_to_dataframe("""
        SELECT p.patient_id, p.name, p.age, p.dob, p.gender, p.address,
               p.emergency_contact_name, p.emergency_contact_phone,
               p.medical_history, p.existing_conditions, p.allergies,
               p.current_medications, p.care_plan, p.assigned_caregiver_id, p.status,
               u.full_name as caregiver_name
        FROM patients p
        LEFT JOIN users u ON p.assigned_caregiver_id = u.user_id
        ORDER BY p.name ASC
    """)

    # Filter assigned patients for Caregivers
    filtered_patients = filter_assigned_patients_df(user_id, user_role, all_patients_df)

    if filtered_patients.empty:
        if user_role == "Caregiver":
            st.info("ℹ️ No patients are currently assigned to you.")
        else:
            st.warning("No patients found in database.")
        return

    # Search & Filters
    f1, f2 = st.columns([2, 3])
    status_filter = f1.selectbox("Filter by Status", ["All Statuses", "Active", "Inactive"])
    search_q = f2.text_input("Search Name, ID, or Caregiver", "")

    filtered = filtered_patients.copy()
    if status_filter != "All Statuses":
        filtered = filtered[filtered["status"] == status_filter]

    if search_q:
        q = search_q.strip().lower()
        filtered = filtered[
            filtered["name"].str.lower().str.contains(q) |
            filtered["patient_id"].str.lower().str.contains(q) |
            filtered["caregiver_name"].fillna("").str.lower().str.contains(q)
        ]

    st.subheader(f"Patient Roster ({len(filtered)} records)")

    can_edit = has_permission(user_role, "patient.edit")
    can_deactivate = has_permission(user_role, "patient.deactivate")
    can_reassign = has_permission(user_role, "patient.reassign")

    # Table Cards Display
    for _, p in filtered.iterrows():
        pid = p["patient_id"]
        status_color = "#16a34a" if p["status"] == "Active" else "#64748b"

        with st.container():
            st.markdown(f"""
                <div class="care-card">
                    <div style="display: flex; justify-content: space-between; align-items: center;">
                        <div>
                            <span style="font-size: 1.15rem; font-weight: 700; color: #0f172a;">{p['name']}</span>
                            <span style="color: #64748b; font-size: 0.9rem; margin-left: 10px;">ID: {pid} | Age: {p['age']} | Gender: {p['gender']}</span>
                        </div>
                        <div>
                            <span style="background-color: {status_color}22; color: {status_color}; font-weight: 600; padding: 4px 10px; border-radius: 12px; font-size: 0.85rem;">
                                {p['status']}
                            </span>
                        </div>
                    </div>
                    <div style="color: #475569; font-size: 0.9rem; margin-top: 6px;">
                        <strong>Caregiver:</strong> {p['caregiver_name'] or 'Unassigned'} | <strong>Emergency Contact:</strong> {p['emergency_contact_name'] or 'N/A'} ({p['emergency_contact_phone'] or 'N/A'})
                    </div>
                </div>
            """, unsafe_allow_html=True)

            a_col1, a_col2, a_col3, _ = st.columns([2, 2, 2, 6])

            if a_col1.button("👁️ View Profile", key=f"v_{pid}"):
                st.session_state.selected_patient_id = pid
                st.session_state.active_page = "Patient Details"
                st.rerun()

            if can_edit:
                if a_col2.button("✏️ Edit", key=f"e_{pid}"):
                    st.session_state[f"editing_{pid}"] = not st.session_state.get(f"editing_{pid}", False)

            if can_deactivate:
                toggle_label = "Deactivate" if p["status"] == "Active" else "Reactivate"
                if a_col3.button(f"🛑 {toggle_label}", key=f"d_{pid}"):
                    new_st = "Inactive" if p["status"] == "Active" else "Active"
                    execute_write("UPDATE patients SET status = ? WHERE patient_id = ?", (new_st, pid))
                    st.success(f"Patient {pid} status updated to {new_st}.")
                    st.rerun()

            # Inline Edit Expander
            if st.session_state.get(f"editing_{pid}", False) and can_edit:
                with st.form(f"edit_form_{pid}"):
                    st.markdown(f"#### Edit Patient Profile — {p['name']} ({pid})")
                    ep1, ep2, ep3 = st.columns(3)
                    e_name = ep1.text_input("Name", p["name"])
                    e_age = ep2.number_input("Age", value=int(p["age"]))
                    e_plan = ep3.text_input("Care Plan", p["care_plan"])

                    ep4, ep5 = st.columns(2)
                    e_em_name = ep4.text_input("Emergency Contact", p["emergency_contact_name"] or "")
                    e_em_phone = ep5.text_input("Emergency Phone", p["emergency_contact_phone"] or "")

                    e_history = st.text_area("Medical History", p["medical_history"] or "")
                    e_meds = st.text_area("Medications", p["current_medications"] or "")

                    if can_reassign:
                        curr_cg_name = p["caregiver_name"] if p["caregiver_name"] in caregiver_options else "Unassigned"
                        new_cg_name = st.selectbox("Assigned Caregiver", list(caregiver_options.keys()), index=list(caregiver_options.keys()).index(curr_cg_name))
                        new_cg_id = caregiver_options[new_cg_name]
                    else:
                        new_cg_id = p["assigned_caregiver_id"]

                    if st.form_submit_button("Save Profile Changes"):
                        execute_write("""
                            UPDATE patients SET
                            name = ?, age = ?, care_plan = ?, emergency_contact_name = ?,
                            emergency_contact_phone = ?, medical_history = ?, current_medications = ?,
                            assigned_caregiver_id = ?
                            WHERE patient_id = ?
                        """, (e_name, e_age, e_plan, e_em_name, e_em_phone, e_history, e_meds, new_cg_id, pid))
                        st.session_state[f"editing_{pid}"] = False
                        st.success(f"Profile updated for {pid}.")
                        st.rerun()

            st.write("")
