"""
Leaderboard Router
"""
import uuid
import math
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from shared.auth.middleware import require_auth, TokenData
from shared.db.models.recognition_ai_rest import Leaderboard
from database import get_db

router = APIRouter()

@router.get("")
async def get_leaderboard(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    query = select(Leaderboard).order_by(Leaderboard.total_points.desc())

    total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar() or 0
    leaderboard = (await db.execute(query.offset((page-1)*size).limit(size))).scalars().all()
    
    return {
        "success": True,
        "data": [{
            "employee_id": str(lb.employee_id),
            "total_points": lb.total_points,
            "rank": lb.rank,
        } for lb in leaderboard],
        "total_count": total,
        "total_pages": math.ceil(total/size) if total else 1,
        "errors": [],
    }

@router.get("/{employee_id}")
async def get_employee_rank(
    employee_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    result = await db.execute(select(Leaderboard).where(Leaderboard.employee_id == employee_id))
    lb = result.scalar_one_or_none()
    
    if not lb:
        return {"success": True, "data": {"employee_id": str(employee_id), "total_points": 0, "rank": None}, "errors": []}

    return {"success": True, "data": {
        "employee_id": str(lb.employee_id),
        "total_points": lb.total_points,
        "rank": lb.rank,
    }, "errors": []}
