"""System 1: OutreachAudit / WebRebuild FastAPI Router (S1.1–S1.10, SpiderWeb 10x4 Compiler, Dual /api/outreachaudit + /api/apexaudit Aliases)."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Callable

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field

from packages.apexaudit.auditor import (
    audit_html_snapshot,
    compare_competitor_xray,
    run_live_website_audit,
)
from packages.apexaudit.crm import DEAL_STAGES, ApexCRMStore
from packages.apexaudit.fixforge import (
    answer_client_receptionist,
    generate_fixed_site_html,
    generate_fixforge_bundle,
    render_receptionist_widget_js,
)
from packages.apexaudit.outreach import check_sender_domain_health, draft_outreach_sequence
from packages.apexaudit.radar import discover_prospects_osm, parse_bulk_prospects_csv
from packages.shared_licensing.fastapi_gate import ForgeGate
from packages.spiderweb import list_archetypes, list_presets


class ProspectDiscoverRequest(BaseModel):
    niche: str = Field(default="dentist", min_length=2)
    city: str = Field(default="Austin", min_length=2)
    limit: int = Field(default=10, ge=1, le=25)


class ProspectImportRequest(BaseModel):
    csv_text: str = Field(min_length=3)
    default_niche: str = "service business"
    default_city: str = "Global"


class AuditRequest(BaseModel):
    url: str = Field(min_length=3)
    niche: str = "service business"
    business_name: str = ""
    html_override: str | None = None
    ttfb_ms_override: float = 1150.0


class CompetitorXRayRequest(BaseModel):
    prospect_audit_id: str | None = None
    prospect_url: str | None = None
    competitor_urls: list[str] = Field(min_length=1, max_length=3)
    niche: str = "service business"


class ChatbotAskRequest(BaseModel):
    question: str = Field(min_length=1)


class OutreachDraftRequest(BaseModel):
    audit_id: str
    share_base_url: str = ""


class SuppressRequest(BaseModel):
    email_or_domain: str = Field(min_length=3)


class DealUpdateRequest(BaseModel):
    stage: str
    outreach_approved: bool | None = None


class PresetLockRequest(BaseModel):
    archetype: str | None = None
    preset: str | None = None


class ClientApproveRequest(BaseModel):
    contact_name: str = ""
    contact_email: str = ""
    selected_preset: str | None = None
    selected_archetype: str | None = None
    notes: str = ""


class AgencyBrandUpdateRequest(BaseModel):
    agency_name: str | None = None
    sender_name: str | None = None
    accent_color: str | None = None
    opt_out_email: str | None = None


def build_apexaudit_router(
    data_dir: Path,
    *,
    public_key_provider: Callable[[], str] | None = None,
    revoked_ids_provider: Callable[[], set[str]] | None = None,
) -> APIRouter:
    router = APIRouter(tags=["outreachaudit-s1"])
    store = ApexCRMStore(data_dir=data_dir)
    pub_provider = public_key_provider or (lambda: os.getenv("FORGELAUNCH_LICENSE_PUBLIC_KEY", "").strip())
    gate = ForgeGate(
        product_slug="outreachaudit",
        accepted_slugs=("outreachaudit", "apexaudit"),
        public_key_provider=pub_provider,
        revoked_ids_provider=revoked_ids_provider,
        tier_hourly_limits={"free": 40, "pro": 1000, "elite": 10000},
    )

    def _public_base(request: Request) -> str:
        base = str(request.base_url).rstrip("/")
        if base.startswith("http://") and "localhost" not in base and "127.0.0.1" not in base:
            base = "https://" + base[7:]
        return base

    def _mount_prefix(prefix: str) -> None:
        @router.get(f"{prefix}/health")
        async def apex_health() -> dict[str, Any]:
            return {
                "status": "ok",
                "system": "System 1: OutreachAudit / WebRebuild",
                "currency": "USD",
                "engine": "SpiderWeb 10-Industry x 4-Preset Compiler",
                "subsystems": [
                    "S1.1 ProspectRadar",
                    "S1.2 DeepAudit 7-Vector + SpiderWeb UI Scanner",
                    "S1.3 USD LeakCalc ROI",
                    "S1.4 LivePreviewer (/r/<token>)",
                    "S1.5 WebRebuild 40-Preset 4-Module Factory",
                    "S1.6 OutreachForge",
                    "S1.7 DealCRM",
                    "S1.8 ClientPortal",
                    "S1.9 Competitor X-Ray",
                    "S1.10 White-Label Agency Mode",
                ],
                "archetypes_count": len(list_archetypes()),
                "presets_count": len(list_presets()),
                "audits_count": len(store.list_audits()),
                "deals_count": len(store.list_deals()),
            }

        @router.get(f"{prefix}/catalog/blueprints")
        async def catalog_blueprints() -> dict[str, Any]:
            return {"archetypes": list_archetypes(), "presets": list_presets()}

        @router.get(f"{prefix}/license/status")
        async def apex_license_status(
            x_forge_license: str | None = Header(default=None, alias="X-Forge-License"),
        ) -> dict[str, Any]:
            info = gate.inspect_key(x_forge_license)
            tier = info["tier"] if info["valid"] else "free"
            return {
                "product": "outreachaudit",
                "valid": info["valid"],
                "tier": tier,
                "reason": info["reason"],
                "is_all_access": bool(info.get("is_all_access", False)),
                "features": {
                    "unlimited_audits": tier in ("pro", "elite"),
                    "white_label_export": tier in ("pro", "elite"),
                    "multi_seat_agency": tier == "elite",
                },
            }

        @router.post(f"{prefix}/prospects/discover")
        async def discover_prospects(req: ProspectDiscoverRequest) -> dict[str, Any]:
            return await discover_prospects_osm(niche=req.niche, city=req.city, limit=req.limit)

        @router.post(f"{prefix}/prospects/import-csv")
        async def import_prospects(req: ProspectImportRequest) -> dict[str, Any]:
            leads = parse_bulk_prospects_csv(req.csv_text, default_niche=req.default_niche, default_city=req.default_city)
            return {"count": len(leads), "prospects": leads}

        @router.post(f"{prefix}/audit")
        async def run_audit(req: AuditRequest, request: Request) -> dict[str, Any]:
            if req.html_override is not None:
                audit = audit_html_snapshot(
                    url=req.url,
                    html=req.html_override,
                    headers={},
                    ttfb_ms=req.ttfb_ms_override,
                    status_code=200,
                    niche=req.niche,
                    business_name_override=req.business_name,
                )
            else:
                try:
                    audit = await run_live_website_audit(url=req.url, niche=req.niche, business_name=req.business_name)
                except ValueError as exc:
                    raise HTTPException(status_code=400, detail=str(exc)) from exc

            saved = store.save_audit(audit)
            brand = store.state.get("agency_brand") or {}
            base = _public_base(request)
            bundle = generate_fixforge_bundle(
                saved,
                api_base_url=base,
                agency_name=brand.get("agency_name", "OutreachAudit Studio"),
            )
            return {
                "audit": saved,
                "share_path": f"/r/{saved['share_token']}",
                "preview_html_path": f"{prefix}/preview/{saved['share_token']}.html",
                "fixforge": bundle,
                "webrebuild": bundle,
            }

        @router.get(f"{prefix}/audits")
        async def list_audits() -> dict[str, Any]:
            rows = store.list_audits()
            return {"count": len(rows), "audits": rows}

        @router.post(f"{prefix}/audit/competitor-xray")
        async def competitor_xray(req: CompetitorXRayRequest) -> dict[str, Any]:
            prospect_audit: dict[str, Any] | None = None
            if req.prospect_audit_id:
                prospect_audit = store.get_audit(req.prospect_audit_id)
            if not prospect_audit and req.prospect_url:
                prospect_audit = await run_live_website_audit(req.prospect_url, niche=req.niche)
                store.save_audit(prospect_audit)
            if not prospect_audit:
                raise HTTPException(status_code=404, detail="Provide a valid prospect_audit_id or prospect_url.")

            comp_audits: list[dict[str, Any]] = []
            for curl in req.competitor_urls[:3]:
                if curl.strip():
                    ca = await run_live_website_audit(curl.strip(), niche=req.niche)
                    comp_audits.append(ca)
            return compare_competitor_xray(prospect_audit, comp_audits)

        @router.get(f"{prefix}/report/{{token}}")
        async def get_public_report(
            token: str,
            request: Request,
            archetype: str | None = Query(default=None),
            preset: str | None = Query(default=None),
        ) -> dict[str, Any]:
            audit = store.get_audit_by_token(token)
            if not audit:
                raise HTTPException(status_code=404, detail=f"Report token '{token}' not found.")
            brand = store.state.get("agency_brand") or {}
            base = _public_base(request)
            bundle = generate_fixforge_bundle(
                audit,
                api_base_url=base,
                agency_name=brand.get("agency_name", "OutreachAudit Studio"),
                archetype=archetype,
                preset=preset,
            )
            return {
                "audit": audit,
                "agency_brand": brand,
                "preview_html_path": f"{prefix}/preview/{token}.html",
                "fixforge": bundle,
                "webrebuild": bundle,
            }

        @router.patch(f"{prefix}/report/{{token}}/preset")
        async def lock_report_preset(token: str, req: PresetLockRequest) -> dict[str, Any]:
            try:
                audit = store.set_report_preset(token, archetype=req.archetype, preset=req.preset)
            except KeyError as exc:
                raise HTTPException(status_code=404, detail=str(exc)) from exc
            return {
                "ok": True,
                "share_token": token,
                "selected_archetype": audit.get("selected_archetype"),
                "selected_preset": audit.get("selected_preset"),
            }

        @router.post(f"{prefix}/report/{{token}}/approve")
        async def client_approve_fix(token: str, req: ClientApproveRequest) -> dict[str, Any]:
            audit = store.get_audit_by_token(token)
            if not audit:
                raise HTTPException(status_code=404, detail=f"Report token '{token}' not found.")
            if req.selected_preset or req.selected_archetype:
                store.set_report_preset(token, archetype=req.selected_archetype, preset=req.selected_preset)
            deal = next((d for d in store.list_deals() if d.get("share_token") == token), None)
            if deal:
                store.update_deal_stage(deal["deal_id"], "REPLIED")
            return {
                "status": "approval_recorded",
                "share_token": token,
                "business_name": (audit.get("brand_profile") or {}).get("business_name", audit["domain"]),
                "selected_preset": req.selected_preset or audit.get("selected_preset") or audit.get("recommended_preset"),
                "deal_stage": "REPLIED",
                "message": "WebRebuild approval received. Your dedicated agency specialist has been notified.",
            }

        @router.get(f"{prefix}/preview/{{token}}.html")
        async def render_preview_html(
            token: str,
            archetype: str | None = Query(default=None),
            preset: str | None = Query(default=None),
            theme: str | None = Query(default=None),
            proof: int = Query(default=1),
        ) -> Response:
            audit = store.get_audit_by_token(token)
            if not audit:
                raise HTTPException(status_code=404, detail=f"Preview token '{token}' not found.")
            brand = store.state.get("agency_brand") or {}
            html_doc = generate_fixed_site_html(
                audit,
                agency_name=brand.get("agency_name", "OutreachAudit Studio"),
                archetype=archetype,
                preset=preset,
                theme=theme if theme in ("dark", "light") else None,
                proof_mode=bool(proof),
            )
            return Response(content=html_doc, media_type="text/html; charset=utf-8")

        @router.get(f"{prefix}/widget/{{token}}.js")
        async def render_widget_js(token: str, request: Request) -> Response:
            audit = store.get_audit_by_token(token)
            if not audit:
                raise HTTPException(status_code=404, detail=f"Widget token '{token}' not found.")
            base = _public_base(request)
            js_code = render_receptionist_widget_js(audit, api_base_url=base)
            return Response(content=js_code, media_type="application/javascript; charset=utf-8")

        @router.post(f"{prefix}/chatbot/{{token}}")
        async def ask_receptionist(token: str, req: ChatbotAskRequest) -> dict[str, Any]:
            audit = store.get_audit_by_token(token)
            if not audit:
                raise HTTPException(status_code=404, detail=f"Report token '{token}' not found.")
            deal = next((d for d in store.list_deals() if d.get("share_token") == token), None)
            if deal:
                deal["chatbot_leads_captured"] = int(deal.get("chatbot_leads_captured") or 0) + 1
                store._save()
            return answer_client_receptionist(audit, req.question)

        @router.post(f"{prefix}/outreach/draft")
        async def create_outreach_draft(req: OutreachDraftRequest) -> dict[str, Any]:
            audit = store.get_audit(req.audit_id)
            if not audit:
                raise HTTPException(status_code=404, detail=f"Audit '{req.audit_id}' not found.")
            bp = audit.get("brand_profile") or {}
            if store.is_suppressed(str(bp.get("email", "")), str(audit.get("domain", ""))):
                raise HTTPException(status_code=409, detail="Prospect email or domain is on the opt-out suppression list.")
            brand = store.state.get("agency_brand") or {}
            share_base = req.share_base_url.rstrip("/") or "https://apexaudit-web-547694679981.europe-west2.run.app"
            share_url = f"{share_base}/r/{audit['share_token']}"
            return draft_outreach_sequence(
                audit,
                share_report_url=share_url,
                sender_name=brand.get("sender_name", "Alex"),
                agency_name=brand.get("agency_name", "OutreachAudit Studio"),
                opt_out_email=brand.get("opt_out_email", "optout@outreachaudit.app"),
            )

        @router.get(f"{prefix}/outreach/dns-check")
        async def dns_check(domain: str = Query(min_length=3)) -> dict[str, Any]:
            return check_sender_domain_health(domain)

        @router.post(f"{prefix}/outreach/suppress")
        async def suppress_target(req: SuppressRequest) -> dict[str, Any]:
            return store.add_suppression(req.email_or_domain)

        @router.get(f"{prefix}/outreach/suppression-list")
        async def list_suppressions() -> dict[str, Any]:
            items = list(store.state.get("suppression_list", []))
            return {"count": len(items), "items": items}

        @router.get(f"{prefix}/crm/deals")
        async def list_deals() -> dict[str, Any]:
            return {"currency": "USD", "stages": list(DEAL_STAGES), "deals": store.list_deals()}

        @router.patch(f"{prefix}/crm/deals/{{deal_id}}")
        async def update_deal(deal_id: str, req: DealUpdateRequest) -> dict[str, Any]:
            try:
                deal = store.update_deal_stage(deal_id, req.stage, outreach_approved=req.outreach_approved)
            except KeyError as exc:
                raise HTTPException(status_code=404, detail=str(exc)) from exc
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc
            return {"deal": deal}

        @router.get(f"{prefix}/crm/deals/{{deal_id}}/proposal")
        async def get_usd_proposal(deal_id: str) -> dict[str, Any]:
            try:
                return store.build_usd_proposal(deal_id)
            except KeyError as exc:
                raise HTTPException(status_code=404, detail=str(exc)) from exc

        @router.get(f"{prefix}/portal/summary")
        async def portal_summary() -> dict[str, Any]:
            return store.client_portal_summary()

        @router.patch(f"{prefix}/brand")
        async def update_brand(req: AgencyBrandUpdateRequest) -> dict[str, Any]:
            brand = store.update_agency_brand(req.model_dump(exclude_none=True))
            return {"agency_brand": brand}

        @router.get(f"{prefix}/pro/whitelabel-pack/{{token}}")
        async def export_whitelabel_pack(
            token: str,
            request: Request,
            entitlement: dict[str, Any] = Depends(gate.require("pro")),
        ) -> dict[str, Any]:
            audit = store.get_audit_by_token(token)
            if not audit:
                raise HTTPException(status_code=404, detail=f"Report token '{token}' not found.")
            brand = store.state.get("agency_brand") or {}
            base = _public_base(request)
            bundle = generate_fixforge_bundle(audit, api_base_url=base, agency_name=brand.get("agency_name", "Agency Partner"))
            return {
                "entitlement_tier": entitlement["tier"],
                "is_all_access": entitlement.get("is_all_access", False),
                "white_label_agency": brand.get("agency_name"),
                "bundle": bundle,
            }

    # Mount primary OutreachAudit routes + backward-compatible ApexAudit alias
    _mount_prefix("/api/outreachaudit")
    _mount_prefix("/api/apexaudit")
    return router
