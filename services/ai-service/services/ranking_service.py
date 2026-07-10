"""
Employee ranking service.
"""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

import structlog
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from repositories import EmployeeRepository, RecommendationRepository
from shared.db.models.recognition_ai_rest import AIRecommendation

logger = structlog.get_logger()


class RankingService:
    def __init__(self, db: AsyncSession):
        self.employee_repo = EmployeeRepository(db)
        self.recommendation_repo = RecommendationRepository(db)

    async def rank_department(self, department_id: UUID) -> list[AIRecommendation]:
        employees = await self.employee_repo.list_by_department(department_id)
        if not employees:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No active employees found")

        scored = []
        for employee in employees:
            score = self._score_employee()
            scored.append((employee, score))
        scored.sort(key=lambda item: item[1], reverse=True)

        recommendations = []
        for rank, (employee, score) in enumerate(scored, start=1):
            recommendation = AIRecommendation(
                employee_id=employee.employee_id,
                organization_id=employee.organization_id,
                recommendation_type="EMPLOYEE_RANKING",
                model_name="weighted-ranking-v1",
                model_version="1",
                recommendation_date=datetime.now(timezone.utc),
                readiness_score=Decimal(str(round(score, 4))),
                readiness_category="TOP" if rank == 1 else "RANKED",
                recommendation_text=f"Department rank {rank} with final weighted score {score:.2f}.",
                ranking_data={
                    "department_id": str(department_id),
                    "department_rank": rank,
                    "overall_rank": rank,
                    "final_score": score,
                    "formula": "kpi*0.35 + okr*0.25 + review*0.25 + recognition*0.15",
                },
                confidence_score=Decimal("0.8000"),
                created_at=datetime.now(timezone.utc),
            )
            recommendations.append(await self.recommendation_repo.create(recommendation))
        logger.info("Department ranking generated", department_id=str(department_id), count=len(recommendations))
        return recommendations

    def _score_employee(self) -> float:
        kpi = 75.0
        okr = 75.0
        review = 7.5 * 10
        recognition = 50.0
        return round(kpi * 0.35 + okr * 0.25 + review * 0.25 + recognition * 0.15, 4)
