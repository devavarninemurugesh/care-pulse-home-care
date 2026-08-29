from datetime import datetime, date
from typing import Dict, Any, Optional
import pandas as pd
import numpy as np

def clean_patient_observations(df: pd.DataFrame) -> pd.DataFrame:
    """
    Cleans and sorts patient observation DataFrame.
    Ensures datetime formatting, sorts chronologically, and avoids mutating original missing values into false zeros.
    """
    if df.empty:
        return df

    df = df.copy()
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date", ascending=True).reset_index(drop=True)

    # Ensure numeric types for indicator metrics
    for col in ["mobility", "nutrition", "participation", "activity"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    if "incident" in df.columns:
        df["incident"] = df["incident"].fillna(0).astype(int)

    return df


def calculate_data_freshness(df: pd.DataFrame, reference_date: Optional[date] = None) -> Dict[str, Any]:
    """
    Calculates metrics on data recency and missingness.
    """
    if reference_date is None:
        reference_date = datetime.now().date()

    if df.empty:
        return {
            "last_observation_date": None,
            "days_since_last_update": 999,
            "is_stale": True,
            "missing_data_rate_14d": 1.0,
            "has_missing_alert": True
        }

    df_sorted = df.sort_values("date", ascending=False)
    latest_dt = df_sorted["date"].iloc[0].date()
    days_stale = (reference_date - latest_dt).days

    # Calculate 14-day window completeness
    cutoff_14d = reference_date - pd.Timedelta(days=14)
    recent_df = df[df["date"].dt.date >= cutoff_14d]

    expected_days = 14
    actual_days = len(recent_df)
    missing_rate = max(0.0, (expected_days - actual_days) / expected_days)

    return {
        "last_observation_date": latest_dt,
        "days_since_last_update": days_stale,
        "is_stale": days_stale > 3,
        "missing_data_rate_14d": round(missing_rate, 2),
        "has_missing_alert": missing_rate > 0.35
    }
