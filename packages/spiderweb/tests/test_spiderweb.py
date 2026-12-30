"""Comprehensive tests for SpiderWeb 10-Industry x 4-Preset WebRebuild Engine & Anti-AI Audit Rubric."""

from __future__ import annotations

from packages.spiderweb import (
    ARCHETYPES,
    PRESETS,
    compile_webrebuild_site,
    default_preset_for_domain,
    spiderweb_audit_html,
)


LEGACY_BAD_HTML = """<html><head><title>Home</title></head><body><table><tr><td>Old Site</td></tr></table><p>Call us.</p></body></html>"""


def _mock_audit(domain: str, name: str, niche: str) -> dict:
    return {
        "audit_id": "aud_test",
        "share_token": "tok123",
        "url": f"https://{domain}",
        "domain": domain,
        "brand_profile": {
            "business_name": name,
            "niche": niche,
            "description": f"Trusted {niche} specialists serving local clients.",
            "email": f"hello@{domain}",
            "phone": "+1 (555) 201-4400",
            "services": ["Flagship Consultation"],
        },
    }


def test_spiderweb_auditor_distinguishes_legacy_vs_webrebuild() -> None:
    bad = spiderweb_audit_html(LEGACY_BAD_HTML, "http://legacy.example")
    assert bad["spiderweb_score"] < 45
    assert bad["flaw_count"] >= 6

    rebuilt = compile_webrebuild_site(
        _mock_audit("sunburstsolar.example", "Sunburst Solar", "solar"),
        archetype="solar_energy",
        preset="obsidian",
    )
    assert rebuilt["spiderweb_after_score"] >= 94
    assert "Monthly Power Bill" in rebuilt["html"]
    assert "sw-mobile-dock" in rebuilt["html"]
    assert "sw-theme-btn" in rebuilt["html"]


def test_all_40_industry_preset_combinations_compile_clean_usd_only() -> None:
    assert len(ARCHETYPES) == 10
    assert len(PRESETS) == 4
    for aid in ARCHETYPES:
        for pid in PRESETS:
            out = compile_webrebuild_site(
                _mock_audit(f"{aid}-{pid}.example", f"{aid.title()} Co", aid),
                archetype=aid,
                preset=pid,
                proof_mode=True,
            )
            html = out["html"]
            assert out["spiderweb_after_score"] >= 92, f"{aid}/{pid} scored {out['spiderweb_after_score']}"
            assert "data-sw-calc=" in html
            assert "sw-ai-drawer" in html
            assert "ld+json" in html
            low = html.lower()
            for banned in ("5060", "ryzen", "south africa", "cipc", "pretoria", "joburg", "r499", "zar"):
                assert banned not in low, f"Banned token '{banned}' leaked into {aid}/{pid}"


def test_anti_clone_variation_across_same_industry_domains() -> None:
    from packages.spiderweb import detect_niche_archetype

    assert detect_niche_archetype("solar", "<p>Residential solar panels and storage</p>") == "solar_energy"
    domains = [
        "summitdental.example",
        "harbordental.example",
        "clearviewdental.example",
        "brightsmiledental.example",
        "oakwooddental.example",
        "meridiandental.example",
        "apexdental.example",
        "crestviewdental.example",
    ]
    assigned = {default_preset_for_domain(d) for d in domains}
    assert len(assigned) >= 3
