import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from utils.database import query_to_dataframe
from utils.security import check_patient_access
from analysis.trend_analysis import evaluate_patient_trend
from utils.helpers import render_status_badge

def render_patient_details():
    patient_id = st.session_state.get("selected_patient_id", "P001")
    user_role = st.session_state.get("role", "Admin")
    user_id = st.session_state.get("user_id", "U004")

    # BACKEND DATA ISOLATION CHECK (403 Forbidden Protection)
    is_authorized, status_code, err_msg = check_patient_access(user_id, user_role, patient_id)

    if not is_authorized:
        st.markdown('<div class="header-title" style="color: #dc3545;">Access Denied — 403 Forbidden</div>', unsafe_allow_html=True)
        st.error(f"⛔ {err_msg}")
        st.info("Role-Based Access Control (RBAC) prevents unauthorized viewing or modification of patient records.")
        back_label = "← Return to My Patients" if user_role == "Caregiver" else "← Return to Roster"
        if st.button(back_label):
            st.session_state.active_page = "My Patients" if user_role == "Caregiver" else "Patients"
            st.rerun()
        return

    # Fetch complete patient profile
    patient_df = query_to_dataframe("""
        SELECT p.patient_id, p.name, p.age, p.dob, p.gender, p.address,
               p.emergency_contact_name, p.emergency_contact_phone,
               p.medical_history, p.existing_conditions, p.allergies,
               p.current_medications, p.care_plan, p.assigned_caregiver_id, p.status,
               u.full_name as caregiver_name
        FROM patients p
        LEFT JOIN users u ON p.assigned_caregiver_id = u.user_id
        WHERE p.patient_id = ?
    """, (patient_id,))

    if patient_df.empty:
        st.error(f"Patient ID '{patient_id}' not found.")
        return

    patient = patient_df.iloc[0]

    # Navigation header
    top_col1, top_col2 = st.columns([1, 6])
    back_label = "← Patients Roster" if user_role != "Caregiver" else "← My Patients"
    if top_col1.button(back_label):
        st.session_state.active_page = "Patients" if user_role != "Caregiver" else "My Patients"
        st.rerun()

    st.markdown(f"## {patient['name']} (ID: {patient['patient_id']})")

    # 1. PERMANENT PATIENT PROFILE CARD
    st.markdown("### 📋 Permanent Patient Profile & Care Assignment")
    
    st.markdown(f"""
        <div class="care-card">
            <div style="display: flex; justify-content: space-between; align-items: flex-start;">
                <div>
                    <h3 style="margin: 0; color: #0f172a;">{patient['name']}</h3>
                    <p style="color: #64748b; margin-top: 4px; font-size: 0.95rem;">
                        <strong>Patient ID:</strong> {patient['patient_id']} | 
                        <strong>Age:</strong> {patient['age']} | 
                        <strong>DOB:</strong> {patient['dob'] or 'N/A'} | 
                        <strong>Gender:</strong> {patient['gender']}
                    </p>
                </div>
                <div>
                    <span style="background-color: #e2e8f0; color: #334155; font-weight: 600; padding: 6px 12px; border-radius: 12px;">
                        Status: {patient['status']}
                    </span>
                </div>
            </div>
            <hr style="margin: 12px 0; border: none; border-top: 1px solid #e2e8f0;"/>
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 15px; font-size: 0.92rem; color: #334155;">
                <div>
                    <p><strong>🏠 Address:</strong> {patient['address'] or 'N/A'}</p>
                    <p><strong>🚨 Emergency Contact:</strong> {patient['emergency_contact_name'] or 'N/A'} ({patient['emergency_contact_phone'] or 'N/A'})</p>
                    <p><strong>👩‍⚕️ Assigned Caregiver:</strong> {patient['caregiver_name'] or 'Unassigned'}</p>
                    <p><strong>📝 Care Plan:</strong> {patient['care_plan']}</p>
                </div>
                <div>
                    <p><strong>🩺 Medical History:</strong> {patient['medical_history'] or 'None recorded'}</p>
                    <p><strong>⚠️ Existing Conditions:</strong> {patient['existing_conditions'] or 'None recorded'}</p>
                    <p><strong>🚫 Allergies:</strong> {patient['allergies'] or 'None reported'}</p>
                    <p><strong>💊 Current Medications:</strong> {patient['current_medications'] or 'None recorded'}</p>
                </div>
            </div>
        </div>
    """, unsafe_allow_html=True)

    st.markdown("---")

    # 2. DAILY OBSERVATIONS & VITAL SIGNS HISTORY
    obs_df = query_to_dataframe("""
        SELECT date, observation_time, temperature, blood_pressure, heart_rate, spo2,
               water_intake, sleep_hours, mood_behavior, symptoms,
               mobility, nutrition, participation, activity, incident, notes, caregiver_id
        FROM daily_observations
        WHERE patient_id = ?
        ORDER BY date ASC
    """, (patient_id,))

    if obs_df.empty:
        st.info("No daily observations recorded yet for this patient.")
        return

    obs_df["date"] = pd.to_datetime(obs_df["date"])

    # Trend Evaluation Signal
    eval_res = evaluate_patient_trend(obs_df)
    st.markdown("### 📊 Observational Trend & AI Signal Summary")
    st.markdown(render_status_badge(eval_res["status_label"], eval_res["status_icon"]), unsafe_allow_html=True)
    st.info(eval_res["summary_text"])

    # Indicator Metric Summary Cards
    indicators = eval_res["metrics"].get("indicators", {})
    m_col1, m_col2, m_col3, m_col4 = st.columns(4)
    cols = [m_col1, m_col2, m_col3, m_col4]
    metric_keys = [("mobility", "🚶 Walking", "/10"), ("nutrition", "🍛 Food Intake", "%"), 
                   ("participation", "👥 Participation", "/10"), ("activity", "⚡ Activity", "/10")]

    for idx, (key, label, unit) in enumerate(metric_keys):
        info = indicators.get(key, {})
        col = cols[idx]
        with col:
            st.markdown(f"#### {label}")
            latest = info.get("latest_value")
            baseline = info.get("baseline_14d_avg")
            change = info.get("pct_change", 0.0)

            latest_str = f"{latest}{unit}" if latest is not None else "N/A"
            baseline_str = f"{baseline}{unit}" if baseline is not None else "N/A"
            delta_str = f"{change:+.1f}%" if change != 0.0 else "0.0%"
            delta_color = "normal" if change >= -10 else "inverse"

            st.metric(
                label=f"Usual Baseline: {baseline_str}",
                value=latest_str,
                delta=delta_str,
                delta_color=delta_color
            )

    st.markdown("---")

    # Plotly Longitudinal Trend Chart
    st.subheader("Longitudinal Trend Analysis")
    time_range = st.radio(
        "Time Horizon",
        ["7 Days", "14 Days", "30 Days", "90 Days", "All History"],
        index=3,
        horizontal=True
    )

    max_date = obs_df["date"].max()
    if time_range == "7 Days":
        min_date = max_date - pd.Timedelta(days=7)
    elif time_range == "14 Days":
        min_date = max_date - pd.Timedelta(days=14)
    elif time_range == "30 Days":
        min_date = max_date - pd.Timedelta(days=30)
    elif time_range == "90 Days":
        min_date = max_date - pd.Timedelta(days=90)
    else:
        min_date = obs_df["date"].min()

    filtered_obs = obs_df[obs_df["date"] >= min_date].copy()

    if len(filtered_obs) > 60:
        filtered_obs = filtered_obs.set_index("date").resample("W-MON").mean(numeric_only=True).reset_index()

    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=("Walking (Mobility 0-10)", "Food Intake (Nutrition %)", 
                        "Participation (0-10)", "General Activity (0-10)"),
        vertical_spacing=0.15,
        horizontal_spacing=0.10
    )

    fig.add_trace(go.Scatter(x=filtered_obs["date"], y=filtered_obs["mobility"], mode="lines+markers", name="Walking", line=dict(color="#2563eb", width=3)), row=1, col=1)
    fig.add_trace(go.Scatter(x=filtered_obs["date"], y=filtered_obs["nutrition"], mode="lines+markers", name="Food Intake", line=dict(color="#16a34a", width=3)), row=1, col=2)
    fig.add_trace(go.Scatter(x=filtered_obs["date"], y=filtered_obs["participation"], mode="lines+markers", name="Participation", line=dict(color="#9333ea", width=3)), row=2, col=1)
    fig.add_trace(go.Scatter(x=filtered_obs["date"], y=filtered_obs["activity"], mode="lines+markers", name="Activity", line=dict(color="#ea580c", width=3)), row=2, col=2)

    fig.update_layout(height=520, showlegend=False, margin=dict(l=20, r=20, t=40, b=20), hovermode="x unified")
    st.plotly_chart(fig, use_container_width=True)

    # 3. EXPANDED VITAL SIGNS & OBSERVATIONS HISTORY TABLE
    col_obs, col_inc = st.columns([3, 2])

    with col_obs:
        st.subheader("Recent Daily Observations & Vital Signs")
        display_obs = obs_df.sort_values("date", ascending=False).head(10).copy()
        display_obs["date"] = display_obs["date"].dt.strftime("%Y-%m-%d")
        
        # Display expanded vitals table
        st.dataframe(
            display_obs[[
                "date", "observation_time", "temperature", "blood_pressure", "heart_rate",
                "spo2", "water_intake", "sleep_hours", "mobility", "nutrition", "incident", "notes"
            ]],
            use_container_width=True,
            hide_index=True
        )

    with col_inc:
        st.subheader("Recent Incident Log")
        incidents_df = query_to_dataframe("""
            SELECT date, incident_type, severity, description
            FROM incidents
            WHERE patient_id = ?
            ORDER BY date DESC
            LIMIT 5
        """, (patient_id,))

        if incidents_df.empty:
            st.write("No incidents recorded for this patient.")
        else:
            st.dataframe(incidents_df, use_container_width=True, hide_index=True)
