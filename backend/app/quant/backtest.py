"""Institutional friction-aware backtester, DSR/PSR risk metrics & Monte Carlo bootstrap."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import kurtosis, norm, skew

EPS = 1e-12
EULER_GAMMA = 0.5772156649015329


def _compute_sharpe(daily_rets: np.ndarray, rf_annual: float = 0.0) -> float:
    if len(daily_rets) < 5:
        return 0.0
    excess = daily_rets - (rf_annual / 252.0)
    sd = float(np.std(excess, ddof=1))
    if sd < EPS:
        return 0.0
    return float(np.mean(excess) / sd * np.sqrt(252.0))


def probabilistic_sharpe_ratio(daily_rets: np.ndarray, sr_benchmark_daily: float = 0.0) -> float:
    """PSR (Bailey & López de Prado 2012): P(true SR > sr_benchmark)."""
    n = len(daily_rets)
    if n < 15:
        return 0.5
    sd = float(np.std(daily_rets, ddof=1))
    if sd < EPS:
        return 0.5
    sr_hat = float(np.mean(daily_rets) / sd)
    g3 = float(skew(daily_rets, bias=False)) if n > 3 else 0.0
    g4 = float(kurtosis(daily_rets, fisher=False, bias=False)) if n > 4 else 3.0
    denom_sq = max(1.0 - g3 * sr_hat + ((g4 - 1.0) / 4.0) * (sr_hat ** 2), 1e-6)
    z = (sr_hat - sr_benchmark_daily) * np.sqrt(n - 1.0) / np.sqrt(denom_sq)
    return float(norm.cdf(z))


def deflated_sharpe_ratio(
    daily_rets: np.ndarray,
    n_trials: int = 8,
    sr_std_trials_annual: float = 0.45,
) -> dict[str, float]:
    """
    Deflated Sharpe Ratio (DSR, Bailey & López de Prado 2014).
    Adjusts observed Sharpe Ratio for multiple testing (n_trials), non-normality
    (skewness & kurtosis), and track-record length.
    """
    n = len(daily_rets)
    if n < 20 or n_trials < 2:
        psr_val = probabilistic_sharpe_ratio(daily_rets, 0.0)
        return {"dsr": round(psr_val, 4), "psr": round(psr_val, 4), "expected_max_sr_annual": 0.0}

    # Expected max Sharpe under null across n_trials independent configs
    sr_std_daily = sr_std_trials_annual / np.sqrt(252.0)
    z1 = float(norm.ppf(1.0 - 1.0 / n_trials))
    z2 = float(norm.ppf(1.0 - 1.0 / (n_trials * np.e)))
    sr_star_daily = sr_std_daily * ((1.0 - EULER_GAMMA) * z1 + EULER_GAMMA * z2)

    psr_val = probabilistic_sharpe_ratio(daily_rets, 0.0)
    dsr_val = probabilistic_sharpe_ratio(daily_rets, sr_star_daily)
    return {
        "dsr": round(dsr_val, 4),
        "psr": round(psr_val, 4),
        "expected_max_sr_annual": round(sr_star_daily * np.sqrt(252.0), 3),
    }


def _strategy_metrics(
    equity: np.ndarray,
    daily_rets: np.ndarray,
    bench_rets: np.ndarray,
    positions: np.ndarray,
    total_cost_paid: float,
    initial_capital: float,
    n_trials: int,
) -> dict[str, Any]:
    n = len(daily_rets)
    years = max(n / 252.0, 1e-4)
    total_ret = float((equity[-1] / initial_capital) - 1.0) if initial_capital > 0 else 0.0
    cagr = float((max(equity[-1] / initial_capital, 1e-4)) ** (1.0 / years) - 1.0)
    ann_vol = float(np.std(daily_rets, ddof=1) * np.sqrt(252.0)) if n > 2 else 0.0
    sharpe = _compute_sharpe(daily_rets)

    downside = daily_rets[daily_rets < 0.0]
    down_std = float(np.std(downside, ddof=1) * np.sqrt(252.0)) if len(downside) > 2 else ann_vol
    sortino = float((np.mean(daily_rets) * 252.0) / (down_std + EPS))

    peaks = np.maximum.accumulate(equity)
    dd = (equity - peaks) / (peaks + EPS)
    max_dd = float(np.min(dd))
    calmar = float(cagr / abs(max_dd)) if max_dd < -1e-4 else 0.0

    # Max drawdown duration in trading bars
    dd_dur = 0
    cur_dur = 0
    for val in dd:
        if val < -1e-5:
            cur_dur += 1
            dd_dur = max(dd_dur, cur_dur)
        else:
            cur_dur = 0

    # VaR & CVaR (95%) daily historical
    var95 = float(np.quantile(daily_rets, 0.05)) if n > 10 else 0.0
    tail = daily_rets[daily_rets <= var95]
    cvar95 = float(np.mean(tail)) if len(tail) else var95

    # Beta & Alpha vs Buy-and-Hold / Benchmark
    if len(bench_rets) == n and np.var(bench_rets) > EPS:
        beta = float(np.cov(daily_rets, bench_rets)[0, 1] / np.var(bench_rets))
        alpha_ann = float((np.mean(daily_rets) - beta * np.mean(bench_rets)) * 252.0)
    else:
        beta = 0.0
        alpha_ann = 0.0

    exposure_pct = float(np.mean(positions > 1e-4) * 100.0)
    turnover = float(np.sum(np.abs(np.diff(np.concatenate([[0.0], positions])))))
    active_days = daily_rets[positions > 1e-4]
    win_rate = float(np.mean(active_days > 0.0)) if len(active_days) else 0.0
    pos_sum = float(np.sum(active_days[active_days > 0.0]))
    neg_sum = float(np.abs(np.sum(active_days[active_days < 0.0])))
    profit_factor = float(pos_sum / neg_sum) if neg_sum > EPS else (2.5 if pos_sum > 0 else 0.0)

    dsr_info = deflated_sharpe_ratio(daily_rets, n_trials=n_trials)

    return {
        "final_equity": round(float(equity[-1]), 2),
        "total_return_pct": round(total_ret * 100.0, 2),
        "cagr_pct": round(cagr * 100.0, 2),
        "ann_volatility_pct": round(ann_vol * 100.0, 2),
        "sharpe": round(sharpe, 3),
        "sortino": round(sortino, 3),
        "calmar": round(calmar, 3),
        "max_drawdown_pct": round(max_dd * 100.0, 2),
        "max_dd_duration_days": int(dd_dur),
        "var_95_pct": round(var95 * 100.0, 2),
        "cvar_95_pct": round(cvar95 * 100.0, 2),
        "beta": round(beta, 3),
        "alpha_ann_pct": round(alpha_ann * 100.0, 2),
        "exposure_pct": round(exposure_pct, 1),
        "turnover_x": round(turnover, 2),
        "total_cost_paid": round(total_cost_paid, 2),
        "win_rate_pct": round(win_rate * 100.0, 1),
        "profit_factor": round(min(profit_factor, 9.99), 2),
        "psr": dsr_info["psr"],
        "dsr": dsr_info["dsr"],
        "expected_max_sr": dsr_info["expected_max_sr_annual"],
    }


def _simulate_position_series(
    dates: pd.DatetimeIndex,
    close: np.ndarray,
    positions: np.ndarray,
    one_way_cost_rate: float,
    initial_capital: float,
    bench_rets: np.ndarray,
    n_trials: int,
    regimes: np.ndarray | None = None,
    convictions: np.ndarray | None = None,
    build_ledger: bool = False,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict[str, Any], list[dict[str, Any]]]:
    """
    Causal daily simulation: position decided at close t earns return from close t -> close t+1.
    Costs charged strictly on |pos[t] - pos[t-1]| turnover!
    """
    n = len(close)
    asset_rets = np.zeros(n, dtype=np.float64)
    if n > 1:
        asset_rets[1:] = (close[1:] / (close[:-1] + EPS)) - 1.0

    # Position held during day t (from t-1 close to t close) is positions[t-1]
    held = np.zeros(n, dtype=np.float64)
    if n > 1:
        held[1:] = positions[:-1]

    trades = np.abs(np.diff(np.concatenate([[0.0], positions])))
    cost_drag = np.zeros(n, dtype=np.float64)
    if n > 1:
        cost_drag[1:] = trades[:-1] * one_way_cost_rate

    strat_rets = held * asset_rets - cost_drag
    equity = initial_capital * np.cumprod(1.0 + strat_rets)
    total_cost_paid = float(np.sum(cost_drag * initial_capital))

    # Drawdown curve
    peaks = np.maximum.accumulate(equity)
    dd_curve = (equity - peaks) / (peaks + EPS) * 100.0

    metrics = _strategy_metrics(
        equity, strat_rets, bench_rets, held, total_cost_paid, initial_capital, n_trials
    )

    ledger: list[dict[str, Any]] = []
    if build_ledger:
        regime_names = {0: "Bear / High-Vol", 1: "Sideways / Chop", 2: "Bull / Low-Vol"}
        in_trade = False
        entry_i = 0
        entry_price = 0.0
        entry_size = 0.0
        entry_eq = equity[0]
        for i in range(n):
            p_now = held[i]
            if not in_trade and p_now > 1e-4:
                in_trade = True
                entry_i = max(i - 1, 0)
                entry_price = float(close[entry_i])
                entry_size = float(p_now)
                entry_eq = float(equity[entry_i])
            elif in_trade and (p_now <= 1e-4 or i == n - 1):
                exit_price = float(close[i])
                gross_ret = (exit_price / (entry_price + EPS)) - 1.0
                net_ret = (float(equity[i]) / (entry_eq + EPS)) - 1.0
                cost_pct = gross_ret * entry_size - net_ret
                reg_id = int(regimes[entry_i]) if regimes is not None else 1
                conv_val = float(convictions[entry_i]) if convictions is not None else entry_size
                ledger.append({
                    "id": len(ledger) + 1,
                    "entry_date": str(dates[entry_i].date()),
                    "exit_date": str(dates[i].date()),
                    "holding_days": max(i - entry_i, 1),
                    "direction": "LONG",
                    "size_pct": round(entry_size * 100.0, 1),
                    "entry_price": round(entry_price, 2),
                    "exit_price": round(exit_price, 2),
                    "gross_return_pct": round(gross_ret * 100.0, 2),
                    "cost_pct": round(max(cost_pct, 0.0) * 100.0, 3),
                    "net_return_pct": round(net_ret * 100.0, 2),
                    "pnl": round(float(equity[i] - entry_eq), 2),
                    "regime": regime_names.get(reg_id, "Sideways"),
                    "conviction": round(conv_val, 3),
                    "status": "OPEN" if (i == n - 1 and p_now > 1e-4) else "CLOSED",
                })
                in_trade = False

    return equity, dd_curve, strat_rets, metrics, ledger


def monte_carlo_bootstrap(
    daily_rets: np.ndarray,
    initial_capital: float = 100000.0,
    n_sims: int = 800,
    block_size: int = 5,
    horizon_days: int | None = None,
    seed: int = 42,
) -> dict[str, Any]:
    """Circular block bootstrap preserving return autocorrelation & volatility clustering."""
    n = len(daily_rets)
    if n < 20:
        return {"paths": [], "prob_profit_pct": 50.0, "prob_drawdown_20_pct": 0.0, "median_final": initial_capital}

    h = min(int(horizon_days or n), 252)
    rng = np.random.default_rng(seed)
    n_blocks = int(np.ceil(h / block_size))
    finals = np.zeros(n_sims, dtype=np.float64)
    dd20_hits = 0

    # Sample trajectories matrix (n_sims, h)
    eq_paths = np.zeros((n_sims, h), dtype=np.float64)
    for s in range(n_sims):
        starts = rng.integers(0, max(n - block_size, 1), size=n_blocks)
        idx = np.concatenate([np.arange(st, st + block_size) % n for st in starts])[:h]
        sim_r = daily_rets[idx]
        eq = initial_capital * np.cumprod(1.0 + sim_r)
        eq_paths[s] = eq
        finals[s] = eq[-1]
        peaks = np.maximum.accumulate(eq)
        if np.min((eq - peaks) / (peaks + EPS)) <= -0.20:
            dd20_hits += 1

    # Downsample chart steps to ~48 evenly spaced points
    steps = np.unique(np.linspace(0, h - 1, min(h, 48), dtype=int))
    quantiles = np.quantile(eq_paths[:, steps], [0.05, 0.25, 0.50, 0.75, 0.95], axis=0)
    fan = []
    for k, day_i in enumerate(steps):
        fan.append({
            "day": int(day_i + 1),
            "p5": round(float(quantiles[0, k]), 0),
            "p25": round(float(quantiles[1, k]), 0),
            "p50": round(float(quantiles[2, k]), 0),
            "p75": round(float(quantiles[3, k]), 0),
            "p95": round(float(quantiles[4, k]), 0),
        })

    return {
        "n_simulations": n_sims,
        "block_size": block_size,
        "horizon_days": h,
        "prob_profit_pct": round(float(np.mean(finals > initial_capital) * 100.0), 1),
        "prob_drawdown_20_pct": round(float(100.0 * dd20_hits / n_sims), 1),
        "p5_final": round(float(np.quantile(finals, 0.05)), 2),
        "median_final": round(float(np.median(finals)), 2),
        "p95_final": round(float(np.quantile(finals, 0.95)), 2),
        "fan": fan,
    }


def run_backtest_suite(
    dates: pd.DatetimeIndex,
    close_series: pd.Series,
    cal_prob_up: np.ndarray,
    meta_prob: np.ndarray,
    conformal_signals: list[str],
    regime_series: pd.Series,
    sma20: pd.Series,
    sma50: pd.Series,
    benchmark_close: pd.Series | None = None,
    initial_capital: float = 100000.0,
    commission_bps: float = 3.0,
    slippage_bps: float = 4.0,
    tax_bps: float = 10.0,
    entry_threshold: float = 0.52,
    meta_threshold: float = 0.50,
    use_conformal_filter: bool = True,
    vol_target_sizing: bool = True,
    n_trials: int = 8,
) -> dict[str, Any]:
    """Run comparative multi-strategy out-of-sample backtest with realistic friction."""
    close = close_series.reindex(dates).ffill().to_numpy(dtype=np.float64)
    n = len(close)
    one_way_cost = (commission_bps + slippage_bps + tax_bps * 0.5) / 10000.0

    # Asset Buy & Hold returns (used as base Beta/Alpha reference if index missing)
    bh_asset_rets = np.zeros(n, dtype=np.float64)
    if n > 1:
        bh_asset_rets[1:] = (close[1:] / (close[:-1] + EPS)) - 1.0

    if benchmark_close is not None and benchmark_close.reindex(dates).notna().sum() > n * 0.6:
        b_vals = benchmark_close.reindex(dates).ffill().bfill().to_numpy(dtype=np.float64)
        idx_rets = np.zeros(n, dtype=np.float64)
        idx_rets[1:] = (b_vals[1:] / (b_vals[:-1] + EPS)) - 1.0
    else:
        idx_rets = bh_asset_rets

    # 1) Buy & Hold (100% invested from day 0)
    pos_bh = np.ones(n, dtype=np.float64)
    eq_bh, dd_bh, _, m_bh, _ = _simulate_position_series(
        dates, close, pos_bh, one_way_cost, initial_capital, idx_rets, n_trials=1
    )

    # 2) Legacy Rule: SMA-20 > SMA-50
    s20 = sma20.reindex(dates).to_numpy(dtype=np.float64)
    s50 = sma50.reindex(dates).to_numpy(dtype=np.float64)
    pos_sma = np.where(np.isfinite(s20) & np.isfinite(s50) & (s20 > s50), 1.0, 0.0)
    eq_sma, dd_sma, _, m_sma, _ = _simulate_position_series(
        dates, close, pos_sma, one_way_cost, initial_capital, idx_rets, n_trials=1
    )

    # 3) Primary ML Raw (long when calibrated prob >= 0.50, fixed 100% size)
    pos_raw = (cal_prob_up >= 0.50).astype(np.float64)
    eq_raw, dd_raw, _, m_raw, _ = _simulate_position_series(
        dates, close, pos_raw, one_way_cost, initial_capital, idx_rets, n_trials=n_trials
    )

    # 4) QuantPulse Meta + Conformal ACI + Optional Regime/Conviction Sizing
    reg_arr = regime_series.reindex(dates).fillna(1).astype(int).to_numpy()
    pos_qp = np.zeros(n, dtype=np.float64)
    # Trailing causal 21d volatility for vol-targeting
    vol21 = pd.Series(bh_asset_rets).rolling(21, min_periods=5).std().fillna(0.015).to_numpy() * np.sqrt(252.0)

    for i in range(n):
        prob = float(cal_prob_up[i])
        mp = float(meta_prob[i])
        sig = conformal_signals[i] if i < len(conformal_signals) else "ABSTAIN"

        conformal_ok = (sig == "UP") if use_conformal_filter else True
        # Allow trade if ensemble clears entry threshold & meta-model passes
        if prob >= entry_threshold and mp >= meta_threshold and conformal_ok:
            if vol_target_sizing:
                # Conviction scale (0.45..1.0) × Inverse-volatility cap (target 18% ann vol)
                conv_scale = np.clip((prob - 0.50) * 4.0 + 0.35, 0.35, 1.0) * np.clip(mp * 1.35, 0.5, 1.0)
                vol_scale = np.clip(0.18 / max(float(vol21[i]), 0.08), 0.35, 1.0)
                regime_scale = 0.65 if reg_arr[i] == 0 else 1.0
                pos_qp[i] = float(np.clip(conv_scale * vol_scale * regime_scale, 0.25, 1.0))
            else:
                pos_qp[i] = 1.0
        elif not use_conformal_filter and prob >= entry_threshold and mp >= meta_threshold:
            pos_qp[i] = 1.0

    # If conformal filter is super strict and produces zero trades, relax softly with meta gate
    if np.sum(pos_qp > 1e-4) < 3 and use_conformal_filter:
        for i in range(n):
            if cal_prob_up[i] >= max(entry_threshold - 0.01, 0.50) and meta_prob[i] >= max(meta_threshold - 0.03, 0.45):
                pos_qp[i] = 0.6

    eq_qp, dd_qp, r_qp, m_qp, ledger_qp = _simulate_position_series(
        dates,
        close,
        pos_qp,
        one_way_cost,
        initial_capital,
        idx_rets,
        n_trials=n_trials,
        regimes=reg_arr,
        convictions=meta_prob,
        build_ledger=True,
    )

    # Benchmark equity curve for visual comparison
    eq_idx = initial_capital * np.cumprod(1.0 + idx_rets)

    # Build aligned chart curve (downsample only if huge > 320 bars)
    step = max(1, n // 300)
    curves = []
    for i in range(0, n, step):
        curves.append({
            "date": str(dates[i].date()),
            "quantpulse": round(float(eq_qp[i]), 2),
            "primary_ml": round(float(eq_raw[i]), 2),
            "buy_hold": round(float(eq_bh[i]), 2),
            "sma_rule": round(float(eq_sma[i]), 2),
            "benchmark": round(float(eq_idx[i]), 2),
            "dd_quantpulse": round(float(dd_qp[i]), 2),
            "dd_buy_hold": round(float(dd_bh[i]), 2),
            "exposure_pct": round(float(pos_qp[i] * 100.0), 1),
        })
    if (n - 1) % step != 0:
        i = n - 1
        curves.append({
            "date": str(dates[i].date()),
            "quantpulse": round(float(eq_qp[i]), 2),
            "primary_ml": round(float(eq_raw[i]), 2),
            "buy_hold": round(float(eq_bh[i]), 2),
            "sma_rule": round(float(eq_sma[i]), 2),
            "benchmark": round(float(eq_idx[i]), 2),
            "dd_quantpulse": round(float(dd_qp[i]), 2),
            "dd_buy_hold": round(float(dd_bh[i]), 2),
            "exposure_pct": round(float(pos_qp[i] * 100.0), 1),
        })

    mc = monte_carlo_bootstrap(r_qp, initial_capital=initial_capital, n_sims=800, block_size=5)

    return {
        "params": {
            "initial_capital": initial_capital,
            "commission_bps": commission_bps,
            "slippage_bps": slippage_bps,
            "tax_bps": tax_bps,
            "one_way_cost_bps": round(one_way_cost * 10000.0, 2),
            "entry_threshold": entry_threshold,
            "meta_threshold": meta_threshold,
            "use_conformal_filter": use_conformal_filter,
            "vol_target_sizing": vol_target_sizing,
            "n_trials_dsr": n_trials,
        },
        "strategies": [
            {"id": "quantpulse", "name": "QuantPulse (Meta + ACI)", **m_qp, "trade_count": len(ledger_qp)},
            {"id": "primary_ml", "name": "Primary Ensemble (Raw)", **m_raw, "trade_count": None},
            {"id": "sma_rule", "name": "SMA-20/50 Crossover", **m_sma, "trade_count": None},
            {"id": "buy_hold", "name": "Buy & Hold", **m_bh, "trade_count": 1},
        ],
        "curves": curves,
        "ledger": ledger_qp[-100:][::-1],  # latest 100 trades newest first
        "monte_carlo": mc,
    }
