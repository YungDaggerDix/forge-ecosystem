"use client";

import { useCallback, useEffect, useState } from "react";
import {
  Activity,
  BarChart3,
  Bot,
  CheckCircle2,
  Copy,
  CreditCard,
  ExternalLink,
  KeyRound,
  Send,
  ShieldCheck,
  Sparkles,
} from "lucide-react";

interface ProductTier {
  id: "free" | "pro" | "elite";
  name: string;
  price_zar: number;
  price_usd: number;
  billing_period: string;
  badge: string;
  highlighted: boolean;
  features: string[];
}

interface ProductManifest {
  slug: string;
  name: string;
  tagline: string;
  category: string;
  status: string;
  live_url: string;
  local_hardware_target: string;
  highlights: string[];
  tiers: ProductTier[];
  faqs: { q: string; a: string }[];
}

interface GateKeeperStatus {
  primary_provider: string;
  fallback_provider: string;
  license_public_key: string;
  providers: Record<string, { live_configured: boolean }>;
  entitlements_issued: number;
}

interface PulseSummary {
  total_events: number;
  unique_visitors_today: number;
  funnel: { step: string; count: number; conversion_pct: number }[];
  top_paths: { path: string; views: number }[];
  beacon_bytes: number;
  cookieless: boolean;
}

declare global {
  interface Window {
    forgePulse?: (event: string, meta?: Record<string, unknown>) => void;
  }
}

