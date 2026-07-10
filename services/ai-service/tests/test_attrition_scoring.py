import sys
from pathlib import Path


SERVICE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SERVICE_ROOT))

from ml.attrition_model import get_risk_category, score_attrition_features


def test_attrition_risk_categories_match_contract():
    assert get_risk_category(0.30) == "LOW"
    assert get_risk_category(0.31) == "MEDIUM"
    assert get_risk_category(0.70) == "MEDIUM"
    assert get_risk_category(0.71) == "HIGH"


def test_attrition_scoring_returns_confidence_and_top_factors():
    result = score_attrition_features(
        {
            "attendance_rate": 0.62,
            "late_checkins": 14,
            "leave_utilization": 0.80,
            "performance_trend": -0.40,
            "recognition_points": 3,
            "months_since_promotion": 42,
            "manager_changes": 2,
            "department_transfers": 1,
        }
    )

    assert 0 <= result["risk_score"] <= 1
    assert 0 <= result["confidence_score"] <= 1
    assert result["risk_category"] in {"LOW", "MEDIUM", "HIGH"}
    assert result["top_risk_factors"]
