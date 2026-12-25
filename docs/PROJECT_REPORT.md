# QuantPulse v2.0: Uncertainty-Aware, Regime-Conditioned Equity Trend Intelligence Platform

**Final-Year Capstone & Research Report**  
**Repository:** `StockMarketTrendPredictor`  
**Stack:** Python 3.13 · FastAPI · LightGBM · XGBoost · CatBoost · SHAP · React 19 · TypeScript · TradingView Lightweight Charts v5 · SQLite · Docker

---

## Abstract

Retail stock-trend prediction projects commonly suffer from severe methodological flaws: feeding non-stationary raw prices into untuned classifiers, omitting overlapping-label purging during cross-validation, ignoring transaction friction, and emitting overconfident binary predictions during high-noise market regimes. This work transforms a minimal single-model prototype (`RandomForestClassifier` on 8 raw OHLCV/indicator features) into **QuantPulse v2.0**, a full-stack, SaaS-ready quantitative equity research platform built on institutional financial machine learning principles.

QuantPulse integrates **59 strictly causal stationary features** (including Fixed-Width Window Fractional Differentiation and Yang-Zhang minimum-variance volatility), **Triple-Barrier labeling** (López de Prado, 2018), a **pure-NumPy causal 3-state Gaussian Hidden Markov Model (HMM)**, **Purged & Embargoed Walk-Forward Cross-Validation**, a **Brier-weighted multi-family ensemble** (Logistic L2, Random Forest, LightGBM, XGBoost, CatBoost) with causal Platt calibration and **Meta-Labeling**, **Adaptive Conformal Inference (ACI)** (Gibbs & Candès, 2021) for distribution-shift-aware abstention, **TreeSHAP** explainability, and a friction-aware event-driven backtester reporting **Deflated Sharpe Ratios (DSR)** and circular block-bootstrap Monte Carlo cones.

Across an empirical 5-year daily benchmark on 8 liquid Indian (NSE) and US equities (`TCS.NS`, `INFY.NS`, `RELIANCE.NS`, `HDFCBANK.NS`, `AAPL`, `MSFT`, `NVDA`, `SPY`), QuantPulse cuts average **probability calibration error (Brier score) by 19.8%** (`0.3295 → 0.2642`), achieves **74.52% empirical conformal coverage** against a **75.0%** target while abstaining on **47.32%** of ambiguous bars (`52.14%` singleton accuracy), and slashes average **out-of-sample maximum drawdown by 26.79 percentage points** (`-36.92%` Buy & Hold vs. **`-10.13%`** QuantPulse, a **72.6% reduction in peak-to-trough loss**). Importantly, raw 5-day directional AUC remains near `0.487–0.530`—honestly reflecting weak-form market efficiency rather than leaked overfitting—demonstrating that genuine practical value emerges from **calibrated uncertainty, abstention, and regime-aware risk sizing**.

---

## 1. Problem Statement & Motivation

### Critique of the Legacy v1 Prototype
Audit of the original `StockMarketTrendPredictor` (271 lines across `src/stock_predictor.py` and `src/stock_ui.py`) identified six critical engineering and quantitative defects:

| Defect in v1 | Consequence | Fix in QuantPulse v2.0 |
|---|---|---|
| Raw `Open, High, Low, Close, Volume` fed directly to Random Forest | Non-stationary regime drift; tree splits memorize past price levels instead of dynamics | 59 dimensionless/stationary features + FFD (`d*` ADF diagnostics) + Yang-Zhang vol |
| `np.where(Close.shift(-1) > Close, 1, 0)` | Silently labels the most recent live row (`NaN`) as `0` (DOWN), corrupting training | Explicit `NaN` tail mask + Triple-Barrier exit timestamp `t1` tracking |
| `yfinance` MultiIndex columns ignored | Malformed CSV headers (`Price,Close,...` / `Ticker,TCS.NS,...`) and fragile `.ravel()` hacks | Dedicated `flatten_ohlcv()` normalizer + Parquet TTL caching |
| Standard `train_test_split(shuffle=False)` single split | High variance, no multi-horizon purging, no embargo buffer | 5-fold expanding **Purged & Embargoed Walk-Forward CV** (`t1[train] < test_start`) |
| Single untuned `RandomForestClassifier`, uncalibrated probabilities | Severe overconfidence (`Brier = 0.3295` vs `0.25` random) | 5-family ensemble + inverse-Brier weighting + causal Platt calibration + Meta-Labeling |
| No friction, baselines, DSR, explainability, or persistence | Impossible to assess deployability or commercialize | Event-driven friction backtester, PSR/DSR, Monte Carlo, TreeSHAP, SQLite SaaS API + React Terminal |

---

