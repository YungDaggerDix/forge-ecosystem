"""S2.1 Outlier Desk — VidIQ-parity topic/outlier scanner, Title CTR Power Grader & opportunity index."""

from __future__ import annotations

import re
from typing import Any
import xml.etree.ElementTree as ET

import httpx

POWER_WORDS: tuple[str, ...] = (
    "replaced", "exact", "tested", "proof", "free", "without", "nobody",
    "broken", "hidden", "truth", "blueprint", "teardown", "mistakes",
    "zero", "real", "inside", "live", "built", "killed", "stopped",
)

CLICKBAIT_PENALTIES: tuple[str, ...] = (
    "you won't believe", "shocking", "insane", "mind blowing", "100% guaranteed",
    "get rich quick", "secret hack", "doctors hate",
)

NICHE_BENCHMARKS: dict[str, list[dict[str, Any]]] = {
    "saas": [
        {"title": "I Replaced $297/mo of SaaS Tools With One Open-Core Stack", "views": 184000, "baseline_views": 22000, "competition": 34, "hook_angle": "Cost-collapse teardown"},
        {"title": "Why 90% of Solo SaaS Landing Pages Lose Buyers in 5 Seconds", "views": 142000, "baseline_views": 19000, "competition": 41, "hook_angle": "Before/after proof audit"},
        {"title": "From Git Repo to First Paid USD License in 14 Minutes", "views": 96500, "baseline_views": 17500, "competition": 29, "hook_angle": "Live speedrun build"},
        {"title": "Zero-Cookie Analytics vs Google Analytics: Exact Conversion Test", "views": 68400, "baseline_views": 16200, "competition": 25, "hook_angle": "Side-by-side benchmark"},
    ],
    "crypto": [
        {"title": "I Backtested 1,000 Liquidity Sweeps With Exact 1R Fee Math", "views": 231000, "baseline_views": 28000, "competition": 46, "hook_angle": "Empirical negative-to-positive EV"},
        {"title": "Why Most Retail Backtests Fake Positive Expectancy", "views": 164000, "baseline_views": 24000, "competition": 38, "hook_angle": "Contrarian hidden-cost expose"},
        {"title": "Reading Funding + CVD Divergence Before the 4H Reversal", "views": 119000, "baseline_views": 21500, "competition": 43, "hook_angle": "Live orderflow walkthrough"},
        {"title": "Stop Using Fixed 2R Targets Until You Check Regime Filter Stats", "views": 88200, "baseline_views": 19000, "competition": 31, "hook_angle": "Rule-change experiment"},
    ],
    "agency": [
        {"title": "I Audited 50 Local Business Sites — 47 Missed This One Fix", "views": 208000, "baseline_views": 26000, "competition": 37, "hook_angle": "Volume audit revelation"},
        {"title": "How a 30-Second Rebuilt Preview Closes $2,500 Web Retainers", "views": 151000, "baseline_views": 23000, "competition": 32, "hook_angle": "Show-don't-pitch outreach"},
        {"title": "Why Templates Fail: 4 Distinct Layouts That Double Lead Forms", "views": 103000, "baseline_views": 18000, "competition": 28, "hook_angle": "Interactive visual comparison"},
        {"title": "Turning Missed Website Calls Into Booked Revenue Automatically", "views": 74500, "baseline_views": 16500, "competition": 30, "hook_angle": "ROI calculator walkthrough"},
    ],
    "ai_tools": [
        {"title": "Zero-API-Bill Video Pipeline: Browser Canvas vs Local GPU", "views": 176000, "baseline_views": 21000, "competition": 35, "hook_angle": "Hybrid cost architecture"},
        {"title": "I Tested 12 YouTube Hook Formulas — Only 3 Beat 65% Hold", "views": 139000, "baseline_views": 22500, "competition": 44, "hook_angle": "Data-backed retention study"},
        {"title": "How to Turn 1 Flagship Video Into 3 High-Retention Shorts", "views": 94000, "baseline_views": 17000, "competition": 39, "hook_angle": "Repurposing system"},
        {"title": "Tracking Actual USD Software Revenue Per 1,000 Video Views", "views": 66800, "baseline_views": 14000, "competition": 22, "hook_angle": "Revenue-per-view playbook"},
    ],
    "devtools": [
        {"title": "One FastAPI Service Running 4 Products at $0/mo Idle Cost", "views": 148000, "baseline_views": 19500, "competition": 33, "hook_angle": "Lean systems engineering"},
        {"title": "Offline Ed25519 License Keys Without Auth Lock-In", "views": 91000, "baseline_views": 16000, "competition": 21, "hook_angle": "Cryptographic simplicity"},
        {"title": "Building Interactive Dark/Light Design Systems Without Bloat", "views": 83000, "baseline_views": 15200, "competition": 36, "hook_angle": "Craft vs generic templates"},
    ],
    "creator": [
        {"title": "Why Your First 5 Seconds Kill 60% of Viewers (Visual Fix)", "views": 215000, "baseline_views": 29000, "competition": 48, "hook_angle": "Pattern-interrupt breakdown"},
        {"title": "168px Thumbnail Test: The Reason Mobile Clicks Disappear", "views": 128000, "baseline_views": 20000, "competition": 27, "hook_angle": "Mobile feed simulation"},
        {"title": "Audio at -14 LUFS: The Quiet Upgrade Pros Never Skip", "views": 71500, "baseline_views": 15000, "competition": 24, "hook_angle": "Production craft gap"},
    ],
}


