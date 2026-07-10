"""
Analytics Router
"""
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from shared.auth.middleware import require_auth, TokenData
from database import get_db

router = APIRouter()

@router.get("/attrition-risk")
async def get_attrition_risk_analytics(
    organization_id: Optional[uuid.UUID] = None,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    """Get aggregated attrition risk analytics for HR dashboard."""
    # This is a sample aggregation query
    query = text("""
        SELECT risk_category, COUNT(*) as count 
        FROM ai_prediction 
        WHERE prediction_type = 'ATTRITION_RISK'
        GROUP BY risk_category
    """)
    result = await db.execute(query)
    rows = result.mappings().all()
    
    return {"success": True, "data": [dict(r) for r in rows], "errors": []}
