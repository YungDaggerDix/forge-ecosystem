"""S2.3 Shotlist & Credit Planner — scene source tiering and Google Flow / Gemini Omni / ComfyUI prompt compiler."""

from __future__ import annotations

from typing import Any

CREDIT_COST_BY_TIER: dict[str, int] = {
    "canvas_motion": 0,
    "screen_capture": 0,
    "local_gpu": 0,
    "generative_clip": 4,
}


def build_shotlist(project: dict[str, Any]) -> dict[str, Any]:
    """Generate scene-by-scene shotlist with copy-ready prompts and credit-savings accounting."""
    scenes = project.get("scenes") or []
    shots: list[dict[str, Any]] = []
    total_credits = 0
    saved_credits = 0

    for sc in scenes:
        vtype = str(sc.get("visual_type") or "canvas_motion")
        cost = CREDIT_COST_BY_TIER.get(vtype, 0)
        total_credits += cost
        if vtype in ("canvas_motion", "screen_capture", "local_gpu"):
            saved_credits += 4

        base_prompt = str(sc.get("visual_prompt") or f"Dark studio visual for {sc.get('label', 'scene')}")
        aspect_label = "9:16 vertical" if project.get("format_mode") == "9:16" else "16:9 widescreen"
        dur = float(sc.get("duration_sec", 6.0))

        shots.append({
            "scene_id": sc.get("id"),
            "scene_index": sc.get("index"),
            "label": sc.get("label"),
            "duration_sec": dur,
            "source_tier": vtype,
            "credits_cost": cost,
            "canvas_alternative_available": vtype == "generative_clip",
            "tip": (
                "Switch to Canvas Motion to save 4 generative credits ($1.00 value)."
                if vtype == "generative_clip"
                else "Zero-credit render — exports directly inside Studio Stage."
            ),
            "prompts": {
                "google_flow": f"{base_prompt}. Aspect {aspect_label}. Smooth dolly push, natural film grain, 24fps, zero watermarks.",
                "gemini_omni": f"Create a {int(min(10, max(4, round(dur))))}s {aspect_label} b-roll clip: {base_prompt}. Cohesive obsidian and warm amber palette.",
                "comfyui": f"cinematic {aspect_label}, {base_prompt}, sharp geometric framing, matte dark lighting, subtle specular rim, negative: blurry, garbled text, neon purple glow",
            },
        })

    return {
        "project_id": project.get("id"),
        "project_title": project.get("title"),
        "shot_count": len(shots),
        "total_credits_estimated": total_credits,
        "credits_saved_by_canvas": saved_credits,
        "estimated_usd_saved": round(saved_credits * 0.25, 2),
        "shots": shots,
    }
