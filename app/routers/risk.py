"""Risk assessment and asset-allocation endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app import services
from ml.analysis.risk import (
    CATEGORIES,
    RiskInputs,
    apply_constraints,
    classify_risk,
    risk_assessment_report,
)

router = APIRouter(prefix="/api", tags=["risk"])


class RiskRequest(RiskInputs):
    """Request body for the risk assessment. All fields optional."""

    min_equity_pct: float | None = None
    max_equity_pct: float | None = None


@router.get("/risk/categories")
def list_categories() -> dict:
    return {
        "categories": CATEGORIES,
        "note": "Rule-based classification; not financial advice.",
    }


@router.post("/risk/assess")
def assess_risk(body: RiskRequest) -> dict:
    """Classify an investor profile and return a suggested asset allocation.

    Optionally pass `min_equity_pct` / `max_equity_pct` to clamp the equity
    sleeve to the investor's stated bounds (e.g. a risk-profile row).
    """
    base = classify_risk(RiskInputs(
        investment_horizon_yrs=body.investment_horizon_yrs,
        capital_inr=body.capital_inr,
        max_drawdown_pct=body.max_drawdown_pct,
        expected_return_pct=body.expected_return_pct,
        risk_appetite=body.risk_appetite,
    ))
    allocation = apply_constraints(base["allocation_pct"], body.min_equity_pct, body.max_equity_pct)
    insights = risk_assessment_report(base, allocation)
    return {
        **base,
        "allocation_pct": allocation,
        "insights": insights,
    }


@router.get("/risk/profiles")
def list_profiles() -> list[dict]:
    """The supplied example investor profiles (raw, flagged rows retained)."""
    try:
        frame = services.risk_profiles()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return frame.to_dict(orient="records")
