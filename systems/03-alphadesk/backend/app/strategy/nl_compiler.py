"""Natural-Language to Deterministic StrategySpec AST Compiler & Smart Execution Auto-Fill (v3).

v3 Upgrades:
- Respects explicit execution timeframe verbatim (e.g., '4h trend reversal' -> exec_tf=4h, htf_tf=1d; never forces 4h to 30m).
- Detects bidirectional strategies ('reversal', 'opposite side', 'both', 'either direction') -> direction='BOTH'.
- Compiles multi-step setups ('once ... then breaking ... and retesting ...') into a Causal Multi-Stage
  SEQUENCE state machine (e.g., Key-Level/Sweep -> Market Structure Break CHoCH -> 12/21 EMA Zone Retest)
  with zero contradictory trend-following locks so realistic trade counts fire cleanly.
- Smart Execution, Risk, Trailing & Simulation Criteria Auto-Fill engine tailored by timeframe & strategy archetype.
"""

from __future__ import annotations

import copy
import json
import re
import uuid
from typing import Any

from packages.shared_llm.router import MeshGPURouter
from packages.shared_schemas.alphadesk import (
    IndicatorCondition,
    RiskModelSpec,
    StrategySpec,
    Timeframe,
)


VALID_TFS: set[str] = {"1m", "5m", "15m", "30m", "1h", "2h", "4h", "1d"}
TF_ORDER = ["1m", "5m", "15m", "30m", "1h", "2h", "4h", "1d"]

HTF_STEP_UP: dict[str, Timeframe] = {
    "1m": "15m",
    "5m": "1h",
    "15m": "1h",
    "30m": "4h",
    "1h": "4h",
    "2h": "1d",
    "4h": "1d",
    "1d": "1d",
}


def recommended_window_days(exec_tf: str) -> int:
    """Return statistically healthy historical lookback days for a given execution timeframe."""
    return {
        "1m": 14,
        "5m": 30,
        "15m": 60,
        "30m": 180,
        "1h": 180,
        "2h": 270,
        "4h": 365,
        "1d": 730,
    }.get(exec_tf, 180)


def infer_strategy_archetype(spec: StrategySpec) -> str:
    """Classify a StrategySpec into an execution & risk archetype."""
    kinds = {c.kind for c in [*spec.trend_filters, *spec.entry_triggers]}
    tf = spec.execution_timeframe
    is_reversal = (
        spec.trigger_logic == "SEQUENCE"
        or "MARKET_STRUCTURE_BREAK" in kinds
        or "KEY_LEVEL_TOUCH" in kinds
        or ("reversal" in (spec.natural_language_prompt or "").lower())
        or ("choch" in (spec.natural_language_prompt or "").lower())
    )
    if tf in ("1m", "5m", "15m"):
        return "SCALP_REVERSAL" if is_reversal else "SCALP_5M_15M"
    if tf in ("4h", "2h"):
        return "SWING_4H_REVERSAL" if is_reversal else "SWING_4H_TREND"
    if tf == "1d":
        return "POSITION_1D_REVERSAL" if is_reversal else "POSITION_1D_TREND"
    return "INTRADAY_REVERSAL" if is_reversal else "INTRADAY_30M_CONTINUATION"


