"""Institutional-grade anti-lookahead crypto strategy backtesting engine.

Key guarantees:
- Strict causal indicator & HTF-close alignment (zero future peeking).
- Conservative intra-bar execution (if SL and TP fall inside the same bar, SL is assumed hit first).
- Realistic fees (maker/taker), slippage, and perp funding drag.
- Walk-Forward out-of-sample split + Monte Carlo bootstrap drawdown distribution.
"""

from __future__ import annotations

import math
import uuid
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
) -> float:
    """Compute causal stop-loss level bounded to realistic volatility distance."""
    min_dist = max(entry_price * 0.0025, atr * 0.5)
    max_dist = max(entry_price * 0.06, atr * 4.5)

    if sl_type == "FIXED_PCT":
        dist = entry_price * (sl_val / 100.0)
    elif sl_type == "ATR_MULTIPLE":
        dist = atr * sl_val
    elif sl_type == "EMA_INVALIDATION":
        dist = abs(entry_price - ema_slow) + atr * 0.35
    else:  # SWING_STRUCTURE
        lb = max(0, bar_idx - 10)
        if direction == "LONG":
            swing_low = float(np.min(lows[lb : bar_idx + 1]))
            dist = (entry_price - swing_low) + atr * 0.25
        else:
            swing_high = float(np.max(highs[lb : bar_idx + 1]))
            dist = (swing_high - entry_price) + atr * 0.25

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


