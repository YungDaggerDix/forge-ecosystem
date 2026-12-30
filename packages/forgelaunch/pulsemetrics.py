"""PulseMetrics — Plausible-class cookieless, privacy-preserving web analytics & conversion funnels (<2 KB beacon)."""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any

FUNNEL_STEPS: tuple[str, ...] = ("page_view", "pricing_view", "checkout_started", "license_issued")

PULSE_BEACON_JS = """(function(){var d=document,w=window,s=d.currentScript,e=s&&s.getAttribute('data-endpoint')||'/api/forgelaunch/pulse/event',p=s&&s.getAttribute('data-product')||'forgelaunch';function u(){try{var q=new URLSearchParams(location.search),o={};['utm_source','utm_medium','utm_campaign','utm_content'].forEach(function(k){var v=q.get(k);if(v)o[k]=v;});if(Object.keys(o).length){sessionStorage.setItem('foundry_utm',JSON.stringify(o));return o;}var r=sessionStorage.getItem('foundry_utm');return r?JSON.parse(r):{};}catch(_){return {};}}function t(n,m){try{var mu=Object.assign({},u(),m||{});var b=JSON.stringify({event:n,product:p,path:location.pathname,referrer:d.referrer||'',meta:mu});navigator.sendBeacon?navigator.sendBeacon(e,new Blob([b],{type:'application/json'})):fetch(e,{method:'POST',headers:{'Content-Type':'application/json'},body:b,keepalive:true});}catch(_){}}w.forgePulse=t;t('page_view');})();"""


def daily_visitor_hash(ip: str, user_agent: str, salt: str = "forge-pulse") -> str:
    """Cookieless daily rotating hash — raw IP is never stored on disk."""
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    digest = hashlib.sha256(f"{day}:{salt}:{ip}:{user_agent}".encode("utf-8")).hexdigest()
    return digest[:16]


class PulseMetrics:
    """Lightweight Firestore/JSON-backed event, UTM & conversion funnel aggregator."""

    def __init__(self, data_dir: Path) -> None:
        from packages.forgelaunch.firestore_store import VaultStore

        self.file = data_dir / "db" / "pulsemetrics_events.json"
        self.vault = VaultStore(self.file, collection="forgelaunch_pulse", doc_id="primary")
        loaded = self.vault.load({"events": []})
        self.events: list[dict[str, Any]] = loaded.get("events", []) if isinstance(loaded, dict) else (loaded if isinstance(loaded, list) else [])

    def _persist(self) -> None:
        self.vault.save({"events": self.events[-5000:]})

    def record(
        self,
        *,
        event: str,
        product: str = "forgelaunch",
        path: str = "/",
        referrer: str = "",
        visitor_id: str = "anon",
        meta: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        row = {
            "ts": int(datetime.now(timezone.utc).timestamp()),
            "event": event,
            "product": product,
            "path": path,
            "referrer": referrer[:120],
            "visitor": visitor_id,
            "meta": meta or {},
        }
        self.events.append(row)
        self._persist()
        return row

    def campaign_attribution_summary(self) -> dict[str, dict[str, Any]]:
        """Aggregate pageviews, checkouts, paid USD licenses, and revenue by meta.utm_campaign."""
        buckets: dict[str, dict[str, Any]] = {}
        for ev in self.events:
            meta = ev.get("meta") if isinstance(ev.get("meta"), dict) else {}
            cid = str(meta.get("utm_campaign") or "").strip()
            if not cid:
                continue
            b = buckets.setdefault(
                cid,
                {
                    "utm_source": str(meta.get("utm_source") or "direct"),
                    "utm_medium": str(meta.get("utm_medium") or "video"),
                    "visits": 0,
                    "pricing_views": 0,
                    "checkout_starts": 0,
                    "licenses_issued": 0,
                    "revenue_usd": 0.0,
                    "products": [],
                },
            )
            prod = str(ev.get("product") or "")
            if prod and prod not in b["products"]:
                b["products"].append(prod)
            ename = str(ev.get("event") or "")
            if ename == "page_view":
                b["visits"] += 1
            elif ename == "pricing_view":
                b["pricing_views"] += 1
                if b["visits"] == 0:
                    b["visits"] = 1
            elif ename == "checkout_started":
                b["checkout_starts"] += 1
            elif ename == "license_issued":
                b["licenses_issued"] += 1
                b["revenue_usd"] = round(b["revenue_usd"] + float(meta.get("amount_usd") or 0.0), 2)
        return buckets

    def summary(self, product: str | None = None) -> dict[str, Any]:
        evs = [e for e in self.events if not product or product == "ALL" or e.get("product") == product]
        visitors = {e["visitor"] for e in evs}
        by_event = Counter(e["event"] for e in evs)
        by_path = Counter(e["path"] for e in evs)
        by_product = Counter(e["product"] for e in evs)

        funnel = []
        first_nonzero = next((by_event.get(st, 0) for st in FUNNEL_STEPS if by_event.get(st, 0) > 0), 0)
        denom = max(by_event.get(FUNNEL_STEPS[0], 0), first_nonzero, 1)
        for step in FUNNEL_STEPS:
            cnt = by_event.get(step, 0)
            funnel.append(
                {
                    "step": step,
                    "count": cnt,
                    "conversion_pct": round(min(100.0, cnt / denom * 100.0), 1) if first_nonzero > 0 else 0.0,
                }
            )

        return {
            "total_events": len(evs),
            "unique_visitors_today": len(visitors),
            "funnel": funnel,
            "top_paths": [{"path": p, "views": c} for p, c in by_path.most_common(6)],
            "by_product": dict(by_product),
            "campaigns": self.campaign_attribution_summary(),
            "beacon_bytes": len(PULSE_BEACON_JS.encode("utf-8")),
            "cookieless": True,
        }