def autofill_execution_criteria(spec: StrategySpec) -> tuple[StrategySpec, int, list[str]]:
    """Smartly populate Section 2 (Execution, Risk, Trailing, Cooldown, Window) from strategy archetype & TF."""
    s = copy.deepcopy(spec)
    archetype = infer_strategy_archetype(s)
    s.strategy_archetype = archetype
    tf = s.execution_timeframe
    rec_days = recommended_window_days(tf)
    rationale: list[str] = []

    kinds = {c.kind for c in [*s.trend_filters, *s.entry_triggers]}
    uses_retest = bool(kinds & {"EMA_ZONE_RETEST", "PULLBACK_TO_EMA", "FVG_IMBALANCE_FILL"})
    uses_breakout = bool(kinds & {"BOLLINGER_SQUEEZE_BREAKOUT", "CONTINUATION_BREAKOUT"})

    if archetype in ("SWING_4H_REVERSAL", "SWING_4H_TREND"):
        s.htf_timeframe = "1d"
        s.entry_order_type = "MARKET_NEXT_OPEN"
        s.sequence_window_bars = 12 if s.trigger_logic == "SEQUENCE" else s.sequence_window_bars
        s.cooldown_bars = 3
        s.risk_model = RiskModelSpec(
            stop_loss_type="SWING_STRUCTURE" if archetype == "SWING_4H_REVERSAL" else "ATR_MULTIPLE",
            stop_loss_value=1.8 if archetype == "SWING_4H_REVERSAL" else 2.0,
            take_profit_rr=[1.5, 2.5, 4.0],
            tp_weights=[0.40, 0.35, 0.25],
            risk_per_trade_pct=s.risk_model.risk_per_trade_pct or 1.0,
            sizing_mode=s.risk_model.sizing_mode,
            fixed_risk_usd=s.risk_model.fixed_risk_usd,
            move_sl_to_be_at_r=1.0,
            trailing_stop_mode="SWING_TRAIL",
            trailing_stop_value=1.8,
            daily_max_loss_r=3.0,
            max_bars_in_trade=48,  # 8 days on 4H
        )
        rationale.append(
            f"Auto-filled 4H Swing profile ({archetype}): Swing Structure SL (1.8x), 1.5/2.5/4.0R ladder, Swing Trail, BE @ 1.0R, 3-bar cooldown, 48-bar (8d) max hold, {rec_days}d backtest window."
        )
    elif archetype in ("SCALP_5M_15M", "SCALP_REVERSAL"):
        s.htf_timeframe = "1h" if tf in ("5m", "15m") else "15m"
        s.entry_order_type = "MARKET_NEXT_OPEN" if not uses_retest else "LIMIT_PULLBACK_EMA"
        s.sequence_window_bars = 16 if s.trigger_logic == "SEQUENCE" else s.sequence_window_bars
        s.cooldown_bars = 4
        s.risk_model = RiskModelSpec(
            stop_loss_type="ATR_MULTIPLE",
            stop_loss_value=1.25,
            take_profit_rr=[1.2, 2.0, 3.0],
            tp_weights=[0.45, 0.35, 0.20],
            risk_per_trade_pct=min(s.risk_model.risk_per_trade_pct or 0.75, 1.0),
            sizing_mode=s.risk_model.sizing_mode,
            fixed_risk_usd=s.risk_model.fixed_risk_usd,
            move_sl_to_be_at_r=0.8,
            trailing_stop_mode="ATR_TRAIL",
            trailing_stop_value=1.3,
            daily_max_loss_r=2.5,
            max_bars_in_trade=48,
        )
        rationale.append(
            f"Auto-filled {tf} Scalp profile ({archetype}): tight 1.25x ATR SL, 1.2/2.0/3.0R fast scale-out, ATR Trail, 2.5R daily cap, {rec_days}d window."
        )
    elif archetype in ("POSITION_1D_TREND", "POSITION_1D_REVERSAL"):
        s.htf_timeframe = "1d"
        s.entry_order_type = "STOP_BREAKOUT" if uses_breakout else "MARKET_NEXT_OPEN"
        s.sequence_window_bars = 10 if s.trigger_logic == "SEQUENCE" else s.sequence_window_bars
        s.cooldown_bars = 2
        s.risk_model = RiskModelSpec(
            stop_loss_type="ATR_MULTIPLE",
            stop_loss_value=2.2,
            take_profit_rr=[2.0, 3.5, 5.5],
            tp_weights=[0.35, 0.35, 0.30],
            risk_per_trade_pct=s.risk_model.risk_per_trade_pct or 1.0,
            sizing_mode=s.risk_model.sizing_mode,
            fixed_risk_usd=s.risk_model.fixed_risk_usd,
            move_sl_to_be_at_r=1.2,
            trailing_stop_mode="SWING_TRAIL",
            trailing_stop_value=2.0,
            daily_max_loss_r=None,
            max_bars_in_trade=60,  # 60 days on 1D
        )
        rationale.append(
            f"Auto-filled 1D Position profile ({archetype}): wide 2.2x ATR SL, 2.0/3.5/5.5R runner ladder, Swing Trail, {rec_days}d window."
        )
    else:
        # Intraday 30m / 1h
        s.htf_timeframe = "4h"
        s.entry_order_type = "MARKET_NEXT_OPEN"
        s.sequence_window_bars = 14 if s.trigger_logic == "SEQUENCE" else s.sequence_window_bars
        s.cooldown_bars = 5 if archetype == "INTRADAY_REVERSAL" else 6
        s.risk_model = RiskModelSpec(
            stop_loss_type="SWING_STRUCTURE",
            stop_loss_value=1.5,
            take_profit_rr=[1.5, 2.5, 3.5],
            tp_weights=[0.40, 0.35, 0.25],
            risk_per_trade_pct=s.risk_model.risk_per_trade_pct or 1.0,
            sizing_mode=s.risk_model.sizing_mode,
            fixed_risk_usd=s.risk_model.fixed_risk_usd,
            move_sl_to_be_at_r=1.0,
            trailing_stop_mode="EMA_TRAIL",
            trailing_stop_value=1.5,
            daily_max_loss_r=3.0,
            max_bars_in_trade=96 if tf == "30m" else 72,
        )
        rationale.append(
            f"Auto-filled {tf}/4h Intraday profile ({archetype}): Swing Structure SL (1.5x), 1.5/2.5/3.5R ladder, EMA Trail, 3R daily cap, {rec_days}d window."
        )

    s.auto_fill_rationale = rationale
    return s, rec_days, rationale


