"""ForgeCatalog — declarative YAML product.manifest.yaml parser & multi-currency tier engine."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field


class ProductTier(BaseModel):
    id: Literal["free", "pro", "elite"]
    name: str
    price_zar: float = Field(ge=0)
    price_usd: float = Field(ge=0)
    billing_period: Literal["forever", "monthly", "annual"] = "monthly"
    badge: str = ""
    highlighted: bool = False
    features: list[str] = Field(default_factory=list)

    def annual_price(self, currency: Literal["ZAR", "USD"], discount_pct: float = 20.0) -> float:
        monthly = self.price_zar if currency == "ZAR" else self.price_usd
        if monthly <= 0 or self.billing_period == "forever":
            return 0.0
        return round(monthly * 12 * (1.0 - discount_pct / 100.0), 2)


class ProductFAQ(BaseModel):
    q: str
    a: str


class ProductManifest(BaseModel):
    slug: str
    name: str
    tagline: str
    category: str = "Software"
    status: Literal["LIVE", "BETA", "COMING_SOON"] = "LIVE"
    live_url: str = ""
    repo_path: str = ""
    local_hardware_target: str = ""
    highlights: list[str] = Field(default_factory=list)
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
    """Loads and indexes every *.manifest.yaml file."""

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
        # Prioritize flagship alphadesk first
        ordered = sorted(loaded.values(), key=lambda m: (0 if m.slug == "alphadesk" else 1, m.name))
        self._manifests = {m.slug: m for m in ordered}
        return ordered

    def list_products(self) -> list[ProductManifest]:
        return list(self._manifests.values())

    def get_product(self, slug: str) -> ProductManifest | None:
        return self._manifests.get(slug.lower())
