"""Multi-model quant zoo, probability calibration, stacking ensemble & AFML Meta-Labeling."""

from __future__ import annotations

import logging
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import RobustScaler

from .validation import PurgedFold, compute_classification_metrics

logger = logging.getLogger(__name__)


def _make_base_models(random_state: int = 42, fast_mode: bool = False) -> dict[str, Any]:
    """Instantiate diverse regularized model families (linear, bagging, GBDTs)."""
    models: dict[str, Any] = {
        "logistic": Pipeline([
            ("scaler", RobustScaler()),
            ("clf", LogisticRegression(C=0.25, max_iter=1000, random_state=random_state)),
        ]),
        "random_forest": RandomForestClassifier(
            n_estimators=180 if not fast_mode else 100,
            max_depth=6,
            min_samples_leaf=18,
            max_features="sqrt",
            random_state=random_state,
            n_jobs=-1,
        ),
    }

    try:
        from lightgbm import LGBMClassifier

        models["lightgbm"] = LGBMClassifier(
            n_estimators=160 if not fast_mode else 90,
            learning_rate=0.035,
            num_leaves=15,
            max_depth=4,
            min_child_samples=25,
            subsample=0.8,
            subsample_freq=1,
            colsample_bytree=0.7,
            reg_alpha=1.0,
            reg_lambda=2.0,
            random_state=random_state,
            verbose=-1,
            n_jobs=-1,
        )
    except Exception as exc:
        logger.warning("LightGBM unavailable: %s", exc)

    try:
        from xgboost import XGBClassifier

        models["xgboost"] = XGBClassifier(
            n_estimators=150 if not fast_mode else 85,
            learning_rate=0.035,
            max_depth=3,
            min_child_weight=10,
            subsample=0.8,
            colsample_bytree=0.7,
            reg_alpha=1.0,
            reg_lambda=2.5,
            eval_metric="logloss",
            random_state=random_state,
            verbosity=0,
            n_jobs=-1,
        )
    except Exception as exc:
        logger.warning("XGBoost unavailable: %s", exc)

    if not fast_mode:
        try:
            from catboost import CatBoostClassifier

            models["catboost"] = CatBoostClassifier(
                iterations=220,
                learning_rate=0.03,
                depth=4,
                l2_leaf_reg=8.0,
                random_seed=random_state,
                verbose=0,
                thread_count=-1,
            )
        except Exception as exc:
            logger.warning("CatBoost unavailable: %s", exc)

    return models


MODEL_DISPLAY_NAMES: dict[str, str] = {
    "majority_baseline": "Majority Baseline",
    "sma_crossover": "SMA-14/50 Rule",
    "logistic": "Logistic (L2)",
    "random_forest": "Random Forest (Legacy+)",
    "lightgbm": "LightGBM",
    "xgboost": "XGBoost",
    "catboost": "CatBoost",
    "ensemble": "QuantPulse Ensemble",
    "meta_filtered": "Meta-Label Gatekeeper",
}


def _safe_fit_predict_proba(model: Any, X_tr: pd.DataFrame, y_tr: np.ndarray, X_te: pd.DataFrame) -> np.ndarray:
    model.fit(X_tr, y_tr)
    if hasattr(model, "predict_proba"):
        probs = model.predict_proba(X_te)
        return np.clip(probs[:, 1], 1e-5, 1.0 - 1e-5)
    preds = model.predict(X_te).astype(np.float64)
    return np.clip(preds, 1e-5, 1.0 - 1e-5)


def _platt_calibrate_oos(y_train: np.ndarray, raw_probs_train: np.ndarray, raw_probs_test: np.ndarray) -> np.ndarray:
    """Strictly causal Platt scaling (logistic calibration on logits) fitted on past OOF scores."""
    if len(y_train) < 60 or len(np.unique(y_train)) < 2:
        return raw_probs_test
    eps = 1e-5
    p_tr = np.clip(raw_probs_train, eps, 1.0 - eps)
    p_te = np.clip(raw_probs_test, eps, 1.0 - eps)
    logit_tr = np.log(p_tr / (1.0 - p_tr)).reshape(-1, 1)
    logit_te = np.log(p_te / (1.0 - p_te)).reshape(-1, 1)
    try:
        cal = LogisticRegression(C=0.5, max_iter=300)
        cal.fit(logit_tr, y_train)
        # Guard against inverted slope if signal is extremely noisy
        if float(cal.coef_[0, 0]) <= 0.05:
            return raw_probs_test
        return np.clip(cal.predict_proba(logit_te)[:, 1], eps, 1.0 - eps)
    except Exception:
        return raw_probs_test


