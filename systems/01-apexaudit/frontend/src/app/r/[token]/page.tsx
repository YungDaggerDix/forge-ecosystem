"use client";

import React, { use, useEffect, useState } from "react";
import Link from "next/link";
import { ArrowLeft, Bot, CheckCircle2, Monitor, Moon, Send, ShieldCheck, Smartphone, Sun } from "lucide-react";
import { AnimatedCounter, OutreachAuditLogo, SevenVectorRadarChart, SplitCurtainPreview } from "@/components/AuditVisuals";
import type { AgencyBrand, AuditRecord, FixForgeBundle, PresetOption } from "@/lib/types";

export default function ShareableClientReportPage({ params }: { params: Promise<{ token: string }> }) {
  const { token } = use(params);
  const [audit, setAudit] = useState<AuditRecord | null>(null);
  const [brand, setBrand] = useState<AgencyBrand | null>(null);
  const [bundle, setBundle] = useState<FixForgeBundle | null>(null);
  const [presets, setPresets] = useState<PresetOption[]>([]);
  const [selectedPreset, setSelectedPreset] = useState<string>("signature");
  const [theme, setTheme] = useState<"dark" | "light">("dark");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [viewport, setViewport] = useState<"desktop" | "mobile">("desktop");
  const [chatInput, setChatInput] = useState("");
  const [chatLog, setChatLog] = useState<Array<{ role: "user" | "bot"; text: string }>>([]);
  const [approved, setApproved] = useState(false);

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
    fetch(`/api/outreachaudit/report/${token}`)
      .then(async (r) => {
        if (!r.ok) throw new Error("This client preview link was not found or has expired.");
        return r.json();
      })
      .then((d) => {
        const b = d.webrebuild || d.fixforge;
        setAudit(d.audit);
        setBrand(d.agency_brand);
        setBundle(b || null);
        setPresets(b?.available_presets || []);
        setSelectedPreset(b?.active_preset || d.audit.selected_preset || d.audit.recommended_preset || "signature");
        setChatLog([
          {
            role: "bot",
            text: `Hello! I'm the 24/7 AI Concierge built for ${d.audit.brand_profile.business_name}. Test me by asking about services, USD quotes, or booking.`,
          },
        ]);
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [token]);

  const sendChat = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!chatInput.trim()) return;
    const q = chatInput.trim();
    setChatInput("");
    setChatLog((prev) => [...prev, { role: "user", text: q }]);
    const res = await fetch(`/api/outreachaudit/chatbot/${token}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: q }),
    });
    if (res.ok) {
      const d = await res.json();
      setChatLog((prev) => [...prev, { role: "bot", text: d.reply }]);
    }
  };

  const handleApprove = async () => {
    const res = await fetch(`/api/outreachaudit/report/${token}/approve`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        selected_preset: selectedPreset,
        notes: `Approved ${selectedPreset} WebRebuild concept from /r/${token}`,
      }),
    });
    if (res.ok) setApproved(true);
  };

  if (loading) {
    return (
      <div className="aa-shell mono" style={{ padding: "80px 24px", textAlign: "center", color: "var(--muted)" }}>
        Compiling 4 bespoke WebRebuild design concepts...
      </div>
    );
  }

  if (error || !audit) {
    return (
      <div className="aa-shell" style={{ padding: "80px 24px", textAlign: "center" }}>
        <h1 className="serif" style={{ fontSize: 30 }}>Report Not Found</h1>
        <p style={{ color: "var(--muted)", marginTop: 8 }}>{error}</p>
        <Link href="/" className="aa-btn" style={{ marginTop: 18 }}>
          <ArrowLeft size={14} /> Return to OutreachAudit Studio
        </Link>
      </div>
    );
  }

  const pkg = audit.roi_usd.recommended_package;
  const activeArch = audit.selected_archetype || audit.detected_archetype || bundle?.active_archetype || "b2b_agency";
  const iframeSrc = `/api/outreachaudit/preview/${token}.html?archetype=${encodeURIComponent(activeArch)}&preset=${encodeURIComponent(selectedPreset)}&proof=1`;

  return (
    <div style={{ minHeight: "100vh", background: "var(--bg)" }}>
      <header className="aa-header">
        <div className="aa-shell aa-header-inner">
          <div className="aa-brand">
            <OutreachAuditLogo size={32} />
            <div>
              <div style={{ fontWeight: 800, fontSize: 15 }}>{brand?.agency_name || "OutreachAudit Studio"}</div>
              <div className="mono" style={{ fontSize: 10.5, color: "var(--muted)" }}>Private Website Conversion Audit &amp; 4-Concept WebRebuild</div>
            </div>
          </div>
          <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
            <button type="button" onClick={toggleTheme} aria-label="Toggle dark or light theme" className="aa-btn aa-btn-outline" style={{ width: 36, height: 36, minHeight: 36, padding: 0 }}>
              {theme === "dark" ? <Sun size={15} /> : <Moon size={15} />}
            </button>
            <Link href="/" className="aa-btn aa-btn-outline" style={{ fontSize: 12.5 }}>Studio</Link>
            <button type="button" onClick={handleApprove} disabled={approved} className="aa-btn aa-btn-emerald" style={{ fontSize: 12.5 }}>
              <CheckCircle2 size={14} /> {approved ? "Approved ✓" : `Approve ${selectedPreset.toUpperCase()}`}
            </button>
          </div>
        </div>
      </header>

      <main className="aa-shell oa-fade-in" style={{ paddingTop: 34, paddingBottom: 70, display: "grid", gap: 24 }}>
        <section style={{ borderBottom: "1px solid var(--border)", paddingBottom: 24 }}>
          <div className="mono" style={{ fontSize: 11.5, color: "var(--emerald)", fontWeight: 700, marginBottom: 8 }}>
            PREPARED EXCLUSIVELY FOR {audit.brand_profile.business_name.toUpperCase()} ({audit.domain})
          </div>
          <h1 className="serif" style={{ fontSize: "clamp(28px, 4vw, 46px)", lineHeight: 1.07, letterSpacing: "-0.025em", maxWidth: 900 }}>
            Your site scores {audit.overall_score}/100 and leaks ~${audit.roi_usd.estimated_monthly_leak_usd.toLocaleString()}/month. Explore 4 custom rebuilds below.
          </h1>
          <p style={{ color: "var(--muted)", fontSize: 15, marginTop: 10, maxWidth: 740 }}>
            Every concept is tailored to {audit.brand_profile.business_name} with interactive USD quote tools, dark/light surfaces, mobile-first speed, and a 24/7 AI Concierge.
          </p>
        </section>

        <section className="aa-grid-3">
          <div className="aa-card">
            <div className="mono" style={{ fontSize: 11, color: "var(--muted)", fontWeight: 700 }}>CURRENT SCORE</div>
            <div style={{ fontSize: 38, fontWeight: 800, color: "var(--crimson)", marginTop: 4 }}><AnimatedCounter value={audit.overall_score} suffix="/100" /></div>
            <div style={{ fontSize: 12.5, color: "var(--muted)" }}>{audit.flaw_count} verified conversion bottlenecks</div>
          </div>
          <div className="aa-card">
            <div className="mono" style={{ fontSize: 11, color: "var(--muted)", fontWeight: 700 }}>WEBREBUILD SCORE</div>
            <div style={{ fontSize: 38, fontWeight: 800, color: "var(--emerald)", marginTop: 4 }}><AnimatedCounter value={bundle?.spiderweb_after_score || 97} suffix="/100" /></div>
            <div style={{ fontSize: 12.5, color: "var(--emerald)", fontWeight: 600 }}>Sub-1s mobile + interactive quote engine</div>
          </div>
          <div className="aa-card">
            <div className="mono" style={{ fontSize: 11, color: "var(--muted)", fontWeight: 700 }}>TURNKEY DEPLOYMENT (USD)</div>
            <div className="mono" style={{ fontSize: 28, fontWeight: 800, marginTop: 6 }}>
              ${pkg.one_time_usd.toLocaleString()} <span style={{ fontSize: 13, color: "var(--muted)", fontWeight: 500 }}>+ ${pkg.monthly_retainer_usd}/mo</span>
            </div>
            <div style={{ fontSize: 12.5, color: "var(--muted)" }}>Est. payback ~{pkg.payback_days} days</div>
          </div>
        </section>

        {/* Client 4-Concept Design Switcher */}
        <section className="aa-card" style={{ display: "grid", gap: 14 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10 }}>
            <div>
              <div className="mono" style={{ fontSize: 11, color: "var(--emerald)", fontWeight: 700 }}>CHOOSE YOUR DESIGN DIRECTION</div>
              <h2 style={{ fontSize: 18, fontWeight: 800 }}>Switch between 4 distinct websites built for {audit.brand_profile.business_name}</h2>
            </div>
            <div style={{ display: "flex", gap: 6 }}>
              <button type="button" onClick={() => setViewport("desktop")} className={`aa-tab ${viewport === "desktop" ? "active" : ""}`} style={{ border: "1px solid var(--border)" }}>
                <Monitor size={14} /> Desktop
              </button>
              <button type="button" onClick={() => setViewport("mobile")} className={`aa-tab ${viewport === "mobile" ? "active" : ""}`} style={{ border: "1px solid var(--border)" }}>
                <Smartphone size={14} /> Mobile 390px
              </button>
            </div>
          </div>
          <div className="oa-preset-grid">
            {(presets.length > 0
              ? presets
              : [
                  { id: "signature", label: "01 Signature Editorial", short: "Signature", default_theme: "light", desc: "Editorial serif hero + estimator" },
                  { id: "obsidian", label: "02 Obsidian Precision", short: "Obsidian", default_theme: "dark", desc: "Dark luxury carbon + bento grid" },
                  { id: "atelier", label: "03 Atelier Swiss Grid", short: "Atelier", default_theme: "light", desc: "Numbered Swiss rails + sticky column" },
                  { id: "kinetic", label: "04 Kinetic Conversion", short: "Kinetic", default_theme: "dark", desc: "Live ticker + instant quote dock" },
                ]
            ).map((p) => (
              <button key={p.id} type="button" onClick={() => setSelectedPreset(p.id)} className={`oa-preset-btn ${selectedPreset === p.id ? "active" : ""}`}>
                <div className="mono" style={{ fontSize: 12, fontWeight: 800, color: selectedPreset === p.id ? "var(--emerald)" : "var(--ink)" }}>{p.label}</div>
                <div style={{ fontSize: 11.5, color: "var(--muted)", marginTop: 3 }}>{p.desc}</div>
              </button>
            ))}
          </div>
        </section>

        <section className="aa-studio-split">
          <div className="aa-card" style={{ padding: 14 }}>
            <SplitCurtainPreview
              audit={audit}
              iframeSrc={iframeSrc}
              viewportWidth={viewport === "mobile" ? 390 : "100%"}
              presetLabel={selectedPreset}
              afterSwScore={bundle?.spiderweb_after_score || 97}
            />
          </div>

          <div className="aa-card" style={{ display: "flex", flexDirection: "column", height: 640 }}>
            <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 8 }}>
              <Bot size={16} style={{ color: "var(--emerald)" }} />
              <h2 style={{ fontSize: 15.5, fontWeight: 700 }}>Test Your 24/7 AI Concierge</h2>
            </div>
            <p style={{ fontSize: 12.5, color: "var(--muted)", marginBottom: 10 }}>Answers visitor questions &amp; captures leads around the clock.</p>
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
                  }}
                >
                  {m.text}
                </div>
              ))}
            </div>
            <form onSubmit={sendChat} style={{ display: "flex", gap: 8, marginTop: 10 }}>
              <input className="aa-input" value={chatInput} onChange={(e) => setChatInput(e.target.value)} placeholder="Ask about pricing or booking..." />
              <button type="submit" className="aa-btn aa-btn-emerald" style={{ padding: "8px 12px" }}><Send size={14} /></button>
            </form>
          </div>
        </section>

        <section className="aa-grid-2">
          <div className="aa-card" style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 8 }}>
            <h2 style={{ fontSize: 16.5, fontWeight: 700, alignSelf: "flex-start" }}>Before vs. After 7-Vector Lift</h2>
            <SevenVectorRadarChart scores={audit.vector_scores} afterScore={audit.projected_after_score} />
          </div>
          <div className="aa-card">
            <h2 style={{ fontSize: 16.5, fontWeight: 700, marginBottom: 12 }}>Top Leaks Resolved in This Rebuild</h2>
            <div style={{ display: "grid", gap: 9 }}>
              {audit.flaws.slice(0, 5).map((f, i) => (
                <div key={i} className="aa-card-alt" style={{ padding: 11, display: "flex", justifyContent: "space-between", gap: 10 }}>
                  <div>
                    <div style={{ fontWeight: 700, fontSize: 13.5 }}>{f.title}</div>
                    <div style={{ fontSize: 12, color: "var(--muted)" }}>{f.detail}</div>
                  </div>
                  <span className="mono" style={{ fontSize: 12, color: "var(--crimson)", fontWeight: 700, whiteSpace: "nowrap" }}>-${f.est_monthly_leak_usd}/mo</span>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section className="aa-card" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 16, borderColor: "var(--emerald)" }}>
          <div>
            <div style={{ display: "flex", alignItems: "center", gap: 6, color: "var(--emerald)", fontWeight: 700, fontSize: 13 }}>
              <ShieldCheck size={15} /> Selected Concept: {selectedPreset.toUpperCase()} · {pkg.name}
            </div>
            <h3 className="serif" style={{ fontSize: 26, marginTop: 4 }}>Ready to deploy {audit.domain}&apos;s new site?</h3>
          </div>
          <button type="button" onClick={handleApprove} disabled={approved} className="aa-btn aa-btn-emerald" style={{ padding: "12px 22px", fontSize: 14 }}>
            {approved ? "Approval Sent — Specialist Notified ✓" : `Approve ${selectedPreset.toUpperCase()} Design ($${pkg.one_time_usd.toLocaleString()} USD)`}
          </button>
        </section>
      </main>
    </div>
  );
}
