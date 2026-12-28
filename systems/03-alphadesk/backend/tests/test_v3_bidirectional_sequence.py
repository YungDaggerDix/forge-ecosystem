"""v3 Quantitative Invariant Tests: 100% Directional Ratio Split, Bidirectional SEQUENCE Reversals, Zero-Lookahead BOS/CHoCH, Auto-Fill & Vault->Radar API."""

from __future__ import annotations

import numpy as np
import polars as pl
import pytest
from fastapi.testclient import TestClient

from app.backtest.engine import run_backtest
from app.data.lakehouse import ParquetLakehouse
from app.main import app
from app.ml.quant_brain import QuantMLBrain
from app.strategy.dsl import evaluate_strategy_signals
from app.strategy.nl_compiler import autofill_execution_criteria, deterministic_compile_nl


def test_directional_split_always_sums_to_100_percent() -> None:
    """LONG % + SHORT % must ALWAYS sum to exactly 100.0% across diverse price regimes."""
    ltf = ParquetLakehouse.generate_deterministic_synthetic_ohlcv("BTCUSDT", "4h", days=120, seed=99)
    htf = ParquetLakehouse.generate_deterministic_synthetic_ohlcv("BTCUSDT", "1d", days=140, seed=99)
    brain = QuantMLBrain()

    non_50_seen = False
    for idx in range(35, ltf.height, 8):
        split = brain.predict_directional_split(ltf, htf, idx)
        long_p = float(split["long_ratio_pct"])
        short_p = float(split["short_ratio_pct"])
        assert round(long_p + short_p, 1) == 100.0
        assert 1.0 <= long_p <= 99.0
        assert 1.0 <= short_p <= 99.0
        assert round(float(split["ml_long_confidence"]) + float(split["ml_short_confidence"]), 4) == 1.0
        if abs(long_p - 50.0) >= 2.0:
            non_50_seen = True
    assert non_50_seen, "Directional split should distinguish bullish vs bearish structure"


def test_user_4h_reversal_prompt_compiles_bidirectionally_and_avoids_trade_starvation() -> None:
    """User's exact 4H reversal prompt must preserve 4h TF, compile BOTH + SEQUENCE, auto-fill swing risk, and fire realistic trades."""
    prompt = (
        "4h trend reversal once key level is reached/liquidity swept, then breaking opposite side market structure "
        "and retesting 12/21ema"
    )
    spec, notes = deterministic_compile_nl(prompt, default_symbol="BTCUSDT")

    assert spec.execution_timeframe == "4h"
    assert spec.htf_timeframe == "1d"
    assert spec.direction == "BOTH"
    assert spec.trigger_logic == "SEQUENCE"
    assert spec.strategy_archetype == "SWING_4H_REVERSAL"
    assert [c.kind for c in spec.entry_triggers] == [
        "KEY_LEVEL_TOUCH",
        "MARKET_STRUCTURE_BREAK",
        "EMA_ZONE_RETEST",
    ]
    assert len(spec.trend_filters) == 0  # No contradictory trend-continuation lock!
    assert len(notes) >= 4

    ltf = ParquetLakehouse.generate_deterministic_synthetic_ohlcv("BTCUSDT", "4h", days=180, seed=42)
    htf = ParquetLakehouse.generate_deterministic_synthetic_ohlcv("BTCUSDT", "1d", days=200, seed=42)
    rep = run_backtest(ltf, htf, spec, symbol="BTCUSDT", compute_monte_carlo=False)

    assert rep.total_trades >= 15
    assert "LONG" in rep.direction_breakdown and rep.direction_breakdown["LONG"]["trades"] > 0
    assert "SHORT" in rep.direction_breakdown and rep.direction_breakdown["SHORT"]["trades"] > 0
    assert len(rep.funnel_diagnostics) >= 6


