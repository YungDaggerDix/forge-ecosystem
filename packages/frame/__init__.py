"""System 2: Frame — Automated Video Scripting, Studio Compositor, Channel Intelligence & USD Attribution."""

from __future__ import annotations

FRAME_VERSION = "1.0.0"

from packages.frame.router import build_frame_router

__all__ = ["FRAME_VERSION", "build_frame_router"]
