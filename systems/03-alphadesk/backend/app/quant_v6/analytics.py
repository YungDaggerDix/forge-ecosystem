"""Quant v6 Advanced Analytics Engine (Roadmap #002, #004, #007, #015, #016, #017, #020, #026, #027, #028, #029, #033, #034, #035, #060, #066, #067, #068, #069, #298, #317).

All statistical calculations are deterministic, zero-lookahead, and unit-tested.
"""

from __future__ import annotations

from datetime import datetime, timezone
import math
from typing import Any

import numpy as np
import polars as pl
from scipy import stats

from packages.shared_schemas.alphadesk import BacktestReport, SimulatedTrade, StrategySpec


def _session_label(ts_ms: int) -> str:
    hr = datetime.fromtimestamp(ts_ms / 1000.0, tz=timezone.utc).hour
    if 0 <= hr < 7:
        return "ASIA"
    if 7 <= hr < 13:
        return "LONDON"
    if 13 <= hr < 21:
        return "NEW_YORK"
    return "OFF_HOURS"


def compute_deflated_sharpe_and_pbo(
    trades: list[SimulatedTrade],
    n_trials: int = 12,
) -> dict[str, Any]:
    """Bailey & Lopez de Prado Deflated Sharpe Ratio (DSR) + Combinatorial PBO proxy (#004)."""
    n = len(trades)
    if n < 5:
        return {
            "sample_size": n,
            "raw_sharpe_per_trade": 0.0,
            "deflated_sharpe_prob": 0.0,
            "pbo_overfit_risk_pct": 100.0,
            "skewness": 0.0,
            "kurtosis": 3.0,
            "verdict": "INSUFFICIENT_SAMPLE",
        }

    r_vals = np.array([float(t.net_r) for t in trades], dtype=np.float64)
    mean_r = float(np.mean(r_vals))
    std_r = float(np.std(r_vals, ddof=1))
    sr = mean_r / max(std_r, 1e-6)
    skew = float(stats.skew(r_vals)) if n >= 8 else 0.0
    kurt = float(stats.kurtosis(r_vals, fisher=False)) if n >= 8 else 3.0

    # Expected maximum Sharpe under null across `n_trials` strategy trials
    euler_gamma = 0.5772156649
    nt = max(2, int(n_trials))
    sr0 = math.sqrt(1.0 / max(n - 1, 1)) * (
        (1.0 - euler_gamma) * float(stats.norm.ppf(1.0 - 1.0 / nt))
        + euler_gamma * float(stats.norm.ppf(1.0 - 1.0 / (nt * math.e)))
    )
    denom_sq = max(1e-6, 1.0 - skew * sr + ((kurt - 1.0) / 4.0) * (sr ** 2))
    z_dsr = ((sr - sr0) * math.sqrt(max(n - 1, 1))) / math.sqrt(denom_sq)
    dsr_prob = float(stats.norm.cdf(z_dsr))

    # Split-sample Combinatorial PBO proxy across 4 contiguous blocks
    blocks = np.array_split(r_vals, 4)
    is_pos_oos_neg = 0
    total_splits = 0
    for i in range(4):
        for j in range(i + 1, 4):
            ins = np.concatenate([blocks[i], blocks[j]])
            oos = np.concatenate([blocks[k] for k in range(4) if k not in (i, j)])
            if len(ins) > 0 and len(oos) > 0:
                total_splits += 1
                if float(np.mean(ins)) > 0 and float(np.mean(oos)) <= 0:
                    is_pos_oos_neg += 1
                elif float(np.mean(oos)) < 0:
                    is_pos_oos_neg += 0.5
    pbo_pct = round(min(100.0, max(0.0, (is_pos_oos_neg / max(total_splits, 1)) * 100.0)), 1)

    verdict = (
        "INSTITUTIONAL_PASS"
        if dsr_prob >= 0.70 and pbo_pct <= 35.0 and n >= 30
        else ("PROMISING_NEEDS_MORE_TRADES" if dsr_prob >= 0.55 and pbo_pct <= 50.0 else "HIGH_OVERFIT_RISK")
    )
    return {
        "sample_size": n,
        "raw_sharpe_per_trade": round(sr, 3),
        "deflated_sharpe_prob": round(dsr_prob, 3),
        "pbo_overfit_risk_pct": pbo_pct,
        "skewness": round(skew, 3),
        "kurtosis": round(kurt, 3),
        "verdict": verdict,
    }


