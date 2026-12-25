# QuantPulse v2.0 — Commercial SaaS Product Specification & Go-To-Market Blueprint

> **Product Positioning:** Institutional-grade quantitative equity regime detection, calibrated multi-model trend forecasting, uncertainty-aware abstention (Adaptive Conformal Inference), and friction-aware strategy backtesting — packaged as a modern dark-mode web terminal and REST API for retail quants, RIAs, fintech educators, and small trading desks.

---

## 1. Problem & Market Opportunity

Most retail "AI stock predictor" apps fail on three fatal dimensions:
1. **Statistical dishonesty:** Training single untuned tree models on raw non-stationary prices with random K-Fold CV leaks future information, producing fake 85–95% backtest accuracies that evaporate live.
2. **No uncertainty awareness:** Outputting binary "BUY / SELL" calls on coin-flip 51% days causes massive whipsaw losses and destroys user trust.
3. **Zero institutional risk context:** Ignoring transaction costs, slippage, statutory taxes (STT/exchange charges), market regimes, and multiple-testing overfitting (Deflated Sharpe Ratio).

**QuantPulse solves this with transparent, research-grade ML**:
- **Trust through honesty:** Purged & Embargoed Walk-Forward CV, Brier/ECE calibration curves, Deflated Sharpe Ratio haircuts, and live benchmark comparisons against naive baselines and Buy & Hold.
- **Actionable abstention:** Adaptive Conformal Inference (`{UP}`, `{DOWN}`, `{UP, DOWN} → ABSTAIN`) explicitly tells users when the market is too noisy to act.
- **Complete research-to-journal loop:** Screener → Deep Terminal → SHAP XAI → Interactive Friction Backtester → Paper Trade Journal → Exportable Institutional Tear Sheet → Programmatic API.

---

## 2. Target Customer Personas

| Persona | Core Need | Primary Modules Used | Willingness to Pay |
|---|---|---|---|
| **Active Swing / Retail Quant** | Avoid whipsaws in chop regimes; size risk objectively | Terminal, ACI Set, Triple-Barrier Plan, Screener | \$19–\$39 / mo |
| **Registered Investment Advisor (RIA) / Boutique Desk** | Client-ready equity risk memos & portfolio optimization | Tear Sheets (HTML/PDF), Portfolio Lab, Backtest DSR | \$79–\$199 / mo |
| **Fintech Apps / Algo Developers** | Programmatic regime, probability & conformal API | FastAPI REST endpoints + API Key manager | \$149–\$499 / mo |
| **University Finance / CS Labs** | Teaching leakage-free financial ML empirically | Research Benchmarks, Diagnostics, Open-source Core | Institutional license |

---

## 3. Tiered Monetization & Packaging

| Feature | Explorer (**\$0/mo**) | Quant Pro (**\$29/mo**) | Desk API (**\$149/mo**) |
|---|---|---|---|
| Daily Analyses | 3 tickers / day | Unlimited NSE & US | Unlimited + Batch API |
| Model Stack | Logistic + Regularized RF | Full LightGBM + XGBoost + CatBoost Ensemble | Ensemble + Custom Weights |
| AFML Labeling | Fixed-Horizon | Triple-Barrier + Meta-Labeling | Triple-Barrier + Custom `pt/sl` |
| Uncertainty Engine | Raw probability | Adaptive Conformal Sets (`α` tunable) | Programmatic set thresholds |
| Explainability | Top-5 indicators | Full TreeSHAP Waterfall + Domain Share | JSON SHAP attribution endpoint |
| Backtester | Basic equity curve | Interactive friction + DSR + Monte Carlo | Webhook & automated exports |
| Reports | Web preview | Branded HTML/PDF Tear Sheets | White-label research memos |
| Persistence | Local session | Cloud Watchlist, Runs, Paper Journal | Team workspace + REST API keys |

### Illustrative Year-1 Unit Economics (Target Scenario)
- **Target Blended ARPU:** \$42/month (mix of 80% Pro @ \$29 + 12% Annual Pro + 8% Desk @ \$149)
- **Infrastructure Cost per 1,000 MAU:** ~\$180–\$320/mo (2× containerized FastAPI workers + managed Postgres + Redis cache for market data; cached daily inference keeps compute near zero per repeat view)
- **Target Gross Margin:** >85% at 500+ paying subscribers (cached feature store + Parquet OHLCV reuse)
- **Break-even Subscriber Count:** ~25 paid Pro users covers core cloud & domain infrastructure.

---

## 4. Technical Readiness & Production Roadmap

### Already Implemented in v2.0
- Decoupled FastAPI v2 backend with OpenAPI `/docs`, GZip compression, CORS, and SQLite WAL persistence.
- JWT Authentication (PBKDF2-HMAC-SHA256 salted hashing) + SHA-256 hashed API Key provisioning.
- Multi-stage `Dockerfile` & `docker-compose.yml` serving built React 19 SPA from FastAPI on a single port (`8000`).
- Local Parquet caching with TTL & stale-cache fallback for resilient market data availability.
- Automated `pytest` CI suite verifying zero-leakage invariants, backtest friction, DSR math, and API CRUD.

### Phase 2 Commercial Hardening Roadmap
1. **Billing Integration:** Stripe Checkout + Customer Portal webhooks updating `users.plan` entitlements automatically.
2. **Database Migration:** Swap SQLite to PostgreSQL + TimescaleDB (drop-in via SQLAlchemy) for multi-replica horizontal scaling.
3. **Licensed Point-in-Time Data Feeds:** Upgrade from Yahoo Finance (educational) to Polygon.io / Alpaca (US) and NSE authorized vendors (India) before paid commercial launch.
4. **Celery / ARQ Worker Queue:** Pre-compute nightly scans for NIFTY 500 and S&P 500 so screener responses serve in `<50 ms`.
5. **Observability & Audit Logs:** Sentry error tracking, Prometheus latency metrics, and immutable signal timestamps for compliance audit trails.

---

## 5. Regulatory & Compliance Positioning

> **CRITICAL:** QuantPulse is architected as a **quantitative research, analytics, and educational decision-support software platform** — NOT a registered investment advisor (RIA) or automated brokerage.

- **US (SEC):** Rely on software/publisher exclusion — uniform, non-personalized statistical analytics with prominent disclosures.
- **India (SEBI):** Clearly display non-advisory disclaimers, avoid personalized buy/sell tips or guaranteed returns, and obtain appropriate SEBI IA/RA registration if later offering personalized recommendations.
- **Transparency Advantage:** Explicitly surfacing Deflated Sharpe Ratio, empirical calibration errors, and losing benchmark comparisons protects both users and the platform legally and reputationally.
