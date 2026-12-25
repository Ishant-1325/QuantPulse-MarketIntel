"""Scheduled post-market-close batch job to pre-compute & cache QuantPulse predictions.

Run via cron / Render Cron Job / Task Scheduler so web users receive instant (<20 ms)
cached inference without retraining 5 ML models on every search.

Example:
    PYTHONPATH=backend python scripts/refresh_predictions.py --tickers TCS.NS,INFY.NS,RELIANCE.NS,AAPL,NVDA,MSFT
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app import db
from app.quant.pipeline import run_full_analysis

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("refresh_predictions")

DEFAULT_BATCH = [
    "TCS.NS", "INFY.NS", "RELIANCE.NS", "HDFCBANK.NS", "ICICIBANK.NS",
    "SBIN.NS", "BHARTIARTL.NS", "ITC.NS", "LT.NS", "WIPRO.NS",
    "AAPL", "MSFT", "NVDA", "GOOGL", "AMZN", "META", "TSLA", "SPY", "QQQ",
]


def main() -> None:
    parser = argparse.ArgumentParser(description="Pre-compute and cache QuantPulse predictions")
    parser.add_argument("--tickers", type=str, default="", help="Comma-separated ticker list")
    parser.add_argument("--period", type=str, default="5y")
    parser.add_argument("--horizon", type=int, default=5)
    args = parser.parse_args()

    db.init_db()
    tickers = [t.strip().upper() for t in args.tickers.split(",") if t.strip()] or DEFAULT_BATCH
    ok = 0
    for ticker in tickers:
        try:
            logger.info("Pre-computing %s (%s, H=%dD)...", ticker, args.period, args.horizon)
            res = run_full_analysis(
                ticker=ticker,
                period=args.period,
                label_method="triple_barrier",
                horizon=args.horizon,
                include_news=True,
                force_refresh=True,
            )
            cache_key = db.make_prediction_cache_key(ticker, args.period, "triple_barrier", args.horizon, 0.25)
            db.set_cached_prediction(cache_key, ticker, res)
            try:
                db.log_prediction_snapshot(db.get_demo_user_id(), res)
            except Exception:
                pass
            ok += 1
            logger.info("Cached %s (Score=%d, Risk=%d, P(UP)=%.1f%%)",
                        ticker, res["forecast"]["quantpulse_score"], res["ai_analysis"]["risk_score"],
                        res["forecast"]["prob_up"] * 100)
        except Exception as exc:
            logger.warning("Failed %s: %s", ticker, exc)
    logger.info("Batch complete: %d/%d tickers cached.", ok, len(tickers))


if __name__ == "__main__":
    main()
