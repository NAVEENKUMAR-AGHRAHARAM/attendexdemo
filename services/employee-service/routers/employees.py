"""
Employee Service — Employee Router
All /api/v1/employees endpoints
"""
import uuid
import math
from typing import Optional

from fastapi import APIRouter, Depends, Query, HTTPException, status, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_
from sqlalchemy.orm import selectinload
import structlog

from database import get_db
from schemas import (
    EmployeeCreateRequest, EmployeeUpdateRequest, ManagerUpdateRequest,
    EmployeeResponse, EmployeeListItem, APIResponse, PaginatedResponse,
    DocumentUploadRequest, DocumentResponse, EducationRequest, EducationResponse,
    ExperienceRequest, ExperienceResponse,
)
from shared.auth.middleware import require_auth, require_hr, require_manager, TokenData
from shared.kafka.producer import publish_employee_created, publish_employee_updated
from services.employee_service import EmployeeService
from services.cache_service import CacheService
from services.keycloak_service import KeycloakService

router = APIRouter()
logger = structlog.get_logger()


@router.post("/employees", response_model=APIResponse, status_code=status.HTTP_201_CREATED)
async def create_employee(
    request: EmployeeCreateRequest,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_hr),
):
    """
    Create a new employee.
    - Generates employee_code automatically
    - Creates Keycloak user account
    - Publishes employee.created Kafka event
    """
    svc = EmployeeService(db)
    employee = await svc.create_employee(request, created_by=token.user_id)

    # Create Keycloak user
    kc = KeycloakService()
    await kc.create_user(
        email=employee.email,
        first_name=employee.first_name,
        last_name=employee.last_name,
        employee_id=str(employee.employee_id),
        tenant_id=token.tenant_id,
        organization_id=str(employee.organization_id),
    )

    # Publish Kafka event
    await publish_employee_created(
        employee_data={
            "employee_id": str(employee.employee_id),
            "employee_code": employee.employee_code,
            "first_name": employee.first_name,
            "last_name": employee.last_name,
            "email": employee.email,
            "organization_id": str(employee.organization_id),
        },
        tenant_id=token.tenant_id or "",
        org_id=str(employee.organization_id),
    )

    return APIResponse(
        success=True,
        data=EmployeeResponse.model_validate(employee).model_dump(),
        message="Employee created successfully",
    )


