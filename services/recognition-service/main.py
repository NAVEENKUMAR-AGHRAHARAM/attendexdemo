"""
Recognition Service — FastAPI main (Port 8005)
"""
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator
from shared.kafka.producer import get_producer, stop_producer

SERVICE_NAME = "recognition-service"

@asynccontextmanager
async def lifespan(app: FastAPI):
    await get_producer()
    yield
    await stop_producer()

def create_app() -> FastAPI:
    app = FastAPI(title="AttendX Recognition Service", version="1.0.0", lifespan=lifespan)
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True,
                       allow_methods=["*"], allow_headers=["*"])
    Instrumentator().instrument(app).expose(app, endpoint="/metrics")

    from routers import recognitions, leaderboard, badges, categories
    app.include_router(recognitions.router, prefix="/api/v1/recognitions", tags=["Recognitions"])
    app.include_router(leaderboard.router, prefix="/api/v1/leaderboard", tags=["Leaderboard"])
    app.include_router(badges.router, prefix="/api/v1/badges", tags=["Badges"])
    app.include_router(categories.router, prefix="/api/v1/recognition-categories", tags=["Categories"])

    @app.get("/health")
    async def health():
        return {"success": True, "data": {"service": SERVICE_NAME, "status": "UP"}, "errors": []}

    return app

app = create_app()
