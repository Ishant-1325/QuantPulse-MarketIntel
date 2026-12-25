"""Causal 3-State Gaussian Hidden Markov Model (HMM) for Market Regime Detection.

Implemented cleanly in pure NumPy/SciPy with log-space Baum-Welch EM and
strictly causal forward filtering (alpha_t only uses observations <= t),
avoiding C++ build fragility on Windows Python 3.13 while guaranteeing zero
look-ahead bias in backtesting.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

EPS = 1e-12

REGIME_META = {
    0: {"id": 0, "name": "Bear / High-Vol", "short": "Bear Stress", "color": "#F43F5E"},
    1: {"id": 1, "name": "Sideways / Chop", "short": "Range-Bound", "color": "#F59E0B"},
    2: {"id": 2, "name": "Bull / Low-Vol", "short": "Bull Trend", "color": "#10B981"},
}


def _logsumexp(a: np.ndarray, axis: int | None = None, keepdims: bool = False) -> np.ndarray:
    m = np.max(a, axis=axis, keepdims=True)
    res = m + np.log(np.sum(np.exp(a - m), axis=axis, keepdims=True) + EPS)
    if not keepdims and axis is not None:
        return np.squeeze(res, axis=axis)
    return res if keepdims else np.squeeze(res)


class GaussianHMMRegimeDetector:
    """Diagonal-covariance 3-state Gaussian HMM with causal forward filtering."""

    def __init__(self, n_states: int = 3, max_iter: int = 40, tol: float = 1e-4, random_state: int = 42):
        self.n_states = n_states
        self.max_iter = max_iter
        self.tol = tol
        self.random_state = random_state

        self.pi_: np.ndarray | None = None
        self.A_: np.ndarray | None = None
        self.means_: np.ndarray | None = None
        self.vars_: np.ndarray | None = None
        self.scaler_mean_: np.ndarray | None = None
        self.scaler_std_: np.ndarray | None = None
        self.fitted_: bool = False

    def _standardize(self, X: np.ndarray, fit: bool = False) -> np.ndarray:
        if fit:
            self.scaler_mean_ = np.nanmean(X, axis=0)
            self.scaler_std_ = np.nanstd(X, axis=0) + 1e-6
        Xs = (X - self.scaler_mean_) / self.scaler_std_
        return np.clip(np.nan_to_num(Xs, nan=0.0, posinf=4.0, neginf=-4.0), -5.0, 5.0)

    def _log_gaussian_diag(self, X: np.ndarray) -> np.ndarray:
        """Compute log N(x_t | mu_k, diag(var_k)) for shape (T, K)."""
        T, D = X.shape
        K = self.n_states
        log_prob = np.zeros((T, K), dtype=np.float64)
        for k in range(K):
            v = np.maximum(self.vars_[k], 0.08)
            diff = X - self.means_[k]
            log_det = np.sum(np.log(2.0 * np.pi * v))
            log_prob[:, k] = -0.5 * (log_det + np.sum((diff ** 2) / v, axis=1))
        return log_prob

    def _forward_log(self, log_B: np.ndarray) -> tuple[np.ndarray, float]:
        T, K = log_B.shape
        log_pi = np.log(np.maximum(self.pi_, EPS))
        log_A = np.log(np.maximum(self.A_, EPS))
        log_alpha = np.zeros((T, K), dtype=np.float64)

        log_alpha[0] = log_pi + log_B[0]
        for t in range(1, T):
            prev = log_alpha[t - 1][:, None] + log_A  # (K, K)
            log_alpha[t] = log_B[t] + _logsumexp(prev, axis=0)
        ll = float(_logsumexp(log_alpha[-1], axis=0))
        return log_alpha, ll

    def _backward_log(self, log_B: np.ndarray) -> np.ndarray:
        T, K = log_B.shape
        log_A = np.log(np.maximum(self.A_, EPS))
        log_beta = np.zeros((T, K), dtype=np.float64)
        for t in range(T - 2, -1, -1):
            term = log_A + log_B[t + 1][None, :] + log_beta[t + 1][None, :]
            log_beta[t] = _logsumexp(term, axis=1)
        return log_beta

    def fit(self, X: np.ndarray) -> "GaussianHMMRegimeDetector":
        Xs = self._standardize(X, fit=True)
        T, D = Xs.shape
        K = self.n_states
        if T < 60:
            # Degenerate fallback for very short slices
            self.pi_ = np.ones(K) / K
            self.A_ = np.full((K, K), 0.1 / (K - 1))
            np.fill_diagonal(self.A_, 0.9)
            self.means_ = np.linspace(-1.0, 1.0, K)[:, None] * np.ones((1, D))
            self.vars_ = np.ones((K, D))
            self.fitted_ = True
            return self

        rng = np.random.default_rng(self.random_state)
        # Quantile-based initialization on composite return - vol score for determinism
        score = Xs[:, 0] - (Xs[:, 1] if D > 1 else 0.0)
        qs = np.quantile(score, np.linspace(0, 1, K + 1))
        means = np.zeros((K, D), dtype=np.float64)
        vars_ = np.ones((K, D), dtype=np.float64)
        for k in range(K):
            if k == K - 1:
                mask = (score >= qs[k]) & (score <= qs[k + 1] + EPS)
            else:
                mask = (score >= qs[k]) & (score < qs[k + 1])
            if mask.sum() >= 5:
                means[k] = Xs[mask].mean(axis=0)
                vars_[k] = np.maximum(Xs[mask].var(axis=0), 0.15)
            else:
                means[k] = rng.normal(0.0, 0.5, size=D)
                vars_[k] = np.ones(D)

        self.pi_ = np.ones(K) / K
        self.A_ = np.full((K, K), 0.06 / max(K - 1, 1))
        np.fill_diagonal(self.A_, 0.94)
        self.means_ = means
        self.vars_ = vars_

        prev_ll = -np.inf
        log_A_floor = 1e-4

        for _ in range(self.max_iter):
            log_B = self._log_gaussian_diag(Xs)
            log_alpha, ll = self._forward_log(log_B)
            log_beta = self._backward_log(log_B)

            # Posterior gamma_t(k)
            log_gamma = log_alpha + log_beta
            log_gamma -= _logsumexp(log_gamma, axis=1, keepdims=True)
            gamma = np.exp(log_gamma)

            # Expected transition counts xi
            log_A = np.log(np.maximum(self.A_, EPS))
            xi_sum = np.zeros((K, K), dtype=np.float64)
            for t in range(T - 1):
                log_xi_t = (
                    log_alpha[t][:, None]
                    + log_A
                    + log_B[t + 1][None, :]
                    + log_beta[t + 1][None, :]
                )
                log_xi_t -= _logsumexp(log_xi_t)
                xi_sum += np.exp(log_xi_t)

            # M-step with sticky Dirichlet smoothing (keeps regimes realistic)
            self.pi_ = np.maximum(gamma[0], EPS)
            self.pi_ /= self.pi_.sum()

            A_new = xi_sum + log_A_floor + np.eye(K) * 1.5
            self.A_ = A_new / A_new.sum(axis=1, keepdims=True)

            nk = gamma.sum(axis=0) + 1e-6
            for k in range(K):
                self.means_[k] = (gamma[:, k][:, None] * Xs).sum(axis=0) / nk[k]
                diff = Xs - self.means_[k]
                self.vars_[k] = np.maximum((gamma[:, k][:, None] * (diff ** 2)).sum(axis=0) / nk[k], 0.12)

            if abs(ll - prev_ll) < self.tol:
                break
            prev_ll = ll

        # Canonical ordering: 0 = Bear/High-Vol, 1 = Sideways, 2 = Bull/Low-Vol
        # Sort by composite (standardized return - 0.75 * standardized volatility)
        sort_score = self.means_[:, 0] - 0.75 * (self.means_[:, 1] if D > 1 else 0.0)
        order = np.argsort(sort_score)
        self.pi_ = self.pi_[order]
        self.A_ = self.A_[np.ix_(order, order)]
        self.means_ = self.means_[order]
        self.vars_ = self.vars_[order]
        self.fitted_ = True
        return self

    def filter_proba(self, X: np.ndarray) -> np.ndarray:
        """Strictly causal forward-filtering P(S_t = k | x_{1:t}). Zero look-ahead."""
        if not self.fitted_:
            raise RuntimeError("HMM must be fitted before filtering.")
        Xs = self._standardize(X, fit=False)
        log_B = self._log_gaussian_diag(Xs)
        log_alpha, _ = self._forward_log(log_B)
        log_alpha -= _logsumexp(log_alpha, axis=1, keepdims=True)
        return np.exp(log_alpha)

    def stationary_distribution(self) -> np.ndarray:
        vals, vecs = np.linalg.eig(self.A_.T)
        idx = int(np.argmin(np.abs(vals - 1.0)))
        stat = np.real(vecs[:, idx])
        stat = np.maximum(stat, 0.0)
        return stat / (stat.sum() + EPS)


def build_regime_matrix(features: pd.DataFrame) -> pd.DataFrame:
    """Select compact observable signals for HMM regime detection."""
    mat = pd.DataFrame(index=features.index)
    mat["trend_ret"] = features["ret_21d"].fillna(0.0)
    mat["vol_yz"] = features["yz_vol_21"].ffill().fillna(0.20)
    mat["vol_ratio"] = features["vol_ratio_10_63"].ffill().fillna(1.0)
    return mat


def fit_and_filter_regimes(
    features: pd.DataFrame,
    train_end_idx: int | None = None,
) -> dict[str, Any]:
    """
    Fit HMM strictly on historical training slice [0:train_end_idx], then apply
    strictly causal forward filtering across the entire series.
    """
    mat_df = build_regime_matrix(features)
    X_all = mat_df.to_numpy(dtype=np.float64)
    n = len(X_all)
    if train_end_idx is None:
        train_end_idx = max(int(n * 0.6), min(n, 180))
    train_end_idx = min(max(train_end_idx, 60), n)

    hmm = GaussianHMMRegimeDetector(n_states=3, max_iter=40, random_state=42)
    hmm.fit(X_all[:train_end_idx])

    probs = hmm.filter_proba(X_all)
    states = np.argmax(probs, axis=1)

    regime_df = pd.DataFrame(
        {
            "regime": states,
            "prob_bear": probs[:, 0],
            "prob_sideways": probs[:, 1],
            "prob_bull": probs[:, 2],
        },
        index=features.index,
    )

    ret_1d = features["ret_1d"].fillna(0.0).to_numpy(dtype=np.float64)
    yz_vol = features["yz_vol_21"].fillna(0.0).to_numpy(dtype=np.float64)
    stat_dist = hmm.stationary_distribution()

    state_summaries: list[dict[str, Any]] = []
    for k in range(3):
        mask = states == k
        count = int(mask.sum())
        stay_prob = float(hmm.A_[k, k])
        expected_dur = float(1.0 / max(1.0 - stay_prob, 1e-3))
        ann_ret = float(np.mean(ret_1d[mask]) * 252.0) if count > 5 else 0.0
        ann_vol = float(np.mean(yz_vol[mask])) if count > 5 else 0.0
        meta = REGIME_META[k]
        state_summaries.append({
            **meta,
            "count": count,
            "share_pct": round(100.0 * count / max(n, 1), 1),
            "stationary_pct": round(100.0 * float(stat_dist[k]), 1),
            "ann_return_pct": round(ann_ret * 100.0, 2),
            "avg_vol_pct": round(ann_vol * 100.0, 2),
            "expected_duration_days": round(expected_dur, 1),
            "persistence": round(stay_prob, 3),
        })

    current_state = int(states[-1])
    current_meta = REGIME_META[current_state]
    current_probs = {
        "bear": round(float(probs[-1, 0]), 4),
        "sideways": round(float(probs[-1, 1]), 4),
        "bull": round(float(probs[-1, 2]), 4),
    }

    return {
        "frame": regime_df,
        "transition_matrix": [[round(float(v), 4) for v in row] for row in hmm.A_],
        "states": state_summaries,
        "current_regime": {
            **current_meta,
            "confidence": round(float(probs[-1, current_state]), 4),
            "probabilities": current_probs,
        },
        "train_end_date": str(features.index[train_end_idx - 1].date()),
    }
