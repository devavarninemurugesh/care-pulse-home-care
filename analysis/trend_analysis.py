import pandas as pd
from typing import Dict, Any, List
from analysis.data_cleaning import clean_patient_observations, calculate_data_freshness
from analysis.metrics import calculate_patient_metrics

DISCLAIMER_TEXT = (
    "IMPORTANT NOTICE: CarePulse trend detection is an observational monitoring signal, "
    "NOT a medical diagnosis. The application does not diagnose conditions or prescribe treatment. "
    "All review signals require evaluation and final decision-making by authorized human staff."
)

def evaluate_patient_trend(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Evaluates patient observations to assign a human-readable status badge and generate evidence.
    """
    df_cleaned = clean_patient_observations(df)
    freshness = calculate_data_freshness(df_cleaned)
    metrics = calculate_patient_metrics(df_cleaned)

    # Base result structure
    result = {
        "status_code": "DOING_WELL",
        "status_label": "Doing Well",
        "status_icon": "🟢",
        "badge_color": "#28a745",
        "freshness": freshness,
        "metrics": metrics,
        "evidence_items": [],
        "summary_text": "Recent observations show stable baseline performance across all tracked areas.",
        "disclaimer": DISCLAIMER_TEXT,
        "requires_review": False
    }

    if not metrics.get("has_data") or metrics["total_records"] < 3:
        result.update({
            "status_code": "MISSING_INFO",
            "status_label": "Missing Information",
            "status_icon": "🟡",
            "badge_color": "#ffc107",
            "summary_text": "Not enough recent information to identify a reliable trend (at least 3 daily entries needed).",
            "requires_review": False
        })
        return result

    # Check data freshness & missing rate first
    if freshness["is_stale"]:
        result.update({
            "status_code": "DATA_OLD",
            "status_label": "Data May Be Old",
            "status_icon": "⚠️",
            "badge_color": "#fd7e14",
            "summary_text": f"Data may be old — last observation was recorded {freshness['days_since_last_update']} days ago."
        })
    elif freshness["has_missing_alert"]:
        result.update({
            "status_code": "MISSING_INFO",
            "status_label": "Missing Information",
            "status_icon": "🟡",
            "badge_color": "#ffc107",
            "summary_text": "Nutrition or daily activity information is unavailable for multiple recent days. The trend may not be reliable."
        })

    # Identify declining metrics
    indicators = metrics["indicators"]
    decline_items = []
    severe_decline_count = 0
    moderate_decline_count = 0

    for key, info in indicators.items():
        if info["baseline_14d_avg"] is not None and info["recent_7d_avg"] is not None:
            baseline = info["baseline_14d_avg"]
            recent = info["recent_7d_avg"]
            drop_pct = info["decline_pct"]
            unit = info["unit"]

            if drop_pct >= 25.0:
                severe_decline_count += 1
                decline_items.append(
                    f"• {info['label']} decreased from a usual baseline of {baseline}{unit} to recent average of {recent}{unit} (↓ {drop_pct}%)."
                )
            elif drop_pct >= 14.0:
                moderate_decline_count += 1
                decline_items.append(
                    f"• {info['label']} decreased from a usual baseline of {baseline}{unit} to recent average of {recent}{unit} (↓ {drop_pct}%)."
                )

    incident_count = metrics.get("incident_count_30d", 0)
    if incident_count > 0:
        decline_items.append(f"• {incident_count} incident alert(s) recorded in the last 30 days.")

    result["evidence_items"] = decline_items

    # Rule-based decision hierarchy
    if severe_decline_count >= 2 or (severe_decline_count >= 1 and incident_count >= 1):
        result.update({
            "status_code": "URGENT_REVIEW",
            "status_label": "Urgent Review",
            "status_icon": "🔴",
            "badge_color": "#dc3545",
            "summary_text": "Significant downward trend detected across multiple indicators. Requires prompt staff review.",
            "requires_review": True
        })
    elif severe_decline_count == 1 or moderate_decline_count >= 2 or (moderate_decline_count >= 1 and incident_count >= 1):
        result.update({
            "status_code": "NEEDS_REVIEW",
            "status_label": "Needs Review",
            "status_icon": "🟠",
            "badge_color": "#fd7e14",
            "summary_text": "Recent observations show a sustained downward trend requiring attention.",
            "requires_review": True
        })
    elif moderate_decline_count == 1:
        # Mild single-indicator review signal
        if not freshness["is_stale"] and not freshness["has_missing_alert"]:
            result.update({
                "status_code": "NEEDS_REVIEW",
                "status_label": "Needs Review",
                "status_icon": "🟠",
                "badge_color": "#fd7e14",
                "summary_text": "Possible change detected in walking or daily food intake.",
                "requires_review": True
            })

    return result
