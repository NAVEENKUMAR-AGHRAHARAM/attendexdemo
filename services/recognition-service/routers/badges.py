"""
Badges Router
"""
import uuid
import math
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from pydantic import BaseModel

from shared.auth.middleware import require_auth, require_hr, TokenData
from shared.db.models.recognition_ai_rest import Badge, EmployeeBadge
from database import get_db

router = APIRouter()

class BadgeCreateRequest(BaseModel):
    badge_name: str
    description: Optional[str] = None
    icon_url: Optional[str] = None
    points_required: int = 0

class AwardBadgeRequest(BaseModel):
    employee_id: uuid.UUID

@router.post("", status_code=status.HTTP_201_CREATED)
async def create_badge(
    request: BadgeCreateRequest,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_hr),
):
    badge = Badge(
        organization_id=uuid.UUID(token.organization_id) if token.organization_id else None,
        badge_name=request.badge_name,
        description=request.description,
        icon_url=request.icon_url,
        points_required=request.points_required,
    )
    db.add(badge)
    await db.commit()
    await db.refresh(badge)
    return {"success": True, "data": {"badge_id": str(badge.badge_id)}, "errors": []}

@router.post("/{badge_id}/award", status_code=status.HTTP_201_CREATED)
async def award_badge(
    badge_id: uuid.UUID,
    request: AwardBadgeRequest,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_hr),
):
    employee_badge = EmployeeBadge(
        employee_id=request.employee_id,
        badge_id=badge_id,
    )
    db.add(employee_badge)
    await db.commit()
    return {"success": True, "data": {"employee_id": str(request.employee_id), "badge_id": str(badge_id)}, "errors": []}

@router.get("/{employee_id}")
async def get_employee_badges(
    employee_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    query = select(EmployeeBadge, Badge)\
        .join(Badge, EmployeeBadge.badge_id == Badge.badge_id)\
        .where(EmployeeBadge.employee_id == employee_id)\
        .order_by(EmployeeBadge.awarded_at.desc())
        
    result = await db.execute(query)
    rows = result.all()
    
    return {"success": True, "data": [{
        "badge_id": str(r.Badge.badge_id),
        "badge_name": r.Badge.badge_name,
        "description": r.Badge.description,
        "icon_url": r.Badge.icon_url,
        "awarded_at": str(r.EmployeeBadge.awarded_at),
    } for r in rows], "errors": []}
