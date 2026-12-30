"""ForgeCatalog v2 — USD-Only Declarative YAML Product Manifest Parser & Bespoke Landing Page Metadata."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field


class ProductTier(BaseModel):
    id: Literal["free", "pro", "elite"]
    name: str
    price_usd: float = Field(ge=0)
    price_zar: float = Field(default=0.0, ge=0)  # legacy compatibility only; UI & checkout are 100% USD
    billing_period: Literal["forever", "monthly", "annual"] = "monthly"
    badge: str = ""
    highlighted: bool = False
    features: list[str] = Field(default_factory=list)

    def annual_price(self, discount_pct: float = 20.0) -> float:
        if self.price_usd <= 0 or self.billing_period == "forever":
            return 0.0
        return round(self.price_usd * 12 * (1.0 - discount_pct / 100.0), 2)

    def monthly_if_annual(self, discount_pct: float = 20.0) -> float:
        if self.price_usd <= 0 or self.billing_period == "forever":
            return 0.0
        return round(self.price_usd * (1.0 - discount_pct / 100.0), 2)


class ProductFAQ(BaseModel):
    q: str
    a: str


class MetricTile(BaseModel):
    value: str
    label: str


class ComparisonRow(BaseModel):
    capability: str
    incumbent: str
    ours: str


class WorkflowStep(BaseModel):
    step: str
    title: str
    detail: str


class ProductManifest(BaseModel):
    slug: str
    name: str
    tagline: str
    category: str = "Software"
    status: Literal["LIVE", "BETA", "COMING_SOON"] = "LIVE"
    theme_preset: Literal["quant_dark", "agency_editorial", "macro_broadsheet", "studio_slate", "cinema_studio"] = "quant_dark"
    hero_headline: str = ""
    hero_subheadline: str = ""
    cta_primary_label: str = "Launch App"
    live_url: str = ""
    repo_path: str = ""
    deployment_mode: str = "Cloud-hosted or self-hosted via Docker"
    metrics_strip: list[MetricTile] = Field(default_factory=list)
    highlights: list[str] = Field(default_factory=list)
    workflow_steps: list[WorkflowStep] = Field(default_factory=list)
    competitor_comparison: list[ComparisonRow] = Field(default_factory=list)
    incumbent_monthly_usd: float = 0.0
    tiers: list[ProductTier] = Field(default_factory=list)
    faqs: list[ProductFAQ] = Field(default_factory=list)

    def get_tier(self, tier_id: str) -> ProductTier | None:
        tid = tier_id.lower()
        return next((t for t in self.tiers if t.id == tid), None)


def default_products_dir() -> Path:
    here = Path(__file__).resolve()
    candidates = [
        here.parent / "products",
        here.parents[2] / "systems" / "09-forgelaunch" / "products",
    ]
    for c in candidates:
        if c.exists():
            return c
    return candidates[-1]


class ForgeCatalog:
    """Loads and indexes every *.manifest.yaml file (USD-only global catalog)."""

    def __init__(self, products_dir: Path | None = None) -> None:
        self.products_dir = products_dir or default_products_dir()
        self._manifests: dict[str, ProductManifest] = {}
        self.reload()

    def reload(self) -> list[ProductManifest]:
        loaded: dict[str, ProductManifest] = {}
        if self.products_dir.exists():
            for path in sorted(self.products_dir.glob("*.manifest.yaml")):
                raw = yaml.safe_load(path.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    manifest = ProductManifest.model_validate(raw)
                    loaded[manifest.slug] = manifest
        priority = {"alphadesk": 0, "outreachaudit": 1, "macropulse": 2, "chartforge": 3}
        ordered = sorted(loaded.values(), key=lambda m: (priority.get(m.slug, 9), m.name))
        self._manifests = {m.slug: m for m in ordered}
        return ordered

    def list_products(self) -> list[ProductManifest]:
        return list(self._manifests.values())

    def get_product(self, slug: str) -> ProductManifest | None:
        aliases = {"apexaudit": "outreachaudit", "flowforge": "frame"}
        key = slug.lower()
        return self._manifests.get(aliases.get(key, key)) or self._manifests.get(key)
