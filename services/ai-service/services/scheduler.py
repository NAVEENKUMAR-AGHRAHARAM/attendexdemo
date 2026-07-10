"""
Ranking scheduler entrypoint.
"""
from __future__ import annotations

from uuid import UUID

import structlog

from database import AsyncSessionLocal
from services.ranking_service import RankingService

logger = structlog.get_logger()


async def run_department_ranking(department_id: UUID) -> int:
    async with AsyncSessionLocal() as db:
        recommendations = await RankingService(db).rank_department(department_id)
        logger.info("Scheduled ranking completed", department_id=str(department_id), count=len(recommendations))
        return len(recommendations)
