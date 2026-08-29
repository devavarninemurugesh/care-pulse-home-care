import streamlit as st
import pandas as pd
from werkzeug.security import generate_password_hash
from utils.database import query_to_dataframe, execute_write

def render_user_management():
    st.markdown('<div class="header-title">User & Caregiver Management</div>', unsafe_allow_html=True)
    st.markdown('<div class="header-subtitle">Admin portal to manage staff accounts, roles, and caregiver patient assignments.</div>', unsafe_allow_html=True)

    user_role = st.session_state.get("role", "Admin")
    if user_role != "Admin":
        st.error("⛔ Access Denied: User Management is restricted to Administrators.")
        return

    tab1, tab2 = st.tabs(["👥 System Users Roster", "➕ Create New User Account"])

    with tab1:
        users_df = query_to_dataframe("""
            SELECT u.user_id, u.username, u.role, u.full_name, u.created_at,
                   COUNT(p.patient_id) as assigned_patient_count
            FROM users u
            LEFT JOIN patients p ON u.user_id = p.assigned_caregiver_id
            GROUP BY u.user_id
            ORDER BY u.role, u.full_name ASC
        """)

        st.dataframe(users_df, use_container_width=True, hide_index=True)

    with tab2:
        with st.form("create_user_form", clear_on_submit=True):
            st.subheader("Add System User Account")
            col1, col2 = st.columns(2)
            uid = col1.text_input("User ID (e.g. U005)", "").strip().upper()
            username = col2.text_input("Username", "").strip()

            col3, col4 = st.columns(2)
            full_name = col3.text_input("Full Name", "").strip()
            role = col4.selectbox("Role", ["Caregiver", "Supervisor", "Authorized Staff", "Admin"])

            password = st.text_input("Temporary Password", type="password")

            submitted = st.form_submit_button("💾 Create User Account", type="primary")

            if submitted:
                if not uid or not username or not password or not full_name:
                    st.error("All fields are required.")
                else:
                    try:
                        pass_hash = generate_password_hash(password)
                        execute_write("""
                            INSERT INTO users (user_id, username, password_hash, role, full_name)
                            VALUES (?, ?, ?, ?, ?)
                        """, (uid, username, pass_hash, role, full_name))
                        st.success(f"✅ Created user '{full_name}' ({username}) as '{role}'.")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Failed to create user: {str(e)}")
