"""
Reporting Service — FastAPI main (Port 8008)
"""
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator

SERVICE_NAME = "reporting-service"

@asynccontextmanager
async def lifespan(app: FastAPI):
    yield

def create_app() -> FastAPI:
    app = FastAPI(title="AttendX Reporting Service", version="1.0.0", lifespan=lifespan)
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True,
                       allow_methods=["*"], allow_headers=["*"])
    Instrumentator().instrument(app).expose(app, endpoint="/metrics")

    from routers import reports, analytics, dashboards
    app.include_router(reports.router, prefix="/api/v1/reports", tags=["Reports"])
    app.include_router(analytics.router, prefix="/api/v1/analytics", tags=["Analytics"])
    app.include_router(dashboards.router, prefix="/api/v1/dashboards", tags=["Dashboards"])

    @app.get("/health")
    async def health():
        return {"success": True, "data": {"service": SERVICE_NAME, "status": "UP"}, "errors": []}

    return app

app = create_app()
