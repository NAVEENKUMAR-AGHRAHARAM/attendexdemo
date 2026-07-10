import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator

from routers import notifications, templates
from kafka_consumer import start_consumer

SERVICE_NAME = "notification-service"

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Start kafka consumer in background
    consumer_task = asyncio.create_task(start_consumer())
    yield
    consumer_task.cancel()

def create_app() -> FastAPI:
    app = FastAPI(title="AttendX Notification Service", version="1.0.0", lifespan=lifespan)
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True,
                       allow_methods=["*"], allow_headers=["*"])
    Instrumentator().instrument(app).expose(app, endpoint="/metrics")

    app.include_router(notifications.router, prefix="/api/v1/notifications", tags=["Notifications"])
    app.include_router(templates.router, prefix="/api/v1/notifications/templates", tags=["Templates"])

    @app.get("/health")
    async def health():
        return {"success": True, "data": {"service": SERVICE_NAME, "status": "UP"}, "errors": []}

    return app

app = create_app()
