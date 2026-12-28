"""Strictly causal (zero-lookahead) technical indicators, key-level detection, and HTF->LTF alignment."""

from __future__ import annotations

import numpy as np
import polars as pl


def compute_ema(values: np.ndarray, span: int) -> np.ndarray:
    """Strictly causal exponential moving average."""
    n = len(values)
    out = np.full(n, np.nan, dtype=np.float64)
    if n == 0:
        return out
    alpha = 2.0 / (span + 1.0)
    out[0] = float(values[0])
    for i in range(1, n):
        out[i] = alpha * float(values[i]) + (1.0 - alpha) * out[i - 1]
    return out


def compute_atr(highs: np.ndarray, lows: np.ndarray, closes: np.ndarray, period: int = 14) -> np.ndarray:
    """Strictly causal Average True Range (Wilder smoothing)."""
    n = len(closes)
    if n == 0:
        return np.array([], dtype=np.float64)
    tr = np.empty(n, dtype=np.float64)
    tr[0] = highs[0] - lows[0]
    for i in range(1, n):
        hl = highs[i] - lows[i]
        hc = abs(highs[i] - closes[i - 1])
        lc = abs(lows[i] - closes[i - 1])
        tr[i] = max(hl, hc, lc)

    atr = np.full(n, np.nan, dtype=np.float64)
    alpha = 1.0 / period
    atr[0] = tr[0]
    for i in range(1, n):
        atr[i] = alpha * tr[i] + (1.0 - alpha) * atr[i - 1]
    return atr


def compute_rsi(closes: np.ndarray, period: int = 14) -> np.ndarray:
    """Strictly causal Wilder RSI."""
    n = len(closes)
    rsi = np.full(n, 50.0, dtype=np.float64)
    if n < 2:
        return rsi
    deltas = np.diff(closes)
    gains = np.where(deltas > 0, deltas, 0.0)
    losses = np.where(deltas < 0, -deltas, 0.0)

    avg_gain = float(gains[0])
    avg_loss = float(losses[0])
    alpha = 1.0 / period
    for i in range(1, n):
        g = float(gains[i - 1])
        l = float(losses[i - 1])
        avg_gain = alpha * g + (1.0 - alpha) * avg_gain
        avg_loss = alpha * l + (1.0 - alpha) * avg_loss
        if avg_loss == 0.0:
            rsi[i] = 100.0 if avg_gain > 0 else 50.0
        else:
            rs = avg_gain / avg_loss
            rsi[i] = 100.0 - (100.0 / (1.0 + rs))
    return rsi


def detect_causal_key_levels(
    highs: np.ndarray,
    lows: np.ndarray,
    pivot_window: int = 3,
    lookback: int = 20,
) -> tuple[np.ndarray, np.ndarray]:
    """Detect causal swing resistance and support levels with ZERO lookahead.

    A pivot at bar `j` requires `pivot_window` bars on both sides, so it ONLY becomes
    knowable at bar `t = j + pivot_window`. Any mutation to bars > t cannot change output[t].
    """
    n = len(highs)
    resistance = np.full(n, np.nan, dtype=np.float64)
    support = np.full(n, np.nan, dtype=np.float64)
    if n == 0:
        return resistance, support

    confirmed_highs: list[tuple[int, float]] = []
    confirmed_lows: list[tuple[int, float]] = []

    for t in range(n):
        # Candidate pivot whose right-side confirmation just finished at bar `t`
        j = t - pivot_window
        if j >= pivot_window:
            window_h = highs[j - pivot_window : t + 1]
            window_l = lows[j - pivot_window : t + 1]
            if highs[j] >= np.max(window_h) and highs[j] > highs[j - 1]:
                confirmed_highs.append((j, float(highs[j])))
            if lows[j] <= np.min(window_l) and lows[j] < lows[j - 1]:
                confirmed_lows.append((j, float(lows[j])))

        # Keep most recent confirmed pivot within lookback, or fallback to causal rolling max/min
        valid_h = [p for idx, p in confirmed_highs if (t - idx) <= lookback * 3]
        valid_l = [p for idx, p in confirmed_lows if (t - idx) <= lookback * 3]

        if valid_h:
            resistance[t] = valid_h[-1]
        elif t >= lookback:
            # Causal rolling max EXCLUDING current bar `t` (so breakout on bar `t` compares to prior structure)
            resistance[t] = float(np.max(highs[t - lookback : t]))

        if valid_l:
            support[t] = valid_l[-1]
        elif t >= lookback:
            support[t] = float(np.min(lows[t - lookback : t]))

    return resistance, support


