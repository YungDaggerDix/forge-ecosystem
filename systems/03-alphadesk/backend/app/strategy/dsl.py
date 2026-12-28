"""Audited built-in StrategySpec presets and v3 bidirectional causal multi-stage DSL evaluator."""

from __future__ import annotations

from typing import Any

import numpy as np
import polars as pl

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
    detect_causal_ema_zone_retest,
    detect_causal_fvg_retest,
    detect_causal_key_level_touch,
    detect_causal_key_levels,
    detect_causal_liquidity_sweeps,
    detect_causal_market_structure_break,
)
from packages.shared_schemas.alphadesk import (
    ExecutionFrictionSpec,
    FunnelStageStat,
    IndicatorCondition,
    RiskModelSpec,
    StrategySpec,
    StrategyVaultMeta,
)


def get_builtin_strategies() -> dict[str, StrategySpec]:
    """Curated institutional multi-timeframe starter strategies (15m, 30m, 4H Bidirectional Reversal, 1D Macro)."""
    presets = [
        StrategySpec(
            strategy_id="swing_4h_bidirectional_sweep_choch_ema",
            name="4H Bidirectional Reversal (Key-Level/Sweep → CHoCH → 12/21 EMA)",
            description=(
                "Bidirectional 4H swing reversal state machine: (1) price reaches/sweeps a causal key S/R or liquidity level, "
                "(2) breaks opposite-side market structure (CHoCH/BOS), and (3) retests the 12/21 EMA ribbon for Long or Short entry."
            ),
            natural_language_prompt=(
                "4h trend reversal once key level is reached/liquidity swept, then breaking opposite side market structure "
                "and retesting 12/21ema"
            ),
            direction="BOTH",
            symbols=["BTCUSDT", "ETHUSDT", "SOLUSDT"],
            execution_timeframe="4h",
            htf_timeframe="1d",
            filter_logic="AND",
            trigger_logic="SEQUENCE",
            sequence_window_bars=12,
            strategy_archetype="SWING_4H_REVERSAL",
            auto_fill_rationale=[
                "Detected 4H bidirectional reversal sequence: set direction=BOTH, exec=4h, HTF=1d.",
                "Enabled causal 3-stage SEQUENCE state machine (12-bar window per stage) to prevent same-bar trade starvation.",
                "Configured Swing Structure SL (1.8x), 1.5R/2.5R/4.0R ladder, Swing Trail, and 3-bar cooldown for 4H swing cadence.",
            ],
            entry_order_type="MARKET_NEXT_OPEN",
            trend_filters=[],
            entry_triggers=[
                IndicatorCondition(kind="KEY_LEVEL_TOUCH", timeframe="4h", params={"lookback": 18, "tolerance_atr": 0.65}),
                IndicatorCondition(kind="MARKET_STRUCTURE_BREAK", timeframe="4h", params={"pivot_window": 2, "lookback": 16}),
                IndicatorCondition(kind="EMA_ZONE_RETEST", timeframe="4h", params={"fast": 12, "slow": 21, "tolerance_pct": 0.005}),
            ],
            key_level_lookback=18,
            key_level_pivot_window=2,
            risk_model=RiskModelSpec(
                stop_loss_type="SWING_STRUCTURE",
                stop_loss_value=1.8,
                take_profit_rr=[1.5, 2.5, 4.0],
                tp_weights=[0.4, 0.35, 0.25],
                risk_per_trade_pct=1.0,
                move_sl_to_be_at_r=1.0,
                trailing_stop_mode="SWING_TRAIL",
                trailing_stop_value=1.8,
                daily_max_loss_r=3.0,
                max_bars_in_trade=48,
            ),
            friction=ExecutionFrictionSpec(maker_fee_bps=2.0, taker_fee_bps=5.0, slippage_bps=3.0),
            cooldown_bars=3,
            vault_meta=StrategyVaultMeta(in_vault=True, active_in_radar=False, tags=["4H", "Reversal", "Bidirectional", "SMC"]),
        ),
        StrategySpec(
            strategy_id="btc_30m_ema12_21_4h_continuation",
            name="30m 12/21 EMA Trend + 4H Key-Level Continuation (Long)",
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
            strategy_archetype="INTRADAY_30M_CONTINUATION",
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
            vault_meta=StrategyVaultMeta(in_vault=True, active_in_radar=True, tags=["30m", "Intraday", "Trend"]),
        ),
        StrategySpec(
            strategy_id="btc_30m_ema12_21_4h_breakdown_short",
            name="30m 12/21 EMA Downtrend + 4H Key-Level Breakdown (Short)",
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
            strategy_archetype="INTRADAY_30M_CONTINUATION",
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
            vault_meta=StrategyVaultMeta(in_vault=True, active_in_radar=False, tags=["30m", "Short", "Trend"]),
        ),
        StrategySpec(
            strategy_id="scalp_15m_liquidity_fvg_both",
            name="15m Bidirectional Liquidity Sweep / FVG + VWAP Scalp (Both)",
            description=(
                "Fast 15m bidirectional scalp capturing sweeps of 16-bar liquidity or unmitigated FVG fills "
                "aligned with daily UTC VWAP during London/NY sessions."
            ),
            natural_language_prompt=(
                "15m bidirectional scalp on liquidity sweep reclaim or FVG fill aligned with daily VWAP during London/NY session."
            ),
            direction="BOTH",
            symbols=["BTCUSDT", "ETHUSDT", "SOLUSDT"],
            execution_timeframe="15m",
            htf_timeframe="1h",
            filter_logic="AND",
            trigger_logic="OR",
            strategy_archetype="SCALP_15M",
            entry_order_type="MARKET_NEXT_OPEN",
            trend_filters=[
                IndicatorCondition(kind="PRICE_VS_VWAP", timeframe="15m", params={"side": "ALIGNED"}),
                IndicatorCondition(kind="SESSION_UTC_WINDOW", timeframe="15m", params={"start_hour": 7, "end_hour": 21}),
            ],
            entry_triggers=[
                IndicatorCondition(kind="LIQUIDITY_SWEEP_RECLAIM", timeframe="15m", params={"lookback": 16}),
                IndicatorCondition(kind="FVG_IMBALANCE_FILL", timeframe="15m", params={"max_age_bars": 20}),
            ],
            risk_model=RiskModelSpec(
                stop_loss_type="ATR_MULTIPLE",
                stop_loss_value=1.2,
                take_profit_rr=[1.2, 2.0, 3.0],
                tp_weights=[0.45, 0.35, 0.20],
                risk_per_trade_pct=0.75,
                move_sl_to_be_at_r=0.8,
                trailing_stop_mode="ATR_TRAIL",
                trailing_stop_value=1.3,
                daily_max_loss_r=2.5,
                max_bars_in_trade=48,
            ),
            cooldown_bars=4,
            vault_meta=StrategyVaultMeta(in_vault=True, active_in_radar=False, tags=["15m", "Scalp", "Bidirectional"]),
        ),
        StrategySpec(
            strategy_id="macro_1d_supertrend_adx_both",
            name="1D Bidirectional Macro Supertrend + ADX(20+) Trend Rider",
            description=(
                "Position-trading 1D system capturing major multi-week expansions in either direction when Supertrend, "
                "ADX(>20), and MACD momentum align."
            ),
            natural_language_prompt=(
                "1d macro trend both directions when Supertrend is aligned, ADX above 20, and MACD histogram confirms momentum."
            ),
            direction="BOTH",
            symbols=["BTCUSDT", "ETHUSDT", "SOLUSDT"],
            execution_timeframe="1d",
            htf_timeframe="1d",
            filter_logic="AND",
            trigger_logic="AND",
            strategy_archetype="POSITION_1D_TREND",
            trend_filters=[
                IndicatorCondition(kind="SUPERTREND_ALIGNED", timeframe="1d", params={"period": 10, "multiplier": 2.8}),
                IndicatorCondition(kind="ADX_TREND_STRENGTH", timeframe="1d", params={"period": 14, "min_adx": 20.0}),
            ],
            entry_triggers=[
                IndicatorCondition(kind="MACD_HISTOGRAM_BIAS", timeframe="1d", params={"fast": 12, "slow": 26, "signal": 9}),
            ],
            risk_model=RiskModelSpec(
                stop_loss_type="ATR_MULTIPLE",
                stop_loss_value=2.2,
                take_profit_rr=[2.0, 3.5, 5.5],
                tp_weights=[0.35, 0.35, 0.30],
                risk_per_trade_pct=1.0,
                move_sl_to_be_at_r=1.2,
                trailing_stop_mode="SWING_TRAIL",
                trailing_stop_value=2.0,
                daily_max_loss_r=None,
                max_bars_in_trade=60,
            ),
            cooldown_bars=2,
            vault_meta=StrategyVaultMeta(in_vault=True, active_in_radar=False, tags=["1D", "Macro", "Bidirectional"]),
        ),
        StrategySpec(
            strategy_id="ema12_21_pullback_reclaim_long",
            name="30m 12/21 EMA Dynamic Pullback Reclaim (Long)",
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
            strategy_archetype="INTRADAY_30M_CONTINUATION",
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
            vault_meta=StrategyVaultMeta(in_vault=True, active_in_radar=False, tags=["30m", "Pullback", "Long"]),
        ),
        StrategySpec(
            strategy_id="btc_liquidity_sweep_fvg_intraday",
            name="30m Smart-Money Liquidity Sweep / FVG + VWAP Filter (Long)",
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
            strategy_archetype="INTRADAY_30M_CONTINUATION",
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
            vault_meta=StrategyVaultMeta(in_vault=True, active_in_radar=False, tags=["30m", "SMC", "VWAP"]),
        ),
    ]
    return {s.strategy_id: s for s in presets}


