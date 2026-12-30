"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, Bot, Check, ExternalLink, Layers, Send, ShieldCheck, X } from "lucide-react";
import CheckoutModal from "@/components/CheckoutModal";
import { BrandLogo, FoundryHeader, ScrollReveal, useFoundryMode } from "@/components/SpiderWebPrimitives";
import type { AllAccessBundle, CatalogResponse, ProductManifest } from "@/lib/types";

export default function FoundryHubPage() {
  const [mode, toggleMode] = useFoundryMode();
  const [products, setProducts] = useState<ProductManifest[]>([]);
  const [bundle, setBundle] = useState<AllAccessBundle | null>(null);
  const [billing, setBilling] = useState<"monthly" | "annual">("monthly");
  const [bundleOpen, setBundleOpen] = useState(false);

  // Upcoming Frame (video studio) waitlist
  const [waitEmail, setWaitEmail] = useState("");
  const [waitMsg, setWaitMsg] = useState<string | null>(null);

  // Product Concierge Drawer
  const [botOpen, setBotOpen] = useState(false);
  const [botInput, setBotInput] = useState("");
  const [botBusy, setBotBusy] = useState(false);
  const [botMsgs, setBotMsgs] = useState<{ role: "user" | "bot"; text: string }[]>([
    {
      role: "bot",
      text: "Ask me about any Foundry product, flat USD pricing, the All-Access Pass, Docker self-hosting, or 7-day free Pro trials.",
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
      body: JSON.stringify({ email: waitEmail.trim(), product_slug: "operator-desk", source: "foundry_hub" }),
    });
    if (res.ok) {
      const d = await res.json();
      setWaitMsg(`You're on the early-access list (#${d.waitlist_position}) for Operator Desk.`);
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
    <div className="fl-shell" data-fl-theme="foundry_dark" data-fl-mode={mode}>
      <FoundryHeader
        brandSlug="foundry"
        brandName="Foundry"
        mode={mode}
        onToggleMode={toggleMode}
        links={[
          { href: "#products", label: "Products" },
          { href: "#all-access", label: "All-Access" },
          { href: "/portal", label: "Customer Portal" },
          { href: "/analytics", label: "Analytics" },
        ]}
        actions={
          <>
            <button id="btn-open-concierge" className="fl-btn fl-btn-sm" onClick={() => setBotOpen(true)}>
              <Bot size={14} /> Concierge
            </button>
            <Link href="/portal" className="fl-btn fl-btn-sm fl-btn-primary">
              Manage License
            </Link>
          </>
        }
      />

      <main className="fl-container">
        <ScrollReveal>
          <section className="fl-hero-single">
            <div className="fl-kicker">Open-Core Software Catalog · Flat USD Pricing</div>
            <h1 className="fl-h1 fl-h1-serif">Focused tools that replace bloated SaaS subscriptions.</h1>
            <p className="fl-sub">
              Every Foundry product ships as a fast hosted app, supports private Docker self-hosting, and unlocks offline via Ed25519 license keys. Explore each system&apos;s interactive showcase below.
            </p>
            <div style={{ display: "flex", gap: "12px", marginTop: "28px", flexWrap: "wrap" }}>
              <a href="#products" className="fl-btn fl-btn-primary">Explore Catalog <ArrowRight size={15} /></a>
              <button id="btn-hero-bundle" className="fl-btn" onClick={() => setBundleOpen(true)}>
                All-Access Pass — ${billing === "annual" ? 55 : 69}/mo
              </button>
            </div>
          </section>
        </ScrollReveal>

        <section id="products" className="fl-section">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end", gap: "16px", flexWrap: "wrap", marginBottom: "28px" }}>
            <div>
              <div className="fl-kicker">Live Catalog</div>
              <h2 className="fl-h2">Choose a dedicated product workspace</h2>
            </div>
            <div className="fl-seg">
              <button className={billing === "monthly" ? "active" : ""} onClick={() => setBilling("monthly")}>Monthly USD</button>
              <button className={billing === "annual" ? "active" : ""} onClick={() => setBilling("annual")}>Annual (-20%)</button>
            </div>
          </div>

          <div className="fl-grid-2">
            {products.map((p) => {
              const pro = p.tiers.find((t) => t.id === "pro");
              const proPrice = pro ? (billing === "annual" ? Math.round(pro.price_usd * 0.8) : pro.price_usd) : 0;
              return (
                <ScrollReveal key={p.slug}>
                  <article className="fl-card" style={{ height: "100%", display: "flex", flexDirection: "column", justifyContent: "space-between", gap: "18px" }}>
                    <div>
                      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "14px" }}>
                        <BrandLogo slug={p.slug} size={36} />
                        <span className="fl-mono" style={{ fontSize: "11px", fontWeight: 700, color: "var(--fl-signal)" }}>{p.status}</span>
                      </div>
                      <div className="fl-mono" style={{ fontSize: "11px", color: "var(--fl-muted)", textTransform: "uppercase", marginBottom: "4px" }}>
                        {p.category}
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
                        <span className="fl-mono" style={{ fontSize: "22px", fontWeight: 800 }}>${proPrice}</span>
                        <span style={{ fontSize: "12.5px", color: "var(--fl-muted)" }}> / mo Pro · Free tier</span>
                      </div>
                      <div style={{ display: "flex", gap: "8px" }}>
                        <Link id={`link-product-${p.slug}`} href={`/p/${p.slug}`} className="fl-btn fl-btn-sm fl-btn-primary">
                          View Page <ArrowRight size={13} />
                        </Link>
                        {p.live_url && (
                          <a href={p.live_url} target="_blank" rel="noopener noreferrer" className="fl-btn fl-btn-sm" aria-label={`Open ${p.name}`}>
                            <ExternalLink size={13} />
                          </a>
                        )}
                      </div>
                    </div>
                  </article>
                </ScrollReveal>
              );
            })}
          </div>
        </section>

        {bundle && (
          <ScrollReveal>
            <section id="all-access" className="fl-section">
              <div className="fl-card" style={{ display: "grid", gridTemplateColumns: "1.2fr 0.8fr", gap: "28px", alignItems: "center" }}>
                <div>
                  <div className="fl-kicker">Wildcard License · Save Over 45%</div>
                  <h2 className="fl-h2">{bundle.name}</h2>
                  <p style={{ marginTop: "10px", fontSize: "15px", color: "var(--fl-ink-2)" }}>
                    {bundle.description} Unlocks AlphaDesk Quant, OutreachAudit, MacroPulse, ChartForge, and upcoming releases with one cryptographic key.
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
                  <button id="btn-buy-all-access" className="fl-btn fl-btn-primary" onClick={() => setBundleOpen(true)}>Get All-Access Pass</button>
                  <div style={{ fontSize: "12px", color: "var(--fl-muted)" }}>Promo code <strong className="fl-mono">LAUNCH25</strong> takes 25% off.</div>
                </div>
              </div>
            </section>
          </ScrollReveal>
        )}

        <ScrollReveal>
          <section className="fl-section">
            <div style={{ maxWidth: "660px" }}>
              <div style={{ display: "flex", alignItems: "center", gap: "12px", marginBottom: "10px" }}>
                <BrandLogo slug="foundry" size={32} />
                <span className="fl-kicker" style={{ marginBottom: 0 }}>Coming Next · Phase 4 Operations</span>
              </div>
              <h2 className="fl-h2">Operator Desk — Command Inbox, Private RAG &amp; Multi-Venture P&amp;L</h2>
              <p style={{ marginTop: "10px", fontSize: "14.5px", color: "var(--fl-ink-2)" }}>
                Frame is now live in the catalog above. Join early access for our unified operator inbox, local audio/document RAG search, and consolidated USD P&amp;L ledger.
              </p>
              <form onSubmit={joinWaitlist} style={{ display: "flex", gap: "10px", marginTop: "18px", flexWrap: "wrap" }}>
                <input id="input-waitlist-email" type="email" required placeholder="you@company.com" className="fl-input" style={{ maxWidth: "320px" }} value={waitEmail} onChange={(e) => setWaitEmail(e.target.value)} />
                <button id="btn-join-waitlist" type="submit" className="fl-btn fl-btn-primary">Join Operator Desk Waitlist</button>
              </form>
              {waitMsg && <div style={{ marginTop: "10px", fontSize: "13px", color: "var(--fl-signal)", fontWeight: 600 }}>{waitMsg}</div>}
            </div>
          </section>
        </ScrollReveal>
      </main>

      <footer className="fl-footer">
        <div className="fl-container" style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "16px" }}>
          <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
            <BrandLogo slug="foundry" size={22} />
            <strong>Foundry</strong> · Open-Core Software Catalog · Flat USD ($).
          </div>
          <div style={{ display: "flex", gap: "18px", flexWrap: "wrap" }}>
            <Link href="/p/alphadesk">AlphaDesk</Link>
            <Link href="/p/outreachaudit">OutreachAudit</Link>
            <Link href="/p/frame">Frame</Link>
            <Link href="/p/macropulse">MacroPulse</Link>
            <Link href="/p/chartforge">ChartForge</Link>
            <Link href="/portal">Portal</Link>
            <Link href="/analytics">Analytics</Link>
          </div>
        </div>
      </footer>

      {botOpen && (
        <div className="fl-modal-backdrop" onClick={() => setBotOpen(false)}>
          <div className="fl-modal" onClick={(e) => e.stopPropagation()} style={{ maxWidth: "460px" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "14px" }}>
              <div style={{ display: "flex", alignItems: "center", gap: "8px", fontWeight: 700 }}>
                <Bot size={17} style={{ color: "var(--fl-signal)" }} /> Foundry Concierge
              </div>
              <button className="fl-btn fl-btn-sm" onClick={() => setBotOpen(false)} style={{ padding: "5px 8px" }}><X size={14} /></button>
            </div>
            <div style={{ maxHeight: "260px", overflowY: "auto", display: "flex", flexDirection: "column", gap: "10px", marginBottom: "14px" }}>
              {botMsgs.map((m, i) => (
                <div
                  key={i}
                  style={{
                    alignSelf: m.role === "user" ? "flex-end" : "flex-start",
                    background: m.role === "user" ? "var(--fl-accent)" : "var(--fl-elevated)",
                    color: m.role === "user" ? "var(--fl-accent-fg)" : "var(--fl-ink)",
                    padding: "10px 13px", borderRadius: "10px", fontSize: "13.5px", maxWidth: "90%", whiteSpace: "pre-wrap",
                  }}
                >
                  {m.text}
                </div>
              ))}
            </div>
            <form onSubmit={askConcierge} style={{ display: "flex", gap: "8px" }}>
              <input className="fl-input" placeholder="Ask about USD pricing, OutreachAudit, Docker..." value={botInput} onChange={(e) => setBotInput(e.target.value)} />
              <button type="submit" disabled={botBusy} className="fl-btn fl-btn-primary fl-btn-sm"><Send size={14} /></button>
            </form>
          </div>
        </div>
      )}

      {bundle && (
        <CheckoutModal
          open={bundleOpen}
          onClose={() => setBundleOpen(false)}
          productSlug="all-access"
          productName={bundle.name}
          tierId="pro"
          tierName="All-Access Wildcard Pro"
          monthlyUsd={bundle.price_usd}
          billing={billing}
        />
      )}
    </div>
  );
}
