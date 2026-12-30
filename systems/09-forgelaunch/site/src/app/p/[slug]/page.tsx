"use client";

import { use, useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, Check, ChevronDown, ExternalLink, ShieldCheck } from "lucide-react";
import CheckoutModal from "@/components/CheckoutModal";
import ProductShowcaseHero from "@/components/ProductShowcaseHero";
import { AnimatedNumber, FoundryHeader, ScrollReveal, useFoundryMode } from "@/components/SpiderWebPrimitives";
import type { ProductManifest, ProductTier } from "@/lib/types";

export default function BespokeProductLandingPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = use(params);
  const [mode, toggleMode] = useFoundryMode();
  const [product, setProduct] = useState<ProductManifest | null>(null);
  const [notFoundErr, setNotFoundErr] = useState(false);
  const [billing, setBilling] = useState<"monthly" | "annual">("monthly");
  const [openFaq, setOpenFaq] = useState<number | null>(0);
  const [abHeadline, setAbHeadline] = useState<string | null>(null);
  const [abVariant, setAbVariant] = useState<"A" | "B" | null>(null);
  const [selectedTier, setSelectedTier] = useState<ProductTier | null>(null);

  // Interactive Agency ROI calculator on /p/outreachaudit
  const [clientsPerMo, setClientsPerMo] = useState(3);
  const [avgDealUsd, setAvgDealUsd] = useState(1800);

  useEffect(() => {
    const resolvedSlug = slug === "apexaudit" ? "outreachaudit" : slug;
    fetch(`/api/forgelaunch/products/${encodeURIComponent(resolvedSlug)}`)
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
          let utm: Record<string, string> = {};
          try {
            const q = new URLSearchParams(window.location.search);
            (["utm_source", "utm_medium", "utm_campaign", "utm_content"] as const).forEach((k) => {
              const v = q.get(k);
              if (v) utm[k] = v;
            });
            if (Object.keys(utm).length > 0) {
              sessionStorage.setItem("foundry_utm", JSON.stringify(utm));
            } else {
              const saved = sessionStorage.getItem("foundry_utm");
              if (saved) utm = JSON.parse(saved);
            }
          } catch {}
          window.forgePulse?.("pricing_view", { product: data.product.slug, ...utm });
        }
      })
      .catch(() => setNotFoundErr(true));

    const expId = `${resolvedSlug}_hero`;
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
      <div className="fl-shell" data-fl-theme="foundry_dark" data-fl-mode={mode}>
        <div className="fl-container" style={{ paddingTop: "80px" }}>
          <h1 className="fl-h2">Product not found</h1>
          <p style={{ marginTop: "10px", color: "var(--fl-ink-2)" }}>No manifest exists for <code>{slug}</code>.</p>
          <Link href="/" className="fl-btn fl-btn-primary" style={{ marginTop: "20px" }}>Back to Foundry</Link>
        </div>
      </div>
    );
  }

  if (!product) {
    return (
      <div className="fl-shell" data-fl-theme="foundry_dark" data-fl-mode={mode}>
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
  const isOutreachAudit = product.slug === "outreachaudit" || product.slug === "apexaudit";

  return (
    <div className="fl-shell" data-fl-theme={product.theme_preset} data-fl-mode={mode}>
      <FoundryHeader
        brandSlug={product.slug}
        brandName={product.name}
        backToSuite
        mode={mode}
        onToggleMode={toggleMode}
        links={[
          { href: "#workflow", label: "How It Works" },
          { href: "#compare", label: "Compare" },
          { href: "#pricing", label: "Pricing" },
          { href: "#faq", label: "FAQ" },
          { href: "/portal", label: "Portal" },
        ]}
        actions={
          <>
            {product.live_url && (
              <a href={product.live_url} target="_blank" rel="noopener noreferrer" className="fl-btn fl-btn-sm">
                Live App <ExternalLink size={12} />
              </a>
            )}
            <a href="#pricing" className="fl-btn fl-btn-sm fl-btn-primary">Get Started</a>
          </>
        }
      />

      <main className="fl-container">
        <ScrollReveal>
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
                          body: JSON.stringify({ experiment_id: `${product.slug}_hero`, variant: abVariant, event: "conversion" }),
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
        </ScrollReveal>

        {product.metrics_strip.length > 0 && (
          <ScrollReveal>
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
          </ScrollReveal>
        )}

        {isOutreachAudit && (
          <ScrollReveal>
            <section className="fl-section">
              <div className="fl-card" style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "32px", alignItems: "center" }}>
                <div>
                  <div className="fl-kicker">Agency Economics Calculator</div>
                  <h2 className="fl-h2">One closed WebRebuild client pays for years of Pro.</h2>
                  <p style={{ marginTop: "10px", fontSize: "14.5px", color: "var(--fl-ink-2)" }}>
                    Slide monthly closed audits and average build price to project agency revenue against flat $49/mo Pro.
                  </p>
                  <div style={{ display: "flex", flexDirection: "column", gap: "14px", marginTop: "20px" }}>
                    <label style={{ fontSize: "13px", fontWeight: 600 }}>
                      Clients Closed / Month: <span className="fl-mono">{clientsPerMo}</span>
                      <input type="range" min={1} max={15} value={clientsPerMo} onChange={(e) => setClientsPerMo(Number(e.target.value))} style={{ width: "100%", marginTop: "6px", accentColor: "var(--fl-signal)" }} />
                    </label>
                    <label style={{ fontSize: "13px", fontWeight: 600 }}>
                      Average Project + AI Concierge ($ USD): <span className="fl-mono">${avgDealUsd.toLocaleString()}</span>
                      <input type="range" min={500} max={6000} step={250} value={avgDealUsd} onChange={(e) => setAvgDealUsd(Number(e.target.value))} style={{ width: "100%", marginTop: "6px", accentColor: "var(--fl-signal)" }} />
                    </label>
                  </div>
                </div>
                <div className="fl-card-flat" style={{ display: "flex", flexDirection: "column", gap: "14px", padding: "24px" }}>
                  <div>
                    <div className="fl-mono" style={{ fontSize: "11px", color: "var(--fl-muted)" }}>ESTIMATED MONTHLY CLIENT REVENUE</div>
                    <div style={{ fontSize: "38px", fontWeight: 800, color: "var(--fl-signal)" }}>
                      <AnimatedNumber value={clientsPerMo * avgDealUsd} prefix="$" />
                    </div>
                  </div>
                  <div style={{ display: "flex", justifyContent: "space-between", fontSize: "13px", paddingTop: "12px", borderTop: "1px solid var(--fl-border)" }}>
                    <span style={{ color: "var(--fl-muted)" }}>OutreachAudit Agency Pro</span>
                    <strong className="fl-mono">$49 / mo</strong>
                  </div>
                  <div style={{ display: "flex", justifyContent: "space-between", fontSize: "13px" }}>
                    <span style={{ color: "var(--fl-muted)" }}>Return on Tool Spend</span>
                    <strong className="fl-mono" style={{ color: "var(--fl-signal)" }}>{Math.round((clientsPerMo * avgDealUsd) / 49)}x ROI</strong>
                  </div>
                </div>
              </div>
            </section>
          </ScrollReveal>
        )}

        <ScrollReveal>
          <section id="workflow" className="fl-section">
            <div className="fl-kicker">How It Works</div>
            <h2 className="fl-h2">Built for real output from minute one</h2>
            <div className="fl-grid-3" style={{ marginTop: "28px" }}>
              {product.workflow_steps.map((ws) => (
                <div key={ws.step} className="fl-card">
                  <div className="fl-mono" style={{ fontSize: "12px", fontWeight: 700, color: "var(--fl-signal)", marginBottom: "10px" }}>
                    STEP {ws.step}
                  </div>
                  <h3 style={{ fontSize: "17px", fontWeight: 700, marginBottom: "8px" }}>{ws.title}</h3>
                  <p style={{ fontSize: "14px", color: "var(--fl-ink-2)" }}>{ws.detail}</p>
                </div>
              ))}
            </div>
          </section>
        </ScrollReveal>

        {product.competitor_comparison.length > 0 && (
          <ScrollReveal>
            <section id="compare" className="fl-section">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end", flexWrap: "wrap", gap: "16px", marginBottom: "24px" }}>
                <div>
                  <div className="fl-kicker">Cost Consolidation</div>
                  <h2 className="fl-h2">Save ~${savingsUsd}/mo vs. fragmented tools</h2>
                </div>
                <div className="fl-mono" style={{ fontSize: "13px", color: "var(--fl-signal)", fontWeight: 700 }}>
                  ${savingsUsd * 12}/yr kept in your pocket
                </div>
              </div>
              <div className="fl-card" style={{ padding: "8px 16px", overflowX: "auto" }}>
                <table className="fl-table">
                  <thead><tr><th>Capability</th><th>Typical Paid Stack</th><th>{product.name}</th></tr></thead>
                  <tbody>
                    {product.competitor_comparison.map((row) => (
                      <tr key={row.capability}>
                        <td style={{ fontWeight: 600 }}>{row.capability}</td>
                        <td style={{ color: "var(--fl-muted)" }}>{row.incumbent}</td>
                        <td style={{ color: "var(--fl-signal)", fontWeight: 700 }}>{row.ours}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          </ScrollReveal>
        )}

        <ScrollReveal>
          <section id="pricing" className="fl-section">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end", flexWrap: "wrap", gap: "16px", marginBottom: "30px" }}>
              <div>
                <div className="fl-kicker">Transparent USD Pricing</div>
                <h2 className="fl-h2">Start free. Upgrade only when it pays for itself.</h2>
              </div>
              <div className="fl-seg">
                <button className={billing === "monthly" ? "active" : ""} onClick={() => setBilling("monthly")}>Monthly</button>
                <button className={billing === "annual" ? "active" : ""} onClick={() => setBilling("annual")}>Annual (-20%)</button>
              </div>
            </div>

            <div className="fl-grid-3">
              {product.tiers.map((tier) => {
                const displayMonthly = tier.price_usd === 0 ? 0 : billing === "annual" ? Math.round(tier.price_usd * 0.8) : tier.price_usd;
                return (
                  <div key={tier.id} className={`fl-pricing-card ${tier.highlighted ? "highlighted" : ""}`}>
                    <div>
                      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "8px" }}>
                        <h3 style={{ fontSize: "19px", fontWeight: 700 }}>{tier.name}</h3>
                        {tier.badge && <span className="fl-mono" style={{ fontSize: "10.5px", fontWeight: 700, color: tier.highlighted ? "var(--fl-signal)" : "var(--fl-muted)" }}>{tier.badge}</span>}
                      </div>
                      <div style={{ display: "flex", alignItems: "baseline", gap: "6px" }}>
                        <span className="fl-price-num fl-mono">${displayMonthly}</span>
                        <span style={{ fontSize: "13px", color: "var(--fl-muted)" }}>{tier.price_usd === 0 ? "USD forever" : "USD / mo"}</span>
                      </div>
                    </div>

                    <ul className="fl-check-list" style={{ flex: 1 }}>
                      {tier.features.map((f, idx) => (
                        <li key={idx}>
                          <Check size={15} style={{ color: "var(--fl-signal)", flexShrink: 0, marginTop: "3px" }} />
                          <span>{f}</span>
                        </li>
                      ))}
                    </ul>

                    <button id={`btn-tier-${tier.id}`} className={`fl-btn ${tier.highlighted ? "fl-btn-primary" : ""}`} onClick={() => setSelectedTier(tier)}>
                      {tier.price_usd === 0 ? "Get Free Key" : `Choose ${tier.name}`}
                    </button>
                  </div>
                );
              })}
            </div>
            <div style={{ marginTop: "18px", display: "flex", alignItems: "center", gap: "8px", fontSize: "13px", color: "var(--fl-muted)" }}>
              <ShieldCheck size={15} /> Instant offline-verifiable Ed25519 keys · Use promo <strong className="fl-mono">LAUNCH25</strong> for 25% off
            </div>
          </section>
        </ScrollReveal>

        {product.faqs.length > 0 && (
          <ScrollReveal>
            <section id="faq" className="fl-section" style={{ maxWidth: "820px" }}>
              <div className="fl-kicker">FAQ</div>
              <h2 className="fl-h2" style={{ marginBottom: "20px" }}>Common questions</h2>
              {product.faqs.map((f, i) => (
                <div key={i} className="fl-faq-item">
                  <button className="fl-faq-btn" onClick={() => setOpenFaq(openFaq === i ? null : i)}>
                    <span>{f.q}</span>
                    <ChevronDown size={17} style={{ transform: openFaq === i ? "rotate(180deg)" : "none", transition: "transform 160ms ease" }} />
                  </button>
                  {openFaq === i && <div className="fl-faq-body">{f.a}</div>}
                </div>
              ))}
            </section>
          </ScrollReveal>
        )}
      </main>

      <footer className="fl-footer">
        <div className="fl-container" style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "12px" }}>
          <span><strong>{product.name}</strong> · Part of the Foundry Software Catalog</span>
          <Link href="/">← Browse all products</Link>
        </div>
      </footer>

      {selectedTier && (
        <CheckoutModal
          open={Boolean(selectedTier)}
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
