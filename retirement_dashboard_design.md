# Interactive Retirement Investment Planning Dashboard
## Application Design Plan

### Document Version
**Version:** 1.0  
**Date:** October 2025  
**Technology Stack:** Python 3.x, Streamlit, NumPy, Pandas, Plotly, Scipy

---

## 1. Executive Summary

This design plan outlines the development of an **Interactive Retirement Investment Planning Dashboard** built with Streamlit. The application enables individual investors to model personalized retirement scenarios through interactive inputs and immediately visualizes outcomes using real-time calculations and Monte Carlo simulations. Users can perform "what-if" analysis, stress-test retirement plans, and export results without any data persistence on the server.

**Key Objectives:**
- Empower users with intuitive retirement planning tools
- Provide probabilistic outcomes (not just point estimates)
- Enable real-time scenario analysis and comparison
- Maintain complete user privacy (no server-side data storage)
- Display results in inflation-adjusted terms (today's dollars)

---

## 2. Application Architecture

### 2.1 Technology Stack

| Component | Technology | Purpose |
|-----------|-----------|---------|
| Frontend Framework | Streamlit | Interactive UI with widgets, real-time updates |
| Computation | NumPy, SciPy | Fast numerical calculations and simulations |
| Data Handling | Pandas | DataFrame management, data transformations |
| Visualization | Plotly, Streamlit Charts | Interactive and static charts |
| Export | Pandas, XlsxWriter | Excel and CSV output generation |
| Session Management | Streamlit Session State | In-memory data persistence per session |

### 2.2 Application Structure

```
retirement-dashboard/
├── main.py                 # Main Streamlit app entry point
├── calculators.py          # Core financial calculations
├── simulations.py          # Monte Carlo and scenario simulations
├── visualizations.py       # Chart and visualization functions
├── utils.py               # Helper functions (inflation adjustment, etc.)
├── config.py              # Default parameters and constants
└── requirements.txt       # Python dependencies
```

### 2.3 Data Flow Architecture

```
User Input (Sidebar)
    ↓
[Sliders, Number Inputs, Selectboxes]
    ↓
Session State Storage
    ↓
Financial Calculations Module
    ↓
[Deterministic Projection OR Monte Carlo Simulation]
    ↓
Results DataFrame
    ↓
Session State (for export)
    ↓
Visualization & Display
    ↓
[Charts, Tables, Metrics, Export Button]
```

---

## 3. Core Features

### 3.1 Feature Categories

#### A. Input Management
- **Personal Information Panel**
  - Current age (slider: 20-80 years)
  - Retirement age (slider: 30-90 years)
  - Life expectancy (slider: 70-100 years)
  
- **Savings Information**
  - Current retirement savings (number input: $0 to $10M)
  - Annual contribution amount (number input or percentage of salary)
  - Monthly contribution (alternative input method)
  - Contribution frequency selection (annual, monthly, weekly)

- **Asset Allocation & Returns**
  - Custom investment items (dynamic list):
    - Asset class name (e.g., "Equities", "Bonds", "Cash", "Real Estate")
    - Allocation percentage (must sum to 100%)
    - Expected annual return % (with preset defaults: equities 7%, bonds 3%, cash 1%)
    - Volatility/Standard deviation % (for Monte Carlo)
  - Add/Remove asset class buttons
  - Quick preset buttons (Conservative, Moderate, Aggressive allocations)

- **Expense & Income Parameters**
  - Annual retirement expenses (number input)
  - Social Security annual income (number input with toggle)
  - Pension income (number input with toggle)
  - Part-time retirement income (number input with toggle)
  - Withdrawal rate strategy selector (4% rule, custom %, dynamic withdrawal)

- **Economic Assumptions**
  - Annual inflation rate (slider: 1%-5%, default 3%)
  - Investment fees/costs (slider: 0%-2%, default 0.5%)
  - Tax rate on investment gains (slider: 0%-40%, default 20%)

#### B. Calculation Engine
- **Deterministic Projection**
  - Simple year-by-year compound growth calculations
  - Formula: `Balance_Year_N = (Balance_Year_N-1 + Contributions) × (1 + r - fees)`
  - Inflation adjustment: Convert all values to today's dollars using CPI
  - Output: Projected balance over time, annual income, final corpus

- **Monte Carlo Simulation**
  - Number of simulation runs: 5,000 (user adjustable)
  - Random return generation:
    - Normal distribution sampling based on mean return and volatility
    - Incorporates sequence-of-returns risk
  - Output per run: Portfolio balance trajectory, success/failure status
  - Summary statistics: Median outcome, 5th/25th/75th/95th percentiles, success rate

- **Scenario Analysis & Stress Testing**
  - Market crash scenarios (e.g., -20% first year, -30% shock in year X)
  - Inflation spike scenarios (spike to 5%, 7%, etc.)
  - Longevity scenarios (variable retirement duration)
  - Income reduction scenarios (Social Security cut, job loss)
  - One-click preset stress test scenarios

#### C. Output & Visualization
- **Key Performance Indicators (KPIs) - Headline Metrics**
  - "Projected Monthly Retirement Income" (large, colored box)
  - "Final Portfolio Balance" (today's dollars)
  - "Probability of Success" (% - green if >80%, yellow if 60-80%, red if <60%)
  - "Years Portfolio Lasts" (longevity metric)
  - "Shortfall/Surplus" (compared to target spending)

- **Interactive Charts**
  - **Portfolio Growth Chart** (Deterministic): Line chart showing balance growth over time pre- and post-retirement
  - **Monte Carlo Distribution Chart**: Multiple lines (10-50 paths) with confidence bands (5%, 50%, 95% percentiles)
  - **Withdrawal vs. Balance Chart**: Stacked area chart showing annual withdrawals vs. remaining balance
  - **Asset Allocation Pie Chart**: Current allocation breakdown
  - **Success Rate Histogram**: Distribution of ending portfolio values across Monte Carlo runs
  - **Cash Flow Timeline**: Year-by-year breakdown of contributions, returns, withdrawals
  - **Sensitivity Analysis Chart**: How changing key variables affects success rate

- **Data Tables**
  - Year-by-year projection table (Year, Age, Balance, Contributions, Withdrawals, Ending Balance)
  - Summary statistics table (Mean outcome, percentiles, success rate)
  - Simulation results table (selected percentile paths)

#### D. "What-If" Scenario Tools
- **Interactive Sliders for Real-Time Updates**
  - Adjust contribution amount → see immediate impact on retirement readiness
  - Change retirement age → automatically recalculate and rerun simulation
  - Modify withdrawal rate → see portfolio longevity change
  - Alter asset allocation → see risk/return profile shift
  
- **Scenario Comparison**
  - Save current scenario as "Baseline"
  - Create alternate scenarios (e.g., "Retire 5 Years Earlier", "Double Contributions")
  - Side-by-side comparison of multiple scenarios
  - Delta display (how outcomes differ from baseline)

- **Goal Setting**
  - Target retirement income input
  - Display gap/surplus relative to target
  - "What savings rate is needed to hit target?" solver
  - "What retirement age achieves target?" solver

#### E. Data Export & Privacy
- **Export Functionality**
  - "Download Results as Excel" button
    - Contains: Input parameters, deterministic projection table, Monte Carlo summary
    - Optional: Include all 5,000 simulation paths (for power users)
    - Optional: Include charts as images
  - "Download Results as CSV" button
    - Year-by-year projection data
    - Summary statistics
  - Export via `st.download_button` with in-memory file generation

- **Privacy & Security**
  - No data saved to server or database
  - All calculations in memory during session only
  - Session clears on page refresh or browser close
  - No user authentication required
  - No tracking of user inputs

---

## 4. Detailed Calculations & Formulas

### 4.1 Deterministic Projection

**Annual Balance Calculation:**
```
Balance[Year N] = (Balance[Year N-1] + Contributions[N]) 
                  × (1 + AnnualReturn - InvestmentFee - TaxRate)
```

**Inflation Adjustment (to Today's Dollars):**
```
PresentValue = FutureValue / (1 + InflationRate)^Years
```

**Annual Retirement Income (Safe Withdrawal):**
```
If Using 4% Rule:
  SafeWithdrawal = Portfolio × 0.04

If Using Dynamic Withdrawal:
  AnnualWithdrawal = Portfolio × WithdrawalRate
  Check if Withdrawal > TotalExpenses, flag if shortfall occurs
```

**Portfolio Longevity (Years Money Lasts):**
```
Iterate year-by-year:
  If Balance <= 0, return Year as "money runs out"
  Otherwise continue until life expectancy reached
```

### 4.2 Monte Carlo Simulation

**Single Simulation Run Algorithm:**
```
For each year from now to life expectancy:
  1. Sample annual return: r ~ N(mean_return, volatility)
  2. Calculate: Balance = (Balance + Contributions) × (1 + r - fees)
  3. Apply: Balance = Balance - WithdrawalAmount
  4. Adjust to today's dollars: PV = Balance / (1 + inflation)^years
  5. Record: Year, Balance, Age, Status (success/failure)
  
Return: Portfolio trajectory and final balance
```

**Multi-Run Analysis (across 5,000 simulations):**
```
1. Run simulation 5,000 times
2. Calculate percentiles:
   - 5th percentile (pessimistic outcome)
   - 25th percentile
   - Median (50th percentile)
   - 75th percentile
   - 95th percentile (optimistic outcome)
3. Success Rate = (# runs where portfolio lasts to life expectancy) / 5,000
4. Average Ending Balance, Std Dev, Min, Max
```

**Sequence-of-Returns Risk Handling:**
```
Unlike deterministic models that assume constant return,
Monte Carlo randomly samples return sequences, capturing
vulnerability to poor early-retirement returns
(critical for sequence-of-returns risk analysis)
```

### 4.3 Stress Test Calculations

**Market Crash Scenario:**
```
In specified year(s):
  CrashedReturn = BaseExpectedReturn - CrashMagnitude
  E.g., if expecting 7% and 20% crash occurs:
  Return = 7% - 20% = -13%
Recalculate entire projection with this shock
```

**Inflation Spike Scenario:**
```
In specified year(s):
  InflationRate = BaseInflationRate + SpikeAmount
  Withdraw more to maintain purchasing power
  Recalculate real returns and portfolio impact
```

### 4.4 Tax and Fee Adjustments

**After-Fee Return:**
```
EffectiveReturn = NominalReturn - ManagementFee - TradingCosts
E.g., 8% return - 0.5% fee = 7.5% effective
```

**After-Tax Return on Investment Gains:**
```
IfGainsTaxed:
  TaxedReturn = NominalReturn × (1 - TaxRate)
  E.g., 8% return × (1 - 0.20) = 6.4% after tax
```

---

## 5. Display & User Interface Design

### 5.1 Page Layout Structure

```
┌─────────────────────────────────────────────────────┐
│              RETIREMENT PLANNING DASHBOARD           │
│            Interactive Scenario Analyzer             │
└─────────────────────────────────────────────────────┘

┌──────────────────┬────────────────────────────────┐
│   SIDEBAR        │      MAIN CONTENT              │
│   (Input Panel)  │      (Results & Charts)        │
│                  │                                │
│ ┌──────────────┐ │ ┌────────────────────────────┐ │
│ │ Personal     │ │ │  KEY METRICS SECTION       │ │
│ │ Info         │ │ │  • Monthly Income:         │ │
│ │ • Age        │ │ │  • Success Rate: 82%       │ │
│ │ • Retirement │ │ │  • Years to Depletion: 45  │ │
│ │   Age        │ │ └────────────────────────────┘ │
│ │ • Lifespan   │ │                                │
│ └──────────────┘ │ ┌────────────────────────────┐ │
│                  │ │  TABS:                     │ │
│ ┌──────────────┐ │ │  • Deterministic Projection│ │
│ │ Savings      │ │ │  • Monte Carlo Results     │ │
│ │ • Current $  │ │ │  • Stress Tests            │ │
│ │ • Annual Add │ │ │  • Sensitivity Analysis    │ │
│ └──────────────┘ │ └────────────────────────────┘ │
│                  │                                │
│ ┌──────────────┐ │ ┌────────────────────────────┐ │
│ │ Assets &     │ │ │  CHARTS & VISUALIZATIONS   │ │
│ │ Returns      │ │ │  [Portfolio Growth Chart]  │ │
│ │ • Equities   │ │ │  [Success Distribution]    │ │
│ │ • Bonds      │ │ │  [Asset Allocation Pie]    │ │
│ │ • Cash       │ │ └────────────────────────────┘ │
│ └──────────────┘ │                                │
│                  │ ┌────────────────────────────┐ │
│ ┌──────────────┐ │ │  YEAR-BY-YEAR TABLE        │ │
│ │ Economic     │ │ │  (scrollable, sortable)    │ │
│ │ • Inflation  │ │ └────────────────────────────┘ │
│ │ • Tax Rate   │ │                                │
│ │ • Fees       │ │ [Download Button]              │
│ └──────────────┘ │                                │
│                  │                                │
│ ┌──────────────┐ │                                │
│ │ [Run Sim]    │ │                                │
│ │ [Clear All]  │ │                                │
│ └──────────────┘ │                                │
└──────────────────┴────────────────────────────────┘
```

### 5.2 Input Panel (Left Sidebar)

**Sections with Expanders (collapsible):**

1. **Personal Information** (default expanded)
   - Current Age: `st.slider("Current Age", 20, 80, 35, 1)`
   - Retirement Age: `st.slider("Retirement Age", 30, 90, 65, 1)`
   - Life Expectancy: `st.slider("Life Expectancy", 70, 100, 90, 1)`
   - Gender selector (for longevity adjustments - optional)

2. **Current Savings** (default expanded)
   - Current Retirement Savings: `st.number_input("Current Savings ($)", 0, 10000000, 100000)`
   - Currency selector (USD, EUR, GBP, etc.)

3. **Contributions** (default expanded)
   - Annual Contribution: `st.number_input("Annual Contribution ($)", 0, 1000000, 20000)`
   - Monthly Contribution: `st.number_input("Monthly Contribution ($)", 0, 100000, 1667)`
   - Contribution Frequency: `st.selectbox("Frequency", ["Annual", "Monthly", "Weekly"])`
   - Contribution growth rate: `st.slider("Annual Contribution Growth (%)", 0, 5, 2)`

4. **Asset Allocation** (with dynamic interface)
   - Custom asset builder:
     ```
     Asset Name | Allocation % | Expected Return % | Volatility %
     [Equity]   |   [60]      |     [7]           |    [15]
     [Bonds]    |   [30]      |     [3]           |    [5]
     [Cash]     |   [10]      |     [1]           |    [1]
     ```
   - [+Add Asset] button to add new rows
   - [Remove] button next to each asset
   - Validation: Sum of allocations must equal 100%
   - Preset buttons: [Conservative] [Moderate] [Aggressive]

5. **Retirement Expenses** (default expanded)
   - Annual Retirement Expenses: `st.number_input("Annual Expenses ($)", 0, 5000000, 60000)`
   - Withdrawal Strategy: `st.selectbox("Strategy", ["4% Rule", "Dynamic (%)", "Custom Amount"])`
   - Safe Withdrawal %: `st.slider("Withdrawal Rate (%)", 1, 10, 4)` (if dynamic selected)
   - Include Social Security: `st.checkbox("Include Social Security")`
     - If checked: `st.number_input("Annual SS Income ($)", 0, 100000, 30000)`
   - Include Pension: `st.checkbox("Include Pension")`
   - Include Part-Time Income: `st.checkbox("Part-Time Income in Retirement")`

6. **Economic Assumptions** (expandable)
   - Inflation Rate (%): `st.slider("Annual Inflation (%)", 0, 5, 3, 0.1)`
   - Investment Fee (%): `st.slider("Annual Fee (%)", 0, 2, 0.5, 0.1)`
   - Tax Rate on Gains (%): `st.slider("Tax Rate (%)", 0, 40, 20)`

7. **Simulation Settings** (expandable)
   - Number of Runs: `st.slider("Monte Carlo Simulations", 1000, 10000, 5000, 1000)`
   - Include Stress Tests: `st.checkbox("Run Stress Tests")`
   - If checked:
     - `st.checkbox("Market Crash Scenario (-20% in Year X)")`
     - `st.checkbox("Inflation Spike Scenario")`
     - `st.checkbox("Extended Longevity Test")`

8. **Action Buttons** (bottom of sidebar)
   ```
   [Run Deterministic Projection] [Run Monte Carlo] [Clear All]
   ```

### 5.3 Main Content Area - Tabbed Interface

**Tab 1: Dashboard (Summary)**
- KPI Cards (4-6 key metrics in prominent boxes)
  ```
  ┌─────────────────┬─────────────────┬─────────────────┐
  │ Monthly Income  │ Success Rate    │ Years Portfolio │
  │  $5,234         │  82% (Green)    │  45 years       │
  └─────────────────┴─────────────────┴─────────────────┘
  
  ┌─────────────────┬─────────────────┬─────────────────┐
  │ Final Balance   │ Shortfall/+     │ Age at Depletion│
  │ $1.2M           │ +$234K Surplus  │  Age 110        │
  └─────────────────┴─────────────────┴─────────────────┘
  ```
- Quick interpretation text (e.g., "Your plan has an 82% success rate under normal market conditions. You're projected to have sufficient funds through age 110.")
- Portfolio Growth Chart (Plotly line chart)
- Asset Allocation Pie Chart

**Tab 2: Deterministic Projection**
- Single-scenario results (no randomness)
- Large chart: Portfolio balance over time (pre-retirement growth phase vs. post-retirement withdrawal phase)
- Year-by-year table with columns:
  - Year | Age | Annual Contribution | Investment Return $ | Annual Withdrawal | Ending Balance | Notes
- Statistics box: Total contributed, total returns, total withdrawn, final balance

**Tab 3: Monte Carlo Results**
- Success Rate prominently displayed (with interpretation)
- Monte Carlo distribution chart: 50 random paths with 5%, 50%, 95% confidence bands
- Histogram of ending balances across all simulations
- Percentile table:
  ```
  Percentile | Ending Balance | Monthly Income
  5%         | $200K          | $667
  25%        | $600K          | $2,000
  Median     | $1.2M          | $4,000
  75%        | $1.8M          | $6,000
  95%        | $2.5M          | $8,333
  ```
- Success/Failure breakdown explanation

**Tab 4: Stress Tests**
- Expandable sections for each stress test:
  1. **Market Crash Scenario** (e.g., -20% in year 2)
     - Comparison chart: Normal vs. Crash scenario
     - New success rate displayed
  2. **Inflation Spike** (e.g., inflation jumps to 5%)
     - Impact on purchasing power and withdrawals
  3. **Extended Longevity** (plan to age 100)
     - Required withdrawals decrease
  4. **Income Reduction** (e.g., SS cut by 25%)
     - Adjusted plan viability

**Tab 5: Sensitivity Analysis**
- Interactive charts showing how changes in key variables affect success rate:
  - Contribution amount vs. Success rate (line chart)
  - Retirement age vs. Success rate
  - Asset allocation (equity %) vs. Success rate
  - Market return assumptions vs. Success rate
- Users can hover to see values

**Tab 6: Scenario Comparison**
- Save current scenario button
- Load previous scenarios dropdown
- Side-by-side metric comparison
- Delta display (how scenario differs from baseline)

---

## 5.4 Example Scenarios & Use Cases

To help users understand the dashboard's capabilities, the application includes **3 pre-built example scenarios** with realistic profiles. Users can load these examples as templates and modify them.

### Example Scenario 1: Conservative Early Retiree
**Profile:** Teacher planning early retirement

| Parameter | Value |
|-----------|-------|
| **Current Age** | 45 |
| **Retirement Age** | 55 |
| **Life Expectancy** | 90 |
| **Current Savings** | $350,000 |
| **Annual Contribution** | $15,000 |
| **Annual Retirement Expenses** | $50,000 |
| **Social Security Income** | $28,000/year (at age 67) |
| **Asset Allocation** | 40% Equities, 50% Bonds, 10% Cash |
| **Expected Returns** | 4.5% blended (conservative mix) |
| **Inflation Rate** | 3% |
| **Investment Fees** | 0.5% |
| **Tax Rate** | 15% |

**Expected Outcomes:**
- Deterministic: Projected monthly income ~$3,200 in today's dollars
- Monte Carlo (5,000 runs): 72% success rate
- Median final balance: $450,000 (age 90)
- Key Risk: Early withdrawal years before Social Security kicks in
- Recommendation: Consider delaying retirement 3-5 years or increasing savings contributions

**Lessons:**
- Shows impact of early retirement on portfolio longevity
- Demonstrates value of diversified income sources (Social Security bridge)
- Illustrates sequence-of-returns risk (vulnerable in first decade)

---

### Example Scenario 2: Moderate Balanced Plan
**Profile:** Software engineer with regular contributions

| Parameter | Value |
|-----------|-------|
| **Current Age** | 35 |
| **Retirement Age** | 65 |
| **Life Expectancy** | 95 |
| **Current Savings** | $250,000 |
| **Annual Contribution** | $30,000 (40% from employer 401k match) |
| **Annual Retirement Expenses** | $75,000 |
| **Social Security Income** | $35,000/year (age 67) |
| **Pension Income** | $12,000/year (deferred compensation) |
| **Asset Allocation** | 65% Equities, 30% Bonds, 5% Cash |
| **Expected Returns** | 6.2% blended (moderate growth) |
| **Inflation Rate** | 3% |
| **Investment Fees** | 0.4% |
| **Tax Rate** | 22% |

**Expected Outcomes:**
- Deterministic: Projected monthly income ~$5,800 in today's dollars (ages 65-67) and ~$7,100/month after Social Security
- Monte Carlo (5,000 runs): 88% success rate
- Median final balance: $1.8M (age 95)
- 95th percentile (optimistic): $2.6M
- 5th percentile (pessimistic): $650,000
- Key Risk: Market downturn 2-3 years before retirement
- Recommendation: Plan is on track; consider flex spending strategy in early retirement

**Lessons:**
- Demonstrates optimal 30-year accumulation window
- Shows high success rate with consistent contributions
- Illustrates value of employer matching and pension income
- Monte Carlo bands show reasonable confidence in outcome

---

### Example Scenario 3: Aggressive High-Income Saver
**Profile:** Medical professional with high income and late retirement

| Parameter | Value |
|-----------|-------|
| **Current Age** | 40 |
| **Retirement Age** | 70 |
| **Life Expectancy** | 92 |
| **Current Savings** | $1,200,000 |
| **Annual Contribution** | $65,000 (max out 401k + backdoor Roth) |
| **Annual Retirement Expenses** | $120,000 |
| **Social Security Income** | $45,000/year (delayed to age 70 for max benefit) |
| **Asset Allocation** | 80% Equities, 15% Bonds, 5% Real Estate/Alternatives |
| **Expected Returns** | 7.1% blended (growth-oriented) |
| **Inflation Rate** | 3% |
| **Investment Fees** | 0.3% (low-cost index funds) |
| **Tax Rate** | 25% (subject to high tax brackets) |

**Expected Outcomes:**
- Deterministic: Projected monthly income ~$9,500 in today's dollars (ages 70+)
- Monte Carlo (5,000 runs): 94% success rate
- Median final balance: $3.5M (age 92)
- 95th percentile: $5.2M (substantial legacy wealth)
- Key Advantage: Long accumulation phase allows aggressive allocation
- Key Risk: Healthcare costs in late life not factored in
- Recommendation: Consider charitable giving strategy; portfolio will likely exceed lifetime needs

**Lessons:**
- Shows power of consistent high contributions over 30 years
- Demonstrates that aggressive allocations work well with long time horizons
- Highlights importance of tax efficiency (fees/taxes matter more at scale)
- Illustrates scenario where portfolio outlasts needs—focus shifts to legacy planning

---

### How Example Scenarios are Presented in the App

**Sidebar Section: "Load Example Scenario"**
```
┌─────────────────────────────────┐
│ Load Example Scenario            │
├─────────────────────────────────┤
│ ○ Scenario 1: Early Retiree    │
│   Teacher, 55 retirement        │
│   Profile: Conservative         │
│   Success Rate: 72%             │
│                                 │
│ ○ Scenario 2: Balanced Plan    │
│   Software Engineer, 65 ret.    │
│   Profile: Moderate             │
│   Success Rate: 88%             │
│                                 │
│ ○ Scenario 3: High Saver       │
│   Medical Professional, 70 ret. │
│   Profile: Aggressive           │
│   Success Rate: 94%             │
│                                 │
│ [Load Selected Scenario]        │
│ [Reset to Blank Slate]          │
└─────────────────────────────────┘
```

**Feature Details:**
- When user selects an example and clicks "Load," all input fields populate with example values
- A banner appears: "Loaded Example: [Name]. Modify any inputs below to customize."
- User can immediately run projections or edit any parameter
- Helpful tooltip beside each example showing key characteristics
- "Scenario Summary" panel displays:
  - Time horizon and retirement gap
  - Asset allocation visualization
  - One-line interpretation (e.g., "Conservative plan with moderate success rate")

**Usage Flow:**
1. New user lands on dashboard
2. Feels overwhelmed by blank inputs
3. Clicks "Load Example Scenario" in sidebar
4. Selects "Scenario 2: Balanced Plan" (most relatable)
5. All fields populate automatically
6. User clicks "Run Monte Carlo"
7. Sees results and understands format
8. Modifies a few parameters (e.g., retirement age) to explore sensitivity
9. Gains confidence in tool and creates own scenario

---

## 6. Backend Implementation Details

### 6.1 File: `config.py` - Default Parameters

```python
# Default asset class returns & volatility (historical averages)
DEFAULT_ASSETS = {
    "Equities": {"return": 0.07, "volatility": 0.15, "allocation": 60},
    "Bonds": {"return": 0.03, "volatility": 0.05, "allocation": 30},
    "Cash": {"return": 0.01, "volatility": 0.01, "allocation": 10},
}

PRESET_ALLOCATIONS = {
    "Conservative": {"Equities": 25, "Bonds": 60, "Cash": 15},
    "Moderate": {"Equities": 50, "Bonds": 40, "Cash": 10},
    "Aggressive": {"Equities": 75, "Bonds": 20, "Cash": 5},
}

# Economic parameters
DEFAULT_INFLATION = 0.03
DEFAULT_TAX_RATE = 0.20
DEFAULT_INVESTMENT_FEE = 0.005

# Simulation parameters
DEFAULT_MONTE_CARLO_RUNS = 5000
```

### 6.2 File: `calculators.py` - Core Financial Math

```python
import numpy as np
import pandas as pd

def calculate_deterministic_projection(
    current_savings, annual_contribution, current_age, 
    retirement_age, life_expectancy, assets, 
    annual_expenses, withdrawal_rate, 
    inflation_rate, tax_rate, fee_rate, 
    social_security=0, pension=0
):
    """
    Calculate year-by-year deterministic projection
    Returns: DataFrame with Year, Age, Balance, Contributions, etc.
    """
    years = life_expectancy - current_age
    results = []
    
    balance = current_savings
    weighted_return = sum(
        asset["allocation"]/100 * asset["return"] 
        for asset in assets
    )
    
    for year in range(years):
        age = current_age + year
        
        # Contribution phase (before retirement)
        if age < retirement_age:
            contribution = annual_contribution
            withdrawal = 0
        else:
            contribution = 0
            withdrawal = min(
                annual_expenses - social_security - pension,
                balance * withdrawal_rate
            )
        
        # Calculate after-fee, after-tax return
        effective_return = weighted_return * (1 - fee_rate) * (1 - tax_rate)
        
        # Update balance
        balance = (balance + contribution) * (1 + effective_return) - withdrawal
        
        # Adjust to today's dollars
        pv_balance = balance / ((1 + inflation_rate) ** year)
        
        results.append({
            "Year": year,
            "Age": age,
            "Balance": balance,
            "PV_Balance": pv_balance,
            "Contribution": contribution,
            "Return_Amount": (balance - contribution) * effective_return,
            "Withdrawal": withdrawal,
            "Status": "OK" if balance >= 0 else "Depleted"
        })
        
        if balance < 0:
            break
    
    return pd.DataFrame(results)


def safe_withdrawal_calculation(balance, withdrawal_rate):
    """Calculate annual withdrawal using 4% rule or custom rate"""
    return balance * withdrawal_rate


def inflation_adjust_to_present(future_value, years, inflation_rate):
    """Convert future dollars to today's purchasing power"""
    return future_value / ((1 + inflation_rate) ** years)
```

### 6.3 File: `simulations.py` - Monte Carlo Engine

```python
import numpy as np
import pandas as pd

def run_monte_carlo_simulation(
    current_savings, annual_contribution, current_age,
    retirement_age, life_expectancy, assets,
    annual_expenses, withdrawal_rate,
    inflation_rate, tax_rate, fee_rate,
    num_runs=5000, social_security=0, pension=0
):
    """
    Execute Monte Carlo simulation with random return sequences
    Returns: Summary stats, individual paths, success rate
    """
    years = life_expectancy - current_age
    all_paths = []
    success_count = 0
    
    for run in range(num_runs):
        path = simulate_single_path(
            current_savings, annual_contribution, current_age,
            retirement_age, life_expectancy, assets,
            annual_expenses, withdrawal_rate,
            inflation_rate, tax_rate, fee_rate,
            social_security, pension
        )
        
        all_paths.append(path["balance_pv"])
        if path["success"]:
            success_count += 1
    
    # Calculate statistics
    all_paths = np.array(all_paths)
    
    stats = {
        "success_rate": success_count / num_runs,
        "median": np.median(all_paths[:, -1]),
        "percentile_5": np.percentile(all_paths[:, -1], 5),
        "percentile_25": np.percentile(all_paths[:, -1], 25),
        "percentile_75": np.percentile(all_paths[:, -1], 75),
        "percentile_95": np.percentile(all_paths[:, -1], 95),
        "mean": np.mean(all_paths[:, -1]),
        "std": np.std(all_paths[:, -1]),
        "min": np.min(all_paths[:, -1]),
        "max": np.max(all_paths[:, -1]),
    }
    
    return stats, all_paths


def simulate_single_path(
    current_savings, annual_contribution, current_age,
    retirement_age, life_expectancy, assets,
    annual_expenses, withdrawal_rate,
    inflation_rate, tax_rate, fee_rate,
    social_security, pension
):
    """
    Simulate one random market scenario path
    Returns: Balance trajectory and success flag
    """
    years = life_expectancy - current_age
    balance = current_savings
    balance_pv = []
    
    # Calculate asset parameters
    asset_means = [a["return"] for a in assets]
    asset_vols = [a["volatility"] for a in assets]
    asset_allocs = [a["allocation"]/100 for a in assets]
    
    for year in range(years):
        age = current_age + year
        
        # Generate random returns for each asset class
        random_returns = [
            np.random.normal(mean, vol)
            for mean, vol in zip(asset_means, asset_vols)
        ]
        
        # Calculate portfolio return as weighted average
        portfolio_return = sum(
            r * alloc for r, alloc in zip(random_returns, asset_allocs)
        )
        
        # Contribution and withdrawal logic
        if age < retirement_age:
            contribution = annual_contribution
            withdrawal = 0
        else:
            contribution = 0
            withdrawal = min(
                annual_expenses - social_security - pension,
                balance * withdrawal_rate
            )
        
        # Apply returns, fees, taxes
        effective_return = portfolio_return * (1 - fee_rate) * (1 - tax_rate)
        balance = (balance + contribution) * (1 + effective_return) - withdrawal
        
        # Adjust to present value
        pv = balance / ((1 + inflation_rate) ** year)
        balance_pv.append(pv)
        
        if balance < 0:
            break
    
    return {
        "balance_pv": np.array(balance_pv),
        "success": balance >= 0 at end of life
    }
```

### 6.4 File: `visualizations.py` - Chart Functions

```python
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd

def plot_portfolio_growth(df_projection, retirement_age, current_age):
    """Interactive Plotly line chart of portfolio balance over time"""
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=df_projection["Age"],
        y=df_projection["PV_Balance"],
        mode="lines+markers",
        name="Portfolio Balance (Today's $)",
        line=dict(color="blue", width=2),
        fill="tozeroy"
    ))
    
    # Add vertical line at retirement age
    fig.add_vline(
        x=retirement_age,
        line_dash="dash",
        line_color="red",
        annotation_text="Retirement"
    )
    
    fig.update_layout(
        title="Projected Portfolio Growth Over Time",
        xaxis_title="Age",
        yaxis_title="Balance (Today's Dollars)",
        hovermode="x unified",
        template="plotly_white"
    )
    
    return fig


def plot_monte_carlo_distribution(all_paths, percentiles):
    """Plot Monte Carlo paths with confidence bands"""
    fig = go.Figure()
    
    # Plot individual paths (sample 50 of them)
    for i in range(min(50, len(all_paths))):
        fig.add_trace(go.Scatter(
            y=all_paths[i],
            mode="lines",
            name="",
            line=dict(color="lightgray", width=0.5