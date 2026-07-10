"""
Employee Service — Pydantic Schemas
"""
import uuid
from datetime import datetime, date
from decimal import Decimal
from typing import Optional, List, Any

from pydantic import BaseModel, EmailStr, field_validator, ConfigDict


# ─── Standard Response Envelope ───────────────────────────────────────────────

class APIResponse(BaseModel):
    success: bool = True
    data: Any = None
    message: str = ""
    errors: List[str] = []


class PaginatedResponse(BaseModel):
    success: bool = True
    data: List[Any] = []
    message: str = ""
    errors: List[str] = []
    total_count: int = 0
    current_page: int = 1
    page_size: int = 20
    total_pages: int = 1


# ─── Employee Schemas ─────────────────────────────────────────────────────────

class EmployeeCreateRequest(BaseModel):
    organization_id: uuid.UUID
    department_id: Optional[uuid.UUID] = None
    designation_id: Optional[uuid.UUID] = None
    manager_id: Optional[uuid.UUID] = None
    first_name: str
    last_name: str
    email: EmailStr
    mobile: Optional[str] = None
    gender: Optional[str] = None
    dob: Optional[date] = None
    joining_date: date
    employment_type: str

    @field_validator("employment_type")
    @classmethod
    def validate_employment_type(cls, v):
        valid = ["FULL_TIME", "PART_TIME", "CONTRACT"]
        if v not in valid:
            raise ValueError(f"employment_type must be one of {valid}")
        return v


class EmployeeUpdateRequest(BaseModel):
    department_id: Optional[uuid.UUID] = None
    designation_id: Optional[uuid.UUID] = None
    mobile: Optional[str] = None
    gender: Optional[str] = None
    dob: Optional[date] = None
    employment_type: Optional[str] = None
    profile_photo: Optional[str] = None
    status: Optional[str] = None


class ManagerUpdateRequest(BaseModel):
    manager_id: uuid.UUID


class DesignationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    designation_id: uuid.UUID
    designation_name: str
    level: int


class DepartmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    department_id: uuid.UUID
    department_name: str
    department_code: Optional[str] = None
    status: str


class EmployeeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    employee_id: uuid.UUID
    employee_code: Optional[str] = None
    organization_id: uuid.UUID
    department_id: Optional[uuid.UUID] = None
    designation_id: Optional[uuid.UUID] = None
    manager_id: Optional[uuid.UUID] = None
    first_name: str
    last_name: str
    email: str
    mobile: Optional[str] = None
    gender: Optional[str] = None
    dob: Optional[date] = None
    joining_date: date
    employment_type: str
    profile_photo: Optional[str] = None
    status: str
    created_at: datetime
    updated_at: datetime

    # Resolved fields (joined from related tables)
    department_name: Optional[str] = None
    designation_name: Optional[str] = None
    designation_level: Optional[int] = None
    manager_full_name: Optional[str] = None
    manager_employee_id: Optional[str] = None
    organization_name: Optional[str] = None


class EmployeeListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    employee_id: uuid.UUID
    employee_code: Optional[str] = None
    first_name: str
    last_name: str
    email: str
    mobile: Optional[str] = None
    department_name: Optional[str] = None
    designation_name: Optional[str] = None
    status: str
    joining_date: date


# ─── Document Schemas ─────────────────────────────────────────────────────────

class DocumentUploadRequest(BaseModel):
    document_type: str
    document_name: str


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    document_id: uuid.UUID
    employee_id: uuid.UUID
    document_type: Optional[str]
    document_name: Optional[str]
    file_url: Optional[str]
    verified: bool
    created_at: datetime


# ─── Education Schemas ────────────────────────────────────────────────────────

class EducationRequest(BaseModel):
    institution: Optional[str] = None
    degree: Optional[str] = None
    field_of_study: Optional[str] = None
    start_year: Optional[int] = None
    end_year: Optional[int] = None


class EducationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    education_id: uuid.UUID
    institution: Optional[str]
    degree: Optional[str]
    field_of_study: Optional[str]
    start_year: Optional[int]
    end_year: Optional[int]


# ─── Experience Schemas ───────────────────────────────────────────────────────

class ExperienceRequest(BaseModel):
    company_name: Optional[str] = None
    designation: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    description: Optional[str] = None


class ExperienceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    experience_id: uuid.UUID
    company_name: Optional[str]
    designation: Optional[str]
    start_date: Optional[date]
    end_date: Optional[date]
    description: Optional[str]


# ─── Department Schemas ───────────────────────────────────────────────────────

class DepartmentCreateRequest(BaseModel):
    organization_id: uuid.UUID
    department_name: str
    department_code: Optional[str] = None
    head_employee_id: Optional[uuid.UUID] = None


class DepartmentDetailResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    department_id: uuid.UUID
    organization_id: uuid.UUID
    department_name: str
    department_code: Optional[str]
    head_employee_id: Optional[uuid.UUID]
    status: str
    employee_count: int = 0
    created_at: datetime


# ─── Designation Schemas ──────────────────────────────────────────────────────

class DesignationCreateRequest(BaseModel):
    organization_id: uuid.UUID
    designation_name: str
    level: int


# ─── Organization Schemas ─────────────────────────────────────────────────────

class OrganizationCreateRequest(BaseModel):
    tenant_id: uuid.UUID
    organization_name: str
    address: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[EmailStr] = None


class OrganizationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    organization_id: uuid.UUID
    tenant_id: uuid.UUID
    organization_name: str
    address: Optional[str]
    phone: Optional[str]
    email: Optional[str]
    status: str
    created_at: datetime
