"""
Performance KPIs Router
"""
import uuid
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from pydantic import BaseModel

from shared.auth.middleware import require_auth, require_manager, TokenData
from shared.db.models.leave_performance import KPI
from database import get_db

router = APIRouter()


class KPICreateRequest(BaseModel):
    employee_id: uuid.UUID
    kpi_name: str
    target: Decimal
    period: str


class KPIUpdateRequest(BaseModel):
    achieved: Decimal


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_kpi(
    request: KPICreateRequest,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_manager),
):
    """Manager creates KPI for employee."""
    kpi = KPI(
        employee_id=request.employee_id,
        kpi_name=request.kpi_name,
        target=request.target,
        achieved=Decimal("0"),
        score=Decimal("0"),
        period=request.period,
        created_by=uuid.UUID(token.user_id) if token.user_id else None,
    )
    db.add(kpi)
    await db.commit()
    await db.refresh(kpi)
    return {"success": True, "data": {"kpi_id": str(kpi.kpi_id)}, "errors": []}


@router.get("/{employee_id}")
async def get_kpis(
    employee_id: uuid.UUID,
    period: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    query = select(KPI).where(KPI.employee_id == employee_id)
    if period:
        query = query.where(KPI.period == period)
    result = await db.execute(query.order_by(KPI.created_at.desc()))
    kpis = result.scalars().all()
    
    return {"success": True, "data": [{
        "kpi_id": str(k.kpi_id),
        "kpi_name": k.kpi_name,
        "target": float(k.target),
        "achieved": float(k.achieved),
        "score": float(k.score),
        "period": k.period,
    } for k in kpis], "errors": []}


@router.put("/{kpi_id}")
async def update_kpi(
    kpi_id: uuid.UUID,
    request: KPIUpdateRequest,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    """Update KPI achievement and auto-calculate score."""
    result = await db.execute(select(KPI).where(KPI.kpi_id == kpi_id))
    kpi = result.scalar_one_or_none()
    if not kpi:
        raise HTTPException(status_code=404, detail="KPI not found")

    kpi.achieved = request.achieved
    if kpi.target > 0:
        score = (kpi.achieved / kpi.target) * 100
        kpi.score = min(score, Decimal("100"))

    await db.commit()
    return {"success": True, "data": {"kpi_id": str(kpi_id), "score": float(kpi.score)}, "errors": []}
