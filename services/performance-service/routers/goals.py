"""
Performance Goals Router — CRUD for goals, milestones, and completion tracking
"""
import uuid
import math
from decimal import Decimal
from datetime import date, datetime, timezone
from typing import Optional, List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from pydantic import BaseModel

from shared.auth.middleware import require_auth, require_manager, TokenData
from shared.kafka.producer import publish_event, TOPICS
from shared.db.models.leave_performance import PerformanceGoal, GoalMilestone
from database import get_db

router = APIRouter()


class GoalCreateRequest(BaseModel):
    employee_id: uuid.UUID
    title: str
    description: Optional[str] = None
    category: Optional[str] = None
    start_date: date
    end_date: date
    weightage: Decimal = Decimal("1.0")


class GoalUpdateRequest(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    completion_percentage: Optional[Decimal] = None
    status: Optional[str] = None


class MilestoneRequest(BaseModel):
    milestone_title: str
    due_date: Optional[date] = None
    completion_percentage: Decimal = Decimal("0")


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_goal(
    request: GoalCreateRequest,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    """Create a performance goal. HR/managers create for employees."""
    goal = PerformanceGoal(
        employee_id=request.employee_id,
        title=request.title,
        description=request.description,
        category=request.category,
        start_date=request.start_date,
        end_date=request.end_date,
        weightage=request.weightage,
        status="IN_PROGRESS",
        completion_percentage=Decimal("0"),
        created_by=uuid.UUID(token.user_id) if token.user_id else None,
    )
    db.add(goal)
    await db.commit()
    await db.refresh(goal)

    return {"success": True, "data": {
        "goal_id": str(goal.goal_id),
        "title": goal.title,
        "status": goal.status,
    }, "message": "Goal created", "errors": []}


@router.get("/{employee_id}")
async def get_employee_goals(
    employee_id: uuid.UUID,
    status: Optional[str] = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    """Get all goals for an employee."""
    query = select(PerformanceGoal).where(PerformanceGoal.employee_id == employee_id)
    if status:
        query = query.where(PerformanceGoal.status == status)
    query = query.order_by(PerformanceGoal.end_date.asc())

    total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar() or 0
    goals = (await db.execute(query.offset((page-1)*size).limit(size))).scalars().all()

    return {
        "success": True,
        "data": [{
            "goal_id": str(g.goal_id),
            "title": g.title,
            "category": g.category,
            "start_date": str(g.start_date),
            "end_date": str(g.end_date),
            "weightage": float(g.weightage),
            "completion_percentage": float(g.completion_percentage),
            "status": g.status,
        } for g in goals],
        "total_count": total,
        "total_pages": math.ceil(total/size) if total else 1,
        "errors": [],
    }


@router.put("/{goal_id}")
async def update_goal(
    goal_id: uuid.UUID,
    request: GoalUpdateRequest,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    """Update goal — completion percentage triggers completion check."""
    result = await db.execute(select(PerformanceGoal).where(PerformanceGoal.goal_id == goal_id))
    goal = result.scalar_one_or_none()
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")

    for field, value in request.model_dump(exclude_none=True).items():
        setattr(goal, field, value)

    # Auto-complete if 100%
    if goal.completion_percentage >= Decimal("100"):
        goal.status = "COMPLETED"
        await publish_event(
            topic=TOPICS["performance.goal_completed"],
            event_type="performance.goal_completed",
            payload={"goal_id": str(goal_id), "employee_id": str(goal.employee_id), "title": goal.title},
            key=str(goal.employee_id),
            tenant_id=token.tenant_id,
        )

    await db.commit()
    return {"success": True, "data": {"goal_id": str(goal_id), "status": goal.status}, "errors": []}


@router.get("/{goal_id}/milestones")
async def get_milestones(
    goal_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    result = await db.execute(
        select(GoalMilestone).where(GoalMilestone.goal_id == goal_id)
    )
    milestones = result.scalars().all()
    return {"success": True, "data": [{
        "milestone_id": str(m.milestone_id),
        "milestone_title": m.milestone_title,
        "due_date": str(m.due_date) if m.due_date else None,
        "completion_percentage": float(m.completion_percentage),
        "status": m.status,
    } for m in milestones], "errors": []}


@router.post("/{goal_id}/milestones", status_code=status.HTTP_201_CREATED)
async def add_milestone(
    goal_id: uuid.UUID,
    request: MilestoneRequest,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    milestone = GoalMilestone(
        goal_id=goal_id,
        milestone_title=request.milestone_title,
        due_date=request.due_date,
        completion_percentage=request.completion_percentage,
        status="PENDING",
    )
    db.add(milestone)
    await db.commit()
    await db.refresh(milestone)
    return {"success": True, "data": {"milestone_id": str(milestone.milestone_id)}, "errors": []}
