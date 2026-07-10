"""
AI Service — FastAPI Application
Port: 8007

Exposes: Copilot (chat + voice), Predictions (attrition), 
         Recommendations (promotion, skill-gap, ranking),
         Face recognition (register, verify, update)
"""
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from prometheus_fastapi_instrumentator import Instrumentator
import structlog

from routers import copilot, predictions, recommendations, face
from database import engine

logger = structlog.get_logger()
SERVICE_NAME = "ai-service"
SERVICE_VERSION = "1.0.0"


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting AI Service")
    # Pre-load models on startup
    from ml.model_loader import ModelLoader
    await ModelLoader.initialize()
    from face.milvus_client import MilvusClient
    await MilvusClient.initialize()
    yield
    await engine.dispose()
    logger.info("AI Service shutdown complete")


def create_app() -> FastAPI:
    app = FastAPI(
        title="AttendX AI Service",
        description="AI Copilot, Face Recognition, and ML Predictions for AttendX",
        version=SERVICE_VERSION,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=os.getenv("CORS_ORIGINS", "*").split(","),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # OpenTelemetry
    otlp_endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://jaeger:4317")
    provider = TracerProvider()
    provider.add_span_processor(
        BatchSpanProcessor(OTLPSpanExporter(endpoint=otlp_endpoint, insecure=True))
    )
    trace.set_tracer_provider(provider)
    FastAPIInstrumentor.instrument_app(app)

    # Prometheus
    Instrumentator().instrument(app).expose(app, endpoint="/metrics")

    # Routers
    app.include_router(copilot.router, prefix="/api/v1/copilot", tags=["Copilot"])
    app.include_router(predictions.router, prefix="/api/v1/predictions", tags=["Predictions"])
    app.include_router(recommendations.router, prefix="/api/v1/recommendations",
                       tags=["Recommendations"])
    app.include_router(face.router, prefix="/api/v1/face", tags=["Face Recognition"])

    @app.get("/health", tags=["Health"])
    async def health():
        from database import get_db_status
        from ml.model_loader import ModelLoader
        return {
            "success": True,
            "data": {
                "service": SERVICE_NAME,
                "status": "UP",
                "database": await get_db_status(),
                "models_loaded": ModelLoader.is_ready(),
            },
            "message": "AI Service is healthy",
            "errors": [],
        }

    return app


app = create_app()