def deterministic_compile_nl(prompt: str, default_symbol: str = "BTCUSDT") -> tuple[StrategySpec, list[str]]:
    """Parse plain-English trading rules into an auditable deterministic StrategySpec (v3)."""
    text = prompt.lower().strip()
    notes: list[str] = []

    # 1. Detect Reversal / Market-Structure / Bidirectional Intent
    is_reversal = any(
        w in text
        for w in (
            "reversal",
            "reverse",
            "choch",
            "change of character",
            "opposite side",
            "market structure",
            "bos",
            "msb",
            "shift in structure",
            "structure break",
            "flip",
        )
    )
    mentions_long = bool(re.search(r"\b(long|bullish|buy|above ema|close above|uptrend)\b", text))
    mentions_short = bool(re.search(r"\b(short|bearish|sell|below ema|close below|breakdown|downtrend)\b", text))
    mentions_both = any(
        w in text
        for w in (
            "both",
            "bidirectional",
            "either direction",
            "long or short",
            "long and short",
            "any direction",
            "regardless of direction",
            "opposite side",
        )
    )

    if mentions_both or (mentions_long and mentions_short) or (is_reversal and not mentions_long and not mentions_short):
        direction = "BOTH"
        notes.append("Detected bidirectional intent (LONG + SHORT reversals/setups) -> direction=BOTH.")
    elif mentions_short and not mentions_long:
        direction = "SHORT"
    else:
        direction = "LONG"

    # 2. Symbols
    symbols: list[str] = []
    for sym in (
        "BTCUSDT",
        "ETHUSDT",
        "SOLUSDT",
        "BNBUSDT",
        "XRPUSDT",
        "AVAXUSDT",
        "DOGEUSDT",
        "LINKUSDT",
        "SUIUSDT",
        "ADAUSDT",
        "NEARUSDT",
    ):
        base = sym.replace("USDT", "").lower()
        if sym.lower() in text or re.search(rf"\b{base}\b", text):
            symbols.append(sym)
    if not symbols:
        symbols = [default_symbol.upper()]

    # 3. Timeframes — NEVER overwrite user's explicit execution timeframe!
    found_tfs: list[str] = []
    for m in re.finditer(r"\b(1m|5m|15m|30m|1h|2h|4h|1d|daily|4\s*hour|1\s*hour)\b", text):
        raw = m.group(1).replace(" ", "")
        tf = "1d" if raw == "daily" else ("4h" if raw == "4hour" else ("1h" if raw == "1hour" else raw))
        if tf in VALID_TFS and tf not in found_tfs:
            found_tfs.append(tf)

    found_tfs.sort(key=lambda t: TF_ORDER.index(t))
    if len(found_tfs) >= 2:
        exec_tf: Timeframe = found_tfs[0]  # type: ignore[assignment]
        htf_tf: Timeframe = found_tfs[-1]  # type: ignore[assignment]
        notes.append(f"Resolved multi-timeframe pair: Execution={exec_tf}, HTF Context={htf_tf}.")
    elif len(found_tfs) == 1:
        only = found_tfs[0]
        # Respect the single stated timeframe verbatim as the execution timeframe!
        # Only demote 4h to 30m if prompt explicitly says "intraday ... with a 4h close"
        if only == "4h" and "intraday" in text and "4h close" in text and not is_reversal:
            exec_tf = "30m"
            htf_tf = "4h"
        else:
            exec_tf = only  # type: ignore[assignment]
            htf_tf = HTF_STEP_UP[only]
        notes.append(f"Preserved explicit {exec_tf} execution timeframe (HTF context={htf_tf}).")
    else:
        if "swing" in text:
            exec_tf, htf_tf = "4h", "1d"
        elif "scalp" in text:
            exec_tf, htf_tf = "15m", "1h"
        else:
            exec_tf, htf_tf = "30m", "4h"

    # 4. EMA spans
    fast_ema, slow_ema = 12, 21
    ema_pair = re.search(r"(\d{1,3})\s*[/\-&]\s*(\d{1,3})\s*ema", text)
    if not ema_pair:
        ema_pair = re.search(r"ema\s*(\d{1,3})\s*[/\-&]\s*(\d{1,3})", text)
    if ema_pair:
        a, b = int(ema_pair.group(1)), int(ema_pair.group(2))
        fast_ema, slow_ema = min(a, b), max(a, b)

    # 5. Detect Sequential Multi-Stage Pattern (e.g., "once X, then Y, and retesting Z")
    has_sweep_or_key = any(w in text for w in ("sweep", "swept", "liquidity", "key level", "support", "resistance", "level is reached"))
    has_msb = any(w in text for w in ("market structure", "opposite side", "choch", "bos", "msb", "structure break", "breaking opposite"))
    has_retest = any(w in text for w in ("retest", "retesting", "pullback", "pull back", "tap", "tapping"))
    has_seq_words = any(w in text for w in ("once ", " then ", "after ", "followed by", "->"))

    is_sequential_reversal = (is_reversal and (has_msb or has_sweep_or_key) and (has_retest or has_msb)) or (
        has_seq_words and sum([has_sweep_or_key, has_msb, has_retest]) >= 2
    )

    trend_filters: list[IndicatorCondition] = []
    entry_triggers: list[IndicatorCondition] = []
    trigger_logic: str = "AND"
    seq_window = 12

    if is_sequential_reversal:
        trigger_logic = "SEQUENCE"
        seq_window = 12 if exec_tf in ("4h", "2h") else (16 if exec_tf in ("15m", "30m") else 10)
        notes.append(
            f"Compiled as Causal Multi-Stage SEQUENCE state machine ({seq_window}-bar stage window) so stages trigger sequentially instead of starving on single-bar AND."
        )

        # Stage 1: Key-level reach / liquidity sweep
        if has_sweep_or_key:
            if "key level" in text or "reached" in text or "support" in text or "resistance" in text:
                entry_triggers.append(
                    IndicatorCondition(
                        kind="KEY_LEVEL_TOUCH",
                        timeframe=exec_tf,
                        params={"lookback": 18, "tolerance_atr": 0.65},
                    )
                )
                notes.append(f"Stage 1 ({exec_tf}): Causal Key-Level Touch / Liquidity Sweep zone detector.")
            else:
                entry_triggers.append(
                    IndicatorCondition(
                        kind="LIQUIDITY_SWEEP_RECLAIM",
                        timeframe=exec_tf,
                        params={"lookback": 18},
                    )
                )
                notes.append(f"Stage 1 ({exec_tf}): Causal 18-bar Liquidity Sweep & Reclaim.")

        # Stage 2: Market Structure Break (CHoCH / BOS)
        if has_msb or is_reversal:
            entry_triggers.append(
                IndicatorCondition(
                    kind="MARKET_STRUCTURE_BREAK",
                    timeframe=exec_tf,
                    params={"pivot_window": 2, "lookback": 16},
                )
            )
            notes.append(f"Stage 2 ({exec_tf}): Causal Opposite-Side Market Structure Break (CHoCH/BOS).")

        # Stage 3: EMA Retest / FVG fill
        if has_retest or "ema" in text:
            entry_triggers.append(
                IndicatorCondition(
                    kind="EMA_ZONE_RETEST",
                    timeframe=exec_tf,
                    params={"fast": fast_ema, "slow": slow_ema, "tolerance_pct": 0.005},
                )
            )
            notes.append(f"Stage 3 ({exec_tf}): Causal {fast_ema}/{slow_ema} EMA Ribbon Zone Retest entry.")
        elif "fvg" in text or "fair value" in text or "imbalance" in text:
            entry_triggers.append(
                IndicatorCondition(
                    kind="FVG_IMBALANCE_FILL",
                    timeframe=exec_tf,
                    params={"max_age_bars": 24},
                )
            )
            notes.append(f"Stage 3 ({exec_tf}): Causal Fair Value Gap (FVG) mitigation retest.")
    else:
        # Classic Trend / Continuation / Breakout Compilation
        if "ema" in text or ("trend" in text and "supertrend" not in text):
            notes.append(f"Compiled causal EMA stack: {fast_ema}/{slow_ema} EMA on {exec_tf}.")
            if direction == "SHORT":
                trend_filters.append(IndicatorCondition(kind="PRICE_BELOW_EMA_STACK", timeframe=exec_tf, params={"fast": fast_ema, "slow": slow_ema}))
                trend_filters.append(IndicatorCondition(kind="EMA_FAST_BELOW_SLOW", timeframe=exec_tf, params={"fast": fast_ema, "slow": slow_ema}))
            else:
                # For BOTH, dsl.py automatically mirrors PRICE_ABOVE_EMA_STACK & EMA_FAST_ABOVE_SLOW on the SHORT pass
                trend_filters.append(IndicatorCondition(kind="PRICE_ABOVE_EMA_STACK", timeframe=exec_tf, params={"fast": fast_ema, "slow": slow_ema}))
                trend_filters.append(IndicatorCondition(kind="EMA_FAST_ABOVE_SLOW", timeframe=exec_tf, params={"fast": fast_ema, "slow": slow_ema}))

        if "sweep" in text or "liquidity" in text:
            entry_triggers.append(IndicatorCondition(kind="LIQUIDITY_SWEEP_RECLAIM", timeframe=exec_tf, params={"lookback": 18}))
            notes.append(f"Added causal 18-bar Liquidity Sweep & Reclaim trigger on {exec_tf}.")

        if "fvg" in text or "fair value" in text or "imbalance" in text:
            entry_triggers.append(IndicatorCondition(kind="FVG_IMBALANCE_FILL", timeframe=exec_tf, params={"max_age_bars": 24}))
            notes.append(f"Added causal 3-candle Fair Value Gap (FVG) mitigation trigger on {exec_tf}.")

        if "bollinger" in text or "squeeze" in text:
            entry_triggers.append(IndicatorCondition(kind="BOLLINGER_SQUEEZE_BREAKOUT", timeframe=exec_tf, params={"period": 20, "std_mult": 2.0, "max_bandwidth_pct": 6.0}))
            notes.append("Added Bollinger Squeeze Breakout trigger.")

        if any(k in text for k in ("key level", "resistance", "support", "close above", "close below", "breakout", "breakdown", "4h close", "htf")):
            if direction == "SHORT":
                entry_triggers.append(IndicatorCondition(kind="HTF_CLOSE_BELOW_KEY_LEVEL", timeframe=htf_tf, params={"lookback": 20}))
                notes.append(f"Compiled causal {htf_tf} close below confirmed swing key support (zero lookahead).")
            else:
                entry_triggers.append(IndicatorCondition(kind="HTF_CLOSE_ABOVE_KEY_LEVEL", timeframe=htf_tf, params={"lookback": 20}))
                notes.append(f"Compiled causal {htf_tf} close above confirmed swing key resistance (zero lookahead).")

        if "pullback" in text or "retest" in text:
            entry_triggers.append(IndicatorCondition(kind="PULLBACK_TO_EMA", timeframe=exec_tf, params={"fast": fast_ema, "slow": slow_ema}))
            notes.append(f"Added {exec_tf} pullback-to-{fast_ema}/{slow_ema} EMA reclaim trigger.")
        elif "continuation" in text or not entry_triggers:
            entry_triggers.append(IndicatorCondition(kind="CONTINUATION_BREAKOUT", timeframe=exec_tf, params={"lookback": 6}))
            notes.append(f"Added {exec_tf} continuation structure trigger.")

        if " or " in text and len(entry_triggers) >= 2:
            trigger_logic = "OR"
            notes.append("Detected disjunctive trigger logic ('or') -> trigger_logic=OR.")

    # 6. Universal Regime / Environmental Filters (applicable to both Sequential Reversals & Trend systems)
    if "vwap" in text:
        side = "ALIGNED" if direction == "BOTH" else ("BELOW" if (direction == "SHORT" or "below vwap" in text) else "ABOVE")
        trend_filters.append(IndicatorCondition(kind="PRICE_VS_VWAP", timeframe=exec_tf, params={"side": side}))
        notes.append(f"Added causal daily UTC VWAP filter ({side}).")

    if "adx" in text:
        adx_m = re.search(r"adx[^0-9]{0,10}(\d{1,2})", text)
        min_adx = float(adx_m.group(1)) if adx_m else 20.0
        trend_filters.append(IndicatorCondition(kind="ADX_TREND_STRENGTH", timeframe=exec_tf, params={"period": 14, "min_adx": min_adx}))
        notes.append(f"Added Wilder ADX >= {min_adx:.0f} trend strength gate.")

    if "supertrend" in text:
        trend_filters.append(IndicatorCondition(kind="SUPERTREND_ALIGNED", timeframe=exec_tf, params={"period": 10, "multiplier": 3.0}))
        notes.append("Added causal Supertrend(10, 3.0) direction filter.")

    if "macd" in text:
        entry_triggers.append(IndicatorCondition(kind="MACD_HISTOGRAM_BIAS", timeframe=exec_tf, params={"fast": 12, "slow": 26, "signal": 9}))
        notes.append("Added MACD histogram momentum trigger.")

    if any(w in text for w in ("london", "ny session", "new york", "session")):
        trend_filters.append(IndicatorCondition(kind="SESSION_UTC_WINDOW", timeframe=exec_tf, params={"start_hour": 7, "end_hour": 21}))
        notes.append("Restricted entries to London/NY UTC liquidity window (07:00-21:00 UTC).")

    if any(w in text for w in ("avoid news", "no news", "red folder", "forexfactory", "blackout")):
        trend_filters.append(IndicatorCondition(kind="AVOID_RED_FOLDER_NEWS", timeframe=exec_tf, params={"buffer_minutes": 60}))
        notes.append("Enabled ForexFactory Red-Folder News Blackout (+/- 60m).")

    if "rsi" in text:
        nums = [int(x) for x in re.findall(r"rsi[^0-9]{0,12}(\d{1,2})", text)]
        rmin = nums[0] if nums else (45 if direction != "SHORT" else 25)
        rmax = nums[1] if len(nums) > 1 else (72 if direction != "SHORT" else 55)
        trend_filters.append(IndicatorCondition(kind="RSI_RANGE", timeframe=exec_tf, params={"min": min(rmin, rmax), "max": max(rmin, rmax)}))

    if "volume" in text:
        trend_filters.append(IndicatorCondition(kind="VOLUME_SPIKE", timeframe=exec_tf, params={"multiplier": 1.35}))

    # 7. Assemble base spec, run Smart Execution Auto-Fill, then apply any explicit user overrides (risk %, limit, trail, atr)
    short_id = f"custom_{uuid.uuid4().hex[:8]}"
    dir_label = "Bidirectional" if direction == "BOTH" else ("Long" if direction == "LONG" else "Short")
    style_label = "Reversal Sequence" if trigger_logic == "SEQUENCE" else ("Continuation" if direction != "SHORT" else "Breakdown")
    name = f"{symbols[0]} {exec_tf.upper()}/{htf_tf.upper()} {fast_ema}/{slow_ema} EMA {dir_label} {style_label}"

    base_spec = StrategySpec(
        strategy_id=short_id,
        name=name,
        description=f"Compiled from natural language: {prompt.strip()}",
        natural_language_prompt=prompt.strip(),
        direction=direction,  # type: ignore[arg-type]
        symbols=symbols,
        execution_timeframe=exec_tf,
        htf_timeframe=htf_tf,
        trigger_logic=trigger_logic,  # type: ignore[arg-type]
        sequence_window_bars=seq_window,
        trend_filters=trend_filters,
        entry_triggers=entry_triggers,
    )

    spec, rec_days, af_notes = autofill_execution_criteria(base_spec)
    notes.extend(af_notes)

    # Apply explicit user execution overrides if mentioned in prompt
    explicit_entry = False
    explicit_tp = False
    if "fvg" in text and ("limit" in text or "fill" in text or "retest" in text):
        spec.entry_order_type = "LIMIT_FVG_RETEST"
        explicit_entry = True
        notes.append("Execution override: Maker Limit fill on Fair Value Gap (FVG 50%) retest.")
    elif "limit" in text and ("swing" in text or "structure" in text or "retest" in text):
        spec.entry_order_type = "LIMIT_SWING_RETEST"
        explicit_entry = True
        notes.append("Execution override: Maker Limit fill on Swing/Structure retest.")
    elif "limit" in text:
        spec.entry_order_type = "LIMIT_PULLBACK_EMA" if "ema" in text else "LIMIT_ATR_OFFSET"
        explicit_entry = True
        notes.append(f"User override: {spec.entry_order_type} entry execution.")
    elif "stop entry" in text or "stop breakout" in text:
        spec.entry_order_type = "STOP_BREAKOUT"
        explicit_entry = True
    elif "market order" in text or "market next" in text:
        spec.entry_order_type = "MARKET_NEXT_OPEN"
        explicit_entry = True

    if "swing" in text and ("stop" in text or "sl" in text or "level" in text):
        spec.risk_model.stop_loss_type = "RELEVANT_SWING_LEVEL"
        notes.append("Stop Loss anchored at strategy-relevant Swing Level.")
    elif "atr stop" in text or "atr sl" in text:
        spec.risk_model.stop_loss_type = "ATR_MULTIPLE"

    if "1r" in text or "fee" in text or "exact" in text:
        spec.risk_model.exact_1r_fee_inclusive = True
        notes.append("Exact 1.00R Fee-Inclusive Stop Sizing enabled (caps full stop-outs at -1.00R including fees & slippage).")

    # Parse explicit decimal TP ladder e.g. "tp 1.2, 2.5, 4.0" or "targets 1.5, 3.0"
    tp_match = re.search(r"(?:tp|targets?|ladder)\s*[:=]?\s*(\d+(?:\.\d+)?(?:\s*[rR])?(?:\s*[,/]\s*\d+(?:\.\d+)?(?:\s*[rR])?)+)", text)
    if tp_match:
        raw_nums = re.findall(r"\d+(?:\.\d+)?", tp_match.group(1))
        parsed_tps = sorted({round(float(x), 2) for x in raw_nums if 0.3 <= float(x) <= 25.0})[:4]
        if parsed_tps:
            w = [round(1.0 / len(parsed_tps), 2) for _ in parsed_tps]
            w[-1] = round(1.0 - sum(w[:-1]), 2)
            spec.risk_model.take_profit_rr = parsed_tps
            spec.risk_model.tp_weights = w
            explicit_tp = True
            notes.append(f"Parsed custom TP ladder: {parsed_tps}R.")

    if "no trail" in text:
        spec.risk_model.trailing_stop_mode = "NONE"
    elif "ema trail" in text:
        spec.risk_model.trailing_stop_mode = "EMA_TRAIL"
    elif "swing trail" in text:
        spec.risk_model.trailing_stop_mode = "SWING_TRAIL"
    elif "atr trail" in text:
        spec.risk_model.trailing_stop_mode = "ATR_TRAIL"

    rp_match = re.search(r"(\d(?:\.\d)?)\s*%\s*risk", text)
    if rp_match:
        spec.risk_model.risk_per_trade_pct = max(0.25, min(5.0, float(rp_match.group(1))))

    spec.vault_meta.tags = list(
        dict.fromkeys([*spec.vault_meta.tags, *(["EXPLICIT_ENTRY"] if explicit_entry else []), *(["EXPLICIT_TP"] if explicit_tp else [])])
    )
    return spec, notes


