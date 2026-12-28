"""FastAPI end-to-end API integration tests across all 5 AlphaDesk Quant desks."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health_and_gaming_pause_toggle() -> None:
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["live_execution_enabled"] is False
    assert "storage" in body and "meshgpu" in body

    p1 = client.post("/api/meshgpu/gaming-pause", json={"paused": True})
    assert p1.status_code == 200
    assert p1.json()["gaming_pause_active"] is True

    p2 = client.post("/api/meshgpu/gaming-pause", json={"paused": False})
    assert p2.status_code == 200
    assert p2.json()["gaming_pause_active"] is False


def test_strategies_compile_and_list() -> None:
    r_list = client.get("/api/strategies")
    assert r_list.status_code == 200
    assert len(r_list.json()["strategies"]) >= 3

    r_comp = client.post(
        "/api/strategies/compile",
        json={
            "prompt": "price trending above 12/21 ema with 4h close above key level for continuation on 30m btcusdt",
            "default_symbol": "BTCUSDT",
        },
    )
    assert r_comp.status_code == 200
    strat = r_comp.json()["strategy"]
    assert strat["execution_timeframe"] == "30m"
    assert strat["htf_timeframe"] == "4h"
    assert strat["direction"] == "LONG"


def test_profile_crud_and_journal_endpoints() -> None:
    r_prof = client.get("/api/profile")
    assert r_prof.status_code == 200
    prof = r_prof.json()
    assert prof["trading_style"] == "INTRADAY"

    prof["risk_per_trade_pct"] = 1.25
    r_upd = client.put("/api/profile", json=prof)
    assert r_upd.status_code == 200
    assert r_upd.json()["risk_per_trade_pct"] == 1.25

    # Restore clean 1.0% default
    prof["risk_per_trade_pct"] = 1.0
    client.put("/api/profile", json=prof)

    r_leak = client.get("/api/journal/leakage")
    assert r_leak.status_code == 200
    assert "theoretical_total_r" in r_leak.json()
