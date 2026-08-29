import pandas as pd
import numpy as np
from typing import Dict, Any, Optional

def calculate_patient_metrics(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Computes key longitudinal metrics for a patient dataframe.
    Includes 7-day average, 14-day baseline, percentage changes, and recent incident counts.
    """
    metrics = {
        "has_data": False,
        "total_records": 0,
        "indicators": {}
    }

    if df.empty or len(df) < 3:
        return metrics

    df = df.sort_values("date", ascending=True).reset_index(drop=True)
    metrics["has_data"] = True
    metrics["total_records"] = len(df)

    # Cutoffs
    latest_date = df["date"].iloc[-1]
    last_7_df = df[df["date"] >= (latest_date - pd.Timedelta(days=7))]
    baseline_df = df[(df["date"] >= (latest_date - pd.Timedelta(days=28))) & (df["date"] < (latest_date - pd.Timedelta(days=7)))]
    
    # Fallback to early observations if baseline_df is too small
    if len(baseline_df) < 3:
        baseline_df = df[df["date"] < (latest_date - pd.Timedelta(days=7))]
    if len(baseline_df) < 3:
        baseline_df = df.iloc[:max(1, len(df)//2)]

    indicator_keys = [
        ("mobility", "Walking", 10.0, "/10"),
        ("nutrition", "Food Intake", 100.0, "%"),
        ("participation", "Participation", 10.0, "/10"),
        ("activity", "General Activity", 10.0, "/10")
    ]

    for key, label, scale, unit in indicator_keys:
        recent_series = last_7_df[key].dropna()
        baseline_series = baseline_df[key].dropna()
        latest_val = df[key].dropna().iloc[-1] if not df[key].dropna().empty else None

        recent_avg = round(float(recent_series.mean()), 1) if not recent_series.empty else None
        baseline_avg = round(float(baseline_series.mean()), 1) if not baseline_series.empty else None

        pct_change = 0.0
        decline_pct = 0.0
        is_decline = False

        if recent_avg is not None and baseline_avg is not None and baseline_avg > 0:
            pct_change = round(((recent_avg - baseline_avg) / baseline_avg) * 100.0, 1)
            decline_pct = round(((baseline_avg - recent_avg) / baseline_avg) * 100.0, 1)
            is_decline = decline_pct >= 12.0  # Meaningful downward threshold

        metrics["indicators"][key] = {
            "label": label,
            "scale": scale,
            "unit": unit,
            "latest_value": latest_val,
            "recent_7d_avg": recent_avg,
            "baseline_14d_avg": baseline_avg,
            "pct_change": pct_change,
            "decline_pct": decline_pct,
            "is_decline": is_decline
        }

    # Incident count in last 30 days
    last_30_df = df[df["date"] >= (latest_date - pd.Timedelta(days=30))]
    metrics["incident_count_30d"] = int(last_30_df["incident"].sum()) if "incident" in last_30_df.columns else 0

    return metrics
