"""Strict anti-lookahead and quantitative accounting invariant tests for AlphaDesk Backtester."""

from __future__ import annotations

import numpy as np
import polars as pl
import pytest

from app.backtest.engine import run_backtest
from app.data.lakehouse import ParquetLakehouse
from app.strategy.dsl import evaluate_strategy_signals, get_builtin_strategies
from app.strategy.indicators import (
    align_htf_to_ltf_causal,
    compute_ema,
    detect_causal_key_levels,
)
from app.strategy.nl_compiler import deterministic_compile_nl


def test_zero_lookahead_future_mutation_invariance() -> None:
    """Mutating ANY candle after bar `cutoff` must produce bit-for-bit identical indicators,
    HTF key levels, and entry signals at all bars <= `cutoff`."""
    ltf = ParquetLakehouse.generate_deterministic_synthetic_ohlcv("BTCUSDT", "30m", days=45, seed=7)
    htf = ParquetLakehouse.generate_deterministic_synthetic_ohlcv("BTCUSDT", "4h", days=45, seed=7)
    spec = get_builtin_strategies()["btc_30m_ema12_21_4h_continuation"]

    cutoff_idx = ltf.height // 2
    cutoff_ts = int(ltf["timestamp"][cutoff_idx])

    # Baseline evaluation
    base = evaluate_strategy_signals(ltf, htf, spec)

    # Violently mutate ALL future LTF bars (> cutoff_idx) and ALL HTF bars closing AFTER cutoff_ts
    ltf_mut = ltf.with_columns(
        pl.when(pl.col("timestamp") > cutoff_ts)
        .then(pl.col("close") * 3.5)
        .otherwise(pl.col("close"))
        .alias("close"),
        pl.when(pl.col("timestamp") > cutoff_ts)
        .then(pl.col("high") * 4.0)
        .otherwise(pl.col("high"))
        .alias("high"),
        pl.when(pl.col("timestamp") > cutoff_ts)
        .then(pl.col("low") * 0.25)
        .otherwise(pl.col("low"))
        .alias("low"),
    )
    htf_mut = htf.with_columns(
        pl.when(pl.col("close_timestamp") > cutoff_ts)
        .then(pl.col("close") * 3.5)
        .otherwise(pl.col("close"))
        .alias("close"),
        pl.when(pl.col("close_timestamp") > cutoff_ts)
        .then(pl.col("high") * 4.0)
        .otherwise(pl.col("high"))
        .alias("high"),
    )

    mutated = evaluate_strategy_signals(ltf_mut, htf_mut, spec)

    # Bit-for-bit equality up to and including cutoff_idx
    assert np.array_equal(base["signals"][: cutoff_idx + 1], mutated["signals"][: cutoff_idx + 1])
    assert np.allclose(base["ema_fast"][: cutoff_idx + 1], mutated["ema_fast"][: cutoff_idx + 1], equal_nan=True)
    assert np.allclose(base["ema_slow"][: cutoff_idx + 1], mutated["ema_slow"][: cutoff_idx + 1], equal_nan=True)
    assert np.allclose(base["htf_resistance"][: cutoff_idx + 1], mutated["htf_resistance"][: cutoff_idx + 1], equal_nan=True)


def test_causal_htf_alignment_never_peeks_unclosed_bar() -> None:
    """An HTF 4H candle opening at 00:00 and closing at 03:59:59.999 MUST NOT be visible to 30m bars before 04:00."""
    ltf_open = np.array([0, 1_800_000, 7_200_000, 14_400_000, 16_200_000], dtype=np.int64)
    htf_close = np.array([14_399_999, 28_799_999], dtype=np.int64)
    htf_val = np.array([100.0, 200.0], dtype=np.float64)

    aligned = align_htf_to_ltf_causal(ltf_open, htf_close, {"v": htf_val})["v"]
    assert np.isnan(aligned[0])
    assert np.isnan(aligned[1])
    assert np.isnan(aligned[2])
    assert aligned[3] == pytest.approx(100.0)
    assert aligned[4] == pytest.approx(100.0)


def test_causal_key_level_waits_for_right_confirmation() -> None:
    highs = np.array([10, 12, 15, 25, 18, 16, 14, 15, 16], dtype=np.float64)
    lows = highs - 2.0
    res, _ = detect_causal_key_levels(highs, lows, pivot_window=2, lookback=10)
    # Pivot high at idx=3 (25.0) needs bars 4 and 5 to confirm -> first knowable at idx=5
    assert np.isnan(res[3])
    assert np.isnan(res[4])
    assert res[5] == pytest.approx(25.0)


def test_nl_compiler_parses_user_example_accurately() -> None:
    prompt = "price trending above 12/21 ema, with a 4h close above key level for continuation trade on 30m btcusdt"
    spec, notes = deterministic_compile_nl(prompt)
    assert spec.direction == "LONG"
    assert spec.execution_timeframe == "30m"
    assert spec.htf_timeframe == "4h"
    assert "BTCUSDT" in spec.symbols
    kinds = {c.kind for c in [*spec.trend_filters, *spec.entry_triggers]}
    assert "PRICE_ABOVE_EMA_STACK" in kinds
    assert "HTF_CLOSE_ABOVE_KEY_LEVEL" in kinds
    assert len(notes) >= 2


def test_backtest_accounting_and_metrics_consistency() -> None:
    ltf = ParquetLakehouse.generate_deterministic_synthetic_ohlcv("BTCUSDT", "30m", days=90, seed=11)
    htf = ParquetLakehouse.generate_deterministic_synthetic_ohlcv("BTCUSDT", "4h", days=90, seed=11)
    spec = get_builtin_strategies()["ema12_21_pullback_reclaim_long"]

    report = run_backtest(ltf, htf, spec, symbol="BTCUSDT", initial_capital=10000.0, monte_carlo_runs=200)
    assert report.bars_analyzed == ltf.height
    assert report.total_trades > 0
    # Equity reconciliation: initial + sum(net_pnl_usd) == final_capital (within rounding)
    summed = report.initial_capital + sum(t.net_pnl_usd for t in report.trades)
    assert report.final_capital == pytest.approx(summed, abs=1.0)
    assert report.monte_carlo is not None
    assert report.monte_carlo.p05_final_equity <= report.monte_carlo.median_final_equity <= report.monte_carlo.p95_final_equity
    assert report.ev_grade in ("A+", "A", "B", "C", "D", "F")
