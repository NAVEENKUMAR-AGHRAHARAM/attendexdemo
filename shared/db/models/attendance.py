"""
Attendance & GPS/Geofencing Models
Tables: attendance, attendance_location, attendance_correction,
        attendance_regularization, overtime_record, attendance_summary,
        attendance_policy, attendance_exception_log, break_record,
        work_from_home_request, remote_work_log, attendance_import_log,
        shift, shift_assignment,
        gps_tracking, geofence, geofence_assignment, location_history,
        geofence_violation_log, location_tag, route_definition, location_alert
"""
import uuid
from datetime import datetime, date
from decimal import Decimal
from typing import Optional, List

from sqlalchemy import (
    String, Integer, Boolean, Text, Date, Numeric,
    ForeignKey, CheckConstraint, BigInteger
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from geoalchemy2 import Geometry

from shared.db.base import Base, TimestampMixin


# ─── Shift ────────────────────────────────────────────────────────────────────

class Shift(Base, TimestampMixin):
    __tablename__ = "shift"

    shift_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organization.organization_id"), nullable=False
    )
    shift_name: Mapped[str] = mapped_column(String(200), nullable=False)
    start_time: Mapped[str] = mapped_column(String(10), nullable=False)  # "HH:MM"
    end_time: Mapped[str] = mapped_column(String(10), nullable=False)
    grace_period_minutes: Mapped[int] = mapped_column(Integer, default=15)
    is_night_shift: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(String(30), default="ACTIVE")


class ShiftAssignment(Base, TimestampMixin):
    __tablename__ = "shift_assignment"

    assignment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    shift_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("shift.shift_id"), nullable=False
    )
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[Optional[date]] = mapped_column(Date)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


# ─── Attendance ───────────────────────────────────────────────────────────────

class Attendance(Base, TimestampMixin):
    __tablename__ = "attendance"
    __table_args__ = (
        CheckConstraint(
            "attendance_status IN ('PRESENT','ABSENT','LATE','HALF_DAY','ON_LEAVE','HOLIDAY')",
            name="ck_attendance_status"
        ),
        CheckConstraint(
            "verification_type IN ('QR','SELFIE','GPS','GEOFENCE')",
            name="ck_attendance_verification_type"
        ),
    )

    attendance_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    shift_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("shift.shift_id")
    )
    check_in: Mapped[Optional[datetime]] = mapped_column()
    check_out: Mapped[Optional[datetime]] = mapped_column()
    total_hours: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 2))
    attendance_status: Mapped[Optional[str]] = mapped_column(String(30))
    verification_type: Mapped[Optional[str]] = mapped_column(String(30))
    selfie_verified: Mapped[Optional[bool]] = mapped_column(Boolean)
    face_verified: Mapped[Optional[bool]] = mapped_column(Boolean)
    is_regularized: Mapped[bool] = mapped_column(Boolean, default=False)
    remarks: Mapped[Optional[str]] = mapped_column(Text)

    location: Mapped[Optional["AttendanceLocation"]] = relationship(
        back_populates="attendance", uselist=False
    )


class AttendanceLocation(Base):
    __tablename__ = "attendance_location"

    location_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    attendance_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("attendance.attendance_id"), nullable=False
    )
    latitude: Mapped[Decimal] = mapped_column(Numeric(10, 8), nullable=False)
    longitude: Mapped[Decimal] = mapped_column(Numeric(11, 8), nullable=False)
    accuracy: Mapped[Optional[Decimal]] = mapped_column(Numeric(8, 2))
    address: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column()

    attendance: Mapped["Attendance"] = relationship(back_populates="location")


