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
  Mail,
  Monitor,
  Radar,
  Search,
  Send,
  ShieldAlert,
  ShieldCheck,
  Smartphone,
  Sparkles,
  TrendingUp,
} from "lucide-react";
import type {
  AgencyBrand,
  AuditRecord,
  DealRecord,
  FixForgeBundle,
  OutreachDraft,
  ProspectLead,
  USDProposal,
} from "@/lib/types";

type WorkspaceTab = "radar" | "audit" | "fixforge" | "outreach" | "crm" | "portal";

const SAMPLE_LEGACY_HTML = `<!DOCTYPE html>
<html>
<head><title>Home</title></head>
<body>
  <table><tr><td>Welcome to Horizon Dental & Implant Clinic</td></tr></table>
  <p>Family dentistry since 2004. Call our office during business hours.</p>
  <img src="clinic.jpg" />
  <script src="jquery-1.11.min.js"></script>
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

export default function ApexAuditStudioPage() {
  const [tab, setTab] = useState<WorkspaceTab>("audit");

  // S1.1 Prospect Radar
  const [niche, setNiche] = useState("dentist");
  const [city, setCity] = useState("Austin");
  const [prospects, setProspects] = useState<ProspectLead[]>([]);
  const [radarSource, setRadarSource] = useState("");
  const [radarLoading, setRadarLoading] = useState(false);
  const [csvText, setCsvText] = useState("");

  // S1.2 DeepAudit + S1.3 LeakCalc + S1.9 X-Ray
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

  // S1.4/S1.5 FixForge Preview & Chat
  const [viewport, setViewport] = useState<"desktop" | "mobile">("desktop");
  const [codeTab, setCodeTab] = useState<"chatbot" | "analytics" | "jsonld" | "sitemap">("chatbot");
  const [chatInput, setChatInput] = useState("");
  const [chatLog, setChatLog] = useState<Array<{ role: "user" | "bot"; text: string }>>([]);
  const [copiedId, setCopiedId] = useState("");

  // S1.6 OutreachForge
  const [outreach, setOutreach] = useState<OutreachDraft | null>(null);
  const [outreachError, setOutreachError] = useState("");
  const [dnsDomain, setDnsDomain] = useState("apexaudit.app");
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
    agency_name: "ApexAudit Studio",
    sender_name: "Alex",
    accent_color: "#047857",
    opt_out_email: "optout@apexaudit.app",
  });
  const [brandSaved, setBrandSaved] = useState(false);
  const [licenseKey, setLicenseKey] = useState("");
  const [licenseStatus, setLicenseStatus] = useState<any>({ tier: "free", valid: false });
  const [wlPackStatus, setWlPackStatus] = useState("");

  const copyText = (id: string, text: string) => {
    if (typeof navigator !== "undefined" && navigator.clipboard) {
      navigator.clipboard.writeText(text).catch(() => {});
    }
    setCopiedId(id);
    setTimeout(() => setCopiedId(""), 1800);
  };

  const refreshWorkspace = async () => {
    try {
      const [aRes, dRes, pRes, sRes] = await Promise.all([
        fetch("/api/apexaudit/audits"),
        fetch("/api/apexaudit/crm/deals"),
        fetch("/api/apexaudit/portal/summary"),
        fetch("/api/apexaudit/outreach/suppression-list"),
      ]);
      if (aRes.ok) {
        const aj = await aRes.json();
        setAudits(aj.audits || []);
        if (!activeAudit && aj.audits?.length > 0) {
          const first = aj.audits[0] as AuditRecord;
          setActiveAudit(first);
          loadReportBundle(first.share_token);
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
      // handled silently on initial boot
    }
  };

  const loadReportBundle = async (token: string) => {
    try {
      const r = await fetch(`/api/apexaudit/report/${token}`);
      if (r.ok) {
        const d = await r.json();
        setActiveBundle(d.fixforge || null);
      }
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    const savedKey = typeof window !== "undefined" ? localStorage.getItem("apexaudit_license_key") || "" : "";
    if (savedKey) {
      setLicenseKey(savedKey);
      checkLicense(savedKey);
    }
    refreshWorkspace();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const checkLicense = async (key: string) => {
    try {
      const res = await fetch("/api/apexaudit/license/status", {
        headers: key ? { "X-Forge-License": key } : {},
      });
      if (res.ok) {
        const data = await res.json();
        setLicenseStatus(data);
        if (typeof window !== "undefined") {
          localStorage.setItem("apexaudit_license_key", key);
        }
      }
    } catch {
      // ignore
    }
  };

  const handleDiscover = async (e: React.FormEvent) => {
    e.preventDefault();
    setRadarLoading(true);
    try {
      const res = await fetch("/api/apexaudit/prospects/discover", {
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
    const res = await fetch("/api/apexaudit/prospects/import-csv", {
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
    try {
      const res = await fetch("/api/apexaudit/audit", {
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
        setActiveAudit(data.audit);
        setActiveBundle(data.fixforge);
        setChatLog([
          {
            role: "bot",
            text: `Hi! I'm the 24/7 AI Receptionist trained on ${data.audit.brand_profile.business_name}. Ask about services, USD quotes, or booking.`,
          },
        ]);
        setTab("audit");
        await refreshWorkspace();
      }
    } finally {
      setAuditing(false);
    }
  };

  const runCompetitorXRay = async () => {
    if (!activeAudit || !compUrl.trim()) return;
    setXrayLoading(true);
    try {
      const res = await fetch("/api/apexaudit/audit/competitor-xray", {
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
    const res = await fetch(`/api/apexaudit/chatbot/${activeAudit.share_token}`, {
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
    const origin = typeof window !== "undefined" ? window.location.origin : "https://apexaudit.cloud.run";
    const res = await fetch("/api/apexaudit/outreach/draft", {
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
    await fetch(`/api/apexaudit/crm/deals/${deal.deal_id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ stage: "OUTREACH_APPROVED", outreach_approved: true }),
    });
    refreshWorkspace();
  };

  const checkDns = async () => {
    const res = await fetch(`/api/apexaudit/outreach/dns-check?domain=${encodeURIComponent(dnsDomain)}`);
    if (res.ok) setDnsResult(await res.json());
  };

  const addSuppression = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!suppressInput.trim()) return;
    const res = await fetch("/api/apexaudit/outreach/suppress", {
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
    await fetch(`/api/apexaudit/crm/deals/${dealId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ stage }),
    });
    refreshWorkspace();
  };

  const openProposal = async (dealId: string) => {
    const res = await fetch(`/api/apexaudit/crm/deals/${dealId}/proposal`);
    if (res.ok) setProposal(await res.json());
  };

  const saveBrand = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await fetch("/api/apexaudit/brand", {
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
    const res = await fetch(`/api/apexaudit/pro/whitelabel-pack/${activeAudit.share_token}`, {
      headers: licenseKey ? { "X-Forge-License": licenseKey } : {},
    });
    if (res.ok) {
      const data = await res.json();
      setWlPackStatus(`Unlocked (${data.entitlement_tier.toUpperCase()}) — White-label pack ready for ${data.white_label_agency}.`);
    } else if (res.status === 402) {
      setWlPackStatus("HTTP 402 — Pro or All-Access FORGE1 license required. Paste a key minted on ForgeLaunch.");
    } else {
      setWlPackStatus(`Error ${res.status}`);
    }
  };

  const shareOrigin = typeof window !== "undefined" ? window.location.origin : "";
  const shareUrl = activeAudit ? `${shareOrigin}/r/${activeAudit.share_token}` : "";

  return (
    <div style={{ minHeight: "100vh", display: "flex", flexDirection: "column" }}>
      <header className="aa-header">
        <div className="aa-shell aa-header-inner">
          <div className="aa-brand">
            <span className="aa-mark">A</span>
            <div>
              <div style={{ fontWeight: 800, fontSize: 15, letterSpacing: "-0.02em", lineHeight: 1.1 }}>
                {brandForm.agency_name || "ApexAudit Studio"}
              </div>
              <div style={{ fontSize: 11.5, color: "var(--muted)" }}>
                FixForge Remediation Engine · USD
              </div>
            </div>
          </div>

          <nav className="aa-nav" aria-label="Workspace Navigation">
            {[
              { id: "radar", label: "Prospect Radar", icon: Radar },
              { id: "audit", label: "7-Vector Audit", icon: Activity },
              { id: "fixforge", label: "FixForge Studio", icon: FileCode2 },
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
            <span className={`aa-badge ${licenseStatus.valid ? "badge-good" : "badge-medium"}`}>
              <KeyRound size={11} />
              {licenseStatus.valid ? `${String(licenseStatus.tier).toUpperCase()} LICENSE` : "FREE TIER"}
            </span>
          </div>
        </div>
      </header>

      <main className="aa-shell" style={{ flex: 1, paddingTop: 26, paddingBottom: 60 }}>
        {/* Context strip */}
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
            <h1 className="serif" style={{ fontSize: "clamp(26px, 3vw, 34px)", fontWeight: 600, letterSpacing: "-0.025em", lineHeight: 1.12 }}>
              Audit websites. Prove revenue leaks in USD. Ship the fix before pitching.
            </h1>
            <p style={{ color: "var(--muted)", fontSize: 14.5, marginTop: 6, maxWidth: 740 }}>
              Scan real businesses across 7 technical &amp; conversion vectors, compile an interactive Before/After website + 24/7 AI receptionist, and close USD retainers with zero guesswork.
            </p>
          </div>
          {activeAudit && (
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
              <span className="mono" style={{ fontSize: 12.5, color: "var(--muted)" }}>
                Active target: <strong style={{ color: "var(--ink)" }}>{activeAudit.domain}</strong> ({activeAudit.overall_score}/100)
              </span>
              <Link href={`/r/${activeAudit.share_token}`} target="_blank" className="aa-btn aa-btn-emerald" style={{ padding: "7px 13px", fontSize: 12.5 }}>
                Open Client Proof Page <ExternalLink size={13} />
              </Link>
            </div>
          )}
        </div>

        {/* TAB 1: S1.1 PROSPECT RADAR */}
        {tab === "radar" && (
          <div style={{ display: "grid", gap: 20 }}>
            <div className="aa-grid-2">
              <form onSubmit={handleDiscover} className="aa-card">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
                  <h2 style={{ fontSize: 16, fontWeight: 700 }}>S1.1 OpenStreetMap Local Business Radar</h2>
                  <span className="aa-badge badge-good">$0 API Keyless</span>
                </div>
                <p style={{ fontSize: 13.5, color: "var(--muted)", marginBottom: 14 }}>
                  Discover real local businesses with public websites via Nominatim + Overpass, ready for 1-click 7-vector auditing.
                </p>
                <div className="aa-grid-2" style={{ gap: 10 }}>
                  <div>
                    <label style={{ fontSize: 12, fontWeight: 600, display: "block", marginBottom: 4 }}>Business Niche</label>
                    <input className="aa-input" value={niche} onChange={(e) => setNiche(e.target.value)} placeholder="dentist, lawyer, solar, gym..." />
                  </div>
                  <div>
                    <label style={{ fontSize: 12, fontWeight: 600, display: "block", marginBottom: 4 }}>City / Region</label>
                    <input className="aa-input" value={city} onChange={(e) => setCity(e.target.value)} placeholder="Austin, London, Miami..." />
                  </div>
                </div>
                <button type="submit" disabled={radarLoading} className="aa-btn" style={{ marginTop: 14 }}>
                  <Search size={14} /> {radarLoading ? "Scanning OpenStreetMap..." : "Discover Local Prospects"}
                </button>
              </form>

              <div className="aa-card">
                <h2 style={{ fontSize: 16, fontWeight: 700, marginBottom: 8 }}>Bulk URL / CSV Prospect Importer</h2>
                <p style={{ fontSize: 13.5, color: "var(--muted)", marginBottom: 10 }}>
                  Paste a CSV (<code className="mono">name,url,city,email</code>) or one domain per line to queue targets cleanly.
                </p>
                <textarea
                  className="aa-textarea mono"
                  rows={4}
                  value={csvText}
                  onChange={(e) => setCsvText(e.target.value)}
                  placeholder={"https://example.com\nhttps://example.org"}
                />
                <button type="button" onClick={handleImportCsv} className="aa-btn aa-btn-outline" style={{ marginTop: 10 }}>
                  Import Prospects into Radar
                </button>
              </div>
            </div>

            <div className="aa-card">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 14 }}>
                <h3 style={{ fontSize: 15, fontWeight: 700 }}>
                  Discovered Leads ({prospects.length})
                  {radarSource && <span style={{ fontWeight: 500, color: "var(--muted)", fontSize: 12.5, marginLeft: 8 }}>via {radarSource}</span>}
                </h3>
              </div>
              {prospects.length === 0 ? (
                <p style={{ fontSize: 13.5, color: "var(--muted)" }}>
                  Run a city + niche search above or import URLs to populate your audit queue.
                </p>
              ) : (
                <div style={{ overflowX: "auto" }}>
                  <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13.5 }}>
                    <thead>
                      <tr style={{ borderBottom: "1px solid var(--border)", textAlign: "left", color: "var(--muted)", fontSize: 12 }}>
                        <th style={{ padding: "8px 10px" }}>Business</th>
                        <th style={{ padding: "8px 10px" }}>Website</th>
                        <th style={{ padding: "8px 10px" }}>City / Niche</th>
                        <th style={{ padding: "8px 10px" }}>Contact</th>
                        <th style={{ padding: "8px 10px", textAlign: "right" }}>Action</th>
                      </tr>
                    </thead>
                    <tbody>
                      {prospects.map((p, idx) => (
                        <tr key={`${p.domain}-${idx}`} style={{ borderBottom: "1px solid var(--border)" }}>
                          <td style={{ padding: "10px", fontWeight: 600 }}>{p.business_name}</td>
                          <td style={{ padding: "10px" }} className="mono">{p.domain}</td>
                          <td style={{ padding: "10px", color: "var(--muted)" }}>{p.city} · {p.niche}</td>
                          <td style={{ padding: "10px", color: "var(--muted)", fontSize: 12.5 }}>{p.phone || p.email || "Extracted on audit"}</td>
                          <td style={{ padding: "10px", textAlign: "right" }}>
                            <button
                              type="button"
                              disabled={auditing}
                              onClick={() => {
                                setAuditUrl(p.url);
                                setAuditNiche(p.niche);
                                setAuditBizName(p.business_name);
                                runAudit({ url: p.url, niche: p.niche, business_name: p.business_name });
                              }}
                              className="aa-btn aa-btn-emerald"
                              style={{ padding: "6px 12px", fontSize: 12.5 }}
                            >
                              Run 7-Vector Audit <ArrowRight size={13} />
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

        {/* TAB 2: S1.2 DEEPAUDIT + S1.3 LEAKCALC + S1.9 COMPETITOR X-RAY */}
        {tab === "audit" && (
          <div style={{ display: "grid", gap: 20 }}>
            <div className="aa-card">
              <div style={{ display: "grid", gridTemplateColumns: "1.6fr 0.9fr 1fr auto auto", gap: 10, alignItems: "end" }}>
                <div>
                  <label style={{ fontSize: 12, fontWeight: 600, display: "block", marginBottom: 4 }}>Target Business Website URL</label>
                  <input className="aa-input mono" value={auditUrl} onChange={(e) => setAuditUrl(e.target.value)} placeholder="https://localbusiness.com" />
                </div>
                <div>
                  <label style={{ fontSize: 12, fontWeight: 600, display: "block", marginBottom: 4 }}>Industry Niche</label>
                  <input className="aa-input" value={auditNiche} onChange={(e) => setAuditNiche(e.target.value)} placeholder="dentist, solar, legal" />
                </div>
                <div>
                  <label style={{ fontSize: 12, fontWeight: 600, display: "block", marginBottom: 4 }}>Business Name (optional)</label>
                  <input className="aa-input" value={auditBizName} onChange={(e) => setAuditBizName(e.target.value)} placeholder="Auto-detected" />
                </div>
                <button type="button" disabled={auditing} onClick={() => runAudit()} className="aa-btn aa-btn-emerald">
                  <Activity size={14} /> {auditing ? "Scanning..." : "Run Live Audit"}
                </button>
                <button
                  type="button"
                  disabled={auditing}
                  onClick={() =>
                    runAudit({
                      url: "http://horizondental.example",
                      niche: "dentist",
                      business_name: "Horizon Dental Clinic",
                      html_override: SAMPLE_LEGACY_HTML,
                    })
                  }
                  className="aa-btn aa-btn-outline"
                >
                  <Sparkles size={14} /> Run Broken-Site Demo
                </button>
              </div>
            </div>

            {activeAudit ? (
              <>
                {/* Top KPI Strip */}
                <div className="aa-grid-4">
                  <div className="aa-card">
                    <div style={{ fontSize: 12, color: "var(--muted)", fontWeight: 600 }}>OVERALL AUDIT SCORE</div>
                    <div style={{ display: "flex", alignItems: "baseline", gap: 10, marginTop: 6 }}>
                      <span className="mono" style={{ fontSize: 34, fontWeight: 800, color: scoreColor(activeAudit.overall_score) }}>
                        {activeAudit.overall_score}
                      </span>
                      <span className="mono" style={{ fontSize: 14, color: "var(--muted)" }}>/ 100 (Grade {activeAudit.grade})</span>
                    </div>
                    <div style={{ fontSize: 12.5, color: "var(--emerald)", fontWeight: 600, marginTop: 4 }}>
                      Projected After FixForge: {activeAudit.projected_after_score}/100
                    </div>
                  </div>

                  <div className="aa-card">
                    <div style={{ fontSize: 12, color: "var(--muted)", fontWeight: 600 }}>EST. MONTHLY REVENUE LEAK</div>
                    <div className="mono" style={{ fontSize: 32, fontWeight: 800, color: "var(--crimson)", marginTop: 6 }}>
                      ${activeAudit.roi_usd.estimated_monthly_leak_usd.toLocaleString()}
                    </div>
                    <div style={{ fontSize: 12.5, color: "var(--muted)", marginTop: 4 }}>
                      ~${activeAudit.roi_usd.estimated_annual_leak_usd.toLocaleString()}/yr in leaked inquiries
                    </div>
                  </div>

                  <div className="aa-card">
                    <div style={{ fontSize: 12, color: "var(--muted)", fontWeight: 600 }}>RECOMMENDED USD PACKAGE</div>
                    <div className="mono" style={{ fontSize: 26, fontWeight: 800, color: "var(--ink)", marginTop: 6 }}>
                      ${activeAudit.roi_usd.recommended_package.one_time_usd.toLocaleString()}
                      <span style={{ fontSize: 13, fontWeight: 500, color: "var(--muted)" }}> + ${activeAudit.roi_usd.recommended_package.monthly_retainer_usd}/mo</span>
                    </div>
                    <div style={{ fontSize: 12.5, color: "var(--emerald)", fontWeight: 600, marginTop: 4 }}>
                      Est. client payback in ~{activeAudit.roi_usd.recommended_package.payback_days} days
                    </div>
                  </div>

                  <div className="aa-card">
                    <div style={{ fontSize: 12, color: "var(--muted)", fontWeight: 600 }}>RESPONSE &amp; STACK</div>
                    <div className="mono" style={{ fontSize: 24, fontWeight: 700, marginTop: 6 }}>
                      {Math.round(activeAudit.ttfb_ms)} ms <span style={{ fontSize: 13, color: "var(--muted)" }}>TTFB</span>
                    </div>
                    <div style={{ fontSize: 12.5, color: "var(--muted)", marginTop: 4 }}>
                      {activeAudit.flaw_count} flaws ({activeAudit.critical_count} critical) · {activeAudit.detected_stack.join(", ")}
                    </div>
                  </div>
                </div>

                {/* 7-Vector Breakdown + Flaw Register */}
                <div className="aa-grid-2">
                  <div className="aa-card">
                    <h3 style={{ fontSize: 15.5, fontWeight: 700, marginBottom: 14 }}>7-Vector Diagnostic Breakdown</h3>
                    <div style={{ display: "grid", gap: 12 }}>
                      {Object.entries(activeAudit.vector_scores).map(([k, val]) => (
                        <div key={k}>
                          <div style={{ display: "flex", justifyContent: "space-between", fontSize: 13, marginBottom: 4 }}>
                            <span style={{ fontWeight: 600 }}>{VECTOR_LABELS[k] || k}</span>
                            <span className="mono" style={{ fontWeight: 700, color: scoreColor(val) }}>{val}/100</span>
                          </div>
                          <div style={{ height: 7, background: "var(--surface-alt)", borderRadius: 999, overflow: "hidden" }}>
                            <div style={{ width: `${val}%`, height: "100%", background: scoreColor(val), borderRadius: 999 }} />
                          </div>
                        </div>
                      ))}
                    </div>

                    <div style={{ marginTop: 20, paddingTop: 16, borderTop: "1px solid var(--border)", display: "flex", gap: 8, flexWrap: "wrap" }}>
                      <button type="button" onClick={() => setTab("fixforge")} className="aa-btn aa-btn-emerald">
                        Inspect Live Fixed Site &amp; AI Bot <ArrowRight size={14} />
                      </button>
                      <button
                        type="button"
                        onClick={() => {
                          setTab("outreach");
                          generateOutreach();
                        }}
                        className="aa-btn aa-btn-outline"
                      >
                        Draft Client Outreach
                      </button>
                    </div>
                  </div>

                  <div className="aa-card">
                    <h3 style={{ fontSize: 15.5, fontWeight: 700, marginBottom: 14 }}>
                      Prioritized Flaw &amp; Revenue Leak Ledger ({activeAudit.flaw_count})
                    </h3>
                    <div style={{ display: "grid", gap: 10, maxHeight: 390, overflowY: "auto", paddingRight: 4 }}>
                      {activeAudit.flaws.map((f, i) => (
                        <div key={i} className="aa-card-alt" style={{ padding: 13 }}>
                          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
                            <span className={`aa-badge ${f.severity === "CRITICAL" ? "badge-critical" : f.severity === "HIGH" ? "badge-high" : "badge-medium"}`}>
                              {f.severity}
                            </span>
                            <span className="mono" style={{ fontSize: 12.5, fontWeight: 700, color: "var(--crimson)" }}>
                              -${f.est_monthly_leak_usd}/mo
                            </span>
                          </div>
                          <div style={{ fontWeight: 700, fontSize: 13.5, marginTop: 6 }}>{f.title}</div>
                          <div style={{ fontSize: 12.5, color: "var(--muted)", marginTop: 2 }}>{f.detail}</div>
                          <div className="mono" style={{ fontSize: 11, color: "var(--emerald)", marginTop: 5 }}>
                            Fix Module: {f.fix_module}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>

                {/* S1.9 Competitor X-Ray */}
                <div className="aa-card">
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12, marginBottom: 12 }}>
                    <div>
                      <h3 style={{ fontSize: 15.5, fontWeight: 700 }}>S1.9 Local Competitor X-Ray</h3>
                      <p style={{ fontSize: 13, color: "var(--muted)" }}>
                        Benchmark {activeAudit.domain} head-to-head against a top local rival to sharpen your proposal urgency.
                      </p>
                    </div>
                    <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
                      <input className="aa-input mono" style={{ width: 250 }} value={compUrl} onChange={(e) => setCompUrl(e.target.value)} placeholder="https://rival-business.com" />
                      <button type="button" disabled={xrayLoading} onClick={runCompetitorXRay} className="aa-btn">
                        <TrendingUp size={14} /> {xrayLoading ? "Benchmarking..." : "Run Competitor X-Ray"}
                      </button>
                    </div>
                  </div>

                  {xrayResult && (
                    <div className="aa-card-alt" style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 16 }}>
                      <div>
                        <div style={{ fontSize: 12, color: "var(--muted)", fontWeight: 600 }}>COMPETITIVE VERDICT</div>
                        <div style={{ fontWeight: 700, fontSize: 15, marginTop: 3 }}>{xrayResult.headline}</div>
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
              <div className="aa-card" style={{ textAlign: "center", padding: 42 }}>
                <Globe size={28} style={{ color: "var(--muted)", marginBottom: 10 }} />
                <h3 style={{ fontSize: 17, fontWeight: 700 }}>Run your first 7-vector business audit</h3>
                <p style={{ color: "var(--muted)", fontSize: 14, marginTop: 6 }}>
                  Enter any live business URL above or click <strong>Run Broken-Site Demo</strong> to see the complete FixForge pipeline in seconds.
                </p>
              </div>
            )}

            {audits.length > 1 && (
              <div className="aa-card">
                <h3 style={{ fontSize: 14.5, fontWeight: 700, marginBottom: 10 }}>Recent Audits ({audits.length})</h3>
                <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                  {audits.slice(0, 8).map((a) => (
                    <button
                      key={a.audit_id}
                      type="button"
                      onClick={() => {
                        setActiveAudit(a);
                        loadReportBundle(a.share_token);
                      }}
                      className={`aa-tab ${activeAudit?.audit_id === a.audit_id ? "active" : ""}`}
                      style={{ border: "1px solid var(--border)" }}
                    >
                      <span className="mono">{a.domain}</span>
                      <span style={{ color: scoreColor(a.overall_score), fontWeight: 800 }}>{a.overall_score}</span>
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* TAB 3: S1.4 LIVEPREVIEWER + S1.5 FIXFORGE 4-MODULE FACTORY */}
        {tab === "fixforge" && (
          <div style={{ display: "grid", gap: 20 }}>
            {!activeAudit ? (
              <div className="aa-card">Run an audit first on the 7-Vector Audit tab to compile the live Before/After FixForge suite.</div>
            ) : (
              <>
                <div className="aa-card" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12 }}>
                  <div>
                    <h2 style={{ fontSize: 17, fontWeight: 700 }}>
                      S1.4/S1.5 FixForge Deliverables — {activeAudit.brand_profile.business_name}
                    </h2>
                    <div style={{ fontSize: 13, color: "var(--muted)", marginTop: 2 }}>
                      Before: <strong style={{ color: "var(--crimson)" }}>{activeAudit.overall_score}/100</strong> → Fixed Preview: <strong style={{ color: "var(--emerald)" }}>{activeAudit.projected_after_score}/100</strong>
                    </div>
                  </div>
                  <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                    <button type="button" onClick={() => setViewport("desktop")} className={`aa-tab ${viewport === "desktop" ? "active" : ""}`} style={{ border: "1px solid var(--border)" }}>
                      <Monitor size={14} /> Desktop
                    </button>
                    <button type="button" onClick={() => setViewport("mobile")} className={`aa-tab ${viewport === "mobile" ? "active" : ""}`} style={{ border: "1px solid var(--border)" }}>
                      <Smartphone size={14} /> Mobile 390px
                    </button>
                    <button type="button" onClick={() => copyText("share", shareUrl)} className="aa-btn aa-btn-outline">
                      {copiedId === "share" ? <Check size={14} /> : <Copy size={14} />}
                      {copiedId === "share" ? "Copied Link" : "Copy Client Proof URL"}
                    </button>
                    <Link href={`/r/${activeAudit.share_token}`} target="_blank" className="aa-btn aa-btn-emerald">
                      Open Public /r/ Report <ExternalLink size={14} />
                    </Link>
                  </div>
                </div>

                <div style={{ display: "grid", gridTemplateColumns: "1.35fr 0.65fr", gap: 18 }}>
                  {/* Live Fixed HTML5 Website Preview */}
                  <div className="aa-card" style={{ padding: 14 }}>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
                      <span className="mono" style={{ fontSize: 12, color: "var(--muted)" }}>
                        Module A · Standalone HTML5 Mobile-First Site (Interactive Iframe)
                      </span>
                      <a
                        href={`/api/apexaudit/preview/${activeAudit.share_token}.html`}
                        target="_blank"
                        rel="noreferrer"
                        style={{ fontSize: 12, color: "var(--emerald)", fontWeight: 600, textDecoration: "none" }}
                      >
                        Full-screen HTML ↗
                      </a>
                    </div>
                    <div style={{ display: "flex", justifyContent: "center", background: "#e5e2d9", borderRadius: 8, padding: viewport === "mobile" ? 16 : 0, overflow: "hidden" }}>
                      <iframe
                        title="FixForge Live Fixed Site Preview"
                        src={`/api/apexaudit/preview/${activeAudit.share_token}.html`}
                        style={{
                          width: viewport === "mobile" ? 390 : "100%",
                          height: 540,
                          border: "1px solid var(--border-strong)",
                          borderRadius: 8,
                          background: "#ffffff",
                        }}
                      />
                    </div>
                  </div>

                  {/* Module B Live Grounded AI Receptionist Tester */}
                  <div className="aa-card" style={{ display: "flex", flexDirection: "column", height: 590 }}>
                    <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 10 }}>
                      <Bot size={16} style={{ color: "var(--emerald)" }} />
                      <h3 style={{ fontSize: 14.5, fontWeight: 700 }}>Module B · 24/7 AI Receptionist Test</h3>
                    </div>
                    <p style={{ fontSize: 12.5, color: "var(--muted)", marginBottom: 10 }}>
                      Grounded exclusively on {activeAudit.brand_profile.business_name}&apos;s public profile &amp; services.
                    </p>
                    <div style={{ flex: 1, overflowY: "auto", background: "var(--bg)", border: "1px solid var(--border)", borderRadius: 8, padding: 12, display: "flex", flexDirection: "column", gap: 8 }}>
                      {chatLog.map((m, idx) => (
                        <div
                          key={idx}
                          style={{
                            alignSelf: m.role === "user" ? "flex-end" : "flex-start",
                            maxWidth: "88%",
                            background: m.role === "user" ? "var(--ink)" : "#ffffff",
                            color: m.role === "user" ? "#fbfaf7" : "var(--ink)",
                            border: m.role === "user" ? "none" : "1px solid var(--border)",
                            padding: "8px 11px",
                            borderRadius: 9,
                            fontSize: 13,
                          }}
                        >
                          {m.text}
                        </div>
                      ))}
                    </div>
                    <form onSubmit={sendChat} style={{ display: "flex", gap: 8, marginTop: 10 }}>
                      <input
                        className="aa-input"
                        value={chatInput}
                        onChange={(e) => setChatInput(e.target.value)}
                        placeholder="Ask about pricing, booking, or services..."
                      />
                      <button type="submit" className="aa-btn aa-btn-emerald" style={{ padding: "8px 12px" }}>
                        <Send size={14} />
                      </button>
                    </form>
                  </div>
                </div>

                {/* Modules B / C / D Embed Snippets & SEO Patches */}
                {activeBundle && (
                  <div className="aa-card">
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10, marginBottom: 12 }}>
                      <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                        {[
                          { id: "chatbot", label: "Module B · Chatbot Embed JS" },
                          { id: "analytics", label: "Module C · Cookieless Analytics" },
                          { id: "jsonld", label: "Module D · LocalBusiness JSON-LD" },
                          { id: "sitemap", label: "Module D · Sitemap & Robots.txt" },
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
                        style={{ padding: "6px 12px", fontSize: 12.5 }}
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

        {/* TAB 4: S1.6 OUTREACHFORGE (HUMAN APPROVAL GATE) */}
        {tab === "outreach" && (
          <div style={{ display: "grid", gap: 20 }}>
            <div className="aa-card">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12 }}>
                <div>
                  <h2 style={{ fontSize: 17, fontWeight: 700 }}>S1.6 OutreachForge — Human-Approved Multi-Channel Queue</h2>
                  <p style={{ fontSize: 13.5, color: "var(--muted)", marginTop: 2 }}>
                    Every message cites verified audit flaws, embeds the live Before/After link, includes an opt-out footer, and requires explicit human sign-off.
                  </p>
                </div>
                <div style={{ display: "flex", gap: 8 }}>
                  <button type="button" disabled={!activeAudit} onClick={generateOutreach} className="aa-btn">
                    <Sparkles size={14} /> Generate Personalized Drafts
                  </button>
                  {outreach && (
                    <button type="button" onClick={approveOutreachForActive} className="aa-btn aa-btn-emerald">
                      <CheckCircle2 size={14} /> Approve Draft in CRM
                    </button>
                  )}
                </div>
              </div>
              {outreachError && (
                <div className="aa-badge badge-critical" style={{ marginTop: 12 }}>
                  <ShieldAlert size={13} /> {outreachError}
                </div>
              )}
            </div>

            {outreach && (
              <div className="aa-grid-2">
                <div className="aa-card">
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
                    <h3 style={{ fontSize: 15, fontWeight: 700 }}>Email Draft (Human Review Required)</h3>
                    <button type="button" onClick={() => copyText("email", `Subject: ${outreach.email_subject}\n\n${outreach.email_body}`)} className="aa-btn aa-btn-outline" style={{ padding: "5px 10px", fontSize: 12 }}>
                      {copiedId === "email" ? "Copied" : "Copy Email"}
                    </button>
                  </div>
                  <div style={{ fontSize: 12.5, color: "var(--muted)", marginBottom: 8 }}>
                    Subject: <strong style={{ color: "var(--ink)" }}>{outreach.email_subject}</strong>
                  </div>
                  <pre style={{ whiteSpace: "pre-wrap", fontFamily: "inherit", fontSize: 13.5, background: "var(--bg)", border: "1px solid var(--border)", borderRadius: 8, padding: 14 }}>
                    {outreach.email_body}
                  </pre>
                </div>

                <div style={{ display: "grid", gap: 16 }}>
                  <div className="aa-card">
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
                      <h3 style={{ fontSize: 15, fontWeight: 700 }}>WhatsApp / SMS Draft</h3>
                      <button type="button" onClick={() => copyText("wa", outreach.whatsapp_message)} className="aa-btn aa-btn-outline" style={{ padding: "5px 10px", fontSize: 12 }}>
                        {copiedId === "wa" ? "Copied" : "Copy"}
                      </button>
                    </div>
                    <p style={{ fontSize: 13.5, background: "var(--bg)", border: "1px solid var(--border)", borderRadius: 8, padding: 12 }}>
                      {outreach.whatsapp_message}
                    </p>
                  </div>

                  <div className="aa-card">
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
                      <h3 style={{ fontSize: 15, fontWeight: 700 }}>LinkedIn Founder DM</h3>
                      <button type="button" onClick={() => copyText("li", outreach.linkedin_dm)} className="aa-btn aa-btn-outline" style={{ padding: "5px 10px", fontSize: 12 }}>
                        {copiedId === "li" ? "Copied" : "Copy"}
                      </button>
                    </div>
                    <p style={{ fontSize: 13.5, background: "var(--bg)", border: "1px solid var(--border)", borderRadius: 8, padding: 12 }}>
                      {outreach.linkedin_dm}
                    </p>
                  </div>
                </div>
              </div>
            )}

            <div className="aa-grid-2">
              <div className="aa-card">
                <h3 style={{ fontSize: 15, fontWeight: 700, marginBottom: 8 }}>Deliverability &amp; SPF / DMARC Health Check</h3>
                <div style={{ display: "flex", gap: 8 }}>
                  <input className="aa-input mono" value={dnsDomain} onChange={(e) => setDnsDomain(e.target.value)} placeholder="yourdomain.com" />
                  <button type="button" onClick={checkDns} className="aa-btn aa-btn-outline">Check DNS</button>
                </div>
                {dnsResult && (
                  <div className="aa-card-alt" style={{ marginTop: 12, fontSize: 12.5 }}>
                    <div><strong>Domain resolves:</strong> {dnsResult.dns_a_record_resolves ? "Yes" : "Not yet"}</div>
                    <div className="mono" style={{ marginTop: 4 }}>SPF: {dnsResult.recommended_spf}</div>
                    <div className="mono" style={{ marginTop: 4 }}>DMARC: {dnsResult.recommended_dmarc}</div>
                    <div style={{ marginTop: 6, color: "var(--muted)" }}>{dnsResult.warmup_guideline}</div>
                  </div>
                )}
              </div>

              <form onSubmit={addSuppression} className="aa-card">
                <h3 style={{ fontSize: 15, fontWeight: 700, marginBottom: 8 }}>Opt-Out Suppression List ({suppressionList.length})</h3>
                <p style={{ fontSize: 12.5, color: "var(--muted)", marginBottom: 10 }}>
                  Any domain or email added here is permanently blocked from OutreachForge draft generation.
                </p>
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

        {/* TAB 5: S1.7 DEALCRM & USD PROPOSALS */}
        {tab === "crm" && (
          <div style={{ display: "grid", gap: 20 }}>
            <div className="aa-card">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 14 }}>
                <h2 style={{ fontSize: 17, fontWeight: 700 }}>S1.7 Agency Deal Pipeline ({deals.length} Deals · USD)</h2>
                <span className="mono" style={{ fontSize: 13, fontWeight: 700, color: "var(--emerald)" }}>
                  Open Pipeline: ${(portal?.pipeline_value_usd || 0).toLocaleString()} USD
                </span>
              </div>

              {deals.length === 0 ? (
                <p style={{ fontSize: 13.5, color: "var(--muted)" }}>Audited websites automatically appear as qualified deals here.</p>
              ) : (
                <div style={{ overflowX: "auto" }}>
                  <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13.5 }}>
                    <thead>
                      <tr style={{ borderBottom: "1px solid var(--border)", textAlign: "left", color: "var(--muted)", fontSize: 12 }}>
                        <th style={{ padding: "8px 10px" }}>Client</th>
                        <th style={{ padding: "8px 10px" }}>Score Lift</th>
                        <th style={{ padding: "8px 10px" }}>Build / Retainer (USD)</th>
                        <th style={{ padding: "8px 10px" }}>Pipeline Stage</th>
                        <th style={{ padding: "8px 10px", textAlign: "right" }}>Proposal &amp; Proof</th>
                      </tr>
                    </thead>
                    <tbody>
                      {deals.map((d) => (
                        <tr key={d.deal_id} style={{ borderBottom: "1px solid var(--border)" }}>
                          <td style={{ padding: "10px" }}>
                            <div style={{ fontWeight: 700 }}>{d.business_name}</div>
                            <div className="mono" style={{ fontSize: 12, color: "var(--muted)" }}>{d.domain}</div>
                          </td>
                          <td style={{ padding: "10px" }} className="mono">
                            <span style={{ color: scoreColor(d.score), fontWeight: 700 }}>{d.score}</span> → <span style={{ color: "var(--emerald)", fontWeight: 700 }}>{d.after_score}</span>
                          </td>
                          <td style={{ padding: "10px" }} className="mono">
                            <strong>${d.est_value_usd.toLocaleString()}</strong> + ${d.retainer_usd}/mo
                          </td>
                          <td style={{ padding: "10px" }}>
                            <select
                              className="aa-select"
                              style={{ width: 190, padding: "6px 10px", fontSize: 12.5 }}
                              value={d.stage}
                              onChange={(e) => updateDealStage(d.deal_id, e.target.value)}
                            >
                              {(stages.length ? stages : ["AUDITED", "OUTREACH_APPROVED", "CONTACTED", "REPLIED", "PROPOSAL_SENT", "WON_PAID"]).map((st) => (
                                <option key={st} value={st}>{st}</option>
                              ))}
                            </select>
                          </td>
                          <td style={{ padding: "10px", textAlign: "right" }}>
                            <div style={{ display: "inline-flex", gap: 6 }}>
                              <button type="button" onClick={() => openProposal(d.deal_id)} className="aa-btn aa-btn-outline" style={{ padding: "6px 10px", fontSize: 12 }}>
                                USD Proposal
                              </button>
                              <Link href={`/r/${d.share_token}`} target="_blank" className="aa-btn" style={{ padding: "6px 10px", fontSize: 12 }}>
                                Proof Page ↗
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
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 12 }}>
                  <div>
                    <div className="mono" style={{ fontSize: 11.5, color: "var(--emerald)", fontWeight: 700 }}>
                      USD PROPOSAL · {proposal.proposal_id}
                    </div>
                    <h3 className="serif" style={{ fontSize: 24, marginTop: 4 }}>
                      {proposal.agency_name} → {proposal.client_name}
                    </h3>
                    <p style={{ fontSize: 13.5, color: "var(--muted)" }}>
                      Remediation Roadmap for {proposal.domain}: Score {proposal.current_score}/100 → Target {proposal.target_score}/100
                    </p>
                  </div>
                  <div style={{ textAlign: "right" }} className="mono">
                    <div style={{ fontSize: 26, fontWeight: 800 }}>${proposal.one_time_build_usd.toLocaleString()} USD</div>
                    <div style={{ fontSize: 12.5, color: "var(--muted)" }}>
                      50% Deposit: ${proposal.deposit_50pct_usd.toLocaleString()} · Retainer: ${proposal.monthly_retainer_usd}/mo
                    </div>
                  </div>
                </div>
                <ul style={{ marginTop: 14, paddingLeft: 18, fontSize: 13.5, display: "grid", gap: 6 }}>
                  {proposal.deliverables.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}

        {/* TAB 6: S1.8 CLIENT PORTAL + S1.10 WHITE-LABEL & FORGEGATE */}
        {tab === "portal" && (
          <div style={{ display: "grid", gap: 20 }}>
            <div className="aa-grid-3">
              <div className="aa-card">
                <div style={{ fontSize: 12, color: "var(--muted)", fontWeight: 600 }}>OPEN PIPELINE (USD)</div>
                <div className="mono" style={{ fontSize: 30, fontWeight: 800, marginTop: 6 }}>
                  ${(portal?.pipeline_value_usd || 0).toLocaleString()}
                </div>
              </div>
              <div className="aa-card">
                <div style={{ fontSize: 12, color: "var(--muted)", fontWeight: 600 }}>CLOSED ONE-TIME BUILDS</div>
                <div className="mono" style={{ fontSize: 30, fontWeight: 800, color: "var(--emerald)", marginTop: 6 }}>
                  ${(portal?.won_revenue_usd || 0).toLocaleString()}
                </div>
              </div>
              <div className="aa-card">
                <div style={{ fontSize: 12, color: "var(--muted)", fontWeight: 600 }}>ACTIVE RETAINER MRR</div>
                <div className="mono" style={{ fontSize: 30, fontWeight: 800, color: "var(--emerald)", marginTop: 6 }}>
                  ${(portal?.retainer_mrr_usd || 0).toLocaleString()}/mo
                </div>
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
                  <h3 style={{ fontSize: 16, fontWeight: 700 }}>ForgeGate Ed25519 License Activation</h3>
                </div>
                <p style={{ fontSize: 13, color: "var(--muted)", marginBottom: 12 }}>
                  Paste an <code className="mono">apexaudit</code> or All-Access (<code className="mono">*</code>) <code className="mono">FORGE1</code> key minted on ForgeLaunch to unlock unlimited agency audits and Pro White-Label Pack exports.
                </p>
                <div style={{ display: "flex", gap: 8 }}>
                  <input
                    className="aa-input mono"
                    value={licenseKey}
                    onChange={(e) => setLicenseKey(e.target.value)}
                    placeholder="FORGE1.eyJ..."
                  />
                  <button type="button" onClick={() => checkLicense(licenseKey)} className="aa-btn">
                    Verify Key
                  </button>
                </div>
                <div style={{ marginTop: 12, display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
                  <span className="mono" style={{ fontSize: 12.5 }}>
                    Status: <strong>{licenseStatus.valid ? `Active (${licenseStatus.tier})` : `Free (${licenseStatus.reason || "no_key"})`}</strong>
                  </span>
                  <button type="button" onClick={testWhiteLabelPack} className="aa-btn aa-btn-outline" style={{ padding: "6px 12px", fontSize: 12.5 }}>
                    Test Pro White-Label Export
                  </button>
                </div>
                {wlPackStatus && (
                  <div className="aa-card-alt" style={{ marginTop: 10, fontSize: 12.5 }}>{wlPackStatus}</div>
                )}
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
