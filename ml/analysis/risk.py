"""Rule-based investor risk classification and asset-allocation suggestions.

This is a transparent, heuristic model for demonstration. It is *not* a
substitute for a certified financial planner's advice. Inputs mirror the
supplied risk-profile fields; outputs are a category and a suggested allocation.
"""

from __future__ import annotations

from dataclasses import dataclass

CATEGORIES = ["Conservative", "Moderate", "Aggressive", "Very Aggressive"]

# Target equity allocation (in %) per category, with a non-equity split.
ALLOCATION_PRESETS = {
    "Conservative": {"equity": 30, "debt": 40, "gold": 15, "cash": 15},
    "Moderate": {"equity": 55, "debt": 30, "gold": 8, "cash": 7},
    "Aggressive": {"equity": 75, "debt": 15, "gold": 6, "cash": 4},
    "Very Aggressive": {"equity": 90, "debt": 6, "gold": 3, "cash": 1},
}


@dataclass
class RiskInputs:
    """Fields an investor can supply. All are optional; missing fields use neutral defaults."""

    investment_horizon_yrs: float | None = None
    capital_inr: float | None = None
    max_drawdown_pct: float | None = None
    expected_return_pct: float | None = None
    risk_appetite: str | None = None  # explicit label; overrides the heuristic when set


def _to_0_100(value: float | None, default: float) -> float:
    if value is None:
        return default
    return max(0.0, min(100.0, float(value)))


def classify_risk(inputs: RiskInputs) -> dict:
    """Score the inputs into one of four risk categories and suggest an allocation."""
    horizon = inputs.investment_horizon_yrs
    drawdown = inputs.max_drawdown_pct
    target_return = inputs.expected_return_pct

    # Each sub-score is 0..1; higher means more risk-tolerant.
    horizon_score = 0.0 if horizon is None else min(horizon, 30) / 30.0
    drawdown_score = 0.0 if drawdown is None else _to_0_100(drawdown, 50) / 100.0
    return_score = 0.0 if target_return is None else _to_0_100(target_return, 12) / 20.0

    provided = [s for s, present in (
        (horizon_score, horizon is not None),
        (drawdown_score, drawdown is not None),
        (return_score, target_return is not None),
    ) if present]
    composite = (sum(provided) / len(provided)) if provided else 0.5  # neutral when nothing supplied

    # Map the 0..1 composite onto the four categories.
    if composite < 0.25:
        category = "Conservative"
    elif composite < 0.5:
        category = "Moderate"
    elif composite < 0.75:
        category = "Aggressive"
    else:
        category = "Very Aggressive"

    if inputs.risk_appetite and inputs.risk_appetite.strip().title() in ALLOCATION_PRESETS:
        category = inputs.risk_appetite.strip().title()
        composite = _manual_score(category)

    allocation = dict(ALLOCATION_PRESETS[category])
    return {
        "category": category,
        "score": round(composite, 3),
        "scores": {
            "horizon": round(horizon_score, 3),
            "drawdown_tolerance": round(drawdown_score, 3),
            "target_return": round(return_score, 3),
        },
        "allocation_pct": allocation,
        "expected_return_range_pct": _expected_return_range(category),
        "max_drawdown_expectation_pct": _drawdown_expectation(category),
        "disclaimer": "Heuristic suggestion for demonstration; not financial advice.",
    }


def apply_constraints(allocation: dict, min_equity: float | None, max_equity: float | None) -> dict:
    """Clamp the equity sleeve to the investor's stated equity bounds.

    The supplied risk file's 110% upper bound is invalid; a sensible cap of 100%
    is applied. Rebalanced remainder is redistributed to debt.
    """
    result = dict(allocation)
    equity = result.get("equity", 0)
    lo = 0.0
    hi = 100.0
    if min_equity is not None:
        lo = max(lo, min(100.0, float(min_equity)))
    if max_equity is not None:
        hi = min(hi, max(lo, float(max_equity)))
    clamped = max(lo, min(hi, equity))
    delta = clamped - equity
    result["equity"] = round(clamped, 1)
    # Push the difference into the debt sleeve (most flexible non-equity bucket).
    result["debt"] = round(max(0.0, result.get("debt", 0) + delta), 1)
    total = sum(result.values())
    if total > 0:
        scale = 100.0 / total
        result = {k: round(v * scale, 1) for k, v in result.items()}
    result["equity_bounds"] = {"min_pct": lo, "max_pct": hi}
    result["bounds_applied"] = clamped != equity
    return result


def _manual_score(category: str) -> float:
    return {"Conservative": 0.125, "Moderate": 0.375, "Aggressive": 0.625, "Very Aggressive": 0.875}[category]


def _expected_return_range(category: str) -> list[float]:
    return {"Conservative": [4, 7], "Moderate": [7, 10], "Aggressive": [10, 14], "Very Aggressive": [14, 18]}[category]


def _drawdown_expectation(category: str) -> float:
    return {"Conservative": 8, "Moderate": 15, "Aggressive": 25, "Very Aggressive": 35}[category]


def risk_assessment_report(result: dict, constrained_allocation: dict) -> list[str]:
    """Plain-language insights for the UI."""
    cat = result["category"]
    notes = [
        f"Risk category: {cat} (composite score {result['score']}).",
        f"Suggested allocation — equity {constrained_allocation['equity']}%, "
        f"debt {constrained_allocation['debt']}%, gold {constrained_allocation['gold']}%, "
        f"cash {constrained_allocation['cash']}%.",
    ]
    if constrained_allocation.get("bounds_applied"):
        lo, hi = constrained_allocation["equity_bounds"]["min_pct"], constrained_allocation["equity_bounds"]["max_pct"]
        notes.append(f"Equity sleeve clamped to your {lo:g}–{hi:g}% equity bound.")
    notes.append(f"Typical target return for this profile: {result['expected_return_range_pct'][0]}–{result['expected_return_range_pct'][1]}% p.a.")
    notes.append("This is a heuristic, rule-based suggestion and not financial advice.")
    return notes