export default function ForgeLaunchStorefront() {
  const [view, setView] = useState<"catalog" | "license" | "pulse">("catalog");
  const [currency, setCurrency] = useState<"ZAR" | "USD">("ZAR");
  const [billing, setBilling] = useState<"monthly" | "annual">("monthly");
  const [provider, setProvider] = useState<"paystack" | "lemonsqueezy">("paystack");

  const [products, setProducts] = useState<ProductManifest[]>([]);
  const [activeSlug, setActiveSlug] = useState<string>("alphadesk");
  const [gatekeeper, setGatekeeper] = useState<GateKeeperStatus | null>(null);
  const [pulse, setPulse] = useState<PulseSummary | null>(null);

  // Live AlphaDesk + MacroPulse preview telemetry
  const [liveTelemetry, setLiveTelemetry] = useState<{
    longPct: number;
    shortPct: number;
    nextEvent: string | null;
  } | null>(null);

  // Checkout Modal
  const [checkoutTier, setCheckoutTier] = useState<ProductTier | null>(null);
  const [email, setEmail] = useState("trader@southafrica.co.za");
  const [checkoutSession, setCheckoutSession] = useState<{
    mode: string;
    reference?: string;
    authorization_url?: string;
    setup_hint?: string;
    entitlement?: { license_key: string; tier_id: string; product_slug: string };
  } | null>(null);
  const [mintedKey, setMintedKey] = useState<string | null>(null);
  const [copiedKey, setCopiedKey] = useState(false);
  const [busy, setBusy] = useState(false);

  // License verification page
  const [verifyInput, setVerifyInput] = useState("");
  const [verifyOut, setVerifyOut] = useState<{ valid: boolean; reason: string; payload?: Record<string, unknown> } | null>(null);

  // ConciergeBot RAG Drawer
  const [botOpen, setBotOpen] = useState(false);
  const [botQuestion, setBotQuestion] = useState("");
  const [botMessages, setBotMessages] = useState<{ role: "user" | "bot"; text: string; meta?: string }[]>([
    {
      role: "bot",
      text: "Welcome to ForgeLaunch! Ask me about ZAR / USD pricing, Paystack Starter Business checkout in South Africa (no CIPC company needed), or running AlphaDesk locally on an RTX 5060 Ti 16GB.",
    },
  ]);

  const loadCatalog = useCallback(async () => {
    const res = await fetch("/api/forgelaunch/catalog");
    if (res.ok) {
      const data = await res.json();
      setProducts(data.products || []);
      setGatekeeper(data.gatekeeper || null);
      if (data.products?.length && !data.products.some((p: ProductManifest) => p.slug === activeSlug)) {
        setActiveSlug(data.products[0].slug);
      }
    }
  }, [activeSlug]);

  const loadPulse = useCallback(async () => {
    const res = await fetch("/api/forgelaunch/pulse/summary");
    if (res.ok) setPulse(await res.json());
  }, []);

  useEffect(() => {
    loadCatalog();
    loadPulse();
    (async () => {
      try {
        const [scr, mac] = await Promise.all([
          fetch("/api/market/screener?timeframe=4h"),
          fetch("/api/macropulse/calendar?impact=HIGH"),
        ]);
        if (scr.ok && mac.ok) {
          const sj = await scr.json();
          const mj = await mac.json();
          const btc = (sj.rows || [])[0];
          const nxt = mj.next_high_impact;
          if (btc) {
            setLiveTelemetry({
              longPct: btc.long_ratio_pct,
              shortPct: btc.short_ratio_pct,
              nextEvent: nxt ? `${nxt.country} ${nxt.title}` : null,
            });
          }
        }
      } catch {
        // optional live widget
      }
    })();
  }, [loadCatalog, loadPulse]);

  const activeProduct = products.find((p) => p.slug === activeSlug) || products[0];

  function displayPrice(tier: ProductTier) {
    const base = currency === "ZAR" ? tier.price_zar : tier.price_usd;
    const sym = currency === "ZAR" ? "R" : "$";
    if (base <= 0) return { label: `${sym}0`, sub: "Free forever · MIT Open-Core" };
    if (billing === "annual") {
      const annualTotal = Math.round(base * 12 * 0.8);
      const effMonthly = Math.round(annualTotal / 12);
      return { label: `${sym}${effMonthly}/mo`, sub: `Billed ${sym}${annualTotal}/yr (save 20%)` };
    }
    return { label: `${sym}${base}/mo`, sub: "Cancel anytime · Instant Ed25519 key" };
  }

  async function startCheckout(tier: ProductTier) {
    setCheckoutTier(tier);
    setCheckoutSession(null);
    setMintedKey(null);
    window.forgePulse?.("pricing_view", { product: activeProduct?.slug, tier: tier.id });
  }

  async function submitCheckout(e: React.FormEvent) {
    e.preventDefault();
    if (!activeProduct || !checkoutTier) return;
    setBusy(true);
    try {
      const res = await fetch("/api/forgelaunch/checkout", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          product_slug: activeProduct.slug,
          tier_id: checkoutTier.id,
          email,
          currency,
          billing,
          provider,
          callback_url: window.location.origin,
        }),
      });
      const data = await res.json();
      setCheckoutSession(data);
      if (data.entitlement?.license_key) {
        setMintedKey(data.entitlement.license_key);
        setVerifyInput(data.entitlement.license_key);
      }
      loadPulse();
    } finally {
      setBusy(false);
    }
  }

  async function completeSandbox() {
    if (!checkoutSession?.reference) return;
    setBusy(true);
    try {
      const res = await fetch("/api/forgelaunch/checkout/sandbox-complete", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ reference: checkoutSession.reference }),
      });
      const data = await res.json();
      if (data.entitlement?.license_key) {
        setMintedKey(data.entitlement.license_key);
        setVerifyInput(data.entitlement.license_key);
      }
      loadCatalog();
      loadPulse();
    } finally {
      setBusy(false);
    }
  }

  async function handleVerifyKey() {
    const res = await fetch("/api/forgelaunch/license/verify", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ license_key: verifyInput.trim() }),
    });
    setVerifyOut(await res.json());
  }

  async function handleAskBot(e: React.FormEvent) {
    e.preventDefault();
    const q = botQuestion.trim();
    if (!q) return;
    setBotMessages((m) => [...m, { role: "user", text: q }]);
    setBotQuestion("");
    const res = await fetch("/api/forgelaunch/concierge/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: q, product_slug: activeProduct?.slug, currency }),
    });
    if (res.ok) {
      const data = await res.json();
      setBotMessages((m) => [
        ...m,
        { role: "bot", text: data.reply, meta: `${data.provider} · ${(data.citations || []).join(", ")}` },
      ]);
    }
  }

  return (
    <>
      <header className="topbar">
        <div className="topbar-inner">
          <div className="brand">
            <div className="emblem mono">FL</div>
            <div>
              <div style={{ fontWeight: 700, fontSize: "14px", letterSpacing: "0.04em" }}>FORGELAUNCH</div>
              <div className="mono" style={{ fontSize: "10px", color: "var(--text-muted)" }}>
                SYS-09 SAAS FACTORY · PAYSTACK ZA + ED25519
              </div>
            </div>
          </div>

          <div className="seg" role="tablist">
            <button id="nav-catalog" className={view === "catalog" ? "active" : ""} onClick={() => setView("catalog")}>
              Products &amp; Pricing
            </button>
            <button id="nav-license" className={view === "license" ? "active" : ""} onClick={() => setView("license")}>
              License Verifier
            </button>
            <button
              id="nav-pulse"
              className={view === "pulse" ? "active" : ""}
              onClick={() => {
                setView("pulse");
                loadPulse();
              }}
            >
              PulseMetrics ({pulse?.total_events ?? 0})
            </button>
          </div>

          <div style={{ display: "flex", gap: "8px", alignItems: "center", flexWrap: "wrap" }}>
            <div className="seg" aria-label="Currency toggle">
              <button id="btn-ccy-zar" className={currency === "ZAR" ? "active" : ""} onClick={() => setCurrency("ZAR")}>
                ZAR (R)
              </button>
              <button id="btn-ccy-usd" className={currency === "USD" ? "active" : ""} onClick={() => setCurrency("USD")}>
                USD ($)
              </button>
            </div>
            <button id="btn-open-concierge" className="btn" onClick={() => setBotOpen((v) => !v)}>
              <Bot size={14} /> Concierge AI
            </button>
            {activeProduct?.live_url && (
              <a href={activeProduct.live_url} target="_blank" rel="noreferrer" className="btn btn-gold">
                Launch Live App <ExternalLink size={13} />
              </a>
            )}
          </div>
        </div>
      </header>

      <main className="shell">
        {view === "catalog" && (
          <>
            <section className="hero">
              <span className="eyebrow mono">
                <Sparkles size={12} /> Local-First Open-Core Ecosystem · ZAR &amp; USD Native
              </span>
              <h1>Institutional Quant &amp; Sovereign Data Systems — Ready to Self-Host or Subscribe.</h1>
              <p>
                Every Forge system runs locally at <strong>$0/mo</strong> on an NVIDIA RTX 5060 Ti 16GB or in the cloud. Upgrade via{" "}
                <strong>Paystack (South Africa Starter Business — ZAR Cards &amp; Instant EFT)</strong> or{" "}
                <strong>LemonSqueezy</strong> for hosted sync, 0-second Pro SignalRelay rooms, and API feeds.
              </p>

              {liveTelemetry && (
                <div
                  className="card mono"
                  style={{
                    padding: "11px 14px",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    gap: "12px",
                    flexWrap: "wrap",
                    fontSize: "12px",
                  }}
                >
                  <span style={{ display: "inline-flex", alignItems: "center", gap: "7px" }}>
                    <Activity size={14} style={{ color: "var(--bull)" }} />
                    <strong>LIVE ALPHADESK 4H BTC CONVICTION:</strong>
                    <span style={{ color: "var(--bull)" }}>LONG {liveTelemetry.longPct.toFixed(1)}%</span>
                    <span>/</span>
                    <span style={{ color: "var(--bear)" }}>SHORT {liveTelemetry.shortPct.toFixed(1)}%</span>
                  </span>
                  {liveTelemetry.nextEvent && (
                    <span className="badge gold">NEXT HIGH-IMPACT MACRO: {liveTelemetry.nextEvent}</span>
                  )}
                </div>
              )}
            </section>

            {/* Product Tabs */}
            <div style={{ display: "flex", gap: "8px", flexWrap: "wrap", marginBottom: "18px" }}>
              {products.map((p) => (
                <button
                  key={p.slug}
                  id={`product-tab-${p.slug}`}
                  className={`btn ${p.slug === activeProduct?.slug ? "btn-gold" : ""}`}
                  onClick={() => setActiveSlug(p.slug)}
                >
                  {p.name}
                </button>
              ))}
            </div>

            {activeProduct && (
              <>
                <section className="card" style={{ marginBottom: "22px" }}>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: "12px", flexWrap: "wrap" }}>
                    <div>
                      <span className="badge bull mono">{activeProduct.status}</span>{" "}
                      <span className="badge mono">{activeProduct.category}</span>
                      <h2 style={{ margin: "8px 0 4px", fontSize: "22px" }}>{activeProduct.name}</h2>
                      <p style={{ margin: 0, color: "var(--text-secondary)" }}>{activeProduct.tagline}</p>
                    </div>
                    <div style={{ display: "flex", gap: "8px", alignItems: "center", flexWrap: "wrap" }}>
                      <div className="seg">
                        <button className={billing === "monthly" ? "active" : ""} onClick={() => setBilling("monthly")}>
                          Monthly
                        </button>
                        <button className={billing === "annual" ? "active" : ""} onClick={() => setBilling("annual")}>
                          Annual (-20%)
                        </button>
                      </div>
                      <div className="seg" title="Switch active checkout gateway adapter">
                        <button className={provider === "paystack" ? "active" : ""} onClick={() => setProvider("paystack")}>
                          Paystack (ZA)
                        </button>
                        <button className={provider === "lemonsqueezy" ? "active" : ""} onClick={() => setProvider("lemonsqueezy")}>
                          LemonSqueezy
                        </button>
                      </div>
                    </div>
                  </div>

                  <ul style={{ margin: "14px 0 0", paddingLeft: "18px", color: "var(--text-secondary)", fontSize: "13.5px" }}>
                    {activeProduct.highlights.map((h, idx) => (
                      <li key={idx}>{h}</li>
                    ))}
                  </ul>
                </section>

                {/* Pricing Tiers */}
                <section className="tiers-grid" style={{ marginBottom: "26px" }}>
                  {activeProduct.tiers.map((tier) => {
                    const pr = displayPrice(tier);
                    return (
                      <div key={tier.id} className={`card ${tier.highlighted ? "highlighted" : ""}`} style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: "16px" }}>
                        <div>
                          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                            <span style={{ fontWeight: 700, fontSize: "16px" }}>{tier.name}</span>
                            {tier.badge && <span className={`badge mono ${tier.highlighted ? "gold" : ""}`}>{tier.badge}</span>}
                          </div>
                          <div className="mono" style={{ fontSize: "32px", fontWeight: 800, margin: "12px 0 2px" }}>
                            {pr.label}
                          </div>
                          <div style={{ fontSize: "12px", color: "var(--text-muted)", marginBottom: "14px" }}>{pr.sub}</div>
                          <ul style={{ listStyle: "none", padding: 0, margin: 0, display: "flex", flexDirection: "column", gap: "8px", fontSize: "13px" }}>
                            {tier.features.map((f, i) => (
                              <li key={i} style={{ display: "flex", gap: "8px", alignItems: "flex-start" }}>
                                <CheckCircle2 size={15} style={{ color: "var(--bull)", flexShrink: 0, marginTop: "2px" }} />
                                <span>{f}</span>
                              </li>
                            ))}
                          </ul>
                        </div>

                        <button
                          id={`btn-checkout-${activeProduct.slug}-${tier.id}`}
                          className={`btn ${tier.highlighted ? "btn-gold" : ""}`}
                          style={{ width: "100%" }}
                          onClick={() => startCheckout(tier)}
                        >
                          <CreditCard size={14} />{" "}
                          {tier.price_zar === 0
                            ? "Claim Free Community License"
                            : `Checkout with ${provider === "paystack" ? "Paystack" : "LemonSqueezy"}`}
                        </button>
                      </div>
                    );
                  })}
                </section>

                {/* FAQs */}
                {activeProduct.faqs.length > 0 && (
                  <section className="card">
                    <h3 style={{ marginTop: 0 }}>Frequently Asked Questions</h3>
                    <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
                      {activeProduct.faqs.map((f, i) => (
                        <div key={i} style={{ borderTop: i > 0 ? "1px solid var(--border-subtle)" : undefined, paddingTop: i > 0 ? "12px" : 0 }}>
                          <div style={{ fontWeight: 600, fontSize: "14px" }}>{f.q}</div>
                          <div style={{ color: "var(--text-secondary)", fontSize: "13px", marginTop: "3px" }}>{f.a}</div>
                        </div>
                      ))}
                    </div>
                  </section>
                )}
              </>
            )}
          </>
        )}

        {view === "license" && (
          <section className="card" style={{ marginTop: "28px", display: "flex", flexDirection: "column", gap: "14px" }}>
            <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
              <KeyRound size={18} style={{ color: "var(--gold)" }} />
              <h2 style={{ margin: 0 }}>GateKeeper Ed25519 Offline License Key Verifier</h2>
            </div>
            <p style={{ margin: 0, color: "var(--text-secondary)", fontSize: "13.5px" }}>
              Every ForgeLaunch entitlement is a signed <code>FORGE1.&lt;payload&gt;.&lt;ed25519_sig&gt;</code> token. Any desktop or cloud instance can verify tier access offline using only GateKeeper&apos;s public key:
            </p>
            {gatekeeper && (
              <div className="mono" style={{ fontSize: "11.5px", padding: "8px 10px", background: "var(--bg-inset)", borderRadius: "6px", wordBreak: "break-all" }}>
                FORGELAUNCH_LICENSE_PUBLIC_KEY={gatekeeper.license_public_key}
              </div>
            )}
            <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
              <input
                aria-label="License key to verify"
                className="input mono"
                style={{ flex: 1, minWidth: "240px" }}
                placeholder="Paste FORGE1.... license key"
                value={verifyInput}
                onChange={(e) => setVerifyInput(e.target.value)}
              />
              <button id="btn-verify-license-page" className="btn btn-gold" onClick={handleVerifyKey}>
                <ShieldCheck size={14} /> Verify Signature
              </button>
            </div>
            {verifyOut && (
              <pre className="mono" style={{ margin: 0, padding: "12px", background: "var(--bg-inset)", borderRadius: "6px", fontSize: "12px", overflowX: "auto" }}>
                {JSON.stringify(verifyOut, null, 2)}
              </pre>
            )}
          </section>
        )}

        {view === "pulse" && pulse && (
          <section className="card" style={{ marginTop: "28px", display: "flex", flexDirection: "column", gap: "16px" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "8px" }}>
              <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                <BarChart3 size={18} style={{ color: "var(--gold)" }} />
                <h2 style={{ margin: 0 }}>PulseMetrics Cookieless Analytics &amp; Conversion Funnel</h2>
              </div>
              <span className="badge bull mono">
                COOKIELESS · BEACON {pulse.beacon_bytes} BYTES (&lt;2 KB)
              </span>
            </div>

            <div className="tiers-grid">
              <div className="card">
                <div style={{ fontSize: "11px", color: "var(--text-muted)" }}>TOTAL RECORDED EVENTS</div>
                <div className="mono" style={{ fontSize: "28px", fontWeight: 800 }}>{pulse.total_events}</div>
              </div>
              <div className="card">
                <div style={{ fontSize: "11px", color: "var(--text-muted)" }}>UNIQUE DAILY HASHED VISITORS</div>
                <div className="mono" style={{ fontSize: "28px", fontWeight: 800 }}>{pulse.unique_visitors_today}</div>
              </div>
              <div className="card">
                <div style={{ fontSize: "11px", color: "var(--text-muted)" }}>ENTITLEMENTS ISSUED</div>
                <div className="mono" style={{ fontSize: "28px", fontWeight: 800, color: "var(--gold)" }}>
                  {gatekeeper?.entitlements_issued ?? 0}
                </div>
              </div>
            </div>

            <div>
              <h3 style={{ margin: "4px 0 10px", fontSize: "14px" }}>4-Stage Monetization Funnel</h3>
              <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
                {pulse.funnel.map((f) => (
                  <div key={f.step} className="mono" style={{ display: "grid", gridTemplateColumns: "160px 1fr 90px", gap: "10px", alignItems: "center", fontSize: "12px" }}>
                    <span>{f.step}</span>
                    <div style={{ height: "10px", background: "var(--bg-inset)", borderRadius: "4px", overflow: "hidden" }}>
                      <div style={{ width: `${Math.min(100, Math.max(4, f.conversion_pct))}%`, height: "100%", background: "var(--gold)" }} />
                    </div>
                    <span style={{ textAlign: "right" }}>{f.count} ({f.conversion_pct}%)</span>
                  </div>
                ))}
              </div>
            </div>
          </section>
        )}

        <footer style={{ marginTop: "42px", paddingTop: "18px", borderTop: "1px solid var(--border-subtle)", fontSize: "12px", color: "var(--text-muted)" }}>
          Forge Ecosystem (MIT Open-Core). Quantitative &amp; educational software only — never financial advice or guaranteed trading returns. Verify current Paystack South Africa Starter Business KYC limits before switching from Test Mode to Live Mode.
        </footer>
      </main>

      {/* Checkout & Sandbox License Minting Modal */}
      {checkoutTier && activeProduct && (
        <div className="modal-backdrop" onClick={() => setCheckoutTier(null)}>
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <strong>
                {activeProduct.name} — {checkoutTier.name}
              </strong>
              <span className="badge gold mono">{provider.toUpperCase()}</span>
            </div>

            <form onSubmit={submitCheckout} style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
              <label style={{ fontSize: "12px", color: "var(--text-secondary)" }}>
                Delivery Email (bound via SHA-256 hash inside your Ed25519 license key)
              </label>
              <input
                type="email"
                required
                className="input mono"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
              <button id="btn-init-checkout" type="submit" className="btn btn-gold" disabled={busy}>
                {busy ? "Initializing..." : `Initialize ${displayPrice(checkoutTier).label} Checkout`}
              </button>
            </form>

            {checkoutSession && checkoutSession.mode === "sandbox_simulation" && !mintedKey && (
              <div style={{ padding: "12px", background: "var(--bg-inset)", borderRadius: "6px", display: "flex", flexDirection: "column", gap: "8px" }}>
                <div className="badge gold mono" style={{ alignSelf: "flex-start" }}>
                  SANDBOX TEST MODE (NO SECRET KEY SET YET)
                </div>
                <div style={{ fontSize: "12.5px", color: "var(--text-secondary)" }}>
                  Reference <code className="mono">{checkoutSession.reference}</code> staged. {checkoutSession.setup_hint}
                </div>
                <button id="btn-complete-sandbox" className="btn btn-bull" onClick={completeSandbox} disabled={busy}>
                  Simulate {provider === "paystack" ? "Paystack charge.success" : "LemonSqueezy order_created"} &amp; Mint Key
                </button>
              </div>
            )}

            {checkoutSession && checkoutSession.authorization_url && checkoutSession.mode !== "sandbox_simulation" && (
              <a href={checkoutSession.authorization_url} className="btn btn-bull">
                Continue to Hosted {provider} Checkout <ExternalLink size={13} />
              </a>
            )}

            {mintedKey && (
              <div style={{ padding: "12px", background: "var(--bull-dim)", border: "1px solid rgba(45,212,155,0.45)", borderRadius: "6px", display: "flex", flexDirection: "column", gap: "8px" }}>
                <div style={{ fontWeight: 700, color: "var(--bull)", fontSize: "13px" }}>
                  Ed25519 License Key Minted! Paste into AlphaDesk SignalRelay to unlock Pro:
                </div>
                <div className="mono" style={{ fontSize: "11px", wordBreak: "break-all", background: "var(--bg-inset)", padding: "8px", borderRadius: "4px" }}>
                  {mintedKey}
                </div>
                <div style={{ display: "flex", gap: "8px" }}>
                  <button
                    id="btn-copy-minted-key"
                    className="btn"
                    onClick={async () => {
                      await navigator.clipboard.writeText(mintedKey);
                      setCopiedKey(true);
                      setTimeout(() => setCopiedKey(false), 1800);
                    }}
                  >
                    <Copy size={13} /> {copiedKey ? "Copied!" : "Copy License Key"}
                  </button>
                  <button
                    className="btn"
                    onClick={() => {
                      setCheckoutTier(null);
                      setView("license");
                    }}
                  >
                    Inspect Payload
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* ConciergeBot RAG Drawer */}
      {botOpen && (
        <aside
          style={{
            position: "fixed",
            right: "18px",
            bottom: "18px",
            width: "min(390px, calc(100vw - 36px))",
            background: "var(--bg-surface)",
            border: "1px solid rgba(226, 184, 87, 0.55)",
            borderRadius: "10px",
            boxShadow: "0 20px 48px rgba(0,0,0,0.8)",
            zIndex: 70,
            display: "flex",
            flexDirection: "column",
            maxHeight: "500px",
          }}
        >
          <div style={{ padding: "11px 14px", borderBottom: "1px solid var(--border-subtle)", display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <strong style={{ fontSize: "13px" }}>ConciergeBot · Manifest RAG</strong>
            <button className="btn" style={{ padding: "3px 8px", fontSize: "11px" }} onClick={() => setBotOpen(false)}>
              Close
            </button>
          </div>
          <div style={{ padding: "12px", overflowY: "auto", display: "flex", flexDirection: "column", gap: "8px", flex: 1 }}>
            {botMessages.map((m, idx) => (
              <div
                key={idx}
                style={{
                  alignSelf: m.role === "user" ? "flex-end" : "flex-start",
                  background: m.role === "user" ? "var(--gold-dim)" : "var(--bg-elevated)",
                  padding: "8px 11px",
                  borderRadius: "7px",
                  fontSize: "12.5px",
                  maxWidth: "88%",
                  whiteSpace: "pre-wrap",
                }}
              >
                {m.text.split(/(\*\*[^*]+\*\*|`[^`]+`)/g).map((tok, ti) => {
                  if (tok.startsWith("**") && tok.endsWith("**")) {
                    return <strong key={ti}>{tok.slice(2, -2)}</strong>;
                  }
                  if (tok.startsWith("`") && tok.endsWith("`")) {
                    return (
                      <code key={ti} className="mono" style={{ background: "var(--bg-inset)", padding: "1px 5px", borderRadius: "4px", color: "var(--gold)" }}>
                        {tok.slice(1, -1)}
                      </code>
                    );
                  }
                  return <span key={ti}>{tok}</span>;
                })}
                {m.meta && <div className="mono" style={{ fontSize: "9.5px", color: "var(--text-muted)", marginTop: "4px" }}>{m.meta}</div>}
              </div>
            ))}
          </div>
          <form onSubmit={handleAskBot} style={{ padding: "10px", borderTop: "1px solid var(--border-subtle)", display: "flex", gap: "6px" }}>
            <input
              aria-label="Ask ConciergeBot"
              className="input"
              placeholder="Ask about ZAR pricing, Paystack, or 5060 Ti..."
              value={botQuestion}
              onChange={(e) => setBotQuestion(e.target.value)}
            />
            <button id="btn-send-concierge" type="submit" className="btn btn-gold">
              <Send size={13} />
            </button>
          </form>
        </aside>
      )}
    </>
  );
}
