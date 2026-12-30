"""SpiderWeb Runtime Engine — Anti-AI Visual/UX Scorer, Zero-Dependency Motion Kit & 10x4 WebRebuild Site Compiler."""

from packages.spiderweb.audit_rubric import spiderweb_audit_html
from packages.spiderweb.motion_kit import render_spiderweb_runtime_css, render_spiderweb_runtime_js
from packages.spiderweb.niche_archetypes import (
    ARCHETYPES,
    PRESET_META,
    PRESETS,
    compile_webrebuild_site,
    default_preset_for_domain,
    detect_niche_archetype,
    list_archetypes,
    list_presets,
)

__all__ = [
    "ARCHETYPES",
    "PRESETS",
    "PRESET_META",
    "compile_webrebuild_site",
    "default_preset_for_domain",
    "detect_niche_archetype",
    "list_archetypes",
    "list_presets",
    "render_spiderweb_runtime_css",
    "render_spiderweb_runtime_js",
    "spiderweb_audit_html",
]
