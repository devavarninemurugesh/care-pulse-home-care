# CARE PULSE — Smart Home-Care Monitoring & Early Decline Detection

CARE PULSE is a Python and Streamlit web application designed to collect daily observations of home-care recipients and analyze historical data to identify early, gradual downward trends across key daily indicators:

* 🚶 **Mobility / Walking**
* 🍛 **Nutrition / Food Intake**
* 👥 **Participation in Daily Activities**
* ⚡ **General Physical Activity**
* 🚨 **Incidents & Safety Events**

The application converts daily observational entries into explainable **REVIEW SIGNALS** for authorized staff, enabling early attention before subtle changes escalate into major health crises.

---

> [!IMPORTANT]
> ### 🛑 Non-Diagnostic Policy & Medical Disclaimer
> **CARE PULSE IS NOT A MEDICAL DIAGNOSIS SYSTEM.**
> 
> The system **NEVER**:
> - Diagnoses diseases or clinical conditions
> - Recommends medical treatments or clinical protocols
> - Prescribes medications
> - Makes autonomous medical decisions
> 
> All outputs are presented purely as **observational signals** using human-friendly terminology such as *"Possible change detected"*, *"Needs Review"*, and *"Trend requires attention"*. Final clinical decisions belong strictly to authorized human healthcare staff.

---

## 🌟 Key Features

1. **Role-Based Access Control & Navigation**
   - **Caregiver:** View assigned roster, enter daily observation forms, inspect basic history.
   - **Supervisor:** Monitor overall roster, view trend highlights, track review candidates and incidents.
   - **Authorized Staff:** Inspect evidence breakdowns, record review notes, update review status (`Pending Review`, `Reviewed`, `No Further Action`, `Follow-up Required`).
   - **Admin:** Manage roster/user profiles, execute batch CSV data ingestion, inspect data quality metrics.

2. **Manual Daily Observation Form**
   - Simple sliders and numeric inputs (0–10 for mobility/activity/participation, 0–100% for food intake).
   - Real-time frontend & backend data range validation.
   - Immediate SQLite persistence and optional incident logging trigger.

3. **CSV Batch Data Ingestion Engine**
   - Import historical CSV files with validation for column names, data types, value ranges, missing fields, and duplicate records.
   - Displays complete validation summary with expander for failed rows.
   - Efficient batch SQLite insertion capable of handling **5,000+ to 10,000+ records**.

4. **Longitudinal Trend Analysis Engine**
   - Explainable 14-day rolling baseline calculation vs. recent 7-day moving averages.
   - Sustained percentage change evaluation: $\text{Decline \%} = \frac{\text{Baseline} - \text{Current}}{\text{Baseline}} \times 100$.
   - Automated status indicators:
     - 🟢 **Doing Well**
     - 🟠 **Needs Review**
     - 🔴 **Urgent Review**
     - 🟡 **Missing Information**
     - ⚠️ **Data May Be Old**

5. **Interactive Visualizations (Plotly)**
   - Multi-metric longitudinal line charts with customizable time horizons (7 Days, 14 Days, 30 Days, 90 Days, All History).
   - Automatic dataset aggregation for long timeframes to maintain 60FPS UI performance.

6. **Evidence Breakdown ("Why are we showing this?")**
   - Plain-English evidence summary comparing baseline vs recent averages.
   - Underlying 14-day observation history table.
   - Direct action button to open staff review portal.

7. **College Demonstration Showcase**
   - Side-by-side comparative showcase comparing a **Stable Baseline Patient** vs. a **Gradual Decline Patient**.
   - Demonstrates the end-to-end workflow transformation from raw observations to human staff review.

---

## 🛠️ Technology Stack

* **Frontend / UI:** Streamlit (Python-native framework)
* **Programming:** Python 3.10+
* **Data Processing & Analytics:** Pandas, NumPy
* **Database:** SQLite 3 (with SQL indexing and foreign key support)
* **Visualization:** Plotly Express & Plotly Graph Objects
* **Testing:** Pytest

---

## 📁 Project Structure

