"""Tests for ForexFactory Macro Calendar parser, Crypto RSS parser, and Trade Outcome Estimator."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from app.news.feeds import (
    classify_macro_event_crypto_impact,
    parse_forexfactory_json,
    parse_rss_xml,
    score_headline_sentiment,
)
from app.news.impact_estimator import build_trade_outcome_estimate
from packages.shared_schemas.alphadesk import ManualTradeEvalRequest


def test_forexfactory_parser_and_catalyst_calibration() -> None:
    now = datetime(2026, 12, 28, 12, 0, 0, tzinfo=timezone.utc)
    now_ms = int(now.timestamp() * 1000)
    raw = [
        {
            "title": "Core CPI m/m",
            "country": "USD",
            "date": "2026-12-28T14:30:00+00:00",
            "impact": "High",
            "forecast": "0.3%",
            "previous": "0.2%",
        },
        {
            "title": "FOMC Statement",
            "country": "USD",
            "date": "2026-12-28T19:00:00+00:00",
            "impact": "High",
            "forecast": "",
            "previous": "",
        },
        {
            "title": "Bank Holiday",
            "country": "NZD",
            "date": "2026-12-28T21:00:00+00:00",
            "impact": "Holiday",
            "forecast": "",
            "previous": "",
        },
    ]
    events = parse_forexfactory_json(raw, now_ms=now_ms)
    assert len(events) == 3
    assert events[0].title == "Core CPI m/m"
    assert events[0].impact == "HIGH"
    assert events[0].minutes_until == 150
    assert events[0].crypto_sensitivity == "CRITICAL"
    assert events[0].expected_atr_multiplier >= 2.2
    assert events[1].expected_atr_multiplier >= 2.5
    assert events[2].impact == "HOLIDAY"


def test_rss_xml_parser_and_sentiment_tagging() -> None:
    xml_sample = """<?xml version="1.0" encoding="UTF-8"?>
    <rss version="2.0"><channel><title>Crypto Wire</title>
      <item>
        <title>Bitcoin Spot ETF Inflows Surge on Institutional Accumulation</title>
        <link>https://example.com/btc-etf</link>
        <description>Bitcoin institutional inflows hit record levels as Fed signals rate cut.</description>
        <pubDate>Mon, 28 Dec 2026 11:00:00 GMT</pubDate>
      </item>
      <item>
        <title>Major Exchange Hack Drained $80M Amid SEC Lawsuit</title>
        <link>https://example.com/hack</link>
        <description>Liquidation sell-off accelerates after exploit confirmed.</description>
        <pubDate>Mon, 28 Dec 2026 10:00:00 GMT</pubDate>
      </item>
    </channel></rss>"""
    items = parse_rss_xml(xml_sample, "CoinDesk")
    assert len(items) == 2
    assert items[0].sentiment == "BULLISH"
    assert "BTC" in items[0].affected_assets
    assert items[1].sentiment == "BEARISH"
    assert items[1].urgency == "BREAKING"


def test_trade_outcome_estimator_detects_stop_sweep_and_three_scenarios() -> None:
    now = datetime.now(timezone.utc)
    now_ms = int(now.timestamp() * 1000)
    ev_time = (now + timedelta(hours=2)).isoformat()
    events = parse_forexfactory_json(
        [
            {
                "title": "FOMC Federal Funds Rate",
                "country": "USD",
                "date": ev_time,
                "impact": "High",
                "forecast": "4.25%",
                "previous": "4.50%",
            }
        ],
        now_ms=now_ms,
    )
    req = ManualTradeEvalRequest(
        symbol="BTCUSDT",
        timeframe="30m",
        direction="LONG",
        entry_price=50000.0,
        stop_loss=49500.0,  # Tight 1.0% SL right into FOMC!
        take_profits=[51000.0, 52000.0, 53000.0],
        account_equity_usd=10000.0,
        risk_per_trade_pct=1.0,
        hold_horizon_hours=12,
        trade_state="ENTERED_ACTIVE",
    )
    est = build_trade_outcome_estimate(
        req=req,
        live_price=50100.0,
        live_atr=450.0,  # 0.90% ATR * 2.55x FOMC * 1.25 = ~2.87% expected wick > 1.0% SL -> EXTREME sweep risk!
        regime="TRENDING_UP",
        ml_conf=0.62,
        macro_events=events,
        news_items=[],
    )
    assert est.stop_sweep_risk == "EXTREME"
    assert est.stop_sweep_probability_pct >= 65
    assert len(est.colliding_events) == 1
    assert len(est.scenarios) == 3
    assert sum(s.probability_weight_pct for s in est.scenarios) == 100
    assert est.primary_rr == pytest.approx(2.0, abs=0.01)
    assert any("Stop-Sweep Alert" in r for r in est.risk_recommendations)
