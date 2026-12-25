"""End-to-end QuantPulse research & live inference pipeline orchestrator."""

from __future__ import annotations

import time
from typing import Any

import numpy as np
import pandas as pd

from .backtest import run_backtest_suite
from .conformal import classify_live_conformal, run_adaptive_conformal
from .data import fetch_market_bundle
from .explainability import compute_explanations
from .features import FEATURE_COLUMNS, build_features, compute_ffd_diagnostics
from .labeling import compute_labels
from .models import train_and_evaluate_zoo
from .narrative import build_ai_analysis
from .regimes import fit_and_filter_regimes
from .sentiment import fetch_news_sentiment
from .validation import build_purged_walk_forward_splits


def _build_chart_series(
    chart_df: pd.DataFrame,
    regime_frame: pd.DataFrame,
    oos_dates: pd.DatetimeIndex,
    cal_ens_oos: np.ndarray,
    meta_probs_oos: np.ndarray,
    conformal_signals: list[str],
    max_bars: int = 360,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Serialize OHLCV + technical overlays + regime band + OOS markers for Lightweight Charts."""
    sub = chart_df.iloc[-min(len(chart_df), max_bars):]
    reg_sub = regime_frame.reindex(sub.index)

    sig_map: dict[pd.Timestamp, dict[str, Any]] = {}
    for i, dt in enumerate(oos_dates):
        sig_map[dt] = {
            "prob": float(cal_ens_oos[i]),
            "meta": float(meta_probs_oos[i]),
            "conformal": conformal_signals[i],
        }

    bars: list[dict[str, Any]] = []
    markers: list[dict[str, Any]] = []
    prev_marker_sig = None
    last_marker_idx = -100

    for bar_idx, (dt, row) in enumerate(sub.iterrows()):
        date_str = str(dt.date())
        r_id = int(reg_sub.loc[dt, "regime"]) if dt in reg_sub.index and pd.notna(reg_sub.loc[dt, "regime"]) else 1

        def opt_round(val: Any, digits: int = 2) -> float | None:
            return round(float(val), digits) if pd.notna(val) and np.isfinite(val) else None

        bars.append({
            "time": date_str,
            "open": round(float(row["Open"]), 2),
            "high": round(float(row["High"]), 2),
            "low": round(float(row["Low"]), 2),
            "close": round(float(row["Close"]), 2),
            "volume": round(float(row["Volume"]), 0),
            "sma20": opt_round(row["SMA_20"]),
            "sma50": opt_round(row["SMA_50"]),
            "ema21": opt_round(row["EMA_21"]),
            "bb_upper": opt_round(row["BB_Upper"]),
            "bb_lower": opt_round(row["BB_Lower"]),
            "rsi14": opt_round(row["RSI_14"], 2),
            "macd": opt_round(row["MACD"], 3),
            "macd_signal": opt_round(row["MACD_Signal"], 3),
            "macd_hist": opt_round(row["MACD_Hist"], 3),
            "yz_vol": opt_round(row["YZ_Vol_21"] * 100.0 if pd.notna(row["YZ_Vol_21"]) else np.nan, 2),
            "regime": r_id,
        })

        # Add clean non-cluttered transition markers for high-conviction OOS signals (min 10 bars apart)
        info = sig_map.get(dt)
        if info and (bar_idx - last_marker_idx) >= 10:
            csig = info["conformal"]
            if csig == "UP" and prev_marker_sig != "UP" and info["prob"] >= 0.53 and info["meta"] >= 0.50:
                markers.append({
                    "time": date_str,
                    "position": "belowBar",
                    "color": "#10B981",
                    "shape": "arrowUp",
                    "text": f"AI {int(round(info['prob'] * 100))}%",
                })
                prev_marker_sig = "UP"
                last_marker_idx = bar_idx
            elif csig == "DOWN" and prev_marker_sig != "DOWN" and info["prob"] <= 0.45:
                markers.append({
                    "time": date_str,
                    "position": "aboveBar",
                    "color": "#F43F5E",
                    "shape": "arrowDown",
                    "text": f"Risk {int(round((1 - info['prob']) * 100))}%",
                })
                prev_marker_sig = "DOWN"
                last_marker_idx = bar_idx
            elif csig == "ABSTAIN":
                prev_marker_sig = "ABSTAIN"

    # Cap markers to latest 40 to keep chart super legible
    return bars, markers[-40:]


def _compute_composite_score(
    prob_up: float,
    meta_conv: float,
    conformal_live: dict[str, Any],
    regime_id: int,
    auc: float,
    sharpe: float,
) -> int:
    """0-100 composite QuantPulse Conviction & Quality Score."""
    dir_edge = np.clip((prob_up - 0.5) * 180.0, -35.0, 35.0)
    meta_bonus = np.clip((meta_conv - 0.5) * 50.0, -10.0, 18.0)
    conf_bonus = 10.0 if conformal_live["certainty"] == "HIGH_CONVICTION" and conformal_live["verdict"] == "UP" else (
        -6.0 if conformal_live["verdict"] == "DOWN" else 0.0
    )
    regime_bonus = 6.0 if regime_id == 2 else (-6.0 if regime_id == 0 else 0.0)
    skill_bonus = np.clip((auc - 0.5) * 90.0, -8.0, 12.0) + np.clip(sharpe * 4.0, -6.0, 10.0)
    raw = 50.0 + dir_edge + meta_bonus + conf_bonus + regime_bonus + skill_bonus
    return int(round(np.clip(raw, 4.0, 96.0)))


def _build_legacy_comparison(
    y_oos: np.ndarray,
    leaderboard: list[dict[str, Any]],
) -> dict[str, Any]:
    """Compare legacy untuned baseline vs full QuantPulse stack."""
    rf_row = next((r for r in leaderboard if r["id"] == "random_forest"), None)
    ens_row = next((r for r in leaderboard if r["id"] == "ensemble"), None)
    maj_row = next((r for r in leaderboard if r["id"] == "majority_baseline"), None)
    return {
        "rf_roc_auc": rf_row["roc_auc"] if rf_row else 0.5,
        "ensemble_roc_auc": ens_row["roc_auc"] if ens_row else 0.5,
        "rf_brier": rf_row["brier_score"] if rf_row else 0.25,
        "ensemble_brier": ens_row["brier_score"] if ens_row else 0.25,
        "majority_accuracy": maj_row["accuracy"] if maj_row else 0.5,
        "ensemble_accuracy": ens_row["accuracy"] if ens_row else 0.5,
        "auc_delta": round((ens_row["roc_auc"] - rf_row["roc_auc"]), 4) if (rf_row and ens_row) else 0.0,
    }


def run_full_analysis(
    ticker: str = "TCS.NS",
    period: str = "5y",
    label_method: str = "triple_barrier",
    horizon: int = 5,
    pt_mult: float = 1.5,
    sl_mult: float = 1.5,
    n_splits: int = 5,
    embargo_bars: int = 5,
    alpha: float = 0.25,
    aci_gamma: float = 0.03,
    initial_capital: float = 100000.0,
    commission_bps: float | None = None,
    slippage_bps: float | None = None,
    tax_bps: float | None = None,
    entry_threshold: float = 0.52,
    meta_threshold: float = 0.50,
    use_conformal_filter: bool = True,
    vol_target_sizing: bool = True,
    include_news: bool = True,
    fast_mode: bool = False,
    force_refresh: bool = False,
) -> dict[str, Any]:
    """Execute the full institutional QuantPulse ML pipeline for an equity ticker."""
    t0 = time.perf_counter()
    ticker = ticker.upper().strip()

    bundle = fetch_market_bundle(ticker, period=period, force_refresh=force_refresh)
    ohlcv = bundle["ohlcv"]
    profile = bundle["profile"]
    bench_close = bundle["benchmark_close"]
    vol_close = bundle["vol_close"]
    macro_series = bundle.get("macro_series", {})
    metadata = bundle["metadata"]

    if len(ohlcv) < 160:
        raise ValueError(
            f"Ticker '{ticker}' returned only {len(ohlcv)} trading days (period={period}). "
            "Select at least '2y' or '5y' for purged walk-forward validation."
        )

    comm = profile.default_commission_bps if commission_bps is None else float(commission_bps)
    slip = profile.default_slippage_bps if slippage_bps is None else float(slippage_bps)
    tax = profile.default_tax_bps if tax_bps is None else float(tax_bps)

    # 1. Causal stationary feature engineering (incl. FX, Crude, 10Y Yield, Sector & Breadth)
    feat_df, chart_df = build_features(
        ohlcv,
        benchmark_close=bench_close,
        vol_close=vol_close,
        macro_series=macro_series,
    )

    # 2. Label generation (Triple Barrier or Fixed Horizon, NaN on incomplete tail)
    labels_df = compute_labels(
        ohlcv,
        chart_df["YZ_Vol_21"],
        method=label_method,
        horizon=horizon,
        pt_mult=pt_mult,
        sl_mult=sl_mult,
    )

    # Clean valid rows for supervised training (strictly excluding incomplete tail!)
    valid_feat_mask = feat_df.notna().all(axis=1)
    # Use last valid feature row as the LIVE inference vector
    valid_feat_indices = feat_df.index[valid_feat_mask]
    if len(valid_feat_indices) < 120:
        # Relax sparse warmup NaNs with median-safe causal fill if period is short
        feat_df = feat_df.ffill().fillna(0.0)
        valid_feat_mask = pd.Series(True, index=feat_df.index)
        valid_feat_indices = feat_df.index

    live_date = valid_feat_indices[-1]
    x_live = feat_df.loc[[live_date], FEATURE_COLUMNS]

    train_mask = valid_feat_mask & labels_df["target"].notna() & labels_df["t1"].notna()
    X = feat_df.loc[train_mask, FEATURE_COLUMNS]
    y = labels_df.loc[train_mask, "target"].astype(int)
    t1 = labels_df.loc[train_mask, "t1"]

    if len(X) < 120:
        raise ValueError(f"Only {len(X)} labeled rows available for '{ticker}'. Try a longer period (e.g. '5y').")

    # 3. FFD Stationarity vs Memory diagnostic curve (computed on initial 70% training slice to be clean!)
    log_close = np.log(ohlcv["Close"])
    ffd_diag = compute_ffd_diagnostics(log_close.iloc[: max(int(len(log_close) * 0.75), 160)])

    # 4. Causal 3-State Gaussian HMM Regime Detection (fit on initial 60%, causal forward-filter all)
    regime_out = fit_and_filter_regimes(feat_df.loc[valid_feat_mask], train_end_idx=int(len(X) * 0.6))
    regime_frame = regime_out["frame"]
    regime_live = regime_frame.loc[[live_date]]

    # 5. Purged & Embargoed Walk-Forward Splits
    eff_embargo = max(int(embargo_bars), int(horizon) if label_method == "triple_barrier" else 1)
    folds = build_purged_walk_forward_splits(
        X.index,
        t1,
        n_splits=n_splits,
        min_train_frac=0.40,
        embargo_bars=eff_embargo,
    )
    if not folds:
        raise ValueError("Unable to construct valid purged walk-forward folds for the selected parameters.")

    # 6. Multi-Model Zoo + Dynamic Weighted Ensemble + Calibration + AFML Meta-Labeler
    zoo = train_and_evaluate_zoo(
        X=X,
        y=y,
        folds=folds,
        regime_frame=regime_frame,
        chart_df=chart_df,
        x_live=x_live,
        regime_live=regime_live,
        fast_mode=fast_mode,
    )

    oos_dates = zoo["oos_dates"]
    y_oos = zoo["y_oos"]
    cal_ens_oos = zoo["cal_ens_oos"]
    meta_probs_oos = zoo["meta_probs_oos"]

    # 7. Adaptive Conformal Inference (ACI, Gibbs & Candès 2021)
    aci = run_adaptive_conformal(
        dates=oos_dates,
        y_true=y_oos,
        prob_up=cal_ens_oos,
        alpha=alpha,
        gamma=aci_gamma,
    )
    live_conformal = classify_live_conformal(zoo["live"]["calibrated_prob_up"], aci["q_hat_live"])

    # 8. Explainable AI (SHAP TreeExplainer / attribution waterfall)
    if fast_mode:
        xai = {"method": "Skipped (fast scan)", "base_value": 0.5, "global_importance": [], "group_shares": [], "local_waterfall": []}
    else:
        xai = compute_explanations(
            model=zoo["shap_model"],
            X_bg=X.iloc[-min(len(X), 200):],
            X_eval=X.iloc[zoo["oos_indices"]],
            x_latest=x_live,
            feature_names=FEATURE_COLUMNS,
            base_prob=zoo["live"]["calibrated_prob_up"],
        )

    # 9. Friction-Aware Backtest Suite + PSR/DSR + Monte Carlo
    backtest = run_backtest_suite(
        dates=oos_dates,
        close_series=ohlcv["Close"],
        cal_prob_up=cal_ens_oos,
        meta_prob=meta_probs_oos,
        conformal_signals=aci["signals"],
        regime_series=regime_frame["regime"],
        sma20=chart_df["SMA_20"],
        sma50=chart_df["SMA_50"],
        benchmark_close=bench_close,
        initial_capital=initial_capital,
        commission_bps=comm,
        slippage_bps=slip,
        tax_bps=tax,
        entry_threshold=entry_threshold,
        meta_threshold=meta_threshold,
        use_conformal_filter=use_conformal_filter,
        vol_target_sizing=vol_target_sizing,
        n_trials=zoo["n_trials_tested"],
    )

    # 10. Live News Sentiment (live-only context!)
    sentiment = fetch_news_sentiment(ticker, max_items=8) if include_news else None

    # 11. Chart serialization & live summary stats
    chart_bars, chart_markers = _build_chart_series(
        chart_df, regime_frame, oos_dates, cal_ens_oos, meta_probs_oos, aci["signals"]
    )

    latest_close = float(ohlcv["Close"].iloc[-1])
    prev_close = float(ohlcv["Close"].iloc[-2]) if len(ohlcv) >= 2 else latest_close
    chg_1d_pct = ((latest_close / prev_close) - 1.0) * 100.0
    chg_5d_pct = ((latest_close / float(ohlcv["Close"].iloc[-6])) - 1.0) * 100.0 if len(ohlcv) >= 6 else 0.0
    chg_21d_pct = ((latest_close / float(ohlcv["Close"].iloc[-22])) - 1.0) * 100.0 if len(ohlcv) >= 22 else 0.0

    # Live barrier price targets for Triple-Barrier trade framing
    last_label_meta = labels_df.iloc[-1]
    up_pct = float(last_label_meta["upper_pct"])
    dn_pct = float(last_label_meta["lower_pct"])
    target_up_price = round(latest_close * (1.0 + up_pct), 2)
    stop_dn_price = round(latest_close * (1.0 - dn_pct), 2)

    qp_strat = backtest["strategies"][0]
    cur_reg = regime_out["current_regime"]
    live_prob = zoo["live"]["calibrated_prob_up"]
    meta_conv = zoo["live"]["meta_conviction"]

    # Clear actionable verdict (respecting conformal abstention!)
    if live_conformal["verdict"] == "UP" and live_prob >= entry_threshold and meta_conv >= meta_threshold:
        action_signal = "BULLISH CONVICTION"
        action_code = "BUY_BIAS"
    elif live_conformal["verdict"] == "DOWN" and live_prob <= (1.0 - entry_threshold):
        action_signal = "BEARISH / AVOID"
        action_code = "RISK_OFF"
    elif live_prob >= 0.52:
        action_signal = "MILD BULLISH · WATCH"
        action_code = "WATCH_UP"
    elif live_prob <= 0.48:
        action_signal = "MILD BEARISH · CAUTION"
        action_code = "WATCH_DOWN"
    else:
        action_signal = "NEUTRAL · ABSTAIN"
        action_code = "ABSTAIN"

    qp_score = _compute_composite_score(
        live_prob,
        meta_conv,
        live_conformal,
        int(cur_reg["id"]),
        zoo["ensemble_metrics"]["roc_auc"],
        qp_strat["sharpe"],
    )

    # Barrier hit distribution over historical labeled dataset
    hit_counts = labels_df.loc[train_mask, "barrier_hit"].value_counts().to_dict()
    total_lbl = int(train_mask.sum())
    barrier_distribution = [
        {"type": k.replace("_", " ").title(), "count": int(v), "pct": round(100.0 * v / max(total_lbl, 1), 1)}
        for k, v in hit_counts.items()
    ]

    # Live indicator snapshot for UI cards
    last_row = x_live.iloc[0]
    indicator_snapshot = [
        {"name": "Wilder RSI (14)", "value": round(float(last_row["rsi_14"]), 1), "unit": "", "state": "Overbought" if last_row["rsi_14"] > 70 else ("Oversold" if last_row["rsi_14"] < 30 else "Neutral")},
        {"name": "Yang-Zhang Vol (21D)", "value": round(float(last_row["yz_vol_21"] * 100.0), 1), "unit": "%", "state": "Elevated" if last_row["yz_vol_21"] > 0.30 else "Normal"},
        {"name": "ADX Trend Strength", "value": round(float(last_row["adx_14"]), 1), "unit": "", "state": "Trending" if last_row["adx_14"] > 25 else "Range / Weak"},
        {"name": "EMA 8/21 Spread", "value": round(float(last_row["ema_spread_8_21"] * 100.0), 2), "unit": "%", "state": "Bullish" if last_row["ema_spread_8_21"] > 0 else "Bearish"},
        {"name": "CMF Money Flow (20)", "value": round(float(last_row["cmf_20"]), 3), "unit": "", "state": "Accumulation" if last_row["cmf_20"] > 0.05 else ("Distribution" if last_row["cmf_20"] < -0.05 else "Flat")},
        {"name": "Excess Alpha (21D)", "value": round(float(last_row["rel_alpha_21d"] * 100.0), 2), "unit": "%", "state": "Outperforming" if last_row["rel_alpha_21d"] > 0 else "Lagging"},
        {"name": "Rolling Beta (60D)", "value": round(float(last_row["beta_60"]), 2), "unit": "x", "state": "Aggressive" if last_row["beta_60"] > 1.15 else ("Defensive" if last_row["beta_60"] < 0.85 else "Market")},
        {"name": "52W High Distance", "value": round(float(last_row["dist_252d_high"] * 100.0), 1), "unit": "%", "state": "Near Highs" if last_row["dist_252d_high"] > -0.05 else ("Drawdown" if last_row["dist_252d_high"] < -0.15 else "Mid-Range")},
    ]

    # Slim OOS predictions payload so frontend can instantly RE-BACKTEST with slider tweaks without retraining!
    oos_replay = {
        "dates": [str(d.date()) for d in oos_dates],
        "close": [round(float(v), 4) for v in ohlcv["Close"].reindex(oos_dates).ffill().to_numpy()],
        "benchmark": [round(float(v), 4) for v in (bench_close.reindex(oos_dates).ffill().bfill().to_numpy() if bench_close.reindex(oos_dates).notna().sum() > 20 else ohlcv["Close"].reindex(oos_dates).ffill().to_numpy())],
        "cal_prob_up": [round(float(v), 5) for v in cal_ens_oos],
        "meta_prob": [round(float(v), 5) for v in meta_probs_oos],
        "conformal_signals": aci["signals"],
        "regimes": [int(v) for v in regime_frame["regime"].reindex(oos_dates).fillna(1).to_numpy()],
        "sma20": [round(float(v), 4) if pd.notna(v) else None for v in chart_df["SMA_20"].reindex(oos_dates).to_numpy()],
        "sma50": [round(float(v), 4) if pd.notna(v) else None for v in chart_df["SMA_50"].reindex(oos_dates).to_numpy()],
        "n_trials": zoo["n_trials_tested"],
    }

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)

    # Plain-English Grounded AI Market Summary + Composite 0-100 Risk Score
    ai_analysis = build_ai_analysis(
        ticker=ticker,
        name=metadata["name"],
        chg_5d_pct=chg_5d_pct,
        vol_ratio_5_20=float(last_row["vol_ratio_5_20"]),
        yz_vol_ann=float(last_row["yz_vol_21"]),
        drawdown_63d=float(last_row["drawdown_63d"]),
        prob_up=live_prob,
        meta_conviction=meta_conv,
        conformal_verdict=live_conformal["verdict"],
        conformal_set_size=int(live_conformal["set_size"]),
        regime_short=cur_reg["short"],
        prob_bear=float(cur_reg["probabilities"]["bear"]),
        prob_sideways=float(cur_reg["probabilities"]["sideways"]),
        model_dispersion=float(zoo["live"]["model_dispersion"]),
        agreement_ratio=float(zoo["live"]["consensus_ratio"]),
        horizon=horizon,
        roc_auc=float(zoo["ensemble_metrics"]["roc_auc"]),
        local_waterfall=xai["local_waterfall"],
        sentiment_label=sentiment["sentiment_label"] if sentiment else None,
    )

    def _last_val(s: pd.Series | None) -> float | None:
        if s is None or s.dropna().empty:
            return None
        return round(float(s.dropna().iloc[-1]), 2)

    macro_context = {
        "fx_name": profile.fx_name,
        "fx_level": _last_val(macro_series.get("fx_close")),
        "fx_chg_5d_pct": round(float(last_row["fx_ret_5d"] * 100.0), 2),
        "crude_level": _last_val(macro_series.get("crude_close")),
        "crude_chg_5d_pct": round(float(last_row["crude_ret_5d"] * 100.0), 2),
        "yield_10y_level": _last_val(macro_series.get("yield_close")),
        "yield_chg_5d_bps": round(float(last_row["yield_chg_5d"] * 100.0), 1),
        "sector_ticker": bundle.get("sector_ticker", profile.benchmark_ticker),
        "sector_alpha_5d_pct": round(float(last_row["sector_alpha_5d"] * 100.0), 2),
        "breadth_name": profile.breadth_name,
        "breadth_spread_5d_pct": round(float(last_row["breadth_spread_5d"] * 100.0), 2),
    }

    return {
        "meta": {
            "ticker": ticker,
            "name": metadata["name"],
            "sector": metadata["sector"],
            "industry": metadata["industry"],
            "exchange": metadata["exchange"],
            "market": profile.market,
            "currency": profile.currency,
            "currency_symbol": profile.currency_symbol,
            "benchmark_ticker": profile.benchmark_ticker,
            "benchmark_name": profile.benchmark_name,
            "vol_name": profile.vol_name,
            "market_cap": metadata["market_cap"],
            "pe_ratio": metadata["pe_ratio"],
            "pb_ratio": metadata["pb_ratio"],
            "dividend_yield": metadata["dividend_yield"],
            "fifty_two_week_high": metadata["fifty_two_week_high"],
            "fifty_two_week_low": metadata["fifty_two_week_low"],
            "summary": metadata["summary"],
            "period": period,
            "data_start": str(ohlcv.index[0].date()),
            "data_end": str(ohlcv.index[-1].date()),
            "total_trading_days": int(len(ohlcv)),
            "labeled_samples": int(len(X)),
            "oos_samples": int(len(oos_dates)),
            "feature_count": len(FEATURE_COLUMNS),
            "label_method": label_method,
            "horizon": horizon,
            "pt_mult": pt_mult,
            "sl_mult": sl_mult,
            "embargo_bars": eff_embargo,
            "compute_ms": elapsed_ms,
        },
        "quote": {
            "price": round(latest_close, 2),
            "change_1d_pct": round(chg_1d_pct, 2),
            "change_5d_pct": round(chg_5d_pct, 2),
            "change_21d_pct": round(chg_21d_pct, 2),
            "volume": int(ohlcv["Volume"].iloc[-1]),
            "as_of": str(ohlcv.index[-1].date()),
            "sparkline": [round(float(x), 2) for x in ohlcv["Close"].iloc[-30:].to_numpy()],
        },
        "forecast": {
            "action_signal": action_signal,
            "action_code": action_code,
            "quantpulse_score": qp_score,
            "prob_up": live_prob,
            "raw_prob_up": zoo["live"]["raw_prob_up"],
            "meta_conviction": meta_conv,
            "votes_up": zoo["live"]["votes_up"],
            "total_models": zoo["live"]["total_models"],
            "consensus_ratio": zoo["live"]["consensus_ratio"],
            "model_dispersion": zoo["live"]["model_dispersion"],
            "model_votes": zoo["live"]["model_votes"],
            "ensemble_weights": zoo["ensemble_weights"],
            "conformal": live_conformal,
            "barrier_plan": {
                "horizon_days": horizon,
                "entry_price": round(latest_close, 2),
                "take_profit_price": target_up_price,
                "take_profit_pct": round(up_pct * 100.0, 2),
                "stop_loss_price": stop_dn_price,
                "stop_loss_pct": round(dn_pct * 100.0, 2),
                "risk_reward_ratio": round(up_pct / max(dn_pct, 1e-4), 2),
            },
        },
        "regime": {
            "current": cur_reg,
            "states": regime_out["states"],
            "transition_matrix": regime_out["transition_matrix"],
            "train_end_date": regime_out["train_end_date"],
        },
        "indicators": indicator_snapshot,
        "ffd_diagnostics": ffd_diag,
        "barrier_distribution": barrier_distribution,
        "models": {
            "leaderboard": zoo["leaderboard"],
            "ensemble_metrics": zoo["ensemble_metrics"],
            "per_fold": zoo["per_fold_metrics"],
            "per_regime": zoo["per_regime_metrics"],
            "legacy_comparison": _build_legacy_comparison(y_oos, zoo["leaderboard"]),
            "shap_model_name": zoo["shap_model_name"],
        },
        "conformal": {
            "alpha": aci["alpha"],
            "gamma": aci["gamma"],
            "target_coverage": aci["target_coverage"],
            "empirical_coverage": aci["empirical_coverage"],
            "singleton_rate": aci["singleton_rate"],
            "abstain_rate": aci["abstain_rate"],
            "avg_set_size": aci["avg_set_size"],
            "singleton_accuracy": aci["singleton_accuracy"],
            "singleton_count": aci["singleton_count"],
            "timeline": aci["timeline"],
        },
        "xai": xai,
        "backtest": backtest,
        "sentiment": sentiment,
        "chart": {
            "bars": chart_bars,
            "markers": chart_markers,
        },
        "oos_replay": oos_replay,
        "ai_analysis": ai_analysis,
        "macro_context": macro_context,
        "data_source": "Yahoo Finance (yfinance) — Educational / Personal Research Use",
        "last_updated": pd.Timestamp.utcnow().isoformat(timespec="seconds"),
        "disclaimer": (
            "QuantPulse is an educational quantitative research platform. "
            "Predictions, backtests, and probability scores are statistical estimates — NOT financial advice."
        ),
    }
