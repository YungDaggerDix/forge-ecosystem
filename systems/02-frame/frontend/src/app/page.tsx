"use client";

import { useCallback, useEffect, useState } from "react";
import {
  Activity,
  BarChart3,
  Check,
  Copy,
  Download,
  FileText,
  Film,
  Image as ImageIcon,
  KeyRound,
  Link2,
  Menu,
  Moon,
  Scissors,
  Server,
  Sparkles,
  Sun,
  TrendingUp,
  X,
} from "lucide-react";
import { OutlierVelocityChart, RetentionCurveChart } from "@/components/RetentionCharts";
import StudioStage from "@/components/StudioStage";
import ThumbnailLab from "@/components/ThumbnailLab";
import type {
  AttributionSummary,
  ChannelAnalysis,
  CreditSummary,
  FoundryBrief,
  FrameProject,
  OutlierItem,
  PublishPack,
  RenderJob,
} from "@/lib/types";

type TabId = "outliers" | "scriptroom" | "stage" | "thumbnails" | "captions" | "channel";

const TABS: { id: TabId; label: string; icon: React.ReactNode }[] = [
  { id: "outliers", label: "Outlier Desk", icon: <TrendingUp size={14} /> },
  { id: "scriptroom", label: "Scriptroom", icon: <FileText size={14} /> },
  { id: "stage", label: "Studio Stage", icon: <Film size={14} /> },
  { id: "thumbnails", label: "Thumbnail Lab", icon: <ImageIcon size={14} /> },
  { id: "captions", label: "Captions & Clips", icon: <Scissors size={14} /> },
  { id: "channel", label: "Channel & USD", icon: <BarChart3 size={14} /> },
];

function FrameMark({ size = 28 }: { size?: number }) {
  return (
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" fill="none" width={size} height={size} aria-label="Frame logo">
      <rect width="64" height="64" rx="14" fill="#12151e" />
      <path d="M13 24V15h9M42 15h9v9M51 40v9h-9M22 49h-9v-9" stroke="#f1f5f9" strokeWidth="3.2" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M26 22l16 10-16 10V22z" fill="#f59e0b" />
    </svg>
  );
}

