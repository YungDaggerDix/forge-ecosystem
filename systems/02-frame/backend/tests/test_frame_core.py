"""Comprehensive automated test suite for System 2: Frame (S2.1–S2.10), NVENC worker, ForgeGate & UTM USD Attribution."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import re

from fastapi import FastAPI
from fastapi.testclient import TestClient

from packages.forgelaunch.router import build_forgelaunch_router
from packages.frame.captions import align_words, export_ass, export_srt, slice_shorts_cuts
from packages.frame.outliers import grade_title
from packages.frame.router import build_frame_router
from packages.frame.thumbnails import contrast_ratio, grade_thumbnail
from packages.shared_licensing.license import generate_keypair, issue_license

REPO_ROOT = Path(__file__).resolve().parents[4]


def _make_app(tmp_path: Path) -> tuple[FastAPI, dict[str, str]]:
    priv, pub = generate_keypair()
    app = FastAPI()
    fl = build_forgelaunch_router(tmp_path)
    app.include_router(fl)
    app.include_router(
        build_frame_router(
            tmp_path,
            catalog=fl.catalog,  # type: ignore[attr-defined]
            pulse=fl.pulse,  # type: ignore[attr-defined]
            gatekeeper=fl.gatekeeper,  # type: ignore[attr-defined]
            public_key_provider=lambda: pub,
            revoked_ids_provider=fl.growth.revoked_set,  # type: ignore[attr-defined]
        )
    )
    return app, {"priv": priv, "pub": pub}


def test_frame_health_and_brand(tmp_path: Path) -> None:
    app, _ = _make_app(tmp_path)
    c = TestClient(app)
    r = c.get("/api/frame/health")
    assert r.status_code == 200
    body = r.json()
    assert body["system"] == "frame"
    assert body["currency"] == "USD"
    assert len(body["subsystems"]) == 10
    assert c.get("/api/flowforge/health").status_code == 200

    br = c.get("/api/frame/brand").json()
    assert br["slug"] == "frame"
    assert "<svg" in br["svg"] and "viewBox=\"0 0 64 64\"" in br["svg"]


def test_outlier_scan_and_title_grader(tmp_path: Path) -> None:
    app, _ = _make_app(tmp_path)
    c = TestClient(app)
    r = c.post("/api/frame/outliers/scan", json={"niche": "crypto", "limit": 6})
    assert r.status_code == 200
    data = r.json()
    assert data["total"] >= 3
    assert data["outliers"][0]["outlier_multiplier"] >= 1.0

    good = grade_title("I Tested 1,000 Trades — Exact 1R Proof Without Fluff", "crypto")
    bad = grade_title("SHOCKING INSANE GET RICH QUICK SECRET HACK!!!", "crypto")
    assert good["score"] > bad["score"]
    assert len(good["rewrites"]) == 3


def test_foundry_briefs_and_scriptroom_lifecycle(tmp_path: Path) -> None:
    app, _ = _make_app(tmp_path)
    c = TestClient(app)
    briefs = c.get("/api/frame/foundry-briefs").json()["briefs"]
    slugs = {b["slug"] for b in briefs}
    assert "alphadesk" in slugs
    assert "outreachaudit" in slugs
    assert "frame" in slugs

    gen = c.post("/api/frame/projects/generate", json={"product_slug": "outreachaudit", "format_mode": "dual"})
    assert gen.status_code == 200
    proj = gen.json()
    assert len(proj["scenes"]) == 6
    assert len(proj["hook_variants"]) == 3
    assert len(proj["projected_retention_curve"]) == 9
    assert proj["shotlist"]["credits_saved_by_canvas"] >= 4
    assert len(proj["shorts_cuts"]) == 3
    assert len(proj["thumbnail_concepts"]) == 3

    # Patch active hook variant
    upd = c.patch(f"/api/frame/projects/{proj['id']}", json={"active_hook_id": "result_first"})
    assert upd.status_code == 200
    assert upd.json()["active_hook_id"] == "result_first"
    assert upd.json()["scenes"][0]["narration"] == proj["hook_variants"][1]["text"]

    # Delete synthetic project cleanly
    assert c.delete(f"/api/frame/projects/{proj['id']}").status_code == 200
    assert c.get(f"/api/frame/projects/{proj['id']}").status_code == 404


def test_captions_srt_ass_and_shorts_slicer(tmp_path: Path) -> None:
    app, _ = _make_app(tmp_path)
    c = TestClient(app)
    proj = c.get("/api/frame/projects").json()["projects"][0]
    words = align_words(proj["scenes"])
    assert len(words) > 25
    assert words[0]["start_sec"] == 0.0

    srt = export_srt(proj["scenes"])
    assert "00:00:00,000 -->" in srt
    assert re.search(r"\d{2}:\d{2}:\d{2},\d{3} --> \d{2}:\d{2}:\d{2},\d{3}", srt)

    ass = export_ass(proj["scenes"], aspect="9:16")
    assert "PlayResX: 720" in ass and "PlayResY: 1280" in ass
    assert "\\kf" in ass

    r_srt = c.get(f"/api/frame/projects/{proj['id']}/captions?format=srt")
    assert r_srt.status_code == 200
    assert "-->" in r_srt.text

    r_ass = c.get(f"/api/frame/projects/{proj['id']}/captions?format=ass&aspect=16:9")
    assert r_ass.status_code == 200
    assert "PlayResX: 1280" in r_ass.text

    cuts = slice_shorts_cuts(proj)
    assert len(cuts) == 3
    assert all(cut["aspect"] == "9:16" and cut["duration_sec"] > 0 for cut in cuts)


def test_thumbnail_wcag_contrast_grading() -> None:
    assert contrast_ratio("#000000", "#ffffff") == 21.0
    hi = grade_thumbnail(headline="STOP PAYING", metric_badge="$0/MO", bg_hex="#090a0f", fg_hex="#f1f5f9", accent_hex="#f59e0b")
    lo = grade_thumbnail(headline="THIS HAS FAR TOO MANY WORDS ON A TINY SCREEN", bg_hex="#222222", fg_hex="#333333", accent_hex="#2b2b2b")
    assert hi["contrast_fg_bg"] > 15.0
    assert hi["mobile_legibility"] == "HIGH"
    assert hi["score"] > lo["score"]


def test_render_job_queue_and_forgegate_batch_licensing(tmp_path: Path) -> None:
    app, keys = _make_app(tmp_path)
    c = TestClient(app)
    pid = c.get("/api/frame/projects").json()["projects"][0]["id"]

    # Single job open to Open Core
    j_res = c.post("/api/frame/render-jobs", json={"project_id": pid, "aspect": "16:9", "encoder": "auto"})
    assert j_res.status_code == 200
    jid = j_res.json()["job"]["id"]
    assert j_res.json()["job"]["status"] == "queued"

    patched = c.patch(f"/api/frame/render-jobs/{jid}", json={"status": "completed", "progress_pct": 100, "output_path": "./renders/out.mp4"})
    assert patched.status_code == 200
    assert patched.json()["job"]["status"] == "completed"

    # Batch route requires Creator Pro (402 without key)
    assert c.post("/api/frame/render-jobs/batch", json={"project_ids": [pid]}).status_code == 402

    # Valid frame pro key passes
    k_frame = issue_license(keys["priv"], "frame", "pro", "creator@example.com", days=30)
    assert c.post("/api/frame/render-jobs/batch", json={"project_ids": [pid]}, headers={"X-Forge-License": k_frame}).status_code == 200

    # Legacy flowforge slug key passes
    k_legacy = issue_license(keys["priv"], "flowforge", "pro", "legacy@example.com", days=30)
    assert c.post("/api/frame/render-jobs/batch", json={"project_ids": [pid]}, headers={"X-Forge-License": k_legacy}).status_code == 200

    # Wildcard All-Access key passes
    k_all = issue_license(keys["priv"], "*", "pro", "vip@example.com", days=30)
    assert c.post("/api/frame/render-jobs/batch", json={"project_ids": [pid]}, headers={"X-Forge-License": k_all}).status_code == 200

    # Wrong product key rejected with 402
    k_other = issue_license(keys["priv"], "alphadesk", "pro", "other@example.com", days=30)
    assert c.post("/api/frame/render-jobs/batch", json={"project_ids": [pid]}, headers={"X-Forge-License": k_other}).status_code == 402


def test_end_to_end_utm_usd_revenue_attribution(tmp_path: Path) -> None:
    app, _ = _make_app(tmp_path)
    c = TestClient(app)
    proj = c.get("/api/frame/projects").json()["projects"][0]

    # 1. Mint tracked campaign link
    lres = c.post("/api/frame/attribution/links", json={"project_id": proj["id"], "product_slug": "frame", "platform": "youtube"})
    assert lres.status_code == 200
    lnk = lres.json()["link"]
    cid = lnk["utm_campaign"]
    assert cid.startswith("frm_")

    # 2. Set 2,000 video views
    assert c.post(f"/api/frame/attribution/{lnk['id']}/views", json={"views": 2000}).status_code == 200

    # 3. Record landing view, start USD checkout, and complete sandbox license
    c.post("/api/forgelaunch/pulse/event", json={"event": "page_view", "product": "frame", "path": "/p/frame", "meta": {"utm_source": "youtube", "utm_medium": "video", "utm_campaign": cid}})
    co = c.post(
        "/api/forgelaunch/checkout",
        json={
            "product_slug": "frame",
            "tier_id": "pro",
            "email": "buyer@example.com",
            "currency": "USD",
            "billing": "monthly",
            "provider": "paystack",
            "utm_source": "youtube",
            "utm_medium": "video",
            "utm_campaign": cid,
        },
    ).json()
    assert co["mode"] == "sandbox_simulation"
    done = c.post("/api/forgelaunch/checkout/sandbox-complete", json={"reference": co["reference"]})
    assert done.status_code == 200

    # 4. Verify attribution joins PulseMetrics -> USD Revenue -> RPM-SaaS ($39 / 2 = $19.50 per 1K views)
    summary = c.get("/api/frame/attribution/summary").json()
    assert summary["currency"] == "USD"
    assert summary["totals"]["paid_licenses"] == 1
    assert summary["totals"]["revenue_usd"] == 39.0
    assert summary["totals"]["rpm_saas_usd"] == 19.5


def test_nvenc_worker_dry_run_command_plan(tmp_path: Path) -> None:
    worker_path = REPO_ROOT / "systems" / "02-frame" / "worker" / "nvenc_worker.py"
    spec = importlib.util.spec_from_file_location("nvenc_worker", worker_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    manifest = {
        "project_id": "prj_test",
        "scenes": [{"duration_sec": 6.0}, {"duration_sec": 8.0}],
        "ass_16x9": "[Script Info]\nScriptType: v4.00+\n",
        "ass_9x16": "[Script Info]\nScriptType: v4.00+\n",
    }
    res = mod.process_manifest(manifest, tmp_path / "out", encoder="av1_nvenc", aspect="dual", dry_run=True)
    assert res["ok"] is True
    assert len(res["outputs"]) == 2
    cmd_16 = " ".join(res["outputs"][0]["command"])
    assert "av1_nvenc" in cmd_16 and "loudnorm=I=-14" in cmd_16


def test_public_surfaces_have_zero_personal_specs_or_zar() -> None:
    banned = re.compile(r"(\b5060\b|9700X|Ryzen|South Africa|Pretoria|Joburg|CIPC|\bZAR\b)", re.IGNORECASE)
    scan_paths = [
        REPO_ROOT / "packages" / "frame",
        REPO_ROOT / "systems" / "02-frame" / "frontend" / "src",
        REPO_ROOT / "packages" / "forgelaunch" / "products" / "frame.manifest.yaml",
        REPO_ROOT / "systems" / "09-forgelaunch" / "products" / "frame.manifest.yaml",
    ]
    hits: list[str] = []
    for p in scan_paths:
        files = [p] if p.is_file() else list(p.rglob("*.py")) + list(p.rglob("*.ts")) + list(p.rglob("*.tsx")) + list(p.rglob("*.css"))
        for f in files:
            txt = f.read_text(encoding="utf-8", errors="ignore")
            m = banned.search(txt)
            if m:
                hits.append(f"{f}: matched '{m.group(0)}'")
    assert not hits, f"Public hygiene check failed: {hits}"
