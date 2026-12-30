"""50 Vetted NL Strategy Prompts, Compiler Confidence/Clarifier & NL Vault Search (Roadmap #005, #006, #018, #030)."""

from __future__ import annotations

import re
from typing import Any

from packages.shared_schemas.alphadesk import StrategySpec

VETTED_NL_PROMPTS: list[dict[str, str]] = [
    {"id": "p01", "category": "Reversal", "title": "4H Sweep + CHoCH FVG Limit", "prompt": "4h bidirectional reversal on key level sweep then CHoCH with limit fill on FVG retest, relevant swing stop exact 1R including fees, tp 1.6, 2.8, 4.5"},
    {"id": "p02", "category": "Reversal", "title": "1H Liquidity Sweep Reclaim", "prompt": "1h bidirectional liquidity sweep reclaim with limit swing retest entry, exact 1R swing stop, tp 1.5, 2.5, 3.8"},
    {"id": "p03", "category": "Trend", "title": "4H 12/21 EMA Pullback Trend", "prompt": "4h trend continuation when price pulls back to 12/21 EMA stack aligned with 1d trend, limit pullback entry, exact 1R swing stop, tp 1.8, 3.2, 5.0"},
    {"id": "p04", "category": "Trend", "title": "1H Supertrend + ADX Impulse", "prompt": "1h Supertrend aligned with ADX > 22 on 4h bias, limit swing retest, exact 1R stop, tp 1.5, 2.8, 4.2"},
    {"id": "p05", "category": "Breakout", "title": "4H Bollinger Squeeze Breakout", "prompt": "4h Bollinger squeeze breakout with volume spike and ADX trend confirmation, exact 1R swing stop, tp 2.0, 3.5, 5.5"},
    {"id": "p06", "category": "SMC", "title": "1H Silver Bullet FVG Fill", "prompt": "1h NY session liquidity sweep followed by FVG imbalance fill on limit retest, exact 1R swing stop, tp 1.5, 2.5, 4.0"},
    {"id": "p07", "category": "SMC", "title": "30m CHoCH + EMA Zone Retest", "prompt": "30m market structure break CHoCH then pullback to 12/21 EMA zone retest, exact 1R swing stop, tp 1.4, 2.4, 3.6"},
    {"id": "p08", "category": "MeanRev", "title": "4H RSI 35-45 Momentum Reset", "prompt": "4h long when RSI between 35 and 45 after bullish CHoCH, limit swing retest, exact 1R stop, tp 1.6, 2.6, 4.0"},
    {"id": "p09", "category": "MeanRev", "title": "1H VWAP Deviation Reclaim", "prompt": "1h bidirectional VWAP reclaim after sweep of 16-bar extreme, limit retest, exact 1R stop, tp 1.4, 2.2, 3.5"},
    {"id": "p10", "category": "Trend", "title": "1D HTF Trend Rider", "prompt": "1d trend following above 12/21 EMA stack with MACD histogram bias and swing trail, exact 1R stop, tp 2.0, 4.0, 6.5"},
    {"id": "p11", "category": "SMC", "title": "4H HTF Key Level Bounce", "prompt": "4h key level touch at 1d support or resistance then CHoCH reversal, limit FVG fill, exact 1R swing stop, tp 1.8, 3.0, 4.8"},
    {"id": "p12", "category": "Breakout", "title": "1H London Open Breakout", "prompt": "1h London session continuation breakout above 20-bar high with volume spike, exact 1R stop, tp 1.5, 2.5, 4.0"},
    {"id": "p13", "category": "Breakout", "title": "1H NY Open Expansion", "prompt": "1h New York session breakout aligned with 4h EMA stack and VWAP, exact 1R swing stop, tp 1.6, 2.8, 4.2"},
    {"id": "p14", "category": "Trend", "title": "30m 9/21 Scalp Pullback", "prompt": "30m trend pullback to 9/21 EMA with RSI 42-65 and avoid red folder news, limit entry, exact 1R stop, tp 1.3, 2.2, 3.2"},
    {"id": "p15", "category": "Reversal", "title": "15m Sweep + FVG Micro Reversal", "prompt": "15m liquidity sweep reclaim into FVG limit retest aligned with 1h trend, exact 1R swing stop, tp 1.5, 2.5, 3.5"},
    {"id": "p16", "category": "SMC", "title": "4H Dual-Direction Structure Flip", "prompt": "4h bidirectional CHoCH structure break after liquidity sweep, limit swing retest, exact 1R stop, tp 1.8, 3.0, 5.0"},
    {"id": "p17", "category": "Trend", "title": "4H MACD + EMA Momentum", "prompt": "4h MACD histogram flip aligned with 12/21 EMA stack and ADX > 20, limit pullback, exact 1R stop, tp 1.8, 3.2, 4.8"},
    {"id": "p18", "category": "MeanRev", "title": "4H Exhaustion Fade (Short Bias)", "prompt": "4h short reversal when RSI > 68 and bearish liquidity sweep prints at resistance, limit swing retest, exact 1R stop, tp 1.5, 2.5, 4.0"},
    {"id": "p19", "category": "MeanRev", "title": "4H Capitulation Catch (Long Bias)", "prompt": "4h long reversal when RSI < 34 and bullish liquidity sweep reclaims support, limit FVG retest, exact 1R stop, tp 1.6, 2.8, 4.5"},
    {"id": "p20", "category": "Breakout", "title": "4H Volatility Expansion Rider", "prompt": "4h ATR volatility expansion breakout with Supertrend aligned, trailing swing stop, exact 1R risk, tp 2.0, 3.8, 6.0"},
    {"id": "p21", "category": "SMC", "title": "1H Sweep -> CHoCH -> FVG Trio", "prompt": "1h sequence liquidity sweep then CHoCH then FVG fill limit order, exact 1R swing stop, tp 1.7, 3.0, 4.5"},
    {"id": "p22", "category": "Trend", "title": "1H VWAP + EMA Confluence", "prompt": "1h long above daily VWAP and 12/21 EMA stack on pullback, exact 1R swing stop, tp 1.5, 2.6, 4.0"},
    {"id": "p23", "category": "Trend", "title": "4H Clean Swing Continuation", "prompt": "4h continuation breakout aligned with 1d HTF key level support, limit swing retest, exact 1R stop, tp 1.8, 3.2, 5.2"},
    {"id": "p24", "category": "Reversal", "title": "1H Asia Range Sweep Reversal", "prompt": "1h Asia range liquidity sweep reclaim during London open, limit FVG fill, exact 1R swing stop, tp 1.5, 2.6, 4.0"},
    {"id": "p25", "category": "Trend", "title": "4H Anti-News Trend Filter", "prompt": "4h EMA pullback trend avoiding red folder macro news events, exact 1R swing stop, tp 1.6, 2.8, 4.4"},
    {"id": "p26", "category": "Breakout", "title": "1H Volume Surge Continuation", "prompt": "1h volume spike 1.8x average with continuation breakout and Supertrend aligned, exact 1R stop, tp 1.5, 2.8, 4.2"},
    {"id": "p27", "category": "MeanRev", "title": "1H Bollinger Band Snapback", "prompt": "1h bidirectional mean reversion on liquidity sweep reclaim with RSI 30-42 or 58-72, limit retest, exact 1R stop, tp 1.4, 2.2, 3.4"},
    {"id": "p28", "category": "SMC", "title": "4H Institutional Swing Retest", "prompt": "4h key level touch then market structure break, limit swing retest, move SL to BE at 1.2R, exact 1R stop, tp 1.8, 3.2, 5.0"},
    {"id": "p29", "category": "Trend", "title": "4H ETH Beta Momentum", "prompt": "4h ETHUSDT EMA 12/21 pullback with ADX > 20 and limit swing retest, exact 1R stop, tp 1.6, 2.8, 4.5"},
    {"id": "p30", "category": "Trend", "title": "4H SOL High-Vol Trend", "prompt": "4h SOLUSDT Supertrend aligned pullback with 14-bar swing stop exact 1R, tp 2.0, 3.5, 5.5"},
    {"id": "p31", "category": "Reversal", "title": "4H SOL Sweep Reversal", "prompt": "4h SOLUSDT bidirectional liquidity sweep reclaim + CHoCH limit FVG fill, exact 1R stop, tp 1.8, 3.2, 5.0"},
    {"id": "p32", "category": "Trend", "title": "1H BTC Institutional Pullback", "prompt": "1h BTCUSDT pullback to 12/21 EMA above daily VWAP, limit entry, exact 1R swing stop, tp 1.5, 2.5, 4.0"},
    {"id": "p33", "category": "Breakout", "title": "4H BTC Squeeze Expansion", "prompt": "4h BTCUSDT Bollinger squeeze breakout with MACD bias and exact 1R stop, tp 1.8, 3.2, 5.0"},
    {"id": "p34", "category": "SMC", "title": "4H FVG Discount Longs", "prompt": "4h long on bullish FVG fill when price above 1d EMA stack, limit FVG retest, exact 1R swing stop, tp 1.8, 3.0, 4.8"},
    {"id": "p35", "category": "SMC", "title": "4H FVG Premium Shorts", "prompt": "4h short on bearish FVG fill when price below 1d EMA stack, limit FVG retest, exact 1R swing stop, tp 1.8, 3.0, 4.8"},
    {"id": "p36", "category": "Trend", "title": "2H Swing Trend Rider", "prompt": "2h EMA 12/21 pullback with Supertrend aligned and EMA trailing stop, exact 1R stop, tp 1.6, 3.0, 5.0"},
    {"id": "p37", "category": "Reversal", "title": "2H Bidirectional CHoCH Flip", "prompt": "2h bidirectional CHoCH structure break on key level touch, limit FVG retest, exact 1R stop, tp 1.6, 2.8, 4.2"},
    {"id": "p38", "category": "MeanRev", "title": "30m VWAP Mean Reversion", "prompt": "30m bidirectional sweep reclaim toward daily VWAP, limit retest, exact 1R swing stop, tp 1.2, 2.0, 3.0"},
    {"id": "p39", "category": "Trend", "title": "1D Macro Position Swing", "prompt": "1d Supertrend + 12/21 EMA stack pullback, limit swing retest, exact 1R stop, tp 2.5, 4.5, 7.5"},
    {"id": "p40", "category": "Breakout", "title": "1D Breakout + Volume Thrust", "prompt": "1d continuation breakout with 1.6x volume spike and ADX > 20, exact 1R stop, tp 2.2, 4.0, 6.5"},
    {"id": "p41", "category": "SMC", "title": "1H London Killzone Sweep", "prompt": "1h London session UTC 07-11 liquidity sweep reclaim + CHoCH, limit FVG fill, exact 1R swing stop, tp 1.5, 2.6, 4.0"},
    {"id": "p42", "category": "SMC", "title": "1H NY Killzone Sweep", "prompt": "1h New York session UTC 13-17 liquidity sweep reclaim + CHoCH, limit FVG fill, exact 1R swing stop, tp 1.5, 2.6, 4.0"},
    {"id": "p43", "category": "Trend", "title": "4H Conservative 1.2R Scaler", "prompt": "4h EMA pullback trend with conservative tp 1.2, 2.0, 3.0, move SL to BE at 1.0R, exact 1R swing stop"},
    {"id": "p44", "category": "Trend", "title": "4H Asymmetric Runner", "prompt": "4h liquidity sweep + EMA trend aligned with asymmetric tp 2.0, 4.0, 7.0, swing trail, exact 1R stop"},
    {"id": "p45", "category": "MeanRev", "title": "4H Funding Contrarian Reversal", "prompt": "4h bidirectional reversal with funding rate filter + liquidity sweep reclaim, limit swing retest, exact 1R stop, tp 1.6, 2.8, 4.4"},
    {"id": "p46", "category": "Breakout", "title": "30m Volatility Squeeze Pop", "prompt": "30m Bollinger squeeze breakout aligned with 4h EMA stack, limit pullback, exact 1R stop, tp 1.4, 2.4, 3.6"},
    {"id": "p47", "category": "SMC", "title": "4H Low-Frequency Sniper", "prompt": "4h key level touch + liquidity sweep + CHoCH sequence, limit FVG retest, daily max loss 2R, exact 1R stop, tp 2.0, 3.5, 5.5"},
    {"id": "p48", "category": "Trend", "title": "1H ADX High-Conviction Trend", "prompt": "1h ADX > 25 with 12/21 EMA zone retest and MACD confirmation, limit entry, exact 1R swing stop, tp 1.6, 2.8, 4.4"},
    {"id": "p49", "category": "Reversal", "title": "1H Structure Shift + VWAP", "prompt": "1h bidirectional CHoCH structure break reclaiming daily VWAP, limit swing retest, exact 1R stop, tp 1.5, 2.5, 4.0"},
    {"id": "p50", "category": "SMC", "title": "4H All-Weather Positive EV Core", "prompt": "4h bidirectional sweep and CHoCH reversal with limit FVG retest, exact 1R swing stop, avoid red folder news, tp 1.6, 2.8, 4.5"},
]


