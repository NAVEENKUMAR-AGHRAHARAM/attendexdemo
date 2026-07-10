"""
Reports Router (PDF/CSV/Excel Generation)
"""
import uuid
import asyncio
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from shared.auth.middleware import require_auth, require_hr, TokenData
from shared.db.models.recognition_ai_rest import Report, File as DBFile
from database import get_db

router = APIRouter()

class ReportGenerateRequest(BaseModel):
    report_type: str  # ATTENDANCE_SUMMARY, PERFORMANCE_REVIEW, LEAVE_BALANCE
    format: str       # PDF, CSV, EXCEL
    parameters: dict

@router.post("/generate", status_code=status.HTTP_202_ACCEPTED)
async def generate_report(
    request: ReportGenerateRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_hr),
):
    report = Report(
        organization_id=uuid.UUID(token.organization_id) if token.organization_id else None,
        generated_by=uuid.UUID(token.user_id) if token.user_id else None,
        report_name=f"{request.report_type}_{uuid.uuid4().hex[:8]}.{request.format.lower()}",
        report_type=request.report_type,
        format=request.format,
        parameters=request.parameters,
        status="GENERATING",
    )
    db.add(report)
    await db.commit()
    await db.refresh(report)

    # In production, dispatch a Celery task or send Kafka event.
    # We will simulate async generation with a background task.
    background_tasks.add_task(_generate_report_task, str(report.report_id))

    return {"success": True, "data": {"report_id": str(report.report_id), "status": "GENERATING"}, "errors": []}

@router.get("/{report_id}")
async def get_report_status(
    report_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    result = await db.execute(select(Report).where(Report.report_id == report_id))
    report = result.scalar_one_or_none()
    
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
        
    file_url = None
    if report.file_id:
        f_result = await db.execute(select(DBFile).where(DBFile.file_id == report.file_id))
        db_file = f_result.scalar_one_or_none()
        if db_file:
            file_url = db_file.file_url

    return {"success": True, "data": {
        "report_id": str(report.report_id),
        "status": report.status,
        "file_url": file_url,
    }, "errors": []}

async def _generate_report_task(report_id: str):
    """Simulate async report generation and uploading to MinIO."""
    await asyncio.sleep(2)  # Simulate processing time
    
    # Normally we would fetch data, generate PDF/CSV, upload to MinIO, and update DB.
    # Since this is a scaffold, we just mark it as generated.
    from database import async_session_maker
    async with async_session_maker() as db:
        result = await db.execute(select(Report).where(Report.report_id == uuid.UUID(report_id)))
        report = result.scalar_one_or_none()
        if report:
            report.status = "COMPLETED"
            # create a dummy file record
            db_file = DBFile(
                uploaded_by=report.generated_by,
                file_name=report.report_name,
                file_type="application/pdf" if report.format == "PDF" else "text/csv",
                file_size=1024,
                storage_provider="MINIO",
                bucket_name="reports",
                file_key=report.report_name,
                file_url=f"http://minio:9010/reports/{report.report_name}",
            )
            db.add(db_file)
            await db.flush()
            report.file_id = db_file.file_id
            await db.commit()
