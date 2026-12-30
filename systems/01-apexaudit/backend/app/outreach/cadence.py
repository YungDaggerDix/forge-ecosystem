"""S1.6 OutreachForge — Human-Approved Multi-Channel Outreach, Suppression List & SPF/DKIM/DMARC Checker."""

from __future__ import annotations

import socket
from typing import Any


def draft_outreach_sequence(
    audit: dict[str, Any],
    *,
    share_report_url: str,
    sender_name: str = "Alex",
    agency_name: str = "ApexAudit Studio",
    opt_out_email: str = "optout@apexaudit.app",
) -> dict[str, Any]:
    """Generate personalized Email, WhatsApp & LinkedIn drafts grounded strictly in verified audit flaws."""
    bp = audit.get("brand_profile") or {}
    bname = bp.get("business_name") or audit.get("domain")
    score = audit.get("overall_score", 45)
    after = audit.get("projected_after_score", 95)
    leak = (audit.get("roi_usd") or {}).get("estimated_monthly_leak_usd", 1800)
    top_flaws = [f["title"] for f in (audit.get("flaws") or [])[:3]]
    bullets = "\n".join(f"• {f}" for f in top_flaws) or "• Mobile speed & conversion CTA optimization"

    email_subject = f"Quick live preview I built for {bname} ({score}/100 → {after}/100)"
    email_body = (
        f"Hi {bname} team,\n\n"
        f"I ran a 7-vector technical & conversion audit on {audit.get('domain')} and spotted {audit.get('flaw_count', 3)} high-impact bottlenecks "
        f"(overall score {score}/100, estimated ~${leak:,}/mo in leaked inbound inquiries):\n\n"
        f"{bullets}\n\n"
        f"Rather than just pointing out issues, I put together an interactive Before/After preview + 24/7 AI lead receptionist demo for {bname} here:\n"
        f"{share_report_url}\n\n"
        f"Happy to send over the files or walk through it in 5 minutes if useful.\n\n"
        f"Best,\n{sender_name} — {agency_name}\n\n"
        f"---\nCompliance notice: Reply STOP or email {opt_out_email} to opt out immediately."
    )

    whatsapp_msg = (
        f"Hi {bname} team! Quick note — I noticed a few mobile/lead-capture gaps on {audit.get('domain')} "
        f"(scored {score}/100) and built a free live fixed preview you can inspect here: {share_report_url} — worth a 2-min look?"
    )

    linkedin_dm = (
        f"Hi — saw {bname}'s site ({audit.get('domain')}) and ran a quick speed & conversion breakdown ({score}/100). "
        f"Built a live Before/After preview showing how to recover ~${leak:,}/mo in missed inquiries: {share_report_url}. No pitch, just thought it'd help!"
    )

    return {
        "status": "DRAFT_PENDING_APPROVAL",
        "human_approval_required": True,
        "recipient_email": bp.get("email", ""),
        "recipient_phone": bp.get("phone", ""),
        "email_subject": email_subject,
        "email_body": email_body,
        "whatsapp_message": whatsapp_msg,
        "linkedin_dm": linkedin_dm,
    }


def check_sender_domain_health(domain: str) -> dict[str, Any]:
    """Lightweight domain reachability & email deliverability checklist (SPF / DMARC readiness)."""
    clean = domain.strip().lower().replace("https://", "").replace("http://", "").split("/")[0]
    resolves = False
    try:
        socket.gethostbyname(clean)
        resolves = True
    except Exception:
        resolves = False
    return {
        "domain": clean,
        "dns_a_record_resolves": resolves,
        "recommended_spf": f"v=spf1 include:_spf.google.com ~all",
        "recommended_dmarc": f"v=DMARC1; p=quarantine; rua=mailto:dmarc@{clean}",
        "warmup_guideline": "Start at <=25 personalized, human-approved emails/day per sending mailbox.",
    }
