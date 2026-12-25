"""Multi-Asset Screener & Opportunity Scanner."""

from __future__ import annotations

import logging
from typing import Any

from .data import ALL_KNOWN_TICKERS, UNIVERSES
from .pipeline import run_full_analysis

logger = logging.getLogger(__name__)


def scan_tickers(
    tickers: list[str],
    period: str = "3y",
    horizon: int = 5,
    label_method: str = "triple_barrier",
) -> dict[str, Any]:
    """Scan a list of tickers using fast walk-forward pipeline and rank by QuantPulse Score."""
    results: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []

    seen: set[str] = set()
    clean = []
    for t in tickers:
        tu = t.upper().strip()
        if tu and tu not in seen:
            seen.add(tu)
            clean.append(tu)

    for ticker in clean[:12]:
        try:
            res = run_full_analysis(
                ticker=ticker,
                period=period,
                label_method=label_method,
                horizon=horizon,
                n_splits=4,
                include_news=False,
                fast_mode=True,
            )
            qp_strat = res["backtest"]["strategies"][0]
            known = ALL_KNOWN_TICKERS.get(ticker, {})
            results.append({
                "ticker": ticker,
                "name": res["meta"]["name"] or known.get("name", ticker),
                "sector": res["meta"]["sector"] or known.get("sector", "Equities"),
                "currency_symbol": res["meta"]["currency_symbol"],
                "price": res["quote"]["price"],
                "change_1d_pct": res["quote"]["change_1d_pct"],
                "change_5d_pct": res["quote"]["change_5d_pct"],
                "change_21d_pct": res["quote"]["change_21d_pct"],
                "sparkline": res["quote"]["sparkline"],
                "quantpulse_score": res["forecast"]["quantpulse_score"],
                "action_signal": res["forecast"]["action_signal"],
                "action_code": res["forecast"]["action_code"],
                "prob_up": res["forecast"]["prob_up"],
                "meta_conviction": res["forecast"]["meta_conviction"],
                "conformal_verdict": res["forecast"]["conformal"]["verdict"],
                "conformal_certainty": res["forecast"]["conformal"]["certainty"],
                "regime_name": res["regime"]["current"]["short"],
                "regime_color": res["regime"]["current"]["color"],
                "roc_auc": res["models"]["ensemble_metrics"]["roc_auc"],
                "accuracy": res["models"]["ensemble_metrics"]["accuracy"],
                "oos_sharpe": qp_strat["sharpe"],
                "max_drawdown_pct": qp_strat["max_drawdown_pct"],
                "dsr": qp_strat["dsr"],
                "rsi_14": next((x["value"] for x in res["indicators"] if "RSI" in x["name"]), 50.0),
                "yz_vol_pct": next((x["value"] for x in res["indicators"] if "Yang-Zhang" in x["name"]), 20.0),
            })
        except Exception as exc:
            logger.warning("Screener skipped %s: %s", ticker, exc)
            errors.append({"ticker": ticker, "error": str(exc)})

    results.sort(key=lambda r: r["quantpulse_score"], reverse=True)
    return {
        "count": len(results),
        "skipped": errors,
        "period": period,
        "horizon": horizon,
        "label_method": label_method,
        "universes": {k: {"label": v["label"], "count": len(v["tickers"])} for k, v in UNIVERSES.items()},
        "rows": results,
    }
