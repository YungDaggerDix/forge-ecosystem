"""Strictly causal (zero-lookahead) technical & smart-money indicators, key levels, and HTF->LTF alignment."""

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


def compute_vwap_daily(
    timestamps_ms: np.ndarray,
    highs: np.ndarray,
    lows: np.ndarray,
    closes: np.ndarray,
    volumes: np.ndarray,
) -> np.ndarray:
    """Strictly causal UTC daily-resetting VWAP."""
    n = len(closes)
    out = np.full(n, np.nan, dtype=np.float64)
    if n == 0:
        return out
    cum_pv = 0.0
    cum_v = 0.0
    prev_day = -1
    for i in range(n):
        day = int(timestamps_ms[i] // 86_400_000)
        if day != prev_day:
            cum_pv = 0.0
            cum_v = 0.0
            prev_day = day
        tp = (float(highs[i]) + float(lows[i]) + float(closes[i])) / 3.0
        v = max(float(volumes[i]), 1e-9)
        cum_pv += tp * v
        cum_v += v
        out[i] = cum_pv / cum_v
    return out


def compute_adx(highs: np.ndarray, lows: np.ndarray, closes: np.ndarray, period: int = 14) -> np.ndarray:
    """Strictly causal Wilder Average Directional Index (ADX)."""
    n = len(closes)
    adx = np.full(n, 0.0, dtype=np.float64)
    if n < 3:
        return adx

    tr = np.zeros(n, dtype=np.float64)
    plus_dm = np.zeros(n, dtype=np.float64)
    minus_dm = np.zeros(n, dtype=np.float64)

    for i in range(1, n):
        up_move = float(highs[i] - highs[i - 1])
        down_move = float(lows[i - 1] - lows[i])
        plus_dm[i] = up_move if (up_move > down_move and up_move > 0) else 0.0
        minus_dm[i] = down_move if (down_move > up_move and down_move > 0) else 0.0
        tr[i] = max(
            float(highs[i] - lows[i]),
            abs(float(highs[i] - closes[i - 1])),
            abs(float(lows[i] - closes[i - 1])),
        )

    alpha = 1.0 / period
    sm_tr = tr[1]
    sm_p = plus_dm[1]
    sm_m = minus_dm[1]
    sm_dx = 0.0

    for i in range(1, n):
        sm_tr = alpha * tr[i] + (1.0 - alpha) * sm_tr
        sm_p = alpha * plus_dm[i] + (1.0 - alpha) * sm_p
        sm_m = alpha * minus_dm[i] + (1.0 - alpha) * sm_m
        pdi = (100.0 * sm_p / sm_tr) if sm_tr > 1e-12 else 0.0
        mdi = (100.0 * sm_m / sm_tr) if sm_tr > 1e-12 else 0.0
        dx = (100.0 * abs(pdi - mdi) / (pdi + mdi)) if (pdi + mdi) > 1e-12 else 0.0
        sm_dx = alpha * dx + (1.0 - alpha) * sm_dx
        adx[i] = sm_dx
    return adx


def compute_supertrend(
    highs: np.ndarray,
    lows: np.ndarray,
    closes: np.ndarray,
    period: int = 10,
    multiplier: float = 3.0,
) -> tuple[np.ndarray, np.ndarray]:
    """Strictly causal Supertrend returning (trend_line, direction_int: +1 bull, -1 bear)."""
    n = len(closes)
    if n == 0:
        return np.array([]), np.array([], dtype=np.int8)
    atr = compute_atr(highs, lows, closes, period)
    hl2 = (highs + lows) / 2.0
    basic_ub = hl2 + multiplier * atr
    basic_lb = hl2 - multiplier * atr

    final_ub = np.copy(basic_ub)
    final_lb = np.copy(basic_lb)
    direction = np.ones(n, dtype=np.int8)
    line = np.copy(basic_lb)

    for i in range(1, n):
        final_ub[i] = (
            basic_ub[i]
            if (basic_ub[i] < final_ub[i - 1] or closes[i - 1] > final_ub[i - 1])
            else final_ub[i - 1]
        )
        final_lb[i] = (
            basic_lb[i]
            if (basic_lb[i] > final_lb[i - 1] or closes[i - 1] < final_lb[i - 1])
            else final_lb[i - 1]
        )
        if direction[i - 1] == 1:
            if closes[i] < final_lb[i]:
                direction[i] = -1
                line[i] = final_ub[i]
            else:
                direction[i] = 1
                line[i] = final_lb[i]
        else:
            if closes[i] > final_ub[i]:
                direction[i] = 1
                line[i] = final_lb[i]
            else:
                direction[i] = -1
                line[i] = final_ub[i]
    return line, direction


def compute_macd(
    closes: np.ndarray,
    fast: int = 12,
    slow: int = 26,
    signal: int = 9,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Strictly causal MACD line, signal line, and histogram."""
    ema_f = compute_ema(closes, fast)
    ema_s = compute_ema(closes, slow)
    macd_line = ema_f - ema_s
    sig_line = compute_ema(np.nan_to_num(macd_line, nan=0.0), signal)
    hist = macd_line - sig_line
    return macd_line, sig_line, hist


def compute_bollinger_bands(
    closes: np.ndarray,
    period: int = 20,
    std_mult: float = 2.0,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Strictly causal Bollinger Bands returning (upper, mid, lower, bandwidth_pct)."""
    n = len(closes)
    upper = np.full(n, np.nan, dtype=np.float64)
    mid = np.full(n, np.nan, dtype=np.float64)
    lower = np.full(n, np.nan, dtype=np.float64)
    bw = np.full(n, np.nan, dtype=np.float64)
    for i in range(period - 1, n):
        win = closes[i - period + 1 : i + 1]
        m = float(np.mean(win))
        s = float(np.std(win))
        mid[i] = m
        upper[i] = m + std_mult * s
        lower[i] = m - std_mult * s
        bw[i] = ((upper[i] - lower[i]) / max(m, 1e-9)) * 100.0
    return upper, mid, lower, bw


def detect_causal_liquidity_sweeps(
    highs: np.ndarray,
    lows: np.ndarray,
    closes: np.ndarray,
    lookback: int = 20,
) -> tuple[np.ndarray, np.ndarray]:
    """Strictly causal sweep-and-reclaim detector (zero lookahead).

    - Bullish sweep at bar `t`: `lows[t] < min(lows[t-lookback:t])` AND `closes[t] > min(lows[t-lookback:t])`
    - Bearish sweep at bar `t`: `highs[t] > max(highs[t-lookback:t])` AND `closes[t] < max(highs[t-lookback:t])`
    """
    n = len(closes)
    bull_sweep = np.zeros(n, dtype=bool)
    bear_sweep = np.zeros(n, dtype=bool)
    for t in range(lookback, n):
        prior_lo = float(np.min(lows[t - lookback : t]))
        prior_hi = float(np.max(highs[t - lookback : t]))
        if lows[t] < prior_lo and closes[t] > prior_lo:
            bull_sweep[t] = True
        if highs[t] > prior_hi and closes[t] < prior_hi:
            bear_sweep[t] = True
    return bull_sweep, bear_sweep


def detect_causal_fvg_retest(
    highs: np.ndarray,
    lows: np.ndarray,
    closes: np.ndarray,
    max_age_bars: int = 24,
) -> tuple[np.ndarray, np.ndarray]:
    """Strictly causal Fair Value Gap (FVG) zone creation & mitigation retest detector.

    A 3-candle bullish FVG completes at bar `t` when `lows[t] > highs[t-2]`.
    Returns boolean masks when price cleanly taps an unmitigated recent FVG and holds direction.
    """
    n = len(closes)
    bull_fvg_hit = np.zeros(n, dtype=bool)
    bear_fvg_hit = np.zeros(n, dtype=bool)
    active_bull: list[tuple[int, float, float]] = []  # (created_t, gap_low, gap_high)
    active_bear: list[tuple[int, float, float]] = []

    for t in range(2, n):
        # Test taps against previously formed (strictly causal) FVGs
        still_bull: list[tuple[int, float, float]] = []
        for created_t, g_lo, g_hi in active_bull:
            if (t - created_t) > max_age_bars:
                continue
            if lows[t] <= g_hi and closes[t] >= g_lo:
                bull_fvg_hit[t] = True
            if closes[t] >= g_lo:
                still_bull.append((created_t, g_lo, g_hi))
        active_bull = still_bull

        still_bear: list[tuple[int, float, float]] = []
        for created_t, g_lo, g_hi in active_bear:
            if (t - created_t) > max_age_bars:
                continue
            if highs[t] >= g_lo and closes[t] <= g_hi:
                bear_fvg_hit[t] = True
            if closes[t] <= g_hi:
                still_bear.append((created_t, g_lo, g_hi))
        active_bear = still_bear

        # Register newly completed 3-candle FVG at bar `t` (knowable only at close of bar `t`)
        if lows[t] > highs[t - 2]:
            active_bull.append((t, float(highs[t - 2]), float(lows[t])))
        if highs[t] < lows[t - 2]:
            active_bear.append((t, float(highs[t]), float(lows[t - 2])))

    return bull_fvg_hit, bear_fvg_hit


def detect_causal_market_structure_break(
    highs: np.ndarray,
    lows: np.ndarray,
    closes: np.ndarray,
    pivot_window: int = 2,
    lookback: int = 18,
) -> tuple[np.ndarray, np.ndarray]:
    """Strictly causal Break of Structure / Change of Character (BOS / CHoCH) detector.

    - Tracks swing highs & swing lows ONLY after `pivot_window` right-side candles close.
    - `bull_msb[t]`: bar `t` closes above the latest confirmed causal swing high (breaking bearish structure).
    - `bear_msb[t]`: bar `t` closes below the latest confirmed causal swing low (breaking bullish structure).
    """
    n = len(closes)
    bull_msb = np.zeros(n, dtype=bool)
    bear_msb = np.zeros(n, dtype=bool)
    if n < pivot_window * 2 + 2:
        return bull_msb, bear_msb

    last_swing_hi: float | None = None
    last_swing_lo: float | None = None
    broken_hi_level: float | None = None
    broken_lo_level: float | None = None

    for t in range(n):
        # Confirm swing pivot at j = t - pivot_window using ONLY bars <= t
        j = t - pivot_window
        if j >= pivot_window:
            win_h = highs[j - pivot_window : t + 1]
            win_l = lows[j - pivot_window : t + 1]
            if highs[j] >= float(np.max(win_h)):
                last_swing_hi = float(highs[j])
                broken_hi_level = None
            if lows[j] <= float(np.min(win_l)):
                last_swing_lo = float(lows[j])
                broken_lo_level = None

        # Fallback to rolling local swing if no fractal confirmed yet
        ref_hi = last_swing_hi if last_swing_hi is not None else (
            float(np.max(highs[max(0, t - lookback) : t])) if t >= 4 else None
        )
        ref_lo = last_swing_lo if last_swing_lo is not None else (
            float(np.min(lows[max(0, t - lookback) : t])) if t >= 4 else None
        )

        if ref_hi is not None and closes[t] > ref_hi and broken_hi_level != ref_hi:
            bull_msb[t] = True
            broken_hi_level = ref_hi
        if ref_lo is not None and closes[t] < ref_lo and broken_lo_level != ref_lo:
            bear_msb[t] = True
            broken_lo_level = ref_lo

    return bull_msb, bear_msb


def detect_causal_key_level_touch(
    highs: np.ndarray,
    lows: np.ndarray,
    closes: np.ndarray,
    atr: np.ndarray,
    pivot_window: int = 3,
    lookback: int = 24,
    tolerance_atr: float = 0.65,
) -> tuple[np.ndarray, np.ndarray]:
    """Strictly causal key support/resistance zone reach or liquidity sweep detector.

    - `bull_touch[t]`: candle reaches/tests/sweeps confirmed causal support within `tolerance_atr * ATR`
      (OR sweeps rolling `lookback`-bar low).
    - `bear_touch[t]`: candle reaches/tests/sweeps confirmed causal resistance within `tolerance_atr * ATR`
      (OR sweeps rolling `lookback`-bar high).
    """
    n = len(closes)
    bull_touch = np.zeros(n, dtype=bool)
    bear_touch = np.zeros(n, dtype=bool)
    if n == 0:
        return bull_touch, bear_touch

    res, sup = detect_causal_key_levels(highs, lows, pivot_window=pivot_window, lookback=lookback)
    for t in range(max(lookback // 2, 5), n):
        buf = max(float(atr[t]) * tolerance_atr, float(closes[t]) * 0.0025) if not np.isnan(atr[t]) else float(closes[t]) * 0.004
        prev_sup = sup[t - 1]
        prev_res = res[t - 1]
        prior_lo = float(np.min(lows[max(0, t - lookback) : t]))
        prior_hi = float(np.max(highs[max(0, t - lookback) : t]))

        if (not np.isnan(prev_sup) and lows[t] <= prev_sup + buf) or (lows[t] <= prior_lo * 1.0015):
            bull_touch[t] = True
        if (not np.isnan(prev_res) and highs[t] >= prev_res - buf) or (highs[t] >= prior_hi * 0.9985):
            bear_touch[t] = True

    return bull_touch, bear_touch


def detect_causal_ema_zone_retest(
    opens: np.ndarray,
    highs: np.ndarray,
    lows: np.ndarray,
    closes: np.ndarray,
    ema_fast: np.ndarray,
    ema_slow: np.ndarray,
    tolerance_pct: float = 0.0045,
) -> tuple[np.ndarray, np.ndarray]:
    """Strictly causal EMA ribbon zone retest (works on fresh reversals AND established trends).

    Unlike strict trend-only pullback checks, this allows a retest right after CHoCH even while
    EMA12 and EMA21 are still converging/crossing!
    """
    n = len(closes)
    bull_retest = np.zeros(n, dtype=bool)
    bear_retest = np.zeros(n, dtype=bool)
    if n < 3:
        return bull_retest, bear_retest

    band_hi = np.maximum(ema_fast, ema_slow)
    band_lo = np.minimum(ema_fast, ema_slow)

    for t in range(2, n):
        if np.isnan(band_hi[t]) or np.isnan(band_lo[t]):
            continue
        hi_b = float(band_hi[t])
        lo_b = float(band_lo[t])
        # Bullish retest: price dips into/near the 12/21 EMA ribbon and closes at/above the lower edge (or strong bounce)
        if lows[t] <= hi_b * (1.0 + tolerance_pct) and closes[t] >= lo_b * (1.0 - tolerance_pct * 0.5):
            if closes[t] >= opens[t] or closes[t] > float(ema_fast[t]):
                bull_retest[t] = True
        # Bearish retest: price rallies into/near the 12/21 EMA ribbon and closes at/below the upper edge (or strong rejection)
        if highs[t] >= lo_b * (1.0 - tolerance_pct) and closes[t] <= hi_b * (1.0 + tolerance_pct * 0.5):
            if closes[t] <= opens[t] or closes[t] < float(ema_fast[t]):
                bear_retest[t] = True

    return bull_retest, bear_retest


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
        j = t - pivot_window
        if j >= pivot_window:
            window_h = highs[j - pivot_window : t + 1]
            window_l = lows[j - pivot_window : t + 1]
            if highs[j] >= np.max(window_h) and highs[j] > highs[j - 1]:
                confirmed_highs.append((j, float(highs[j])))
            if lows[j] <= np.min(window_l) and lows[j] < lows[j - 1]:
                confirmed_lows.append((j, float(lows[j])))

        valid_h = [p for idx, p in confirmed_highs if (t - idx) <= lookback * 3]
        valid_l = [p for idx, p in confirmed_lows if (t - idx) <= lookback * 3]

        if valid_h:
            resistance[t] = valid_h[-1]
        elif t >= lookback:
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
    """Strictly causal HTF->LTF alignment (`htf.close_timestamp <= ltf.open_timestamp`)."""
    n_ltf = len(ltf_open_ts)
    if len(htf_close_ts) == 0:
        return {k: np.full(n_ltf, np.nan, dtype=np.float64) for k in htf_arrays}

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


# ---------------- Wave 2 TradingView-Class Causal Indicators (#085, #088-#097) ----------------


def compute_ichimoku(
    highs: np.ndarray,
    lows: np.ndarray,
    tenkan_len: int = 9,
    kijun_len: int = 26,
    senkou_b_len: int = 52,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Strictly causal Ichimoku Tenkan, Kijun, Senkou Span A, Senkou Span B (#088)."""
    n = len(highs)
    tenkan = np.full(n, np.nan, dtype=np.float64)
    kijun = np.full(n, np.nan, dtype=np.float64)
    span_a = np.full(n, np.nan, dtype=np.float64)
    span_b = np.full(n, np.nan, dtype=np.float64)
    for i in range(n):
        if i >= tenkan_len - 1:
            tenkan[i] = 0.5 * (float(np.max(highs[i - tenkan_len + 1 : i + 1])) + float(np.min(lows[i - tenkan_len + 1 : i + 1])))
        if i >= kijun_len - 1:
            kijun[i] = 0.5 * (float(np.max(highs[i - kijun_len + 1 : i + 1])) + float(np.min(lows[i - kijun_len + 1 : i + 1])))
            span_a[i] = 0.5 * (tenkan[i] + kijun[i])
        if i >= senkou_b_len - 1:
            span_b[i] = 0.5 * (float(np.max(highs[i - senkou_b_len + 1 : i + 1])) + float(np.min(lows[i - senkou_b_len + 1 : i + 1])))
    return tenkan, kijun, span_a, span_b


def compute_keltner_channels(
    highs: np.ndarray,
    lows: np.ndarray,
    closes: np.ndarray,
    period: int = 20,
    atr_mult: float = 2.0,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Strictly causal Keltner Channels (EMA +/- mult*ATR) (#089)."""
    mid = compute_ema(closes, period)
    atr = compute_atr(highs, lows, closes, period)
    return mid + atr_mult * atr, mid, mid - atr_mult * atr


def compute_stoch_rsi(
    closes: np.ndarray,
    rsi_len: int = 14,
    stoch_len: int = 14,
) -> np.ndarray:
    """Strictly causal Stochastic RSI (0..100) (#090)."""
    rsi = compute_rsi(closes, rsi_len)
    n = len(closes)
    out = np.full(n, 50.0, dtype=np.float64)
    for i in range(stoch_len - 1, n):
        win = rsi[i - stoch_len + 1 : i + 1]
        lo = float(np.min(win))
        hi = float(np.max(win))
        out[i] = 50.0 if (hi - lo) < 1e-9 else ((rsi[i] - lo) / (hi - lo)) * 100.0
    return out


def compute_obv(closes: np.ndarray, volumes: np.ndarray) -> np.ndarray:
    """Strictly causal On-Balance Volume (OBV) (#091)."""
    n = len(closes)
    out = np.zeros(n, dtype=np.float64)
    for i in range(1, n):
        if closes[i] > closes[i - 1]:
            out[i] = out[i - 1] + float(volumes[i])
        elif closes[i] < closes[i - 1]:
            out[i] = out[i - 1] - float(volumes[i])
        else:
            out[i] = out[i - 1]
    return out


def compute_mfi(
    highs: np.ndarray,
    lows: np.ndarray,
    closes: np.ndarray,
    volumes: np.ndarray,
    period: int = 14,
) -> np.ndarray:
    """Strictly causal Money Flow Index (MFI 0..100) (#091)."""
    n = len(closes)
    out = np.full(n, 50.0, dtype=np.float64)
    if n < 2:
        return out
    tp = (highs + lows + closes) / 3.0
    rmf = tp * np.maximum(volumes, 0.0)
    pos = np.zeros(n, dtype=np.float64)
    neg = np.zeros(n, dtype=np.float64)
    for i in range(1, n):
        if tp[i] > tp[i - 1]:
            pos[i] = rmf[i]
        elif tp[i] < tp[i - 1]:
            neg[i] = rmf[i]
    for i in range(period, n):
        p_sum = float(np.sum(pos[i - period + 1 : i + 1]))
        n_sum = float(np.sum(neg[i - period + 1 : i + 1]))
        if n_sum < 1e-12:
            out[i] = 100.0 if p_sum > 0 else 50.0
        else:
            mr = p_sum / n_sum
            out[i] = 100.0 - (100.0 / (1.0 + mr))
    return out


def compute_williams_fractals(highs: np.ndarray, lows: np.ndarray, w: int = 2) -> tuple[np.ndarray, np.ndarray]:
    """Strictly causal Williams Fractals — confirmed only at bar `t = pivot + w` (#092)."""
    n = len(highs)
    up = np.zeros(n, dtype=bool)
    dn = np.zeros(n, dtype=bool)
    for t in range(2 * w, n):
        p = t - w
        if highs[p] >= np.max(highs[p - w : t + 1]):
            up[t] = True
        if lows[p] <= np.min(lows[p - w : t + 1]):
            dn[t] = True
    return up, dn


def compute_heikin_ashi(
    opens: np.ndarray,
    highs: np.ndarray,
    lows: np.ndarray,
    closes: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Strictly causal Heikin-Ashi OHLC candles (#097)."""
    n = len(closes)
    ha_c = (opens + highs + lows + closes) / 4.0
    ha_o = np.copy(opens)
    for i in range(1, n):
        ha_o[i] = 0.5 * (ha_o[i - 1] + ha_c[i - 1])
    ha_h = np.maximum(highs, np.maximum(ha_o, ha_c))
    ha_l = np.minimum(lows, np.minimum(ha_o, ha_c))
    return ha_o, ha_h, ha_l, ha_c


def compute_volume_profile_vpvr(
    highs: np.ndarray,
    lows: np.ndarray,
    closes: np.ndarray,
    volumes: np.ndarray,
    bins: int = 24,
) -> dict[str, object]:
    """Visible-Range Volume Profile (VPVR) returning POC, VAH, VAL, and histogram buckets (#085)."""
    if len(closes) < 5:
        return {"poc": None, "vah": None, "val": None, "buckets": []}
    p_min = float(np.min(lows))
    p_max = float(np.max(highs))
    if p_max - p_min < 1e-9:
        return {"poc": round(p_min, 4), "vah": round(p_max, 4), "val": round(p_min, 4), "buckets": []}
    edges = np.linspace(p_min, p_max, bins + 1)
    vols_b = np.zeros(bins, dtype=np.float64)
    for i in range(len(closes)):
        tp = float((highs[i] + lows[i] + closes[i]) / 3.0)
        idx = int(np.clip(np.searchsorted(edges, tp, side="right") - 1, 0, bins - 1))
        vols_b[idx] += float(volumes[i]) * tp

    poc_idx = int(np.argmax(vols_b))
    total = float(np.sum(vols_b)) or 1.0
    # Expand value area to 70% of total volume around POC
    lo_i = hi_i = poc_idx
    cum = float(vols_b[poc_idx])
    while cum < 0.70 * total and (lo_i > 0 or hi_i < bins - 1):
        left_v = float(vols_b[lo_i - 1]) if lo_i > 0 else -1.0
        right_v = float(vols_b[hi_i + 1]) if hi_i < bins - 1 else -1.0
        if right_v >= left_v and hi_i < bins - 1:
            hi_i += 1
            cum += right_v
        elif lo_i > 0:
            lo_i -= 1
            cum += left_v
        else:
            break

    max_v = float(np.max(vols_b)) or 1.0
    buckets = [
        {
            "price": round(float(0.5 * (edges[i] + edges[i + 1])), 4),
            "vol_usd": round(float(vols_b[i]), 2),
            "norm": round(float(vols_b[i] / max_v), 3),
        }
        for i in range(bins)
    ]
    return {
        "poc": round(float(0.5 * (edges[poc_idx] + edges[poc_idx + 1])), 4),
        "vah": round(float(edges[hi_i + 1]), 4),
        "val": round(float(edges[lo_i]), 4),
        "buckets": buckets,
    }


def detect_order_blocks_and_premium_discount(
    opens: np.ndarray,
    highs: np.ndarray,
    lows: np.ndarray,
    closes: np.ndarray,
    lookback: int = 80,
) -> dict[str, object]:
    """Detect causal Bull/Bear Order Blocks, Premium/Discount Equilibrium & Equal Highs/Lows (#093, #094, #095)."""
    n = len(closes)
    if n < 20:
        return {"equilibrium": None, "range_high": None, "range_low": None, "zone": "NEUTRAL", "order_blocks": [], "equal_levels": []}

    start = max(0, n - lookback)
    r_hi = float(np.max(highs[start:]))
    r_lo = float(np.min(lows[start:]))
    eq = 0.5 * (r_hi + r_lo)
    cur = float(closes[-1])
    zone = "DISCOUNT" if cur < eq else "PREMIUM"

    atr = compute_atr(highs, lows, closes, 14)
    obs: list[dict[str, object]] = []
    for i in range(max(2, start), n - 2):
        # Bullish OB: down candle followed by impulsive up expansion > 1.6x ATR
        if closes[i] < opens[i] and (closes[i + 1] - opens[i + 1]) > 1.4 * float(atr[i]):
            obs.append({"side": "BULL_OB", "bar_index": i, "low": round(float(lows[i]), 4), "high": round(float(opens[i]), 4)})
        # Bearish OB: up candle followed by impulsive down expansion > 1.6x ATR
        if closes[i] > opens[i] and (opens[i + 1] - closes[i + 1]) > 1.4 * float(atr[i]):
            obs.append({"side": "BEAR_OB", "bar_index": i, "low": round(float(opens[i]), 4), "high": round(float(highs[i]), 4)})

    # Equal Highs / Equal Lows within 0.15% tolerance
    eq_levels: list[dict[str, object]] = []
    recent_h = highs[start:]
    recent_l = lows[start:]
    tol = 0.0015
    for idx in range(2, len(recent_h) - 2):
        if recent_h[idx] >= np.max(recent_h[idx - 2 : idx + 3]):
            matches = [j for j in range(idx + 3, len(recent_h)) if abs(recent_h[j] - recent_h[idx]) / max(recent_h[idx], 1e-9) <= tol]
            if matches:
                eq_levels.append({"kind": "EQH", "price": round(float(recent_h[idx]), 4)})
        if recent_l[idx] <= np.min(recent_l[idx - 2 : idx + 3]):
            matches = [j for j in range(idx + 3, len(recent_l)) if abs(recent_l[j] - recent_l[idx]) / max(recent_l[idx], 1e-9) <= tol]
            if matches:
                eq_levels.append({"kind": "EQL", "price": round(float(recent_l[idx]), 4)})

    return {
        "equilibrium": round(eq, 4),
        "range_high": round(r_hi, 4),
        "range_low": round(r_lo, 4),
        "zone": zone,
        "order_blocks": obs[-6:],
        "equal_levels": eq_levels[-6:],
    }