def compute_statistical_significance(trades: list[SimulatedTrade]) -> dict[str, Any]:
    """One-sample t-test on trade R-multiples against H0: EV <= 0 (#067, #068)."""
    n = len(trades)
    if n < 3:
        return {
            "n": n,
            "t_stat": 0.0,
            "p_value": 1.0,
            "significant_95": False,
            "min_sample_warning": True,
            "badge": "LOW_SAMPLE (<30)",
        }
    r_vals = np.array([float(t.net_r) for t in trades], dtype=np.float64)
    mean_r = float(np.mean(r_vals))
    std_r = float(np.std(r_vals, ddof=1))
    if std_r < 1e-9:
        t_stat = 0.0
        p_val = 1.0
    else:
        t_stat = mean_r / (std_r / math.sqrt(n))
        p_val = float(1.0 - stats.t.cdf(t_stat, df=n - 1))

    sig = bool(p_val < 0.05 and mean_r > 0)
    warn = n < 30
    badge = "STATISTICALLY SIGNIFICANT (p<0.05)" if (sig and not warn) else (
        "POSITIVE BUT LOW SAMPLE (<30)" if (mean_r > 0 and warn) else (
            "NOT SIGNIFICANT" if mean_r > 0 else "NEGATIVE EDGE"
        )
    )
    return {
        "n": n,
        "mean_r": round(mean_r, 4),
        "std_r": round(std_r, 4),
        "t_stat": round(t_stat, 3),
        "p_value": round(p_val, 4),
        "significant_95": sig,
        "min_sample_warning": warn,
        "badge": badge,
    }


def compute_quarter_kelly(trades: list[SimulatedTrade], max_risk_pct: float = 2.0) -> dict[str, Any]:
    """Compute full Kelly and conservative 1/4-Kelly risk fraction (#027)."""
    if not trades:
        return {"full_kelly_pct": 0.0, "quarter_kelly_pct": 0.25, "recommended_risk_pct": 0.5, "edge_positive": False}
    wins = [t.net_r for t in trades if t.net_r > 0]
    losses = [abs(t.net_r) for t in trades if t.net_r < 0]
    p = len(wins) / max(len(trades), 1)
    q = 1.0 - p
    avg_w = float(np.mean(wins)) if wins else 0.0
    avg_l = float(np.mean(losses)) if losses else 1.0
    b = avg_w / max(avg_l, 1e-6)
    full_kelly = (p - (q / max(b, 1e-6))) if b > 0 else 0.0
    full_pct = max(0.0, full_kelly * 100.0)
    q_kelly = round(min(max_risk_pct, max(0.0, full_pct * 0.25)), 2)
    return {
        "win_prob": round(p, 4),
        "payoff_ratio_b": round(b, 3),
        "full_kelly_pct": round(full_pct, 2),
        "quarter_kelly_pct": q_kelly,
        "recommended_risk_pct": q_kelly if q_kelly >= 0.25 else (0.25 if full_kelly > 0 else 0.0),
        "edge_positive": bool(full_kelly > 0),
    }


