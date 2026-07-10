"""
Attrition Prediction Model (PyTorch MLP) + MLflow Training Script

Features:
- tenure_days: days since joining
- attendance_rate: present_days / working_days (last 90 days)
- avg_kpi_score: average KPI score
- leave_frequency: leave_days / tenure_months
- recognition_received_count: total recognitions received last 6 months
- performance_score: latest review score (0–10)
- department_encoded: ordinal encoded department
- late_mark_ratio: late_days / present_days

Output: risk_score [0, 1], risk_category: LOW/MEDIUM/HIGH
"""
import torch
import torch.nn as nn
import numpy as np
from typing import Dict, Tuple


class AttritionMLP(nn.Module):
    """
    Multi-layer perceptron for attrition risk prediction.
    Input: 8 features
    Output: single probability [0, 1]
    """

    def __init__(self, input_dim: int = 8, hidden_dims: list = None):
        super().__init__()
        if hidden_dims is None:
            hidden_dims = [64, 32, 16]

        layers = []
        prev_dim = input_dim
        for hidden_dim in hidden_dims:
            layers.extend([
                nn.Linear(prev_dim, hidden_dim),
                nn.BatchNorm1d(hidden_dim),
                nn.ReLU(),
                nn.Dropout(0.3),
            ])
            prev_dim = hidden_dim

        layers.append(nn.Linear(prev_dim, 1))
        layers.append(nn.Sigmoid())

        self.network = nn.Sequential(*layers)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.network(x).squeeze(-1)


def get_risk_category(risk_score: float) -> str:
    """Map continuous risk score to category."""
    if risk_score <= 0.30:
        return "LOW"
    elif risk_score <= 0.70:
        return "MEDIUM"
    else:
        return "HIGH"


def get_top_risk_factors(features: Dict[str, float], risk_score: float) -> Dict:
    """
    Heuristically identify top contributing risk factors.
    (In production, replace with SHAP values.)
    """
    factors = []

    if features.get("attendance_rate", 1.0) < 0.75:
        factors.append({
            "factor": "Low attendance rate",
            "value": f"{features['attendance_rate']:.1%}",
            "severity": "HIGH",
        })

    if features.get("performance_score", 10.0) < 4.0:
        factors.append({
            "factor": "Low performance score",
            "value": f"{features['performance_score']:.1f}/10",
            "severity": "HIGH",
        })

    if features.get("recognition_received_count", 10) < 2:
        factors.append({
            "factor": "Low recognition",
            "value": f"{features['recognition_received_count']} recognitions",
            "severity": "MEDIUM",
        })

    if features.get("leave_frequency", 0) > 2.0:
        factors.append({
            "factor": "High leave frequency",
            "value": f"{features['leave_frequency']:.1f} days/month",
            "severity": "MEDIUM",
        })

    if features.get("tenure_days", 365) > 1000 and risk_score > 0.5:
        factors.append({
            "factor": "Long tenure without progression",
            "value": f"{int(features['tenure_days'] / 365)} years",
            "severity": "MEDIUM",
        })

    return {"factors": factors[:3]}  # Top 3


def score_attrition_features(features: Dict[str, float]) -> Dict:
    """
    Deterministic production-safe fallback scorer.

    The TorchServe path can replace this with a served MLflow Production model
    without changing API or persistence behavior.
    """
    attendance_risk = 1 - features.get("attendance_rate", 0.9)
    late_risk = min(features.get("late_checkins", 0) / 20, 1)
    leave_risk = features.get("leave_utilization", 0.4)
    performance_risk = (1 - features.get("performance_trend", 0)) / 2
    recognition_risk = 1 - min(features.get("recognition_points", 0) / 100, 1)
    promotion_risk = min(features.get("months_since_promotion", 0) / 48, 1)
    manager_risk = min(features.get("manager_changes", 0) / 4, 1)
    transfer_risk = min(features.get("department_transfers", 0) / 3, 1)

    risk_score = (
        attendance_risk * 0.20
        + late_risk * 0.12
        + leave_risk * 0.15
        + performance_risk * 0.18
        + recognition_risk * 0.12
        + promotion_risk * 0.10
        + manager_risk * 0.08
        + transfer_risk * 0.05
    )
    risk_score = float(np.clip(risk_score, 0, 1))

    factor_scores = [
        ("Attendance rate", attendance_risk),
        ("Late check-ins", late_risk),
        ("Leave utilization", leave_risk),
        ("Performance trend", performance_risk),
        ("Recognition points", recognition_risk),
        ("Months since promotion", promotion_risk),
        ("Manager changes", manager_risk),
        ("Department transfers", transfer_risk),
    ]
    top_factors = [
        {"factor": name, "severity_score": round(score, 4)}
        for name, score in sorted(factor_scores, key=lambda item: item[1], reverse=True)[:3]
        if score > 0.15
    ]

    return {
        "risk_score": risk_score,
        "risk_category": get_risk_category(risk_score),
        "confidence_score": float(np.clip(0.65 + abs(risk_score - 0.5) * 0.5, 0, 0.95)),
        "top_risk_factors": top_factors,
    }
