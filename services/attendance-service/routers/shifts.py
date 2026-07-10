from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()

class ShiftCreate(BaseModel):
    shift_name: str
    start_time: str
    end_time: str

@router.post("")
async def create_shift(shift: ShiftCreate):
    return {"success": True, "data": {"shift_id": "shift-1", "name": shift.shift_name}}

@router.get("/{id}")
async def get_shift(id: str):
    return {"success": True, "data": {"shift_id": id, "name": "Morning Shift"}}

@router.put("/{id}")
async def update_shift(id: str, shift: ShiftCreate):
    return {"success": True, "data": {"shift_id": id, "name": shift.shift_name}}

@router.delete("/{id}")
async def delete_shift(id: str):
    return {"success": True, "data": None}

class ShiftAssign(BaseModel):
    employee_id: str
    shift_id: str
    effective_from: str

@router.post("/assign")
async def assign_shift(assign: ShiftAssign):
    return {"success": True, "data": {"assignment_id": "assign-1"}}

@router.get("/employee/{employee_id}")
async def get_employee_shift(employee_id: str):
    return {"success": True, "data": {"shift_id": "shift-1", "name": "Morning Shift"}}

@router.get("")
async def list_shifts(organization_id: str):
    return {"success": True, "data": [{"shift_id": "shift-1", "name": "Morning Shift"}]}