async def compile_natural_language_strategy(
    prompt: str,
    router: MeshGPURouter | None = None,
    default_symbol: str = "BTCUSDT",
    lakehouse: Any | None = None,
) -> dict[str, Any]:
    """Compile natural-language strategy description into an auditable StrategySpec + live +EV optimization."""
    text_low = prompt.lower().strip()
    det_spec, notes = deterministic_compile_nl(prompt, default_symbol=default_symbol)
    compiler_used = "deterministic_ast_parser_v4"
    sym = det_spec.symbols[0] if det_spec.symbols else default_symbol.upper()

    asks_for_ev_discovery = any(
        kw in text_low
        for kw in ("positive ev", "good ev", "high ev", "high win rate", "good win rate", "profitable system", "best system")
    )

    if lakehouse is not None and asks_for_ev_discovery:
        from app.strategy.positive_ev_finder import evaluate_and_rank_ev_templates

        explicit_tf = det_spec.execution_timeframe if re.search(r"\b(5m|15m|30m|1h|2h|4h|1d)\b", text_low) else None
        ranked = await evaluate_and_rank_ev_templates(lakehouse, symbol=sym, preferred_timeframe=explicit_tf)
        if ranked:
            top = ranked[0]
            best_spec: StrategySpec = top["strategy"]
            best_spec.natural_language_prompt = prompt.strip()
            notes.insert(
                0,
                f"Empirically selected top +EV system on {sym} ({top['window_days']}d): EV {top['expected_value_r']:+.3f}R | "
                f"Win Rate {top['win_rate_pct']}% | PF {top['profit_factor']} across {top['total_trades']} trades.",
            )
            return {
                "strategy": best_spec,
                "recommended_days": top["window_days"],
                "compiler_used": "empirical_positive_ev_ranker_v4",
                "audit_notes": notes,
                "verified_preview": {k: v for k, v in top.items() if k != "strategy"},
            }

    if router is not None and router.config.mode != "deterministic_only":
        sys_prompt = (
            "You are a quantitative strategy compiler. Convert the user's trading rule into strict JSON "
            "matching these exact keys: name, direction ('LONG'|'SHORT'|'BOTH'), symbols (list), "
            "execution_timeframe ('5m'|'15m'|'30m'|'1h'|'4h'|'1d'), htf_timeframe, "
            "trigger_logic ('AND'|'OR'|'SEQUENCE'), sequence_window_bars (int 4-30), "
            "trend_filters ([{kind, timeframe, params}]), entry_triggers ([{kind, timeframe, params}]). "
            "Valid kinds: PRICE_ABOVE_EMA_STACK, PRICE_BELOW_EMA_STACK, EMA_FAST_ABOVE_SLOW, "
            "EMA_FAST_BELOW_SLOW, HTF_CLOSE_ABOVE_KEY_LEVEL, HTF_CLOSE_BELOW_KEY_LEVEL, "
            "RSI_RANGE, VOLUME_SPIKE, PULLBACK_TO_EMA, CONTINUATION_BREAKOUT, PRICE_VS_VWAP, "
            "ADX_TREND_STRENGTH, SUPERTREND_ALIGNED, LIQUIDITY_SWEEP_RECLAIM, FVG_IMBALANCE_FILL, "
            "BOLLINGER_SQUEEZE_BREAKOUT, MACD_HISTOGRAM_BIAS, ATR_VOLATILITY_BAND, SESSION_UTC_WINDOW, "
            "AVOID_RED_FOLDER_NEWS, KEY_LEVEL_TOUCH, MARKET_STRUCTURE_BREAK, EMA_ZONE_RETEST. "
            "For multi-step reversals (sweep -> structure break -> EMA retest), ALWAYS use trigger_logic='SEQUENCE' "
            "and direction='BOTH' unless user explicitly restricts to Long or Short. Return ONLY valid JSON."
        )
        llm_res = await router.complete(
            sys_prompt,
            [{"role": "user", "content": f"Compile this strategy (default symbol {default_symbol}): {prompt}"}],
            temperature=0.0,
        )
        if llm_res.content:
            try:
                raw_json = llm_res.content
                match = re.search(r"\{.*\}", raw_json, re.DOTALL)
                if match:
                    parsed = json.loads(match.group(0))
                    merged = det_spec.model_dump()
                    for key in (
                        "name",
                        "direction",
                        "symbols",
                        "execution_timeframe",
                        "htf_timeframe",
                        "trigger_logic",
                        "sequence_window_bars",
                        "trend_filters",
                        "entry_triggers",
                    ):
                        if key in parsed and parsed[key] is not None:
                            merged[key] = parsed[key]
                    det_spec = StrategySpec.model_validate(merged)
                    det_spec, _, _ = autofill_execution_criteria(det_spec)
                    compiler_used = f"{llm_res.provider}:{llm_res.model}"
                    notes.append(f"Refined via {compiler_used} and schema-validated.")
            except Exception:
                notes.append("LLM JSON failed strict schema validation; retained deterministic AST v4 compiler output.")

    verified_preview: dict[str, Any] | None = None
    if lakehouse is not None and "EXPLICIT_ENTRY" not in det_spec.vault_meta.tags and "EXPLICIT_TP" not in det_spec.vault_meta.tags:
        from app.strategy.positive_ev_finder import optimize_spec_for_positive_ev

        opt_spec, metrics = await optimize_spec_for_positive_ev(lakehouse, det_spec, symbol=sym)
        if metrics is not None:
            det_spec = opt_spec
            verified_preview = metrics
            notes.append(
                f"Execution auto-calibrated on {sym} ({metrics['window_days']}d): {det_spec.entry_order_type} + Exact 1.00R Swing SL -> "
                f"EV {metrics['expected_value_r']:+.3f}R ({metrics['win_rate_pct']}% WR, PF {metrics['profit_factor']}, {metrics['total_trades']} trades)."
            )

    rec_days = recommended_window_days(det_spec.execution_timeframe)
    return {
        "strategy": det_spec,
        "recommended_days": rec_days,
        "compiler_used": compiler_used,
        "audit_notes": notes,
        "verified_preview": verified_preview,
    }
