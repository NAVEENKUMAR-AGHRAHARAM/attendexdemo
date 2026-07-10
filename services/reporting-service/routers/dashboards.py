"""
Dashboards Router
"""
import uuid
from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from shared.auth.middleware import require_auth, TokenData
from database import get_db

router = APIRouter()

@router.get("/employee/{employee_id}")
async def get_employee_dashboard(
    employee_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    """Aggregated dashboard data for employee."""
    # In a real microservice architecture, this would either be an API gateway pattern 
    # fetching from multiple services, or we aggregate from a read-optimized replica.
    # We will simulate the response for the scaffold.
    
    return {
        "success": True, 
        "data": {
            "attendance": {
                "present_days": 18,
                "absent_days": 1,
                "late_days": 2,
            },
            "leave": {
                "annual_balance": 12,
                "sick_balance": 5,
            },
            "performance": {
                "active_goals": 3,
                "average_kpi": 85.5,
            },
            "recognition": {
                "total_points": 450,
                "badges": 2,
            }
        }, 
        "errors": []
    }
