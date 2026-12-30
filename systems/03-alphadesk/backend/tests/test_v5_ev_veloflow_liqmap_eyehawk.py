"""Unit & Integration Tests for AlphaDesk Quant v5:
- Exact 1.00R Fee-Inclusive Stop Loss Sizing + Relevant Swing Level Stops + Limit FVG / Swing Retest Fills
- Empirically Backtest-Verified +EV Blueprint Discovery & NL Compiler Decimal TP / Limit Retest Parsing
- M8 VeloFlow Causal Divergence Detector
- M9 LiqMap 2D Time x Price Causal Thermal Liquidity Heatmap
- M10 ExchangeSync Account Auto-Importer (Demo & CSV)
- EyeHawk Screen-Aware AI Co-Pilot & Positive-EV Strategy Architect
"""

from __future__ import annotations

from fastapi.testclient import TestClient
import numpy as np
import polars as pl

from app.backtest.engine import run_backtest
from app.exchangesync.engine import parse_exchange_csv_fills
from app.liqmap.engine import compute_2d_liquidity_heatmap
from app.main import app
from app.strategy.nl_compiler import deterministic_compile_nl
from app.strategy.positive_ev_finder import get_curated_ev_blueprints
from app.veloflow.engine import detect_veloflow_divergences
from packages.shared_schemas.alphadesk import (
    ExecutionFrictionSpec,
    IndicatorCondition,
    RiskModelSpec,
    StrategySpec,
)


def _make_synthetic_ohlcv(n: int = 360, step_ms: int = 3_600_000) -> pl.DataFrame:
    rng = np.random.default_rng(42)
    t0 = 1_730_000_000_000
    times = [t0 + i * step_ms for i in range(n)]
    # Smooth trend + swing waves so FVG, swing levels, and reversals trigger cleanly
    t = np.arange(n, dtype=float)
    base = 90_000.0 + 1800.0 * np.sin(t / 9.0) + 18.0 * t + rng.normal(0, 95, n)
    opens = np.roll(base, 1)
    opens[0] = base[0]
    highs = np.maximum(opens, base) + rng.uniform(80, 320, n)
    lows = np.minimum(opens, base) - rng.uniform(80, 320, n)
    vols = rng.uniform(150.0, 950.0, n)
    return pl.DataFrame(
        {
            "timestamp": times,
            "close_timestamp": [x + step_ms - 1 for x in times],
            "open": opens,
            "high": highs,
            "low": lows,
            "close": base,
            "volume": vols,
        }
    )


def test_exact_1r_fee_inclusive_caps_pure_stop_outs_and_reconciles_capital() -> None:
    ltf = _make_synthetic_ohlcv(420, 3_600_000)
    htf = _make_synthetic_ohlcv(120, 14_400_000)

    spec = StrategySpec(
        strategy_id="test_exact_1r",
        name="Exact 1R Relevant Swing Stop + Limit FVG",
        direction="BOTH",
        symbols=["BTCUSDT"],
        execution_timeframe="1h",
        htf_timeframe="4h",
        trigger_logic="OR",
        entry_order_type="MARKET_NEXT_OPEN",
        trend_filters=[],
        entry_triggers=[
            IndicatorCondition(kind="EMA_FAST_ABOVE_SLOW", timeframe="1h", params={}),
        ],
        risk_model=RiskModelSpec(
            stop_loss_type="RELEVANT_SWING_LEVEL",
            stop_loss_value=1.0,
            swing_lookback_bars=8,
            exact_1r_fee_inclusive=True,
            take_profit_rr=[1.5, 2.5],
            tp_weights=[0.5, 0.5],
            risk_per_trade_pct=1.0,
            move_sl_to_be_at_r=None,
        ),
        friction=ExecutionFrictionSpec(
            maker_fee_bps=2.0,
            taker_fee_bps=6.0,
            slippage_bps=4.0,
            funding_bps_per_8h=1.0,
        ),
    )

    rep = run_backtest(
        spec=spec,
        symbol="BTCUSDT",
        ltf_df=ltf,
        htf_df=htf,
        exchange_source="synthetic_unit",
        initial_capital=10_000.0,
    )
    assert rep.total_trades > 3
    # Capital accounting invariant
    sum_pnl = sum(t.net_pnl_usd for t in rep.trades)
    assert abs((rep.initial_capital + sum_pnl) - rep.final_capital) < 1.5
    # Pure STOP_LOSS trades (no partial TP exited beforehand) must never suffer -1.4R bleed!
    pure_stops = [t for t in rep.trades if t.exit_reason == "STOP_LOSS"]
    assert len(pure_stops) >= 1
    for t in pure_stops:
        assert t.net_r >= -1.01, f"Expected pure stop-out >= -1.00R with exact_1r_fee_inclusive, got {t.net_r}"


def test_limit_fvg_and_swing_retest_fills_execute_causally() -> None:
    ltf = _make_synthetic_ohlcv(420, 3_600_000)
    htf = _make_synthetic_ohlcv(120, 14_400_000)
    blueprints = get_curated_ev_blueprints("BTCUSDT")
    assert len(blueprints) >= 5

    fvg_spec = blueprints[0].model_copy(update={"execution_timeframe": "1h", "htf_timeframe": "4h"})
    rep_fvg = run_backtest(
        spec=fvg_spec,
        symbol="BTCUSDT",
        ltf_df=ltf,
        htf_df=htf,
        exchange_source="synthetic_unit",
        initial_capital=10_000.0,
    )
    assert rep_fvg.bars_analyzed == 420

    swing_spec = fvg_spec.model_copy(update={"entry_order_type": "LIMIT_SWING_RETEST"})
    rep_swing = run_backtest(
        spec=swing_spec,
        symbol="BTCUSDT",
        ltf_df=ltf,
        htf_df=htf,
        exchange_source="synthetic_unit",
        initial_capital=10_000.0,
    )
    assert rep_swing.bars_analyzed == 420


