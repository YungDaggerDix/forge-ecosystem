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
