"""
Employee Service — FastAPI Application Entry Point
Port: 8001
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

from routers import employees, departments, designations, organizations, departments, designations, organizations
from shared.kafka.producer import get_producer, stop_producer
from database import engine, Base

logger = structlog.get_logger()

SERVICE_NAME = "employee-service"
SERVICE_VERSION = "1.0.0"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown lifecycle."""
    logger.info("Starting Employee Service", version=SERVICE_VERSION)
    # Initialize Kafka producer
    await get_producer()
    logger.info("Kafka producer initialized")
    yield
    # Cleanup
    await stop_producer()
    await engine.dispose()
    logger.info("Employee Service shutdown complete")


def create_app() -> FastAPI:
    app = FastAPI(
        title="AttendX Employee Service",
        description="Employee management microservice for AttendX Workforce Intelligence Platform",
        version=SERVICE_VERSION,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=os.getenv("CORS_ORIGINS", "*").split(","),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # OpenTelemetry tracing
    otlp_endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://jaeger:4317")
    provider = TracerProvider()
    provider.add_span_processor(
        BatchSpanProcessor(OTLPSpanExporter(endpoint=otlp_endpoint, insecure=True))
    )
    trace.set_tracer_provider(provider)
    FastAPIInstrumentor.instrument_app(app, tracer_provider=provider)

    # Prometheus metrics
    Instrumentator().instrument(app).expose(app, endpoint="/metrics")

    # Routers
    app.include_router(employees.router, prefix="/api/v1", tags=["Employees"])
    app.include_router(departments.router, prefix="/api/v1/departments", tags=["departments"])
    app.include_router(designations.router, prefix="/api/v1/designations", tags=["designations"])
    app.include_router(organizations.router, prefix="/api/v1/organizations", tags=["organizations"])

    @app.get("/health", tags=["Health"])
    async def health():
        from database import get_db_status
        return {
            "success": True,
            "data": {
                "service": SERVICE_NAME,
                "version": SERVICE_VERSION,
                "status": "UP",
                "database": await get_db_status(),
            },
            "message": "Service is healthy",
            "errors": [],
        }

    return app


app = create_app()
