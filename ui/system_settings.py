import streamlit as st
import pandas as pd
from utils.security import ROLE_PERMISSIONS, has_permission
from utils.database import query_to_dataframe

def render_system_settings():
    user_role = st.session_state.get("role", "Admin")

    if not has_permission(user_role, "system.settings"):
        st.markdown('<div class="header-title" style="color: #dc3545;">Access Denied — 403 Forbidden</div>', unsafe_allow_html=True)
        st.error("⛔ Unauthorized Access: System Settings and Role Configuration are restricted to Administrators.")
        return

    st.markdown('<div class="header-title">System Settings & Role Permissions</div>', unsafe_allow_html=True)
    st.markdown('<div class="header-subtitle">Inspect central RBAC permission configurations, database metrics, and system security controls.</div>', unsafe_allow_html=True)

    tab1, tab2 = st.tabs(["🔒 Central Role Permissions Matrix", "📊 Database Statistics"])

    with tab1:
        st.subheader("Role Permission Configurations")
        st.caption("Centralized permission mapping defined in security module (utils/security.py)")

        matrix_rows = []
        all_perms = sorted(list(set([p for perms in ROLE_PERMISSIONS.values() for p in perms])))

        for perm in all_perms:
            matrix_rows.append({
                "Permission Code": perm,
                "Caregiver": "✅ Allowed" if perm in ROLE_PERMISSIONS["Caregiver"] else "❌ Denied",
                "Supervisor": "✅ Allowed" if perm in ROLE_PERMISSIONS["Supervisor"] else "❌ Denied",
                "Authorized Staff": "✅ Allowed" if perm in ROLE_PERMISSIONS["Authorized Staff"] else "❌ Denied",
                "Admin": "✅ Allowed" if perm in ROLE_PERMISSIONS["Admin"] else "❌ Denied"
            })

        perm_df = pd.DataFrame(matrix_rows)
        st.dataframe(perm_df, use_container_width=True, hide_index=True)

    with tab2:
        st.subheader("System Database Metrics")

        pat_cnt = query_to_dataframe("SELECT COUNT(*) as cnt FROM patients").iloc[0]["cnt"]
        obs_cnt = query_to_dataframe("SELECT COUNT(*) as cnt FROM daily_observations").iloc[0]["cnt"]
        inc_cnt = query_to_dataframe("SELECT COUNT(*) as cnt FROM incidents").iloc[0]["cnt"]
        usr_cnt = query_to_dataframe("SELECT COUNT(*) as cnt FROM users").iloc[0]["cnt"]

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Registered Patients", pat_cnt)
        c2.metric("Daily Observations", obs_cnt)
        c3.metric("Recorded Incidents", inc_cnt)
        c4.metric("System Users", usr_cnt)