def score_nl_compilation(prompt: str, spec: StrategySpec) -> dict[str, Any]:
    """Return NL compiler confidence score, explicit vs inferred fields, and clarifying questions (#005, #006)."""
    low = prompt.lower()
    explicit: list[str] = []
    inferred: list[str] = []
    questions: list[str] = []

    if re.search(r"\b(1m|5m|15m|30m|1h|2h|4h|1d)\b", low):
        explicit.append(f"timeframe={spec.execution_timeframe}")
    else:
        inferred.append(f"timeframe={spec.execution_timeframe}")
        questions.append("Which chart timeframe do you trade this on (e.g., 15m, 1h, or 4h)?")

    if any(w in low for w in ("long", "short", "both", "bidirectional", "reversal")):
        explicit.append(f"direction={spec.direction}")
    else:
        inferred.append(f"direction={spec.direction}")
        questions.append("Should this run LONG-only, SHORT-only, or BOTH directions?")

    if any(w in low for w in ("limit", "fvg", "retest", "market", "breakout")):
        explicit.append(f"entry_order_type={spec.entry_order_type}")
    else:
        inferred.append(f"entry_order_type={spec.entry_order_type}")
        questions.append("Do you prefer Maker Limit retests (e.g. FVG 50% fill) or Market next-open entries?")

    if any(w in low for w in ("stop", "sl", "swing", "atr", "1r")):
        explicit.append(f"stop_loss={spec.risk_model.stop_loss_type}")
    else:
        inferred.append(f"stop_loss={spec.risk_model.stop_loss_type}")
        questions.append("Should the stop loss sit at the relevant swing high/low with Exact 1.00R fee-inclusive sizing?")

    if any(w in low for w in ("tp", "target", "rr", "r:r")):
        explicit.append(f"take_profit_rr={spec.risk_model.take_profit_rr}")
    else:
        inferred.append(f"take_profit_rr={spec.risk_model.take_profit_rr}")

    score = int(round((len(explicit) / 5.0) * 100))
    return {
        "confidence_pct": max(35, min(100, score)),
        "explicit_fields": explicit,
        "inferred_fields": inferred,
        "clarifying_questions": questions[:3],
    }


