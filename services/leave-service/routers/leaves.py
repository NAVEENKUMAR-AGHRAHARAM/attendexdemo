"""
Leave Service — Leave Requests Router
All leave lifecycle endpoints: apply, approve, reject, cancel, history
"""
import uuid
import math
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from pydantic import BaseModel

from shared.auth.middleware import require_auth, require_manager, TokenData
from shared.kafka.producer import publish_leave_requested, publish_leave_approved, publish_event, TOPICS
from shared.db.models.leave_performance import (
    LeaveRequest, LeaveType, LeaveBalance,
)
import sys
import os
sys.path.insert(0, '/app')
from database import get_db

router = APIRouter()


class ApplyLeaveRequest(BaseModel):
    employee_id: uuid.UUID
    leave_type_id: uuid.UUID
    from_date: date
    to_date: date
    reason: Optional[str] = None


class ApproveRejectRequest(BaseModel):
    rejection_reason: Optional[str] = None


@router.post("", status_code=status.HTTP_201_CREATED)
async def apply_leave(
    request: ApplyLeaveRequest,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    """
    Apply for leave.
    1. Validates leave type exists in the org
    2. Checks no overlapping approved leave
    3. Calculates total_days (excluding weekends based on policy)
    4. Checks sufficient balance
    5. Creates leave_request
    6. Publishes leave.requested Kafka event
    """
    # Check leave type
    lt_result = await db.execute(
        select(LeaveType).where(LeaveType.leave_type_id == request.leave_type_id)
    )
    leave_type = lt_result.scalar_one_or_none()
    if not leave_type:
        raise HTTPException(status_code=404, detail="Leave type not found")

    # Check overlap
    overlap_result = await db.execute(
        select(LeaveRequest).where(
            and_(
                LeaveRequest.employee_id == request.employee_id,
                LeaveRequest.status.in_(["PENDING", "APPROVED"]),
                LeaveRequest.from_date <= request.to_date,
                LeaveRequest.to_date >= request.from_date,
            )
        )
    )
    if overlap_result.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Overlapping leave request exists")

    # Calculate business days
    total_days = Decimal(str(
        sum(1 for d in _date_range(request.from_date, request.to_date)
            if d.weekday() < 5)
    ))

    # Check balance
    current_year = request.from_date.year
    balance_result = await db.execute(
        select(LeaveBalance).where(
            and_(
                LeaveBalance.employee_id == request.employee_id,
                LeaveBalance.leave_type_id == request.leave_type_id,
                LeaveBalance.year == current_year,
            )
        )
    )
    balance = balance_result.scalar_one_or_none()
    if balance and balance.remaining_days is not None:
        if Decimal(str(balance.remaining_days)) < total_days:
            raise HTTPException(
                status_code=400,
                detail=f"Insufficient leave balance. Available: {balance.remaining_days}, Requested: {total_days}"
            )

    leave = LeaveRequest(
        employee_id=request.employee_id,
        leave_type_id=request.leave_type_id,
        from_date=request.from_date,
        to_date=request.to_date,
        total_days=total_days,
        reason=request.reason,
        status="PENDING",
        applied_at=datetime.now(timezone.utc),
    )
    db.add(leave)
    await db.commit()
    await db.refresh(leave)

    await publish_leave_requested(
        leave_data={
            "leave_request_id": str(leave.leave_request_id),
            "employee_id": str(request.employee_id),
            "leave_type_name": leave_type.leave_type_name,
            "from_date": str(request.from_date),
            "to_date": str(request.to_date),
            "total_days": float(total_days),
            "status": "PENDING",
        },
        tenant_id=token.tenant_id or "",
        org_id="",
    )

    return {"success": True, "data": {
        "leave_request_id": str(leave.leave_request_id),
        "total_days": float(total_days),
        "status": "PENDING",
    }, "message": "Leave request submitted", "errors": []}


@router.put("/{leave_request_id}/approve")
async def approve_leave(
    leave_request_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_manager),
):
    """Approve a leave request and deduct from balance."""
    result = await db.execute(
        select(LeaveRequest).where(LeaveRequest.leave_request_id == leave_request_id)
    )
    leave = result.scalar_one_or_none()
    if not leave:
        raise HTTPException(status_code=404, detail="Leave request not found")
    if leave.status != "PENDING":
        raise HTTPException(status_code=400, detail=f"Cannot approve leave in {leave.status} status")

    leave.status = "APPROVED"
    leave.approved_by = uuid.UUID(token.user_id) if token.user_id else None
    leave.approved_at = datetime.now(timezone.utc)

    # Deduct from balance
    current_year = leave.from_date.year
    balance_result = await db.execute(
        select(LeaveBalance).where(
            and_(
                LeaveBalance.employee_id == leave.employee_id,
                LeaveBalance.leave_type_id == leave.leave_type_id,
                LeaveBalance.year == current_year,
            )
        )
    )
    balance = balance_result.scalar_one_or_none()
    if balance:
        balance.used_days = (balance.used_days or Decimal("0")) + leave.total_days
        if balance.allocated_days is not None:
            balance.remaining_days = balance.allocated_days - balance.used_days

    await db.commit()

    await publish_leave_approved(
        leave_data={
            "leave_request_id": str(leave_request_id),
            "employee_id": str(leave.employee_id),
            "status": "APPROVED",
        },
        tenant_id=token.tenant_id or "",
        org_id="",
    )

    return {"success": True, "data": {"leave_request_id": str(leave_request_id), "status": "APPROVED"}, "errors": []}


