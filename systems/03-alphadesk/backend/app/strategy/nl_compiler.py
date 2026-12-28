"""Natural-Language to Deterministic StrategySpec AST Compiler (v2).

Recognizes classic EMA/HTF rules plus institutional v2 criteria:
VWAP, ADX, Supertrend, Liquidity Sweeps, FVG, Bollinger Squeeze, MACD,
UTC Session Windows, Red-Folder News Blackouts, Limit/Stop entries, and Trailing Stops.
"""

from __future__ import annotations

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


def deterministic_compile_nl(prompt: str, default_symbol: str = "BTCUSDT") -> tuple[StrategySpec, list[str]]:
    """Parse plain-English trading rules into an auditable deterministic StrategySpec."""
    text = prompt.lower()
    notes: list[str] = []

    # 1. Direction
    is_short = any(w in text for w in ("short", "bearish", "below ema", "breakdown", "below key", "downtrend"))
    direction = "SHORT" if is_short and "long" not in text else "LONG"

    # 2. Symbols
    symbols: list[str] = []
    for sym in ("BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "AVAXUSDT", "DOGEUSDT", "LINKUSDT", "SUIUSDT"):
        base = sym.replace("USDT", "").lower()
        if sym.lower() in text or re.search(rf"\b{base}\b", text):
            symbols.append(sym)
    if not symbols:
        symbols = [default_symbol.upper()]

    # 3. Timeframes mentioned
    found_tfs: list[str] = []
    for m in re.finditer(r"\b(1m|5m|15m|30m|1h|2h|4h|1d|daily)\b", text):
        tf = "1d" if m.group(1) == "daily" else m.group(1)
        if tf in VALID_TFS and tf not in found_tfs:
            found_tfs.append(tf)

    found_tfs.sort(key=lambda t: TF_ORDER.index(t))
    if len(found_tfs) >= 2:
        exec_tf: Timeframe = found_tfs[0]  # type: ignore[assignment]
        htf_tf: Timeframe = found_tfs[-1]  # type: ignore[assignment]
    elif len(found_tfs) == 1:
        only = found_tfs[0]
        if only in ("4h", "1d"):
            exec_tf = "30m"
            htf_tf = only  # type: ignore[assignment]
        else:
            exec_tf = only  # type: ignore[assignment]
            htf_tf = "4h" if TF_ORDER.index(only) < TF_ORDER.index("4h") else "1d"
    else:
        exec_tf = "30m"
        htf_tf = "4h"

    # 4. EMA spans
    fast_ema, slow_ema = 12, 21
    ema_pair = re.search(r"(\d{1,3})\s*[/\-&]\s*(\d{1,3})\s*ema", text)
    if not ema_pair:
        ema_pair = re.search(r"ema\s*(\d{1,3})\s*[/\-&]\s*(\d{1,3})", text)
    if ema_pair:
        a, b = int(ema_pair.group(1)), int(ema_pair.group(2))
        fast_ema, slow_ema = min(a, b), max(a, b)
        notes.append(f"Compiled causal EMA stack: {fast_ema}/{slow_ema} EMA on {exec_tf}.")

    trend_filters: list[IndicatorCondition] = []
    entry_triggers: list[IndicatorCondition] = []

    if "ema" in text or ("trend" in text and "supertrend" not in text):
        if direction == "LONG":
            trend_filters.append(IndicatorCondition(kind="PRICE_ABOVE_EMA_STACK", timeframe=exec_tf, params={"fast": fast_ema, "slow": slow_ema}))
            trend_filters.append(IndicatorCondition(kind="EMA_FAST_ABOVE_SLOW", timeframe=exec_tf, params={"fast": fast_ema, "slow": slow_ema}))
        else:
            trend_filters.append(IndicatorCondition(kind="PRICE_BELOW_EMA_STACK", timeframe=exec_tf, params={"fast": fast_ema, "slow": slow_ema}))
            trend_filters.append(IndicatorCondition(kind="EMA_FAST_BELOW_SLOW", timeframe=exec_tf, params={"fast": fast_ema, "slow": slow_ema}))

    # 5. Institutional v2 Criteria
    if "vwap" in text:
        side = "BELOW" if (direction == "SHORT" or "below vwap" in text) else "ABOVE"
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

    if "sweep" in text or "liquidity" in text:
        entry_triggers.append(IndicatorCondition(kind="LIQUIDITY_SWEEP_RECLAIM", timeframe=exec_tf, params={"lookback": 20}))
        notes.append("Added causal 20-bar Liquidity Sweep & Reclaim trigger.")

    if "fvg" in text or "fair value" in text or "imbalance" in text:
        entry_triggers.append(IndicatorCondition(kind="FVG_IMBALANCE_FILL", timeframe=exec_tf, params={"max_age_bars": 24}))
        notes.append("Added causal 3-candle Fair Value Gap (FVG) mitigation trigger.")

    if "bollinger" in text or "squeeze" in text:
        entry_triggers.append(IndicatorCondition(kind="BOLLINGER_SQUEEZE_BREAKOUT", timeframe=exec_tf, params={"period": 20, "std_mult": 2.0, "max_bandwidth_pct": 6.0}))
        notes.append("Added Bollinger Squeeze Breakout trigger.")

    if any(w in text for w in ("london", "ny session", "new york", "session")):
        trend_filters.append(IndicatorCondition(kind="SESSION_UTC_WINDOW", timeframe=exec_tf, params={"start_hour": 7, "end_hour": 21}))
        notes.append("Restricted entries to London/NY UTC liquidity window (07:00-21:00 UTC).")

    if any(w in text for w in ("avoid news", "no news", "red folder", "forexfactory", "blackout")):
        trend_filters.append(IndicatorCondition(kind="AVOID_RED_FOLDER_NEWS", timeframe=exec_tf, params={"buffer_minutes": 60}))
        notes.append("Enabled ForexFactory Red-Folder News Blackout (+/- 60m).")

    # 6. HTF Key-Level Close trigger
    if any(k in text for k in ("key level", "resistance", "support", "close above", "close below", "breakout", "breakdown", "4h close", "htf")):
        if direction == "LONG":
            entry_triggers.append(IndicatorCondition(kind="HTF_CLOSE_ABOVE_KEY_LEVEL", timeframe=htf_tf, params={"lookback": 20}))
            notes.append(f"Compiled causal {htf_tf} close above confirmed swing key resistance (zero lookahead).")
        else:
            entry_triggers.append(IndicatorCondition(kind="HTF_CLOSE_BELOW_KEY_LEVEL", timeframe=htf_tf, params={"lookback": 20}))
            notes.append(f"Compiled causal {htf_tf} close below confirmed swing key support (zero lookahead).")

    if "pullback" in text or "retest" in text:
        entry_triggers.append(IndicatorCondition(kind="PULLBACK_TO_EMA", timeframe=exec_tf, params={"fast": fast_ema, "slow": slow_ema}))
        notes.append(f"Added {exec_tf} pullback-to-{fast_ema} EMA reclaim trigger.")
    elif "continuation" in text or not entry_triggers:
        entry_triggers.append(IndicatorCondition(kind="CONTINUATION_BREAKOUT", timeframe=exec_tf, params={"lookback": 6}))
        notes.append(f"Added {exec_tf} continuation structure trigger.")

    if "rsi" in text:
        nums = [int(x) for x in re.findall(r"rsi[^0-9]{0,12}(\d{1,2})", text)]
        rmin = nums[0] if nums else (45 if direction == "LONG" else 25)
        rmax = nums[1] if len(nums) > 1 else (72 if direction == "LONG" else 55)
        trend_filters.append(IndicatorCondition(kind="RSI_RANGE", timeframe=exec_tf, params={"min": min(rmin, rmax), "max": max(rmin, rmax)}))

    if "volume" in text:
        entry_triggers.append(IndicatorCondition(kind="VOLUME_SPIKE", timeframe=exec_tf, params={"multiplier": 1.35}))

    # 7. Order type & Risk model extraction
    entry_order_type = "MARKET_NEXT_OPEN"
    if "limit" in text:
        entry_order_type = "LIMIT_PULLBACK_EMA" if "ema" in text else "LIMIT_ATR_OFFSET"
        notes.append(f"Configured {entry_order_type} entry execution.")
    elif "stop entry" in text or "stop breakout" in text:
        entry_order_type = "STOP_BREAKOUT"

    trail_mode = "NONE"
    if "trail" in text:
        trail_mode = "EMA_TRAIL" if "ema trail" in text else ("SWING_TRAIL" if "swing trail" in text else "ATR_TRAIL")
        notes.append(f"Enabled dynamic {trail_mode} runner protection.")

    risk_pct = 1.0
    rp_match = re.search(r"(\d(?:\.\d)?)\s*%\s*risk", text)
    if rp_match:
        risk_pct = max(0.25, min(5.0, float(rp_match.group(1))))

    sl_type = "ATR_MULTIPLE" if "atr" in text else "SWING_STRUCTURE"

    short_id = f"custom_{uuid.uuid4().hex[:8]}"
    title_prefix = f"{symbols[0]} {exec_tf}/{htf_tf} {fast_ema}/{slow_ema} EMA"
    title_suffix = "Continuation Long" if direction == "LONG" else "Breakdown Short"

    spec = StrategySpec(
        strategy_id=short_id,
        name=f"{title_prefix} {title_suffix}",
        description=f"Compiled from natural language: {prompt.strip()}",
        natural_language_prompt=prompt.strip(),
        direction=direction,
        symbols=symbols,
        execution_timeframe=exec_tf,
        htf_timeframe=htf_tf,
        entry_order_type=entry_order_type,  # type: ignore[arg-type]
        trend_filters=trend_filters,
        entry_triggers=entry_triggers,
        risk_model=RiskModelSpec(
            stop_loss_type=sl_type,
            stop_loss_value=1.5,
            take_profit_rr=[1.5, 2.5, 3.5],
            tp_weights=[0.4, 0.35, 0.25],
            risk_per_trade_pct=risk_pct,
            move_sl_to_be_at_r=1.0,
            trailing_stop_mode=trail_mode,  # type: ignore[arg-type]
        ),
    )
    return spec, notes


async def compile_natural_language_strategy(
    prompt: str,
    router: MeshGPURouter | None = None,
    default_symbol: str = "BTCUSDT",
) -> dict[str, Any]:
    """Compile natural-language strategy description into an auditable StrategySpec."""
    det_spec, notes = deterministic_compile_nl(prompt, default_symbol=default_symbol)
    compiler_used = "deterministic_ast_parser_v2"

    if router is not None and router.config.mode != "deterministic_only":
        sys_prompt = (
            "You are a quantitative strategy compiler. Convert the user's trading rule into strict JSON "
            "matching this exact schema keys: name, direction ('LONG'|'SHORT'), symbols (list), "
            "execution_timeframe ('5m'|'15m'|'30m'|'1h'|'4h'|'1d'), htf_timeframe, "
            "trend_filters ([{kind, timeframe, params}]), entry_triggers ([{kind, timeframe, params}]). "
            "Valid kinds: PRICE_ABOVE_EMA_STACK, PRICE_BELOW_EMA_STACK, EMA_FAST_ABOVE_SLOW, "
            "EMA_FAST_BELOW_SLOW, HTF_CLOSE_ABOVE_KEY_LEVEL, HTF_CLOSE_BELOW_KEY_LEVEL, "
            "RSI_RANGE, VOLUME_SPIKE, PULLBACK_TO_EMA, CONTINUATION_BREAKOUT, PRICE_VS_VWAP, "
            "ADX_TREND_STRENGTH, SUPERTREND_ALIGNED, LIQUIDITY_SWEEP_RECLAIM, FVG_IMBALANCE_FILL, "
            "BOLLINGER_SQUEEZE_BREAKOUT, MACD_HISTOGRAM_BIAS, ATR_VOLATILITY_BAND, SESSION_UTC_WINDOW, "
            "AVOID_RED_FOLDER_NEWS. Return ONLY valid JSON."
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
                    for key in ("name", "direction", "symbols", "execution_timeframe", "htf_timeframe", "trend_filters", "entry_triggers"):
                        if key in parsed and parsed[key]:
                            merged[key] = parsed[key]
                    det_spec = StrategySpec.model_validate(merged)
                    compiler_used = f"{llm_res.provider}:{llm_res.model}"
                    notes.append(f"Refined via {compiler_used} and schema-validated.")
            except Exception:
                notes.append("LLM JSON failed strict schema validation; retained deterministic AST compiler output.")

    return {
        "strategy": det_spec,
        "compiler_used": compiler_used,
        "audit_notes": notes,
    }