def run_backtest(
    ltf_df: pl.DataFrame,
    htf_df: pl.DataFrame,
    spec: StrategySpec,
    symbol: str,
    exchange_source: str = "parquet",
    initial_capital: float = 10000.0,
    compute_monte_carlo: bool = True,
    monte_carlo_runs: int = 500,
) -> BacktestReport:
    """Execute strict causal bar-by-bar simulation with realistic fees, slippage, and partial TPs."""
    n = ltf_df.height
    if n < 30:
        raise ValueError(f"Insufficient historical bars ({n}) to run backtest for {symbol}")

    evaluated = evaluate_strategy_signals(ltf_df, htf_df, spec)
    signals: np.ndarray = evaluated["signals"]  # type: ignore[assignment]
    ema_slow: np.ndarray = evaluated["ema_slow"]  # type: ignore[assignment]
    atr14: np.ndarray = evaluated["atr14"]  # type: ignore[assignment]
    regimes: list[str] = evaluated["regimes"]  # type: ignore[assignment]
    htf_res: np.ndarray = evaluated["htf_resistance"]  # type: ignore[assignment]
    htf_sup: np.ndarray = evaluated["htf_support"]  # type: ignore[assignment]

    ts = ltf_df["timestamp"].to_numpy()
    opens = ltf_df["open"].to_numpy()
    highs = ltf_df["high"].to_numpy()
    lows = ltf_df["low"].to_numpy()
    closes = ltf_df["close"].to_numpy()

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

    i = 0
    cooldown_until = -1
    trade_counter = 0

    while i < n - 2:
        if not signals[i] or i < cooldown_until:
            i += 1
            continue

        # Enter conservatively at NEXT bar open (zero same-bar close/fill illusion)
        entry_bar = i + 1
        raw_entry = float(opens[entry_bar])
        entry_price = raw_entry * (1.0 + slip_frac) if spec.direction == "LONG" else raw_entry * (1.0 - slip_frac)

        sl_price = compute_stop_loss(
            direction=spec.direction,
            entry_price=entry_price,
            bar_idx=i,
            lows=lows,
            highs=highs,
            atr=float(atr14[i]),
            ema_slow=float(ema_slow[i]),
            sl_type=risk.stop_loss_type,
            sl_val=risk.stop_loss_value,
        )
        risk_per_unit = abs(entry_price - sl_price)
        if risk_per_unit <= 1e-9:
            i += 1
            continue

        if spec.direction == "LONG":
            tp_prices = [entry_price + rr * risk_per_unit for rr in risk.take_profit_rr]
        else:
            tp_prices = [entry_price - rr * risk_per_unit for rr in risk.take_profit_rr]

        risk_usd = equity * (risk.risk_per_trade_pct / 100.0)
        total_units = risk_usd / risk_per_unit
        remaining_weight = 1.0
        active_sl = sl_price
        be_moved = False
        tp_hit_flags = [False] * len(tp_prices)

        realized_gross_r = 0.0
        total_fees_usd = entry_price * total_units * taker_fee
        exit_bar = min(n - 1, entry_bar + risk.max_bars_in_trade)
        exit_price = float(closes[exit_bar])
        last_reason: str = "TIME_EXIT"

        for b in range(entry_bar, min(n, entry_bar + risk.max_bars_in_trade + 1)):
            bh = float(highs[b])
            bl = float(lows[b])
            bc = float(closes[b])

            # Conservative intra-bar rule: check stop loss FIRST
            sl_hit = (bl <= active_sl) if spec.direction == "LONG" else (bh >= active_sl)
            if sl_hit:
                sl_fill = active_sl * (1.0 - slip_frac) if spec.direction == "LONG" else active_sl * (1.0 + slip_frac)
                r_rem = (
                    (sl_fill - entry_price) / risk_per_unit
                    if spec.direction == "LONG"
                    else (entry_price - sl_fill) / risk_per_unit
                )
                realized_gross_r += remaining_weight * r_rem
                total_fees_usd += sl_fill * (total_units * remaining_weight) * taker_fee
                remaining_weight = 0.0
                exit_bar = b
                exit_price = sl_fill
                last_reason = "BREAKEVEN" if be_moved and abs(active_sl - entry_price) < 1e-6 else "STOP_LOSS"
                break

            # Check TP ladder in ascending order
            for idx_tp, tp_p in enumerate(tp_prices):
                if tp_hit_flags[idx_tp]:
                    continue
                tp_hit = (bh >= tp_p) if spec.direction == "LONG" else (bl <= tp_p)
                if tp_hit:
                    tp_hit_flags[idx_tp] = True
                    w = risk.tp_weights[idx_tp] if idx_tp < len(risk.tp_weights) else remaining_weight
                    w = min(w, remaining_weight)
                    rr = risk.take_profit_rr[idx_tp]
                    realized_gross_r += w * rr
                    total_fees_usd += tp_p * (total_units * w) * maker_fee
                    remaining_weight = max(0.0, remaining_weight - w)
                    exit_price = tp_p
                    last_reason = f"TP{min(idx_tp + 1, 3)}"

            # Move SL to breakeven if threshold reached
            if risk.move_sl_to_be_at_r is not None and not be_moved:
                be_trigger = (
                    entry_price + risk.move_sl_to_be_at_r * risk_per_unit
                    if spec.direction == "LONG"
                    else entry_price - risk.move_sl_to_be_at_r * risk_per_unit
                )
                reached_be = (bh >= be_trigger) if spec.direction == "LONG" else (bl <= be_trigger)
                if reached_be:
                    active_sl = entry_price
                    be_moved = True

            if remaining_weight <= 1e-6:
                exit_bar = b
                break

            if b == min(n - 1, entry_bar + risk.max_bars_in_trade):
                exit_bar = b
                exit_price = bc
                r_rem = (
                    (bc - entry_price) / risk_per_unit
                    if spec.direction == "LONG"
                    else (entry_price - bc) / risk_per_unit
                )
                realized_gross_r += remaining_weight * r_rem
                total_fees_usd += bc * (total_units * remaining_weight) * taker_fee
                remaining_weight = 0.0
                last_reason = "TIME_EXIT"
                break

        # Funding drag approximation over hold duration
        hold_hours = max(0.0, (int(ts[exit_bar]) - int(ts[entry_bar])) / 3_600_000.0)
        funding_periods = hold_hours / 8.0
        funding_cost_usd = entry_price * total_units * (fric.funding_bps_per_8h / 10_000.0) * funding_periods
        total_friction_usd = total_fees_usd + max(0.0, funding_cost_usd)

        gross_pnl_usd = realized_gross_r * risk_usd
        net_pnl_usd = gross_pnl_usd - total_friction_usd
        net_r = net_pnl_usd / max(risk_usd, 1e-9)
        net_pnl_pct = (net_pnl_usd / max(equity, 1e-9)) * 100.0

        equity = max(1.0, equity + net_pnl_usd)
        if equity > peak_equity:
            peak_equity = equity
        dd_pct = ((peak_equity - equity) / peak_equity) * 100.0
        if dd_pct > max_dd_pct:
            max_dd_pct = dd_pct

        trade_counter += 1
        htf_lvl = float(htf_res[i]) if spec.direction == "LONG" and not np.isnan(htf_res[i]) else (
            float(htf_sup[i]) if spec.direction == "SHORT" and not np.isnan(htf_sup[i]) else None
        )

        trades.append(
            SimulatedTrade(
                trade_index=trade_counter,
                symbol=symbol.upper(),
                direction=spec.direction,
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

    # Longest losing streak
    longest_streak = 0
    curr_streak = 0
    for r in net_rs:
        if r <= 0:
            curr_streak += 1
            longest_streak = max(longest_streak, curr_streak)
        else:
            curr_streak = 0

    # Trade-level Sharpe & Sortino (annualized by observed trades/year)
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

    # Regime breakdown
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

    # Walk-Forward In-Sample (65%) vs Out-of-Sample (35%) split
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
    )