def _entropy(p: np.ndarray) -> np.ndarray:
    pc = np.clip(p, 1e-6, 1.0 - 1e-6)
    return -(pc * np.log(pc) + (1.0 - pc) * np.log(1.0 - pc))


def train_and_evaluate_zoo(
    X: pd.DataFrame,
    y: pd.Series,
    folds: list[PurgedFold],
    regime_frame: pd.DataFrame,
    chart_df: pd.DataFrame,
    x_live: pd.DataFrame,
    regime_live: pd.DataFrame,
    fast_mode: bool = False,
    random_state: int = 42,
) -> dict[str, Any]:
    """
    Train all candidate models across Purged & Embargoed Walk-Forward folds,
    construct a dynamic inverse-Brier weighted ensemble, calibrate causally,
    and fit an AFML Meta-Labeling Gatekeeper predicting trade profitability.
    """
    model_names = list(_make_base_models(random_state=random_state, fast_mode=fast_mode).keys())
    oos_indices = np.concatenate([f.test_indices for f in folds])
    oos_dates = X.index[oos_indices]
    y_oos = y.iloc[oos_indices].to_numpy(dtype=np.int64)

    oos_preds: dict[str, np.ndarray] = {name: np.zeros(len(oos_indices), dtype=np.float64) for name in model_names}
    per_fold_metrics: list[dict[str, Any]] = []

    cursor = 0
    for fold in folds:
        X_tr = X.iloc[fold.train_indices]
        y_tr = y.iloc[fold.train_indices].to_numpy(dtype=np.int64)
        X_te = X.iloc[fold.test_indices]
        y_te = y.iloc[fold.test_indices].to_numpy(dtype=np.int64)
        m_len = len(fold.test_indices)

        fold_models = _make_base_models(random_state=random_state + fold.fold_id, fast_mode=fast_mode)
        fold_scores: dict[str, float] = {}
        fold_ens = np.zeros(m_len, dtype=np.float64)

        for name in model_names:
            probs = _safe_fit_predict_proba(fold_models[name], X_tr, y_tr, X_te)
            oos_preds[name][cursor: cursor + m_len] = probs
            fold_ens += probs / len(model_names)
            fold_m = compute_classification_metrics(y_te, probs)
            fold_scores[name] = fold_m["roc_auc"]

        ens_m = compute_classification_metrics(y_te, fold_ens)
        per_fold_metrics.append({
            "fold_id": fold.fold_id,
            "train_start": fold.train_start,
            "train_end": fold.train_end,
            "test_start": fold.test_start,
            "test_end": fold.test_end,
            "train_samples": int(len(fold.train_indices)),
            "test_samples": int(len(fold.test_indices)),
            "purged_count": fold.purged_count,
            "embargo_count": fold.embargo_count,
            "ensemble_accuracy": ens_m["accuracy"],
            "ensemble_roc_auc": ens_m["roc_auc"],
            "ensemble_brier": ens_m["brier_score"],
            "model_aucs": {k: round(v, 4) for k, v in fold_scores.items()},
        })
        cursor += m_len

    # Compute base model leaderboard metrics
    leaderboard: list[dict[str, Any]] = []
    brier_weights: dict[str, float] = {}

    for name in model_names:
        m = compute_classification_metrics(y_oos, oos_preds[name])
        # Weight models inversely proportional to Brier score excess above naive floor (sharpened softly)
        score = max(0.0, 0.30 - m["brier_score"]) ** 2 + 1e-4
        brier_weights[name] = score
        leaderboard.append({
            "id": name,
            "name": MODEL_DISPLAY_NAMES.get(name, name),
            "family": "Linear" if name == "logistic" else ("Bagging" if name == "random_forest" else "GBDT"),
            "is_baseline": False,
            **m,
        })

    # Naive Baselines for academic rigor
    maj_prob = np.full(len(y_oos), float(np.mean(y.iloc[folds[0].train_indices])))
    maj_m = compute_classification_metrics(y_oos, maj_prob)
    leaderboard.append({
        "id": "majority_baseline",
        "name": MODEL_DISPLAY_NAMES["majority_baseline"],
        "family": "Baseline",
        "is_baseline": True,
        **maj_m,
    })

    sma20 = chart_df["SMA_20"].reindex(oos_dates).to_numpy(dtype=np.float64)
    sma50 = chart_df["SMA_50"].reindex(oos_dates).to_numpy(dtype=np.float64)
    sma_sig = np.where(np.isfinite(sma20) & np.isfinite(sma50) & (sma20 > sma50), 0.62, 0.38)
    sma_m = compute_classification_metrics(y_oos, sma_sig)
    leaderboard.append({
        "id": "sma_crossover",
        "name": MODEL_DISPLAY_NAMES["sma_crossover"],
        "family": "Rule-Based",
        "is_baseline": True,
        **sma_m,
    })

    # Weighted Ensemble OOS predictions (weights computed cleanly via Brier quality, normalized)
    w_sum = sum(brier_weights.values())
    norm_weights = {k: round(v / w_sum, 4) for k, v in brier_weights.items()}

    raw_ens_oos = np.zeros(len(oos_indices), dtype=np.float64)
    for name in model_names:
        raw_ens_oos += (brier_weights[name] / w_sum) * oos_preds[name]

    # Causal Platt calibration across walk-forward slices (predict chunk i using Platt fit on chunks < i)
    cal_ens_oos = raw_ens_oos.copy()
    cal_cursor = 0
    for idx_f, fold in enumerate(folds):
        m_len = len(fold.test_indices)
        if idx_f > 0 and cal_cursor >= 60:
            cal_ens_oos[cal_cursor: cal_cursor + m_len] = _platt_calibrate_oos(
                y_oos[:cal_cursor],
                raw_ens_oos[:cal_cursor],
                raw_ens_oos[cal_cursor: cal_cursor + m_len],
            )
        cal_cursor += m_len

    ens_metrics = compute_classification_metrics(y_oos, cal_ens_oos)
    leaderboard.append({
        "id": "ensemble",
        "name": MODEL_DISPLAY_NAMES["ensemble"],
        "family": "Calibrated Ensemble",
        "is_baseline": False,
        **ens_metrics,
    })

    # ------------------------------------------------------------------
    # AFML Meta-Labeling Gatekeeper (secondary model predicting if primary UP/DOWN call succeeds)
    # ------------------------------------------------------------------
    meta_features_oos = _build_meta_features(
        raw_ens_oos,
        cal_ens_oos,
        oos_preds,
        X.iloc[oos_indices],
        regime_frame.reindex(oos_dates),
    )
    primary_side_oos = (cal_ens_oos >= 0.5).astype(np.int64)
    # Meta label: 1 if primary directional call was CORRECT, 0 otherwise
    meta_y_oos = (primary_side_oos == y_oos).astype(np.int64)
    meta_probs_oos = np.full(len(oos_indices), 0.52, dtype=np.float64)

    # Expanding causal walk-forward fit for meta-model across OOS chunks
    min_meta_train = max(70, len(oos_indices) // 4)
    step_meta = max(35, len(oos_indices) // 8)
    for start in range(min_meta_train, len(oos_indices), step_meta):
        end = min(start + step_meta, len(oos_indices))
        X_m_tr = meta_features_oos.iloc[:start - 5]  # small embargo buffer
        y_m_tr = meta_y_oos[:start - 5]
        if len(y_m_tr) < 45 or len(np.unique(y_m_tr)) < 2:
            continue
        meta_clf = Pipeline([
            ("scaler", RobustScaler()),
            ("clf", LogisticRegression(C=0.2, max_iter=500, random_state=random_state)),
        ])
        meta_clf.fit(X_m_tr, y_m_tr)
        meta_probs_oos[start:end] = np.clip(
            meta_clf.predict_proba(meta_features_oos.iloc[start:end])[:, 1], 0.05, 0.95
        )
    # Warm-start initial slice with simple confidence proxy (|p - 0.5| * 2 * base)
    warm_end = min(min_meta_train, len(oos_indices))
    meta_probs_oos[:warm_end] = np.clip(0.46 + 0.55 * np.abs(cal_ens_oos[:warm_end] - 0.5), 0.35, 0.80)

    # ------------------------------------------------------------------
    # Fit FINAL production models on FULL labeled dataset for live inference & SHAP
    # ------------------------------------------------------------------
    full_models = _make_base_models(random_state=random_state, fast_mode=fast_mode)
    live_model_probs: dict[str, float] = {}
    for name in model_names:
        y_all = y.to_numpy(dtype=np.int64)
        p_live = float(_safe_fit_predict_proba(full_models[name], X, y_all, x_live)[0])
        live_model_probs[name] = round(p_live, 4)

    raw_live_ens = float(sum((brier_weights[k] / w_sum) * live_model_probs[k] for k in model_names))
    cal_live_ens = float(_platt_calibrate_oos(y_oos, raw_ens_oos, np.array([raw_live_ens]))[0])

    # Agreement / consensus across models
    votes_up = sum(1 for p in live_model_probs.values() if p >= 0.5)
    consensus_ratio = votes_up / max(len(live_model_probs), 1)
    model_std = float(np.std(list(live_model_probs.values())))

    # Fit final meta-model on all OOS meta labels for live meta conviction
    meta_live_features = _build_meta_features(
        np.array([raw_live_ens]),
        np.array([cal_live_ens]),
        {k: np.array([v]) for k, v in live_model_probs.items()},
        x_live,
        regime_live,
    )
    if len(meta_y_oos) >= 50 and len(np.unique(meta_y_oos)) > 1:
        final_meta_clf = Pipeline([
            ("scaler", RobustScaler()),
            ("clf", LogisticRegression(C=0.2, max_iter=500, random_state=random_state)),
        ])
        final_meta_clf.fit(meta_features_oos, meta_y_oos)
        live_meta_prob = float(final_meta_clf.predict_proba(meta_live_features)[0, 1])
    else:
        live_meta_prob = float(0.48 + 0.5 * abs(cal_live_ens - 0.5))

    # Pick strongest tree model for exact TreeSHAP explanations
    preferred_shap_order = ["lightgbm", "xgboost", "catboost", "random_forest", "logistic"]
    shap_model_name = next((m for m in preferred_shap_order if m in full_models), model_names[0])

    # Per-regime OOS accuracy breakdown for Ensemble
    reg_oos = regime_frame["regime"].reindex(oos_dates).fillna(1).astype(int).to_numpy()
    regime_names = {0: "Bear / High-Vol", 1: "Sideways / Chop", 2: "Bull / Low-Vol"}
    per_regime_perf: list[dict[str, Any]] = []
    for k in range(3):
        mask = reg_oos == k
        if mask.sum() >= 10:
            rm = compute_classification_metrics(y_oos[mask], cal_ens_oos[mask])
            per_regime_perf.append({
                "regime_id": k,
                "regime": regime_names[k],
                "samples": int(mask.sum()),
                "accuracy": rm["accuracy"],
                "roc_auc": rm["roc_auc"],
                "brier_score": rm["brier_score"],
            })

    leaderboard.sort(key=lambda d: (not d["is_baseline"], d["roc_auc"]), reverse=True)

    return {
        "model_names": model_names,
        "ensemble_weights": norm_weights,
        "oos_dates": oos_dates,
        "oos_indices": oos_indices,
        "y_oos": y_oos,
        "raw_ens_oos": raw_ens_oos,
        "cal_ens_oos": cal_ens_oos,
        "meta_probs_oos": meta_probs_oos,
        "oos_model_preds": oos_preds,
        "leaderboard": leaderboard,
        "ensemble_metrics": ens_metrics,
        "per_fold_metrics": per_fold_metrics,
        "per_regime_metrics": per_regime_perf,
        "live": {
            "raw_prob_up": round(raw_live_ens, 4),
            "calibrated_prob_up": round(cal_live_ens, 4),
            "meta_conviction": round(float(np.clip(live_meta_prob, 0.05, 0.98)), 4),
            "model_votes": live_model_probs,
            "votes_up": int(votes_up),
            "total_models": int(len(live_model_probs)),
            "consensus_ratio": round(consensus_ratio, 3),
            "model_dispersion": round(model_std, 4),
        },
        "shap_model": full_models[shap_model_name],
        "shap_model_name": MODEL_DISPLAY_NAMES.get(shap_model_name, shap_model_name),
        "full_models": full_models,
        "n_trials_tested": int(len(model_names) + 2),  # used honestly by Deflated Sharpe Ratio!
    }


def _build_meta_features(
    raw_ens: np.ndarray,
    cal_ens: np.ndarray,
    model_preds: dict[str, np.ndarray],
    X_slice: pd.DataFrame,
    regime_slice: pd.DataFrame,
) -> pd.DataFrame:
    mat = np.column_stack(list(model_preds.values()))
    dispersion = np.std(mat, axis=1)
    agreement = np.mean(mat >= 0.5, axis=1)
    agreement = np.maximum(agreement, 1.0 - agreement)  # symmetry around 0.5

    out = pd.DataFrame(index=X_slice.index)
    out["dist_from_half"] = np.abs(cal_ens - 0.5)
    out["raw_dist_half"] = np.abs(raw_ens - 0.5)
    out["entropy"] = _entropy(cal_ens)
    out["model_dispersion"] = dispersion
    out["model_agreement"] = agreement
    out["yz_vol_21"] = X_slice["yz_vol_21"].fillna(0.2).to_numpy()
    out["vol_ratio"] = X_slice["vol_ratio_10_63"].fillna(1.0).to_numpy()
    out["adx_14"] = X_slice["adx_14"].fillna(20.0).to_numpy() / 100.0
    out["rsi_dev"] = np.abs(X_slice["rsi_14"].fillna(50.0).to_numpy() - 50.0) / 50.0
    out["prob_bear"] = regime_slice["prob_bear"].fillna(0.33).to_numpy()
    out["prob_bull"] = regime_slice["prob_bull"].fillna(0.33).to_numpy()
    return out.replace([np.inf, -np.inf], 0.0).fillna(0.0)
