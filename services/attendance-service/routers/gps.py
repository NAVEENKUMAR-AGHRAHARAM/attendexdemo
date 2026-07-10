from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()

class GPSLog(BaseModel):
    employee_id: str
    latitude: float
    longitude: float
    speed: float = 0.0
    heading: float = 0.0
    altitude: float = 0.0
    accuracy: float = 0.0
    timestamp: str

@router.post("/log")
async def log_gps(gps: GPSLog):
    return {"success": True, "data": {"gps_log_id": "gps-1"}}

@router.get("/{employee_id}")
async def get_gps_logs(employee_id: str, date: str):
    return {"success": True, "data": [{"latitude": 10.0, "longitude": 20.0, "timestamp": date}]}
