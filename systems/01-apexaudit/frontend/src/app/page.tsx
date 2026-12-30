"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  Activity,
  ArrowRight,
  Bot,
  Briefcase,
  Building2,
  Check,
  CheckCircle2,
  Copy,
  ExternalLink,
  FileCode2,
  Globe,
  KeyRound,
  Lock,
  Mail,
  Monitor,
  Moon,
  Radar,
  Search,
  Send,
  ShieldAlert,
  ShieldCheck,
  Smartphone,
  Sparkles,
  Sun,
  Tablet,
  TrendingUp,
} from "lucide-react";
import {
  AnimatedCounter,
  OutreachAuditLogo,
  SevenVectorRadarChart,
  SpiderWebAuditCard,
  SplitCurtainPreview,
} from "@/components/AuditVisuals";
import type {
  AgencyBrand,
  ArchetypeOption,
  AuditRecord,
  DealRecord,
  FixForgeBundle,
  OutreachDraft,
  PresetOption,
  ProspectLead,
  USDProposal,
} from "@/lib/types";

type WorkspaceTab = "radar" | "audit" | "webrebuild" | "outreach" | "crm" | "portal";

const SAMPLE_DENTAL_HTML = `<!DOCTYPE html>
<html>
<head><title>Home</title></head>
<body>
  <table><tr><td>Welcome to Horizon Dental & Implant Clinic</td></tr></table>
  <p>Family dentistry since 2004. Call our office during business hours.</p>
  <img src="clinic.jpg" />
  <script src="jquery-1.11.min.js"></script>
</body>
</html>`;

const SAMPLE_SOLAR_HTML = `<!DOCTYPE html>
<html>
<head><title>Solar</title></head>
<body>
  <table><tr><td>Sunburst Solar & Battery Storage</td></tr></table>
  <p>Residential solar panels and inverter installations.</p>
  <script src="jquery.min.js"></script>
</body>
</html>`;

const VECTOR_LABELS: Record<string, string> = {
  lead_conversion: "Lead Capture & Conversion",
  mobile_ux: "Mobile Responsiveness",
  speed_performance: "Speed & Core Web Vitals",
  technical_seo: "Technical SEO & Schema",
  security_compliance: "HTTPS, Headers & Privacy",
  trust_authority: "Social Proof & Analytics",
  tech_freshness: "Modern Stack Freshness",
};

function scoreColor(score: number): string {
  if (score >= 80) return "var(--emerald)";
  if (score >= 55) return "var(--amber)";
  return "var(--crimson)";
}

