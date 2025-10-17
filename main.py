#!/usr/bin/env python3
"""Streamlit application for the interactive retirement planning dashboard."""

from __future__ import annotations

import io
from dataclasses import asdict, replace
from typing import Dict, List, Optional, Sequence

import numpy as np
import pandas as pd
import streamlit as st

import config
from calculators import AssetInput, ProjectionInputs, ProjectionResult, calculate_projection
from simulations import (
    MonteCarloResult,
    SimulationInputs,
    StressTestParams,
    run_monte_carlo,
    run_stress_tests,
)
from utils import (
    ScenarioSnapshot,
    allocations_total,
    annualise_contribution,
    format_currency,
    format_percentage,
    validate_allocation_rows,
)
import visualizations as viz

CURRENCY_SYMBOLS = {
    "USD": "$",
    "EUR": "EUR",
    "GBP": "GBP",
    "CAD": "CAD",
    "AUD": "AUD",
    "THB": "THB",
}


# ---------------------------------------------------------------------------
# Session state helpers
# ---------------------------------------------------------------------------


def ensure_default(key: str, value) -> None:
    """Initialize a session state key if it is missing."""

    if key not in st.session_state:
        st.session_state[key] = value


def initialize_state() -> None:
    """Populate default session state entries on first load."""

    if "asset_rows" not in st.session_state:
        st.session_state["asset_rows"] = [
            {
                "name": asset.name,
                "allocation": asset.allocation,
                "return_pct": asset.expected_return * 100,
                "volatility_pct": asset.volatility * 100,
            }
            for asset in config.DEFAULT_ASSETS.values()
        ]

    st.session_state.setdefault("saved_scenarios", [])
    st.session_state.setdefault("projection_result", None)
    st.session_state.setdefault("projection_inputs", None)
    st.session_state.setdefault("monte_carlo_result", None)

    ensure_default("currency", config.DEFAULT_CURRENCY)
    ensure_default("current_age", 35)
    ensure_default("retirement_age", config.DEFAULT_RETIREMENT_AGE)
    ensure_default("life_expectancy", config.DEFAULT_LIFE_EXPECTANCY)
    ensure_default("current_balance", 100_000.0)
    ensure_default("contribution_amount", 1_500.0)
    ensure_default("contribution_frequency", "Monthly")
    ensure_default("contribution_growth_pct", config.DEFAULT_CONTRIBUTION_GROWTH * 100)
    ensure_default("annual_expenses", 60_000.0)
    ensure_default("withdrawal_strategy", config.WITHDRAWAL_STRATEGIES[0])
    ensure_default("withdrawal_rate_pct", config.DEFAULT_WITHDRAWAL_RATE * 100)
    ensure_default("social_security", 25_000.0)
    ensure_default("pension", 0.0)
    ensure_default("part_time_income", 0.0)
    ensure_default("inflation_rate_pct", config.DEFAULT_INFLATION * 100)
    ensure_default("fee_rate_pct", config.DEFAULT_INVESTMENT_FEE * 100)
    ensure_default("tax_rate_pct", config.DEFAULT_TAX_RATE * 100)
    ensure_default("simulation_runs", config.DEFAULT_MONTE_CARLO_RUNS)
    ensure_default("simulation_seed", 42)
    ensure_default("include_market_crash", False)
    ensure_default("market_crash_pct", 20.0)
    ensure_default("include_inflation_spike", False)
    ensure_default("inflation_spike_pct", 2.0)
    ensure_default("longevity_extension_years", 5)


def reset_state() -> None:
    """Reset session state to defaults and rerun the app."""

    keys_to_clear = [
        "asset_rows",
        "projection_result",
        "projection_inputs",
        "monte_carlo_result",
        "saved_scenarios",
    ]
    for key in keys_to_clear:
        if key in st.session_state:
            del st.session_state[key]
    initialize_state()
    st.rerun()


# ---------------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------------


def currency_symbol(code: str) -> str:
    """Return a display symbol for the provided currency code."""

    return CURRENCY_SYMBOLS.get(code.upper(), "$")


