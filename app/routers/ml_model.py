"""Machine-learning model endpoints: status, training, and prediction."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app import services
from ml.models.serving import PREDICT_INPUT_FIELDS, ModelNotTrainedError

router = APIRouter(prefix="/api", tags=["ml"])


@router.get("/model")
def model_status() -> dict:
    card = services.model_card()
    if card is None:
        return {
            "trained": False,
            "hint": "No trained model found. Call POST /api/model/train first.",
            "input_fields": PREDICT_INPUT_FIELDS,
        }
    return {
        "trained": True,
        "model": card.get("model"),
        "trained_at": card.get("trained_at"),
        "test_metrics": card.get("test_metrics"),
        "baseline": card.get("baseline"),
        "feature_importance": (card.get("feature_importance") or [])[:10],
        "label_quality": card.get("label_quality"),
        "status": card.get("status"),
        "input_fields": PREDICT_INPUT_FIELDS,
    }


@router.post("/model/train")
def train_model() -> dict:
    """Train (or retrain) the chronological market-label model.

    Blocks until training completes (the dataset is small) and returns the
    refreshed model card including test metrics, baselines and feature importance.
    """
    try:
        card = services.train_model()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Training failed: {exc}") from exc
    return {
        "trained": True,
        "model": card.get("model"),
        "trained_at": card.get("trained_at"),
        "split_rows": card.get("split_rows"),
        "test_metrics": card.get("test_metrics"),
        "baseline": card.get("baseline"),
        "val_metrics": card.get("val_metrics"),
        "feature_importance": (card.get("feature_importance") or [])[:10],
        "label_quality": card.get("label_quality"),
        "status": card.get("status"),
        "mlflow": card.get("mlflow"),
    }


@router.post("/predict")
def predict(features: dict) -> dict:
    """Classify one market-signal snapshot into BUY / HOLD / SELL with an explanation.

    Body: a JSON object using any of `input_fields` (see GET /api/model).
    Missing fields fall back to neutral defaults.
    """
    try:
        return services.predict(features)
    except ModelNotTrainedError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
