import streamlit as st

# Set Streamlit Page Config
st.set_page_config(
    page_title="CARE PULSE — Smart Home-Care Monitoring",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="expanded"
)

from utils.database import init_db
from utils.helpers import apply_custom_css, init_session_state, login_user, logout_user
from ui.dashboard import render_dashboard
from ui.patient_management import render_patient_management
from ui.patient_details import render_patient_details
from ui.evidence_view import render_evidence_view
from ui.observation_form import render_observation_form
from ui.my_observations import render_my_observations
from ui.csv_upload import render_csv_upload
from ui.review import render_staff_review
from ui.incidents import render_incidents
from ui.user_management import render_user_management
from ui.system_settings import render_system_settings

apply_custom_css()
init_session_state()
init_db()

# Sidebar Header & Authentication
with st.sidebar:
    st.markdown("""
        <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 6px;">
            <div style="background: #2563eb; width: 38px; height: 38px; border-radius: 10px; display: flex; align-items: center; justify-content: center; font-size: 1.3rem; color: white;">
                🩺
            </div>
            <div>
                <div style="font-size: 1.25rem; font-weight: 800; color: #0f172a; letter-spacing: -0.02em;">CARE PULSE</div>
                <div style="font-size: 0.75rem; font-weight: 600; color: #64748b;">Home-Care Monitoring</div>
            </div>
        </div>
    """, unsafe_allow_html=True)

    st.markdown("---")

    # Demo Authentication Role Switcher
    if not st.session_state.authenticated:
        st.markdown("""
            <div style="font-weight: 700; color: #0f172a; font-size: 0.9rem; margin-bottom: 2px;">🔐 Select Role</div>
            <div style="color: #64748b; font-size: 0.78rem; margin-bottom: 10px;">Select user role to test workflow:</div>
        """, unsafe_allow_html=True)
        
        col_u1, col_u2 = st.columns(2)
        if col_u1.button("Caregiver", use_container_width=True):
            login_user("caregiver", "Caregiver", "Sarah Jenkins", "U001")
            st.rerun()
        if col_u2.button("Supervisor", use_container_width=True):
            login_user("supervisor", "Supervisor", "Marcus Vance", "U002")
            st.rerun()

        col_u3, col_u4 = st.columns(2)
        if col_u3.button("Staff", use_container_width=True):
            login_user("staff", "Authorized Staff", "Dr. Aris Thorne", "U003")
            st.rerun()
        if col_u4.button("Admin", use_container_width=True):
            login_user("admin", "Admin", "System Admin", "U004")
            st.rerun()

    else:
        role_title = st.session_state.role
        role_css = "role-caregiver" if role_title == "Caregiver" else ("role-supervisor" if role_title == "Supervisor" else ("role-staff" if role_title == "Authorized Staff" else "role-admin"))
        
        names = st.session_state.full_name.split()
        initials = (names[0][0] + names[-1][0]).upper() if len(names) > 1 else names[0][:2].upper()

        st.markdown(f"""
            <div class="user-profile-card">
                <div style="display: flex; align-items: center; gap: 10px;">
                    <div class="user-avatar">{initials}</div>
                    <div style="flex: 1; min-width: 0;">
                        <div style="font-weight: 700; font-size: 0.92rem; color: #0f172a; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">{st.session_state.full_name}</div>
                        <div class="role-pill {role_css}">{role_title}</div>
                    </div>
                </div>
            </div>
        """, unsafe_allow_html=True)

        if st.button("🚪 Logout", use_container_width=True):
            logout_user()
            st.rerun()

    st.markdown("---")

    # Core Navigation Options per Role (Strictly matching specified role matrix)
    user_role = st.session_state.get("role", "Admin") if st.session_state.authenticated else "Admin"

    if user_role == "Caregiver":
        nav_options = [
            "📊 Dashboard", "👥 My Patients", "👤 Patient Details",
            "📝 Daily Observation", "📋 My Observations", "🔔 Alerts", "🚨 Incidents"
        ]
    elif user_role == "Supervisor":
        nav_options = [
            "📊 Dashboard", "👥 Patients", "👤 Patient Details",
            "📑 Observation Review", "🔔 Alerts", "🚨 Incidents"
        ]
    elif user_role == "Authorized Staff":
        nav_options = [
            "📊 Dashboard", "👥 Patient Management", "👤 Patient Details", "📤 CSV Upload"
        ]
    elif user_role == "Admin":
        nav_options = [
            "📊 Dashboard", "👥 Patient Management", "👤 Patient Details",
            "📑 Observation Review", "🔔 Alerts", "🚨 Incidents",
            "👤 User Management", "⚙️ System Settings"
        ]
    else:
        nav_options = ["📊 Dashboard", "👥 Patients", "👤 Patient Details", "📝 Daily Observation", "🚨 Incidents"]

    current_active = st.session_state.get("active_page", "Dashboard")
    
    matching_idx = 0
    for idx, opt in enumerate(nav_options):
        clean_opt = opt.split(" ", 1)[-1]
        if clean_opt == current_active or opt == current_active or (clean_opt == "Daily Observation" and current_active == "Observation Form") or (clean_opt == "Observation Review" and current_active == "Staff Review"):
            matching_idx = idx
            break

    selected_raw = st.radio("Navigation Menu", nav_options, index=matching_idx)
    selected_clean = selected_raw.split(" ", 1)[-1] if " " in selected_raw else selected_raw
    st.session_state.active_page = selected_clean

    st.markdown("---")
    st.markdown("""
        <div style="font-size: 0.75rem; color: #64748b;">
            <strong>Observational Tool Only:</strong><br/>
            Identifies daily trend signals. Final decisions belong to authorized human staff.
        </div>
    """, unsafe_allow_html=True)

# Main Navigation Routing Engine
page = st.session_state.active_page

if page == "Dashboard":
    render_dashboard()
elif page in ("Patients", "My Patients", "Patient Management"):
    render_patient_management()
elif page == "Patient Details":
    render_patient_details()
elif page == "Alerts":
    render_evidence_view()
elif page in ("Daily Observation", "Observation Form"):
    render_observation_form()
elif page == "My Observations":
    render_my_observations()
elif page in ("Observation Review", "Staff Review"):
    render_staff_review()
elif page in ("Incidents", "Incidents Log"):
    render_incidents()
elif page == "CSV Upload":
    render_csv_upload()
elif page == "User Management":
    render_user_management()
elif page in ("Role Management", "System Settings"):
    render_system_settings()
