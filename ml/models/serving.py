"""Load trained model artifacts and produce predictions with explanations.

Explanations are deterministic rules combined with the model's top features —
transparent, not post-hoc neural-network reasoning.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ARTIFACT_DIR = PROJECT_ROOT / "ml" / "models" / "artifacts"
MODEL_PATH = ARTIFACT_DIR / "model.joblib"
CARD_PATH = ARTIFACT_DIR / "model_card.json"

# Feature input contract for POST /api/predict
PREDICT_INPUT_FIELDS = [
    "rsi_14", "pe_ratio", "volume", "open_close_move",
    "macd_signal", "news_sentiment",
]


class ModelNotTrainedError(RuntimeError):
    def __init__(self) -> None:
        super().__init__(
            "No trained model found. Run POST /api/model/train first."
        )


@lru_cache
def load_model() -> "pd.io":
    if not MODEL_PATH.is_file():
        raise ModelNotTrainedError()
    return joblib.load(MODEL_PATH)


def model_card() -> dict | None:
    if not CARD_PATH.is_file():
        return None
    return json.loads(CARD_PATH.read_text(encoding="utf-8"))


def reset_cache() -> None:
    load_model.cache_clear()


def predict(features: dict) -> dict:
    """Classify one market-signal snapshot. Returns label, probabilities, explanation."""
    model = load_model()
    card = model_card() or {}
    row = pd.DataFrame([features])
    for col in ("rsi_14", "pe_ratio", "volume"):
        row[col] = pd.to_numeric(row[col], errors="coerce").fillna(0.0)
    row["open_close_move"] = pd.to_numeric(row.get("open_close_move", [0.0]), errors="coerce").fillna(0.0)
    row["macd_signal"] = row.get("macd_signal", ["Hold"]).astype(str)
    row["news_sentiment"] = row.get("news_sentiment", ["Neutral"]).astype(str)

    cols = [f for f in PREDICT_INPUT_FIELDS]
    for c in cols:
        if c not in row.columns:
            row[c] = ["Neutral"] if c == "news_sentiment" else ["Hold"] if c == "macd_signal" else 0.0

    X = row[cols]
    proba = model.predict_proba(X)[0]
    classes = list(model.classes_)
    prediction = classes[int(proba.argmax())]
    probabilities = {c: round(float(p), 3) for c, p in zip(classes, proba)}

    top_features = [f["feature"] for f in (card.get("feature_importance") or [])[:3]]
    return {
        "prediction": prediction,
        "probabilities": probabilities,
        "inputs": features,
        "top_model_features": top_features,
        "explanation": explain(features, prediction, probabilities, card),
        "disclaimer": card.get(
            "label_quality",
            "Historical label classification only; not a forecast of future outcomes.",
        ),
    }


def explain(features: dict, prediction: str, probabilities: dict, card: dict) -> list[str]:
    """Human-readable insight lines for the dashboard."""
    lines: list[str] = []
    rsi = features.get("rsi_14")
    sentiment = str(features.get("news_sentiment", ""))
    macd = str(features.get("macd_signal", ""))
    pe = features.get("pe_ratio")
    move = features.get("open_close_move")

    if rsi is not None:
        try:
            rsi_f = float(rsi)
            if rsi_f >= 70:
                lines.append(f"RSI-14 is {rsi_f:g} — overbought territory (≥70).")
            elif rsi_f <= 30:
                lines.append(f"RSI-14 is {rsi_f:g} — oversold territory (≤30).")
            else:
                lines.append(f"RSI-14 is {rsi_f:g} — neutral band.")
        except (TypeError, ValueError):
            pass
    if macd:
        lines.append(f"MACD signal read: {macd}.")
    if sentiment:
        lines.append(f"News sentiment: {sentiment}." + (
            " Negative sentiment weighs on the bullish case." if sentiment.lower() == "negative" else ""
        ))
    if pe is not None:
        try:
            pe_f = float(pe)
            if pe_f >= 30:
                lines.append(f"P/E of {pe_f:g} is above the 30 threshold commonly read as richly valued.")
            elif 0 < pe_f <= 15:
                lines.append(f"P/E of {pe_f:g} is below the 15 threshold commonly read as cheaply valued.")
        except (TypeError, ValueError):
            pass
    if move is not None:
        try:
            m = float(move)
            if abs(m) > 0.30:
                lines.append(f"Intraday open-to-close move of {m:+.1%} exceeds the 30% review threshold in the quality report.")
        except (TypeError, ValueError):
            pass

    top = card.get("feature_importance") or []
    if top:
        lines.append("Most influential model features: " + ", ".join(t["feature"] for t in top[:3]) + ".")
    lines.append(
        f"Model call: {prediction} ({probabilities.get(prediction, 0):.0%} probability). "
        "This classifies the supplied historical label; it is not a future-outcome forecast."
    )
    return lines
