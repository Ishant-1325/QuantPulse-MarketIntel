"""QuantPulse FastAPI Backend — Institutional Quantitative ML SaaS API."""

from __future__ import annotations

import json
import logging
import os
import re
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import pandas as pd
from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from . import db
from .quant.backtest import run_backtest_suite
from .quant.data import (
    ALL_KNOWN_TICKERS,
    INDEX_UNIVERSE,
    NIFTY_UNIVERSE,
    US_UNIVERSE,
    UNIVERSES,
    fetch_market_overview_pulse,
    fetch_ohlcv,
)
from .quant.pipeline import run_full_analysis
from .quant.portfolio import analyze_portfolio
from .quant.report_export import generate_tearsheet_html
from .quant.screener import scan_tickers
from .quant.sentiment import fetch_news_sentiment

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("quantpulse")

ROOT_DIR = Path(__file__).resolve().parents[2]
RESEARCH_RESULTS_PATH = ROOT_DIR / "research" / "results" / "benchmark_summary.json"
FRONTEND_DIST = ROOT_DIR / "frontend" / "dist"

DEBUG_MODE = os.getenv("QUANTPULSE_DEBUG", "false").lower() == "true"
TICKER_REGEX = re.compile(r"^[A-Z0-9.\-^=&]{1,20}$")
RATE_LIMIT_ANALYZE = int(os.getenv("QUANTPULSE_RATE_LIMIT_ANALYZE_PER_MIN", "18"))
RATE_LIMIT_AUTH = int(os.getenv("QUANTPULSE_RATE_LIMIT_AUTH_PER_MIN", "25"))
_cors_raw = os.getenv("QUANTPULSE_CORS_ORIGINS", "http://127.0.0.1:8000,http://localhost:8000,http://localhost:5173,http://127.0.0.1:5173")
CORS_ORIGINS = [o.strip() for o in _cors_raw.split(",") if o.strip()]

_rate_buckets: dict[str, deque[float]] = defaultdict(deque)


def _check_rate_limit(bucket_key: str, max_per_min: int) -> None:
    now = time.monotonic()
    q = _rate_buckets[bucket_key]
    while q and (now - q[0]) > 60.0:
        q.popleft()
    if len(q) >= max_per_min:
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded. Please wait a minute before sending more requests.",
        )
    q.append(now)


def _validate_ticker(raw: str) -> str:
    cleaned = raw.upper().strip()
    if not TICKER_REGEX.match(cleaned):
        raise ValueError(f"Invalid ticker symbol '{raw}'. Allowed characters: A-Z, 0-9, '.', '-', '^', '&'.")
    return cleaned


@asynccontextmanager
async def _lifespan(_app: FastAPI):
    db.init_db()
    if "change-in-production" in db.JWT_SECRET:
        logger.warning("Using default development JWT secret. Set QUANTPULSE_JWT_SECRET before public deployment!")
    logger.info("QuantPulse API v2.1.0 ready (debug=%s, cache_entries=%d).", DEBUG_MODE, db.count_cached_predictions())
    yield


app = FastAPI(
    title="QuantPulse API",
    version="2.1.0",
    lifespan=_lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    description=(
        "Institutional-grade quantitative equity regime detection, triple-barrier ML ensemble, "
        "Adaptive Conformal Inference (ACI), grounded AI summaries, SHAP explainability, and friction-aware backtesting."
    ),
)

app.add_middleware(GZipMiddleware, minimum_size=1024)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "X-API-Key"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    return response


def _resolve_user_id(authorization: str | None, x_api_key: str | None = None) -> tuple[int, str]:
    """Authenticate via Bearer JWT or X-API-Key, falling back cleanly to Demo Guest."""
    if x_api_key:
        verified = db.verify_api_key(x_api_key.strip())
        if verified:
            return verified
        raise HTTPException(status_code=401, detail="Invalid API key.")
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization.split(" ", 1)[1].strip()
        payload = db.decode_access_token(token)
        if payload and "sub" in payload:
            return int(payload["sub"]), str(payload.get("plan", "free"))
    return db.get_demo_user_id(), "beta_free"


# ---------------------------------------------------------------------------
# Pydantic Schemas
# ---------------------------------------------------------------------------

