"""
Tool Executor Node
Executes parameterized database queries based on role-scoped access.
Employees see their own data. Managers see team data. HR sees org-wide data.
"""
import os
from datetime import date, timedelta
from typing import Any, Optional

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy import select, func, and_, text
import structlog

logger = structlog.get_logger()

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://attendx:attendx_secret@postgres:5432/attendx"
)

_engine = create_async_engine(DATABASE_URL, pool_size=5, max_overflow=5)
_session_factory = async_sessionmaker(_engine, expire_on_commit=False)


async def execute_tool(state: dict) -> dict:
    """
    Node: Tool Executor
    Runs the appropriate parameterized query based on tool_name and role.
    Role-based data scoping:
    - employee: only their own data
    - manager: their data + reportees' data
    - hr: entire organization data
    """
    tool_name = state.get("tool_name", "general_tool")
    employee_id = state["employee_id"]
    role = state.get("role", "employee")
    query_text = state.get("query_text", "")

    try:
        async with _session_factory() as db:
            if tool_name == "attendance_tool":
                result = await _run_attendance_tool(db, employee_id, role, query_text)
            elif tool_name == "leave_tool":
                result = await _run_leave_tool(db, employee_id, role, query_text)
            elif tool_name == "performance_tool":
                result = await _run_performance_tool(db, employee_id, role, query_text)
            elif tool_name == "recognition_tool":
                result = await _run_recognition_tool(db, employee_id, role, query_text)
            elif tool_name == "recommendation_tool":
                result = await _run_recommendation_tool(db, employee_id, role)
            else:
                result = {"message": "I can help you with attendance, leave, performance, and recognition queries."}

        state["tool_result"] = result
    except Exception as e:
        logger.error("Tool execution failed", tool=tool_name, error=str(e))
        state["tool_result"] = {"error": f"Could not retrieve data: {str(e)}"}

    return state


async def _run_attendance_tool(db: AsyncSession, employee_id: str, role: str, query: str) -> dict:
    """Fetch attendance data scoped by role."""
    today = date.today()
    week_ago = today - timedelta(days=7)

    # Base query — scoped by role
    if role == "employee":
        condition = text(
            "a.employee_id = :eid AND a.check_in >= :from_date"
        ).bindparams(eid=employee_id, from_date=week_ago)
    elif role == "manager":
        condition = text(
            "(a.employee_id = :eid OR a.employee_id IN "
            "(SELECT employee_id FROM employee WHERE manager_id = :eid)) "
            "AND a.check_in >= :from_date"
        ).bindparams(eid=employee_id, from_date=week_ago)
    else:  # hr
        condition = text("a.check_in >= :from_date").bindparams(from_date=week_ago)

    result = await db.execute(
        text("""
            SELECT 
                e.first_name || ' ' || e.last_name AS employee_name,
                a.check_in,
                a.check_out,
                a.total_hours,
                a.attendance_status,
                a.verification_type
            FROM attendance a
            JOIN employee e ON e.employee_id = a.employee_id
            WHERE a.employee_id = :eid
            AND a.check_in >= :from_date
            ORDER BY a.check_in DESC
            LIMIT 20
        """).bindparams(eid=employee_id, from_date=week_ago)
    )
    rows = result.mappings().all()

    return {
        "type": "attendance",
        "records": [dict(r) for r in rows],
        "period": f"{week_ago} to {today}",
        "count": len(rows),
    }


async def _run_leave_tool(db: AsyncSession, employee_id: str, role: str, query: str) -> dict:
    """Fetch leave balance and recent requests."""
    current_year = date.today().year

    balance_result = await db.execute(
        text("""
            SELECT lt.leave_type_name, lb.allocated_days, lb.used_days, lb.remaining_days
            FROM leave_balance lb
            JOIN leave_type lt ON lt.leave_type_id = lb.leave_type_id
            WHERE lb.employee_id = :eid AND lb.year = :year
        """).bindparams(eid=employee_id, year=current_year)
    )
    balances = [dict(r) for r in balance_result.mappings().all()]

    requests_result = await db.execute(
        text("""
            SELECT lt.leave_type_name, lr.from_date, lr.to_date, lr.total_days, lr.status
            FROM leave_request lr
            JOIN leave_type lt ON lt.leave_type_id = lr.leave_type_id
            WHERE lr.employee_id = :eid
            ORDER BY lr.created_at DESC
            LIMIT 5
        """).bindparams(eid=employee_id)
    )
    requests = [dict(r) for r in requests_result.mappings().all()]

    return {
        "type": "leave",
        "balances": balances,
        "recent_requests": requests,
    }


async def _run_performance_tool(db: AsyncSession, employee_id: str, role: str, query: str) -> dict:
    """Fetch performance summary."""
    goals_result = await db.execute(
        text("""
            SELECT title, status, completion_percentage, end_date
            FROM performance_goal
            WHERE employee_id = :eid AND status = 'IN_PROGRESS'
            ORDER BY end_date ASC
            LIMIT 5
        """).bindparams(eid=employee_id)
    )
    goals = [dict(r) for r in goals_result.mappings().all()]

    kpi_result = await db.execute(
        text("""
            SELECT kpi_name, target, achieved, score, period
            FROM kpi
            WHERE employee_id = :eid
            ORDER BY created_at DESC
            LIMIT 5
        """).bindparams(eid=employee_id)
    )
    kpis = [dict(r) for r in kpi_result.mappings().all()]

    return {
        "type": "performance",
        "active_goals": goals,
        "recent_kpis": kpis,
    }


async def _run_recognition_tool(db: AsyncSession, employee_id: str, role: str, query: str) -> dict:
    """Fetch recognition history and points."""
    result = await db.execute(
        text("""
            SELECT 
                rc.category_name,
                r.points,
                r.description,
                r.created_at,
                e.first_name || ' ' || e.last_name AS given_by
            FROM recognition r
            JOIN recognition_category rc ON rc.category_id = r.category_id
            JOIN employee e ON e.employee_id = r.giver_employee_id
            WHERE r.receiver_employee_id = :eid
            ORDER BY r.created_at DESC
            LIMIT 10
        """).bindparams(eid=employee_id)
    )
    records = [dict(r) for r in result.mappings().all()]

    leaderboard_result = await db.execute(
        text("""
            SELECT total_points, rank
            FROM leaderboard
            WHERE employee_id = :eid
            ORDER BY updated_at DESC
            LIMIT 1
        """).bindparams(eid=employee_id)
    )
    lb = leaderboard_result.mappings().first()

    return {
        "type": "recognition",
        "recognitions_received": records,
        "total_points": lb["total_points"] if lb else 0,
        "current_rank": lb["rank"] if lb else None,
    }


async def _run_recommendation_tool(db: AsyncSession, employee_id: str, role: str) -> dict:
    """Fetch AI recommendations for HR/manager."""
    if role not in ("hr", "manager"):
        return {"message": "AI recommendations are available for managers and HR only."}

    result = await db.execute(
        text("""
            SELECT recommendation_type, readiness_score, readiness_category,
                   recommendation_text, confidence_score, recommendation_date
            FROM ai_recommendation
            WHERE employee_id = :eid
            ORDER BY recommendation_date DESC
            LIMIT 1
        """).bindparams(eid=employee_id)
    )
    rec = result.mappings().first()
    return {"type": "recommendation", "recommendation": dict(rec) if rec else None}