class AttendanceCorrection(Base, TimestampMixin):
    __tablename__ = "attendance_correction"
    __table_args__ = (
        CheckConstraint(
            "status IN ('PENDING','APPROVED','REJECTED')",
            name="ck_attendance_correction_status"
        ),
    )

    correction_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    attendance_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("attendance.attendance_id"), nullable=False
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    original_check_in: Mapped[Optional[datetime]] = mapped_column()
    original_check_out: Mapped[Optional[datetime]] = mapped_column()
    corrected_check_in: Mapped[Optional[datetime]] = mapped_column()
    corrected_check_out: Mapped[Optional[datetime]] = mapped_column()
    reason: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), default="PENDING")
    approved_by: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))
    approved_at: Mapped[Optional[datetime]] = mapped_column()


class AttendanceRegularization(Base, TimestampMixin):
    __tablename__ = "attendance_regularization"

    regularization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    attendance_date: Mapped[Optional[date]] = mapped_column(Date)
    reason: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), default="PENDING")
    approved_by: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))


class OvertimeRecord(Base, TimestampMixin):
    __tablename__ = "overtime_record"

    overtime_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    attendance_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("attendance.attendance_id")
    )
    overtime_hours: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 2))
    overtime_date: Mapped[Optional[date]] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(30), default="PENDING")
    approved_by: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))


class AttendanceSummary(Base, TimestampMixin):
    __tablename__ = "attendance_summary"

    summary_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    month: Mapped[int] = mapped_column(Integer, nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    present_days: Mapped[int] = mapped_column(Integer, default=0)
    absent_days: Mapped[int] = mapped_column(Integer, default=0)
    late_days: Mapped[int] = mapped_column(Integer, default=0)
    half_days: Mapped[int] = mapped_column(Integer, default=0)
    leave_days: Mapped[Decimal] = mapped_column(Numeric(5, 1), default=0)
    total_hours: Mapped[Decimal] = mapped_column(Numeric(7, 2), default=0)
    overtime_hours: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=0)


class AttendancePolicy(Base, TimestampMixin):
    __tablename__ = "attendance_policy"

    policy_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organization.organization_id"), nullable=False
    )
    policy_name: Mapped[str] = mapped_column(String(200), nullable=False)
    policy_details: Mapped[Optional[dict]] = mapped_column(JSONB)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class AttendanceExceptionLog(Base):
    __tablename__ = "attendance_exception_log"

    exception_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    attendance_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("attendance.attendance_id")
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    exception_type: Mapped[str] = mapped_column(String(100))
    exception_date: Mapped[date] = mapped_column(Date)
    description: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column()


class BreakRecord(Base, TimestampMixin):
    __tablename__ = "break_record"

    break_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    attendance_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("attendance.attendance_id"), nullable=False
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    break_start: Mapped[Optional[datetime]] = mapped_column()
    break_end: Mapped[Optional[datetime]] = mapped_column()
    break_minutes: Mapped[Optional[int]] = mapped_column(Integer)
    break_type: Mapped[str] = mapped_column(String(50), default="LUNCH")


class WorkFromHomeRequest(Base, TimestampMixin):
    __tablename__ = "work_from_home_request"

    wfh_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    from_date: Mapped[date] = mapped_column(Date, nullable=False)
    to_date: Mapped[date] = mapped_column(Date, nullable=False)
    reason: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), default="PENDING")
    approved_by: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))


class RemoteWorkLog(Base, TimestampMixin):
    __tablename__ = "remote_work_log"

    log_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    work_date: Mapped[date] = mapped_column(Date, nullable=False)
    tasks_completed: Mapped[Optional[str]] = mapped_column(Text)
    hours_worked: Mapped[Optional[Decimal]] = mapped_column(Numeric(4, 2))


class AttendanceImportLog(Base):
    __tablename__ = "attendance_import_log"

    import_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organization.organization_id"), nullable=False
    )
    file_name: Mapped[str] = mapped_column(String(300))
    total_rows: Mapped[int] = mapped_column(Integer, default=0)
    success_rows: Mapped[int] = mapped_column(Integer, default=0)
    failed_rows: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(50))
    errors: Mapped[Optional[dict]] = mapped_column(JSONB)
    imported_by: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))
    created_at: Mapped[datetime] = mapped_column()


