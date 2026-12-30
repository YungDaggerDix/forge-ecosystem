"""System 2: Frame FastAPI Router — S2.1 through S2.10 with ForgeGate licensing and /api/flowforge alias."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Callable, Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response
from pydantic import BaseModel, Field

from packages.brandkit.registry import get_brand_kit
from packages.forgelaunch.catalog import ForgeCatalog
from packages.forgelaunch.gatekeeper import GateKeeper
from packages.forgelaunch.pulsemetrics import PulseMetrics
from packages.frame.attribution import compute_attribution_summary, create_attribution_link
from packages.frame.captions import align_words, export_ass, export_srt, slice_shorts_cuts
from packages.frame.channel import analyze_channel_or_video, build_publish_pack
from packages.frame.outliers import grade_title, scan_outliers
from packages.frame.planner import build_shotlist
from packages.frame.scriptroom import build_foundry_briefs, generate_script_project
from packages.frame.store import FrameStore
from packages.frame.thumbnails import generate_thumbnail_concepts, grade_thumbnail
from packages.shared_licensing.fastapi_gate import ForgeGate
from packages.shared_llm.router import MeshGPURouter


class OutlierScanRequest(BaseModel):
    niche: str = "saas"
    query: str = ""
    channel_ids: list[str] = Field(default_factory=list)
    limit: int = Field(default=10, ge=1, le=20)


class TitleGradeRequest(BaseModel):
    title: str = Field(min_length=1)
    niche: str = "saas"


class GenerateProjectRequest(BaseModel):
    topic: str = ""
    niche: str = "saas"
    format_mode: Literal["dual", "16:9", "9:16"] = "dual"
    target_duration_sec: int = Field(default=90, ge=25, le=900)
    product_slug: str | None = None
    tone: str = "analytical"


class UpdateProjectRequest(BaseModel):
    title: str | None = None
    active_hook_id: str | None = None
    scenes: list[dict[str, Any]] | None = None
    format_mode: Literal["dual", "16:9", "9:16"] | None = None


class CreditEventRequest(BaseModel):
    kind: Literal["spend", "grant", "saved"] = "spend"
    amount: int = Field(default=0, ge=0, le=5000)
    label: str = "Studio update"
    project_id: str = ""
    monthly_budget: int | None = Field(default=None, ge=0, le=50000)


class ThumbnailGradeRequest(BaseModel):
    headline: str = ""
    subtext: str = ""
    metric_badge: str = ""
    bg_hex: str = "#090a0f"
    fg_hex: str = "#f1f5f9"
    accent_hex: str = "#f59e0b"
    layout: str = "split_proof"


class ChannelAnalyzeRequest(BaseModel):
    url_or_handle: str = ""
    retention_points: list[float] | None = None
    niche: str = "saas"


class PublishPackRequest(BaseModel):
    tracking_url: str = ""


class RenderJobCreateRequest(BaseModel):
    project_id: str = ""
    project_title: str = "Frame Video Render"
    aspect: Literal["16:9", "9:16", "dual"] = "16:9"
    encoder: Literal["auto", "av1_nvenc", "h264_nvenc", "libx264"] = "auto"
    tts: Literal["none", "edge-tts", "piper", "kokoro"] = "none"
    notes: str = ""


class RenderJobBatchRequest(BaseModel):
    project_ids: list[str] = Field(min_length=1, max_length=20)
    aspect: Literal["16:9", "9:16", "dual"] = "dual"
    encoder: Literal["auto", "av1_nvenc", "h264_nvenc", "libx264"] = "auto"
    tts: Literal["none", "edge-tts", "piper", "kokoro"] = "none"


class RenderJobPatchRequest(BaseModel):
    status: Literal["queued", "rendering", "completed", "failed"] | None = None
    progress_pct: int | None = Field(default=None, ge=0, le=100)
    encoder: str | None = None
    output_path: str | None = None
    notes: str | None = None


class AttributionLinkRequest(BaseModel):
    project_id: str = ""
    product_slug: str = "frame"
    project_title: str = ""
    platform: str = "youtube"
    placement: str = "description"
    storefront_base_url: str = ""


class AttributionViewsRequest(BaseModel):
    views: int = Field(ge=0, le=100_000_000)


def _enrich_project(project: dict[str, Any]) -> dict[str, Any]:
    """Attach computed shotlist, shorts cuts, and thumbnail concepts dynamically."""
    return {
        **project,
        "shotlist": build_shotlist(project),
        "shorts_cuts": slice_shorts_cuts(project),
        "thumbnail_concepts": generate_thumbnail_concepts(project),
    }


def build_frame_router(
    data_dir: Path,
    *,
    catalog: ForgeCatalog | None = None,
    pulse: PulseMetrics | None = None,
    gatekeeper: GateKeeper | None = None,
    mesh_router: MeshGPURouter | None = None,
    public_key_provider: Callable[[], str] | None = None,
    revoked_ids_provider: Callable[[], set[str]] | None = None,
) -> APIRouter:
    router = APIRouter(tags=["frame-system-2"])
    store = FrameStore(data_dir=data_dir)
    active_catalog = catalog or ForgeCatalog()
    router.store = store  # type: ignore[attr-defined]

    pk_fn = public_key_provider or (lambda: gatekeeper.public_key if gatekeeper else os.getenv("FORGE_LICENSE_PUBLIC_KEY", ""))
    gate = ForgeGate(
        product_slug="frame",
        accepted_slugs=("frame", "flowforge"),
        public_key_provider=pk_fn,
        revoked_ids_provider=revoked_ids_provider,
    )

    def _seed_if_empty() -> None:
        if store.list_projects():
            return
        briefs = build_foundry_briefs(active_catalog)
        seed_brief = next((b for b in briefs if b["slug"] == "alphadesk"), briefs[0] if briefs else None)
        proj = generate_script_project(
            topic=seed_brief["headline"] if seed_brief else "Replacing $215/mo of Video Tools With Frame",
            niche=seed_brief["niche"] if seed_brief else "saas",
            format_mode="dual",
            product_slug=seed_brief["slug"] if seed_brief else "frame",
            product_brief=seed_brief,
            mesh_router=mesh_router,
        )
        store.save_project(proj)

    _seed_if_empty()

    @router.get("/api/frame/health")
    @router.get("/api/flowforge/health")
    async def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "system": "frame",
            "version": "1.0.0",
            "currency": "USD",
            "render_mode": "hybrid_browser_canvas_and_local_nvenc",
            "projects_count": len(store.list_projects()),
            "jobs_count": len(store.list_render_jobs()),
            "subsystems": [
                "outlier_desk",
                "scriptroom",
                "shotlist_planner",
                "studio_stage",
                "caption_cut_engine",
                "thumbnail_lab",
                "local_nvenc_worker",
                "channel_analytics",
                "revenue_attribution",
                "foundry_storefront",
            ],
        }

    @router.get("/api/frame/brand")
    async def brand() -> dict[str, Any]:
        return get_brand_kit("frame")

    @router.get("/api/frame/license-status")
    async def license_status(x_forge_license: str | None = Header(default=None, alias="X-Forge-License")) -> dict[str, Any]:
        if not x_forge_license:
            return {"tier": "free", "valid": False, "reason": "No license key provided — Open Core mode active."}
        return gate.inspect_key(x_forge_license)

    # ── S2.1 Outlier Desk ─────────────────────────────────────────────────────
    @router.post("/api/frame/outliers/scan")
    async def outliers_scan(req: OutlierScanRequest) -> dict[str, Any]:
        return await scan_outliers(niche=req.niche, query=req.query, channel_ids=req.channel_ids, limit=req.limit)

    @router.post("/api/frame/outliers/grade-title")
    async def outliers_grade_title(req: TitleGradeRequest) -> dict[str, Any]:
        return grade_title(req.title, req.niche)

    # ── S2.2 Scriptroom & Foundry Brief Import ────────────────────────────────
    @router.get("/api/frame/foundry-briefs")
    async def foundry_briefs() -> dict[str, Any]:
        return {"briefs": build_foundry_briefs(active_catalog)}

    @router.post("/api/frame/projects/generate")
    async def projects_generate(req: GenerateProjectRequest) -> dict[str, Any]:
        brief = None
        if req.product_slug:
            briefs = build_foundry_briefs(active_catalog)
            brief = next((b for b in briefs if b["slug"] == req.product_slug.lower()), None)
        proj = generate_script_project(
            topic=req.topic,
            niche=req.niche if not brief else brief.get("niche", req.niche),
            format_mode=req.format_mode,
            target_duration_sec=req.target_duration_sec,
            product_slug=req.product_slug,
            product_brief=brief,
            tone=req.tone,
            mesh_router=mesh_router,
        )
        saved = store.save_project(proj)
        shotlist = build_shotlist(saved)
        if shotlist["credits_saved_by_canvas"] > 0:
            store.record_credit_event(
                kind="saved",
                amount=shotlist["credits_saved_by_canvas"],
                label=f"Canvas/screen scenes on '{saved['title'][:36]}'",
                project_id=saved["id"],
            )
        return _enrich_project(saved)

    @router.get("/api/frame/projects")
    @router.get("/api/flowforge/projects")
    async def projects_list() -> dict[str, Any]:
        return {"projects": [_enrich_project(p) for p in store.list_projects()]}

    @router.get("/api/frame/projects/{project_id}")
    async def projects_get(project_id: str) -> dict[str, Any]:
        proj = store.get_project(project_id)
        if not proj:
            raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found")
        return _enrich_project(proj)

    @router.patch("/api/frame/projects/{project_id}")
    async def projects_update(project_id: str, req: UpdateProjectRequest) -> dict[str, Any]:
        patch = {k: v for k, v in req.model_dump().items() if v is not None}
        if "active_hook_id" in patch:
            existing = store.get_project(project_id)
            if existing:
                hv = next((h for h in existing.get("hook_variants", []) if h["id"] == patch["active_hook_id"]), None)
                scenes = list(existing.get("scenes") or [])
                if hv and scenes:
                    scenes[0] = {**scenes[0], "narration": hv["text"], "word_count": len(hv["text"].split())}
                    patch["scenes"] = scenes
        updated = store.update_project(project_id, patch)
        if not updated:
            raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found")
        return _enrich_project(updated)

    @router.delete("/api/frame/projects/{project_id}")
    async def projects_delete(project_id: str) -> dict[str, Any]:
        ok = store.delete_project(project_id)
        if not ok:
            raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found")
        return {"deleted": True, "id": project_id}

    # ── S2.3 Shotlist & Credits ───────────────────────────────────────────────
    @router.post("/api/frame/projects/{project_id}/shotlist")
    async def project_shotlist(project_id: str) -> dict[str, Any]:
        proj = store.get_project(project_id)
        if not proj:
            raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found")
        return build_shotlist(proj)

    @router.get("/api/frame/credits")
    async def credits_get() -> dict[str, Any]:
        return store.credit_summary()

    @router.post("/api/frame/credits")
    async def credits_post(req: CreditEventRequest) -> dict[str, Any]:
        return store.record_credit_event(
            kind=req.kind,
            amount=req.amount,
            label=req.label,
            project_id=req.project_id,
            monthly_budget=req.monthly_budget,
        )

    # ── S2.5 Captions & Shorts Slicer ─────────────────────────────────────────
    @router.get("/api/frame/projects/{project_id}/captions")
    async def project_captions(
        project_id: str,
        fmt: Literal["json", "srt", "ass"] = Query(default="json", alias="format"),
        aspect: Literal["16:9", "9:16"] = Query(default="16:9"),
    ) -> Any:
        proj = store.get_project(project_id)
        if not proj:
            raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found")
        scenes = proj.get("scenes") or []
        if fmt == "srt":
            return Response(
                content=export_srt(scenes),
                media_type="text/plain; charset=utf-8",
                headers={"Content-Disposition": f'attachment; filename="{project_id}.srt"'},
            )
        if fmt == "ass":
            return Response(
                content=export_ass(scenes, aspect=aspect),
                media_type="text/plain; charset=utf-8",
                headers={"Content-Disposition": f'attachment; filename="{project_id}-{aspect.replace(":", "x")}.ass"'},
            )
        return {
            "project_id": project_id,
            "aspect": aspect,
            "words": align_words(scenes),
            "srt": export_srt(scenes),
            "ass": export_ass(scenes, aspect=aspect),
        }

    @router.get("/api/frame/projects/{project_id}/shorts-cuts")
    async def project_shorts_cuts(project_id: str) -> dict[str, Any]:
        proj = store.get_project(project_id)
        if not proj:
            raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found")
        return {"project_id": project_id, "cuts": slice_shorts_cuts(proj)}

    # ── S2.6 Thumbnail Lab ────────────────────────────────────────────────────
    @router.post("/api/frame/thumbnails/grade")
    async def thumbnails_grade(req: ThumbnailGradeRequest) -> dict[str, Any]:
        return grade_thumbnail(**req.model_dump())

    # ── S2.8 Channel Analytics & Publish Pack ─────────────────────────────────
    @router.post("/api/frame/channel/analyze")
    async def channel_analyze(req: ChannelAnalyzeRequest) -> dict[str, Any]:
        return await analyze_channel_or_video(req.url_or_handle, req.retention_points, req.niche)

    @router.post("/api/frame/projects/{project_id}/publish-pack")
    async def project_publish_pack(project_id: str, req: PublishPackRequest) -> dict[str, Any]:
        proj = store.get_project(project_id)
        if not proj:
            raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found")
        url = req.tracking_url
        if not url:
            existing = next((l for l in store.list_links() if l.get("project_id") == project_id), None)
            if existing:
                url = existing.get("tracking_url", "")
        return build_publish_pack(proj, tracking_url=url)

    # ── S2.7 Local GPU NVENC Worker Queue ─────────────────────────────────────
    @router.post("/api/frame/render-jobs")
    async def render_job_create(req: RenderJobCreateRequest) -> dict[str, Any]:
        proj = store.get_project(req.project_id) if req.project_id else None
        manifest = {
            "version": "1.0",
            "project_id": req.project_id,
            "title": proj.get("title") if proj else req.project_title,
            "aspect": req.aspect,
            "encoder": req.encoder,
            "tts": req.tts,
            "loudness_lufs": -14.0,
            "scenes": proj.get("scenes", []) if proj else [],
            "ass_16x9": export_ass(proj.get("scenes", []), aspect="16:9") if proj else "",
            "ass_9x16": export_ass(proj.get("scenes", []), aspect="9:16") if proj else "",
            "shorts_cuts": slice_shorts_cuts(proj) if proj else [],
        }
        job = store.create_render_job({
            "project_id": req.project_id,
            "project_title": manifest["title"],
            "aspect": req.aspect,
            "encoder": req.encoder,
            "tts": req.tts,
            "notes": req.notes,
            "manifest": manifest,
        })
        return {"job": job}

    @router.post("/api/frame/render-jobs/batch", dependencies=[Depends(gate.require("pro"))])
    async def render_job_batch(req: RenderJobBatchRequest) -> dict[str, Any]:
        created = []
        for pid in req.project_ids:
            proj = store.get_project(pid)
            if not proj:
                continue
            created.append(
                store.create_render_job({
                    "project_id": pid,
                    "project_title": proj.get("title", pid),
                    "aspect": req.aspect,
                    "encoder": req.encoder,
                    "tts": req.tts,
                    "notes": "Batch Creator Pro render job",
                    "manifest": {"version": "1.0", "project_id": pid, "scenes": proj.get("scenes", [])},
                })
            )
        return {"queued": len(created), "jobs": created}

    @router.get("/api/frame/render-jobs")
    async def render_jobs_list(status: str | None = Query(default=None)) -> dict[str, Any]:
        return {"jobs": store.list_render_jobs(status=status)}

    @router.patch("/api/frame/render-jobs/{job_id}")
    async def render_job_patch(job_id: str, req: RenderJobPatchRequest) -> dict[str, Any]:
        updated = store.update_render_job(job_id, req.model_dump())
        if not updated:
            raise HTTPException(status_code=404, detail=f"Render job '{job_id}' not found")
        return {"job": updated}

    # ── S2.9 Revenue Attribution Bridge ───────────────────────────────────────
    @router.post("/api/frame/attribution/links")
    async def attribution_create(req: AttributionLinkRequest) -> dict[str, Any]:
        proj = store.get_project(req.project_id) if req.project_id else None
        base = req.storefront_base_url or os.getenv(
            "FOUNDRY_STOREFRONT_URL",
            "https://forgelaunch-site-547694679981.europe-west2.run.app",
        )
        link = create_attribution_link(
            store,
            project_id=req.project_id,
            product_slug=req.product_slug,
            project_title=req.project_title or (str(proj.get("title")) if proj else req.product_slug.title()),
            platform=req.platform,
            placement=req.placement,
            storefront_base_url=base,
        )
        return {"link": link}

    @router.get("/api/frame/attribution/summary")
    async def attribution_summary() -> dict[str, Any]:
        return compute_attribution_summary(store, pulse=pulse, gatekeeper=gatekeeper)

    @router.post("/api/frame/attribution/{link_id}/views")
    async def attribution_views(link_id: str, req: AttributionViewsRequest) -> dict[str, Any]:
        updated = store.update_link_views(link_id, req.views)
        if not updated:
            raise HTTPException(status_code=404, detail=f"Attribution link '{link_id}' not found")
        return {"link": updated, "summary": compute_attribution_summary(store, pulse=pulse, gatekeeper=gatekeeper)}

    return router
