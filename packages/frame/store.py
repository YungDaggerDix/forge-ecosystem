"""FrameStore — Firestore/JSON hybrid persistence for projects, render jobs, credit ledger, and attribution links."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import uuid

from packages.forgelaunch.firestore_store import VaultStore

DEFAULT_MONTHLY_CREDITS = 100


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class FrameStore:
    """Persists Frame studio state across Cloud Run restarts (Firestore) or locally (JSON)."""

    def __init__(self, data_dir: Path) -> None:
        self.data_dir = Path(data_dir)
        db = self.data_dir / "db"
        self.projects_vault = VaultStore(db / "frame_projects.json", collection="frame_projects", doc_id="primary")
        self.jobs_vault = VaultStore(db / "frame_render_jobs.json", collection="frame_render_jobs", doc_id="primary")
        self.credits_vault = VaultStore(db / "frame_credits.json", collection="frame_credits", doc_id="primary")
        self.attrib_vault = VaultStore(db / "frame_attribution.json", collection="frame_attribution", doc_id="primary")

        proj_raw = self.projects_vault.load({"projects": []})
        self.projects: list[dict[str, Any]] = proj_raw.get("projects", []) if isinstance(proj_raw, dict) else []

        jobs_raw = self.jobs_vault.load({"jobs": []})
        self.jobs: list[dict[str, Any]] = jobs_raw.get("jobs", []) if isinstance(jobs_raw, dict) else []

        cred_raw = self.credits_vault.load({"monthly_budget": DEFAULT_MONTHLY_CREDITS, "ledger": []})
        self.credits: dict[str, Any] = cred_raw if isinstance(cred_raw, dict) else {"monthly_budget": DEFAULT_MONTHLY_CREDITS, "ledger": []}
        self.credits.setdefault("monthly_budget", DEFAULT_MONTHLY_CREDITS)
        self.credits.setdefault("ledger", [])

        attr_raw = self.attrib_vault.load({"links": []})
        self.links: list[dict[str, Any]] = attr_raw.get("links", []) if isinstance(attr_raw, dict) else []

    def _save_projects(self) -> None:
        self.projects_vault.save({"projects": self.projects[-200:]})

    def _save_jobs(self) -> None:
        self.jobs_vault.save({"jobs": self.jobs[-300:]})

    def _save_credits(self) -> None:
        self.credits["ledger"] = self.credits.get("ledger", [])[-400:]
        self.credits_vault.save(self.credits)

    def _save_links(self) -> None:
        self.attrib_vault.save({"links": self.links[-400:]})

    # ── Projects ──────────────────────────────────────────────────────────────
    def save_project(self, project: dict[str, Any]) -> dict[str, Any]:
        project.setdefault("id", f"prj_{uuid.uuid4().hex[:8]}")
        now = _now_iso()
        project.setdefault("created_at", now)
        project["updated_at"] = now
        existing = next((i for i, p in enumerate(self.projects) if p.get("id") == project["id"]), None)
        if existing is not None:
            self.projects[existing] = project
        else:
            self.projects.insert(0, project)
        self._save_projects()
        return project

    def list_projects(self) -> list[dict[str, Any]]:
        return list(self.projects)

    def get_project(self, project_id: str) -> dict[str, Any] | None:
        return next((p for p in self.projects if p.get("id") == project_id), None)

    def update_project(self, project_id: str, patch: dict[str, Any]) -> dict[str, Any] | None:
        proj = self.get_project(project_id)
        if not proj:
            return None
        for k, v in patch.items():
            if k not in ("id", "created_at"):
                proj[k] = v
        proj["updated_at"] = _now_iso()
        self._save_projects()
        return proj

    def delete_project(self, project_id: str) -> bool:
        before = len(self.projects)
        self.projects = [p for p in self.projects if p.get("id") != project_id]
        if len(self.projects) < before:
            self._save_projects()
            return True
        return False

    # ── Render Jobs ───────────────────────────────────────────────────────────
    def create_render_job(self, payload: dict[str, Any]) -> dict[str, Any]:
        job = {
            "id": f"job_{uuid.uuid4().hex[:8]}",
            "status": "queued",
            "progress_pct": 0,
            "encoder": payload.get("encoder", "auto"),
            "aspect": payload.get("aspect", "16:9"),
            "tts": payload.get("tts", "none"),
            "project_id": payload.get("project_id", ""),
            "project_title": payload.get("project_title", "Untitled Video"),
            "manifest": payload.get("manifest", {}),
            "output_path": "",
            "notes": payload.get("notes", ""),
            "created_at": _now_iso(),
            "updated_at": _now_iso(),
        }
        self.jobs.insert(0, job)
        self._save_jobs()
        return job

    def list_render_jobs(self, status: str | None = None) -> list[dict[str, Any]]:
        if not status:
            return list(self.jobs)
        return [j for j in self.jobs if j.get("status") == status]

    def update_render_job(self, job_id: str, patch: dict[str, Any]) -> dict[str, Any] | None:
        job = next((j for j in self.jobs if j.get("id") == job_id), None)
        if not job:
            return None
        for key in ("status", "progress_pct", "encoder", "output_path", "notes"):
            if key in patch and patch[key] is not None:
                job[key] = patch[key]
        job["updated_at"] = _now_iso()
        self._save_jobs()
        return job

    # ── Credit Ledger ─────────────────────────────────────────────────────────
    def credit_summary(self) -> dict[str, Any]:
        ledger = self.credits.get("ledger", [])
        used = sum(int(e.get("amount", 0)) for e in ledger if e.get("kind") == "spend")
        added = sum(int(e.get("amount", 0)) for e in ledger if e.get("kind") == "grant")
        saved = sum(int(e.get("amount", 0)) for e in ledger if e.get("kind") == "saved")
        budget = int(self.credits.get("monthly_budget", DEFAULT_MONTHLY_CREDITS)) + added
        return {
            "monthly_budget": budget,
            "credits_used": used,
            "credits_remaining": max(0, budget - used),
            "credits_saved_by_canvas": saved,
            "estimated_usd_saved": round(saved * 0.25, 2),
            "ledger": ledger[:40],
        }

    def record_credit_event(
        self,
        *,
        kind: str,
        amount: int,
        label: str,
        project_id: str = "",
        monthly_budget: int | None = None,
    ) -> dict[str, Any]:
        if monthly_budget is not None and monthly_budget >= 0:
            self.credits["monthly_budget"] = int(monthly_budget)
        entry = {
            "id": f"crd_{uuid.uuid4().hex[:8]}",
            "kind": kind if kind in ("spend", "grant", "saved") else "spend",
            "amount": max(0, int(amount)),
            "label": label[:120],
            "project_id": project_id,
            "ts": _now_iso(),
        }
        if entry["amount"] > 0:
            self.credits.setdefault("ledger", []).insert(0, entry)
        self._save_credits()
        return self.credit_summary()

    # ── Attribution Links ─────────────────────────────────────────────────────
    def save_link(self, link: dict[str, Any]) -> dict[str, Any]:
        link.setdefault("id", f"lnk_{uuid.uuid4().hex[:8]}")
        link.setdefault("created_at", _now_iso())
        link.setdefault("views", 0)
        self.links.insert(0, link)
        self._save_links()
        return link

    def list_links(self) -> list[dict[str, Any]]:
        return list(self.links)

    def update_link_views(self, link_id: str, views: int) -> dict[str, Any] | None:
        lnk = next((l for l in self.links if l.get("id") == link_id or l.get("utm_campaign") == link_id), None)
        if not lnk:
            return None
        lnk["views"] = max(0, int(views))
        lnk["updated_at"] = _now_iso()
        self._save_links()
        return lnk
