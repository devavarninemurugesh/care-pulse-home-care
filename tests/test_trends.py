import pytest
import pandas as pd
from datetime import datetime, timedelta
from analysis.trend_analysis import evaluate_patient_trend
from analysis.metrics import calculate_patient_metrics

def test_stable_patient_trend():
    dates = [datetime.now().date() - timedelta(days=i) for i in range(30, 0, -1)]
    records = []
    for d in dates:
        records.append({
            "patient_id": "P_STABLE",
            "date": d,
            "mobility": 8.0,
            "nutrition": 88.0,
            "participation": 8.0,
            "activity": 8.0,
            "incident": 0
        })
    df = pd.DataFrame(records)
    eval_res = evaluate_patient_trend(df)

    assert eval_res["status_code"] == "DOING_WELL"
    assert eval_res["requires_review"] is False

def test_gradual_decline_detection():
    dates = [datetime.now().date() - timedelta(days=i) for i in range(30, 0, -1)]
    records = []
    # First 16 days high, last 14 days dropping
    for idx, d in enumerate(dates):
        if idx < 16:
            mob, nut = 8.5, 90.0
        else:
            mob = 8.5 - ((idx - 15) * 0.3)  # Drops to ~4.3
            nut = 90.0 - ((idx - 15) * 2.5)  # Drops to ~55.0
        records.append({
            "patient_id": "P_DECLINE",
            "date": d,
            "mobility": round(mob, 1),
            "nutrition": round(nut, 1),
            "participation": 7.0,
            "activity": 7.0,
            "incident": 0
        })
    df = pd.DataFrame(records)
    eval_res = evaluate_patient_trend(df)

    assert eval_res["requires_review"] is True
    assert eval_res["status_code"] in ["NEEDS_REVIEW", "URGENT_REVIEW"]

def test_stale_data_detection():
    # Last observation recorded 6 days ago
    dates = [datetime.now().date() - timedelta(days=i) for i in range(30, 5, -1)]
    records = []
    for d in dates:
        records.append({
            "patient_id": "P_STALE",
            "date": d,
            "mobility": 8.0,
            "nutrition": 85.0,
            "participation": 8.0,
            "activity": 8.0,
            "incident": 0
        })
    df = pd.DataFrame(records)
    eval_res = evaluate_patient_trend(df)

    assert eval_res["status_code"] == "DATA_OLD"
    assert "Data May Be Old" in eval_res["status_label"]
