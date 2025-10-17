"""Plotly visualization helpers for the retirement dashboard."""

from __future__ import annotations

from typing import Dict, Iterable, Optional, Sequence

import numpy as np
import plotly.express as px
import plotly.graph_objects as go


def portfolio_growth_chart(
    schedule: pd.DataFrame,
    retirement_age: int,
    show_real: bool = True,
    currency_symbol: str = "$",
) -> go.Figure:
    """Plot portfolio balance over time with an optional retirement marker."""

    value_column = "PV_Balance" if show_real and "PV_Balance" in schedule else "Ending Balance"
    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=schedule["Age"],
            y=schedule[value_column],
            mode="lines+markers",
            name="Portfolio Balance",
            line=dict(color="#2E86AB", width=3),
            fill="tozeroy",
        )
    )

    fig.add_vline(
        x=retirement_age,
        line_dash="dash",
        line_color="#F39C12",
        annotation_text="Retirement",
        annotation_position="top left",
    )

    y_label = f"Balance ({'Real' if show_real else 'Nominal'} {currency_symbol})"

    fig.update_layout(
        title="Projected Portfolio Balance",
        xaxis_title="Age",
        yaxis_title=y_label,
        hovermode="x unified",
        template="plotly_white",
    )

    return fig


def withdrawal_path_chart(
    schedule: pd.DataFrame,
    currency_symbol: str = "$",
) -> go.Figure:
    """Plot annual withdrawals in real terms."""

    if "PV_Withdrawal" in schedule:
        y_series = schedule["PV_Withdrawal"]
        label = f"Annual Withdrawal (Real {currency_symbol})"
    else:
        y_series = schedule["Withdrawal"]
        label = f"Annual Withdrawal ({currency_symbol})"

    fig = px.bar(
        schedule,
        x="Age",
        y=y_series,
        title="Annual Retirement Withdrawals",
        labels={"Age": "Age", "y": label},
        color=y_series,
        color_continuous_scale="Blues",
    )
    fig.update_layout(coloraxis_showscale=False, template="plotly_white")
    fig.update_yaxes(title=label)
    return fig


def monte_carlo_fan_chart(
    years: Sequence[int],
    percentiles: Dict[str, Sequence[float]],
    sample_paths: Optional[np.ndarray] = None,
    currency_symbol: str = "$",
) -> go.Figure:
    """Visualise Monte Carlo percentile bands and sampled paths."""

    fig = go.Figure()

    if sample_paths is not None and sample_paths.size > 0:
        count = min(sample_paths.shape[0], 50)
        for idx in range(count):
            fig.add_trace(
                go.Scatter(
                    x=years,
                    y=sample_paths[idx],
                    mode="lines",
                    line=dict(color="rgba(46,134,171,0.2)", width=1),
                    showlegend=False,
                )
            )

    percentile_colors = {
        "p95": "rgba(46,134,171,0.1)",
        "p75": "rgba(46,134,171,0.2)",
        "p50": "rgba(46,134,171,0.4)",
        "p25": "rgba(231,76,60,0.2)",
        "p5": "rgba(231,76,60,0.1)",
    }

    ordered_keys = ["p95", "p75", "p50", "p25", "p5"]
    for key in ordered_keys:
        if key in percentiles:
            fig.add_trace(
                go.Scatter(
                    x=years,
                    y=percentiles[key],
                    mode="lines",
                    name=f"{key.upper()} band",
                    line=dict(color=percentile_colors[key], width=2),
                )
            )

    fig.update_layout(
        title="Monte Carlo Projection (Real Dollars)",
        xaxis_title="Years From Now",
        yaxis_title=f"Balance ({currency_symbol})",
        template="plotly_white",
        hovermode="x unified",
    )

    return fig


def ending_balance_histogram(
    ending_balances: Sequence[float],
    currency_symbol: str = "$",
) -> go.Figure:
    """Histogram of ending balances across simulations."""

    fig = px.histogram(
        x=ending_balances,
        nbins=40,
        title="Distribution of Ending Balances",
        color_discrete_sequence=["#2E86AB"],
    )
    fig.update_layout(
        xaxis_title=f"Ending Balance ({currency_symbol})",
        yaxis_title="Number of Simulations",
        template="plotly_white",
    )
    return fig


def asset_allocation_pie(assets: Iterable[Dict[str, float]]) -> go.Figure:
    """Pie chart for asset allocation percentages."""

    labels = [asset["name"] for asset in assets]
    values = [asset["allocation"] for asset in assets]

    fig = go.Figure(
        data=[
            go.Pie(
                labels=labels,
                values=values,
                hole=0.45,
                marker=dict(line=dict(color="#FFFFFF", width=1)),
            )
        ]
    )
    fig.update_layout(title="Asset Allocation", template="plotly_white")
    return fig


def sensitivity_line_chart(
    x_values: Sequence[float],
    y_values: Sequence[float],
    x_label: str,
    y_label: str,
    title: str,
) -> go.Figure:
    """Create a simple sensitivity line chart."""

    fig = go.Figure(
        data=[
            go.Scatter(
                x=x_values,
                y=y_values,
                mode="lines+markers",
                line=dict(color="#34495E", width=3),
                marker=dict(size=6),
            )
        ]
    )
    fig.update_layout(
        title=title,
        xaxis_title=x_label,
        yaxis_title=y_label,
        template="plotly_white",
    )
    return fig