@router.put("/{leave_request_id}/reject")
async def reject_leave(
    leave_request_id: uuid.UUID,
    request: ApproveRejectRequest,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_manager),
):
    """Reject a leave request."""
    result = await db.execute(
        select(LeaveRequest).where(LeaveRequest.leave_request_id == leave_request_id)
    )
    leave = result.scalar_one_or_none()
    if not leave or leave.status != "PENDING":
        raise HTTPException(status_code=404, detail="Leave request not found or not pending")

    leave.status = "REJECTED"
    leave.rejection_reason = request.rejection_reason
    leave.approved_by = uuid.UUID(token.user_id) if token.user_id else None
    leave.approved_at = datetime.now(timezone.utc)
    await db.commit()

    await publish_event(
        topic=TOPICS["leave.rejected"],
        event_type="leave.rejected",
        payload={"leave_request_id": str(leave_request_id), "employee_id": str(leave.employee_id),
                 "rejection_reason": request.rejection_reason},
        key=str(leave.employee_id),
        tenant_id=token.tenant_id,
    )

    return {"success": True, "data": {"status": "REJECTED"}, "errors": []}


@router.put("/{leave_request_id}/cancel")
async def cancel_leave(
    leave_request_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    """Employee self-cancels a pending leave."""
    result = await db.execute(
        select(LeaveRequest).where(LeaveRequest.leave_request_id == leave_request_id)
    )
    leave = result.scalar_one_or_none()
    if not leave or leave.status not in ("PENDING",):
        raise HTTPException(status_code=400, detail="Can only cancel pending leave requests")

    leave.status = "CANCELLED"
    await db.commit()
    return {"success": True, "data": {"status": "CANCELLED"}, "errors": []}


@router.get("/history/{employee_id}")
async def get_leave_history(
    employee_id: uuid.UUID,
    year: int = Query(default=2024),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    """Paginated leave history for a year."""
    query = select(LeaveRequest, LeaveType.leave_type_name)\
        .join(LeaveType, LeaveRequest.leave_type_id == LeaveType.leave_type_id)\
        .where(
            and_(
                LeaveRequest.employee_id == employee_id,
                func.extract("year", LeaveRequest.from_date) == year,
            )
        ).order_by(LeaveRequest.created_at.desc())

    total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar() or 0
    rows = (await db.execute(query.offset((page-1)*size).limit(size))).all()

    return {
        "success": True,
        "data": [{
            "leave_request_id": str(r.LeaveRequest.leave_request_id),
            "leave_type_name": r.leave_type_name,
            "from_date": str(r.LeaveRequest.from_date),
            "to_date": str(r.LeaveRequest.to_date),
            "total_days": float(r.LeaveRequest.total_days),
            "status": r.LeaveRequest.status,
            "reason": r.LeaveRequest.reason,
        } for r in rows],
        "total_count": total,
        "current_page": page,
        "total_pages": math.ceil(total/size) if total else 1,
        "errors": [],
    }


@router.get("/pending-approvals/{manager_id}")
async def get_pending_approvals(
    manager_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_manager),
):
    """Get pending leave requests for manager's team."""
    from shared.db.models.employee import Employee
    result = await db.execute(
        select(LeaveRequest, LeaveType.leave_type_name, Employee.first_name, Employee.last_name)
        .join(LeaveType, LeaveRequest.leave_type_id == LeaveType.leave_type_id)
        .join(Employee, LeaveRequest.employee_id == Employee.employee_id)
        .where(
            and_(
                Employee.manager_id == manager_id,
                LeaveRequest.status == "PENDING",
            )
        )
        .order_by(LeaveRequest.created_at.asc())
    )
    rows = result.all()
    return {
        "success": True,
        "data": [{
            "leave_request_id": str(r.LeaveRequest.leave_request_id),
            "employee_name": f"{r.first_name} {r.last_name}",
            "leave_type_name": r.leave_type_name,
            "from_date": str(r.LeaveRequest.from_date),
            "to_date": str(r.LeaveRequest.to_date),
            "total_days": float(r.LeaveRequest.total_days),
            "reason": r.LeaveRequest.reason,
        } for r in rows],
        "errors": [],
    }


def _date_range(start: date, end: date):
    from datetime import timedelta
    current = start
    while current <= end:
        yield current
        current += timedelta(days=1)
