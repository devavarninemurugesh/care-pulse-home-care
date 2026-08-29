import streamlit as st
import pandas as pd
from utils.database import query_to_dataframe
from analysis.trend_analysis import evaluate_patient_trend
from utils.helpers import render_status_badge

def render_evidence_view():
    patient_id = st.session_state.get("selected_patient_id", "P001")

    # Fetch patient details
    patient_df = query_to_dataframe("""
        SELECT p.patient_id, p.name, p.age, p.care_plan, u.full_name as caregiver_name
        FROM patients p
        LEFT JOIN users u ON p.assigned_caregiver_id = u.user_id
        WHERE p.patient_id = ?
    """, (patient_id,))

    if patient_df.empty:
        st.error(f"Patient ID '{patient_id}' not found.")
        return

    patient = patient_df.iloc[0]

    # Top Back Button
    top_col1, top_col2 = st.columns([1, 6])
    if top_col1.button("← Roster"):
        st.session_state.active_page = "Dashboard"
        st.rerun()

    st.markdown(f"## Evidence Breakdown — {patient['name']}")
    st.markdown(f"**Patient ID:** {patient['patient_id']} | **Age:** {patient['age']} | **Care Plan:** {patient['care_plan']}")

    # Fetch observations
    obs_df = query_to_dataframe("""
        SELECT date, mobility, nutrition, participation, activity, incident, notes
        FROM daily_observations
        WHERE patient_id = ?
        ORDER BY date ASC
    """, (patient_id,))

    if obs_df.empty:
        st.info("No daily observations recorded yet for this patient.")
        return

    obs_df["date"] = pd.to_datetime(obs_df["date"])

    # Trend Analysis Evaluation
    eval_res = evaluate_patient_trend(obs_df)

    st.markdown("### Review Signal Status")
    st.markdown(render_status_badge(eval_res["status_label"], eval_res["status_icon"]), unsafe_allow_html=True)
    st.markdown(f"**Summary:** {eval_res['summary_text']}")

    # Non-diagnostic disclaimer box
    st.markdown(f"""
        <div class="disclaimer-card">
            ℹ️ <strong>Non-Diagnostic Monitoring Notice:</strong><br/>
            {eval_res['disclaimer']}
        </div>
    """, unsafe_allow_html=True)

    st.subheader("Why are we showing this?")

    evidence_items = eval_res.get("evidence_items", [])
    if evidence_items:
        st.markdown("**Identified Signal Evidence:**")
        for item in evidence_items:
            st.markdown(f"- {item.replace('• ', '')}")
    else:
        st.success("No meaningful downward trends identified. Baseline observations remain stable.")

    st.markdown("---")

    # Baseline vs Recent Comparison Table
    st.subheader("Indicator Baseline vs. Recent 7-Day Comparison")
    indicators = eval_res["metrics"].get("indicators", {})

    table_rows = []
    for key, info in indicators.items():
        unit = info.get("unit", "")
        base = info.get("baseline_14d_avg")
        rec = info.get("recent_7d_avg")
        change = info.get("pct_change", 0.0)

        table_rows.append({
            "Domain": info.get("label"),
            "14-Day Baseline": f"{base}{unit}" if base is not None else "N/A",
            "Recent 7-Day Avg": f"{rec}{unit}" if rec is not None else "N/A",
            "Percentage Change": f"{change:+.1f}%",
            "Signal Flag": "🟠 Decline Flagged" if info.get("is_decline") else "🟢 Normal Baseline"
        })

    comp_df = pd.DataFrame(table_rows)
    st.table(comp_df)

    # Underlying Recent Daily Observations Table
    st.subheader("Underlying Observation History (Last 14 Days)")
    recent_obs = obs_df.sort_values("date", ascending=False).head(14).copy()
    recent_obs["date"] = recent_obs["date"].dt.strftime("%Y-%m-%d")

    st.dataframe(
        recent_obs[["date", "mobility", "nutrition", "participation", "activity", "incident", "notes"]],
        use_container_width=True,
        hide_index=True
    )

    st.markdown("---")

    # Staff Review Call to Action
    st.subheader("Authorized Staff Review Action")
    col_rev1, col_rev2 = st.columns([3, 5])
    with col_rev1:
        if st.button("📝 Open Staff Review Form", type="primary"):
            st.session_state.selected_patient_id = patient_id
            st.session_state.active_page = "Staff Review"
            st.rerun()