def test_v3_sequence_and_choch_strictly_zero_lookahead() -> None:
    """Mutating future bars after `cutoff_idx` must leave KEY_LEVEL_TOUCH, MARKET_STRUCTURE_BREAK, EMA_ZONE_RETEST, and SEQUENCE signals bit-identical <= cutoff_idx."""
    ltf = ParquetLakehouse.generate_deterministic_synthetic_ohlcv("ETHUSDT", "4h", days=120, seed=77)
    htf = ParquetLakehouse.generate_deterministic_synthetic_ohlcv("ETHUSDT", "1d", days=140, seed=77)
    spec, _ = deterministic_compile_nl(
        "4h trend reversal once key level is reached/liquidity swept, then breaking opposite side market structure and retesting 12/21ema",
        default_symbol="ETHUSDT",
    )

    cutoff_idx = ltf.height // 2
    cutoff_ts = int(ltf["timestamp"][cutoff_idx])
    base = evaluate_strategy_signals(ltf, htf, spec)

    ltf_mut = ltf.with_columns(
        pl.when(pl.col("timestamp") > cutoff_ts).then(pl.col("close") * 3.0).otherwise(pl.col("close")).alias("close"),
        pl.when(pl.col("timestamp") > cutoff_ts).then(pl.col("high") * 3.5).otherwise(pl.col("high")).alias("high"),
        pl.when(pl.col("timestamp") > cutoff_ts).then(pl.col("low") * 0.3).otherwise(pl.col("low")).alias("low"),
    )
    mut = evaluate_strategy_signals(ltf_mut, htf, spec)

    assert np.array_equal(base["long_signals"][: cutoff_idx + 1], mut["long_signals"][: cutoff_idx + 1])
    assert np.array_equal(base["short_signals"][: cutoff_idx + 1], mut["short_signals"][: cutoff_idx + 1])
    assert np.array_equal(base["signals"][: cutoff_idx + 1], mut["signals"][: cutoff_idx + 1])


def test_autofill_and_vault_promotion_radar_lifecycle_api() -> None:
    """Verify /api/strategies/compile -> /autofill -> /promote -> /radar arm/disarm -> DELETE lifecycle."""
    client = TestClient(app)

    comp = client.post(
        "/api/strategies/compile",
        json={
            "prompt": "4h trend reversal once key level is reached/liquidity swept, then breaking opposite side market structure and retesting 12/21ema",
            "default_symbol": "BTCUSDT",
        },
    )
    assert comp.status_code == 200
    body = comp.json()
    assert body["recommended_days"] == 365
    spec = body["strategy"]
    assert spec["direction"] == "BOTH"
    assert spec["execution_timeframe"] == "4h"

    # Auto-fill after changing TF to 15m scalp
    spec_15m = dict(spec)
    spec_15m["execution_timeframe"] = "15m"
    af = client.post("/api/strategies/autofill", json=spec_15m)
    assert af.status_code == 200
    assert af.json()["recommended_days"] == 60
    assert af.json()["strategy"]["risk_model"]["stop_loss_value"] == pytest.approx(1.25)

    # Promote to Vault & Arm in Trigger Radar
    prom = client.post(
        "/api/strategies/promote",
        json={
            "strategy": spec,
            "symbol": "BTCUSDT",
            "window_days": 365,
            "ev_r": 0.34,
            "profit_factor": 1.72,
            "win_rate_pct": 48.5,
            "max_drawdown_pct": 8.4,
            "total_trades": 52,
            "ev_grade": "A",
            "arm_in_radar": True,
        },
    )
    assert prom.status_code == 200
    vault_id = prom.json()["strategy"]["strategy_id"]
    assert prom.json()["strategy"]["vault_meta"]["in_vault"] is True
    assert prom.json()["strategy"]["vault_meta"]["active_in_radar"] is True
    assert vault_id in prom.json()["profile"]["active_strategy_ids"]

    # Disarm from Radar & cleanup
    disarm = client.patch(f"/api/strategies/{vault_id}/radar", json={"active_in_radar": False})
    assert disarm.status_code == 200
    assert vault_id not in disarm.json()["profile"]["active_strategy_ids"]

    dele = client.delete(f"/api/strategies/{vault_id}")
    assert dele.status_code == 200
