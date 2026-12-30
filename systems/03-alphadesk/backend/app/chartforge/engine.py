"""M3 ChartForge — TradingView-replay-class zero-hindsight bar replay + causal SMC overlays.

Invariant: every overlay returned for cursor `c` is computed from bars[0..c] ONLY. Appending future bars
must never change any overlay object whose anchor time ≤ bars[c].time (tested in test_batch_bc.py).
"""

from __future__ import annotations

from typing import Any

import numpy as np
import polars as pl


def _pivots(highs: np.ndarray, lows: np.ndarray, w: int) -> tuple[list[tuple[int, int, float]], list[tuple[int, int, float]]]:
    """Confirmed pivots as (pivot_idx, confirm_idx, price). A pivot at j is only known at bar j+w."""
    n = len(highs)
    ph: list[tuple[int, int, float]] = []
    pl_: list[tuple[int, int, float]] = []
    for j in range(w, n - w):
        if highs[j] >= highs[j - w : j + w + 1].max():
            ph.append((j, j + w, float(highs[j])))
        if lows[j] <= lows[j - w : j + w + 1].min():
            pl_.append((j, j + w, float(lows[j])))
    return ph, pl_


def compute_smc_overlays(df: pl.DataFrame, pivot_window: int = 3, max_fvgs: int = 12) -> dict[str, Any]:
    """Causal SMC overlays: swing pivots, BOS / CHoCH, liquidity sweeps, unfilled FVGs, daily-anchored VWAP."""
    n = df.height
    out: dict[str, Any] = {"pivots": [], "structure": [], "sweeps": [], "fvgs": [], "vwap": []}
    if n < pivot_window * 2 + 3:
        return out
    t = (df["timestamp"].to_numpy() // 1000).astype(np.int64)
    o = df["open"].to_numpy().astype(float)
    h = df["high"].to_numpy().astype(float)
    lo = df["low"].to_numpy().astype(float)
    c = df["close"].to_numpy().astype(float)
    v = df["volume"].to_numpy().astype(float)

    ph, pl_ = _pivots(h, lo, pivot_window)
    out["pivots"] = [{"time": int(t[j]), "price": p, "kind": "SWING_HIGH"} for j, _, p in ph] + [
        {"time": int(t[j]), "price": p, "kind": "SWING_LOW"} for j, _, p in pl_
    ]

    # Walk forward; only pivots whose confirm_idx <= i are visible at bar i.
    trend = 0  # +1 bullish structure, -1 bearish
    hi_ptr = lo_ptr = 0
    active_hi: tuple[int, float] | None = None
    active_lo: tuple[int, float] | None = None
    for i in range(n):
        while hi_ptr < len(ph) and ph[hi_ptr][1] <= i:
            active_hi = (ph[hi_ptr][0], ph[hi_ptr][2])
            hi_ptr += 1
        while lo_ptr < len(pl_) and pl_[lo_ptr][1] <= i:
            active_lo = (pl_[lo_ptr][0], pl_[lo_ptr][2])
            lo_ptr += 1
        if active_hi and c[i] > active_hi[1]:
            kind = "BOS" if trend >= 0 else "CHoCH"
            out["structure"].append({"time": int(t[i]), "from_time": int(t[active_hi[0]]), "price": active_hi[1], "kind": kind, "direction": "BULL"})
            trend = 1
            active_hi = None
        elif active_hi and h[i] > active_hi[1] and c[i] <= active_hi[1]:
            out["sweeps"].append({"time": int(t[i]), "price": active_hi[1], "direction": "BUY_SIDE_SWEPT"})
            active_hi = None
        if active_lo and c[i] < active_lo[1]:
            kind = "BOS" if trend <= 0 else "CHoCH"
            out["structure"].append({"time": int(t[i]), "from_time": int(t[active_lo[0]]), "price": active_lo[1], "kind": kind, "direction": "BEAR"})
            trend = -1
            active_lo = None
        elif active_lo and lo[i] < active_lo[1] and c[i] >= active_lo[1]:
            out["sweeps"].append({"time": int(t[i]), "price": active_lo[1], "direction": "SELL_SIDE_SWEPT"})
            active_lo = None

    # Fair value gaps (3-bar imbalance), mitigated status evaluated up to the last visible bar.
    fvgs: list[dict[str, Any]] = []
    for i in range(2, n):
        if lo[i] > h[i - 2]:
            top, bot, d = lo[i], h[i - 2], "BULL"
        elif h[i] < lo[i - 2]:
            top, bot, d = lo[i - 2], h[i], "BEAR"
        else:
            continue
        later_lo = lo[i + 1 :].min() if i + 1 < n else np.inf
        later_hi = h[i + 1 :].max() if i + 1 < n else -np.inf
        filled = (later_lo <= bot) if d == "BULL" else (later_hi >= top)
        if not filled:
            fvgs.append({"time": int(t[i - 1]), "top": round(float(top), 4), "bottom": round(float(bot), 4), "direction": d})
    out["fvgs"] = fvgs[-max_fvgs:]

    # Daily-anchored VWAP (UTC day), cumulative within each day — causal by construction.
    day = t // 86400
    tp = (h + lo + c) / 3.0
    cum_pv = cum_v = 0.0
    prev_day = None
    vw = []
    for i in range(n):
        if day[i] != prev_day:
            cum_pv = cum_v = 0.0
            prev_day = day[i]
        cum_pv += tp[i] * v[i]
        cum_v += v[i]
        vw.append({"time": int(t[i]), "value": round(float(cum_pv / cum_v if cum_v > 0 else c[i]), 4)})
    out["vwap"] = vw
    _ = o
    return out


def replay_window(df: pl.DataFrame, cursor: int, window: int = 300) -> tuple[pl.DataFrame, int]:
    """Return bars[max(0, cursor-window+1) .. cursor] — NEVER anything after the cursor."""
    cursor = max(0, min(int(cursor), df.height - 1))
    start = max(0, cursor - window + 1)
    return df.slice(start, cursor - start + 1), cursor


def simulate_replay_order(
    bars_after: pl.DataFrame, side: str, entry: float, stop: float, target: float
) -> dict[str, Any]:
    """Resolve a paper order placed at the cursor against bars revealed afterwards (stop-first on same-bar ties)."""
    risk = abs(entry - stop)
    if risk <= 0:
        return {"status": "INVALID", "r": 0.0}
    for row in bars_after.iter_rows(named=True):
        hi, low = float(row["high"]), float(row["low"])
        if side == "LONG":
            if low <= stop:
                return {"status": "STOPPED", "r": -1.0, "exit_time": int(row["timestamp"] // 1000)}
            if hi >= target:
                return {"status": "TARGET", "r": round((target - entry) / risk, 3), "exit_time": int(row["timestamp"] // 1000)}
        else:
            if hi >= stop:
                return {"status": "STOPPED", "r": -1.0, "exit_time": int(row["timestamp"] // 1000)}
            if low <= target:
                return {"status": "TARGET", "r": round((entry - target) / risk, 3), "exit_time": int(row["timestamp"] // 1000)}
    return {"status": "OPEN", "r": None}
