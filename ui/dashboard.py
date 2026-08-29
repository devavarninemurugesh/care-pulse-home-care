import streamlit as st
import pandas as pd
from utils.database import query_to_dataframe
from utils.security import filter_assigned_patients_df
from analysis.trend_analysis import evaluate_patient_trend
from utils.helpers import render_status_badge

def render_dashboard():
    st.markdown('<div class="header-title">CARE PULSE</div>', unsafe_allow_html=True)
    st.markdown('<div class="header-subtitle">Smart Home-Care Monitoring & Early Decline Detection</div>', unsafe_allow_html=True)

    user_role = st.session_state.get("role", "Caregiver")
    user_id = st.session_state.get("user_id", "U001")

    # 1. Fetch Patients and assigned caregivers
    all_patients_df = query_to_dataframe("""
        SELECT p.patient_id, p.name, p.age, p.care_plan, p.assigned_caregiver_id, p.status, u.full_name as caregiver_name
        FROM patients p
        LEFT JOIN users u ON p.assigned_caregiver_id = u.user_id
        ORDER BY p.name ASC
    """)

    # Apply RBAC filtering for Caregivers
    patients_df = filter_assigned_patients_df(user_id, user_role, all_patients_df)

    if patients_df.empty:
        if user_role == "Caregiver":
            st.info("You do not currently have any care recipients assigned to you.")
        else:
            st.warning("No patient records found in database.")
        return

    # Evaluate status for visible patients
    patient_statuses = []
    
    all_obs_df = query_to_dataframe("""
        SELECT patient_id, date, mobility, nutrition, participation, activity, incident
        FROM daily_observations
        ORDER BY date ASC
    """)

    obs_by_patient = {pid: group for pid, group in all_obs_df.groupby("patient_id")}

    for idx, p in patients_df.iterrows():
        pid = p["patient_id"]
        p_obs = obs_by_patient.get(pid, pd.DataFrame())
        eval_res = evaluate_patient_trend(p_obs)

        patient_statuses.append({
            "patient_id": pid,
            "name": p["name"],
            "age": p["age"],
            "status": p["status"],
            "caregiver": p["caregiver_name"] or "Unassigned",
            "care_plan": p["care_plan"],
            "status_code": eval_res["status_code"],
            "status_label": eval_res["status_label"],
            "status_icon": eval_res["status_icon"],
            "badge_html": render_status_badge(eval_res["status_label"], eval_res["status_icon"]),
            "summary": eval_res["summary_text"],
            "requires_review": eval_res["requires_review"]
        })

    status_df = pd.DataFrame(patient_statuses)

    # Top KPI Metrics Cards
    col1, col2, col3, col4 = st.columns(4)
    total_count = len(status_df)
    well_count = len(status_df[status_df["status_code"] == "DOING_WELL"])
    review_count = len(status_df[status_df["status_code"] == "NEEDS_REVIEW"])
    urgent_count = len(status_df[status_df["status_code"] == "URGENT_REVIEW"])

    col1.metric("Monitored Patients", total_count)
    col2.metric("🟢 Doing Well", well_count)
    col3.metric("🟠 Needing Review", review_count)
    col4.metric("🔴 Urgent Review", urgent_count)

    st.markdown("---")

    # Filter Controls
    f_col1, f_col2, f_col3 = st.columns([2, 2, 3])
    
    status_filter = f_col1.selectbox(
        "Filter by Review Signal",
        ["All Signals", "🟢 Doing Well", "🟠 Needs Review", "🔴 Urgent Review", "🟡 Missing Information", "⚠️ Data May Be Old"]
    )
    
    search_query = f_col2.text_input("Search Patient Name or ID", "")

    # Apply filters
    filtered = status_df.copy()
    if status_filter != "All Signals":
        icon_part = status_filter.split(" ")[0]
        filtered = filtered[filtered["status_icon"] == icon_part]

    if search_query:
        query_str = search_query.strip().lower()
        filtered = filtered[
            filtered["name"].str.lower().str.contains(query_str) | 
            filtered["patient_id"].str.lower().str.contains(query_str)
        ]

    st.subheader(f"Assigned Patients Overview ({len(filtered)} records)")

    # Grid Display
    for _, row in filtered.iterrows():
        with st.container():
            st.markdown(f"""
                <div class="care-card">
                    <div style="display: flex; justify-content: space-between; align-items: center;">
                        <div>
                            <span style="font-size: 1.2rem; font-weight: 700; color: #0f172a;">{row['name']}</span>
                            <span style="color: #64748b; font-size: 0.9rem; margin-left: 10px;">ID: {row['patient_id']} | Age: {row['age']}</span>
                        </div>
                        <div>{row['badge_html']}</div>
                    </div>
                    <div style="color: #475569; font-size: 0.9rem; margin-top: 6px;">
                        <strong>Care Plan:</strong> {row['care_plan']} | <strong>Caregiver:</strong> {row['caregiver']}
                    </div>
                    <div style="color: #334155; font-size: 0.92rem; margin-top: 8px; font-style: italic;">
                        "{row['summary']}"
                    </div>
                </div>
            """, unsafe_allow_html=True)

            btn_col1, btn_col2, _ = st.columns([2, 2, 6])
            if btn_col1.button(f"View Profile", key=f"prof_{row['patient_id']}"):
                st.session_state.selected_patient_id = row['patient_id']
                st.session_state.active_page = "Patient Details"
                st.rerun()

            if row["requires_review"] and user_role in ("Admin", "Supervisor", "Authorized Staff"):
                if btn_col2.button(f"🔍 Evidence Breakdown", key=f"evid_{row['patient_id']}"):
                    st.session_state.selected_patient_id = row['patient_id']
                    st.session_state.active_page = "Evidence View"
                    st.rerun()

            st.write("")
