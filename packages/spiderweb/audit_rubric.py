"""SpiderWeb Programmatic Visual, UX, Motion & Anti-AI Authenticity Scorer (0-100)."""

from __future__ import annotations

import re
from typing import Any


def spiderweb_audit_html(html: str, url: str = "") -> dict[str, Any]:
    """Score any HTML document across 5 SpiderWeb WebUI dimensions (0-100)."""
    low = html.lower()
    flaws: list[dict[str, str]] = []

    def add_ui_flaw(axis: str, severity: str, title: str, recommendation: str) -> None:
        flaws.append({"axis": axis, "severity": severity, "title": title, "recommendation": recommendation})

    # 1. Visual Depth & Dual Surfaces
    depth = 100
    has_vars = "--" in low and "var(" in low
    has_dual_theme = any(k in low for k in ("data-sw-theme", "data-theme", "prefers-color-scheme", "theme-toggle"))
    if not has_vars:
        depth -= 35
        add_ui_flaw("visual_depth", "HIGH", "No CSS design token system detected", "Replace flat hardcoded colors with layered CSS custom properties.")
    if not has_dual_theme:
        depth -= 25
        add_ui_flaw("visual_depth", "MEDIUM", "Single flat surface (no dark/light toggle)", "Add layered obsidian dark mode paired with a warm stone light-mode switcher.")
    if "<table" in low and "display: grid" not in low and "display:grid" not in low and "display: flex" not in low:
        depth -= 30
        add_ui_flaw("visual_depth", "CRITICAL", "Legacy HTML table layout", "Rebuild with responsive CSS Grid and modern visual depth hierarchy.")

    # 2. Header & Mobile Navigation Ergonomics
    header = 100
    has_header = "<header" in low or "<nav" in low
    has_sticky = "position: sticky" in low or "position:sticky" in low or "position: fixed" in low
    has_mobile_bar = "sw-mobile-dock" in low or "hamburger" in low or "sw-nav-toggle" in low
    if not has_header:
        header -= 40
        add_ui_flaw("header_nav", "CRITICAL", "Missing semantic sticky <header>/<nav>", "Install a scroll-morphing sticky header with a clear primary action button.")
    elif not has_sticky:
        header -= 20
        add_ui_flaw("header_nav", "MEDIUM", "Static non-morphing header", "Add sticky backdrop blur, scroll compression, and top progress hairline.")
    if not has_mobile_bar:
        header -= 20
        add_ui_flaw("header_nav", "MEDIUM", "No mobile thumb-zone navigation or drawer", "Add a collapsible mobile menu and sticky Call/Quote/AI bottom bar at <=768px.")

    # 3. Interactive Conversion Hooks
    interact = 100
    has_calc = any(k in low for k in ("type=\"range\"", "data-sw-calc", "estimator", "calculator", "step-btn", "data-calc"))
    has_ai_chips = "sw-chip" in low or "quick-chip" in low or "sw-ai-drawer" in low
    has_form = "<form" in low
    if not has_calc:
        interact -= 38
        add_ui_flaw("interactive_hooks", "HIGH", "No interactive estimator, slider, or quote tool", "Add a niche-specific interactive calculator or step-by-step intake widget above the fold.")
    if not has_form:
        interact -= 30
        add_ui_flaw("interactive_hooks", "CRITICAL", "No direct lead-capture form", "Place a frictionless 60-second quote/booking card in the hero section.")
    if not has_ai_chips:
        interact -= 18
        add_ui_flaw("interactive_hooks", "HIGH", "No guided 24/7 AI receptionist with prompt chips", "Embed an interactive AI assistant pre-loaded with vertical-specific quick questions.")

    # 4. Motion & Scroll Choreography
    motion = 100
    has_reveal = "data-sw-reveal" in low or "intersectionobserver" in low
    has_count = "data-sw-count" in low or "tabular-nums" in low
    has_transition = "transition:" in low or "transition :" in low or "@keyframes" in low
    has_rm = "prefers-reduced-motion" in low
    if not has_reveal:
        motion -= 35
        add_ui_flaw("motion", "MEDIUM", "No scroll-reveal choreography", "Wire IntersectionObserver staggered reveals and smooth scroll progress.")
    if not has_count:
        motion -= 20
        add_ui_flaw("motion", "LOW", "Static metric numerals (no rising counters)", "Animate trust stats and USD savings using tabular-nums count-up transitions.")
    if not has_transition:
        motion -= 20
        add_ui_flaw("motion", "MEDIUM", "No hover/transition micro-interactions", "Add tactile spring-damped button lift and pointer-spotlight hover depth.")
    if not has_rm:
        motion -= 10

    # 5. Anti-Template Authenticity & Proof Density
    auth = 100
    svg_count = len(re.findall(r"<svg\b", low))
    has_faq = "<details" in low or "faq" in low
    has_jsonld = "ld+json" in low
    has_compare = "sw-compare" in low or "vs." in low or "typical" in low
    if svg_count < 2:
        auth -= 25
        add_ui_flaw("authenticity", "MEDIUM", "Lacks bespoke geometric SVG mark or schematics", "Generate a custom geometric brand mark and visual diagrams tailored to the niche.")
    if not has_faq:
        auth -= 20
        add_ui_flaw("authenticity", "MEDIUM", "Missing objection-handling FAQ accordion", "Include 4-5 vertical-specific FAQs answering price, timeline, and warranty objections.")
    if not has_jsonld:
        auth -= 15
        add_ui_flaw("authenticity", "MEDIUM", "Missing structured LocalBusiness JSON-LD", "Inject schema.org LocalBusiness markup for rich search snippets.")
    if not has_compare:
        auth -= 15

    # Penalize common AI/outdated visual clichés if spotted
    if "linear-gradient" in low and "background-clip: text" in low:
        auth -= 12
        add_ui_flaw("authenticity", "LOW", "Gradient headline keyword cliché", "Use crisp high-contrast editorial typography without gradient text fills.")

    scores = {
        "visual_depth_surface": max(10, min(100, depth)),
        "header_nav_ergonomics": max(10, min(100, header)),
        "interactive_conversion_hooks": max(10, min(100, interact)),
        "motion_scroll_choreography": max(10, min(100, motion)),
        "anti_template_authenticity": max(10, min(100, auth)),
    }
    overall = int(
        round(
            scores["interactive_conversion_hooks"] * 0.28
            + scores["visual_depth_surface"] * 0.22
            + scores["header_nav_ergonomics"] * 0.18
            + scores["anti_template_authenticity"] * 0.18
            + scores["motion_scroll_choreography"] * 0.14
        )
    )
    grade = "A" if overall >= 88 else ("B" if overall >= 72 else ("C" if overall >= 56 else ("D" if overall >= 40 else "F")))
    flaws.sort(key=lambda f: {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}.get(f["severity"], 4))
    return {
        "url": url,
        "spiderweb_score": overall,
        "grade": grade,
        "projected_webrebuild_score": max(96, min(99, overall + 45)) if overall < 92 else overall,
        "vector_scores": scores,
        "flaw_count": len(flaws),
        "ui_flaws": flaws,
    }
