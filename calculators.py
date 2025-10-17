"""Deterministic projection engine for retirement planning calculations."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence

import pandas as pd

WITHDRAWAL_4P_RULE = "4% Rule"
WITHDRAWAL_DYNAMIC = "Dynamic (%)"
WITHDRAWAL_CUSTOM = "Custom Amount"


@dataclass
class AssetInput:
    """Represents a user-defined asset class input."""

    name: str
    allocation: float  # percentage (0-100)
    expected_return: float  # annual return (decimal)
    volatility: float = 0.0


@dataclass
class ProjectionInputs:
    """Container for deterministic projection inputs."""

    current_age: int
    retirement_age: int
    life_expectancy: int
    current_balance: float
    annual_contribution: float
    contribution_growth: float
    assets: List[AssetInput]
    annual_expenses: float
    withdrawal_strategy: str
    custom_withdrawal_rate: float
    social_security: float
    pension: float
    part_time_income: float
    inflation_rate: float
    fee_rate: float
    tax_rate: float


@dataclass
class ProjectionResult:
    """Structured result of the deterministic engine."""

    schedule: pd.DataFrame
    summary: Dict[str, object]


def calculate_weighted_return(assets: Iterable[AssetInput]) -> float:
    """Return the weighted average annual return from asset inputs."""

    total_return = 0.0
    for asset in assets:
        total_return += (asset.expected_return or 0.0) * (asset.allocation / 100)
    return total_return


def calculate_projection(
    inputs: ProjectionInputs,
    return_sequence: Optional[Sequence[float]] = None,
    inflation_sequence: Optional[Sequence[float]] = None,
) -> ProjectionResult:
    """Calculate year-by-year projection of balances and cash flows."""

    num_periods = max(inputs.life_expectancy - inputs.current_age + 1, 1)

    base_return = calculate_weighted_return(inputs.assets)
    return_rates: List[float] = list(return_sequence or [])
    if len(return_rates) < num_periods:
        return_rates.extend([base_return] * (num_periods - len(return_rates)))
    else:
        return_rates = return_rates[:num_periods]

    inflation_rates: List[float] = list(inflation_sequence or [])
    if len(inflation_rates) < num_periods:
        inflation_rates.extend([inputs.inflation_rate] * (num_periods - len(inflation_rates)))
    else:
        inflation_rates = inflation_rates[:num_periods]

    inflation_factors: List[float] = [1.0]
    for idx in range(1, num_periods):
        inflation_factors.append(inflation_factors[-1] * (1 + inflation_rates[idx - 1]))

    balance = inputs.current_balance
    contribution = inputs.annual_contribution
    schedule_rows: List[Dict[str, object]] = []
    depletion_age: Optional[int] = None
    first_retirement_row: Optional[Dict[str, object]] = None

    total_contributions = 0.0
    total_withdrawals = 0.0
    total_income = 0.0
    total_shortfall = 0.0

    for year_index in range(num_periods):
        age = inputs.current_age + year_index
        is_retired = age >= inputs.retirement_age
        inflation_factor = inflation_factors[year_index]
        annual_return = return_rates[year_index]

        contribution_amount = contribution if not is_retired else 0.0
        total_contributions += contribution_amount

        starting_balance = balance
        balance += contribution_amount

        fee_dollar = balance * inputs.fee_rate
        balance -= fee_dollar

        investment_gain = balance * annual_return

        tax_dollar = max(investment_gain, 0.0) * inputs.tax_rate
        net_investment_gain = investment_gain - tax_dollar
        balance += net_investment_gain

        social_security = inputs.social_security if is_retired else 0.0
        pension = inputs.pension if is_retired else 0.0
        part_time = inputs.part_time_income if is_retired else 0.0
        retirement_income = social_security + pension + part_time
        total_income += retirement_income

        expenses_nominal = inputs.annual_expenses * inflation_factor if is_retired else 0.0
        required_spending = max(expenses_nominal - retirement_income, 0.0)

        planned_withdrawal = _planned_withdrawal(
            strategy=inputs.withdrawal_strategy,
            balance=balance,
            custom_rate=inputs.custom_withdrawal_rate,
            fallback_amount=required_spending,
        )

        withdrawal = min(balance, max(required_spending, planned_withdrawal)) if is_retired else 0.0
        balance -= withdrawal
        total_withdrawals += withdrawal

        shortfall = max(required_spending - withdrawal, 0.0)
        total_shortfall += shortfall

        ending_balance = max(balance, 0.0)
        if balance <= 0 and depletion_age is None:
            depletion_age = age

        pv_balance = ending_balance / inflation_factor if inflation_factor else ending_balance
        pv_withdrawal = withdrawal / inflation_factor if inflation_factor else withdrawal
        pv_expenses = expenses_nominal / inflation_factor if inflation_factor else expenses_nominal

        row = {
            "Year": year_index,
            "Age": age,
            "Starting Balance": starting_balance,
            "Contribution": contribution_amount,
            "Investment Gain": investment_gain,
            "Fees": fee_dollar,
            "Taxes": tax_dollar,
            "Retirement Income": retirement_income,
            "Expenses": expenses_nominal,
            "Withdrawal": withdrawal,
            "Shortfall": shortfall,
            "Ending Balance": ending_balance,
            "PV_Balance": pv_balance,
            "PV_Withdrawal": pv_withdrawal,
            "PV_Expenses": pv_expenses,
        }

        schedule_rows.append(row)

        if is_retired and first_retirement_row is None:
            first_retirement_row = row.copy()

        if not is_retired:
            contribution *= 1 + inputs.contribution_growth

        balance = ending_balance

    schedule = pd.DataFrame(schedule_rows)

    final_balance = schedule.iloc[-1]["Ending Balance"] if not schedule.empty else 0.0
    final_balance_pv = schedule.iloc[-1]["PV_Balance"] if not schedule.empty else 0.0

    retirement_income_real = (
        first_retirement_row["PV_Withdrawal"] if first_retirement_row else 0.0
    )

    summary = {
        "final_balance": final_balance,
        "final_balance_pv": final_balance_pv,
        "total_contributions": total_contributions,
        "total_withdrawals": total_withdrawals,
        "total_income": total_income,
        "total_shortfall": total_shortfall,
        "retirement_income_real": retirement_income_real,
        "depletion_age": depletion_age,
        "success": depletion_age is None,
    }

    return ProjectionResult(schedule=schedule, summary=summary)


def _planned_withdrawal(strategy: str, balance: float, custom_rate: float, fallback_amount: float) -> float:
    """Determine withdrawal amount based on strategy selection."""

    if strategy == WITHDRAWAL_4P_RULE:
        return balance * 0.04
    if strategy == WITHDRAWAL_DYNAMIC:
        return balance * max(custom_rate, 0.0)
    if strategy == WITHDRAWAL_CUSTOM:
        return fallback_amount
    return fallback_amount
