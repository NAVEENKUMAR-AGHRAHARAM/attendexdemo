"""
TorchServe handler that loads the Production attrition model from MLflow.
"""
from __future__ import annotations

import json
import os

import mlflow
import numpy as np
import torch
from ts.torch_handler.base_handler import BaseHandler


FEATURE_COLUMNS = [
    "attendance_rate",
    "late_checkins",
    "leave_utilization",
    "performance_trend",
    "recognition_points",
    "months_since_promotion",
    "manager_changes",
    "department_transfers",
]


class AttritionMLflowHandler(BaseHandler):
    def initialize(self, context):
        self.context = context
        self.initialized = False
        mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", "http://mlflow:5000"))
        model_name = os.getenv("ATTRITION_MODEL_NAME", "attendx-attrition-model")
        self.model = mlflow.pytorch.load_model(f"models:/{model_name}/Production")
        self.model.eval()
        self.initialized = True

    def preprocess(self, data):
        rows = []
        for item in data:
            body = item.get("body") or item.get("data")
            if isinstance(body, (bytes, bytearray)):
                body = json.loads(body.decode("utf-8"))
            rows.append([float(body.get(column, 0.0)) for column in FEATURE_COLUMNS])
        return torch.tensor(np.array(rows, dtype=np.float32))

    def inference(self, data, *args, **kwargs):
        with torch.no_grad():
            return self.model(data).detach().cpu().numpy()

    def postprocess(self, data):
        return [{"risk_score": float(score)} for score in data.reshape(-1)]
