"""Chronological train/val/test evaluation of a market-label classifier.

The target is the supplied ``recommended_action`` — a *historical* label.
The model task is therefore historical label classification only; nothing
here is a forecast of future market outcomes (see docs/architecture.md and
the data quality report for the label-leakage caveats).

Run with:  python -m ml.models.training
Artifacts: ml/models/artifacts/  (+ MLflow runs under ./mlruns)
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    log_loss,
    precision_recall_fscore_support,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SIGNALS_CSV = PROJECT_ROOT / "finsight_market_signals.csv"
ARTIFACT_DIR = PROJECT_ROOT / "ml" / "models" / "artifacts"
MLFLOW_DIR = PROJECT_ROOT / "mlruns"

NUMERIC_FEATURES = ["rsi_14", "pe_ratio", "volume", "open_close_move"]
CAT_FEATURES = ["macd_signal", "news_sentiment"]
TARGET = "recommended_action"
CLASSES = ["BUY", "HOLD", "SELL"]

TRAIN_RATIO, VAL_RATIO = 0.70, 0.15  # remaining 0.15 is the untouched test slice


def load_signals(path: Path = SIGNALS_CSV) -> pd.DataFrame:
    df = pd.read_csv(path)
    df["date"] = pd.to_datetime(df["date"])
    for col in NUMERIC_FEATURES[:-1]:  # open_close_move is derived below
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["open_close_move"] = df["close_price"] / df["open_price"] - 1
    return df.sort_values("date").reset_index(drop=True)


def chronological_split(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Split by *date groups* so same-day ticker rows always stay together."""
    by_date = {d: g for d, g in df.groupby(df["date"].dt.date)}
    dates = sorted(by_date)
    n = len(dates)
    i_train = int(round(TRAIN_RATIO * n))
    i_val = int(round((TRAIN_RATIO + VAL_RATIO) * n))
    cut1, cut2 = dates[i_train], dates[i_val]
    sel = {
        "train": [d for d in dates if d < cut1],
        "val": [d for d in dates if cut1 <= d < cut2],
        "test": [d for d in dates if d >= cut2],
    }
    frames: dict[str, pd.DataFrame] = {}
    for k, v in sel.items():
        if v:
            frames[k] = pd.concat([by_date[d] for d in v]).reset_index(drop=True)
        else:  # pragma: no cover - empty slice only happens with tiny inputs
            frames[k] = df.iloc[0:0].copy()
    return frames["train"], frames["val"], frames["test"]


def build_model() -> Pipeline:
    preprocessor = ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), NUMERIC_FEATURES),
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CAT_FEATURES),
        ]
    )
    return Pipeline(
        [
            ("prep", preprocessor),
            (
                "clf",
                LogisticRegression(max_iter=2000, C=1.0, solver="lbfgs"),
            ),
        ]
    )


def _feature_names(model: Pipeline) -> list[str]:
    prep = model.named_steps["prep"]
    names: list[str] = []
    for _, trans, cols in prep.transformers_:
        if trans == "drop":
            continue
        if isinstance(trans, OneHotEncoder):
            for col, cats in zip(cols, trans.categories_):
                names.extend(f"{col}_{str(c).replace(' ', '_')}" for c in cats)
        else:
            names.extend(cols)
    return names


def _metrics(y_true, y_pred, y_proba: np.ndarray | None = None) -> dict:
    out = {
        "accuracy": round(accuracy_score(y_true, y_pred), 4),
        "macro_f1": round(f1_score(y_true, y_pred, average="macro", zero_division=0), 4),
        "weighted_f1": round(f1_score(y_true, y_pred, average="weighted", zero_division=0), 4),
        "balanced_accuracy": round(balanced_accuracy_score(y_true, y_pred), 4),
    }
    if y_proba is not None:
        out["log_loss"] = round(log_loss(y_true, y_proba, labels=CLASSES), 4)
        p, r, f, support = precision_recall_fscore_support(y_true, y_pred, labels=CLASSES, zero_division=0)
        out["per_class"] = {
            c: {"precision": round(float(p[i]), 3), "recall": round(float(r[i]), 3),
                "f1": round(float(f[i]), 3), "support": int(support[i])}
            for i, c in enumerate(CLASSES)
        }
        cm = confusion_matrix(y_true, y_pred, labels=CLASSES)
        out["confusion_matrix"] = {"labels": CLASSES, "matrix": cm.tolist()}
    return out


