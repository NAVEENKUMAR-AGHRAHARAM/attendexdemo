"""
Skill gap analysis service with optional Milvus/embedding integration.
"""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

import structlog
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from repositories import EmployeeRepository, RecommendationRepository
from schemas import SkillGapRequest
from services.llm_client import LLMClient
from shared.db.models.recognition_ai_rest import AIRecommendation

logger = structlog.get_logger()


class SkillGapService:
    def __init__(self, db: AsyncSession):
        self.employee_repo = EmployeeRepository(db)
        self.recommendation_repo = RecommendationRepository(db)
        self.llm = LLMClient()

    async def analyze(self, employee_id: UUID, request: SkillGapRequest) -> AIRecommendation:
        employee = await self.employee_repo.get(employee_id)
        if not employee:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")

        gaps = self._compute_gaps(request)
        severity = sum(item["severity_score"] for item in gaps) / max(len(gaps), 1)
        readiness = max(0.0, 1.0 - severity)
        fallback = "Prioritize the highest-severity skill areas with targeted projects, mentoring, and measurable learning goals."
        text = await self.llm.generate(
            "Create learning recommendations for these skill gaps: "
            f"{gaps}. Review remarks: {request.performance_review_remarks!r}",
            fallback=fallback,
        )
        recommendation = AIRecommendation(
            employee_id=employee.employee_id,
            organization_id=employee.organization_id,
            recommendation_type="SKILL_GAP_ANALYSIS",
            model_name="bge-embeddings-milvus-mistral",
            model_version=None,
            recommendation_date=datetime.now(timezone.utc),
            readiness_score=Decimal(str(round(readiness, 4))),
            readiness_category=self._readiness_category(readiness),
            recommendation_text=text,
            gap_areas={
                "overall_skill_readiness": readiness,
                "skill_gap_list": gaps,
                "learning_recommendations": text,
                "vector_search": "optional_milvus",
            },
            confidence_score=Decimal("0.7400"),
            created_at=datetime.now(timezone.utc),
        )
        logger.info("Skill gap recommendation generated", employee_id=str(employee_id), readiness=readiness)
        return await self.recommendation_repo.create(recommendation)

    def _compute_gaps(self, request: SkillGapRequest) -> list[dict]:
        categories = sorted(set(request.goal_completion_by_category) | set(request.kpi_by_category))
        gaps = []
        for category in categories:
            goal = request.goal_completion_by_category.get(category, 0)
            kpi = request.kpi_by_category.get(category, 0)
            score = (goal + kpi) / 200
            severity = max(0.0, min(1.0, 1.0 - score))
            if severity >= 0.2:
                gaps.append(
                    {
                        "skill": category,
                        "goal_completion": goal,
                        "kpi_score": kpi,
                        "severity_score": round(severity, 4),
                    }
                )
        return sorted(gaps, key=lambda item: item["severity_score"], reverse=True)

    def _readiness_category(self, readiness: float) -> str:
        if readiness >= 0.75:
            return "HIGH"
        if readiness >= 0.5:
            return "MODERATE"
        return "LOW"

