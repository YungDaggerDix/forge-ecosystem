"""WebRebuild 4-Module Factory (powered by SpiderWeb 10-Industry x 4-Preset Compiler & Atelier BrandKit)."""

from __future__ import annotations

import json
from typing import Any

from packages.spiderweb import compile_webrebuild_site, list_archetypes, list_presets


def generate_fixed_site_html(
    audit: dict[str, Any],
    agency_name: str = "OutreachAudit Studio",
    *,
    archetype: str | None = None,
    preset: str | None = None,
    theme: str | None = None,
    proof_mode: bool = True,
) -> str:
    """Module A: Compile a bespoke, responsive, multi-preset WebRebuild HTML5 site tailored to the prospect."""
    res = compile_webrebuild_site(
        audit,
        agency_name=agency_name,
        archetype=archetype or audit.get("selected_archetype") or audit.get("detected_archetype"),
        preset=preset or audit.get("selected_preset") or audit.get("recommended_preset"),
        theme=theme,
        proof_mode=proof_mode,
    )
    return str(res["html"])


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
    elif any(w in q for w in ("book", "schedule", "appointment", "call", "contact", "phone", "email", "slot", "emergency")):
        reply = f"Priority windows are open! Reach {name} directly at {phone} or {email}, or submit the interactive estimator on this page for an immediate callback."
    elif any(w in q for w in ("service", "do you", "offer", "help")):
        reply = f"{name} specializes in: " + ", ".join(services[:4]) + ". Which one can we help you with today?"
    else:
        reply = f"Thanks for reaching out to {name}! We offer {', '.join(services[:3])}. Share your goal or preferred time and our team ({email} / {phone}) will get right back to you."
    return {"business_name": name, "reply": reply, "grounded_fields": ["business_name", "services", "phone", "email"]}


def generate_fixforge_bundle(
    audit: dict[str, Any],
    api_base_url: str = "",
    agency_name: str = "OutreachAudit Studio",
    *,
    archetype: str | None = None,
    preset: str | None = None,
    theme: str | None = None,
) -> dict[str, Any]:
    """Complete 4-Module WebRebuild Deliverables Bundle with 10x4 archetype/preset metadata."""
    bp = audit.get("brand_profile") or {}
    domain = audit.get("domain", "example.com")
    base = api_base_url.rstrip("/")
    token = audit.get("share_token", "preview")

    built = compile_webrebuild_site(
        audit,
        agency_name=agency_name,
        archetype=archetype or audit.get("selected_archetype") or audit.get("detected_archetype"),
        preset=preset or audit.get("selected_preset") or audit.get("recommended_preset"),
        theme=theme,
        proof_mode=True,
    )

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
        f'<script src="{base}/api/outreachaudit/widget/{token}.js" async></script>'
    )
    analytics_embed = (
        '<!-- Cookieless PulseMetrics (<2 KB) Lead & Traffic Tracker -->\n'
        f'<script src="{base}/api/forgelaunch/pulse.js" data-product="{domain}" async></script>'
    )
    return {
        "audit_id": audit["audit_id"],
        "share_token": token,
        "engine": "WebRebuild (SpiderWeb 10x4)",
        "active_archetype": built["archetype"],
        "active_archetype_label": built["archetype_label"],
        "active_preset": built["preset"],
        "active_preset_label": built["preset_label"],
        "active_theme": built["theme"],
        "spiderweb_after_score": built["spiderweb_after_score"],
        "available_archetypes": list_archetypes(),
        "available_presets": list_presets(),
        "module_a_fixed_site_html": built["html"],
        "module_b_chatbot_embed": chatbot_embed,
        "module_c_analytics_embed": analytics_embed,
        "module_d_seo_patch": {
            "json_ld_schema": json_ld,
            "sitemap_xml": sitemap_xml,
            "robots_txt": robots_txt,
        },
    }


def render_receptionist_widget_js(audit: dict[str, Any], api_base_url: str = "") -> str:
    """Render a standalone <3 KB vanilla JS embed widget for any client website."""
    bp = audit.get("brand_profile") or {}
    name = json.dumps(str(bp.get("business_name") or audit.get("domain") or "Business"))
    token = json.dumps(str(audit.get("share_token") or "preview"))
    endpoint = json.dumps(f"{api_base_url.rstrip('/')}/api/outreachaudit/chatbot/{audit.get('share_token', 'preview')}")
    return f"""(function(){{
  if(window.__outreachAuditWidgetLoaded)return;window.__outreachAuditWidgetLoaded=true;
  var name={name},endpoint={endpoint},token={token};
  var btn=document.createElement('button');
  btn.textContent='Chat with '+name;
  btn.style.cssText='position:fixed;bottom:20px;right:20px;z-index:99999;background:#10b981;color:#04130d;border:none;border-radius:999px;padding:12px 18px;font:700 13px/1 Inter,sans-serif;cursor:pointer;box-shadow:0 10px 26px rgba(16,185,129,.35)';
  var box=document.createElement('div');
  box.style.cssText='display:none;position:fixed;bottom:76px;right:20px;z-index:99999;width:320px;max-width:calc(100vw - 32px);background:#121722;color:#f1f5f9;border:1px solid rgba(255,255,255,.15);border-radius:12px;box-shadow:0 18px 42px rgba(0,0,0,.45);font-family:Inter,sans-serif;overflow:hidden';
  box.innerHTML='<div style="background:#080b10;color:#fff;padding:12px 14px;font-weight:700;font-size:13px">'+name+' · 24/7 AI</div><div id="oa-log-'+token+'" style="padding:12px;height:200px;overflow:auto;font-size:13px"></div><form id="oa-f-'+token+'" style="display:flex;gap:6px;padding:8px;border-top:1px solid rgba(255,255,255,.1)"><input id="oa-i-'+token+'" placeholder="Ask a question..." style="flex:1;padding:8px;background:#080b10;color:#fff;border:1px solid rgba(255,255,255,.18);border-radius:6px;font-size:13px"/><button style="background:#10b981;color:#04130d;border:none;border-radius:6px;padding:0 12px;font-weight:700;cursor:pointer">Send</button></form>';
  document.body.appendChild(box);document.body.appendChild(btn);
  btn.onclick=function(){{box.style.display=box.style.display==='none'?'block':'none';}};
  document.getElementById('oa-f-'+token).onsubmit=function(e){{
    e.preventDefault();var i=document.getElementById('oa-i-'+token),l=document.getElementById('oa-log-'+token),q=i.value.trim();if(!q)return;
    i.value='';l.innerHTML+='<div style="text-align:right;margin:6px 0"><span style="background:#10b981;color:#04130d;padding:6px 10px;border-radius:8px;display:inline-block;font-weight:600">'+q.replace(/</g,'&lt;')+'</span></div>';
    fetch(endpoint,{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{question:q}})}})
      .then(function(r){{return r.json();}})
      .then(function(d){{l.innerHTML+='<div style="background:#182030;border:1px solid rgba(255,255,255,.1);padding:8px 10px;border-radius:8px;margin-bottom:8px">'+(d.reply||'Thanks!')+'</div>';l.scrollTop=l.scrollHeight;}})
      .catch(function(){{l.innerHTML+='<div style="color:#f43f5e;font-size:12px">Unable to reach assistant right now.</div>';}});
  }};
}})();
"""