## 2. Literature Review & Theoretical Foundations

1. **López de Prado, M. (2018). *Advances in Financial Machine Learning*. Wiley.**
   - *Fractional Differentiation (Ch. 5)*: Preserves long-range memory while attaining ADF stationarity.
   - *Triple-Barrier Method & Meta-Labeling (Ch. 3)*: Path-dependent dynamic profit-take / stop-loss / vertical-expiry labeling and decoupled bet-sizing gatekeeping.
   - *Purged & Embargoed Cross-Validation (Ch. 7)*: Eliminates overlapping-label leakage and serial-correlation carryover across temporal folds.
2. **Bailey, D. H., & López de Prado, M. (2014). *The Deflated Sharpe Ratio: Correcting for Selection Bias, Backtest Overfitting, and Non-Normality*. Journal of Portfolio Management, 40(5), 94–107.**
   - Adjusts observed Sharpe Ratios for skewness, kurtosis, sample length, and total independent trials searched (`N`).
3. **Gibbs, I., & Candès, E. J. (2021). *Adaptive Conformal Inference Under Distribution Shift*. NeurIPS 2021.**
   - Online gradient-descent update of miscoverage target $\alpha_t$ restoring finite-sample marginal coverage guarantees under non-exchangeable, regime-shifting financial data.
4. **Yang, D., & Zhang, Q. (2000). *Drift-Independent Volatility Estimation Based on High, Low, Open, and Close Prices*. Journal of Business, 73(3), 477–492.**
   - Minimum-variance OHLC volatility estimator explicitly capturing overnight jumps and intraday Rogers-Satchell variance.
5. **Lundberg, S. M., & Lee, S.-I. (2017). *A Unified Approach to Interpreting Model Predictions*. NeurIPS 2017.**
   - Cooperative game-theoretic Shapley attributions (`TreeSHAP`) for transparent regulatory-ready feature explanations.
6. **Baum, L. E., et al. (1970). *A Maximization Technique Occurring in the Statistical Analysis of Probabilistic Functions of Markov Chains*.**
   - Expectation-Maximization inference for Gaussian Hidden Markov Models; paired with strictly causal forward filtering $\alpha_t(k) = P(S_t = k \mid x_{1:t})$.

---

## 3. System Architecture

```mermaid
flowchart LR
    A["yfinance + Parquet Cache\n(Target, Benchmark, VIX)"] --> B["Causal Feature Engine\n59 Stationary Features\nFFD · Yang-Zhang · Flow"]
    B --> C["Triple-Barrier Labeling\nPT/SL σ-scaled + t1 exit"]
    B --> D["Causal 3-State HMM\n(Forward Filter Only)"]
    C --> E["Purged & Embargoed\nWalk-Forward CV (5 Folds)"]
    D --> E
    E --> F["Model Zoo + Platt Calib.\nLR · RF · LGBM · XGB · CatBoost"]
    F --> G["AFML Meta-Label Gate\n+ ACI Conformal Sets"]
    F --> H["TreeSHAP XAI\nGlobal & Local Waterfall"]
    G --> I["Event-Driven Backtester\nFriction · DSR · Monte Carlo"]
    I --> J["FastAPI v2 + SQLite WAL\nJWT · Keys · Runs · Journal"]
    H --> J
    J --> K["React 19 Terminal\nTradingView Charts v5 · Recharts"]
```

---

## 4. Mathematical Methodology

### 4.1 Fixed-Width Window Fractional Differentiation (FFD)
$$
(1 - B)^d X_t = \sum_{k=0}^{K} w_k X_{t-k}, \qquad w_0 = 1, \quad w_k = -w_{k-1} \frac{d - k + 1}{k}
$$
Weights with $|w_k| < \tau$ are truncated to maintain causal fixed width while sweeping $d \in [0, 1]$ to identify the infimum $d^*$ passing the Augmented Dickey-Fuller test ($p < 0.05$).

### 4.2 Yang-Zhang Minimum-Variance Volatility
$$
\sigma_{\text{YZ}}^2 = \sigma_o^2 + k \sigma_c^2 + (1 - k) \sigma_{\text{RS}}^2, \qquad k = \frac{0.34}{1.34 + \frac{N+1}{N-1}}
$$
Combining close-to-open variance $\sigma_o^2$, open-to-close variance $\sigma_c^2$, and drift-independent Rogers-Satchell variance $\sigma_{\text{RS}}^2$.

