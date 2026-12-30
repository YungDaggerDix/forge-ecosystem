"""S1.7 DealCRM, S1.8 ClientPortal Retainer Monitor & S1.10 White-Label Agency Settings Store."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import uuid

from packages.forgelaunch.firestore_store import VaultStore

DEAL_STAGES: tuple[str, ...] = (
    "DISCOVERED",
    "AUDITED",
    "PREVIEW_BUILT",
    "OUTREACH_APPROVED",
    "CONTACTED",
    "REPLIED",
    "PROPOSAL_SENT",
    "WON_PAID",
)


class ApexCRMStore:
    """Persistent Firestore/JSON store for audits, shareable reports, CRM deals, suppression list & agency branding."""

    def __init__(self, data_dir: Path) -> None:
        self.vault = VaultStore(
            local_file=data_dir / "db" / "apexaudit_crm.json",
            collection="apexaudit_state",
            doc_id="primary",
        )
        self.state: dict[str, Any] = self.vault.load(
            {
                "audits": {},
                "token_index": {},
                "deals": {},
                "suppression_list": [],
                "agency_brand": {
                    "agency_name": "OutreachAudit Studio",
                    "sender_name": "Alex",
                    "accent_color": "#10b981",
                    "opt_out_email": "optout@outreachaudit.app",
                },
            }
        )

    def _save(self) -> None:
        self.vault.save(self.state)

    def save_audit(self, audit: dict[str, Any]) -> dict[str, Any]:
        aid = audit["audit_id"]
        tok = audit["share_token"]
        self.state["audits"][aid] = audit
        self.state["token_index"][tok] = aid

        # Upsert CRM deal for this domain
        dom = audit["domain"]
        existing = next((d for d in self.state["deals"].values() if d.get("domain") == dom), None)
        pkg = (audit.get("roi_usd") or {}).get("recommended_package") or {}
        if existing:
            existing["audit_id"] = aid
            existing["share_token"] = tok
            existing["score"] = audit["overall_score"]
            existing["est_value_usd"] = int(pkg.get("one_time_usd") or 1500)
            existing["retainer_usd"] = int(pkg.get("monthly_retainer_usd") or 199)
            if existing["stage"] == "DISCOVERED":
                existing["stage"] = "AUDITED"
        else:
            did = f"deal_{uuid.uuid4().hex[:8]}"
            self.state["deals"][did] = {
                "deal_id": did,
                "audit_id": aid,
                "share_token": tok,
                "business_name": (audit.get("brand_profile") or {}).get("business_name", dom),
                "domain": dom,
                "url": audit["url"],
                "email": (audit.get("brand_profile") or {}).get("email", ""),
                "score": audit["overall_score"],
                "after_score": audit.get("projected_after_score", 95),
                "est_value_usd": int(pkg.get("one_time_usd") or 1500),
                "retainer_usd": int(pkg.get("monthly_retainer_usd") or 199),
                "stage": "AUDITED",
                "outreach_approved": False,
                "chatbot_leads_captured": 0,
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
        self._save()
        return audit

    def get_audit_by_token(self, token: str) -> dict[str, Any] | None:
        aid = self.state.get("token_index", {}).get(token)
        return self.state.get("audits", {}).get(aid) if aid else None

    def get_audit(self, audit_id: str) -> dict[str, Any] | None:
        return self.state.get("audits", {}).get(audit_id)

    def set_report_preset(self, token: str, *, archetype: str | None = None, preset: str | None = None) -> dict[str, Any]:
        audit = self.get_audit_by_token(token)
        if not audit:
            raise KeyError(f"Report token '{token}' not found.")
        if archetype:
            audit["selected_archetype"] = archetype
        if preset:
            audit["selected_preset"] = preset
        deal = next((d for d in self.state.get("deals", {}).values() if d.get("share_token") == token), None)
        if deal:
            if archetype:
                deal["selected_archetype"] = archetype
            if preset:
                deal["selected_preset"] = preset
        self._save()
        return audit

    def list_audits(self) -> list[dict[str, Any]]:
        rows = list(self.state.get("audits", {}).values())
        rows.sort(key=lambda x: x.get("audited_at", ""), reverse=True)
        return rows

    def list_deals(self) -> list[dict[str, Any]]:
        rows = list(self.state.get("deals", {}).values())
        rows.sort(key=lambda x: x.get("updated_at", ""), reverse=True)
        return rows

    def update_deal_stage(self, deal_id: str, stage: str, outreach_approved: bool | None = None) -> dict[str, Any]:
        deal = self.state.get("deals", {}).get(deal_id)
        if not deal:
            raise KeyError(f"Unknown deal '{deal_id}'")
        if stage not in DEAL_STAGES:
            raise ValueError(f"Invalid stage '{stage}'")
        deal["stage"] = stage
        if outreach_approved is not None:
            deal["outreach_approved"] = outreach_approved
        deal["updated_at"] = datetime.now(timezone.utc).isoformat()
        self._save()
        return deal

    def add_suppression(self, email_or_domain: str) -> dict[str, Any]:
        val = email_or_domain.strip().lower()
        if val and val not in self.state["suppression_list"]:
            self.state["suppression_list"].append(val)
            self._save()
        return {"suppressed": val, "total": len(self.state["suppression_list"])}

    def is_suppressed(self, email: str, domain: str) -> bool:
        sup = set(self.state.get("suppression_list", []))
        return email.strip().lower() in sup or domain.strip().lower() in sup

    def build_usd_proposal(self, deal_id: str) -> dict[str, Any]:
        deal = self.state.get("deals", {}).get(deal_id)
        if not deal:
            raise KeyError(f"Unknown deal '{deal_id}'")
        one_time = int(deal.get("est_value_usd") or 1800)
        deposit = round(one_time * 0.5, 2)
        retainer = int(deal.get("retainer_usd") or 199)
        brand = self.state.get("agency_brand") or {}
        return {
            "proposal_id": f"prop_{uuid.uuid4().hex[:8]}",
            "currency": "USD",
            "agency_name": brand.get("agency_name", "ApexAudit Studio"),
            "client_name": deal["business_name"],
            "domain": deal["domain"],
            "current_score": deal["score"],
            "target_score": deal["after_score"],
            "one_time_build_usd": one_time,
            "deposit_50pct_usd": deposit,
            "monthly_retainer_usd": retainer,
            "deliverables": [
                "Responsive High-Speed Website Overhaul (<1s mobile load)",
                "24/7 Custom-Trained AI Lead Receptionist Widget",
                "Technical SEO Schema, Sitemap & Privacy Policy Patch",
                "Cookieless Client Analytics & Monthly Retainer Proof Portal",
            ],
        }

    def client_portal_summary(self) -> dict[str, Any]:
        deals = self.list_deals()
        won = [d for d in deals if d["stage"] == "WON_PAID"]
        pipeline_usd = sum(int(d.get("est_value_usd") or 0) for d in deals if d["stage"] != "WON_PAID")
        won_one_time_usd = sum(int(d.get("est_value_usd") or 0) for d in won)
        retainer_mrr_usd = sum(int(d.get("retainer_usd") or 0) for d in won)
        return {
            "currency": "USD",
            "total_deals": len(deals),
            "pipeline_value_usd": pipeline_usd,
            "won_revenue_usd": won_one_time_usd,
            "retainer_mrr_usd": retainer_mrr_usd,
            "active_clients": won,
            "agency_brand": self.state.get("agency_brand"),
        }

    def update_agency_brand(self, payload: dict[str, Any]) -> dict[str, Any]:
        brand = self.state.setdefault("agency_brand", {})
        for k in ("agency_name", "sender_name", "accent_color", "opt_out_email"):
            if payload.get(k):
                brand[k] = str(payload[k]).strip()
        self._save()
        return brand
