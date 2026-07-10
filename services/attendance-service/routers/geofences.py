from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional

router = APIRouter()

class GeofenceCreate(BaseModel):
    organization_id: str
    location_name: str
    geofence_type: str
    radius: Optional[float] = None
    center_latitude: Optional[float] = None
    center_longitude: Optional[float] = None

@router.post("")
async def create_geofence(geo: GeofenceCreate):
    return {"success": True, "data": {"geofence_id": "geo-1", "name": geo.location_name}}

@router.get("/{organization_id}")
async def get_geofences(organization_id: str):
    return {"success": True, "data": [{"geofence_id": "geo-1", "name": "HQ"}]}

class GeofenceValidate(BaseModel):
    organization_id: str
    latitude: float
    longitude: float

@router.post("/validate")
async def validate_geofence(val: GeofenceValidate):
    return {"success": True, "data": {"is_inside": True, "matched_geofence_id": "geo-1"}}

@router.delete("/{geofence_id}")
async def delete_geofence(geofence_id: str):
    return {"success": True, "data": None}
