"""
Production model loader facade.
"""
from __future__ import annotations

import os

import structlog

logger = structlog.get_logger()


class ModelLoader:
    _ready = False
    _models: dict[str, object] = {}

    @classmethod
    async def initialize(cls) -> None:
        """
        Initialize model handles.

        Production deployments should expose TorchServe handlers backed by
        MLflow model registry URIs such as models:/attendx-attrition-model/Production.
        Local development keeps deterministic fallback inference available.
        """
        cls._models["attrition"] = {
            "name": os.getenv("ATTRITION_MODEL_NAME", "attendx-attrition-model"),
            "source": "mlflow-registry-production",
            "torchserve_url": os.getenv("TORCHSERVE_URL", "http://torchserve:8080"),
        }
        cls._ready = True
        logger.info("AI model loader initialized", models=list(cls._models))

    @classmethod
    def is_ready(cls) -> bool:
        return cls._ready

    @classmethod
    def get(cls, name: str) -> object | None:
        return cls._models.get(name)