```
home care app/
├── app.py                      # Main Streamlit application & routing entrypoint
├── requirements.txt            # Project dependencies
├── README.md                   # Complete system documentation
├── .gitignore                  # Git exclusions
│
├── database/
│   ├── schema.sql              # SQLite database schema with indexes
│   └── carepulse.db            # SQLite database file
│
├── data/
│   └── synthetic_data.csv      # Synthetic observation dataset (5,000+ records)
│
├── scripts/
│   ├── generate_data.py        # Realistic synthetic dataset generator
│   └── seed_database.py        # Database schema initializer & seeder
│
├── analysis/
│   ├── data_cleaning.py        # Preprocessing, recency & missing data calculation
│   ├── metrics.py              # Rolling baselines, 7d averages & % changes
│   └── trend_analysis.py       # Rule-based trend evaluation & status engine
│
├── ui/
│   ├── dashboard.py            # Main Overview dashboard & patient roster grid
│   ├── patient_details.py      # Patient profile & longitudinal Plotly charts
│   ├── evidence_view.py       # "Why are we showing this?" evidence breakdown
│   ├── observation_form.py     # Daily observation manual entry form
│   ├── csv_upload.py           # Admin batch CSV import & validation module
│   ├── review.py               # Authorized staff review portal
│   ├── incidents.py            # Incident recording & audit history log
│   └── demo_comparison.py      # College demo comparative showcase page
│
├── utils/
│   ├── database.py             # SQLite helper module & parameter binding
│   ├── validation.py           # Data range & CSV row validation logic
│   └── helpers.py              # Custom CSS styling & session state helpers
│
└── tests/
    ├── test_validation.py      # Range & CSV validation unit tests
    ├── test_trends.py          # Trend detection & stale data unit tests
    └── test_database.py        # SQLite schema & 5,000-record performance tests
```

---

## 🔑 Demo Login Credentials

For quick evaluation, click the quick-login buttons in the sidebar or use the following demo credentials:

| Role | Username | Password | Access Level |
| :--- | :--- | :--- | :--- |
| **Caregiver** | `caregiver` | `caregiver123` | Roster view, Manual entry form, Incident logs |
| **Supervisor** | `supervisor` | `supervisor123` | Roster, Trends, Evidence view, Staff reviews |
| **Authorized Staff** | `staff` | `staff123` | Evidence breakdown, Staff review portal, Notes |
| **Admin** | `admin` | `admin123` | Full access, CSV uploads, System administration |

---

## ⚡ Installation & Execution Guide

### 1. Clone & Set Up Virtual Environment

```powershell
# Navigate to project directory
cd "c:\Users\ranji\Desktop\home care app"

# Create Python virtual environment
python -m venv .venv

# Activate virtual environment (Windows PowerShell)
.\.venv\Scripts\Activate.ps1
```

### 2. Install Dependencies

```powershell
pip install -r requirements.txt
```

### 3. Generate Data & Seed SQLite Database

```powershell
python scripts/seed_database.py
```
*Generates 5,000+ synthetic daily observation records across 50 patient profiles demonstrating stable, gradual decline, sudden decline, noisy, and stale data patterns.*

### 4. Run Streamlit Web Application

```powershell
python -m streamlit run app.py
```
*Open your browser at `http://localhost:8501`.*

### 5. Run Automated Unit Test Suite

```powershell
python -m pytest tests/ -v
```

---

## 📊 Performance & Scalability with 5,000+ Records

CARE PULSE is optimized to maintain instantaneous response times even as historical databases grow beyond 10,000 records:

1. **SQL-Level Aggregation & Indexing:** Compound indexes on `(patient_id, date)` allow sub-millisecond retrieval of patient sub-histories.
2. **Resampled Chart Rendering:** Plotly visualizations automatically resample daily points to weekly averages when viewing multi-month or all-history timeframes, preventing DOM clutter.
3. **Optimized Batch Ingestion:** CSV uploads use SQLite's `executemany` parameter binding, inserting 5,000 records in **< 1.5 seconds**.

---

## 📜 System Workflow Summary

$$\begin{matrix}
\text{\textbf{Daily Observation Entry}} \\
\text{(Manual Form or CSV Upload)}
\end{matrix} 
\longrightarrow 
\begin{matrix}
\text{\textbf{SQLite Database Storage}} \\
\text{(Foreign Keys \& Indexes)}
\end{matrix} 
\longrightarrow 
\begin{matrix}
\text{\textbf{Rolling Trend Engine}} \\
\text{(14d Baseline vs 7d Avg)}
\end{matrix} 
\longrightarrow 
\begin{matrix}
\text{\textbf{Evidence Breakdown}} \\
\text{(\% Decline \& Dates)}
\end{matrix} 
\longrightarrow 
\begin{matrix}
\text{\textbf{Human Staff Review}} \\
\text{(Notes \& Action Status)}
\end{matrix}$$