def compute_cusum_strategy_health(trades: list[SimulatedTrade], threshold_r: float = -3.5) -> dict[str, Any]:
    """Page's CUSUM rolling-EV decay alarm + Strategy Health Traffic Light (#028, #029)."""
    if len(trades) < 4:
        return {"traffic_light": "AMBER", "cusum_min_r": 0.0, "recent_10_ev_r": 0.0, "decay_alarm": False, "note": "Need ≥4 trades for decay telemetry."}
    r_vals = [float(t.net_r) for t in trades]
    baseline = max(0.05, float(np.mean(r_vals[: max(3, len(r_vals) // 2)])))
    s_neg = 0.0
    min_s = 0.0
    series: list[float] = []
    for r in r_vals:
        s_neg = min(0.0, s_neg + (r - baseline))
        min_s = min(min_s, s_neg)
        series.append(round(s_neg, 3))

    recent_ev = float(np.mean(r_vals[-min(10, len(r_vals)) :]))
    overall_ev = float(np.mean(r_vals))
    decay = bool(s_neg <= threshold_r or (overall_ev > 0 and recent_ev < -0.25))
    if decay or overall_ev < 0:
        light = "RED"
        note = "Strategy decay alarm triggered — review regime filter or reduce size to 0.25R."
    elif overall_ev >= 0.12 and recent_ev >= 0.0:
        light = "GREEN"
        note = "Healthy positive expectancy across full history and recent 10-trade window."
    else:
        light = "AMBER"
        note = "Borderline edge — validate out-of-sample before promoting to live radar."

    return {
        "traffic_light": light,
        "cusum_current_r": round(s_neg, 3),
        "cusum_min_r": round(min_s, 3),
        "overall_ev_r": round(overall_ev, 3),
        "recent_10_ev_r": round(recent_ev, 3),
        "decay_alarm": decay,
        "cusum_series": series[-40:],
        "note": note,
    }


def explain_why_positive_ev(report: BacktestReport) -> dict[str, Any]:
    """Break down EV attribution by Direction, Regime, and UTC Trading Session (#002)."""
    def _agg(bucket: dict[str, list[float]]) -> list[dict[str, Any]]:
        rows = []
        for k, vals in sorted(bucket.items()):
            wins = sum(1 for v in vals if v > 0)
            rows.append(
                {
                    "group": k,
                    "trades": len(vals),
                    "win_rate_pct": round((wins / max(len(vals), 1)) * 100.0, 1),
                    "ev_r": round(float(np.mean(vals)), 3),
                    "total_r": round(float(np.sum(vals)), 2),
                }
            )
        rows.sort(key=lambda x: x["total_r"], reverse=True)
        return rows

    by_side: dict[str, list[float]] = {}
    by_regime: dict[str, list[float]] = {}
    by_session: dict[str, list[float]] = {}
    for t in report.trades:
        by_side.setdefault(t.direction, []).append(float(t.net_r))
        by_regime.setdefault(t.regime_at_entry, []).append(float(t.net_r))
        by_session.setdefault(_session_label(t.entry_time_ms), []).append(float(t.net_r))

    side_rows = _agg(by_side)
    reg_rows = _agg(by_regime)
    sess_rows = _agg(by_session)
    best_sess = sess_rows[0]["group"] if sess_rows else "N/A"
    best_reg = reg_rows[0]["group"] if reg_rows else "N/A"
    return {
        "by_direction": side_rows,
        "by_regime": reg_rows,
        "by_session": sess_rows,
        "headline": (
            f"Primary edge concentrates in {best_reg} regime during {best_sess} session "
            f"(overall EV {report.expected_value_r:+.3f}R, WR {report.win_rate_pct}%, PF {report.profit_factor})."
        ),
    }


def compute_r_histogram(trades: list[SimulatedTrade]) -> dict[str, Any]:
    """R-multiple distribution histogram with fat-tail stats (#060)."""
    if not trades:
        return {"bins": [], "p10_r": 0.0, "p50_r": 0.0, "p90_r": 0.0, "tail_ratio": 0.0}
    arr = np.array([float(t.net_r) for t in trades], dtype=np.float64)
    edges = [-2.0, -1.05, -0.5, 0.0, 0.5, 1.0, 1.5, 2.5, 4.0, 10.0]
    counts, _ = np.histogram(arr, bins=edges)
    bins = [
        {"label": f"{edges[i]:+.1f}..{edges[i+1]:+.1f}R", "count": int(counts[i])}
        for i in range(len(counts))
    ]
    p10 = float(np.percentile(arr, 10))
    p50 = float(np.percentile(arr, 50))
    p90 = float(np.percentile(arr, 90))
    tail_ratio = abs(p90 / min(p10, -0.05))
    return {
        "bins": bins,
        "p10_r": round(p10, 3),
        "p50_r": round(p50, 3),
        "p90_r": round(p90, 3),
        "tail_ratio": round(tail_ratio, 2),
    }


def compute_benchmarks_and_stress(report: BacktestReport, ltf_df: pl.DataFrame | None = None) -> dict[str, Any]:
    """Benchmark vs Buy-and-Hold + Random Null + 2x Fee Stress + Block-Bootstrap Stress (#034, #035, #066)."""
    bnh_pct = 0.0
    if ltf_df is not None and ltf_df.height >= 2:
        c0 = float(ltf_df["close"][0])
        c1 = float(ltf_df["close"][-1])
        bnh_pct = round(((c1 - c0) / max(c0, 1e-9)) * 100.0, 2)

    trades = report.trades
    # 2x Fee & Slippage Stress ("What if fees double?")
    extra_fee_usd = sum(float(t.fees_and_slippage_usd) for t in trades)
    stressed_final = max(0.0, report.final_capital - extra_fee_usd)
    stressed_ret_pct = round(((stressed_final - report.initial_capital) / max(report.initial_capital, 1.0)) * 100.0, 2)
    avg_risk_usd = max(1.0, report.initial_capital * (report.strategy.risk_model.risk_per_trade_pct / 100.0))
    fee_drag_r = round(extra_fee_usd / (avg_risk_usd * max(len(trades), 1)), 3)
    stressed_ev_r = round(report.expected_value_r - fee_drag_r, 3)

    # Random-entry null baseline & Block-bootstrap (200 trials, deterministic seed)
    rng = np.random.default_rng(777)
    r_arr = np.array([float(t.net_r) for t in trades], dtype=np.float64) if trades else np.array([0.0])
    n = len(r_arr)
    boot_totals = []
    block_len = max(2, min(5, n))
    for _ in range(200):
        sample = []
        while len(sample) < n:
            idx = int(rng.integers(0, max(1, n - block_len + 1)))
            sample.extend(r_arr[idx : idx + block_len].tolist())
        boot_totals.append(float(np.sum(sample[:n])))
    # Random sign-flip null (50/50 random entry direction with same friction)
    null_means = []
    for _ in range(200):
        signs = rng.choice([-1.0, 1.0], size=n)
        null_means.append(float(np.mean(r_arr * signs) - fee_drag_r * 0.5))

    beat_random_pct = round(float(np.mean(np.array(null_means) < report.expected_value_r)) * 100.0, 1)
    return {
        "strategy_return_pct": report.total_return_pct,
        "buy_and_hold_return_pct": bnh_pct,
        "alpha_vs_bnh_pct": round(report.total_return_pct - bnh_pct, 2),
        "beats_random_entry_pct": beat_random_pct,
        "double_fee_stress": {
            "extra_friction_usd": round(extra_fee_usd, 2),
            "stressed_ev_r": stressed_ev_r,
            "stressed_return_pct": stressed_ret_pct,
            "survives_2x_fees": bool(stressed_ev_r > 0),
        },
        "block_bootstrap_stress": {
            "p05_total_r": round(float(np.percentile(boot_totals, 5)), 2),
            "median_total_r": round(float(np.percentile(boot_totals, 50)), 2),
            "p95_total_r": round(float(np.percentile(boot_totals, 95)), 2),
            "prob_profitable_pct": round(float(np.mean(np.array(boot_totals) > 0)) * 100.0, 1),
        },
    }


def advise_funnel_relaxation(report: BacktestReport) -> list[str]:
    """Pinpoint the narrowest signal funnel gate and suggest concrete relaxation (#069)."""
    advice: list[str] = []
    if report.total_trades >= 25:
        advice.append(f"Trade frequency is healthy ({report.total_trades} trades). No gate relaxation required.")
        return advice
    if not report.funnel_diagnostics:
        advice.append("Try switching trigger_logic from AND to OR/SEQUENCE or widening key_level_lookback.")
        return advice
    tightest = min(report.funnel_diagnostics, key=lambda s: s.pct_of_bars)
    advice.append(
        f"Bottleneck gate: '{tightest.stage_name}' ({tightest.kind}) passed only {tightest.pct_of_bars:.1f}% of bars ({tightest.bars_passed} bars)."
    )
    if tightest.kind in ("KEY_LEVEL_TOUCH", "LIQUIDITY_SWEEP_RECLAIM"):
        advice.append("Relaxation: increase tolerance_atr (e.g., 0.5 -> 0.85) or reduce lookback from 24 to 14.")
    elif tightest.kind == "RSI_RANGE":
        advice.append("Relaxation: widen RSI window by ±8 points (e.g., 32–68) to capture more valid setups.")
    elif tightest.kind == "MARKET_STRUCTURE_BREAK":
        advice.append("Relaxation: lower pivot_window to 2 and raise sequence_window_bars to 14–18.")
    else:
        advice.append("Relaxation: switch filter_logic to OR or change entry_order_type to LIMIT_SWING_RETEST with 10-bar expiry.")
    return advice


def devils_advocate_audit(report: BacktestReport) -> dict[str, Any]:
    """Pre-promotion adversarial critique before promoting a strategy to Vault (#033)."""
    dsr = compute_deflated_sharpe_and_pbo(report.trades)
    sig = compute_statistical_significance(report.trades)
    stress = compute_benchmarks_and_stress(report)
    risks: list[str] = []
    passes: list[str] = []

    if report.total_trades < 30:
        risks.append(f"Small sample size ({report.total_trades} trades < 30): high variance risk; widen backtest window.")
    else:
        passes.append(f"Adequate trade sample ({report.total_trades} trades).")

    if not sig["significant_95"]:
        risks.append(f"Not statistically significant at 95% confidence (t={sig['t_stat']}, p={sig['p_value']}).")
    else:
        passes.append(f"Statistically significant positive EV (t={sig['t_stat']}, p={sig['p_value']}).")

    if dsr["pbo_overfit_risk_pct"] > 45.0:
        risks.append(f"Elevated PBO overfit probability ({dsr['pbo_overfit_risk_pct']}%): test on ETHUSDT & SOLUSDT before live use.")
    else:
        passes.append(f"Low combinatorial overfit risk (PBO {dsr['pbo_overfit_risk_pct']}%).")

    if not stress["double_fee_stress"]["survives_2x_fees"]:
        risks.append(
            f"Fragile under 2x fees/slippage (EV drops to {stress['double_fee_stress']['stressed_ev_r']:+.3f}R): stick to Maker Limit entries."
        )
    else:
        passes.append(f"Survives 2x fees/slippage stress ({stress['double_fee_stress']['stressed_ev_r']:+.3f}R).")

    if report.walk_forward and report.walk_forward.out_of_sample_ev_r <= 0:
        risks.append(
            f"Out-of-sample Walk-Forward degraded to {report.walk_forward.out_of_sample_ev_r:+.3f}R — possible curve-fit."
        )
    elif report.walk_forward:
        passes.append(f"Walk-Forward OOS stayed positive ({report.walk_forward.out_of_sample_ev_r:+.3f}R).")

    max_loss_streak = 0
    cur_streak = 0
    for tr in report.trades:
        if tr.net_r < 0:
            cur_streak += 1
            max_loss_streak = max(max_loss_streak, cur_streak)
        else:
            cur_streak = 0
    if max_loss_streak >= 6:
        risks.append(f"Max losing streak of {max_loss_streak} trades — ensure daily loss cap is active.")

    score = max(0, min(100, int(100 - len(risks) * 18)))
    verdict = "APPROVE_FOR_VAULT" if score >= 70 else ("PAPER_TEST_FIRST" if score >= 45 else "REJECT_RECALIBRATE")
    return {
        "readiness_score": score,
        "verdict": verdict,
        "risks": risks,
        "strengths": passes,
        "dsr": dsr,
        "significance": sig,
    }


def diff_strategies(spec_a: StrategySpec, spec_b: StrategySpec) -> dict[str, Any]:
    """Field-by-field diff between two StrategySpecs (#007)."""
    da = spec_a.model_dump()
    db = spec_b.model_dump()
    diffs: list[dict[str, Any]] = []
    keys = [
        "direction",
        "execution_timeframe",
        "htf_timeframe",
        "filter_logic",
        "trigger_logic",
        "sequence_window_bars",
        "entry_order_type",
        "entry_limit_expiry_bars",
        "cooldown_bars",
    ]
    for k in keys:
        if da.get(k) != db.get(k):
            diffs.append({"field": k, "a": da.get(k), "b": db.get(k)})
    for k in ("stop_loss_type", "stop_loss_value", "swing_lookback_bars", "exact_1r_fee_inclusive", "take_profit_rr", "trailing_stop_mode", "move_sl_to_be_at_r"):
        va = da["risk_model"].get(k)
        vb = db["risk_model"].get(k)
        if va != vb:
            diffs.append({"field": f"risk_model.{k}", "a": va, "b": vb})
    ta = [f"{c['kind']}({c['timeframe']})" for c in da.get("entry_triggers", [])]
    tb = [f"{c['kind']}({c['timeframe']})" for c in db.get("entry_triggers", [])]
    if ta != tb:
        diffs.append({"field": "entry_triggers", "a": ta, "b": tb})
    return {
        "strategy_a": spec_a.name,
        "strategy_b": spec_b.name,
        "diff_count": len(diffs),
        "differences": diffs,
    }


def build_trade_plan_card(
    symbol: str,
    direction: str,
    entry_price: float,
    stop_loss: float,
    take_profits: list[float],
    account_equity_usd: float = 10_000.0,
    risk_pct: float = 1.0,
    exact_1r_fee_bps: float = 7.5,
    next_news_warning: str | None = None,
) -> dict[str, Any]:
    """Generate structured 1-card Trade Plan with Exact-1R fee-inclusive sizing (#015)."""
    risk_usd = account_equity_usd * (risk_pct / 100.0)
    sl_dist = abs(entry_price - stop_loss)
    fee_per_unit = entry_price * (exact_1r_fee_bps * 2.0 / 10_000.0)
    eff_risk_per_unit = max(sl_dist + fee_per_unit, entry_price * 0.0005)
    units = risk_usd / eff_risk_per_unit
    notional = units * entry_price
    rr_list = [round(abs(tp - entry_price) / max(sl_dist, 1e-9), 2) for tp in take_profits]
    return {
        "symbol": symbol.upper(),
        "direction": direction.upper(),
        "entry_price": round(entry_price, 4),
        "stop_loss": round(stop_loss, 4),
        "stop_distance_pct": round((sl_dist / max(entry_price, 1e-9)) * 100.0, 2),
        "take_profits": [round(tp, 4) for tp in take_profits],
        "rr_multiples": rr_list,
        "invalidation_rule": f"Hard close beyond ${stop_loss:,.4f} (Exact −1.00R fee-inclusive cap = −${risk_usd:,.2f})",
        "recommended_units": round(units, 6),
        "notional_usd": round(notional, 2),
        "leverage_implied": round(notional / max(account_equity_usd, 1.0), 2),
        "max_risk_usd": round(risk_usd, 2),
        "news_risk_warning": next_news_warning or "No imminent red-folder catalyst detected.",
    }


def explain_trade_loss(trade: SimulatedTrade) -> dict[str, Any]:
    """Post-trade execution grader & root-cause classifier for losing trades (#016, #017)."""
    if trade.net_r >= 0:
        return {
            "trade_index": trade.trade_index,
            "grade": "A" if trade.net_r >= 1.5 else "B",
            "root_cause": "PROFITABLE_EXECUTION",
            "explanation": f"Trade closed +{trade.net_r:.2f}R via {trade.exit_reason}.",
        }
    hold_hrs = max(0.25, (trade.exit_time_ms - trade.entry_time_ms) / 3_600_000.0)
    fee_share = abs(trade.fees_and_slippage_usd) / max(abs(trade.net_pnl_usd), 1.0)
    if fee_share > 0.28:
        cause = "SLIPPAGE_FEE_DRAG"
        note = f"Friction consumed {fee_share*100:.0f}% of loss — switch to LIMIT_FVG_RETEST + Exact 1.00R sizing."
    elif hold_hrs <= 1.5:
        cause = "STOP_HUNT_WICK"
        note = f"Stopped out quickly ({hold_hrs:.1f}h) — stop may be inside local liquidity sweep zone; widen swing_lookback_bars."
    elif trade.regime_at_entry in ("HIGH_VOL_CHOP", "RANGING"):
        cause = "REGIME_CHOP_WHIPSAW"
        note = f"Entered during {trade.regime_at_entry} — adding ADX >= 20 or HTF bias alignment filters chop losses."
    else:
        cause = "TREND_INVALIDATION"
        note = "Normal structural stop-out — edge works probabilistically over 30+ trades."
    return {
        "trade_index": trade.trade_index,
        "grade": "B" if trade.net_r >= -1.02 else "C",
        "root_cause": cause,
        "hold_hours": round(hold_hrs, 2),
        "fee_share_pct": round(fee_share * 100.0, 1),
        "explanation": note,
    }


def compute_cross_asset_correlation(series_map: dict[str, pl.DataFrame]) -> dict[str, Any]:
    """Compute rolling close-return correlation matrix across watchlist pairs (#026, #051)."""
    symbols = sorted(k for k, df in series_map.items() if df.height >= 30)
    if len(symbols) < 2:
        return {"symbols": symbols, "matrix": [], "high_corr_warnings": []}
    min_len = min(series_map[s].height for s in symbols)
    rets = []
    for s in symbols:
        c = series_map[s]["close"].to_numpy()[-min_len:].astype(np.float64)
        r = np.diff(np.log(np.maximum(c, 1e-9)))
        rets.append(r)
    corr = np.corrcoef(np.vstack(rets))
    mat = [[round(float(corr[i, j]), 3) for j in range(len(symbols))] for i in range(len(symbols))]
    warnings = []
    for i in range(len(symbols)):
        for j in range(i + 1, len(symbols)):
            val = float(corr[i, j])
            if abs(val) >= 0.80:
                warnings.append(
                    f"{symbols[i]} & {symbols[j]} correlation is {val:+.2f} — avoid stacking simultaneous same-direction full 1R bets."
                )
    return {"symbols": symbols, "matrix": mat, "high_corr_warnings": warnings}


def audit_ohlcv_data_integrity(df: pl.DataFrame, expected_step_ms: int) -> dict[str, Any]:
    """Check cached OHLCV candles for timestamp gaps, duplicates, and invalid bars (#298, #317)."""
    if df.height == 0:
        return {"healthy": False, "rows": 0, "gaps": 0, "duplicates": 0, "invalid_ohlc": 0}
    ts = df["timestamp"].to_numpy()
    diffs = np.diff(ts) if len(ts) > 1 else np.array([])
    dups = int(np.sum(diffs == 0))
    gaps = int(np.sum(diffs > expected_step_ms * 1.5))
    h = df["high"].to_numpy()
    lo = df["low"].to_numpy()
    c = df["close"].to_numpy()
    invalid = int(np.sum((h < lo) | (c <= 0)))
    return {
        "healthy": bool(dups == 0 and invalid == 0 and gaps <= max(2, int(df.height * 0.02))),
        "rows": int(df.height),
        "gaps": gaps,
        "duplicates": dups,
        "invalid_ohlc": invalid,
        "first_ts_ms": int(ts[0]),
        "last_ts_ms": int(ts[-1]),
    }


def enrich_backtest_v6_diagnostics(report: BacktestReport, ltf_df: pl.DataFrame | None = None) -> dict[str, Any]:
    """One-stop v6 analytics bundle attached to any BacktestReport."""
    return {
        "deflated_sharpe": compute_deflated_sharpe_and_pbo(report.trades),
        "significance": compute_statistical_significance(report.trades),
        "quarter_kelly": compute_quarter_kelly(report.trades),
        "health_cusum": compute_cusum_strategy_health(report.trades),
        "why_ev": explain_why_positive_ev(report),
        "r_histogram": compute_r_histogram(report.trades),
        "benchmarks_and_stress": compute_benchmarks_and_stress(report, ltf_df),
        "funnel_advisor": advise_funnel_relaxation(report),
        "devils_advocate": devils_advocate_audit(report),
        "loss_autopsies": [explain_trade_loss(t) for t in report.trades if t.net_r < 0][:8],
    }