def clean_asset_rows(df: pd.DataFrame) -> List[Dict[str, float]]:
    """Sanitize editor output and drop empty rows."""

    cleaned: List[Dict[str, float]] = []
    for row in df.to_dict("records"):
        name = (row.get("name") or "").strip()
        if not name:
            continue
        cleaned.append(
            {
                "name": name,
                "allocation": float(row.get("allocation") or 0.0),
                "return_pct": float(row.get("return_pct") or 0.0),
                "volatility_pct": float(row.get("volatility_pct") or 0.0),
            }
        )
    return cleaned


def rows_to_asset_inputs(rows: Sequence[Dict[str, float]]) -> List[AssetInput]:
    """Convert cleaned asset rows to AssetInput dataclasses."""

    assets: List[AssetInput] = []
    for row in rows:
        assets.append(
            AssetInput(
                name=row["name"],
                allocation=row["allocation"],
                expected_return=row["return_pct"] / 100,
                volatility=row["volatility_pct"] / 100,
            )
        )
    return assets


def build_projection_inputs(bundle: Dict[str, Dict[str, float]], assets: List[AssetInput]) -> ProjectionInputs:
    """Construct ProjectionInputs from user selections."""

    personal = bundle["personal"]
    savings = bundle["savings"]
    expenses = bundle["expenses"]
    income = bundle["income"]
    assumptions = bundle["assumptions"]

    return ProjectionInputs(
        current_age=int(personal["current_age"]),
        retirement_age=int(personal["retirement_age"]),
        life_expectancy=int(personal["life_expectancy"]),
        current_balance=float(savings["current_balance"]),
        annual_contribution=float(savings["annual_contribution"]),
        contribution_growth=float(savings["contribution_growth"]),
        assets=assets,
        annual_expenses=float(expenses["annual_expenses"]),
        withdrawal_strategy=expenses["withdrawal_strategy"],
        custom_withdrawal_rate=float(expenses["withdrawal_rate"]),
        social_security=float(income["social_security"]),
        pension=float(income["pension"]),
        part_time_income=float(income["part_time"]),
        inflation_rate=float(assumptions["inflation_rate"]),
        fee_rate=float(assumptions["fee_rate"]),
        tax_rate=float(assumptions["tax_rate"]),
    )


def build_simulation_inputs(projection_inputs: ProjectionInputs, bundle: Dict[str, float]) -> SimulationInputs:
    """Assemble SimulationInputs for Monte Carlo runs."""

    num_runs = int(bundle["simulation_runs"])
    seed = int(bundle["simulation_seed"])
    return SimulationInputs(
        projection_inputs=projection_inputs,
        num_runs=num_runs,
        seed=seed if seed > 0 else None,
    )


def build_stress_params(options: Dict[str, float]) -> StressTestParams:
    """Create stress-test parameter object."""

    return StressTestParams(
        include_market_crash=options["include_market_crash"],
        crash_magnitude=float(options["market_crash_pct"]) / 100,
        include_inflation_spike=options["include_inflation_spike"],
        inflation_spike=float(options["inflation_spike_pct"]) / 100,
        extend_longevity_years=int(options["longevity_extension_years"]),
    )


def compute_contribution_sensitivity(inputs: ProjectionInputs) -> pd.DataFrame:
    """Generate deterministic sensitivity data for contribution levels."""

    factors = np.linspace(0.5, 1.5, 7)
    annuals = []
    ending_balances = []
    for factor in factors:
        trial_inputs = replace(inputs, annual_contribution=inputs.annual_contribution * factor)
        trial_result = calculate_projection(trial_inputs)
        annuals.append(trial_inputs.annual_contribution)
        ending_balances.append(trial_result.summary["final_balance_pv"])
    return pd.DataFrame({"Annual Contribution": annuals, "Final Balance (Real)": ending_balances})


def compute_retirement_age_sensitivity(inputs: ProjectionInputs) -> pd.DataFrame:
    """Evaluate effect of retirement age changes on final balance."""

    min_age = max(inputs.current_age + 1, inputs.retirement_age - 5)
    max_age = min(inputs.life_expectancy - 1, inputs.retirement_age + 5)
    ages = list(range(min_age, max_age + 1))
    balances = []
    for age in ages:
        trial_inputs = replace(inputs, retirement_age=age)
        trial_result = calculate_projection(trial_inputs)
        balances.append(trial_result.summary["final_balance_pv"])
    return pd.DataFrame({"Retirement Age": ages, "Final Balance (Real)": balances})


