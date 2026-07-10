"""
Pydantic schemas for recommendation and prediction APIs.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AttendXSchema(BaseModel):
    model_config = ConfigDict(protected_namespaces=())


class AttritionFeatures(AttendXSchema):
    attendance_rate: float = Field(ge=0, le=1)
    late_checkins: float = Field(ge=0)
    leave_utilization: float = Field(ge=0, le=1)
    performance_trend: float = Field(ge=-1, le=1)
    recognition_points: float = Field(ge=0)
    months_since_promotion: float = Field(ge=0)
    manager_changes: float = Field(ge=0)
    department_transfers: float = Field(ge=0)


class AttritionPredictionResponse(AttendXSchema):
    prediction_id: UUID
    employee_id: UUID
    organization_id: UUID
    risk_score: float
    confidence_score: float
    risk_category: str
    top_risk_factors: list[dict[str, Any]]
    prediction_date: datetime
    model_name: str
    model_version: str | None = None


class PromotionReadinessRequest(AttendXSchema):
    kpi_percent: float = Field(ge=0, le=100)
    okr_percent: float = Field(ge=0, le=100)
    performance_review_average: float = Field(ge=0, le=10)
    goal_completion: float = Field(ge=0, le=100)
    recognition_points: float = Field(ge=0)
    tenure_months: float = Field(ge=0)
    manager_recommendation: float = Field(ge=0, le=1)
    manager_remarks: str = Field(default="", max_length=4000)


class RecommendationResponse(AttendXSchema):
    recommendation_id: UUID
    employee_id: UUID
    organization_id: UUID
    recommendation_type: str
    readiness_score: float | None = None
    readiness_category: str | None = None
    recommendation_text: str | None = None
    confidence_score: float | None = None
    gap_areas: dict[str, Any] | None = None
    ranking_data: dict[str, Any] | None = None
    recommendation_date: datetime
    model_name: str | None = None
    model_version: str | None = None


class SkillGapRequest(AttendXSchema):
    goal_completion_by_category: dict[str, float] = Field(default_factory=dict)
    kpi_by_category: dict[str, float] = Field(default_factory=dict)
    performance_review_remarks: str = Field(default="", max_length=8000)