class AnalyzeRequest(BaseModel):
    ticker: str = Field(default="TCS.NS", min_length=1, max_length=20)
    period: str = Field(default="5y", pattern="^(1y|2y|3y|5y|10y|max)$")
    label_method: str = Field(default="triple_barrier", pattern="^(triple_barrier|fixed_horizon)$")
    horizon: int = Field(default=5, ge=1, le=30)
    pt_mult: float = Field(default=1.5, ge=0.5, le=4.0)
    sl_mult: float = Field(default=1.5, ge=0.5, le=4.0)
    n_splits: int = Field(default=5, ge=2, le=8)
    embargo_bars: int = Field(default=5, ge=1, le=20)
    alpha: float = Field(default=0.25, ge=0.05, le=0.45)
    aci_gamma: float = Field(default=0.03, ge=0.005, le=0.15)
    initial_capital: float = Field(default=100000.0, ge=1000.0, le=100_000_000.0)
    commission_bps: float | None = Field(default=None, ge=0.0, le=100.0)
    slippage_bps: float | None = Field(default=None, ge=0.0, le=100.0)
    tax_bps: float | None = Field(default=None, ge=0.0, le=100.0)
    entry_threshold: float = Field(default=0.52, ge=0.40, le=0.80)
    meta_threshold: float = Field(default=0.50, ge=0.30, le=0.85)
    use_conformal_filter: bool = True
    vol_target_sizing: bool = True
    include_news: bool = True
    save_run: bool = True
    force_refresh: bool = False

    @field_validator("ticker")
    @classmethod
    def check_ticker(cls, v: str) -> str:
        return _validate_ticker(v)


class CompareRequest(BaseModel):
    tickers: list[str] = Field(default=["TCS.NS", "INFY.NS", "RELIANCE.NS"], min_length=2, max_length=4)
    period: str = Field(default="3y", pattern="^(1y|2y|3y|5y)$")
    horizon: int = Field(default=5, ge=1, le=21)


class RebacktestRequest(BaseModel):
    oos_replay: dict[str, Any]
    initial_capital: float = Field(default=100000.0, ge=1000.0)
    commission_bps: float = Field(default=3.0, ge=0.0, le=100.0)
    slippage_bps: float = Field(default=4.0, ge=0.0, le=100.0)
    tax_bps: float = Field(default=10.0, ge=0.0, le=100.0)
    entry_threshold: float = Field(default=0.52, ge=0.40, le=0.80)
    meta_threshold: float = Field(default=0.50, ge=0.30, le=0.85)
    use_conformal_filter: bool = True
    vol_target_sizing: bool = True


class ScreenerRequest(BaseModel):
    universe: str | None = Field(default="nifty_leaders")
    tickers: list[str] | None = None
    period: str = Field(default="3y")
    horizon: int = Field(default=5, ge=1, le=21)


class PortfolioRequest(BaseModel):
    tickers: list[str] = Field(default=["TCS.NS", "INFY.NS", "HDFCBANK.NS", "RELIANCE.NS", "ITC.NS"])
    period: str = Field(default="2y")
    risk_free_rate: float = Field(default=0.04, ge=0.0, le=0.15)


class AuthRegisterRequest(BaseModel):
    email: str
    full_name: str
    password: str


class AuthLoginRequest(BaseModel):
    email: str
    password: str


class ApiKeyRequest(BaseModel):
    name: str = "QuantPulse API Key"


class WatchlistAddRequest(BaseModel):
    ticker: str
    label: str = ""


class PaperTradeRequest(BaseModel):
    ticker: str
    direction: str = "LONG"
    quantity: float = Field(gt=0)
    entry_price: float = Field(gt=0)
    target_price: float | None = None
    stop_price: float | None = None
    signal_prob: float | None = None
    notes: str = ""


class PaperTradeCloseRequest(BaseModel):
    exit_price: float = Field(gt=0)


class AlertRequest(BaseModel):
    ticker: str
    condition_type: str = "PROB_UP_ABOVE"
    threshold: float = 0.60


# ---------------------------------------------------------------------------
# Health & Catalog
# ---------------------------------------------------------------------------

@app.get("/api/v1/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "service": "QuantPulse API",
        "version": "2.1.0",
        "cached_predictions": db.count_cached_predictions(),
    }


