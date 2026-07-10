"""
Leave Types Router
"""
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from shared.auth.middleware import require_auth, require_hr, TokenData
from shared.db.models.leave_performance import LeaveType
from database import get_db

router = APIRouter()

class LeaveTypeCreateRequest(BaseModel):
    leave_type_name: str
    description: Optional[str] = None
    default_days: int
    is_paid: bool = True
    requires_approval: bool = True
    carry_forward_allowed: bool = False

@router.post("", status_code=status.HTTP_201_CREATED)
async def create_leave_type(
    request: LeaveTypeCreateRequest,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_hr),
):
    leave_type = LeaveType(
        organization_id=uuid.UUID(token.organization_id) if token.organization_id else None,
        leave_type_name=request.leave_type_name,
        description=request.description,
        default_days=request.default_days,
        is_paid=request.is_paid,
        requires_approval=request.requires_approval,
        carry_forward_allowed=request.carry_forward_allowed,
    )
    db.add(leave_type)
    await db.commit()
    await db.refresh(leave_type)
    return {"success": True, "data": {"leave_type_id": str(leave_type.leave_type_id)}, "errors": []}

@router.get("")
async def get_leave_types(
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    query = select(LeaveType)
    if token.organization_id:
        query = query.where(LeaveType.organization_id == uuid.UUID(token.organization_id))
    
    result = await db.execute(query)
    types = result.scalars().all()
    
    return {"success": True, "data": [{
        "leave_type_id": str(t.leave_type_id),
        "leave_type_name": t.leave_type_name,
        "default_days": t.default_days,
        "is_paid": t.is_paid,
        "requires_approval": t.requires_approval,
    } for t in types], "errors": []}
