"""Batch B/C invariants: MacroPulse, DerivPulse, ChartForge, EdgeStats, SignalRelay, licensing."""

from __future__ import annotations

import asyncio
from datetime import date

import numpy as np
import polars as pl
import pytest

from app.chartforge.engine import compute_smc_overlays, replay_window, simulate_replay_order
from app.data.lakehouse import ParquetLakehouse
from app.derivpulse.engine import (
    candle_cvd,
    estimate_liquidation_clusters,
    estimate_liquidation_price,
    funding_regime,
    squeeze_risk,
)
from app.edgestats.engine import compute_edgestats, compute_mae_mfe, session_for_hour, tilt_guard
from app.macropulse.engine import (
    MacroPulseEngine,
    classify_beat_miss,
    compute_reaction_matrix,
    event_key,
    is_inverse_indicator,
    parse_macro_number,
    recurring_us_schedule,
    surprise_zscore,
    to_ics,
)
from app.signalrelay.engine import SignalRelay, format_signal
from packages.shared_licensing.license import generate_keypair, issue_license, public_from_private, verify_license


@pytest.fixture(scope="module")
def btc_1h() -> pl.DataFrame:
    return ParquetLakehouse.generate_deterministic_synthetic_ohlcv("BTCUSDT", "1h", days=120)


# ---------------- MacroPulse ----------------
@pytest.mark.parametrize(
    "raw,expected",
    [("3.2%", 3.2), ("256K", 256_000.0), ("-1.1B", -1.1e9), ("<0.1%", 0.1), ("1.25|1.30", 1.25), ("", None), ("n/a", None)],
)
def test_parse_macro_number(raw, expected):
    assert parse_macro_number(raw) == expected


def test_beat_miss_inverts_for_unemployment():
    assert is_inverse_indicator("Unemployment Rate")
    # Lower unemployment than forecast is GOOD (beat) even though actual < forecast.
    label, signed = classify_beat_miss(3.9, 4.1, inverse=True)
    assert label == "BEAT" and signed > 0
    label, _ = classify_beat_miss(4.3, 4.1, inverse=True)
    assert label == "MISS"
    label, _ = classify_beat_miss(256_000, 165_000, inverse=False)
    assert label == "BEAT"
    assert classify_beat_miss(2.5, 2.5)[0] == "INLINE"
    assert classify_beat_miss(None, 2.5)[0] == "PENDING"
    # Falls back to previous when no forecast.
    assert classify_beat_miss(51.0, None, previous=50.0)[0] == "BEAT"


def test_surprise_z_clamped_and_uses_history():
    assert surprise_zscore(None, [], 1.0) is None
    z = surprise_zscore(0.2, [0.1, -0.1, 0.1, -0.1], 3.0)
    assert 1.0 < z < 3.0
    assert surprise_zscore(1e9, [], 0.001) == 6.0


def test_event_key_groups_months():
    assert event_key("USD", "CPI m/m (Nov)") == event_key("usd", "CPI m/m (Dec)")


def test_enrich_and_history(tmp_path):
    eng = MacroPulseEngine(tmp_path)
    raw = [
        {"title": "Unemployment Claims", "country": "USD", "date": "2026-12-24T08:30:00-05:00", "impact": "High", "actual": "210K", "forecast": "225K", "previous": "220K"},
        {"title": "CPI m/m", "country": "USD", "date": "2026-12-30T08:30:00-05:00", "impact": "High", "forecast": "0.3%", "previous": "0.2%"},
    ]
    out = eng.enrich(raw)
    claims = next(e for e in out if "Claims" in e["title"])
    assert claims["beat_miss"] == "BEAT" and claims["inverse_indicator"]
    assert claims["iso_time"].startswith("2026-12-24T13:30")  # 08:30 NY == 13:30 UTC in winter
    cpi = next(e for e in out if "CPI" in e["title"])
    assert cpi["beat_miss"] == "PENDING"
    assert (tmp_path / "db" / "macropulse_history.json").exists()
    assert "BEGIN:VCALENDAR" in to_ics(out) and to_ics(out).count("BEGIN:VEVENT") == 2


def test_recurring_schedule_has_core_events_and_dst():
    ev = recurring_us_schedule(date(2026, 6, 1), date(2026, 6, 30))
    titles = {e["title"] for e in ev}
    assert {"Non-Farm Employment Change", "CPI m/m", "Unemployment Claims", "FOMC Statement / Federal Funds Rate"} <= titles
    nfp = next(e for e in ev if e["title"] == "Non-Farm Employment Change")
    # June: EDT → 08:30 NY == 12:30 UTC
    from datetime import datetime, timezone

    assert datetime.fromtimestamp(nfp["ts_ms"] / 1000, tz=timezone.utc).hour == 12


