export interface ProspectLead {
  business_name: string;
  url: string;
  domain: string;
  niche: string;
  city: string;
  phone: string;
  email: string;
  source: string;
}

export interface AuditFlaw {
  vector: string;
  severity: "CRITICAL" | "HIGH" | "MEDIUM" | "LOW" | string;
  title: string;
  detail: string;
  fix_module: string;
  est_monthly_leak_usd: number;
}

export interface SpiderWebAudit {
  url: string;
  spiderweb_score: number;
  grade: string;
  projected_webrebuild_score: number;
  vector_scores: Record<string, number>;
  flaw_count: number;
  ui_flaws: Array<{
    axis: string;
    severity: string;
    title: string;
    recommendation: string;
  }>;
}

export interface ArchetypeOption {
  id: string;
  label: string;
  default_theme: string;
}

export interface PresetOption {
  id: string;
  label: string;
  short: string;
  default_theme: string;
  desc: string;
}

export interface AuditRecord {
  audit_id: string;
  share_token: string;
  audited_at: string;
  url: string;
  domain: string;
  http_status: number;
  ttfb_ms: number;
  payload_kb: number;
  overall_score: number;
  projected_after_score: number;
  grade: string;
  vector_scores: Record<string, number>;
  detected_stack: string[];
  detected_archetype?: string;
  recommended_preset?: string;
  selected_archetype?: string;
  selected_preset?: string;
  spiderweb_ui?: SpiderWebAudit;
  flaw_count: number;
  critical_count: number;
  flaws: AuditFlaw[];
  roi_usd: {
    currency: string;
    estimated_monthly_leak_usd: number;
    estimated_annual_leak_usd: number;
    recommended_package: {
      name: string;
      one_time_usd: number;
      monthly_retainer_usd: number;
      payback_days: number;
    };
  };
  brand_profile: {
    business_name: string;
    niche: string;
    headline: string;
    description: string;
    email: string;
    phone: string;
    services: string[];
  };
}

export interface FixForgeBundle {
  audit_id: string;
  share_token: string;
  engine?: string;
  active_archetype?: string;
  active_archetype_label?: string;
  active_preset?: string;
  active_preset_label?: string;
  active_theme?: string;
  spiderweb_after_score?: number;
  available_archetypes?: ArchetypeOption[];
  available_presets?: PresetOption[];
  module_a_fixed_site_html: string;
  module_b_chatbot_embed: string;
  module_c_analytics_embed: string;
  module_d_seo_patch: {
    json_ld_schema: string;
    sitemap_xml: string;
    robots_txt: string;
  };
}

export interface DealRecord {
  deal_id: string;
  audit_id: string;
  share_token: string;
  business_name: string;
  domain: string;
  url: string;
  email: string;
  score: number;
  after_score: number;
  est_value_usd: number;
  retainer_usd: number;
  stage: string;
  selected_preset?: string;
  selected_archetype?: string;
  outreach_approved: boolean;
  chatbot_leads_captured: number;
  updated_at: string;
}

export interface OutreachDraft {
  status: string;
  human_approval_required: boolean;
  recipient_email: string;
  recipient_phone: string;
  email_subject: string;
  email_body: string;
  whatsapp_message: string;
  linkedin_dm: string;
}

export interface AgencyBrand {
  agency_name: string;
  sender_name: string;
  accent_color: string;
  opt_out_email: string;
}

export interface USDProposal {
  proposal_id: string;
  currency: string;
  agency_name: string;
  client_name: string;
  domain: string;
  current_score: number;
  target_score: number;
  one_time_build_usd: number;
  deposit_50pct_usd: number;
  monthly_retainer_usd: number;
  deliverables: string[];
}
