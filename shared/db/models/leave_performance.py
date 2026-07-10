"""
Leave, Holiday & Performance Models
"""
import uuid
from datetime import datetime, date
from decimal import Decimal
from typing import Optional, List

from sqlalchemy import (
    String, Integer, Boolean, Text, Date, Numeric,
    ForeignKey, CheckConstraint
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from shared.db.base import Base, TimestampMixin


# ─── Leave & Holiday ──────────────────────────────────────────────────────────

class LeaveType(Base, TimestampMixin):
    __tablename__ = "leave_type"

    leave_type_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organization.organization_id"), nullable=False
    )
    leave_type_name: Mapped[str] = mapped_column(String(100), nullable=False)
    annual_quota: Mapped[Optional[int]] = mapped_column(Integer)
    is_paid: Mapped[bool] = mapped_column(Boolean, default=True)
    can_carry_forward: Mapped[bool] = mapped_column(Boolean, default=False)
    max_carry_forward_days: Mapped[Optional[int]] = mapped_column(Integer)
    requires_document: Mapped[bool] = mapped_column(Boolean, default=False)
    advance_notice_days: Mapped[Optional[int]] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(30), default="ACTIVE")


class LeaveRequest(Base, TimestampMixin):
    __tablename__ = "leave_request"
    __table_args__ = (
        CheckConstraint(
            "status IN ('PENDING','APPROVED','REJECTED','CANCELLED')",
            name="ck_leave_request_status"
        ),
    )

    leave_request_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    leave_type_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("leave_type.leave_type_id"), nullable=False
    )
    from_date: Mapped[date] = mapped_column(Date, nullable=False)
    to_date: Mapped[date] = mapped_column(Date, nullable=False)
    total_days: Mapped[Decimal] = mapped_column(Numeric(4, 1), nullable=False)
    reason: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), default="PENDING")
    applied_at: Mapped[Optional[datetime]] = mapped_column()
    approved_by: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))
    approved_at: Mapped[Optional[datetime]] = mapped_column()
    rejection_reason: Mapped[Optional[str]] = mapped_column(Text)
    document_url: Mapped[Optional[str]] = mapped_column(Text)


class LeaveBalance(Base, TimestampMixin):
    __tablename__ = "leave_balance"

    balance_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    leave_type_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("leave_type.leave_type_id"), nullable=False
    )
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    allocated_days: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 1))
    used_days: Mapped[Decimal] = mapped_column(Numeric(5, 1), default=0)
    carried_forward_days: Mapped[Decimal] = mapped_column(Numeric(5, 1), default=0)
    remaining_days: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 1))


class HolidayCalendar(Base, TimestampMixin):
    __tablename__ = "holiday_calendar"

    calendar_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organization.organization_id"), nullable=False
    )
    calendar_name: Mapped[Optional[str]] = mapped_column(String(200))
    year: Mapped[Optional[int]] = mapped_column(Integer)

    holidays: Mapped[List["Holiday"]] = relationship(back_populates="calendar")


class Holiday(Base, TimestampMixin):
    __tablename__ = "holiday"
    __table_args__ = (
        CheckConstraint(
            "holiday_type IN ('NATIONAL','REGIONAL','OPTIONAL')",
            name="ck_holiday_type"
        ),
    )

    holiday_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    calendar_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("holiday_calendar.calendar_id"), nullable=False
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organization.organization_id"), nullable=False
    )
    holiday_name: Mapped[str] = mapped_column(String(200), nullable=False)
    holiday_date: Mapped[date] = mapped_column(Date, nullable=False)
    holiday_type: Mapped[str] = mapped_column(String(50))

    calendar: Mapped["HolidayCalendar"] = relationship(back_populates="holidays")


class ApprovalWorkflow(Base, TimestampMixin):
    __tablename__ = "approval_workflow"

    workflow_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organization.organization_id"), nullable=False
    )
    workflow_name: Mapped[Optional[str]] = mapped_column(String(200))
    entity_type: Mapped[Optional[str]] = mapped_column(String(100))
    approval_levels: Mapped[Optional[int]] = mapped_column(Integer)
    approver_role: Mapped[Optional[str]] = mapped_column(String(100))


# ─── Performance ──────────────────────────────────────────────────────────────