@router.get("/employees/{employee_id}", response_model=APIResponse)
async def get_employee(
    employee_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    """
    Get full employee profile with resolved foreign keys.
    Uses Redis cache (30 min TTL).
    """
    cache = CacheService()
    cache_key = f"employee:profile:{employee_id}"

    # Try cache first
    cached = await cache.get(cache_key)
    if cached:
        return APIResponse(success=True, data=cached, message="Employee profile (cached)")

    svc = EmployeeService(db)
    employee = await svc.get_employee_with_details(employee_id)

    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    result = employee.dict()
    await cache.set(cache_key, result, ttl=1800)

    return APIResponse(success=True, data=result, message="Employee profile retrieved")


@router.put("/employees/{employee_id}", response_model=APIResponse)
async def update_employee(
    employee_id: uuid.UUID,
    request: EmployeeUpdateRequest,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    """Partial update employee. Invalidates Redis cache."""
    svc = EmployeeService(db)
    employee = await svc.update_employee(employee_id, request)

    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    # Invalidate cache
    cache = CacheService()
    await cache.delete(f"employee:profile:{employee_id}")

    # Publish update event
    await publish_employee_updated(
        employee_id=str(employee_id),
        changes=request.model_dump(exclude_none=True),
        tenant_id=token.tenant_id or "",
        org_id=str(employee.organization_id),
    )

    return APIResponse(success=True, data={"employee_id": str(employee_id)},
                       message="Employee updated successfully")


@router.delete("/employees/{employee_id}", response_model=APIResponse)
async def deactivate_employee(
    employee_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_hr),
):
    """
    Soft delete employee: sets status=INACTIVE, records deleted_at.
    Disables Keycloak user account.
    """
    svc = EmployeeService(db)
    employee = await svc.deactivate_employee(employee_id)

    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    # Disable Keycloak user
    kc = KeycloakService()
    await kc.disable_user_by_email(employee.email)

    # Invalidate cache
    cache = CacheService()
    await cache.delete(f"employee:profile:{employee_id}")

    return APIResponse(success=True, data={"employee_id": str(employee_id)},
                       message="Employee deactivated successfully")


@router.get("/employees", response_model=PaginatedResponse)
async def list_employees(
    organization_id: uuid.UUID,
    department_id: Optional[uuid.UUID] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    """List employees with filtering, searching, and pagination."""
    svc = EmployeeService(db)
    employees, total_count = await svc.list_employees(
        organization_id=organization_id,
        department_id=department_id,
        status=status,
        search=search,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        size=size,
    )

    items = [EmployeeListItem.model_validate(e).model_dump() for e in employees]
    total_pages = math.ceil(total_count / size) if total_count > 0 else 1

    return PaginatedResponse(
        success=True,
        data=items,
        total_count=total_count,
        current_page=page,
        page_size=size,
        total_pages=total_pages,
        message=f"Found {total_count} employees",
    )


@router.put("/employees/{employee_id}/manager", response_model=APIResponse)
async def update_manager(
    employee_id: uuid.UUID,
    request: ManagerUpdateRequest,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_hr),
):
    """
    Update employee's manager.
    Validates same organization and no circular hierarchy.
    """
    svc = EmployeeService(db)
    await svc.update_manager(employee_id, request.manager_id)
    cache = CacheService()
    await cache.delete(f"employee:profile:{employee_id}")
    return APIResponse(success=True, message="Manager updated successfully")


@router.get("/employees/{employee_id}/reportees", response_model=APIResponse)
async def get_reportees(
    employee_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    """Get all direct reports as a flat list."""
    svc = EmployeeService(db)
    reportees = await svc.get_reportees(employee_id)
    return APIResponse(
        success=True,
        data=[EmployeeListItem.model_validate(e).model_dump() for e in reportees],
        message=f"Found {len(reportees)} direct reports",
    )


@router.get("/employees/{employee_id}/hierarchy", response_model=APIResponse)
async def get_hierarchy(
    employee_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    """Get full upward reporting chain as ordered array."""
    svc = EmployeeService(db)
    chain = await svc.get_reporting_hierarchy(employee_id)
    return APIResponse(success=True, data=chain, message="Hierarchy retrieved")


# ─── Documents ────────────────────────────────────────────────────────────────

@router.get("/employees/{employee_id}/documents", response_model=APIResponse)
async def get_documents(
    employee_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    svc = EmployeeService(db)
    docs = await svc.get_documents(employee_id)
    return APIResponse(success=True, data=[DocumentResponse.model_validate(d).model_dump() for d in docs])


@router.post("/employees/{employee_id}/documents", response_model=APIResponse,
             status_code=status.HTTP_201_CREATED)
async def upload_document(
    employee_id: uuid.UUID,
    document_type: str,
    document_name: str,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    """Upload a document to MinIO and create a DB record."""
    svc = EmployeeService(db)
    doc = await svc.upload_document(employee_id, document_type, document_name, file)
    return APIResponse(success=True, data=DocumentResponse.model_validate(doc).model_dump(),
                       message="Document uploaded successfully", status_code=201)


# ─── Education ────────────────────────────────────────────────────────────────

@router.get("/employees/{employee_id}/education", response_model=APIResponse)
async def get_education(
    employee_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    svc = EmployeeService(db)
    records = await svc.get_education(employee_id)
    return APIResponse(success=True, data=[EducationResponse.model_validate(r).model_dump() for r in records])


@router.post("/employees/{employee_id}/education", response_model=APIResponse,
             status_code=status.HTTP_201_CREATED)
async def add_education(
    employee_id: uuid.UUID,
    request: EducationRequest,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    svc = EmployeeService(db)
    record = await svc.add_education(employee_id, request)
    return APIResponse(success=True, data=EducationResponse.model_validate(record).model_dump(),
                       message="Education record added")


@router.put("/employees/{employee_id}/education/{education_id}", response_model=APIResponse)
async def update_education(
    employee_id: uuid.UUID,
    education_id: uuid.UUID,
    request: EducationRequest,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    svc = EmployeeService(db)
    record = await svc.update_education(education_id, request)
    return APIResponse(success=True, data=EducationResponse.model_validate(record).model_dump())


@router.delete("/employees/{employee_id}/education/{education_id}", response_model=APIResponse)
async def delete_education(
    employee_id: uuid.UUID,
    education_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    svc = EmployeeService(db)
    await svc.delete_education(education_id)
    return APIResponse(success=True, message="Education record deleted")


# ─── Experience ───────────────────────────────────────────────────────────────

@router.get("/employees/{employee_id}/experience", response_model=APIResponse)
async def get_experience(
    employee_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    svc = EmployeeService(db)
    records = await svc.get_experience(employee_id)
    return APIResponse(success=True, data=[ExperienceResponse.model_validate(r).model_dump() for r in records])


@router.post("/employees/{employee_id}/experience", response_model=APIResponse,
             status_code=status.HTTP_201_CREATED)
async def add_experience(
    employee_id: uuid.UUID,
    request: ExperienceRequest,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    svc = EmployeeService(db)
    record = await svc.add_experience(employee_id, request)
    return APIResponse(success=True, data=ExperienceResponse.model_validate(record).model_dump(),
                       message="Experience record added")


@router.put("/employees/{employee_id}/experience/{experience_id}", response_model=APIResponse)
async def update_experience(
    employee_id: uuid.UUID,
    experience_id: uuid.UUID,
    request: ExperienceRequest,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    svc = EmployeeService(db)
    record = await svc.update_experience(experience_id, request)
    return APIResponse(success=True, data=ExperienceResponse.model_validate(record).model_dump())


@router.delete("/employees/{employee_id}/experience/{experience_id}", response_model=APIResponse)
async def delete_experience(
    employee_id: uuid.UUID,
    experience_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    svc = EmployeeService(db)
    await svc.delete_experience(experience_id)
    return APIResponse(success=True, message="Experience record deleted")