def test_reaction_matrix_zero_lookahead(btc_1h):
    ts = btc_1h["timestamp"].to_list()
    events = [{"title": "X", "ts_ms": ts[50] + 1_800_000}, {"title": "X", "ts_ms": ts[80]}]
    rows = compute_reaction_matrix(btc_1h, events)
    assert rows and rows[0]["n"] == 2
    # Mutating bars at/after the base bar's successor must not change the base: perturb only *future* closes
    base_idx = 49  # last bar closed at/before ts[50]+30min is bar 49 (closes at ts[50])
    c = btc_1h["close"].to_numpy().copy()
    expected_1h = (c[base_idx + 1] - c[base_idx]) / c[base_idx] * 100
    one = compute_reaction_matrix(btc_1h, events[:1])[0]
    assert one["mean_ret_1h"] == pytest.approx(round(expected_1h, 3), abs=1e-3)


# ---------------- DerivPulse ----------------
def test_liquidation_price_formula():
    assert estimate_liquidation_price(100.0, 10, "LONG") == pytest.approx(90.5)
    assert estimate_liquidation_price(100.0, 10, "SHORT") == pytest.approx(109.5)


def test_liquidation_clusters_sides_and_sweeps(btc_1h):
    data = estimate_liquidation_clusters(btc_1h)
    price = data["current_price"]
    assert data["buckets"]
    if data["nearest_long_cluster"]:
        assert data["nearest_long_cluster"]["price"] < price
    if data["nearest_short_cluster"]:
        assert data["nearest_short_cluster"]["price"] > price
    intens = [b["long_liq_intensity"] for b in data["buckets"]] + [b["short_liq_intensity"] for b in data["buckets"]]
    assert max(intens) == pytest.approx(1.0) and min(intens) >= 0.0


def test_cvd_and_regimes(btc_1h):
    s = candle_cvd(btc_1h, limit=50)
    assert len(s) == 50 and s[-1]["cvd"] == pytest.approx(sum(x["delta"] for x in s), rel=1e-6, abs=1e-3)
    assert funding_regime(0.06) == "EUPHORIC_LONGS" and funding_regime(-0.04) == "CAPITULATING_SHORTS"
    assert squeeze_risk(0.08, 70, 6)["label"] == "LONG_SQUEEZE_RISK"
    assert squeeze_risk(-0.06, 35, 0)["label"] == "SHORT_SQUEEZE_RISK"


# ---------------- ChartForge ----------------
def test_replay_never_leaks_future(btc_1h):
    vis, cur = replay_window(btc_1h, 200, window=150)
    assert vis.height == 150 and int(vis["timestamp"][-1]) == int(btc_1h["timestamp"][200])
    ov_a = compute_smc_overlays(vis)
    vis_b, _ = replay_window(btc_1h, 260, window=210)  # same start, more bars revealed
    ov_b = compute_smc_overlays(vis_b)
    cutoff = int(btc_1h["timestamp"][200]) // 1000
    struct_a = [s for s in ov_a["structure"] if s["time"] <= cutoff]
    struct_b = [s for s in ov_b["structure"] if s["time"] <= cutoff]
    assert struct_a == struct_b, "structure events before cursor changed when future bars were revealed"
    vw_a = {p["time"]: p["value"] for p in ov_a["vwap"]}
    for p in ov_b["vwap"]:
        if p["time"] in vw_a:
            assert vw_a[p["time"]] == p["value"]


def test_replay_order_stop_first():
    bars = pl.DataFrame({"timestamp": [0, 3_600_000], "open": [100.0, 100.0], "high": [111.0, 101.0], "low": [89.0, 99.0], "close": [100.0, 100.0], "volume": [1.0, 1.0]})
    assert simulate_replay_order(bars, "LONG", 100, 90, 110)["status"] == "STOPPED"
    bars2 = bars.with_columns(pl.Series("low", [95.0, 99.0]))
    res = simulate_replay_order(bars2, "LONG", 100, 90, 110)
    assert res["status"] == "TARGET" and res["r"] == 1.0


