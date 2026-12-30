"""S2.8 Channel Analytics & Publish Pack — keyless YouTube oEmbed/RSS inspector, retention diagnostics & SEO pack."""

from __future__ import annotations

import os
import re
from typing import Any

import httpx


def _fmt_mmss(sec: float) -> str:
    s = max(0, int(round(sec)))
    mm, ss = divmod(s, 60)
    return f"{mm:02d}:{ss:02d}"


def _extract_video_id(raw: str) -> str:
    m = re.search(r"(?:v=|youtu\.be/|shorts/)([A-Za-z0-9_-]{11})", raw or "")
    return m.group(1) if m else ""


def _extract_channel_id(raw: str) -> str:
    m = re.search(r"(UC[A-Za-z0-9_-]{18,30})", raw or "")
    return m.group(1) if m else ""


async def analyze_channel_or_video(
    url_or_handle: str,
    retention_points: list[float] | None = None,
    niche: str = "saas",
) -> dict[str, Any]:
    """Inspect a YouTube video/channel (keyless oEmbed/optional API) and diagnose retention curve health."""
    target = (url_or_handle or "").strip()
    meta: dict[str, Any] = {
        "input": target,
        "title": "",
        "author_name": "",
        "source": "benchmark_diagnostics",
    }

    vid = _extract_video_id(target)
    if vid:
        try:
            async with httpx.AsyncClient(timeout=4.0) as client:
                r = await client.get(
                    "https://www.youtube.com/oembed",
                    params={"url": f"https://www.youtube.com/watch?v={vid}", "format": "json"},
                )
                if r.status_code == 200:
                    data = r.json()
                    meta["title"] = str(data.get("title") or "")
                    meta["author_name"] = str(data.get("author_name") or "")
                    meta["thumbnail_url"] = str(data.get("thumbnail_url") or "")
                    meta["source"] = "live_oembed"
        except Exception:
            pass

    yt_key = os.getenv("YOUTUBE_API_KEY", "").strip()
    if yt_key and vid:
        try:
            async with httpx.AsyncClient(timeout=4.0) as client:
                r = await client.get(
                    "https://www.googleapis.com/youtube/v3/videos",
                    params={"part": "statistics,snippet", "id": vid, "key": yt_key},
                )
                if r.status_code == 200:
                    items = r.json().get("items") or []
                    if items:
                        stats = items[0].get("statistics") or {}
                        meta["views"] = int(stats.get("viewCount") or 0)
                        meta["likes"] = int(stats.get("likeCount") or 0)
                        meta["comments"] = int(stats.get("commentCount") or 0)
                        meta["source"] = "youtube_data_api_v3"
        except Exception:
            pass
    elif not vid:
        cid = _extract_channel_id(target)
        if cid:
            meta["channel_id"] = cid
            meta["rss_url"] = f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}"
            meta["source"] = "channel_rss_ready"

    bench = [100.0, 86.0, 76.0, 66.0, 59.0, 53.0, 47.0, 42.0, 36.0]
    stops = [0, 5, 15, 30, 45, 60, 75, 90, 100]
    if retention_points and len(retention_points) >= 3:
        pts = [max(0.0, min(100.0, float(x))) for x in retention_points]
        curve = []
        for idx, pct in enumerate(stops):
            src_i = min(len(pts) - 1, int(round(idx / (len(stops) - 1) * (len(pts) - 1))))
            curve.append({
                "pct_time": pct,
                "sec": round(pct * 0.9, 1),
                "projected_pct": round(pts[src_i], 1),
                "niche_top10_pct": bench[idx],
                "label": f"{pct}%",
            })
    else:
        default_vals = [100.0, 83.0, 72.0, 64.0, 55.0, 49.0, 44.0, 38.0, 31.0]
        curve = [
            {
                "pct_time": pct,
                "sec": round(pct * 0.9, 1),
                "projected_pct": default_vals[i],
                "niche_top10_pct": bench[i],
                "label": f"{pct}%",
            }
            for i, pct in enumerate(stops)
        ]

    hook_30 = curve[3]["projected_pct"]
    mid_val = curve[5]["projected_pct"]
    end_val = curve[-1]["projected_pct"]
    slope = round(mid_val - hook_30, 1)

    fixes: list[dict[str, str]] = []
    if hook_30 < 66.0:
        fixes.append({
            "window": "0:00 - 0:30",
            "severity": "high",
            "issue": f"Hook hold ({hook_30}%) trails the {niche} top-10% benchmark (66%).",
            "fix": "Lead with the live metric card in frame 1 and cut intro greetings before second 3.",
        })
    else:
        fixes.append({
            "window": "0:00 - 0:30",
            "severity": "ok",
            "issue": f"Hook hold ({hook_30}%) clears the {niche} top-10% bar.",
            "fix": "Test Variant B hook for thumbnail-to-opening visual alignment.",
        })

    if slope < -16.0:
        fixes.append({
            "window": "30% - 60%",
            "severity": "medium",
            "issue": f"Mid-roll drop ({slope}%) suggests visual stagnation or repeated points.",
            "fix": "Inject a pattern-interrupt screen crop or animated comparison card every 12 seconds.",
        })

    if end_val < 33.0:
        fixes.append({
            "window": "85% - 100%",
            "severity": "medium",
            "issue": f"End retention ({end_val}%) drops before the final offer.",
            "fix": "Move the tracked Foundry link mention inside the payoff beat before saying 'wrapping up'.",
        })

    health_score = int(max(25, min(98, round(hook_30 * 0.55 + mid_val * 0.55 + end_val * 0.45 - 8))))
    return {
        "metadata": meta,
        "niche": niche,
        "health_score": health_score,
        "hook_hold_30s": hook_30,
        "mid_roll_slope": slope,
        "end_cta_retention": end_val,
        "curve": curve,
        "diagnostics": fixes,
        "api_mode": "youtube_data_api_v3" if yt_key else "keyless_oembed_rss",
    }


