"""S1.1 ProspectRadar — Zero-Cost Business Lead Discovery (OpenStreetMap Overpass + Bulk CSV/URL Importer)."""

from __future__ import annotations

import csv
import io
import re
from typing import Any
from urllib.parse import urlparse

import httpx


NICHE_OSM_TAGS: dict[str, str] = {
    "dentist": '["amenity"="dentist"]',
    "dental": '["amenity"="dentist"]',
    "clinic": '["amenity"="clinic"]',
    "lawyer": '["office"="lawyer"]',
    "law": '["office"="lawyer"]',
    "accountant": '["office"="accountant"]',
    "real estate": '["office"="estate_agent"]',
    "restaurant": '["amenity"="restaurant"]',
    "hotel": '["tourism"="hotel"]',
    "gym": '["leisure"="fitness_centre"]',
    "solar": '["shop"="energy"]',
    "plumber": '["craft"="plumber"]',
    "auto": '["shop"="car_repair"]',
}

CURATED_FALLBACK_LEADS: list[dict[str, str]] = [
    {"business_name": "Summit Dental Studio", "url": "https://example.com", "niche": "dentist", "city": "Austin", "phone": "+1-512-555-0142", "email": "hello@summitdental.example"},
    {"business_name": "Apex Solar & Storage Co", "url": "https://example.org", "niche": "solar", "city": "Austin", "phone": "+1-512-555-0198", "email": "quotes@apexsolar.example"},
    {"business_name": "Harborview Family Law", "url": "https://example.net", "niche": "lawyer", "city": "Miami", "phone": "+1-305-555-0174", "email": "intake@harborlaw.example"},
    {"business_name": "Meridian Fitness Club", "url": "https://httpbin.org/html", "niche": "gym", "city": "Denver", "phone": "+1-303-555-0129", "email": "join@meridianfit.example"},
]


def normalize_url(raw: str) -> str:
    u = raw.strip()
    if not u:
        return ""
    if not u.startswith(("http://", "https://")):
        u = f"https://{u}"
    parsed = urlparse(u)
    if not parsed.netloc:
        return ""
    return u


def extract_domain(url: str) -> str:
    return urlparse(normalize_url(url)).netloc.lower().replace("www.", "")


async def discover_prospects_osm(niche: str, city: str, limit: int = 12) -> dict[str, Any]:
    """Query keyless OpenStreetMap Nominatim + Overpass for real local businesses with websites ($0/mo)."""
    clean_niche = niche.strip().lower() or "dentist"
    clean_city = city.strip() or "Austin"
    tag = next((v for k, v in NICHE_OSM_TAGS.items() if k in clean_niche), '["website"]')
    leads: list[dict[str, Any]] = []
    source = "openstreetmap_overpass"

    try:
        async with httpx.AsyncClient(timeout=10.0, headers={"User-Agent": "ApexAudit-ProspectRadar/1.0"}) as client:
            geo = await client.get(
                "https://nominatim.openstreetmap.org/search",
                params={"q": clean_city, "format": "json", "limit": 1},
            )
            geo.raise_for_status()
            grows = geo.json()
            if grows:
                lat = float(grows[0]["lat"])
                lon = float(grows[0]["lon"])
                query = f"""
                [out:json][timeout:8];
                (
                  node{tag}["website"](around:12000,{lat},{lon});
                  way{tag}["website"](around:12000,{lat},{lon});
                );
                out center {min(limit * 2, 30)};
                """
                ov = await client.post("https://overpass-api.de/api/interpreter", data={"data": query})
                ov.raise_for_status()
                seen_domains: set[str] = set()
                for el in (ov.json().get("elements") or []):
                    tags = el.get("tags") or {}
                    url = normalize_url(str(tags.get("website") or tags.get("contact:website") or ""))
                    name = str(tags.get("name") or "").strip()
                    dom = extract_domain(url)
                    if not url or not name or not dom or dom in seen_domains:
                        continue
                    seen_domains.add(dom)
                    leads.append(
                        {
                            "business_name": name,
                            "url": url,
                            "domain": dom,
                            "niche": clean_niche,
                            "city": clean_city,
                            "phone": str(tags.get("phone") or tags.get("contact:phone") or ""),
                            "email": str(tags.get("email") or tags.get("contact:email") or ""),
                            "source": "osm_overpass",
                        }
                    )
                    if len(leads) >= limit:
                        break
    except Exception:
        source = "curated_fallback"

    if not leads:
        source = "curated_fallback"
        for row in CURATED_FALLBACK_LEADS[:limit]:
            leads.append(
                {
                    "business_name": f"{row['business_name']} ({clean_city})",
                    "url": row["url"],
                    "domain": extract_domain(row["url"]),
                    "niche": clean_niche,
                    "city": clean_city,
                    "phone": row["phone"],
                    "email": row["email"],
                    "source": "sample_directory",
                }
            )

    return {"niche": clean_niche, "city": clean_city, "source": source, "count": len(leads), "prospects": leads}


def parse_bulk_prospects_csv(csv_text: str, default_niche: str = "business", default_city: str = "Global") -> list[dict[str, Any]]:
    """Parse pasted CSV or newline-separated URLs into deduplicated prospect records."""
    text = csv_text.strip()
    if not text:
        return []
    seen: set[str] = set()
    out: list[dict[str, Any]] = []

    if "," not in text.splitlines()[0]:
        for raw_line in text.splitlines():
            url = normalize_url(raw_line)
            dom = extract_domain(url)
            if not dom or dom in seen:
                continue
            seen.add(dom)
            out.append(
                {
                    "business_name": dom.split(".")[0].replace("-", " ").title(),
                    "url": url,
                    "domain": dom,
                    "niche": default_niche,
                    "city": default_city,
                    "phone": "",
                    "email": "",
                    "source": "url_list",
                }
            )
        return out

    reader = csv.DictReader(io.StringIO(text))
    for row in reader:
        norm = {str(k or "").strip().lower(): str(v or "").strip() for k, v in row.items()}
        url = normalize_url(norm.get("url") or norm.get("website") or norm.get("domain") or "")
        dom = extract_domain(url)
        if not dom or dom in seen:
            continue
        seen.add(dom)
        name = norm.get("name") or norm.get("business") or norm.get("business_name") or dom.split(".")[0].title()
        out.append(
            {
                "business_name": re.sub(r"\s+", " ", name),
                "url": url,
                "domain": dom,
                "niche": norm.get("niche") or default_niche,
                "city": norm.get("city") or default_city,
                "phone": norm.get("phone") or "",
                "email": norm.get("email") or "",
                "source": "csv_import",
            }
        )
    return out
