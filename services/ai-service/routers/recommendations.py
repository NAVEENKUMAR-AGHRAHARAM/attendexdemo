import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from schemas import PromotionReadinessRequest, SkillGapRequest
from services.promotion_service import PromotionService
from services.ranking_service import RankingService
from services.skill_gap_service import SkillGapService
from shared.auth.middleware import require_hr, require_manager

router = APIRouter()


def _recommendation_payload(recommendation) -> dict:
    return {
        "recommendation_id": str(recommendation.recommendation_id),
        "employee_id": str(recommendation.employee_id),
        "organization_id": str(recommendation.organization_id),
        "recommendation_type": recommendation.recommendation_type,
        "readiness_score": float(recommendation.readiness_score) if recommendation.readiness_score is not None else None,
        "readiness_category": recommendation.readiness_category,
        "recommendation_text": recommendation.recommendation_text,
        "confidence_score": float(recommendation.confidence_score) if recommendation.confidence_score is not None else None,
        "gap_areas": recommendation.gap_areas,
        "ranking_data": recommendation.ranking_data,
        "recommendation_date": recommendation.recommendation_date,
        "model_name": recommendation.model_name,
        "model_version": recommendation.model_version,
    }


@router.post("/promotion/{employee_id}", dependencies=[Depends(require_manager)])
async def assess_promotion_readiness(
    employee_id: uuid.UUID,
    request: PromotionReadinessRequest,
    db: AsyncSession = Depends(get_db),
):
    try:
        recommendation = await PromotionService(db).assess(employee_id, request)
        return {"success": True, "data": _recommendation_payload(recommendation), "errors": []}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/promotion/department/{department_id}", dependencies=[Depends(require_manager)])
async def department_promotion_readiness(
    department_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    try:
        recommendations = await PromotionService(db).department_ranking(department_id)
        return {
            "success": True,
            "data": [_recommendation_payload(item) for item in recommendations],
            "errors": [],
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/skill-gap/{employee_id}", dependencies=[Depends(require_manager)])
async def analyze_skill_gap(
    employee_id: uuid.UUID,
    request: SkillGapRequest,
    db: AsyncSession = Depends(get_db),
):
    try:
        recommendation = await SkillGapService(db).analyze(employee_id, request)
        return {"success": True, "data": _recommendation_payload(recommendation), "errors": []}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/ranking/{department_id}", dependencies=[Depends(require_hr)])
async def get_employee_ranking(
    department_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    try:
        recommendations = await RankingService(db).rank_department(department_id)
        return {
            "success": True,
            "data": [_recommendation_payload(item) for item in recommendations],
            "errors": [],
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
