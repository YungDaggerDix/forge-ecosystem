"""System 2: Frame — Standalone FastAPI Server for self-hosted Docker & local workstations."""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from packages.forgelaunch.router import build_forgelaunch_router
from packages.frame.router import build_frame_router
from packages.shared_llm.router import MeshGPURouter

DATA_DIR = Path(os.getenv("FRAME_DATA_DIR", "./data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(
    title="Frame Video Studio API",
    description="Automated video scripting, Browser Canvas + Local GPU NVENC assembly, channel analytics, and USD attribution.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

mesh_router = MeshGPURouter()
fl_router = build_forgelaunch_router(DATA_DIR, mesh_router=mesh_router)
app.include_router(fl_router)
app.include_router(
    build_frame_router(
        DATA_DIR,
        catalog=fl_router.catalog,  # type: ignore[attr-defined]
        pulse=fl_router.pulse,  # type: ignore[attr-defined]
        gatekeeper=fl_router.gatekeeper,  # type: ignore[attr-defined]
        mesh_router=mesh_router,
        public_key_provider=lambda: fl_router.gatekeeper.public_key,  # type: ignore[attr-defined]
        revoked_ids_provider=fl_router.growth.revoked_set,  # type: ignore[attr-defined]
    )
)


@app.get("/")
async def root() -> dict[str, str]:
    return {"service": "frame-api", "status": "ok", "docs": "/docs"}
