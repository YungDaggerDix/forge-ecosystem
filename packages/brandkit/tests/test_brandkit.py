"""Tests for Atelier BrandKit Registry & SVG Logo Geometry."""

from __future__ import annotations

from packages.brandkit import (
    BRAND_KITS,
    generate_client_emblem_svg,
    get_brand_kit,
    get_brand_svg,
    list_brand_kits,
)


def test_official_brand_kits_and_svg_geometry() -> None:
    kits = list_brand_kits()
    assert len(kits) == 6
    assert {"foundry", "outreachaudit", "alphadesk", "macropulse", "chartforge", "frame"} == set(BRAND_KITS.keys())

    # Alias resolution preserves backward compatibility
    assert get_brand_kit("apexaudit")["name"] == "OutreachAudit"
    assert get_brand_kit("forgelaunch")["name"] == "Foundry"
    assert get_brand_kit("flowforge")["name"] == "Frame"

    for kit in kits:
        svg = get_brand_svg(kit["slug"])
        assert svg.startswith("<svg") and 'viewBox="0 0 64 64"' in svg
        assert svg.count("<path") + svg.count("<rect") + svg.count("<circle") + svg.count("<ellipse") >= 3
        assert "palette_dark" in kit and "palette_light" in kit


def test_client_emblems_deterministic_and_unique() -> None:
    e1 = generate_client_emblem_svg("Alpha Dental", "alpha-dental.example", "dental_medical", "#0ea5e9")
    e1_again = generate_client_emblem_svg("Alpha Dental", "alpha-dental.example", "dental_medical", "#0ea5e9")
    assert e1 == e1_again
    assert e1.startswith("<svg") and "Alpha Dental" in e1

    # Across 12 domains, multiple distinct geometric motifs are selected
    distinct = {
        generate_client_emblem_svg(f"Studio {i}", f"studio-{i}.example", "dental_medical", "#10b981")
        for i in range(12)
    }
    assert len(distinct) >= 4
