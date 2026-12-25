"""Portfolio Risk, Correlation Matrix & Markowitz / Risk-Parity Optimization Lab."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from scipy.optimize import minimize

from .data import fetch_ohlcv

EPS = 1e-12


def _port_stats(w: np.ndarray, mu: np.ndarray, cov: np.ndarray, rf: float = 0.04) -> tuple[float, float, float]:
    ret = float(w @ mu)
    vol = float(np.sqrt(max(w @ cov @ w, EPS)))
    sharpe = float((ret - rf) / (vol + EPS))
    return ret, vol, sharpe


def _solve_min_var(cov: np.ndarray) -> np.ndarray:
    n = cov.shape[0]
    w0 = np.ones(n) / n
    bounds = [(0.0, 1.0)] * n
    cons = {"type": "eq", "fun": lambda w: np.sum(w) - 1.0}
    res = minimize(lambda w: float(w @ cov @ w), w0, method="SLSQP", bounds=bounds, constraints=cons)
    return res.x if res.success else w0


def _solve_max_sharpe(mu: np.ndarray, cov: np.ndarray, rf: float = 0.04) -> np.ndarray:
    n = len(mu)
    w0 = np.ones(n) / n
    bounds = [(0.0, 1.0)] * n
    cons = {"type": "eq", "fun": lambda w: np.sum(w) - 1.0}

    def neg_sharpe(w: np.ndarray) -> float:
        r, v, s = _port_stats(w, mu, cov, rf)
        return -s

    res = minimize(neg_sharpe, w0, method="SLSQP", bounds=bounds, constraints=cons)
    return res.x if res.success else w0


def _solve_risk_parity(cov: np.ndarray) -> np.ndarray:
    n = cov.shape[0]
    w0 = np.ones(n) / n
    bounds = [(0.02, 1.0)] * n
    cons = {"type": "eq", "fun": lambda w: np.sum(w) - 1.0}

    def obj(w: np.ndarray) -> float:
        pv = np.sqrt(max(float(w @ cov @ w), EPS))
        mrc = (cov @ w) / pv
        rc = w * mrc
        target = pv / n
        return float(np.sum((rc - target) ** 2))

    res = minimize(obj, w0, method="SLSQP", bounds=bounds, constraints=cons)
    return res.x / np.sum(res.x) if res.success else w0


def analyze_portfolio(
    tickers: list[str],
    period: str = "2y",
    risk_free_rate: float = 0.04,
) -> dict[str, Any]:
    """Compute correlation heatmap, asset stats, optimal allocations, and efficient frontier."""
    clean_tickers = []
    seen = set()
    for t in tickers:
        tu = t.upper().strip()
        if tu and tu not in seen:
            seen.add(tu)
            clean_tickers.append(tu)
    if len(clean_tickers) < 2:
        raise ValueError("Please provide at least 2 distinct tickers for portfolio optimization.")
    clean_tickers = clean_tickers[:12]

    closes: dict[str, pd.Series] = {}
    errors: dict[str, str] = {}
    for t in clean_tickers:
        try:
            df = fetch_ohlcv(t, period=period)
            if len(df) >= 60:
                closes[t] = df["Close"]
        except Exception as exc:
            errors[t] = str(exc)

    if len(closes) < 2:
        raise ValueError(f"Could not fetch enough aligned history for portfolio ({errors}).")

    price_df = pd.DataFrame(closes).dropna()
    if len(price_df) < 50:
        raise ValueError("Insufficient overlapping trading days across selected tickers.")

    syms = list(price_df.columns)
    rets = np.log(price_df / price_df.shift(1)).dropna()
    mu = rets.mean().to_numpy(dtype=np.float64) * 252.0
    cov = rets.cov().to_numpy(dtype=np.float64) * 252.0
    # Slight shrinkage toward diagonal for numerical stability
    cov = 0.95 * cov + 0.05 * np.diag(np.diag(cov))

    corr = rets.corr().to_numpy(dtype=np.float64)
    n = len(syms)

    w_eq = np.ones(n) / n
    w_mv = _solve_min_var(cov)
    w_ms = _solve_max_sharpe(mu, cov, risk_free_rate)
    w_rp = _solve_risk_parity(cov)

    def pack_alloc(name: str, key: str, w: np.ndarray) -> dict[str, Any]:
        r, v, s = _port_stats(w, mu, cov, risk_free_rate)
        eq = (1.0 + (rets.to_numpy() @ w)).cumprod()
        peaks = np.maximum.accumulate(eq)
        max_dd = float(np.min((eq - peaks) / (peaks + EPS)))
        return {
            "id": key,
            "name": name,
            "ann_return_pct": round(r * 100.0, 2),
            "ann_volatility_pct": round(v * 100.0, 2),
            "sharpe": round(s, 3),
            "max_drawdown_pct": round(max_dd * 100.0, 2),
            "weights": {syms[i]: round(float(w[i] * 100.0), 2) for i in range(n)},
        }

    allocations = [
        pack_alloc("Max Sharpe (Tangency)", "max_sharpe", w_ms),
        pack_alloc("Risk Parity (Equal Risk)", "risk_parity", w_rp),
        pack_alloc("Minimum Variance", "min_var", w_mv),
        pack_alloc("Equal Weight (1/N)", "equal_weight", w_eq),
    ]

    # Sample random Dirichlet portfolios for visual Efficient Frontier cloud
    rng = np.random.default_rng(42)
    cloud = []
    for _ in range(360):
        w = rng.dirichlet(np.ones(n))
        r, v, s = _port_stats(w, mu, cov, risk_free_rate)
        cloud.append({
            "vol_pct": round(v * 100.0, 2),
            "ret_pct": round(r * 100.0, 2),
            "sharpe": round(s, 3),
        })

    asset_stats = []
    for i, sym in enumerate(syms):
        vol_i = float(np.sqrt(max(cov[i, i], EPS)))
        ret_i = float(mu[i])
        asset_stats.append({
            "ticker": sym,
            "ann_return_pct": round(ret_i * 100.0, 2),
            "ann_volatility_pct": round(vol_i * 100.0, 2),
            "sharpe": round((ret_i - risk_free_rate) / (vol_i + EPS), 3),
        })

    # Normalized equity curves for comparison (100 base)
    eq_eq = 100.0 * np.cumprod(1.0 + rets.to_numpy() @ w_eq)
    eq_ms = 100.0 * np.cumprod(1.0 + rets.to_numpy() @ w_ms)
    eq_rp = 100.0 * np.cumprod(1.0 + rets.to_numpy() @ w_rp)
    eq_mv = 100.0 * np.cumprod(1.0 + rets.to_numpy() @ w_mv)
    step = max(1, len(rets) // 200)
    curves = [
        {
            "date": str(rets.index[i].date()),
            "max_sharpe": round(float(eq_ms[i]), 2),
            "risk_parity": round(float(eq_rp[i]), 2),
            "min_var": round(float(eq_mv[i]), 2),
            "equal_weight": round(float(eq_eq[i]), 2),
        }
        for i in range(0, len(rets), step)
    ]

    return {
        "tickers": syms,
        "skipped": errors,
        "period": period,
        "trading_days": int(len(rets)),
        "risk_free_rate_pct": round(risk_free_rate * 100.0, 2),
        "asset_stats": asset_stats,
        "correlation_matrix": [[round(float(val), 3) for val in row] for row in corr],
        "allocations": allocations,
        "frontier_cloud": cloud,
        "curves": curves,
    }
