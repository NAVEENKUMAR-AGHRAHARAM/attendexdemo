"""
Attendance Service — FastAPI main
Port: 8002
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
from shared.kafka.producer import get_producer, stop_producer
from database import engine

SERVICE_NAME = "attendance-service"
SERVICE_VERSION = "1.0.0"


@asynccontextmanager
async def lifespan(app: FastAPI):
    await get_producer()
    yield
    await stop_producer()
    await engine.dispose()


def create_app() -> FastAPI:
    app = FastAPI(
        title="AttendX Attendance Service",
        version=SERVICE_VERSION,
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=os.getenv("CORS_ORIGINS", "*").split(","),
        allow_credentials=True, allow_methods=["*"], allow_headers=["*"],
    )
    otlp_endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://jaeger:4317")
    provider = TracerProvider()
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=otlp_endpoint, insecure=True)))
    trace.set_tracer_provider(provider)
    FastAPIInstrumentor.instrument_app(app)
    Instrumentator().instrument(app).expose(app, endpoint="/metrics")

    from routers import attendance, shifts, geofences, gps
    app.include_router(attendance.router, prefix="/api/v1/attendance", tags=["Attendance"])
    app.include_router(shifts.router, prefix="/api/v1/shifts", tags=["Shifts"])
    app.include_router(geofences.router, prefix="/api/v1/geofences", tags=["Geofences"])
    app.include_router(gps.router, prefix="/api/v1/gps", tags=["GPS"])

    @app.get("/health")
    async def health():
        from database import get_db_status
        return {"success": True, "data": {"service": SERVICE_NAME, "status": "UP",
                                           "database": await get_db_status()}, "errors": []}

    return app


app = create_app()