def build_export_workbook(
    projection: ProjectionResult,
    monte_carlo: Optional[MonteCarloResult],
) -> io.BytesIO:
    """Create an Excel workbook for download."""

    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="xlsxwriter") as writer:
        projection.schedule.to_excel(writer, index=False, sheet_name="Deterministic")
        pd.DataFrame([projection.summary]).to_excel(writer, index=False, sheet_name="Deterministic Summary")

        if monte_carlo is not None:
            percentiles_df = pd.DataFrame(monte_carlo.percentiles)
            percentiles_df.insert(0, "Year", monte_carlo.years)
            percentiles_df.to_excel(writer, index=False, sheet_name="Monte Carlo Percentiles")
            pd.DataFrame([monte_carlo.stats]).to_excel(writer, index=False, sheet_name="Monte Carlo Stats")

    buffer.seek(0)
    return buffer


def save_scenario_snapshot(
    name: str,
    projection_inputs: ProjectionInputs,
    projection: ProjectionResult,
    monte_carlo: Optional[MonteCarloResult],
) -> None:
    """Persist a scenario snapshot into session state for comparison."""

    snapshot = ScenarioSnapshot(
        name=name,
        inputs={"projection": asdict(projection_inputs)},
        deterministic_metrics=projection.summary,
        simulation_metrics=monte_carlo.stats if monte_carlo else {},
    )
    st.session_state["saved_scenarios"].append(snapshot)


def apply_allocation_preset(preset_name: str) -> None:
    """Apply an allocation preset from config to the asset editor."""

    preset = config.PRESET_ALLOCATIONS.get(preset_name)
    if not preset:
        return

    new_rows: List[Dict[str, float]] = []
    for asset_name, allocation in preset.items():
        defaults = config.DEFAULT_ASSETS.get(asset_name)
        if defaults is None:
            continue
        new_rows.append(
            {
                "name": defaults.name,
                "allocation": allocation,
                "return_pct": defaults.expected_return * 100,
                "volatility_pct": defaults.volatility * 100,
            }
        )

    st.session_state["asset_rows"] = new_rows
    st.rerun()


def load_template_into_state(template_name: str) -> None:
    """Load a scenario template from config into session state."""

    template = next((t for t in config.SCENARIO_TEMPLATES if t["name"] == template_name), None)
    if not template:
        return

    data = template["inputs"]
    personal = data["personal"]
    savings = data["savings"]
    expenses = data["expenses"]
    income = data["income"]
    assumptions = data["assumptions"]
    simulation = data.get("simulation", {})

    st.session_state["currency"] = personal.get("currency", config.DEFAULT_CURRENCY)
    st.session_state["current_age"] = personal.get("current_age", st.session_state["current_age"])
    st.session_state["retirement_age"] = personal.get("retirement_age", st.session_state["retirement_age"])
    st.session_state["life_expectancy"] = personal.get("life_expectancy", st.session_state["life_expectancy"])

    st.session_state["current_balance"] = savings.get("current_balance", st.session_state["current_balance"])
    frequency = savings.get("contribution_frequency", st.session_state["contribution_frequency"])
    st.session_state["contribution_frequency"] = frequency
    if frequency == "Monthly" and "monthly_contribution" in savings:
        st.session_state["contribution_amount"] = savings["monthly_contribution"]
    elif frequency == "Weekly" and "weekly_contribution" in savings:
        st.session_state["contribution_amount"] = savings["weekly_contribution"]
    else:
        st.session_state["contribution_amount"] = savings.get("annual_contribution", st.session_state["contribution_amount"])
        if frequency != "Annual":
            # convert annual amount to per-period if frequency differs
            divisor = {"Monthly": 12, "Weekly": 52}.get(frequency, 1)
            st.session_state["contribution_amount"] = st.session_state["contribution_amount"] / divisor if divisor else st.session_state["contribution_amount"]
    st.session_state["contribution_growth_pct"] = savings.get("contribution_growth", st.session_state["contribution_growth_pct"]) * 100

    st.session_state["annual_expenses"] = expenses.get("annual_expenses", st.session_state["annual_expenses"])
    st.session_state["withdrawal_strategy"] = expenses.get("withdrawal_strategy", st.session_state["withdrawal_strategy"])
    st.session_state["withdrawal_rate_pct"] = expenses.get("custom_withdrawal_rate", st.session_state["withdrawal_rate_pct"]) * 100

    st.session_state["social_security"] = income.get("social_security", st.session_state["social_security"])
    st.session_state["pension"] = income.get("pension", st.session_state["pension"])
    st.session_state["part_time_income"] = income.get("part_time", st.session_state["part_time_income"])

    st.session_state["inflation_rate_pct"] = assumptions.get("inflation_rate", st.session_state["inflation_rate_pct"]) * 100
    st.session_state["tax_rate_pct"] = assumptions.get("tax_rate", st.session_state["tax_rate_pct"]) * 100
    st.session_state["fee_rate_pct"] = assumptions.get("fee_rate", st.session_state["fee_rate_pct"]) * 100

    if simulation:
        st.session_state["simulation_runs"] = simulation.get("runs", st.session_state["simulation_runs"])

    new_rows = [
        {
            "name": asset["name"],
            "allocation": asset["allocation"],
            "return_pct": asset["return"] * 100,
            "volatility_pct": asset.get("volatility", 0.0) * 100,
        }
        for asset in data["assets"]
    ]
    st.session_state["asset_rows"] = new_rows

    st.rerun()


