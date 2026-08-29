import pytest
import pandas as pd
from utils.validation import validate_observation_dict, validate_csv_dataframe

def test_valid_observation():
    obs = {
        "patient_id": "P001",
        "date": "2026-08-20",
        "mobility": 8.0,
        "nutrition": 85.0,
        "participation": 7.5,
        "activity": 8.0,
        "incident": 0,
        "notes": "Doing well"
    }
    is_valid, errors = validate_observation_dict(obs)
    assert is_valid is True
    assert len(errors) == 0

def test_invalid_mobility_out_of_range():
    obs = {
        "patient_id": "P001",
        "date": "2026-08-20",
        "mobility": 15.0,  # Invalid (>10)
        "nutrition": 85.0,
        "participation": 7.5,
        "activity": 8.0
    }
    is_valid, errors = validate_observation_dict(obs)
    assert is_valid is False
    assert any("Walking (Mobility)" in err for err in errors)

def test_missing_nutrition_allowed():
    # Missing nutrition should be allowed as None (not fail validation)
    obs = {
        "patient_id": "P001",
        "date": "2026-08-20",
        "mobility": 7.0,
        "nutrition": None,
        "participation": 6.0,
        "activity": 6.5
    }
    is_valid, errors = validate_observation_dict(obs)
    assert is_valid is True

def test_csv_validation_duplicate_detection():
    data = {
        "patient_id": ["P001", "P001", "P002"],
        "date": ["2026-08-01", "2026-08-01", "2026-08-01"], # P001 duplicate
        "mobility": [8, 8, 9],
        "nutrition": [90, 90, 85],
        "participation": [8, 8, 9],
        "activity": [8, 8, 9],
        "incident": [0, 0, 0],
        "notes": ["", "", ""]
    }
    df = pd.DataFrame(data)
    valid_df, failed_df, summary = validate_csv_dataframe(df)

    assert summary["valid_count"] == 2
    assert summary["duplicate_count"] == 1
    assert summary["failed_count"] == 1
