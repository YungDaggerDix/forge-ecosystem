"""FastAPI REST surface for System 9: ForgeLaunch (/api/forgelaunch/*)."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import Response
from pydantic import BaseModel, Field

from packages.forgelaunch.catalog import ForgeCatalog
from packages.forgelaunch.concierge import ConciergeBot
from packages.forgelaunch.gatekeeper import GateKeeper, ProviderName
from packages.forgelaunch.pulsemetrics import PULSE_BEACON_JS, PulseMetrics, daily_visitor_hash
from packages.shared_llm.router import MeshGPURouter


class CheckoutRequest(BaseModel):
    product_slug: str = "alphadesk"
    tier_id: Literal["free", "pro", "elite"] = "pro"
    email: str = Field(min_length=3)
    currency: Literal["ZAR", "USD"] = "ZAR"
    billing: Literal["monthly", "annual"] = "monthly"
    provider: ProviderName = "paystack"
    callback_url: str = "https://example.com/checkout"


class SandboxCompleteRequest(BaseModel):
    reference: str


class VerifyLicenseRequest(BaseModel):
    license_key: str


class ConciergeAskRequest(BaseModel):
    question: str
    product_slug: str | None = None
    currency: Literal["ZAR", "USD"] = "ZAR"


class PulseEventRequest(BaseModel):
    event: str = "page_view"
    product: str = "forgelaunch"
    path: str = "/"
    referrer: str = ""
    meta: dict[str, Any] = Field(default_factory=dict)


def build_forgelaunch_router(
    data_dir: Path,
    mesh_router: MeshGPURouter | None = None,
    products_dir: Path | None = None,
) -> APIRouter:
    router = APIRouter()
    catalog = ForgeCatalog(products_dir=products_dir)
    gatekeeper = GateKeeper(data_dir=data_dir, catalog=catalog)
    concierge = ConciergeBot(catalog=catalog, router=mesh_router)
    pulse = PulseMetrics(data_dir=data_dir)

    @router.get("/api/forgelaunch/catalog")
    async def list_catalog() -> dict[str, Any]:
        return {
            "products": [p.model_dump(mode="json") for p in catalog.list_products()],
            "gatekeeper": gatekeeper.status(),
        }

    @router.get("/api/forgelaunch/catalog/{slug}")
    async def get_catalog_item(slug: str) -> dict[str, Any]:
        p = catalog.get_product(slug)
        if not p:
            raise HTTPException(status_code=404, detail=f"Product '{slug}' not found")
        return p.model_dump(mode="json")

    @router.post("/api/forgelaunch/checkout")
    async def create_checkout(req: CheckoutRequest, request: Request) -> dict[str, Any]:
        vid = daily_visitor_hash(
            request.client.host if request.client else "0.0.0.0",
            request.headers.get("user-agent", ""),
        )
        pulse.record(
            event="checkout_started",
            product=req.product_slug,
            path="/checkout",
            visitor_id=vid,
            meta={"tier": req.tier_id, "currency": req.currency, "provider": req.provider},
        )
        try:
            res = await gatekeeper.start_checkout(
                product_slug=req.product_slug,
                tier_id=req.tier_id,
                email=req.email,
                currency=req.currency,
                billing=req.billing,
                provider=req.provider,
                callback_url=req.callback_url,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        if res.get("mode") == "instant_free":
            pulse.record(event="license_issued", product=req.product_slug, path="/checkout", visitor_id=vid)
        return res

    @router.post("/api/forgelaunch/checkout/sandbox-complete")
    async def complete_sandbox(req: SandboxCompleteRequest, request: Request) -> dict[str, Any]:
        try:
            ent = gatekeeper.complete_sandbox_session(req.reference)
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        vid = daily_visitor_hash(
            request.client.host if request.client else "0.0.0.0",
            request.headers.get("user-agent", ""),
        )
        pulse.record(event="license_issued", product=ent["product_slug"], path="/checkout/complete", visitor_id=vid)
        return {"entitlement": ent, "license_public_key": gatekeeper.public_key}

    @router.post("/api/forgelaunch/webhooks/paystack")
    async def paystack_webhook(request: Request) -> dict[str, Any]:
        raw = await request.body()
        sig = request.headers.get("x-paystack-signature", "")
        try:
            out = gatekeeper.handle_paystack_webhook(raw, sig)
        except PermissionError as exc:
            raise HTTPException(status_code=401, detail=str(exc)) from exc
        if out.get("handled"):
            ent = out["entitlement"]
            pulse.record(event="license_issued", product=ent["product_slug"], path="/webhooks/paystack")
        return out

    @router.post("/api/forgelaunch/webhooks/lemonsqueezy")
    async def lemonsqueezy_webhook(request: Request) -> dict[str, Any]:
        raw = await request.body()
        sig = request.headers.get("X-Signature", "")
        try:
            out = gatekeeper.handle_lemonsqueezy_webhook(raw, sig)
        except PermissionError as exc:
            raise HTTPException(status_code=401, detail=str(exc)) from exc
        if out.get("handled"):
            ent = out["entitlement"]
            pulse.record(event="license_issued", product=ent["product_slug"], path="/webhooks/lemonsqueezy")
        return out

    @router.post("/api/forgelaunch/license/verify")
    async def verify_license_endpoint(req: VerifyLicenseRequest) -> dict[str, Any]:
        return gatekeeper.verify_key(req.license_key)

    @router.post("/api/forgelaunch/concierge/ask")
    async def ask_concierge(req: ConciergeAskRequest) -> dict[str, Any]:
        return await concierge.ask(req.question, product_slug=req.product_slug, currency=req.currency)

    @router.get("/api/forgelaunch/pulse.js")
    async def pulse_beacon() -> Response:
        return Response(content=PULSE_BEACON_JS, media_type="application/javascript")

    @router.post("/api/forgelaunch/pulse/event")
    async def pulse_event(request: Request) -> dict[str, Any]:
        import json as _json

        raw = await request.body()
        try:
            parsed = _json.loads(raw.decode("utf-8")) if raw else {}
        except Exception:
            parsed = {}
        req = PulseEventRequest.model_validate(parsed if isinstance(parsed, dict) else {})
        vid = daily_visitor_hash(
            request.client.host if request.client else "0.0.0.0",
            request.headers.get("user-agent", ""),
        )
        pulse.record(event=req.event, product=req.product, path=req.path, referrer=req.referrer, visitor_id=vid, meta=req.meta)
        return {"ok": True}

    @router.get("/api/forgelaunch/pulse/summary")
    async def pulse_summary(product: str = Query(default="ALL")) -> dict[str, Any]:
        return pulse.summary(None if product == "ALL" else product)

    # ---- Wave 4 ForgeLaunch Growth & ZAR Monetization (#322, #323, #324, #326, #327, #359) ----
    @router.get("/api/forgelaunch/pricing/quote")
    async def pricing_quote(
        billing: str = Query(default="monthly"),
        usd_to_zar: float = Query(default=18.65, gt=1.0, le=100.0),
    ) -> dict[str, Any]:
        is_annual = billing.lower() in ("annual", "yearly")
        discount = 0.75 if is_annual else 1.0
        tiers = [
            {"tier": "FREE", "label": "Open-Core Local", "usd_monthly": 0.0, "zar_monthly": 0.0, "features": ["Full Backtester & Exact 1R", "Local 5060Ti MeshGPU", "30m Delayed SignalRelay"]},
            {"tier": "PRO", "label": "AlphaDesk Pro", "usd_monthly": round(29.0 * discount, 2), "zar_monthly": round(29.0 * discount * usd_to_zar, 0), "features": ["0s Real-Time SignalRelay", "2D LiqMap & VeloFlow Alerts", "EyeHawk AI & ExchangeSync Pro"]},
            {"tier": "QUANT", "label": "Institutional Quant Desk", "usd_monthly": round(79.0 * discount, 2), "zar_monthly": round(79.0 * discount * usd_to_zar, 0), "features": ["Multi-Account API", "Priority Cloud Workers", "White-Label Tear Sheets"]},
        ]
        return {"billing": "annual (25% off)" if is_annual else "monthly", "usd_to_zar": usd_to_zar, "tiers": tiers}

    @router.post("/api/forgelaunch/trial/mint")
    async def mint_7day_trial(payload: dict[str, Any]) -> dict[str, Any]:
        email = str(payload.get("email") or "trial@alphadesk.local").strip().lower()
        product = str(payload.get("product_slug") or "alphadesk").strip().lower()
        ent = gatekeeper.mint_entitlement(
            email=email,
            product_slug=product,
            tier_id="pro",
            provider="trial_7d",
            reference=f"trial7d_{email}",
            days=7,
        )
        pulse.record(event="trial_7d_minted", product=product, path="/trial/mint")
        return {"ok": True, "trial_days": 7, "entitlement": ent}

    @router.post("/api/forgelaunch/referral/create")
    async def create_referral(payload: dict[str, Any]) -> dict[str, Any]:
        import hashlib as _hl

        email = str(payload.get("email") or "trader@alphadesk.local").strip().lower()
        code = "FORGE-" + _hl.sha256(email.encode()).hexdigest()[:6].upper()
        return {
            "email": email,
            "referral_code": code,
            "share_url": f"https://quantalpha.cloud.run/?ref={code}",
            "reward": "+14 free Pro days for both referrer and referred trader",
        }

    @router.get("/api/forgelaunch/revenue/mrr")
    async def revenue_mrr_dashboard(usd_to_zar: float = Query(default=18.65)) -> dict[str, Any]:
        ents = gatekeeper.state.get("entitlements", [])
        pro_n = sum(1 for e in ents if str(e.get("tier_id", "")).lower() == "pro" and e.get("provider") != "trial_7d")
        trial_n = sum(1 for e in ents if e.get("provider") == "trial_7d")
        mrr_usd = round(pro_n * 29.0, 2)
        return {
            "active_entitlements": len(ents),
            "paid_pro_seats": pro_n,
            "active_7d_trials": trial_n,
            "mrr_usd": mrr_usd,
            "arr_usd": round(mrr_usd * 12.0, 2),
            "mrr_zar": round(mrr_usd * usd_to_zar, 2),
            "payment_primary": "Paystack (South Africa ZAR/USD)",
        }

    return router
