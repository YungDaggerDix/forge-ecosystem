"""Atelier Brand Identity Registry: custom 64x64 geometric SVG emblems, dark/light palettes, and deterministic client marks."""

from __future__ import annotations

import hashlib
import html as html_lib
from typing import Any

BRAND_KITS: dict[str, dict[str, Any]] = {
    "foundry": {
        "slug": "foundry",
        "name": "Foundry",
        "tagline": "Focused open-core software with transparent USD licensing.",
        "archetype": "Tactile Single Noun",
        "mark_metaphor": "Interlocking architectural keystone and anvil prism",
        "typography": {"display": "Newsreader", "sans": "Inter", "mono": "JetBrains Mono"},
        "palette_dark": {"bg": "#07090e", "surface": "#0e131c", "elevated": "#151c28", "ink": "#f1f5f9", "signal": "#10b981"},
        "palette_light": {"bg": "#f5f4ef", "surface": "#ffffff", "elevated": "#eceae3", "ink": "#111827", "signal": "#047857"},
        "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" fill="none">
  <rect width="64" height="64" rx="14" fill="#0e131c"/>
  <path d="M16 17h32l-5 9H21l-5-9z" fill="#10b981"/>
  <path d="M21 29h22l-4 8H21v-8z" fill="#f1f5f9"/>
  <path d="M21 37h9v11h-9V37z" fill="#f1f5f9"/>
  <path d="M36 41l10-12v19H36v-7z" fill="#10b981" fill-opacity="0.38"/>
</svg>""",
    },
    "outreachaudit": {
        "slug": "outreachaudit",
        "name": "OutreachAudit",
        "tagline": "Website flaw diagnostics, 40-preset WebRebuild studio, and client proof engine.",
        "archetype": "Direct Functional Pair",
        "mark_metaphor": "Split diagnostic aperture (fragmented scan left -> aligned vector lens right)",
        "typography": {"display": "Newsreader", "sans": "Plus Jakarta Sans", "mono": "JetBrains Mono"},
        "palette_dark": {"bg": "#080b10", "surface": "#121722", "elevated": "#182030", "ink": "#f1f5f9", "signal": "#10b981"},
        "palette_light": {"bg": "#f4f3ee", "surface": "#ffffff", "elevated": "#ebe9e1", "ink": "#111827", "signal": "#047857"},
        "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" fill="none">
  <rect width="64" height="64" rx="14" fill="#121722"/>
  <path d="M32 13a19 19 0 0 0-16.5 9.6" stroke="#f59e0b" stroke-width="3.5" stroke-linecap="round" stroke-dasharray="4 4"/>
  <path d="M13 32a19 19 0 0 0 19 19" stroke="#f43f5e" stroke-width="3.5" stroke-linecap="round" stroke-dasharray="5 5"/>
  <path d="M32 13a19 19 0 0 1 0 38" stroke="#10b981" stroke-width="4" stroke-linecap="round"/>
  <path d="M32 21l11 11-11 11V21z" fill="#10b981"/>
  <circle cx="26" cy="32" r="4" fill="#f1f5f9"/>
  <path d="M32 10v44" stroke="#f1f5f9" stroke-opacity="0.24" stroke-width="1.5"/>
</svg>""",
    },
    "alphadesk": {
        "slug": "alphadesk",
        "name": "AlphaDesk",
        "tagline": "Causal crypto quant terminal, exact-1R backtester, and orderflow desk.",
        "archetype": "Direct Functional Pair",
        "mark_metaphor": "Ascending precision candlestick and geometric delta prism",
        "typography": {"display": "Inter", "sans": "Inter", "mono": "JetBrains Mono"},
        "palette_dark": {"bg": "#080b0f", "surface": "#0f141b", "elevated": "#161d27", "ink": "#f1f5f9", "signal": "#10b981"},
        "palette_light": {"bg": "#f4f6f8", "surface": "#ffffff", "elevated": "#e8ecf0", "ink": "#0f172a", "signal": "#059669"},
        "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" fill="none">
  <rect width="64" height="64" rx="14" fill="#0f141b"/>
  <path d="M19 46V26" stroke="#f1f5f9" stroke-width="2.5" stroke-linecap="round"/>
  <rect x="14.5" y="31" width="9" height="10" rx="2" fill="#f43f5e"/>
  <path d="M32 48V18" stroke="#f1f5f9" stroke-width="2.5" stroke-linecap="round"/>
  <rect x="27.5" y="23" width="9" height="16" rx="2" fill="#10b981"/>
  <path d="M45 42V15" stroke="#10b981" stroke-width="2.5" stroke-linecap="round"/>
  <path d="M45 14l7 11H38l7-11z" fill="#10b981"/>
  <path d="M12 49h40" stroke="#f1f5f9" stroke-opacity="0.2" stroke-width="1.5" stroke-linecap="round"/>
</svg>""",
    },
    "macropulse": {
        "slug": "macropulse",
        "name": "MacroPulse",
        "tagline": "Central-bank macro catalyst terminal with 365-day volatility reaction matrix.",
        "archetype": "User-Preserved Brand",
        "mark_metaphor": "Equatorial meridian ring and calibrated macro shock wave",
        "typography": {"display": "Newsreader", "sans": "Inter", "mono": "JetBrains Mono"},
        "palette_dark": {"bg": "#09101d", "surface": "#101a2d", "elevated": "#17233a", "ink": "#f8fafc", "signal": "#eab308"},
        "palette_light": {"bg": "#f5f4ef", "surface": "#ffffff", "elevated": "#ebe9e0", "ink": "#0f172a", "signal": "#b45309"},
        "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" fill="none">
  <rect width="64" height="64" rx="14" fill="#101a2d"/>
  <circle cx="32" cy="32" r="19" stroke="#eab308" stroke-width="3"/>
  <ellipse cx="32" cy="32" rx="9" ry="19" stroke="#f8fafc" stroke-opacity="0.3" stroke-width="2"/>
  <path d="M11 33h11l4-9 6 17 5-12 4 4h12" stroke="#22c55e" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>
</svg>""",
    },
    "chartforge": {
        "slug": "chartforge",
        "name": "ChartForge",
        "tagline": "Zero-hindsight bar-by-bar market replay trainer.",
        "archetype": "User-Preserved Brand",
        "mark_metaphor": "Stepped playback bar aperture with forward rewind notch",
        "typography": {"display": "Inter", "sans": "Inter", "mono": "JetBrains Mono"},
        "palette_dark": {"bg": "#0b0e12", "surface": "#12171f", "elevated": "#19212c", "ink": "#f1f5f9", "signal": "#14b8a6"},
        "palette_light": {"bg": "#f3f5f6", "surface": "#ffffff", "elevated": "#e5eaed", "ink": "#0f172a", "signal": "#0d9488"},
        "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" fill="none">
  <rect width="64" height="64" rx="14" fill="#12171f"/>
  <rect x="13" y="34" width="7" height="15" rx="2" fill="#64748b"/>
  <rect x="23" y="27" width="7" height="22" rx="2" fill="#14b8a6" fill-opacity="0.65"/>
  <rect x="33" y="20" width="7" height="29" rx="2" fill="#14b8a6"/>
  <path d="M44 19l9 13-9 13V19z" fill="#f1f5f9"/>
</svg>""",
    },
    "frame": {
        "slug": "frame",
        "name": "Frame",
        "tagline": "Automated video scripting, assembly, and attribution studio.",
        "archetype": "Single Creative Noun",
        "mark_metaphor": "Precision cinema viewfinder corners and balanced play prism",
        "typography": {"display": "Inter", "sans": "Inter", "mono": "JetBrains Mono"},
        "palette_dark": {"bg": "#090a0f", "surface": "#12151e", "elevated": "#1a1f2c", "ink": "#f1f5f9", "signal": "#f59e0b"},
        "palette_light": {"bg": "#f5f4f0", "surface": "#ffffff", "elevated": "#eceae3", "ink": "#111827", "signal": "#b45309"},
        "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" fill="none">
  <rect width="64" height="64" rx="14" fill="#12151e"/>
  <path d="M13 24V15h9M42 15h9v9M51 40v9h-9M22 49h-9v-9" stroke="#f1f5f9" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>
  <path d="M26 22l16 10-16 10V22z" fill="#f59e0b"/>
</svg>""",
    },
}

