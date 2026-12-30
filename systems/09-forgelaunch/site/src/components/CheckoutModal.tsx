"use client";

import { useState } from "react";
import { Check, Copy, CreditCard, KeyRound, ShieldCheck, X } from "lucide-react";

interface CheckoutModalProps {
  open: boolean;
  onClose: () => void;
  productSlug: string;
  productName: string;
  tierId: "free" | "pro" | "elite";
  tierName: string;
  monthlyUsd: number;
  billing: "monthly" | "annual";
}

export default function CheckoutModal({
  open,
  onClose,
  productSlug,
  productName,
  tierId,
  tierName,
  monthlyUsd,
  billing,
}: CheckoutModalProps) {
  const [email, setEmail] = useState("you@company.com");
  const [coupon, setCoupon] = useState("");
  const [couponInfo, setCouponInfo] = useState<{ valid: boolean; discount_pct: number; label: string } | null>(null);
  const [provider, setProvider] = useState<"paystack" | "lemonsqueezy">("paystack");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [session, setSession] = useState<{ mode: string; reference?: string; amount_major?: number; authorization_url?: string; setup_hint?: string } | null>(null);
  const [mintedKey, setMintedKey] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  if (!open) return null;

  const baseAmount = billing === "annual" ? Number((monthlyUsd * 12 * 0.8).toFixed(2)) : monthlyUsd;
  const discPct = couponInfo?.valid ? couponInfo.discount_pct : 0;
  const finalAmount = discPct > 0 ? Math.max(1, Number((baseAmount * (1 - discPct / 100)).toFixed(2))) : baseAmount;

  async function applyCoupon() {
    if (!coupon.trim()) return;
    const res = await fetch(`/api/forgelaunch/coupons/check?code=${encodeURIComponent(coupon.trim())}`);
    if (res.ok) setCouponInfo(await res.json());
  }

  async function startCheckout() {
    setBusy(true);
    setError(null);
    try {
      const qs = typeof window !== "undefined" ? new URLSearchParams(window.location.search) : null;
      const refCode = qs?.get("ref") || "";
      let utm: Record<string, string> = {};
      try {
        const saved = typeof window !== "undefined" ? sessionStorage.getItem("foundry_utm") : null;
        if (saved) utm = JSON.parse(saved);
        if (qs) {
          (["utm_source", "utm_medium", "utm_campaign", "utm_content"] as const).forEach((k) => {
            const v = qs.get(k);
            if (v) utm[k] = v;
          });
        }
      } catch {}
      const res = await fetch("/api/forgelaunch/checkout", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          product_slug: productSlug,
          tier_id: tierId,
          email: email.trim(),
          currency: "USD",
          billing,
          provider,
          coupon_code: couponInfo?.valid ? coupon.trim() : "",
          referral_code: refCode,
          utm_source: utm.utm_source || "",
          utm_medium: utm.utm_medium || "",
          utm_campaign: utm.utm_campaign || "",
          utm_content: utm.utm_content || "",
          callback_url: `${window.location.origin}/portal`,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Checkout initialization failed");
      if (data.mode === "instant_free" && data.entitlement?.license_key) {
        setMintedKey(data.entitlement.license_key);
      } else {
        setSession(data);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Checkout failed");
    } finally {
      setBusy(false);
    }
  }

  async function completeSandbox() {
    if (!session?.reference) return;
    setBusy(true);
    setError(null);
    try {
      const res = await fetch("/api/forgelaunch/checkout/sandbox-complete", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ reference: session.reference }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Sandbox verification failed");
      setMintedKey(data.entitlement.license_key);
      let utm: Record<string, string> = {};
      try {
        const saved = sessionStorage.getItem("foundry_utm");
        if (saved) utm = JSON.parse(saved);
      } catch {}
      window.forgePulse?.("license_issued", { product: productSlug, tier: tierId, amount_usd: Number(data.entitlement.amount_usd || 0), ...utm });
    } catch (e) {
      setError(e instanceof Error ? e.message : "Sandbox completion failed");
    } finally {
      setBusy(false);
    }
  }

  async function startTrial() {
    setBusy(true);
    setError(null);
    try {
      const res = await fetch("/api/forgelaunch/trial/mint", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: email.trim(), product_slug: productSlug === "all-access" ? "*" : productSlug }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Trial mint failed");
      setMintedKey(data.entitlement.license_key);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Trial activation failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="fl-modal-backdrop" onClick={onClose}>
      <div className="fl-modal" onClick={(e) => e.stopPropagation()}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "18px" }}>
          <div>
            <div className="fl-kicker" style={{ marginBottom: "2px" }}>USD Checkout</div>
            <h3 style={{ fontSize: "19px", fontWeight: 700, letterSpacing: "-0.02em" }}>
              {productName} — {tierName}
            </h3>
          </div>
          <button className="fl-btn fl-btn-sm" onClick={onClose} aria-label="Close checkout">
            <X size={14} />
          </button>
        </div>

        {error && (
          <div style={{ padding: "10px 12px", borderRadius: "8px", border: "1px solid var(--fl-danger)", color: "var(--fl-danger)", fontSize: "13px", marginBottom: "14px" }}>
            {error}
          </div>
        )}

        {mintedKey ? (
          <div style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
            <div style={{ display: "flex", alignItems: "center", gap: "8px", color: "var(--fl-signal)", fontWeight: 600, fontSize: "14px" }}>
              <ShieldCheck size={18} /> Ed25519 License Key Activated
            </div>
            <p style={{ fontSize: "13px", color: "var(--fl-ink-2)" }}>
              Copy this key and paste it into the product settings or verify it anytime in the Customer Portal using <strong>{email}</strong>.
            </p>
            <div className="fl-card-flat fl-mono" style={{ fontSize: "11.5px", wordBreak: "break-all" }}>
              {mintedKey}
            </div>
            <div style={{ display: "flex", gap: "8px" }}>
              <button
                id="btn-copy-minted-key"
                className="fl-btn fl-btn-primary"
                style={{ flex: 1 }}
                onClick={() => {
                  navigator.clipboard?.writeText(mintedKey);
                  setCopied(true);
                  setTimeout(() => setCopied(false), 1800);
                }}
              >
                {copied ? <><Check size={14} /> Copied</> : <><Copy size={14} /> Copy License Key</>}
              </button>
              <button className="fl-btn" onClick={onClose}>Done</button>
            </div>
          </div>
        ) : session ? (
          <div style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
            <div className="fl-card-flat">
              <div style={{ fontSize: "12px", color: "var(--fl-muted)" }}>Checkout Reference</div>
              <div className="fl-mono" style={{ fontSize: "13px", fontWeight: 600, marginTop: "2px" }}>{session.reference}</div>
              <div style={{ fontSize: "13px", color: "var(--fl-ink-2)", marginTop: "8px" }}>
                Total Due: <strong className="fl-mono">${(session.amount_major ?? finalAmount).toFixed(2)} USD</strong>
              </div>
              {session.setup_hint && (
                <p style={{ fontSize: "12px", color: "var(--fl-muted)", marginTop: "8px" }}>{session.setup_hint}</p>
              )}
            </div>
            {session.mode === "sandbox_simulation" ? (
              <button id="btn-sandbox-complete" className="fl-btn fl-btn-primary" onClick={completeSandbox} disabled={busy}>
                <KeyRound size={14} /> {busy ? "Minting Key..." : "Simulate Payment & Mint FORGE1 Key"}
              </button>
            ) : (
              <a className="fl-btn fl-btn-primary" href={session.authorization_url} target="_blank" rel="noopener noreferrer">
                <CreditCard size={14} /> Continue to Hosted Checkout
              </a>
            )}
          </div>
        ) : (
          <div style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
            <div className="fl-card-flat" style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
              <div>
                <div style={{ fontSize: "13px", fontWeight: 600 }}>{billing === "annual" ? "Annual Plan (20% off)" : "Monthly Subscription"}</div>
                <div style={{ fontSize: "12px", color: "var(--fl-muted)" }}>Instant offline Ed25519 license · Cancel anytime</div>
              </div>
              <div className="fl-mono" style={{ fontSize: "24px", fontWeight: 700 }}>${finalAmount.toFixed(2)}</div>
            </div>

            <div>
              <label style={{ display: "block", fontSize: "12.5px", fontWeight: 600, marginBottom: "5px" }}>Work or Personal Email</label>
              <input id="input-checkout-email" className="fl-input" type="email" value={email} onChange={(e) => setEmail(e.target.value)} />
            </div>

            <div>
              <label style={{ display: "block", fontSize: "12.5px", fontWeight: 600, marginBottom: "5px" }}>Promo Code (optional — try LAUNCH25)</label>
              <div style={{ display: "flex", gap: "8px" }}>
                <input id="input-promo-code" className="fl-input fl-mono" placeholder="LAUNCH25" value={coupon} onChange={(e) => setCoupon(e.target.value.toUpperCase())} />
                <button type="button" className="fl-btn fl-btn-sm" onClick={applyCoupon}>Apply</button>
              </div>
              {couponInfo && (
                <div style={{ fontSize: "12px", marginTop: "4px", color: couponInfo.valid ? "var(--fl-signal)" : "var(--fl-danger)" }}>
                  {couponInfo.valid ? `Applied: ${couponInfo.label} (-${couponInfo.discount_pct}%)` : couponInfo.label}
                </div>
              )}
            </div>

            <div>
              <label style={{ display: "block", fontSize: "12.5px", fontWeight: 600, marginBottom: "5px" }}>Payment Processor (USD)</label>
              <div className="fl-seg" style={{ width: "100%" }}>
                <button type="button" style={{ flex: 1 }} className={provider === "paystack" ? "active" : ""} onClick={() => setProvider("paystack")}>Paystack Card</button>
                <button type="button" style={{ flex: 1 }} className={provider === "lemonsqueezy" ? "active" : ""} onClick={() => setProvider("lemonsqueezy")}>LemonSqueezy</button>
              </div>
            </div>

            <button id="btn-start-checkout" className="fl-btn fl-btn-primary" onClick={startCheckout} disabled={busy || !email.includes("@")}>
              <CreditCard size={14} /> {busy ? "Preparing Checkout..." : monthlyUsd === 0 ? "Generate Free Key" : `Continue — $${finalAmount.toFixed(2)} USD`}
            </button>

            {monthlyUsd > 0 && (
              <button id="btn-mint-7d-trial" type="button" className="fl-btn" onClick={startTrial} disabled={busy || !email.includes("@")}>
                Or Start Free 7-Day Pro Trial (No Card)
              </button>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
