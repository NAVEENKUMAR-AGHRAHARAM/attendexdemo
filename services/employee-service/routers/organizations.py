from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()

class OrganizationCreate(BaseModel):
    organization_name: str
    tenant_id: str

@router.post("")
async def create_organization(org: OrganizationCreate):
    return {"success": True, "data": {"organization_id": "org-1", "name": org.organization_name}}

@router.get("/{id}")
async def get_organization(id: str):
    return {"success": True, "data": {"organization_id": id, "name": "Default Org"}}

@router.put("/{id}")
async def update_organization(id: str, org: OrganizationCreate):
    return {"success": True, "data": {"organization_id": id, "name": org.organization_name}}