def grade_title(title: str, niche: str = "saas") -> dict[str, Any]:
    """Score a video title for CTR potential (0-100) and generate 3 upgraded rewrites."""
    clean = " ".join((title or "").strip().split())
    if not clean:
        return {
            "title": "",
            "score": 0,
            "grade": "D",
            "char_count": 0,
            "word_count": 0,
            "factors": [{"name": "Empty title", "delta": 0, "note": "Enter a title to grade."}],
            "rewrites": [],
        }

    score = 52
    factors: list[dict[str, Any]] = []
    clen = len(clean)
    words = clean.split()
    lower = clean.lower()

    if 38 <= clen <= 58:
        score += 14
        factors.append({"name": "Mobile-safe length", "delta": 14, "note": f"{clen} chars fits cleanly before feed truncation."})
    elif 26 <= clen <= 68:
        score += 6
        factors.append({"name": "Acceptable length", "delta": 6, "note": f"{clen} chars (38-58 chars is optimal)."})
    else:
        score -= 10
        factors.append({"name": "Length drag", "delta": -10, "note": f"{clen} chars risks mobile truncation or low specificity."})

    if re.search(r"\d", clean):
        score += 12
        factors.append({"name": "Numeric anchor", "delta": 12, "note": "Concrete numbers boost perceived proof and scan speed."})
    else:
        factors.append({"name": "Missing number", "delta": 0, "note": "Add a timeframe, USD figure, or count (e.g. 30s, $297, 3)."})

    hits = [w for w in POWER_WORDS if re.search(rf"\b{re.escape(w)}\b", lower)]
    if hits:
        bonus = min(14, 7 * len(hits))
        score += bonus
        factors.append({"name": "Contrast / proof words", "delta": bonus, "note": f"Strong hooks detected: {', '.join(hits[:3])}."})

    if any(tok in clean for tok in ("?", ":", "—", "vs", "vs.")):
        score += 7
        factors.append({"name": "Open-loop structure", "delta": 7, "note": "Contrast separator creates curiosity without clickbait."})

    if clean.isupper() and clen > 10:
        score -= 15
        factors.append({"name": "All-caps fatigue", "delta": -15, "note": "All-caps reduces editorial trust on technical audiences."})

    bait = [p for p in CLICKBAIT_PENALTIES if p in lower]
    if bait:
        score -= 16
        factors.append({"name": "Clickbait penalty", "delta": -16, "note": f"Avoid low-trust phrase: '{bait[0]}'."})

    final = max(12, min(98, score))
    grade = "S" if final >= 88 else "A" if final >= 78 else "B" if final >= 65 else "C" if final >= 50 else "D"

    core_topic = re.sub(r"^(how to|why|the|my|i)\s+", "", clean, flags=re.IGNORECASE).strip(" .!?")
    short_topic = " ".join(core_topic.split()[:5]).rstrip(",;:")
    niche_label = niche.replace("_", " ").upper()

    rewrites = [
        f"I Tested {short_topic} — Exact Proof",
        f"Why Most {niche_label} Setups Miss {short_topic}",
        f"{short_topic}: 3 Fixes That Doubled Results",
    ]
    return {
        "title": clean,
        "score": final,
        "grade": grade,
        "char_count": clen,
        "word_count": len(words),
        "factors": factors,
        "rewrites": rewrites,
    }


def _opportunity_label(multiplier: float, competition: int) -> str:
    if multiplier >= 4.0 and competition <= 40:
        return "BREAKOUT"
    if multiplier >= 2.5 and competition <= 50:
        return "STRONG"
    return "MODERATE"


