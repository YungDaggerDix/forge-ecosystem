"""ForgeLaunch v2 Growth Engines: SplitLab A/B (FL.6), Waitlist & LifecycleMail (FL.5), Coupons/Affiliates & CRL (FL.3, FL.7)."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
from pathlib import Path
from typing import Any

from packages.forgelaunch.firestore_store import VaultStore

DEFAULT_COUPONS: dict[str, dict[str, Any]] = {
    "LAUNCH25": {"discount_pct": 25.0, "label": "25% Launch Discount"},
    "FOUNDER20": {"discount_pct": 20.0, "label": "20% Early Adopter Discount"},
    "BUNDLE30": {"discount_pct": 30.0, "label": "30% Multi-Product Discount"},
}

DEFAULT_EXPERIMENTS: dict[str, dict[str, Any]] = {
    "alphadesk_hero": {
        "product": "alphadesk",
        "variants": {
            "A": {"headline": "Backtest, verify, and execute with institutional discipline.", "cta": "Launch AlphaDesk Free"},
            "B": {"headline": "Replace $240/mo of scattered trading tools with one quant terminal.", "cta": "Start Free — Upgrade for $19/mo"},
        },
    },
    "outreachaudit_hero": {
        "product": "outreachaudit",
        "variants": {
            "A": {"headline": "Turn website audits into $2,500+ client retainers in under 60 seconds.", "cta": "Launch OutreachAudit Studio"},
            "B": {"headline": "Find broken websites, build 4 live concepts, and close clients faster.", "cta": "Run Free Website Audit"},
        },
    },
    "apexaudit_hero": {
        "product": "outreachaudit",
        "variants": {
            "A": {"headline": "Turn website audits into $2,500+ client retainers in under 60 seconds.", "cta": "Launch OutreachAudit Studio"},
            "B": {"headline": "Find broken websites, build 4 live concepts, and close clients faster.", "cta": "Run Free Website Audit"},
        },
    },
}


class GrowthEngine:
    """Manages waitlists, coupons, affiliates, A/B experiments, CRL revocations, and lifecycle email previews."""

    def __init__(self, data_dir: Path) -> None:
        self.store = VaultStore(
            local_file=data_dir / "db" / "forgelaunch_growth.json",
            collection="forgelaunch_growth",
            doc_id="primary",
        )
        self.state = self.store.load(
            {
                "waitlist": [],
                "revoked_lids": [],
                "affiliates": {},
                "experiment_events": [],
                "outbox_emails": [],
            }
        )

    def _save(self) -> None:
        self.store.save(self.state)

    # ---- Coupons (#FL.7) ----
    def evaluate_coupon(self, code: str | None) -> dict[str, Any]:
        c = (code or "").strip().upper()
        if not c:
            return {"valid": False, "code": "", "discount_pct": 0.0, "label": ""}
        info = DEFAULT_COUPONS.get(c)
        if not info:
            return {"valid": False, "code": c, "discount_pct": 0.0, "label": "Unknown promo code"}
        return {"valid": True, "code": c, "discount_pct": info["discount_pct"], "label": info["label"]}

    # ---- Key Revocation List (CRL) (#FL.3) ----
    def revoke_license_id(self, lid: str, reason: str = "refund") -> dict[str, Any]:
        clean = lid.strip()
        if clean and clean not in self.state["revoked_lids"]:
            self.state["revoked_lids"].append(clean)
            self._save()
        return {"revoked": True, "lid": clean, "reason": reason, "total_revoked": len(self.state["revoked_lids"])}

    def revoked_set(self) -> set[str]:
        return set(self.state.get("revoked_lids", []))

    # ---- Waitlist (#FL.5) ----
    def join_waitlist(self, email: str, product_slug: str, source: str = "storefront") -> dict[str, Any]:
        clean_email = email.strip().lower()
        clean_slug = product_slug.strip().lower()
        row = {
            "email": clean_email,
            "product_slug": clean_slug,
            "source": source,
            "ts": datetime.now(timezone.utc).isoformat(),
        }
        if not any(r["email"] == clean_email and r["product_slug"] == clean_slug for r in self.state["waitlist"]):
            self.state["waitlist"].append(row)
            self._save()
        count = sum(1 for r in self.state["waitlist"] if r["product_slug"] == clean_slug)
        return {"joined": True, "product_slug": clean_slug, "waitlist_position": count}

    # ---- Affiliates & Referrals (#FL.7) ----
    def register_affiliate(self, email: str, commission_pct: float = 20.0) -> dict[str, Any]:
        clean = email.strip().lower()
        code = "FORGE-" + hashlib.sha256(clean.encode()).hexdigest()[:6].upper()
        aff = self.state["affiliates"].setdefault(
            code,
            {
                "code": code,
                "email": clean,
                "commission_pct": commission_pct,
                "conversions": 0,
                "earned_usd": 0.0,
            },
        )
        self._save()
        return {**aff, "share_url": f"/?ref={code}"}

    def credit_affiliate(self, ref_code: str | None, sale_usd: float) -> dict[str, Any] | None:
        code = (ref_code or "").strip().upper()
        aff = self.state.get("affiliates", {}).get(code)
        if not aff or sale_usd <= 0:
            return None
        aff["conversions"] = int(aff.get("conversions", 0)) + 1
        aff["earned_usd"] = round(float(aff.get("earned_usd", 0.0)) + sale_usd * (float(aff.get("commission_pct", 20.0)) / 100.0), 2)
        self._save()
        return aff

    # ---- SplitLab Deterministic A/B Experiment Router (#FL.6) ----
    def assign_variant(self, experiment_id: str, visitor_id: str) -> dict[str, Any]:
        exp = DEFAULT_EXPERIMENTS.get(experiment_id)
        if not exp:
            return {"experiment_id": experiment_id, "variant": "A", "payload": {}}
        h = int(hashlib.sha256(f"{experiment_id}:{visitor_id}".encode()).hexdigest()[:8], 16)
        variant = "A" if (h % 2 == 0) else "B"
        return {
            "experiment_id": experiment_id,
            "product": exp["product"],
            "variant": variant,
            "payload": exp["variants"][variant],
        }

    def record_experiment_event(self, experiment_id: str, variant: str, event: str, utm_source: str = "") -> None:
        self.state["experiment_events"].append(
            {
                "ts": int(datetime.now(timezone.utc).timestamp()),
                "experiment_id": experiment_id,
                "variant": variant,
                "event": event,
                "utm_source": utm_source[:64],
            }
        )
        self.state["experiment_events"] = self.state["experiment_events"][-3000:]
        self._save()

    def experiment_summary(self) -> dict[str, Any]:
        summary: dict[str, Any] = {}
        for exp_id, cfg in DEFAULT_EXPERIMENTS.items():
            evs = [e for e in self.state.get("experiment_events", []) if e["experiment_id"] == exp_id]
            stats = {}
            for v in ("A", "B"):
                views = sum(1 for e in evs if e["variant"] == v and e["event"] == "impression")
                convs = sum(1 for e in evs if e["variant"] == v and e["event"] == "conversion")
                stats[v] = {
                    "impressions": views,
                    "conversions": convs,
                    "conversion_pct": round((convs / max(views, 1)) * 100.0, 2) if views > 0 else 0.0,
                    "headline": cfg["variants"][v]["headline"],
                }
            summary[exp_id] = stats
        return summary

    # ---- LifecycleMail Templates (#FL.5) ----
    def queue_lifecycle_email(self, *, kind: str, to_email: str, product_slug: str, license_key: str = "", amount_usd: float = 0.0) -> dict[str, Any]:
        subjects = {
            "license_receipt": f"Your {product_slug.upper()} License Key & Receipt (${amount_usd:.2f} USD)",
            "trial_started": f"Your 7-Day {product_slug.upper()} Pro Trial Is Active",
            "trial_day5_nudge": f"2 Days Left on Your {product_slug.upper()} Pro Trial — Save 20% Annual",
        }
        msg = {
            "kind": kind,
            "to": to_email.strip().lower(),
            "subject": subjects.get(kind, f"ForgeLaunch Update — {product_slug}"),
            "product_slug": product_slug,
            "license_key_preview": (license_key[:24] + "...") if license_key else "",
            "queued_at": datetime.now(timezone.utc).isoformat(),
            "delivery_mode": "sandbox_outbox",
        }
        self.state["outbox_emails"].append(msg)
        self.state["outbox_emails"] = self.state["outbox_emails"][-200:]
        self._save()
        return msg
