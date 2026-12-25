"""Reproducible Multi-Stock Academic Benchmark & Ablation Study Generator.

Evaluates 4 progressive architectures across liquid NSE & US equities:
  - V1 Legacy Baseline: Untuned RandomForest on raw OHLCV + SMA14/50 + SMA-RSI
  - V2 Stationary Features: Regularized RF on 59 stationary causal features (FFD + Yang-Zhang + cross-asset)
  - V3 Calibrated Ensemble: LightGBM + XGBoost + CatBoost + RF + Logistic + Platt + Triple-Barrier Purged CV
  - V4 Full QuantPulse: V3 + AFML Meta-Labeling Gatekeeper + ACI Conformal Filter + Vol-Target Sizing

Saves honest empirical results to `research/results/benchmark_summary.json` and
publication-grade matplotlib figures to `research/results/`.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, brier_score_loss, roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.quant.data import fetch_market_bundle
from app.quant.features import FEATURE_COLUMNS, build_features
from app.quant.labeling import compute_labels
from app.quant.pipeline import run_full_analysis
from app.quant.validation import build_purged_walk_forward_splits

OUT_DIR = ROOT / "research" / "results"
OUT_DIR.mkdir(parents=True, exist_ok=True)

BENCHMARK_TICKERS = [
    "TCS.NS",
    "INFY.NS",
    "RELIANCE.NS",
    "HDFCBANK.NS",
    "AAPL",
    "MSFT",
    "NVDA",
    "SPY",
]


def _run_v1_legacy(ohlcv: pd.DataFrame, horizon: int = 5) -> dict[str, float]:
    """Faithfully replicate the original repository's feature set & untuned RandomForest."""
    df = ohlcv.copy()
    df["SMA_14"] = df["Close"].rolling(14).mean()
    df["SMA_50"] = df["Close"].rolling(50).mean()
    delta = df["Close"].diff()
    gain = delta.where(delta > 0, 0.0).rolling(14).mean()
    loss = (-delta.where(delta < 0, 0.0)).rolling(14).mean()
    df["RSI"] = 100.0 - (100.0 / (1.0 + gain / (loss + 1e-12)))
    df["Target"] = np.where(df["Close"].shift(-horizon) > df["Close"], 1.0, 0.0)
    df.iloc[-horizon:, df.columns.get_loc("Target")] = np.nan
    df["t1"] = pd.Series(df.index, index=df.index).shift(-horizon)
    df = df.dropna()

    features = ["Open", "High", "Low", "Close", "Volume", "SMA_14", "SMA_50", "RSI"]
    X = df[features]
    y = df["Target"].astype(int)
    folds = build_purged_walk_forward_splits(X.index, df["t1"], n_splits=5, embargo_bars=horizon)
    oos_idx = np.concatenate([f.test_indices for f in folds])
    preds = []
    for f in folds:
        clf = RandomForestClassifier(n_estimators=100, random_state=42)
        clf.fit(X.iloc[f.train_indices], y.iloc[f.train_indices])
        preds.append(clf.predict_proba(X.iloc[f.test_indices])[:, 1])
    p = np.concatenate(preds)
    yt = y.iloc[oos_idx].to_numpy()
    return {
        "accuracy": round(float(accuracy_score(yt, p >= 0.5)), 4),
        "roc_auc": round(float(roc_auc_score(yt, p)), 4),
        "brier": round(float(brier_score_loss(yt, p)), 4),
    }


def _run_v2_stationary_rf(ohlcv: pd.DataFrame, bench_close: pd.Series, vol_close: pd.Series, macro_series: dict | None = None, horizon: int = 5) -> dict[str, float]:
    feat_df, chart_df = build_features(ohlcv, benchmark_close=bench_close, vol_close=vol_close, macro_series=macro_series)
    lbl = compute_labels(ohlcv, chart_df["YZ_Vol_21"], method="fixed_horizon", horizon=horizon)
    mask = feat_df.notna().all(axis=1) & lbl["target"].notna() & lbl["t1"].notna()
    X = feat_df.loc[mask, FEATURE_COLUMNS]
    y = lbl.loc[mask, "target"].astype(int)
    t1 = lbl.loc[mask, "t1"]
    folds = build_purged_walk_forward_splits(X.index, t1, n_splits=5, embargo_bars=horizon)
    oos_idx = np.concatenate([f.test_indices for f in folds])
    preds = []
    for f in folds:
        clf = RandomForestClassifier(n_estimators=160, max_depth=6, min_samples_leaf=18, random_state=42, n_jobs=-1)
        clf.fit(X.iloc[f.train_indices], y.iloc[f.train_indices])
        preds.append(clf.predict_proba(X.iloc[f.test_indices])[:, 1])
    p = np.concatenate(preds)
    yt = y.iloc[oos_idx].to_numpy()
    return {
        "accuracy": round(float(accuracy_score(yt, p >= 0.5)), 4),
        "roc_auc": round(float(roc_auc_score(yt, p)), 4),
        "brier": round(float(brier_score_loss(yt, p)), 4),
    }