export default function FrameStudioPage() {
  const [mode, setMode] = useState<"dark" | "light">("dark");
  const [scrolled, setScrolled] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [activeTab, setActiveTab] = useState<TabId>("outliers");

  const [licenseOpen, setLicenseOpen] = useState(false);
  const [licenseKey, setLicenseKey] = useState("");
  const [licenseInfo, setLicenseInfo] = useState<{ valid: boolean; tier: string; reason: string } | null>(null);

  // Core studio data
  const [briefs, setBriefs] = useState<FoundryBrief[]>([]);
  const [projects, setProjects] = useState<FrameProject[]>([]);
  const [activeProject, setActiveProject] = useState<FrameProject | null>(null);
  const [credits, setCredits] = useState<CreditSummary | null>(null);
  const [jobs, setJobs] = useState<RenderJob[]>([]);
  const [attribution, setAttribution] = useState<AttributionSummary | null>(null);

  // Outlier Desk state
  const [niche, setNiche] = useState("saas");
  const [outlierQuery, setOutlierQuery] = useState("");
  const [outliers, setOutliers] = useState<OutlierItem[]>([]);
  const [outlierSources, setOutlierSources] = useState<string[]>([]);
  const [titleInput, setTitleInput] = useState("I Replaced $297/mo of SaaS Tools With One Open-Core Stack");
  const [titleGrade, setTitleGrade] = useState<{ score: number; grade: string; rewrites: string[]; factors: { name: string; delta: number; note: string }[] } | null>(null);

  // Scriptroom form state
  const [topicInput, setTopicInput] = useState("");
  const [formatMode, setFormatMode] = useState<"dual" | "16:9" | "9:16">("dual");
  const [busy, setBusy] = useState(false);
  const [toast, setToast] = useState<string | null>(null);

  // Captions tab state
  const [captionPreview, setCaptionPreview] = useState<{ srt: string; ass: string } | null>(null);
  const [captionAspect, setCaptionAspect] = useState<"16:9" | "9:16">("16:9");

  // Channel & Attribution tab state
  const [channelUrl, setChannelUrl] = useState("");
  const [channelReport, setChannelReport] = useState<ChannelAnalysis | null>(null);
  const [publishPack, setPublishPack] = useState<PublishPack | null>(null);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [viewEdits, setViewEdits] = useState<Record<string, string>>({});

  useEffect(() => {
    const saved = typeof window !== "undefined" ? localStorage.getItem("frame_mode") : null;
    if (saved === "light" || saved === "dark") setMode(saved);
    const savedKey = typeof window !== "undefined" ? localStorage.getItem("frame_license_key") : null;
    if (savedKey) setLicenseKey(savedKey);
  }, []);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 14);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  const flash = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast((cur) => (cur === msg ? null : cur)), 3600);
  };

  const toggleMode = () => {
    const next = mode === "dark" ? "light" : "dark";
    setMode(next);
    if (typeof window !== "undefined") localStorage.setItem("frame_mode", next);
  };

  const loadAll = useCallback(async () => {
    try {
      const [br, pr, cr, jb, at] = await Promise.all([
        fetch("/api/frame/foundry-briefs").then((r) => (r.ok ? r.json() : { briefs: [] })),
        fetch("/api/frame/projects").then((r) => (r.ok ? r.json() : { projects: [] })),
        fetch("/api/frame/credits").then((r) => (r.ok ? r.json() : null)),
        fetch("/api/frame/render-jobs").then((r) => (r.ok ? r.json() : { jobs: [] })),
        fetch("/api/frame/attribution/summary").then((r) => (r.ok ? r.json() : null)),
      ]);
      setBriefs(br.briefs || []);
      const plist: FrameProject[] = pr.projects || [];
      setProjects(plist);
      if (plist.length && !activeProject) setActiveProject(plist[0]);
      if (cr) setCredits(cr);
      setJobs(jb.jobs || []);
      if (at) setAttribution(at);
    } catch {
      flash("Could not reach Frame API backend.");
    }
  }, [activeProject]);

  const runOutlierScan = useCallback(async (targetNiche?: string) => {
    const n = targetNiche || niche;
    const res = await fetch("/api/frame/outliers/scan", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ niche: n, query: outlierQuery, limit: 8 }),
    });
    if (res.ok) {
      const data = await res.json();
      setOutliers(data.outliers || []);
      setOutlierSources(data.sources || []);
    }
  }, [niche, outlierQuery]);

  const runTitleGrade = useCallback(async (val?: string) => {
    const res = await fetch("/api/frame/outliers/grade-title", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title: val ?? titleInput, niche }),
    });
    if (res.ok) setTitleGrade(await res.json());
  }, [titleInput, niche]);

  useEffect(() => {
    loadAll();
    runOutlierScan("saas");
    runTitleGrade("I Replaced $297/mo of SaaS Tools With One Open-Core Stack");
  }, []);

  useEffect(() => {
    if (activeTab !== "captions" || !activeProject) return;
    fetch(`/api/frame/projects/${encodeURIComponent(activeProject.id)}/captions?format=json&aspect=${captionAspect}`)
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => {
        if (d) setCaptionPreview({ srt: d.srt || "", ass: d.ass || "" });
      })
      .catch(() => {});
  }, [activeTab, activeProject?.id, captionAspect]);

  async function importFoundryBrief(slug: string) {
    setBusy(true);
    try {
      const res = await fetch("/api/frame/projects/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ product_slug: slug, format_mode: formatMode }),
      });
      if (res.ok) {
        const proj: FrameProject = await res.json();
        setProjects((prev) => [proj, ...prev.filter((p) => p.id !== proj.id)]);
        setActiveProject(proj);
        setActiveTab("scriptroom");
        flash(`Imported ${proj.product_name} brief into Scriptroom.`);
        fetch("/api/frame/credits").then((r) => (r.ok ? r.json() : null)).then((c) => c && setCredits(c));
      }
    } finally {
      setBusy(false);
    }
  }

  async function generateCustomScript(topic?: string) {
    const t = (topic ?? topicInput).trim() || "Why Open-Core Software Beats Bloated Monthly Subscriptions";
    setBusy(true);
    try {
      const res = await fetch("/api/frame/projects/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ topic: t, niche, format_mode: formatMode }),
      });
      if (res.ok) {
        const proj: FrameProject = await res.json();
        setProjects((prev) => [proj, ...prev.filter((p) => p.id !== proj.id)]);
        setActiveProject(proj);
        setActiveTab("scriptroom");
        flash(`Generated "${proj.title.slice(0, 40)}"`);
      }
    } finally {
      setBusy(false);
    }
  }

  async function selectHook(hookId: string) {
    if (!activeProject) return;
    const res = await fetch(`/api/frame/projects/${encodeURIComponent(activeProject.id)}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ active_hook_id: hookId }),
    });
    if (res.ok) {
      const upd: FrameProject = await res.json();
      setActiveProject(upd);
      setProjects((prev) => prev.map((p) => (p.id === upd.id ? upd : p)));
      flash("Updated opening hook variant.");
    }
  }

  async function queueWorkerJob(aspect: "16:9" | "9:16", encoder: string) {
    if (!activeProject) return;
    const res = await fetch("/api/frame/render-jobs", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        project_id: activeProject.id,
        project_title: activeProject.title,
        aspect,
        encoder,
        tts: "none",
      }),
    });
    if (res.ok) {
      const jb = await fetch("/api/frame/render-jobs").then((r) => r.json());
      setJobs(jb.jobs || []);
    }
  }

  async function runChannelAnalysis() {
    const res = await fetch("/api/frame/channel/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url_or_handle: channelUrl || "https://www.youtube.com/watch?v=demo", niche }),
    });
    if (res.ok) setChannelReport(await res.json());
  }

  async function mintAttributionLink() {
    if (!activeProject) return;
    const res = await fetch("/api/frame/attribution/links", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        project_id: activeProject.id,
        product_slug: activeProject.product_slug || "frame",
        project_title: activeProject.title,
        platform: "youtube",
        placement: "description",
      }),
    });
    if (res.ok) {
      const data = await res.json();
      const summary = await fetch("/api/frame/attribution/summary").then((r) => r.json());
      setAttribution(summary);
      flash(`Minted tracked link: ${data.link.utm_campaign}`);
      // Auto-build Publish Pack with this new tracking URL
      const pp = await fetch(`/api/frame/projects/${encodeURIComponent(activeProject.id)}/publish-pack`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ tracking_url: data.link.tracking_url }),
      });
      if (pp.ok) setPublishPack(await pp.json());
    }
  }

  async function saveViews(linkId: string) {
    const val = Number(viewEdits[linkId]);
    if (Number.isNaN(val) || val < 0) return;
    const res = await fetch(`/api/frame/attribution/${encodeURIComponent(linkId)}/views`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ views: Math.round(val) }),
    });
    if (res.ok) {
      const d = await res.json();
      setAttribution(d.summary);
      flash("Updated video view count and recalculated USD RPM-SaaS.");
    }
  }

  async function checkLicense() {
    if (typeof window !== "undefined") localStorage.setItem("frame_license_key", licenseKey.trim());
    const res = await fetch("/api/frame/license-status", {
      headers: licenseKey.trim() ? { "X-Forge-License": licenseKey.trim() } : {},
    });
    if (res.ok) setLicenseInfo(await res.json());
  }

  function copyText(id: string, text: string) {
    navigator.clipboard?.writeText(text).catch(() => {});
    setCopiedId(id);
    setTimeout(() => setCopiedId((cur) => (cur === id ? null : cur)), 1800);
  }

  return (
    <div className="fr-shell" data-frame-mode={mode}>
      {/* Sticky Scroll-Morphing Header */}
      <header className={`fr-nav ${scrolled ? "scrolled" : ""}`}>
        <div className="fr-container fr-nav-inner">
          <button
            type="button"
            onClick={() => setActiveTab("outliers")}
            className="fr-brand"
            style={{ background: "none", border: "none", cursor: "pointer" }}
          >
            <FrameMark size={28} />
            <span>Frame</span>
            <span className="fr-brand-sub">Video Studio</span>
          </button>

          <nav className="fr-tabs" aria-label="Frame workspaces">
            {TABS.map((t) => (
              <button
                key={t.id}
                id={`tab-${t.id}`}
                type="button"
                onClick={() => setActiveTab(t.id)}
                className={`fr-tab ${activeTab === t.id ? "active" : ""}`}
              >
                {t.icon}
                {t.label}
              </button>
            ))}
          </nav>

          <div className="fr-nav-actions">
            <div className="fr-nav-desk-actions" style={{ display: "flex", alignItems: "center", gap: "8px" }}>
              <button
                id="btn-theme-toggle"
                type="button"
                onClick={toggleMode}
                className="fr-btn fr-btn-sm"
                aria-label="Toggle dark or light theme"
              >
                {mode === "dark" ? <Sun size={14} /> : <Moon size={14} />}
                {mode === "dark" ? "Light" : "Dark"}
              </button>
              <button type="button" onClick={() => setLicenseOpen(true)} className="fr-btn fr-btn-sm">
                <KeyRound size={14} />
                {licenseInfo?.valid ? licenseInfo.tier.toUpperCase() : "License"}
              </button>
            </div>
            <button
              type="button"
              className="fr-btn fr-btn-sm fr-mobile-trigger"
              onClick={() => setMobileOpen((o) => !o)}
              aria-label="Toggle navigation menu"
            >
              {mobileOpen ? <X size={16} /> : <Menu size={16} />}
            </button>
          </div>
        </div>

        {mobileOpen && (
          <div className="fr-mobile-drawer">
            {TABS.map((t) => (
              <button
                key={t.id}
                type="button"
                onClick={() => {
                  setActiveTab(t.id);
                  setMobileOpen(false);
                }}
                className={`fr-btn ${activeTab === t.id ? "fr-btn-amber" : ""}`}
                style={{ justifyContent: "flex-start" }}
              >
                {t.icon}
                {t.label}
              </button>
            ))}
            <div style={{ display: "flex", gap: "8px", marginTop: "6px" }}>
              <button type="button" onClick={toggleMode} className="fr-btn fr-btn-sm" style={{ flex: 1 }}>
                {mode === "dark" ? <Sun size={14} /> : <Moon size={14} />}
                {mode === "dark" ? "Light Mode" : "Dark Mode"}
              </button>
              <button type="button" onClick={() => { setLicenseOpen(true); setMobileOpen(false); }} className="fr-btn fr-btn-sm" style={{ flex: 1 }}>
                <KeyRound size={14} /> License
              </button>
            </div>
          </div>
        )}
      </header>

      <main className="fr-container fr-main">
        {/* Global Project + Quick Import Bar */}
        <section className="fr-studio-bar">
          <div style={{ display: "flex", alignItems: "center", gap: "10px", flexWrap: "wrap", minWidth: 0, maxWidth: "100%", flex: "1 1 300px" }}>
            <span className="fr-badge fr-badge-amber">Active Project</span>
            <select
              className="fr-select"
              style={{ width: "min(360px, 100%)", maxWidth: "100%", minWidth: 0, padding: "6px 10px", fontSize: "13px" }}
              value={activeProject?.id || ""}
              onChange={(e) => {
                const found = projects.find((p) => p.id === e.target.value);
                if (found) setActiveProject(found);
              }}
              aria-label="Select active video project"
            >
              {projects.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.title.slice(0, 56)} ({p.total_duration_sec}s)
                </option>
              ))}
            </select>
            {activeProject && (
              <span className="fr-mono" style={{ fontSize: "11.5px", color: "var(--fr-muted)" }}>
                {activeProject.total_words} words · {activeProject.scenes.length} scenes · {activeProject.format_mode.toUpperCase()}
              </span>
            )}
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: "8px", flexWrap: "wrap" }}>
            <span className="fr-label" style={{ marginBottom: 0 }}>Import brief:</span>
            {briefs.slice(0, 4).map((b) => (
              <button
                key={b.slug}
                type="button"
                disabled={busy}
                onClick={() => importFoundryBrief(b.slug)}
                className="fr-btn fr-btn-sm"
              >
                <Sparkles size={12} style={{ color: "var(--fr-amber)" }} />
                {b.name}
              </button>
            ))}
          </div>
        </section>

        {toast && (
          <div className="fr-card-flat" style={{ marginBottom: "16px", borderColor: "var(--fr-emerald)", color: "var(--fr-emerald)", fontSize: "13px", fontWeight: 600 }}>
            {toast}
          </div>
        )}

        {/* ── TAB 1: OUTLIER DESK ─────────────────────────────────────────── */}
        {activeTab === "outliers" && (
          <div style={{ display: "flex", flexDirection: "column", gap: "18px" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end", flexWrap: "wrap", gap: "14px" }}>
              <div>
                <h1 className="fr-h1">Turn breakout topics into tracked USD video revenue.</h1>
                <p className="fr-muted" style={{ marginTop: "6px", maxWidth: "680px" }}>
                  Scan public trend feeds, grade headline CTR discipline, generate retention-engineered scripts, export .webm video straight from your browser, and link every view back to Foundry sales.
                </p>
              </div>
              <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
                <span className="fr-badge fr-badge-emerald">Cloud Export: $0/mo</span>
                <span className="fr-badge">{credits ? `${credits.credits_remaining}/${credits.monthly_budget} Credits Left` : "100 Credits"}</span>
              </div>
            </div>

            <div className="fr-grid-4">
              <div className="fr-card">
                <div className="fr-label">Projects Ready</div>
                <div className="fr-kpi-val">{projects.length}</div>
                <div className="fr-muted" style={{ fontSize: "12px", marginTop: "4px" }}>Dual 16:9 + 9:16 manifests</div>
              </div>
              <div className="fr-card">
                <div className="fr-label">Canvas Credits Saved</div>
                <div className="fr-kpi-val" style={{ color: "var(--fr-emerald)" }}>{credits?.credits_saved_by_canvas ?? 0}</div>
                <div className="fr-muted" style={{ fontSize: "12px", marginTop: "4px" }}>~${(credits?.estimated_usd_saved ?? 0).toFixed(2)} USD avoided</div>
              </div>
              <div className="fr-card">
                <div className="fr-label">Tracked USD Revenue</div>
                <div className="fr-kpi-val" style={{ color: "var(--fr-amber)" }}>${(attribution?.totals.revenue_usd ?? 0).toFixed(2)}</div>
                <div className="fr-muted" style={{ fontSize: "12px", marginTop: "4px" }}>{attribution?.totals.paid_licenses ?? 0} attributed licenses</div>
              </div>
              <div className="fr-card">
                <div className="fr-label">RPM-SaaS (Per 1K Views)</div>
                <div className="fr-kpi-val">${(attribution?.totals.rpm_saas_usd ?? 0).toFixed(2)}</div>
                <div className="fr-muted" style={{ fontSize: "12px", marginTop: "4px" }}>{attribution?.totals.views ?? 0} logged views</div>
              </div>
            </div>

            <div className="fr-grid-2">
              {/* Outlier Scanner */}
              <div className="fr-card">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "8px", marginBottom: "12px", flexWrap: "wrap" }}>
                  <span className="fr-h2">Outlier Scanner</span>
                  <div style={{ display: "flex", gap: "5px", flexWrap: "wrap" }}>
                    {outlierSources.map((s) => (
                      <span key={s} className="fr-badge">{s}</span>
                    ))}
                  </div>
                </div>
                <div className="fr-filter-row" style={{ display: "flex", gap: "8px", flexWrap: "wrap", marginBottom: "14px" }}>
                  <select
                    className="fr-select fr-filter-select"
                    value={niche}
                    onChange={(e) => {
                      setNiche(e.target.value);
                      runOutlierScan(e.target.value);
                    }}
                  >
                    <option value="saas">SaaS</option>
                    <option value="crypto">Crypto Quant</option>
                    <option value="agency">Agency</option>
                    <option value="ai_tools">AI / Video</option>
                    <option value="devtools">DevTools</option>
                    <option value="creator">Creator</option>
                  </select>
                  <input
                    className="fr-input"
                    style={{ flex: "1 1 140px", minWidth: 0 }}
                    placeholder="Keyword or trend filter..."
                    value={outlierQuery}
                    onChange={(e) => setOutlierQuery(e.target.value)}
                  />
                  <button id="btn-scan-outliers" type="button" onClick={() => runOutlierScan()} className="fr-btn fr-btn-amber fr-btn-sm">
                    Scan
                  </button>
                </div>
                <OutlierVelocityChart items={outliers} />
              </div>

              {/* Title CTR Grader */}
              <div className="fr-card">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "12px" }}>
                  <span className="fr-h2">Title CTR Power Grader</span>
                  {titleGrade && (
                    <span className={`fr-badge ${titleGrade.score >= 78 ? "fr-badge-emerald" : "fr-badge-amber"}`}>
                      Grade {titleGrade.grade} · {titleGrade.score}/100
                    </span>
                  )}
                </div>
                <div style={{ display: "flex", gap: "8px", marginBottom: "12px" }}>
                  <input
                    className="fr-input"
                    value={titleInput}
                    onChange={(e) => setTitleInput(e.target.value)}
                    placeholder="Test a video title..."
                  />
                  <button type="button" onClick={() => runTitleGrade()} className="fr-btn fr-btn-sm fr-btn-amber">
                    Grade
                  </button>
                </div>
                {titleGrade && (
                  <>
                    <div style={{ display: "flex", flexDirection: "column", gap: "6px", marginBottom: "12px" }}>
                      {titleGrade.factors.slice(0, 4).map((f, i) => (
                        <div key={i} className="fr-card-flat" style={{ display: "flex", justifyContent: "space-between", gap: "10px", padding: "8px 11px", fontSize: "12px" }}>
                          <span><strong>{f.name}</strong> — <span style={{ color: "var(--fr-muted)" }}>{f.note}</span></span>
                          <span className="fr-mono" style={{ color: f.delta > 0 ? "var(--fr-emerald)" : f.delta < 0 ? "var(--fr-rose)" : "var(--fr-muted)", fontWeight: 700, flexShrink: 0 }}>
                            {f.delta > 0 ? `+${f.delta}` : f.delta}
                          </span>
                        </div>
                      ))}
                    </div>
                    <div className="fr-label">Upgraded Rewrites (Click to Script)</div>
                    <div style={{ display: "flex", flexDirection: "column", gap: "6px" }}>
                      {titleGrade.rewrites.map((rw, idx) => (
                        <button
                          key={idx}
                          type="button"
                          onClick={() => generateCustomScript(rw)}
                          className="fr-btn fr-btn-sm"
                          style={{ justifyContent: "space-between", textAlign: "left", whiteSpace: "normal" }}
                        >
                          <span>{rw}</span>
                          <span style={{ color: "var(--fr-amber)", fontSize: "11px" }}>Script →</span>
                        </button>
                      ))}
                    </div>
                  </>
                )}
              </div>
            </div>

            {/* Outlier Table */}
            <div className="fr-card">
              <div className="fr-h2" style={{ marginBottom: "12px" }}>Top Breakout Angles</div>
              <div className="fr-table-wrap">
                <table className="fr-table">
                  <thead>
                    <tr>
                      <th>Topic / Title</th>
                      <th>Multiplier</th>
                      <th>CTR Grade</th>
                      <th>Opportunity</th>
                      <th>Source</th>
                      <th>Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {outliers.map((o, idx) => (
                      <tr key={`${o.title}-${idx}`}>
                        <td style={{ maxWidth: "380px" }}>
                          <div style={{ fontWeight: 600 }}>{o.title}</div>
                          <div className="fr-muted" style={{ fontSize: "11.5px" }}>{o.hook_angle}</div>
                        </td>
                        <td className="fr-mono" style={{ fontWeight: 700, color: "var(--fr-amber)" }}>{o.outlier_multiplier.toFixed(2)}x</td>
                        <td><span className="fr-badge">{o.title_grade} · {o.title_ctr_score}</span></td>
                        <td>
                          <span className={`fr-badge ${o.opportunity_tier === "BREAKOUT" ? "fr-badge-emerald" : ""}`}>
                            {o.opportunity_tier} ({o.opportunity_score})
                          </span>
                        </td>
                        <td className="fr-mono" style={{ fontSize: "11px", color: "var(--fr-muted)" }}>{o.source}</td>
                        <td>
                          <button type="button" onClick={() => generateCustomScript(o.title)} className="fr-btn fr-btn-sm fr-btn-amber">
                            Draft Script
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {/* ── TAB 2: SCRIPTROOM & SHOTLIST ────────────────────────────────── */}
        {activeTab === "scriptroom" && (
          <div style={{ display: "flex", flexDirection: "column", gap: "18px" }}>
            <div className="fr-card">
              <div className="fr-h2" style={{ marginBottom: "10px" }}>Generate New Retention Script</div>
              <div style={{ display: "flex", gap: "10px", flexWrap: "wrap" }}>
                <input
                  className="fr-input"
                  style={{ flex: 1, minWidth: "220px" }}
                  placeholder="Enter any video topic or angle (e.g. How to audit dental sites in 30s)..."
                  value={topicInput}
                  onChange={(e) => setTopicInput(e.target.value)}
                />
                <select className="fr-select" style={{ width: "180px" }} value={formatMode} onChange={(e) => setFormatMode(e.target.value as "dual" | "16:9" | "9:16")}>
                  <option value="dual">Dual (16:9 + 3 Shorts)</option>
                  <option value="16:9">Long-Form (16:9)</option>
                  <option value="9:16">Shorts-First (9:16)</option>
                </select>
                <button id="btn-generate-script" type="button" disabled={busy} onClick={() => generateCustomScript()} className="fr-btn fr-btn-amber">
                  <Sparkles size={14} /> {busy ? "Drafting..." : "Generate Script"}
                </button>
              </div>
            </div>

            {activeProject && (
              <>
                <div className="fr-grid-2">
                  {/* Hook A/B Variants */}
                  <div className="fr-card">
                    <div className="fr-h2" style={{ marginBottom: "12px" }}>Hook A/B Variants (0–5s)</div>
                    <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
                      {activeProject.hook_variants.map((hv) => {
                        const isSel = activeProject.active_hook_id === hv.id;
                        return (
                          <button
                            key={hv.id}
                            type="button"
                            onClick={() => selectHook(hv.id)}
                            className="fr-card-flat"
                            style={{
                              textAlign: "left",
                              cursor: "pointer",
                              borderColor: isSel ? "var(--fr-amber)" : "var(--fr-border)",
                            }}
                          >
                            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "4px" }}>
                              <strong style={{ fontSize: "13px" }}>{hv.style}</strong>
                              <span className={`fr-badge ${isSel ? "fr-badge-amber" : "fr-badge-emerald"}`}>
                                Est. {hv.predicted_hold_30s}% @ 30s
                              </span>
                            </div>
                            <div style={{ fontSize: "12.5px", color: "var(--fr-ink-2)" }}>{hv.text}</div>
                          </button>
                        );
                      })}
                    </div>
                  </div>

                  {/* Retention Curve */}
                  <div className="fr-card">
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "8px" }}>
                      <span className="fr-h2">Projected Retention Curve</span>
                      <span className="fr-badge fr-badge-emerald">Clarity {activeProject.readability_score}/100</span>
                    </div>
                    <RetentionCurveChart points={activeProject.projected_retention_curve} />
                  </div>
                </div>

                {/* Scene Breakdown + Shotlist Prompts */}
                <div className="fr-card">
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "10px", marginBottom: "14px" }}>
                    <div>
                      <div className="fr-h2">Scenes &amp; Shotlist Prompt Compiler</div>
                      <div className="fr-muted">
                        Credits est.: <strong>{activeProject.shotlist?.total_credits_estimated ?? 0}</strong> · Saved by Canvas: <strong style={{ color: "var(--fr-emerald)" }}>{activeProject.shotlist?.credits_saved_by_canvas ?? 0} credits (~${activeProject.shotlist?.estimated_usd_saved ?? 0})</strong>
                      </div>
                    </div>
                    <button type="button" onClick={() => setActiveTab("stage")} className="fr-btn fr-btn-amber fr-btn-sm">
                      Open in Studio Stage →
                    </button>
                  </div>

                  <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
                    {activeProject.scenes.map((sc) => {
                      const shot = activeProject.shotlist?.shots.find((sh) => sh.scene_id === sc.id);
                      return (
                        <div key={sc.id} className="fr-card-flat">
                          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "8px", marginBottom: "6px" }}>
                            <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                              <span className="fr-mono" style={{ fontSize: "11px", color: "var(--fr-amber)", fontWeight: 700 }}>
                                {sc.start_sec.toFixed(1)}s–{sc.end_sec.toFixed(1)}s
                              </span>
                              <strong>{sc.index}. {sc.label}</strong>
                              <span className="fr-badge">{sc.visual_type}</span>
                              <span className={`fr-badge ${sc.retention_risk === "low" ? "fr-badge-emerald" : sc.retention_risk === "medium" ? "fr-badge-amber" : "fr-badge-rose"}`}>
                                Risk: {sc.retention_risk}
                              </span>
                            </div>
                            <span className="fr-mono" style={{ fontSize: "11.5px", color: "var(--fr-emerald)" }}>
                              Card: {sc.on_screen_metric?.value} ({sc.on_screen_metric?.label})
                            </span>
                          </div>
                          <p style={{ fontSize: "13.5px", color: "var(--fr-ink)", marginBottom: "8px" }}>{sc.narration}</p>
                          {shot && (
                            <div style={{ display: "flex", gap: "8px", flexWrap: "wrap", alignItems: "center" }}>
                              <button
                                type="button"
                                onClick={() => copyText(`${sc.id}-flow`, shot.prompts.google_flow)}
                                className="fr-btn fr-btn-sm"
                              >
                                {copiedId === `${sc.id}-flow` ? <Check size={12} /> : <Copy size={12} />} Copy Flow Prompt
                              </button>
                              <button
                                type="button"
                                onClick={() => copyText(`${sc.id}-omni`, shot.prompts.gemini_omni)}
                                className="fr-btn fr-btn-sm"
                              >
                                {copiedId === `${sc.id}-omni` ? <Check size={12} /> : <Copy size={12} />} Copy Omni Prompt
                              </button>
                              <button
                                type="button"
                                onClick={() => copyText(`${sc.id}-comfy`, shot.prompts.comfyui)}
                                className="fr-btn fr-btn-sm"
                              >
                                {copiedId === `${sc.id}-comfy` ? <Check size={12} /> : <Copy size={12} />} Copy ComfyUI Prompt
                              </button>
                              <span className="fr-muted" style={{ fontSize: "11.5px" }}>{shot.tip}</span>
                            </div>
                          )}
                        </div>
                      );
                    })}
                  </div>
                </div>
              </>
            )}
          </div>
        )}

        {/* ── TAB 3: STUDIO STAGE ─────────────────────────────────────────── */}
        {activeTab === "stage" && activeProject && (
          <div style={{ display: "flex", flexDirection: "column", gap: "18px" }}>
            <StudioStage project={activeProject} onQueueWorkerJob={queueWorkerJob} />

            <div className="fr-card">
              <div style={{ display: "flex", alignItems: "center", gap: "8px", marginBottom: "10px" }}>
                <Server size={16} style={{ color: "var(--fr-emerald)" }} />
                <span className="fr-h2">Local GPU Worker Queue</span>
                <span className="fr-badge">{jobs.length} jobs</span>
              </div>
              {jobs.length === 0 ? (
                <p className="fr-muted">No queued GPU jobs yet. Click &ldquo;Queue GPU Job&rdquo; above to send a mastering manifest to your local NVENC worker.</p>
              ) : (
                <div className="fr-table-wrap">
                  <table className="fr-table">
                    <thead>
                      <tr>
                        <th>Job ID</th>
                        <th>Title</th>
                        <th>Aspect / Codec</th>
                        <th>Status</th>
                        <th>Progress</th>
                      </tr>
                    </thead>
                    <tbody>
                      {jobs.slice(0, 8).map((j) => (
                        <tr key={j.id}>
                          <td className="fr-mono" style={{ fontSize: "11.5px" }}>{j.id}</td>
                          <td>{j.project_title}</td>
                          <td className="fr-mono" style={{ fontSize: "11.5px" }}>{j.aspect} · {j.encoder}</td>
                          <td>
                            <span className={`fr-badge ${j.status === "completed" ? "fr-badge-emerald" : j.status === "failed" ? "fr-badge-rose" : "fr-badge-amber"}`}>
                              {j.status}
                            </span>
                          </td>
                          <td className="fr-mono">{j.progress_pct}%</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>
        )}

        {/* ── TAB 4: THUMBNAIL LAB ────────────────────────────────────────── */}
        {activeTab === "thumbnails" && activeProject && (
          <ThumbnailLab project={activeProject} />
        )}

        {/* ── TAB 5: CAPTIONS & 9:16 SHORTS CLIPS ─────────────────────────── */}
        {activeTab === "captions" && activeProject && (
          <div style={{ display: "flex", flexDirection: "column", gap: "18px" }}>
            <div className="fr-card">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "10px", marginBottom: "14px" }}>
                <div>
                  <div className="fr-h2">Auto 16:9 → 9:16 Shorts Slicer</div>
                  <div className="fr-muted">Top 3 standalone vertical cuts scored by hook strength, clarity, and CTA fit.</div>
                </div>
              </div>
              <div className="fr-grid-3">
                {(activeProject.shorts_cuts || []).map((cut) => (
                  <div key={cut.id} className="fr-card-flat">
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "6px" }}>
                      <strong style={{ fontSize: "13px" }}>{cut.title}</strong>
                      <span className="fr-badge fr-badge-amber">{cut.composite_score}/100</span>
                    </div>
                    <div className="fr-mono" style={{ fontSize: "11.5px", color: "var(--fr-emerald)", marginBottom: "6px" }}>
                      {cut.start_sec}s → {cut.end_sec}s ({cut.duration_sec}s · 9:16)
                    </div>
                    <p style={{ fontSize: "12.5px", color: "var(--fr-ink-2)", marginBottom: "8px" }}>&ldquo;{cut.opening_line}&rdquo;</p>
                    <div className="fr-mono" style={{ fontSize: "10.5px", color: "var(--fr-muted)" }}>
                      Hook {cut.hook_score} · Clarity {cut.standalone_clarity} · CTA {cut.cta_fit}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="fr-grid-2">
              <div className="fr-card">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "10px", flexWrap: "wrap", gap: "8px" }}>
                  <span className="fr-h2">SubRip (.srt) Export</span>
                  <a
                    href={`/api/frame/projects/${encodeURIComponent(activeProject.id)}/captions?format=srt&aspect=${captionAspect}`}
                    className="fr-btn fr-btn-amber fr-btn-sm"
                  >
                    <Download size={13} /> Download .srt
                  </a>
                </div>
                <pre className="fr-pre">{captionPreview?.srt || "Loading .srt timing..."}</pre>
              </div>

              <div className="fr-card">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "10px", flexWrap: "wrap", gap: "8px" }}>
                  <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                    <span className="fr-h2">Kinetic Karaoke (.ass)</span>
                    <select className="fr-select" style={{ width: "86px", padding: "4px 8px", fontSize: "12px" }} value={captionAspect} onChange={(e) => setCaptionAspect(e.target.value as "16:9" | "9:16")}>
                      <option value="16:9">16:9</option>
                      <option value="9:16">9:16</option>
                    </select>
                  </div>
                  <a
                    href={`/api/frame/projects/${encodeURIComponent(activeProject.id)}/captions?format=ass&aspect=${captionAspect}`}
                    className="fr-btn fr-btn-emerald fr-btn-sm"
                  >
                    <Download size={13} /> Download .ass
                  </a>
                </div>
                <pre className="fr-pre">{captionPreview?.ass || "Loading kinetic .ass styling..."}</pre>
              </div>
            </div>
          </div>
        )}

        {/* ── TAB 6: CHANNEL ANALYTICS & USD ATTRIBUTION ──────────────────── */}
        {activeTab === "channel" && (
          <div style={{ display: "flex", flexDirection: "column", gap: "18px" }}>
            {/* Attribution Bridge */}
            <div className="fr-card">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "10px", marginBottom: "14px" }}>
                <div>
                  <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                    <Link2 size={16} style={{ color: "var(--fr-amber)" }} />
                    <span className="fr-h2">Foundry USD Revenue Attribution</span>
                  </div>
                  <div className="fr-muted">Track every video view through cookieless PulseMetrics visits, checkouts, and paid USD licenses.</div>
                </div>
                <button id="btn-mint-utm" type="button" onClick={mintAttributionLink} className="fr-btn fr-btn-amber fr-btn-sm">
                  + Mint UTM Link &amp; Publish Pack
                </button>
              </div>

              <div className="fr-grid-4" style={{ marginBottom: "16px" }}>
                <div className="fr-card-flat">
                  <div className="fr-label">Views</div>
                  <div className="fr-kpi-val">{attribution?.totals.views ?? 0}</div>
                </div>
                <div className="fr-card-flat">
                  <div className="fr-label">Storefront Visits</div>
                  <div className="fr-kpi-val">{attribution?.totals.storefront_visits ?? 0}</div>
                </div>
                <div className="fr-card-flat">
                  <div className="fr-label">Paid Licenses</div>
                  <div className="fr-kpi-val" style={{ color: "var(--fr-emerald)" }}>{attribution?.totals.paid_licenses ?? 0}</div>
                </div>
                <div className="fr-card-flat">
                  <div className="fr-label">Revenue / RPM-SaaS</div>
                  <div className="fr-kpi-val" style={{ color: "var(--fr-amber)" }}>
                    ${(attribution?.totals.revenue_usd ?? 0).toFixed(2)}
                  </div>
                  <div className="fr-mono" style={{ fontSize: "11px", color: "var(--fr-muted)" }}>
                    ${(attribution?.totals.rpm_saas_usd ?? 0).toFixed(2)} / 1K views
                  </div>
                </div>
              </div>

              <div className="fr-table-wrap">
                <table className="fr-table">
                  <thead>
                    <tr>
                      <th>Campaign / Video</th>
                      <th>Product</th>
                      <th>Views (Sync)</th>
                      <th>Visits / CTR</th>
                      <th>Sales / USD</th>
                      <th>RPM-SaaS</th>
                      <th>Link</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(attribution?.links || []).length === 0 ? (
                      <tr>
                        <td colSpan={7} style={{ color: "var(--fr-muted)" }}>
                          No tracked links yet. Click &ldquo;+ Mint UTM Link &amp; Publish Pack&rdquo; to link the active video to Foundry checkout revenue.
                        </td>
                      </tr>
                    ) : (
                      (attribution?.links || []).map((l) => (
                        <tr key={l.id}>
                          <td>
                            <div style={{ fontWeight: 600 }}>{l.project_title.slice(0, 38)}</div>
                            <div className="fr-mono" style={{ fontSize: "11px", color: "var(--fr-amber)" }}>{l.utm_campaign}</div>
                          </td>
                          <td><span className="fr-badge">{l.product_slug}</span></td>
                          <td>
                            <div style={{ display: "flex", gap: "4px", alignItems: "center" }}>
                              <input
                                type="number"
                                className="fr-input"
                                style={{ width: "86px", padding: "5px 7px", fontSize: "12px" }}
                                value={viewEdits[l.id] ?? String(l.views)}
                                onChange={(e) => setViewEdits((prev) => ({ ...prev, [l.id]: e.target.value }))}
                              />
                              <button type="button" onClick={() => saveViews(l.id)} className="fr-btn fr-btn-sm">Set</button>
                            </div>
                          </td>
                          <td className="fr-mono" style={{ fontSize: "12px" }}>{l.storefront_visits} ({l.visit_ctr_pct}%)</td>
                          <td className="fr-mono" style={{ fontSize: "12px", color: "var(--fr-emerald)" }}>{l.paid_licenses} · ${l.revenue_usd.toFixed(2)}</td>
                          <td className="fr-mono" style={{ fontWeight: 700, color: "var(--fr-amber)" }}>${l.rpm_saas_usd.toFixed(2)}</td>
                          <td>
                            <button type="button" onClick={() => copyText(l.id, l.tracking_url)} className="fr-btn fr-btn-sm">
                              {copiedId === l.id ? <Check size={12} /> : <Copy size={12} />} Copy
                            </button>
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>

            {/* Channel Diagnostics + Publish Pack */}
            <div className="fr-grid-2">
              <div className="fr-card">
                <div style={{ display: "flex", alignItems: "center", gap: "8px", marginBottom: "10px" }}>
                  <Activity size={16} style={{ color: "var(--fr-emerald)" }} />
                  <span className="fr-h2">Channel &amp; Retention Diagnostics</span>
                </div>
                <div style={{ display: "flex", gap: "8px", marginBottom: "12px" }}>
                  <input
                    className="fr-input"
                    placeholder="Paste YouTube video URL or channel ID (UC...)"
                    value={channelUrl}
                    onChange={(e) => setChannelUrl(e.target.value)}
                  />
                  <button type="button" onClick={runChannelAnalysis} className="fr-btn fr-btn-amber fr-btn-sm">Analyze</button>
                </div>
                {channelReport ? (
                  <>
                    <div className="fr-grid-3" style={{ gap: "8px", marginBottom: "12px" }}>
                      <div className="fr-card-flat">
                        <div className="fr-label">Health</div>
                        <div className="fr-mono" style={{ fontSize: "20px", fontWeight: 800, color: "var(--fr-emerald)" }}>{channelReport.health_score}</div>
                      </div>
                      <div className="fr-card-flat">
                        <div className="fr-label">30s Hold</div>
                        <div className="fr-mono" style={{ fontSize: "20px", fontWeight: 800 }}>{channelReport.hook_hold_30s}%</div>
                      </div>
                      <div className="fr-card-flat">
                        <div className="fr-label">End Hold</div>
                        <div className="fr-mono" style={{ fontSize: "20px", fontWeight: 800 }}>{channelReport.end_cta_retention}%</div>
                      </div>
                    </div>
                    <RetentionCurveChart points={channelReport.curve} height={175} />
                    <div style={{ display: "flex", flexDirection: "column", gap: "8px", marginTop: "12px" }}>
                      {channelReport.diagnostics.map((d, i) => (
                        <div key={i} className="fr-card-flat" style={{ fontSize: "12px" }}>
                          <strong style={{ color: d.severity === "high" ? "var(--fr-rose)" : d.severity === "ok" ? "var(--fr-emerald)" : "var(--fr-amber)" }}>
                            {d.window}
                          </strong>{" "}
                          — {d.issue} <span style={{ color: "var(--fr-muted)" }}>{d.fix}</span>
                        </div>
                      ))}
                    </div>
                  </>
                ) : (
                  <p className="fr-muted">Analyze any YouTube URL (keyless oEmbed) or run baseline niche retention diagnostics.</p>
                )}
              </div>

              <div className="fr-card">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "10px" }}>
                  <span className="fr-h2">SEO Publish Pack</span>
                  {publishPack && (
                    <button type="button" onClick={() => copyText("pp-desc", publishPack.description)} className="fr-btn fr-btn-sm">
                      {copiedId === "pp-desc" ? <Check size={12} /> : <Copy size={12} />} Copy Desc
                    </button>
                  )}
                </div>
                {publishPack ? (
                  <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
                    <pre className="fr-pre">{publishPack.description}</pre>
                    <div>
                      <div className="fr-label">Tags ({publishPack.tags_char_count}/500 chars)</div>
                      <div className="fr-card-flat fr-mono" style={{ fontSize: "11.5px" }}>{publishPack.tags_csv}</div>
                    </div>
                    <div>
                      <div className="fr-label">Pinned Comment CTA</div>
                      <div className="fr-card-flat" style={{ fontSize: "12.5px" }}>{publishPack.pinned_comment}</div>
                    </div>
                  </div>
                ) : (
                  <p className="fr-muted">Mint a UTM attribution link above to auto-compile chapters, tags, description, and pinned comment.</p>
                )}
              </div>
            </div>
          </div>
        )}
      </main>

      <footer className="fr-footer">
        <div className="fr-container" style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "14px", alignItems: "center" }}>
          <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
            <FrameMark size={20} />
            <strong>Frame</strong> · Open-Core Video Studio · Flat USD ($) · Cloud Browser Canvas + Local GPU NVENC Worker
          </div>
          <a href="https://forgelaunch-site-547694679981.europe-west2.run.app/p/frame" target="_blank" rel="noopener noreferrer" style={{ color: "var(--fr-amber)", fontWeight: 600 }}>
            Foundry Listing (/p/frame) ↗
          </a>
        </div>
      </footer>

      {licenseOpen && (
        <div className="fr-modal-backdrop" onClick={() => setLicenseOpen(false)}>
          <div className="fr-modal" onClick={(e) => e.stopPropagation()}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "14px" }}>
              <strong style={{ fontSize: "16px", display: "flex", alignItems: "center", gap: "8px" }}>
                <KeyRound size={16} style={{ color: "var(--fr-amber)" }} /> Frame License Key (Ed25519)
              </strong>
              <button type="button" onClick={() => setLicenseOpen(false)} className="fr-btn fr-btn-sm" style={{ padding: "5px 8px" }}>
                <X size={14} />
              </button>
            </div>
            <p className="fr-muted" style={{ marginBottom: "12px" }}>
              Open Core runs free forever. Paste a <code>FORGE1</code> Creator Pro key or Foundry All-Access Pass key to unlock batch GPU worker automation.
            </p>
            <input
              className="fr-input fr-mono"
              placeholder="FORGE1...."
              value={licenseKey}
              onChange={(e) => setLicenseKey(e.target.value)}
            />
            <div style={{ display: "flex", gap: "8px", marginTop: "12px" }}>
              <button type="button" onClick={checkLicense} className="fr-btn fr-btn-amber" style={{ flex: 1 }}>
                Verify Key
              </button>
              <a href="https://forgelaunch-site-547694679981.europe-west2.run.app/p/frame" target="_blank" rel="noopener noreferrer" className="fr-btn" style={{ flex: 1 }}>
                Get Pro ($39)
              </a>
            </div>
            {licenseInfo && (
              <div className="fr-card-flat" style={{ marginTop: "12px", fontSize: "12.5px", color: licenseInfo.valid ? "var(--fr-emerald)" : "var(--fr-rose)" }}>
                Status: <strong>{licenseInfo.valid ? `Active (${licenseInfo.tier.toUpperCase()})` : licenseInfo.reason}</strong>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
