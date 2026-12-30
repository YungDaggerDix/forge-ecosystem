"""Institutional-grade anti-lookahead crypto backtesting engine (v2).

v2 Capabilities:
- Strictly causal indicator & HTF-close alignment (zero future peeking).
- Entry order execution modes: MARKET_NEXT_OPEN, LIMIT_PULLBACK_EMA, LIMIT_ATR_OFFSET, STOP_BREAKOUT (with bar expiry).
- Dynamic Trailing Stops (ATR_TRAIL, EMA_TRAIL, SWING_TRAIL), Breakeven shift, and up to 4-tier TP ladders.
- Daily Max Loss Circuit Breaker (-X R per UTC day) + Fixed USD vs Compounding % sizing.
- Multi-Pair Synchronized Portfolio Backtesting & 2D Parameter Sensitivity Heatmap Sweeps.
"""

from __future__ import annotations

import copy
import math
import uuid
from datetime import datetime, timezone
from typing import Any

import numpy as np
import polars as pl

from packages.shared_schemas.alphadesk import (
    BacktestReport,
    MonteCarloSummary,
    SimulatedTrade,
    StrategySpec,
    WalkForwardSummary,
)
from app.strategy.dsl import evaluate_strategy_signals


def _find_recent_causal_fvg_mid(
    direction: str, bar_idx: int, highs: np.ndarray, lows: np.ndarray, closes: np.ndarray, atr: float, lookback: int = 16
) -> float:
    """Find the most recent unmitigated causal 3-bar FVG midpoint in [bar_idx-lookback .. bar_idx]."""
    start = max(2, bar_idx - lookback)
    for k in range(bar_idx, start - 1, -1):
        if direction == "LONG" and float(lows[k]) > float(highs[k - 2]):
            bot, top = float(highs[k - 2]), float(lows[k])
            later_min = float(np.min(lows[k + 1 : bar_idx + 1])) if k < bar_idx else np.inf
            if later_min > bot:
                return (top + bot) * 0.5
        elif direction == "SHORT" and float(highs[k]) < float(lows[k - 2]):
            bot, top = float(highs[k]), float(lows[k - 2])
            later_max = float(np.max(highs[k + 1 : bar_idx + 1])) if k < bar_idx else -np.inf
            if later_max < top:
                return (top + bot) * 0.5
    # Fallback shallow limit pullback if no unmitigated FVG exists
    return float(closes[bar_idx]) - atr * 0.35 if direction == "LONG" else float(closes[bar_idx]) + atr * 0.35


def compute_stop_loss(
    direction: str,
    entry_price: float,
    bar_idx: int,
    lows: np.ndarray,
    highs: np.ndarray,
    atr: float,
    ema_slow: float,
    sl_type: str,
    sl_val: float,
    swing_lookback: int = 14,
) -> float:
    """Compute causal stop-loss level bounded to realistic volatility distance."""
    min_dist = max(entry_price * 0.0020, atr * 0.35)
    max_dist = max(entry_price * 0.07, atr * 5.0)

    if sl_type == "FIXED_PCT":
        dist = entry_price * (sl_val / 100.0)
    elif sl_type == "ATR_MULTIPLE":
        dist = atr * sl_val
    elif sl_type == "EMA_INVALIDATION":
        dist = abs(entry_price - ema_slow) + atr * 0.35
    elif sl_type == "RELEVANT_SWING_LEVEL":
        lb = max(0, bar_idx - max(3, swing_lookback))
        pad = atr * max(0.05, min(0.5, (sl_val - 1.0) * 0.25 if sl_val > 1.0 else 0.12))
        if direction == "LONG":
            swing_low = float(np.min(lows[lb : bar_idx + 1]))
            dist = max(min_dist, (entry_price - swing_low) + pad)
        else:
            swing_high = float(np.max(highs[lb : bar_idx + 1]))
            dist = max(min_dist, (swing_high - entry_price) + pad)
    else:  # SWING_STRUCTURE
        lb = max(0, bar_idx - max(6, swing_lookback))
        if direction == "LONG":
            swing_low = float(np.min(lows[lb : bar_idx + 1]))
            dist = (entry_price - swing_low) + atr * 0.20 * max(0.5, min(2.5, sl_val))
        else:
            swing_high = float(np.max(highs[lb : bar_idx + 1]))
            dist = (swing_high - entry_price) + atr * 0.20 * max(0.5, min(2.5, sl_val))

    dist = max(min_dist, min(max_dist, dist))
    if direction == "LONG":
        return max(1e-8, entry_price - dist)
    return entry_price + dist