def search_vault_nl(strategies: list[StrategySpec], query: str) -> list[StrategySpec]:
    """Natural-language search over Vault strategies (e.g., '4h reversal systems with PF > 1.3') (#030)."""
    q = query.strip().lower()
    if not q:
        return strategies

    tf_m = re.search(r"\b(15m|30m|1h|2h|4h|1d)\b", q)
    pf_m = re.search(r"(?:pf|profit\s*factor)\s*[>≥]\s*(\d+(?:\.\d+)?)", q)
    ev_m = re.search(r"(?:ev)\s*[>≥]\s*(-?\d+(?:\.\d+)?)", q)
    wr_m = re.search(r"(?:wr|win\s*rate)\s*[>≥]\s*(\d+(?:\.\d+)?)", q)

    results: list[StrategySpec] = []
    for s in strategies:
        blob = f"{s.name} {s.description} {s.direction} {s.execution_timeframe} {s.entry_order_type} {' '.join(s.symbols)}".lower()
        if tf_m and s.execution_timeframe.lower() != tf_m.group(1):
            continue
        if "long only" in q and s.direction != "LONG":
            continue
        if "short only" in q and s.direction != "SHORT":
            continue
        if "reversal" in q and "reversal" not in blob and "sweep" not in blob and "choch" not in blob:
            continue
        if "fvg" in q and "fvg" not in blob:
            continue
        if "exact 1r" in q and not s.risk_model.exact_1r_fee_inclusive:
            continue
        vm = s.vault_meta
        if pf_m and (not vm or (vm.verified_pf or 0.0) <= float(pf_m.group(1))):
            continue
        if ev_m and (not vm or (vm.verified_ev_r or -99.0) <= float(ev_m.group(1))):
            continue
        if wr_m and (not vm or (vm.verified_win_rate_pct or 0.0) <= float(wr_m.group(1))):
            continue

        # Keyword fallback if no structured filter matched
        if not any((tf_m, pf_m, ev_m, wr_m, "reversal" in q, "fvg" in q, "exact 1r" in q)):
            toks = [t for t in re.findall(r"[a-z0-9]+", q) if len(t) >= 2 and t not in ("show", "my", "with", "systems", "the", "for")]
            if toks and not any(tok in blob for tok in toks):
                continue
        results.append(s)
    return results
