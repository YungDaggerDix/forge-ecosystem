"""Audited built-in StrategySpec presets and DSL condition evaluator."""

from __future__ import annotations

import numpy as np
import polars as pl

from packages.shared_schemas.alphadesk import (
    ExecutionFrictionSpec,
    IndicatorCondition,
    RiskModelSpec,
    StrategySpec,
)
from app.strategy.indicators import (
    align_htf_to_ltf_causal,
    classify_regime_series,
    compute_atr,
    compute_ema,
    compute_rsi,
    detect_causal_key_levels,
)


def get_builtin_strategies() -> dict[str, StrategySpec]:
    """Curated institutional starter strategies including user's 12/21 EMA + 4H key-level continuation."""
    presets = [
        StrategySpec(
            strategy_id="btc_30m_ema12_21_4h_continuation",
            name="12/21 EMA Trend + 4H Key-Level Continuation (Long)",
            description=(
                "Intraday continuation model: 30m price trending cleanly above the 12/21 EMA stack "
                "confirmed by a completed 4H candle close above the causal HTF key resistance level."
            ),
            natural_language_prompt=(
                "Price trending above 12/21 EMA on 30m with a 4H close above key resistance level "
                "for continuation long trade with structure stop loss and 1.5R/2.5R/3.5R take profits."
            ),
            direction="LONG",
            symbols=["BTCUSDT", "ETHUSDT", "SOLUSDT"],
            execution_timeframe="30m",
            htf_timeframe="4h",
            trend_filters=[
                IndicatorCondition(kind="PRICE_ABOVE_EMA_STACK", timeframe="30m", params={"fast": 12, "slow": 21}),
                IndicatorCondition(kind="EMA_FAST_ABOVE_SLOW", timeframe="30m", params={"fast": 12, "slow": 21}),
            ],
            entry_triggers=[
                IndicatorCondition(kind="HTF_CLOSE_ABOVE_KEY_LEVEL", timeframe="4h", params={"lookback": 20}),
                IndicatorCondition(kind="CONTINUATION_BREAKOUT", timeframe="30m", params={"lookback": 6}),
            ],
            key_level_lookback=20,
            key_level_pivot_window=3,
            risk_model=RiskModelSpec(
                stop_loss_type="SWING_STRUCTURE",
                stop_loss_value=1.5,
                take_profit_rr=[1.5, 2.5, 3.5],
                tp_weights=[0.4, 0.35, 0.25],
                risk_per_trade_pct=1.0,
                move_sl_to_be_at_r=1.0,
                max_bars_in_trade=96,
            ),
            friction=ExecutionFrictionSpec(maker_fee_bps=2.0, taker_fee_bps=5.0, slippage_bps=3.0),
            cooldown_bars=6,
        ),
        StrategySpec(
            strategy_id="ema12_21_pullback_reclaim_long",
            name="12/21 EMA Dynamic Pullback Reclaim (Long)",
            description=(
                "Captures trend continuations when price pulls into the 12/21 EMA ribbon on 30m "
                "and reclaims bullish momentum with RSI confirmation."
            ),
            natural_language_prompt=(
                "Long pullback to 12/21 EMA on 30m when 12 EMA is above 21 EMA and RSI is between 45 and 72."
            ),
            direction="LONG",
            symbols=["BTCUSDT", "ETHUSDT", "SOLUSDT"],
            execution_timeframe="30m",
            htf_timeframe="4h",
            trend_filters=[
                IndicatorCondition(kind="EMA_FAST_ABOVE_SLOW", timeframe="30m", params={"fast": 12, "slow": 21}),
                IndicatorCondition(kind="RSI_RANGE", timeframe="30m", params={"min": 45, "max": 72}),
            ],
            entry_triggers=[
                IndicatorCondition(kind="PULLBACK_TO_EMA", timeframe="30m", params={"fast": 12, "slow": 21}),
            ],
            risk_model=RiskModelSpec(
                stop_loss_type="ATR_MULTIPLE",
                stop_loss_value=1.6,
                take_profit_rr=[1.5, 2.5, 4.0],
                tp_weights=[0.4, 0.35, 0.25],
                risk_per_trade_pct=1.0,
                move_sl_to_be_at_r=1.0,
                max_bars_in_trade=72,
            ),
            cooldown_bars=5,
        ),
        StrategySpec(
            strategy_id="btc_30m_ema12_21_4h_breakdown_short",
            name="12/21 EMA Downtrend + 4H Key-Level Breakdown (Short)",
            description=(
                "Mirror short continuation model: price below 12/21 EMA on 30m following a confirmed "
                "4H close below causal key support."
            ),
            natural_language_prompt=(
                "Short continuation when price is trending below 12/21 EMA on 30m with a 4H close below key support level."
            ),
            direction="SHORT",
            symbols=["BTCUSDT", "ETHUSDT", "SOLUSDT"],
            execution_timeframe="30m",
            htf_timeframe="4h",
            trend_filters=[
                IndicatorCondition(kind="PRICE_BELOW_EMA_STACK", timeframe="30m", params={"fast": 12, "slow": 21}),
                IndicatorCondition(kind="EMA_FAST_BELOW_SLOW", timeframe="30m", params={"fast": 12, "slow": 21}),
            ],
            entry_triggers=[
                IndicatorCondition(kind="HTF_CLOSE_BELOW_KEY_LEVEL", timeframe="4h", params={"lookback": 20}),
            ],
            risk_model=RiskModelSpec(
                stop_loss_type="SWING_STRUCTURE",
                stop_loss_value=1.5,
                take_profit_rr=[1.5, 2.5, 3.5],
                tp_weights=[0.4, 0.35, 0.25],
                risk_per_trade_pct=1.0,
                move_sl_to_be_at_r=1.0,
                max_bars_in_trade=96,
            ),
            cooldown_bars=6,
        ),
    ]
    return {s.strategy_id: s for s in presets}


