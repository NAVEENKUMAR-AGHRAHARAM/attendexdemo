from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()

class DesignationCreate(BaseModel):
    designation_name: str
    level: int
    organization_id: str

@router.post("")
async def create_designation(desig: DesignationCreate):
    return {"success": True, "data": {"designation_id": "desig-1", "name": desig.designation_name}}

@router.get("")
async def list_designations():
    return {"success": True, "data": [{"designation_id": "desig-1", "name": "Software Engineer"}]}

@router.put("/{id}")
async def update_designation(id: str, desig: DesignationCreate):
    return {"success": True, "data": {"designation_id": id, "name": desig.designation_name}}
