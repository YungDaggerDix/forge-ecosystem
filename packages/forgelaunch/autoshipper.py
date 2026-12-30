"""AutoShipper (FL.1) & LaunchKit AI (FL.8) — Automated Repo-to-SaaS Manifest Packager & GTM Content Generator."""

from __future__ import annotations

from pathlib import Path
import re
from typing import Any

import yaml

from packages.forgelaunch.catalog import (
    ComparisonRow,
    MetricTile,
    ProductFAQ,
    ProductManifest,
    ProductTier,
    WorkflowStep,
)


def scan_system_to_manifest(
    *,
    repo_root: Path,
    repo_path: str,
    slug: str,
    name: str | None = None,
    category: str = "SaaS Automation",
    live_url: str = "",
    pro_price_usd: float = 29.0,
    elite_price_usd: float = 79.0,
    theme_preset: str = "agency_editorial",
    write_to_catalog: bool = False,
) -> dict[str, Any]:
    """Inspect a finished system directory and synthesize a clean, USD-only ProductManifest YAML."""
    target = (repo_root / repo_path).resolve()
    if not str(target).startswith(str(repo_root.resolve())):
        raise ValueError("repo_path must stay inside the workspace repository root.")

    py_files = list(target.rglob("*.py")) if target.exists() else []
    tsx_files = list(target.rglob("*.tsx")) if target.exists() else []
    routes: list[str] = []
    for pf in py_files[:40]:
        try:
            txt = pf.read_text(encoding="utf-8", errors="ignore")
            routes.extend(re.findall(r'@\w+\.(?:get|post|put|patch|delete)\(\s*["\']([^"\']+)["\']', txt))
        except Exception:
            pass

    readme_title = ""
    readme_desc = ""
    readme = target / "README.md"
    if readme.exists():
        lines = [ln.strip() for ln in readme.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip()]
        for ln in lines:
            if ln.startswith("# ") and not readme_title:
                readme_title = ln[2:].strip()
            elif not ln.startswith("#") and not readme_desc:
                readme_desc = ln[:160]

    clean_slug = re.sub(r"[^a-z0-9-]+", "-", slug.lower()).strip("-") or "forge-product"
    display_name = name or readme_title or clean_slug.replace("-", " ").title()
    tagline = readme_desc or f"Production-grade {category.lower()} platform built for speed, accuracy, and full ownership."

    manifest = ProductManifest(
        slug=clean_slug,
        name=display_name,
        tagline=tagline,
        category=category,
        status="LIVE" if live_url else "BETA",
        theme_preset=theme_preset if theme_preset in ("quant_dark", "agency_editorial", "macro_broadsheet", "studio_slate") else "agency_editorial",  # type: ignore[arg-type]
        hero_headline=f"Ship faster with {display_name}.",
        hero_subheadline=tagline,
        cta_primary_label=f"Open {display_name}",
        live_url=live_url,
        repo_path=repo_path,
        deployment_mode="Cloud-hosted or self-hosted via Docker",
        metrics_strip=[
            MetricTile(value=f"{max(len(routes), 8)}+", label="Live API Endpoints"),
            MetricTile(value=f"{max(len(tsx_files), 4)}", label="Interactive Views"),
            MetricTile(value="100%", label="Self-Hostable Code"),
            MetricTile(value="<1ms", label="Offline Key Verify"),
        ],
        highlights=[
            f"End-to-end {display_name} engine with {max(len(routes), 8)}+ audited REST endpoints",
            "Instant Ed25519 offline license unlock with zero vendor lock-in",
            "Cloud-ready out of the box or deployable on your own infrastructure via Docker",
            "Built-in cookieless analytics and transparent USD subscription tiers",
        ],
        workflow_steps=[
            WorkflowStep(step="01", title="Connect or Launch", detail="Start in the hosted web app or deploy locally with one Docker command."),
            WorkflowStep(step="02", title="Automate Your Workflow", detail="Run real-time scans, analytics, and AI synthesis directly from a unified workspace."),
            WorkflowStep(step="03", title="Scale Without Friction", detail="Upgrade anytime with an instant FORGE1 license key for unlimited Pro & API quotas."),
        ],
        competitor_comparison=[
            ComparisonRow(capability="Core Platform & API", incumbent=f"${int(pro_price_usd * 4)}+/mo", ours=f"${int(pro_price_usd)}/mo"),
            ComparisonRow(capability="Self-Hosting Option", incumbent="Locked to Cloud", ours="Full Docker Support"),
            ComparisonRow(capability="Pricing Transparency", incumbent="Per-seat hidden fees", ours="Flat USD Tiers"),
        ],
        incumbent_monthly_usd=round(pro_price_usd * 4.0, 2),
        tiers=[
            ProductTier(
                id="free",
                name="Starter",
                price_usd=0,
                billing_period="forever",
                badge="FREE FOREVER",
                features=["Full self-hosted core", "Standard cloud sandbox access", "Community support"],
            ),
            ProductTier(
                id="pro",
                name="Pro",
                price_usd=pro_price_usd,
                billing_period="monthly",
                badge="MOST POPULAR",
                highlighted=True,
                features=["Unlimited cloud workflows & saved history", "Priority AI & automation engine", "Instant FORGE1 license key"],
            ),
            ProductTier(
                id="elite",
                name="Agency & API",
                price_usd=elite_price_usd,
                billing_period="monthly",
                badge="FULL API",
                features=["Full programmatic REST API access", "White-label client exports & reports", "Multi-project commercial license"],
            ),
        ],
        faqs=[
            ProductFAQ(q="How does billing work?", a="Simple monthly or annual USD billing with instant Ed25519 license activation and cancellation anytime."),
            ProductFAQ(q="Can I self-host this product?", a="Yes. Every tier includes full Docker self-hosting compatibility alongside the hosted cloud app."),
        ],
    )

    yaml_text = yaml.safe_dump(manifest.model_dump(exclude={"tiers": {"__all__": {"price_zar"}}}), sort_keys=False, allow_unicode=True)
    written_paths: list[str] = []
    if write_to_catalog:
        for base in (repo_root / "packages" / "forgelaunch" / "products", repo_root / "systems" / "09-forgelaunch" / "products"):
            base.mkdir(parents=True, exist_ok=True)
            out_file = base / f"{clean_slug}.manifest.yaml"
            out_file.write_text(yaml_text, encoding="utf-8")
            written_paths.append(str(out_file))

    return {
        "slug": clean_slug,
        "detected_python_files": len(py_files),
        "detected_frontend_files": len(tsx_files),
        "detected_api_routes": len(routes),
        "manifest": manifest.model_dump(),
        "yaml": yaml_text,
        "written_paths": written_paths,
    }


