"""Initial migration — all 103 AttendX tables

Revision ID: 001_initial
Revises:
Create Date: 2024-01-01 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB
from geoalchemy2 import Geometry

revision = "001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Enable extensions
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")
    op.execute("CREATE EXTENSION IF NOT EXISTS \"uuid-ossp\"")
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")

    # ─── Tenant Management ────────────────────────────────────────────────────
    op.create_table(
        "tenant",
        sa.Column("tenant_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("tenant_name", sa.String(200), nullable=False),
        sa.Column("tenant_code", sa.String(50), unique=True, nullable=False),
        sa.Column("status", sa.String(30), nullable=False, server_default="ACTIVE"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "tenant_config",
        sa.Column("tenant_config_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("tenant_id", UUID(as_uuid=True), sa.ForeignKey("tenant.tenant_id"), nullable=False),
        sa.Column("config_key", sa.String(100), nullable=False),
        sa.Column("config_value", sa.Text),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "tenant_subscription",
        sa.Column("subscription_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("tenant_id", UUID(as_uuid=True), sa.ForeignKey("tenant.tenant_id"), nullable=False),
        sa.Column("plan_name", sa.String(100)),
        sa.Column("max_employees", sa.Integer),
        sa.Column("start_date", sa.Date),
        sa.Column("end_date", sa.Date),
        sa.Column("status", sa.String(30)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "tenant_settings",
        sa.Column("settings_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("tenant_id", UUID(as_uuid=True), sa.ForeignKey("tenant.tenant_id"), nullable=False),
        sa.Column("setting_key", sa.String(100)),
        sa.Column("setting_value", sa.Text),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # ─── Organization Management ──────────────────────────────────────────────
    op.create_table(
        "organization",
        sa.Column("organization_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("tenant_id", UUID(as_uuid=True), sa.ForeignKey("tenant.tenant_id"), nullable=False),
        sa.Column("organization_name", sa.String(200), nullable=False),
        sa.Column("address", sa.Text),
        sa.Column("phone", sa.String(30)),
        sa.Column("email", sa.String(150)),
        sa.Column("status", sa.String(30), server_default="ACTIVE"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "branch",
        sa.Column("branch_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("organization_id", UUID(as_uuid=True),
                  sa.ForeignKey("organization.organization_id"), nullable=False),
        sa.Column("branch_name", sa.String(200)),
        sa.Column("address", sa.Text),
        sa.Column("city", sa.String(100)),
        sa.Column("state", sa.String(100)),
        sa.Column("country", sa.String(100)),
        sa.Column("pincode", sa.String(20)),
        sa.Column("latitude", sa.Numeric(10, 8)),
        sa.Column("longitude", sa.Numeric(11, 8)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "cost_center",
        sa.Column("cost_center_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("organization_id", UUID(as_uuid=True),
                  sa.ForeignKey("organization.organization_id"), nullable=False),
        sa.Column("cost_center_name", sa.String(200)),
        sa.Column("cost_center_code", sa.String(50)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "business_unit",
        sa.Column("business_unit_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("organization_id", UUID(as_uuid=True),
                  sa.ForeignKey("organization.organization_id"), nullable=False),
        sa.Column("business_unit_name", sa.String(200)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "org_holiday_policy",
        sa.Column("policy_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("organization_id", UUID(as_uuid=True),
                  sa.ForeignKey("organization.organization_id"), nullable=False),
        sa.Column("optional_holiday_quota", sa.Integer, server_default="2"),
        sa.Column("carry_forward_enabled", sa.Boolean, server_default="false"),
        sa.Column("policy_details", JSONB),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "org_leave_policy",
        sa.Column("policy_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("organization_id", UUID(as_uuid=True),
                  sa.ForeignKey("organization.organization_id"), nullable=False),
        sa.Column("probation_leave_restricted", sa.Boolean, server_default="true"),
        sa.Column("leave_accrual_frequency", sa.String(50), server_default="MONTHLY"),
        sa.Column("policy_details", JSONB),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "org_attendance_policy",
        sa.Column("policy_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("organization_id", UUID(as_uuid=True),
                  sa.ForeignKey("organization.organization_id"), nullable=False),
        sa.Column("grace_period_minutes", sa.Integer, server_default="15"),
        sa.Column("late_mark_threshold_minutes", sa.Integer, server_default="30"),
        sa.Column("half_day_threshold_hours", sa.Numeric(4, 2), server_default="4.0"),
        sa.Column("full_day_threshold_hours", sa.Numeric(4, 2), server_default="8.0"),
        sa.Column("overtime_threshold_hours", sa.Numeric(4, 2), server_default="9.0"),
        sa.Column("geofence_required", sa.Boolean, server_default="true"),
        sa.Column("selfie_required", sa.Boolean, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "org_work_schedule",
        sa.Column("schedule_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("organization_id", UUID(as_uuid=True),
                  sa.ForeignKey("organization.organization_id"), nullable=False),
        sa.Column("schedule_name", sa.String(200), nullable=False),
        sa.Column("work_days", JSONB),
        sa.Column("work_hours_per_day", sa.Numeric(4, 2), server_default="8.0"),
        sa.Column("is_default", sa.Boolean, server_default="false"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # ─── Employee Management ──────────────────────────────────────────────────
    op.create_table(
        "department",
        sa.Column("department_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("organization_id", UUID(as_uuid=True),
                  sa.ForeignKey("organization.organization_id"), nullable=False),
        sa.Column("department_name", sa.String(150), nullable=False),
        sa.Column("department_code", sa.String(50)),
        sa.Column("head_employee_id", UUID(as_uuid=True)),
        sa.Column("status", sa.String(30), server_default="ACTIVE"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "designation",
        sa.Column("designation_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("organization_id", UUID(as_uuid=True),
                  sa.ForeignKey("organization.organization_id"), nullable=False),
        sa.Column("designation_name", sa.String(150), nullable=False),
        sa.Column("level", sa.Integer, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "employee",
        sa.Column("employee_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("employee_code", sa.String(30), unique=True),
        sa.Column("organization_id", UUID(as_uuid=True),
                  sa.ForeignKey("organization.organization_id"), nullable=False),
        sa.Column("department_id", UUID(as_uuid=True),
                  sa.ForeignKey("department.department_id")),
        sa.Column("designation_id", UUID(as_uuid=True),
                  sa.ForeignKey("designation.designation_id")),
        sa.Column("manager_id", UUID(as_uuid=True),
                  sa.ForeignKey("employee.employee_id")),
        sa.Column("first_name", sa.String(100), nullable=False),
        sa.Column("last_name", sa.String(100), nullable=False),
        sa.Column("email", sa.String(200), unique=True, nullable=False),
        sa.Column("mobile", sa.String(30)),
        sa.Column("gender", sa.String(20)),
        sa.Column("dob", sa.Date),
        sa.Column("joining_date", sa.Date, nullable=False),
        sa.Column("employment_type", sa.String(30), nullable=False),
        sa.Column("profile_photo", sa.Text),
        sa.Column("status", sa.String(30), server_default="ACTIVE"),
        sa.Column("deleted_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.CheckConstraint(
            "employment_type IN ('FULL_TIME', 'PART_TIME', 'CONTRACT')",
            name="ck_employee_employment_type"
        ),
    )

    # Employee sub-tables
    for table_def in [
        ("employee_document", [
            sa.Column("document_id", UUID(as_uuid=True), primary_key=True,
                      server_default=sa.text("gen_random_uuid()")),
            sa.Column("employee_id", UUID(as_uuid=True),
                      sa.ForeignKey("employee.employee_id"), nullable=False),
            sa.Column("document_type", sa.String(100)),
            sa.Column("document_name", sa.String(200)),
            sa.Column("file_url", sa.Text),
            sa.Column("verified", sa.Boolean, server_default="false"),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        ]),
        ("employee_emergency_contact", [
            sa.Column("contact_id", UUID(as_uuid=True), primary_key=True,
                      server_default=sa.text("gen_random_uuid()")),
            sa.Column("employee_id", UUID(as_uuid=True),
                      sa.ForeignKey("employee.employee_id"), nullable=False),
            sa.Column("contact_name", sa.String(200)),
            sa.Column("relationship", sa.String(100)),
            sa.Column("phone", sa.String(30)),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        ]),
    ]:
        op.create_table(table_def[0], *table_def[1])

    op.create_table(
        "employee_education",
        sa.Column("education_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("employee_id", UUID(as_uuid=True),
                  sa.ForeignKey("employee.employee_id"), nullable=False),
        sa.Column("institution", sa.String(200)),
        sa.Column("degree", sa.String(200)),
        sa.Column("field_of_study", sa.String(200)),
        sa.Column("start_year", sa.Integer),
        sa.Column("end_year", sa.Integer),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "employee_experience",
        sa.Column("experience_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("employee_id", UUID(as_uuid=True),
                  sa.ForeignKey("employee.employee_id"), nullable=False),
        sa.Column("company_name", sa.String(200)),
        sa.Column("designation", sa.String(200)),
        sa.Column("start_date", sa.Date),
        sa.Column("end_date", sa.Date),
        sa.Column("description", sa.Text),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "employee_bank_detail",
        sa.Column("bank_detail_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("employee_id", UUID(as_uuid=True),
                  sa.ForeignKey("employee.employee_id"), nullable=False),
        sa.Column("bank_name", sa.String(200)),
        sa.Column("account_number", sa.String(100)),
        sa.Column("ifsc_code", sa.String(20)),
        sa.Column("account_type", sa.String(50)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "employee_address",
        sa.Column("address_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("employee_id", UUID(as_uuid=True),
                  sa.ForeignKey("employee.employee_id"), nullable=False),
        sa.Column("address_type", sa.String(50)),
        sa.Column("address_line1", sa.Text),
        sa.Column("address_line2", sa.Text),
        sa.Column("city", sa.String(100)),
        sa.Column("state", sa.String(100)),
        sa.Column("country", sa.String(100)),
        sa.Column("pincode", sa.String(20)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "employee_custom_field",
        sa.Column("custom_field_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("employee_id", UUID(as_uuid=True),
                  sa.ForeignKey("employee.employee_id"), nullable=False),
        sa.Column("field_name", sa.String(100)),
        sa.Column("field_value", sa.Text),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # ─── Shift ────────────────────────────────────────────────────────────────
    op.create_table(
        "shift",
        sa.Column("shift_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("organization_id", UUID(as_uuid=True),
                  sa.ForeignKey("organization.organization_id"), nullable=False),
        sa.Column("shift_name", sa.String(200), nullable=False),
        sa.Column("start_time", sa.String(10), nullable=False),
        sa.Column("end_time", sa.String(10), nullable=False),
        sa.Column("grace_period_minutes", sa.Integer, server_default="15"),
        sa.Column("is_night_shift", sa.Boolean, server_default="false"),
        sa.Column("status", sa.String(30), server_default="ACTIVE"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "shift_assignment",
        sa.Column("assignment_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("employee_id", UUID(as_uuid=True),
                  sa.ForeignKey("employee.employee_id"), nullable=False),
        sa.Column("shift_id", UUID(as_uuid=True),
                  sa.ForeignKey("shift.shift_id"), nullable=False),
        sa.Column("effective_from", sa.Date, nullable=False),
        sa.Column("effective_to", sa.Date),
        sa.Column("is_active", sa.Boolean, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # ─── Attendance ───────────────────────────────────────────────────────────
    op.create_table(
        "attendance",
        sa.Column("attendance_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("employee_id", UUID(as_uuid=True),
                  sa.ForeignKey("employee.employee_id"), nullable=False),
        sa.Column("shift_id", UUID(as_uuid=True), sa.ForeignKey("shift.shift_id")),
        sa.Column("check_in", sa.DateTime(timezone=True)),
        sa.Column("check_out", sa.DateTime(timezone=True)),
        sa.Column("total_hours", sa.Numeric(5, 2)),
        sa.Column("attendance_status", sa.String(30)),
        sa.Column("verification_type", sa.String(30)),
        sa.Column("selfie_verified", sa.Boolean),
        sa.Column("face_verified", sa.Boolean),
        sa.Column("is_regularized", sa.Boolean, server_default="false"),
        sa.Column("remarks", sa.Text),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.CheckConstraint(
            "attendance_status IN ('PRESENT','ABSENT','LATE','HALF_DAY','ON_LEAVE','HOLIDAY')",
            name="ck_attendance_status"
        ),
        sa.CheckConstraint(
            "verification_type IN ('QR','SELFIE','GPS','GEOFENCE')",
            name="ck_attendance_verification_type"
        ),
    )

    op.create_table(
        "attendance_location",
        sa.Column("location_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("attendance_id", UUID(as_uuid=True),
                  sa.ForeignKey("attendance.attendance_id"), nullable=False),
        sa.Column("latitude", sa.Numeric(10, 8), nullable=False),
        sa.Column("longitude", sa.Numeric(11, 8), nullable=False),
        sa.Column("accuracy", sa.Numeric(8, 2)),
        sa.Column("address", sa.Text),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "attendance_correction",
        sa.Column("correction_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("attendance_id", UUID(as_uuid=True),
                  sa.ForeignKey("attendance.attendance_id"), nullable=False),
        sa.Column("employee_id", UUID(as_uuid=True),
                  sa.ForeignKey("employee.employee_id"), nullable=False),
        sa.Column("original_check_in", sa.DateTime(timezone=True)),
        sa.Column("original_check_out", sa.DateTime(timezone=True)),
        sa.Column("corrected_check_in", sa.DateTime(timezone=True)),
        sa.Column("corrected_check_out", sa.DateTime(timezone=True)),
        sa.Column("reason", sa.Text),
        sa.Column("status", sa.String(30), server_default="PENDING"),
        sa.Column("approved_by", UUID(as_uuid=True)),
        sa.Column("approved_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "attendance_regularization",
        sa.Column("regularization_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("employee_id", UUID(as_uuid=True),
                  sa.ForeignKey("employee.employee_id"), nullable=False),
        sa.Column("attendance_date", sa.Date),
        sa.Column("reason", sa.Text),
        sa.Column("status", sa.String(30), server_default="PENDING"),
        sa.Column("approved_by", UUID(as_uuid=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "overtime_record",
        sa.Column("overtime_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("employee_id", UUID(as_uuid=True),
                  sa.ForeignKey("employee.employee_id"), nullable=False),
        sa.Column("attendance_id", UUID(as_uuid=True),
                  sa.ForeignKey("attendance.attendance_id")),
        sa.Column("overtime_hours", sa.Numeric(5, 2)),
        sa.Column("overtime_date", sa.Date),
        sa.Column("status", sa.String(30), server_default="PENDING"),
        sa.Column("approved_by", UUID(as_uuid=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "attendance_summary",
        sa.Column("summary_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("employee_id", UUID(as_uuid=True),
                  sa.ForeignKey("employee.employee_id"), nullable=False),
        sa.Column("month", sa.Integer, nullable=False),
        sa.Column("year", sa.Integer, nullable=False),
        sa.Column("present_days", sa.Integer, server_default="0"),
        sa.Column("absent_days", sa.Integer, server_default="0"),
        sa.Column("late_days", sa.Integer, server_default="0"),
        sa.Column("half_days", sa.Integer, server_default="0"),
        sa.Column("leave_days", sa.Numeric(5, 1), server_default="0"),
        sa.Column("total_hours", sa.Numeric(7, 2), server_default="0"),
        sa.Column("overtime_hours", sa.Numeric(5, 2), server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "attendance_policy",
        sa.Column("policy_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("organization_id", UUID(as_uuid=True),
                  sa.ForeignKey("organization.organization_id"), nullable=False),
        sa.Column("policy_name", sa.String(200), nullable=False),
        sa.Column("policy_details", JSONB),
        sa.Column("is_active", sa.Boolean, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "attendance_exception_log",
        sa.Column("exception_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("attendance_id", UUID(as_uuid=True),
                  sa.ForeignKey("attendance.attendance_id")),
        sa.Column("employee_id", UUID(as_uuid=True),
                  sa.ForeignKey("employee.employee_id"), nullable=False),
        sa.Column("exception_type", sa.String(100)),
        sa.Column("exception_date", sa.Date),
        sa.Column("description", sa.Text),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "break_record",
        sa.Column("break_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("attendance_id", UUID(as_uuid=True),
                  sa.ForeignKey("attendance.attendance_id"), nullable=False),
        sa.Column("employee_id", UUID(as_uuid=True),
                  sa.ForeignKey("employee.employee_id"), nullable=False),
        sa.Column("break_start", sa.DateTime(timezone=True)),
        sa.Column("break_end", sa.DateTime(timezone=True)),
        sa.Column("break_minutes", sa.Integer),
        sa.Column("break_type", sa.String(50), server_default="LUNCH"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "work_from_home_request",
        sa.Column("wfh_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("employee_id", UUID(as_uuid=True),
                  sa.ForeignKey("employee.employee_id"), nullable=False),
        sa.Column("from_date", sa.Date, nullable=False),
        sa.Column("to_date", sa.Date, nullable=False),
        sa.Column("reason", sa.Text),
        sa.Column("status", sa.String(30), server_default="PENDING"),
        sa.Column("approved_by", UUID(as_uuid=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "remote_work_log",
        sa.Column("log_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("employee_id", UUID(as_uuid=True),
                  sa.ForeignKey("employee.employee_id"), nullable=False),
        sa.Column("work_date", sa.Date, nullable=False),
        sa.Column("tasks_completed", sa.Text),
        sa.Column("hours_worked", sa.Numeric(4, 2)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "attendance_import_log",
        sa.Column("import_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("organization_id", UUID(as_uuid=True),
                  sa.ForeignKey("organization.organization_id"), nullable=False),
        sa.Column("file_name", sa.String(300)),
        sa.Column("total_rows", sa.Integer, server_default="0"),
        sa.Column("success_rows", sa.Integer, server_default="0"),
        sa.Column("failed_rows", sa.Integer, server_default="0"),
        sa.Column("status", sa.String(50)),
        sa.Column("errors", JSONB),
        sa.Column("imported_by", UUID(as_uuid=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # ─── GPS & Geofencing ─────────────────────────────────────────────────────
    op.create_table(
        "gps_tracking",
        sa.Column("gps_log_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("employee_id", UUID(as_uuid=True),
                  sa.ForeignKey("employee.employee_id"), nullable=False),
        sa.Column("latitude", sa.Numeric(10, 8), nullable=False),
        sa.Column("longitude", sa.Numeric(11, 8), nullable=False),
        sa.Column("speed", sa.Numeric(8, 2)),
        sa.Column("heading", sa.Numeric(6, 2)),
        sa.Column("altitude", sa.Numeric(8, 2)),
        sa.Column("accuracy", sa.Numeric(8, 2)),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("battery_level", sa.Integer),
        sa.Column("network_type", sa.String(30)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "geofence",
        sa.Column("geofence_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("organization_id", UUID(as_uuid=True),
                  sa.ForeignKey("organization.organization_id"), nullable=False),
        sa.Column("branch_id", UUID(as_uuid=True)),
        sa.Column("location_name", sa.String(200), nullable=False),
        sa.Column("polygon", Geometry("POLYGON", srid=4326)),
        sa.Column("center_latitude", sa.Numeric(10, 8)),
        sa.Column("center_longitude", sa.Numeric(11, 8)),
        sa.Column("radius", sa.Numeric(10, 2)),
        sa.Column("geofence_type", sa.String(30)),
        sa.Column("status", sa.String(30), server_default="ACTIVE"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.CheckConstraint(
            "geofence_type IN ('POLYGON', 'CIRCLE')",
            name="ck_geofence_type"
        ),
    )

    op.create_table(
        "geofence_assignment",
        sa.Column("assignment_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("geofence_id", UUID(as_uuid=True),
                  sa.ForeignKey("geofence.geofence_id"), nullable=False),
        sa.Column("employee_id", UUID(as_uuid=True)),
        sa.Column("department_id", UUID(as_uuid=True)),
        sa.Column("is_default", sa.Boolean, server_default="false"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "location_history",
        sa.Column("history_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("employee_id", UUID(as_uuid=True),
                  sa.ForeignKey("employee.employee_id"), nullable=False),
        sa.Column("date", sa.Date),
        sa.Column("route_data", JSONB),
        sa.Column("total_distance", sa.Numeric(10, 2)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "geofence_violation_log",
        sa.Column("violation_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("employee_id", UUID(as_uuid=True),
                  sa.ForeignKey("employee.employee_id"), nullable=False),
        sa.Column("geofence_id", UUID(as_uuid=True)),
        sa.Column("violation_type", sa.String(50)),
        sa.Column("latitude", sa.Numeric(10, 8)),
        sa.Column("longitude", sa.Numeric(11, 8)),
        sa.Column("violation_time", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "location_tag",
        sa.Column("tag_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("organization_id", UUID(as_uuid=True),
                  sa.ForeignKey("organization.organization_id"), nullable=False),
        sa.Column("tag_name", sa.String(200), nullable=False),
        sa.Column("latitude", sa.Numeric(10, 8), nullable=False),
        sa.Column("longitude", sa.Numeric(11, 8), nullable=False),
        sa.Column("tag_type", sa.String(50)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "route_definition",
        sa.Column("route_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("organization_id", UUID(as_uuid=True),
                  sa.ForeignKey("organization.organization_id"), nullable=False),
        sa.Column("route_name", sa.String(200), nullable=False),
        sa.Column("waypoints", JSONB),
        sa.Column("estimated_distance_km", sa.Numeric(8, 2)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "location_alert",
        sa.Column("alert_id", UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("organization_id", UUID(as_uuid=True),
                  sa.ForeignKey("organization.organization_id"), nullable=False),
        sa.Column("alert_name", sa.String(200), nullable=False),
        sa.Column("alert_type", sa.String(50)),
        sa.Column("trigger_condition", JSONB),
        sa.Column("is_active", sa.Boolean, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # ─── Indexes ──────────────────────────────────────────────────────────────
    # Employee indexes
    op.create_index("ix_employee_organization_id", "employee", ["organization_id"])
    op.create_index("ix_employee_department_id", "employee", ["department_id"])
    op.create_index("ix_employee_manager_id", "employee", ["manager_id"])
    op.create_index("ix_employee_status", "employee", ["status"])
    op.create_index("ix_employee_email", "employee", ["email"])

    # Attendance indexes
    op.create_index("ix_attendance_employee_id", "attendance", ["employee_id"])
    op.create_index("ix_attendance_check_in", "attendance", ["check_in"])
    op.create_index("ix_attendance_status", "attendance", ["attendance_status"])

    # GPS tracking index (time-series)
    op.create_index("ix_gps_tracking_employee_timestamp", "gps_tracking",
                    ["employee_id", "timestamp"])

    # Geofence spatial index
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_geofence_polygon ON geofence USING GIST(polygon)"
    )


def downgrade() -> None:
    # Drop in reverse order of foreign key dependencies
    tables = [
        "location_alert", "route_definition", "location_tag",
        "geofence_violation_log", "location_history", "geofence_assignment", "geofence",
        "gps_tracking",
        "attendance_import_log", "remote_work_log", "work_from_home_request",
        "break_record", "attendance_exception_log", "attendance_policy",
        "attendance_summary", "overtime_record", "attendance_regularization",
        "attendance_correction", "attendance_location", "attendance",
        "shift_assignment", "shift",
        "employee_custom_field", "employee_address", "employee_bank_detail",
        "employee_experience", "employee_education", "employee_emergency_contact",
        "employee_document", "employee",
        "designation", "department",
        "org_work_schedule", "org_attendance_policy", "org_leave_policy",
        "org_holiday_policy", "business_unit", "cost_center", "branch", "organization",
        "tenant_settings", "tenant_subscription", "tenant_config", "tenant",
    ]
    for t in tables:
        op.drop_table(t)
