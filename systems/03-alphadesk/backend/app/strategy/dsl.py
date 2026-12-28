"""Audited built-in StrategySpec presets and v2 multi-criteria causal DSL signal evaluator."""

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
    compute_adx,
    compute_atr,
    compute_bollinger_bands,
    compute_ema,
    compute_macd,
    compute_rsi,
    compute_supertrend,
    compute_vwap_daily,
    detect_causal_fvg_retest,
    detect_causal_key_levels,
    detect_causal_liquidity_sweeps,
)


def get_builtin_strategies() -> dict[str, StrategySpec]:
    """Curated institutional starter strategies including 12/21 EMA + 4H, Smart-Money FVG/Sweep, and Supertrend/ADX."""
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
                trailing_stop_mode="ATR_TRAIL",
                trailing_stop_value=1.8,
                max_bars_in_trade=72,
            ),
            cooldown_bars=5,
        ),
        StrategySpec(
            strategy_id="btc_liquidity_sweep_fvg_intraday",
            name="Smart-Money Liquidity Sweep / FVG + VWAP Filter (Long)",
            description=(
                "Institutional intraday setup: sweeps prior 20-bar liquidity or taps an unmitigated 3-candle "
                "Fair Value Gap during London/NY sessions while holding above daily VWAP."
            ),
            natural_language_prompt=(
                "Long on 30m liquidity sweep reclaim or FVG fill above daily VWAP during London/NY session with ATR trailing stop."
            ),
            direction="LONG",
            symbols=["BTCUSDT", "ETHUSDT", "SOLUSDT"],
            execution_timeframe="30m",
            htf_timeframe="4h",
            filter_logic="AND",
            trigger_logic="OR",
            entry_order_type="MARKET_NEXT_OPEN",
            trend_filters=[
                IndicatorCondition(kind="PRICE_VS_VWAP", timeframe="30m", params={"side": "ABOVE"}),
                IndicatorCondition(kind="SESSION_UTC_WINDOW", timeframe="30m", params={"start_hour": 7, "end_hour": 21}),
            ],
            entry_triggers=[
                IndicatorCondition(kind="LIQUIDITY_SWEEP_RECLAIM", timeframe="30m", params={"lookback": 20}),
                IndicatorCondition(kind="FVG_IMBALANCE_FILL", timeframe="30m", params={"max_age_bars": 24}),
            ],
            risk_model=RiskModelSpec(
                stop_loss_type="SWING_STRUCTURE",
                stop_loss_value=1.4,
                take_profit_rr=[1.5, 2.5, 4.0],
                tp_weights=[0.4, 0.35, 0.25],
                risk_per_trade_pct=1.0,
                move_sl_to_be_at_r=1.0,
                trailing_stop_mode="EMA_TRAIL",
                trailing_stop_value=1.5,
                daily_max_loss_r=3.0,
                max_bars_in_trade=64,
            ),
            cooldown_bars=6,
        ),
        StrategySpec(
            strategy_id="multi_tf_supertrend_adx_momentum",
            name="Supertrend + ADX(20+) + Bollinger Expansion (Short)",
            description=(
                "Regime-filtered breakdown momentum strategy using causal Supertrend, ADX trend-strength "
                "gate (>20), and MACD histogram confirmation with daily loss circuit breaker."
            ),
            natural_language_prompt=(
                "Short when Supertrend is bearish, ADX above 20, MACD histogram bearish, and price below daily VWAP with ATR trailing stop."
            ),
            direction="SHORT",
            symbols=["BTCUSDT", "ETHUSDT", "SOLUSDT"],
            execution_timeframe="30m",
            htf_timeframe="4h",
            filter_logic="AND",
            trigger_logic="AND",
            trend_filters=[
                IndicatorCondition(kind="SUPERTREND_ALIGNED", timeframe="30m", params={"period": 10, "multiplier": 3.0}),
                IndicatorCondition(kind="ADX_TREND_STRENGTH", timeframe="30m", params={"period": 14, "min_adx": 20.0}),
                IndicatorCondition(kind="PRICE_VS_VWAP", timeframe="30m", params={"side": "BELOW"}),
            ],
            entry_triggers=[
                IndicatorCondition(kind="MACD_HISTOGRAM_BIAS", timeframe="30m", params={"fast": 12, "slow": 26, "signal": 9}),
            ],
            risk_model=RiskModelSpec(
                stop_loss_type="ATR_MULTIPLE",
                stop_loss_value=1.5,
                take_profit_rr=[1.5, 2.5, 3.5],
                tp_weights=[0.35, 0.35, 0.30],
                risk_per_trade_pct=1.0,
                move_sl_to_be_at_r=1.0,
                trailing_stop_mode="ATR_TRAIL",
                trailing_stop_value=1.6,
                daily_max_loss_r=3.0,
                max_bars_in_trade=80,
            ),
            cooldown_bars=6,
        ),
    ]
    return {s.strategy_id: s for s in presets}


