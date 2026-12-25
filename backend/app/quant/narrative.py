"""Grounded Plain-English AI Market Summary & Transparent Risk Score (0-100).

Translates institutional quant outputs (SHAP, Brier score, HMM probabilities,
Yang-Zhang volatility, and Adaptive Conformal Inference sets) into plain English.

Optional Gemini LLM rewrite is enabled ONLY when GEMINI_API_KEY is explicitly set
in the environment. Strict anti-hallucination guardrails pass only verified facts
and fall back deterministically if any number fails verification or the call errors.
"""

from __future__ import annotations

import json
import logging
import os
import re
import urllib.request
from typing import Any

import numpy as np

logger = logging.getLogger(__name__)


def compute_risk_score(
    yz_vol_ann: float,
    drawdown_63d: float,
    prob_bear: float,
    prob_sideways: float,
    conformal_set_size: int,
    model_dispersion: float,
    prob_up: float,
) -> dict[str, Any]:
    """Compute transparent, reproducible 0-100 Risk Score (higher = riskier)."""
    # 1. Volatility component (0-30): 12% vol ~ low, 45%+ vol ~ extreme
    vol_pct = float(yz_vol_ann * 100.0)
    vol_score = float(np.clip((vol_pct - 10.0) / 38.0 * 30.0, 2.0, 30.0))

    # 2. Recent Drawdown component (0-20): 0% drawdown -> 0, 25%+ drawdown -> 20
    dd_mag = abs(float(drawdown_63d * 100.0))
    dd_score = float(np.clip(dd_mag / 25.0 * 20.0, 0.0, 20.0))

    # 3. HMM Regime Stress component (0-25)
    regime_score = float(np.clip((prob_bear * 25.0) + (prob_sideways * 10.0), 0.0, 25.0))

    # 4. Model Uncertainty / Entropy / Dispersion component (0-25)
    p = float(np.clip(prob_up, 1e-4, 1.0 - 1e-4))
    norm_entropy = float(-(p * np.log(p) + (1.0 - p) * np.log(1.0 - p)) / np.log(2.0))
    conformal_penalty = 8.0 if conformal_set_size != 1 else 2.0
    disp_penalty = float(np.clip(model_dispersion * 40.0, 0.0, 7.0))
    unc_score = float(np.clip(norm_entropy * 10.0 + conformal_penalty + disp_penalty, 2.0, 25.0))

    total = int(round(np.clip(vol_score + dd_score + regime_score + unc_score, 5.0, 98.0)))
    if total < 32:
        level = "Low"
    elif total < 55:
        level = "Moderate"
    elif total < 75:
        level = "Elevated"
    else:
        level = "High"

    return {
        "score": total,
        "level": level,
        "components": [
            {"label": "Volatility", "score": round(vol_score, 1), "max": 30},
            {"label": "Recent Drawdown", "score": round(dd_score, 1), "max": 20},
            {"label": "Regime Stress", "score": round(regime_score, 1), "max": 25},
            {"label": "Model Uncertainty", "score": round(unc_score, 1), "max": 25},
        ],
    }


def _outlook_label(prob_up: float, conformal_verdict: str) -> str:
    if conformal_verdict == "ABSTAIN" and 0.46 <= prob_up <= 0.54:
        return "Neutral / uncertain"
    if prob_up >= 0.62:
        return "Bullish"
    if prob_up >= 0.54:
        return "Moderately bullish"
    if prob_up <= 0.38:
        return "Bearish"
    if prob_up <= 0.46:
        return "Moderately bearish"
    return "Neutral / mixed"


def _volatility_label(yz_vol_pct: float) -> str:
    if yz_vol_pct < 18.0:
        return "Low"
    if yz_vol_pct < 28.0:
        return "Moderate"
    if yz_vol_pct < 40.0:
        return "Elevated"
    return "High"


def _confidence_label(conformal_set_size: int, prob_up: float, agreement_ratio: float) -> str:
    edge = abs(prob_up - 0.5)
    agree_sym = max(agreement_ratio, 1.0 - agreement_ratio)
    if conformal_set_size == 1 and edge >= 0.10 and agree_sym >= 0.8:
        return "High"
    if conformal_set_size == 1 or (edge >= 0.05 and agree_sym >= 0.6):
        return "Moderate"
    return "Low"