# ---------------------------------------------------------------------------
# Sidebar rendering
# ---------------------------------------------------------------------------


def render_sidebar() -> Dict[str, Dict[str, float]]:
    """Render sidebar controls and return structured input bundle."""

    sidebar = st.sidebar
    sidebar.title("Plan Inputs")

    with sidebar.expander("Example Scenarios", expanded=False):
        scenario_names = [template["name"] for template in config.SCENARIO_TEMPLATES]
        selection = st.selectbox("Load Template", options=["None"] + scenario_names, key="scenario_select")
        col1, col2 = st.columns(2)
        with col1:
            if st.button("Load", key="load_template_button") and selection != "None":
                load_template_into_state(selection)
        with col2:
            if st.button("Reset Inputs", key="reset_button"):
                reset_state()

    personal_box = sidebar.container()
    personal_box.subheader("Personal Information")
    currency = personal_box.selectbox("Currency", options=config.CURRENCIES, key="currency")
    current_age = personal_box.slider("Current Age", 20, 80, key="current_age")
    retirement_age = personal_box.slider("Retirement Age", 30, 90, key="retirement_age")
    life_expectancy = personal_box.slider("Life Expectancy", 70, 105, key="life_expectancy")

    savings_box = sidebar.container()
    savings_box.subheader("Savings & Contributions")
    current_balance = savings_box.number_input(
        "Current Retirement Savings",
        min_value=0.0,
        step=10_000.0,
        key="current_balance",
    )
    contribution_amount = savings_box.number_input(
        "Contribution Amount",
        min_value=0.0,
        step=100.0,
        key="contribution_amount",
    )
    contribution_frequency = savings_box.selectbox(
        "Contribution Frequency",
        options=config.CONTRIBUTION_FREQUENCIES,
        key="contribution_frequency",
    )
    contribution_growth_pct = savings_box.slider(
        "Contribution Growth (%)",
        0.0,
        5.0,
        step=0.1,
        key="contribution_growth_pct",
    )
    annual_contribution = annualise_contribution(contribution_amount, contribution_frequency)
    savings_box.caption(f"Annual equivalent: {format_currency(annual_contribution, currency_symbol(currency), 0)}")

    assets_box = sidebar.container()
    assets_box.subheader("Asset Allocation")
    preset_choice = assets_box.selectbox("Allocation Preset", options=["Custom"] + list(config.PRESET_ALLOCATIONS.keys()), key="allocation_preset")
    if preset_choice != "Custom" and assets_box.button("Apply Preset"):
        apply_allocation_preset(preset_choice)

    asset_df = pd.DataFrame(st.session_state["asset_rows"])
    edited_df = assets_box.data_editor(
        asset_df,
        num_rows="dynamic",
        use_container_width=True,
        key="asset_editor",
        column_config={
            "name": st.column_config.TextColumn("Asset", required=True),
            "allocation": st.column_config.NumberColumn("Allocation %", min_value=0, max_value=100, step=1),
            "return_pct": st.column_config.NumberColumn("Expected Return %", step=0.1),
            "volatility_pct": st.column_config.NumberColumn("Volatility %", step=0.1),
        },
    )
    cleaned_rows = clean_asset_rows(edited_df)
    st.session_state["asset_rows"] = cleaned_rows

    allocation_valid, alloc_diff = validate_allocation_rows(cleaned_rows)
    total_alloc = allocations_total(row["allocation"] for row in cleaned_rows)
    if not allocation_valid:
        assets_box.error(f"Allocations sum to {total_alloc:.1f}%. Adjust to reach 100%.")
    else:
        assets_box.caption(f"Total allocation: {total_alloc:.1f}%")

    expenses_box = sidebar.container()
    expenses_box.subheader("Retirement Spending")
    annual_expenses = expenses_box.number_input(
        "Annual Retirement Expenses",
        min_value=0.0,
        step=5_000.0,
        key="annual_expenses",
    )
    withdrawal_strategy = expenses_box.selectbox(
        "Withdrawal Strategy",
        options=config.WITHDRAWAL_STRATEGIES,
        key="withdrawal_strategy",
    )
    withdrawal_rate_pct = expenses_box.slider(
        "Withdrawal Rate (%)",
        1.0,
        10.0,
        step=0.25,
        key="withdrawal_rate_pct",
    )

    income_box = sidebar.container()
    income_box.subheader("Income in Retirement")
    social_security = income_box.number_input(
        "Annual Social Security",
        min_value=0.0,
        step=5_000.0,
        key="social_security",
    )
    pension = income_box.number_input(
        "Annual Pension",
        min_value=0.0,
        step=5_000.0,
        key="pension",
    )
    part_time_income = income_box.number_input(
        "Part-Time Income",
        min_value=0.0,
        step=2_500.0,
        key="part_time_income",
    )

    assumptions_box = sidebar.container()
    assumptions_box.subheader("Economic Assumptions")
    inflation_rate_pct = assumptions_box.slider(
        "Inflation Rate (%)",
        0.0,
        7.0,
        step=0.1,
        key="inflation_rate_pct",
    )
    fee_rate_pct = assumptions_box.slider(
        "Investment Fee (%)",
        0.0,
        2.0,
        step=0.05,
        key="fee_rate_pct",
    )
    tax_rate_pct = assumptions_box.slider(
        "Tax Rate on Gains (%)",
        0.0,
        40.0,
        step=1.0,
        key="tax_rate_pct",
    )

    simulation_box = sidebar.container()
    simulation_box.subheader("Simulation Settings")
    simulation_runs = simulation_box.slider(
        "Monte Carlo Simulations",
        min_value=1000,
        max_value=10000,
        step=1000,
        key="simulation_runs",
    )
    simulation_seed = simulation_box.number_input(
        "Random Seed (optional)",
        step=1,
        key="simulation_seed",
    )

    stress_box = sidebar.container()
    stress_box.subheader("Stress Tests")
    include_market_crash = stress_box.checkbox("Include Market Crash (-%)", key="include_market_crash")
    market_crash_pct = stress_box.slider(
        "Crash Magnitude (%)",
        5.0,
        40.0,
        step=1.0,
        key="market_crash_pct",
    )
    include_inflation_spike = stress_box.checkbox("Include Inflation Spike (+%)", key="include_inflation_spike")
    inflation_spike_pct = stress_box.slider(
        "Inflation Spike (%)",
        1.0,
        5.0,
        step=0.5,
        key="inflation_spike_pct",
    )
    longevity_extension_years = stress_box.slider(
        "Extend Longevity (years)",
        0,
        15,
        key="longevity_extension_years",
    )

    run_projection = sidebar.button("Run Deterministic Projection", type="primary")
    run_simulation = sidebar.button("Run Monte Carlo Simulation")

    bundle = {
        "personal": {
            "currency": currency,
            "current_age": current_age,
            "retirement_age": retirement_age,
            "life_expectancy": life_expectancy,
        },
        "savings": {
            "current_balance": current_balance,
            "annual_contribution": annual_contribution,
            "contribution_growth": contribution_growth_pct / 100,
        },
        "expenses": {
            "annual_expenses": annual_expenses,
            "withdrawal_strategy": withdrawal_strategy,
            "withdrawal_rate": withdrawal_rate_pct / 100,
        },
        "income": {
            "social_security": social_security,
            "pension": pension,
            "part_time": part_time_income,
        },
        "assumptions": {
            "inflation_rate": inflation_rate_pct / 100,
            "fee_rate": fee_rate_pct / 100,
            "tax_rate": tax_rate_pct / 100,
        },
        "simulation": {
            "simulation_runs": simulation_runs,
            "simulation_seed": simulation_seed,
        },
        "stress": {
            "include_market_crash": include_market_crash,
            "market_crash_pct": market_crash_pct,
            "include_inflation_spike": include_inflation_spike,
            "inflation_spike_pct": inflation_spike_pct,
            "longevity_extension_years": longevity_extension_years,
        },
        "actions": {
            "run_projection": run_projection,
            "run_simulation": run_simulation,
            "allocation_valid": allocation_valid,
        },
    }
    return bundle
