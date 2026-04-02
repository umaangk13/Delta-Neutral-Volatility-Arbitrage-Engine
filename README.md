# Delta-Neutral Volatility Arbitrage Engine

A modular Python backtesting framework for **delta-neutral options trading strategies**. The engine simulates selling ATM straddles on SPY, maintains portfolio neutrality through continuous delta hedging, and decomposes returns into granular P&L attribution components — all powered by Black-Scholes-Merton pricing with real market data.

---

## Overview

This project implements a complete quantitative trading pipeline: from market data ingestion through option pricing, portfolio management, strategy execution, and performance analysis. The core thesis is that by selling at-the-money straddles and continuously delta-hedging, the strategy isolates **theta (time decay)** as the primary return driver while minimizing directional exposure.

### Key Features

- **Black-Scholes-Merton Pricing Engine** — Full analytical option pricing with Greeks (Delta, Gamma, Vega, Theta, Rho) and Newton-Raphson implied volatility solver
- **Delta-Neutral Backtester** — Simulates short straddle positions with daily delta hedging via stock trades
- **P&L Attribution** — Decomposes total returns into Theta collected, Transaction costs, and Directional (Delta/Gamma/Vega) P&L
- **Trend Filter** — Optional 50-day SMA filter to avoid entering positions during strong trending regimes
- **Volatility Surface Visualization** — Interactive 3D implied volatility surface using Plotly
- **Multi-Scenario Comparison** — Side-by-side backtesting across years and filter configurations

---

## Project Structure

```
delta_neutral/
├── run_backtest.py              # Main entry point — runs multi-scenario backtest comparison
├── run_surface.py               # Generates 3D implied volatility surface
├── requirements.txt             # Python dependencies
├── src/
│   ├── __init__.py
│   ├── data/
│   │   ├── ingestion.py         # MarketData class — spot prices, option chains via yfinance
│   │   └── test.py              # Data ingestion smoke test
│   ├── math_model/
│   │   └── bsm.py               # Black-Scholes-Merton: pricing, Greeks, implied volatility
│   ├── trading/
│   │   ├── portfolio.py          # Portfolio & OptionPosition — position tracking, P&L, trade logging
│   │   └── backtester.py        # BacktestEngine — strategy logic, hedging, reporting
│   ├── utils/
│   │   └── __init__.py
│   └── visualization/
│       └── surface.py           # VolSurfacePlotter — 3D IV surface with Plotly
└── tests/
    └── test_basic.py            # Unit tests
```

---

## Strategy Logic

### 1. Short Straddle Entry
The engine sells an **ATM call and ATM put** (short straddle) with ~30 DTE when no open positions exist. This collects premium from both sides, with the expectation that time decay will erode option value faster than the underlying moves.

### 2. Delta Hedging
Each trading day, the engine calculates the **net portfolio delta** across all option positions and stock holdings. If the absolute net delta exceeds a threshold (default: 0.10), it buys or sells shares of the underlying to bring the portfolio back to delta-neutral.

### 3. Position Management
Options are closed when they approach expiry (≤ 1 DTE), and the cycle restarts. All trades incur realistic transaction costs ($0.65/contract for options, $0.01/share slippage for stock).

### 4. Trend Filter (Optional)
When enabled, the engine checks if the spot price deviates more than 5% from the 50-day SMA. If the market is trending too aggressively, it skips new entries to avoid selling volatility into a directional move.

### 5. P&L Attribution
The final report breaks down total P&L into:
| Component | Description |
|---|---|
| **Theta P&L** | Cumulative time decay collected from short options |
| **Transaction Costs** | Total fees from option and stock trades |
| **Directional P&L** | Residual exposure from Delta, Gamma, and Vega moves |

---

## Getting Started

### Prerequisites
- Python 3.8+
- Internet connection (for fetching market data via Yahoo Finance)

### Installation

```bash
# Clone the repository
git clone https://github.com/umaangk13/Delta-Neutral-Volatility-Arbitrage-Engine.git
cd Delta-Neutral-Volatility-Arbitrage-Engine

# Install dependencies
pip install -r requirements.txt
```

### Running the Backtest

```bash
python run_backtest.py
```

This runs a **4-scenario comparison** for SPY:
- 2022 Unfiltered vs Filtered
- 2023 Unfiltered vs Filtered

Output includes a formatted performance comparison table with P&L attribution and saves trade logs to CSV.

### Generating the Volatility Surface

```bash
python run_surface.py
```

Fetches live option chain data for SPY across all available expirations and renders an interactive 3D implied volatility surface in your browser.

---

## Configuration

Key parameters in `BacktestEngine.__init__()`:

| Parameter | Default | Description |
|---|---|---|
| `initial_capital` | $100,000 | Starting portfolio value |
| `target_delta` | 0.0 | Target net portfolio delta |
| `delta_threshold` | 0.10 | Hedge trigger threshold |
| `days_to_expiry_entry` | 30 | Target DTE for new straddle entries |
| `risk_free_rate` | 0.04 | Annualized risk-free rate |
| `trade_size` | 1 | Number of straddle contracts per entry |

---

## Mathematical Foundation

### Black-Scholes-Merton Model

The engine uses the classic BSM framework for European option pricing:

$$C = S \cdot N(d_1) - K e^{-rT} \cdot N(d_2)$$

$$P = K e^{-rT} \cdot N(-d_2) - S \cdot N(-d_1)$$

Where:

$$d_1 = \frac{\ln(S/K) + (r + \sigma^2/2)T}{\sigma\sqrt{T}}, \quad d_2 = d_1 - \sigma\sqrt{T}$$

### Implied Volatility

Solved via **Newton-Raphson iteration** using Vega as the derivative, converging to the volatility that matches observed market prices.

### Greeks

All five primary Greeks are computed analytically:
- **Delta (Δ)** — Sensitivity to underlying price → used for hedging
- **Gamma (Γ)** — Rate of change of delta → measures hedge instability
- **Vega (ν)** — Sensitivity to implied volatility
- **Theta (Θ)** — Time decay → primary P&L driver for the strategy
- **Rho (ρ)** — Sensitivity to interest rates

---

## Tech Stack

| Component | Technology |
|---|---|
| Language | Python 3.8+ |
| Data Source | Yahoo Finance via `yfinance` |
| Numerical Computing | NumPy, SciPy |
| Data Processing | Pandas |
| Visualization | Plotly, Matplotlib |

---

## Sample Output

```
=======================================================================================================
PERFORMANCE COMPARISON: P&L ATTRIBUTION
=======================================================================================================
          Scenario  Total P&L ($)  Return (%)  Theta ($)  Costs ($)  Whipsaw/Vega ($)
  2022 (Unfiltered)        -XX.XX       -X.XX      XX.XX      XX.XX           -XX.XX
    2022 (Filtered)        -XX.XX       -X.XX      XX.XX      XX.XX           -XX.XX
  2023 (Unfiltered)         XX.XX        X.XX      XX.XX      XX.XX            XX.XX
    2023 (Filtered)         XX.XX        X.XX      XX.XX      XX.XX            XX.XX
=======================================================================================================
```

---

## Future Enhancements

- [ ] Dynamic IV estimation using VIX or realized volatility
- [ ] Support for iron condors and other spread strategies
- [ ] Live trading integration with broker APIs
- [ ] Monte Carlo simulation for risk analysis
- [ ] Volatility surface interpolation (SVI parameterization)
- [ ] Greeks-based risk limit management

---

## License

This project is open source and available under the [MIT License](LICENSE).