def _eval_causal_sequence(
    stage_masks: list[np.ndarray],
    window_bars: int,
) -> tuple[np.ndarray, list[int], dict[str, Any]]:
    """Strictly causal multi-stage sequence state machine (zero lookahead).

    Stage 0 arms for `window_bars`. Stage `s` advances whenever `stage_masks[s][t]` is True
    and Stage `s-1` fired within `[t - window_bars, t]`. When the final stage fires,
    an entry signal triggers at bar `t` and the chain resets cleanly.
    """
    n = len(stage_masks[0]) if stage_masks else 0
    num_stages = len(stage_masks)
    if n == 0 or num_stages == 0:
        return np.zeros(n, dtype=bool), [], {"current_stage": 0, "total_stages": 0, "bars_since_last_stage": None}

    if num_stages == 1:
        cnt = int(np.sum(stage_masks[0]))
        last_idx = int(np.where(stage_masks[0])[0][-1]) if cnt > 0 else -10**9
        cur = 1 if (n - 1 - last_idx) <= window_bars else 0
        return (
            stage_masks[0].copy(),
            [cnt],
            {"current_stage": cur, "total_stages": 1, "bars_since_last_stage": (n - 1 - last_idx) if last_idx >= 0 else None},
        )

    fired = np.zeros(n, dtype=bool)
    stage_pass_counts = [0] * num_stages
    last_stage_bar = [-10**9] * num_stages

    for t in range(n):
        if stage_masks[0][t]:
            last_stage_bar[0] = t
            stage_pass_counts[0] += 1

        for s in range(1, num_stages):
            prev_t = last_stage_bar[s - 1]
            # Strictly causal: prev stage must have occurred at or before bar t within window_bars
            if stage_masks[s][t] and 0 <= (t - prev_t) <= window_bars:
                last_stage_bar[s] = t
                stage_pass_counts[s] += 1
                if s == num_stages - 1:
                    fired[t] = True
                    # Reset earlier stage timestamps so the exact same sweep doesn't fire endlessly
                    for k in range(num_stages - 1):
                        last_stage_bar[k] = -10**9

    # Compute live active stage progress at the latest bar (n - 1) for Trigger Radar early warnings!
    latest_stage = 0
    latest_age: int | None = None
    last_bar = n - 1
    if fired[last_bar]:
        latest_stage = num_stages
        latest_age = 0
    else:
        for s in range(num_stages - 2, -1, -1):
            age = last_bar - last_stage_bar[s]
            if 0 <= age <= window_bars:
                latest_stage = s + 1
                latest_age = int(age)
                break

    return fired, stage_pass_counts, {
        "current_stage": latest_stage,
        "total_stages": num_stages,
        "bars_since_last_stage": latest_age,
    }


