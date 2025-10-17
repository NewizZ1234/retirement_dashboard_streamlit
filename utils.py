"""Utility helpers shared across the retirement dashboard."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List, Sequence, Tuple


def inflation_adjust(value: float, inflation_rate: float, years: int) -> float:
    """Convert a future value to present-day (real) terms."""

    if years <= 0:
        return value
    return value / ((1 + inflation_rate) ** years)


def future_value(value: float, inflation_rate: float, years: int) -> float:
    """Project a value forward with inflation."""

    if years <= 0:
        return value
    return value * ((1 + inflation_rate) ** years)


def format_currency(value: float, currency_symbol: str = "$", decimals: int = 0) -> str:
    """Format a numeric value as a currency string."""

    return f"{currency_symbol}{value:,.{decimals}f}"


def format_percentage(value: float, decimals: int = 1, multiply: bool = True) -> str:
    """Format a decimal value (e.g. 0.05) as a percentage string."""

    factor = 100 if multiply else 1
    return f"{value * factor:.{decimals}f}%"


def allocations_total(allocations: Iterable[float]) -> float:
    """Return sum of allocation values."""

    return float(sum(allocations))


def validate_allocation_rows(assets: Sequence[Dict[str, float]], tolerance: float = 1.0) -> Tuple[bool, float]:
    """Validate that asset allocation rows sum to ~100%.

    Returns a tuple of (is_valid, difference_from_100).
    """

    total = allocations_total(asset["allocation"] for asset in assets if "allocation" in asset)
    return abs(total - 100) <= tolerance, total - 100


def normalise_allocation_rows(assets: Sequence[Dict[str, float]]) -> List[Dict[str, float]]:
    """Return a new list of assets with allocations normalised to 100%."""

    total = allocations_total(asset.get("allocation", 0.0) for asset in assets)
    if total == 0:
        return [dict(asset, allocation=0.0) for asset in assets]
    return [dict(asset, allocation=(asset.get("allocation", 0.0) / total) * 100) for asset in assets]


def annualise_contribution(amount: float, frequency: str) -> float:
    """Convert a contribution amount to an annual figure based on frequency."""

    mapping = {
        "Annual": 1,
        "Monthly": 12,
        "Weekly": 52,
    }
    return amount * mapping.get(frequency, 1)


def monthly_from_annual(amount: float) -> float:
    """Utility to convert an annual number to monthly equivalent."""

    return amount / 12.0


@dataclass
class ScenarioSnapshot:
    """Container for storing a saved scenario comparison."""

    name: str
    inputs: Dict[str, object]
    deterministic_metrics: Dict[str, object]
    simulation_metrics: Dict[str, object]
