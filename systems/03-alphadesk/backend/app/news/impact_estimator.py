"""Institutional Event-Volatility, Stop-Sweep Risk & Conditional Scenario Outcome Estimator.

Evaluates ANY entered or upcoming trade against:
1. Upcoming ForexFactory High/Medium macro releases inside the hold horizon.
2. Breaking crypto/Fed news wire sentiment for the specific asset + macro regime.
3. Live ATR volatility & causal market regime from ParquetLakehouse.
4. Calibrated Brain 1 Quant ML directional probability.
"""

from __future__ import annotations

from typing import Any

from app.data.exchange_client import split_symbol
from app.data.lakehouse import ParquetLakehouse
from app.ml.quant_brain import QuantMLBrain
from app.news.feeds import MacroNewsAggregator
from app.strategy.indicators import classify_regime_series, compute_atr
from packages.shared_schemas.alphadesk import (
    CryptoNewsItem,
    MacroCalendarEvent,
    ManualTradeEvalRequest,
    NewsSentiment,
    ScenarioProjection,
    TradeOutcomeEstimate,
)


def build_trade_outcome_estimate(
    req: ManualTradeEvalRequest,
    live_price: float,
    live_atr: float,
    regime: str,
    ml_conf: float,
    macro_events: list[MacroCalendarEvent],
    news_items: list[CryptoNewsItem],
) -> TradeOutcomeEstimate:
    """Deterministic institutional scenario engine (pure function, easy to audit & unit-test)."""
    entry = req.entry_price
    sl = req.stop_loss
    risk_per_unit = abs(entry - sl)
    if risk_per_unit <= 1e-9:
        raise ValueError("Stop loss must differ from entry price")

    dist_sl_pct = (risk_per_unit / max(entry, 1e-9)) * 100.0
    tps = list(req.take_profits)
    if not tps:
        tps = [
            round(entry + rr * risk_per_unit, 4) if req.direction == "LONG" else round(entry - rr * risk_per_unit, 4)
            for rr in (1.5, 2.5, 3.5)
        ]

    primary_tp = tps[0]
    primary_rr = abs(primary_tp - entry) / risk_per_unit
    max_risk_usd = req.account_equity_usd * (req.risk_per_trade_pct / 100.0)
    units = max_risk_usd / risk_per_unit
    notional = units * entry

    live_atr_pct = (live_atr / max(live_price, 1e-9)) * 100.0 if live_price > 0 else 0.75

    # Filter macro events colliding within [-30 min, +hold_horizon_hours]
    horizon_min = req.hold_horizon_hours * 60
    colliding = [
        ev
        for ev in macro_events
        if -30 <= ev.minutes_until <= horizon_min
        and (ev.impact in ("HIGH", "MEDIUM") or ev.crypto_sensitivity in ("CRITICAL", "HIGH"))
    ]
    colliding.sort(key=lambda e: (-e.expected_atr_multiplier, e.minutes_until))

    peak_atr_mult = max((e.expected_atr_multiplier for e in colliding), default=1.05)
    # Compound volatility bump if multiple red-folder catalysts stack inside the window
    high_count = sum(1 for e in colliding if e.impact == "HIGH" or e.crypto_sensitivity == "CRITICAL")
    if high_count >= 2:
        peak_atr_mult = min(3.2, peak_atr_mult + 0.35)

    # Filter relevant crypto & macro headlines
    base_asset, _ = split_symbol(req.symbol)
    relevant_news = [
        n for n in news_items if base_asset in n.affected_assets or "MACRO" in n.affected_assets or "CRYPTO" in n.affected_assets
    ][:8]

    if relevant_news:
        avg_sent = sum(n.sentiment_score for n in relevant_news) / len(relevant_news)
    else:
        avg_sent = 0.0
    avg_sent = round(avg_sent, 3)

    if avg_sent >= 0.14:
        macro_bias: NewsSentiment = "BULLISH"
    elif avg_sent <= -0.14:
        macro_bias = "BEARISH"
    else:
        macro_bias = "NEUTRAL"

    # Expected event wick amplitude (% price move)
    expected_wick_pct = round(live_atr_pct * peak_atr_mult * 1.25, 3)
    sweep_ratio = expected_wick_pct / max(dist_sl_pct, 0.05)

    if sweep_ratio >= 1.35:
        sweep_risk = "EXTREME"
        sweep_prob = min(88, int(62 + (sweep_ratio - 1.35) * 18))
    elif sweep_ratio >= 0.95:
        sweep_risk = "HIGH"
        sweep_prob = int(45 + (sweep_ratio - 0.95) * 42)
    elif sweep_ratio >= 0.62:
        sweep_risk = "MODERATE"
        sweep_prob = int(24 + (sweep_ratio - 0.62) * 58)
    else:
        sweep_risk = "LOW"
        sweep_prob = max(8, int(sweep_ratio * 36))

    # Build 3 Conditional Institutional Scenario Projections
    # Align scenario weights with ML directional confidence + news sentiment + regime
    dir_sign = 1.0 if req.direction == "LONG" else -1.0
    # Slight realistic tilt based on sentiment & ML (capped so scenarios stay balanced and honest)
    dovish_weight = int(round(32 + max(-10, min(10, avg_sent * 18)) + (ml_conf - 0.5) * 14))
    hawkish_weight = int(round(32 - max(-10, min(10, avg_sent * 18)) - (ml_conf - 0.5) * 14))
    dovish_weight = max(18, min(48, dovish_weight))
    hawkish_weight = max(18, min(48, hawkish_weight))
    inline_weight = 100 - dovish_weight - hawkish_weight

    expansion_move_pct = max(live_atr_pct * peak_atr_mult * 1.45, 0.9)
    inline_move_pct = live_atr_pct * 0.85 * (1.0 if (ml_conf >= 0.5) else -0.5)

    def _r_for_move(price_move_pct: float) -> tuple[float, float, float]:
        proj_p = live_price * (1.0 + price_move_pct / 100.0)
        raw_r = ((proj_p - entry) / risk_per_unit) if req.direction == "LONG" else ((entry - proj_p) / risk_per_unit)
        # Bound by stop loss (-1.0R) and max TP target
        max_tp_r = max(abs(tp - entry) / risk_per_unit for tp in tps)
        clamped_r = max(-1.0, min(max_tp_r, raw_r))
        return round(proj_p, 4), round(clamped_r, 2), round(clamped_r * max_risk_usd, 2)

    # Scenario 1: Hawkish / Risk-Off Shock (crypto dumps)
    hawk_move = -expansion_move_pct
    hawk_p, hawk_r, hawk_usd = _r_for_move(hawk_move)

    # Scenario 2: Dovish / Risk-On Catalyst (crypto expands upward)
    dov_move = +expansion_move_pct
    dov_p, dov_r, dov_usd = _r_for_move(dov_move)

    # Scenario 3: In-Line / Muted Print (follows existing trend/EMA structure)
    in_move = inline_move_pct * dir_sign
    in_p, in_r, in_usd = _r_for_move(in_move)

    top_ev_name = colliding[0].title if colliding else "scheduled macro flow & crypto orderflow"

    scenarios = [
        ScenarioProjection(
            scenario="DOVISH_RISK_ON",
            label="Dovish / Bullish Risk-On Expansion",
            probability_weight_pct=dovish_weight,
            expected_move_pct=round(dov_move, 2),
            projected_price=dov_p,
            estimated_r_outcome=dov_r,
            estimated_pnl_usd=dov_usd,
            trigger_conditions=f"Cooler inflation / dovish Fed tone or ETF inflows around {top_ev_name}; spot CVD leads breakout.",
            recommended_action=(
                "Hold runner into TP2/TP3 and trail stop below 12 EMA."
                if req.direction == "LONG"
                else "Respect invalidation immediately; avoid averaging into short squeeze."
            ),
        ),
        ScenarioProjection(
            scenario="HAWKISH_RISK_OFF",
            label="Hawkish / Risk-Off Volatility Shock",
            probability_weight_pct=hawkish_weight,
            expected_move_pct=round(hawk_move, 2),
            projected_price=hawk_p,
            estimated_r_outcome=hawk_r,
            estimated_pnl_usd=hawk_usd,
            trigger_conditions=f"Hotter-than-forecast print or hawkish shock around {top_ev_name}; DXY spikes and perp longs unwind.",
            recommended_action=(
                "Pre-trim 50% or shift stop to breakeven if in profit; wait for 30m post-release candle close before re-entry."
                if req.direction == "LONG"
                else "Scale TP1 into liquidation flush and trail remaining short with 1.5x ATR."
            ),
        ),
        ScenarioProjection(
            scenario="IN_LINE_MEAN_REVERT",
            label="In-Line Print / Technical Regime Continuation",
            probability_weight_pct=inline_weight,
            expected_move_pct=round(in_move, 2),
            projected_price=in_p,
            estimated_r_outcome=in_r,
            estimated_pnl_usd=in_usd,
            trigger_conditions="Release prints near consensus; initial two-way liquidity wick fades back into prevailing 4H/30m structure.",
            recommended_action="Avoid chasing the first 5m wick; execute mechanical SL/TP plan once spread normalizes.",
        ),
    ]

    composite_ev_r = round(
        sum((s.probability_weight_pct / 100.0) * s.estimated_r_outcome for s in scenarios),
        3,
    )

    recs: list[str] = []
    if sweep_risk in ("HIGH", "EXTREME"):
        recs.append(
            f"Stop-Sweep Alert ({sweep_risk}): Your {dist_sl_pct:.2f}% SL sits inside the projected {expected_wick_pct:.2f}% event wick zone. Consider halving size to {req.risk_per_trade_pct * 0.5:.2f}% or widening SL beyond 1.5x event ATR."
        )
    if high_count > 0:
        first_hi = next(e for e in colliding if e.impact == "HIGH" or e.crypto_sensitivity == "CRITICAL")
        recs.append(
            f"Red-Folder Collision: '{first_hi.title}' ({first_hi.country}) lands in {first_hi.minutes_until}m (expected {first_hi.expected_atr_multiplier:.2f}x ATR expansion). Avoid fresh entries 30m prior."
        )
    else:
        recs.append(
            f"Macro Window Clear: No high-impact USD/global catalysts detected inside your {req.hold_horizon_hours}h horizon — technical structure dominates."
        )

    if (req.direction == "LONG" and macro_bias == "BEARISH") or (req.direction == "SHORT" and macro_bias == "BULLISH"):
        recs.append(
            f"Headline Counter-Flow: Live crypto wire sentiment is {macro_bias} ({avg_sent:+.2f}), opposing your {req.direction} bias — demand strong HTF close confirmation."
        )

    if primary_rr < 1.25:
        recs.append(f"Compressed Payoff: Primary TP1 R:R is {primary_rr:.2f}R — consider refining entry pullback or extending TP1 >= 1.5R.")

    brief = (
        f"{req.symbol.upper()} {req.direction} ({req.trade_state.replace('_', ' ')}): "
        f"Regime={regime}, ML Directional Confidence={ml_conf * 100:.1f}%, News Bias={macro_bias} ({avg_sent:+.2f}). "
        f"{len(colliding)} colliding macro catalyst(s) inside {req.hold_horizon_hours}h window; "
        f"Stop-Sweep Risk is {sweep_risk} ({sweep_prob}% probability; SL distance {dist_sl_pct:.2f}% vs projected event wick {expected_wick_pct:.2f}%). "
        f"Scenario-weighted expected outcome: {composite_ev_r:+.2f}R ({composite_ev_r * max_risk_usd:+.2f} USD)."
    )

    return TradeOutcomeEstimate(
        symbol=req.symbol.upper(),
        direction=req.direction,
        trade_state=req.trade_state,
        live_price=round(live_price, 4),
        entry_price=round(entry, 4),
        stop_loss=round(sl, 4),
        take_profits=[round(t, 4) for t in tps],
        distance_to_sl_pct=round(dist_sl_pct, 3),
        primary_rr=round(primary_rr, 2),
        position_units=round(units, 5),
        notional_usd=round(notional, 2),
        max_risk_usd=round(max_risk_usd, 2),
        live_atr_pct=round(live_atr_pct, 3),
        expected_event_wick_pct=expected_wick_pct,
        stop_sweep_risk=sweep_risk,  # type: ignore[arg-type]
        stop_sweep_probability_pct=sweep_prob,
        regime=regime,  # type: ignore[arg-type]
        ml_directional_confidence=round(ml_conf, 3),
        macro_sentiment_bias=macro_bias,
        news_sentiment_score=avg_sent,
        colliding_events=colliding[:8],
        relevant_headlines=relevant_news,
        scenarios=scenarios,
        composite_expected_r=composite_ev_r,
        risk_recommendations=recs,
        ai_executive_brief=brief,
    )


