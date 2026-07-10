"""
Performance OKRs Router
"""
import uuid
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from pydantic import BaseModel

from shared.auth.middleware import require_auth, require_manager, TokenData
from shared.db.models.leave_performance import OKR, KeyResult
from database import get_db

router = APIRouter()

class OKRCreateRequest(BaseModel):
    employee_id: uuid.UUID
    objective: str
    year: int
    quarter: int

class KRCreateRequest(BaseModel):
    kr_title: str
    target: Decimal

@router.post("", status_code=status.HTTP_201_CREATED)
async def create_okr(
    request: OKRCreateRequest,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    okr = OKR(
        employee_id=request.employee_id,
        objective=request.objective,
        year=request.year,
        quarter=request.quarter,
        completion_percentage=Decimal("0"),
    )
    db.add(okr)
    await db.commit()
    await db.refresh(okr)
    return {"success": True, "data": {"okr_id": str(okr.okr_id)}, "errors": []}

@router.post("/{okr_id}/krs", status_code=status.HTTP_201_CREATED)
async def add_kr(
    okr_id: uuid.UUID,
    request: KRCreateRequest,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    kr = KeyResult(
        okr_id=okr_id,
        kr_title=request.kr_title,
        target=request.target,
        achieved=Decimal("0"),
        completion_percentage=Decimal("0"),
    )
    db.add(kr)
    await db.commit()
    return {"success": True, "data": {"kr_id": str(kr.kr_id)}, "errors": []}

@router.get("/{employee_id}")
async def get_okrs(
    employee_id: uuid.UUID,
    year: int = Query(...),
    quarter: Optional[int] = None,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    query = select(OKR).where(
        and_(OKR.employee_id == employee_id, OKR.year == year)
    )
    if quarter:
        query = query.where(OKR.quarter == quarter)
    
    result = await db.execute(query.order_by(OKR.quarter.asc()))
    okrs = result.scalars().all()
    
    return {"success": True, "data": [{
        "okr_id": str(o.okr_id),
        "objective": o.objective,
        "year": o.year,
        "quarter": o.quarter,
        "completion_percentage": float(o.completion_percentage),
    } for o in okrs], "errors": []}
