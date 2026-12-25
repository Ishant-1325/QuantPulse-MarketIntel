"""Comprehensive quantitative integrity, leakage-free invariants, and FastAPI SaaS tests."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from app.quant.backtest import deflated_sharpe_ratio, run_backtest_suite
from app.quant.conformal import classify_live_conformal, run_adaptive_conformal
from app.quant.data import ALL_KNOWN_TICKERS, flatten_ohlcv
from app.quant.features import FEATURE_COLUMNS, build_features, frac_diff_ffd, yang_zhang_vol
from app.quant.labeling import compute_labels
from app.quant.narrative import build_ai_analysis, compute_risk_score
from app.quant.regimes import fit_and_filter_regimes
from app.quant.sentiment import score_headline
from app.quant.validation import build_purged_walk_forward_splits, compute_classification_metrics


def _synthetic_ohlcv(n: int = 420, seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2022-01-03", periods=n)
    rets = rng.normal(0.0005, 0.015, size=n)
    close = 1000.0 * np.exp(np.cumsum(rets))
    open_ = close * (1.0 + rng.normal(0.0, 0.004, size=n))
    high = np.maximum(open_, close) * (1.0 + np.abs(rng.normal(0.0, 0.008, size=n)))
    low = np.minimum(open_, close) * (1.0 - np.abs(rng.normal(0.0, 0.008, size=n)))
    volume = rng.integers(500_000, 3_000_000, size=n).astype(float)
    return pd.DataFrame(
        {"Open": open_, "High": high, "Low": low, "Close": close, "Volume": volume},
        index=dates,
    )


def test_flatten_multindex_yfinance():
    df = _synthetic_ohlcv(20)
    mi_cols = pd.MultiIndex.from_product([["Close", "High", "Low", "Open", "Volume"], ["TCS.NS"]])
    raw = pd.DataFrame(df[["Close", "High", "Low", "Open", "Volume"]].to_numpy(), index=df.index, columns=mi_cols)
    flat = flatten_ohlcv(raw)
    assert list(flat.columns) == ["Open", "High", "Low", "Close", "Volume"]
    assert len(flat) == 20
    assert not isinstance(flat.columns, pd.MultiIndex)


def test_zero_future_leakage_in_features():
    """Perturbing prices strictly after cutoff t MUST NOT alter any feature <= t."""
    df_orig = _synthetic_ohlcv(320, seed=42)
    df_pert = df_orig.copy()
    cutoff = 240
    df_pert.iloc[cutoff + 1:, df_pert.columns.get_loc("Close")] *= 2.5
    df_pert.iloc[cutoff + 1:, df_pert.columns.get_loc("High")] *= 2.6
    df_pert.iloc[cutoff + 1:, df_pert.columns.get_loc("Low")] *= 2.4
    df_pert.iloc[cutoff + 1:, df_pert.columns.get_loc("Open")] *= 2.5

    f_orig, _ = build_features(df_orig)
    f_pert, _ = build_features(df_pert)

    left = f_orig.iloc[:cutoff + 1][FEATURE_COLUMNS]
    right = f_pert.iloc[:cutoff + 1][FEATURE_COLUMNS]
    pd.testing.assert_frame_equal(left, right, check_exact=False, rtol=1e-10, atol=1e-10)


def test_zero_future_leakage_in_hmm_causal_filtering():
    df_orig = _synthetic_ohlcv(340, seed=13)
    df_pert = df_orig.copy()
    cutoff = 260
    df_pert.iloc[cutoff + 1:, df_pert.columns.get_loc("Close")] *= 0.35

    f_orig, _ = build_features(df_orig)
    f_pert, _ = build_features(df_pert)
    mask = f_orig.notna().all(axis=1)
    f_o = f_orig.loc[mask]
    f_p = f_pert.loc[mask]

    # Fit HMM strictly on slice ending BEFORE perturbation cutoff
    cutoff_dt = df_orig.index[cutoff]
    train_end = int(f_o.index.get_indexer([cutoff_dt], method="ffill")[0]) - 20
    assert train_end >= 60
    r_orig = fit_and_filter_regimes(f_o, train_end_idx=train_end)["frame"]
    r_pert = fit_and_filter_regimes(f_p, train_end_idx=train_end)["frame"]

    sub_o = r_orig.loc[:cutoff_dt]
    sub_p = r_pert.loc[:cutoff_dt]
    pd.testing.assert_frame_equal(sub_o, sub_p, check_exact=False, rtol=1e-8, atol=1e-8)


def test_triple_barrier_labels_no_silent_last_row_zero():
    df = _synthetic_ohlcv(250)
    yz = yang_zhang_vol(df["Open"], df["High"], df["Low"], df["Close"], 21)
    horizon = 5
    lbl = compute_labels(df, yz, method="triple_barrier", horizon=horizon)

    # Critical regression test against legacy repo bug!
    assert lbl["target"].iloc[-horizon:].isna().all()
    assert lbl["t1"].iloc[-horizon:].isna().all()

    valid = lbl.dropna(subset=["target", "t1"])
    assert set(valid["target"].unique()).issubset({0.0, 1.0})
    assert (valid["t1"] > valid.index).all()
    assert (valid["holding_days"] >= 1).all() and (valid["holding_days"] <= horizon).all()


def test_purged_walk_forward_strict_no_overlap():
    df = _synthetic_ohlcv(420)
    yz = yang_zhang_vol(df["Open"], df["High"], df["Low"], df["Close"], 21)
    lbl = compute_labels(df, yz, method="triple_barrier", horizon=7).dropna(subset=["target", "t1"])
    folds = build_purged_walk_forward_splits(lbl.index, lbl["t1"], n_splits=5, embargo_bars=7)

    assert len(folds) >= 3
    for fold in folds:
        test_start_dt = lbl.index[fold.test_indices[0]]
        train_t1s = lbl["t1"].iloc[fold.train_indices]
        assert (train_t1s < test_start_dt).all(), f"Leakage detected in fold {fold.fold_id}!"
        assert fold.train_indices.max() < fold.test_indices.min()


def test_ffd_and_yang_zhang_math():
    df = _synthetic_ohlcv(220)
    log_c = np.log(df["Close"])
    ffd = frac_diff_ffd(log_c, d=0.4, threshold=1e-3, max_len=60).dropna()
    assert len(ffd) > 100
    assert np.isfinite(ffd.to_numpy()).all()

    yz = yang_zhang_vol(df["Open"], df["High"], df["Low"], df["Close"], 21).dropna()
    assert (yz > 0).all()
    assert np.isfinite(yz.to_numpy()).all()


def test_aci_conformal_and_live_classification():
    rng = np.random.default_rng(1)
    n = 200
    dates = pd.bdate_range("2024-01-01", periods=n)
    probs = np.clip(rng.uniform(0.25, 0.78, size=n), 0.05, 0.95)
    y = rng.binomial(1, probs)
    res = run_adaptive_conformal(dates, y, probs, alpha=0.25, gamma=0.03)
    assert 0.55 <= res["empirical_coverage"] <= 0.95
    assert len(res["signals"]) == n
    live = classify_live_conformal(0.92, res["q_hat_live"])
    assert live["verdict"] in {"UP", "ABSTAIN"}


def test_deflated_sharpe_penalizes_multiple_testing():
    rng = np.random.default_rng(99)
    rets = rng.normal(0.0012, 0.012, size=400)
    d2 = deflated_sharpe_ratio(rets, n_trials=2)["dsr"]
    d20 = deflated_sharpe_ratio(rets, n_trials=20)["dsr"]
    d100 = deflated_sharpe_ratio(rets, n_trials=100)["dsr"]
    assert d2 >= d20 >= d100


def test_backtest_transaction_cost_drag():
    df = _synthetic_ohlcv(260, seed=11)
    dates = df.index
    close = df["Close"]
    # Alternating active signal to generate turnover
    probs = np.where(np.arange(len(dates)) % 6 < 3, 0.65, 0.35)
    meta = np.full(len(dates), 0.65)
    sigs = ["UP" if p > 0.5 else "DOWN" for p in probs]
    reg = pd.Series(2, index=dates)
    sma20 = close.rolling(20).mean()
    sma50 = close.rolling(50).mean()

    bt_free = run_backtest_suite(
        dates, close, probs, meta, sigs, reg, sma20, sma50,
        commission_bps=0.0, slippage_bps=0.0, tax_bps=0.0, use_conformal_filter=False,
    )
    bt_costly = run_backtest_suite(
        dates, close, probs, meta, sigs, reg, sma20, sma50,
        commission_bps=15.0, slippage_bps=15.0, tax_bps=10.0, use_conformal_filter=False,
    )
    eq_free = bt_free["strategies"][0]["final_equity"]
    eq_costly = bt_costly["strategies"][0]["final_equity"]
    assert eq_costly < eq_free


def test_sentiment_lexicon_polarity():
    assert score_headline("Company beats earnings and raises full-year guidance after strong surge") > 0.3
    assert score_headline("Stock plunges on downgrade, probe, and weak revenue miss") < -0.3
    assert abs(score_headline("Quarterly meeting scheduled for Tuesday afternoon")) < 0.05


def test_metrics_bundle_valid():
    y = np.array([0, 1, 0, 1, 1, 0, 0, 1, 1, 0])
    p = np.array([0.2, 0.8, 0.3, 0.7, 0.6, 0.4, 0.25, 0.9, 0.55, 0.45])
    m = compute_classification_metrics(y, p)
    assert m["roc_auc"] > 0.9
    assert 0.0 <= m["brier_score"] <= 1.0
    assert 0.0 <= m["ece"] <= 1.0


def test_fastapi_saas_endpoints():
    from fastapi.testclient import TestClient
    from app.main import app

    with TestClient(app) as client:
        assert client.get("/api/v1/health").status_code == 200
        cat = client.get("/api/v1/catalog").json()
        assert cat["plans"] == []  # Paid subscriptions intentionally disabled during beta
        assert len(cat["all_tickers"]) >= 45

        wl = client.get("/api/v1/watchlist").json()
        assert "items" in wl

        # Add & remove watchlist item
        client.post("/api/v1/watchlist", json={"ticker": "TSLA", "label": "Test"})
        wl2 = client.get("/api/v1/watchlist").json()
        assert any(i["ticker"] == "TSLA" for i in wl2["items"])
        client.delete("/api/v1/watchlist/TSLA")

        # Create & close paper trade, then delete synthetic test record
        pt = client.post(
            "/api/v1/paper-trades",
            json={"ticker": "AAPL", "direction": "LONG", "quantity": 5, "entry_price": 200.0},
        ).json()
        assert pt["status"] == "OPEN"
        closed = client.post(f"/api/v1/paper-trades/{pt['id']}/close", json={"exit_price": 210.0}).json()
        assert closed["status"] == "CLOSED"

        # New v2.1 endpoints: search, system status, predictions accuracy, security headers, ticker validation
        sr = client.get("/api/v1/search?q=reliance")
        assert sr.status_code == 200
        assert any(i["ticker"] == "RELIANCE.NS" for i in sr.json()["results"])
        assert "nosniff" in sr.headers.get("x-content-type-options", "").lower()

        st = client.get("/api/v1/system/status")
        assert st.status_code == 200
        assert st.json()["paid_plans_active"] is False
        assert st.json()["catalog_count"] >= 45

        bad = client.post("/api/v1/analyze", json={"ticker": "DROP TABLE;"})
        assert bad.status_code == 422

        acc = client.get("/api/v1/predictions/accuracy")
        assert acc.status_code == 200
        assert "records" in acc.json()

        from app import db
        conn = db.get_conn()
        conn.execute("DELETE FROM paper_trades WHERE id = ?", (pt["id"],))
        conn.commit()
        conn.close()


def test_expanded_stock_catalog_and_macro_leakage_invariance():
    assert len(ALL_KNOWN_TICKERS) >= 45
    assert "RELIANCE.NS" in ALL_KNOWN_TICKERS and "TATAMOTORS.NS" in ALL_KNOWN_TICKERS
    assert "NVDA" in ALL_KNOWN_TICKERS and "SPY" in ALL_KNOWN_TICKERS

    df_orig = _synthetic_ohlcv(300, seed=21)
    idx = df_orig.index
    macro_orig = {
        "fx_close": pd.Series(83.0 + np.linspace(0, 2, len(idx)), index=idx),
        "crude_close": pd.Series(75.0 + np.sin(np.arange(len(idx)) / 10.0) * 5.0, index=idx),
        "yield_close": pd.Series(4.1 + np.cos(np.arange(len(idx)) / 20.0) * 0.2, index=idx),
        "sector_close": df_orig["Close"] * 0.9,
        "breadth_close": df_orig["Close"] * 1.1,
    }
    df_pert = df_orig.copy()
    macro_pert = {k: v.copy() for k, v in macro_orig.items()}
    cutoff = 220
    df_pert.iloc[cutoff + 1:, df_pert.columns.get_loc("Close")] *= 1.8
    for k in macro_pert:
        macro_pert[k].iloc[cutoff + 1:] *= 1.9

    f_o, _ = build_features(df_orig, macro_series=macro_orig)
    f_p, _ = build_features(df_pert, macro_series=macro_pert)
    pd.testing.assert_frame_equal(
        f_o.iloc[:cutoff + 1][FEATURE_COLUMNS],
        f_p.iloc[:cutoff + 1][FEATURE_COLUMNS],
        check_exact=False,
        rtol=1e-10,
        atol=1e-10,
    )


def test_risk_score_and_grounded_ai_summary():
    low = compute_risk_score(0.14, -0.02, 0.05, 0.15, 1, 0.02, 0.72)
    high = compute_risk_score(0.45, -0.22, 0.85, 0.10, 2, 0.16, 0.51)
    assert 0 <= low["score"] < high["score"] <= 100
    assert high["level"] in {"Elevated", "High"}

    ai = build_ai_analysis(
        ticker="RELIANCE.NS",
        name="Reliance Industries",
        chg_5d_pct=2.4,
        vol_ratio_5_20=1.25,
        yz_vol_ann=0.22,
        drawdown_63d=-0.04,
        prob_up=0.64,
        meta_conviction=0.61,
        conformal_verdict="UP",
        conformal_set_size=1,
        regime_short="Bull Trend",
        prob_bear=0.10,
        prob_sideways=0.20,
        model_dispersion=0.04,
        agreement_ratio=0.80,
        horizon=5,
        roc_auc=0.52,
        local_waterfall=[
            {"label": "Sector Rel. Alpha (5D)", "contribution": 0.08},
            {"label": "Yang-Zhang Vol (21D)", "contribution": -0.04},
        ],
        sentiment_label="Bullish",
    )
    assert ai["up_probability_pct"] + ai["down_probability_pct"] == 100
    assert "Reliance" in ai["summary"]
    assert 0 <= ai["risk_score"] <= 100
    assert len(ai["key_points"]) >= 3
