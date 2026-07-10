"""
Small MLflow registry helper used by inference services.
"""
from __future__ import annotations

import os

import structlog

logger = structlog.get_logger()


class MLflowRegistry:
    def __init__(self, model_name: str):
        self.model_name = model_name
        self.tracking_uri = os.getenv("MLFLOW_TRACKING_URI", "http://mlflow:5000")

    def production_uri(self) -> str:
        return f"models:/{self.model_name}/Production"

    def model_version(self) -> str | None:
        try:
            import mlflow
            from mlflow.tracking import MlflowClient

            mlflow.set_tracking_uri(self.tracking_uri)
            client = MlflowClient(self.tracking_uri)
            versions = client.get_latest_versions(self.model_name, stages=["Production"])
            return versions[0].version if versions else None
        except Exception as exc:
            logger.warning("MLflow model version lookup failed", model=self.model_name, error=str(exc))
            return None

