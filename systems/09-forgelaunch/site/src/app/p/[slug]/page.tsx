"use client";

import { use, useEffect, useState } from "react";
import Link from "next/link";
import { ArrowLeft, ArrowRight, Check, ChevronDown, ExternalLink, ShieldCheck } from "lucide-react";
import CheckoutModal from "@/components/CheckoutModal";
import ProductShowcaseHero from "@/components/ProductShowcaseHero";
import type { ProductManifest, ProductTier } from "@/lib/types";

export default function BespokeProductLandingPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = use(params);
  const [product, setProduct] = useState<ProductManifest | null>(null);
  const [notFoundErr, setNotFoundErr] = useState(false);
  const [billing, setBilling] = useState<"monthly" | "annual">("monthly");
  const [openFaq, setOpenFaq] = useState<number | null>(0);
  const [abHeadline, setAbHeadline] = useState<string | null>(null);
  const [abVariant, setAbVariant] = useState<"A" | "B" | null>(null);
  const [selectedTier, setSelectedTier] = useState<ProductTier | null>(null);

  // Interactive Agency ROI calculator exclusively on /p/apexaudit
  const [clientsPerMo, setClientsPerMo] = useState(3);
  const [avgDealUsd, setAvgDealUsd] = useState(1800);

  useEffect(() => {
    fetch(`/api/forgelaunch/products/${encodeURIComponent(slug)}`)
      .then((r) => {
        if (!r.ok) {
          setNotFoundErr(true);
          return null;
        }
        return r.json();
      })
      .then((data) => {
        if (data?.product) {
          setProduct(data.product);
          window.forgePulse?.("pricing_view", { product: data.product.slug });
        }
      })
      .catch(() => setNotFoundErr(true));

    // Fetch deterministic SplitLab A/B experiment variant if configured for this product
    const expId = `${slug}_hero`;
    fetch(`/api/forgelaunch/experiments/assign?experiment_id=${encodeURIComponent(expId)}`)
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => {
        if (d?.payload?.headline) {
          setAbHeadline(d.payload.headline);
          setAbVariant(d.variant);
          fetch("/api/forgelaunch/experiments/event", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ experiment_id: expId, variant: d.variant, event: "impression" }),
          }).catch(() => {});
        }
      })
      .catch(() => {});
  }, [slug]);

  if (notFoundErr) {
    return (
      <div className="fl-shell" data-fl-theme="suite_light">
        <div className="fl-container" style={{ paddingTop: "80px" }}>
          <h1 className="fl-h2">Product not found</h1>
          <p style={{ marginTop: "10px", color: "var(--fl-ink-2)" }}>No manifest exists for <code>{slug}</code>.</p>
          <Link href="/" className="fl-btn fl-btn-primary" style={{ marginTop: "20px" }}>Back to Catalog</Link>
        </div>
      </div>
    );
  }

  if (!product) {
    return (
      <div className="fl-shell" data-fl-theme="suite_light">
        <div className="fl-container fl-mono" style={{ paddingTop: "90px", color: "var(--fl-muted)" }}>
          Loading {slug} storefront...
        </div>
      </div>
    );
  }

  const proTier = product.tiers.find((t) => t.id === "pro") || product.tiers[1] || product.tiers[0];
  const proMonthly = proTier ? proTier.price_usd : 19;
  const savingsUsd = Math.max(0, Math.round(product.incumbent_monthly_usd - proMonthly));
  const useSerif = product.theme_preset === "agency_editorial" || product.theme_preset === "macro_broadsheet";

  return (
    <div className="fl-shell" data-fl-theme={product.theme_preset}>
      {/* Bespoke Product Navigation */}
      <header className="fl-nav">
        <div className="fl-nav-inner">
          <div style={{ display: "flex", alignItems: "center", gap: "16px" }}>
            <Link href="/" style={{ fontSize: "13px", color: "var(--fl-muted)", display: "inline-flex", alignItems: "center", gap: "5px" }}>
              <ArrowLeft size={14} /> Suite
            </Link>
            <span style={{ color: "var(--fl-border-strong)" }}>/</span>
            <span className="fl-brand">
              <span className="fl-brand-mark">{product.name.slice(0, 2).toUpperCase()}</span>
              <span>{product.name}</span>
            </span>
          </div>
          <nav className="fl-nav-links">
            <a href="#workflow">How It Works</a>
            <a href="#compare">Compare</a>
            <a href="#pricing">Pricing</a>
            <a href="#faq">FAQ</a>
            <Link href="/portal">Portal</Link>
          </nav>
          <div style={{ display: "flex", gap: "8px" }}>
            {product.live_url && (
              <a href={product.live_url} target="_blank" rel="noopener noreferrer" className="fl-btn fl-btn-sm">
                Live App <ExternalLink size={12} />
              </a>
            )}
            <a href="#pricing" className="fl-btn fl-btn-sm fl-btn-primary">
              Get Started
            </a>
          </div>
        </div>
      </header>

      <main className="fl-container">
        {/* Bespoke Two-Column Hero + Tailored Interactive Product Preview */}
        <section className="fl-hero">
          <div>
            <div className="fl-kicker">{product.category} · {product.deployment_mode}</div>
            <h1 className={`fl-h1 ${useSerif ? "fl-h1-serif" : ""}`}>
              {abHeadline || product.hero_headline || product.name}
            </h1>
            <p className="fl-sub">{product.hero_subheadline || product.tagline}</p>

            <div style={{ display: "flex", gap: "12px", marginTop: "28px", flexWrap: "wrap" }}>
              {proTier && (
                <button
                  id="btn-product-hero-cta"
                  className="fl-btn fl-btn-primary"
                  onClick={() => {
                    if (abVariant) {
                      fetch("/api/forgelaunch/experiments/event", {
                        method: "POST",
                        headers: { "Content-Type": "application/json" },
                        body: JSON.stringify({ experiment_id: `${slug}_hero`, variant: abVariant, event: "conversion" }),
                      }).catch(() => {});
                    }
                    setSelectedTier(proTier);
                  }}
                >
                  Start Free 7-Day Pro Trial <ArrowRight size={15} />
                </button>
              )}
              {product.live_url && (
                <a href={product.live_url} target="_blank" rel="noopener noreferrer" className="fl-btn">
                  {product.cta_primary_label || "Open Live App"} <ExternalLink size={14} />
                </a>
              )}
            </div>
            <div style={{ marginTop: "14px", fontSize: "12.5px", color: "var(--fl-muted)" }}>
              Flat USD billing · Free tier forever · Self-host anytime via Docker
            </div>
          </div>

          <ProductShowcaseHero slug={product.slug} />
        </section>

        {/* Crisp Architectural Metrics Strip */}
        {product.metrics_strip.length > 0 && (
          <section style={{ paddingBottom: "56px" }}>
            <div className="fl-metrics-strip">
              {product.metrics_strip.map((m, i) => (
                <div key={i} className="fl-metric-cell">
                  <div className="fl-metric-val fl-mono">{m.value}</div>
                  <div className="fl-metric-lbl">{m.label}</div>
                </div>
              ))}
            </div>
          </section>
        )}

        {/* Interactive Agency ROI Calculator (Bespoke to ApexAudit) */}
        {product.slug === "apexaudit" && (
          <section className="fl-section">
            <div className="fl-card" style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "32px", alignItems: "center" }}>
              <div>
                <div className="fl-kicker">Agency Economics Calculator</div>
                <h2 className="fl-h2">One closed website fix pays for years of Pro.</h2>
                <p style={{ marginTop: "10px", fontSize: "14.5px", color: "var(--fl-ink-2)" }}>
                  Adjust monthly closed audits and average fix price to estimate your agency revenue against the flat $49/mo Pro subscription.
                </p>
                <div style={{ display: "flex", flexDirection: "column", gap: "14px", marginTop: "20px" }}>
                  <label style={{ fontSize: "13px", fontWeight: 600 }}>
                    Clients Closed / Month: <span className="fl-mono">{clientsPerMo}</span>
                    <input type="range" min={1} max={15} value={clientsPerMo} onChange={(e) => setClientsPerMo(Number(e.target.value))} style={{ width: "100%", marginTop: "6px" }} />
                  </label>
                  <label style={{ fontSize: "13px", fontWeight: 600 }}>
                    Average Project + Chatbot Fix ($ USD): <span className="fl-mono">${avgDealUsd.toLocaleString()}</span>
                    <input type="range" min={500} max={6000} step={250} value={avgDealUsd} onChange={(e) => setAvgDealUsd(Number(e.target.value))} style={{ width: "100%", marginTop: "6px" }} />
                  </label>
                </div>
              </div>
              <div className="fl-card-flat" style={{ display: "flex", flexDirection: "column", gap: "14px", padding: "24px" }}>
                <div>
                  <div style={{ fontSize: "12px", color: "var(--fl-muted)" }}>ESTIMATED MONTHLY CLIENT REVENUE</div>
                  <div className="fl-mono" style={{ fontSize: "38px", fontWeight: 700, color: "var(--fl-signal)" }}>
                    ${(clientsPerMo * avgDealUsd).toLocaleString()}
                  </div>
                </div>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: "13px", paddingTop: "12px", borderTop: "1px solid var(--fl-border)" }}>
                  <span style={{ color: "var(--fl-muted)" }}>ApexAudit Agency Pro Cost</span>
                  <strong className="fl-mono">$49 / mo</strong>
                </div>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: "13px" }}>
                  <span style={{ color: "var(--fl-muted)" }}>Return on Tool Spend</span>
                  <strong className="fl-mono" style={{ color: "var(--fl-signal)" }}>{Math.round((clientsPerMo * avgDealUsd) / 49)}x ROI</strong>
                </div>
              </div>
            </div>
          </section>
        )}

        {/* 3-Step Workflow + Core Capabilities */}
        <section id="workflow" className="fl-section">
          <div className="fl-kicker">Workflow</div>
          <h2 className="fl-h2">Built to take you from insight to action in three steps</h2>
          <div className="fl-grid-3" style={{ marginTop: "28px" }}>
            {product.workflow_steps.map((st) => (
              <div key={st.step} className="fl-card">
                <div className="fl-mono" style={{ fontSize: "12px", fontWeight: 700, color: "var(--fl-signal)" }}>STEP {st.step}</div>
                <h3 style={{ fontSize: "17px", fontWeight: 700, marginTop: "10px" }}>{st.title}</h3>
                <p style={{ fontSize: "13.5px", color: "var(--fl-ink-2)", marginTop: "8px" }}>{st.detail}</p>
              </div>
            ))}
          </div>

          <div style={{ marginTop: "32px" }}>
            <div className="fl-grid-2">
              {product.highlights.map((h, i) => (
                <div key={i} className="fl-card-flat" style={{ display: "flex", gap: "12px", alignItems: "flex-start" }}>
                  <Check size={16} style={{ color: "var(--fl-signal)", flexShrink: 0, marginTop: "3px" }} />
                  <span style={{ fontSize: "14px" }}>{h}</span>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Incumbent USD Replacement Table */}
        {product.competitor_comparison.length > 0 && (
          <section id="compare" className="fl-section">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end", flexWrap: "wrap", gap: "14px", marginBottom: "22px" }}>
              <div>
                <div className="fl-kicker">Cost Consolidation</div>
                <h2 className="fl-h2">Replace fragmented tools with one focused system</h2>
              </div>
              {savingsUsd > 0 && (
                <div className="fl-mono" style={{ fontSize: "14px", fontWeight: 700, color: "var(--fl-signal)" }}>
                  Save ~${savingsUsd}/mo (${(savingsUsd * 12).toLocaleString()}/yr)
                </div>
              )}
            </div>
            <div className="fl-card" style={{ padding: 0, overflow: "hidden" }}>
              <table className="fl-table">
                <thead>
                  <tr>
                    <th>Capability</th>
                    <th>Typical Legacy Stack</th>
                    <th>{product.name}</th>
                  </tr>
                </thead>
                <tbody>
                  {product.competitor_comparison.map((row, i) => (
                    <tr key={i}>
                      <td style={{ fontWeight: 600 }}>{row.capability}</td>
                      <td style={{ color: "var(--fl-muted)" }}>{row.incumbent}</td>
                      <td style={{ color: "var(--fl-signal)", fontWeight: 700 }}>{row.ours}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        )}

        {/* USD Pricing Matrix */}
        <section id="pricing" className="fl-section">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end", flexWrap: "wrap", gap: "16px", marginBottom: "28px" }}>
            <div>
              <div className="fl-kicker">Transparent USD Pricing</div>
              <h2 className="fl-h2">Start free. Upgrade only when it earns its keep.</h2>
            </div>
            <div className="fl-seg">
              <button className={billing === "monthly" ? "active" : ""} onClick={() => setBilling("monthly")}>Monthly</button>
              <button className={billing === "annual" ? "active" : ""} onClick={() => setBilling("annual")}>Annual (-20%)</button>
            </div>
          </div>

          <div className="fl-grid-3">
            {product.tiers.map((tier) => {
              const displayUsd =
                tier.price_usd === 0 ? 0 : billing === "annual" ? Number((tier.price_usd * 0.8).toFixed(0)) : tier.price_usd;
              return (
                <div key={tier.id} className={`fl-price-tier ${tier.highlighted ? "featured" : ""}`}>
                  <div>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                      <h3 style={{ fontSize: "18px", fontWeight: 700 }}>{tier.name}</h3>
                      {tier.badge && (
                        <span className="fl-mono" style={{ fontSize: "10.5px", fontWeight: 700, color: "var(--fl-signal)" }}>
                          {tier.badge}
                        </span>
                      )}
                    </div>
                    <div style={{ display: "flex", alignItems: "baseline", gap: "5px", marginTop: "14px" }}>
                      <span className="fl-price-num fl-mono">${displayUsd}</span>
                      <span style={{ fontSize: "13px", color: "var(--fl-muted)" }}>
                        {tier.price_usd === 0 ? "USD forever" : `USD / mo${billing === "annual" ? " (billed yearly)" : ""}`}
                      </span>
                    </div>
                  </div>

                  <ul className="fl-check-list">
                    {tier.features.map((f, idx) => (
                      <li key={idx}>
                        <Check size={15} style={{ color: "var(--fl-signal)", flexShrink: 0, marginTop: "3px" }} />
                        <span>{f}</span>
                      </li>
                    ))}
                  </ul>

                  <button
                    id={`btn-select-tier-${tier.id}`}
                    className={`fl-btn ${tier.highlighted ? "fl-btn-primary" : ""}`}
                    onClick={() => setSelectedTier(tier)}
                  >
                    {tier.price_usd === 0 ? "Get Free Access" : `Choose ${tier.name}`}
                  </button>
                </div>
              );
            })}
          </div>
          <div style={{ marginTop: "16px", fontSize: "12.5px", color: "var(--fl-muted)", display: "flex", alignItems: "center", gap: "7px" }}>
            <ShieldCheck size={15} /> Instant offline Ed25519 FORGE1 license key · Promo code <strong className="fl-mono">LAUNCH25</strong> for 25% off
          </div>
        </section>

        {/* FAQ Accordion */}
        {product.faqs.length > 0 && (
          <section id="faq" className="fl-section">
            <div className="fl-kicker">Questions</div>
            <h2 className="fl-h2" style={{ marginBottom: "22px" }}>Frequently asked questions</h2>
            <div style={{ display: "flex", flexDirection: "column", gap: "10px", maxWidth: "780px" }}>
              {product.faqs.map((f, idx) => {
                const isOpen = openFaq === idx;
                return (
                  <div key={idx} className="fl-card" style={{ padding: "18px 20px" }}>
                    <button
                      onClick={() => setOpenFaq(isOpen ? null : idx)}
                      style={{
                        width: "100%",
                        background: "none",
                        border: "none",
                        color: "var(--fl-ink)",
                        display: "flex",
                        justifyContent: "space-between",
                        alignItems: "center",
                        fontSize: "15px",
                        fontWeight: 600,
                        textAlign: "left",
                        cursor: "pointer",
                      }}
                    >
                      <span>{f.q}</span>
                      <ChevronDown size={16} style={{ transform: isOpen ? "rotate(180deg)" : "none", transition: "transform 150ms ease" }} />
                    </button>
                    {isOpen && <p style={{ marginTop: "10px", fontSize: "13.5px", color: "var(--fl-ink-2)" }}>{f.a}</p>}
                  </div>
                );
              })}
            </div>
          </section>
        )}
      </main>

      <footer className="fl-footer">
        <div className="fl-container" style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "12px" }}>
          <span><strong>{product.name}</strong> · Part of the ForgeLaunch Software Suite · All prices in USD.</span>
          <div style={{ display: "flex", gap: "16px" }}>
            <Link href="/">All Products</Link>
            <Link href="/portal">Customer Portal</Link>
            <Link href="/analytics">Analytics</Link>
          </div>
        </div>
      </footer>

      {selectedTier && (
        <CheckoutModal
          open={true}
          onClose={() => setSelectedTier(null)}
          productSlug={product.slug}
          productName={product.name}
          tierId={selectedTier.id}
          tierName={selectedTier.name}
          monthlyUsd={selectedTier.price_usd}
          billing={billing}
        />
      )}
    </div>
  );
}
