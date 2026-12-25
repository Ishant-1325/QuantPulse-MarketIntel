"""Explainable AI (XAI) module: SHAP TreeExplainer + permutation & group attribution."""

from __future__ import annotations

import logging
from typing import Any

import numpy as np
import pandas as pd

from .features import FEATURE_METADATA

logger = logging.getLogger(__name__)


def _extract_positive_shap(shap_vals: Any, n_features: int) -> np.ndarray:
    """Normalize SHAP output across versions/models into shape (N, F) for class 1 (UP)."""
    if hasattr(shap_vals, "values"):
        vals = np.asarray(shap_vals.values)
    elif isinstance(shap_vals, list):
        vals = np.asarray(shap_vals[1] if len(shap_vals) > 1 else shap_vals[0])
    else:
        vals = np.asarray(shap_vals)

    if vals.ndim == 3:
        # (N, F, C) -> pick class 1
        vals = vals[:, :, 1] if vals.shape[2] > 1 else vals[:, :, 0]
    if vals.ndim == 1:
        vals = vals.reshape(1, -1)
    if vals.shape[1] != n_features:
        raise ValueError(f"Unexpected SHAP feature dimension: {vals.shape}")
    return vals.astype(np.float64)


def compute_explanations(
    model: Any,
    X_bg: pd.DataFrame,
    X_eval: pd.DataFrame,
    x_latest: pd.DataFrame,
    feature_names: list[str],
    base_prob: float | None = None,
) -> dict[str, Any]:
    """
    Compute global feature importance, domain-group shares, and local waterfall
    attribution for the live prediction.

    Uses exact SHAP TreeExplainer when `shap` supports the model, with a fast
    clean feature-importance + perturbation sensitivity fallback.
    """
    method_used = "SHAP TreeExplainer"
    n_f = len(feature_names)
    eval_sample = X_eval.iloc[-min(len(X_eval), 160):]
    shap_matrix: np.ndarray | None = None
    shap_latest: np.ndarray | None = None
    expected_val: float = float(base_prob if base_prob is not None else 0.5)

    try:
        import shap

        # If model is an sklearn Pipeline, unwrap estimator and transform inputs
        est = model
        Xe = eval_sample.to_numpy(dtype=np.float64)
        Xl = x_latest.to_numpy(dtype=np.float64)
        if hasattr(model, "named_steps") and "clf" in model.named_steps:
            est = model.named_steps["clf"]
            if "scaler" in model.named_steps:
                Xe = model.named_steps["scaler"].transform(Xe)
                Xl = model.named_steps["scaler"].transform(Xl)

        explainer = shap.TreeExplainer(est)
        sv_eval = explainer.shap_values(Xe, check_additivity=False)
        sv_last = explainer.shap_values(Xl, check_additivity=False)
        shap_matrix = _extract_positive_shap(sv_eval, n_f)
        shap_latest = _extract_positive_shap(sv_last, n_f)[0]

        ev = getattr(explainer, "expected_value", expected_val)
        if isinstance(ev, (list, np.ndarray)):
            arr = np.asarray(ev).ravel()
            expected_val = float(arr[1] if len(arr) > 1 else arr[0])
        else:
            expected_val = float(ev)
        # Convert log-odds base value to probability scale only for display flag
        is_log_odds = (expected_val < 0.0 or expected_val > 1.0)
        if is_log_odds:
            expected_val = float(1.0 / (1.0 + np.exp(-np.clip(expected_val, -10, 10))))
    except Exception as exc:
        logger.info("TreeSHAP unavailable (%s); using model-agnostic perturbation attribution.", exc)
        method_used = "Perturbation Attribution"
        shap_matrix, shap_latest, expected_val = _fallback_attribution(model, X_bg, eval_sample, x_latest)

    # Global mean |contribution|
    mean_abs = np.mean(np.abs(shap_matrix), axis=0)
    total_abs = float(np.sum(mean_abs)) + 1e-12

    global_items = []
    group_totals: dict[str, float] = {}
    for idx, fname in enumerate(feature_names):
        meta = FEATURE_METADATA.get(fname, {"label": fname, "group": "Other"})
        imp = float(mean_abs[idx])
        grp = meta["group"]
        group_totals[grp] = group_totals.get(grp, 0.0) + imp
        global_items.append({
            "feature": fname,
            "label": meta["label"],
            "group": grp,
            "importance": round(imp, 5),
            "share_pct": round(100.0 * imp / total_abs, 2),
        })

    global_items.sort(key=lambda d: d["importance"], reverse=True)
    group_shares = sorted(
        [
            {"group": g, "share_pct": round(100.0 * val / total_abs, 2), "importance": round(val, 5)}
            for g, val in group_totals.items()
        ],
        key=lambda d: d["share_pct"],
        reverse=True,
    )

    # Local waterfall drivers for latest bar
    latest_vals = x_latest.iloc[0].to_numpy(dtype=np.float64)
    local_items = []
    for idx, fname in enumerate(feature_names):
        meta = FEATURE_METADATA.get(fname, {"label": fname, "group": "Other"})
        contrib = float(shap_latest[idx])
        local_items.append({
            "feature": fname,
            "label": meta["label"],
            "group": meta["group"],
            "value": round(float(latest_vals[idx]), 4),
            "contribution": round(contrib, 5),
            "direction": "bullish" if contrib >= 0 else "bearish",
        })

    local_items.sort(key=lambda d: abs(d["contribution"]), reverse=True)

    return {
        "method": method_used,
        "base_value": round(expected_val, 4),
        "global_importance": global_items[:18],
        "group_shares": group_shares,
        "local_waterfall": local_items[:14],
    }


def _fallback_attribution(
    model: Any,
    X_bg: pd.DataFrame,
    X_eval: pd.DataFrame,
    x_latest: pd.DataFrame,
) -> tuple[np.ndarray, np.ndarray, float]:
    """Model-agnostic mean-baseline occlusion attribution (always finite & additive-like)."""
    bg_median = X_bg.median().to_numpy(dtype=np.float64)
    n_f = len(bg_median)

    p_last = float(model.predict_proba(x_latest)[0, 1])
    x_row = x_latest.iloc[0].to_numpy(dtype=np.float64)
    # Batch single-feature replacements for fast evaluation
    perturbed = np.tile(x_row, (n_f, 1))
    np.fill_diagonal(perturbed, bg_median)
    pert_df = pd.DataFrame(perturbed, columns=x_latest.columns)
    p_pert = model.predict_proba(pert_df)[:, 1]
    latest_contrib = p_last - p_pert

    # Global importance via model feature_importances_ or coef_ or abs latest
    if hasattr(model, "feature_importances_"):
        g_imp = np.asarray(model.feature_importances_, dtype=np.float64)
    elif hasattr(model, "named_steps") and hasattr(model.named_steps.get("clf"), "coef_"):
        g_imp = np.abs(np.asarray(model.named_steps["clf"].coef_, dtype=np.float64)).ravel()
    else:
        g_imp = np.abs(latest_contrib)

    global_mat = np.tile(g_imp, (max(len(X_eval), 1), 1))
    bg_base = float(np.mean(model.predict_proba(X_bg.iloc[-min(len(X_bg), 100):])[:, 1]))
    return global_mat, latest_contrib, bg_base
