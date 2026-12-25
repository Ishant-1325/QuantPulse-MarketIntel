# QuantPulse v2.0 — Stock Market Trend Predictor

**Institutional-Grade Quantitative Equity Regime, Signal, Uncertainty & Risk Intelligence Platform**

[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-v2.0-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React 19](https://img.shields.io/badge/React-19%20%2B%20TypeScript-61DAFB?logo=react&logoColor=black)](https://react.dev)
[![Tests](https://img.shields.io/badge/Pytest-12%2F12%20Passing-10B981)](backend/tests/test_quant_pipeline.py)
[![Docker](https://img.shields.io/badge/Docker-Multi--Stage-2496ED?logo=docker&logoColor=white)](Dockerfile)

> **From a 171-line prototype to a sellable full-stack quantitative ML SaaS platform and publication-grade final-year capstone.**  
> *Educational & research software only — NOT financial advice.*

![QuantPulse 8-Stock Empirical Ablation Study](research/results/ablation_benchmark.png)

---

## Why QuantPulse Stands Out

Most stock predictor repos feed raw prices into one untuned Random Forest, leak future labels during cross-validation, and report fake 85–95% accuracy. **QuantPulse v2.0 fixes every single flaw mathematically and ships a commercial-grade terminal:**

| Pillar | What It Implements | Academic Reference |
|---|---|---|
| **59 Stationary Causal Features** | Fixed-Width Fractional Differentiation (FFD `d*` + ADF curve), **Yang-Zhang / Garman-Klass / Parkinson** volatility, Wilder RSI, ADX, Aroon, CMF, MFI, OBV, Amihud illiquidity, Beta/Alpha vs `^NSEI`/`^GSPC`, VIX z-scores | López de Prado, *AFML* Ch. 5; Yang & Zhang (2000) |
| **Triple-Barrier Labeling** | Volatility-scaled profit-take, stop-loss & vertical timeout barriers with exact exit timestamp `t1` (eliminates silent last-row `0` bug) | López de Prado, *AFML* Ch. 3 |
| **Causal 3-State Gaussian HMM** | Pure NumPy/SciPy Baum-Welch EM + **forward-only causal filtering** (Bear/High-Vol, Sideways/Chop, Bull/Low-Vol) — zero look-ahead bias | Baum et al. (1970) |
| **Purged & Embargoed Walk-Forward CV** | Enforces `t1[train] < test_start` + embargo buffer across 5 expanding folds (automated perturbation test guarantees `0.0` leakage) | López de Prado, *AFML* Ch. 7 |
| **5-Family Calibrated Ensemble + Meta-Labeling** | Logistic L2 + Regularized RF + **LightGBM** + **XGBoost** + **CatBoost**, inverse-Brier weighting, causal Platt calibration & secondary Meta-Model trade gatekeeper | Ke et al.; Chen & Guestrin; Prokhorenkova et al. |
| **Adaptive Conformal Inference (ACI)** | Online updating prediction sets `{UP}`, `{DOWN}`, or `{UP, DOWN} → ABSTAIN` under distribution shift (`74.5%` empirical vs `75%` target coverage) | Gibbs & Candès, *NeurIPS* 2021 |
| **Explainable AI (TreeSHAP)** | Global importance, factor-domain attribution shares, and local waterfall bars explaining *why* today's signal leans bullish or bearish | Lundberg & Lee, *NeurIPS* 2017 |
| **Institutional Backtester & DSR** | Market-specific NSE/US commissions, slippage & STT, vol-target sizing, **Deflated Sharpe Ratio (DSR)**, VaR/CVaR, 800-path block-bootstrap Monte Carlo & trade ledger | Bailey & López de Prado (2014) |
| **Full Sellable SaaS Platform** | **React 19 + TradingView Lightweight Charts v5** terminal, `⌘K` Command Palette, Light/Dark mode, Multi-Stock Screener, **Markowitz/Risk-Parity Portfolio Lab**, Paper Trade Journal, Alerts, JWT Auth, API Keys & **HTML/PDF Tear Sheets** | — |

---

## Verified Empirical Benchmark (8 NSE & US Equities, 5Y Daily)

| Metric (Mean across TCS.NS, INFY.NS, RELIANCE.NS, HDFCBANK.NS, AAPL, MSFT, NVDA, SPY) | V1 Legacy Raw RF | QuantPulse v2.0 | Impact |
|---|---:|---:|---|
| **Probability Calibration — Brier Score (↓ Better)** | `0.3295` | **`0.2642`** | **-19.8% error** (improved on 8/8 stocks) |
| **Adaptive Conformal Coverage (Target: 75%)** | N/A | **`74.52%`** | Reliable finite-sample tracking |
| **Conformal Abstention / Singleton Accuracy** | N/A | **`47.3%` / `52.1%`** | Refuses noisy coin-flip bars |
| **Max Drawdown vs Buy & Hold (↓ Better)** | `-36.92%` (B&H) | **`-10.13%`** | **-26.79 pp / 72.6% smaller drawdown** |
| **Weak-Form EMH Honest OOS ROC-AUC** | `0.4904` | `0.4870` | Honest zero-leakage benchmark (see report) |

Full reproducible table, methodology, and honest limitations live in [`docs/PROJECT_REPORT.md`](docs/PROJECT_REPORT.md) and [`research/results/benchmark_summary.csv`](research/results/benchmark_summary.csv).

---

## Quick Start (Local Development)

### 1. Backend & Frontend Build
```powershell
# Activate existing venv (or create one: python -m venv .venv)
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Build React 19 + TradingView Charts SPA
cd frontend
npm install
npm run build
cd ..
```

### 2. Launch Full Platform (Single Server)
```powershell
.\start.ps1
```
Open **http://127.0.0.1:8000** for the QuantPulse Terminal and **http://127.0.0.1:8000/docs** for interactive OpenAPI Swagger documentation.

> **Demo Login (Optional — Guest Demo works immediately with zero login!):** `demo@quantpulse.io` / `QuantPulse2026!`

### 3. One-Command Docker Deployment
```bash
docker compose up --build
```

### 4. CLI Mode (Upgraded Legacy Entrypoint)
```bash
python src/stock_predictor.py --ticker TCS.NS --period 5y --horizon 5 --export-html
```

### 5. Run Leakage Tests & Reproducible Benchmark
```bash
# Run 12 automated quantitative & zero-leakage pytest checks
PYTHONPATH=backend pytest backend/tests/test_quant_pipeline.py -v

# Re-run 8-stock empirical ablation benchmark & regenerate figures
PYTHONPATH=backend python scripts/run_benchmark.py
```

---

## Repository Structure

```text
StockMarketTrendPredictor/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI v2 REST API + SPA static server
│   │   ├── db.py                # SQLite WAL SaaS DB (auth, API keys, runs, journal, alerts)
│   │   └── quant/
│   │       ├── data.py          # yfinance MultiIndex flattener, benchmark/VIX alignment, Parquet cache
│   │       ├── features.py      # 59 causal stationary features, FFD + ADF diagnostics, Yang-Zhang vol
│   │       ├── labeling.py      # Triple-Barrier & Fixed-Horizon labeling (no tail NaN bug)
│   │       ├── regimes.py       # Pure-NumPy causal 3-state Gaussian HMM (forward-filter only)
│   │       ├── validation.py    # Purged & Embargoed Walk-Forward CV, Brier, ECE, reliability
│   │       ├── models.py        # LR/RF/LightGBM/XGBoost/CatBoost ensemble, Platt, Meta-Labeling
│   │       ├── conformal.py     # Adaptive Conformal Inference (ACI, Gibbs & Candès 2021)
│   │       ├── explainability.py# TreeSHAP global/group/local waterfall attributions
│   │       ├── backtest.py      # Friction-aware backtester, PSR/DSR, VaR/CVaR, Monte Carlo
│   │       ├── screener.py      # Multi-universe opportunity scanner
│   │       ├── portfolio.py     # Markowitz Min-Var, Max-Sharpe, Risk Parity, Efficient Frontier
│   │       ├── sentiment.py     # Live-only financial lexicon news sentiment
│   │       ├── report_export.py # Self-contained HTML/PDF institutional tear-sheet generator
│   │       └── pipeline.py      # Master end-to-end orchestrator
│   └── tests/
│       └── test_quant_pipeline.py
├── frontend/                    # React 19 + TypeScript + Tailwind v4 + Lightweight Charts v5
│   └── src/
│       ├── components/          # CandlestickChart, CommandPalette, AuthModal, SortableTable, Sidebar
│       └── views/               # Overview, SignalsXai, Backtest, Diagnostics, Screener, Portfolio, Journal, ResearchPlans
├── scripts/
│   └── run_benchmark.py         # Reproducible 8-stock V1→V4 ablation benchmark
├── research/results/            # Saved empirical JSON/CSV outputs & publication figure
├── docs/
│   ├── PROJECT_REPORT.md        # Full final-year academic capstone report
│   └── SAAS_PRODUCT_SPEC.md     # Commercial SaaS spec, pricing, unit economics & compliance
├── src/stock_predictor.py       # Upgraded backwards-compatible CLI wrapper
├── Dockerfile                   # Multi-stage production container
├── docker-compose.yml
├── start.ps1
└── requirements.txt
```

---

## Documentation

- **Academic Final-Year Report:** [`docs/PROJECT_REPORT.md`](docs/PROJECT_REPORT.md)
- **Commercial SaaS Spec & Pricing:** [`docs/SAAS_PRODUCT_SPEC.md`](docs/SAAS_PRODUCT_SPEC.md)
- **Interactive API Reference:** `http://127.0.0.1:8000/docs`

---

## Disclaimer

QuantPulse is designed strictly for **educational, academic, and quantitative research purposes**. All forecasts, probability distributions, conformal prediction sets, and simulated backtests are statistical estimates based on historical data and **do NOT constitute financial, investment, tax, or trading advice**.
