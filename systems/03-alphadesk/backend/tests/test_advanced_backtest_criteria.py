"""Tests for v2 causal institutional indicators, execution order modes, trailing stops, portfolio & sweeps."""

from __future__ import annotations

import numpy as np
import polars as pl
import pytest

from app.backtest.engine import run_backtest, run_parameter_sweep, run_portfolio_backtest
from app.data.lakehouse import ParquetLakehouse
from app.strategy.dsl import evaluate_strategy_signals, get_builtin_strategies
from app.strategy.indicators import (
    compute_adx,
    compute_bollinger_bands,
    compute_macd,
    compute_supertrend,
    compute_vwap_daily,
    detect_causal_fvg_retest,
    detect_causal_liquidity_sweeps,
)
from packages.shared_schemas.alphadesk import IndicatorCondition, RiskModelSpec, StrategySpec


def test_v2_indicators_zero_lookahead_future_mutation_invariance() -> None:
    """Violently mutating future bars (> cutoff) MUST NOT change ANY v2 indicator at bars <= cutoff."""
    df = ParquetLakehouse.generate_deterministic_synthetic_ohlcv("BTCUSDT", "30m", days=30, seed=19)
    cutoff = df.height // 2

    ts = df["timestamp"].to_numpy()
    h = df["high"].to_numpy().copy()
    l = df["low"].to_numpy().copy()
    c = df["close"].to_numpy().copy()
    v = df["volume"].to_numpy().copy()

    h_m, l_m, c_m, v_m = h.copy(), l.copy(), c.copy(), v.copy()
    h_m[cutoff + 1 :] *= 5.0
    l_m[cutoff + 1 :] *= 0.2
    c_m[cutoff + 1 :] *= 3.5
    v_m[cutoff + 1 :] *= 10.0

    # VWAP
    assert np.allclose(compute_vwap_daily(ts, h, l, c, v)[: cutoff + 1], compute_vwap_daily(ts, h_m, l_m, c_m, v_m)[: cutoff + 1], equal_nan=True)
    # ADX
    assert np.allclose(compute_adx(h, l, c)[: cutoff + 1], compute_adx(h_m, l_m, c_m)[: cutoff + 1], equal_nan=True)
    # Supertrend
    st1, d1 = compute_supertrend(h, l, c)
    st2, d2 = compute_supertrend(h_m, l_m, c_m)
    assert np.allclose(st1[: cutoff + 1], st2[: cutoff + 1], equal_nan=True)
    assert np.array_equal(d1[: cutoff + 1], d2[: cutoff + 1])
    # MACD
    _, _, hist1 = compute_macd(c)
    _, _, hist2 = compute_macd(c_m)
    assert np.allclose(hist1[: cutoff + 1], hist2[: cutoff + 1], equal_nan=True)
    # Bollinger
    u1, m1, lo1, bw1 = compute_bollinger_bands(c)
    u2, m2, lo2, bw2 = compute_bollinger_bands(c_m)
    assert np.allclose(bw1[: cutoff + 1], bw2[: cutoff + 1], equal_nan=True)
    # Liquidity Sweeps & FVG
    bs1, br1 = detect_causal_liquidity_sweeps(h, l, c)
    bs2, br2 = detect_causal_liquidity_sweeps(h_m, l_m, c_m)
    assert np.array_equal(bs1[: cutoff + 1], bs2[: cutoff + 1])
    assert np.array_equal(br1[: cutoff + 1], br2[: cutoff + 1])
    bf1, rf1 = detect_causal_fvg_retest(h, l, c)
    bf2, rf2 = detect_causal_fvg_retest(h_m, l_m, c_m)
    assert np.array_equal(bf1[: cutoff + 1], bf2[: cutoff + 1])
    assert np.array_equal(rf1[: cutoff + 1], rf2[: cutoff + 1])


def test_red_folder_blackout_and_limit_trailing_backtest() -> None:
    ltf = ParquetLakehouse.generate_deterministic_synthetic_ohlcv("BTCUSDT", "30m", days=45, seed=23)
    htf = ParquetLakehouse.generate_deterministic_synthetic_ohlcv("BTCUSDT", "4h", days=45, seed=23)

    # Put a red-folder timestamp right on every bar to confirm AVOID_RED_FOLDER_NEWS blocks all signals
    all_ts = [int(t) for t in ltf["timestamp"].to_list()]
    spec_blocked = StrategySpec(
        strategy_id="test_news_block",
        name="Blocked by Red Folder",
        trend_filters=[IndicatorCondition(kind="AVOID_RED_FOLDER_NEWS", timeframe="30m", params={"buffer_minutes": 60})],
        entry_triggers=[IndicatorCondition(kind="CONTINUATION_BREAKOUT", timeframe="30m")],
    )
    ev = evaluate_strategy_signals(ltf, htf, spec_blocked, red_folder_timestamps_ms=all_ts)
    assert not np.any(ev["signals"])

    # Run v2 Smart-Money preset with Limit Pullback + EMA Trail + Daily Max Loss Circuit Breaker
    sm_spec = get_builtin_strategies()["btc_liquidity_sweep_fvg_intraday"]
    sm_spec.entry_order_type = "LIMIT_ATR_OFFSET"
    sm_spec.risk_model.trailing_stop_mode = "ATR_TRAIL"
    sm_spec.risk_model.daily_max_loss_r = 2.0
    rep = run_backtest(ltf, htf, sm_spec, symbol="BTCUSDT", initial_capital=10000.0, compute_monte_carlo=False)
    assert rep.bars_analyzed == ltf.height
    assert rep.total_trades >= 0


def test_portfolio_backtest_and_2d_parameter_sweep() -> None:
    btc_l = ParquetLakehouse.generate_deterministic_synthetic_ohlcv("BTCUSDT", "30m", days=45, seed=5)
    btc_h = ParquetLakehouse.generate_deterministic_synthetic_ohlcv("BTCUSDT", "4h", days=45, seed=5)
    eth_l = ParquetLakehouse.generate_deterministic_synthetic_ohlcv("ETHUSDT", "30m", days=45, seed=6)
    eth_h = ParquetLakehouse.generate_deterministic_synthetic_ohlcv("ETHUSDT", "4h", days=45, seed=6)

    spec = get_builtin_strategies()["ema12_21_pullback_reclaim_long"]
    port = run_portfolio_backtest(
        [("BTCUSDT", btc_l, btc_h, "synth"), ("ETHUSDT", eth_l, eth_h, "synth")],
        spec,
        initial_capital=10000.0,
    )
    assert len(port["per_symbol"]) == 2
    assert port["total_trades"] == sum(p["trades"] for p in port["per_symbol"])

    sweep = run_parameter_sweep(
        btc_l,
        btc_h,
        spec,
        symbol="BTCUSDT",
        x_param="stop_loss_value",
        x_values=[1.2, 1.8],
        y_param="tp1_rr",
        y_values=[1.5, 2.2],
    )
    assert len(sweep["cells"]) == 4
    assert 0.0 <= sweep["plateau_positive_pct"] <= 100.0
