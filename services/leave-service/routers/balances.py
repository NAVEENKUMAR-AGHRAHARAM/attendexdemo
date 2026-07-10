"""
Leave Balances Router
"""
import uuid
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from pydantic import BaseModel

from shared.auth.middleware import require_auth, require_hr, TokenData
from shared.db.models.leave_performance import LeaveBalance, LeaveType
from database import get_db

router = APIRouter()

class BalanceUpdateRequest(BaseModel):
    allocated_days: Decimal
    used_days: Decimal
    remaining_days: Decimal

@router.get("/{employee_id}")
async def get_balances(
    employee_id: uuid.UUID,
    year: int = Query(...),
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    query = select(LeaveBalance, LeaveType.leave_type_name)\
        .join(LeaveType, LeaveBalance.leave_type_id == LeaveType.leave_type_id)\
        .where(
            and_(LeaveBalance.employee_id == employee_id, LeaveBalance.year == year)
        )
    result = await db.execute(query)
    rows = result.all()
    
    return {"success": True, "data": [{
        "balance_id": str(r.LeaveBalance.balance_id),
        "leave_type_id": str(r.LeaveBalance.leave_type_id),
        "leave_type_name": r.leave_type_name,
        "year": r.LeaveBalance.year,
        "allocated_days": float(r.LeaveBalance.allocated_days),
        "used_days": float(r.LeaveBalance.used_days),
        "remaining_days": float(r.LeaveBalance.remaining_days),
    } for r in rows], "errors": []}

@router.put("/{balance_id}")
async def update_balance(
    balance_id: uuid.UUID,
    request: BalanceUpdateRequest,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_hr),
):
    result = await db.execute(select(LeaveBalance).where(LeaveBalance.balance_id == balance_id))
    balance = result.scalar_one_or_none()
    if not balance:
        raise HTTPException(status_code=404, detail="Balance not found")
        
    balance.allocated_days = request.allocated_days
    balance.used_days = request.used_days
    balance.remaining_days = request.remaining_days
    await db.commit()
    return {"success": True, "data": {"balance_id": str(balance_id)}, "errors": []}
