# Interactive Retirement Investment Planning Dashboard

Streamlit application for personalized retirement scenario planning, deterministic projections, and Monte Carlo risk analysis. The app implements the experience described in `Interactive Retirement Investment Planning Dashboard.docx` and `retirement_dashboard_design.md`.

## Quick Start

```bash
pip install -r requirements.txt
streamlit run main.py
```

## Features

- Dynamic sidebar inputs for personal details, contributions, asset mix, economic assumptions, and simulation settings
- Deterministic accumulation/withdrawal engine with real-dollar outputs and KPI cards
- Monte Carlo engine with adjustable run count, percentile fan chart, and distribution histogram
- Configurable stress tests (market crash, inflation spike, longevity extension)
- Sensitivity analysis for contribution levels and retirement age
- Scenario templates and saved snapshot comparison table
- One-click Excel export of deterministic schedules and Monte Carlo statistics

## Usage Notes

- Launch the app with `streamlit run main.py` and build scenarios from the sidebar.
- Apply allocation presets or load example scenarios via the sidebar expanders.
- Use the **Run Deterministic Projection** / **Run Monte Carlo Simulation** buttons to refresh results after changing inputs.
- Save scenario snapshots from the *Scenario Comparison* tab to track alternatives.
- Export results from the *Summary* tab; files are generated in memory-only to respect privacy requirements.

For deeper architectural detail, formulas, and UX rationale, see `retirement_dashboard_design.md`.
