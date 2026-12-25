"""Live news headline ingestion & financial domain lexicon sentiment scoring.

IMPORTANT: Sentiment scores are surfaced strictly for LIVE inference context and
NEVER joined retroactively into historical training/backtest windows to prevent
look-ahead bias (point-in-time news timestamps are unavailable on free feeds).
"""

from __future__ import annotations

import logging
import re
from datetime import datetime, timezone
from typing import Any

import yfinance as yf

logger = logging.getLogger(__name__)

POSITIVE_TERMS: dict[str, float] = {
    "beat": 1.6, "beats": 1.6, "beating": 1.4, "surge": 1.5, "surges": 1.5,
    "soar": 1.6, "soars": 1.6, "rally": 1.3, "rallies": 1.3, "gain": 1.0,
    "gains": 1.0, "upgrade": 1.8, "upgraded": 1.8, "outperform": 1.5,
    "buy": 1.1, "bullish": 1.6, "record": 1.3, "growth": 1.1, "strong": 1.2,
    "profit": 1.0, "profits": 1.0, "raise": 1.2, "raises": 1.2, "raised": 1.2,
    "boost": 1.3, "boosts": 1.3, "dividend": 0.9, "buyback": 1.2, "breakout": 1.3,
    "expansion": 1.0, "win": 1.2, "wins": 1.2, "deal": 0.9, "order": 0.8,
    "approval": 1.2, "approved": 1.2, "positive": 1.0, "optimism": 1.2,
    "rebound": 1.1, "recover": 1.0, "recovery": 1.0, "high": 0.7, "accelerat": 1.1,
}

NEGATIVE_TERMS: dict[str, float] = {
    "miss": -1.7, "misses": -1.7, "missed": -1.6, "plunge": -1.8, "plunges": -1.8,
    "tumble": -1.5, "tumbles": -1.5, "drop": -1.1, "drops": -1.1, "fall": -1.0,
    "falls": -1.0, "slump": -1.5, "downgrade": -1.8, "downgraded": -1.8,
    "underperform": -1.5, "sell": -1.1, "bearish": -1.6, "loss": -1.3, "losses": -1.3,
    "cut": -1.2, "cuts": -1.2, "lower": -0.9, "warning": -1.4, "warn": -1.3,
    "lawsuit": -1.5, "probe": -1.4, "investigation": -1.5, "fine": -1.2, "fraud": -2.0,
    "layoff": -1.3, "layoffs": -1.3, "debt": -0.8, "decline": -1.1, "weak": -1.2,
    "weakness": -1.2, "risk": -0.6, "delay": -1.0, "tariff": -1.0, "recall": -1.4,
    "crash": -1.9, "negative": -1.0, "fear": -1.1, "selloff": -1.6, "halt": -1.3,
}

NEGATIONS = {"not", "no", "never", "without", "unlikely", "fails", "failed"}


def score_headline(text: str) -> float:
    """Return sentiment polarity in [-1.0, +1.0] using financial lexicon + negation check."""
    tokens = re.findall(r"[a-zA-Z]+", text.lower())
    if not tokens:
        return 0.0

    score = 0.0
    hits = 0
    for i, tok in enumerate(tokens):
        val = POSITIVE_TERMS.get(tok)
        if val is None:
            val = NEGATIVE_TERMS.get(tok)
        if val is None and tok.startswith("accelerat"):
            val = 1.1
        if val is not None:
            # Flip sign if negated in previous 2 words
            if any(tokens[j] in NEGATIONS for j in range(max(0, i - 2), i)):
                val = -val * 0.7
            score += val
            hits += 1

    if hits == 0:
        return 0.0
    normed = score / (np.sqrt(hits) * 2.2) if False else score / ((hits ** 0.6) * 2.5)
    return float(max(-1.0, min(1.0, normed)))


def fetch_news_sentiment(ticker: str, max_items: int = 10) -> dict[str, Any]:
    """Fetch recent news headlines from yfinance and compute aggregate live sentiment."""
    ticker = ticker.upper().strip()
    articles: list[dict[str, Any]] = []

    try:
        raw_news = yf.Ticker(ticker).news or []
        for item in raw_news[:max_items]:
            content = item.get("content") if isinstance(item.get("content"), dict) else item
            title = (content.get("title") or item.get("title") or "").strip()
            if not title:
                continue
            provider = content.get("provider") or {}
            publisher = (
                provider.get("displayName")
                if isinstance(provider, dict)
                else item.get("publisher", "Market Wire")
            ) or "Market Wire"

            canon = content.get("canonicalUrl") or content.get("clickThroughUrl") or {}
            link = (canon.get("url") if isinstance(canon, dict) else item.get("link", "")) or ""

            pub_date = content.get("pubDate") or item.get("providerPublishTime")
            published_str = ""
            if isinstance(pub_date, (int, float)):
                published_str = datetime.fromtimestamp(pub_date, tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
            elif isinstance(pub_date, str):
                published_str = pub_date[:16].replace("T", " ")

            polarity = score_headline(title)
            if polarity >= 0.18:
                label = "Bullish"
            elif polarity <= -0.18:
                label = "Bearish"
            else:
                label = "Neutral"

            articles.append({
                "title": title,
                "publisher": publisher,
                "link": link,
                "published": published_str,
                "score": round(polarity, 3),
                "label": label,
            })
    except Exception as exc:
        logger.warning("News sentiment fetch failed for %s: %s", ticker, exc)

    if not articles:
        return {
            "ticker": ticker,
            "aggregate_score": 0.0,
            "sentiment_label": "Neutral",
            "article_count": 0,
            "bullish_count": 0,
            "bearish_count": 0,
            "neutral_count": 0,
            "articles": [],
            "live_only_note": "Displayed for live context only; excluded from historical backtests to prevent look-ahead bias.",
        }

    scores = [a["score"] for a in articles]
    agg = float(sum(scores) / len(scores))
    bull_n = sum(1 for a in articles if a["label"] == "Bullish")
    bear_n = sum(1 for a in articles if a["label"] == "Bearish")
    neut_n = len(articles) - bull_n - bear_n

    label = "Bullish" if agg >= 0.12 else ("Bearish" if agg <= -0.12 else "Neutral")
    return {
        "ticker": ticker,
        "aggregate_score": round(agg, 3),
        "sentiment_label": label,
        "article_count": len(articles),
        "bullish_count": bull_n,
        "bearish_count": bear_n,
        "neutral_count": neut_n,
        "articles": articles,
        "live_only_note": "Displayed for live context only; excluded from historical backtests to prevent look-ahead bias.",
    }
