"""Triple-Barrier Method (López de Prado AFML Ch. 3) and Fixed-Horizon labeling."""

from __future__ import annotations

import numpy as np
import pandas as pd


def compute_labels(
    ohlcv: pd.DataFrame,
    yz_vol_21: pd.Series,
    method: str = "triple_barrier",
    horizon: int = 5,
    pt_mult: float = 1.5,
    sl_mult: float = 1.5,
    min_barrier_pct: float = 0.008,
) -> pd.DataFrame:
    """
    Generate forward-looking labels with explicit exit timestamp `t1` for purged CV.

    Fixes the legacy repository bug where `Close.shift(-1) > Close` labeled the
    last row as 0 (False) instead of NaN.

    Returns DataFrame indexed by `ohlcv.index` with columns:
      - `target`: binary {0, 1} (1 = UP / upper barrier / positive horizon return; NaN if incomplete)
      - `tb_event`: {-1, 0, +1} (triple-barrier outcome; or sign of forward return)
      - `t1`: pandas Timestamp of exact label resolution (used for purging overlapping labels)
      - `realized_ret`: forward return realized at `t1`
      - `barrier_hit`: {"take_profit", "stop_loss", "vertical_up", "vertical_down", "horizon", "pending"}
      - `daily_vol`: causal daily volatility estimate at entry `t`
      - `upper_pct`: upper barrier width (+%)
      - `lower_pct`: lower barrier width (-%)
      - `holding_days`: number of trading bars until exit
    """
    close = ohlcv["Close"].to_numpy(dtype=np.float64)
    idx = ohlcv.index
    n = len(close)
    horizon = max(int(horizon), 1)

    daily_vol = (yz_vol_21 / np.sqrt(252.0)).to_numpy(dtype=np.float64)
    # Fallback expanding std only where YZ vol is NaN (early warmup rows)
    ret_std = ohlcv["Close"].pct_change().rolling(21).std().to_numpy(dtype=np.float64)
    daily_vol = np.where(np.isfinite(daily_vol) & (daily_vol > 0), daily_vol, ret_std)
    daily_vol = np.where(np.isfinite(daily_vol) & (daily_vol > 0), daily_vol, 0.015)

    target = np.full(n, np.nan, dtype=np.float64)
    tb_event = np.full(n, np.nan, dtype=np.float64)
    realized_ret = np.full(n, np.nan, dtype=np.float64)
    holding_days = np.full(n, np.nan, dtype=np.float64)
    t1_arr = np.full(n, np.datetime64("NaT"), dtype="datetime64[ns]")
    barrier_hit = np.full(n, "pending", dtype=object)

    bar_scale = np.sqrt(float(horizon))
    upper_pct = np.maximum(pt_mult * daily_vol * bar_scale, min_barrier_pct)
    lower_pct = np.maximum(sl_mult * daily_vol * bar_scale, min_barrier_pct)

    if method == "fixed_horizon":
        for i in range(n - horizon):
            j = i + horizon
            r = (close[j] / close[i]) - 1.0
            realized_ret[i] = r
            t1_arr[i] = idx[j].to_datetime64()
            holding_days[i] = float(horizon)
            if r > 0.0:
                target[i] = 1.0
                tb_event[i] = 1.0
                barrier_hit[i] = "horizon_up"
            else:
                target[i] = 0.0
                tb_event[i] = -1.0
                barrier_hit[i] = "horizon_down"
    else:
        # Triple-Barrier Method on Close path (unambiguous bar ordering)
        for i in range(n - horizon):
            entry = close[i]
            up_thresh = upper_pct[i]
            dn_thresh = -lower_pct[i]
            path = (close[i + 1: i + horizon + 1] / entry) - 1.0

            hit_step: int | None = None
            hit_type: str = "vertical"
            ev: float = 0.0
            ret_val: float = float(path[-1])

            for step_idx, r in enumerate(path):
                if r >= up_thresh:
                    hit_step = step_idx + 1
                    hit_type = "take_profit"
                    ev = 1.0
                    ret_val = float(r)
                    break
                if r <= dn_thresh:
                    hit_step = step_idx + 1
                    hit_type = "stop_loss"
                    ev = -1.0
                    ret_val = float(r)
                    break

            if hit_step is None:
                hit_step = horizon
                if ret_val > 0.0:
                    hit_type = "vertical_up"
                    ev = 0.0
                else:
                    hit_type = "vertical_down"
                    ev = 0.0

            exit_i = i + hit_step
            t1_arr[i] = idx[exit_i].to_datetime64()
            realized_ret[i] = ret_val
            holding_days[i] = float(hit_step)
            tb_event[i] = ev
            barrier_hit[i] = hit_type
            # Binary UP target: positive realized barrier return (TP hit or positive vertical expiry)
            target[i] = 1.0 if ret_val > 0.0 else 0.0

    return pd.DataFrame(
        {
            "target": target,
            "tb_event": tb_event,
            "t1": pd.to_datetime(t1_arr),
            "realized_ret": realized_ret,
            "barrier_hit": barrier_hit,
            "daily_vol": daily_vol,
            "upper_pct": upper_pct,
            "lower_pct": lower_pct,
            "holding_days": holding_days,
        },
        index=idx,
    )
