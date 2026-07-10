"""
Performance Reviews Router
"""
import uuid
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from pydantic import BaseModel

from shared.auth.middleware import require_auth, require_manager, TokenData
from shared.db.models.leave_performance import PerformanceReview, PerformanceReviewCycle
from shared.kafka.producer import publish_event, TOPICS
from database import get_db

router = APIRouter()

class ReviewCreateRequest(BaseModel):
    employee_id: uuid.UUID
    reviewer_id: uuid.UUID
    cycle_id: uuid.UUID
    score: Decimal
    feedback: str
    strengths: str
    areas_for_improvement: str
    status: str = "DRAFT"

@router.post("", status_code=status.HTTP_201_CREATED)
async def create_review(
    request: ReviewCreateRequest,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_manager),
):
    review = PerformanceReview(
        employee_id=request.employee_id,
        reviewer_id=request.reviewer_id,
        cycle_id=request.cycle_id,
        score=request.score,
        feedback=request.feedback,
        strengths=request.strengths,
        areas_for_improvement=request.areas_for_improvement,
        status=request.status,
    )
    db.add(review)
    await db.commit()
    await db.refresh(review)
    
    if request.status == "SUBMITTED":
        await publish_event(
            topic=TOPICS["performance.review_submitted"],
            event_type="performance.review_submitted",
            payload={"review_id": str(review.review_id), "employee_id": str(review.employee_id), "score": float(review.score)},
            key=str(review.employee_id),
            tenant_id=token.tenant_id,
        )

    return {"success": True, "data": {"review_id": str(review.review_id)}, "errors": []}

@router.get("/{employee_id}")
async def get_reviews(
    employee_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    result = await db.execute(
        select(PerformanceReview).where(PerformanceReview.employee_id == employee_id).order_by(PerformanceReview.created_at.desc())
    )
    reviews = result.scalars().all()
    
    return {"success": True, "data": [{
        "review_id": str(r.review_id),
        "cycle_id": str(r.cycle_id),
        "score": float(r.score),
        "feedback": r.feedback,
        "status": r.status,
    } for r in reviews], "errors": []}
