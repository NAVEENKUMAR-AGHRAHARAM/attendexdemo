"""
Performance Service — FastAPI main (Port 8003)
"""
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator
from shared.kafka.producer import get_producer, stop_producer

SERVICE_NAME = "performance-service"


@asynccontextmanager
async def lifespan(app: FastAPI):
    await get_producer()
    yield
    await stop_producer()


def create_app() -> FastAPI:
    app = FastAPI(title="AttendX Performance Service", version="1.0.0", lifespan=lifespan)
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True,
                       allow_methods=["*"], allow_headers=["*"])
    Instrumentator().instrument(app).expose(app, endpoint="/metrics")

    from routers import goals, kpis, okrs, reviews, review_cycles, dashboard
    app.include_router(goals.router, prefix="/api/v1/goals", tags=["Goals"])
    app.include_router(kpis.router, prefix="/api/v1/kpis", tags=["KPIs"])
    app.include_router(okrs.router, prefix="/api/v1/okrs", tags=["OKRs"])
    app.include_router(reviews.router, prefix="/api/v1/reviews", tags=["Reviews"])
    app.include_router(review_cycles.router, prefix="/api/v1/review-cycles", tags=["Review Cycles"])
    app.include_router(dashboard.router, prefix="/api/v1/performance", tags=["Dashboard"])

    @app.get("/health")
    async def health():
        return {"success": True, "data": {"service": SERVICE_NAME, "status": "UP"}, "errors": []}

    return app


app = create_app()
