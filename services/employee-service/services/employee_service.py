"""
Employee Service — Business Logic
"""
import uuid
import re
from datetime import datetime, timezone
from typing import Optional, List, Tuple

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, desc, asc, text
from sqlalchemy.orm import selectinload
from fastapi import UploadFile, HTTPException
import structlog

from shared.db.models.employee import (
    Employee, Department, Designation, EmployeeDocument,
    EmployeeEducation, EmployeeExperience,
)
from shared.db.models.tenant_org import Organization
from schemas import (
    EmployeeCreateRequest, EmployeeUpdateRequest,
    EducationRequest, ExperienceRequest, EmployeeResponse,
)
from services.minio_service import MinIOService

logger = structlog.get_logger()


class EmployeeService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def _generate_employee_code(self, organization_id: uuid.UUID) -> str:
        """Generate sequential employee code: ORG-PREFIX-0001"""
        # Get org prefix
        result = await self.db.execute(
            select(Organization.organization_name).where(
                Organization.organization_id == organization_id
            )
        )
        org_name = result.scalar_one_or_none() or "ORG"
        prefix = "".join(re.findall(r"[A-Z]", org_name.upper()))[:4] or "EMP"

        # Get count of employees in org
        count_result = await self.db.execute(
            select(func.count(Employee.employee_id)).where(
                Employee.organization_id == organization_id
            )
        )
        count = (count_result.scalar() or 0) + 1
        return f"{prefix}-{str(count).zfill(4)}"

    async def create_employee(
        self, request: EmployeeCreateRequest, created_by: str
    ) -> Employee:
        """Create a new employee with auto-generated code."""
        # Check email uniqueness
        existing = await self.db.execute(
            select(Employee).where(Employee.email == request.email)
        )
        if existing.scalar_one_or_none():
            raise HTTPException(status_code=409, detail="Email already exists")

        employee_code = await self._generate_employee_code(request.organization_id)

        employee = Employee(
            employee_code=employee_code,
            organization_id=request.organization_id,
            department_id=request.department_id,
            designation_id=request.designation_id,
            manager_id=request.manager_id,
            first_name=request.first_name,
            last_name=request.last_name,
            email=request.email,
            mobile=request.mobile,
            gender=request.gender,
            dob=request.dob,
            joining_date=request.joining_date,
            employment_type=request.employment_type,
            status="ACTIVE",
        )
        self.db.add(employee)
        await self.db.commit()
        await self.db.refresh(employee)
        logger.info("Employee created", employee_id=str(employee.employee_id),
                    email=employee.email)
        return employee

    async def get_employee_with_details(
        self, employee_id: uuid.UUID
    ) -> Optional[EmployeeResponse]:
        """Get employee with all resolved foreign key fields."""
        result = await self.db.execute(
            select(
                Employee,
                Department.department_name,
                Designation.designation_name,
                Designation.level.label("designation_level"),
                Organization.organization_name,
            )
            .outerjoin(Department, Employee.department_id == Department.department_id)
            .outerjoin(Designation, Employee.designation_id == Designation.designation_id)
            .outerjoin(Organization, Employee.organization_id == Organization.organization_id)
            .where(
                Employee.employee_id == employee_id,
                Employee.status != "DELETED",
            )
        )
        row = result.first()
        if not row:
            return None

        emp, dept_name, desig_name, desig_level, org_name = row

        # Get manager details
        manager_full_name = None
        manager_employee_id = None
        if emp.manager_id:
            mgr_result = await self.db.execute(
                select(Employee.first_name, Employee.last_name, Employee.employee_code)
                .where(Employee.employee_id == emp.manager_id)
            )
            mgr = mgr_result.first()
            if mgr:
                manager_full_name = f"{mgr.first_name} {mgr.last_name}"
                manager_employee_id = mgr.employee_code

        return EmployeeResponse(
            employee_id=emp.employee_id,
            employee_code=emp.employee_code,
            organization_id=emp.organization_id,
            department_id=emp.department_id,
            designation_id=emp.designation_id,
            manager_id=emp.manager_id,
            first_name=emp.first_name,
            last_name=emp.last_name,
            email=emp.email,
            mobile=emp.mobile,
            gender=emp.gender,
            dob=emp.dob,
            joining_date=emp.joining_date,
            employment_type=emp.employment_type,
            profile_photo=emp.profile_photo,
            status=emp.status,
            created_at=emp.created_at,
            updated_at=emp.updated_at,
            department_name=dept_name,
            designation_name=desig_name,
            designation_level=desig_level,
            manager_full_name=manager_full_name,
            manager_employee_id=manager_employee_id,
            organization_name=org_name,
        )

    async def update_employee(
        self, employee_id: uuid.UUID, request: EmployeeUpdateRequest
    ) -> Optional[Employee]:
        result = await self.db.execute(
            select(Employee).where(Employee.employee_id == employee_id)
        )
        employee = result.scalar_one_or_none()
        if not employee:
            return None

        update_data = request.model_dump(exclude_none=True)
        for field, value in update_data.items():
            setattr(employee, field, value)

        await self.db.commit()
        await self.db.refresh(employee)
        return employee

    async def deactivate_employee(self, employee_id: uuid.UUID) -> Optional[Employee]:
        result = await self.db.execute(
            select(Employee).where(Employee.employee_id == employee_id)
        )
        employee = result.scalar_one_or_none()
        if not employee:
            return None

        employee.status = "INACTIVE"
        employee.deleted_at = datetime.now(timezone.utc)
        await self.db.commit()
        await self.db.refresh(employee)
        return employee

    async def list_employees(
        self,
        organization_id: uuid.UUID,
        department_id: Optional[uuid.UUID],
        status: Optional[str],
        search: Optional[str],
        sort_by: str,
        sort_order: str,
        page: int,
        size: int,
    ) -> Tuple[List[Employee], int]:
        query = (
            select(
                Employee,
                Department.department_name,
                Designation.designation_name,
            )
            .outerjoin(Department, Employee.department_id == Department.department_id)
            .outerjoin(Designation, Employee.designation_id == Designation.designation_id)
            .where(Employee.organization_id == organization_id)
        )

        if department_id:
            query = query.where(Employee.department_id == department_id)
        if status:
            query = query.where(Employee.status == status)
        else:
            query = query.where(Employee.status != "DELETED")
        if search:
            search_filter = or_(
                func.lower(Employee.first_name).contains(search.lower()),
                func.lower(Employee.last_name).contains(search.lower()),
                func.lower(Employee.email).contains(search.lower()),
                func.lower(Employee.employee_code).contains(search.lower()),
            )
            query = query.where(search_filter)

        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.db.execute(count_query)
        total_count = total_result.scalar() or 0

        # Sort
        sort_col = getattr(Employee, sort_by, Employee.created_at)
        if sort_order == "asc":
            query = query.order_by(asc(sort_col))
        else:
            query = query.order_by(desc(sort_col))

        # Paginate
        query = query.offset((page - 1) * size).limit(size)
        result = await self.db.execute(query)
        rows = result.all()

        employees = []
        for emp, dept_name, desig_name in rows:
            emp.department_name = dept_name
            emp.designation_name = desig_name
            employees.append(emp)

        return employees, total_count

    async def update_manager(
        self, employee_id: uuid.UUID, manager_id: uuid.UUID
    ) -> None:
        """Update manager with circular hierarchy validation."""
        # Verify employee exists
        emp_result = await self.db.execute(
            select(Employee).where(Employee.employee_id == employee_id)
        )
        employee = emp_result.scalar_one_or_none()
        if not employee:
            raise HTTPException(status_code=404, detail="Employee not found")

        # Verify manager exists and is in same org
        mgr_result = await self.db.execute(
            select(Employee).where(Employee.employee_id == manager_id)
        )
        manager = mgr_result.scalar_one_or_none()
        if not manager:
            raise HTTPException(status_code=404, detail="Manager not found")
        if manager.organization_id != employee.organization_id:
            raise HTTPException(
                status_code=400, detail="Manager must be in the same organization"
            )

        # Detect circular hierarchy by walking up the chain
        visited = {employee_id}
        current_id = manager_id
        while current_id:
            if current_id in visited:
                raise HTTPException(
                    status_code=400, detail="Circular hierarchy detected"
                )
            visited.add(current_id)
            cur_result = await self.db.execute(
                select(Employee.manager_id).where(Employee.employee_id == current_id)
            )
            current_id = cur_result.scalar_one_or_none()

        employee.manager_id = manager_id
        await self.db.commit()

    async def get_reportees(self, employee_id: uuid.UUID) -> List[Employee]:
        result = await self.db.execute(
            select(Employee)
            .outerjoin(Department, Employee.department_id == Department.department_id)
            .outerjoin(Designation, Employee.designation_id == Designation.designation_id)
            .where(Employee.manager_id == employee_id, Employee.status == "ACTIVE")
        )
        rows = result.scalars().all()
        return list(rows)

    async def get_reporting_hierarchy(self, employee_id: uuid.UUID) -> List[dict]:
        """Walk up the reporting chain and return ordered array."""
        chain = []
        current_id = employee_id
        visited = set()

        while current_id and current_id not in visited:
            visited.add(current_id)
            result = await self.db.execute(
                select(Employee).where(Employee.employee_id == current_id)
            )
            emp = result.scalar_one_or_none()
            if not emp:
                break
            chain.append({
                "employee_id": str(emp.employee_id),
                "employee_code": emp.employee_code,
                "full_name": f"{emp.first_name} {emp.last_name}",
                "email": emp.email,
            })
            current_id = emp.manager_id

        return chain

    async def get_documents(self, employee_id: uuid.UUID) -> List[EmployeeDocument]:
        result = await self.db.execute(
            select(EmployeeDocument).where(
                EmployeeDocument.employee_id == employee_id
            ).order_by(desc(EmployeeDocument.created_at))
        )
        return list(result.scalars().all())

    async def upload_document(
        self, employee_id: uuid.UUID, document_type: str,
        document_name: str, file: UploadFile
    ) -> EmployeeDocument:
        minio = MinIOService()
        file_content = await file.read()
        file_url = await minio.upload_file(
            bucket="attendx-documents",
            key=f"{employee_id}/{document_type}/{file.filename}",
            data=file_content,
            content_type=file.content_type or "application/octet-stream",
        )

        doc = EmployeeDocument(
            employee_id=employee_id,
            document_type=document_type,
            document_name=document_name,
            file_url=file_url,
            verified=False,
        )
        self.db.add(doc)
        await self.db.commit()
        await self.db.refresh(doc)
        return doc

    async def get_education(self, employee_id: uuid.UUID) -> List[EmployeeEducation]:
        result = await self.db.execute(
            select(EmployeeEducation).where(
                EmployeeEducation.employee_id == employee_id
            )
        )
        return list(result.scalars().all())

    async def add_education(
        self, employee_id: uuid.UUID, request: EducationRequest
    ) -> EmployeeEducation:
        record = EmployeeEducation(employee_id=employee_id, **request.model_dump())
        self.db.add(record)
        await self.db.commit()
        await self.db.refresh(record)
        return record

    async def update_education(
        self, education_id: uuid.UUID, request: EducationRequest
    ) -> EmployeeEducation:
        result = await self.db.execute(
            select(EmployeeEducation).where(
                EmployeeEducation.education_id == education_id
            )
        )
        record = result.scalar_one_or_none()
        if not record:
            raise HTTPException(status_code=404, detail="Education record not found")
        for field, value in request.model_dump(exclude_none=True).items():
            setattr(record, field, value)
        await self.db.commit()
        await self.db.refresh(record)
        return record

    async def delete_education(self, education_id: uuid.UUID) -> None:
        result = await self.db.execute(
            select(EmployeeEducation).where(
                EmployeeEducation.education_id == education_id
            )
        )
        record = result.scalar_one_or_none()
        if record:
            await self.db.delete(record)
            await self.db.commit()

    async def get_experience(self, employee_id: uuid.UUID) -> List[EmployeeExperience]:
        result = await self.db.execute(
            select(EmployeeExperience).where(
                EmployeeExperience.employee_id == employee_id
            )
        )
        return list(result.scalars().all())

    async def add_experience(
        self, employee_id: uuid.UUID, request: ExperienceRequest
    ) -> EmployeeExperience:
        record = EmployeeExperience(employee_id=employee_id, **request.model_dump())
        self.db.add(record)
        await self.db.commit()
        await self.db.refresh(record)
        return record

    async def update_experience(
        self, experience_id: uuid.UUID, request: ExperienceRequest
    ) -> EmployeeExperience:
        result = await self.db.execute(
            select(EmployeeExperience).where(
                EmployeeExperience.experience_id == experience_id
            )
        )
        record = result.scalar_one_or_none()
        if not record:
            raise HTTPException(status_code=404, detail="Experience record not found")
        for field, value in request.model_dump(exclude_none=True).items():
            setattr(record, field, value)
        await self.db.commit()
        await self.db.refresh(record)
        return record

    async def delete_experience(self, experience_id: uuid.UUID) -> None:
        result = await self.db.execute(
            select(EmployeeExperience).where(
                EmployeeExperience.experience_id == experience_id
            )
        )
        record = result.scalar_one_or_none()
        if record:
            await self.db.delete(record)
            await self.db.commit()
