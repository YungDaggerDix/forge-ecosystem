"""S2.9 Revenue Attribution Bridge — links Frame videos to Foundry PulseMetrics & USD license revenue."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlencode
import uuid

from packages.forgelaunch.gatekeeper import GateKeeper
from packages.forgelaunch.pulsemetrics import PulseMetrics
from packages.frame.store import FrameStore

DEFAULT_STOREFRONT_BASE = "https://forgelaunch-site-547694679981.europe-west2.run.app"


def create_attribution_link(
    store: FrameStore,
    *,
    project_id: str,
    product_slug: str,
    project_title: str = "",
    platform: str = "youtube",
    placement: str = "description",
    storefront_base_url: str = DEFAULT_STOREFRONT_BASE,
) -> dict[str, Any]:
    """Mint a unique UTM-tracked Foundry product URL linked to a Frame video project."""
    campaign_id = f"frm_{uuid.uuid4().hex[:8]}"
    slug = (product_slug or "frame").strip().lower()
    base = storefront_base_url.rstrip("/")
    path = f"{base}/p/{slug}" if slug != "all-access" else base
    qs = urlencode({
        "utm_source": (platform or "youtube").lower().strip(),
        "utm_medium": "video",
        "utm_campaign": campaign_id,
        "utm_content": (placement or "description").lower().strip(),
    })
    record = {
        "id": f"lnk_{uuid.uuid4().hex[:8]}",
        "project_id": project_id,
        "project_title": project_title or slug.title(),
        "product_slug": slug,
        "platform": (platform or "youtube").lower().strip(),
        "placement": (placement or "description").lower().strip(),
        "utm_campaign": campaign_id,
        "tracking_url": f"{path}?{qs}",
        "views": 0,
    }
    return store.save_link(record)


def compute_attribution_summary(
    store: FrameStore,
    pulse: PulseMetrics | None = None,
    gatekeeper: GateKeeper | None = None,
) -> dict[str, Any]:
    """Join Frame attribution links with Foundry PulseMetrics campaign events to compute USD RPM-SaaS."""
    campaigns: dict[str, dict[str, Any]] = {}
    if pulse is not None and hasattr(pulse, "campaign_attribution_summary"):
        campaigns = pulse.campaign_attribution_summary()

    # Include any direct license records tagged with matching campaign if available
    links = store.list_links()
    rows: list[dict[str, Any]] = []
    tot_views = 0
    tot_visits = 0
    tot_checkouts = 0
    tot_licenses = 0
    tot_revenue = 0.0

    seen_campaigns: set[str] = set()
    for lnk in links:
        cid = str(lnk.get("utm_campaign") or "")
        seen_campaigns.add(cid)
        cstats = campaigns.get(cid) or {}
        views = int(lnk.get("views") or 0)
        visits = int(cstats.get("visits", 0))
        checkouts = int(cstats.get("checkout_starts", 0))
        licenses = int(cstats.get("licenses_issued", 0))
        revenue = round(float(cstats.get("revenue_usd", 0.0)), 2)
        ctr_pct = round((visits / views) * 100.0, 2) if views > 0 else 0.0
        conv_pct = round((licenses / visits) * 100.0, 2) if visits > 0 else 0.0
        rpm_usd = round((revenue / views) * 1000.0, 2) if views > 0 else 0.0

        tot_views += views
        tot_visits += visits
        tot_checkouts += checkouts
        tot_licenses += licenses
        tot_revenue += revenue

        rows.append({
            **lnk,
            "storefront_visits": visits,
            "checkout_starts": checkouts,
            "paid_licenses": licenses,
            "revenue_usd": revenue,
            "visit_ctr_pct": ctr_pct,
            "checkout_conv_pct": conv_pct,
            "rpm_saas_usd": rpm_usd,
        })

    # Surface organic external campaigns tracked by PulseMetrics even if not minted in this session
    unlinked = [
        {"utm_campaign": cid, **vals}
        for cid, vals in campaigns.items()
        if cid not in seen_campaigns
    ]

    agg_rpm = round((tot_revenue / tot_views) * 1000.0, 2) if tot_views > 0 else 0.0
    return {
        "currency": "USD",
        "totals": {
            "links_count": len(rows),
            "views": tot_views,
            "storefront_visits": tot_visits,
            "checkout_starts": tot_checkouts,
            "paid_licenses": tot_licenses,
            "revenue_usd": round(tot_revenue, 2),
            "rpm_saas_usd": agg_rpm,
        },
        "links": rows,
        "external_campaigns": unlinked[:15],
        "pulse_connected": pulse is not None,
        "gatekeeper_connected": gatekeeper is not None,
    }
