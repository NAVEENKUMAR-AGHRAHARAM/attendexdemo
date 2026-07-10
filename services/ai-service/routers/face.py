"""
AI Service — Face Recognition Router
POST /api/v1/face/register — Register employee face embedding
POST /api/v1/face/verify   — Verify selfie against registered embedding
PUT  /api/v1/face/update/{employee_id} — Update stored embedding
"""
import time
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
import structlog

from shared.auth.middleware import require_auth, TokenData
from face.detector import detect_and_embed, run_liveness_detection, cosine_similarity
from face.milvus_client import MilvusClient, SIMILARITY_THRESHOLD
from database import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

router = APIRouter()
logger = structlog.get_logger()


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register_face(
    employee_id: str = Form(...),
    profile_photo: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    """
    Register employee face embedding in Milvus.
    Steps:
    1. Read image bytes
    2. Detect face + extract 512-dim embedding (InsightFace)
    3. Store in Milvus with employee_id + tenant_id metadata
    4. Create ai_embedding DB record
    """
    image_bytes = await profile_photo.read()

    embedding, face_info = detect_and_embed(image_bytes)
    if embedding is None:
        raise HTTPException(
            status_code=422,
            detail="No face detected in the image. Please provide a clear frontal face photo.",
        )

    tenant_id = token.tenant_id or ""
    milvus_id = await MilvusClient.insert_embedding(
        employee_id=employee_id,
        tenant_id=tenant_id,
        embedding=embedding,
    )

    # Record in DB
    await db.execute(
        text("""
            INSERT INTO ai_embedding (embedding_id, employee_id, embedding_type, milvus_collection, milvus_id, created_at)
            VALUES (gen_random_uuid(), :eid, 'FACE', :collection, :milvus_id, NOW())
            ON CONFLICT DO NOTHING
        """).bindparams(
            eid=employee_id,
            collection="face_embeddings",
            milvus_id=milvus_id,
        )
    )
    await db.commit()

    return {
        "success": True,
        "data": {
            "employee_id": employee_id,
            "milvus_id": milvus_id,
            "faces_detected": face_info["faces_detected"],
            "face_confidence": face_info.get("face_confidence"),
        },
        "message": "Face registered successfully",
        "errors": [],
    }


@router.post("/verify")
async def verify_face(
    employee_id: str = Form(...),
    selfie_image: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    """
    Verify selfie against registered face embedding.
    Steps:
    1. Read selfie bytes
    2. Run liveness detection (OpenCV + TFLite)
    3. If liveness fails → REJECTED_LIVENESS
    4. Extract 512-dim embedding
    5. Query Milvus for employee's reference embedding
    6. Compute cosine similarity
    7. Return VERIFIED / REJECTED_IDENTITY / NO_FACE_DETECTED
    """
    start_ms = int(time.time() * 1000)
    image_bytes = await selfie_image.read()

    # Step 1: Liveness detection
    is_live, liveness_score = run_liveness_detection(image_bytes)
    if not is_live:
        return {
            "success": False,
            "data": {
                "verified": False,
                "decision": "REJECTED_LIVENESS",
                "similarity_score": 0.0,
                "liveness_score": liveness_score,
                "processing_time_ms": int(time.time() * 1000) - start_ms,
            },
            "message": "Liveness check failed. Please use a live selfie.",
            "errors": ["LIVENESS_FAILED"],
        }

    # Step 2: Face detection + embedding
    embedding, face_info = detect_and_embed(image_bytes)
    if embedding is None:
        return {
            "success": False,
            "data": {
                "verified": False,
                "decision": "NO_FACE_DETECTED",
                "similarity_score": 0.0,
                "liveness_score": liveness_score,
                "processing_time_ms": int(time.time() * 1000) - start_ms,
            },
            "message": "No face detected in the selfie.",
            "errors": ["NO_FACE"],
        }

    # Step 3: Search Milvus
    matches = await MilvusClient.search_by_employee(
        employee_id=employee_id,
        query_embedding=embedding,
        top_k=1,
    )

    if not matches:
        raise HTTPException(
            status_code=404,
            detail=f"No registered face found for employee {employee_id}. Please register first."
        )

    _, similarity_score = matches[0]
    verified = similarity_score >= SIMILARITY_THRESHOLD

    decision = "VERIFIED" if verified else "REJECTED_IDENTITY"
    processing_time_ms = int(time.time() * 1000) - start_ms

    logger.info(
        "Face verification result",
        employee_id=employee_id,
        decision=decision,
        similarity=similarity_score,
        liveness=liveness_score,
        processing_ms=processing_time_ms,
    )

    return {
        "success": verified,
        "data": {
            "verified": verified,
            "decision": decision,
            "similarity_score": round(similarity_score, 4),
            "liveness_score": round(liveness_score, 4),
            "message": "Face verified successfully" if verified else "Face does not match registered identity",
            "processing_time_ms": processing_time_ms,
        },
        "message": "Face verification complete",
        "errors": [] if verified else [decision],
    }


@router.put("/update/{employee_id}")
async def update_face(
    employee_id: str,
    profile_photo: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    token: TokenData = Depends(require_auth),
):
    """Replace stored face embedding with a new photo."""
    image_bytes = await profile_photo.read()

    embedding, face_info = detect_and_embed(image_bytes)
    if embedding is None:
        raise HTTPException(status_code=422, detail="No face detected in the new photo.")

    # Delete old embedding
    await MilvusClient.delete_by_employee(employee_id)

    # Insert new
    tenant_id = token.tenant_id or ""
    milvus_id = await MilvusClient.insert_embedding(
        employee_id=employee_id,
        tenant_id=tenant_id,
        embedding=embedding,
    )

    # Update DB record
    await db.execute(
        text("""
            UPDATE ai_embedding 
            SET milvus_id = :milvus_id
            WHERE employee_id = :eid AND embedding_type = 'FACE'
        """).bindparams(eid=employee_id, milvus_id=milvus_id)
    )
    await db.commit()

    return {
        "success": True,
        "data": {"employee_id": employee_id, "milvus_id": milvus_id},
        "message": "Face embedding updated successfully",
        "errors": [],
    }
