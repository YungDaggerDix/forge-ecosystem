"""Tests for System 9: ForgeLaunch v2 (USD-Only, Zero Personal Specs, AutoShipper, ForgeGate, Portal, CRL, SplitLab, Affiliates, LaunchKit)."""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import json

from fastapi import Depends, FastAPI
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
from packages.shared_licensing.fastapi_gate import ForgeGate
from packages.shared_licensing.license import generate_keypair, issue_license
from packages.shared_llm.router import MeshGPURouter, RouterConfig


def test_catalog_loads_usd_manifests_with_zero_personal_specs():
    cat = ForgeCatalog()
    products = cat.list_products()
    slugs = [p.slug for p in products]
    assert slugs[0] == "alphadesk"
    assert {"alphadesk", "outreachaudit", "macropulse", "chartforge"} <= set(slugs)
    assert cat.get_product("apexaudit") is not None and cat.get_product("apexaudit").slug == "outreachaudit"
    ad = cat.get_product("alphadesk")
    assert ad is not None
    pro = ad.get_tier("pro")
    assert pro is not None and pro.price_usd == 19
    assert pro.annual_price(20.0) == pytest.approx(round(19 * 12 * 0.8, 2))
    assert ad.get_tier("free").annual_price() == 0.0

    # Privacy & USD-only guard across every public product manifest
    for p in products:
        blob = json.dumps(p.model_dump()).lower()
        for forbidden in ("5060", "ryzen", "south africa", "cipc", "pretoria", "joburg"):
            assert forbidden not in blob, f"Personal/regional leakage '{forbidden}' found in {p.slug}"


