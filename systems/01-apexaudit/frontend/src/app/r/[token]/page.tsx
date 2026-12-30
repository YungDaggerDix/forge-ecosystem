"use client";

import React, { use, useEffect, useState } from "react";
import Link from "next/link";
import {
  ArrowLeft,
  Bot,
  CheckCircle2,
  Monitor,
  Send,
  ShieldCheck,
  Smartphone,
} from "lucide-react";
import type { AgencyBrand, AuditRecord } from "@/lib/types";

export default function ShareableClientReportPage({
  params,
}: {
  params: Promise<{ token: string }>;
}) {
  const { token } = use(params);
  const [audit, setAudit] = useState<AuditRecord | null>(null);
  const [brand, setBrand] = useState<AgencyBrand | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [viewport, setViewport] = useState<"desktop" | "mobile">("desktop");
  const [chatInput, setChatInput] = useState("");
  const [chatLog, setChatLog] = useState<Array<{ role: "user" | "bot"; text: string }>>([]);
  const [approved, setApproved] = useState(false);

  useEffect(() => {
    fetch(`/api/apexaudit/report/${token}`)
      .then(async (r) => {
        if (!r.ok) throw new Error("This client preview link was not found or has expired.");
        return r.json();
      })
      .then((d) => {
        setAudit(d.audit);
        setBrand(d.agency_brand);
        setChatLog([
          {
            role: "bot",
            text: `Hello! I'm the 24/7 AI Receptionist built for ${d.audit.brand_profile.business_name}. Test me by asking about services, USD quotes, or booking.`,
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
    const res = await fetch(`/api/apexaudit/chatbot/${token}`, {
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
    const res = await fetch(`/api/apexaudit/report/${token}/approve`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ notes: "Approved from live interactive Before/After client report" }),
    });
    if (res.ok) setApproved(true);
  };

  if (loading) {
    return (
      <div className="aa-shell" style={{ padding: "80px 24px", textAlign: "center", color: "var(--muted)" }}>
        Loading interactive Before/After website report...
      </div>
    );
  }

  if (error || !audit) {
    return (
      <div className="aa-shell" style={{ padding: "80px 24px", textAlign: "center" }}>
        <h1 className="serif" style={{ fontSize: 28 }}>Report Not Found</h1>
        <p style={{ color: "var(--muted)", marginTop: 8 }}>{error}</p>
        <Link href="/" className="aa-btn" style={{ marginTop: 18 }}>
          <ArrowLeft size={14} /> Return to Agency Studio
        </Link>
      </div>
    );
  }

  const pkg = audit.roi_usd.recommended_package;

  return (
    <div style={{ minHeight: "100vh", background: "var(--bg)" }}>
      <header className="aa-header">
        <div className="aa-shell aa-header-inner">
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <span className="aa-mark">A</span>
            <div>
              <div style={{ fontWeight: 800, fontSize: 15 }}>{brand?.agency_name || "ApexAudit Studio"}</div>
              <div style={{ fontSize: 11.5, color: "var(--muted)" }}>Private Website Conversion Audit &amp; Live Fix Preview</div>
            </div>
          </div>
          <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
            <Link href="/" className="aa-btn aa-btn-outline" style={{ padding: "7px 12px", fontSize: 12.5 }}>
              Agency Studio
            </Link>
            <button type="button" onClick={handleApprove} disabled={approved} className="aa-btn aa-btn-emerald" style={{ padding: "7px 14px", fontSize: 13 }}>
              <CheckCircle2 size={14} /> {approved ? "Fix Approved ✓" : "Approve & Start Fix"}
            </button>
          </div>
        </div>
      </header>

      <main className="aa-shell" style={{ paddingTop: 34, paddingBottom: 70, display: "grid", gap: 24 }}>
        <section style={{ borderBottom: "1px solid var(--border)", paddingBottom: 24 }}>
          <div className="mono" style={{ fontSize: 12, color: "var(--emerald)", fontWeight: 700, marginBottom: 8 }}>
            PREPARED EXCLUSIVELY FOR {audit.brand_profile.business_name.toUpperCase()} ({audit.domain})
          </div>
          <h1 className="serif" style={{ fontSize: "clamp(28px, 4vw, 44px)", lineHeight: 1.08, letterSpacing: "-0.025em", maxWidth: 860 }}>
            Your current site scores {audit.overall_score}/100 and leaks an estimated ${audit.roi_usd.estimated_monthly_leak_usd.toLocaleString()}/month. Here is your live fixed version.
          </h1>
          <p style={{ color: "var(--muted)", fontSize: 15, marginTop: 10, maxWidth: 740 }}>
            We audited {audit.domain} across 7 technical and lead-capture dimensions and compiled a working mobile-first preview plus a 24/7 AI receptionist you can test below right now.
          </p>
        </section>

        <section className="aa-grid-3">
          <div className="aa-card">
            <div style={{ fontSize: 12, color: "var(--muted)", fontWeight: 600 }}>CURRENT SITE SCORE</div>
            <div className="mono" style={{ fontSize: 36, fontWeight: 800, color: "var(--crimson)", marginTop: 4 }}>
              {audit.overall_score}/100
            </div>
            <div style={{ fontSize: 13, color: "var(--muted)" }}>{audit.flaw_count} verified bottlenecks detected</div>
          </div>
          <div className="aa-card">
            <div style={{ fontSize: 12, color: "var(--muted)", fontWeight: 600 }}>FIXED PREVIEW SCORE</div>
            <div className="mono" style={{ fontSize: 36, fontWeight: 800, color: "var(--emerald)", marginTop: 4 }}>
              {audit.projected_after_score}/100
            </div>
            <div style={{ fontSize: 13, color: "var(--emerald)", fontWeight: 600 }}>Sub-1s mobile load + 24/7 AI lead capture</div>
          </div>
          <div className="aa-card">
            <div style={{ fontSize: 12, color: "var(--muted)", fontWeight: 600 }}>TURNKEY DEPLOYMENT (USD)</div>
            <div className="mono" style={{ fontSize: 28, fontWeight: 800, marginTop: 6 }}>
              ${pkg.one_time_usd.toLocaleString()} <span style={{ fontSize: 13, color: "var(--muted)", fontWeight: 500 }}>+ ${pkg.monthly_retainer_usd}/mo</span>
            </div>
            <div style={{ fontSize: 13, color: "var(--muted)" }}>Est. payback in ~{pkg.payback_days} days from recovered leads</div>
          </div>
        </section>

        {/* Interactive Before/After Preview + Live AI Receptionist */}
        <section style={{ display: "grid", gridTemplateColumns: "1.35fr 0.65fr", gap: 18 }}>
          <div className="aa-card" style={{ padding: 16 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12, flexWrap: "wrap", gap: 8 }}>
              <h2 style={{ fontSize: 16, fontWeight: 700 }}>Interactive Fixed Website Preview</h2>
              <div style={{ display: "flex", gap: 6 }}>
                <button type="button" onClick={() => setViewport("desktop")} className={`aa-tab ${viewport === "desktop" ? "active" : ""}`} style={{ border: "1px solid var(--border)" }}>
                  <Monitor size={14} /> Desktop
                </button>
                <button type="button" onClick={() => setViewport("mobile")} className={`aa-tab ${viewport === "mobile" ? "active" : ""}`} style={{ border: "1px solid var(--border)" }}>
                  <Smartphone size={14} /> Mobile
                </button>
              </div>
            </div>
            <div style={{ display: "flex", justifyContent: "center", background: "#e5e2d9", borderRadius: 8, padding: viewport === "mobile" ? 16 : 0 }}>
              <iframe
                title="Live Fixed Client Website"
                src={`/api/apexaudit/preview/${token}.html`}
                style={{
                  width: viewport === "mobile" ? 390 : "100%",
                  height: 520,
                  border: "1px solid var(--border-strong)",
                  borderRadius: 8,
                  background: "#ffffff",
                }}
              />
            </div>
          </div>

          <div className="aa-card" style={{ display: "flex", flexDirection: "column", height: 590 }}>
            <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 8 }}>
              <Bot size={16} style={{ color: "var(--emerald)" }} />
              <h2 style={{ fontSize: 15.5, fontWeight: 700 }}>Test Your 24/7 AI Receptionist</h2>
            </div>
            <p style={{ fontSize: 12.5, color: "var(--muted)", marginBottom: 10 }}>
              Captures after-hours leads automatically on your domain using your services &amp; contact details.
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
              <input className="aa-input" value={chatInput} onChange={(e) => setChatInput(e.target.value)} placeholder="Ask about pricing or booking..." />
              <button type="submit" className="aa-btn aa-btn-emerald" style={{ padding: "8px 12px" }}>
                <Send size={14} />
              </button>
            </form>
          </div>
        </section>

        {/* Top Flaws Found */}
        <section className="aa-card">
          <h2 style={{ fontSize: 17, fontWeight: 700, marginBottom: 14 }}>Verified Bottlenecks Fixed in This Preview</h2>
          <div className="aa-grid-2">
            {audit.flaws.slice(0, 6).map((f, i) => (
              <div key={i} className="aa-card-alt">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <span className={`aa-badge ${f.severity === "CRITICAL" ? "badge-critical" : "badge-high"}`}>{f.severity}</span>
                  <span className="mono" style={{ fontSize: 12.5, color: "var(--crimson)", fontWeight: 700 }}>Est. -${f.est_monthly_leak_usd}/mo</span>
                </div>
                <div style={{ fontWeight: 700, fontSize: 14, marginTop: 6 }}>{f.title}</div>
                <div style={{ fontSize: 13, color: "var(--muted)", marginTop: 2 }}>{f.detail}</div>
              </div>
            ))}
          </div>
        </section>

        {/* Approval CTA */}
        <section className="aa-card" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 16, borderColor: "var(--emerald)" }}>
          <div>
            <div style={{ display: "flex", alignItems: "center", gap: 6, color: "var(--emerald)", fontWeight: 700, fontSize: 13 }}>
              <ShieldCheck size={15} /> {pkg.name}
            </div>
            <h3 className="serif" style={{ fontSize: 24, marginTop: 4 }}>
              Ready to deploy this upgrade live on {audit.domain}?
            </h3>
            <p style={{ fontSize: 13.5, color: "var(--muted)" }}>
              Includes responsive site deployment, 24/7 AI receptionist, technical SEO schema, and cookieless analytics dashboard.
            </p>
          </div>
          <button type="button" onClick={handleApprove} disabled={approved} className="aa-btn aa-btn-emerald" style={{ padding: "12px 22px", fontSize: 14.5 }}>
            {approved ? "Approval Sent — We'll Reach Out Today ✓" : `Approve Fix ($${pkg.one_time_usd.toLocaleString()} USD)`}
          </button>
        </section>
      </main>
    </div>
  );
}
