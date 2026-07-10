from fastapi import APIRouter

router = APIRouter()

@router.get("/{employee_id}/dashboard")
async def get_performance_dashboard(employee_id: str):
    return {
        "success": True,
        "data": {
            "goals_summary": {"completed": 2, "in_progress": 3},
            "kpi_overview": {"average_score": 85.5},
            "okr_progress": {"overall": 70.0},
            "latest_review_score": 4.5,
            "composite_score": 88.0
        }
    }