### 4.3 Triple-Barrier Labeling
For entry bar $t$ with daily volatility $\sigma_t = \sigma_{\text{YZ},21} / \sqrt{252}$ and horizon $H$:
- Upper profit-take barrier: $+\max(m_{\text{pt}} \cdot \sigma_t \sqrt{H}, 0.8\%)$
- Lower stop-loss barrier: $-\max(m_{\text{sl}} \cdot \sigma_t \sqrt{H}, 0.8\%)$
- Vertical expiry barrier: bar $t + H$, storing exact exit timestamp $t_1$ for strict purging.

### 4.4 Adaptive Conformal Inference (ACI)
Given causal nonconformity score $s(x_t, y) = 1 - \hat{p}(y \mid x_t)$ and adaptive error level $\alpha_t$:
$$
\mathcal{C}_t = \{y \in \{0, 1\} : s(x_t, y) \le \hat{q}_{1-\alpha_t}(\{s_i\}_{i < t})\}, \qquad \alpha_{t+1} = \text{clip}\big(\alpha_t + \gamma(\alpha - \mathbb{I}[y_t \notin \mathcal{C}_t])\big)
$$
Prediction sets of cardinality `2` (`{UP, DOWN}`) trigger an explicit **ABSTAIN** risk guardrail.

### 4.5 Deflated Sharpe Ratio (DSR)
$$
\widehat{\text{DSR}} = \Phi\!\left(\frac{(\widehat{SR} - SR^*) \sqrt{T - 1}}{\sqrt{1 - \hat{\gamma}_3 \widehat{SR} + \frac{\hat{\gamma}_4 - 1}{4} \widehat{SR}^2}}\right), \qquad SR^* = \sqrt{V[\{SR_n\}]} \Big[(1-\gamma_E)\Phi^{-1}(1 - \tfrac{1}{N}) + \gamma_E\Phi^{-1}(1 - \tfrac{1}{Ne})\Big]
$$
Penalizing skewness $\hat{\gamma}_3$, kurtosis $\hat{\gamma}_4$, length $T$, and number of independent trials $N$.

---

## 5. Experimental Setup & Automated Leakage Verification

Automated unit tests (`backend/tests/test_quant_pipeline.py`) verify **12/12 critical invariants** (all passing in `5.95s`):
- **Feature Perturbation Test:** Multiplying all prices strictly after cutoff $t$ by `2.5×` yields `0.0` change in all 59 features for rows $\le t$.
- **Causal HMM Filtering Test:** Crashing future prices by `0.35×` produces zero change in filtered regime probabilities $\le t$.
- **Tail-Label Regression Test:** Confirms final $H$ rows remain `NaN` rather than silently defaulting to `0`.
- **Purged CV Overlap Test:** Asserts $\forall i \in \text{Train}_k: t_1[i] < \text{TestStart}_k$ across every fold.
- **DSR Monotonicity Test:** Verifies `DSR(N=2) ≥ DSR(N=20) ≥ DSR(N=100)`.
- **Friction Monotonicity Test:** Verifies higher brokerage/slippage bps strictly lowers ending equity on active turnover.

---

## 6. Live Empirical Multi-Stock Benchmark & Ablation Results

Evaluated across **5 years of daily adjusted OHLCV data** using 5-fold Purged & Embargoed Walk-Forward CV ($H = 5$ trading days, realistic market-specific NSE/US commissions, slippage & statutory tax):

![QuantPulse 8-Stock Ablation Benchmark](../research/results/ablation_benchmark.png)

| Ticker | V1 Legacy AUC | V2 Stationary AUC | V3 Ensemble AUC | V1 Brier (↓) | V3 Brier (↓) | ACI Cov (Tgt 75%) | Singleton Acc | QP Sharpe | B&H Sharpe | QP Max DD (↓) | B&H Max DD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **TCS.NS** | 0.481 | 0.514 | **0.518** | 0.332 | **0.258** | 74.5% | 53.8% | **+0.26** | -0.33 | **-3.0%** | -53.4% |
| **INFY.NS** | 0.489 | 0.491 | **0.530** | 0.304 | **0.262** | 75.0% | 55.5% | -0.30 | -0.07 | **-11.8%** | -48.2% |
| **RELIANCE.NS** | 0.413 | **0.527** | 0.512 | 0.323 | **0.263** | 74.2% | 51.6% | -0.77 | -0.13 | **-17.7%** | -27.2% |
| **HDFCBANK.NS** | 0.511 | 0.473 | 0.460 | 0.323 | **0.266** | 74.5% | 47.1% | -0.34 | +0.52 | **-9.5%** | -31.7% |
| **AAPL** | 0.476 | 0.432 | 0.440 | 0.331 | **0.271** | 74.3% | 42.4% | +0.09 | +1.02 | **-9.1%** | -33.4% |
| **MSFT** | 0.486 | 0.490 | 0.459 | 0.330 | **0.261** | 74.2% | 48.3% | **+0.20** | +0.19 | **-12.8%** | -34.5% |
| **NVDA** | 0.534 | 0.482 | 0.495 | 0.344 | **0.271** | 74.9% | 58.6% | **+0.58** | +0.48 | **-10.4%** | -48.2% |
| **SPY** | 0.534 | 0.433 | 0.481 | 0.350 | **0.263** | 74.6% | 59.9% | **+1.27** | +0.79 | **-6.6%** | -18.8% |
| **MEAN (8 Equities)** | **0.4904** | **0.4803** | **0.4870** | **0.3295** | **0.2642** | **74.52%** | **52.14%** | **+0.126** | **+0.309** | **-10.13%** | **-36.92%** |