def test_paystack_hmac_sha512_webhook_and_idempotent_license(tmp_path):
    cat = ForgeCatalog()
    gk = GateKeeper(data_dir=tmp_path, catalog=cat)
    secret = "sk_test_global_secret_123"
    body = json.dumps(
        {
            "event": "charge.success",
            "data": {
                "reference": "ps_ref_999",
                "amount": 1900,
                "customer": {"email": "buyer@example.com"},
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
            "data": {"id": "7788", "attributes": {"user_email": "quant@example.com", "total_usd": 2900}},
        }
    ).encode("utf-8")
    sig = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    assert verify_lemonsqueezy_signature(body, sig, secret)
    out = gk.handle_lemonsqueezy_webhook(body, sig, secret_override=secret)
    assert out["handled"] is True
    v = gk.verify_key(out["entitlement"]["license_key"])
    assert v["valid"] and v["payload"]["product"] == "macropulse" and v["payload"]["tier"] == "elite"


def test_sandbox_checkout_usd_and_live_guard(tmp_path, monkeypatch):
    monkeypatch.delenv("PAYSTACK_SECRET_KEY", raising=False)
    cat = ForgeCatalog()
    gk = GateKeeper(data_dir=tmp_path, catalog=cat)
    sess = asyncio.run(
        gk.start_checkout(
            product_slug="alphadesk",
            tier_id="pro",
            email="buyer@company.com",
            currency="USD",
            provider="paystack",
        )
    )
    assert sess["mode"] == "sandbox_simulation"
    assert sess["currency"] == "USD"
    ent = gk.complete_sandbox_session(sess["reference"])
    assert ent["license_key"].startswith("FORGE1.")
    gk.state["sessions"][sess["reference"]]["mode"] = "live"
    with pytest.raises(PermissionError):
        gk.complete_sandbox_session(sess["reference"])


def test_concierge_usd_only_and_pulsemetrics_beacon(tmp_path):
    cat = ForgeCatalog()
    router = MeshGPURouter(RouterConfig(mode="deterministic_only"))
    bot = ConciergeBot(cat, router=router)
    ans = asyncio.run(bot.ask("How does USD billing and trials work?"))
    assert "USD" in ans["reply"] and "ZAR" not in ans["reply"] and "5060" not in ans["reply"]
    p_ans = asyncio.run(bot.ask("How much does AlphaDesk Pro cost?", product_slug="alphadesk"))
    assert "$19" in p_ans["reply"] and "R299" not in p_ans["reply"]

    assert len(PULSE_BEACON_JS.encode("utf-8")) < 2048
    raw_ip = "203.0.113.42"
    vid = daily_visitor_hash(raw_ip, "Mozilla/5.0")
    assert raw_ip not in vid and len(vid) == 16
    pm = PulseMetrics(tmp_path)
    pm.record(event="page_view", product="alphadesk", visitor_id=vid)
    pm.record(event="checkout_started", product="alphadesk", visitor_id=vid)
    pm.record(event="license_issued", product="alphadesk", visitor_id=vid)
    s = pm.summary("alphadesk")
    assert s["unique_visitors_today"] == 1 and s["cookieless"] is True
    assert next(f for f in s["funnel"] if f["step"] == "license_issued")["conversion_pct"] == 100.0


def test_forgegate_paywall_wildcard_bundle_and_revocation():
    priv, pub = generate_keypair()
    revoked: set[str] = set()
    gate = ForgeGate(product_slug="apexaudit", public_key_provider=lambda: pub, revoked_ids_provider=lambda: revoked)

    app = FastAPI()

    @app.get("/pro-only")
    def pro_only(ent=Depends(gate.require("pro"))):
        return {"ok": True, "tier": ent["tier"], "all_access": ent.get("is_all_access", False)}

    client = TestClient(app)
    assert client.get("/pro-only").status_code == 402

    # Wildcard All-Access key unlocks any product
    bundle_key = issue_license(priv, "*", "pro", "vip@company.com", days=30)
    r_ok = client.get("/pro-only", headers={"X-Forge-License": bundle_key})
    assert r_ok.status_code == 200 and r_ok.json()["all_access"] is True

    # Revoking the license ID immediately blocks access
    lid = gate.inspect_key(bundle_key)["payload"]["lid"]
    revoked.add(lid)
    assert client.get("/pro-only", headers={"X-Forge-License": bundle_key}).status_code == 402


def test_forgelaunch_v2_router_e2e(tmp_path, monkeypatch):
    monkeypatch.delenv("PAYSTACK_SECRET_KEY", raising=False)
    app = FastAPI()
    app.include_router(
        build_forgelaunch_router(tmp_path, mesh_router=MeshGPURouter(RouterConfig(mode="deterministic_only")))
    )
    client = TestClient(app)

    cat = client.get("/api/forgelaunch/catalog")
    assert cat.status_code == 200 and cat.json()["currency"] == "USD" and len(cat.json()["products"]) >= 4

    # All-Access Bundle checkout with LAUNCH25 coupon + affiliate ref
    aff = client.post("/api/forgelaunch/referral/create", json={"email": "partner@example.com"}).json()
    co = client.post(
        "/api/forgelaunch/checkout",
        json={
            "product_slug": "all-access",
            "tier_id": "pro",
            "email": "founder@startup.io",
            "currency": "USD",
            "coupon_code": "LAUNCH25",
            "referral_code": aff["referral_code"],
        },
    )
    assert co.status_code == 200
    assert co.json()["amount_major"] == pytest.approx(51.75)
    ref = co.json()["reference"]

    done = client.post("/api/forgelaunch/checkout/sandbox-complete", json={"reference": ref})
    assert done.status_code == 200
    ent = done.json()["entitlement"]
    key = ent["license_key"]

    # Portal lookup returns buyer's license
    portal = client.get("/api/forgelaunch/portal/lookup?email=founder@startup.io")
    assert portal.status_code == 200 and portal.json()["total"] == 1

    # Verify + Revoke + Re-verify
    assert client.post("/api/forgelaunch/license/verify", json={"license_key": key}).json()["valid"] is True
    client.post("/api/forgelaunch/license/revoke", json={"lid": ent["lid"], "reason": "test_refund"})
    assert client.post("/api/forgelaunch/license/verify", json={"license_key": key}).json()["valid"] is False

    # AutoShipper & LaunchKit & SplitLab & Waitlist
    ship = client.post(
        "/api/forgelaunch/autoship",
        json={"repo_path": "systems/03-alphadesk", "slug": "test-auto", "pro_price_usd": 29, "write_to_catalog": False},
    )
    assert ship.status_code == 200 and "price_usd: 29" in ship.json()["yaml"]
    lk = client.get("/api/forgelaunch/launchkit/apexaudit")
    assert lk.status_code == 200 and "product_hunt" in lk.json()
    wl = client.post("/api/forgelaunch/waitlist", json={"email": "early@agency.com", "product_slug": "flowforge"})
    assert wl.status_code == 200 and wl.json()["joined"] is True
    ab = client.get("/api/forgelaunch/experiments/assign?experiment_id=apexaudit_hero")
    assert ab.status_code == 200 and ab.json()["variant"] in ("A", "B")

    # text/plain sendBeacon compatibility
    resp = client.post(
        "/api/forgelaunch/pulse/event",
        content=json.dumps({"event": "page_view", "product": "forgelaunch", "path": "/"}),
        headers={"Content-Type": "text/plain;charset=UTF-8"},
    )
    assert resp.status_code == 200 and resp.json()["ok"] is True