def extract_recent_confirmed_levels(
    df: pl.DataFrame,
    timeframe: str,
    pivot_window: int = 3,
    max_levels: int = 6,
) -> list[dict[str, float | int | str]]:
    """Return distinct recently confirmed S/R levels for chart overlays."""
    if df.height < pivot_window * 2 + 2:
        return []
    highs = df["high"].to_numpy()
    lows = df["low"].to_numpy()
    close_ts = df["close_timestamp"].to_numpy()
    n = len(highs)
    found: list[dict[str, float | int | str]] = []

    for t in range(pivot_window * 2, n):
        j = t - pivot_window
        if highs[j] >= np.max(highs[j - pivot_window : t + 1]):
            found.append(
                {
                    "price": round(float(highs[j]), 4),
                    "level_type": "RESISTANCE",
                    "timeframe": timeframe,
                    "strength": 7,
                    "confirmed_at_ms": int(close_ts[t]),
                }
            )
        if lows[j] <= np.min(lows[j - pivot_window : t + 1]):
            found.append(
                {
                    "price": round(float(lows[j]), 4),
                    "level_type": "SUPPORT",
                    "timeframe": timeframe,
                    "strength": 7,
                    "confirmed_at_ms": int(close_ts[t]),
                }
            )

    # Deduplicate levels within 0.35% of each other, keeping newest
    deduped: list[dict[str, float | int | str]] = []
    for lvl in reversed(found):
        price = float(lvl["price"])
        if not any(abs(price - float(d["price"])) / max(price, 1e-9) < 0.0035 for d in deduped):
            deduped.append(lvl)
        if len(deduped) >= max_levels:
            break
    return deduped


def align_htf_to_ltf_causal(
    ltf_open_ts: np.ndarray,
    htf_close_ts: np.ndarray,
    htf_arrays: dict[str, np.ndarray],
) -> dict[str, np.ndarray]:
    """Strictly causal HTF->LTF alignment.

    Maps each LTF bar `i` to the most recent HTF bar `k` whose `close_timestamp <= ltf_open_ts[i]`.
    Prevents intra-bar 4H peeking completely.
    """
    n_ltf = len(ltf_open_ts)
    if len(htf_close_ts) == 0:
        return {k: np.full(n_ltf, np.nan, dtype=np.float64) for k in htf_arrays}

    # searchsorted(..., side='right') - 1 gives largest k where htf_close_ts[k] <= ltf_open_ts[i]
    idx = np.searchsorted(htf_close_ts, ltf_open_ts, side="right") - 1
    aligned: dict[str, np.ndarray] = {}
    for col, arr in htf_arrays.items():
        if np.issubdtype(arr.dtype, np.bool_):
            out = np.zeros(n_ltf, dtype=bool)
            valid = idx >= 0
            out[valid] = arr[idx[valid]]
            aligned[col] = out
        else:
            out = np.full(n_ltf, np.nan, dtype=np.float64)
            valid = idx >= 0
            out[valid] = arr[idx[valid]]
            aligned[col] = out
    return aligned


def classify_regime_series(
    closes: np.ndarray,
    highs: np.ndarray,
    lows: np.ndarray,
) -> list[str]:
    """Strictly causal market regime tag per bar: TRENDING_UP, TRENDING_DOWN, RANGING, HIGH_VOL_CHOP."""
    n = len(closes)
    if n == 0:
        return []
    ema12 = compute_ema(closes, 12)
    ema21 = compute_ema(closes, 21)
    ema50 = compute_ema(closes, 50)
    atr14 = compute_atr(highs, lows, closes, 14)

    regimes: list[str] = []
    for i in range(n):
        if i < 20:
            regimes.append("UNKNOWN")
            continue
        c = closes[i]
        vol_pct = atr14[i] / max(c, 1e-9)
        # Causal 20-bar efficiency ratio = net move / total path
        net_move = abs(closes[i] - closes[i - 20])
        path = float(np.sum(np.abs(np.diff(closes[i - 20 : i + 1]))))
        er = net_move / max(path, 1e-9)

        if vol_pct > 0.022 and er < 0.25:
            regimes.append("HIGH_VOL_CHOP")
        elif c > ema12[i] > ema21[i] and ema21[i] >= ema50[i] and er >= 0.22:
            regimes.append("TRENDING_UP")
        elif c < ema12[i] < ema21[i] and ema21[i] <= ema50[i] and er >= 0.22:
            regimes.append("TRENDING_DOWN")
        else:
            regimes.append("RANGING")
    return regimes