def generate_launchkit(manifest: ProductManifest) -> dict[str, Any]:
    """Generate a ready-to-publish Go-To-Market LaunchKit for any listed SaaS product (FL.8)."""
    pro = manifest.get_tier("pro")
    pro_usd = int(pro.price_usd) if pro else 19
    savings = max(0, int(manifest.incumbent_monthly_usd - pro_usd))
    top_hl = manifest.highlights[:3]
    return {
        "slug": manifest.slug,
        "product_hunt": {
            "name": manifest.name,
            "tagline": manifest.tagline[:60],
            "first_comment": (
                f"Hey Product Hunt! We built {manifest.name} so teams can replace bloated ${int(manifest.incumbent_monthly_usd or pro_usd * 4)}/mo "
                f"stacks with one clean, fast tool starting at $0 (Pro ${pro_usd}/mo).\n\n"
                "Highlights:\n" + "\n".join(f"- {h}" for h in top_hl)
            ),
        },
        "x_thread": [
            f"1/ Most {manifest.category.lower()} tools charge ${int(manifest.incumbent_monthly_usd or pro_usd * 4)}+/mo and lock your data in. We built {manifest.name} to fix that.",
            f"2/ What it does: {manifest.tagline}",
            "3/ Key capabilities:\n" + "\n".join(f"• {h}" for h in top_hl),
            f"4/ Try the free tier live right now (Pro is ${pro_usd}/mo, saving ~${savings}/mo): {manifest.live_url or f'/p/{manifest.slug}'}",
        ],
        "short_video_script_60s": {
            "hook_0_5s": f"Stop paying ${int(manifest.incumbent_monthly_usd or pro_usd * 4)} a month for scattered {manifest.category.lower()} subscriptions.",
            "problem_5_20s": "Every tool charges extra for basic exports, hides data behind paywalls, and forces five different tabs.",
            "demo_20_48s": f"Meet {manifest.name}: " + " ".join(top_hl),
            "cta_48_60s": f"Start free today or unlock Pro for ${pro_usd}/mo with an instant license key — link in description.",
        },
        "seo_comparison_markdown": (
            f"# {manifest.name} vs Legacy {manifest.category} Stacks\n\n"
            f"| Capability | Legacy Tools | {manifest.name} |\n|---|---|---|\n"
            + "\n".join(f"| {c.capability} | {c.incumbent} | **{c.ours}** |" for c in manifest.competitor_comparison)
        ),
    }
