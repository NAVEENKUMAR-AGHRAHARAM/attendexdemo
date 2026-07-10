"""
Repository layer for AI predictions and recommendations.
"""
from __future__ import annotations

from uuid import UUID

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.db.models.employee import Employee
from shared.db.models.recognition_ai_rest import AIRecommendation, AIPrediction


class EmployeeRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get(self, employee_id: UUID) -> Employee | None:
        result = await self.db.execute(
            select(Employee).where(Employee.employee_id == employee_id)
        )
        return result.scalar_one_or_none()

    async def list_by_department(self, department_id: UUID) -> list[Employee]:
        result = await self.db.execute(
            select(Employee)
            .where(Employee.department_id == department_id)
            .where(Employee.status == "ACTIVE")
        )
        return list(result.scalars().all())


class PredictionRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, prediction: AIPrediction) -> AIPrediction:
        self.db.add(prediction)
        await self.db.commit()
        await self.db.refresh(prediction)
        return prediction

    async def latest_attrition(self, employee_id: UUID) -> AIPrediction | None:
        result = await self.db.execute(
            select(AIPrediction)
            .where(AIPrediction.employee_id == employee_id)
            .where(AIPrediction.prediction_type == "ATTRITION")
            .order_by(desc(AIPrediction.prediction_date), desc(AIPrediction.created_at))
            .limit(1)
        )
        return result.scalar_one_or_none()


class RecommendationRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, recommendation: AIRecommendation) -> AIRecommendation:
        self.db.add(recommendation)
        await self.db.commit()
        await self.db.refresh(recommendation)
        return recommendation

    async def latest_by_type(
        self,
        employee_id: UUID,
        recommendation_type: str,
    ) -> AIRecommendation | None:
        result = await self.db.execute(
            select(AIRecommendation)
            .where(AIRecommendation.employee_id == employee_id)
            .where(AIRecommendation.recommendation_type == recommendation_type)
            .order_by(
                desc(AIRecommendation.recommendation_date),
                desc(AIRecommendation.created_at),
            )
            .limit(1)
        )
        return result.scalar_one_or_none()

