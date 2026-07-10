"""
Employee Management Models
Tables: employee, department, designation, employee_document,
        employee_emergency_contact, employee_education, employee_experience,
        employee_bank_detail, employee_address, employee_custom_field
"""
import uuid
from datetime import datetime, date
from typing import Optional, List

from sqlalchemy import (
    String, Integer, Boolean, Text, Date, Numeric,
    ForeignKey, CheckConstraint
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship as orm_relationship

from shared.db.base import Base, TimestampMixin


class Department(Base, TimestampMixin):
    __tablename__ = "department"

    department_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organization.organization_id"), nullable=False
    )
    department_name: Mapped[str] = mapped_column(String(150), nullable=False)
    department_code: Mapped[Optional[str]] = mapped_column(String(50))
    head_employee_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))
    status: Mapped[str] = mapped_column(String(30), default="ACTIVE")

    employees: Mapped[List["Employee"]] = orm_relationship(back_populates="department")


class Designation(Base, TimestampMixin):
    __tablename__ = "designation"

    designation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organization.organization_id"), nullable=False
    )
    designation_name: Mapped[str] = mapped_column(String(150), nullable=False)
    level: Mapped[int] = mapped_column(Integer, nullable=False)

    employees: Mapped[List["Employee"]] = orm_relationship(back_populates="designation")


class Employee(Base, TimestampMixin):
    __tablename__ = "employee"
    __table_args__ = (
        CheckConstraint(
            "employment_type IN ('FULL_TIME', 'PART_TIME', 'CONTRACT')",
            name="ck_employee_employment_type"
        ),
    )

    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    employee_code: Mapped[Optional[str]] = mapped_column(String(30), unique=True)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organization.organization_id"), nullable=False
    )
    department_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("department.department_id")
    )
    designation_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("designation.designation_id")
    )
    manager_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id")
    )
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(200), unique=True, nullable=False)
    mobile: Mapped[Optional[str]] = mapped_column(String(30))
    gender: Mapped[Optional[str]] = mapped_column(String(20))
    dob: Mapped[Optional[date]] = mapped_column(Date)
    joining_date: Mapped[date] = mapped_column(Date, nullable=False)
    employment_type: Mapped[str] = mapped_column(String(30), nullable=False)
    profile_photo: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), default="ACTIVE")
    deleted_at: Mapped[Optional[datetime]] = mapped_column()

    # Relationships
    department: Mapped[Optional["Department"]] = orm_relationship(back_populates="employees")
    designation: Mapped[Optional["Designation"]] = orm_relationship(back_populates="employees")
    manager: Mapped[Optional["Employee"]] = orm_relationship(
        "Employee", remote_side="Employee.employee_id", foreign_keys=[manager_id]
    )
    reportees: Mapped[List["Employee"]] = orm_relationship(
        "Employee", foreign_keys=[manager_id], back_populates="manager"
    )
    documents: Mapped[List["EmployeeDocument"]] = orm_relationship(back_populates="employee")
    emergency_contacts: Mapped[List["EmployeeEmergencyContact"]] = orm_relationship(back_populates="employee")
    education: Mapped[List["EmployeeEducation"]] = orm_relationship(back_populates="employee")
    experience: Mapped[List["EmployeeExperience"]] = orm_relationship(back_populates="employee")
    bank_details: Mapped[List["EmployeeBankDetail"]] = orm_relationship(back_populates="employee")
    addresses: Mapped[List["EmployeeAddress"]] = orm_relationship(back_populates="employee")
    custom_fields: Mapped[List["EmployeeCustomField"]] = orm_relationship(back_populates="employee")


class EmployeeDocument(Base, TimestampMixin):
    __tablename__ = "employee_document"

    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    document_type: Mapped[Optional[str]] = mapped_column(String(100))
    document_name: Mapped[Optional[str]] = mapped_column(String(200))
    file_url: Mapped[Optional[str]] = mapped_column(Text)
    verified: Mapped[bool] = mapped_column(Boolean, default=False)

    employee: Mapped["Employee"] = orm_relationship(back_populates="documents")


class EmployeeEmergencyContact(Base, TimestampMixin):
    __tablename__ = "employee_emergency_contact"

    contact_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    contact_name: Mapped[Optional[str]] = mapped_column(String(200))
    relationship: Mapped[Optional[str]] = mapped_column(String(100))
    phone: Mapped[Optional[str]] = mapped_column(String(30))

    employee: Mapped["Employee"] = orm_relationship(back_populates="emergency_contacts")


class EmployeeEducation(Base, TimestampMixin):
    __tablename__ = "employee_education"

    education_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    institution: Mapped[Optional[str]] = mapped_column(String(200))
    degree: Mapped[Optional[str]] = mapped_column(String(200))
    field_of_study: Mapped[Optional[str]] = mapped_column(String(200))
    start_year: Mapped[Optional[int]] = mapped_column(Integer)
    end_year: Mapped[Optional[int]] = mapped_column(Integer)

    employee: Mapped["Employee"] = orm_relationship(back_populates="education")


class EmployeeExperience(Base, TimestampMixin):
    __tablename__ = "employee_experience"

    experience_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    company_name: Mapped[Optional[str]] = mapped_column(String(200))
    designation: Mapped[Optional[str]] = mapped_column(String(200))
    start_date: Mapped[Optional[date]] = mapped_column(Date)
    end_date: Mapped[Optional[date]] = mapped_column(Date)
    description: Mapped[Optional[str]] = mapped_column(Text)

    employee: Mapped["Employee"] = orm_relationship(back_populates="experience")


class EmployeeBankDetail(Base, TimestampMixin):
    __tablename__ = "employee_bank_detail"

    bank_detail_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    bank_name: Mapped[Optional[str]] = mapped_column(String(200))
    account_number: Mapped[Optional[str]] = mapped_column(String(100))
    ifsc_code: Mapped[Optional[str]] = mapped_column(String(20))
    account_type: Mapped[Optional[str]] = mapped_column(String(50))

    employee: Mapped["Employee"] = orm_relationship(back_populates="bank_details")


class EmployeeAddress(Base, TimestampMixin):
    __tablename__ = "employee_address"

    address_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    address_type: Mapped[Optional[str]] = mapped_column(String(50))
    address_line1: Mapped[Optional[str]] = mapped_column(Text)
    address_line2: Mapped[Optional[str]] = mapped_column(Text)
    city: Mapped[Optional[str]] = mapped_column(String(100))
    state: Mapped[Optional[str]] = mapped_column(String(100))
    country: Mapped[Optional[str]] = mapped_column(String(100))
    pincode: Mapped[Optional[str]] = mapped_column(String(20))

    employee: Mapped["Employee"] = orm_relationship(back_populates="addresses")


class EmployeeCustomField(Base, TimestampMixin):
    __tablename__ = "employee_custom_field"

    custom_field_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employee.employee_id"), nullable=False
    )
    field_name: Mapped[Optional[str]] = mapped_column(String(100))
    field_value: Mapped[Optional[str]] = mapped_column(Text)

    employee: Mapped["Employee"] = orm_relationship(back_populates="custom_fields")
