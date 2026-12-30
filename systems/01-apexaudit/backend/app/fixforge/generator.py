"""S1.4 LivePreviewer & S1.5 FixForge 4-Module Remediation Factory (Site, AI Receptionist, Analytics, SEO/Privacy Patch)."""

from __future__ import annotations

from datetime import datetime, timezone
import html as html_lib
import json
from typing import Any


def generate_fixed_site_html(audit: dict[str, Any], agency_name: str = "ApexAudit Studio") -> str:
    """Module A: Compile a responsive, high-converting standalone HTML5 'After' preview tailored to the prospect."""
    bp = audit.get("brand_profile") or {}
    name = html_lib.escape(str(bp.get("business_name") or audit.get("domain") or "Your Business"))
    niche = html_lib.escape(str(bp.get("niche") or "Professional Services"))
    desc = html_lib.escape(str(bp.get("description") or f"Fast, modern, conversion-focused {niche} solutions."))
    email = html_lib.escape(str(bp.get("email") or f"hello@{audit.get('domain', 'example.com')}"))
    phone = html_lib.escape(str(bp.get("phone") or "+1 (555) 234-5678"))
    services = [html_lib.escape(str(s)) for s in (bp.get("services") or ["Fast Consultation", "Transparent USD Pricing", "24/7 Client Support"])][:4]
    after_score = int(audit.get("projected_after_score") or 96)

    svc_cards = "".join(
        f'<div class="svc"><h3>{s}</h3><p>Streamlined booking, transparent pricing, and fast turnaround tailored to every client.</p></div>'
        for s in services
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{name} — Fast Booking &amp; {niche.title()}</title>
  <meta name="description" content="{desc}" />
  <style>
    *{{box-sizing:border-box;margin:0;padding:0}}
    body{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Inter,sans-serif;background:#fbfaf7;color:#111827;line-height:1.6}}
    .wrap{{max-width:1040px;margin:0 auto;padding:0 24px}}
    header{{border-bottom:1px solid #e5e7eb;background:#fff;position:sticky;top:0;z-index:20}}
    .nav{{display:flex;justify-content:space-between;align-items:center;padding:16px 0;gap:12px}}
    .brand{{font-weight:800;font-size:18px;letter-spacing:-0.02em}}
    .cta{{display:inline-block;background:#0f172a;color:#fff;padding:11px 20px;border-radius:8px;text-decoration:none;font-weight:600;font-size:14px}}
    .cta-alt{{background:#fff;color:#0f172a;border:1px solid #cbd5e1}}
    .hero{{padding:68px 0 52px;display:grid;grid-template-columns:1.15fr 0.85fr;gap:36px;align-items:center}}
    h1{{font-size:clamp(30px,4vw,46px);line-height:1.08;letter-spacing:-0.03em}}
    .sub{{margin-top:16px;color:#4b5563;font-size:16px}}
    .card{{background:#fff;border:1px solid #e5e7eb;border-radius:12px;padding:24px;box-shadow:0 8px 28px rgba(15,23,42,.06)}}
    .grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:16px;margin-top:24px}}
    .svc{{background:#fff;border:1px solid #e5e7eb;border-radius:10px;padding:20px}}
    .svc h3{{font-size:16px;margin-bottom:6px}}
    .svc p{{font-size:13.5px;color:#4b5563}}
    input,textarea{{width:100%;padding:10px 12px;border:1px solid #cbd5e1;border-radius:7px;margin-top:8px;font-size:14px}}
    .chat-fab{{position:fixed;bottom:18px;right:18px;background:#047857;color:#fff;border:none;border-radius:999px;padding:12px 18px;font-weight:700;cursor:pointer;box-shadow:0 10px 26px rgba(4,120,87,.35)}}
    .banner{{background:#047857;color:#fff;text-align:center;font-size:12.5px;padding:8px 14px}}
    @media(max-width:800px){{.hero{{grid-template-columns:1fr}}}}
  </style>
</head>
<body>
  <div class="banner">Interactive FixForge Preview by {html_lib.escape(agency_name)} · Projected Score: {after_score}/100 · Mobile-First &amp; AI Lead Capture Enabled</div>
  <header><div class="wrap nav">
    <div class="brand">{name}</div>
    <div style="display:flex;gap:10px;align-items:center">
      <a href="tel:{phone}" style="color:#374151;text-decoration:none;font-weight:600;font-size:14px">{phone}</a>
      <a href="#book" class="cta">Book Free Consultation</a>
    </div>
  </div></header>

  <main class="wrap">
    <section class="hero">
      <div>
        <h1>{name}: Fast, Reliable {niche.title()} Without the Wait.</h1>
        <p class="sub">{desc}</p>
        <div style="display:flex;gap:12px;margin-top:24px;flex-wrap:wrap">
          <a href="#book" class="cta">Request Instant Quote</a>
          <a href="tel:{phone}" class="cta cta-alt">Call {phone}</a>
        </div>
        <p style="margin-top:14px;font-size:13px;color:#047857;font-weight:600">✓ Mobile-optimized &lt;1s load · ✓ HTTPS &amp; Privacy Ready · ✓ 24/7 AI Receptionist</p>
      </div>
      <div id="book" class="card">
        <h2 style="font-size:18px;margin-bottom:4px">Get a Quote in 60 Seconds</h2>
        <p style="font-size:13px;color:#6b7280;margin-bottom:10px">Direct response to your phone or inbox.</p>
        <form onsubmit="event.preventDefault();document.getElementById('ok').style.display='block'">
          <input required placeholder="Your full name" />
          <input required type="email" placeholder="Email address" />
          <input required placeholder="Phone or WhatsApp number" />
          <textarea rows="2" placeholder="How can {name} help?"></textarea>
          <button type="submit" class="cta" style="width:100%;margin-top:12px;border:none;cursor:pointer">Send Instant Request</button>
          <div id="ok" style="display:none;margin-top:10px;color:#047857;font-weight:600;font-size:13px">Request captured! {name} will reach out shortly.</div>
        </form>
      </div>
    </section>

    <section style="padding:36px 0 60px;border-top:1px solid #e5e7eb">
      <h2 style="font-size:24px;letter-spacing:-0.02em">Core Services</h2>
      <div class="grid">{svc_cards}</div>
    </section>
  </main>

  <footer style="border-top:1px solid #e5e7eb;padding:28px 0;font-size:13px;color:#6b7280">
    <div class="wrap" style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:12px">
      <span>© {datetime.now(timezone.utc).year} {name} · {email} · {phone}</span>
      <span>Privacy Policy · Terms of Service</span>
    </div>
  </footer>
  <button class="chat-fab" onclick="alert('24/7 AI Receptionist for {name}: Ask about services, pricing, or instant booking!')">Chat with {name} AI</button>
</body>
</html>
"""


def answer_client_receptionist(audit: dict[str, Any], question: str) -> dict[str, Any]:
    """Module B: Grounded RAG AI Receptionist trained exclusively on the audited business's public profile."""
    bp = audit.get("brand_profile") or {}
    name = bp.get("business_name") or audit.get("domain") or "our team"
    q = question.lower()
    services = bp.get("services") or []
    phone = bp.get("phone") or "+1 (555) 234-5678"
    email = bp.get("email") or f"hello@{audit.get('domain', 'example.com')}"

    if any(w in q for w in ("price", "cost", "quote", "how much", "usd", "rate")):
        reply = f"We provide transparent custom quotes in USD tailored to your exact project. Leave your email or call {name} at {phone} and we'll confirm availability right away."
    elif any(w in q for w in ("book", "schedule", "appointment", "call", "contact", "phone", "email")):
        reply = f"You can reach {name} directly at {phone} or {email}, or submit the 60-second booking form on this page for an immediate callback."
    elif any(w in q for w in ("service", "do you", "offer", "help")):
        reply = f"{name} specializes in: " + ", ".join(services[:4]) + ". Which one can we help you with today?"
    else:
        reply = f"Thanks for reaching out to {name}! We offer {', '.join(services[:3])}. Share your goal or preferred time and our team ({email} / {phone}) will get right back to you."
    return {"business_name": name, "reply": reply, "grounded_fields": ["business_name", "services", "phone", "email"]}


def generate_fixforge_bundle(audit: dict[str, Any], api_base_url: str = "", agency_name: str = "ApexAudit Studio") -> dict[str, Any]:
    """S1.5 Complete 4-Module FixForge Deliverables Bundle."""
    bp = audit.get("brand_profile") or {}
    domain = audit.get("domain", "example.com")
    base = api_base_url.rstrip("/")
    token = audit.get("share_token", "preview")

    json_ld = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "LocalBusiness",
            "name": bp.get("business_name", domain),
            "url": audit.get("url", f"https://{domain}"),
            "telephone": bp.get("phone", ""),
            "email": bp.get("email", ""),
            "description": bp.get("description", ""),
        },
        indent=2,
    )
    sitemap_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f'  <url><loc>{audit.get("url", f"https://{domain}")}</loc><priority>1.0</priority></url>\n'
        "</urlset>\n"
    )
    robots_txt = f"User-agent: *\nAllow: /\nSitemap: https://{domain}/sitemap.xml\n"
    chatbot_embed = (
        f'<!-- {bp.get("business_name", domain)} 24/7 AI Receptionist -->\n'
        f'<script src="{base}/api/apexaudit/widget/{token}.js" async></script>'
    )
    analytics_embed = (
        '<!-- Cookieless PulseMetrics (<2 KB) Lead & Traffic Tracker -->\n'
        f'<script src="{base}/api/forgelaunch/pulse.js" data-product="{domain}" async></script>'
    )
    return {
        "audit_id": audit["audit_id"],
        "share_token": token,
        "module_a_fixed_site_html": generate_fixed_site_html(audit, agency_name=agency_name),
        "module_b_chatbot_embed": chatbot_embed,
        "module_c_analytics_embed": analytics_embed,
        "module_d_seo_patch": {
            "json_ld_schema": json_ld,
            "sitemap_xml": sitemap_xml,
            "robots_txt": robots_txt,
        },
    }
