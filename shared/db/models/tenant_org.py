"""
Tenant & Organization Models
Tables: tenant, tenant_config, tenant_subscription, tenant_settings,
        organization, branch, cost_center, business_unit,
        org_holiday_policy, org_leave_policy, org_attendance_policy, org_work_schedule
"""
import uuid
from datetime import datetime, date
from decimal import Decimal
from typing import Optional, List

from sqlalchemy import (
    String, Integer, Boolean, Text, Date, Numeric,
    ForeignKey, UniqueConstraint, CheckConstraint
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from shared.db.base import Base, TimestampMixin


class Tenant(Base, TimestampMixin):
    __tablename__ = "tenant"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_name: Mapped[str] = mapped_column(String(200), nullable=False)
    tenant_code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="ACTIVE")

    # Relationships
    configs: Mapped[List["TenantConfig"]] = relationship(back_populates="tenant")
    subscriptions: Mapped[List["TenantSubscription"]] = relationship(back_populates="tenant")
    settings: Mapped[List["TenantSettings"]] = relationship(back_populates="tenant")
    organizations: Mapped[List["Organization"]] = relationship(back_populates="tenant")


class TenantConfig(Base, TimestampMixin):
    __tablename__ = "tenant_config"

    tenant_config_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tenant.tenant_id"), nullable=False
    )
    config_key: Mapped[str] = mapped_column(String(100), nullable=False)
    config_value: Mapped[Optional[str]] = mapped_column(Text)

    tenant: Mapped["Tenant"] = relationship(back_populates="configs")


class TenantSubscription(Base, TimestampMixin):
    __tablename__ = "tenant_subscription"

    subscription_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tenant.tenant_id"), nullable=False
    )
    plan_name: Mapped[Optional[str]] = mapped_column(String(100))
    max_employees: Mapped[Optional[int]] = mapped_column(Integer)
    start_date: Mapped[Optional[date]] = mapped_column(Date)
    end_date: Mapped[Optional[date]] = mapped_column(Date)
    status: Mapped[Optional[str]] = mapped_column(String(30))

    tenant: Mapped["Tenant"] = relationship(back_populates="subscriptions")


class TenantSettings(Base, TimestampMixin):
    __tablename__ = "tenant_settings"

    settings_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tenant.tenant_id"), nullable=False
    )
    setting_key: Mapped[Optional[str]] = mapped_column(String(100))
    setting_value: Mapped[Optional[str]] = mapped_column(Text)

    tenant: Mapped["Tenant"] = relationship(back_populates="settings")


# ─── Organization ─────────────────────────────────────────────────────────────

class Organization(Base, TimestampMixin):
    __tablename__ = "organization"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tenant.tenant_id"), nullable=False
    )
    organization_name: Mapped[str] = mapped_column(String(200), nullable=False)
    address: Mapped[Optional[str]] = mapped_column(Text)
    phone: Mapped[Optional[str]] = mapped_column(String(30))
    email: Mapped[Optional[str]] = mapped_column(String(150))
    status: Mapped[str] = mapped_column(String(30), default="ACTIVE")

    tenant: Mapped["Tenant"] = relationship(back_populates="organizations")
    branches: Mapped[List["Branch"]] = relationship(back_populates="organization")
    cost_centers: Mapped[List["CostCenter"]] = relationship(back_populates="organization")
    business_units: Mapped[List["BusinessUnit"]] = relationship(back_populates="organization")


class Branch(Base, TimestampMixin):
    __tablename__ = "branch"

    branch_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organization.organization_id"), nullable=False
    )
    branch_name: Mapped[Optional[str]] = mapped_column(String(200))
    address: Mapped[Optional[str]] = mapped_column(Text)
    city: Mapped[Optional[str]] = mapped_column(String(100))
    state: Mapped[Optional[str]] = mapped_column(String(100))
    country: Mapped[Optional[str]] = mapped_column(String(100))
    pincode: Mapped[Optional[str]] = mapped_column(String(20))
    latitude: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 8))
    longitude: Mapped[Optional[Decimal]] = mapped_column(Numeric(11, 8))

    organization: Mapped["Organization"] = relationship(back_populates="branches")


class CostCenter(Base, TimestampMixin):
    __tablename__ = "cost_center"

    cost_center_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organization.organization_id"), nullable=False
    )
    cost_center_name: Mapped[Optional[str]] = mapped_column(String(200))
    cost_center_code: Mapped[Optional[str]] = mapped_column(String(50))

    organization: Mapped["Organization"] = relationship(back_populates="cost_centers")


class BusinessUnit(Base, TimestampMixin):
    __tablename__ = "business_unit"

    business_unit_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organization.organization_id"), nullable=False
    )
    business_unit_name: Mapped[Optional[str]] = mapped_column(String(200))

    organization: Mapped["Organization"] = relationship(back_populates="business_units")


class OrgHolidayPolicy(Base, TimestampMixin):
    __tablename__ = "org_holiday_policy"

    policy_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organization.organization_id"), nullable=False
    )
    optional_holiday_quota: Mapped[int] = mapped_column(Integer, default=2)
    carry_forward_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    policy_details: Mapped[Optional[dict]] = mapped_column(JSONB)


class OrgLeavePolicy(Base, TimestampMixin):
    __tablename__ = "org_leave_policy"

    policy_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organization.organization_id"), nullable=False
    )
    probation_leave_restricted: Mapped[bool] = mapped_column(Boolean, default=True)
    leave_accrual_frequency: Mapped[str] = mapped_column(String(50), default="MONTHLY")
    policy_details: Mapped[Optional[dict]] = mapped_column(JSONB)


class OrgAttendancePolicy(Base, TimestampMixin):
    __tablename__ = "org_attendance_policy"

    policy_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organization.organization_id"), nullable=False
    )
    grace_period_minutes: Mapped[int] = mapped_column(Integer, default=15)
    late_mark_threshold_minutes: Mapped[int] = mapped_column(Integer, default=30)
    half_day_threshold_hours: Mapped[Decimal] = mapped_column(Numeric(4, 2), default=4.0)
    full_day_threshold_hours: Mapped[Decimal] = mapped_column(Numeric(4, 2), default=8.0)
    overtime_threshold_hours: Mapped[Decimal] = mapped_column(Numeric(4, 2), default=9.0)
    geofence_required: Mapped[bool] = mapped_column(Boolean, default=True)
    selfie_required: Mapped[bool] = mapped_column(Boolean, default=True)


class OrgWorkSchedule(Base, TimestampMixin):
    __tablename__ = "org_work_schedule"

    schedule_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organization.organization_id"), nullable=False
    )
    schedule_name: Mapped[str] = mapped_column(String(200), nullable=False)
    work_days: Mapped[Optional[dict]] = mapped_column(JSONB)  # {"MON": true, "TUE": true, ...}
    work_hours_per_day: Mapped[Decimal] = mapped_column(Numeric(4, 2), default=8.0)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
