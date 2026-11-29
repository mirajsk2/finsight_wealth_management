"""Shared access to pipeline data and model artifacts for the API layer.

Data is read from the pipeline's validated outputs when present, falling back
to the immutable root source CSVs, so the API works before or after a
pipeline run. Frames are cached in memory (they are small and immutable).
"""

from __future__ import annotations

import logging
from functools import lru_cache
from pathlib import Path

import pandas as pd

from app.config import PROJECT_ROOT

logger = logging.getLogger("finsight.services")

VALIDATED = PROJECT_ROOT / "data" / "validated"
SOURCE_FILES = {
    "market_signals": "finsight_market_signals.csv",
    "portfolio_prices": "finsight_portfolio_data.csv",
    "risk_profiles": "finsight_risk_profiles (1).csv",
}


def _read(name: str) -> pd.DataFrame:
    validated = VALIDATED / f"{name}.csv"
    source = PROJECT_ROOT / SOURCE_FILES[name]
    path = validated if validated.is_file() else source
    if not path.is_file():
        raise FileNotFoundError(f"No data available for '{name}'; run the pipeline first.")
    frame = pd.read_csv(path)
    if "date" in frame.columns:
        frame["date"] = pd.to_datetime(frame["date"])
    return frame


@lru_cache
def market_signals() -> pd.DataFrame:
    return _read("market_signals")


@lru_cache
def portfolio_prices() -> pd.DataFrame:
    return _read("portfolio_prices")


@lru_cache
def risk_profiles() -> pd.DataFrame:
    return _read("risk_profiles")


def reload_data() -> None:
    market_signals.cache_clear()
    portfolio_prices.cache_clear()
    risk_profiles.cache_clear()


def train_model() -> dict:
    """Run the chronological model training and refresh serving caches."""
    import ml.models.serving as serving
    from ml.models.training import train

    card = train()
    serving.reset_cache()
    return card


def model_card() -> dict | None:
    import ml.models.serving as serving

    return serving.model_card()


def predict(features: dict) -> dict:
    import ml.models.serving as serving

    return serving.predict(features)
