"""
MLflow-tracked training script for the attrition prediction model.
Run: python ml/attrition_trainer.py
"""
from __future__ import annotations

import json
import os
import tempfile
from typing import Dict, Tuple

import mlflow
import mlflow.pytorch
import numpy as np
import structlog
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset

from attrition_model import AttritionMLP

logger = structlog.get_logger()

MLFLOW_TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", "http://mlflow:5000")
EXPERIMENT_NAME = "attrition-prediction"
MODEL_NAME = "attendx-attrition-model"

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


def generate_synthetic_data(n_samples: int = 2000) -> Tuple[np.ndarray, np.ndarray]:
    """Generate synthetic data shaped like the production feature contract."""
    rng = np.random.default_rng(42)
    x = np.zeros((n_samples, len(FEATURE_COLUMNS)), dtype=np.float32)
    x[:, 0] = rng.beta(8, 2, n_samples)
    x[:, 1] = rng.poisson(3, n_samples).clip(0, 30)
    x[:, 2] = rng.beta(2, 5, n_samples)
    x[:, 3] = rng.normal(0.1, 0.35, n_samples).clip(-1, 1)
    x[:, 4] = rng.poisson(25, n_samples).clip(0, 120)
    x[:, 5] = rng.uniform(0, 72, n_samples)
    x[:, 6] = rng.poisson(0.4, n_samples).clip(0, 5)
    x[:, 7] = rng.poisson(0.2, n_samples).clip(0, 4)

    risk_scores = (
        (1 - x[:, 0]) * 0.20
        + (x[:, 1] / 30) * 0.12
        + x[:, 2] * 0.15
        + ((1 - x[:, 3]) / 2) * 0.18
        + (1 - x[:, 4] / 120) * 0.12
        + (x[:, 5] / 72) * 0.10
        + (x[:, 6] / 5) * 0.08
        + (x[:, 7] / 4) * 0.05
    )
    risk_scores += rng.normal(0, 0.05, n_samples)
    y = (risk_scores > 0.45).astype(np.float32)
    return x, y