async def _fetch_youtube_rss(channel_id: str) -> list[dict[str, Any]]:
    cid = channel_id.strip()
    if not re.match(r"^UC[A-Za-z0-9_-]{18,30}$", cid):
        return []
    url = f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}"
    try:
        async with httpx.AsyncClient(timeout=4.0, follow_redirects=True) as client:
            resp = await client.get(url)
            if resp.status_code != 200:
                return []
        root = ET.fromstring(resp.text)
        ns = {"atom": "http://www.w3.org/2005/Atom", "media": "http://search.yahoo.com/mrss/", "yt": "http://www.youtube.com/xml/schemas/2015"}
        entries = root.findall("atom:entry", ns)
        rows: list[dict[str, Any]] = []
        raw_views: list[int] = []
        for entry in entries[:10]:
            stat = entry.find(".//media:statistics", ns)
            v = int(stat.attrib.get("views", "0")) if stat is not None else 0
            raw_views.append(v)
        positive = [v for v in raw_views if v > 0]
        median_views = sorted(positive)[len(positive) // 2] if positive else 1000
        for idx, entry in enumerate(entries[:8]):
            title_el = entry.find("atom:title", ns)
            vid_el = entry.find("yt:videoId", ns)
            pub_el = entry.find("atom:published", ns)
            title = (title_el.text or "Untitled").strip() if title_el is not None else "Untitled"
            views = raw_views[idx]
            mult = round(views / max(median_views, 1), 2) if views > 0 else 1.0
            vid = (vid_el.text or "") if vid_el is not None else ""
            rows.append({
                "title": title,
                "url": f"https://www.youtube.com/watch?v={vid}" if vid else "",
                "views": views,
                "baseline_views": median_views,
                "outlier_multiplier": mult,
                "competition_index": 36,
                "hook_angle": "Recent channel RSS video",
                "published_at": (pub_el.text or "")[:10] if pub_el is not None else "",
                "source": "live_rss",
            })
        return rows
    except Exception:
        return []


async def _fetch_hn_signals(query: str, limit: int = 4) -> list[dict[str, Any]]:
    try:
        async with httpx.AsyncClient(timeout=3.5) as client:
            resp = await client.get(
                "https://hn.algolia.com/api/v1/search",
                params={"query": query, "tags": "story", "hitsPerPage": limit},
            )
            if resp.status_code != 200:
                return []
        hits = resp.json().get("hits") or []
        out: list[dict[str, Any]] = []
        for h in hits:
            title = str(h.get("title") or "").strip()
            pts = int(h.get("points") or 0)
            cmts = int(h.get("num_comments") or 0)
            if not title or pts < 15:
                continue
            mult = round(max(1.4, min(14.0, (pts + cmts * 1.5) / 60.0)), 2)
            out.append({
                "title": title,
                "url": str(h.get("url") or f"https://news.ycombinator.com/item?id={h.get('objectID','')}"),
                "views": pts * 120,
                "baseline_views": 12000,
                "outlier_multiplier": mult,
                "competition_index": max(18, min(65, 55 - min(30, cmts // 6))),
                "hook_angle": f"Live HN breakout ({pts} pts, {cmts} comments)",
                "published_at": str(h.get("created_at") or "")[:10],
                "source": "live_hn",
            })
        return out
    except Exception:
        return []


async def scan_outliers(
    niche: str = "saas",
    query: str = "",
    channel_ids: list[str] | None = None,
    limit: int = 10,
) -> dict[str, Any]:
    """Scan live public RSS/HN trend signals + deterministic niche benchmarks for outlier video angles."""
    key = (niche or "saas").lower().strip().replace(" ", "_")
    if key not in NICHE_BENCHMARKS:
        key = "saas"

    items: list[dict[str, Any]] = []
    sources_used: set[str] = set()

    for cid in (channel_ids or [])[:3]:
        rss_rows = await _fetch_youtube_rss(cid)
        if rss_rows:
            items.extend(rss_rows)
            sources_used.add("live_rss")

    search_term = query.strip() or {
        "saas": "open source saas",
        "crypto": "crypto backtest liquidity",
        "agency": "website audit conversion",
        "ai_tools": "video automation youtube",
        "devtools": "fastapi self hosted",
        "creator": "youtube retention thumbnail",
    }.get(key, "saas")

    hn_rows = await _fetch_hn_signals(search_term, limit=4)
    if hn_rows:
        items.extend(hn_rows)
        sources_used.add("live_hn")

    for b in NICHE_BENCHMARKS[key]:
        mult = round(b["views"] / max(b["baseline_views"], 1), 2)
        items.append({
            "title": b["title"],
            "url": "",
            "views": b["views"],
            "baseline_views": b["baseline_views"],
            "outlier_multiplier": mult,
            "competition_index": b["competition"],
            "hook_angle": b["hook_angle"],
            "published_at": "benchmark",
            "source": "benchmark_index",
        })
        sources_used.add("benchmark_index")

    enriched: list[dict[str, Any]] = []
    for row in items:
        graded = grade_title(row["title"], key)
        comp = int(row.get("competition_index", 35))
        mult = float(row.get("outlier_multiplier", 1.0))
        opp_score = int(max(15, min(99, mult * 14 + (100 - comp) * 0.42 + graded["score"] * 0.2)))
        enriched.append({
            **row,
            "niche": key,
            "title_ctr_score": graded["score"],
            "title_grade": graded["grade"],
            "opportunity_score": opp_score,
            "opportunity_tier": _opportunity_label(mult, comp),
            "recommended_format": "16:9 Flagship + 3x 9:16 Shorts",
        })

    enriched.sort(key=lambda r: (r["opportunity_score"], r["outlier_multiplier"]), reverse=True)
    return {
        "niche": key,
        "query": search_term,
        "sources": sorted(sources_used),
        "total": len(enriched[:limit]),
        "outliers": enriched[:limit],
        "niches_available": list(NICHE_BENCHMARKS.keys()),
    }
