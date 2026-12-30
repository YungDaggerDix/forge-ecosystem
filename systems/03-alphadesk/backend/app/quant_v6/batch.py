"""Venue Fee Tiers, Batch Multi-Pair Robustness Scanner, Anti-Overfit Optimizer & Export (Roadmap #003, #008, #009, #044, #070, #075)."""

from __future__ import annotations

import copy
import csv
import io
from typing import Any

from app.backtest.engine import run_backtest
from app.data.lakehouse import ParquetLakehouse
from packages.shared_schemas.alphadesk import BacktestReport, ExecutionFrictionSpec, StrategySpec

VENUE_FEE_TIERS: dict[str, dict[str, Any]] = {
    "OKX_REGULAR": {"label": "OKX Perp Regular", "maker_fee_bps": 2.0, "taker_fee_bps": 5.0, "slippage_bps": 2.5, "funding_bps_per_8h": 0.8},
    "OKX_VIP1": {"label": "OKX Perp VIP1", "maker_fee_bps": 1.5, "taker_fee_bps": 4.0, "slippage_bps": 2.0, "funding_bps_per_8h": 0.8},
    "BYBIT_VIP0": {"label": "Bybit Linear VIP0", "maker_fee_bps": 2.0, "taker_fee_bps": 5.5, "slippage_bps": 2.5, "funding_bps_per_8h": 0.9},
    "HYPERLIQUID_MAKER": {"label": "Hyperliquid Perp Maker", "maker_fee_bps": 1.0, "taker_fee_bps": 3.5, "slippage_bps": 2.0, "funding_bps_per_8h": 0.8},
    "BINANCE_BNB_DISCOUNT": {"label": "Binance Futures (BNB -10%)", "maker_fee_bps": 1.8, "taker_fee_bps": 4.5, "slippage_bps": 2.0, "funding_bps_per_8h": 0.8},
    "ZERO_FEE_IDEAL": {"label": "Zero-Friction Theoretical", "maker_fee_bps": 0.0, "taker_fee_bps": 0.0, "slippage_bps": 0.0, "funding_bps_per_8h": 0.0},
}


def apply_venue_fee_tier(spec: StrategySpec, tier_key: str) -> StrategySpec:
    tier = VENUE_FEE_TIERS.get(tier_key.upper())
    if not tier:
        return spec
    return spec.model_copy(
        update={
            "friction": ExecutionFrictionSpec(
                maker_fee_bps=tier["maker_fee_bps"],
                taker_fee_bps=tier["taker_fee_bps"],
                slippage_bps=tier["slippage_bps"],
                funding_bps_per_8h=tier["funding_bps_per_8h"],
            )
        }
    )


