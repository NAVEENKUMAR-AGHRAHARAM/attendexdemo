"""
Holidays Calendar Router
"""
import uuid
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from pydantic import BaseModel

from shared.auth.middleware import require_auth, require_hr, TokenData
from shared.db.models.leave_performance import Holiday
from database import get_db

router = APIRouter()

class HolidayCreateRequest(BaseModel):
    holiday_name: str
    holiday_date: date
    type: str = "NATIONAL"

@router.post("", status_code=status.HTTP_201_CREATED)
async def create_holiday(
    request: HolidayCreateRequest,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_hr),
):
    holiday = Holiday(
        organization_id=uuid.UUID(token.organization_id) if token.organization_id else None,
        holiday_name=request.holiday_name,
        holiday_date=request.holiday_date,
        type=request.type,
    )
    db.add(holiday)
    await db.commit()
    await db.refresh(holiday)
    return {"success": True, "data": {"holiday_id": str(holiday.holiday_id)}, "errors": []}

@router.get("")
async def get_holidays(
    year: int = Query(...),
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    query = select(Holiday).where(
        and_(
            Holiday.organization_id == uuid.UUID(token.organization_id) if token.organization_id else True,
            Holiday.year == year
        )
    ).order_by(Holiday.holiday_date.asc())
    
    result = await db.execute(query)
    holidays = result.scalars().all()
    
    return {"success": True, "data": [{
        "holiday_id": str(h.holiday_id),
        "holiday_name": h.holiday_name,
        "holiday_date": str(h.holiday_date),
        "type": h.type,
    } for h in holidays], "errors": []}
