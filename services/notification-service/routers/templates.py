from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()

class TemplateCreate(BaseModel):
    template_name: str
    event_type: str
    channel: str
    subject: str
    body: str

@router.post("")
async def create_template(temp: TemplateCreate):
    return {"success": True, "data": {"template_id": "temp-1", "name": temp.template_name}}

@router.get("/{organization_id}")
async def get_templates(organization_id: str):
    return {"success": True, "data": [{"template_id": "temp-1", "name": "Welcome Email"}]}

@router.put("/{id}")
async def update_template(id: str, temp: TemplateCreate):
    return {"success": True, "data": {"template_id": id, "name": temp.template_name}}