export default function OutreachAuditStudioPage() {
  const [tab, setTab] = useState<WorkspaceTab>("audit");
  const [theme, setTheme] = useState<"dark" | "light">("dark");
  const [scrolled, setScrolled] = useState(false);
  const [progress, setProgress] = useState(0);

  // S1.1 Prospect Radar
  const [niche, setNiche] = useState("dentist");
  const [city, setCity] = useState("Austin");
  const [prospects, setProspects] = useState<ProspectLead[]>([]);
  const [radarSource, setRadarSource] = useState("");
  const [radarLoading, setRadarLoading] = useState(false);
  const [csvText, setCsvText] = useState("");

  // S1.2 DeepAudit + SpiderWeb + S1.3 LeakCalc + S1.9 X-Ray
  const [auditUrl, setAuditUrl] = useState("https://example.com");
  const [auditNiche, setAuditNiche] = useState("dentist");
  const [auditBizName, setAuditBizName] = useState("");
  const [auditing, setAuditing] = useState(false);
  const [audits, setAudits] = useState<AuditRecord[]>([]);
  const [activeAudit, setActiveAudit] = useState<AuditRecord | null>(null);
  const [activeBundle, setActiveBundle] = useState<FixForgeBundle | null>(null);
  const [compUrl, setCompUrl] = useState("https://example.org");
  const [xrayResult, setXrayResult] = useState<any>(null);
  const [xrayLoading, setXrayLoading] = useState(false);

  // S1.5 WebRebuild Multi-Preset Controls
  const [archetypes, setArchetypes] = useState<ArchetypeOption[]>([]);
  const [presets, setPresets] = useState<PresetOption[]>([]);
  const [selArchetype, setSelArchetype] = useState<string>("dental_medical");
  const [selPreset, setSelPreset] = useState<string>("signature");
  const [siteTheme, setSiteTheme] = useState<"auto" | "dark" | "light">("auto");
  const [proofBanner, setProofBanner] = useState<boolean>(true);
  const [lockMsg, setLockMsg] = useState("");
  const [viewport, setViewport] = useState<"desktop" | "tablet" | "mobile">("desktop");
  const [codeTab, setCodeTab] = useState<"chatbot" | "analytics" | "jsonld" | "sitemap">("chatbot");
  const [chatInput, setChatInput] = useState("");
  const [chatLog, setChatLog] = useState<Array<{ role: "user" | "bot"; text: string }>>([]);
  const [copiedId, setCopiedId] = useState("");

  // S1.6 OutreachForge
  const [outreach, setOutreach] = useState<OutreachDraft | null>(null);
  const [outreachError, setOutreachError] = useState("");
  const [dnsDomain, setDnsDomain] = useState("outreachaudit.app");
  const [dnsResult, setDnsResult] = useState<any>(null);
  const [suppressInput, setSuppressInput] = useState("");
  const [suppressionList, setSuppressionList] = useState<string[]>([]);

  // S1.7 DealCRM + Proposals
  const [deals, setDeals] = useState<DealRecord[]>([]);
  const [stages, setStages] = useState<string[]>([]);
  const [proposal, setProposal] = useState<USDProposal | null>(null);

  // S1.8 ClientPortal + S1.10 White-Label + ForgeGate License
  const [portal, setPortal] = useState<any>(null);
  const [brandForm, setBrandForm] = useState<AgencyBrand>({
    agency_name: "OutreachAudit Studio",
    sender_name: "Alex",
    accent_color: "#10b981",
    opt_out_email: "optout@outreachaudit.app",
  });
  const [brandSaved, setBrandSaved] = useState(false);
  const [licenseKey, setLicenseKey] = useState("");
  const [licenseStatus, setLicenseStatus] = useState<any>({ tier: "free", valid: false });
  const [wlPackStatus, setWlPackStatus] = useState("");

  useEffect(() => {
    const saved = typeof window !== "undefined" ? localStorage.getItem("oa_theme") : null;
    const init = saved === "light" ? "light" : "dark";
    setTheme(init);
    document.documentElement.setAttribute("data-theme", init);
  }, []);

  const toggleTheme = () => {
    const next = theme === "dark" ? "light" : "dark";
    setTheme(next);
    document.documentElement.setAttribute("data-theme", next);
    if (typeof window !== "undefined") localStorage.setItem("oa_theme", next);
  };

  useEffect(() => {
    const onScroll = () => {
      const y = window.scrollY || 0;
      setScrolled(y > 18);
      const h = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
      setProgress(Math.min(100, (y / h) * 100));
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    onScroll();
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  const copyText = (id: string, text: string) => {
    if (typeof navigator !== "undefined" && navigator.clipboard) {
      navigator.clipboard.writeText(text).catch(() => {});
    }
    setCopiedId(id);
    setTimeout(() => setCopiedId(""), 1800);
  };

  const syncSelectionsFromAudit = (aud: AuditRecord, bundle?: FixForgeBundle | null) => {
    setSelArchetype(bundle?.active_archetype || aud.selected_archetype || aud.detected_archetype || "dental_medical");
    setSelPreset(bundle?.active_preset || aud.selected_preset || aud.recommended_preset || "signature");
    setChatLog([
      {
        role: "bot",
        text: `Hi! I'm the 24/7 AI Receptionist trained on ${aud.brand_profile.business_name}. Ask about services, USD quotes, or booking.`,
      },
    ]);
  };

  const loadReportBundle = async (token: string, arch?: string, pre?: string) => {
    try {
      const qs = new URLSearchParams();
      if (arch) qs.set("archetype", arch);
      if (pre) qs.set("preset", pre);
      const r = await fetch(`/api/outreachaudit/report/${token}${qs.toString() ? `?${qs.toString()}` : ""}`);
      if (r.ok) {
        const d = await r.json();
        setActiveBundle(d.webrebuild || d.fixforge || null);
        if (d.webrebuild?.available_archetypes) setArchetypes(d.webrebuild.available_archetypes);
        if (d.webrebuild?.available_presets) setPresets(d.webrebuild.available_presets);
        return d.webrebuild || d.fixforge;
      }
    } catch {
      // ignore
    }
    return null;
  };

  const refreshWorkspace = async () => {
    try {
      const [bpRes, aRes, dRes, pRes, sRes] = await Promise.all([
        fetch("/api/outreachaudit/catalog/blueprints"),
        fetch("/api/outreachaudit/audits"),
        fetch("/api/outreachaudit/crm/deals"),
        fetch("/api/outreachaudit/portal/summary"),
        fetch("/api/outreachaudit/outreach/suppression-list"),
      ]);
      if (bpRes.ok) {
        const bpj = await bpRes.json();
        setArchetypes(bpj.archetypes || []);
        setPresets(bpj.presets || []);
      }
      if (aRes.ok) {
        const aj = await aRes.json();
        setAudits(aj.audits || []);
        if (!activeAudit && aj.audits?.length > 0) {
          const first = aj.audits[0] as AuditRecord;
          setActiveAudit(first);
          const b = await loadReportBundle(first.share_token);
          syncSelectionsFromAudit(first, b);
        }
      }
      if (dRes.ok) {
        const dj = await dRes.json();
        setDeals(dj.deals || []);
        setStages(dj.stages || []);
      }
      if (pRes.ok) {
        const pj = await pRes.json();
        setPortal(pj);
        if (pj.agency_brand) setBrandForm(pj.agency_brand);
      }
      if (sRes.ok) {
        const sj = await sRes.json();
        setSuppressionList(sj.items || []);
      }
    } catch {
      // ignore on cold boot
    }
  };

  useEffect(() => {
    const savedKey = typeof window !== "undefined" ? localStorage.getItem("oa_license_key") || "" : "";
    if (savedKey) {
      setLicenseKey(savedKey);
      checkLicense(savedKey);
    }
    refreshWorkspace();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const checkLicense = async (key: string) => {
    const res = await fetch("/api/outreachaudit/license/status", {
      headers: key ? { "X-Forge-License": key } : {},
    });
    if (res.ok) {
      const data = await res.json();
      setLicenseStatus(data);
      if (typeof window !== "undefined") localStorage.setItem("oa_license_key", key);
    }
  };

  const handleDiscover = async (e: React.FormEvent) => {
    e.preventDefault();
    setRadarLoading(true);
    try {
      const res = await fetch("/api/outreachaudit/prospects/discover", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ niche, city, limit: 10 }),
      });
      if (res.ok) {
        const data = await res.json();
        setProspects(data.prospects || []);
        setRadarSource(data.source || "");
      }
    } finally {
      setRadarLoading(false);
    }
  };

  const handleImportCsv = async () => {
    if (!csvText.trim()) return;
    const res = await fetch("/api/outreachaudit/prospects/import-csv", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ csv_text: csvText, default_niche: niche, default_city: city }),
    });
    if (res.ok) {
      const data = await res.json();
      setProspects((prev) => [...(data.prospects || []), ...prev]);
      setRadarSource("bulk_import");
      setCsvText("");
    }
  };

  const runAudit = async (opts?: { url?: string; niche?: string; business_name?: string; html_override?: string }) => {
    setAuditing(true);
    setOutreach(null);
    setOutreachError("");
    setXrayResult(null);
    setLockMsg("");
    try {
      const res = await fetch("/api/outreachaudit/audit", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          url: opts?.url || auditUrl,
          niche: opts?.niche || auditNiche,
          business_name: opts?.business_name ?? auditBizName,
          html_override: opts?.html_override ?? null,
          ttfb_ms_override: opts?.html_override ? 2280.0 : 900.0,
        }),
      });
      if (res.ok) {
        const data = await res.json();
        const b = data.webrebuild || data.fixforge;
        setActiveAudit(data.audit);
        setActiveBundle(b);
        syncSelectionsFromAudit(data.audit, b);
        setTab("audit");
        await refreshWorkspace();
      }
    } finally {
      setAuditing(false);
    }
  };

  const lockPresetForClient = async () => {
    if (!activeAudit) return;
    const res = await fetch(`/api/outreachaudit/report/${activeAudit.share_token}/preset`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ archetype: selArchetype, preset: selPreset }),
    });
    if (res.ok) {
      setLockMsg(`Locked ${selPreset.toUpperCase()} (${selArchetype}) onto /r/${activeAudit.share_token}`);
      setTimeout(() => setLockMsg(""), 3000);
      await loadReportBundle(activeAudit.share_token, selArchetype, selPreset);
      refreshWorkspace();
    }
  };

  const runCompetitorXRay = async () => {
    if (!activeAudit || !compUrl.trim()) return;
    setXrayLoading(true);
    try {
      const res = await fetch("/api/outreachaudit/audit/competitor-xray", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          prospect_audit_id: activeAudit.audit_id,
          competitor_urls: [compUrl.trim()],
          niche: activeAudit.brand_profile.niche,
        }),
      });
      if (res.ok) setXrayResult(await res.json());
    } finally {
      setXrayLoading(false);
    }
  };

  const sendChat = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeAudit || !chatInput.trim()) return;
    const q = chatInput.trim();
    setChatInput("");
    setChatLog((prev) => [...prev, { role: "user", text: q }]);
    const res = await fetch(`/api/outreachaudit/chatbot/${activeAudit.share_token}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: q }),
    });
    if (res.ok) {
      const d = await res.json();
      setChatLog((prev) => [...prev, { role: "bot", text: d.reply }]);
      refreshWorkspace();
    }
  };

  const generateOutreach = async () => {
    if (!activeAudit) return;
    setOutreachError("");
    const origin = typeof window !== "undefined" ? window.location.origin : "https://apexaudit-web-547694679981.europe-west2.run.app";
    const res = await fetch("/api/outreachaudit/outreach/draft", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ audit_id: activeAudit.audit_id, share_base_url: origin }),
    });
    if (res.ok) {
      setOutreach(await res.json());
    } else {
      const err = await res.json().catch(() => ({ detail: "Unable to draft outreach" }));
      setOutreachError(err.detail || "Unable to draft outreach");
      setOutreach(null);
    }
  };

  const approveOutreachForActive = async () => {
    if (!activeAudit) return;
    const deal = deals.find((d) => d.audit_id === activeAudit.audit_id);
    if (!deal) return;
    await fetch(`/api/outreachaudit/crm/deals/${deal.deal_id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ stage: "OUTREACH_APPROVED", outreach_approved: true }),
    });
    refreshWorkspace();
  };

  const checkDns = async () => {
    const res = await fetch(`/api/outreachaudit/outreach/dns-check?domain=${encodeURIComponent(dnsDomain)}`);
    if (res.ok) setDnsResult(await res.json());
  };

  const addSuppression = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!suppressInput.trim()) return;
    const res = await fetch("/api/outreachaudit/outreach/suppress", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email_or_domain: suppressInput.trim() }),
    });
    if (res.ok) {
      setSuppressInput("");
      refreshWorkspace();
    }
  };

  const updateDealStage = async (dealId: string, stage: string) => {
    await fetch(`/api/outreachaudit/crm/deals/${dealId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ stage }),
    });
    refreshWorkspace();
  };

  const openProposal = async (dealId: string) => {
    const res = await fetch(`/api/outreachaudit/crm/deals/${dealId}/proposal`);
    if (res.ok) setProposal(await res.json());
  };

  const saveBrand = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await fetch("/api/outreachaudit/brand", {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(brandForm),
    });
    if (res.ok) {
      setBrandSaved(true);
      setTimeout(() => setBrandSaved(false), 2000);
      refreshWorkspace();
    }
  };

  const testWhiteLabelPack = async () => {
    if (!activeAudit) {
      setWlPackStatus("Run at least one website audit first to test Pro White-Label Pack export.");
      return;
    }
    const res = await fetch(`/api/outreachaudit/pro/whitelabel-pack/${activeAudit.share_token}`, {
      headers: licenseKey ? { "X-Forge-License": licenseKey } : {},
    });
    if (res.ok) {
      const data = await res.json();
      setWlPackStatus(`Unlocked (${data.entitlement_tier.toUpperCase()}) — White-label pack ready for ${data.white_label_agency}.`);
    } else if (res.status === 402) {
      setWlPackStatus("HTTP 402 — Pro or All-Access FORGE1 license required. Mint a key on Foundry.");
    } else {
      setWlPackStatus(`Error ${res.status}`);
    }
  };

  const shareOrigin = typeof window !== "undefined" ? window.location.origin : "";
  const shareUrl = activeAudit ? `${shareOrigin}/r/${activeAudit.share_token}` : "";
  const previewSrc = activeAudit
    ? `/api/outreachaudit/preview/${activeAudit.share_token}.html?archetype=${encodeURIComponent(selArchetype)}&preset=${encodeURIComponent(selPreset)}&proof=${proofBanner ? "1" : "0"}${siteTheme !== "auto" ? `&theme=${siteTheme}` : ""}`
    : "";
  const vpWidth: number | "100%" = viewport === "mobile" ? 390 : viewport === "tablet" ? 768 : "100%";

  return (
    <div style={{ minHeight: "100vh", display: "flex", flexDirection: "column" }}>
      <div className="oa-progress" style={{ width: `${progress}%` }} />

      <header className={`aa-header ${scrolled ? "scrolled" : ""}`}>
        <div className="aa-shell aa-header-inner">
          <div className="aa-brand">
            <OutreachAuditLogo size={34} />
            <div>
              <div style={{ fontWeight: 800, fontSize: 15, letterSpacing: "-0.02em", lineHeight: 1.1 }}>
                {brandForm.agency_name || "OutreachAudit"}
              </div>
              <div className="mono" style={{ fontSize: 10.5, color: "var(--muted)" }}>
                WebRebuild · 10×4 Studio · USD
              </div>
            </div>
          </div>

          <nav className="aa-nav" aria-label="Workspace Navigation">
            {[
              { id: "radar", label: "Prospect Radar", icon: Radar },
              { id: "audit", label: "7-Vector + SpiderWeb", icon: Activity },
              { id: "webrebuild", label: "WebRebuild Studio", icon: FileCode2 },
              { id: "outreach", label: "Outreach Queue", icon: Mail },
              { id: "crm", label: "Deal CRM", icon: Briefcase },
              { id: "portal", label: "Portal & Brand", icon: Building2 },
            ].map((item) => {
              const Icon = item.icon;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => {
                    setTab(item.id as WorkspaceTab);
                    refreshWorkspace();
                  }}
                  className={`aa-tab ${tab === item.id ? "active" : ""}`}
                >
                  <Icon size={14} />
                  {item.label}
                </button>
              );
            })}
          </nav>

          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <button
              type="button"
              id="btn-oa-theme"
              onClick={toggleTheme}
              aria-label="Toggle dark or light mode"
              className="aa-btn aa-btn-outline"
              style={{ width: 36, height: 36, minHeight: 36, padding: 0 }}
            >
              {theme === "dark" ? <Sun size={15} /> : <Moon size={15} />}
            </button>
            <span className={`aa-badge ${licenseStatus.valid ? "badge-good" : "badge-medium"}`}>
              <KeyRound size={11} />
              {licenseStatus.valid ? `${String(licenseStatus.tier).toUpperCase()}` : "FREE"}
            </span>
          </div>
        </div>
      </header>

      <main className="aa-shell" style={{ flex: 1, paddingTop: 26, paddingBottom: 64 }}>
        {/* Architectural Hero Strip */}
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "flex-end",
            flexWrap: "wrap",
            gap: 16,
            marginBottom: 22,
            paddingBottom: 18,
            borderBottom: "1px solid var(--border)",
          }}
        >
          <div>
            <h1 className="serif" style={{ fontSize: "clamp(26px, 3.2vw, 38px)", fontWeight: 600, letterSpacing: "-0.025em", lineHeight: 1.08 }}>
              Find revenue leaks. Ship 4 distinct rebuilds before pitching.
            </h1>
            <p style={{ color: "var(--muted)", fontSize: 14.5, marginTop: 6, maxWidth: 740 }}>
              Every audit runs our 7-vector technical scanner plus the SpiderWeb UI &amp; Anti-AI visual layer—then compiles 40 unique niche website presets with live calculators and a 24/7 AI concierge.
            </p>
          </div>
          {activeAudit && (
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
              <span className="mono" style={{ fontSize: 12, color: "var(--muted)" }}>
                <strong style={{ color: "var(--ink)" }}>{activeAudit.domain}</strong> · {activeAudit.overall_score}/100
              </span>
              <Link href={`/r/${activeAudit.share_token}`} target="_blank" className="aa-btn aa-btn-emerald" style={{ fontSize: 12.5 }}>
                Client Proof Page <ExternalLink size={13} />
              </Link>
            </div>
          )}
        </div>

        {/* TAB 1: S1.1 PROSPECT RADAR */}
        {tab === "radar" && (
          <div className="oa-fade-in" style={{ display: "grid", gap: 20 }}>
            <div className="aa-grid-2">
              <form onSubmit={handleDiscover} className="aa-card">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
                  <h2 style={{ fontSize: 16, fontWeight: 700 }}>S1.1 OpenStreetMap Local Business Radar</h2>
                  <span className="aa-badge badge-good">$0 Keyless</span>
                </div>
                <p style={{ fontSize: 13.5, color: "var(--muted)", marginBottom: 14 }}>
                  Discover real businesses with websites via Nominatim + Overpass and launch 1-click technical + SpiderWeb UI audits.
                </p>
                <div className="aa-grid-2" style={{ gap: 10 }}>
                  <div>
                    <label style={{ fontSize: 12, fontWeight: 600, display: "block", marginBottom: 4 }}>Business Niche</label>
                    <input className="aa-input" value={niche} onChange={(e) => setNiche(e.target.value)} placeholder="dentist, solar, lawyer, gym..." />
                  </div>
                  <div>
                    <label style={{ fontSize: 12, fontWeight: 600, display: "block", marginBottom: 4 }}>City / Region</label>
                    <input className="aa-input" value={city} onChange={(e) => setCity(e.target.value)} placeholder="Austin, London, Miami..." />
                  </div>
                </div>
                <button type="submit" disabled={radarLoading} className="aa-btn aa-btn-emerald" style={{ marginTop: 14 }}>
                  <Search size={14} /> {radarLoading ? "Scanning OpenStreetMap..." : "Discover Local Prospects"}
                </button>
              </form>

              <div className="aa-card">
                <h2 style={{ fontSize: 16, fontWeight: 700, marginBottom: 8 }}>Bulk URL / CSV Prospect Importer</h2>
                <p style={{ fontSize: 13.5, color: "var(--muted)", marginBottom: 10 }}>
                  Paste a CSV (<code className="mono">name,url,city,email</code>) or one domain per line.
                </p>
                <textarea className="aa-textarea mono" rows={4} value={csvText} onChange={(e) => setCsvText(e.target.value)} placeholder={"https://example.com\nhttps://example.org"} />
                <button type="button" onClick={handleImportCsv} className="aa-btn aa-btn-outline" style={{ marginTop: 10 }}>
                  Import Prospects into Radar
                </button>
              </div>
            </div>

            <div className="aa-card">
              <h3 style={{ fontSize: 15, fontWeight: 700, marginBottom: 14 }}>
                Discovered Leads ({prospects.length})
                {radarSource && <span style={{ fontWeight: 500, color: "var(--muted)", fontSize: 12.5, marginLeft: 8 }}>via {radarSource}</span>}
              </h3>
              {prospects.length === 0 ? (
                <p style={{ fontSize: 13.5, color: "var(--muted)" }}>Run a city + niche search or import URLs above to populate your outreach queue.</p>
              ) : (
                <div style={{ overflowX: "auto" }}>
                  <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13.5 }}>
                    <thead>
                      <tr style={{ borderBottom: "1px solid var(--border)", textAlign: "left", color: "var(--muted)", fontSize: 11.5 }} className="mono">
                        <th style={{ padding: "8px 10px" }}>BUSINESS</th>
                        <th style={{ padding: "8px 10px" }}>WEBSITE</th>
                        <th style={{ padding: "8px 10px" }}>CITY / NICHE</th>
                        <th style={{ padding: "8px 10px", textAlign: "right" }}>ACTION</th>
                      </tr>
                    </thead>
                    <tbody>
                      {prospects.map((p, idx) => (
                        <tr key={`${p.domain}-${idx}`} style={{ borderBottom: "1px solid var(--border)" }}>
                          <td style={{ padding: 10, fontWeight: 700 }}>{p.business_name}</td>
                          <td style={{ padding: 10 }} className="mono">{p.domain}</td>
                          <td style={{ padding: 10, color: "var(--muted)" }}>{p.city} · {p.niche}</td>
                          <td style={{ padding: 10, textAlign: "right" }}>
                            <button
                              type="button"
                              disabled={auditing}
                              onClick={() => runAudit({ url: p.url, niche: p.niche, business_name: p.business_name })}
                              className="aa-btn aa-btn-emerald"
                              style={{ minHeight: 32, padding: "5px 12px", fontSize: 12.5 }}
                            >
                              Run Full Audit <ArrowRight size={13} />
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>
        )}

        {/* TAB 2: S1.2 DEEPAUDIT + SPIDERWEB UI AUDIT */}
        {tab === "audit" && (
          <div className="oa-fade-in" style={{ display: "grid", gap: 20 }}>
            <div className="aa-card">
              <div className="aa-audit-bar">
                <div>
                  <label style={{ fontSize: 12, fontWeight: 600, display: "block", marginBottom: 4 }}>Target Business Website URL</label>
                  <input className="aa-input mono" value={auditUrl} onChange={(e) => setAuditUrl(e.target.value)} placeholder="https://localbusiness.com" />
                </div>
                <div>
                  <label style={{ fontSize: 12, fontWeight: 600, display: "block", marginBottom: 4 }}>Industry Niche</label>
                  <input className="aa-input" value={auditNiche} onChange={(e) => setAuditNiche(e.target.value)} placeholder="dentist, solar, legal" />
                </div>
                <div>
                  <label style={{ fontSize: 12, fontWeight: 600, display: "block", marginBottom: 4 }}>Business Name</label>
                  <input className="aa-input" value={auditBizName} onChange={(e) => setAuditBizName(e.target.value)} placeholder="Auto-detected" />
                </div>
                <button type="button" disabled={auditing} onClick={() => runAudit()} className="aa-btn aa-btn-emerald">
                  <Activity size={14} /> {auditing ? "Scanning..." : "Run Live Audit"}
                </button>
                <div style={{ display: "flex", gap: 6 }}>
                  <button
                    type="button"
                    disabled={auditing}
                    onClick={() => {
                      setAuditUrl("http://horizondental.example");
                      setAuditNiche("dentist");
                      setAuditBizName("Horizon Dental Clinic");
                      runAudit({
                        url: "http://horizondental.example",
                        niche: "dentist",
                        business_name: "Horizon Dental Clinic",
                        html_override: SAMPLE_DENTAL_HTML,
                      });
                    }}
                    className="aa-btn aa-btn-outline"
                  >
                    <Sparkles size={14} /> Dental Demo
                  </button>
                  <button
                    type="button"
                    disabled={auditing}
                    onClick={() => {
                      setAuditUrl("http://sunburstsolar.example");
                      setAuditNiche("solar");
                      setAuditBizName("Sunburst Solar Co");
                      runAudit({
                        url: "http://sunburstsolar.example",
                        niche: "solar",
                        business_name: "Sunburst Solar Co",
                        html_override: SAMPLE_SOLAR_HTML,
                      });
                    }}
                    className="aa-btn aa-btn-outline"
                  >
                    Solar Demo
                  </button>
                </div>
              </div>
            </div>

            {activeAudit ? (
              <>
                <div className="aa-grid-4">
                  <div className="aa-card">
                    <div className="mono" style={{ fontSize: 11, color: "var(--muted)", fontWeight: 700 }}>TECHNICAL SCORE</div>
                    <div style={{ display: "flex", alignItems: "baseline", gap: 8, marginTop: 6 }}>
                      <span style={{ fontSize: 36, fontWeight: 800, color: scoreColor(activeAudit.overall_score) }}>
                        <AnimatedCounter value={activeAudit.overall_score} />
                      </span>
                      <span className="mono" style={{ fontSize: 13.5, color: "var(--muted)" }}>/100 ({activeAudit.grade})</span>
                    </div>
                    <div style={{ fontSize: 12.5, color: "var(--emerald)", fontWeight: 600, marginTop: 4 }}>
                      After WebRebuild: {activeAudit.projected_after_score}/100
                    </div>
                  </div>

                  <div className="aa-card">
                    <div className="mono" style={{ fontSize: 11, color: "var(--muted)", fontWeight: 700 }}>SPIDERWEB UI SCORE</div>
                    <div style={{ display: "flex", alignItems: "baseline", gap: 8, marginTop: 6 }}>
                      <span style={{ fontSize: 36, fontWeight: 800, color: scoreColor(activeAudit.spiderweb_ui?.spiderweb_score ?? 40) }}>
                        <AnimatedCounter value={activeAudit.spiderweb_ui?.spiderweb_score ?? 40} />
                      </span>
                      <span className="mono" style={{ fontSize: 13.5, color: "var(--muted)" }}>/100</span>
                    </div>
                    <div style={{ fontSize: 12.5, color: "var(--emerald)", fontWeight: 600, marginTop: 4 }}>
                      Preset Auto-Seed: {(activeAudit.recommended_preset || "signature").toUpperCase()}
                    </div>
                  </div>

                  <div className="aa-card">
                    <div className="mono" style={{ fontSize: 11, color: "var(--muted)", fontWeight: 700 }}>EST. MONTHLY USD LEAK</div>
                    <div style={{ fontSize: 34, fontWeight: 800, color: "var(--crimson)", marginTop: 6 }}>
                      <AnimatedCounter value={activeAudit.roi_usd.estimated_monthly_leak_usd} prefix="$" />
                    </div>
                    <div style={{ fontSize: 12.5, color: "var(--muted)", marginTop: 4 }}>
                      ~${activeAudit.roi_usd.estimated_annual_leak_usd.toLocaleString()}/yr lost inquiries
                    </div>
                  </div>

                  <div className="aa-card">
                    <div className="mono" style={{ fontSize: 11, color: "var(--muted)", fontWeight: 700 }}>RECOMMENDED BUILD</div>
                    <div className="mono" style={{ fontSize: 26, fontWeight: 800, marginTop: 6 }}>
                      ${activeAudit.roi_usd.recommended_package.one_time_usd.toLocaleString()}
                      <span style={{ fontSize: 12.5, color: "var(--muted)", fontWeight: 500 }}> + ${activeAudit.roi_usd.recommended_package.monthly_retainer_usd}/mo</span>
                    </div>
                    <div style={{ fontSize: 12.5, color: "var(--emerald)", fontWeight: 600, marginTop: 4 }}>
                      Est. payback ~{activeAudit.roi_usd.recommended_package.payback_days} days
                    </div>
                  </div>
                </div>

                {/* Interactive Radar + Vector Breakdown */}
                <div className="aa-grid-2">
                  <div className="aa-card" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 14 }}>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                      <h3 style={{ fontSize: 15.5, fontWeight: 700 }}>7-Vector Radar Overlay</h3>
                      <span className="aa-badge badge-good">{activeAudit.detected_archetype || "b2b_agency"}</span>
                    </div>
                    <SevenVectorRadarChart scores={activeAudit.vector_scores} afterScore={activeAudit.projected_after_score} />
                    <div style={{ display: "flex", gap: 8, flexWrap: "wrap", justifyContent: "center" }}>
                      <button type="button" onClick={() => setTab("webrebuild")} className="aa-btn aa-btn-emerald">
                        Open 4-Preset WebRebuild Studio <ArrowRight size={14} />
                      </button>
                      <button
                        type="button"
                        onClick={() => {
                          setTab("outreach");
                          generateOutreach();
                        }}
                        className="aa-btn aa-btn-outline"
                      >
                        Draft Outreach
                      </button>
                    </div>
                  </div>

                  <div className="aa-card">
                    <h3 style={{ fontSize: 15.5, fontWeight: 700, marginBottom: 14 }}>
                      Diagnostic Vectors &amp; Priority Flaws ({activeAudit.flaw_count})
                    </h3>
                    <div style={{ display: "grid", gap: 10, marginBottom: 16 }}>
                      {Object.entries(activeAudit.vector_scores).map(([k, val]) => (
                        <div key={k}>
                          <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12.5, marginBottom: 3 }}>
                            <span style={{ fontWeight: 600 }}>{VECTOR_LABELS[k] || k}</span>
                            <span className="mono" style={{ fontWeight: 700, color: scoreColor(val) }}>{val}/100</span>
                          </div>
                          <div style={{ height: 6, background: "var(--surface-alt)", borderRadius: 999, overflow: "hidden" }}>
                            <div style={{ width: `${val}%`, height: "100%", background: scoreColor(val), borderRadius: 999, transition: "width 0.6s var(--ease)" }} />
                          </div>
                        </div>
                      ))}
                    </div>
                    <div style={{ display: "grid", gap: 8, maxHeight: 190, overflowY: "auto" }}>
                      {activeAudit.flaws.slice(0, 5).map((f, i) => (
                        <div key={i} className="aa-card-alt" style={{ padding: 10, display: "flex", justifyContent: "space-between", gap: 8 }}>
                          <div>
                            <div style={{ fontWeight: 700, fontSize: 12.8 }}>{f.title}</div>
                            <div style={{ fontSize: 11.8, color: "var(--muted)" }}>{f.detail}</div>
                          </div>
                          <span className="mono" style={{ fontSize: 12, fontWeight: 700, color: "var(--crimson)", whiteSpace: "nowrap" }}>
                            -${f.est_monthly_leak_usd}/mo
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>

                {/* Additional SpiderWeb UI & Anti-AI Audit Layer */}
                {activeAudit.spiderweb_ui && <SpiderWebAuditCard sw={activeAudit.spiderweb_ui} />}

                {/* S1.9 Competitor X-Ray */}
                <div className="aa-card">
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12, marginBottom: 12 }}>
                    <div>
                      <h3 style={{ fontSize: 15.5, fontWeight: 700 }}>S1.9 Local Competitor X-Ray</h3>
                      <p style={{ fontSize: 13, color: "var(--muted)" }}>Benchmark {activeAudit.domain} head-to-head against a top local rival.</p>
                    </div>
                    <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                      <input className="aa-input mono" style={{ width: 240 }} value={compUrl} onChange={(e) => setCompUrl(e.target.value)} placeholder="https://rival-business.com" />
                      <button type="button" disabled={xrayLoading} onClick={runCompetitorXRay} className="aa-btn">
                        <TrendingUp size={14} /> {xrayLoading ? "Benchmarking..." : "Run X-Ray"}
                      </button>
                    </div>
                  </div>
                  {xrayResult && (
                    <div className="aa-card-alt" style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 16 }}>
                      <div>
                        <div className="mono" style={{ fontSize: 11, color: "var(--muted)" }}>COMPETITIVE VERDICT</div>
                        <div style={{ fontWeight: 700, fontSize: 15, marginTop: 2 }}>{xrayResult.headline}</div>
                      </div>
                      {xrayResult.competitors?.map((c: any) => (
                        <div key={c.competitor_domain} className="mono" style={{ fontSize: 13 }}>
                          <strong>{c.competitor_domain}</strong>: {c.competitor_score}/100 ({Math.round(c.competitor_ttfb_ms)}ms TTFB)
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </>
            ) : (
              <div className="aa-card" style={{ textAlign: "center", padding: 48 }}>
                <Globe size={30} style={{ color: "var(--muted)", marginBottom: 12 }} />
                <h3 style={{ fontSize: 18, fontWeight: 700 }}>Launch your first technical + SpiderWeb audit</h3>
                <p style={{ color: "var(--muted)", fontSize: 14, marginTop: 6 }}>
                  Scan any live URL or click <strong>Dental Demo</strong> / <strong>Solar Demo</strong> above to generate 4 distinct interactive rebuilds.
                </p>
              </div>
            )}

            {audits.length > 1 && (
              <div className="aa-card">
                <h3 style={{ fontSize: 14, fontWeight: 700, marginBottom: 10 }}>Audited Targets ({audits.length})</h3>
                <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                  {audits.slice(0, 8).map((a) => (
                    <button
                      key={a.audit_id}
                      type="button"
                      onClick={async () => {
                        setActiveAudit(a);
                        const b = await loadReportBundle(a.share_token);
                        syncSelectionsFromAudit(a, b);
                      }}
                      className={`aa-tab ${activeAudit?.audit_id === a.audit_id ? "active" : ""}`}
                      style={{ border: "1px solid var(--border)" }}
                    >
                      <span className="mono">{a.domain}</span>
                      <span style={{ color: scoreColor(a.overall_score), fontWeight: 800 }}>{a.overall_score}</span>
                      <span style={{ fontSize: 10.5, color: "var(--muted)" }}>{a.recommended_preset}</span>
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* TAB 3: S1.5 WEBREBUILD 10x4 STUDIO */}
        {tab === "webrebuild" && (
          <div className="oa-fade-in" style={{ display: "grid", gap: 18 }}>
            {!activeAudit ? (
              <div className="aa-card">Run an audit first on the 7-Vector + SpiderWeb tab to compile 40 industry × layout WebRebuild previews.</div>
            ) : (
              <>
                <div className="aa-card" style={{ display: "grid", gap: 16 }}>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12 }}>
                    <div>
                      <div className="mono" style={{ fontSize: 11, fontWeight: 700, color: "var(--emerald)", letterSpacing: "0.08em" }}>
                        WEBREBUILD // SPIDERWEB 10 INDUSTRIES × 4 ARCHITECTURES (ANTI-CLONE ENGINE)
                      </div>
                      <h2 style={{ fontSize: 19, fontWeight: 800, marginTop: 2 }}>
                        {activeAudit.brand_profile.business_name} — Before {activeAudit.overall_score}/100 → Rebuild {activeBundle?.spiderweb_after_score || 97}/100
                      </h2>
                    </div>
                    <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                      <button type="button" onClick={lockPresetForClient} className="aa-btn aa-btn-emerald">
                        <Lock size={13} /> Lock Preset for Client
                      </button>
                      <button type="button" onClick={() => copyText("share", shareUrl)} className="aa-btn aa-btn-outline">
                        {copiedId === "share" ? <Check size={14} /> : <Copy size={14} />}
                        {copiedId === "share" ? "Copied" : "Copy /r/ Link"}
                      </button>
                      <Link href={`/r/${activeAudit.share_token}`} target="_blank" className="aa-btn">
                        Open /r/ Proof <ExternalLink size={13} />
                      </Link>
                    </div>
                  </div>
                  {lockMsg && <div className="aa-badge badge-good mono">{lockMsg}</div>}

                  {/* 4-Preset Distinct Layout Selector */}
                  <div className="oa-preset-grid">
                    {(presets.length > 0
                      ? presets
                      : [
                          { id: "signature", label: "01 Signature Editorial", short: "Signature", default_theme: "light", desc: "Asymmetric serif hero + floating estimator" },
                          { id: "obsidian", label: "02 Obsidian Precision", short: "Obsidian", default_theme: "dark", desc: "Dark luxury carbon + bento grid" },
                          { id: "atelier", label: "03 Atelier Swiss Grid", short: "Atelier", default_theme: "light", desc: "Numbered Swiss rails + sticky narrative" },
                          { id: "kinetic", label: "04 Kinetic Conversion", short: "Kinetic", default_theme: "dark", desc: "Live ticker + direct-response quote dock" },
                        ]
                    ).map((p) => (
                      <button
                        key={p.id}
                        type="button"
                        onClick={() => {
                          setSelPreset(p.id);
                          loadReportBundle(activeAudit.share_token, selArchetype, p.id);
                        }}
                        className={`oa-preset-btn ${selPreset === p.id ? "active" : ""}`}
                      >
                        <div className="mono" style={{ fontSize: 11.5, fontWeight: 800, color: selPreset === p.id ? "var(--emerald)" : "var(--ink)" }}>
                          {p.label}
                        </div>
                        <div style={{ fontSize: 11.5, color: "var(--muted)", marginTop: 3 }}>{p.desc}</div>
                      </button>
                    ))}
                  </div>

                  {/* Industry Blueprint + Surface + Proof + Device Controls */}
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10 }}>
                    <div style={{ display: "flex", gap: 10, alignItems: "center", flexWrap: "wrap" }}>
                      <label className="mono" style={{ fontSize: 11.5, color: "var(--muted)" }}>INDUSTRY:</label>
                      <select
                        className="aa-select"
                        style={{ width: 220, padding: "6px 10px", fontSize: 12.5 }}
                        value={selArchetype}
                        onChange={(e) => {
                          setSelArchetype(e.target.value);
                          loadReportBundle(activeAudit.share_token, e.target.value, selPreset);
                        }}
                      >
                        {archetypes.map((a) => (
                          <option key={a.id} value={a.id}>{a.label}</option>
                        ))}
                      </select>

                      <select
                        className="aa-select"
                        style={{ width: 178, padding: "6px 10px", fontSize: 12.5 }}
                        value={siteTheme}
                        onChange={(e) => setSiteTheme(e.target.value as any)}
                      >
                        <option value="auto">Theme: Preset Auto</option>
                        <option value="dark">Theme: Dark</option>
                        <option value="light">Theme: Light</option>
                      </select>

                      <button type="button" onClick={() => setProofBanner((v) => !v)} className={`aa-tab ${proofBanner ? "active" : ""}`} style={{ border: "1px solid var(--border)" }}>
                        {proofBanner ? "Proof Bar: ON" : "Clean Client View"}
                      </button>
                    </div>

                    <div style={{ display: "flex", gap: 6 }}>
                      <button type="button" onClick={() => setViewport("desktop")} className={`aa-tab ${viewport === "desktop" ? "active" : ""}`} style={{ border: "1px solid var(--border)" }}>
                        <Monitor size={13} /> Desktop
                      </button>
                      <button type="button" onClick={() => setViewport("tablet")} className={`aa-tab ${viewport === "tablet" ? "active" : ""}`} style={{ border: "1px solid var(--border)" }}>
                        <Tablet size={13} /> 768px
                      </button>
                      <button type="button" onClick={() => setViewport("mobile")} className={`aa-tab ${viewport === "mobile" ? "active" : ""}`} style={{ border: "1px solid var(--border)" }}>
                        <Smartphone size={13} /> 390px
                      </button>
                    </div>
                  </div>
                </div>

                <div className="aa-studio-split">
                  <div className="aa-card" style={{ padding: 14 }}>
                    <SplitCurtainPreview
                      audit={activeAudit}
                      iframeSrc={previewSrc}
                      viewportWidth={vpWidth}
                      presetLabel={selPreset}
                      afterSwScore={activeBundle?.spiderweb_after_score || 97}
                    />
                  </div>

                  <div className="aa-card" style={{ display: "flex", flexDirection: "column", height: 640 }}>
                    <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 8 }}>
                      <Bot size={16} style={{ color: "var(--emerald)" }} />
                      <h3 style={{ fontSize: 14.5, fontWeight: 700 }}>Module B · 24/7 AI Concierge</h3>
                    </div>
                    <p style={{ fontSize: 12.5, color: "var(--muted)", marginBottom: 10 }}>
                      Grounded on {activeAudit.brand_profile.business_name}&apos;s public profile &amp; USD quote guidance.
                    </p>
                    <div style={{ flex: 1, overflowY: "auto", background: "var(--bg-subtle)", border: "1px solid var(--border)", borderRadius: 9, padding: 12, display: "flex", flexDirection: "column", gap: 8 }}>
                      {chatLog.map((m, idx) => (
                        <div
                          key={idx}
                          style={{
                            alignSelf: m.role === "user" ? "flex-end" : "flex-start",
                            maxWidth: "88%",
                            background: m.role === "user" ? "var(--emerald)" : "var(--surface)",
                            color: m.role === "user" ? "var(--accent-fg)" : "var(--ink)",
                            border: m.role === "user" ? "none" : "1px solid var(--border)",
                            padding: "8px 11px",
                            borderRadius: 9,
                            fontSize: 13,
                            fontWeight: m.role === "user" ? 600 : 400,
                          }}
                        >
                          {m.text}
                        </div>
                      ))}
                    </div>
                    <form onSubmit={sendChat} style={{ display: "flex", gap: 8, marginTop: 10 }}>
                      <input className="aa-input" value={chatInput} onChange={(e) => setChatInput(e.target.value)} placeholder="Ask about pricing or slots..." />
                      <button type="submit" className="aa-btn aa-btn-emerald" style={{ padding: "8px 12px" }}>
                        <Send size={14} />
                      </button>
                    </form>
                    <div style={{ marginTop: 10, display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                      <a href={previewSrc} target="_blank" rel="noreferrer" className="mono" style={{ fontSize: 11.5, color: "var(--emerald)", textDecoration: "none" }}>
                        Open Standalone HTML ↗
                      </a>
                    </div>
                  </div>
                </div>

                {activeBundle && (
                  <div className="aa-card">
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10, marginBottom: 12 }}>
                      <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                        {[
                          { id: "chatbot", label: "Module B · Chatbot Embed JS" },
                          { id: "analytics", label: "Module C · Cookieless Analytics" },
                          { id: "jsonld", label: "Module D · JSON-LD Schema" },
                          { id: "sitemap", label: "Module D · Sitemap & Robots" },
                        ].map((ct) => (
                          <button
                            key={ct.id}
                            type="button"
                            onClick={() => setCodeTab(ct.id as any)}
                            className={`aa-tab ${codeTab === ct.id ? "active" : ""}`}
                            style={{ border: "1px solid var(--border)" }}
                          >
                            {ct.label}
                          </button>
                        ))}
                      </div>
                      <button
                        type="button"
                        onClick={() => {
                          const txt =
                            codeTab === "chatbot"
                              ? activeBundle.module_b_chatbot_embed
                              : codeTab === "analytics"
                                ? activeBundle.module_c_analytics_embed
                                : codeTab === "jsonld"
                                  ? activeBundle.module_d_seo_patch.json_ld_schema
                                  : `${activeBundle.module_d_seo_patch.sitemap_xml}\n---\n${activeBundle.module_d_seo_patch.robots_txt}`;
                          copyText("snippet", txt);
                        }}
                        className="aa-btn aa-btn-outline"
                        style={{ minHeight: 32, padding: "5px 12px", fontSize: 12 }}
                      >
                        {copiedId === "snippet" ? <Check size={13} /> : <Copy size={13} />}
                        {copiedId === "snippet" ? "Copied" : "Copy Deliverable"}
                      </button>
                    </div>
                    <pre className="aa-code">
                      {codeTab === "chatbot" && activeBundle.module_b_chatbot_embed}
                      {codeTab === "analytics" && activeBundle.module_c_analytics_embed}
                      {codeTab === "jsonld" && activeBundle.module_d_seo_patch.json_ld_schema}
                      {codeTab === "sitemap" && `${activeBundle.module_d_seo_patch.sitemap_xml}\n# robots.txt\n${activeBundle.module_d_seo_patch.robots_txt}`}
                    </pre>
                  </div>
                )}
              </>
            )}
          </div>
        )}

        {/* TAB 4: S1.6 OUTREACHFORGE */}
        {tab === "outreach" && (
          <div className="oa-fade-in" style={{ display: "grid", gap: 20 }}>
            <div className="aa-card" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12 }}>
              <div>
                <h2 style={{ fontSize: 17, fontWeight: 700 }}>S1.6 OutreachForge — Human-Approved Multi-Channel Queue</h2>
                <p style={{ fontSize: 13.5, color: "var(--muted)", marginTop: 2 }}>
                  Grounded on verified flaws + live /r/ proof URL with mandatory opt-out footer and explicit human sign-off.
                </p>
              </div>
              <div style={{ display: "flex", gap: 8 }}>
                <button type="button" disabled={!activeAudit} onClick={generateOutreach} className="aa-btn">
                  <Sparkles size={14} /> Generate Drafts
                </button>
                {outreach && (
                  <button type="button" onClick={approveOutreachForActive} className="aa-btn aa-btn-emerald">
                    <CheckCircle2 size={14} /> Approve in CRM
                  </button>
                )}
              </div>
            </div>
            {outreachError && (
              <div className="aa-badge badge-critical">
                <ShieldAlert size={13} /> {outreachError}
              </div>
            )}

            {outreach && (
              <div className="aa-grid-2">
                <div className="aa-card">
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
                    <h3 style={{ fontSize: 15, fontWeight: 700 }}>Email Draft</h3>
                    <button type="button" onClick={() => copyText("email", `Subject: ${outreach.email_subject}\n\n${outreach.email_body}`)} className="aa-btn aa-btn-outline" style={{ minHeight: 30, padding: "4px 10px", fontSize: 12 }}>
                      {copiedId === "email" ? "Copied" : "Copy Email"}
                    </button>
                  </div>
                  <div style={{ fontSize: 12.5, color: "var(--muted)", marginBottom: 8 }}>
                    Subject: <strong style={{ color: "var(--ink)" }}>{outreach.email_subject}</strong>
                  </div>
                  <pre style={{ whiteSpace: "pre-wrap", fontFamily: "inherit", fontSize: 13.5, background: "var(--bg-subtle)", border: "1px solid var(--border)", borderRadius: 9, padding: 14 }}>
                    {outreach.email_body}
                  </pre>
                </div>
                <div style={{ display: "grid", gap: 16 }}>
                  <div className="aa-card">
                    <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 8 }}>
                      <h3 style={{ fontSize: 15, fontWeight: 700 }}>WhatsApp / SMS Draft</h3>
                      <button type="button" onClick={() => copyText("wa", outreach.whatsapp_message)} className="aa-btn aa-btn-outline" style={{ minHeight: 30, padding: "4px 10px", fontSize: 12 }}>
                        {copiedId === "wa" ? "Copied" : "Copy"}
                      </button>
                    </div>
                    <p style={{ fontSize: 13.5, background: "var(--bg-subtle)", border: "1px solid var(--border)", borderRadius: 9, padding: 12 }}>{outreach.whatsapp_message}</p>
                  </div>
                  <div className="aa-card">
                    <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 8 }}>
                      <h3 style={{ fontSize: 15, fontWeight: 700 }}>LinkedIn Founder DM</h3>
                      <button type="button" onClick={() => copyText("li", outreach.linkedin_dm)} className="aa-btn aa-btn-outline" style={{ minHeight: 30, padding: "4px 10px", fontSize: 12 }}>
                        {copiedId === "li" ? "Copied" : "Copy"}
                      </button>
                    </div>
                    <p style={{ fontSize: 13.5, background: "var(--bg-subtle)", border: "1px solid var(--border)", borderRadius: 9, padding: 12 }}>{outreach.linkedin_dm}</p>
                  </div>
                </div>
              </div>
            )}

            <div className="aa-grid-2">
              <div className="aa-card">
                <h3 style={{ fontSize: 15, fontWeight: 700, marginBottom: 8 }}>SPF / DMARC Deliverability Check</h3>
                <div style={{ display: "flex", gap: 8 }}>
                  <input className="aa-input mono" value={dnsDomain} onChange={(e) => setDnsDomain(e.target.value)} />
                  <button type="button" onClick={checkDns} className="aa-btn aa-btn-outline">Check DNS</button>
                </div>
                {dnsResult && (
                  <div className="aa-card-alt" style={{ marginTop: 12, fontSize: 12.5 }}>
                    <div><strong>Resolves:</strong> {dnsResult.dns_a_record_resolves ? "Yes" : "Not yet"}</div>
                    <div className="mono" style={{ marginTop: 4 }}>SPF: {dnsResult.recommended_spf}</div>
                    <div className="mono" style={{ marginTop: 4 }}>DMARC: {dnsResult.recommended_dmarc}</div>
                  </div>
                )}
              </div>
              <form onSubmit={addSuppression} className="aa-card">
                <h3 style={{ fontSize: 15, fontWeight: 700, marginBottom: 8 }}>Opt-Out Suppression List ({suppressionList.length})</h3>
                <div style={{ display: "flex", gap: 8 }}>
                  <input className="aa-input" value={suppressInput} onChange={(e) => setSuppressInput(e.target.value)} placeholder="domain.com or owner@business.com" />
                  <button type="submit" className="aa-btn aa-btn-outline">Suppress</button>
                </div>
                {suppressionList.length > 0 && (
                  <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginTop: 10 }}>
                    {suppressionList.map((s) => (
                      <span key={s} className="aa-badge badge-critical mono">{s}</span>
                    ))}
                  </div>
                )}
              </form>
            </div>
          </div>
        )}

        {/* TAB 5: S1.7 DEAL CRM */}
        {tab === "crm" && (
          <div className="oa-fade-in" style={{ display: "grid", gap: 20 }}>
            <div className="aa-card">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10, marginBottom: 14 }}>
                <h2 style={{ fontSize: 17, fontWeight: 700 }}>S1.7 Agency Deal Pipeline ({deals.length} Deals · USD)</h2>
                <span className="mono" style={{ fontSize: 13.5, fontWeight: 700, color: "var(--emerald)" }}>
                  Open Pipeline: ${(portal?.pipeline_value_usd || 0).toLocaleString()} USD
                </span>
              </div>
              {deals.length === 0 ? (
                <p style={{ fontSize: 13.5, color: "var(--muted)" }}>Audited websites automatically populate your deal pipeline here.</p>
              ) : (
                <div style={{ overflowX: "auto" }}>
                  <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13.5 }}>
                    <thead>
                      <tr style={{ borderBottom: "1px solid var(--border)", textAlign: "left", color: "var(--muted)", fontSize: 11.5 }} className="mono">
                        <th style={{ padding: "8px 10px" }}>CLIENT</th>
                        <th style={{ padding: "8px 10px" }}>LIFT</th>
                        <th style={{ padding: "8px 10px" }}>BUILD / RETAINER</th>
                        <th style={{ padding: "8px 10px" }}>STAGE</th>
                        <th style={{ padding: "8px 10px", textAlign: "right" }}>ACTIONS</th>
                      </tr>
                    </thead>
                    <tbody>
                      {deals.map((d) => (
                        <tr key={d.deal_id} style={{ borderBottom: "1px solid var(--border)" }}>
                          <td style={{ padding: 10 }}>
                            <div style={{ fontWeight: 700 }}>{d.business_name}</div>
                            <div className="mono" style={{ fontSize: 11.5, color: "var(--muted)" }}>
                              {d.domain}{d.selected_preset ? ` · ${d.selected_preset}` : ""}
                            </div>
                          </td>
                          <td style={{ padding: 10 }} className="mono">
                            <span style={{ color: scoreColor(d.score), fontWeight: 700 }}>{d.score}</span> → <span style={{ color: "var(--emerald)", fontWeight: 700 }}>{d.after_score}</span>
                          </td>
                          <td style={{ padding: 10 }} className="mono">
                            <strong>${d.est_value_usd.toLocaleString()}</strong> + ${d.retainer_usd}/mo
                          </td>
                          <td style={{ padding: 10 }}>
                            <select className="aa-select" style={{ width: 185, padding: "6px 10px", fontSize: 12.5 }} value={d.stage} onChange={(e) => updateDealStage(d.deal_id, e.target.value)}>
                              {(stages.length ? stages : ["AUDITED", "OUTREACH_APPROVED", "CONTACTED", "REPLIED", "PROPOSAL_SENT", "WON_PAID"]).map((st) => (
                                <option key={st} value={st}>{st}</option>
                              ))}
                            </select>
                          </td>
                          <td style={{ padding: 10, textAlign: "right" }}>
                            <div style={{ display: "inline-flex", gap: 6 }}>
                              <button type="button" onClick={() => openProposal(d.deal_id)} className="aa-btn aa-btn-outline" style={{ minHeight: 32, padding: "4px 10px", fontSize: 12 }}>
                                USD Proposal
                              </button>
                              <Link href={`/r/${d.share_token}`} target="_blank" className="aa-btn" style={{ minHeight: 32, padding: "4px 10px", fontSize: 12 }}>
                                Proof ↗
                              </Link>
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>

            {proposal && (
              <div className="aa-card" style={{ borderColor: "var(--emerald)" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", flexWrap: "wrap", gap: 12 }}>
                  <div>
                    <div className="mono" style={{ fontSize: 11.5, color: "var(--emerald)", fontWeight: 700 }}>USD PROPOSAL · {proposal.proposal_id}</div>
                    <h3 className="serif" style={{ fontSize: 26, marginTop: 4 }}>{proposal.agency_name} → {proposal.client_name}</h3>
                    <p style={{ fontSize: 13.5, color: "var(--muted)" }}>{proposal.domain}: Score {proposal.current_score}/100 → Target {proposal.target_score}/100</p>
                  </div>
                  <div style={{ textAlign: "right" }} className="mono">
                    <div style={{ fontSize: 26, fontWeight: 800 }}>${proposal.one_time_build_usd.toLocaleString()} USD</div>
                    <div style={{ fontSize: 12.5, color: "var(--muted)" }}>50% Deposit: ${proposal.deposit_50pct_usd.toLocaleString()} · Retainer: ${proposal.monthly_retainer_usd}/mo</div>
                  </div>
                </div>
                <ul style={{ marginTop: 14, paddingLeft: 18, fontSize: 13.5, display: "grid", gap: 6 }}>
                  {proposal.deliverables.map((item) => (<li key={item}>{item}</li>))}
                </ul>
              </div>
            )}
          </div>
        )}

        {/* TAB 6: S1.8 PORTAL & S1.10 WHITE-LABEL */}
        {tab === "portal" && (
          <div className="oa-fade-in" style={{ display: "grid", gap: 20 }}>
            <div className="aa-grid-3">
              <div className="aa-card">
                <div className="mono" style={{ fontSize: 11.5, color: "var(--muted)", fontWeight: 700 }}>OPEN PIPELINE (USD)</div>
                <div style={{ fontSize: 32, fontWeight: 800, marginTop: 6 }}><AnimatedCounter value={portal?.pipeline_value_usd || 0} prefix="$" /></div>
              </div>
              <div className="aa-card">
                <div className="mono" style={{ fontSize: 11.5, color: "var(--muted)", fontWeight: 700 }}>CLOSED ONE-TIME BUILDS</div>
                <div style={{ fontSize: 32, fontWeight: 800, color: "var(--emerald)", marginTop: 6 }}><AnimatedCounter value={portal?.won_revenue_usd || 0} prefix="$" /></div>
              </div>
              <div className="aa-card">
                <div className="mono" style={{ fontSize: 11.5, color: "var(--muted)", fontWeight: 700 }}>ACTIVE RETAINER MRR</div>
                <div style={{ fontSize: 32, fontWeight: 800, color: "var(--emerald)", marginTop: 6 }}><AnimatedCounter value={portal?.retainer_mrr_usd || 0} prefix="$" suffix="/mo" /></div>
              </div>
            </div>

            <div className="aa-grid-2">
              <form onSubmit={saveBrand} className="aa-card">
                <h3 style={{ fontSize: 16, fontWeight: 700, marginBottom: 12 }}>S1.10 White-Label Agency Identity</h3>
                <div style={{ display: "grid", gap: 10 }}>
                  <div>
                    <label style={{ fontSize: 12, fontWeight: 600, display: "block", marginBottom: 4 }}>Agency Name</label>
                    <input className="aa-input" value={brandForm.agency_name} onChange={(e) => setBrandForm({ ...brandForm, agency_name: e.target.value })} />
                  </div>
                  <div>
                    <label style={{ fontSize: 12, fontWeight: 600, display: "block", marginBottom: 4 }}>Sender Name</label>
                    <input className="aa-input" value={brandForm.sender_name} onChange={(e) => setBrandForm({ ...brandForm, sender_name: e.target.value })} />
                  </div>
                  <div>
                    <label style={{ fontSize: 12, fontWeight: 600, display: "block", marginBottom: 4 }}>Compliance Opt-Out Email</label>
                    <input className="aa-input" value={brandForm.opt_out_email} onChange={(e) => setBrandForm({ ...brandForm, opt_out_email: e.target.value })} />
                  </div>
                </div>
                <button type="submit" className="aa-btn aa-btn-emerald" style={{ marginTop: 14 }}>
                  {brandSaved ? "Brand Saved ✓" : "Save White-Label Settings"}
                </button>
              </form>

              <div className="aa-card">
                <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 8 }}>
                  <ShieldCheck size={17} style={{ color: "var(--emerald)" }} />
                  <h3 style={{ fontSize: 16, fontWeight: 700 }}>Foundry Ed25519 License Activation</h3>
                </div>
                <p style={{ fontSize: 13, color: "var(--muted)", marginBottom: 12 }}>
                  Paste an <code className="mono">outreachaudit</code>, <code className="mono">apexaudit</code>, or All-Access (<code className="mono">*</code>) <code className="mono">FORGE1</code> key minted on Foundry.
                </p>
                <div style={{ display: "flex", gap: 8 }}>
                  <input className="aa-input mono" value={licenseKey} onChange={(e) => setLicenseKey(e.target.value)} placeholder="FORGE1.eyJ..." />
                  <button type="button" onClick={() => checkLicense(licenseKey)} className="aa-btn">Verify Key</button>
                </div>
                <div style={{ marginTop: 12, display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
                  <span className="mono" style={{ fontSize: 12.5 }}>
                    Status: <strong>{licenseStatus.valid ? `Active (${licenseStatus.tier})` : `Free (${licenseStatus.reason || "no_key"})`}</strong>
                  </span>
                  <button type="button" onClick={testWhiteLabelPack} className="aa-btn aa-btn-outline" style={{ minHeight: 32, padding: "5px 12px", fontSize: 12 }}>
                    Test Pro Export
                  </button>
                </div>
                {wlPackStatus && <div className="aa-card-alt" style={{ marginTop: 10, fontSize: 12.5 }}>{wlPackStatus}</div>}
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
