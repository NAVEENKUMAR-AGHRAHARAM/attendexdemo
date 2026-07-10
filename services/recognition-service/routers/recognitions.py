"""
Recognitions Router
"""
import uuid
import math
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from pydantic import BaseModel

from shared.auth.middleware import require_auth, TokenData
from shared.db.models.recognition_ai_rest import Recognition, Leaderboard, RecognitionCategory
from shared.kafka.producer import publish_event, TOPICS
from database import get_db

router = APIRouter()

class GiveRecognitionRequest(BaseModel):
    receiver_employee_id: uuid.UUID
    category_id: uuid.UUID
    points: int
    description: Optional[str] = None

@router.post("", status_code=status.HTTP_201_CREATED)
async def give_recognition(
    request: GiveRecognitionRequest,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    giver_id = uuid.UUID(token.user_id) if token.user_id else None
    if not giver_id:
        raise HTTPException(status_code=401, detail="Unauthorized")
        
    if giver_id == request.receiver_employee_id:
        raise HTTPException(status_code=400, detail="Cannot recognize yourself")

    cat_result = await db.execute(select(RecognitionCategory).where(RecognitionCategory.category_id == request.category_id))
    category = cat_result.scalar_one_or_none()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")

    recognition = Recognition(
        giver_employee_id=giver_id,
        receiver_employee_id=request.receiver_employee_id,
        category_id=request.category_id,
        points=request.points,
        description=request.description,
    )
    db.add(recognition)
    
    # Update leaderboard
    lb_result = await db.execute(select(Leaderboard).where(Leaderboard.employee_id == request.receiver_employee_id))
    leaderboard = lb_result.scalar_one_or_none()
    if not leaderboard:
        leaderboard = Leaderboard(
            employee_id=request.receiver_employee_id,
            total_points=request.points,
        )
        db.add(leaderboard)
    else:
        leaderboard.total_points += request.points

    await db.commit()
    await db.refresh(recognition)

    await publish_event(
        topic=TOPICS["recognition.created"],
        event_type="recognition.created",
        payload={
            "recognition_id": str(recognition.recognition_id),
            "giver_employee_id": str(giver_id),
            "receiver_employee_id": str(request.receiver_employee_id),
            "points": request.points,
            "category_name": category.category_name,
        },
        key=str(request.receiver_employee_id),
        tenant_id=token.tenant_id,
    )

    return {"success": True, "data": {"recognition_id": str(recognition.recognition_id)}, "errors": []}

@router.get("/received/{employee_id}")
async def get_received_recognitions(
    employee_id: uuid.UUID,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    query = select(Recognition, RecognitionCategory.category_name)\
        .join(RecognitionCategory, Recognition.category_id == RecognitionCategory.category_id)\
        .where(Recognition.receiver_employee_id == employee_id)\
        .order_by(Recognition.created_at.desc())

    total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar() or 0
    rows = (await db.execute(query.offset((page-1)*size).limit(size))).all()
    
    return {
        "success": True,
        "data": [{
            "recognition_id": str(r.Recognition.recognition_id),
            "giver_employee_id": str(r.Recognition.giver_employee_id),
            "category_name": r.category_name,
            "points": r.Recognition.points,
            "description": r.Recognition.description,
            "created_at": str(r.Recognition.created_at),
        } for r in rows],
        "total_count": total,
        "total_pages": math.ceil(total/size) if total else 1,
        "errors": [],
    }