# ─── GPS & Geofencing ─────────────────────────────────────────────────────────

class GPSTracking(Base):
    __tablename__ = "gps_tracking"

    gps_log_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    latitude: Mapped[Decimal] = mapped_column(Numeric(10, 8), nullable=False)
    longitude: Mapped[Decimal] = mapped_column(Numeric(11, 8), nullable=False)
    speed: Mapped[Optional[Decimal]] = mapped_column(Numeric(8, 2))
    heading: Mapped[Optional[Decimal]] = mapped_column(Numeric(6, 2))
    altitude: Mapped[Optional[Decimal]] = mapped_column(Numeric(8, 2))
    accuracy: Mapped[Optional[Decimal]] = mapped_column(Numeric(8, 2))
    timestamp: Mapped[datetime] = mapped_column(nullable=False)
    battery_level: Mapped[Optional[int]] = mapped_column(Integer)
    network_type: Mapped[Optional[str]] = mapped_column(String(30))
    created_at: Mapped[datetime] = mapped_column()


class Geofence(Base, TimestampMixin):
    __tablename__ = "geofence"
    __table_args__ = (
        CheckConstraint(
            "geofence_type IN ('POLYGON', 'CIRCLE')",
            name="ck_geofence_type"
        ),
    )

    geofence_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organization.organization_id"), nullable=False
    )
    branch_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))
    location_name: Mapped[str] = mapped_column(String(200), nullable=False)
    polygon: Mapped[Optional[str]] = mapped_column(Geometry("POLYGON", srid=4326))
    center_latitude: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 8))
    center_longitude: Mapped[Optional[Decimal]] = mapped_column(Numeric(11, 8))
    radius: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2))
    geofence_type: Mapped[str] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(30), default="ACTIVE")


class GeofenceAssignment(Base, TimestampMixin):
    __tablename__ = "geofence_assignment"

    assignment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    geofence_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("geofence.geofence_id"), nullable=False
    )
    employee_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))
    department_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)


class LocationHistory(Base):
    __tablename__ = "location_history"

    history_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    date: Mapped[date] = mapped_column(Date)
    route_data: Mapped[Optional[dict]] = mapped_column(JSONB)
    total_distance: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2))
    created_at: Mapped[datetime] = mapped_column()


class GeofenceViolationLog(Base):
    __tablename__ = "geofence_violation_log"

    violation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    geofence_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))
    violation_type: Mapped[str] = mapped_column(String(50))
    latitude: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 8))
    longitude: Mapped[Optional[Decimal]] = mapped_column(Numeric(11, 8))
    violation_time: Mapped[datetime] = mapped_column()
    created_at: Mapped[datetime] = mapped_column()


class LocationTag(Base, TimestampMixin):
    __tablename__ = "location_tag"

    tag_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organization.organization_id"), nullable=False
    )
    tag_name: Mapped[str] = mapped_column(String(200), nullable=False)
    latitude: Mapped[Decimal] = mapped_column(Numeric(10, 8), nullable=False)
    longitude: Mapped[Decimal] = mapped_column(Numeric(11, 8), nullable=False)
    tag_type: Mapped[Optional[str]] = mapped_column(String(50))


class RouteDefinition(Base, TimestampMixin):
    __tablename__ = "route_definition"

    route_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organization.organization_id"), nullable=False
    )
    route_name: Mapped[str] = mapped_column(String(200), nullable=False)
    waypoints: Mapped[Optional[dict]] = mapped_column(JSONB)
    estimated_distance_km: Mapped[Optional[Decimal]] = mapped_column(Numeric(8, 2))


class LocationAlert(Base, TimestampMixin):
    __tablename__ = "location_alert"

    alert_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organization.organization_id"), nullable=False
    )
    alert_name: Mapped[str] = mapped_column(String(200), nullable=False)
    alert_type: Mapped[str] = mapped_column(String(50))
    trigger_condition: Mapped[Optional[dict]] = mapped_column(JSONB)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
