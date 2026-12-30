"""S2.6 Thumbnail Lab — 3-concept generator, WCAG 2.1 contrast math & 168px mobile feed legibility grader."""

from __future__ import annotations

from typing import Any


def _hex_to_rgb(hx: str) -> tuple[int, int, int]:
    clean = (hx or "").strip().lstrip("#")
    if len(clean) == 3:
        clean = "".join(c * 2 for c in clean)
    if len(clean) != 6:
        return (15, 23, 42)
    try:
        return (int(clean[0:2], 16), int(clean[2:4], 16), int(clean[4:6], 16))
    except ValueError:
        return (15, 23, 42)


def _luminance(hx: str) -> float:
    r, g, b = [c / 255.0 for c in _hex_to_rgb(hx)]

    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast_ratio(hex_a: str, hex_b: str) -> float:
    """Compute exact WCAG 2.1 contrast ratio between two hex colors."""
    la, lb = _luminance(hex_a), _luminance(hex_b)
    hi, lo = max(la, lb), min(la, lb)
    return round((hi + 0.05) / (lo + 0.05), 2)


def grade_thumbnail(
    *,
    headline: str,
    subtext: str = "",
    metric_badge: str = "",
    bg_hex: str = "#090a0f",
    fg_hex: str = "#f1f5f9",
    accent_hex: str = "#f59e0b",
    layout: str = "split_proof",
) -> dict[str, Any]:
    """Grade thumbnail design discipline for mobile 168px legibility, contrast, and low clutter."""
    words = [w for w in (headline or "").strip().split() if w]
    wcount = len(words)
    fg_cr = contrast_ratio(bg_hex, fg_hex)
    ac_cr = contrast_ratio(bg_hex, accent_hex)

    score = 60
    tips: list[str] = []

    if 1 <= wcount <= 3:
        score += 18
    elif wcount == 4:
        score += 12
    elif wcount == 5:
        score += 2
        tips.append("Trim headline to 3-4 words for instant 168px mobile recognition.")
    else:
        score -= 14
        tips.append("Too many headline words; mobile feeds bury >4 words in clutter.")

    if fg_cr >= 10.0:
        score += 14
    elif fg_cr >= 7.0:
        score += 10
    elif fg_cr >= 4.5:
        score += 3
        tips.append("Increase headline/background contrast above 7:1 for small thumbnails.")
    else:
        score -= 18
        tips.append(f"Low contrast ({fg_cr}:1). Pair dark obsidian with alabaster/amber or vice versa.")

    if ac_cr >= 4.5:
        score += 6
    else:
        tips.append(f"Accent badge contrast is weak ({ac_cr}:1).")

    if metric_badge.strip() and len(metric_badge.strip()) <= 10:
        score += 5
    elif len(metric_badge.strip()) > 12:
        score -= 4
        tips.append("Shorten metric badge (e.g. '$0/MO', '+0.54R', '4.8X').")

    if len(subtext.split()) > 6:
        score -= 6
        tips.append("Keep optional subtext under 6 words or drop it entirely.")

    final = max(15, min(99, score))
    grade = "S" if final >= 90 else "A" if final >= 80 else "B" if final >= 68 else "C" if final >= 52 else "D"
    mobile_legibility = "HIGH" if (wcount <= 4 and fg_cr >= 7.0) else "MEDIUM" if fg_cr >= 4.5 else "LOW"

    if not tips:
        tips.append("Strong focal hierarchy — passes 168px mobile feed clarity check.")

    return {
        "score": final,
        "grade": grade,
        "word_count": wcount,
        "contrast_fg_bg": fg_cr,
        "contrast_accent_bg": ac_cr,
        "mobile_legibility": mobile_legibility,
        "clutter_level": "LOW" if wcount <= 4 and len(subtext.split()) <= 4 else "MODERATE",
        "layout": layout,
        "tips": tips,
    }


def generate_thumbnail_concepts(project: dict[str, Any]) -> list[dict[str, Any]]:
    """Generate 3 differentiated high-CTR thumbnail concepts for any Frame project."""
    scenes = project.get("scenes") or []
    first_metric = (scenes[0].get("on_screen_metric") if scenes else None) or {"value": "$0/mo", "label": "OPEN CORE"}
    raw_name = str(project.get("product_name") or "FRAME").strip().split()[0]
    name = raw_name.upper()[:18]
    val = str(first_metric.get("value") or "3X")[:10]

    raw = [
        {
            "id": "split_proof",
            "name": "Split Proof",
            "layout": "split_proof",
            "headline": f"STOP PAYING",
            "subtext": f"{name} vs legacy",
            "metric_badge": val,
            "bg_hex": "#090a0f",
            "fg_hex": "#f1f5f9",
            "accent_hex": "#f59e0b",
        },
        {
            "id": "metric_shock",
            "name": "Metric Focus",
            "layout": "metric_shock",
            "headline": f"{val} PROOF",
            "subtext": "Live 60s test",
            "metric_badge": name,
            "bg_hex": "#0d141c",
            "fg_hex": "#f8fafc",
            "accent_hex": "#10b981",
        },
        {
            "id": "dark_editorial",
            "name": "Warm Editorial",
            "layout": "dark_editorial",
            "headline": "EXACT REALITY",
            "subtext": "Zero bloat stack",
            "metric_badge": val,
            "bg_hex": "#f5f4f0",
            "fg_hex": "#0f172a",
            "accent_hex": "#b45309",
        },
    ]
    out: list[dict[str, Any]] = []
    for c in raw:
        g = grade_thumbnail(
            headline=c["headline"],
            subtext=c["subtext"],
            metric_badge=c["metric_badge"],
            bg_hex=c["bg_hex"],
            fg_hex=c["fg_hex"],
            accent_hex=c["accent_hex"],
            layout=c["layout"],
        )
        out.append({**c, "grade": g})
    return out
