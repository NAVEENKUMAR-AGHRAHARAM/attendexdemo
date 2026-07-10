"""
Recognition Categories Router
"""
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from shared.auth.middleware import require_auth, require_hr, TokenData
from shared.db.models.recognition_ai_rest import RecognitionCategory
from database import get_db

router = APIRouter()

class CategoryCreateRequest(BaseModel):
    category_name: str
    description: Optional[str] = None
    default_points: int = 10

@router.post("", status_code=status.HTTP_201_CREATED)
async def create_category(
    request: CategoryCreateRequest,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_hr),
):
    category = RecognitionCategory(
        organization_id=uuid.UUID(token.organization_id) if token.organization_id else None,
        category_name=request.category_name,
        description=request.description,
        default_points=request.default_points,
    )
    db.add(category)
    await db.commit()
    await db.refresh(category)
    return {"success": True, "data": {"category_id": str(category.category_id)}, "errors": []}

@router.get("")
async def get_categories(
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    query = select(RecognitionCategory)
    if token.organization_id:
        query = query.where(RecognitionCategory.organization_id == uuid.UUID(token.organization_id))
        
    result = await db.execute(query)
    categories = result.scalars().all()
    
    return {"success": True, "data": [{
        "category_id": str(c.category_id),
        "category_name": c.category_name,
        "description": c.description,
        "default_points": c.default_points,
    } for c in categories], "errors": []}
