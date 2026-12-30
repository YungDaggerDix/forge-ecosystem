export interface OnScreenMetric {
  label: string;
  value: string;
  delta?: string;
}

export interface FrameScene {
  id: string;
  index: number;
  label: string;
  narration: string;
  word_count: number;
  start_sec: number;
  duration_sec: number;
  end_sec: number;
  visual_type: "canvas_motion" | "screen_capture" | "generative_clip" | "local_gpu";
  on_screen_metric: OnScreenMetric;
  retention_loop: string;
  retention_risk: "low" | "medium" | "high";
  readability_score: number;
  visual_prompt: string;
}

export interface HookVariant {
  id: string;
  style: string;
  text: string;
  predicted_hold_30s: number;
}

export interface RetentionPoint {
  pct_time: number;
  sec: number;
  projected_pct: number;
  niche_top10_pct: number;
  label: string;
}

export interface ShotItem {
  scene_id: string;
  scene_index: number;
  label: string;
  duration_sec: number;
  source_tier: string;
  credits_cost: number;
  canvas_alternative_available: boolean;
  tip: string;
  prompts: {
    google_flow: string;
    gemini_omni: string;
    comfyui: string;
  };
}

export interface ShotlistReport {
  project_id: string;
  shot_count: number;
  total_credits_estimated: number;
  credits_saved_by_canvas: number;
  estimated_usd_saved: number;
  shots: ShotItem[];
}

export interface ShortsCut {
  id: string;
  title: string;
  start_sec: number;
  end_sec: number;
  duration_sec: number;
  aspect: string;
  scene_labels: string[];
  opening_line: string;
  hook_score: number;
  standalone_clarity: number;
  cta_fit: number;
  composite_score: number;
  crop_box: { x: number; y: number; w: number; h: number; source: string };
  safe_zone_px: { top: number; bottom: number; right: number; left: number };
}

export interface ThumbnailGrade {
  score: number;
  grade: string;
  word_count: number;
  contrast_fg_bg: number;
  contrast_accent_bg: number;
  mobile_legibility: string;
  clutter_level: string;
  layout: string;
  tips: string[];
}

export interface ThumbnailConcept {
  id: string;
  name: string;
  layout: "split_proof" | "metric_shock" | "dark_editorial";
  headline: string;
  subtext: string;
  metric_badge: string;
  bg_hex: string;
  fg_hex: string;
  accent_hex: string;
  grade: ThumbnailGrade;
}

export interface FrameProject {
  id: string;
  title: string;
  topic: string;
  niche: string;
  format_mode: "dual" | "16:9" | "9:16";
  tone: string;
  product_slug?: string | null;
  product_name: string;
  total_duration_sec: number;
  total_words: number;
  speaking_wpm: number;
  readability_score: number;
  engine_mode: string;
  active_hook_id: string;
  hook_variants: HookVariant[];
  scenes: FrameScene[];
  projected_retention_curve: RetentionPoint[];
  shotlist?: ShotlistReport;
  shorts_cuts?: ShortsCut[];
  thumbnail_concepts?: ThumbnailConcept[];
}

export interface OutlierItem {
  title: string;
  url: string;
  views: number;
  baseline_views: number;
  outlier_multiplier: number;
  competition_index: number;
  hook_angle: string;
  published_at: string;
  source: string;
  niche: string;
  title_ctr_score: number;
  title_grade: string;
  opportunity_score: number;
  opportunity_tier: string;
  recommended_format: string;
}

export interface FoundryBrief {
  slug: string;
  name: string;
  category: string;
  niche: string;
  headline: string;
  subheadline: string;
  pro_price_usd: number;
  incumbent_monthly_usd: number;
  savings_usd?: number;
  live_url: string;
  metrics: { value: string; label: string }[];
  hook_seeds: string[];
}

export interface CreditSummary {
  monthly_budget: number;
  credits_used: number;
  credits_remaining: number;
  credits_saved_by_canvas: number;
  estimated_usd_saved: number;
  ledger: { id: string; kind: string; amount: number; label: string; ts: string }[];
}

export interface RenderJob {
  id: string;
  status: string;
  progress_pct: number;
  encoder: string;
  aspect: string;
  tts: string;
  project_id: string;
  project_title: string;
  output_path: string;
  notes: string;
  created_at: string;
  manifest?: Record<string, unknown>;
}

export interface AttributionLink {
  id: string;
  project_id: string;
  project_title: string;
  product_slug: string;
  platform: string;
  placement: string;
  utm_campaign: string;
  tracking_url: string;
  views: number;
  storefront_visits: number;
  checkout_starts: number;
  paid_licenses: number;
  revenue_usd: number;
  visit_ctr_pct: number;
  checkout_conv_pct: number;
  rpm_saas_usd: number;
}

export interface AttributionSummary {
  currency: "USD";
  totals: {
    links_count: number;
    views: number;
    storefront_visits: number;
    checkout_starts: number;
    paid_licenses: number;
    revenue_usd: number;
    rpm_saas_usd: number;
  };
  links: AttributionLink[];
}

export interface PublishPack {
  project_id: string;
  title_options: string[];
  description: string;
  chapters: string[];
  tags: string[];
  tags_csv: string;
  tags_char_count: number;
  pinned_comment: string;
  social_post: string;
}

export interface ChannelAnalysis {
  metadata: { input: string; title: string; author_name: string; source: string };
  niche: string;
  health_score: number;
  hook_hold_30s: number;
  mid_roll_slope: number;
  end_cta_retention: number;
  curve: RetentionPoint[];
  diagnostics: { window: string; severity: string; issue: string; fix: string }[];
  api_mode: string;
}
