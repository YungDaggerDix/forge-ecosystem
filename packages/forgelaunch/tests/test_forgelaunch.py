"""Tests for System 9: ForgeLaunch (ForgeCatalog, Paystack/LemonSqueezy GateKeeper, ConciergeBot, PulseMetrics)."""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import json

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from packages.forgelaunch.catalog import ForgeCatalog
from packages.forgelaunch.concierge import ConciergeBot
from packages.forgelaunch.gatekeeper import (
    GateKeeper,
    verify_lemonsqueezy_signature,
    verify_paystack_signature,
)
from packages.forgelaunch.pulsemetrics import PULSE_BEACON_JS, PulseMetrics, daily_visitor_hash
from packages.forgelaunch.router import build_forgelaunch_router
from packages.shared_llm.router import MeshGPURouter, RouterConfig


def test_catalog_loads_yaml_manifests_and_annual_discount():
    cat = ForgeCatalog()
    products = cat.list_products()
    slugs = [p.slug for p in products]
    assert slugs[0] == "alphadesk"
    assert {"alphadesk", "macropulse", "chartforge"} <= set(slugs)
    ad = cat.get_product("alphadesk")
    assert ad is not None
    pro = ad.get_tier("pro")
    assert pro is not None and pro.price_zar == 299 and pro.price_usd == 19
    assert pro.annual_price("ZAR", 20.0) == pytest.approx(round(299 * 12 * 0.8, 2))
    assert ad.get_tier("free").annual_price("ZAR") == 0.0


def test_paystack_hmac_sha512_webhook_and_idempotent_license(tmp_path):
    cat = ForgeCatalog()
    gk = GateKeeper(data_dir=tmp_path, catalog=cat)
    secret = "sk_test_sa_starter_secret_123"
    body = json.dumps(
        {
            "event": "charge.success",
            "data": {
                "reference": "ps_ref_999",
                "customer": {"email": "trader@joburg.co.za"},
                "metadata": {"product_slug": "alphadesk", "tier_id": "pro", "billing": "monthly"},
            },
        }
    ).encode("utf-8")
    good_sig = hmac.new(secret.encode("utf-8"), body, hashlib.sha512).hexdigest()
    assert verify_paystack_signature(body, good_sig, secret)
    assert not verify_paystack_signature(body, "deadbeef", secret)

    with pytest.raises(PermissionError):
        gk.handle_paystack_webhook(body, "forged_sig", secret_override=secret)

    out1 = gk.handle_paystack_webhook(body, good_sig, secret_override=secret)
    out2 = gk.handle_paystack_webhook(body, good_sig, secret_override=secret)
    assert out1["handled"] is True
    # Idempotent on reference: duplicate webhook delivery returns exact same license key
    assert out1["entitlement"]["license_key"] == out2["entitlement"]["license_key"]
    v = gk.verify_key(out1["entitlement"]["license_key"])
    assert v["valid"] is True and v["payload"]["tier"] == "pro" and v["payload"]["product"] == "alphadesk"


def test_lemonsqueezy_hmac_sha256_webhook(tmp_path):
    cat = ForgeCatalog()
    gk = GateKeeper(data_dir=tmp_path, catalog=cat)
    secret = "ls_whsec_fallback_456"
    body = json.dumps(
        {
            "meta": {"event_name": "order_created", "custom_data": {"product_slug": "macropulse", "tier_id": "elite"}},
            "data": {"id": "7788", "attributes": {"user_email": "quant@cape.co.za"}},
        }
    ).encode("utf-8")
    sig = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    assert verify_lemonsqueezy_signature(body, sig, secret)
    out = gk.handle_lemonsqueezy_webhook(body, sig, secret_override=secret)
    assert out["handled"] is True
    v = gk.verify_key(out["entitlement"]["license_key"])
    assert v["valid"] and v["payload"]["product"] == "macropulse" and v["payload"]["tier"] == "elite"


