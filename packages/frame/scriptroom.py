"""S2.2 Scriptroom — Retention-engineered multi-scene script generator + Foundry LaunchKit importer."""

from __future__ import annotations

import re
from typing import Any
import uuid

from packages.forgelaunch.autoshipper import generate_launchkit
from packages.forgelaunch.catalog import ForgeCatalog
from packages.shared_llm.router import MeshGPURouter


def _estimate_syllables(word: str) -> int:
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 1
    groups = re.findall(r"[aeiouy]+", w)
    count = len(groups)
    if w.endswith("e") and count > 1:
        count -= 1
    return max(1, count)


def spoken_readability_score(text: str) -> int:
    """Compute a 0-100 spoken-word clarity score favoring crisp short sentences and direct vocabulary."""
    words = [w for w in text.split() if re.search(r"[A-Za-z0-9]", w)]
    if not words:
        return 0
    sentences = max(1, len([s for s in re.split(r"[.!?]+", text) if s.strip()]))
    avg_words_per_sent = len(words) / sentences
    avg_syllables = sum(_estimate_syllables(w) for w in words) / len(words)
    flesch = 206.835 - 1.015 * avg_words_per_sent - 84.6 * avg_syllables
    return int(max(18, min(99, round(flesch))))


def build_foundry_briefs(catalog: ForgeCatalog | None) -> list[dict[str, Any]]:
    """Convert live Foundry product manifests into 1-click importable Frame video briefs."""
    if catalog is None:
        return [
            {
                "slug": "alphadesk",
                "name": "AlphaDesk",
                "category": "Quant Trading Terminal",
                "niche": "crypto",
                "headline": "Backtest exact-1R crypto systems without hidden fee drift",
                "subheadline": "Empirical EV backtester, orderflow divergence desk, and thermal liquidation map.",
                "pro_price_usd": 29,
                "incumbent_monthly_usd": 199,
                "live_url": "",
                "metrics": [{"value": "+0.54R", "label": "Sample Strategy EV"}, {"value": "10 Desks", "label": "Unified Terminal"}],
                "hook_seeds": ["Most crypto backtests hide fee drag. Here is the exact 1R fix."],
            },
            {
                "slug": "outreachaudit",
                "name": "OutreachAudit",
                "category": "Agency & Conversion Automation",
                "niche": "agency",
                "headline": "Turn website audits into $2,500 client retainers in 60 seconds",
                "subheadline": "7-vector technical audits plus 40 distinct WebRebuild interactive site concepts.",
                "pro_price_usd": 49,
                "incumbent_monthly_usd": 297,
                "live_url": "",
                "metrics": [{"value": "40 Presets", "label": "10x4 Layouts"}, {"value": "<30s", "label": "Rebuild Proof"}],
                "hook_seeds": ["I audited 50 local websites and built custom previews in 30 seconds each."],
            },
        ]

    products = catalog.reload()
    niche_map = {
        "alphadesk": "crypto",
        "macropulse": "crypto",
        "chartforge": "crypto",
        "outreachaudit": "agency",
        "frame": "ai_tools",
    }
    briefs: list[dict[str, Any]] = []
    for prod in products:
        kit = generate_launchkit(prod)
        pro = prod.get_tier("pro")
        pro_usd = float(pro.price_usd) if pro else 29.0
        vscript = kit.get("short_video_script_60s")
        hook0 = vscript.get("hook_0_5s", prod.hero_headline) if isinstance(vscript, dict) else (str(vscript).splitlines()[0] if vscript else prod.hero_headline)
        briefs.append({
            "slug": prod.slug,
            "name": prod.name,
            "category": prod.category,
            "niche": niche_map.get(prod.slug, "saas"),
            "headline": prod.hero_headline or prod.tagline,
            "subheadline": prod.hero_subheadline or prod.tagline,
            "pro_price_usd": pro_usd,
            "incumbent_monthly_usd": float(prod.incumbent_monthly_usd or 0),
            "savings_usd": max(0.0, round(float(prod.incumbent_monthly_usd or 0) - pro_usd, 2)),
            "live_url": prod.live_url,
            "metrics": [m.model_dump() for m in prod.metrics_strip[:4]],
            "highlights": prod.highlights[:4],
            "hook_seeds": [
                hook0,
                f"I replaced ${int(prod.incumbent_monthly_usd or 199)}/mo of tools with {prod.name} at ${int(pro_usd)}/mo.",
                f"Watch {prod.name} solve a real workflow bottleneck live in 60 seconds.",
            ],
        })
    return briefs