_ALIASES = {"apexaudit": "outreachaudit", "forgelaunch": "foundry", "flowforge": "frame"}


def get_brand_kit(slug: str) -> dict[str, Any]:
    key = _ALIASES.get(slug.lower(), slug.lower())
    return BRAND_KITS.get(key, BRAND_KITS["foundry"])


def get_brand_svg(slug: str) -> str:
    return str(get_brand_kit(slug)["svg"])


def list_brand_kits() -> list[dict[str, Any]]:
    return list(BRAND_KITS.values())


def generate_client_emblem_svg(business_name: str, domain: str, archetype: str = "b2b_agency", accent: str = "#10b981") -> str:
    """Deterministically generate a bespoke geometric SVG mark for any audited prospect domain."""
    digest = hashlib.sha256(f"{domain}:{archetype}".encode("utf-8")).digest()
    motif = digest[0] % 6
    initial = html_lib.escape((business_name.strip()[:1] or "B").upper())
    safe_accent = accent if accent.startswith("#") and len(accent) in (4, 7) else "#10b981"

    shapes = [
        f'<polygon points="32,8 54,21 54,43 32,56 10,43 10,21" stroke="{safe_accent}" stroke-width="3" fill="{safe_accent}" fill-opacity="0.14"/>'
        f'<path d="M20 38L32 18l12 20" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>',
        f'<rect x="10" y="10" width="44" height="44" rx="12" fill="{safe_accent}" fill-opacity="0.14" stroke="{safe_accent}" stroke-width="2.5"/>'
        f'<path d="M18 42V22h8l6 10 6-10h8v20" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>',
        f'<circle cx="32" cy="32" r="22" stroke="{safe_accent}" stroke-width="3" fill="{safe_accent}" fill-opacity="0.1"/>'
        f'<path d="M20 32a12 12 0 1 1 24 0" stroke="currentColor" stroke-width="3" stroke-linecap="round"/>'
        f'<circle cx="32" cy="40" r="4" fill="{safe_accent}"/>',
        f'<path d="M12 46L32 12l20 34H12z" stroke="{safe_accent}" stroke-width="3" stroke-linejoin="round" fill="{safe_accent}" fill-opacity="0.12"/>'
        f'<path d="M23 46l9-16 9 16" stroke="currentColor" stroke-width="2.5" stroke-linejoin="round"/>',
        f'<rect x="11" y="11" width="19" height="19" rx="4" fill="{safe_accent}"/>'
        f'<rect x="34" y="11" width="19" height="19" rx="4" fill="currentColor" fill-opacity="0.2"/>'
        f'<rect x="11" y="34" width="19" height="19" rx="4" fill="currentColor" fill-opacity="0.2"/>'
        f'<rect x="34" y="34" width="19" height="19" rx="9.5" stroke="{safe_accent}" stroke-width="3"/>',
        f'<path d="M14 20h36l-8 24H22L14 20z" stroke="{safe_accent}" stroke-width="3" stroke-linejoin="round" fill="{safe_accent}" fill-opacity="0.12"/>'
        f'<text x="32" y="39" text-anchor="middle" font-family="Inter,sans-serif" font-weight="800" font-size="18" fill="currentColor">{initial}</text>',
    ]
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" fill="none" '
        f'width="36" height="36" aria-label="{html_lib.escape(business_name)} logo mark">{shapes[motif]}</svg>'
    )