def test_sandbox_checkout_and_live_guard(tmp_path, monkeypatch):
    monkeypatch.delenv("PAYSTACK_SECRET_KEY", raising=False)
    cat = ForgeCatalog()
    gk = GateKeeper(data_dir=tmp_path, catalog=cat)
    sess = asyncio.run(
        gk.start_checkout(
            product_slug="alphadesk",
            tier_id="pro",
            email="dev@pretoria.co.za",
            currency="ZAR",
            provider="paystack",
        )
    )
    assert sess["mode"] == "sandbox_simulation"
    ent = gk.complete_sandbox_session(sess["reference"])
    assert ent["license_key"].startswith("FORGE1.")
    # Force session mode to 'live' and confirm sandbox-complete rejects it
    gk.state["sessions"][sess["reference"]]["mode"] = "live"
    with pytest.raises(PermissionError):
        gk.complete_sandbox_session(sess["reference"])


def test_concierge_bot_rag_and_pulsemetrics_beacon(tmp_path):
    cat = ForgeCatalog()
    router = MeshGPURouter(RouterConfig(mode="deterministic_only"))
    bot = ConciergeBot(cat, router=router)
    ans = asyncio.run(bot.ask("Can I pay in ZAR in South Africa without a registered company?"))
    assert "Paystack" in ans["reply"] and "ZAR" in ans["reply"]
    p_ans = asyncio.run(bot.ask("How much does AlphaDesk Pro cost?", product_slug="alphadesk"))
    assert "R299" in p_ans["reply"] and "$19" in p_ans["reply"]

    assert len(PULSE_BEACON_JS.encode("utf-8")) < 2048
    raw_ip = "196.25.1.42"
    vid = daily_visitor_hash(raw_ip, "Mozilla/5.0")
    assert raw_ip not in vid and len(vid) == 16
    pm = PulseMetrics(tmp_path)
    pm.record(event="page_view", product="alphadesk", visitor_id=vid)
    pm.record(event="checkout_started", product="alphadesk", visitor_id=vid)
    pm.record(event="license_issued", product="alphadesk", visitor_id=vid)
    s = pm.summary("alphadesk")
    assert s["unique_visitors_today"] == 1 and s["cookieless"] is True
    assert next(f for f in s["funnel"] if f["step"] == "license_issued")["conversion_pct"] == 100.0


def test_forgelaunch_fastapi_router_e2e(tmp_path, monkeypatch):
    monkeypatch.delenv("PAYSTACK_SECRET_KEY", raising=False)
    app = FastAPI()
    app.include_router(
        build_forgelaunch_router(tmp_path, mesh_router=MeshGPURouter(RouterConfig(mode="deterministic_only")))
    )
    client = TestClient(app)

    cat = client.get("/api/forgelaunch/catalog")
    assert cat.status_code == 200 and len(cat.json()["products"]) >= 3

    co = client.post(
        "/api/forgelaunch/checkout",
        json={"product_slug": "alphadesk", "tier_id": "pro", "email": "za@test.co.za", "currency": "ZAR", "provider": "paystack"},
    )
    assert co.status_code == 200
    ref = co.json()["reference"]

    done = client.post("/api/forgelaunch/checkout/sandbox-complete", json={"reference": ref})
    assert done.status_code == 200
    key = done.json()["entitlement"]["license_key"]

    ver = client.post("/api/forgelaunch/license/verify", json={"license_key": key})
    assert ver.status_code == 200 and ver.json()["valid"] is True

    js = client.get("/api/forgelaunch/pulse.js")
    assert js.status_code == 200 and "forgePulse" in js.text

    summary = client.get("/api/forgelaunch/pulse/summary")
    assert summary.status_code == 200 and summary.json()["total_events"] >= 2


def test_pulse_beacon_accepts_text_plain_sendbeacon(tmp_path):
    app = FastAPI()
    app.include_router(
        build_forgelaunch_router(tmp_path, mesh_router=MeshGPURouter(RouterConfig(mode="deterministic_only")))
    )
    client = TestClient(app)
    resp = client.post(
        "/api/forgelaunch/pulse/event",
        content=json.dumps({"event": "page_view", "product": "forgelaunch", "path": "/"}),
        headers={"Content-Type": "text/plain;charset=UTF-8"},
    )
    assert resp.status_code == 200 and resp.json()["ok"] is True
    s = client.get("/api/forgelaunch/pulse/summary").json()
    assert next(f for f in s["funnel"] if f["step"] == "page_view")["count"] == 1
