"""System 1: ApexAudit / FixForge — Standalone FastAPI Server Entrypoint."""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from packages.apexaudit.router import build_apexaudit_router

DATA_DIR = Path(os.getenv("APEXAUDIT_DATA_DIR", "data/apexaudit")).resolve()

app = FastAPI(
    title="ApexAudit / FixForge API",
    description="System 1: 7-Vector Business Flaw Scanner, USD LeakCalc, Live Before/After Fix Factory, OutreachForge & Agency CRM.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(build_apexaudit_router(data_dir=DATA_DIR))
