from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()

class ReviewCycleCreate(BaseModel):
    cycle_name: str
    organization_id: str
    start_date: str
    end_date: str

@router.post("")
async def create_review_cycle(cycle: ReviewCycleCreate):
    return {"success": True, "data": {"cycle_id": "cycle-1", "name": cycle.cycle_name}}

@router.get("/{organization_id}")
async def get_review_cycles(organization_id: str):
    return {"success": True, "data": [{"cycle_id": "cycle-1", "name": "Q1 Review"}]}

@router.put("/{id}")
async def update_review_cycle(id: str, cycle: ReviewCycleCreate):
    return {"success": True, "data": {"cycle_id": id, "name": cycle.cycle_name}}
