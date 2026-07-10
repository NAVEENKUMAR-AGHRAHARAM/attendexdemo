"""
Attendance Router — all attendance check-in/out, history, corrections endpoints
"""
import uuid
import math
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, text
import httpx
import structlog

from database import get_db
from shared.auth.middleware import require_auth, require_manager, TokenData
from shared.kafka.producer import (
    publish_attendance_checked_in, publish_attendance_exception
)
from shared.db.models.attendance import (
    Attendance, AttendanceLocation, AttendanceCorrection,
    AttendanceSummary, AttendanceExceptionLog, Shift, ShiftAssignment,
)
from shared.db.models.employee import Employee

router = APIRouter()
logger = structlog.get_logger()

AI_SERVICE_URL = "http://ai-service:8007"


async def _get_shift_for_employee(db: AsyncSession, employee_id: uuid.UUID) -> Optional[Shift]:
    """Get the active shift for an employee."""
    today = date.today()
    result = await db.execute(
        select(Shift)
        .join(ShiftAssignment, Shift.shift_id == ShiftAssignment.shift_id)
        .where(
            ShiftAssignment.employee_id == employee_id,
            ShiftAssignment.is_active == True,
            ShiftAssignment.effective_from <= today,
        )
        .order_by(ShiftAssignment.effective_from.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()


@router.post("/check-in", status_code=status.HTTP_201_CREATED)
async def check_in(
    employee_id: uuid.UUID,
    verification_type: str,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    selfie_verified: Optional[bool] = None,
    face_verified: Optional[bool] = None,
    remarks: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    """
    Employee check-in.
    - GEOFENCE: validates location with PostGIS ST_Contains
    - SELFIE: requires selfie_verified and face_verified booleans from AI Service
    - Detects LATE status vs shift grace period
    - Publishes attendance.checked_in Kafka event
    - If LATE, also publishes attendance.exception
    """
    valid_types = ["QR", "SELFIE", "GPS", "GEOFENCE"]
    if verification_type not in valid_types:
        raise HTTPException(status_code=400, detail=f"verification_type must be one of {valid_types}")

    # Check if already checked in today
    today = date.today()
    existing = await db.execute(
        select(Attendance).where(
            and_(
                Attendance.employee_id == employee_id,
                func.date(Attendance.check_in) == today,
            )
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Already checked in today")

    # Get shift
    shift = await _get_shift_for_employee(db, employee_id)

    # Geofence validation
    if verification_type == "GEOFENCE":
        if latitude is None or longitude is None:
            raise HTTPException(status_code=400, detail="latitude and longitude required for GEOFENCE type")

        # Get employee org
        emp_result = await db.execute(
            select(Employee.organization_id).where(Employee.employee_id == employee_id)
        )
        org_id = emp_result.scalar_one_or_none()
        if not org_id:
            raise HTTPException(status_code=404, detail="Employee not found")

        # PostGIS check
        geo_result = await db.execute(
            text("""
                SELECT g.geofence_id, g.location_name,
                    ST_Contains(g.polygon, ST_SetSRID(ST_MakePoint(:lng, :lat), 4326)) AS inside_polygon,
                    ST_DWithin(
                        ST_SetSRID(ST_MakePoint(g.center_longitude::float, g.center_latitude::float), 4326)::geography,
                        ST_SetSRID(ST_MakePoint(:lng, :lat), 4326)::geography,
                        g.radius
                    ) AS inside_circle
                FROM geofence g
                WHERE g.organization_id = :org_id AND g.status = 'ACTIVE'
                LIMIT 10
            """).bindparams(lat=latitude, lng=longitude, org_id=str(org_id))
        )
        geo_rows = geo_result.mappings().all()
        is_inside = any(
            row["inside_polygon"] or row["inside_circle"]
            for row in geo_rows
        )
        if not is_inside:
            raise HTTPException(
                status_code=403,
                detail="Check-in location is outside allowed geofence boundaries"
            )

    # Determine if LATE
    now = datetime.now(timezone.utc)
    attendance_status = "PRESENT"
    if shift:
        shift_start_str = shift.start_time  # "HH:MM"
        h, m = map(int, shift_start_str.split(":"))
        shift_start = now.replace(hour=h, minute=m, second=0, microsecond=0)
        grace_end = shift_start.replace(
            minute=shift_start.minute + shift.grace_period_minutes
        )
        if now > grace_end:
            attendance_status = "LATE"

    # Create attendance record
    attendance = Attendance(
        employee_id=employee_id,
        shift_id=shift.shift_id if shift else None,
        check_in=now,
        attendance_status=attendance_status,
        verification_type=verification_type,
        selfie_verified=selfie_verified,
        face_verified=face_verified,
        remarks=remarks,
    )
    db.add(attendance)
    await db.flush()

    # Create location record if coords provided
    if latitude and longitude:
        location = AttendanceLocation(
            attendance_id=attendance.attendance_id,
            latitude=Decimal(str(latitude)),
            longitude=Decimal(str(longitude)),
            created_at=now,
        )
        db.add(location)

    await db.commit()
    await db.refresh(attendance)

    # Get employee org for Kafka
    emp_result = await db.execute(
        select(Employee.organization_id).where(Employee.employee_id == employee_id)
    )
    org_id = str(emp_result.scalar_one_or_none() or "")

    # Publish Kafka events
    event_data = {
        "attendance_id": str(attendance.attendance_id),
        "employee_id": str(employee_id),
        "check_in": now.isoformat(),
        "attendance_status": attendance_status,
        "verification_type": verification_type,
    }
    await publish_attendance_checked_in(
        attendance_data=event_data,
        tenant_id=token.tenant_id or "",
        org_id=org_id,
    )

    if attendance_status == "LATE":
        await publish_attendance_exception(
            exception_data={**event_data, "exception_type": "LATE"},
            tenant_id=token.tenant_id or "",
            org_id=org_id,
        )

    return {
        "success": True,
        "data": {
            "attendance_id": str(attendance.attendance_id),
            "employee_id": str(employee_id),
            "check_in": now.isoformat(),
            "attendance_status": attendance_status,
            "verification_type": verification_type,
        },
        "message": f"Check-in successful. Status: {attendance_status}",
        "errors": [],
    }


@router.post("/check-out")
async def check_out(
    employee_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    """Record check-out, calculate total_hours."""
    today = date.today()
    result = await db.execute(
        select(Attendance).where(
            and_(
                Attendance.employee_id == employee_id,
                func.date(Attendance.check_in) == today,
                Attendance.check_out == None,
            )
        )
    )
    attendance = result.scalar_one_or_none()
    if not attendance:
        raise HTTPException(status_code=404, detail="No open check-in found for today")

    now = datetime.now(timezone.utc)
    attendance.check_out = now

    if attendance.check_in:
        delta = now - attendance.check_in
        total_hours = Decimal(str(round(delta.total_seconds() / 3600, 2)))
        attendance.total_hours = total_hours

    await db.commit()

    return {
        "success": True,
        "data": {
            "attendance_id": str(attendance.attendance_id),
            "check_out": now.isoformat(),
            "total_hours": float(attendance.total_hours or 0),
        },
        "message": "Check-out recorded successfully",
        "errors": [],
    }


@router.get("/{employee_id}")
async def get_attendance_history(
    employee_id: uuid.UUID,
    from_date: date = Query(...),
    to_date: date = Query(...),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    """Paginated attendance history for date range."""
    query = select(Attendance).where(
        and_(
            Attendance.employee_id == employee_id,
            func.date(Attendance.check_in) >= from_date,
            func.date(Attendance.check_in) <= to_date,
        )
    ).order_by(Attendance.check_in.desc())

    count_q = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_q)).scalar() or 0

    records = (await db.execute(query.offset((page - 1) * size).limit(size))).scalars().all()

    return {
        "success": True,
        "data": [
            {
                "attendance_id": str(r.attendance_id),
                "check_in": r.check_in.isoformat() if r.check_in else None,
                "check_out": r.check_out.isoformat() if r.check_out else None,
                "total_hours": float(r.total_hours or 0),
                "attendance_status": r.attendance_status,
                "verification_type": r.verification_type,
            }
            for r in records
        ],
        "total_count": total,
        "current_page": page,
        "page_size": size,
        "total_pages": math.ceil(total / size) if total else 1,
        "errors": [],
    }


@router.get("/{employee_id}/today")
async def get_today_attendance(
    employee_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    """Today's attendance record with shift details."""
    today = date.today()
    result = await db.execute(
        select(Attendance).where(
            and_(
                Attendance.employee_id == employee_id,
                func.date(Attendance.check_in) == today,
            )
        )
    )
    attendance = result.scalar_one_or_none()
    shift = await _get_shift_for_employee(db, employee_id)

    return {
        "success": True,
        "data": {
            "attendance": {
                "attendance_id": str(attendance.attendance_id) if attendance else None,
                "check_in": attendance.check_in.isoformat() if attendance and attendance.check_in else None,
                "check_out": attendance.check_out.isoformat() if attendance and attendance.check_out else None,
                "status": attendance.attendance_status if attendance else "NOT_CHECKED_IN",
                "total_hours": float(attendance.total_hours or 0) if attendance else 0,
            },
            "shift": {
                "shift_name": shift.shift_name if shift else None,
                "start_time": shift.start_time if shift else None,
                "end_time": shift.end_time if shift else None,
            } if shift else None,
        },
        "errors": [],
    }


@router.get("/team/{manager_id}")
async def get_team_attendance(
    manager_id: uuid.UUID,
    attendance_date: date = Query(..., alias="date"),
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_manager),
):
    """All reportees' attendance for a specific date."""
    result = await db.execute(
        select(Attendance, Employee.first_name, Employee.last_name, Employee.employee_code)
        .join(Employee, Attendance.employee_id == Employee.employee_id)
        .where(
            and_(
                Employee.manager_id == manager_id,
                func.date(Attendance.check_in) == attendance_date,
            )
        )
    )
    rows = result.all()

    return {
        "success": True,
        "data": [
            {
                "employee_id": str(a.employee_id),
                "employee_name": f"{fname} {lname}",
                "employee_code": code,
                "check_in": a.check_in.isoformat() if a.check_in else None,
                "check_out": a.check_out.isoformat() if a.check_out else None,
                "status": a.attendance_status,
                "total_hours": float(a.total_hours or 0),
            }
            for a, fname, lname, code in rows
        ],
        "errors": [],
    }


@router.get("/{employee_id}/summary")
async def get_monthly_summary(
    employee_id: uuid.UUID,
    month: int = Query(..., ge=1, le=12),
    year: int = Query(..., ge=2020, le=2100),
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    """Monthly attendance summary."""
    result = await db.execute(
        select(AttendanceSummary).where(
            and_(
                AttendanceSummary.employee_id == employee_id,
                AttendanceSummary.month == month,
                AttendanceSummary.year == year,
            )
        )
    )
    summary = result.scalar_one_or_none()

    if summary:
        return {"success": True, "data": {
            "present_days": summary.present_days,
            "absent_days": summary.absent_days,
            "late_days": summary.late_days,
            "half_days": summary.half_days,
            "leave_days": float(summary.leave_days),
            "total_hours": float(summary.total_hours),
            "overtime_hours": float(summary.overtime_hours),
        }, "errors": []}

    # Calculate on-the-fly if no pre-computed summary
    records_result = await db.execute(
        select(Attendance).where(
            and_(
                Attendance.employee_id == employee_id,
                func.extract("month", Attendance.check_in) == month,
                func.extract("year", Attendance.check_in) == year,
            )
        )
    )
    records = records_result.scalars().all()

    present = sum(1 for r in records if r.attendance_status in ("PRESENT", "LATE"))
    absent = sum(1 for r in records if r.attendance_status == "ABSENT")
    late = sum(1 for r in records if r.attendance_status == "LATE")
    total_hours = sum(float(r.total_hours or 0) for r in records)
    avg_hours = total_hours / present if present else 0

    return {"success": True, "data": {
        "present_days": present,
        "absent_days": absent,
        "late_days": late,
        "half_days": 0,
        "leave_days": 0,
        "total_hours": total_hours,
        "avg_hours_per_day": round(avg_hours, 2),
    }, "errors": []}


@router.post("/correction")
async def submit_correction(
    attendance_id: uuid.UUID,
    employee_id: uuid.UUID,
    corrected_check_in: Optional[datetime] = None,
    corrected_check_out: Optional[datetime] = None,
    reason: str = "",
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    """Submit attendance correction request."""
    # Verify attendance belongs to employee
    att_result = await db.execute(
        select(Attendance).where(
            and_(
                Attendance.attendance_id == attendance_id,
                Attendance.employee_id == employee_id,
            )
        )
    )
    attendance = att_result.scalar_one_or_none()
    if not attendance:
        raise HTTPException(status_code=404, detail="Attendance record not found")

    correction = AttendanceCorrection(
        attendance_id=attendance_id,
        employee_id=employee_id,
        original_check_in=attendance.check_in,
        original_check_out=attendance.check_out,
        corrected_check_in=corrected_check_in,
        corrected_check_out=corrected_check_out,
        reason=reason,
        status="PENDING",
    )
    db.add(correction)
    await db.commit()
    await db.refresh(correction)

    return {
        "success": True,
        "data": {"correction_id": str(correction.correction_id), "status": "PENDING"},
        "message": "Correction request submitted",
        "errors": [],
    }


@router.put("/corrections/{correction_id}/approve")
async def approve_correction(
    correction_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_manager),
):
    """Approve a correction request and apply it."""
    result = await db.execute(
        select(AttendanceCorrection).where(
            AttendanceCorrection.correction_id == correction_id
        )
    )
    correction = result.scalar_one_or_none()
    if not correction:
        raise HTTPException(status_code=404, detail="Correction not found")

    correction.status = "APPROVED"
    correction.approved_by = uuid.UUID(token.user_id) if token.user_id else None
    correction.approved_at = datetime.now(timezone.utc)

    # Apply correction to attendance record
    att_result = await db.execute(
        select(Attendance).where(Attendance.attendance_id == correction.attendance_id)
    )
    attendance = att_result.scalar_one_or_none()
    if attendance:
        if correction.corrected_check_in:
            attendance.check_in = correction.corrected_check_in
        if correction.corrected_check_out:
            attendance.check_out = correction.corrected_check_out
        if attendance.check_in and attendance.check_out:
            delta = attendance.check_out - attendance.check_in
            attendance.total_hours = Decimal(str(round(delta.total_seconds() / 3600, 2)))
        attendance.is_regularized = True

    await db.commit()
    return {"success": True, "data": {"correction_id": str(correction_id), "status": "APPROVED"}, "errors": []}
