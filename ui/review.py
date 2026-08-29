import streamlit as st
import pandas as pd
from utils.database import query_to_dataframe, execute_write
from analysis.trend_analysis import evaluate_patient_trend

def render_staff_review():
    st.markdown('<div class="header-title">Authorized Staff Review Portal</div>', unsafe_allow_html=True)
    st.markdown('<div class="header-subtitle">Evaluate decline review signals, document clinical observations, and record administrative actions.</div>', unsafe_allow_html=True)

    user_role = st.session_state.get("role", "Authorized Staff")
    reviewer_id = st.session_state.get("user_id", "U003")

    # Fetch patients requiring review or all patients
    patients_df = query_to_dataframe("""
        SELECT p.patient_id, p.name, p.age, p.care_plan
        FROM patients p
        ORDER BY p.name ASC
    """)

    if patients_df.empty:
        st.warning("No patients found.")
        return

    # Identify patients requiring review
    all_obs_df = query_to_dataframe("""
        SELECT patient_id, date, mobility, nutrition, participation, activity, incident
        FROM daily_observations
        ORDER BY date ASC
    """)
    obs_by_patient = {pid: group for pid, group in all_obs_df.groupby("patient_id")}

    review_candidates = []
    for _, p in patients_df.iterrows():
        pid = p["patient_id"]
        p_obs = obs_by_patient.get(pid, pd.DataFrame())
        eval_res = evaluate_patient_trend(p_obs)

        if eval_res["requires_review"]:
            review_candidates.append({
                "patient_id": pid,
                "label": f"{eval_res['status_icon']} {p['name']} ({pid}) — {eval_res['status_label']}",
                "eval": eval_res
            })

    if not review_candidates:
        st.success("🟢 All patient observation trends are stable! No active review signals requiring attention.")
        selected_pid = st.selectbox("Select Any Patient to Document Maintenance Note", patients_df["patient_id"].tolist())
    else:
        st.subheader("Patients Requiring Staff Review")
        candidate_labels = [c["label"] for c in review_candidates]
        selected_label = st.selectbox("Select Patient Signal to Review", candidate_labels)
        selected_pid = [c["patient_id"] for c in review_candidates if c["label"] == selected_label][0]

    st.markdown("---")

    # Selected Patient Detail & Form
    patient_info = patients_df[patients_df["patient_id"] == selected_pid].iloc[0]
    p_obs = obs_by_patient.get(selected_pid, pd.DataFrame())
    eval_res = evaluate_patient_trend(p_obs)

    st.markdown(f"### Reviewing: {patient_info['name']} (ID: {selected_pid})")
    st.info(f"**Signal Summary:** {eval_res['summary_text']}")

    # Form to submit review note
    with st.form("staff_review_submission_form"):
        st.subheader("Document Staff Review Note")
        
        status_choice = st.selectbox(
            "Set Action Status",
            ["Pending Review", "Reviewed", "No Further Action", "Follow-up Required"]
        )

        review_notes = st.text_area(
            "Authorized Staff Notes & Findings",
            placeholder="Document human evaluation details, caregiver discussions, or adjustments to care plan..."
        )

        submitted = st.form_submit_button("💾 Save Staff Review Action", type="primary")

        if submitted:
            if not review_notes.strip():
                st.error("Please enter review notes before saving.")
            else:
                try:
                    execute_write("""
                        INSERT INTO staff_reviews (patient_id, status, notes, reviewer_id)
                        VALUES (?, ?, ?, ?)
                    """, (selected_pid, status_choice, review_notes.strip(), reviewer_id))

                    st.success(f"✅ Staff review note recorded for {patient_info['name']} with status '{status_choice}'.")
                except Exception as e:
                    st.error(f"Failed to record staff review: {str(e)}")

    st.markdown("---")

    # Audit Log of Past Reviews
    st.subheader("Historical Staff Review Log")
    reviews_df = query_to_dataframe("""
        SELECT sr.created_at, sr.status, sr.notes, u.full_name as reviewer_name
        FROM staff_reviews sr
        LEFT JOIN users u ON sr.reviewer_id = u.user_id
        WHERE sr.patient_id = ?
        ORDER BY sr.created_at DESC
    """, (selected_pid,))

    if reviews_df.empty:
        st.write("No prior staff review notes logged for this patient.")
    else:
        st.dataframe(reviews_df, use_container_width=True, hide_index=True)