def main() -> None:
    rows = []
    print("=" * 72)
    print("QuantPulse Reproducible Multi-Stock Benchmark & Ablation Study (5Y Daily)")
    print("=" * 72)

    for ticker in BENCHMARK_TICKERS:
        print(f"\n-> Benchmarking {ticker} ...")
        try:
            bundle = fetch_market_bundle(ticker, period="5y")
            v1 = _run_v1_legacy(bundle["ohlcv"], horizon=5)
            v2 = _run_v2_stationary_rf(bundle["ohlcv"], bundle["benchmark_close"], bundle["vol_close"], bundle.get("macro_series"), horizon=5)
            res = run_full_analysis(
                ticker=ticker,
                period="5y",
                label_method="triple_barrier",
                horizon=5,
                pt_mult=1.5,
                sl_mult=1.5,
                n_splits=5,
                include_news=False,
                fast_mode=False,
            )
            ens = res["models"]["ensemble_metrics"]
            conf = res["conformal"]
            qp = res["backtest"]["strategies"][0]
            raw = res["backtest"]["strategies"][1]
            bh = res["backtest"]["strategies"][3]
            row = {
                "ticker": ticker,
                "market": res["meta"]["market"],
                "oos_samples": res["meta"]["oos_samples"],
                "v1_legacy_auc": v1["roc_auc"],
                "v1_legacy_brier": v1["brier"],
                "v1_legacy_acc": v1["accuracy"],
                "v2_stationary_auc": v2["roc_auc"],
                "v2_stationary_brier": v2["brier"],
                "v3_ensemble_auc": ens["roc_auc"],
                "v3_ensemble_brier": ens["brier_score"],
                "v3_ensemble_acc": ens["accuracy"],
                "v3_ensemble_ece": ens["ece"],
                "v4_singleton_acc": conf["singleton_accuracy"],
                "v4_coverage": conf["empirical_coverage"],
                "v4_abstain_rate": conf["abstain_rate"],
                "v3_raw_sharpe": raw["sharpe"],
                "v4_qp_sharpe": qp["sharpe"],
                "v4_qp_max_dd": qp["max_drawdown_pct"],
                "v4_qp_return_pct": qp["total_return_pct"],
                "v4_dsr": qp["dsr"],
                "bh_sharpe": bh["sharpe"],
                "bh_max_dd": bh["max_drawdown_pct"],
                "bh_return_pct": bh["total_return_pct"],
                "optimal_ffd_d": res["ffd_diagnostics"]["optimal_d"],
            }
            rows.append(row)
            print(
                f"   AUC: V1={v1['roc_auc']:.3f} | V2={v2['roc_auc']:.3f} | V3={ens['roc_auc']:.3f} | "
                f"Brier: V1={v1['brier']:.3f}->{ens['brier_score']:.3f} | "
                f"Sharpe: QP={qp['sharpe']:.2f} vs BH={bh['sharpe']:.2f} | "
                f"MaxDD: QP={qp['max_drawdown_pct']:.1f}% vs BH={bh['max_drawdown_pct']:.1f}%"
            )
        except Exception as exc:
            print(f"   SKIPPED {ticker}: {exc}")

    if not rows:
        print("No benchmark rows produced.")
        return

    df_res = pd.DataFrame(rows)
    agg = {
        "v1_legacy_auc": round(float(df_res["v1_legacy_auc"].mean()), 4),
        "v1_legacy_brier": round(float(df_res["v1_legacy_brier"].mean()), 4),
        "v2_stationary_auc": round(float(df_res["v2_stationary_auc"].mean()), 4),
        "v2_stationary_brier": round(float(df_res["v2_stationary_brier"].mean()), 4),
        "v3_ensemble_auc": round(float(df_res["v3_ensemble_auc"].mean()), 4),
        "v3_ensemble_brier": round(float(df_res["v3_ensemble_brier"].mean()), 4),
        "v3_ensemble_ece": round(float(df_res["v3_ensemble_ece"].mean()), 4),
        "v4_singleton_acc": round(float(df_res["v4_singleton_acc"].mean()), 4),
        "v4_coverage": round(float(df_res["v4_coverage"].mean()), 4),
        "v4_abstain_rate": round(float(df_res["v4_abstain_rate"].mean()), 4),
        "v3_raw_sharpe": round(float(df_res["v3_raw_sharpe"].mean()), 3),
        "v4_qp_sharpe": round(float(df_res["v4_qp_sharpe"].mean()), 3),
        "v4_qp_max_dd": round(float(df_res["v4_qp_max_dd"].mean()), 2),
        "bh_sharpe": round(float(df_res["bh_sharpe"].mean()), 3),
        "bh_max_dd": round(float(df_res["bh_max_dd"].mean()), 2),
        "dd_reduction_pct": round(float(abs(df_res["bh_max_dd"].mean()) - abs(df_res["v4_qp_max_dd"].mean())), 2),
    }

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "methodology": "5-Year Daily OHLCV, 5-Fold Purged & Embargoed Walk-Forward CV, H=5 Trading Days",
        "tickers_count": len(rows),
        "aggregate": agg,
        "tickers": rows,
    }
    (OUT_DIR / "benchmark_summary.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    df_res.to_csv(OUT_DIR / "benchmark_summary.csv", index=False)

    # Generate publication-grade ablation & risk charts
    plt.style.use("dark_background")
    fig, axes = plt.subplots(1, 3, figsize=(16, 5.2), facecolor="#0B0F19")
    for ax in axes:
        ax.set_facecolor("#111622")
        ax.grid(color="#1E293B", linestyle="--", linewidth=0.6)

    x = np.arange(len(df_res))
    w = 0.26
    axes[0].bar(x - w, df_res["v1_legacy_brier"], width=w, color="#64748B", label="V1 Legacy Raw RF")
    axes[0].bar(x, df_res["v2_stationary_brier"], width=w, color="#38BDF8", label="V2 Stationary RF")
    axes[0].bar(x + w, df_res["v3_ensemble_brier"], width=w, color="#10B981", label="V3 Cal. Ensemble")
    axes[0].axhline(0.25, color="#F43F5E", linestyle=":", linewidth=1.1, label="Random (0.25)")
    axes[0].set_title("Probability Calibration (Brier ↓ Better)", fontweight="bold")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(df_res["ticker"], rotation=30, ha="right", fontsize=8)
    axes[0].legend(fontsize=7)

    axes[1].bar(x - 0.18, df_res["bh_max_dd"].abs(), width=0.36, color="#F43F5E", alpha=0.85, label="Buy & Hold Max DD %")
    axes[1].bar(x + 0.18, df_res["v4_qp_max_dd"].abs(), width=0.36, color="#10B981", alpha=0.9, label="QuantPulse (Meta+ACI) %")
    axes[1].set_title("Downside Protection: Max Drawdown % (↓ Better)", fontweight="bold")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(df_res["ticker"], rotation=30, ha="right", fontsize=8)
    axes[1].legend(fontsize=7)

    axes[2].bar(x - 0.18, df_res["v1_legacy_auc"], width=0.36, color="#64748B", label="V1 Legacy AUC")
    axes[2].bar(x + 0.18, df_res["v3_ensemble_auc"], width=0.36, color="#A855F7", label="V3 Ensemble AUC")
    axes[2].axhline(0.50, color="#F59E0B", linestyle=":", linewidth=1.1, label="Chance (0.50)")
    axes[2].set_title("Out-of-Sample ROC-AUC (↑ Better)", fontweight="bold")
    axes[2].set_xticks(x)
    axes[2].set_xticklabels(df_res["ticker"], rotation=30, ha="right", fontsize=8)
    axes[2].legend(fontsize=7)

    fig.suptitle("QuantPulse Multi-Stock Empirical Ablation Study (Purged Walk-Forward CV)", fontsize=13, fontweight="bold")
    plt.tight_layout(rect=[0, 0.02, 1, 0.94])
    fig.savefig(OUT_DIR / "ablation_benchmark.png", dpi=160, facecolor="#0B0F19")
    plt.close(fig)

    print("\n" + "=" * 72)
    print(f"Saved benchmark JSON & figure to {OUT_DIR}")
    print(json.dumps(agg, indent=2))
    print("=" * 72)


if __name__ == "__main__":
    main()