async def run_batch_multi_pair_robustness(
    lakehouse: ParquetLakehouse,
    spec: StrategySpec,
    symbols: list[str] | None = None,
    window_days: int = 120,
    initial_capital: float = 10_000.0,
) -> dict[str, Any]:
    """Run causal batch backtests across multiple pairs and compute Multi-Symbol Robustness Score (#003, #070)."""
    target_syms = [s.upper() for s in (symbols or ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "LINKUSDT"])]
    rows: list[dict[str, Any]] = []
    positive_pairs = 0

    for sym in target_syms:
        try:
            ltf_df, src = await lakehouse.ensure_ohlcv(sym, spec.execution_timeframe, days=window_days, refresh_tail=False)
            htf_df, _ = await lakehouse.ensure_ohlcv(sym, spec.htf_timeframe, days=max(window_days, 180), refresh_tail=False)
            if ltf_df.height < 40:
                continue
            rep = run_backtest(
                ltf_df=ltf_df,
                htf_df=htf_df,
                spec=spec,
                symbol=sym,
                exchange_source=src,
                initial_capital=initial_capital,
                compute_monte_carlo=False,
            )
            if rep.expected_value_r > 0 and rep.total_trades >= 4:
                positive_pairs += 1
            rows.append(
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
        except Exception:
            continue

    rows.sort(key=lambda r: r["expected_value_r"], reverse=True)
    tested = len(rows)
    verified_multi = positive_pairs >= 3
    mean_ev = round(sum(r["expected_value_r"] for r in rows) / max(tested, 1), 3)
    return {
        "strategy_name": spec.name,
        "timeframe": spec.execution_timeframe,
        "pairs_tested": tested,
        "positive_ev_pairs": positive_pairs,
        "verified_multi_symbol": verified_multi,
        "robustness_badge": "VERIFIED MULTI-SYMBOL (+EV on 3+ Pairs)" if verified_multi else f"PARTIAL ({positive_pairs}/{tested} pairs +EV)",
        "mean_ev_r": mean_ev,
        "results": rows,
    }


async def optimize_tp_and_swing_anti_overfit(
    lakehouse: ParquetLakehouse,
    spec: StrategySpec,
    symbol: str = "BTCUSDT",
    window_days: int = 180,
) -> dict[str, Any]:
    """Anti-overfit holdout coordinate optimizer for TP ladder & swing lookback (#008, #009).

    Evaluates candidates on the first 70% In-Sample slice and validates the winner on the untouched 30% OOS holdout.
    """
    sym = symbol.upper()
    ltf_df, src = await lakehouse.ensure_ohlcv(sym, spec.execution_timeframe, days=window_days, refresh_tail=False)
    htf_df, _ = await lakehouse.ensure_ohlcv(sym, spec.htf_timeframe, days=max(window_days, 240), refresh_tail=False)
    if ltf_df.height < 80:
        return {"optimized_strategy": spec.model_dump(), "trials": [], "note": "Insufficient bars for IS/OOS holdout split."}

    split_idx = int(ltf_df.height * 0.70)
    is_df = ltf_df.slice(0, split_idx)
    oos_df = ltf_df.slice(split_idx, ltf_df.height - split_idx)

    tp_grid = [[1.4, 2.4, 3.6], [1.6, 2.8, 4.5], [1.8, 3.2, 5.2], [2.0, 3.8, 6.0]]
    lb_grid = [8, 12, 16]
    entry_modes = [spec.entry_order_type, "LIMIT_FVG_RETEST", "LIMIT_SWING_RETEST"]
    seen_modes = list(dict.fromkeys(entry_modes))

    trials: list[dict[str, Any]] = []
    best_is_score = -999.0
    best_spec = spec

    for mode in seen_modes:
        for lb in lb_grid:
            for tps in tp_grid:
                cand = copy.deepcopy(spec)
                cand.entry_order_type = mode  # type: ignore[assignment]
                cand.risk_model.swing_lookback_bars = lb
                cand.risk_model.exact_1r_fee_inclusive = True
                cand.risk_model.take_profit_rr = tps
                cand.risk_model.tp_weights = [0.35, 0.35, 0.30]
                rep_is = run_backtest(
                    ltf_df=is_df,
                    htf_df=htf_df,
                    spec=cand,
                    symbol=sym,
                    exchange_source=src,
                    compute_monte_carlo=False,
                )
                score = rep_is.expected_value_r * (1.0 if rep_is.total_trades >= 6 else 0.25)
                trials.append(
                    {
                        "entry_order_type": mode,
                        "swing_lookback_bars": lb,
                        "take_profit_rr": tps,
                        "is_trades": rep_is.total_trades,
                        "is_ev_r": rep_is.expected_value_r,
                        "is_pf": rep_is.profit_factor,
                    }
                )
                if score > best_is_score:
                    best_is_score = score
                    best_spec = cand

    rep_oos = run_backtest(
        ltf_df=oos_df,
        htf_df=htf_df,
        spec=best_spec,
        symbol=sym,
        exchange_source=src,
        compute_monte_carlo=False,
    )
    trials.sort(key=lambda t: t["is_ev_r"], reverse=True)
    return {
        "symbol": sym,
        "optimized_strategy": best_spec.model_dump(),
        "oos_holdout": {
            "trades": rep_oos.total_trades,
            "expected_value_r": rep_oos.expected_value_r,
            "win_rate_pct": rep_oos.win_rate_pct,
            "profit_factor": rep_oos.profit_factor,
            "passed_oos": bool(rep_oos.expected_value_r > 0),
        },
        "top_trials": trials[:8],
    }


def export_backtest_trades_csv(report: BacktestReport) -> str:
    """Export simulated backtest trades to CSV (#075)."""
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow([
        "trade_index", "symbol", "direction", "entry_time_ms", "exit_time_ms",
        "entry_price", "stop_loss", "exit_price", "exit_reason",
        "gross_r", "net_r", "net_pnl_usd", "fees_and_slippage_usd", "regime",
    ])
    for t in report.trades:
        w.writerow([
            t.trade_index, t.symbol, t.direction, t.entry_time_ms, t.exit_time_ms,
            t.entry_price, t.stop_loss, t.exit_price, t.exit_reason,
            t.gross_r, t.net_r, t.net_pnl_usd, t.fees_and_slippage_usd, t.regime_at_entry,
        ])
    return buf.getvalue()
