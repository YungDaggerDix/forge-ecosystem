"""S2.5 Caption & Cut Engine — word timing, .srt/.ass kinetic karaoke export & 16:9 to 9:16 Shorts slicer."""

from __future__ import annotations

import re
from typing import Any


def _weight(word: str) -> float:
    clean = re.sub(r"[^A-Za-z0-9]", "", word)
    pause = 1.6 if word.endswith((".", "!", "?")) else 0.7 if word.endswith((",", ":", ";", "—")) else 0.0
    return max(1.0, len(clean) * 0.35 + 0.8 + pause)


def _fmt_srt_time(seconds: float) -> str:
    ms = max(0, int(round(seconds * 1000)))
    hh, rem = divmod(ms, 3_600_000)
    mm, rem = divmod(rem, 60_000)
    ss, milli = divmod(rem, 1000)
    return f"{hh:02d}:{mm:02d}:{ss:02d},{milli:03d}"


def _fmt_ass_time(seconds: float) -> str:
    cs = max(0, int(round(seconds * 100)))
    hh, rem = divmod(cs, 360_000)
    mm, rem = divmod(rem, 6_000)
    ss, cent = divmod(rem, 100)
    return f"{hh:d}:{mm:02d}:{ss:02d}.{cent:02d}"


def align_words(scenes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Produce deterministic word-level timestamps spanning every scene."""
    out: list[dict[str, Any]] = []
    for sc in scenes:
        words = (str(sc.get("narration") or "")).split()
        if not words:
            continue
        start = float(sc.get("start_sec", 0.0))
        dur = max(0.5, float(sc.get("duration_sec", 4.0)))
        weights = [_weight(w) for w in words]
        total_w = sum(weights) or 1.0
        cur = start
        for w, wt in zip(words, weights):
            span = dur * (wt / total_w)
            out.append({
                "word": w,
                "start_sec": round(cur, 3),
                "end_sec": round(cur + span, 3),
                "scene_id": sc.get("id", ""),
            })
            cur += span
    return out


def export_srt(scenes: list[dict[str, Any]], words_per_cue: int = 5) -> str:
    """Export standards-compliant SubRip (.srt) captions."""
    words = align_words(scenes)
    if not words:
        return ""
    step = max(2, min(10, words_per_cue))
    blocks: list[str] = []
    cue_idx = 1
    for i in range(0, len(words), step):
        chunk = words[i : i + step]
        text = " ".join(c["word"] for c in chunk)
        blocks.append(f"{cue_idx}\n{_fmt_srt_time(chunk[0]['start_sec'])} --> {_fmt_srt_time(chunk[-1]['end_sec'])}\n{text}")
        cue_idx += 1
    return "\n\n".join(blocks) + "\n"


def export_ass(scenes: list[dict[str, Any]], aspect: str = "16:9", words_per_cue: int = 5) -> str:
    """Export styled Advanced SubStation Alpha (.ass) kinetic karaoke subtitles (amber active highlight)."""
    is_vert = aspect == "9:16"
    res_x, res_y = (720, 1280) if is_vert else (1280, 720)
    font_size = 54 if is_vert else 44
    margin_v = 240 if is_vert else 56

    # ASS color format is &HAABBGGRR& (amber #F59E0B -> 0B9EF5)
    header = (
        "[Script Info]\n"
        "ScriptType: v4.00+\n"
        f"PlayResX: {res_x}\n"
        f"PlayResY: {res_y}\n"
        "WrapStyle: 2\n"
        "ScaledBorderAndShadow: yes\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: FrameKinetic,Inter,{font_size},&H000B9EF5,&H00F9F5F1,&H000F0A09,&H80090A0F,"
        f"-1,0,0,0,100,100,0,0,1,3,1,2,48,48,{margin_v},1\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    words = align_words(scenes)
    step = max(2, min(8, words_per_cue))
    events: list[str] = []
    for i in range(0, len(words), step):
        chunk = words[i : i + step]
        karaoke_parts: list[str] = []
        for w in chunk:
            dur_cs = max(8, int(round((w["end_sec"] - w["start_sec"]) * 100)))
            safe_w = w["word"].replace("{", "").replace("}", "")
            karaoke_parts.append(f"{{\\kf{dur_cs}}}{safe_w}")
        line = " ".join(karaoke_parts)
        events.append(f"Dialogue: 0,{_fmt_ass_time(chunk[0]['start_sec'])},{_fmt_ass_time(chunk[-1]['end_sec'])},FrameKinetic,,0,0,0,,{line}")
    return header + "\n".join(events) + "\n"


def slice_shorts_cuts(project: dict[str, Any]) -> list[dict[str, Any]]:
    """Slice top 3 standalone 9:16 Shorts/Reels highlight clips with hook score and safe zones."""
    scenes = project.get("scenes") or []
    if not scenes:
        return []

    total = float(project.get("total_duration_sec") or scenes[-1].get("end_sec", 45.0))
    n = len(scenes)
    windows: list[tuple[str, int, int, int, int]] = []
    # Build up to 3 varied windows: Hook+Proof, Core Value Peak, Payoff+CTA
    if n >= 2:
        windows.append(("Cut 1 — Pattern Interrupt Hook", 0, min(n - 1, 1), 92, 86))
    if n >= 4:
        mid = max(1, n // 2 - 1)
        windows.append(("Cut 2 — Core Proof Breakdown", mid, min(n - 1, mid + 2), 84, 91))
    if n >= 3:
        windows.append(("Cut 3 — Savings & CTA Closer", max(0, n - 2), n - 1, 80, 93))
    if not windows:
        windows.append(("Cut 1 — Full Vertical Clip", 0, n - 1, 88, 88))

    cuts: list[dict[str, Any]] = []
    for idx, (label, s_i, e_i, hook_s, cta_s) in enumerate(windows[:3]):
        slice_scenes = scenes[s_i : e_i + 1]
        start_s = round(float(slice_scenes[0].get("start_sec", 0.0)), 1)
        end_s = round(min(total, float(slice_scenes[-1].get("end_sec", start_s + 20.0))), 1)
        dur = round(max(1.0, end_s - start_s), 1)
        clarity = 88 if dur <= 45 else 80
        comp = int(round(hook_s * 0.45 + clarity * 0.30 + cta_s * 0.25))
        raw_hook = str(slice_scenes[0].get("narration") or "").strip()
        hook_line = raw_hook if len(raw_hook) <= 95 else raw_hook[:95].rsplit(" ", 1)[0].rstrip(" ,;:") + "…"
        cuts.append({
            "id": f"short_{idx + 1}",
            "title": label,
            "start_sec": start_s,
            "end_sec": end_s,
            "duration_sec": dur,
            "aspect": "9:16",
            "scene_labels": [str(s.get("label", "")) for s in slice_scenes],
            "opening_line": hook_line,
            "hook_score": hook_s,
            "standalone_clarity": clarity,
            "cta_fit": cta_s,
            "composite_score": comp,
            "crop_box": {"x": 438, "y": 0, "w": 405, "h": 720, "source": "1280x720 -> center 9:16"},
            "safe_zone_px": {"top": 120, "bottom": 250, "right": 96, "left": 48},
        })

    cuts.sort(key=lambda c: c["composite_score"], reverse=True)
    return cuts