@app.get("/api/v1/system/status")
def system_status() -> dict[str, Any]:
    return {
        "version": "2.1.0",
        "debug_mode": DEBUG_MODE,
        "database_mode": "PostgreSQL (DATABASE_URL set)" if db.DATABASE_URL else "SQLite WAL (Local / Beta)",
        "gemini_enabled": bool(os.getenv("GEMINI_API_KEY", "").strip()),
        "cached_predictions": db.count_cached_predictions(),
        "cache_ttl_hours": round(db.PREDICTION_CACHE_TTL / 3600.0, 1),
        "rate_limit_analyze_per_min": RATE_LIMIT_ANALYZE,
        "catalog_count": len(ALL_KNOWN_TICKERS),
        "data_source": "Yahoo Finance (yfinance) — Educational / Research Use Only",
        "paid_plans_active": False,
    }


@app.get("/api/v1/search")
def search_tickers(q: str = Query(default="", max_length=40)) -> dict[str, Any]:
    query = q.strip().lower()
    items = list(ALL_KNOWN_TICKERS.values())
    if query:
        items = [
            t for t in items
            if query in t["ticker"].lower() or query in t["name"].lower() or query in t["sector"].lower()
        ]
    return {"results": items[:14]}


@app.get("/api/v1/market-overview")
def market_overview() -> dict[str, Any]:
    return {
        "items": fetch_market_overview_pulse(),
        "data_source": "Yahoo Finance (yfinance)",
        "updated_at": pd.Timestamp.utcnow().isoformat(timespec="seconds"),
    }


@app.get("/api/v1/news")
def market_news(ticker: str | None = Query(default=None, max_length=20)) -> dict[str, Any]:
    if ticker:
        t = _validate_ticker(ticker)
        return fetch_news_sentiment(t, max_items=12)
    # Aggregated market news across bellwethers
    bellwethers = ["TCS.NS", "RELIANCE.NS", "HDFCBANK.NS", "NVDA", "AAPL", "MSFT"]
    combined: list[dict[str, Any]] = []
    agg_scores: list[float] = []
    for sym in bellwethers:
        snap = fetch_news_sentiment(sym, max_items=4)
        for art in snap.get("articles", []):
            combined.append({**art, "ticker": sym})
            agg_scores.append(float(art["score"]))
    mean_s = sum(agg_scores) / len(agg_scores) if agg_scores else 0.0
    lbl = "Bullish" if mean_s >= 0.10 else ("Bearish" if mean_s <= -0.10 else "Neutral")
    return {
        "ticker": "GLOBAL",
        "aggregate_score": round(mean_s, 3),
        "sentiment_label": lbl,
        "article_count": len(combined),
        "bullish_count": sum(1 for a in combined if a["label"] == "Bullish"),
        "bearish_count": sum(1 for a in combined if a["label"] == "Bearish"),
        "neutral_count": sum(1 for a in combined if a["label"] == "Neutral"),
        "articles": combined[:24],
        "live_only_note": "Aggregated live headlines for market context only; excluded from historical training to prevent look-ahead bias.",
    }


@app.get("/api/v1/catalog")
def get_catalog() -> dict[str, Any]:
    return {
        "universes": UNIVERSES,
        "all_tickers": NIFTY_UNIVERSE + US_UNIVERSE + INDEX_UNIVERSE,
        "plans": [],
        "beta_notice": "Paid subscriptions are intentionally disabled during Research Beta pending licensed commercial market data.",
    }


# ---------------------------------------------------------------------------
# Core Quant Pipeline Endpoints (with Prediction Cache + Rate Limiting)
# ---------------------------------------------------------------------------

