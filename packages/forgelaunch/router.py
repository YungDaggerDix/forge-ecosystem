"""System 9: ForgeLaunch v2 FastAPI Router (USD-only Catalog, AutoShipper, GateKeeper, Portal, SplitLab, Affiliates, LaunchKit & PulseMetrics)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field

from packages.forgelaunch.autoshipper import generate_launchkit, scan_system_to_manifest
from packages.forgelaunch.catalog import ForgeCatalog
from packages.forgelaunch.concierge import ConciergeBot
from packages.forgelaunch.experiments import GrowthEngine
from packages.forgelaunch.gatekeeper import GateKeeper, ProviderName
from packages.forgelaunch.pulsemetrics import PULSE_BEACON_JS, PulseMetrics, daily_visitor_hash
from packages.shared_llm.router import MeshGPURouter


class CheckoutRequest(BaseModel):
    product_slug: str
    tier_id: str = "pro"
    email: str = Field(min_length=3)
    currency: Literal["USD", "ZAR"] = "USD"
    billing: Literal["monthly", "annual"] = "monthly"
    provider: ProviderName = "paystack"
    callback_url: str = "https://example.com/checkout/complete"
    coupon_code: str = ""
    referral_code: str = ""
    utm_source: str = ""
    utm_medium: str = ""
    utm_campaign: str = ""
    utm_content: str = ""


class SandboxCompleteRequest(BaseModel):
    reference: str


class VerifyLicenseRequest(BaseModel):
    license_key: str


class ConciergeAskRequest(BaseModel):
    question: str = Field(min_length=2)
    product_slug: str | None = None
    currency: Literal["USD", "ZAR"] = "USD"


class PulseEventRequest(BaseModel):
    event: str = "page_view"
    product: str = "forgelaunch"
    path: str = "/"
    referrer: str = ""
    meta: dict[str, Any] = Field(default_factory=dict)


class AutoShipRequest(BaseModel):
    repo_path: str
    slug: str
    name: str | None = None
    category: str = "SaaS Automation"
    live_url: str = ""
    pro_price_usd: float = 29.0
    elite_price_usd: float = 79.0
    theme_preset: str = "agency_editorial"
    write_to_catalog: bool = False


class WaitlistRequest(BaseModel):
    email: str = Field(min_length=3)
    product_slug: str
    source: str = "storefront"


class RevokeRequest(BaseModel):
    lid: str
    reason: str = "refund"


class ExperimentEventRequest(BaseModel):
    experiment_id: str
    variant: Literal["A", "B"]
    event: Literal["impression", "conversion"]
    utm_source: str = ""


def build_forgelaunch_router(data_dir: Path, mesh_router: MeshGPURouter | None = None) -> APIRouter:
    router = APIRouter(tags=["forgelaunch-v2"])
    catalog = ForgeCatalog()
    growth = GrowthEngine(data_dir=data_dir)
    gatekeeper = GateKeeper(data_dir=data_dir, catalog=catalog, revoked_provider=growth.revoked_set)
    concierge = ConciergeBot(catalog=catalog, router=mesh_router)
    pulse = PulseMetrics(data_dir=data_dir)
    repo_root = Path(__file__).resolve().parents[2]
    router.gatekeeper = gatekeeper  # type: ignore[attr-defined]
    router.growth = growth  # type: ignore[attr-defined]
    router.catalog = catalog  # type: ignore[attr-defined]
    router.pulse = pulse  # type: ignore[attr-defined]

    @router.get("/api/forgelaunch/catalog")
    async def get_catalog() -> dict[str, Any]:
        products = catalog.reload()
        return {
            "currency": "USD",
            "products": [p.model_dump() for p in products],
            "all_access_bundle": {
                "slug": "all-access",
                "name": "Foundry All-Access Pass",
                "price_usd": 69,
                "annual_monthly_usd": 55,
                "description": "One wildcard FORGE1 key unlocking Pro across every product in the Foundry catalog.",
            },
            "gatekeeper": gatekeeper.status(),
        }

    @router.get("/api/forgelaunch/products/{slug}")
    async def get_product_detail(slug: str) -> dict[str, Any]:
        catalog.reload()
        prod = catalog.get_product(slug)
        if not prod:
            raise HTTPException(status_code=404, detail=f"Product '{slug}' not found")
        return {"product": prod.model_dump(), "launchkit": generate_launchkit(prod)}

    @router.get("/api/forgelaunch/launchkit/{slug}")
    async def get_launchkit(slug: str) -> dict[str, Any]:
        catalog.reload()
        prod = catalog.get_product(slug)
        if not prod:
            raise HTTPException(status_code=404, detail=f"Product '{slug}' not found")
        return generate_launchkit(prod)

    @router.post("/api/forgelaunch/autoship")
    async def autoship_system(req: AutoShipRequest) -> dict[str, Any]:
        try:
            res = scan_system_to_manifest(
                repo_root=repo_root,
                repo_path=req.repo_path,
                slug=req.slug,
                name=req.name,
                category=req.category,
                live_url=req.live_url,
                pro_price_usd=req.pro_price_usd,
                elite_price_usd=req.elite_price_usd,
                theme_preset=req.theme_preset,
                write_to_catalog=req.write_to_catalog,
            )
            if req.write_to_catalog:
                catalog.reload()
            return res
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.get("/api/forgelaunch/coupons/check")
    async def check_coupon(code: str = Query(default="")) -> dict[str, Any]:
        return growth.evaluate_coupon(code)

    @router.post("/api/forgelaunch/checkout")
    async def start_checkout(req: CheckoutRequest, request: Request) -> dict[str, Any]:
        coupon = growth.evaluate_coupon(req.coupon_code)
        disc = coupon["discount_pct"] if coupon["valid"] else 0.0
        try:
            session = await gatekeeper.start_checkout(
                product_slug=req.product_slug,
                tier_id=req.tier_id,
                email=req.email,
                currency="USD",
                billing=req.billing,
                provider=req.provider,
                callback_url=req.callback_url,
                discount_pct=disc,
                referral_code=req.referral_code,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        vid = daily_visitor_hash(request.client.host if request.client else "0.0.0.0", request.headers.get("user-agent", ""))
        utm_meta = {
            k: v.strip()
            for k, v in {
                "utm_source": req.utm_source,
                "utm_medium": req.utm_medium,
                "utm_campaign": req.utm_campaign,
                "utm_content": req.utm_content,
            }.items()
            if v and v.strip()
        }
        ref_id = str(session.get("reference") or "")
        if ref_id and utm_meta and ref_id in gatekeeper.state.get("sessions", {}):
            gatekeeper.state["sessions"][ref_id]["utm"] = utm_meta
        pulse.record(
            event="checkout_started",
            product=req.product_slug,
            path="/checkout",
            visitor_id=vid,
            meta={"tier": req.tier_id, "currency": "USD", "provider": req.provider, "coupon": coupon["code"] if coupon["valid"] else "", **utm_meta},
        )
        if session.get("mode") == "instant_free" and session.get("entitlement"):
            pulse.record(
                event="license_issued",
                product=req.product_slug,
                path="/checkout/free",
                visitor_id=vid,
                meta={"tier": req.tier_id, "amount_usd": 0.0, **utm_meta},
            )
        return {**session, "coupon_applied": coupon if coupon["valid"] else None}

    @router.post("/api/forgelaunch/checkout/sandbox-complete")
    async def sandbox_complete(req: SandboxCompleteRequest, request: Request) -> dict[str, Any]:
        try:
            ent = gatekeeper.complete_sandbox_session(req.reference)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc

        sess = gatekeeper.state.get("sessions", {}).get(req.reference) or {}
        if sess.get("referral_code"):
            growth.credit_affiliate(sess["referral_code"], float(ent.get("amount_usd") or 0.0))
        growth.queue_lifecycle_email(
            kind="license_receipt",
            to_email=ent.get("email", ""),
            product_slug=ent["product_slug"],
            license_key=ent["license_key"],
            amount_usd=float(ent.get("amount_usd") or 0.0),
        )
        vid = daily_visitor_hash(request.client.host if request.client else "0.0.0.0", request.headers.get("user-agent", ""))
        utm_meta = sess.get("utm") if isinstance(sess.get("utm"), dict) else {}
        pulse.record(
            event="license_issued",
            product=ent["product_slug"],
            path="/checkout/complete",
            visitor_id=vid,
            meta={"tier": ent["tier_id"], "amount_usd": ent.get("amount_usd", 0.0), **utm_meta},
        )
        return {"ok": True, "entitlement": ent}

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
        sig = request.headers.get("x-signature", "")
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

    @router.post("/api/forgelaunch/license/revoke")
    async def revoke_license_endpoint(req: RevokeRequest) -> dict[str, Any]:
        return growth.revoke_license_id(req.lid, reason=req.reason)

    @router.get("/api/forgelaunch/portal/lookup")
    async def portal_lookup(email: str = Query(..., min_length=3)) -> dict[str, Any]:
        items = gatekeeper.lookup_by_email(email)
        return {"email": email.strip().lower(), "total": len(items), "entitlements": items}

    @router.post("/api/forgelaunch/waitlist")
    async def join_waitlist(req: WaitlistRequest) -> dict[str, Any]:
        return growth.join_waitlist(req.email, req.product_slug, source=req.source)

    @router.post("/api/forgelaunch/concierge/ask")
    async def ask_concierge(req: ConciergeAskRequest) -> dict[str, Any]:
        return await concierge.ask(req.question, product_slug=req.product_slug, currency="USD")

    @router.get("/api/forgelaunch/pulse.js")
    async def pulse_beacon() -> Response:
        return Response(content=PULSE_BEACON_JS, media_type="application/javascript")

    @router.post("/api/forgelaunch/pulse/event")
    async def pulse_event(request: Request) -> dict[str, Any]:
        raw = await request.body()
        try:
            parsed = json.loads(raw.decode("utf-8")) if raw else {}
        except Exception:
            parsed = {}
        req = PulseEventRequest.model_validate(parsed if isinstance(parsed, dict) else {})
        vid = daily_visitor_hash(request.client.host if request.client else "0.0.0.0", request.headers.get("user-agent", ""))
        pulse.record(event=req.event, product=req.product, path=req.path, referrer=req.referrer, visitor_id=vid, meta=req.meta)
        return {"ok": True}

    @router.get("/api/forgelaunch/pulse/summary")
    async def pulse_summary(product: str = Query(default="ALL")) -> dict[str, Any]:
        return {
            **pulse.summary(None if product == "ALL" else product),
            "experiments": growth.experiment_summary(),
        }

    @router.get("/api/forgelaunch/pulse/campaigns")
    async def pulse_campaigns() -> dict[str, Any]:
        return {"campaigns": pulse.campaign_attribution_summary()}

    # ---- SplitLab A/B Experiments (#FL.6) ----
    @router.get("/api/forgelaunch/experiments/assign")
    async def assign_experiment(experiment_id: str = Query(...), request: Request = None) -> dict[str, Any]:  # type: ignore[assignment]
        ip = request.client.host if (request and request.client) else "0.0.0.0"
        ua = request.headers.get("user-agent", "") if request else ""
        vid = daily_visitor_hash(ip, ua)
        return growth.assign_variant(experiment_id, vid)

    @router.post("/api/forgelaunch/experiments/event")
    async def record_experiment(req: ExperimentEventRequest) -> dict[str, Any]:
        growth.record_experiment_event(req.experiment_id, req.variant, req.event, utm_source=req.utm_source)
        return {"ok": True}

    @router.get("/api/forgelaunch/experiments/summary")
    async def experiments_summary() -> dict[str, Any]:
        return {"experiments": growth.experiment_summary()}

    # ---- USD Pricing Quote, 7-Day Pro Trial, Affiliates & USD MRR Dashboard ----
    @router.get("/api/forgelaunch/pricing/quote")
    async def pricing_quote(billing: str = Query(default="monthly")) -> dict[str, Any]:
        is_annual = billing.lower() in ("annual", "yearly")
        discount = 0.80 if is_annual else 1.0
        tiers = [
            {"tier": "FREE", "label": "Open-Core", "usd_monthly": 0.0, "features": ["Self-hosted Docker core", "Cloud sandbox access", "Offline key support"]},
            {"tier": "PRO", "label": "Desk Pro", "usd_monthly": round(19.0 * discount, 2), "features": ["Instant 0s real-time workflows", "Full AI & analytics engine", "Cloud sync"]},
            {"tier": "ELITE", "label": "Syndicate & API", "usd_monthly": round(49.0 * discount, 2), "features": ["Programmatic REST API", "White-label exports", "Multi-seat commercial license"]},
            {"tier": "ALL_ACCESS", "label": "Forge All-Access Pass", "usd_monthly": round(69.0 * discount, 2), "features": ["Single wildcard FORGE1 key", "Unlocks Pro on every Forge product"]},
        ]
        return {"currency": "USD", "billing": "annual (20% off)" if is_annual else "monthly", "tiers": tiers}

    @router.post("/api/forgelaunch/trial/mint")
    async def mint_7day_trial(payload: dict[str, Any]) -> dict[str, Any]:
        email = str(payload.get("email") or "trial@forgelaunch.app").strip().lower()
        product = str(payload.get("product_slug") or "alphadesk").strip().lower()
        ent = gatekeeper.mint_entitlement(
            email=email,
            product_slug=product,
            tier_id="pro",
            provider="trial_7d",
            reference=f"trial7d_{product}_{email}",
            days=7,
            amount_usd=0.0,
        )
        growth.queue_lifecycle_email(kind="trial_started", to_email=email, product_slug=product, license_key=ent["license_key"])
        pulse.record(event="trial_7d_minted", product=product, path="/trial/mint")
        return {"ok": True, "trial_days": 7, "entitlement": ent}

    @router.post("/api/forgelaunch/referral/create")
    async def create_referral(payload: dict[str, Any]) -> dict[str, Any]:
        email = str(payload.get("email") or "partner@forgelaunch.app").strip().lower()
        aff = growth.register_affiliate(email)
        return {
            "email": email,
            "referral_code": aff["code"],
            "share_url": aff["share_url"],
            "commission_pct": aff["commission_pct"],
            "reward": "20% recurring USD commission or +14 free Pro days per referral",
        }

    @router.get("/api/forgelaunch/revenue/mrr")
    async def revenue_mrr_dashboard() -> dict[str, Any]:
        ents = gatekeeper.state.get("entitlements", [])
        paid = [e for e in ents if str(e.get("tier_id", "")).lower() != "free" and e.get("provider") != "trial_7d"]
        trial_n = sum(1 for e in ents if e.get("provider") == "trial_7d")
        mrr_usd = round(sum(float(e.get("amount_usd") or 19.0) for e in paid), 2)
        return {
            "currency": "USD",
            "active_entitlements": len(ents),
            "paid_seats": len(paid),
            "active_7d_trials": trial_n,
            "mrr_usd": mrr_usd,
            "arr_usd": round(mrr_usd * 12.0, 2),
            "persistence": gatekeeper.vault.last_backend,
        }

    return router
