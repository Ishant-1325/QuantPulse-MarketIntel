"""Adaptive Conformal Inference (ACI, Gibbs & Candès 2021) for non-stationary markets.

Provides online distribution-free prediction sets {UP}, {DOWN}, {UP, DOWN} (ABSTAIN),
or {} under market regime shifts by dynamically updating target miscoverage alpha_t:
    alpha_{t+1} = alpha_t + gamma * (alpha - err_t)
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


def run_adaptive_conformal(
    dates: pd.DatetimeIndex,
    y_true: np.ndarray,
    prob_up: np.ndarray,
    alpha: float = 0.25,
    gamma: float = 0.03,
    calib_window: int = 80,
) -> dict[str, Any]:
    """
    Run strictly causal Adaptive Conformal Inference across out-of-sample predictions.

    Note: In binary classification, a practical target coverage of 75%-85%
    (alpha=0.15..0.25) naturally separates high-conviction singleton calls ({UP} or {DOWN})
    from uncertain noisy bars ({UP, DOWN} -> ABSTAIN). Users can tune alpha interactively.
    """
    y_true = np.asarray(y_true, dtype=np.int64)
    p1 = np.clip(np.asarray(prob_up, dtype=np.float64), 1e-4, 1.0 - 1e-4)
    p0 = 1.0 - p1
    n = len(y_true)

    alpha_t_trace = np.zeros(n, dtype=np.float64)
    q_hat_trace = np.zeros(n, dtype=np.float64)
    covered = np.zeros(n, dtype=np.int64)
    set_size = np.zeros(n, dtype=np.int64)
    pred_sets: list[list[str]] = []
    signals: list[str] = []

    # Causal nonconformity score: s(x, y) = 1 - p(y | x)
    scores_history: list[float] = []
    alpha_t = float(alpha)

    for i in range(n):
        if len(scores_history) < 20:
            # Cold-start conservative threshold before sufficient calibration history
            q_hat = float(1.0 - min(max(alpha_t, 0.05), 0.45))
        else:
            win = np.asarray(scores_history[-calib_window:], dtype=np.float64)
            eff_alpha = float(np.clip(alpha_t, 0.02, 0.95))
            # Finite-sample conformal quantile: ceil((n+1)(1-alpha))/n
            level = min(np.ceil((len(win) + 1) * (1.0 - eff_alpha)) / len(win), 1.0)
            q_hat = float(np.quantile(win, level))

        include_up = (1.0 - p1[i]) <= q_hat
        include_dn = (1.0 - p0[i]) <= q_hat

        pset: list[str] = []
        if include_dn:
            pset.append("DOWN")
        if include_up:
            pset.append("UP")

        if pset == ["UP"]:
            sig = "UP"
        elif pset == ["DOWN"]:
            sig = "DOWN"
        else:
            sig = "ABSTAIN"

        true_label = "UP" if y_true[i] == 1 else "DOWN"
        is_cov = 1 if true_label in pset else 0

        alpha_t_trace[i] = alpha_t
        q_hat_trace[i] = q_hat
        covered[i] = is_cov
        set_size[i] = len(pset)
        pred_sets.append(pset)
        signals.append(sig)

        # Online ACI feedback update after observing y_true[i]
        err_t = 1.0 - float(is_cov)
        alpha_t = float(np.clip(alpha_t + gamma * (alpha - err_t), 0.01, 0.90))
        true_score = (1.0 - p1[i]) if y_true[i] == 1 else (1.0 - p0[i])
        scores_history.append(float(true_score))

    # Next-step live threshold using final updated alpha_t and history
    win_final = np.asarray(scores_history[-calib_window:], dtype=np.float64) if scores_history else np.array([0.5])
    eff_final = float(np.clip(alpha_t, 0.02, 0.95))
    lvl_final = min(np.ceil((len(win_final) + 1) * (1.0 - eff_final)) / len(win_final), 1.0)
    q_hat_live = float(np.quantile(win_final, lvl_final)) if len(win_final) >= 20 else 0.55

    # Summary statistics (skip initial 20 warmup bars if enough data)
    start_idx = 20 if n > 60 else 0
    cov_slice = covered[start_idx:]
    size_slice = set_size[start_idx:]
    y_slice = y_true[start_idx:]
    sig_slice = np.array(signals[start_idx:])

    singleton_mask = size_slice == 1
    singleton_rate = float(np.mean(singleton_mask)) if len(size_slice) else 0.0
    abstain_rate = float(np.mean(size_slice != 1)) if len(size_slice) else 0.0

    if singleton_mask.sum() > 0:
        pred_bin = (sig_slice[singleton_mask] == "UP").astype(np.int64)
        singleton_acc = float(np.mean(pred_bin == y_slice[singleton_mask]))
    else:
        singleton_acc = 0.0

    rolling_cov = pd.Series(covered, dtype=np.float64).rolling(30, min_periods=5).mean().to_numpy()

    # Downsample timeline for fast frontend charting (max ~240 points)
    step = max(1, n // 220)
    timeline = []
    for i in range(0, n, step):
        timeline.append({
            "date": str(dates[i].date()),
            "alpha_t": round(float(alpha_t_trace[i]), 4),
            "target_coverage": round(1.0 - alpha, 3),
            "rolling_coverage": round(float(rolling_cov[i]), 4),
            "set_size": int(set_size[i]),
            "q_hat": round(float(q_hat_trace[i]), 4),
            "signal": signals[i],
        })

    return {
        "alpha": alpha,
        "gamma": gamma,
        "target_coverage": round(1.0 - alpha, 3),
        "empirical_coverage": round(float(np.mean(cov_slice)), 4) if len(cov_slice) else 0.0,
        "singleton_rate": round(singleton_rate, 4),
        "abstain_rate": round(abstain_rate, 4),
        "avg_set_size": round(float(np.mean(size_slice)), 3) if len(size_slice) else 0.0,
        "singleton_accuracy": round(singleton_acc, 4),
        "singleton_count": int(singleton_mask.sum()),
        "q_hat_live": round(q_hat_live, 4),
        "alpha_t_live": round(alpha_t, 4),
        "signals": signals,
        "pred_sets": pred_sets,
        "set_sizes": set_size.tolist(),
        "timeline": timeline,
    }


def classify_live_conformal(prob_up: float, q_hat: float) -> dict[str, Any]:
    """Compute conformal prediction set for the latest live prediction bar."""
    p1 = float(np.clip(prob_up, 1e-4, 1.0 - 1e-4))
    p0 = 1.0 - p1
    pset: list[str] = []
    if (1.0 - p0) <= q_hat:
        pset.append("DOWN")
    if (1.0 - p1) <= q_hat:
        pset.append("UP")

    if pset == ["UP"]:
        verdict = "UP"
        certainty = "HIGH_CONVICTION"
    elif pset == ["DOWN"]:
        verdict = "DOWN"
        certainty = "HIGH_CONVICTION"
    elif len(pset) == 2:
        verdict = "ABSTAIN"
        certainty = "AMBIGUOUS"
    else:
        verdict = "ABSTAIN"
        certainty = "OUT_OF_DISTRIBUTION"

    return {
        "prediction_set": pset,
        "verdict": verdict,
        "certainty": certainty,
        "set_size": len(pset),
        "q_hat_threshold": round(q_hat, 4),
    }