class TradeImpactEstimatorService:
    """Connects live Parquet market volatility, Quant ML Brain, and ForexFactory/RSS feeds."""

    def __init__(
        self,
        lakehouse: ParquetLakehouse,
        ml_brain: QuantMLBrain,
        news_aggregator: MacroNewsAggregator,
    ) -> None:
        self.lakehouse = lakehouse
        self.ml_brain = ml_brain
        self.news = news_aggregator

    async def evaluate_trade(self, req: ManualTradeEvalRequest) -> TradeOutcomeEstimate:
        ltf_df, _ = await self.lakehouse.ensure_ohlcv(req.symbol.upper(), req.timeframe, days=21, refresh_tail=True)
        htf_df, _ = await self.lakehouse.ensure_ohlcv(req.symbol.upper(), "4h", days=30, refresh_tail=True)

        if ltf_df.height >= 20:
            closes = ltf_df["close"].to_numpy()
            highs = ltf_df["high"].to_numpy()
            lows = ltf_df["low"].to_numpy()
            live_price = float(closes[-1])
            live_atr = float(compute_atr(highs, lows, closes, 14)[-1])
            regime = classify_regime_series(closes, highs, lows)[-1]
            ml_conf = self.ml_brain.predict_bar_confidence(ltf_df, htf_df, ltf_df.height - 1, req.direction)
        else:
            live_price = req.entry_price
            live_atr = req.entry_price * 0.008
            regime = "UNKNOWN"
            ml_conf = 0.50

        macro_events = await self.news.get_macro_calendar()
        news_items = await self.news.get_crypto_news(asset_filter=req.symbol, limit=15)

        return build_trade_outcome_estimate(
            req=req,
            live_price=live_price,
            live_atr=live_atr,
            regime=regime,
            ml_conf=ml_conf,
            macro_events=macro_events,
            news_items=news_items,
        )