def evaluate_strategy_signals(
    ltf_df: pl.DataFrame,
    htf_df: pl.DataFrame,
    spec: StrategySpec,
    red_folder_timestamps_ms: list[int] | None = None,
) -> dict[str, Any]:
    """Evaluate all strategy filters & triggers causally on every LTF bar (zero lookahead).

    Supports LONG, SHORT, and BOTH (bidirectional) strategies, plus AND, OR, and SEQUENCE triggers.
    Returns `signals` (union), `long_signals`, `short_signals`, `funnel_diagnostics`, and `stage_progress`.
    """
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

    # Memoize expensive indicator calls across LONG/SHORT passes
    cache: dict[str, Any] = {}

    def eval_condition(cond: IndicatorCondition, side: str) -> np.ndarray:
        kind = cond.kind
        p = cond.params
        is_both = spec.direction == "BOTH"

        # Auto-mirror explicitly directional conditions when evaluating SHORT on a BOTH strategy
        if is_both and side == "SHORT":
            mirror_map = {
                "PRICE_ABOVE_EMA_STACK": "PRICE_BELOW_EMA_STACK",
                "EMA_FAST_ABOVE_SLOW": "EMA_FAST_BELOW_SLOW",
                "HTF_CLOSE_ABOVE_KEY_LEVEL": "HTF_CLOSE_BELOW_KEY_LEVEL",
            }
            kind = mirror_map.get(kind, kind)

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
            if is_both and side == "SHORT":
                rmin, rmax = max(5.0, 100.0 - rmax), min(95.0, 100.0 - rmin)
            return (rsi14 >= rmin) & (rsi14 <= rmax)
        if kind == "VOLUME_SPIKE":
            mult = float(p.get("multiplier", 1.35))
            return volumes >= (vol_ma * mult)
        if kind == "PULLBACK_TO_EMA":
            f = compute_ema(closes, int(p.get("fast", fast_span)))
            s = compute_ema(closes, int(p.get("slow", slow_span)))
            if side == "LONG":
                return (lows <= f * 1.003) & (closes >= s * 0.999) & (closes > opens)
            return (highs >= f * 0.997) & (closes <= s * 1.001) & (closes < opens)
        if kind == "EMA_ZONE_RETEST":
            fk = int(p.get("fast", fast_span))
            sk = int(p.get("slow", slow_span))
            tol = float(p.get("tolerance_pct", 0.005))
            ck = f"ema_retest_{fk}_{sk}_{tol}"
            if ck not in cache:
                f = compute_ema(closes, fk)
                s = compute_ema(closes, sk)
                cache[ck] = detect_causal_ema_zone_retest(opens, highs, lows, closes, f, s, tolerance_pct=tol)
            bull_rt, bear_rt = cache[ck]
            return bull_rt if side == "LONG" else bear_rt
        if kind == "KEY_LEVEL_TOUCH":
            lb = int(p.get("lookback", spec.key_level_lookback))
            pw = int(p.get("pivot_window", spec.key_level_pivot_window))
            tol_atr = float(p.get("tolerance_atr", 0.65))
            ck = f"key_touch_{lb}_{pw}_{tol_atr}"
            if ck not in cache:
                cache[ck] = detect_causal_key_level_touch(
                    highs, lows, closes, atr14, pivot_window=pw, lookback=lb, tolerance_atr=tol_atr
                )
            bull_t, bear_t = cache[ck]
            return bull_t if side == "LONG" else bear_t
        if kind == "MARKET_STRUCTURE_BREAK":
            pw = int(p.get("pivot_window", 2))
            lb = int(p.get("lookback", 16))
            ck = f"msb_{pw}_{lb}"
            if ck not in cache:
                cache[ck] = detect_causal_market_structure_break(highs, lows, closes, pivot_window=pw, lookback=lb)
            bull_m, bear_m = cache[ck]
            return bull_m if side == "LONG" else bear_m
        if kind == "CONTINUATION_BREAKOUT":
            lb = int(p.get("lookback", 6))
            out = np.zeros(n, dtype=bool)
            for i in range(lb, n):
                if side == "LONG":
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
            raw_side = str(p.get("side", "ALIGNED")).upper()
            if raw_side == "ALIGNED" or is_both:
                return (closes > vwap) if side == "LONG" else (closes < vwap)
            return (closes > vwap) if raw_side == "ABOVE" else (closes < vwap)
        if kind == "ADX_TREND_STRENGTH":
            per = int(p.get("period", 14))
            ck = f"adx_{per}"
            if ck not in cache:
                cache[ck] = compute_adx(highs, lows, closes, per)
            min_adx = float(p.get("min_adx", 20.0))
            return cache[ck] >= min_adx
        if kind == "SUPERTREND_ALIGNED":
            per = int(p.get("period", 10))
            mult = float(p.get("multiplier", 3.0))
            ck = f"st_{per}_{mult}"
            if ck not in cache:
                cache[ck] = compute_supertrend(highs, lows, closes, per, mult)[1]
            st_dir = cache[ck]
            return (st_dir == 1) if side == "LONG" else (st_dir == -1)
        if kind == "LIQUIDITY_SWEEP_RECLAIM":
            lb = int(p.get("lookback", 20))
            ck = f"sweep_{lb}"
            if ck not in cache:
                cache[ck] = detect_causal_liquidity_sweeps(highs, lows, closes, lb)
            bull_sw, bear_sw = cache[ck]
            return bull_sw if side == "LONG" else bear_sw
        if kind == "FVG_IMBALANCE_FILL":
            age = int(p.get("max_age_bars", 24))
            ck = f"fvg_{age}"
            if ck not in cache:
                cache[ck] = detect_causal_fvg_retest(highs, lows, closes, age)
            bull_fvg, bear_fvg = cache[ck]
            return bull_fvg if side == "LONG" else bear_fvg
        if kind == "BOLLINGER_SQUEEZE_BREAKOUT":
            per = int(p.get("period", 20))
            sm = float(p.get("std_mult", 2.0))
            ck = f"bb_{per}_{sm}"
            if ck not in cache:
                cache[ck] = compute_bollinger_bands(closes, per, sm)
            upper, _, lower, bw = cache[ck]
            max_bw = float(p.get("max_bandwidth_pct", 6.0))
            prior_bw = np.roll(bw, 1)
            prior_bw[0] = np.nan
            squeezed = (~np.isnan(prior_bw)) & (prior_bw <= max_bw)
            if side == "LONG":
                return squeezed & (closes > upper)
            return squeezed & (closes < lower)
        if kind == "MACD_HISTOGRAM_BIAS":
            fk, sk, sg = int(p.get("fast", 12)), int(p.get("slow", 26)), int(p.get("signal", 9))
            ck = f"macd_{fk}_{sk}_{sg}"
            if ck not in cache:
                cache[ck] = compute_macd(closes, fk, sk, sg)[2]
            hist = cache[ck]
            prev_h = np.roll(hist, 1)
            prev_h[0] = 0.0
            if side == "LONG":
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

    warmup = min(n, max(slow_span + 5, 25))
    funnel_stats: list[FunnelStageStat] = [
        FunnelStageStat(
            stage_name="Analyzed Bars",
            kind="BARS_TOTAL",
            side="SHARED",
            bars_passed=max(0, n - warmup),
            pct_of_bars=100.0,
        )
    ]

    def eval_side(side: str) -> tuple[np.ndarray, dict[str, Any]]:
        if not spec.trend_filters and not spec.entry_triggers:
            return np.zeros(n, dtype=bool), {"current_stage": 0, "total_stages": 0, "bars_since_last_stage": None}

        # 1. Trend / Regime filters
        if not spec.trend_filters:
            f_mask = np.ones(n, dtype=bool)
        else:
            f_masks = [eval_condition(c, side) for c in spec.trend_filters]
            for idx_c, (cond, m) in enumerate(zip(spec.trend_filters, f_masks)):
                passed = int(np.sum(m[warmup:]))
                funnel_stats.append(
                    FunnelStageStat(
                        stage_name=f"Filter {idx_c + 1} ({side})",
                        kind=cond.kind,
                        side=side,  # type: ignore[arg-type]
                        bars_passed=passed,
                        pct_of_bars=round((passed / max(n - warmup, 1)) * 100.0, 1),
                    )
                )
            if spec.filter_logic == "OR":
                f_mask = np.zeros(n, dtype=bool)
                for m in f_masks:
                    f_mask |= m
            else:
                f_mask = np.ones(n, dtype=bool)
                for m in f_masks:
                    f_mask &= m

        # 2. Entry triggers (AND, OR, or Causal Multi-Stage SEQUENCE)
        stage_prog: dict[str, Any] = {"current_stage": 0, "total_stages": len(spec.entry_triggers), "bars_since_last_stage": None}
        if not spec.entry_triggers:
            t_mask = np.ones(n, dtype=bool)
        else:
            t_masks = [eval_condition(c, side) for c in spec.entry_triggers]
            if spec.trigger_logic == "SEQUENCE":
                t_mask, seq_counts, stage_prog = _eval_causal_sequence(t_masks, window_bars=spec.sequence_window_bars)
                for idx_s, (cond, cnt) in enumerate(zip(spec.entry_triggers, seq_counts)):
                    funnel_stats.append(
                        FunnelStageStat(
                            stage_name=f"Stage {idx_s + 1} ({side})",
                            kind=cond.kind,
                            side=side,  # type: ignore[arg-type]
                            bars_passed=cnt,
                            pct_of_bars=round((cnt / max(n - warmup, 1)) * 100.0, 1),
                        )
                    )
            else:
                for idx_t, (cond, m) in enumerate(zip(spec.entry_triggers, t_masks)):
                    passed = int(np.sum(m[warmup:]))
                    funnel_stats.append(
                        FunnelStageStat(
                            stage_name=f"Trigger {idx_t + 1} ({side})",
                            kind=cond.kind,
                            side=side,  # type: ignore[arg-type]
                            bars_passed=passed,
                            pct_of_bars=round((passed / max(n - warmup, 1)) * 100.0, 1),
                        )
                    )
                if spec.trigger_logic == "OR":
                    t_mask = np.zeros(n, dtype=bool)
                    for m in t_masks:
                        t_mask |= m
                else:
                    t_mask = np.ones(n, dtype=bool)
                    for m in t_masks:
                        t_mask &= m

        combined = f_mask & t_mask
        combined[:warmup] = False
        final_cnt = int(np.sum(combined))
        funnel_stats.append(
            FunnelStageStat(
                stage_name=f"Raw Signals ({side})",
                kind="FINAL_SIGNAL",
                side=side,  # type: ignore[arg-type]
                bars_passed=final_cnt,
                pct_of_bars=round((final_cnt / max(n - warmup, 1)) * 100.0, 1),
            )
        )
        return combined, stage_prog

    long_signals = np.zeros(n, dtype=bool)
    short_signals = np.zeros(n, dtype=bool)
    stage_progress: dict[str, Any] = {}

    if spec.direction in ("LONG", "BOTH"):
        long_signals, stage_progress["LONG"] = eval_side("LONG")
    if spec.direction in ("SHORT", "BOTH"):
        short_signals, stage_progress["SHORT"] = eval_side("SHORT")

    # If both fire on the exact same bar (rare), prefer the direction aligned with candle close bias
    both_same = long_signals & short_signals
    if np.any(both_same):
        bull_bar = closes >= opens
        short_signals = short_signals & ~(both_same & bull_bar)
        long_signals = long_signals & ~(both_same & ~bull_bar)

    union_signals = long_signals | short_signals

    return {
        "signals": union_signals,
        "long_signals": long_signals,
        "short_signals": short_signals,
        "funnel_diagnostics": funnel_stats,
        "stage_progress": stage_progress,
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