# ---------------------------------------------------------------------------
# Main application layout
# ---------------------------------------------------------------------------


def main() -> None:
    st.set_page_config(
        page_title="Retirement Planning Dashboard",
        layout="wide",
        page_icon="$",
        initial_sidebar_state="expanded",
    )

    initialize_state()
    inputs_bundle = render_sidebar()

    currency = inputs_bundle["personal"]["currency"]
    currency_sym = currency_symbol(currency)

    assets = rows_to_asset_inputs(st.session_state["asset_rows"])
    if not assets:
        st.warning("Add at least one asset class to run projections.")
        return

    if not inputs_bundle["actions"]["allocation_valid"]:
        st.warning("Asset allocation must total 100% before running projections.")
        return

    projection_inputs = build_projection_inputs(inputs_bundle, assets)
    simulation_inputs = build_simulation_inputs(projection_inputs, inputs_bundle["simulation"])
    stress_params = build_stress_params(inputs_bundle["stress"])

    if inputs_bundle["actions"]["run_projection"] or st.session_state["projection_result"] is None:
        st.session_state["projection_inputs"] = projection_inputs
        st.session_state["projection_result"] = calculate_projection(projection_inputs)

    if inputs_bundle["actions"]["run_simulation"] or st.session_state["monte_carlo_result"] is None:
        st.session_state["monte_carlo_result"] = run_monte_carlo(simulation_inputs)

    projection_result: Optional[ProjectionResult] = st.session_state.get("projection_result")
    monte_carlo_result: Optional[MonteCarloResult] = st.session_state.get("monte_carlo_result")

    st.title("Interactive Retirement Investment Planning Dashboard")
    st.caption("Explore retirement outcomes with deterministic projections, Monte Carlo analysis, and stress tests.")

    if projection_result is None:
        st.info("Click 'Run Deterministic Projection' to generate outputs.")
        return

    tabs = st.tabs(
        [
            "Summary",
            "Deterministic Projection",
            "Monte Carlo",
            "Stress Tests",
            "Sensitivity",
            "Scenario Comparison",
        ]
    )

    # Summary Tab
    with tabs[0]:
        summary = projection_result.summary
        col1, col2, col3, col4 = st.columns(4)
        col1.metric(
            "Projected Monthly Income (Real)",
            format_currency(summary["retirement_income_real"] / 12, currency_sym, 0),
        )
        col2.metric(
            "Final Balance (Real)",
            format_currency(summary["final_balance_pv"], currency_sym, 0),
        )
        if monte_carlo_result:
            col3.metric(
                "Monte Carlo Success Rate",
                format_percentage(monte_carlo_result.stats["success_rate"]),
            )
        else:
            col3.metric("Monte Carlo Success Rate", "Run simulation")
        depletion = summary["depletion_age"] if summary["depletion_age"] else "Not depleted"
        col4.metric("Portfolio Depletion Age", depletion)

        growth_chart = viz.portfolio_growth_chart(
            projection_result.schedule,
            projection_inputs.retirement_age,
            currency_symbol=currency_sym,
        )
        st.plotly_chart(growth_chart, use_container_width=True, key="summary_growth_chart")

        export_buffer = build_export_workbook(projection_result, monte_carlo_result)
        st.download_button(
            "Download Results (Excel)",
            data=export_buffer,
            file_name="retirement_dashboard_results.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

    # Deterministic Tab
    with tabs[1]:
        st.subheader("Deterministic Projection Details")
        st.plotly_chart(
            viz.withdrawal_path_chart(projection_result.schedule, currency_sym),
            use_container_width=True,
            key="deterministic_withdrawals_chart",
        )
        st.dataframe(projection_result.schedule.round(2), use_container_width=True)

    # Monte Carlo Tab
    with tabs[2]:
        st.subheader("Monte Carlo Analysis")
        if monte_carlo_result is None:
            st.info("Run the Monte Carlo simulation from the sidebar to view probabilistic outcomes.")
        else:
            st.metric(
                "Success Rate",
                format_percentage(monte_carlo_result.stats["success_rate"]),
                help="Probability that the portfolio maintains a positive balance through the planning horizon.",
            )
            fan_chart = viz.monte_carlo_fan_chart(
                monte_carlo_result.years,
                monte_carlo_result.percentiles,
                sample_paths=monte_carlo_result.paths[:50],
                currency_symbol=currency_sym,
            )
            st.plotly_chart(fan_chart, use_container_width=True, key="monte_carlo_fan_chart")

            histogram = viz.ending_balance_histogram(
                monte_carlo_result.paths[:, -1],
                currency_symbol=currency_sym,
            )
            st.plotly_chart(histogram, use_container_width=True, key="monte_carlo_histogram")
            st.json(monte_carlo_result.stats)

    # Stress Tests Tab
    with tabs[3]:
        st.subheader("Stress Test Scenarios")
        if not any(
            [
                stress_params.include_market_crash,
                stress_params.include_inflation_spike,
                stress_params.extend_longevity_years > 0,
            ]
        ):
            st.info("Enable stress tests in the sidebar to evaluate shocks.")
        else:
            stress_results = run_stress_tests(projection_inputs, stress_params)
            labels = {
                "base": "Base Case",
                "market_crash": f"Market Crash (-{stress_params.crash_magnitude * 100:.0f}%)",
                "inflation_spike": f"Inflation Spike (+{stress_params.inflation_spike * 100:.0f}%)",
                "longevity_extension": f"Longevity Extension (+{stress_params.extend_longevity_years} years)",
            }
            for stress_key, result in stress_results.items():
                st.markdown(f"### {labels.get(stress_key, stress_key.title())}")
                st.plotly_chart(
                    viz.portfolio_growth_chart(result.schedule, projection_inputs.retirement_age, currency_sym),
                    use_container_width=True,
                    key=f"stress_chart_{stress_key}",
                )
                st.write(result.summary)

    # Sensitivity Tab
    with tabs[4]:
        st.subheader("Sensitivity Analysis")
        contributions_df = compute_contribution_sensitivity(projection_inputs)
        st.plotly_chart(
            viz.sensitivity_line_chart(
                contributions_df["Annual Contribution"],
                contributions_df["Final Balance (Real)"],
                x_label="Annual Contribution",
                y_label="Final Balance (Real)",
                title="Contribution vs. Final Balance",
            ),
            use_container_width=True,
            key="sensitivity_contribution_chart",
        )
        retirement_df = compute_retirement_age_sensitivity(projection_inputs)
        st.plotly_chart(
            viz.sensitivity_line_chart(
                retirement_df["Retirement Age"],
                retirement_df["Final Balance (Real)"],
                x_label="Retirement Age",
                y_label="Final Balance (Real)",
                title="Retirement Age vs. Final Balance",
            ),
            use_container_width=True,
            key="sensitivity_retirement_age_chart",
        )

    # Scenario Comparison Tab
    with tabs[5]:
        st.subheader("Scenario Comparison & Snapshots")
        snapshot_name = st.text_input(
            "Snapshot Name",
            value=f"Scenario {len(st.session_state['saved_scenarios']) + 1}",
        )
        if st.button("Save Current Scenario"):
            save_scenario_snapshot(snapshot_name, projection_inputs, projection_result, monte_carlo_result)
            st.success(f"Saved scenario '{snapshot_name}'.")

        if st.session_state["saved_scenarios"]:
            comparison_records = []
            for snap in st.session_state["saved_scenarios"]:
                comparison_records.append(
                    {
                        "Scenario": snap.name,
                        "Final Balance (Real)": snap.deterministic_metrics["final_balance_pv"],
                        "Monthly Income (Real)": snap.deterministic_metrics["retirement_income_real"] / 12,
                        "Monte Carlo Success": snap.simulation_metrics.get("success_rate"),
                    }
                )
            st.dataframe(pd.DataFrame(comparison_records), use_container_width=True)
        else:
            st.info("Save scenarios to compare them here.")


if __name__ == "__main__":
    main()