@app.post("/api/v1/analyze")
def analyze(
    req: AnalyzeRequest,
    request: Request,
    authorization: str | None = Header(default=None),
    x_api_key: str | None = Header(default=None),
) -> dict[str, Any]:
    client_ip = request.client.host if request.client else "local"
    _check_rate_limit(f"analyze:{client_ip}", RATE_LIMIT_ANALYZE)
    uid, _ = _resolve_user_id(authorization, x_api_key)

    use_cache = (
        not req.force_refresh
        and req.commission_bps is None
        and req.slippage_bps is None
        and req.tax_bps is None
        and req.pt_mult == 1.5
        and req.sl_mult == 1.5
        and req.n_splits == 5
        and req.use_conformal_filter
        and req.vol_target_sizing
    )
    cache_key = db.make_prediction_cache_key(req.ticker, req.period, req.label_method, req.horizon, req.alpha)

    if use_cache:
        cached = db.get_cached_prediction(cache_key)
        if cached is not None:
            payload, updated_ts = cached
            payload["cache_hit"] = True
            payload["cache_age_sec"] = int(max(time.time() - updated_ts, 0))
            return payload

    try:
        result = run_full_analysis(
            ticker=req.ticker,
            period=req.period,
            label_method=req.label_method,
            horizon=req.horizon,
            pt_mult=req.pt_mult,
            sl_mult=req.sl_mult,
            n_splits=req.n_splits,
            embargo_bars=req.embargo_bars,
            alpha=req.alpha,
            aci_gamma=req.aci_gamma,
            initial_capital=req.initial_capital,
            commission_bps=req.commission_bps,
            slippage_bps=req.slippage_bps,
            tax_bps=req.tax_bps,
            entry_threshold=req.entry_threshold,
            meta_threshold=req.meta_threshold,
            use_conformal_filter=req.use_conformal_filter,
            vol_target_sizing=req.vol_target_sizing,
            include_news=req.include_news,
            force_refresh=req.force_refresh,
        )
        result["cache_hit"] = False
        result["cache_age_sec"] = 0
        if req.save_run:
            run_id = db.save_analysis_run(uid, result)
            result["run_id"] = run_id
            try:
                db.log_prediction_snapshot(uid, result)
            except Exception as exc:
                logger.warning("Prediction log skipped: %s", exc)
        if use_cache:
            try:
                db.set_cached_prediction(cache_key, req.ticker, result)
            except Exception as exc:
                logger.warning("Cache write skipped: %s", exc)
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Analysis failed for %s", req.ticker)
        msg = f"Pipeline error: {exc}" if DEBUG_MODE else "Analysis pipeline encountered an error. Please try another ticker or retry."
        raise HTTPException(status_code=500, detail=msg) from exc


