"""Purged & Embargoed Walk-Forward Cross-Validation + Calibration & Classification Metrics."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    log_loss,
    matthews_corrcoef,
    precision_score,
    recall_score,
    roc_auc_score,
)


@dataclass(frozen=True)
class PurgedFold:
    fold_id: int
    train_indices: np.ndarray
    test_indices: np.ndarray
    train_start: str
    train_end: str
    test_start: str
    test_end: str
    purged_count: int
    embargo_count: int


def build_purged_walk_forward_splits(
    dates: pd.DatetimeIndex,
    t1_series: pd.Series,
    n_splits: int = 5,
    min_train_frac: float = 0.40,
    embargo_bars: int = 5,
) -> list[PurgedFold]:
    """
    Build expanding Purged & Embargoed Walk-Forward splits (AFML Ch. 7).

    Invariant guaranteed:
      For every training sample i in fold k, its label resolution timestamp t1[i]
      is strictly < test_start_date (purging), AND no training sample lies within
      `embargo_bars` after any test boundary (forward walk-forward has zero future
      samples in train, plus post-train purge buffer of max horizon).
    """
    n = len(dates)
    t1_vals = pd.to_datetime(t1_series).to_numpy()
    min_train = max(int(n * min_train_frac), 120)
    if min_train >= n - 30:
        min_train = max(int(n * 0.55), 50)

    remaining = n - min_train
    n_splits = max(2, min(n_splits, remaining // 25))
    test_size = max(remaining // n_splits, 20)

    folds: list[PurgedFold] = []
    for k in range(n_splits):
        test_start_i = min_train + k * test_size
        test_end_i = (n if k == n_splits - 1 else min(test_start_i + test_size, n))
        if test_end_i - test_start_i < 15:
            continue

        test_idx = np.arange(test_start_i, test_end_i)
        test_start_ts = dates[test_start_i].to_datetime64()

        # Raw expanding train window strictly before test window
        raw_train_idx = np.arange(0, test_start_i)

        # Purge any training observation whose label horizon t1 overlaps into [test_start, test_end]
        non_overlapping = np.array(
            [pd.notna(t1_vals[i]) and (t1_vals[i] < test_start_ts) for i in raw_train_idx],
            dtype=bool,
        )
        purged_idx = raw_train_idx[non_overlapping]
        purged_count = int((~non_overlapping).sum())

        # Embargo buffer right before test start to damp serial correlation leakage
        embargo_cut = max(0, test_start_i - embargo_bars)
        keep_mask = purged_idx < embargo_cut
        embargo_count = int((~keep_mask).sum())
        final_train_idx = purged_idx[keep_mask]

        if len(final_train_idx) < 40:
            continue

        folds.append(
            PurgedFold(
                fold_id=len(folds) + 1,
                train_indices=final_train_idx,
                test_indices=test_idx,
                train_start=str(dates[final_train_idx[0]].date()),
                train_end=str(dates[final_train_idx[-1]].date()),
                test_start=str(dates[test_idx[0]].date()),
                test_end=str(dates[test_idx[-1]].date()),
                purged_count=purged_count,
                embargo_count=embargo_count,
            )
        )

    return folds


def expected_calibration_error(y_true: np.ndarray, prob_up: np.ndarray, n_bins: int = 8) -> tuple[float, list[dict[str, Any]]]:
    """Compute ECE and reliability curve bins."""
    y_true = np.asarray(y_true, dtype=np.float64)
    p = np.clip(np.asarray(prob_up, dtype=np.float64), 0.0, 1.0)
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    total = len(y_true)
    ece = 0.0
    reliability: list[dict[str, Any]] = []

    for b in range(n_bins):
        lo, hi = bins[b], bins[b + 1]
        if b == n_bins - 1:
            mask = (p >= lo) & (p <= hi)
        else:
            mask = (p >= lo) & (p < hi)
        cnt = int(mask.sum())
        if cnt == 0:
            continue
        conf = float(p[mask].mean())
        emp = float(y_true[mask].mean())
        ece += (cnt / max(total, 1)) * abs(emp - conf)
        reliability.append({
            "bin_label": f"{int(lo * 100)}-{int(hi * 100)}%",
            "avg_predicted": round(conf, 4),
            "empirical_positive": round(emp, 4),
            "count": cnt,
        })

    return float(ece), reliability


def compute_classification_metrics(
    y_true: np.ndarray,
    prob_up: np.ndarray,
    threshold: float = 0.5,
) -> dict[str, Any]:
    """Compute full institutional classification & probability-calibration suite."""
    y_true = np.asarray(y_true, dtype=np.int64)
    p = np.clip(np.asarray(prob_up, dtype=np.float64), 1e-6, 1.0 - 1e-6)
    y_pred = (p >= threshold).astype(np.int64)

    acc = float(accuracy_score(y_true, y_pred))
    b_acc = float(balanced_accuracy_score(y_true, y_pred))
    prec = float(precision_score(y_true, y_pred, zero_division=0))
    rec = float(recall_score(y_true, y_pred, zero_division=0))
    f1 = float(f1_score(y_true, y_pred, zero_division=0))
    mcc = float(matthews_corrcoef(y_true, y_pred)) if len(np.unique(y_pred)) > 1 and len(np.unique(y_true)) > 1 else 0.0
    brier = float(brier_score_loss(y_true, p))
    ece, reliability = expected_calibration_error(y_true, p, n_bins=8)

    try:
        auc = float(roc_auc_score(y_true, p)) if len(np.unique(y_true)) > 1 else 0.5
    except ValueError:
        auc = 0.5

    try:
        pr_auc = float(average_precision_score(y_true, p)) if len(np.unique(y_true)) > 1 else float(np.mean(y_true))
    except ValueError:
        pr_auc = float(np.mean(y_true))

    try:
        ll = float(log_loss(y_true, p, labels=[0, 1]))
    except ValueError:
        ll = 0.6931

    cm = confusion_matrix(y_true, y_pred, labels=[0, 1]).tolist()

    return {
        "samples": int(len(y_true)),
        "positive_rate": round(float(np.mean(y_true)), 4),
        "accuracy": round(acc, 4),
        "balanced_accuracy": round(b_acc, 4),
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1": round(f1, 4),
        "mcc": round(mcc, 4),
        "roc_auc": round(auc, 4),
        "pr_auc": round(pr_auc, 4),
        "brier_score": round(brier, 4),
        "ece": round(ece, 4),
        "log_loss": round(ll, 4),
        "confusion_matrix": cm,
        "reliability": reliability,
    }
