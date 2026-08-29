import streamlit as st
import pandas as pd
from utils.validation import validate_csv_dataframe
from utils.database import get_connection

def render_csv_upload():
    st.markdown('<div class="header-title">Batch CSV Data Ingestion</div>', unsafe_allow_html=True)
    st.markdown('<div class="header-subtitle">Upload historical observation datasets for batch processing and automated validation.</div>', unsafe_allow_html=True)

    st.markdown("""
        #### Expected CSV Structure
        Your CSV file must contain the following header columns:
        `patient_id`, `date`, `mobility`, `nutrition`, `participation`, `activity`, `incident`, `notes`
    """)

    uploaded_file = st.file_uploader("Choose a CSV File", type=["csv"])

    if uploaded_file is not None:
        try:
            # Read CSV with pandas (chunking/memory efficient)
            df = pd.read_csv(uploaded_file)
            st.info(f"Loaded file with {len(df)} rows.")

            # Validate DataFrame
            valid_df, failed_df, summary = validate_csv_dataframe(df)

            # Display Validation Summary Metrics
            st.subheader("Validation Summary")
            col1, col2, col3, col4 = st.columns(4)
            col1.metric("Total Rows Processed", summary["total_rows"])
            col2.metric("✅ Valid Rows", summary["valid_count"])
            col3.metric("❌ Failed Rows", summary["failed_count"])
            col4.metric("⚠️ Duplicates Blocked", summary["duplicate_count"])

            if summary["failed_count"] > 0:
                with st.expander("❌ View Failed Rows & Validation Errors", expanded=False):
                    st.dataframe(failed_df, use_container_width=True)

            if summary["valid_count"] > 0:
                st.subheader("Import Action")
                st.write(f"Click below to ingest {summary['valid_count']} validated observation records into SQLite.")
                
                if st.button("🚀 Ingest Validated Records into Database", type="primary"):
                    records_to_insert = []
                    for _, row in valid_df.iterrows():
                        records_to_insert.append((
                            row["patient_id"],
                            row["date"],
                            row["mobility"],
                            row["nutrition"],
                            row["participation"],
                            row["activity"],
                            row["incident"],
                            row["notes"]
                        ))

                    # Perform bulk SQLite executemany
                    with get_connection() as conn:
                        cursor = conn.cursor()
                        cursor.executemany("""
                            INSERT OR REPLACE INTO daily_observations
                            (patient_id, date, mobility, nutrition, participation, activity, incident, notes)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """, records_to_insert)
                        conn.commit()

                    st.success(f"🎉 Successfully ingested {len(records_to_insert)} observation records into SQLite!")

        except Exception as e:
            st.error(f"Error processing CSV file: {str(e)}")
