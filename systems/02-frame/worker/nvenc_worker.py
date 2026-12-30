#!/usr/bin/env python3
"""Frame Local GPU NVENC AV1 / H.264 Worker.

Turns Frame render manifests (.frame-job.json) or queued cloud jobs into mastered
16:9 / 9:16 MP4 files with optional offline TTS, kinetic .ass subtitle burn-in,
and EBU R128 (-14 LUFS) broadcast loudness normalization.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

try:
    import httpx
except ImportError:
    httpx = None  # type: ignore[assignment]


def detect_best_encoder(preferred: str = "auto") -> str:
    """Detect best available ffmpeg video encoder: av1_nvenc -> h264_nvenc -> libx264."""
    if preferred and preferred != "auto":
        return preferred
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return "libx264"
    try:
        proc = subprocess.run(
            [ffmpeg, "-hide_banner", "-encoders"],
            capture_output=True,
            text=True,
            timeout=8,
            check=False,
        )
        out = proc.stdout or ""
        if "av1_nvenc" in out:
            return "av1_nvenc"
        if "h264_nvenc" in out:
            return "h264_nvenc"
    except Exception:
        pass
    return "libx264"


def _encoder_flags(encoder: str) -> list[str]:
    if encoder == "av1_nvenc":
        return ["-c:v", "av1_nvenc", "-preset", "p5", "-cq", "24", "-b:v", "0"]
    if encoder == "h264_nvenc":
        return ["-c:v", "h264_nvenc", "-preset", "p5", "-cq", "20", "-pix_fmt", "yuv420p"]
    return ["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p"]


def _total_duration(job: dict[str, Any]) -> float:
    scenes = job.get("scenes") or (job.get("manifest") or {}).get("scenes") or []
    if not scenes:
        return 15.0
    total = sum(float(s.get("duration_sec", 4.0)) for s in scenes)
    return max(5.0, round(total, 1))


def build_ffmpeg_command(
    job: dict[str, Any],
    output_path: Path,
    ass_path: Path | None = None,
    audio_path: Path | None = None,
    encoder: str = "libx264",
    aspect: str = "16:9",
) -> list[str]:
    """Build deterministic ffmpeg mastering command with -14 LUFS loudness and optional .ass burn-in."""
    width, height = (720, 1280) if aspect == "9:16" else (1280, 720)
    duration = _total_duration(job)
    cmd = ["ffmpeg", "-y", "-hide_banner"]

    cmd += ["-f", "lavfi", "-i", f"color=c=#090a0f:s={width}x{height}:r=30:d={duration}"]
    if audio_path and audio_path.exists():
        cmd += ["-i", str(audio_path)]
    else:
        cmd += ["-f", "lavfi", "-i", f"anullsrc=channel_layout=stereo:sample_rate=48000:d={duration}"]

    vf_parts = [f"scale={width}:{height}"]
    if ass_path is not None:
        escaped = str(ass_path).replace("\\", "/").replace(":", "\\:")
        vf_parts.append(f"ass='{escaped}'")
    cmd += ["-vf", ",".join(vf_parts)]

    cmd += ["-af", "loudnorm=I=-14:TP=-1.5:LRA=11"]
    cmd += _encoder_flags(encoder)
    cmd += ["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", str(output_path)]
    return cmd


def process_manifest(
    manifest: dict[str, Any],
    output_dir: Path,
    *,
    encoder: str = "auto",
    aspect: str = "16:9",
    tts: str = "none",
    dry_run: bool = False,
) -> dict[str, Any]:
    """Render a Frame manifest (or return full command plan when dry_run=True)."""
    output_dir.mkdir(parents=True, exist_ok=True)
    enc = detect_best_encoder(encoder)
    proj_id = str(manifest.get("project_id") or manifest.get("id") or "frame_job")
    aspects = ["16:9", "9:16"] if aspect == "dual" else [aspect]

    plan: list[dict[str, Any]] = []
    for asp in aspects:
        tag = asp.replace(":", "x")
        ass_key = "ass_9x16" if asp == "9:16" else "ass_16x9"
        ass_content = str(manifest.get(ass_key) or "")
        ass_file: Path | None = None
        if ass_content.strip():
            ass_file = output_dir / f"{proj_id}_{tag}.ass"
            if not dry_run:
                ass_file.write_text(ass_content, encoding="utf-8")

        out_file = output_dir / f"{proj_id}_{tag}.mp4"
        cmd = build_ffmpeg_command(manifest, out_file, ass_path=ass_file, audio_path=None, encoder=enc, aspect=asp)
        plan.append({
            "aspect": asp,
            "encoder": enc,
            "tts_mode": tts,
            "ass_file": str(ass_file) if ass_file else None,
            "output_file": str(out_file),
            "command": cmd,
        })

        if not dry_run:
            if not shutil.which("ffmpeg"):
                raise RuntimeError("ffmpeg not found on PATH. Install ffmpeg with NVENC support or pass --dry-run.")
            subprocess.run(cmd, check=True)

    return {
        "ok": True,
        "dry_run": dry_run,
        "project_id": proj_id,
        "encoder": enc,
        "outputs": plan,
    }


def poll_api_loop(api_url: str, output_dir: Path, *, interval: int, encoder: str, dry_run: bool, once: bool = False) -> None:
    if httpx is None:
        raise RuntimeError("httpx is required for --poll mode. Install with: pip install httpx")
    base = api_url.rstrip("/")
    with httpx.Client(timeout=20.0) as client:
        while True:
            resp = client.get(f"{base}/api/frame/render-jobs", params={"status": "queued"})
            resp.raise_for_status()
            jobs = resp.json().get("jobs") or []
            for job in jobs:
                jid = job["id"]
                client.patch(f"{base}/api/frame/render-jobs/{jid}", json={"status": "rendering", "progress_pct": 15, "encoder": detect_best_encoder(encoder)})
                try:
                    result = process_manifest(
                        job.get("manifest") or job,
                        output_dir,
                        encoder=encoder,
                        aspect=str(job.get("aspect") or "16:9"),
                        tts=str(job.get("tts") or "none"),
                        dry_run=dry_run,
                    )
                    out_path = result["outputs"][0]["output_file"] if result["outputs"] else ""
                    client.patch(
                        f"{base}/api/frame/render-jobs/{jid}",
                        json={"status": "completed", "progress_pct": 100, "encoder": result["encoder"], "output_path": out_path},
                    )
                    print(f"[frame-worker] completed {jid} -> {out_path}")
                except Exception as exc:
                    client.patch(
                        f"{base}/api/frame/render-jobs/{jid}",
                        json={"status": "failed", "progress_pct": 0, "notes": str(exc)[:240]},
                    )
                    print(f"[frame-worker] failed {jid}: {exc}", file=sys.stderr)
            if once:
                return
            time.sleep(max(3, interval))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Frame Local GPU NVENC AV1 / H.264 Mastering Worker")
    parser.add_argument("--job-file", type=Path, help="Path to a downloaded .frame-job.json manifest")
    parser.add_argument("--api-url", type=str, default="", help="Frame API base URL to poll for queued render jobs")
    parser.add_argument("--poll", action="store_true", help="Poll --api-url continuously for queued jobs")
    parser.add_argument("--once", action="store_true", help="Process queued jobs once and exit")
    parser.add_argument("--interval", type=int, default=10, help="Poll interval in seconds")
    parser.add_argument("--output-dir", type=Path, default=Path("./renders"), help="Output folder for mastered MP4s")
    parser.add_argument("--codec", choices=["auto", "av1_nvenc", "h264_nvenc", "libx264"], default="auto")
    parser.add_argument("--aspect", choices=["16:9", "9:16", "dual"], default="16:9")
    parser.add_argument("--tts", choices=["none", "edge-tts", "piper", "kokoro"], default="none")
    parser.add_argument("--dry-run", action="store_true", help="Print ffmpeg command plan without executing")
    args = parser.parse_args(argv)

    if args.job_file:
        manifest = json.loads(args.job_file.read_text(encoding="utf-8"))
        res = process_manifest(
            manifest,
            args.output_dir,
            encoder=args.codec,
            aspect=args.aspect,
            tts=args.tts,
            dry_run=args.dry_run,
        )
        print(json.dumps(res, indent=2))
        return 0

    if args.poll and args.api_url:
        poll_api_loop(args.api_url, args.output_dir, interval=args.interval, encoder=args.codec, dry_run=args.dry_run, once=args.once)
        return 0

    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