@app.post("/api/v1/compare")
def compare_stocks(req: CompareRequest, request: Request) -> dict[str, Any]:
    client_ip = request.client.host if request.client else "local"
    _check_rate_limit(f"compare:{client_ip}", 10)
    clean_syms = []
    seen = set()
    for t in req.tickers:
        v = _validate_ticker(t)
        if v not in seen:
            seen.add(v)
            clean_syms.append(v)
    if len(clean_syms) < 2:
        raise HTTPException(status_code=400, detail="Provide at least 2 distinct tickers to compare.")

    items: list[dict[str, Any]] = []
    series_map: dict[str, pd.Series] = {}
    for sym in clean_syms[:4]:
        ck = db.make_prediction_cache_key(sym, req.period, "triple_barrier", req.horizon, 0.25)
        cached = db.get_cached_prediction(ck)
        if cached:
            res = cached[0]
        else:
            res = run_full_analysis(
                ticker=sym,
                period=req.period,
                label_method="triple_barrier",
                horizon=req.horizon,
                n_splits=4,
                include_news=False,
                fast_mode=True,
            )
            try:
                db.set_cached_prediction(ck, sym, res)
            except Exception:
                pass

        qp = res["backtest"]["strategies"][0]
        ens = res["models"]["ensemble_metrics"]
        ai = res.get("ai_analysis") or {}
        items.append({
            "ticker": sym,
            "name": res["meta"]["name"],
            "sector": res["meta"]["sector"],
            "currency_symbol": res["meta"]["currency_symbol"],
            "price": res["quote"]["price"],
            "change_1d_pct": res["quote"]["change_1d_pct"],
            "change_21d_pct": res["quote"]["change_21d_pct"],
            "outlook": ai.get("outlook", res["forecast"]["action_signal"]),
            "prob_up": res["forecast"]["prob_up"],
            "risk_score": ai.get("risk_score", 50),
            "risk_level": ai.get("risk_level", "Moderate"),
            "regime_name": res["regime"]["current"]["short"],
            "regime_color": res["regime"]["current"]["color"],
            "conformal_verdict": res["forecast"]["conformal"]["verdict"],
            "ann_vol_pct": ai.get("annualized_vol_pct", 20.0),
            "roc_auc": ens["roc_auc"],
            "brier_score": ens["brier_score"],
            "sharpe": qp["sharpe"],
            "max_drawdown_pct": qp["max_drawdown_pct"],
            "summary": ai.get("summary", ""),
        })
        try:
            df = fetch_ohlcv(sym, period="1y")
            series_map[sym] = (df["Close"] / float(df["Close"].iloc[0])) * 100.0
        except Exception:
            pass

    norm_chart: list[dict[str, Any]] = []
    if series_map:
        aligned = pd.DataFrame(series_map).dropna()
        step = max(1, len(aligned) // 120)
        for i in range(0, len(aligned), step):
            row: dict[str, Any] = {"date": str(aligned.index[i].date())}
            for sym in aligned.columns:
                row[sym] = round(float(aligned.iloc[i][sym]), 2)
            norm_chart.append(row)

    return {"items": items, "normalized_chart": norm_chart, "period": req.period, "horizon": req.horizon}


@app.get("/api/v1/predictions/accuracy")
def prediction_accuracy() -> dict[str, Any]:
    """Evaluate persisted past prediction snapshots against latest realized market closes."""
    logs = db.list_prediction_logs(limit=60)
    today_str = pd.Timestamp.utcnow().strftime("%Y-%m-%d")
    price_cache: dict[str, pd.Series] = {}

    evaluated = 0
    correct = 0
    brier_terms: list[float] = []
    rows: list[dict[str, Any]] = []

    for rec in logs:
        sym = rec["ticker"]
        item = dict(rec)
        if rec["target_date"] <= today_str:
            if sym not in price_cache:
                try:
                    price_cache[sym] = fetch_ohlcv(sym, period="6mo")["Close"]
                except Exception:
                    price_cache[sym] = pd.Series(dtype=float)
            s = price_cache[sym]
            if not s.empty:
                t_dt = pd.Timestamp(rec["target_date"])
                sub = s.loc[s.index >= t_dt]
                if not sub.empty:
                    ev_price = float(sub.iloc[0])
                    ret_pct = ((ev_price / float(rec["base_price"])) - 1.0) * 100.0
                    actual_up = 1 if ret_pct > 0 else 0
                    pred_up = 1 if rec["predicted_dir"] == "UP" else 0
                    is_ok = actual_up == pred_up
                    item["status"] = "EVALUATED"
                    item["evaluated_price"] = round(ev_price, 2)
                    item["actual_return_pct"] = round(ret_pct, 2)
                    item["actual_dir"] = "UP" if actual_up == 1 else "DOWN"
                    item["is_correct"] = is_ok
                    evaluated += 1
                    correct += int(is_ok)
                    brier_terms.append((float(rec["prob_up"]) - float(actual_up)) ** 2)
                else:
                    item["status"] = "PENDING"
            else:
                item["status"] = "PENDING"
        else:
            item["status"] = "PENDING"
        rows.append(item)

    return {
        "total_logged": len(logs),
        "evaluated_count": evaluated,
        "pending_count": len(logs) - evaluated,
        "hit_rate_pct": round(100.0 * correct / evaluated, 1) if evaluated else None,
        "live_brier_score": round(sum(brier_terms) / len(brier_terms), 4) if brier_terms else None,
        "records": rows,
    }


@app.post("/api/v1/backtest/replay")
def replay_backtest(req: RebacktestRequest) -> dict[str, Any]:
    """Instant interactive backtest simulation when users drag friction/threshold sliders."""
    r = req.oos_replay
    try:
        dates = pd.to_datetime(r["dates"])
        close = pd.Series(r["close"], index=dates, dtype=float)
        bench = pd.Series(r["benchmark"], index=dates, dtype=float)
        cal_p = pd.Series(r["cal_prob_up"], index=dates, dtype=float).to_numpy()
        meta_p = pd.Series(r["meta_prob"], index=dates, dtype=float).to_numpy()
        reg = pd.Series(r["regimes"], index=dates, dtype=int)
        sma20 = pd.Series(r["sma20"], index=dates, dtype=float)
        sma50 = pd.Series(r["sma50"], index=dates, dtype=float)

        return run_backtest_suite(
            dates=dates,
            close_series=close,
            cal_prob_up=cal_p,
            meta_prob=meta_p,
            conformal_signals=list(r["conformal_signals"]),
            regime_series=reg,
            sma20=sma20,
            sma50=sma50,
            benchmark_close=bench,
            initial_capital=req.initial_capital,
            commission_bps=req.commission_bps,
            slippage_bps=req.slippage_bps,
            tax_bps=req.tax_bps,
            entry_threshold=req.entry_threshold,
            meta_threshold=req.meta_threshold,
            use_conformal_filter=req.use_conformal_filter,
            vol_target_sizing=req.vol_target_sizing,
            n_trials=int(r.get("n_trials", 8)),
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Replay error: {exc}") from exc


@app.post("/api/v1/screener")
def run_screener(req: ScreenerRequest, authorization: str | None = Header(default=None)) -> dict[str, Any]:
    uid, _ = _resolve_user_id(authorization)
    if req.tickers:
        tickers = req.tickers
    elif req.universe == "watchlist":
        tickers = [w["ticker"] for w in db.get_watchlist(uid)]
    elif req.universe and req.universe in UNIVERSES:
        tickers = [t["ticker"] for t in UNIVERSES[req.universe]["tickers"][:8]]
    else:
        tickers = [t["ticker"] for t in NIFTY_UNIVERSE[:7]]
    return scan_tickers(tickers=tickers, period=req.period, horizon=req.horizon)


@app.post("/api/v1/portfolio")
def run_portfolio(req: PortfolioRequest) -> dict[str, Any]:
    try:
        return analyze_portfolio(req.tickers, period=req.period, risk_free_rate=req.risk_free_rate)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/v1/sentiment/{ticker}")
def get_sentiment(ticker: str) -> dict[str, Any]:
    return fetch_news_sentiment(ticker, max_items=10)


@app.get("/api/v1/research/benchmarks")
def get_research_benchmarks() -> dict[str, Any]:
    if RESEARCH_RESULTS_PATH.exists():
        return json.loads(RESEARCH_RESULTS_PATH.read_text(encoding="utf-8"))
    return {
        "status": "pending",
        "message": "Run `python scripts/run_benchmark.py` to generate live multi-stock ablation benchmarks.",
        "tickers": [],
    }


@app.get("/api/v1/runs/{run_id}/tearsheet", response_class=HTMLResponse)
def download_tearsheet(run_id: int) -> HTMLResponse:
    payload = db.get_analysis_run(run_id)
    if not payload:
        raise HTTPException(status_code=404, detail="Analysis run not found.")
    html_doc = generate_tearsheet_html(payload)
    ticker = payload["meta"]["ticker"]
    return HTMLResponse(
        content=html_doc,
        headers={"Content-Disposition": f'inline; filename="QuantPulse_{ticker}_TearSheet.html"'},
    )


@app.get("/api/v1/runs/{run_id}/json")
def download_run_json(run_id: int) -> JSONResponse:
    payload = db.get_analysis_run(run_id)
    if not payload:
        raise HTTPException(status_code=404, detail="Analysis run not found.")
    return JSONResponse(content=payload)


# ---------------------------------------------------------------------------
# SaaS Auth, API Keys, Watchlist, History, Paper Trades & Alerts
# ---------------------------------------------------------------------------

@app.post("/api/v1/auth/register")
def register(req: AuthRegisterRequest, request: Request) -> dict[str, Any]:
    client_ip = request.client.host if request.client else "local"
    _check_rate_limit(f"auth:{client_ip}", RATE_LIMIT_AUTH)
    try:
        return db.register_user(req.email, req.full_name, req.password)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/v1/auth/login")
def login(req: AuthLoginRequest, request: Request) -> dict[str, Any]:
    client_ip = request.client.host if request.client else "local"
    _check_rate_limit(f"auth:{client_ip}", RATE_LIMIT_AUTH)
    try:
        return db.authenticate_user(req.email, req.password)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc


@app.get("/api/v1/account/keys")
def get_keys(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    uid, plan = _resolve_user_id(authorization)
    return {"plan": plan, "keys": db.list_user_api_keys(uid)}


@app.post("/api/v1/account/keys")
def create_key(req: ApiKeyRequest, authorization: str | None = Header(default=None)) -> dict[str, Any]:
    uid, _ = _resolve_user_id(authorization)
    return db.create_user_api_key(uid, req.name)


@app.get("/api/v1/runs")
def list_runs(limit: int = Query(default=20, le=50), authorization: str | None = Header(default=None)) -> dict[str, Any]:
    uid, _ = _resolve_user_id(authorization)
    return {"runs": db.list_analysis_runs(uid, limit=limit)}


@app.get("/api/v1/runs/{run_id}")
def get_run(run_id: int) -> dict[str, Any]:
    payload = db.get_analysis_run(run_id)
    if not payload:
        raise HTTPException(status_code=404, detail="Run not found.")
    return payload


@app.get("/api/v1/watchlist")
def get_watchlist(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    uid, _ = _resolve_user_id(authorization)
    return {"items": db.get_watchlist(uid)}


@app.post("/api/v1/watchlist")
def add_watchlist(req: WatchlistAddRequest, authorization: str | None = Header(default=None)) -> dict[str, Any]:
    uid, _ = _resolve_user_id(authorization)
    return {"items": db.add_watchlist_item(uid, req.ticker, req.label)}


@app.delete("/api/v1/watchlist/{ticker}")
def del_watchlist(ticker: str, authorization: str | None = Header(default=None)) -> dict[str, Any]:
    uid, _ = _resolve_user_id(authorization)
    return {"items": db.remove_watchlist_item(uid, ticker)}


@app.get("/api/v1/paper-trades")
def get_paper_trades(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    uid, _ = _resolve_user_id(authorization)
    trades = db.list_paper_trades(uid)
    # Mark-to-market open trades using cached OHLCV if available
    price_cache: dict[str, float] = {}
    for t in trades:
        if t["status"] == "OPEN":
            sym = t["ticker"]
            if sym not in price_cache:
                try:
                    df = fetch_ohlcv(sym, period="1mo")
                    price_cache[sym] = float(df["Close"].iloc[-1])
                except Exception:
                    price_cache[sym] = float(t["entry_price"])
            cur_p = price_cache[sym]
            t["current_price"] = round(cur_p, 2)
        else:
            cur_p = float(t["current_price"] or t["entry_price"])
        sign = 1.0 if t["direction"] == "LONG" else -1.0
        pnl = sign * (cur_p - float(t["entry_price"])) * float(t["quantity"])
        ret_pct = sign * ((cur_p / float(t["entry_price"])) - 1.0) * 100.0
        t["unrealized_pnl"] = round(pnl, 2)
        t["return_pct"] = round(ret_pct, 2)
    return {"trades": trades}


@app.post("/api/v1/paper-trades")
def add_paper_trade(req: PaperTradeRequest, authorization: str | None = Header(default=None)) -> dict[str, Any]:
    uid, _ = _resolve_user_id(authorization)
    return db.create_paper_trade(uid, req.model_dump())


@app.post("/api/v1/paper-trades/{trade_id}/close")
def close_trade(trade_id: int, req: PaperTradeCloseRequest, authorization: str | None = Header(default=None)) -> dict[str, Any]:
    uid, _ = _resolve_user_id(authorization)
    row = db.close_paper_trade(uid, trade_id, req.exit_price)
    if not row:
        raise HTTPException(status_code=404, detail="Trade not found.")
    return row


@app.get("/api/v1/alerts")
def get_alerts(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    uid, _ = _resolve_user_id(authorization)
    return {"alerts": db.list_alerts(uid)}


@app.post("/api/v1/alerts")
def add_alert(req: AlertRequest, authorization: str | None = Header(default=None)) -> dict[str, Any]:
    uid, _ = _resolve_user_id(authorization)
    return db.create_alert(uid, req.ticker, req.condition_type, req.threshold)


@app.delete("/api/v1/alerts/{alert_id}")
def remove_alert(alert_id: int, authorization: str | None = Header(default=None)) -> dict[str, Any]:
    uid, _ = _resolve_user_id(authorization)
    db.delete_alert(uid, alert_id)
    return {"deleted": True}


# ---------------------------------------------------------------------------
# Serve built React SPA when present (single-container production deployment)
# ---------------------------------------------------------------------------

if (FRONTEND_DIST / "assets").exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST / "assets")), name="assets")


@app.get("/{full_path:path}")
def serve_spa(full_path: str):
    if full_path.startswith("api/") or full_path in {"docs", "redoc", "openapi.json"}:
        raise HTTPException(status_code=404, detail="Not found")
    candidate = FRONTEND_DIST / full_path
    if full_path and candidate.is_file():
        return FileResponse(str(candidate))
    index_file = FRONTEND_DIST / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    return {"message": "QuantPulse API v2.0.0 running. Start the Vite frontend or visit /docs."}
