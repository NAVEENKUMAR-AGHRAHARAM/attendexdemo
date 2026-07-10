"""
Leave Service — FastAPI main (Port 8004)
"""
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator
from shared.kafka.producer import get_producer, stop_producer

SERVICE_NAME = "leave-service"


@asynccontextmanager
async def lifespan(app: FastAPI):
    await get_producer()
    yield
    await stop_producer()


def create_app() -> FastAPI:
    app = FastAPI(title="AttendX Leave Service", version="1.0.0", lifespan=lifespan)
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True,
                       allow_methods=["*"], allow_headers=["*"])
    Instrumentator().instrument(app).expose(app, endpoint="/metrics")

    from routers import leaves, leave_types, balances, calendar
    app.include_router(leaves.router, prefix="/api/v1/leaves", tags=["Leave Requests"])
    app.include_router(leave_types.router, prefix="/api/v1/leave-types", tags=["Leave Types"])
    app.include_router(balances.router, prefix="/api/v1/leave-balances", tags=["Leave Balances"])
    app.include_router(calendar.router, prefix="/api/v1/holidays", tags=["Holidays"])

    @app.get("/health")
    async def health():
        return {"success": True, "data": {"service": SERVICE_NAME, "status": "UP"}, "errors": []}

    return app


app = create_app()
