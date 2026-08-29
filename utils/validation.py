from datetime import datetime
import pandas as pd
from typing import Dict, List, Tuple, Any, Optional

def validate_observation_dict(obs: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """
    Validates a single observation record dictionary.
    Returns (is_valid, list_of_error_messages).
    """
    errors = []

    # Patient ID check
    if not obs.get("patient_id"):
        errors.append("Patient selector is required.")

    # Date check
    date_str = str(obs.get("date", "")).strip()
    if not date_str:
        errors.append("Date is required.")
    else:
        try:
            obs_date = datetime.strptime(date_str, "%Y-%m-%d").date()
            if obs_date > datetime.now().date():
                errors.append(f"Observation date ({date_str}) cannot be in the future.")
        except ValueError:
            errors.append(f"Invalid date format '{date_str}'. Expected YYYY-MM-DD.")

    # Range checks (allow None / missing values)
    def check_range(val, name, min_val, max_val):
        if val is not None and str(val).strip() != "":
            try:
                num = float(val)
                if num < min_val or num > max_val:
                    errors.append(f"{name} must be between {min_val} and {max_val}. Got {num}.")
            except ValueError:
                errors.append(f"{name} must be a numeric value.")

    check_range(obs.get("mobility"), "Walking (Mobility)", 0, 10)
    check_range(obs.get("nutrition"), "Food Intake (Nutrition)", 0, 100)
    check_range(obs.get("participation"), "Participation", 0, 10)
    check_range(obs.get("activity"), "General Activity", 0, 10)

    # Expanded Vital Signs Validation
    check_range(obs.get("temperature"), "Body Temperature (°F)", 90.0, 110.0)
    check_range(obs.get("heart_rate"), "Heart Rate (BPM)", 30, 220)
    check_range(obs.get("spo2"), "Oxygen Saturation SpO2 (%)", 50.0, 100.0)
    check_range(obs.get("water_intake"), "Daily Water Intake (Liters)", 0.0, 10.0)
    check_range(obs.get("sleep_hours"), "Sleep Duration (Hours)", 0.0, 24.0)

    # Incident check
    inc = obs.get("incident")
    if inc is not None and str(inc).strip() != "":
        if str(inc).strip() not in ("0", "1", "True", "False", "No", "Yes"):
            errors.append("Incident must be Yes/No or 0/1.")

    return len(errors) == 0, errors


def validate_csv_dataframe(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, Any]]:
    """
    Validates an uploaded CSV DataFrame.
    Returns: (valid_df, failed_df, summary_metrics)
    """
    expected_cols = ["patient_id", "date", "mobility", "nutrition", "participation", "activity", "incident", "notes"]
    
    missing_cols = [c for c in expected_cols if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Uploaded CSV is missing required columns: {', '.join(missing_cols)}")

    valid_rows = []
    failed_rows = []
    seen_keys = set()
    duplicate_count = 0

    for idx, row in df.iterrows():
        row_dict = row.to_dict()
        pid = str(row_dict.get("patient_id", "")).strip()
        d_str = str(row_dict.get("date", "")).strip()

        key = (pid, d_str)
        if key in seen_keys:
            duplicate_count += 1
            row_dict["failure_reason"] = f"Duplicate record for Patient '{pid}' on Date '{d_str}'"
            failed_rows.append(row_dict)
            continue
        seen_keys.add(key)

        is_valid, errors = validate_observation_dict({
            "patient_id": pid,
            "date": d_str,
            "mobility": row_dict.get("mobility"),
            "nutrition": row_dict.get("nutrition"),
            "participation": row_dict.get("participation"),
            "activity": row_dict.get("activity"),
            "incident": row_dict.get("incident"),
            "notes": row_dict.get("notes")
        })

        if is_valid:
            row_dict["patient_id"] = pid
            row_dict["date"] = d_str
            row_dict["mobility"] = float(row_dict["mobility"]) if pd.notna(row_dict.get("mobility")) and str(row_dict.get("mobility")).strip() != "" else None
            row_dict["nutrition"] = float(row_dict["nutrition"]) if pd.notna(row_dict.get("nutrition")) and str(row_dict.get("nutrition")).strip() != "" else None
            row_dict["participation"] = float(row_dict["participation"]) if pd.notna(row_dict.get("participation")) and str(row_dict.get("participation")).strip() != "" else None
            row_dict["activity"] = float(row_dict["activity"]) if pd.notna(row_dict.get("activity")) and str(row_dict.get("activity")).strip() != "" else None
            
            inc_val = str(row_dict.get("incident", 0)).strip()
            row_dict["incident"] = 1 if inc_val in ("1", "True", "Yes") else 0
            row_dict["notes"] = str(row_dict.get("notes", "")) if pd.notna(row_dict.get("notes")) else ""

            valid_rows.append(row_dict)
        else:
            row_dict["failure_reason"] = "; ".join(errors)
            failed_rows.append(row_dict)

    valid_df = pd.DataFrame(valid_rows, columns=expected_cols) if valid_rows else pd.DataFrame(columns=expected_cols)
    failed_df = pd.DataFrame(failed_rows) if failed_rows else pd.DataFrame()

    summary = {
        "total_rows": len(df),
        "valid_count": len(valid_df),
        "failed_count": len(failed_df),
        "duplicate_count": duplicate_count
    }

    return valid_df, failed_df, summary
