import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from utils.database import query_to_dataframe
from utils.security import filter_assigned_patients_df

def render_my_observations():
    st.markdown('<div class="header-title">My Submitted Daily Observations Log</div>', unsafe_allow_html=True)
    st.markdown('<div class="header-subtitle">Review, search, and audit historical daily vital sign records and caregiver shift observations.</div>', unsafe_allow_html=True)

    user_role = st.session_state.get("role", "Caregiver")
    user_id = st.session_state.get("user_id", "U001")

    # Fetch patients accessible to user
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
            st.warning("No patients found in database.")
        return

    patient_options = {"All Assigned Patients": "ALL"}
    for _, row in patients_df.iterrows():
        patient_options[f"{row['name']} ({row['patient_id']})"] = row['patient_id']

    # Filter Controls
    c1, c2, c3 = st.columns([2, 2, 3])
    selected_p_label = c1.selectbox("Filter by Patient", list(patient_options.keys()))
    selected_pid = patient_options[selected_p_label]

    days_back = c2.selectbox("Time Horizon", ["Last 7 Days", "Last 14 Days", "Last 30 Days", "Last 90 Days", "All Time"], index=2)
    search_q = c3.text_input("Search Notes or Symptoms", "").strip().lower()

    # Calculate date filter cutoff
    cutoff_date = None
    now_date = datetime.now().date()
    if days_back == "Last 7 Days":
        cutoff_date = now_date - timedelta(days=7)
    elif days_back == "Last 14 Days":
        cutoff_date = now_date - timedelta(days=14)
    elif days_back == "Last 30 Days":
        cutoff_date = now_date - timedelta(days=30)
    elif days_back == "Last 90 Days":
        cutoff_date = now_date - timedelta(days=90)

    # Build SQL Query based on role and filters
    query_parts = ["""
        SELECT o.observation_id, o.patient_id, p.name as patient_name, o.caregiver_id, u.full_name as caregiver_name,
               o.date, o.observation_time, o.temperature, o.blood_pressure, o.heart_rate, o.spo2,
               o.water_intake, o.sleep_hours, o.mood_behavior, o.symptoms,
               o.mobility, o.nutrition, o.participation, o.activity, o.incident, o.notes, o.created_at
        FROM daily_observations o
        JOIN patients p ON o.patient_id = p.patient_id
        LEFT JOIN users u ON o.caregiver_id = u.user_id
        WHERE 1=1
    """]
    params = []

    # Caregiver filtering
    if user_role == "Caregiver":
        query_parts.append("AND p.assigned_caregiver_id = ?")
        params.append(user_id)

    if selected_pid != "ALL":
        query_parts.append("AND o.patient_id = ?")
        params.append(selected_pid)

    if cutoff_date:
        query_parts.append("AND o.date >= ?")
        params.append(cutoff_date.strftime("%Y-%m-%d"))

    query_parts.append("ORDER BY o.date DESC, o.observation_time DESC")

    full_query = " ".join(query_parts)
    obs_df = query_to_dataframe(full_query, tuple(params))

    if search_q and not obs_df.empty:
        obs_df = obs_df[
            obs_df["notes"].fillna("").str.lower().str.contains(search_q) |
            obs_df["symptoms"].fillna("").str.lower().str.contains(search_q) |
            obs_df["patient_name"].str.lower().str.contains(search_q)
        ]

    # Summary Metrics Cards
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Logged Entries", len(obs_df))
    m2.metric("Incident Alerts", int(obs_df["incident"].sum()) if not obs_df.empty and "incident" in obs_df.columns else 0)
    
    avg_walk = round(obs_df["mobility"].mean(), 1) if not obs_df.empty and "mobility" in obs_df.columns and pd.notna(obs_df["mobility"].mean()) else "N/A"
    avg_food = round(obs_df["nutrition"].mean(), 1) if not obs_df.empty and "nutrition" in obs_df.columns and pd.notna(obs_df["nutrition"].mean()) else "N/A"
    m3.metric("Avg Walking Score", f"{avg_walk}/10" if avg_walk != "N/A" else "N/A")
    m4.metric("Avg Food Intake", f"{avg_food}%" if avg_food != "N/A" else "N/A")

    st.markdown("---")

    if obs_df.empty:
        st.info("ℹ️ No daily observations found matching your search filters.")
        return

    st.subheader(f"Observation Records History ({len(obs_df)} entries)")

    # Display Options: Detailed Cards or Compact Table
    view_mode = st.radio("Display Mode", ["📋 Detailed Entry Cards", "📊 Data Table View"], horizontal=True)

    if view_mode == "📊 Data Table View":
        display_df = obs_df[[
            "date", "observation_time", "patient_name", "patient_id", "temperature",
            "blood_pressure", "heart_rate", "spo2", "mobility", "nutrition", "incident", "notes"
        ]].copy()
        st.dataframe(display_df, use_container_width=True, hide_index=True)
    else:
        for _, row in obs_df.iterrows():
            inc_badge = "🚨 INCIDENT RECORDED" if row["incident"] == 1 else "🟢 NORMAL VISIT"
            inc_bg = "#fee2e2" if row["incident"] == 1 else "#f1f5f9"
            inc_color = "#991b1b" if row["incident"] == 1 else "#334155"

            with st.container():
                st.markdown(f"""
                    <div class="care-card">
                        <div style="display: flex; justify-content: space-between; align-items: flex-start;">
                            <div>
                                <span style="font-size: 1.15rem; font-weight: 800; color: #0f172a;">{row['patient_name']}</span>
                                <span style="color: #64748b; font-size: 0.9rem; margin-left: 8px;">(ID: {row['patient_id']})</span>
                                <div style="color: #475569; font-size: 0.85rem; margin-top: 2px;">
                                    📅 <strong>Date:</strong> {row['date']} at {row['observation_time'] or '10:00'} | 👤 <strong>Logged By:</strong> {row['caregiver_name'] or 'Caregiver'}
                                </div>
                            </div>
                            <div>
                                <span style="background-color: {inc_bg}; color: {inc_color}; font-weight: 700; padding: 4px 10px; border-radius: 12px; font-size: 0.8rem;">
                                    {inc_badge}
                                </span>
                            </div>
                        </div>
                        <hr style="margin: 10px 0; border: none; border-top: 1px solid #e2e8f0;"/>
                        <div style="display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; font-size: 0.88rem; color: #334155; margin-bottom: 8px;">
                            <div>🌡️ <strong>Temp:</strong> {row['temperature'] or 'N/A'} °F</div>
                            <div>💓 <strong>BP/HR:</strong> {row['blood_pressure'] or 'N/A'} | {row['heart_rate'] or 'N/A'} BPM</div>
                            <div>🫁 <strong>SpO2:</strong> {row['spo2'] or 'N/A'}%</div>
                            <div>😴 <strong>Sleep:</strong> {row['sleep_hours'] or 'N/A'} hrs</div>
                        </div>
                        <div style="display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; font-size: 0.88rem; color: #334155; margin-bottom: 8px;">
                            <div>🚶 <strong>Walking:</strong> {row['mobility'] or 'N/A'}/10</div>
                            <div>🍛 <strong>Food:</strong> {row['nutrition'] or 'N/A'}%</div>
                            <div>⚡ <strong>Activity:</strong> {row['activity'] or 'N/A'}/10</div>
                            <div>😊 <strong>Mood:</strong> {row['mood_behavior'] or 'Normal'}</div>
                        </div>
                        <div style="color: #475569; font-size: 0.9rem; font-style: italic; background: #f8fafc; padding: 8px 12px; border-radius: 8px; border: 1px solid #f1f5f9;">
                            "{row['notes'] or 'No shift notes recorded.'}"
                        </div>
                    </div>
                """, unsafe_allow_html=True)
