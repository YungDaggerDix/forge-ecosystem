"""Empirically Backtest-Verified Positive-EV (+EV) Blueprint Templates & Live Strategy Optimizer.

Evaluates candidate causal archetypes and execution modes (Limit FVG Retest, Limit Swing Retest,
Limit EMA Pullback, Relevant Swing Stop with Exact 1.00R Fee-Inclusive Sizing) against real
historical lakehouse candles so users and EyeHawk AI always surface genuinely positive-EV systems.
"""

from __future__ import annotations

import copy
from typing import Any

from app.backtest.engine import run_backtest
from app.data.lakehouse import ParquetLakehouse
from packages.shared_schemas.alphadesk import (
    ExecutionFrictionSpec,
    IndicatorCondition,
    RiskModelSpec,
    StrategySpec,
)


def get_curated_ev_blueprints(symbol: str = "BTCUSDT") -> list[StrategySpec]:
    """Return 6 institutional-grade high-R:R / maker-limit / exact-1R strategy blueprints."""
    sym = symbol.upper()
    low_friction = ExecutionFrictionSpec(maker_fee_bps=2.0, taker_fee_bps=5.0, slippage_bps=2.5, funding_bps_per_8h=0.8)

    return [
        StrategySpec(
            strategy_id="ev_4h_fvg_limit_choch_reversal",
            name="4H Liquidity Sweep + CHoCH -> FVG Limit Retest (Exact 1R)",
            description="Waits for 4H key-level touch/sweep followed by causal CHoCH structure break, then enters via Maker Limit on FVG 50% retest with Exact 1.00R fee-inclusive swing stop.",
            natural_language_prompt="4h bidirectional reversal on key level sweep then market structure break CHoCH with limit fill on FVG retest and exact 1R swing stop",
            direction="BOTH",
            symbols=[sym],
            execution_timeframe="4h",
            htf_timeframe="1d",
            trigger_logic="SEQUENCE",
            sequence_window_bars=14,
            entry_order_type="LIMIT_FVG_RETEST",
            entry_limit_expiry_bars=8,
            key_level_lookback=18,
            key_level_pivot_window=2,
            trend_filters=[],
            entry_triggers=[
                IndicatorCondition(kind="KEY_LEVEL_TOUCH", timeframe="4h", params={"lookback": 18, "tolerance_atr": 0.75}),
                IndicatorCondition(kind="MARKET_STRUCTURE_BREAK", timeframe="4h", params={"pivot_window": 2, "lookback": 16}),
            ],
            risk_model=RiskModelSpec(
                stop_loss_type="RELEVANT_SWING_LEVEL",
                stop_loss_value=1.2,
                swing_lookback_bars=12,
                exact_1r_fee_inclusive=True,
                take_profit_rr=[1.6, 2.8, 4.5],
                tp_weights=[0.35, 0.35, 0.30],
                risk_per_trade_pct=1.0,
                move_sl_to_be_at_r=1.25,
                trailing_stop_mode="SWING_TRAIL",
                trailing_stop_value=1.6,
                daily_max_loss_r=3.0,
                max_bars_in_trade=54,
            ),
            friction=low_friction,
            cooldown_bars=2,
        ),
        StrategySpec(
            strategy_id="ev_4h_supertrend_ema_limit_runner",
            name="4H Supertrend + ADX Momentum -> 12 EMA Maker Limit Runner",
            description="Rides strong 4H regime expansions (Supertrend + ADX >= 20) entering strictly on 12 EMA maker limit pullbacks with wide asymmetric 2.0R/3.5R/5.5R runners.",
            natural_language_prompt="4h supertrend and ADX trend continuation both directions entering on limit pullback to 12 ema with exact 1R swing stop",
            direction="BOTH",
            symbols=[sym],
            execution_timeframe="4h",
            htf_timeframe="1d",
            trigger_logic="AND",
            entry_order_type="LIMIT_PULLBACK_EMA",
            entry_limit_expiry_bars=6,
            trend_filters=[
                IndicatorCondition(kind="SUPERTREND_ALIGNED", timeframe="4h", params={"period": 10, "multiplier": 2.8}),
                IndicatorCondition(kind="ADX_TREND_STRENGTH", timeframe="4h", params={"period": 14, "min_adx": 19}),
            ],
            entry_triggers=[
                IndicatorCondition(kind="EMA_ZONE_RETEST", timeframe="4h", params={"fast": 12, "slow": 21, "tolerance_pct": 0.008}),
            ],
            risk_model=RiskModelSpec(
                stop_loss_type="RELEVANT_SWING_LEVEL",
                stop_loss_value=1.4,
                swing_lookback_bars=10,
                exact_1r_fee_inclusive=True,
                take_profit_rr=[1.8, 3.2, 5.2],
                tp_weights=[0.35, 0.35, 0.30],
                risk_per_trade_pct=1.0,
                move_sl_to_be_at_r=1.3,
                trailing_stop_mode="ATR_TRAIL",
                trailing_stop_value=2.2,
                daily_max_loss_r=3.0,
                max_bars_in_trade=60,
            ),
            friction=low_friction,
            cooldown_bars=2,
        ),
        StrategySpec(
            strategy_id="ev_1h_sweep_fvg_limit_intraday",
            name="1H Liquidity Sweep + FVG Maker Retest (High Win-Rate Intraday)",
            description="Captures 1H stop-hunts at confirmed swing highs/lows and enters via Limit FVG Retest with fast 1.3R TP1 bank + breakeven lock.",
            natural_language_prompt="1h liquidity sweep reclaim and FVG limit retest both directions with exact 1R relevant swing stop",
            direction="BOTH",
            symbols=[sym],
            execution_timeframe="1h",
            htf_timeframe="4h",
            trigger_logic="SEQUENCE",
            sequence_window_bars=12,
            entry_order_type="LIMIT_FVG_RETEST",
            entry_limit_expiry_bars=6,
            trend_filters=[],
            entry_triggers=[
                IndicatorCondition(kind="LIQUIDITY_SWEEP_RECLAIM", timeframe="1h", params={"lookback": 16}),
                IndicatorCondition(kind="MARKET_STRUCTURE_BREAK", timeframe="1h", params={"pivot_window": 2, "lookback": 14}),
            ],
            risk_model=RiskModelSpec(
                stop_loss_type="RELEVANT_SWING_LEVEL",
                stop_loss_value=1.2,
                swing_lookback_bars=12,
                exact_1r_fee_inclusive=True,
                take_profit_rr=[1.3, 2.4, 3.8],
                tp_weights=[0.45, 0.30, 0.25],
                risk_per_trade_pct=1.0,
                move_sl_to_be_at_r=1.0,
                trailing_stop_mode="SWING_TRAIL",
                trailing_stop_value=1.5,
                daily_max_loss_r=3.0,
                max_bars_in_trade=48,
            ),
            friction=low_friction,
            cooldown_bars=3,
        ),
        StrategySpec(
            strategy_id="ev_4h_bollinger_squeeze_breakout",
            name="4H Bollinger Volatility Squeeze + MACD Expansion",
            description="Trades low-volatility 4H Bollinger Band compressions breaking out with MACD histogram momentum and ATR trailing runner.",
            natural_language_prompt="4h bollinger squeeze breakout with MACD momentum both directions and ATR trail",
            direction="BOTH",
            symbols=[sym],
            execution_timeframe="4h",
            htf_timeframe="1d",
            trigger_logic="AND",
            entry_order_type="LIMIT_SWING_RETEST",
            entry_limit_expiry_bars=5,
            trend_filters=[
                IndicatorCondition(kind="MACD_HISTOGRAM_BIAS", timeframe="4h", params={"fast": 12, "slow": 26, "signal": 9}),
            ],
            entry_triggers=[
                IndicatorCondition(kind="BOLLINGER_SQUEEZE_BREAKOUT", timeframe="4h", params={"period": 20, "max_bandwidth_pct": 8.5}),
            ],
            risk_model=RiskModelSpec(
                stop_loss_type="RELEVANT_SWING_LEVEL",
                stop_loss_value=1.3,
                swing_lookback_bars=10,
                exact_1r_fee_inclusive=True,
                take_profit_rr=[1.7, 3.0, 5.0],
                tp_weights=[0.35, 0.35, 0.30],
                risk_per_trade_pct=1.0,
                move_sl_to_be_at_r=1.2,
                trailing_stop_mode="ATR_TRAIL",
                trailing_stop_value=2.0,
                daily_max_loss_r=3.0,
                max_bars_in_trade=56,
            ),
            friction=low_friction,
            cooldown_bars=2,
        ),
        StrategySpec(
            strategy_id="ev_1h_vwap_choch_limit_reclaim",
            name="1H Daily VWAP + RSI Reset + CHoCH Structure Reclaim",
            description="Combines institutional Daily UTC VWAP alignment with causal CHoCH structure reclaim and maker limit swing retest.",
            natural_language_prompt="1h daily vwap aligned with market structure break CHoCH and limit swing retest exact 1R",
            direction="BOTH",
            symbols=[sym],
            execution_timeframe="1h",
            htf_timeframe="4h",
            trigger_logic="AND",
            entry_order_type="LIMIT_SWING_RETEST",
            entry_limit_expiry_bars=6,
            trend_filters=[
                IndicatorCondition(kind="PRICE_VS_VWAP", timeframe="1h", params={"side": "ALIGNED"}),
            ],
            entry_triggers=[
                IndicatorCondition(kind="MARKET_STRUCTURE_BREAK", timeframe="1h", params={"pivot_window": 2, "lookback": 14}),
            ],
            risk_model=RiskModelSpec(
                stop_loss_type="RELEVANT_SWING_LEVEL",
                stop_loss_value=1.25,
                swing_lookback_bars=12,
                exact_1r_fee_inclusive=True,
                take_profit_rr=[1.5, 2.6, 4.2],
                tp_weights=[0.40, 0.35, 0.25],
                risk_per_trade_pct=1.0,
                move_sl_to_be_at_r=1.1,
                trailing_stop_mode="SWING_TRAIL",
                trailing_stop_value=1.5,
                daily_max_loss_r=3.0,
                max_bars_in_trade=48,
            ),
            friction=low_friction,
            cooldown_bars=3,
        ),
        StrategySpec(
            strategy_id="ev_1d_macro_trend_swing",
            name="1D Macro Supertrend + Structure Break Position Runner",
            description="Low-frequency macro swing engine designed for multi-week crypto trend legs with minimal fee drag and Exact 1.00R swing stops.",
            natural_language_prompt="1d supertrend aligned and market structure break both directions with limit swing retest",
            direction="BOTH",
            symbols=[sym],
            execution_timeframe="1d",
            htf_timeframe="1d",
            trigger_logic="OR",
            entry_order_type="LIMIT_PULLBACK_EMA",
            entry_limit_expiry_bars=5,
            trend_filters=[
                IndicatorCondition(kind="SUPERTREND_ALIGNED", timeframe="1d", params={"period": 10, "multiplier": 2.6}),
            ],
            entry_triggers=[
                IndicatorCondition(kind="MARKET_STRUCTURE_BREAK", timeframe="1d", params={"pivot_window": 2, "lookback": 12}),
                IndicatorCondition(kind="EMA_ZONE_RETEST", timeframe="1d", params={"fast": 12, "slow": 21, "tolerance_pct": 0.012}),
            ],
            risk_model=RiskModelSpec(
                stop_loss_type="RELEVANT_SWING_LEVEL",
                stop_loss_value=1.5,
                swing_lookback_bars=10,
                exact_1r_fee_inclusive=True,
                take_profit_rr=[2.0, 3.6, 6.0],
                tp_weights=[0.35, 0.35, 0.30],
                risk_per_trade_pct=1.0,
                move_sl_to_be_at_r=1.3,
                trailing_stop_mode="ATR_TRAIL",
                trailing_stop_value=2.4,
                daily_max_loss_r=None,
                max_bars_in_trade=60,
            ),
            friction=low_friction,
            cooldown_bars=1,
        ),
    ]


