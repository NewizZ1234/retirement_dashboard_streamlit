"""Simulation utilities for Monte Carlo analysis and stress testing."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Dict, List, Optional, Sequence

import numpy as np

from calculators import (
    ProjectionInputs,
    ProjectionResult,
    calculate_projection,
    calculate_weighted_return,
    WITHDRAWAL_4P_RULE,
    WITHDRAWAL_CUSTOM,
    WITHDRAWAL_DYNAMIC,
)


@dataclass
class SimulationInputs:
    """Parameter bundle for running Monte Carlo simulations."""

    projection_inputs: ProjectionInputs
    num_runs: int = 5000
    seed: Optional[int] = None


@dataclass
class MonteCarloResult:
    """Outputs from a Monte Carlo simulation run."""

    years: List[int]
    paths: np.ndarray
    percentiles: Dict[str, List[float]]
    stats: Dict[str, float]
    success_mask: np.ndarray
    withdrawals_real: List[float]


@dataclass
class StressTestParams:
    """Configuration for deterministic stress-test scenarios."""

    include_market_crash: bool = False
    crash_magnitude: float = 0.20  # e.g. 0.20 for -20%
    crash_year_offset: int = 0  # 0 = first retirement year
    include_inflation_spike: bool = False
    inflation_spike: float = 0.02  # add 2 percentage points
    inflation_spike_year_offset: int = 1
    extend_longevity_years: int = 0


def run_monte_carlo(inputs: SimulationInputs) -> MonteCarloResult:
    """Run Monte Carlo simulations over the projection horizon."""

    params = inputs.projection_inputs
    num_periods = max(params.life_expectancy - params.current_age + 1, 1)
    years = list(range(num_periods))

    rng = np.random.default_rng(inputs.seed)

    allocations = np.array([asset.allocation / 100 for asset in params.assets], dtype=float)
    means = np.array([asset.expected_return for asset in params.assets], dtype=float)
    vols = np.array([asset.volatility for asset in params.assets], dtype=float)

    if allocations.sum() <= 0:
        allocations = np.array([1.0])
        means = np.array([calculate_weighted_return(params.assets)])
        vols = np.array([0.0])
    else:
        allocations = allocations / allocations.sum()

    inflation_factors = [1.0]
    for _ in range(1, num_periods):
        inflation_factors.append(inflation_factors[-1] * (1 + params.inflation_rate))

    paths = np.zeros((inputs.num_runs, num_periods))
    success_mask = np.zeros(inputs.num_runs, dtype=bool)
    ending_balances = np.zeros(inputs.num_runs)
    withdrawals_real = np.zeros(inputs.num_runs)
    shortfalls_real = np.zeros(inputs.num_runs)

    for run_idx in range(inputs.num_runs):
        balance = params.current_balance
        contribution = params.annual_contribution
        path = np.zeros(num_periods)
        total_shortfall = 0.0
        retirement_withdrawal_real = 0.0
        retirement_logged = False

        for year_index in range(num_periods):
            age = params.current_age + year_index
            is_retired = age >= params.retirement_age
            inflation_factor = inflation_factors[year_index]

            contribution_amount = contribution if not is_retired else 0.0
            balance += contribution_amount

            if not is_retired:
                contribution *= 1 + params.contribution_growth

            balance *= 1 - params.fee_rate

            random_returns = rng.normal(loc=means, scale=vols)
            portfolio_return = float(np.dot(random_returns, allocations))

            investment_gain = balance * portfolio_return
            tax_dollar = max(investment_gain, 0.0) * params.tax_rate
            balance += investment_gain - tax_dollar

            social_security = params.social_security if is_retired else 0.0
            pension = params.pension if is_retired else 0.0
            part_time = params.part_time_income if is_retired else 0.0
            retirement_income = social_security + pension + part_time

            expenses_nominal = params.annual_expenses * inflation_factor if is_retired else 0.0
            required_spending = max(expenses_nominal - retirement_income, 0.0)

            planned_withdrawal = _planned_withdrawal(
                params.withdrawal_strategy,
                balance,
                params.custom_withdrawal_rate,
                required_spending,
            )

            withdrawal = min(balance, max(required_spending, planned_withdrawal)) if is_retired else 0.0
            balance -= withdrawal

            shortfall = max(required_spending - withdrawal, 0.0)
            total_shortfall += shortfall / inflation_factor if inflation_factor else shortfall

            if is_retired and not retirement_logged:
                retirement_withdrawal_real = withdrawal / inflation_factor if inflation_factor else withdrawal
                retirement_logged = True

            if balance <= 0:
                balance = 0.0

            path[year_index] = balance / inflation_factor if inflation_factor else balance

            if balance <= 0:
                path[year_index + 1 :] = 0.0
                break

        paths[run_idx] = path
        ending_balances[run_idx] = path[-1]
        withdrawals_real[run_idx] = retirement_withdrawal_real
        shortfalls_real[run_idx] = total_shortfall
        success_mask[run_idx] = balance > 0

    ending_balances = np.asarray(ending_balances)

    percentiles_array = {
        "p5": np.percentile(paths, 5, axis=0).tolist(),
        "p25": np.percentile(paths, 25, axis=0).tolist(),
        "p50": np.percentile(paths, 50, axis=0).tolist(),
        "p75": np.percentile(paths, 75, axis=0).tolist(),
        "p95": np.percentile(paths, 95, axis=0).tolist(),
    }

    stats = {
        "success_rate": float(success_mask.mean()),
        "median": float(np.median(ending_balances)),
        "percentile_5": float(np.percentile(ending_balances, 5)),
        "percentile_25": float(np.percentile(ending_balances, 25)),
        "percentile_75": float(np.percentile(ending_balances, 75)),
        "percentile_95": float(np.percentile(ending_balances, 95)),
        "mean": float(np.mean(ending_balances)),
        "std": float(np.std(ending_balances)),
        "min": float(np.min(ending_balances)),
        "max": float(np.max(ending_balances)),
        "average_shortfall": float(shortfalls_real.mean()),
        "median_retirement_income_real": float(np.median(withdrawals_real)),
    }

    return MonteCarloResult(
        years=years,
        paths=paths,
        percentiles=percentiles_array,
        stats=stats,
        success_mask=success_mask,
        withdrawals_real=withdrawals_real.tolist(),
    )


def run_stress_tests(inputs: ProjectionInputs, params: StressTestParams) -> Dict[str, ProjectionResult]:
    """Generate deterministic stress-test projections."""

    results: Dict[str, ProjectionResult] = {"base": calculate_projection(inputs)}

    num_periods = max(inputs.life_expectancy - inputs.current_age + 1, 1)
    base_return = calculate_weighted_return(inputs.assets)

    if params.include_market_crash:
        return_sequence = [base_return] * num_periods
        shock_index = max(inputs.retirement_age - inputs.current_age + params.crash_year_offset, 0)
        if shock_index < len(return_sequence):
            return_sequence[shock_index] = base_return - params.crash_magnitude
        results["market_crash"] = calculate_projection(inputs, return_sequence=return_sequence)

    if params.include_inflation_spike:
        inflation_sequence = [inputs.inflation_rate] * num_periods
        spike_index = max(inputs.retirement_age - inputs.current_age + params.inflation_spike_year_offset, 0)
        if spike_index < len(inflation_sequence):
            inflation_sequence[spike_index] = inputs.inflation_rate + params.inflation_spike
        results["inflation_spike"] = calculate_projection(inputs, inflation_sequence=inflation_sequence)

    if params.extend_longevity_years > 0:
        extended_inputs = replace(inputs, life_expectancy=inputs.life_expectancy + params.extend_longevity_years)
        results["longevity_extension"] = calculate_projection(extended_inputs)

    return results


def _planned_withdrawal(strategy: str, balance: float, custom_rate: float, fallback_amount: float) -> float:
    """Mirror withdrawal logic used in deterministic engine."""

    if strategy == WITHDRAWAL_4P_RULE:
        return balance * 0.04
    if strategy == WITHDRAWAL_DYNAMIC:
        return balance * max(custom_rate, 0.0)
    if strategy == WITHDRAWAL_CUSTOM:
        return fallback_amount
    return fallback_amount
