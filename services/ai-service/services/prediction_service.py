"""
Attrition prediction service.
"""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

import structlog
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ml.attrition_model import score_attrition_features
from repositories import EmployeeRepository, PredictionRepository
from schemas import AttritionFeatures
from services.mlflow_registry import MLflowRegistry
from shared.db.models.recognition_ai_rest import AIPrediction

logger = structlog.get_logger()


class PredictionService:
    def __init__(self, db: AsyncSession):
        self.employee_repo = EmployeeRepository(db)
        self.prediction_repo = PredictionRepository(db)
        self.registry = MLflowRegistry("attendx-attrition-model")

    async def predict_attrition(
        self,
        employee_id: UUID,
        features: AttritionFeatures | None = None,
    ) -> AIPrediction:
        employee = await self.employee_repo.get(employee_id)
        if not employee:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")

        engineered = features or self._fallback_features()
        score = score_attrition_features(engineered.model_dump())
        version = self.registry.model_version()

        prediction = AIPrediction(
            employee_id=employee.employee_id,
            organization_id=employee.organization_id,
            model_name="attendx-attrition-model",
            model_version=version,
            prediction_type="ATTRITION",
            prediction_date=datetime.now(timezone.utc),
            risk_score=Decimal(str(round(score["risk_score"], 4))),
            risk_category=score["risk_category"],
            confidence_score=Decimal(str(round(score["confidence_score"], 4))),
            top_risk_factors={"factors": score["top_risk_factors"], "features": engineered.model_dump()},
            created_at=datetime.now(timezone.utc),
        )
        logger.info("Attrition prediction generated", employee_id=str(employee_id), risk_score=score["risk_score"])
        return await self.prediction_repo.create(prediction)

    async def predict_department(self, department_id: UUID) -> list[AIPrediction]:
        employees = await self.employee_repo.list_by_department(department_id)
        return [await self.predict_attrition(employee.employee_id) for employee in employees]

    async def latest_attrition(self, employee_id: UUID) -> AIPrediction:
        prediction = await self.prediction_repo.latest_attrition(employee_id)
        if not prediction:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prediction not found")
        return prediction

    def _fallback_features(self) -> AttritionFeatures:
        return AttritionFeatures(
            attendance_rate=0.9,
            late_checkins=2,
            leave_utilization=0.4,
            performance_trend=0,
            recognition_points=20,
            months_since_promotion=12,
            manager_changes=0,
            department_transfers=0,
        )