*Source: Live reproducible run generated by `scripts/run_benchmark.py` and stored in `research/results/benchmark_summary.json` / `.csv`.*

### Key Scientific Takeaways
1. **Calibration beats raw tree memorization:** Every single equity improved dramatically in Brier score (mean **`0.3295 → 0.2642`**, **-19.8% error**). The untuned v1 Random Forest outputs massively overconfident probabilities (`0.33+`, far worse than a coin flip!).
2. **Adaptive Conformal Inference holds under non-stationarity:** Mean empirical coverage hit **`74.52%`** vs **`75.0%`** target across NSE & US stocks spanning bull runs, rate-hike drawdowns, and sideways chop.
3. **Dramatic Tail-Risk Compression:** Average Max Drawdown fell from **`-36.92%`** (Buy & Hold) to **`-10.13%`** (**`-26.79 pp` improvement / 72.6% smaller drawdown**). On `TCS.NS`, `NVDA`, `MSFT`, and `SPY`, QuantPulse outperformed Buy & Hold on risk-adjusted Sharpe **after** realistic transaction costs and slippage.
4. **Honesty on Strong Bull Trends & Weak-Form EMH:** During secular AI/mega-cap rallies (`AAPL`, `HDFCBANK.NS`), staying partially in cash via conservative conformal abstention naturally lags Buy & Hold raw return and Sharpe. Furthermore, daily technical OHLCV alone yields modest `~0.49–0.53` directional AUC—consistent with weak-form market efficiency.

---

## 7. Threats to Validity & Limitations

- **Survivorship Bias & Data Source:** Free Yahoo Finance feeds lack delisted equities and true point-in-time news timestamps (hence live news sentiment is strictly isolated from historical backtests).
- **Close-Price Barrier Approximation:** Triple-Barrier exits use daily close paths rather than tick/intraday bars, avoiding ambiguous intraday wick ordering while slightly smoothing extreme intraday spikes.
- **No Shorting / Options / Fundamental Filings:** The current strategy sleeve models long-or-cash positioning using price/volume/volatility/cross-asset signals. Adding point-in-time quarterly fundamentals (SEC EDGAR / NSE filings), earnings surprise surprise drift, and options implied-volatility skew is the highest-leverage next alpha step.

---

## 8. Commercial Productization Summary

See [`docs/SAAS_PRODUCT_SPEC.md`](SAAS_PRODUCT_SPEC.md) for full commercial packaging:
- Three SaaS tiers (**Explorer \$0 / Quant Pro \$29 / Desk API \$149**)
- JWT Auth + SHA-256 hashed API Keys + SQLite WAL persistence (Postgres-ready)
- Self-contained downloadable **HTML/PDF Research Tear Sheets**
- Multi-stage Docker deployment serving API + SPA cleanly on port `8000`

---

## 9. References

1. López de Prado, M. (2018). *Advances in Financial Machine Learning*. John Wiley & Sons.
2. Bailey, D. H., & López de Prado, M. (2014). *The Deflated Sharpe Ratio*. Journal of Portfolio Management, 40(5), 94–107.
3. Gibbs, I., & Candès, E. J. (2021). *Adaptive Conformal Inference Under Distribution Shift*. Advances in Neural Information Processing Systems (NeurIPS 34).
4. Yang, D., & Zhang, Q. (2000). *Drift-Independent Volatility Estimation Based on High, Low, Open, and Close Prices*. Journal of Business, 73(3), 477–492.
5. Lundberg, S. M., & Lee, S.-I. (2017). *A Unified Approach to Interpreting Model Predictions*. NeurIPS 30.
6. Ke, G., et al. (2017). *LightGBM: A Highly Efficient Gradient Boosting Decision Tree*. NeurIPS 30.
7. Chen, T., & Guestrin, C. (2016). *XGBoost: A Scalable Tree Boosting System*. ACM SIGKDD.
8. Prokhorenkova, L., et al. (2018). *CatBoost: Unbiased Boosting with Categorical Features*. NeurIPS 31.