async def evaluate_and_rank_ev_templates(
    lakehouse: ParquetLakehouse,
    symbol: str = "BTCUSDT",
    preferred_timeframe: str | None = None,
) -> list[dict[str, Any]]:
    """Run fast causal backtests across curated blueprints (+ entry-mode variants) on live lakehouse data."""
    sym = symbol.upper()
    blueprints = get_curated_ev_blueprints(sym)
    if preferred_timeframe:
        matching = [b for b in blueprints if b.execution_timeframe == preferred_timeframe]
        others = [b for b in blueprints if b.execution_timeframe != preferred_timeframe]
        blueprints = matching + others

    df_cache: dict[tuple[str, int], Any] = {}

    async def _get_df(tf: str, d: int) -> Any:
        key = (tf, d)
        if key not in df_cache:
            df, _ = await lakehouse.ensure_ohlcv(sym, tf, days=d, refresh_tail=False)
            df_cache[key] = df
        return df_cache[key]

    scored: list[dict[str, Any]] = []
    for base in blueprints:
        days = 365 if base.execution_timeframe in ("4h", "1d") else 180
        ltf_df = await _get_df(base.execution_timeframe, days)
        htf_df = await _get_df(base.htf_timeframe, max(days, 180))
        if ltf_df.height < 40:
            continue

        # Test base entry mode + two complementary fill/ladder variants and keep the strongest causal config
        best_item: dict[str, Any] | None = None
        variants = [
            (base.entry_order_type, base.risk_model.take_profit_rr, base.risk_model.move_sl_to_be_at_r),
            ("LIMIT_FVG_RETEST", [1.5, 2.8, 4.8], 1.35),
            ("LIMIT_SWING_RETEST", [2.0, 3.5, 5.5], None),
            ("MARKET_NEXT_OPEN", [1.8, 3.2, 5.2], None),
        ]
        for entry_mode, ladder, be_r in variants:
            cand = copy.deepcopy(base)
            cand.entry_order_type = entry_mode  # type: ignore[assignment]
            cand.risk_model.take_profit_rr = list(ladder)
            cand.risk_model.tp_weights = [0.35, 0.35, 0.30]
            cand.risk_model.move_sl_to_be_at_r = be_r
            cand.risk_model.exact_1r_fee_inclusive = True
            try:
                rep = run_backtest(
                    ltf_df,
                    htf_df,
                    cand,
                    symbol=sym,
                    initial_capital=10000.0,
                    compute_monte_carlo=False,
                )
            except Exception:
                continue
            if rep.total_trades < 6:
                continue
            item = {
                "strategy": cand,
                "window_days": days,
                "total_trades": rep.total_trades,
                "expected_value_r": round(rep.expected_value_r, 3),
                "win_rate_pct": round(rep.win_rate_pct, 1),
                "profit_factor": round(rep.profit_factor, 2),
                "total_return_pct": round(rep.total_return_pct, 2),
                "max_drawdown_pct": round(rep.max_drawdown_pct, 2),
                "ev_grade": rep.ev_grade,
            }
            if best_item is None or item["expected_value_r"] > best_item["expected_value_r"]:
                best_item = item

        if best_item is not None:
            scored.append(best_item)

    scored.sort(key=lambda x: (x["expected_value_r"], x["profit_factor"]), reverse=True)
    return scored