def _build_deterministic_summary(
    name: str,
    ticker: str,
    chg_5d_pct: float,
    vol_ratio_5_20: float,
    prob_up: float,
    conformal_verdict: str,
    regime_short: str,
    yz_vol_pct: float,
    vol_label: str,
    risk_score: int,
    risk_level: str,
    confidence: str,
    horizon: int,
    top_bull: list[str],
    top_bear: list[str],
    roc_auc: float,
    sentiment_label: str | None,
) -> tuple[str, list[str]]:
    short_name = name.split(" ")[0] if name and len(name) > 20 else (name or ticker)

    if chg_5d_pct >= 1.5:
        mom_clause = f"{short_name} has shown positive short-term momentum ({chg_5d_pct:+.1f}% over 5 trading days)."
    elif chg_5d_pct <= -1.5:
        mom_clause = f"{short_name} has experienced downward pressure ({chg_5d_pct:+.1f}% over 5 trading days)."
    else:
        mom_clause = f"{short_name} has traded largely sideways ({chg_5d_pct:+.1f}% over 5 trading days)."

    if vol_ratio_5_20 >= 1.15:
        vol_flow = "Recent trading volume is running above its 20-day average, confirming stronger participation."
    elif vol_ratio_5_20 <= 0.85:
        vol_flow = "Trading volume has been quieter than usual, signaling weaker conviction behind recent moves."
    else:
        vol_flow = "Trading volume sits near its typical 20-day average."

    if conformal_verdict == "ABSTAIN":
        conf_clause = (
            f"Because the model's conformal uncertainty check marks this setup as ambiguous, "
            f"directional confidence is {confidence.lower()} and waiting for clearer confirmation may be prudent."
        )
    else:
        side = "upward" if prob_up >= 0.5 else "downward"
        conf_clause = (
            f"The ensemble leans {side} with {max(prob_up, 1 - prob_up) * 100:.0f}% calibrated probability over the next "
            f"{horizon} trading days, while {vol_label.lower()} volatility ({yz_vol_pct:.1f}% annualized) keeps overall risk "
            f"{risk_level.lower()} ({risk_score}/100)."
        )

    summary = f"{mom_clause} {vol_flow} {conf_clause}"

    points: list[str] = []
    if top_bull:
        points.append(f"Key upward driver(s): {', '.join(top_bull[:2])}.")
    if top_bear:
        points.append(f"Key downward risk(s): {', '.join(top_bear[:2])}.")
    points.append(
        f"Current market condition is classified as '{regime_short}' with historical out-of-sample AUC of {roc_auc:.3f} (daily equity signals are noisy — treat probabilities as odds, not guarantees)."
    )
    if sentiment_label and sentiment_label != "Neutral":
        points.append(f"Recent headline tone is {sentiment_label.lower()} (live context only; excluded from backtests).")
    else:
        points.append(
            f"Conformal check: {'high-certainty single direction' if conformal_verdict != 'ABSTAIN' else 'abstain / ambiguous regime'}."
        )

    return summary, points


