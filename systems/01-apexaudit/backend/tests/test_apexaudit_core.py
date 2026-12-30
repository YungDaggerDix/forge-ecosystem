"""End-to-end verification tests for System 1: ApexAudit / FixForge (S1.1–S1.10, USD-Only, ForgeGate)."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from packages.apexaudit.router import build_apexaudit_router
from packages.forgelaunch.router import build_forgelaunch_router


BROKEN_LOCAL_SITE_HTML = """<!DOCTYPE html>
<html>
<head><title>Home</title></head>
<body>
  <table><tr><td>Welcome to Acme Dental Clinic</td></tr></table>
  <p>Contact us sometime.</p>
  <img src="banner.jpg" />
  <script src="jquery.min.js"></script>
</body>
</html>"""


def _build_test_client(tmp_path: Path) -> TestClient:
    app = FastAPI()
    fl = build_forgelaunch_router(data_dir=tmp_path)
    app.include_router(fl)
    app.include_router(
        build_apexaudit_router(
            data_dir=tmp_path,
            public_key_provider=lambda: fl.gatekeeper.public_key,  # type: ignore[attr-defined]
            revoked_ids_provider=fl.growth.revoked_set,  # type: ignore[attr-defined]
        )
    )
    return TestClient(app)


def test_apexaudit_full_agency_pipeline_usd_and_scrubbed(tmp_path: Path) -> None:
    client = _build_test_client(tmp_path)

    # Health check (both primary /api/outreachaudit and backward-compatible /api/apexaudit)
    h = client.get("/api/outreachaudit/health")
    assert h.status_code == 200
    assert h.json()["currency"] == "USD"
    assert h.json()["archetypes_count"] == 10 and h.json()["presets_count"] == 4
    assert client.get("/api/apexaudit/health").status_code == 200

    # S1.1 Bulk URL / CSV import
    imp = client.post(
        "/api/outreachaudit/prospects/import-csv",
        json={"csv_text": "name,url,city\nAcme Dental,acmedental.example,Austin\nPeak Solar,https://peaksolar.example,Denver"},
    )
    assert imp.status_code == 200
    assert imp.json()["count"] == 2

    # S1.2 7-Vector DeepAudit + SpiderWeb UI Layer + S1.3 USD LeakCalc + WebRebuild bundle
    aud = client.post(
        "/api/outreachaudit/audit",
        json={
            "url": "http://acmedental.example",
            "niche": "dentist",
            "business_name": "Acme Dental Studio",
            "html_override": BROKEN_LOCAL_SITE_HTML,
            "ttfb_ms_override": 2350.0,
        },
    )
    assert aud.status_code == 200
    data = aud.json()
    audit = data["audit"]
    assert audit["overall_score"] < 55
    assert audit["projected_after_score"] >= 94
    assert audit["spiderweb_ui"]["spiderweb_score"] < 50
    assert audit["detected_archetype"] == "dental_medical"
    assert audit["roi_usd"]["currency"] == "USD"
    assert audit["roi_usd"]["estimated_monthly_leak_usd"] >= 1000
    assert audit["roi_usd"]["recommended_package"]["one_time_usd"] == 2400

    token = audit["share_token"]
    audit_id = audit["audit_id"]

    # Preset lock & multi-preset WebRebuild HTML rendering
    lock = client.patch(f"/api/outreachaudit/report/{token}/preset", json={"archetype": "dental_medical", "preset": "obsidian"})
    assert lock.status_code == 200 and lock.json()["selected_preset"] == "obsidian"

    prev = client.get(f"/api/outreachaudit/preview/{token}.html?archetype=dental_medical&preset=obsidian")
    assert prev.status_code == 200
    assert "Acme Dental Studio" in prev.text
    assert "sw-ai-drawer" in prev.text and "sw-mobile-dock" in prev.text

    widget = client.get(f"/api/outreachaudit/widget/{token}.js")
    assert widget.status_code == 200
    assert "Acme Dental Studio" in widget.text

    chat = client.post(f"/api/outreachaudit/chatbot/{token}", json={"question": "How much does a quote cost?"})
    assert chat.status_code == 200
    assert "USD" in chat.json()["reply"]

    # S1.6 Human-approved outreach draft + suppression enforcement
    draft = client.post(
        "/api/apexaudit/outreach/draft",
        json={"audit_id": audit_id, "share_base_url": "https://apexaudit.cloud.run"},
    )
    assert draft.status_code == 200
    djson = draft.json()
    assert djson["human_approval_required"] is True
    assert f"https://apexaudit.cloud.run/r/{token}" in djson["email_body"]
    assert "opt out" in djson["email_body"].lower()
    # Scrub check: zero personal PC specs or ZAR references
    combined = (djson["email_body"] + prev.text + chat.json()["reply"]).lower()
    for banned in ("5060", "ryzen", "south africa", "cipc", "pretoria", "zar"):
        assert banned not in combined

    # S1.7 DealCRM stage progression + USD proposal
    deals = client.get("/api/apexaudit/crm/deals").json()["deals"]
    assert len(deals) == 1
    deal_id = deals[0]["deal_id"]
    upd = client.patch(f"/api/apexaudit/crm/deals/{deal_id}", json={"stage": "WON_PAID", "outreach_approved": True})
    assert upd.status_code == 200
    assert upd.json()["deal"]["stage"] == "WON_PAID"

    prop = client.get(f"/api/apexaudit/crm/deals/{deal_id}/proposal")
    assert prop.status_code == 200
    assert prop.json()["currency"] == "USD"
    assert prop.json()["deposit_50pct_usd"] == prop.json()["one_time_build_usd"] * 0.5

    # S1.8 ClientPortal summary + S1.10 White-label brand update
    brand_upd = client.patch("/api/apexaudit/brand", json={"agency_name": "NorthStar Digital Labs"})
    assert brand_upd.status_code == 200
    summary = client.get("/api/apexaudit/portal/summary").json()
    assert summary["won_revenue_usd"] >= 2400
    assert summary["retainer_mrr_usd"] >= 249
    assert summary["agency_brand"]["agency_name"] == "NorthStar Digital Labs"

    # Suppression blocks future outreach drafts for that domain
    sup = client.post("/api/apexaudit/outreach/suppress", json={"email_or_domain": "acmedental.example"})
    assert sup.status_code == 200
    blocked = client.post("/api/apexaudit/outreach/draft", json={"audit_id": audit_id})
    assert blocked.status_code == 409


def test_apexaudit_forgegate_pro_license_and_revocation(tmp_path: Path) -> None:
    client = _build_test_client(tmp_path)

    aud = client.post(
        "/api/apexaudit/audit",
        json={"url": "https://testbiz.example", "html_override": BROKEN_LOCAL_SITE_HTML},
    ).json()["audit"]
    token = aud["share_token"]

    # Without license -> 402 Upgrade Required
    unauth = client.get(f"/api/apexaudit/pro/whitelabel-pack/{token}")
    assert unauth.status_code == 402

    # Mint All-Access Pro FORGE1 key via ForgeLaunch v2 sandbox checkout
    co = client.post(
        "/api/forgelaunch/checkout",
        json={
            "product_slug": "all-access",
            "tier_id": "pro",
            "email": "agency@example.com",
            "currency": "USD",
            "billing": "monthly",
            "provider": "paystack",
            "coupon_code": "LAUNCH25",
        },
    ).json()
    done = client.post("/api/forgelaunch/checkout/sandbox-complete", json={"reference": co["reference"]}).json()
    key = done["entitlement"]["license_key"]
    lid = done["entitlement"]["lid"]

    # With valid All-Access Pro key -> 200 OK
    ok = client.get(f"/api/apexaudit/pro/whitelabel-pack/{token}", headers={"X-Forge-License": key})
    assert ok.status_code == 200
    assert ok.json()["is_all_access"] is True

    # Revoke key via ForgeLaunch CRL -> immediately returns 402 on ApexAudit!
    rev = client.post("/api/forgelaunch/license/revoke", json={"lid": lid, "reason": "chargeback"})
    assert rev.status_code == 200
    revoked_resp = client.get(f"/api/apexaudit/pro/whitelabel-pack/{token}", headers={"X-Forge-License": key})
    assert revoked_resp.status_code == 402
