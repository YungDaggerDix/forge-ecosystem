export interface ProductTier {
  id: "free" | "pro" | "elite";
  name: string;
  price_usd: number;
  billing_period: string;
  badge: string;
  highlighted: boolean;
  features: string[];
}

export interface ProductManifest {
  slug: string;
  name: string;
  tagline: string;
  category: string;
  status: string;
  theme_preset: "quant_dark" | "agency_editorial" | "macro_broadsheet" | "studio_slate" | "cinema_studio";
  hero_headline: string;
  hero_subheadline: string;
  cta_primary_label: string;
  live_url: string;
  repo_path: string;
  deployment_mode: string;
  incumbent_monthly_usd: number;
  metrics_strip: { value: string; label: string }[];
  highlights: string[];
  workflow_steps: { step: string; title: string; detail: string }[];
  competitor_comparison: { capability: string; incumbent: string; ours: string }[];
  tiers: ProductTier[];
  faqs: { q: string; a: string }[];
}

export interface AllAccessBundle {
  slug: string;
  name: string;
  price_usd: number;
  annual_monthly_usd: number;
  description: string;
}

export interface CatalogResponse {
  currency: "USD";
  products: ProductManifest[];
  all_access_bundle: AllAccessBundle;
  gatekeeper: {
    currency: string;
    primary_provider: string;
    fallback_provider: string;
    persistence_backend: string;
    license_public_key: string;
    entitlements_issued: number;
  };
}

declare global {
  interface Window {
    forgePulse?: (event: string, meta?: Record<string, unknown> | string) => void;
  }
}