def train() -> dict:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    df = load_signals()
    tr, va, te = chronological_split(df)
    logging.info("Split rows: train=%d val=%d test=%d (by date groups)", len(tr), len(va), len(te))

    model = build_model()
    model.fit(tr[NUMERIC_FEATURES + CAT_FEATURES], tr[TARGET])

    # Majority-class baseline (fitted on the training period only).
    majority_class = tr[TARGET].mode().iloc[0]
    baseline_pred = np.full(len(te), majority_class, dtype=object)

    results: dict = {
        "model": "logistic_regression",
        "target": TARGET,
        "classes": CLASSES,
        "features": NUMERIC_FEATURES + CAT_FEATURES,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "periods": {
            "train": [str(tr["date"].min().date()), str(tr["date"].max().date())],
            "val": [str(va["date"].min().date()), str(va["date"].max().date())],
            "test": [str(te["date"].min().date()), str(te["date"].max().date())],
        },
        "split_rows": {"train": len(tr), "val": len(va), "test": len(te)},
        "baseline": {"class": majority_class, "test_metrics": _metrics(te[TARGET], baseline_pred)},
    }

    y_val, y_test = va[TARGET], te[TARGET]
    X_val, X_test = va[NUMERIC_FEATURES + CAT_FEATURES], te[NUMERIC_FEATURES + CAT_FEATURES]
    results["val_metrics"] = _metrics(y_val, model.predict(X_val))
    proba = model.predict_proba(X_test)
    results["test_metrics"] = _metrics(y_test, model.predict(X_test), proba)

    # Feature importance: mean absolute multinomial coefficient per feature.
    coef = model.named_steps["clf"].coef_
    importance = np.abs(coef).mean(axis=0)
    feat_names = _feature_names(model)
    ranked = sorted(zip(feat_names, importance), key=lambda x: -x[1])
    results["feature_importance"] = [
        {"feature": n, "score": round(float(s), 4)} for n, s in ranked[:10]
    ]

    # Label-quality caveats (mandatory in the model card).
    results["label_quality"] = (
        "Target is the supplied historical recommendation label. "
        "The label may be encoded by the supplied indicators (potential leakage); "
        "this model must not be presented as forward-looking market prediction."
    )
    results["status"] = "experimental"

    # Persist artifacts.
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    model_path = ARTIFACT_DIR / "model.joblib"
    card_path = ARTIFACT_DIR / "model_card.json"
    joblib.dump(model, model_path)
    card_path.write_text(json.dumps(results, indent=2, default=str), encoding="utf-8")
    logging.info("Saved model %s and model card %s", model_path, card_path)

    results["mlflow"] = _log_mlflow(model, results, model_path, card_path)
    card_path.write_text(json.dumps(results, indent=2, default=str), encoding="utf-8")
    logging.info(
        "test macro_f1=%.3f accuracy=%.3f (baseline macro_f1=%.3f)",
        results["test_metrics"]["macro_f1"],
        results["test_metrics"]["accuracy"],
        results["baseline"]["test_metrics"]["macro_f1"],
    )
    return results


def _log_mlflow(model: Pipeline, card: dict, model_path: Path, card_path: Path) -> dict:
    """Optional MLflow tracking; never blocks training on failure."""
    try:
        import mlflow
        import mlflow.sklearn

        mlflow.set_tracking_uri(str(MLFLOW_DIR))
        mlflow.set_experiment("finsight-market-labels")
        with mlflow.start_run(run_name=f"market-labels-{card['trained_at'][:10]}") as run:
            mlflow.log_params({
                "model": "logistic_regression",
                "target": card["target"],
                "train_rows": str(card["split_rows"]["train"]),
                "features": ",".join(card["features"]),
            })
            for key in ("accuracy", "macro_f1", "weighted_f1", "balanced_accuracy", "log_loss"):
                if key in card["test_metrics"]:
                    mlflow.log_metric(f"test/{key}", card["test_metrics"][key])
            mlflow.sklearn.log_model(model, artifact_path="model")
            mlflow.log_artifact(str(card_path), artifact_path="model_card")
            return {"status": "logged", "run_id": run.info.run_id, "tracking_uri": str(MLFLOW_DIR)}
    except Exception as exc:  # pragma: no cover - MLflow is optional
        logging.warning("MLflow logging skipped: %s", exc)
        return {"status": "skipped", "reason": str(exc)}


if __name__ == "__main__":
    card = train()
    print(json.dumps(
        {k: card[k] for k in ("model", "test_metrics", "baseline", "feature_importance", "mlflow")},
        indent=2,
    ))