def evaluate_strategy_signals(
    ltf_df: pl.DataFrame,
    htf_df: pl.DataFrame,
    spec: StrategySpec,
) -> dict[str, np.ndarray | list[str]]:
    """Evaluate all strategy filters & triggers causally on every LTF bar.

    Returns boolean signal array, indicator series, causal HTF levels, and market regimes.
    """
    n = ltf_df.height
    opens = ltf_df["open"].to_numpy()
    highs = ltf_df["high"].to_numpy()
    lows = ltf_df["low"].to_numpy()
    closes = ltf_df["close"].to_numpy()
    volumes = ltf_df["volume"].to_numpy()
    ltf_open_ts = ltf_df["timestamp"].to_numpy()

    # Determine EMA spans referenced by strategy (default 12 & 21)
    fast_span = 12
    slow_span = 21
    for cond in [*spec.trend_filters, *spec.entry_triggers]:
        if "fast" in cond.params:
            fast_span = int(cond.params["fast"])
        if "slow" in cond.params:
            slow_span = int(cond.params["slow"])

    ema_fast = compute_ema(closes, fast_span)
    ema_slow = compute_ema(closes, slow_span)
    atr14 = compute_atr(highs, lows, closes, 14)
    rsi14 = compute_rsi(closes, 14)
    regimes = classify_regime_series(closes, highs, lows)

    # Compute causal HTF key levels & breakout flags ONLY on completed HTF candles
    if htf_df.height > 0:
        htf_highs = htf_df["high"].to_numpy()
        htf_lows = htf_df["low"].to_numpy()
        htf_closes = htf_df["close"].to_numpy()
        htf_close_ts = htf_df["close_timestamp"].to_numpy()
        htf_res, htf_sup = detect_causal_key_levels(
            htf_highs,
            htf_lows,
            pivot_window=spec.key_level_pivot_window,
            lookback=spec.key_level_lookback,
        )
        # Causal breakout: closed HTF bar finishes above prior causal resistance (or below support)
        htf_prev_res = np.roll(htf_res, 1)
        htf_prev_res[0] = np.nan
        htf_prev_sup = np.roll(htf_sup, 1)
        htf_prev_sup[0] = np.nan

        htf_above_key = np.where(~np.isnan(htf_prev_res), htf_closes > htf_prev_res, False)
        htf_below_key = np.where(~np.isnan(htf_prev_sup), htf_closes < htf_prev_sup, False)

        # Also track recent HTF breakout persistence (within last 2 closed HTF bars = active continuation zone)
        htf_above_recent = htf_above_key.copy()
        htf_below_recent = htf_below_key.copy()
        for k in range(1, len(htf_closes)):
            if htf_above_key[k - 1] and not np.isnan(htf_prev_res[k - 1]) and htf_closes[k] > htf_prev_res[k - 1]:
                htf_above_recent[k] = True
            if htf_below_key[k - 1] and not np.isnan(htf_prev_sup[k - 1]) and htf_closes[k] < htf_prev_sup[k - 1]:
                htf_below_recent[k] = True

        aligned = align_htf_to_ltf_causal(
            ltf_open_ts,
            htf_close_ts,
            {
                "htf_resistance": htf_prev_res,
                "htf_support": htf_prev_sup,
                "htf_close": htf_closes,
                "htf_above_key": htf_above_recent,
                "htf_below_key": htf_below_recent,
            },
        )
    else:
        aligned = {
            "htf_resistance": np.full(n, np.nan),
            "htf_support": np.full(n, np.nan),
            "htf_close": np.full(n, np.nan),
            "htf_above_key": np.zeros(n, dtype=bool),
            "htf_below_key": np.zeros(n, dtype=bool),
        }

    # Causal rolling average volume (20 bars)
    vol_ma = np.full(n, np.nan, dtype=np.float64)
    for i in range(n):
        start_i = max(0, i - 19)
        vol_ma[i] = float(np.mean(volumes[start_i : i + 1]))

    def eval_condition(cond: IndicatorCondition) -> np.ndarray:
        kind = cond.kind
        p = cond.params
        if kind == "PRICE_ABOVE_EMA_STACK":
            f = compute_ema(closes, int(p.get("fast", fast_span)))
            s = compute_ema(closes, int(p.get("slow", slow_span)))
            return (closes > f) & (closes > s)
        if kind == "PRICE_BELOW_EMA_STACK":
            f = compute_ema(closes, int(p.get("fast", fast_span)))
            s = compute_ema(closes, int(p.get("slow", slow_span)))
            return (closes < f) & (closes < s)
        if kind == "EMA_FAST_ABOVE_SLOW":
            f = compute_ema(closes, int(p.get("fast", fast_span)))
            s = compute_ema(closes, int(p.get("slow", slow_span)))
            return f > s
        if kind == "EMA_FAST_BELOW_SLOW":
            f = compute_ema(closes, int(p.get("fast", fast_span)))
            s = compute_ema(closes, int(p.get("slow", slow_span)))
            return f < s
        if kind == "HTF_CLOSE_ABOVE_KEY_LEVEL":
            return aligned["htf_above_key"].astype(bool)
        if kind == "HTF_CLOSE_BELOW_KEY_LEVEL":
            return aligned["htf_below_key"].astype(bool)
        if kind == "RSI_RANGE":
            rmin = float(p.get("min", 40.0))
            rmax = float(p.get("max", 75.0))
            return (rsi14 >= rmin) & (rsi14 <= rmax)
        if kind == "VOLUME_SPIKE":
            mult = float(p.get("multiplier", 1.35))
            return volumes >= (vol_ma * mult)
        if kind == "PULLBACK_TO_EMA":
            f = compute_ema(closes, int(p.get("fast", fast_span)))
            s = compute_ema(closes, int(p.get("slow", slow_span)))
            if spec.direction == "LONG":
                touched_ribbon = lows <= f * 1.0015
                held_above_slow = closes > f
                bullish_candle = closes > opens
                return touched_ribbon & held_above_slow & bullish_candle & (f > s)
            else:
                touched_ribbon = highs >= f * 0.9985
                held_below_slow = closes < f
                bearish_candle = closes < opens
                return touched_ribbon & held_below_slow & bearish_candle & (f < s)
        if kind == "CONTINUATION_BREAKOUT":
            lb = int(p.get("lookback", 6))
            out = np.zeros(n, dtype=bool)
            for i in range(lb, n):
                if spec.direction == "LONG":
                    # Causal breakout above recent local consolidation OR strong bullish close above EMA
                    prior_hi = float(np.max(highs[i - lb : i]))
                    out[i] = closes[i] > prior_hi or (lows[i] <= ema_fast[i] * 1.003 and closes[i] > opens[i] and closes[i] > ema_fast[i])
                else:
                    prior_lo = float(np.min(lows[i - lb : i]))
                    out[i] = closes[i] < prior_lo or (highs[i] >= ema_fast[i] * 0.997 and closes[i] < opens[i] and closes[i] < ema_fast[i])
            return out
        return np.ones(n, dtype=bool)

    mask = np.ones(n, dtype=bool)
    # Warmup guard (require at least slow_span + 5 bars)
    warmup = min(n, max(slow_span + 5, 25))
    mask[:warmup] = False

    all_conditions = [*spec.trend_filters, *spec.entry_triggers]
    if not all_conditions:
        mask[:] = False
    else:
        for cond in all_conditions:
            mask &= eval_condition(cond)

    return {
        "signals": mask,
        "ema_fast": ema_fast,
        "ema_slow": ema_slow,
        "atr14": atr14,
        "rsi14": rsi14,
        "regimes": regimes,
        "htf_resistance": aligned["htf_resistance"],
        "htf_support": aligned["htf_support"],
        "htf_above_key": aligned["htf_above_key"],
        "htf_below_key": aligned["htf_below_key"],
    }