def normalize_features(x: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    mean = x.mean(axis=0)
    std = x.std(axis=0) + 1e-8
    return (x - mean) / std, mean, std


def classification_metrics(y_true: np.ndarray, y_prob: np.ndarray) -> Dict[str, float]:
    y_pred = (y_prob >= 0.5).astype(np.float32)
    tp = float(((y_pred == 1) & (y_true == 1)).sum())
    tn = float(((y_pred == 0) & (y_true == 0)).sum())
    fp = float(((y_pred == 1) & (y_true == 0)).sum())
    fn = float(((y_pred == 0) & (y_true == 1)).sum())
    precision = tp / max(tp + fp, 1.0)
    recall = tp / max(tp + fn, 1.0)
    f1 = 2 * precision * recall / max(precision + recall, 1e-8)
    accuracy = (tp + tn) / max(tp + tn + fp + fn, 1.0)

    order = np.argsort(y_prob)
    ranks = np.empty_like(order, dtype=float)
    ranks[order] = np.arange(len(y_prob)) + 1
    positives = y_true == 1
    n_pos = positives.sum()
    n_neg = len(y_true) - n_pos
    roc_auc = float((ranks[positives].sum() - n_pos * (n_pos + 1) / 2) / max(n_pos * n_neg, 1))

    return {
        "accuracy": float(accuracy),
        "precision": float(precision),
        "recall": float(recall),
        "f1": float(f1),
        "roc_auc": roc_auc,
        "tp": tp,
        "tn": tn,
        "fp": fp,
        "fn": fn,
    }


def train():
    mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)
    mlflow.set_experiment(EXPERIMENT_NAME)

    x, y = generate_synthetic_data(n_samples=2000)
    split = int(0.8 * len(x))
    x_train, x_val = x[:split], x[split:]
    y_train, y_val = y[:split], y[split:]

    x_train_norm, mean, std = normalize_features(x_train)
    x_val_norm = (x_val - mean) / (std + 1e-8)

    with mlflow.start_run():
        hidden_dims = [64, 32, 16]
        learning_rate = 1e-3
        epochs = 50
        batch_size = 64

        mlflow.log_params(
            {
                "hidden_dims": str(hidden_dims),
                "learning_rate": learning_rate,
                "epochs": epochs,
                "batch_size": batch_size,
                "optimizer": "Adam",
                "loss": "BCELoss",
                "n_train": split,
                "n_val": len(x) - split,
                "features": FEATURE_COLUMNS,
            }
        )

        train_ds = TensorDataset(
            torch.tensor(x_train_norm, dtype=torch.float32),
            torch.tensor(y_train, dtype=torch.float32),
        )
        val_ds = TensorDataset(
            torch.tensor(x_val_norm, dtype=torch.float32),
            torch.tensor(y_val, dtype=torch.float32),
        )
        train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True)
        val_loader = DataLoader(val_ds, batch_size=batch_size)

        model = AttritionMLP(input_dim=len(FEATURE_COLUMNS), hidden_dims=hidden_dims)
        optimizer = torch.optim.Adam(model.parameters(), lr=learning_rate)
        criterion = nn.BCELoss()
        scheduler = torch.optim.lr_scheduler.StepLR(optimizer, step_size=20, gamma=0.5)

        best_val_loss = float("inf")
        best_path = os.path.join(tempfile.gettempdir(), "attendx_best_attrition.pt")
        for epoch in range(epochs):
            model.train()
            train_loss = 0.0
            for x_batch, y_batch in train_loader:
                optimizer.zero_grad()
                preds = model(x_batch)
                loss = criterion(preds, y_batch)
                loss.backward()
                optimizer.step()
                train_loss += loss.item()
            scheduler.step()

            model.eval()
            val_loss = 0.0
            with torch.no_grad():
                for x_batch, y_batch in val_loader:
                    preds = model(x_batch)
                    val_loss += criterion(preds, y_batch).item()

            avg_train_loss = train_loss / len(train_loader)
            avg_val_loss = val_loss / len(val_loader)
            mlflow.log_metrics({"train_loss": avg_train_loss, "val_loss": avg_val_loss}, step=epoch)

            if avg_val_loss < best_val_loss:
                best_val_loss = avg_val_loss
                torch.save(model.state_dict(), best_path)

            if (epoch + 1) % 10 == 0:
                logger.info("Attrition training epoch complete", epoch=epoch + 1, train_loss=avg_train_loss, val_loss=avg_val_loss)

        model.load_state_dict(torch.load(best_path))
        model.eval()
        with torch.no_grad():
            val_probs = model(torch.tensor(x_val_norm, dtype=torch.float32)).numpy()
        metrics = classification_metrics(y_val, val_probs)

        norm_params = {"mean": mean.tolist(), "std": std.tolist(), "features": FEATURE_COLUMNS}
        mlflow.log_dict(norm_params, "normalization_params.json")
        mlflow.log_metrics(metrics)
        mlflow.log_param("best_val_loss", best_val_loss)

        feature_importance = {
            name: float(abs(np.corrcoef(x_train[:, idx], y_train)[0, 1]))
            for idx, name in enumerate(FEATURE_COLUMNS)
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            confusion_path = os.path.join(tmpdir, "confusion_matrix.json")
            importance_path = os.path.join(tmpdir, "feature_importance.json")
            with open(confusion_path, "w", encoding="utf-8") as file:
                json.dump(
                    {
                        "true_positive": metrics["tp"],
                        "true_negative": metrics["tn"],
                        "false_positive": metrics["fp"],
                        "false_negative": metrics["fn"],
                    },
                    file,
                    indent=2,
                )
            with open(importance_path, "w", encoding="utf-8") as file:
                json.dump(feature_importance, file, indent=2)
            mlflow.log_artifact(confusion_path, artifact_path="evaluation")
            mlflow.log_artifact(importance_path, artifact_path="evaluation")

        mlflow.pytorch.log_model(
            model,
            artifact_path="model",
            registered_model_name=MODEL_NAME,
        )

        logger.info("Model training complete", best_val_loss=best_val_loss, **metrics)
        return model, norm_params


if __name__ == "__main__":
    structlog.configure(
        processors=[structlog.dev.ConsoleRenderer()],
        logger_factory=structlog.PrintLoggerFactory(),
    )
    train()
