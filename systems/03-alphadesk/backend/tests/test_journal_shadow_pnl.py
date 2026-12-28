"""Tests for Taken / Missed Trade / Didn't Take accountability journal and shadow-outcome engine."""

from __future__ import annotations

from pathlib import Path

import polars as pl
import pytest

from app.data.lakehouse import ParquetLakehouse
from app.journal.service import JournalService, evaluate_shadow_outcome_on_bars
from app.journal.store import AlphaDeskStore
from packages.shared_schemas.alphadesk import JournalUpdateRequest, TradeSetupAlert


def _make_alert(alert_id: str, entry: float = 100.0, sl: float = 95.0) -> TradeSetupAlert:
    return TradeSetupAlert(
        alert_id=alert_id,
        candle_time_ms=1_700_000_000_000,
        strategy_id="btc_30m_ema12_21_4h_continuation",
        strategy_name="12/21 EMA + 4H Continuation",
        symbol="BTCUSDT",
        timeframe="30m",
        htf_timeframe="4h",
        direction="LONG",
        entry_price=entry,
        entry_zone_low=entry - 0.5,
        entry_zone_high=entry + 0.5,
        stop_loss=sl,
        take_profits=[107.5, 112.5, 117.5],  # 1.5R, 2.5R, 3.5R
        risk_reward_primary=1.5,
        recommended_position_units=20.0,
        recommended_notional_usd=2000.0,
        max_risk_usd=100.0,
        backtest_ev_r=0.35,
        ml_confidence=0.67,
        regime="TRENDING_UP",
        status="ALERTED",
    )


def test_shadow_outcome_hits_all_targets_and_checks_sl_first() -> None:
    alert = _make_alert("a_win")
    future_win = pl.DataFrame(
        {
            "timestamp": [1, 2, 3],
            "close_timestamp": [2, 3, 4],
            "open": [100.0, 108.0, 113.0],
            "high": [108.0, 113.0, 118.5],
            "low": [99.0, 107.0, 112.0],
            "close": [107.8, 112.8, 118.0],
            "volume": [10.0, 10.0, 10.0],
        }
    )
    r_win, status_win = evaluate_shadow_outcome_on_bars(alert, future_win)
    # 0.4 * 1.5 + 0.35 * 2.5 + 0.25 * 3.5 = 0.6 + 0.875 + 0.875 = 2.35R
    assert r_win == pytest.approx(2.35, abs=0.01)
    assert status_win == "HIT_TP3"

    # Conservative intra-bar rule: bar hitting BOTH SL (94) and TP3 (120) must resolve as SL (-1.0R)
    future_ambiguous = pl.DataFrame(
        {
            "timestamp": [1],
            "close_timestamp": [2],
            "open": [100.0],
            "high": [120.0],
            "low": [94.0],
            "close": [110.0],
            "volume": [10.0],
        }
    )
    r_sl, status_sl = evaluate_shadow_outcome_on_bars(alert, future_ambiguous)
    assert r_sl == pytest.approx(-1.0, abs=0.01)
    assert status_sl == "HIT_SL"


def test_execution_leakage_report_isolates_missed_and_skipped_trades(tmp_path: Path) -> None:
    store = AlphaDeskStore(db_path=tmp_path / "test.sqlite")
    lh = ParquetLakehouse(data_dir=tmp_path)
    svc = JournalService(store, lh)

    # Alert 1: Taken winner (+2.0R)
    a1 = _make_alert("a1")
    a1.shadow_outcome_r = 2.0
    a1.candle_time_ms = 1_700_000_000_000
    store.save_alert(a1)
    svc.update_alert_journal("a1", JournalUpdateRequest(status="CLOSED_WIN", actual_r=1.8))

    # Alert 2: Missed trade while asleep (would have made +2.35R!)
    a2 = _make_alert("a2")
    a2.shadow_outcome_r = 2.35
    a2.candle_time_ms = 1_700_003_600_000
    store.save_alert(a2)
    svc.update_alert_journal("a2", JournalUpdateRequest(status="MISSED_TRADE", skip_reason="asleep"))

    # Alert 3: Didn't take due to news_event (dodged a -1.0R loser -> +1.0R discretionary delta!)
    a3 = _make_alert("a3")
    a3.shadow_outcome_r = -1.0
    a3.candle_time_ms = 1_700_007_200_000
    store.save_alert(a3)
    svc.update_alert_journal("a3", JournalUpdateRequest(status="DIDNT_TAKE", skip_reason="news_event"))

    report = svc.compute_leakage_report()
    assert report.taken_count == 1
    assert report.missed_count == 1
    assert report.didnt_take_count == 1
    assert report.theoretical_total_r == pytest.approx(3.35, abs=0.01)
    assert report.executed_total_r == pytest.approx(1.8, abs=0.01)
    assert report.missed_opportunity_r == pytest.approx(2.35, abs=0.01)
    assert report.discretionary_skip_delta_r == pytest.approx(1.0, abs=0.01)
    assert "asleep" in report.skip_reason_breakdown
    assert "news_event" in report.skip_reason_breakdown
