"""Configuration defaults and example scenarios for the dashboard."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Mapping


@dataclass(frozen=True)
class AssetPreset:
    """Static preset used for default asset rows and preset mixes."""

    name: str
    expected_return: float  # Annualised mean return (decimal form)
    volatility: float  # Annualised standard deviation (decimal form)
    allocation: int  # Percentage allocation out of 100


DEFAULT_ASSETS: Dict[str, AssetPreset] = {
    "Equities": AssetPreset("Equities", 0.07, 0.15, 60),
    "Bonds": AssetPreset("Bonds", 0.03, 0.05, 30),
    "Cash": AssetPreset("Cash", 0.01, 0.01, 10),
}

PRESET_ALLOCATIONS: Dict[str, Dict[str, int]] = {
    "Conservative": {"Equities": 25, "Bonds": 60, "Cash": 15},
    "Moderate": {"Equities": 50, "Bonds": 40, "Cash": 10},
    "Aggressive": {"Equities": 75, "Bonds": 20, "Cash": 5},
}

CONTRIBUTION_FREQUENCIES: List[str] = ["Annual", "Monthly", "Weekly"]
WITHDRAWAL_STRATEGIES: List[str] = ["4% Rule", "Dynamic (%)", "Custom Amount"]
CURRENCIES: List[str] = ["USD", "EUR", "GBP", "CAD", "AUD", "THB"]

DEFAULT_INFLATION = 0.03
DEFAULT_TAX_RATE = 0.20
DEFAULT_INVESTMENT_FEE = 0.005
DEFAULT_MONTE_CARLO_RUNS = 5000
DEFAULT_LIFE_EXPECTANCY = 90
DEFAULT_WITHDRAWAL_RATE = 0.04
DEFAULT_CONTRIBUTION_GROWTH = 0.02
DEFAULT_RETIREMENT_AGE = 65
DEFAULT_CURRENCY = "THB"


# Slider and input ranges for validation
SLIDER_LIMITS: Mapping[str, Dict[str, float]] = {
    "age": {"min": 20, "max": 80, "step": 1},
    "retirement_age": {"min": 30, "max": 90, "step": 1},
    "life_expectancy": {"min": 70, "max": 105, "step": 1},
    "inflation": {"min": 0.0, "max": 0.07, "step": 0.1},
    "fees": {"min": 0.0, "max": 0.03, "step": 0.1},
    "tax_rate": {"min": 0.0, "max": 0.5, "step": 0.05},
    "withdrawal_rate": {"min": 0.01, "max": 0.10, "step": 0.01},
    "simulation_runs": {"min": 1000, "max": 10000, "step": 500},
}


SCENARIO_TEMPLATES: List[Dict[str, object]] = [
    {
        "id": "conservative_early_retiree",
        "name": "Conservative Early Retiree",
        "description": "Teacher planning early retirement with conservative allocation.",
        "inputs": {
            "personal": {
                "current_age": 45,
                "retirement_age": 55,
                "life_expectancy": 90,
                "currency": "USD",
            },
            "savings": {
                "current_balance": 350_000,
                "annual_contribution": 15_000,
                "monthly_contribution": 1_250,
                "contribution_frequency": "Monthly",
                "contribution_growth": 0.01,
            },
            "assets": [
                {"name": "Equities", "allocation": 40, "return": 0.06, "volatility": 0.13},
                {"name": "Bonds", "allocation": 50, "return": 0.035, "volatility": 0.05},
                {"name": "Cash", "allocation": 10, "return": 0.01, "volatility": 0.01},
            ],
            "expenses": {
                "annual_expenses": 50_000,
                "withdrawal_strategy": "4% Rule",
                "custom_withdrawal_rate": 0.04,
            },
            "income": {
                "social_security": 28_000,
                "pension": 0,
                "part_time": 0,
            },
            "assumptions": {
                "inflation_rate": 0.03,
                "tax_rate": 0.15,
                "fee_rate": 0.005,
            },
            "simulation": {"runs": 4000},
        },
    },
    {
        "id": "moderate_balanced_plan",
        "name": "Moderate Balanced Plan",
        "description": "Software engineer with steady contributions and balanced allocation.",
        "inputs": {
            "personal": {
                "current_age": 35,
                "retirement_age": 65,
                "life_expectancy": 95,
                "currency": "USD",
            },
            "savings": {
                "current_balance": 250_000,
                "annual_contribution": 30_000,
                "monthly_contribution": 2_500,
                "contribution_frequency": "Monthly",
                "contribution_growth": 0.02,
            },
            "assets": [
                {"name": "Equities", "allocation": 65, "return": 0.07, "volatility": 0.16},
                {"name": "Bonds", "allocation": 30, "return": 0.035, "volatility": 0.06},
                {"name": "Cash", "allocation": 5, "return": 0.015, "volatility": 0.01},
            ],
            "expenses": {
                "annual_expenses": 75_000,
                "withdrawal_strategy": "Dynamic (%)",
                "custom_withdrawal_rate": 0.045,
            },
            "income": {
                "social_security": 35_000,
                "pension": 12_000,
                "part_time": 0,
            },
            "assumptions": {
                "inflation_rate": 0.03,
                "tax_rate": 0.22,
                "fee_rate": 0.004,
            },
            "simulation": {"runs": 5000},
        },
    },
    {
        "id": "aggressive_high_income",
        "name": "Aggressive High-Income Saver",
        "description": "Medical professional targeting late retirement with high savings rate.",
        "inputs": {
            "personal": {
                "current_age": 40,
                "retirement_age": 70,
                "life_expectancy": 92,
                "currency": "USD",
            },
            "savings": {
                "current_balance": 1_200_000,
                "annual_contribution": 65_000,
                "monthly_contribution": 5_416,
                "contribution_frequency": "Monthly",
                "contribution_growth": 0.025,
            },
            "assets": [
                {"name": "Equities", "allocation": 80, "return": 0.08, "volatility": 0.18},
                {"name": "Bonds", "allocation": 15, "return": 0.035, "volatility": 0.06},
                {"name": "Real Estate", "allocation": 5, "return": 0.055, "volatility": 0.12},
            ],
            "expenses": {
                "annual_expenses": 120_000,
                "withdrawal_strategy": "Dynamic (%)",
                "custom_withdrawal_rate": 0.045,
            },
            "income": {
                "social_security": 45_000,
                "pension": 0,
                "part_time": 10_000,
            },
            "assumptions": {
                "inflation_rate": 0.03,
                "tax_rate": 0.25,
                "fee_rate": 0.003,
            },
            "simulation": {"runs": 6000},
        },
    },
]