# ---------------- EdgeStats ----------------
def _trades():
    base = 1_766_000_000_000  # Dec 2025
    out = []
    rs = [1.5, -1, -1, -1, 2.0, -1, 0.5, 3.0]
    for i, r in enumerate(rs):
        out.append({"trade_index": i, "direction": "LONG", "entry_time_ms": base + i * 3_600_000 * 5, "exit_time_ms": base + i * 3_600_000 * 5 + 3_600_000, "entry_price": 100.0, "stop_loss": 99.0, "net_r": r})
    return out


def test_edgestats_math():
    st = compute_edgestats(_trades())
    ts = st["tear_sheet"]
    assert st["total_trades"] == 8
    assert ts["total_r"] == pytest.approx(3.0)
    assert ts["expectancy_r"] == pytest.approx(3.0 / 8, abs=1e-3)
    assert ts["profit_factor"] == pytest.approx(7.0 / 4.0, abs=1e-2)
    assert ts["max_drawdown_r"] == pytest.approx(3.0)
    assert sum(d["trades"] for d in st["calendar"]) == 8
    assert sum(v["n"] for v in st["by_session"].values()) == 8
    assert st["tilt_guard"]["events"] and "consecutive" in st["tilt_guard"]["events"][0]["reason"]


def test_mae_mfe_and_sessions():
    candles = pl.DataFrame({"timestamp": [0, 1000, 2000], "open": [100.0] * 3, "high": [101.0, 103.0, 102.0], "low": [99.5, 99.0, 100.0], "close": [100.0] * 3, "volume": [1.0] * 3})
    mae, mfe = compute_mae_mfe({"direction": "LONG", "entry_time_ms": 0, "exit_time_ms": 2000, "entry_price": 100.0, "stop_loss": 98.0}, candles)
    assert mae == pytest.approx(0.5) and mfe == pytest.approx(1.5)
    assert session_for_hour(14) == "NEW_YORK" and session_for_hour(8) == "LONDON" and session_for_hour(3) == "ASIA"
    assert tilt_guard([])["active_now"] is False


# ---------------- Licensing + SignalRelay ----------------
def test_license_roundtrip_and_tamper():
    priv, pub = generate_keypair()
    assert public_from_private(priv) == pub
    key = issue_license(priv, "alphadesk", "pro", "trader@example.com", days=31)
    chk = verify_license(pub, key)
    assert chk.valid and chk.grants("alphadesk", "pro") and not chk.grants("alphadesk", "elite") and not chk.grants("macropulse", "free")
    parts = key.split(".")
    tampered = ".".join([parts[0], parts[1][:-2] + ("A" if parts[1][-2] != "A" else "B") + parts[1][-1], parts[2]])
    assert not verify_license(pub, tampered).valid
    _, other_pub = generate_keypair()
    assert verify_license(other_pub, key).reason == "bad_signature"
    expired = issue_license(priv, "alphadesk", "pro", "x@y.z", days=1)
    assert verify_license(pub, expired, now=10**11).reason == "expired"


def test_signalrelay_redacts_free_and_gates_pro(tmp_path, monkeypatch):
    priv, pub = generate_keypair()
    monkeypatch.setenv("FORGELAUNCH_LICENSE_PUBLIC_KEY", pub)
    monkeypatch.setenv("SIGNALRELAY_PRO_INVITE_URL", "https://t.me/+pro")
    monkeypatch.setenv("SIGNALRELAY_FREE_DELAY_MIN", "30")
    relay = SignalRelay(tmp_path)
    alert = {"symbol": "BTCUSDT", "timeframe": "4h", "direction": "LONG", "strategy_name": "Rev", "entry_price": 95000, "stop_loss": 94000, "take_profits": [97000], "risk_reward_primary": 2.0, "backtest_ev_r": 0.3, "ml_confidence": 0.6}
    free = format_signal(alert, "free")
    assert "95,000" not in free and "reserved for Pro" in free
    assert "95,000.00" in format_signal(alert, "pro")
    res = asyncio.run(relay.broadcast(alert, now=1000.0))
    assert res["free_queued"]["release_at"] == 1000.0 + 1800
    assert asyncio.run(relay.flush_due(now=1500.0))["released"] == []
    assert len(asyncio.run(relay.flush_due(now=3000.0))["released"]) == 1
    assert relay.join(None)["tier"] == "free"
    assert relay.join(issue_license(priv, "alphadesk", "pro", "a@b.c"))["invite_url"] == "https://t.me/+pro"
    assert relay.join(issue_license(priv, "alphadesk", "free", "a@b.c"))["tier"] == "free"
    _ = np