class ReviewCycle(Base, TimestampMixin):
    __tablename__ = "review_cycle"

    cycle_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organization.organization_id"), nullable=False
    )
    cycle_name: Mapped[Optional[str]] = mapped_column(String(200))
    start_date: Mapped[Optional[date]] = mapped_column(Date)
    end_date: Mapped[Optional[date]] = mapped_column(Date)
    status: Mapped[Optional[str]] = mapped_column(String(30))

    reviews: Mapped[List["PerformanceReview"]] = relationship(back_populates="cycle")


class PerformanceGoal(Base, TimestampMixin):
    __tablename__ = "performance_goal"
    __table_args__ = (
        CheckConstraint(
            "status IN ('IN_PROGRESS','COMPLETED','CANCELLED')",
            name="ck_goal_status"
        ),
    )

    goal_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    category: Mapped[Optional[str]] = mapped_column(String(100))
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    weightage: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="IN_PROGRESS")
    completion_percentage: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=0)
    created_by: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))

    milestones: Mapped[List["GoalMilestone"]] = relationship(back_populates="goal")


class GoalMilestone(Base, TimestampMixin):
    __tablename__ = "goal_milestone"

    milestone_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    goal_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("performance_goal.goal_id"), nullable=False
    )
    milestone_title: Mapped[str] = mapped_column(String(300), nullable=False)
    due_date: Mapped[Optional[date]] = mapped_column(Date)
    completion_percentage: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=0)
    status: Mapped[str] = mapped_column(String(30), default="PENDING")

    goal: Mapped["PerformanceGoal"] = relationship(back_populates="milestones")


class KPI(Base, TimestampMixin):
    __tablename__ = "kpi"

    kpi_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    kpi_name: Mapped[str] = mapped_column(String(300), nullable=False)
    category: Mapped[Optional[str]] = mapped_column(String(100))
    target: Mapped[Decimal] = mapped_column(Numeric(15, 4), nullable=False)
    achieved: Mapped[Decimal] = mapped_column(Numeric(15, 4), default=0)
    unit: Mapped[Optional[str]] = mapped_column(String(50))
    score: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=0)
    period: Mapped[str] = mapped_column(String(50), nullable=False)


class OKR(Base, TimestampMixin):
    __tablename__ = "okr"

    okr_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    objective: Mapped[str] = mapped_column(Text, nullable=False)
    period: Mapped[Optional[str]] = mapped_column(String(50))
    overall_progress: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=0)
    status: Mapped[str] = mapped_column(String(30), default="ACTIVE")

    key_results: Mapped[List["OKRKeyResult"]] = relationship(back_populates="okr")


class OKRKeyResult(Base, TimestampMixin):
    __tablename__ = "okr_key_result"

    key_result_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    okr_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("okr.okr_id"), nullable=False
    )
    key_result_text: Mapped[str] = mapped_column(Text, nullable=False)
    target_progress: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=100)
    current_progress: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=0)

    okr: Mapped["OKR"] = relationship(back_populates="key_results")


class Competency(Base, TimestampMixin):
    __tablename__ = "competency"

    competency_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organization.organization_id"), nullable=False
    )
    competency_name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)


class PerformanceReview(Base, TimestampMixin):
    __tablename__ = "performance_review"
    __table_args__ = (
        CheckConstraint("score >= 0 AND score <= 10", name="ck_review_score"),
    )

    review_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    reviewer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    review_cycle_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("review_cycle.cycle_id")
    )
    score: Mapped[Decimal] = mapped_column(Numeric(4, 2), nullable=False)
    remarks: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), default="SUBMITTED")

    cycle: Mapped[Optional["ReviewCycle"]] = relationship(back_populates="reviews")
    competency_ratings: Mapped[List["CompetencyRating"]] = relationship(back_populates="review")


class CompetencyRating(Base, TimestampMixin):
    __tablename__ = "competency_rating"

    rating_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    review_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("performance_review.review_id"), nullable=False
    )
    competency_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("competency.competency_id"), nullable=False
    )
    rating: Mapped[Optional[Decimal]] = mapped_column(Numeric(4, 2))
    remarks: Mapped[Optional[str]] = mapped_column(Text)

    review: Mapped["PerformanceReview"] = relationship(back_populates="competency_ratings")


class PerformanceImprovementPlan(Base, TimestampMixin):
    __tablename__ = "performance_improvement_plan"

    pip_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    reason: Mapped[Optional[str]] = mapped_column(Text)
    goals: Mapped[Optional[dict]] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(String(30), default="ACTIVE")
    created_by: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))
