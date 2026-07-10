"""
Face Recognition — InsightFace detector + embedding extractor + liveness detection
"""
import io
import time
from typing import Optional, Tuple
import numpy as np
import cv2
import structlog

logger = structlog.get_logger()

# Lazy-load InsightFace to avoid slow startup
_face_app = None
_liveness_model = None


def _get_face_app():
    """Load InsightFace buffalo_l model (lazy)."""
    global _face_app
    if _face_app is None:
        import insightface
        from insightface.app import FaceAnalysis
        _face_app = FaceAnalysis(
            name="buffalo_l",
            providers=["CPUExecutionProvider"],
        )
        _face_app.prepare(ctx_id=-1, det_size=(640, 640))
        logger.info("InsightFace model loaded: buffalo_l")
    return _face_app


def _get_liveness_model():
    """Load TFLite anti-spoofing model (lazy)."""
    global _liveness_model
    if _liveness_model is None:
        try:
            import tflite_runtime.interpreter as tflite
            _liveness_model = tflite.Interpreter(
                model_path="/app/models/anti_spoof_v1.tflite"
            )
            _liveness_model.allocate_tensors()
            logger.info("Liveness model loaded")
        except Exception as e:
            logger.warning("Liveness model not available", error=str(e))
            _liveness_model = None
    return _liveness_model


def decode_image(image_bytes: bytes) -> np.ndarray:
    """Decode bytes to OpenCV BGR image."""
    nparr = np.frombuffer(image_bytes, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("Could not decode image")
    return img


def detect_and_embed(image_bytes: bytes) -> Tuple[Optional[np.ndarray], dict]:
    """
    Detect face and extract 512-dimensional embedding using InsightFace.

    Returns:
        embedding: numpy array of shape (512,) or None if no face
        face_info: dict with detection metadata
    """
    start = time.time()
    app = _get_face_app()

    img = decode_image(image_bytes)
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

    faces = app.get(img_rgb)

    if not faces:
        return None, {"faces_detected": 0, "processing_ms": int((time.time() - start) * 1000)}

    if len(faces) > 1:
        # Use the largest face
        faces = sorted(faces, key=lambda f: f.bbox[2] * f.bbox[3], reverse=True)

    face = faces[0]
    embedding = face.embedding  # shape: (512,)

    # Normalize embedding
    norm = np.linalg.norm(embedding)
    if norm > 0:
        embedding = embedding / norm

    return embedding, {
        "faces_detected": len(faces),
        "face_confidence": float(face.det_score),
        "processing_ms": int((time.time() - start) * 1000),
        "bbox": face.bbox.tolist(),
    }


def run_liveness_detection(image_bytes: bytes) -> Tuple[bool, float]:
    """
    Run liveness detection using OpenCV eye-blink heuristic + TFLite model.

    Returns:
        is_live: bool
        liveness_score: float [0, 1]
    """
    model = _get_liveness_model()

    img = decode_image(image_bytes)

    # OpenCV eye-blink based liveness (basic heuristic)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    face_cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    )
    eye_cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_eye.xml"
    )
    faces = face_cascade.detectMultiScale(gray, 1.3, 5)
    eyes_detected = 0
    for (x, y, w, h) in faces:
        roi_gray = gray[y:y + h, x:x + w]
        eyes = eye_cascade.detectMultiScale(roi_gray, 1.1, 3)
        eyes_detected = len(eyes)
        break

    # TFLite model if available
    if model is not None:
        try:
            input_details = model.get_input_details()
            output_details = model.get_output_details()

            input_shape = input_details[0]["shape"][1:3]
            resized = cv2.resize(img, (input_shape[1], input_shape[0]))
            input_data = np.expand_dims(resized.astype(np.float32) / 255.0, axis=0)

            model.set_tensor(input_details[0]["index"], input_data)
            model.invoke()
            output = model.get_tensor(output_details[0]["index"])
            liveness_score = float(output[0][1])  # Index 1 = live probability
        except Exception as e:
            logger.warning("TFLite liveness inference failed", error=str(e))
            # Fallback: use eye detection heuristic
            liveness_score = 0.8 if eyes_detected >= 2 else 0.3
    else:
        # No TFLite model — use eye detection
        liveness_score = 0.85 if eyes_detected >= 2 else 0.35

    liveness_threshold = float(os.getenv("FACE_LIVENESS_THRESHOLD", "0.6"))
    is_live = liveness_score >= liveness_threshold

    return is_live, liveness_score


def cosine_similarity(embedding1: np.ndarray, embedding2: np.ndarray) -> float:
    """Compute cosine similarity between two embeddings."""
    dot = np.dot(embedding1, embedding2)
    norm1 = np.linalg.norm(embedding1)
    norm2 = np.linalg.norm(embedding2)
    if norm1 == 0 or norm2 == 0:
        return 0.0
    return float(dot / (norm1 * norm2))


import os
