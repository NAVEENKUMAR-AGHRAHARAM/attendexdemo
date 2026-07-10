"""
Promotion readiness recommendation service.
"""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

import structlog
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from repositories import EmployeeRepository, RecommendationRepository
from schemas import PromotionReadinessRequest
from services.llm_client import LLMClient
from shared.db.models.recognition_ai_rest import AIRecommendation

logger = structlog.get_logger()


class PromotionService:
    def __init__(self, db: AsyncSession):
        self.employee_repo = EmployeeRepository(db)
        self.recommendation_repo = RecommendationRepository(db)
        self.llm = LLMClient()

    async def assess(self, employee_id: UUID, request: PromotionReadinessRequest) -> AIRecommendation:
        employee = await self.employee_repo.get(employee_id)
        if not employee:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")

        sentiment = self._manager_sentiment(request.manager_remarks)
        score = self._readiness_score(request, sentiment)
        category = self._category(score, request.tenure_months)
        fallback = (
            f"{category}: readiness score {score:.2f}. Focus on KPI/OKR consistency, "
            "manager alignment, and visible ownership before the next calibration."
        )
        text = await self.llm.generate(
            "Write a concise HR promotion readiness recommendation using this data: "
            f"score={score:.2f}, category={category}, sentiment={sentiment:.2f}, "
            f"kpi={request.kpi_percent}, okr={request.okr_percent}, remarks={request.manager_remarks!r}.",
            fallback=fallback,
        )

        recommendation = AIRecommendation(
            employee_id=employee.employee_id,
            organization_id=employee.organization_id,
            recommendation_type="PROMOTION_READINESS",
            model_name="mistral-via-ollama",
            model_version=None,
            recommendation_date=datetime.now(timezone.utc),
            readiness_score=Decimal(str(round(score, 4))),
            readiness_category=category,
            recommendation_text=text,
            gap_areas={"manager_sentiment": sentiment, "inputs": request.model_dump()},
            confidence_score=Decimal(str(round(min(0.95, 0.65 + abs(score - 0.5) * 0.5), 4))),
            created_at=datetime.now(timezone.utc),
        )
        logger.info("Promotion readiness generated", employee_id=str(employee_id), score=score, category=category)
        return await self.recommendation_repo.create(recommendation)

    async def department_ranking(self, department_id: UUID) -> list[AIRecommendation]:
        employees = await self.employee_repo.list_by_department(department_id)
        results = []
        for employee in employees:
            latest = await self.recommendation_repo.latest_by_type(
                employee.employee_id, "PROMOTION_READINESS"
            )
            if latest:
                results.append(latest)
        return sorted(results, key=lambda item: float(item.readiness_score or 0), reverse=True)

    def _readiness_score(self, request: PromotionReadinessRequest, sentiment: float) -> float:
        score = (
            (request.kpi_percent / 100) * 0.22
            + (request.okr_percent / 100) * 0.20
            + (request.performance_review_average / 10) * 0.20
            + (request.goal_completion / 100) * 0.16
            + min(request.recognition_points / 100, 1) * 0.08
            + min(request.tenure_months / 36, 1) * 0.06
            + request.manager_recommendation * 0.05
            + sentiment * 0.03
        )
        return max(0.0, min(1.0, score))

    def _category(self, score: float, tenure_months: float) -> str:
        if score >= 0.78 and tenure_months >= 36:
            return "OVERDUE"
        if score >= 0.70:
            return "READY"
        if score >= 0.45:
            return "DEVELOPING"
        return "NOT_READY"

    def _manager_sentiment(self, remarks: str) -> float:
        positive = {"strong", "excellent", "ready", "leader", "consistent", "ownership", "impact"}
        negative = {"concern", "inconsistent", "late", "weak", "risk", "needs improvement", "not ready"}
        text = remarks.lower()
        pos = sum(1 for word in positive if word in text)
        neg = sum(1 for word in negative if word in text)
        return max(0.0, min(1.0, 0.5 + (pos - neg) * 0.12))