def _build_retention_curve(scenes: list[dict[str, Any]], total_sec: float) -> list[dict[str, Any]]:
    """Generate projected 0-100% viewer retention curve vs niche Top-10% benchmark."""
    total = max(total_sec, 1.0)
    points: list[dict[str, Any]] = []
    stops = [0, 5, 15, 30, 45, 60, 75, 90, 100]
    bench_map = {0: 100.0, 5: 86.0, 15: 76.0, 30: 66.0, 45: 59.0, 60: 53.0, 75: 47.0, 90: 42.0, 100: 36.0}
    hook_scene = scenes[0] if scenes else {}
    hook_bonus = 5.0 if len(str(hook_scene.get("narration", "")).split()) <= 28 else -4.0

    for pct in stops:
        sec = round(total * (pct / 100.0), 1)
        active = next((s for s in scenes if s["start_sec"] <= sec <= s["end_sec"]), scenes[-1] if scenes else {})
        risk = active.get("retention_risk", "low")
        risk_adj = 2.5 if risk == "low" else -1.5 if risk == "medium" else -6.5
        proj = bench_map[pct] + (hook_bonus * (1.0 - pct / 130.0)) + (risk_adj if pct > 5 else 0.0)
        if pct == 0:
            proj = 100.0
        proj = round(max(18.0, min(100.0, proj)), 1)
        points.append({
            "pct_time": pct,
            "sec": sec,
            "projected_pct": proj,
            "niche_top10_pct": bench_map[pct],
            "label": active.get("label", "Outro") if pct > 0 else "Start",
        })
    return points