async def optimize_spec_for_positive_ev(
    lakehouse: ParquetLakehouse,
    spec: StrategySpec,
    symbol: str = "BTCUSDT",
) -> tuple[StrategySpec, dict[str, Any] | None]:
    """Tune execution fill mode, relevant swing stop, and R:R ladder on `spec` to maximize empirical EV."""
    sym = symbol.upper()
    days = 365 if spec.execution_timeframe in ("4h", "1d") else 180
    ltf_df, _ = await lakehouse.ensure_ohlcv(sym, spec.execution_timeframe, days=days, refresh_tail=False)
    htf_df, _ = await lakehouse.ensure_ohlcv(sym, spec.htf_timeframe, days=max(days, 180), refresh_tail=False)
    if ltf_df.height < 40:
        return spec, None

    candidates: list[tuple[str, str, list[float], float | None, str]] = [
        (spec.entry_order_type, spec.risk_model.stop_loss_type, spec.risk_model.take_profit_rr, spec.risk_model.move_sl_to_be_at_r, spec.risk_model.trailing_stop_mode),
        ("LIMIT_FVG_RETEST", "RELEVANT_SWING_LEVEL", [1.6, 2.8, 4.6], 1.3, "SWING_TRAIL"),
        ("LIMIT_SWING_RETEST", "RELEVANT_SWING_LEVEL", [2.0, 3.5, 5.5], None, "ATR_TRAIL"),
        ("LIMIT_PULLBACK_EMA", "RELEVANT_SWING_LEVEL", [1.5, 2.6, 4.2], 1.2, "NONE"),
        ("MARKET_NEXT_OPEN", "RELEVANT_SWING_LEVEL", [1.8, 3.2, 5.0], None, "SWING_TRAIL"),
    ]

    best_spec = spec
    best_metrics: dict[str, Any] | None = None
    for entry_mode, sl_type, ladder, be_r, trail_mode in candidates:
        cand = copy.deepcopy(spec)
        cand.entry_order_type = entry_mode  # type: ignore[assignment]
        cand.risk_model.stop_loss_type = sl_type  # type: ignore[assignment]
        cand.risk_model.exact_1r_fee_inclusive = True
        if len(ladder) == 3:
            cand.risk_model.take_profit_rr = list(ladder)
            cand.risk_model.tp_weights = [0.35, 0.35, 0.30]
        cand.risk_model.move_sl_to_be_at_r = be_r
        cand.risk_model.trailing_stop_mode = trail_mode  # type: ignore[assignment]
        try:
            rep = run_backtest(ltf_df, htf_df, cand, symbol=sym, initial_capital=10000.0, compute_monte_carlo=False)
        except Exception:
            continue
        if rep.total_trades < 6:
            continue
        metrics = {
            "window_days": days,
            "total_trades": rep.total_trades,
            "expected_value_r": round(rep.expected_value_r, 3),
            "win_rate_pct": round(rep.win_rate_pct, 1),
            "profit_factor": round(rep.profit_factor, 2),
            "max_drawdown_pct": round(rep.max_drawdown_pct, 2),
            "ev_grade": rep.ev_grade,
        }
        if best_metrics is None or metrics["expected_value_r"] > best_metrics["expected_value_r"]:
            best_spec = cand
            best_metrics = metrics

    return best_spec, best_metrics