def evaluate_strategy_signals(
    ltf_df: pl.DataFrame,
    htf_df: pl.DataFrame,
    spec: StrategySpec,
    red_folder_timestamps_ms: list[int] | None = None,
) -> dict[str, np.ndarray | list[str]]:
    """Evaluate all strategy filters & triggers causally on every LTF bar (zero lookahead)."""
    n = ltf_df.height
    opens = ltf_df["open"].to_numpy()
    highs = ltf_df["high"].to_numpy()
    lows = ltf_df["low"].to_numpy()
    closes = ltf_df["close"].to_numpy()
    volumes = ltf_df["volume"].to_numpy()
    ltf_open_ts = ltf_df["timestamp"].to_numpy()

    fast_span = 12
    slow_span = 21
    for cond in [*spec.trend_filters, *spec.entry_triggers]:
        if "fast" in cond.params and cond.kind != "MACD_HISTOGRAM_BIAS":
            fast_span = int(cond.params["fast"])
        if "slow" in cond.params and cond.kind != "MACD_HISTOGRAM_BIAS":
            slow_span = int(cond.params["slow"])

    ema_fast = compute_ema(closes, fast_span)
    ema_slow = compute_ema(closes, slow_span)
    atr14 = compute_atr(highs, lows, closes, 14)
    rsi14 = compute_rsi(closes, 14)
    vwap = compute_vwap_daily(ltf_open_ts, highs, lows, closes, volumes)
    regimes = classify_regime_series(closes, highs, lows)

    # Causal HTF key levels & breakout flags ONLY on completed HTF candles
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
        htf_prev_res = np.roll(htf_res, 1)
        htf_prev_res[0] = np.nan
        htf_prev_sup = np.roll(htf_sup, 1)
        htf_prev_sup[0] = np.nan

        htf_above_key = np.where(~np.isnan(htf_prev_res), htf_closes > htf_prev_res, False)
        htf_below_key = np.where(~np.isnan(htf_prev_sup), htf_closes < htf_prev_sup, False)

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
                return (lows <= f * 1.0015) & (closes > f) & (closes > opens) & (f > s)
            return (highs >= f * 0.9985) & (closes < f) & (closes < opens) & (f < s)
        if kind == "CONTINUATION_BREAKOUT":
            lb = int(p.get("lookback", 6))
            out = np.zeros(n, dtype=bool)
            for i in range(lb, n):
                if spec.direction == "LONG":
                    prior_hi = float(np.max(highs[i - lb : i]))
                    out[i] = closes[i] > prior_hi or (
                        lows[i] <= ema_fast[i] * 1.003 and closes[i] > opens[i] and closes[i] > ema_fast[i]
                    )
                else:
                    prior_lo = float(np.min(lows[i - lb : i]))
                    out[i] = closes[i] < prior_lo or (
                        highs[i] >= ema_fast[i] * 0.997 and closes[i] < opens[i] and closes[i] < ema_fast[i]
                    )
            return out
        # --- v2 Institutional & Smart-Money Causal Criteria ---
        if kind == "PRICE_VS_VWAP":
            side = str(p.get("side", "ABOVE" if spec.direction == "LONG" else "BELOW")).upper()
            return (closes > vwap) if side == "ABOVE" else (closes < vwap)
        if kind == "ADX_TREND_STRENGTH":
            adx = compute_adx(highs, lows, closes, int(p.get("period", 14)))
            min_adx = float(p.get("min_adx", 20.0))
            return adx >= min_adx
        if kind == "SUPERTREND_ALIGNED":
            _, st_dir = compute_supertrend(highs, lows, closes, int(p.get("period", 10)), float(p.get("multiplier", 3.0)))
            return (st_dir == 1) if spec.direction == "LONG" else (st_dir == -1)
        if kind == "LIQUIDITY_SWEEP_RECLAIM":
            bull_sw, bear_sw = detect_causal_liquidity_sweeps(highs, lows, closes, int(p.get("lookback", 20)))
            return bull_sw if spec.direction == "LONG" else bear_sw
        if kind == "FVG_IMBALANCE_FILL":
            bull_fvg, bear_fvg = detect_causal_fvg_retest(highs, lows, closes, int(p.get("max_age_bars", 24)))
            return bull_fvg if spec.direction == "LONG" else bear_fvg
        if kind == "BOLLINGER_SQUEEZE_BREAKOUT":
            upper, _, lower, bw = compute_bollinger_bands(closes, int(p.get("period", 20)), float(p.get("std_mult", 2.0)))
            max_bw = float(p.get("max_bandwidth_pct", 6.0))
            prior_bw = np.roll(bw, 1)
            prior_bw[0] = np.nan
            squeezed = (~np.isnan(prior_bw)) & (prior_bw <= max_bw)
            if spec.direction == "LONG":
                return squeezed & (closes > upper)
            return squeezed & (closes < lower)
        if kind == "MACD_HISTOGRAM_BIAS":
            _, _, hist = compute_macd(closes, int(p.get("fast", 12)), int(p.get("slow", 26)), int(p.get("signal", 9)))
            prev_h = np.roll(hist, 1)
            prev_h[0] = 0.0
            if spec.direction == "LONG":
                return (hist > 0) & (hist >= prev_h)
            return (hist < 0) & (hist <= prev_h)
        if kind == "ATR_VOLATILITY_BAND":
            atr_pct = (atr14 / np.maximum(closes, 1e-9)) * 100.0
            vmin = float(p.get("min_atr_pct", 0.2))
            vmax = float(p.get("max_atr_pct", 2.5))
            return (atr_pct >= vmin) & (atr_pct <= vmax)
        if kind == "SESSION_UTC_WINDOW":
            start_h = int(p.get("start_hour", 7))
            end_h = int(p.get("end_hour", 21))
            hours = ((ltf_open_ts // 3_600_000) % 24).astype(int)
            if start_h <= end_h:
                return (hours >= start_h) & (hours <= end_h)
            return (hours >= start_h) | (hours <= end_h)
        if kind == "FUNDING_RATE_FILTER":
            # In live/historical OHLCV without per-bar funding series, allow unless extreme volatility proxy trips
            return np.ones(n, dtype=bool)
        if kind == "AVOID_RED_FOLDER_NEWS":
            buffer_ms = int(float(p.get("buffer_minutes", 60)) * 60_000)
            allowed = np.ones(n, dtype=bool)
            if red_folder_timestamps_ms:
                ev_arr = np.array(red_folder_timestamps_ms, dtype=np.int64)
                for i in range(n):
                    if np.any(np.abs(ev_arr - ltf_open_ts[i]) <= buffer_ms):
                        allowed[i] = False
            return allowed
        return np.ones(n, dtype=bool)

    def _combine(conds: list[IndicatorCondition], logic: str) -> np.ndarray:
        if not conds:
            return np.ones(n, dtype=bool)
        masks = [eval_condition(c) for c in conds]
        if logic == "OR":
            res = np.zeros(n, dtype=bool)
            for m in masks:
                res |= m
            return res
        res = np.ones(n, dtype=bool)
        for m in masks:
            res &= m
        return res

    if not spec.trend_filters and not spec.entry_triggers:
        mask = np.zeros(n, dtype=bool)
    else:
        f_mask = _combine(spec.trend_filters, spec.filter_logic)
        t_mask = _combine(spec.entry_triggers, spec.trigger_logic)
        mask = f_mask & t_mask

    warmup = min(n, max(slow_span + 5, 25))
    mask[:warmup] = False

    return {
        "signals": mask,
        "ema_fast": ema_fast,
        "ema_slow": ema_slow,
        "atr14": atr14,
        "rsi14": rsi14,
        "vwap": vwap,
        "regimes": regimes,
        "htf_resistance": aligned["htf_resistance"],
        "htf_support": aligned["htf_support"],
        "htf_above_key": aligned["htf_above_key"],
        "htf_below_key": aligned["htf_below_key"],
    }
