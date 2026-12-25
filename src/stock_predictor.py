"""Upgraded QuantPulse v2.0 CLI entrypoint (backwards-compatible with original src/stock_predictor.py).

Usage:
  python src/stock_predictor.py --ticker TCS.NS --period 5y --horizon 5
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.quant.pipeline import run_full_analysis
from app.quant.report_export import generate_tearsheet_html


def main() -> None:
    parser = argparse.ArgumentParser(description="QuantPulse v2.0 Quantitative Stock Trend CLI")
    parser.add_argument("--ticker", type=str, required=True, help="Ticker symbol (e.g., TCS.NS, AAPL, NVDA)")
    parser.add_argument("--period", type=str, default="5y", help="Historical window (2y, 3y, 5y, 10y)")
    parser.add_argument("--horizon", type=int, default=5, help="Prediction horizon in trading days")
    parser.add_argument("--method", type=str, default="triple_barrier", choices=["triple_barrier", "fixed_horizon"])
    parser.add_argument("--alpha", type=float, default=0.25, help="Conformal miscoverage rate (0.25 = 75% target)")
    parser.add_argument("--export-html", action="store_true", help="Save self-contained HTML research tear sheet")
    parser.add_argument("--export-json", action="store_true", help="Save full JSON analysis output")
    args = parser.parse_args()

    print(f"Running QuantPulse v2.0 pipeline for {args.ticker.upper()} ({args.period}, H={args.horizon}D, {args.method}) ...")
    res = run_full_analysis(
        ticker=args.ticker,
        period=args.period,
        label_method=args.method,
        horizon=args.horizon,
        alpha=args.alpha,
    )

    fc = res["forecast"]
    reg = res["regime"]["current"]
    ens = res["models"]["ensemble_metrics"]
    qp = res["backtest"]["strategies"][0]
    bh = res["backtest"]["strategies"][-1]
    sym = res["meta"]["currency_symbol"]

    print("\n" + "=" * 68)
    print(f"  {res['meta']['ticker']} — {res['meta']['name']}  |  {sym}{res['quote']['price']:,.2f} ({res['quote']['change_1d_pct']:+.2f}%)")
    print("=" * 68)
    print(f"  Verdict         : {fc['action_signal']}  (Score: {fc['quantpulse_score']}/100)")
    print(f"  Calibrated P(UP): {fc['prob_up'] * 100:.1f}%  |  Meta Gate: {fc['meta_conviction'] * 100:.1f}%")
    print(f"  Conformal Set   : {{{', '.join(fc['conformal']['prediction_set'])}}}  ({fc['conformal']['certainty']})")
    print(f"  HMM Regime      : {reg['name']} ({reg['confidence'] * 100:.1f}% conf)")
    print(f"  Barriers        : Stop {sym}{fc['barrier_plan']['stop_loss_price']} | Target {sym}{fc['barrier_plan']['take_profit_price']} (R:R {fc['barrier_plan']['risk_reward_ratio']}:1)")
    print("-" * 68)
    print(f"  OOS ROC-AUC     : {ens['roc_auc']:.4f}  |  Brier: {ens['brier_score']:.4f}  |  ECE: {ens['ece']:.4f}")
    print(f"  QuantPulse Ret  : {qp['total_return_pct']:+.2f}%  |  Sharpe: {qp['sharpe']:.3f}  |  DSR: {qp['dsr']:.3f}  |  MaxDD: {qp['max_drawdown_pct']:.2f}%")
    print(f"  Buy & Hold Ret  : {bh['total_return_pct']:+.2f}%  |  Sharpe: {bh['sharpe']:.3f}  |  MaxDD: {bh['max_drawdown_pct']:.2f}%")
    print("-" * 68)
    print("  Top Local SHAP Drivers:")
    for d in res["xai"]["local_waterfall"][:5]:
        print(f"    {d['label']:<28} {d['contribution']:+.5f} ({d['direction']})")
    print("=" * 68)

    out_dir = ROOT / "outputs"
    out_dir.mkdir(exist_ok=True)
    if args.export_html:
        p = out_dir / f"{res['meta']['ticker']}_tearsheet.html"
        p.write_text(generate_tearsheet_html(res), encoding="utf-8")
        print(f"Saved HTML tear sheet -> {p}")
    if args.export_json:
        p = out_dir / f"{res['meta']['ticker']}_analysis.json"
        p.write_text(json.dumps(res, indent=2), encoding="utf-8")
        print(f"Saved JSON report     -> {p}")


if __name__ == "__main__":
    main()