def _grade_strategy(ev_r: float, pf: float, total_trades: int, max_dd_pct: float, oos_ev_r: float | None) -> str:
    if total_trades < 5 or ev_r <= -0.15 or pf < 0.85:
        return "F"
    score = 0
    if ev_r >= 0.35:
        score += 35
    elif ev_r >= 0.20:
        score += 27
    elif ev_r >= 0.08:
        score += 18
    elif ev_r > 0:
        score += 10

    if pf >= 1.8:
        score += 25
    elif pf >= 1.4:
        score += 18
    elif pf >= 1.15:
        score += 11
    elif pf >= 1.0:
        score += 5

    if max_dd_pct <= 10.0:
        score += 20
    elif max_dd_pct <= 20.0:
        score += 13
    elif max_dd_pct <= 35.0:
        score += 6

    if total_trades >= 40:
        score += 10
    elif total_trades >= 20:
        score += 6
    elif total_trades >= 10:
        score += 3

    if oos_ev_r is not None:
        if oos_ev_r > 0.05:
            score += 10
        elif oos_ev_r < 0:
            score -= 12

    if score >= 85:
        return "A+"
    if score >= 72:
        return "A"
    if score >= 58:
        return "B"
    if score >= 44:
        return "C"
    if score >= 30:
        return "D"
    return "F"


def run_monte_carlo(
    trade_r_multiples: list[float],
    initial_capital: float,
    risk_pct: float,
    runs: int = 500,
    seed: int = 2026,
) -> MonteCarloSummary:
    """Bootstrap trade R-multiples to estimate realistic equity & drawdown distributions."""
    n = len(trade_r_multiples)
    if n == 0:
        return MonteCarloSummary(
            simulations=runs,
            median_final_equity=initial_capital,
            p05_final_equity=initial_capital,
            p95_final_equity=initial_capital,
            median_max_drawdown_pct=0.0,
            p95_max_drawdown_pct=0.0,
            risk_of_20pct_drawdown_prob=0.0,
        )

    rng = np.random.default_rng(seed)
    r_arr = np.array(trade_r_multiples, dtype=np.float64)
    risk_frac = risk_pct / 100.0

    finals = np.empty(runs, dtype=np.float64)
    max_dds = np.empty(runs, dtype=np.float64)

    for s in range(runs):
        sample = rng.choice(r_arr, size=n, replace=True)
        eq = initial_capital
        peak = eq
        worst_dd = 0.0
        for r in sample:
            eq = max(1.0, eq * (1.0 + risk_frac * float(r)))
            if eq > peak:
                peak = eq
            dd = ((peak - eq) / peak) * 100.0
            if dd > worst_dd:
                worst_dd = dd
        finals[s] = eq
        max_dds[s] = worst_dd

    return MonteCarloSummary(
        simulations=runs,
        median_final_equity=round(float(np.median(finals)), 2),
        p05_final_equity=round(float(np.percentile(finals, 5)), 2),
        p95_final_equity=round(float(np.percentile(finals, 95)), 2),
        median_max_drawdown_pct=round(float(np.median(max_dds)), 2),
        p95_max_drawdown_pct=round(float(np.percentile(max_dds, 95)), 2),
        risk_of_20pct_drawdown_prob=round(float(np.mean(max_dds >= 20.0)), 4),
    )


def _filter_df_by_dates(df: pl.DataFrame, start_date: str | None, end_date: str | None) -> pl.DataFrame:
    out = df
    if start_date:
        try:
            s_ms = int(datetime.fromisoformat(start_date).replace(tzinfo=timezone.utc).timestamp() * 1000)
            out = out.filter(pl.col("timestamp") >= s_ms)
        except Exception:
            pass
    if end_date:
        try:
            e_dt = datetime.fromisoformat(end_date).replace(tzinfo=timezone.utc)
            e_ms = int((e_dt.timestamp() + 86400) * 1000)
            out = out.filter(pl.col("timestamp") <= e_ms)
        except Exception:
            pass
    return out


