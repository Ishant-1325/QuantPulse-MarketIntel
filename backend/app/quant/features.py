"""Causal stationary feature engineering, Yang-Zhang volatility, and FFD stationarity."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

EPS = 1e-12

# Human-readable metadata and domain grouping for every engineered feature
FEATURE_METADATA: dict[str, dict[str, str]] = {
    # Memory / Fractional Differentiation & Returns
    "ret_1d": {"label": "1-Day Log Return", "group": "Memory & Returns"},
    "ret_2d": {"label": "2-Day Log Return", "group": "Memory & Returns"},
    "ret_5d": {"label": "5-Day Log Return", "group": "Memory & Returns"},
    "ret_10d": {"label": "10-Day Log Return", "group": "Memory & Returns"},
    "ret_21d": {"label": "21-Day Log Return", "group": "Memory & Returns"},
    "ret_63d": {"label": "63-Day Log Return", "group": "Memory & Returns"},
    "ret_1d_z20": {"label": "1D Return Z-Score (20)", "group": "Memory & Returns"},
    "ret_5d_z60": {"label": "5D Return Z-Score (60)", "group": "Memory & Returns"},
    "ffd_d04_z60": {"label": "FFD Log-Price (d=0.4) Z60", "group": "Memory & Returns"},
    "ffd_d02_diff5": {"label": "FFD Log-Price (d=0.2) 5D Δ", "group": "Memory & Returns"},
    "overnight_gap": {"label": "Overnight Gap Return", "group": "Memory & Returns"},
    "intraday_ret": {"label": "Open-to-Close Return", "group": "Memory & Returns"},
    # Volatility Estimators
    "yz_vol_10": {"label": "Yang-Zhang Vol (10D)", "group": "Volatility"},
    "yz_vol_21": {"label": "Yang-Zhang Vol (21D)", "group": "Volatility"},
    "yz_vol_63": {"label": "Yang-Zhang Vol (63D)", "group": "Volatility"},
    "gk_vol_21": {"label": "Garman-Klass Vol (21D)", "group": "Volatility"},
    "park_vol_21": {"label": "Parkinson Vol (21D)", "group": "Volatility"},
    "vol_ratio_10_63": {"label": "Vol Compression (10/63)", "group": "Volatility"},
    "vol_of_vol_21": {"label": "Vol-of-Vol (21D)", "group": "Volatility"},
    "atr_pct_14": {"label": "ATR % of Close (14D)", "group": "Volatility"},
    "bb_width_20": {"label": "Bollinger Band Width (20)", "group": "Volatility"},
    "bb_pctb_20": {"label": "Bollinger %B (20)", "group": "Volatility"},
    # Trend & Momentum
    "ema_spread_8_21": {"label": "EMA 8/21 Spread %", "group": "Momentum & Trend"},
    "ema_spread_21_55": {"label": "EMA 21/55 Spread %", "group": "Momentum & Trend"},
    "sma_spread_50_200": {"label": "SMA 50/200 Spread %", "group": "Momentum & Trend"},
    "price_to_sma20": {"label": "Distance to SMA-20 %", "group": "Momentum & Trend"},
    "price_to_sma50": {"label": "Distance to SMA-50 %", "group": "Momentum & Trend"},
    "rsi_7": {"label": "Wilder RSI (7)", "group": "Momentum & Trend"},
    "rsi_14": {"label": "Wilder RSI (14)", "group": "Momentum & Trend"},
    "macd_hist_pct": {"label": "MACD Hist / Close %", "group": "Momentum & Trend"},
    "stoch_k_14": {"label": "Stochastic %K (14)", "group": "Momentum & Trend"},
    "stoch_d_14": {"label": "Stochastic %D (14)", "group": "Momentum & Trend"},
    "adx_14": {"label": "ADX Trend Strength (14)", "group": "Momentum & Trend"},
    "di_spread_14": {"label": "+DI / -DI Spread (14)", "group": "Momentum & Trend"},
    "aroon_osc_25": {"label": "Aroon Oscillator (25)", "group": "Momentum & Trend"},
    "linreg_slope_20": {"label": "Norm. LinReg Slope (20)", "group": "Momentum & Trend"},
    "linreg_r2_20": {"label": "Trend Linearity R² (20)", "group": "Momentum & Trend"},
    "drawdown_63d": {"label": "63D Rolling Drawdown", "group": "Momentum & Trend"},
    "dist_252d_high": {"label": "Distance to 52W High", "group": "Momentum & Trend"},
    # Volume & Microstructure
    "vol_z20": {"label": "Volume Z-Score (20)", "group": "Volume & Flow"},
    "vol_ratio_5_20": {"label": "Volume Ratio (5/20)", "group": "Volume & Flow"},
    "cmf_20": {"label": "Chaikin Money Flow (20)", "group": "Volume & Flow"},
    "mfi_14": {"label": "Money Flow Index (14)", "group": "Volume & Flow"},
    "obv_z20": {"label": "OBV Z-Score (20)", "group": "Volume & Flow"},
    "clv": {"label": "Close Location Value", "group": "Volume & Flow"},
    "vwap_dist_20": {"label": "Rolling VWAP Dist (20)", "group": "Volume & Flow"},
    "amihud_z60": {"label": "Amihud Illiquidity Z60", "group": "Volume & Flow"},
    # Cross-Asset / Macro Relative
    "bench_ret_1d": {"label": "Benchmark 1D Return", "group": "Cross-Asset"},
    "bench_ret_5d": {"label": "Benchmark 5D Return", "group": "Cross-Asset"},
    "bench_ret_21d": {"label": "Benchmark 21D Return", "group": "Cross-Asset"},
    "rel_alpha_5d": {"label": "Excess Ret vs Index (5D)", "group": "Cross-Asset"},
    "rel_alpha_21d": {"label": "Excess Ret vs Index (21D)", "group": "Cross-Asset"},
    "rel_strength_z60": {"label": "RS Ratio Z-Score (60)", "group": "Cross-Asset"},
    "beta_60": {"label": "Rolling Beta (60D)", "group": "Cross-Asset"},
    "corr_bench_60": {"label": "Index Correlation (60D)", "group": "Cross-Asset"},
    "vix_z60": {"label": "VIX Level Z-Score (60)", "group": "Cross-Asset"},
    "vix_chg_5d": {"label": "VIX 5D % Change", "group": "Cross-Asset"},
    # Macro & Sector Exposure (strictly causal ffill)
    "fx_ret_5d": {"label": "FX (USD/INR or DXY) 5D Δ", "group": "Macro & Sector"},
    "fx_ret_21d": {"label": "FX (USD/INR or DXY) 21D Δ", "group": "Macro & Sector"},
    "crude_ret_5d": {"label": "Crude Oil 5D Return", "group": "Macro & Sector"},
    "crude_ret_21d": {"label": "Crude Oil 21D Return", "group": "Macro & Sector"},
    "yield_chg_5d": {"label": "10Y Yield 5D Change", "group": "Macro & Sector"},
    "yield_z60": {"label": "10Y Yield Z-Score (60)", "group": "Macro & Sector"},
    "sector_alpha_5d": {"label": "Sector Rel. Alpha (5D)", "group": "Macro & Sector"},
    "sector_alpha_21d": {"label": "Sector Rel. Alpha (21D)", "group": "Macro & Sector"},
    "breadth_spread_5d": {"label": "Market Breadth Spread (5D)", "group": "Macro & Sector"},
    # Calendar Cyclical
    "dow_sin": {"label": "Day-of-Week Sin", "group": "Calendar"},
    "dow_cos": {"label": "Day-of-Week Cos", "group": "Calendar"},
    "month_sin": {"label": "Month-of-Year Sin", "group": "Calendar"},
    "month_cos": {"label": "Month-of-Year Cos", "group": "Calendar"},
    "turn_of_month": {"label": "Turn-of-Month Flag", "group": "Calendar"},
}

FEATURE_COLUMNS: list[str] = list(FEATURE_METADATA.keys())


# ---------------------------------------------------------------------------
# Fractional Differentiation (FFD) — López de Prado AFML Chapter 5
# ---------------------------------------------------------------------------

def get_weights_ffd(d: float, threshold: float = 1e-4, max_len: int = 200) -> np.ndarray:
    """Compute fixed-width window fractional differentiation binomial weights."""
    weights = [1.0]
    k = 1
    while k < max_len:
        w = -weights[-1] / k * (d - k + 1)
        if abs(w) < threshold:
            break
        weights.append(w)
        k += 1
    return np.array(weights[::-1], dtype=np.float64)


def frac_diff_ffd(series: pd.Series, d: float, threshold: float = 1e-4, max_len: int = 120) -> pd.Series:
    """Apply strictly causal Fixed-Width Window Fractional Differentiation."""
    if d == 0:
        return series.copy()
    w = get_weights_ffd(d, threshold=threshold, max_len=max_len)
    width = len(w)
    vals = series.to_numpy(dtype=np.float64)
    out = np.full(len(vals), np.nan, dtype=np.float64)
    if len(vals) < width:
        return pd.Series(out, index=series.index)
    # Vectorized causal convolution using dot product over sliding windows
    windows = np.lib.stride_tricks.sliding_window_view(vals, window_shape=width)
    out[width - 1:] = windows @ w
    return pd.Series(out, index=series.index, name=f"ffd_{d:.2f}")


def _adf_pvalue(values: np.ndarray) -> tuple[float, float]:
    """Run Augmented Dickey-Fuller test using statsmodels."""
    clean = values[np.isfinite(values)]
    if len(clean) < 40 or np.std(clean) < EPS:
        return 0.0, 1.0
    try:
        from statsmodels.tsa.stattools import adfuller

        res = adfuller(clean, maxlag=1, regression="c", autolag=None, result_object=False)
        return float(res[0]), float(res[1])
    except Exception:
        # Lightweight OLS Dickey-Fuller fallback if statsmodels unavailable
        y = np.diff(clean)
        x = clean[:-1]
        X = np.column_stack([np.ones(len(x)), x])
        beta, *_ = np.linalg.lstsq(X, y, rcond=None)
        resid = y - X @ beta
        s2 = np.sum(resid ** 2) / max(len(y) - 2, 1)
        cov = s2 * np.linalg.pinv(X.T @ X)
        se = np.sqrt(max(cov[1, 1], EPS))
        t_stat = float(beta[1] / se)
        # Approximate MacKinnon p-value thresholds for n>100
        if t_stat < -3.45:
            p = 0.008
        elif t_stat < -2.87:
            p = 0.045
        elif t_stat < -2.57:
            p = 0.095
        else:
            p = 0.45
        return t_stat, p


def compute_ffd_diagnostics(log_close: pd.Series, max_samples: int = 800) -> dict[str, Any]:
    """Compute Stationarity (ADF) vs Memory (Correlation) curve across d in [0, 1]."""
    tail = log_close.dropna().iloc[-max_samples:]
    curve: list[dict[str, Any]] = []
    optimal_d: float | None = None

    for d in np.round(np.linspace(0.0, 1.0, 11), 2):
        diffed = frac_diff_ffd(tail, float(d), threshold=1e-3, max_len=100).dropna()
        if len(diffed) < 50:
            continue
        aligned_orig = tail.loc[diffed.index]
        corr = float(np.corrcoef(diffed.to_numpy(), aligned_orig.to_numpy())[0, 1])
        if not np.isfinite(corr):
            corr = 0.0
        adf_stat, p_val = _adf_pvalue(diffed.to_numpy())
        is_stationary = bool(p_val < 0.05)
        if is_stationary and optimal_d is None:
            optimal_d = float(d)
        curve.append({
            "d": float(d),
            "adf_stat": round(adf_stat, 4),
            "p_value": round(p_val, 5),
            "correlation": round(corr, 4),
            "stationary": is_stationary,
        })

    return {
        "optimal_d": optimal_d if optimal_d is not None else 1.0,
        "critical_5pct": -2.865,
        "curve": curve,
    }


# ---------------------------------------------------------------------------
# Volatility Estimators (Parkinson, Garman-Klass, Rogers-Satchell, Yang-Zhang)
# ---------------------------------------------------------------------------

def parkinson_vol(high: pd.Series, low: pd.Series, window: int = 21) -> pd.Series:
    hl = np.log((high / (low + EPS)).clip(lower=EPS))
    var = (hl ** 2).rolling(window).mean() / (4.0 * np.log(2.0))
    return np.sqrt(var.clip(lower=0.0) * 252.0)


def garman_klass_vol(open_: pd.Series, high: pd.Series, low: pd.Series, close: pd.Series, window: int = 21) -> pd.Series:
    log_hl = np.log((high / (low + EPS)).clip(lower=EPS))
    log_co = np.log((close / (open_ + EPS)).clip(lower=EPS))
    rs_term = 0.5 * (log_hl ** 2) - (2.0 * np.log(2.0) - 1.0) * (log_co ** 2)
    return np.sqrt(rs_term.rolling(window).mean().clip(lower=0.0) * 252.0)


def yang_zhang_vol(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    window: int = 21,
) -> pd.Series:
    """Minimum-variance drift-independent & overnight-jump-aware volatility estimator."""
    log_ho = np.log((high / (open_ + EPS)).clip(lower=EPS))
    log_lo = np.log((low / (open_ + EPS)).clip(lower=EPS))
    log_co = np.log((close / (open_ + EPS)).clip(lower=EPS))
    log_oc = np.log((open_ / (close.shift(1) + EPS)).clip(lower=EPS))
    log_cc = np.log((close / (close.shift(1) + EPS)).clip(lower=EPS))

    rs = (log_ho * (log_ho - log_co)) + (log_lo * (log_lo - log_co))
    rs_var = rs.rolling(window).mean()
    open_var = log_oc.rolling(window).var(ddof=1)
    close_var = log_cc.rolling(window).var(ddof=1)

    k = 0.34 / (1.34 + (window + 1.0) / max(window - 1.0, 1.0))
    yz_var = open_var + k * close_var + (1.0 - k) * rs_var
    return np.sqrt(yz_var.clip(lower=0.0) * 252.0)


def _wilder_rsi(close: pd.Series, period: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = (-delta).clip(lower=0.0)
    avg_gain = gain.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean()
    rs = avg_gain / (avg_loss + EPS)
    return 100.0 - (100.0 / (1.0 + rs))


def _rolling_linreg(series: pd.Series, window: int = 20) -> tuple[pd.Series, pd.Series]:
    """Causal rolling OLS slope (normalized by price) and R² linearity score."""
    vals = np.log(series.clip(lower=EPS)).to_numpy(dtype=np.float64)
    n = len(vals)
    slopes = np.full(n, np.nan, dtype=np.float64)
    r2s = np.full(n, np.nan, dtype=np.float64)
    if n < window:
        return pd.Series(slopes, index=series.index), pd.Series(r2s, index=series.index)

    x = np.arange(window, dtype=np.float64)
    x_mean = x.mean()
    xc = x - x_mean
    sxx = np.sum(xc ** 2)

    windows = np.lib.stride_tricks.sliding_window_view(vals, window_shape=window)
    y_mean = windows.mean(axis=1, keepdims=True)
    yc = windows - y_mean
    sxy = (yc * xc).sum(axis=1)
    syy = (yc ** 2).sum(axis=1)

    slope = sxy / (sxx + EPS)
    r2 = np.where(syy > EPS, (sxy ** 2) / ((sxx * syy) + EPS), 0.0)
    slopes[window - 1:] = slope * 252.0  # Annualized log-slope
    r2s[window - 1:] = np.clip(r2, 0.0, 1.0)
    return pd.Series(slopes, index=series.index), pd.Series(r2s, index=series.index)


def _zscore(s: pd.Series, window: int) -> pd.Series:
    mean = s.rolling(window).mean()
    std = s.rolling(window).std().replace(0.0, np.nan)
    return ((s - mean) / (std + EPS)).clip(-6.0, 6.0)


def build_features(
    ohlcv: pd.DataFrame,
    benchmark_close: pd.Series | None = None,
    vol_close: pd.Series | None = None,
    macro_series: dict[str, pd.Series] | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Build stationary causal feature matrix X and enriched indicator frame for charting.
    Every value at row t depends strictly on observations <= t.
    """
    df = ohlcv.copy()
    o, h, l, c, v = df["Open"], df["High"], df["Low"], df["Close"], df["Volume"]
    log_c = np.log(c.clip(lower=EPS))

    feat = pd.DataFrame(index=df.index)

    # --- 1. Memory / Fractional Differentiation & Returns ---
    ret_1d = log_c.diff(1)
    feat["ret_1d"] = ret_1d
    feat["ret_2d"] = log_c.diff(2)
    feat["ret_5d"] = log_c.diff(5)
    feat["ret_10d"] = log_c.diff(10)
    feat["ret_21d"] = log_c.diff(21)
    feat["ret_63d"] = log_c.diff(63)
    feat["ret_1d_z20"] = _zscore(ret_1d, 20)
    feat["ret_5d_z60"] = _zscore(feat["ret_5d"], 60)

    ffd_04 = frac_diff_ffd(log_c, d=0.4, threshold=1e-3, max_len=60)
    ffd_02 = frac_diff_ffd(log_c, d=0.2, threshold=1e-3, max_len=60)
    feat["ffd_d04_z60"] = _zscore(ffd_04, 60)
    feat["ffd_d02_diff5"] = ffd_02.diff(5)

    feat["overnight_gap"] = np.log((o / (c.shift(1) + EPS)).clip(lower=EPS))
    feat["intraday_ret"] = np.log((c / (o + EPS)).clip(lower=EPS))

    # --- 2. Volatility Estimators ---
    yz10 = yang_zhang_vol(o, h, l, c, 10)
    yz21 = yang_zhang_vol(o, h, l, c, 21)
    yz63 = yang_zhang_vol(o, h, l, c, 63)
    gk21 = garman_klass_vol(o, h, l, c, 21)
    pk21 = parkinson_vol(h, l, 21)

    feat["yz_vol_10"] = yz10
    feat["yz_vol_21"] = yz21
    feat["yz_vol_63"] = yz63
    feat["gk_vol_21"] = gk21
    feat["park_vol_21"] = pk21
    feat["vol_ratio_10_63"] = (yz10 / (yz63 + EPS)).clip(0.1, 5.0)
    feat["vol_of_vol_21"] = yz10.rolling(21).std()

    prev_c = c.shift(1)
    tr = pd.concat([h - l, (h - prev_c).abs(), (l - prev_c).abs()], axis=1).max(axis=1)
    atr14 = tr.ewm(alpha=1.0 / 14.0, min_periods=14, adjust=False).mean()
    feat["atr_pct_14"] = atr14 / (c + EPS)

    sma20 = c.rolling(20).mean()
    std20 = c.rolling(20).std()
    bb_upper = sma20 + 2.0 * std20
    bb_lower = sma20 - 2.0 * std20
    feat["bb_width_20"] = (bb_upper - bb_lower) / (sma20 + EPS)
    feat["bb_pctb_20"] = ((c - bb_lower) / ((bb_upper - bb_lower) + EPS)).clip(-0.5, 1.5)

    # --- 3. Trend & Momentum ---
    ema8 = c.ewm(span=8, adjust=False).mean()
    ema21 = c.ewm(span=21, adjust=False).mean()
    ema55 = c.ewm(span=55, adjust=False).mean()
    sma50 = c.rolling(50).mean()
    # Adaptive long SMA (uses 120 if shorter history so short windows keep rows)
    sma_long_win = 200 if len(c) >= 350 else 100
    sma_long = c.rolling(sma_long_win, min_periods=60).mean()

    feat["ema_spread_8_21"] = (ema8 - ema21) / (c + EPS)
    feat["ema_spread_21_55"] = (ema21 - ema55) / (c + EPS)
    feat["sma_spread_50_200"] = (sma50 - sma_long) / (c + EPS)
    feat["price_to_sma20"] = (c - sma20) / (sma20 + EPS)
    feat["price_to_sma50"] = (c - sma50) / (sma50 + EPS)

    rsi7 = _wilder_rsi(c, 7)
    rsi14 = _wilder_rsi(c, 14)
    feat["rsi_7"] = rsi7
    feat["rsi_14"] = rsi14

    ema12 = c.ewm(span=12, adjust=False).mean()
    ema26 = c.ewm(span=26, adjust=False).mean()
    macd = ema12 - ema26
    macd_sig = macd.ewm(span=9, adjust=False).mean()
    macd_hist = macd - macd_sig
    feat["macd_hist_pct"] = macd_hist / (c + EPS)

    low14 = l.rolling(14).min()
    high14 = h.rolling(14).max()
    stoch_k = 100.0 * (c - low14) / ((high14 - low14) + EPS)
    stoch_d = stoch_k.rolling(3).mean()
    feat["stoch_k_14"] = stoch_k
    feat["stoch_d_14"] = stoch_d

    # ADX & DMI
    up_move = h.diff()
    down_move = -l.diff()
    plus_dm = pd.Series(np.where((up_move > down_move) & (up_move > 0), up_move, 0.0), index=df.index)
    minus_dm = pd.Series(np.where((down_move > up_move) & (down_move > 0), down_move, 0.0), index=df.index)
    plus_di = 100.0 * plus_dm.ewm(alpha=1.0 / 14.0, min_periods=14, adjust=False).mean() / (atr14 + EPS)
    minus_di = 100.0 * minus_dm.ewm(alpha=1.0 / 14.0, min_periods=14, adjust=False).mean() / (atr14 + EPS)
    dx = 100.0 * (plus_di - minus_di).abs() / ((plus_di + minus_di) + EPS)
    adx14 = dx.ewm(alpha=1.0 / 14.0, min_periods=14, adjust=False).mean()
    feat["adx_14"] = adx14
    feat["di_spread_14"] = (plus_di - minus_di) / 100.0

    # Aroon Oscillator (25)
    aroon_up = 100.0 * h.rolling(26).apply(lambda arr: np.argmax(arr) / 25.0, raw=True)
    aroon_dn = 100.0 * l.rolling(26).apply(lambda arr: np.argmin(arr) / 25.0, raw=True)
    feat["aroon_osc_25"] = aroon_up - aroon_dn

    slope20, r2_20 = _rolling_linreg(c, 20)
    feat["linreg_slope_20"] = slope20.clip(-5.0, 5.0)
    feat["linreg_r2_20"] = r2_20

    roll_max_63 = c.rolling(63, min_periods=10).max()
    feat["drawdown_63d"] = (c - roll_max_63) / (roll_max_63 + EPS)
    roll_max_252 = c.rolling(252, min_periods=40).max()
    feat["dist_252d_high"] = (c - roll_max_252) / (roll_max_252 + EPS)

    # --- 4. Volume & Microstructure ---
    vol_nonzero = v.replace(0.0, np.nan).ffill().fillna(1.0)
    feat["vol_z20"] = _zscore(np.log1p(vol_nonzero), 20).fillna(0.0)
    feat["vol_ratio_5_20"] = (v.rolling(5).mean() / (v.rolling(20).mean() + EPS)).clip(0.0, 5.0).fillna(1.0)

    mfm = ((c - l) - (h - c)) / ((h - l) + EPS)
    mfm = mfm.clip(-1.0, 1.0)
    feat["clv"] = mfm
    feat["cmf_20"] = ((mfm * v).rolling(20).sum() / (v.rolling(20).sum() + EPS)).clip(-1.0, 1.0).fillna(0.0)

    tp = (h + l + c) / 3.0
    rmf = tp * vol_nonzero
    tp_diff = tp.diff()
    pos_mf = rmf.where(tp_diff > 0, 0.0).rolling(14).sum()
    neg_mf = rmf.where(tp_diff < 0, 0.0).rolling(14).sum()
    feat["mfi_14"] = (100.0 - 100.0 / (1.0 + pos_mf / (neg_mf + EPS))).fillna(50.0)

    obv = (np.sign(c.diff().fillna(0.0)) * v).cumsum()
    feat["obv_z20"] = _zscore(obv, 20).fillna(0.0)

    vwap20 = (tp * v).rolling(20).sum() / (v.rolling(20).sum() + EPS)
    feat["vwap_dist_20"] = np.where(vwap20 > EPS, (c - vwap20) / (vwap20 + EPS), 0.0)
    feat["vwap_dist_20"] = pd.Series(feat["vwap_dist_20"], index=df.index).clip(-0.5, 0.5).fillna(0.0)

    dollar_vol = (c * vol_nonzero).clip(lower=1.0)
    amihud = (ret_1d.abs() / dollar_vol).rolling(20).mean()
    feat["amihud_z60"] = _zscore(np.log(amihud + 1e-18), 60).fillna(0.0)

    # --- 5. Cross-Asset / Benchmark Relative ---
    if benchmark_close is not None and benchmark_close.notna().sum() >= 65:
        b = benchmark_close.reindex(df.index).ffill()
        b_log = np.log(b.clip(lower=EPS))
        b_ret1 = b_log.diff(1)
        b_ret5 = b_log.diff(5)
        b_ret21 = b_log.diff(21)
        rs_ratio = np.log((c / (b + EPS)).clip(lower=EPS))
        cov60 = ret_1d.rolling(60).cov(b_ret1)
        var60 = b_ret1.rolling(60).var().replace(0.0, np.nan)

        feat["bench_ret_1d"] = b_ret1.fillna(0.0)
        feat["bench_ret_5d"] = b_ret5.fillna(0.0)
        feat["bench_ret_21d"] = b_ret21.fillna(0.0)
        feat["rel_alpha_5d"] = (feat["ret_5d"] - b_ret5).fillna(0.0)
        feat["rel_alpha_21d"] = (feat["ret_21d"] - b_ret21).fillna(0.0)
        feat["rel_strength_z60"] = _zscore(rs_ratio, 60).fillna(0.0)
        feat["beta_60"] = (cov60 / (var60 + EPS)).clip(-2.0, 4.0).fillna(1.0)
        feat["corr_bench_60"] = ret_1d.rolling(60).corr(b_ret1).clip(-1.0, 1.0).fillna(0.5)
    else:
        feat["bench_ret_1d"] = 0.0
        feat["bench_ret_5d"] = 0.0
        feat["bench_ret_21d"] = 0.0
        feat["rel_alpha_5d"] = feat["ret_5d"]
        feat["rel_alpha_21d"] = feat["ret_21d"]
        feat["rel_strength_z60"] = 0.0
        feat["beta_60"] = 1.0
        feat["corr_bench_60"] = 0.5

    if vol_close is not None and vol_close.notna().sum() >= 65:
        vx = vol_close.reindex(df.index).ffill()
        feat["vix_z60"] = _zscore(vx, 60).fillna(0.0)
        feat["vix_chg_5d"] = vx.pct_change(5).clip(-1.0, 2.0).fillna(0.0)
    else:
        # Proxy using stock's own Yang-Zhang vol z-score if index VIX unavailable
        feat["vix_z60"] = _zscore(yz21, 60).fillna(0.0)
        feat["vix_chg_5d"] = yz21.pct_change(5).clip(-1.0, 2.0).fillna(0.0)

    # --- 5b. Macro & Sector Exposure (strictly causal ffill) ---
    ms = macro_series or {}

    def _causal_log_ret(series: pd.Series | None, win: int) -> pd.Series:
        if series is not None and series.notna().sum() >= max(win + 5, 30):
            s = series.reindex(df.index).ffill().clip(lower=EPS)
            return np.log(s).diff(win).clip(-0.4, 0.4).fillna(0.0)
        return pd.Series(0.0, index=df.index, dtype=np.float64)

    fx_s = ms.get("fx_close")
    crude_s = ms.get("crude_close")
    yield_s = ms.get("yield_close")
    sector_s = ms.get("sector_close")
    breadth_s = ms.get("breadth_close")

    feat["fx_ret_5d"] = _causal_log_ret(fx_s, 5)
    feat["fx_ret_21d"] = _causal_log_ret(fx_s, 21)
    feat["crude_ret_5d"] = _causal_log_ret(crude_s, 5)
    feat["crude_ret_21d"] = _causal_log_ret(crude_s, 21)

    if yield_s is not None and yield_s.notna().sum() >= 65:
        ys = yield_s.reindex(df.index).ffill()
        feat["yield_chg_5d"] = ys.diff(5).clip(-1.5, 1.5).fillna(0.0)
        feat["yield_z60"] = _zscore(ys, 60).fillna(0.0)
    else:
        feat["yield_chg_5d"] = 0.0
        feat["yield_z60"] = 0.0

    sec_r5 = _causal_log_ret(sector_s, 5)
    sec_r21 = _causal_log_ret(sector_s, 21)
    feat["sector_alpha_5d"] = (feat["ret_5d"].fillna(0.0) - sec_r5).clip(-0.4, 0.4)
    feat["sector_alpha_21d"] = (feat["ret_21d"].fillna(0.0) - sec_r21).clip(-0.6, 0.6)

    br_r5 = _causal_log_ret(breadth_s, 5)
    feat["breadth_spread_5d"] = (br_r5 - feat["bench_ret_5d"].fillna(0.0)).clip(-0.3, 0.3)

    # --- 6. Calendar Cyclical ---
    dow = df.index.day_of_week.to_numpy(dtype=np.float64)
    month = df.index.month.to_numpy(dtype=np.float64)
    day = df.index.day.to_numpy(dtype=np.float64)
    feat["dow_sin"] = np.sin(2.0 * np.pi * dow / 5.0)
    feat["dow_cos"] = np.cos(2.0 * np.pi * dow / 5.0)
    feat["month_sin"] = np.sin(2.0 * np.pi * (month - 1.0) / 12.0)
    feat["month_cos"] = np.cos(2.0 * np.pi * (month - 1.0) / 12.0)
    feat["turn_of_month"] = ((day <= 3) | (day >= 28)).astype(np.float64)

    # Replace infinities cleanly
    feat = feat[FEATURE_COLUMNS].replace([np.inf, -np.inf], np.nan)

    # Enriched charting / indicator frame
    chart_df = df.copy()
    chart_df["SMA_20"] = sma20
    chart_df["SMA_50"] = sma50
    chart_df["EMA_21"] = ema21
    chart_df["BB_Upper"] = bb_upper
    chart_df["BB_Lower"] = bb_lower
    chart_df["RSI_14"] = rsi14
    chart_df["MACD"] = macd
    chart_df["MACD_Signal"] = macd_sig
    chart_df["MACD_Hist"] = macd_hist
    chart_df["ADX_14"] = adx14
    chart_df["YZ_Vol_21"] = yz21
    chart_df["ATR_14"] = atr14
    chart_df["FFD_04"] = ffd_04
    chart_df["Ret_1d"] = ret_1d

    return feat, chart_df
