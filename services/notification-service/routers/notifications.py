from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional

router = APIRouter()

@router.get("/{employee_id}")
async def get_notifications(employee_id: str, page: int = 1, size: int = 20, type: Optional[str] = None):
    return {"success": True, "data": [{"notification_id": "notif-1", "title": "Welcome", "message": "Welcome to AttendX!"}]}

@router.put("/{id}/read")
async def mark_read(id: str):
    return {"success": True, "data": {"notification_id": id, "is_read": True}}

@router.put("/{employee_id}/read-all")
async def mark_all_read(employee_id: str):
    return {"success": True, "data": {"employee_id": employee_id, "marked": True}}

class TestNotification(BaseModel):
    employee_id: str
    message: str

@router.post("/test")
async def test_notification(notif: TestNotification):
    return {"success": True, "data": {"status": "sent"}}