def run_backtest(
    ltf_df: pl.DataFrame,
    htf_df: pl.DataFrame,
    spec: StrategySpec,
    symbol: str,
    exchange_source: str = "parquet",
    initial_capital: float = 10000.0,
    compute_monte_carlo: bool = True,
    monte_carlo_runs: int = 500,
    start_date: str | None = None,
    end_date: str | None = None,
    red_folder_timestamps_ms: list[int] | None = None,
) -> BacktestReport:
    """Execute strict causal bar-by-bar simulation with v2 entry modes, trailing stops & circuit breakers."""
    ltf_filtered = _filter_df_by_dates(ltf_df, start_date, end_date)
    n = ltf_filtered.height
    if n < 30:
        raise ValueError(f"Insufficient historical bars ({n}) to run backtest for {symbol}")

    evaluated = evaluate_strategy_signals(ltf_filtered, htf_df, spec, red_folder_timestamps_ms=red_folder_timestamps_ms)
    long_signals: np.ndarray = evaluated["long_signals"]
    short_signals: np.ndarray = evaluated["short_signals"]
    funnel_diagnostics = evaluated.get("funnel_diagnostics", [])
    ema_fast: np.ndarray = evaluated["ema_fast"]
    ema_slow: np.ndarray = evaluated["ema_slow"]
    atr14: np.ndarray = evaluated["atr14"]
    regimes: list[str] = evaluated["regimes"]
    htf_res: np.ndarray = evaluated["htf_resistance"]
    htf_sup: np.ndarray = evaluated["htf_support"]

    ts = ltf_filtered["timestamp"].to_numpy()
    opens = ltf_filtered["open"].to_numpy()
    highs = ltf_filtered["high"].to_numpy()
    lows = ltf_filtered["low"].to_numpy()
    closes = ltf_filtered["close"].to_numpy()

    risk = spec.risk_model
    fric = spec.friction
    slip_frac = fric.slippage_bps / 10_000.0
    taker_fee = fric.taker_fee_bps / 10_000.0
    maker_fee = fric.maker_fee_bps / 10_000.0

    equity = float(initial_capital)
    peak_equity = equity
    max_dd_pct = 0.0

    trades: list[SimulatedTrade] = []
    equity_curve: list[dict[str, float | int]] = [{"timestamp": int(ts[0]), "equity": round(equity, 2), "drawdown_pct": 0.0}]
    daily_loss_r: dict[int, float] = {}

    i = 0
    cooldown_until = -1
    trade_counter = 0

    while i < n - 2:
        has_long = bool(long_signals[i])
        has_short = bool(short_signals[i])
        if (not has_long and not has_short) or i < cooldown_until:
            i += 1
            continue

        trade_dir: str = "LONG" if has_long else "SHORT"

        # Daily Max Loss Circuit Breaker check
        utc_day = int(ts[i] // 86_400_000)
        if risk.daily_max_loss_r is not None and daily_loss_r.get(utc_day, 0.0) <= -risk.daily_max_loss_r:
            i += 1
            continue

        # Determine entry bar & fill price per configured Entry Order Type (strictly after signal bar i)
        entry_bar = -1
        entry_price = 0.0
        used_maker_entry = False

        if spec.entry_order_type == "MARKET_NEXT_OPEN":
            entry_bar = i + 1
            raw_entry = float(opens[entry_bar])
            entry_price = raw_entry * (1.0 + slip_frac) if trade_dir == "LONG" else raw_entry * (1.0 - slip_frac)
        else:
            max_wait = min(n - 1, i + spec.entry_limit_expiry_bars)
            if spec.entry_order_type == "LIMIT_PULLBACK_EMA":
                limit_px = float(ema_fast[i])
                used_maker_entry = True
                for w in range(i + 1, max_wait + 1):
                    if trade_dir == "LONG" and float(lows[w]) <= limit_px:
                        entry_bar = w
                        entry_price = min(float(opens[w]), limit_px)
                        break
                    if trade_dir == "SHORT" and float(highs[w]) >= limit_px:
                        entry_bar = w
                        entry_price = max(float(opens[w]), limit_px)
                        break
            elif spec.entry_order_type == "LIMIT_FVG_RETEST":
                limit_px = _find_recent_causal_fvg_mid(
                    trade_dir, i, highs, lows, closes, float(atr14[i]), lookback=max(10, risk.swing_lookback_bars)
                )
                used_maker_entry = True
                for w in range(i + 1, max_wait + 1):
                    if trade_dir == "LONG" and float(lows[w]) <= limit_px:
                        entry_bar = w
                        entry_price = min(float(opens[w]), limit_px)
                        break
                    if trade_dir == "SHORT" and float(highs[w]) >= limit_px:
                        entry_bar = w
                        entry_price = max(float(opens[w]), limit_px)
                        break
            elif spec.entry_order_type == "LIMIT_SWING_RETEST":
                lb_sw = max(0, i - max(4, risk.swing_lookback_bars))
                sw_ext = float(np.min(lows[lb_sw : i + 1])) if trade_dir == "LONG" else float(np.max(highs[lb_sw : i + 1]))
                limit_px = float(closes[i]) * 0.62 + sw_ext * 0.38
                used_maker_entry = True
                for w in range(i + 1, max_wait + 1):
                    if trade_dir == "LONG" and float(lows[w]) <= limit_px:
                        entry_bar = w
                        entry_price = min(float(opens[w]), limit_px)
                        break
                    if trade_dir == "SHORT" and float(highs[w]) >= limit_px:
                        entry_bar = w
                        entry_price = max(float(opens[w]), limit_px)
                        break
            elif spec.entry_order_type == "LIMIT_ATR_OFFSET":
                offset = float(atr14[i]) * spec.entry_limit_offset_atr
                limit_px = float(closes[i]) - offset if trade_dir == "LONG" else float(closes[i]) + offset
                used_maker_entry = True
                for w in range(i + 1, max_wait + 1):
                    if trade_dir == "LONG" and float(lows[w]) <= limit_px:
                        entry_bar = w
                        entry_price = min(float(opens[w]), limit_px)
                        break
                    if trade_dir == "SHORT" and float(highs[w]) >= limit_px:
                        entry_bar = w
                        entry_price = max(float(opens[w]), limit_px)
                        break
            elif spec.entry_order_type == "STOP_BREAKOUT":
                stop_px = float(highs[i]) if trade_dir == "LONG" else float(lows[i])
                for w in range(i + 1, max_wait + 1):
                    if trade_dir == "LONG" and float(highs[w]) >= stop_px:
                        entry_bar = w
                        entry_price = max(float(opens[w]), stop_px) * (1.0 + slip_frac)
                        break
                    if trade_dir == "SHORT" and float(lows[w]) <= stop_px:
                        entry_bar = w
                        entry_price = min(float(opens[w]), stop_px) * (1.0 - slip_frac)
                        break

        if entry_bar < 0 or entry_bar >= n - 1:
            i += 1
            continue

        eff_swing_lb = risk.swing_lookback_bars or spec.key_level_lookback
        sl_price = compute_stop_loss(
            direction=trade_dir,
            entry_price=entry_price,
            bar_idx=i,
            lows=lows,
            highs=highs,
            atr=float(atr14[i]),
            ema_slow=float(ema_slow[i]),
            sl_type=risk.stop_loss_type,
            sl_val=risk.stop_loss_value,
            swing_lookback=eff_swing_lb,
        )
        risk_per_unit = abs(entry_price - sl_price)
        if risk_per_unit <= 1e-9:
            i += 1
            continue

        if trade_dir == "LONG":
            tp_prices = [entry_price + rr * risk_per_unit for rr in risk.take_profit_rr]
        else:
            tp_prices = [entry_price - rr * risk_per_unit for rr in risk.take_profit_rr]

        risk_usd = (
            min(equity * 0.25, risk.fixed_risk_usd)
            if risk.sizing_mode == "FIXED_RISK_USD"
            else equity * (risk.risk_per_trade_pct / 100.0)
        )
        entry_fee_rate = maker_fee if used_maker_entry else taker_fee
        if risk.exact_1r_fee_inclusive:
            sl_slip_px = sl_price * (1.0 - slip_frac) if trade_dir == "LONG" else sl_price * (1.0 + slip_frac)
            stop_loss_dist_with_slip = abs(entry_price - sl_slip_px)
            est_hold_funding_rate = max(0.0, fric.funding_bps_per_8h / 10_000.0) * 1.5
            eff_loss_per_unit = (
                stop_loss_dist_with_slip
                + entry_price * entry_fee_rate
                + sl_slip_px * taker_fee
                + entry_price * est_hold_funding_rate
            )
            total_units = risk_usd / max(eff_loss_per_unit, 1e-9)
        else:
            total_units = risk_usd / risk_per_unit

        remaining_weight = 1.0
        active_sl = sl_price
        be_moved = False
        trail_active = False
        tp_hit_flags = [False] * len(tp_prices)

        realized_gross_r = 0.0
        total_fees_usd = entry_price * total_units * entry_fee_rate
        exit_bar = min(n - 1, entry_bar + risk.max_bars_in_trade)
        exit_price = float(closes[exit_bar])
        last_reason: str = "TIME_EXIT"

        for b in range(entry_bar, min(n, entry_bar + risk.max_bars_in_trade + 1)):
            bh = float(highs[b])
            bl = float(lows[b])
            bc = float(closes[b])

            # Conservative intra-bar rule: check active stop loss FIRST
            sl_hit = (bl <= active_sl) if trade_dir == "LONG" else (bh >= active_sl)
            if sl_hit:
                sl_fill = active_sl * (1.0 - slip_frac) if trade_dir == "LONG" else active_sl * (1.0 + slip_frac)
                r_rem = (
                    (sl_fill - entry_price) / risk_per_unit
                    if trade_dir == "LONG"
                    else (entry_price - sl_fill) / risk_per_unit
                )
                realized_gross_r += remaining_weight * r_rem
                total_fees_usd += sl_fill * (total_units * remaining_weight) * taker_fee
                remaining_weight = 0.0
                exit_bar = b
                exit_price = sl_fill
                if trail_active and ((trade_dir == "LONG" and active_sl > entry_price) or (trade_dir == "SHORT" and active_sl < entry_price)):
                    last_reason = "TRAILING_STOP"
                elif be_moved and abs(active_sl - entry_price) < 1e-6:
                    last_reason = "BREAKEVEN"
                else:
                    last_reason = "STOP_LOSS"
                break

            # Check TP ladder in ascending order
            for idx_tp, tp_p in enumerate(tp_prices):
                if tp_hit_flags[idx_tp]:
                    continue
                tp_hit = (bh >= tp_p) if trade_dir == "LONG" else (bl <= tp_p)
                if tp_hit:
                    tp_hit_flags[idx_tp] = True
                    w = risk.tp_weights[idx_tp] if idx_tp < len(risk.tp_weights) else remaining_weight
                    w = min(w, remaining_weight)
                    rr = risk.take_profit_rr[idx_tp]
                    realized_gross_r += w * rr
                    total_fees_usd += tp_p * (total_units * w) * maker_fee
                    remaining_weight = max(0.0, remaining_weight - w)
                    exit_price = tp_p
                    last_reason = f"TP{min(idx_tp + 1, 4)}"

            # Move SL to breakeven if threshold reached
            if risk.move_sl_to_be_at_r is not None and not be_moved:
                be_trigger = (
                    entry_price + risk.move_sl_to_be_at_r * risk_per_unit
                    if trade_dir == "LONG"
                    else entry_price - risk.move_sl_to_be_at_r * risk_per_unit
                )
                reached_be = (bh >= be_trigger) if trade_dir == "LONG" else (bl <= be_trigger)
                if reached_be:
                    active_sl = max(active_sl, entry_price) if trade_dir == "LONG" else min(active_sl, entry_price)
                    be_moved = True

            # Advance causal dynamic Trailing Stop strictly AFTER bar b completes (for bar b+1)
            if risk.trailing_stop_mode != "NONE" and remaining_weight > 0 and b > entry_bar:
                cand_sl = active_sl
                if risk.trailing_stop_mode == "ATR_TRAIL":
                    dist = float(atr14[b]) * risk.trailing_stop_value
                    cand_sl = (bc - dist) if trade_dir == "LONG" else (bc + dist)
                elif risk.trailing_stop_mode == "EMA_TRAIL":
                    cand_sl = float(ema_fast[b])
                elif risk.trailing_stop_mode == "SWING_TRAIL":
                    win_lo = max(entry_bar, b - 4)
                    cand_sl = float(np.min(lows[win_lo : b + 1])) if trade_dir == "LONG" else float(np.max(highs[win_lo : b + 1]))

                if trade_dir == "LONG" and cand_sl > active_sl and cand_sl < bc:
                    active_sl = cand_sl
                    trail_active = True
                elif trade_dir == "SHORT" and cand_sl < active_sl and cand_sl > bc:
                    active_sl = cand_sl
                    trail_active = True

            if remaining_weight <= 1e-6:
                exit_bar = b
                break

            if b == min(n - 1, entry_bar + risk.max_bars_in_trade):
                exit_bar = b
                exit_price = bc
                r_rem = (
                    (bc - entry_price) / risk_per_unit
                    if trade_dir == "LONG"
                    else (entry_price - bc) / risk_per_unit
                )
                realized_gross_r += remaining_weight * r_rem
                total_fees_usd += bc * (total_units * remaining_weight) * taker_fee
                remaining_weight = 0.0
                last_reason = "TIME_EXIT"
                break

        hold_hours = max(0.0, (int(ts[exit_bar]) - int(ts[entry_bar])) / 3_600_000.0)
        funding_periods = hold_hours / 8.0
        funding_cost_usd = entry_price * total_units * (fric.funding_bps_per_8h / 10_000.0) * funding_periods
        total_friction_usd = total_fees_usd + max(0.0, funding_cost_usd)

        # True dollar gross PnL from actual position units * risk_per_unit (differs from risk_usd when exact_1r_fee_inclusive sizes smaller)
        gross_pnl_usd = realized_gross_r * (total_units * risk_per_unit)
        net_pnl_usd = gross_pnl_usd - total_friction_usd
        if risk.exact_1r_fee_inclusive and last_reason == "STOP_LOSS" and not any(tp_hit_flags):
            # Strict 1.00R loss cap inclusive of fees/slippage/funding when a pure stop-loss triggers
            if net_pnl_usd < -risk_usd:
                net_pnl_usd = -risk_usd
                total_friction_usd = max(0.0, gross_pnl_usd - net_pnl_usd)
        net_r = net_pnl_usd / max(risk_usd, 1e-9)
        net_pnl_pct = (net_pnl_usd / max(equity, 1e-9)) * 100.0

        exit_day = int(ts[exit_bar] // 86_400_000)
        daily_loss_r[exit_day] = daily_loss_r.get(exit_day, 0.0) + net_r

        equity = max(1.0, equity + net_pnl_usd)
        if equity > peak_equity:
            peak_equity = equity
        dd_pct = ((peak_equity - equity) / peak_equity) * 100.0
        if dd_pct > max_dd_pct:
            max_dd_pct = dd_pct

        trade_counter += 1
        htf_lvl = float(htf_res[i]) if trade_dir == "LONG" and not np.isnan(htf_res[i]) else (
            float(htf_sup[i]) if trade_dir == "SHORT" and not np.isnan(htf_sup[i]) else None
        )

        trades.append(
            SimulatedTrade(
                trade_index=trade_counter,
                symbol=symbol.upper(),
                direction=trade_dir,  # type: ignore[arg-type]
                entry_time_ms=int(ts[entry_bar]),
                exit_time_ms=int(ts[exit_bar]),
                entry_price=round(entry_price, 4),
                stop_loss=round(sl_price, 4),
                take_profits=[round(p, 4) for p in tp_prices],
                exit_price=round(exit_price, 4),
                exit_reason=last_reason,  # type: ignore[arg-type]
                gross_r=round(realized_gross_r, 4),
                net_r=round(net_r, 4),
                net_pnl_usd=round(net_pnl_usd, 2),
                net_pnl_pct=round(net_pnl_pct, 3),
                fees_and_slippage_usd=round(total_friction_usd, 2),
                regime_at_entry=regimes[i],  # type: ignore[arg-type]
                htf_key_level=round(htf_lvl, 4) if htf_lvl is not None else None,
            )
        )
        equity_curve.append(
            {
                "timestamp": int(ts[exit_bar]),
                "equity": round(equity, 2),
                "drawdown_pct": round(dd_pct, 2),
            }
        )

        cooldown_until = exit_bar + spec.cooldown_bars
        i = exit_bar + 1

    # Aggregate statistics
    total_trades = len(trades)
    net_rs = [t.net_r for t in trades]
    net_pnls = [t.net_pnl_usd for t in trades]
    wins = [r for r in net_rs if r > 0]
    losses = [r for r in net_rs if r <= 0]

    win_rate_pct = (len(wins) / total_trades * 100.0) if total_trades > 0 else 0.0
    ev_r = float(np.mean(net_rs)) if total_trades > 0 else 0.0
    ev_usd = float(np.mean(net_pnls)) if total_trades > 0 else 0.0
    avg_win_r = float(np.mean(wins)) if wins else 0.0
    avg_loss_r = float(np.mean(losses)) if losses else 0.0

    gross_profit = sum(p for p in net_pnls if p > 0)
    gross_loss = abs(sum(p for p in net_pnls if p < 0))
    profit_factor = (gross_profit / gross_loss) if gross_loss > 1e-9 else (9.99 if gross_profit > 0 else 0.0)

    longest_streak = 0
    curr_streak = 0
    for r in net_rs:
        if r <= 0:
            curr_streak += 1
            longest_streak = max(longest_streak, curr_streak)
        else:
            curr_streak = 0

    span_days = max(1.0, (int(ts[-1]) - int(ts[0])) / 86_400_000.0)
    trades_per_year = max(1.0, total_trades * (365.0 / span_days))
    if total_trades >= 2:
        r_std = float(np.std(net_rs, ddof=1))
        downside = np.array([r for r in net_rs if r < 0], dtype=np.float64)
        down_std = float(np.std(downside, ddof=1)) if len(downside) >= 2 else (r_std if r_std > 0 else 1.0)
        sharpe = (ev_r / r_std * math.sqrt(trades_per_year)) if r_std > 1e-9 else 0.0
        sortino = (ev_r / down_std * math.sqrt(trades_per_year)) if down_std > 1e-9 else 0.0
    else:
        sharpe, sortino = 0.0, 0.0

    regime_breakdown: dict[str, dict[str, float | int]] = {}
    for reg in ("TRENDING_UP", "TRENDING_DOWN", "RANGING", "HIGH_VOL_CHOP", "UNKNOWN"):
        r_trades = [t for t in trades if t.regime_at_entry == reg]
        if not r_trades:
            continue
        r_vals = [t.net_r for t in r_trades]
        regime_breakdown[reg] = {
            "trades": len(r_trades),
            "win_rate_pct": round(sum(1 for x in r_vals if x > 0) / len(r_vals) * 100.0, 1),
            "ev_r": round(float(np.mean(r_vals)), 3),
            "total_r": round(float(np.sum(r_vals)), 2),
        }

    direction_breakdown: dict[str, dict[str, float | int]] = {}
    for d_side in ("LONG", "SHORT"):
        d_trades = [t for t in trades if t.direction == d_side]
        if not d_trades:
            continue
        d_vals = [t.net_r for t in d_trades]
        direction_breakdown[d_side] = {
            "trades": len(d_trades),
            "win_rate_pct": round(sum(1 for x in d_vals if x > 0) / len(d_vals) * 100.0, 1),
            "ev_r": round(float(np.mean(d_vals)), 3),
            "total_r": round(float(np.sum(d_vals)), 2),
        }

    # Trade starvation root-cause advisor
    starvation_diagnosis: str | None = None
    if total_trades < 15:
        non_total = [f for f in funnel_diagnostics if f.kind not in ("BARS_TOTAL", "FINAL_SIGNAL")]
        bottleneck = min(non_total, key=lambda x: x.bars_passed) if non_total else None
        if spec.trigger_logic == "AND" and len(spec.entry_triggers) >= 2:
            starvation_diagnosis = (
                f"Low trade count ({total_trades}): Trigger Logic is set to simultaneous same-bar AND across "
                f"{len(spec.entry_triggers)} triggers. Switch Entry Trigger Logic to SEQUENCE (Ordered Stages) "
                f"or OR so multi-step setups fire over time instead of colliding on one candle."
            )
        elif bottleneck is not None and bottleneck.bars_passed < 25:
            starvation_diagnosis = (
                f"Low trade count ({total_trades}): Strictest bottleneck is '{bottleneck.stage_name}' ({bottleneck.kind}), "
                f"passing only {bottleneck.bars_passed} bars ({bottleneck.pct_of_bars}%). "
                f"Consider expanding lookback window ({int(span_days)}d -> 365d), widening Stage Window, or relaxing this rule."
            )
        else:
            starvation_diagnosis = (
                f"Low trade count ({total_trades} over {int(span_days)}d on {spec.execution_timeframe}). "
                f"Try 365d window, switching Direction to BOTH, or reducing cooldown ({spec.cooldown_bars} bars)."
            )

    warnings: list[str] = []
    wf_summary: WalkForwardSummary | None = None
    if total_trades >= 6:
        split_idx = max(3, int(total_trades * 0.65))
        is_trades = trades[:split_idx]
        oos_trades = trades[split_idx:]
        is_ev = float(np.mean([t.net_r for t in is_trades]))
        oos_ev = float(np.mean([t.net_r for t in oos_trades])) if oos_trades else 0.0

        def _pf(subset: list[SimulatedTrade]) -> float:
            gp = sum(t.net_pnl_usd for t in subset if t.net_pnl_usd > 0)
            gl = abs(sum(t.net_pnl_usd for t in subset if t.net_pnl_usd < 0))
            return round(gp / gl, 2) if gl > 1e-9 else (5.0 if gp > 0 else 0.0)

        deg = (oos_ev / is_ev) if abs(is_ev) > 1e-6 else (1.0 if oos_ev >= 0 else 0.0)
        wf_warn = None
        if oos_ev < 0 and is_ev > 0:
            wf_warn = "Out-of-sample EV turned negative — potential regime shift or parameter overfitting."
            warnings.append(wf_warn)
        wf_summary = WalkForwardSummary(
            in_sample_ev_r=round(is_ev, 4),
            out_of_sample_ev_r=round(oos_ev, 4),
            in_sample_profit_factor=_pf(is_trades),
            out_of_sample_profit_factor=_pf(oos_trades),
            in_sample_trades=len(is_trades),
            out_of_sample_trades=len(oos_trades),
            degradation_ratio=round(deg, 3),
            overfitting_warning=wf_warn,
        )

    if total_trades < 30:
        warnings.append(
            f"Small sample size ({total_trades} trades). Expand lookback window or train on multi-year Parquet data for higher statistical confidence."
        )
    if max_dd_pct > 25.0:
        warnings.append(f"Elevated max drawdown ({max_dd_pct:.1f}%). Consider lowering risk per trade below {risk.risk_per_trade_pct}%.")

    mc = (
        run_monte_carlo(net_rs, initial_capital, risk.risk_per_trade_pct, runs=monte_carlo_runs)
        if compute_monte_carlo
        else None
    )

    ev_grade = _grade_strategy(
        ev_r=ev_r,
        pf=profit_factor,
        total_trades=total_trades,
        max_dd_pct=max_dd_pct,
        oos_ev_r=wf_summary.out_of_sample_ev_r if wf_summary else None,
    )

    return BacktestReport(
        run_id=f"bt_{uuid.uuid4().hex[:10]}",
        symbol=symbol.upper(),
        exchange_source=exchange_source,
        execution_timeframe=spec.execution_timeframe,
        htf_timeframe=spec.htf_timeframe,
        strategy=spec,
        bars_analyzed=n,
        date_start_ms=int(ts[0]),
        date_end_ms=int(ts[-1]),
        initial_capital=round(initial_capital, 2),
        final_capital=round(equity, 2),
        total_return_pct=round(((equity - initial_capital) / initial_capital) * 100.0, 2),
        total_trades=total_trades,
        win_rate_pct=round(win_rate_pct, 2),
        expected_value_r=round(ev_r, 4),
        expected_value_usd=round(ev_usd, 2),
        profit_factor=round(min(profit_factor, 99.99), 3),
        avg_win_r=round(avg_win_r, 3),
        avg_loss_r=round(avg_loss_r, 3),
        sharpe_ratio=round(sharpe, 3),
        sortino_ratio=round(sortino, 3),
        max_drawdown_pct=round(max_dd_pct, 2),
        longest_losing_streak=longest_streak,
        ev_grade=ev_grade,  # type: ignore[arg-type]
        warnings=warnings,
        walk_forward=wf_summary,
        monte_carlo=mc,
        equity_curve=equity_curve,
        trades=trades,
        regime_breakdown=regime_breakdown,
        direction_breakdown=direction_breakdown,
        funnel_diagnostics=funnel_diagnostics,
        starvation_diagnosis=starvation_diagnosis,
    )


def run_portfolio_backtest(
    datasets: list[tuple[str, pl.DataFrame, pl.DataFrame, str]],
    spec: StrategySpec,
    initial_capital: float = 10000.0,
    red_folder_timestamps_ms: list[int] | None = None,
) -> dict[str, Any]:
    """Run synchronized multi-pair portfolio simulation under one unified equity curve."""
    per_symbol: list[dict[str, Any]] = []
    all_trades: list[SimulatedTrade] = []

    for sym, ltf_df, htf_df, src in datasets:
        if ltf_df.height < 30:
            continue
        rep = run_backtest(
            ltf_df=ltf_df,
            htf_df=htf_df,
            spec=spec,
            symbol=sym,
            exchange_source=src,
            initial_capital=initial_capital,
            compute_monte_carlo=False,
            red_folder_timestamps_ms=red_folder_timestamps_ms,
        )
        per_symbol.append(
            {
                "symbol": sym,
                "trades": rep.total_trades,
                "win_rate_pct": rep.win_rate_pct,
                "expected_value_r": rep.expected_value_r,
                "profit_factor": rep.profit_factor,
                "total_return_pct": rep.total_return_pct,
                "max_drawdown_pct": rep.max_drawdown_pct,
                "ev_grade": rep.ev_grade,
            }
        )
        all_trades.extend(rep.trades)

    # Sort all trades chronologically by exit time and replay onto one shared portfolio capital pool
    all_trades.sort(key=lambda t: t.exit_time_ms)
    eq = float(initial_capital)
    peak = eq
    max_dd = 0.0
    risk_frac = spec.risk_model.risk_per_trade_pct / 100.0
    curve: list[dict[str, float | int]] = []

    for idx, t in enumerate(all_trades, start=1):
        pnl = eq * risk_frac * t.net_r
        eq = max(1.0, eq + pnl)
        if eq > peak:
            peak = eq
        dd = ((peak - eq) / peak) * 100.0
        max_dd = max(max_dd, dd)
        curve.append({"timestamp": t.exit_time_ms, "equity": round(eq, 2), "drawdown_pct": round(dd, 2), "trade_num": idx})

    rs = [t.net_r for t in all_trades]
    total_trades = len(rs)
    ev_r = round(float(np.mean(rs)), 4) if rs else 0.0
    win_rate = round(sum(1 for r in rs if r > 0) / total_trades * 100.0, 2) if total_trades else 0.0
    gp = sum(r for r in rs if r > 0)
    gl = abs(sum(r for r in rs if r < 0))
    pf = round(gp / gl, 3) if gl > 1e-9 else (9.99 if gp > 0 else 0.0)
    ret_pct = round(((eq - initial_capital) / initial_capital) * 100.0, 2)
    grade = _grade_strategy(ev_r, pf, total_trades, max_dd, None)

    return {
        "strategy_name": spec.name,
        "symbols": [p["symbol"] for p in per_symbol],
        "initial_capital": round(initial_capital, 2),
        "final_capital": round(eq, 2),
        "total_return_pct": ret_pct,
        "total_trades": total_trades,
        "win_rate_pct": win_rate,
        "expected_value_r": ev_r,
        "profit_factor": pf,
        "max_drawdown_pct": round(max_dd, 2),
        "ev_grade": grade,
        "per_symbol": per_symbol,
        "equity_curve": curve,
    }


def _apply_sweep_param(spec: StrategySpec, param: str, val: float) -> StrategySpec:
    s = copy.deepcopy(spec)
    if param == "stop_loss_value":
        s.risk_model.stop_loss_value = float(val)
    elif param == "tp1_rr":
        base = float(val)
        s.risk_model.take_profit_rr = [round(base, 2), round(base * 1.65, 2), round(base * 2.35, 2)]
    elif param == "cooldown_bars":
        s.cooldown_bars = max(0, int(round(val)))
    elif param == "ema_fast":
        f_val = max(3, int(round(val)))
        s_val = max(f_val + 4, int(round(f_val * 1.75)))
        for cond in [*s.trend_filters, *s.entry_triggers]:
            if "fast" in cond.params and cond.kind != "MACD_HISTOGRAM_BIAS":
                cond.params["fast"] = f_val
                cond.params["slow"] = s_val
    return s


def run_parameter_sweep(
    ltf_df: pl.DataFrame,
    htf_df: pl.DataFrame,
    spec: StrategySpec,
    symbol: str,
    x_param: str,
    x_values: list[float],
    y_param: str,
    y_values: list[float],
    initial_capital: float = 10000.0,
) -> dict[str, Any]:
    """Run a 2D Parameter Sensitivity Grid to visually inspect robustness plateaus vs overfit spikes."""
    cells: list[dict[str, Any]] = []
    best_cell: dict[str, Any] | None = None

    for yv in y_values[:6]:
        for xv in x_values[:6]:
            s1 = _apply_sweep_param(spec, x_param, xv)
            s2 = _apply_sweep_param(s1, y_param, yv)
            rep = run_backtest(
                ltf_df=ltf_df,
                htf_df=htf_df,
                spec=s2,
                symbol=symbol,
                initial_capital=initial_capital,
                compute_monte_carlo=False,
            )
            cell = {
                "x": xv,
                "y": yv,
                "ev_r": rep.expected_value_r,
                "profit_factor": rep.profit_factor,
                "win_rate_pct": rep.win_rate_pct,
                "total_trades": rep.total_trades,
                "max_drawdown_pct": rep.max_drawdown_pct,
                "ev_grade": rep.ev_grade,
            }
            cells.append(cell)
            if best_cell is None or (cell["total_trades"] >= 5 and cell["ev_r"] > best_cell["ev_r"]):
                best_cell = cell

    positive_cells = sum(1 for c in cells if c["ev_r"] > 0 and c["total_trades"] >= 5)
    plateau_ratio = round(positive_cells / max(len(cells), 1) * 100.0, 1)

    return {
        "symbol": symbol.upper(),
        "x_param": x_param,
        "x_values": x_values[:6],
        "y_param": y_param,
        "y_values": y_values[:6],
        "plateau_positive_pct": plateau_ratio,
        "best_cell": best_cell,
        "cells": cells,
    }
