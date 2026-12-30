"""PulseMetrics — Plausible-class cookieless, privacy-preserving web analytics & conversion funnels (<2 KB beacon)."""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any

FUNNEL_STEPS: tuple[str, ...] = ("page_view", "pricing_view", "checkout_started", "license_issued")

PULSE_BEACON_JS = """(function(){var d=document,w=window,s=d.currentScript,e=s&&s.getAttribute('data-endpoint')||'/api/forgelaunch/pulse/event',p=s&&s.getAttribute('data-product')||'forgelaunch';function t(n,m){try{var b=JSON.stringify({event:n,product:p,path:location.pathname,referrer:d.referrer||'',meta:m||{}});navigator.sendBeacon?navigator.sendBeacon(e,new Blob([b],{type:'application/json'})):fetch(e,{method:'POST',headers:{'Content-Type':'application/json'},body:b,keepalive:true});}catch(_){}}w.forgePulse=t;t('page_view');})();"""


def daily_visitor_hash(ip: str, user_agent: str, salt: str = "forge-pulse") -> str:
    """Cookieless daily rotating hash — raw IP is never stored on disk."""
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    digest = hashlib.sha256(f"{day}:{salt}:{ip}:{user_agent}".encode("utf-8")).hexdigest()
    return digest[:16]


class PulseMetrics:
    """Lightweight JSON-backed event & conversion funnel aggregator."""

    def __init__(self, data_dir: Path) -> None:
        self.file = data_dir / "db" / "pulsemetrics_events.json"
        self.events: list[dict[str, Any]] = []
        try:
            if self.file.exists():
                self.events = json.loads(self.file.read_text(encoding="utf-8"))
        except Exception:
            self.events = []

    def _persist(self) -> None:
        try:
            self.file.parent.mkdir(parents=True, exist_ok=True)
            self.file.write_text(json.dumps(self.events[-5000:]), encoding="utf-8")
        except Exception:
            pass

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
            "beacon_bytes": len(PULSE_BEACON_JS.encode("utf-8")),
            "cookieless": True,
        }
