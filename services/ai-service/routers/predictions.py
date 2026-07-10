import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from schemas import AttritionFeatures
from services.prediction_service import PredictionService
from shared.auth.middleware import require_hr

router = APIRouter()


def _prediction_payload(prediction) -> dict:
    return {
        "prediction_id": str(prediction.prediction_id),
        "employee_id": str(prediction.employee_id),
        "organization_id": str(prediction.organization_id),
        "risk_score": float(prediction.risk_score or 0),
        "confidence_score": float(prediction.confidence_score or 0),
        "risk_category": prediction.risk_category,
        "top_risk_factors": (prediction.top_risk_factors or {}).get("factors", []),
        "prediction_date": prediction.prediction_date,
        "model_name": prediction.model_name,
        "model_version": prediction.model_version,
    }


@router.post("/attrition/{employee_id}", dependencies=[Depends(require_hr)])
async def predict_attrition(
    employee_id: uuid.UUID,
    features: AttritionFeatures | None = None,
    db: AsyncSession = Depends(get_db),
):
    try:
        prediction = await PredictionService(db).predict_attrition(employee_id, features)
        return {"success": True, "data": _prediction_payload(prediction), "errors": []}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/attrition/department/{department_id}", dependencies=[Depends(require_hr)])
async def predict_department_attrition(
    department_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    try:
        predictions = await PredictionService(db).predict_department(department_id)
        return {
            "success": True,
            "data": [_prediction_payload(prediction) for prediction in predictions],
            "errors": [],
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/attrition/{employee_id}", dependencies=[Depends(require_hr)])
async def get_latest_attrition_prediction(
    employee_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    try:
        prediction = await PredictionService(db).latest_attrition(employee_id)
        return {"success": True, "data": _prediction_payload(prediction), "errors": []}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
