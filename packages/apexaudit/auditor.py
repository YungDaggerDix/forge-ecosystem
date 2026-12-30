"""S1.2 DeepAudit 7-Vector Flaw Scanner, S1.3 USD LeakCalc ROI Estimator & S1.9 Competitor X-Ray."""

from __future__ import annotations

from datetime import datetime, timezone
from html.parser import HTMLParser
import re
import time
from typing import Any
import uuid

import httpx

from packages.apexaudit.radar import extract_domain, normalize_url


class _DOMInspector(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.in_title = False
        self.in_h1 = False
        self.in_h2 = False
        self.in_a = False
        self.title = ""
        self.h1s: list[str] = []
        self.h2s: list[str] = []
        self.links: list[str] = []
        self.link_texts: list[str] = []
        self.meta: dict[str, str] = {}
        self.img_total = 0
        self.img_with_alt = 0
        self.forms = 0
        self.scripts = 0
        self.script_srcs: list[str] = []
        self.has_jsonld = False
        self.has_canonical = False
        self.has_table_layout = False
        self._cur_buf = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        amap = {k.lower(): (v or "") for k, v in attrs}
        if t == "title":
            self.in_title = True
            self._cur_buf = ""
        elif t == "h1":
            self.in_h1 = True
            self._cur_buf = ""
        elif t == "h2":
            self.in_h2 = True
            self._cur_buf = ""
        elif t == "a":
            self.in_a = True
            self._cur_buf = ""
            if amap.get("href"):
                self.links.append(amap["href"])
        elif t == "meta":
            name = (amap.get("name") or amap.get("property") or "").lower()
            if name and amap.get("content"):
                self.meta[name] = amap["content"]
        elif t == "link":
            if amap.get("rel", "").lower() == "canonical":
                self.has_canonical = True
        elif t == "img":
            self.img_total += 1
            if amap.get("alt", "").strip():
                self.img_with_alt += 1
        elif t == "form":
            self.forms += 1
        elif t == "table":
            self.has_table_layout = True
        elif t == "script":
            self.scripts += 1
            if amap.get("src"):
                self.script_srcs.append(amap["src"])
            if "ld+json" in amap.get("type", "").lower():
                self.has_jsonld = True

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "title" and self.in_title:
            self.title = re.sub(r"\s+", " ", self._cur_buf).strip()
            self.in_title = False
        elif t == "h1" and self.in_h1:
            txt = re.sub(r"\s+", " ", self._cur_buf).strip()
            if txt:
                self.h1s.append(txt)
            self.in_h1 = False
        elif t == "h2" and self.in_h2:
            txt = re.sub(r"\s+", " ", self._cur_buf).strip()
            if txt:
                self.h2s.append(txt)
            self.in_h2 = False
        elif t == "a" and self.in_a:
            txt = re.sub(r"\s+", " ", self._cur_buf).strip()
            if txt:
                self.link_texts.append(txt)
            self.in_a = False

    def handle_data(self, data: str) -> None:
        if self.in_title or self.in_h1 or self.in_h2 or self.in_a:
            self._cur_buf += data


def audit_html_snapshot(
    *,
    url: str,
    html: str,
    headers: dict[str, str],
    ttfb_ms: float,
    status_code: int = 200,
    niche: str = "service business",
    business_name_override: str = "",
) -> dict[str, Any]:
    """Run deterministic 7-vector website audit + USD LeakCalc ROI estimation on an HTML snapshot."""
    clean_url = normalize_url(url) or "https://example.com"
    domain = extract_domain(clean_url)
    is_https = clean_url.startswith("https://")
    low_html = html.lower()
    hmap = {k.lower(): v for k, v in headers.items()}

    dom = _DOMInspector()
    try:
        dom.feed(html)
    except Exception:
        pass

    flaws: list[dict[str, Any]] = []

    def add_flaw(vector: str, severity: str, title: str, detail: str, fix_module: str, impact_usd: int) -> None:
        flaws.append(
            {
                "vector": vector,
                "severity": severity,
                "title": title,
                "detail": detail,
                "fix_module": fix_module,
                "est_monthly_leak_usd": impact_usd,
            }
        )

    # 1. Speed & Performance
    speed_score = 100
    payload_kb = round(len(html.encode("utf-8", errors="ignore")) / 1024.0, 1)
    if ttfb_ms > 1800:
        speed_score -= 35
        add_flaw("speed", "CRITICAL", f"Slow server response ({int(ttfb_ms)}ms TTFB)", "Visitors abandon mobile pages when initial response exceeds 1.8 seconds.", "SITE_OVERHAUL", 950)
    elif ttfb_ms > 800:
        speed_score -= 18
        add_flaw("speed", "HIGH", f"Elevated response latency ({int(ttfb_ms)}ms TTFB)", "Server response lags sub-500ms Core Web Vitals benchmarks.", "SEO_SPEED_PATCH", 450)
    if payload_kb > 350:
        speed_score -= 20
        add_flaw("speed", "MEDIUM", f"Bloated HTML document ({payload_kb} KB)", "Heavy inline markup delays first contentful paint on mobile networks.", "SITE_OVERHAUL", 350)
    if dom.scripts > 18:
        speed_score -= 15
        add_flaw("speed", "MEDIUM", f"Heavy script payload ({dom.scripts} script tags)", "Excessive third-party JavaScript blocks interactive rendering.", "SEO_SPEED_PATCH", 300)

    # 2. Mobile UX
    mobile_score = 100
    if "viewport" not in dom.meta:
        mobile_score -= 48
        add_flaw("mobile", "CRITICAL", "Missing mobile viewport meta tag", "Site renders zoomed-out desktop layout on smartphones (65%+ of local traffic).", "SITE_OVERHAUL", 1200)
    if dom.has_table_layout and "display: flex" not in low_html and "grid" not in low_html:
        mobile_score -= 22
        add_flaw("mobile", "HIGH", "Legacy table-based layout detected", "Non-responsive tables break cleanly on mobile screens.", "SITE_OVERHAUL", 550)

    # 3. Security & Privacy Compliance
    sec_score = 100
    if not is_https:
        sec_score -= 50
        add_flaw("security", "CRITICAL", "Site is not serving HTTPS / SSL", "Browsers mark the site 'Not Secure', instantly killing buyer trust.", "SEO_SPEED_PATCH", 1100)
    if "strict-transport-security" not in hmap:
        sec_score -= 15
        add_flaw("security", "MEDIUM", "Missing HSTS security header", "Strict-Transport-Security header is absent on responses.", "SEO_SPEED_PATCH", 150)
    if "content-security-policy" not in hmap:
        sec_score -= 12
        add_flaw("security", "LOW", "Missing Content-Security-Policy header", "No CSP header configured to mitigate XSS injection.", "SEO_SPEED_PATCH", 100)
    if "privacy" not in low_html:
        sec_score -= 18
        add_flaw("security", "HIGH", "No visible Privacy Policy link", "Missing privacy disclosure hurts ad-platform approval and compliance.", "SEO_SPEED_PATCH", 300)

    # 4. Technical SEO
    seo_score = 100
    if not dom.title or len(dom.title) < 12:
        seo_score -= 25
        add_flaw("seo", "HIGH", "Missing or weak <title> tag", "Search engines lack clear keyword context for local discovery.", "SEO_SPEED_PATCH", 500)
    if "description" not in dom.meta:
        seo_score -= 20
        add_flaw("seo", "HIGH", "Missing meta description", "Organic search listings lose CTR without a conversion-focused snippet.", "SEO_SPEED_PATCH", 400)
    if len(dom.h1s) == 0:
        seo_score -= 20
        add_flaw("seo", "HIGH", "No primary <h1> headline found", "Visitors and Google cannot immediately tell what the business sells.", "SITE_OVERHAUL", 500)
    if not dom.has_jsonld:
        seo_score -= 15
        add_flaw("seo", "MEDIUM", "Missing JSON-LD LocalBusiness Schema", "Competitors with structured schema capture Google Maps rich cards.", "SEO_SPEED_PATCH", 350)
    if dom.img_total > 0 and (dom.img_with_alt / dom.img_total) < 0.6:
        seo_score -= 10
        add_flaw("seo", "LOW", f"Missing image alt text ({dom.img_total - dom.img_with_alt}/{dom.img_total})", "Degrades accessibility and image search visibility.", "SEO_SPEED_PATCH", 150)

    # 5. Lead-Capture & Conversion Leakage
    lead_score = 100
    has_tel = any(lnk.startswith("tel:") for lnk in dom.links)
    has_mailto = any(lnk.startswith("mailto:") for lnk in dom.links)
    has_whatsapp = any("wa.me" in lnk or "whatsapp" in lnk.lower() for lnk in dom.links)
    has_booking = any(k in low_html for k in ("calendly", "book now", "schedule", "appointment", "get a quote", "free consultation"))
    has_chat = any(k in low_html for k in ("intercom", "tidio", "drift", "tawk", "crisp", "livechat", "chat-widget", "ai receptionist"))

    if dom.forms == 0 and not has_booking:
        lead_score -= 35
        add_flaw("leads", "CRITICAL", "Zero lead-capture form or online booking CTA", "Interested after-hours visitors have no way to request a quote.", "SITE_OVERHAUL", 1400)
    if not has_chat:
        lead_score -= 25
        add_flaw("leads", "HIGH", "No 24/7 AI receptionist or instant chat capture", "Leads waiting >5 minutes for answers drop conversion by over 60%.", "AI_RECEPTIONIST", 1100)
    if not has_tel and not has_whatsapp:
        lead_score -= 20
        add_flaw("leads", "HIGH", "No one-tap mobile phone or WhatsApp CTA", "Mobile visitors cannot call or message directly from the hero.", "SITE_OVERHAUL", 650)
    if not has_mailto and "@" not in html:
        lead_score -= 10

    # 6. Tech-Stack Freshness
    tech_score = 100
    detected_stack: list[str] = []
    if "wp-content" in low_html or "wordpress" in low_html:
        detected_stack.append("WordPress")
        tech_score -= 15
    if "jquery" in low_html:
        detected_stack.append("Legacy jQuery")
        tech_score -= 15
    if "wix.com" in low_html:
        detected_stack.append("Wix")
        tech_score -= 18
    if "shopify" in low_html:
        detected_stack.append("Shopify")
    if "next/static" in low_html or "__next" in low_html:
        detected_stack.append("Next.js")
    if not detected_stack:
        detected_stack.append("Static / Custom HTML")
    if tech_score < 85:
        add_flaw("tech", "MEDIUM", f"Aging frontend stack ({', '.join(detected_stack)})", "Plugin bloat and legacy scripts raise maintenance cost and slow page loads.", "SITE_OVERHAUL", 400)

    # 7. Trust & Analytics Authority
    trust_score = 100
    has_reviews = any(k in low_html for k in ("testimonial", "review", "rated", "5-star", "clients say", "trustpilot"))
    has_analytics = any(k in low_html for k in ("gtag", "plausible", "pulse.js", "analytics", "posthog"))
    if not has_reviews:
        trust_score -= 25
        add_flaw("trust", "MEDIUM", "Missing social proof / client reviews section", "Adding verified client outcomes increases landing conversion noticeably.", "SITE_OVERHAUL", 450)
    if not has_analytics:
        trust_score -= 25
        add_flaw("trust", "MEDIUM", "No conversion analytics installed", "Business owner has zero visibility into visitor-to-lead ROI.", "ANALYTICS_DASH", 300)

    scores = {
        "speed_performance": max(10, min(100, speed_score)),
        "mobile_ux": max(10, min(100, mobile_score)),
        "security_compliance": max(10, min(100, sec_score)),
        "technical_seo": max(10, min(100, seo_score)),
        "lead_conversion": max(10, min(100, lead_score)),
        "tech_freshness": max(10, min(100, tech_score)),
        "trust_authority": max(10, min(100, trust_score)),
    }
    overall = int(
        round(
            scores["lead_conversion"] * 0.24
            + scores["mobile_ux"] * 0.18
            + scores["speed_performance"] * 0.16
            + scores["technical_seo"] * 0.14
            + scores["security_compliance"] * 0.12
            + scores["trust_authority"] * 0.09
            + scores["tech_freshness"] * 0.07
        )
    )
    grade = "A" if overall >= 85 else ("B" if overall >= 70 else ("C" if overall >= 55 else ("D" if overall >= 40 else "F")))

    # S1.3 LeakCalc USD ROI & Package Recommendation
    raw_leak = sum(int(f["est_monthly_leak_usd"]) for f in flaws)
    est_monthly_leak_usd = min(12_500, max(450, int(round(raw_leak * 0.72, -1)))) if flaws else 0
    est_annual_leak_usd = est_monthly_leak_usd * 12

    if overall < 55:
        rec_pkg = {
            "name": "Complete Site Overhaul + 24/7 AI Receptionist",
            "one_time_usd": 2400,
            "monthly_retainer_usd": 249,
            "payback_days": max(14, int(round((2400 / max(est_monthly_leak_usd, 400)) * 30))),
        }
    elif scores["lead_conversion"] < 75:
        rec_pkg = {
            "name": "24/7 AI Lead Receptionist + Conversion Landing Refresh",
            "one_time_usd": 1250,
            "monthly_retainer_usd": 199,
            "payback_days": max(10, int(round((1250 / max(est_monthly_leak_usd, 400)) * 30))),
        }
    else:
        rec_pkg = {
            "name": "Speed, Technical SEO & Analytics Optimization Sprint",
            "one_time_usd": 750,
            "monthly_retainer_usd": 149,
            "payback_days": max(10, int(round((750 / max(est_monthly_leak_usd, 400)) * 30))),
        }

    # Extract brand profile for FixForge auto-builder
    emails = re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", html)
    phones = re.findall(r"(?:\+\d{1,3}[\s.-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}", html)
    bname = business_name_override.strip() or (dom.title.split("|")[0].split("-")[0].strip()[:48] if dom.title else domain.split(".")[0].title())
    services = [h[:60] for h in (dom.h2s[:4] or dom.h1s[:3]) if len(h) >= 4] or [
        f"Dedicated {niche.title()} Consultations",
        "Fast Online Quote & Appointment Booking",
        "Verified 5-Star Client Support",
    ]

    from packages.spiderweb import default_preset_for_domain, detect_niche_archetype, spiderweb_audit_html

    sw_eval = spiderweb_audit_html(html, url=clean_url)
    detected_arch = detect_niche_archetype(niche, html)
    rec_preset = default_preset_for_domain(domain)

    flaws.sort(key=lambda x: {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}.get(x["severity"], 4))
    return {
        "audit_id": f"aud_{uuid.uuid4().hex[:10]}",
        "share_token": uuid.uuid4().hex[:12],
        "audited_at": datetime.now(timezone.utc).isoformat(),
        "url": clean_url,
        "domain": domain,
        "http_status": status_code,
        "ttfb_ms": round(ttfb_ms, 1),
        "payload_kb": payload_kb,
        "overall_score": overall,
        "projected_after_score": min(99, max(94, overall + 42)),
        "grade": grade,
        "vector_scores": scores,
        "detected_stack": detected_stack,
        "detected_archetype": detected_arch,
        "recommended_preset": rec_preset,
        "spiderweb_ui": sw_eval,
        "flaw_count": len(flaws),
        "critical_count": sum(1 for f in flaws if f["severity"] == "CRITICAL"),
        "flaws": flaws,
        "roi_usd": {
            "currency": "USD",
            "estimated_monthly_leak_usd": est_monthly_leak_usd,
            "estimated_annual_leak_usd": est_annual_leak_usd,
            "recommended_package": rec_pkg,
        },
        "brand_profile": {
            "business_name": bname,
            "niche": niche,
            "headline": dom.h1s[0][:110] if dom.h1s else f"Trusted {niche.title()} Services by {bname}",
            "description": dom.meta.get("description", f"{bname} delivers responsive, high-trust {niche} solutions."),
            "email": emails[0] if emails else f"hello@{domain}",
            "phone": phones[0] if phones else "+1 (555) 234-5678",
            "services": services[:4],
        },
    }


async def run_live_website_audit(url: str, niche: str = "service business", business_name: str = "") -> dict[str, Any]:
    """Fetch live URL safely and execute 7-vector DeepAudit + USD LeakCalc."""
    clean = normalize_url(url)
    if not clean:
        raise ValueError("Provide a valid website URL (e.g., https://example.com).")

    t0 = time.perf_counter()
    try:
        async with httpx.AsyncClient(timeout=12.0, follow_redirects=True, headers={"User-Agent": "ApexAudit-Bot/1.0 (+https://apexaudit.cloud.run)"}) as client:
            resp = await client.get(clean)
            ttfb_ms = (time.perf_counter() - t0) * 1000.0
            html = resp.text[:450_000]
            return audit_html_snapshot(
                url=str(resp.url),
                html=html,
                headers=dict(resp.headers),
                ttfb_ms=ttfb_ms,
                status_code=resp.status_code,
                niche=niche,
                business_name_override=business_name,
            )
    except Exception as exc:
        # Synthesize unreachable diagnostic audit rather than crashing
        return audit_html_snapshot(
            url=clean,
            html=f"<html><head><title>{business_name or extract_domain(clean)}</title></head><body><p>Connection error: {exc}</p></body></html>",
            headers={},
            ttfb_ms=3200.0,
            status_code=503,
            niche=niche,
            business_name_override=business_name,
        )


def compare_competitor_xray(prospect_audit: dict[str, Any], competitor_audits: list[dict[str, Any]]) -> dict[str, Any]:
    """S1.9 Competitor X-Ray side-by-side gap comparison."""
    rows = []
    for comp in competitor_audits:
        score_gap = comp["overall_score"] - prospect_audit["overall_score"]
        speed_gap_ms = round(prospect_audit["ttfb_ms"] - comp["ttfb_ms"], 1)
        rows.append(
            {
                "competitor_domain": comp["domain"],
                "competitor_score": comp["overall_score"],
                "competitor_ttfb_ms": comp["ttfb_ms"],
                "score_gap_vs_prospect": score_gap,
                "speed_advantage_ms": speed_gap_ms,
                "verdict": (
                    f"{comp['domain']} outscores {prospect_audit['domain']} by +{score_gap} pts"
                    if score_gap > 0
                    else f"{prospect_audit['domain']} leads {comp['domain']} by +{abs(score_gap)} pts"
                ),
            }
        )
    return {
        "prospect_domain": prospect_audit["domain"],
        "prospect_score": prospect_audit["overall_score"],
        "competitors": rows,
        "headline": rows[0]["verdict"] if rows else "Add a local competitor URL to benchmark side-by-side.",
    }
