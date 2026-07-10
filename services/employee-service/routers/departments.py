from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional

router = APIRouter()

class DepartmentCreate(BaseModel):
    department_name: str
    organization_id: str
    head_employee_id: Optional[str] = None

@router.post("")
async def create_department(dept: DepartmentCreate):
    return {"success": True, "data": {"department_id": "dept-1", "name": dept.department_name}}

@router.get("/{id}")
async def get_department(id: str):
    return {"success": True, "data": {"department_id": id, "name": "Engineering"}}

@router.put("/{id}")
async def update_department(id: str, dept: DepartmentCreate):
    return {"success": True, "data": {"department_id": id, "name": dept.department_name}}

@router.get("")
async def list_departments(organization_id: str):
    return {"success": True, "data": [{"department_id": "dept-1", "name": "Engineering", "employee_count": 10}]}