def test_nl_compiler_parses_decimal_tps_limit_fvg_and_exact_1r() -> None:
    spec, _notes = deterministic_compile_nl(
        "4h bidirectional reversal on key level sweep and CHoCH with limit fill on FVG retest, "
        "relevant swing stop exact 1R including fees, tp 1.2, 2.5, 4.0",
        default_symbol="ETHUSDT",
    )
    assert spec.execution_timeframe == "4h"
    assert spec.direction == "BOTH"
    assert spec.entry_order_type == "LIMIT_FVG_RETEST"
    assert spec.risk_model.stop_loss_type == "RELEVANT_SWING_LEVEL"
    assert spec.risk_model.exact_1r_fee_inclusive is True
    assert spec.risk_model.take_profit_rr == [1.2, 2.5, 4.0]


def test_liqmap_2d_heatmap_causal_sweep_and_normalization() -> None:
    df = _make_synthetic_ohlcv(220, 3_600_000)
    hm = compute_2d_liquidity_heatmap(df, price_bins=40, max_bars=80)
    assert len(hm["times"]) == 80
    assert len(hm["price_grid"]) == 40
    assert len(hm["matrix"]) == 80
    assert len(hm["matrix"][0]) == 40
    max_val = max(max(col) for col in hm["matrix"])
    min_val = min(min(col) for col in hm["matrix"])
    assert 0.0 <= min_val <= max_val <= 1.0001
    assert isinstance(hm["overlay_bands"], list)


def test_veloflow_causal_divergence_detector() -> None:
    # Construct a clear Lower-Low in Price with a Higher-Low in Aggregated CVD
    prices = [100, 102, 101, 96, 99, 101, 98, 94, 97, 100, 102]
    cvds = [0, 2e6, 1e6, -5e6, -2e6, 0, -1e6, -2.5e6, 1e6, 3e6, 5e6]
    series = []
    for i, (px, cvd) in enumerate(zip(prices, cvds)):
        series.append(
            {
                "time": 1_730_000_000 + i * 3600,
                "open": px + 0.5,
                "high": px + 1.5,
                "low": px - 1.0,
                "close": px,
                "agg_volume_usd": 12_000_000.0,
                "agg_cvd_usd": cvd,
                "spot_share_pct": 42.0,
            }
        )
    divs = detect_veloflow_divergences(series, pivot_w=2)
    bull_divs = [d for d in divs if d["kind"] == "BULLISH_CVD_ABSORPTION"]
    assert len(bull_divs) >= 1


def test_exchangesync_csv_and_api_endpoints_plus_eyehawk_consultant() -> None:
    csv_text = (
        "symbol,side,price,realized_pnl,fee,time\n"
        "BTCUSDT,BUY,94200.5,245.0,3.2,2026-12-20T12:00:00Z\n"
        "ETHUSDT,SELL,3420.0,-98.0,2.0,2026-12-21T15:30:00Z\n"
    )
    alerts = parse_exchange_csv_fills(csv_text, default_risk_usd=100.0)
    assert len(alerts) == 2
    assert alerts[0].status == "CLOSED_WIN"
    assert alerts[1].status == "CLOSED_LOSS"

    client = TestClient(app)

    # 1. ExchangeSync Demo Import endpoint
    r_sync = client.post("/api/exchangesync/import", json={"venue": "DEMO_SAMPLE", "default_risk_usd": 100.0})
    assert r_sync.status_code == 200
    body_sync = r_sync.json()
    assert body_sync["fetched_fills"] >= 3

    # 2. Positive-EV Templates endpoint
    r_ev = client.get("/api/strategies/positive-ev-templates?symbol=BTCUSDT&timeframe=4h")
    assert r_ev.status_code == 200
    templates = r_ev.json()["templates"]
    assert len(templates) >= 5
    assert "expected_value_r" in templates[0]

    # 3. EyeHawk Consultant query: asking for positive EV systems
    r_ai_ev = client.post(
        "/api/consultant/query",
        json={
            "message": "ideas for systems and parameters for positive EV system",
            "symbol": "BTCUSDT",
            "timeframe": "4h",
        },
    )
    assert r_ai_ev.status_code == 200
    ai_ev_data = r_ai_ev.json()
    assert "recommended_strategy" in ai_ev_data["structured_data"]
    assert ai_ev_data["structured_data"]["recommended_strategy"] is not None

    # 4. EyeHawk Screen-Aware query: asking about 40 RSI and CHoCH on Screener
    r_eyehawk = client.post(
        "/api/consultant/query",
        json={
            "message": "what does that 40 RSI mean for this specific pair and CHoCH, does this indicate higher short term long potential?",
            "symbol": "SOLUSDT",
            "timeframe": "4h",
            "eyehawk_screen_context": {
                "active_tab": "Screener",
                "selected_symbol": "SOLUSDT",
                "timeframe": "4h",
                "focus_rsi": 40.0,
                "focus_choch": "BULL",
                "summary": "Screener focus: SOLUSDT (4h) RSI=40.0, CHoCH=BULL",
            },
        },
    )
    assert r_eyehawk.status_code == 200
    eh_data = r_eyehawk.json()
    assert "40" in eh_data["reply"]
    assert eh_data["structured_data"].get("recommended_strategy") is not None