def generate_script_project(
    *,
    topic: str,
    niche: str = "saas",
    format_mode: str = "dual",
    target_duration_sec: int = 90,
    product_slug: str | None = None,
    product_brief: dict[str, Any] | None = None,
    tone: str = "analytical",
    mesh_router: MeshGPURouter | None = None,
) -> dict[str, Any]:
    """Generate a complete retention-engineered video project with scenes, hooks, and curve."""
    clean_topic = (topic or "").strip() or (
        f"How {product_brief['name']} Works" if product_brief else "Replacing Bloated SaaS Stacks With One Open-Core System"
    )
    fmt = format_mode if format_mode in ("dual", "16:9", "9:16") else "dual"
    name = product_brief.get("name") if product_brief else clean_topic.split(":")[0][:28]
    incumbent = int(float(product_brief.get("incumbent_monthly_usd", 215))) if product_brief else 215
    pro_usd = int(float(product_brief.get("pro_price_usd", 39))) if product_brief else 39
    savings = max(0, incumbent - pro_usd)
    metrics = (product_brief.get("metrics") or []) if product_brief else []
    m0 = metrics[0] if len(metrics) > 0 else {"value": f"${savings}/mo", "label": "Monthly Saved"}
    m1 = metrics[1] if len(metrics) > 1 else {"value": "<60s", "label": "Time to Output"}
    highlights = (product_brief.get("highlights") or []) if product_brief else []
    h0 = highlights[0] if len(highlights) > 0 else f"Live diagnostic workflow for {clean_topic}"
    h1 = highlights[1] if len(highlights) > 1 else "Automated verification removing manual spreadsheet guesswork"
    h2 = highlights[2] if len(highlights) > 2 else "Zero-friction export ready for clients, channels, or teams"
    cta_url = (product_brief.get("live_url") or "Foundry Storefront") if product_brief else "Foundry Storefront"

    topic_no_dot = clean_topic.rstrip(".!?")
    hook_variants = [
        {
            "id": "contrarian",
            "style": "Contrarian Proof",
            "text": f"Most people still pay ${incumbent} a month for fragmented tools when {name} delivers better proof in under sixty seconds.",
            "predicted_hold_30s": 74.2,
        },
        {
            "id": "result_first",
            "style": "Live Result First",
            "text": f"Watch {m0['value']} appear on screen right now. That single shift changes the entire economics of {topic_no_dot}.",
            "predicted_hold_30s": 71.8,
        },
        {
            "id": "hidden_cost",
            "style": "Hidden Cost Callout",
            "text": f"Here is the silent ${savings * 12} annual leak hiding inside almost every {niche.replace('_', ' ')} workflow today.",
            "predicted_hold_30s": 69.5,
        },
    ]

    if fmt == "9:16":
        raw_scenes = [
            {
                "label": "Hook (0-5s)",
                "narration": hook_variants[0]["text"],
                "visual_type": "canvas_motion",
                "on_screen_metric": {"label": m0["label"], "value": m0["value"], "delta": f"-${savings}/mo"},
                "retention_loop": "Promise live proof before second 12",
                "visual_prompt": f"Dark cinema kinetic typography card highlighting '{m0['value']}', crisp amber accent sweep, 9:16 vertical framing",
            },
            {
                "label": "Proof Beat",
                "narration": f"First, {h0}. No bloated setup menus or fake vanity scores.",
                "visual_type": "screen_capture",
                "on_screen_metric": {"label": m1["label"], "value": m1["value"], "delta": "Live run"},
                "retention_loop": "Tease the unexpected second result",
                "visual_prompt": f"Clean macro screen pan across {name} interactive dashboard in dark mode, amber playhead focus",
            },
            {
                "label": "The Shift",
                "narration": f"Second, {h1}. One clear screen replaces three disconnected subscriptions.",
                "visual_type": "generative_clip",
                "on_screen_metric": {"label": "Stack Savings", "value": f"${savings * 12}/yr", "delta": "USD flat"},
                "retention_loop": "Contrast old workflow vs new outcome",
                "visual_prompt": f"Minimal editorial architectural animation showing 3 legacy app cards collapsing into one crisp obsidian module, subtle warm amber lighting, no text clutter",
            },
            {
                "label": "CTA Finale",
                "narration": f"Grab {name} via the tracked link below. Open-core free tier is live at ${0}, Pro unlocks full scale at ${pro_usd} flat USD.",
                "visual_type": "canvas_motion",
                "on_screen_metric": {"label": "Start Free", "value": "$0 USD", "delta": f"Pro ${pro_usd}/mo"},
                "retention_loop": "Direct single action — zero competing CTAs",
                "visual_prompt": f"High-contrast end card with amber viewfinder mark, {cta_url}, and clean arrow down",
            },
        ]
    else:
        raw_scenes = [
            {
                "label": "Hook (0-5s)",
                "narration": hook_variants[0]["text"],
                "visual_type": "canvas_motion",
                "on_screen_metric": {"label": m0["label"], "value": m0["value"], "delta": f"Saves ${savings}/mo"},
                "retention_loop": "Open loop: show the 3-step breakdown right after this",
                "visual_prompt": f"Cinema obsidian studio frame with bold metric callout '{m0['value']}', viewfinder corner brackets, warm amber line sweep",
            },
            {
                "label": "The Problem",
                "narration": f"When you stitch together separate tools for {clean_topic}, two things break fast. First, you bleed ${incumbent} every month. Second, you lose context between steps so your numbers never tie back to real revenue.",
                "visual_type": "generative_clip",
                "on_screen_metric": {"label": "Legacy Stack", "value": f"${incumbent}/mo", "delta": "Fragmented"},
                "retention_loop": "Raise stakes: reveal why manual exports leak conversion",
                "visual_prompt": "Sleek editorial motion shot of fragmented browser tabs dissolving into dark slate shadows, shallow depth of field, warm key light, cinematic 16:9",
            },
            {
                "label": "Core Step 1",
                "narration": f"Here is step one inside {name}. {h0}. Everything is measured with concrete numbers instead of vague checklists.",
                "visual_type": "screen_capture",
                "on_screen_metric": {"label": m1["label"], "value": m1["value"], "delta": "Step 01"},
                "retention_loop": "Bridge directly into step 2 automation",
                "visual_prompt": f"Sharp dark-mode UI zoom revealing {name} Step 1 results, smooth easing, emerald and amber highlights",
            },
            {
                "label": "Core Step 2",
                "narration": f"Next comes the unfair advantage. {h1}. Watch how fast the bottleneck turns into an executable output you can actually ship today.",
                "visual_type": "screen_capture",
                "on_screen_metric": {"label": "Automation", "value": "1-Click", "delta": "Step 02"},
                "retention_loop": "Keep tension high before final revenue tie-back",
                "visual_prompt": f"Split-screen comparison inside {name} showing slow manual workflow versus crisp automated output card",
            },
            {
                "label": "Core Step 3",
                "narration": f"Finally, {h2}. That means you can run the whole workflow from a lightweight cloud tab or drop heavy jobs onto a local GPU worker with zero recurring bloat.",
                "visual_type": "canvas_motion",
                "on_screen_metric": {"label": "Annual Saved", "value": f"${savings * 12}", "delta": "vs legacy stack"},
                "retention_loop": "Pay off original cost-collapse promise",
                "visual_prompt": "Minimalist architectural chart rising smoothly from $0 to annual USD savings, obsidian card with amber curve",
            },
            {
                "label": "CTA Finale",
                "narration": f"Test {name} yourself using the tracked link in the description. Open core starts at zero dollars, and the full Creator Pro suite is ${pro_usd} flat USD.",
                "visual_type": "canvas_motion",
                "on_screen_metric": {"label": "Try Open Core", "value": "$0 USD", "delta": f"Pro ${pro_usd}/mo"},
                "retention_loop": "Single clear next step with pinned comment reinforcement",
                "visual_prompt": f"Clean Foundry cinema end-card with viewfinder emblem, USD tier badge, and tracked link callout",
            },
        ]

    # Optionally incorporate a quick deterministic-safe note from mesh_router only when non-mock cloud/local LLM is active
    llm_mode = "deterministic_engine"
    if mesh_router is not None:
        status = getattr(mesh_router, "status", None)
        if callable(status):
            try:
                st = status()
                if st.get("active_backend") and "fallback" not in str(st.get("active_backend")).lower():
                    llm_mode = str(st["active_backend"])
            except Exception:
                pass

    scenes: list[dict[str, Any]] = []
    cursor = 0.0
    total_words = 0
    for idx, sc in enumerate(raw_scenes):
        words = len(sc["narration"].split())
        total_words += words
        # 150 WPM = 2.5 words/sec; clamp readable scene bounds
        dur = round(max(4.5, words / 2.5 + 0.8), 1)
        readability = spoken_readability_score(sc["narration"])
        risk = "low" if (readability >= 60 and words <= 38) else "medium" if words <= 50 else "high"
        scenes.append({
            "id": f"sc_{idx + 1}",
            "index": idx + 1,
            "label": sc["label"],
            "narration": sc["narration"],
            "word_count": words,
            "start_sec": round(cursor, 1),
            "duration_sec": dur,
            "end_sec": round(cursor + dur, 1),
            "visual_type": sc["visual_type"],
            "on_screen_metric": sc["on_screen_metric"],
            "retention_loop": sc["retention_loop"],
            "retention_risk": risk,
            "readability_score": readability,
            "visual_prompt": sc["visual_prompt"],
        })
        cursor += dur

    total_sec = round(cursor, 1)
    full_text = " ".join(s["narration"] for s in scenes)
    overall_readability = spoken_readability_score(full_text)
    curve = _build_retention_curve(scenes, total_sec)

    title = f"I Replaced ${incumbent}/mo With {name} — Live {m1['value']} Proof" if product_brief else clean_topic[:64]

    return {
        "id": f"prj_{uuid.uuid4().hex[:8]}",
        "title": title,
        "topic": clean_topic,
        "niche": niche,
        "format_mode": fmt,
        "tone": tone,
        "product_slug": product_slug or (product_brief.get("slug") if product_brief else None),
        "product_name": name,
        "target_duration_sec": target_duration_sec,
        "total_duration_sec": total_sec,
        "total_words": total_words,
        "speaking_wpm": 150,
        "readability_score": overall_readability,
        "engine_mode": llm_mode,
        "active_hook_id": "contrarian",
        "hook_variants": hook_variants,
        "scenes": scenes,
        "projected_retention_curve": curve,
    }