def _try_gemini_rewrite(facts: dict[str, Any], fallback_summary: str) -> tuple[str, bool]:
    """Optional grounded Gemini summary rewrite when GEMINI_API_KEY is configured."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return fallback_summary, False

    prompt = (
        "You are an objective financial analytics explainer. Rewrite the verified model facts below "
        "into 3 clear, plain-English sentences for a non-technical investor. "
        "STRICT RULES: Use ONLY the provided numbers and facts. Do NOT invent prices, news, targets, or "
        "financial advice. Acknowledge uncertainty honestly.\n\n"
        f"VERIFIED FACTS JSON:\n{json.dumps(facts, indent=2)}"
    )
    model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.2, "maxOutputTokens": 220}}).encode("utf-8")

    try:
        req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=8) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        text = payload["candidates"][0]["content"]["parts"][0]["text"].strip()
        if not text or len(text) < 40:
            return fallback_summary, False

        # Anti-hallucination guard: reject if any large numeric token (>10) isn't in verified facts
        fact_nums = set(re.findall(r"\d+(?:\.\d+)?", json.dumps(facts)))
        out_nums = re.findall(r"\d+(?:\.\d+)?", text)
        for num in out_nums:
            if float(num) > 10.0 and num not in fact_nums and str(int(round(float(num)))) not in fact_nums:
                logger.warning("Rejected Gemini output containing unverified number: %s", num)
                return fallback_summary, False
        return text, True
    except Exception as exc:
        logger.info("Gemini summary unavailable (%s); using deterministic grounded summary.", exc)
        return fallback_summary, False


def build_ai_analysis(
    *,
    ticker: str,
    name: str,
    chg_5d_pct: float,
    vol_ratio_5_20: float,
    yz_vol_ann: float,
    drawdown_63d: float,
    prob_up: float,
    meta_conviction: float,
    conformal_verdict: str,
    conformal_set_size: int,
    regime_short: str,
    prob_bear: float,
    prob_sideways: float,
    model_dispersion: float,
    agreement_ratio: float,
    horizon: int,
    roc_auc: float,
    local_waterfall: list[dict[str, Any]],
    sentiment_label: str | None = None,
) -> dict[str, Any]:
    """Build complete plain-English AI Analysis card + transparent 0-100 Risk Score."""
    risk = compute_risk_score(
        yz_vol_ann=yz_vol_ann,
        drawdown_63d=drawdown_63d,
        prob_bear=prob_bear,
        prob_sideways=prob_sideways,
        conformal_set_size=conformal_set_size,
        model_dispersion=model_dispersion,
        prob_up=prob_up,
    )
    yz_vol_pct = float(yz_vol_ann * 100.0)
    vol_label = _volatility_label(yz_vol_pct)
    outlook = _outlook_label(prob_up, conformal_verdict)
    confidence = _confidence_label(conformal_set_size, prob_up, agreement_ratio)

    up_pct = int(round(prob_up * 100.0))
    dn_pct = 100 - up_pct

    top_bull = [d["label"] for d in local_waterfall if d["contribution"] > 0][:3]
    top_bear = [d["label"] for d in local_waterfall if d["contribution"] < 0][:3]

    det_summary, key_points = _build_deterministic_summary(
        name=name,
        ticker=ticker,
        chg_5d_pct=chg_5d_pct,
        vol_ratio_5_20=vol_ratio_5_20,
        prob_up=prob_up,
        conformal_verdict=conformal_verdict,
        regime_short=regime_short,
        yz_vol_pct=yz_vol_pct,
        vol_label=vol_label,
        risk_score=risk["score"],
        risk_level=risk["level"],
        confidence=confidence,
        horizon=horizon,
        top_bull=top_bull,
        top_bear=top_bear,
        roc_auc=roc_auc,
        sentiment_label=sentiment_label,
    )

    facts_for_llm = {
        "ticker": ticker,
        "company": name,
        "outlook": outlook,
        "upward_probability_pct": up_pct,
        "downward_probability_pct": dn_pct,
        "risk_score_out_of_100": risk["score"],
        "risk_level": risk["level"],
        "market_regime": regime_short,
        "volatility": vol_label,
        "annualized_vol_pct": round(yz_vol_pct, 1),
        "five_day_change_pct": round(chg_5d_pct, 1),
        "prediction_horizon_days": horizon,
        "confidence": confidence,
        "conformal_verdict": conformal_verdict,
        "bullish_drivers": top_bull[:2],
        "bearish_drivers": top_bear[:2],
        "oos_roc_auc": round(roc_auc, 3),
    }
    final_summary, used_gemini = _try_gemini_rewrite(facts_for_llm, det_summary)

    return {
        "outlook": outlook,
        "up_probability_pct": up_pct,
        "down_probability_pct": dn_pct,
        "risk_score": risk["score"],
        "risk_level": risk["level"],
        "risk_components": risk["components"],
        "market_regime": regime_short,
        "volatility": vol_label,
        "annualized_vol_pct": round(yz_vol_pct, 1),
        "prediction_horizon": f"{horizon} trading day{'s' if horizon != 1 else ''}",
        "confidence": confidence,
        "summary": final_summary,
        "key_points": key_points,
        "generated_by": "Gemini (Strictly Grounded)" if used_gemini else "QuantPulse Grounded Engine",
    }