def build_publish_pack(project: dict[str, Any], tracking_url: str = "") -> dict[str, Any]:
    """Generate a ready-to-publish YouTube SEO description, chapters, <500 char tags, and social promo."""
    title = str(project.get("title") or "Frame Studio Video")
    name = str(project.get("product_name") or "Foundry Tool")
    niche = str(project.get("niche") or "saas").replace("_", " ")
    scenes = project.get("scenes") or []
    link = tracking_url.strip() or "https://forgelaunch-site-547694679981.europe-west2.run.app"

    chapters = []
    for sc in scenes:
        ts = _fmt_mmss(float(sc.get("start_sec", 0.0)))
        chapters.append(f"{ts} {sc.get('label', 'Scene')}")
    if chapters and not chapters[0].startswith("00:00"):
        chapters[0] = f"00:00 {scenes[0].get('label', 'Intro')}"

    description = (
        f"Test {name} free (USD open-core tier): {link}\n\n"
        f"{project.get('topic', title)}\n\n"
        "Chapters:\n"
        + "\n".join(chapters)
        + "\n\n"
        "Built with zero bloat and transparent USD pricing. Leave a comment with the workflow you want tested next."
    )

    raw_tags = [
        name.lower(),
        niche,
        "open core software",
        "workflow automation",
        "live teardown",
        "saas alternative",
        "youtube retention",
        "product walkthrough",
        "creator workflow",
        "frame studio",
        "foundry catalog",
        "conversion proof",
    ]
    tags: list[str] = []
    char_len = 0
    for t in raw_tags:
        add = len(t) + (2 if tags else 0)
        if char_len + add <= 470:
            tags.append(t)
            char_len += add

    return {
        "project_id": project.get("id"),
        "title_options": [
            title[:68],
            f"I Tested {name} Live — Exact Numbers (Zero Fluff)"[:68],
            f"Why {niche.title()} Builders Switch to {name} in 2026"[:68],
        ],
        "description": description,
        "chapters": chapters,
        "tags": tags,
        "tags_csv": ", ".join(tags),
        "tags_char_count": char_len,
        "pinned_comment": f"Try {name} open-core free here (tracked link): {link} — What bottleneck should I break down next?",
        "social_post": f"Just shipped a live teardown on {name}: exact proof metrics, retention breakdown, and how to run it free -> {link}",
    }
