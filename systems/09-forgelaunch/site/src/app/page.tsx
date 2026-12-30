"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, Bot, Check, ExternalLink, Layers, Send, ShieldCheck, X } from "lucide-react";
import CheckoutModal from "@/components/CheckoutModal";
import type { AllAccessBundle, CatalogResponse, ProductManifest } from "@/lib/types";

export default function ForgeLaunchHubPage() {
  const [products, setProducts] = useState<ProductManifest[]>([]);
  const [bundle, setBundle] = useState<AllAccessBundle | null>(null);
  const [billing, setBilling] = useState<"monthly" | "annual">("monthly");
  const [bundleOpen, setBundleOpen] = useState(false);

  // Upcoming product waitlist
  const [waitEmail, setWaitEmail] = useState("");
  const [waitMsg, setWaitMsg] = useState<string | null>(null);

  // Product Concierge Drawer
  const [botOpen, setBotOpen] = useState(false);
  const [botInput, setBotInput] = useState("");
  const [botBusy, setBotBusy] = useState(false);
  const [botMsgs, setBotMsgs] = useState<{ role: "user" | "bot"; text: string }[]>([
    {
      role: "bot",
      text: "Ask me about any Forge product, flat USD pricing, the All-Access Pass, Docker self-hosting, or 7-day free Pro trials.",
    },
  ]);

  useEffect(() => {
    fetch("/api/forgelaunch/catalog")
      .then((r) => (r.ok ? r.json() : null))
      .then((data: CatalogResponse | null) => {
        if (!data) return;
        setProducts(data.products || []);
        setBundle(data.all_access_bundle || null);
      })
      .catch(() => {});
  }, []);

  async function joinWaitlist(e: React.FormEvent) {
    e.preventDefault();
    if (!waitEmail.includes("@")) return;
    const res = await fetch("/api/forgelaunch/waitlist", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email: waitEmail.trim(), product_slug: "flowforge", source: "hub_waitlist" }),
    });
    if (res.ok) {
      const d = await res.json();
      setWaitMsg(`You're on the early-access list (#${d.waitlist_position}) for FlowForge Studio.`);
      setWaitEmail("");
    }
  }

  async function askConcierge(e: React.FormEvent) {
    e.preventDefault();
    const q = botInput.trim();
    if (!q || botBusy) return;
    setBotMsgs((prev) => [...prev, { role: "user", text: q }]);
    setBotInput("");
    setBotBusy(true);
    try {
      const res = await fetch("/api/forgelaunch/concierge/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: q, currency: "USD" }),
      });
      const data = await res.json();
      setBotMsgs((prev) => [...prev, { role: "bot", text: data.reply || "Unable to respond right now." }]);
    } finally {
      setBotBusy(false);
    }
  }

  return (
    <div className="fl-shell" data-fl-theme="suite_light">
      <header className="fl-nav">
        <div className="fl-nav-inner">
          <Link href="/" className="fl-brand">
            <span className="fl-brand-mark">FL</span>
            <span>ForgeLaunch</span>
          </Link>
          <nav className="fl-nav-links">
            <a href="#products">Products</a>
            <a href="#all-access">All-Access Pass</a>
            <Link href="/portal">Customer Portal</Link>
            <Link href="/analytics">Analytics</Link>
          </nav>
          <div style={{ display: "flex", gap: "8px", alignItems: "center" }}>
            <button id="btn-open-concierge" className="fl-btn fl-btn-sm" onClick={() => setBotOpen(true)}>
              <Bot size={14} /> Ask Concierge
            </button>
            <Link href="/portal" className="fl-btn fl-btn-sm fl-btn-primary">
              Manage License
            </Link>
          </div>
        </div>
      </header>

      <main className="fl-container">
        {/* Editorial Suite Hero */}
        <section className="fl-hero-single">
          <div className="fl-kicker">Open-Core Software Suite · Transparent USD Pricing</div>
          <h1 className="fl-h1 fl-h1-serif">
            Focused tools that replace bloated SaaS subscriptions.
          </h1>
          <p className="fl-sub">
            Every Forge product ships with an instant hosted web app, full Docker self-hosting support, and offline-verifiable Ed25519 license keys. Explore each system&apos;s dedicated page below.
          </p>
          <div style={{ display: "flex", gap: "12px", marginTop: "28px", flexWrap: "wrap" }}>
            <a href="#products" className="fl-btn fl-btn-primary">
              Explore Products <ArrowRight size={15} />
            </a>
            <button id="btn-hero-bundle" className="fl-btn" onClick={() => setBundleOpen(true)}>
              All-Access Pass — ${billing === "annual" ? 55 : 69}/mo
            </button>
          </div>
        </section>

        {/* Product Directory Grid */}
        <section id="products" className="fl-section">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end", gap: "16px", flexWrap: "wrap", marginBottom: "28px" }}>
            <div>
              <div className="fl-kicker">Live Catalog</div>
              <h2 className="fl-h2">Choose a dedicated product workspace</h2>
            </div>
            <div className="fl-seg">
              <button className={billing === "monthly" ? "active" : ""} onClick={() => setBilling("monthly")}>Monthly USD</button>
              <button className={billing === "annual" ? "active" : ""} onClick={() => setBilling("annual")}>Annual (Save 20%)</button>
            </div>
          </div>

          <div className="fl-grid-2">
            {products.map((p) => {
              const pro = p.tiers.find((t) => t.id === "pro");
              const proPrice = pro ? (billing === "annual" ? Math.round(pro.price_usd * 0.8) : pro.price_usd) : 0;
              return (
                <article key={p.slug} className="fl-card" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: "18px" }}>
                  <div>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "10px" }}>
                      <span className="fl-mono" style={{ fontSize: "11px", color: "var(--fl-muted)", textTransform: "uppercase" }}>
                        {p.category}
                      </span>
                      <span className="fl-mono" style={{ fontSize: "11px", fontWeight: 700, color: "var(--fl-signal)" }}>
                        {p.status}
                      </span>
                    </div>
                    <h3 style={{ fontSize: "23px", fontWeight: 700, letterSpacing: "-0.025em" }}>{p.name}</h3>
                    <p style={{ fontSize: "14px", color: "var(--fl-ink-2)", marginTop: "8px" }}>{p.tagline}</p>

                    <ul className="fl-check-list" style={{ marginTop: "16px" }}>
                      {p.highlights.slice(0, 3).map((h, i) => (
                        <li key={i}>
                          <Check size={15} style={{ color: "var(--fl-signal)", flexShrink: 0, marginTop: "3px" }} />
                          <span>{h}</span>
                        </li>
                      ))}
                    </ul>
                  </div>

                  <div style={{ paddingTop: "16px", borderTop: "1px solid var(--fl-border)", display: "flex", justifyContent: "space-between", alignItems: "center", gap: "12px", flexWrap: "wrap" }}>
                    <div>
                      <span className="fl-mono" style={{ fontSize: "22px", fontWeight: 700 }}>${proPrice}</span>
                      <span style={{ fontSize: "12.5px", color: "var(--fl-muted)" }}> / mo Pro · Free tier available</span>
                    </div>
                    <div style={{ display: "flex", gap: "8px" }}>
                      <Link id={`link-product-${p.slug}`} href={`/p/${p.slug}`} className="fl-btn fl-btn-sm fl-btn-primary">
                        View Product Page <ArrowRight size={13} />
                      </Link>
                      {p.live_url && (
                        <a href={p.live_url} target="_blank" rel="noopener noreferrer" className="fl-btn fl-btn-sm" aria-label={`Open ${p.name}`}>
                          <ExternalLink size={13} />
                        </a>
                      )}
                    </div>
                  </div>
                </article>
              );
            })}
          </div>
        </section>

        {/* All-Access Ecosystem Bundle */}
        {bundle && (
          <section id="all-access" className="fl-section">
            <div className="fl-card" style={{ display: "grid", gridTemplateColumns: "1.2fr 0.8fr", gap: "28px", alignItems: "center" }}>
              <div>
                <div className="fl-kicker">Wildcard License · Save Over 45%</div>
                <h2 className="fl-h2">{bundle.name}</h2>
                <p style={{ marginTop: "10px", fontSize: "15px", color: "var(--fl-ink-2)" }}>
                  {bundle.description} Includes instant access to AlphaDesk Quant, ApexAudit &amp; FixForge, MacroPulse, ChartForge, and every new release added to the catalog.
                </p>
                <div style={{ display: "flex", gap: "16px", marginTop: "16px", fontSize: "13px", color: "var(--fl-ink-2)", flexWrap: "wrap" }}>
                  <span style={{ display: "inline-flex", alignItems: "center", gap: "6px" }}><ShieldCheck size={15} /> Offline Ed25519 verification</span>
                  <span style={{ display: "inline-flex", alignItems: "center", gap: "6px" }}><Layers size={15} /> Unlimited Docker self-hosting</span>
                </div>
              </div>
              <div className="fl-card-flat" style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
                <div style={{ display: "flex", alignItems: "baseline", gap: "6px" }}>
                  <span className="fl-price-num fl-mono">${billing === "annual" ? bundle.annual_monthly_usd : bundle.price_usd}</span>
                  <span style={{ color: "var(--fl-muted)", fontSize: "13px" }}>USD / month</span>
                </div>
                <button id="btn-buy-all-access" className="fl-btn fl-btn-primary" onClick={() => setBundleOpen(true)}>
                  Get All-Access Pass
                </button>
                <div style={{ fontSize: "12px", color: "var(--fl-muted)" }}>Promo code <strong className="fl-mono">LAUNCH25</strong> takes an extra 25% off.</div>
              </div>
            </div>
          </section>
        )}

        {/* Upcoming Release Waitlist */}
        <section className="fl-section">
          <div style={{ maxWidth: "640px" }}>
            <div className="fl-kicker">Coming Next</div>
            <h2 className="fl-h2">FlowForge Studio — Automated Video &amp; Distribution Pipeline</h2>
            <p style={{ marginTop: "10px", fontSize: "14.5px", color: "var(--fl-ink-2)" }}>
              Join the early-access waitlist for automated YouTube/Shorts scripting, hardware-accelerated video assembly, and conversion attribution.
            </p>
            <form onSubmit={joinWaitlist} style={{ display: "flex", gap: "10px", marginTop: "18px", flexWrap: "wrap" }}>
              <input
                id="input-waitlist-email"
                type="email"
                required
                placeholder="you@company.com"
                className="fl-input"
                style={{ maxWidth: "320px" }}
                value={waitEmail}
                onChange={(e) => setWaitEmail(e.target.value)}
              />
              <button id="btn-join-waitlist" type="submit" className="fl-btn fl-btn-primary">
                Join Early Access
              </button>
            </form>
            {waitMsg && <div style={{ marginTop: "10px", fontSize: "13px", color: "var(--fl-signal)", fontWeight: 600 }}>{waitMsg}</div>}
          </div>
        </section>
      </main>

      <footer className="fl-footer">
        <div className="fl-container" style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "16px" }}>
          <div>
            <strong>ForgeLaunch</strong> · Open-Core Software Catalog · All prices in USD ($).
          </div>
          <div style={{ display: "flex", gap: "18px" }}>
            <Link href="/p/alphadesk">AlphaDesk</Link>
            <Link href="/p/apexaudit">ApexAudit</Link>
            <Link href="/p/macropulse">MacroPulse</Link>
            <Link href="/p/chartforge">ChartForge</Link>
            <Link href="/portal">Customer Portal</Link>
            <Link href="/analytics">PulseMetrics</Link>
          </div>
        </div>
      </footer>

      <CheckoutModal
        open={bundleOpen}
        onClose={() => setBundleOpen(false)}
        productSlug="all-access"
        productName="Forge All-Access Pass"
        tierId="pro"
        tierName="All-Access Wildcard"
        monthlyUsd={69}
        billing={billing}
      />

      {botOpen && (
        <div
          style={{
            position: "fixed",
            bottom: "20px",
            right: "20px",
            width: "370px",
            maxWidth: "calc(100vw - 32px)",
            background: "var(--fl-surface)",
            border: "1px solid var(--fl-border-strong)",
            borderRadius: "14px",
            boxShadow: "0 20px 54px rgba(15, 23, 42, 0.22)",
            zIndex: 80,
            display: "flex",
            flexDirection: "column",
            overflow: "hidden",
          }}
        >
          <div style={{ padding: "14px 16px", borderBottom: "1px solid var(--fl-border)", display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <strong style={{ fontSize: "13.5px" }}>ForgeLaunch Product Concierge</strong>
            <button className="fl-btn fl-btn-sm" onClick={() => setBotOpen(false)} aria-label="Close concierge"><X size={13} /></button>
          </div>
          <div style={{ padding: "14px", maxHeight: "290px", overflowY: "auto", display: "flex", flexDirection: "column", gap: "10px", fontSize: "13px" }}>
            {botMsgs.map((m, i) => (
              <div
                key={i}
                style={{
                  alignSelf: m.role === "user" ? "flex-end" : "flex-start",
                  background: m.role === "user" ? "var(--fl-ink)" : "var(--fl-elevated)",
                  color: m.role === "user" ? "#ffffff" : "var(--fl-ink)",
                  padding: "9px 12px",
                  borderRadius: "10px",
                  maxWidth: "88%",
                  whiteSpace: "pre-wrap",
                }}
              >
                {m.text}
              </div>
            ))}
          </div>
          <form onSubmit={askConcierge} style={{ padding: "10px", borderTop: "1px solid var(--fl-border)", display: "flex", gap: "8px" }}>
            <input
              className="fl-input"
              placeholder="Ask about pricing, features, or trials..."
              value={botInput}
              onChange={(e) => setBotInput(e.target.value)}
            />
            <button type="submit" className="fl-btn fl-btn-sm fl-btn-primary" disabled={botBusy}>
              <Send size={13} />
            </button>
          </form>
        </div>
      )}
    </div>
  );
}
