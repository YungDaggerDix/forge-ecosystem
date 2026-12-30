"use client";

import { useState } from "react";
import Link from "next/link";
import { ArrowLeft, Copy, KeyRound, PackagePlus, Search, Share2, ShieldCheck, Sparkles } from "lucide-react";

import { FoundryHeader, useFoundryMode } from "@/components/SpiderWebPrimitives";

interface EntitlementRow {
  entitlement_id: string;
  lid: string;
  product_slug: string;
  tier_id: string;
  amount_usd: number;
  license_key: string;
  revoked: boolean;
}

export default function CustomerPortalPage() {
  const [mode, toggleMode] = useFoundryMode();
  const [tab, setTab] = useState<"lookup" | "verify" | "affiliate" | "autoship">("lookup");

  // Email Lookup
  const [email, setEmail] = useState("");
  const [entitlements, setEntitlements] = useState<EntitlementRow[] | null>(null);

  // Offline Verify
  const [keyInput, setKeyInput] = useState("");
  const [verifyRes, setVerifyRes] = useState<{ valid: boolean; reason: string; payload?: Record<string, unknown> } | null>(null);

  // Affiliate
  const [affEmail, setAffEmail] = useState("");
  const [affRes, setAffRes] = useState<{ referral_code: string; share_url: string; reward: string } | null>(null);

  // AutoShipper + LaunchKit
  const [repoPath, setRepoPath] = useState("systems/01-apexaudit");
  const [shipSlug, setShipSlug] = useState("outreachaudit");
  const [shipPrice, setShipPrice] = useState(49);
  const [shipOut, setShipOut] = useState<{ yaml: string; detected_api_routes: number } | null>(null);
  const [launchKit, setLaunchKit] = useState<Record<string, unknown> | null>(null);

  async function lookupOrders(e: React.FormEvent) {
    e.preventDefault();
    const res = await fetch(`/api/forgelaunch/portal/lookup?email=${encodeURIComponent(email.trim())}`);
    if (res.ok) {
      const d = await res.json();
      setEntitlements(d.entitlements || []);
    }
  }

  async function verifyKey(e: React.FormEvent) {
    e.preventDefault();
    const res = await fetch("/api/forgelaunch/license/verify", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ license_key: keyInput.trim() }),
    });
    if (res.ok) setVerifyRes(await res.json());
  }

  async function registerAffiliate(e: React.FormEvent) {
    e.preventDefault();
    const res = await fetch("/api/forgelaunch/referral/create", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email: affEmail.trim() }),
    });
    if (res.ok) setAffRes(await res.json());
  }

  async function previewAutoShip(e: React.FormEvent) {
    e.preventDefault();
    const res = await fetch("/api/forgelaunch/autoship", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ repo_path: repoPath.trim(), slug: shipSlug.trim(), pro_price_usd: shipPrice, write_to_catalog: false }),
    });
    if (res.ok) setShipOut(await res.json());
    const lk = await fetch(`/api/forgelaunch/launchkit/${encodeURIComponent(shipSlug.trim())}`);
    if (lk.ok) setLaunchKit(await lk.json());
  }

  return (
    <div className="fl-shell" data-fl-theme="foundry_dark" data-fl-mode={mode}>
      <FoundryHeader
        brandSlug="foundry"
        brandName="Foundry Portal"
        backToSuite
        mode={mode}
        onToggleMode={toggleMode}
        links={[
          { href: "/", label: "Catalog" },
          { href: "/analytics", label: "Analytics" },
        ]}
        actions={
          <div className="fl-seg">
            <button className={tab === "lookup" ? "active" : ""} onClick={() => setTab("lookup")}>My Licenses</button>
            <button className={tab === "verify" ? "active" : ""} onClick={() => setTab("verify")}>Verify Key</button>
            <button className={tab === "affiliate" ? "active" : ""} onClick={() => setTab("affiliate")}>Affiliates</button>
            <button className={tab === "autoship" ? "active" : ""} onClick={() => setTab("autoship")}>AutoShipper</button>
          </div>
        }
      />

      <main className="fl-container" style={{ paddingTop: "48px", paddingBottom: "72px", maxWidth: "860px" }}>
        {tab === "lookup" && (
          <div className="fl-card">
            <div className="fl-kicker">Self-Serve Customer Portal</div>
            <h1 className="fl-h2">Retrieve your FORGE1 license keys &amp; USD receipts</h1>
            <form onSubmit={lookupOrders} style={{ display: "flex", gap: "10px", marginTop: "20px" }}>
              <input id="input-portal-email" className="fl-input" type="email" required placeholder="you@company.com" value={email} onChange={(e) => setEmail(e.target.value)} />
              <button id="btn-portal-lookup" type="submit" className="fl-btn fl-btn-primary"><Search size={14} /> Lookup</button>
            </form>
            {entitlements && (
              <div style={{ marginTop: "20px", display: "flex", flexDirection: "column", gap: "10px" }}>
                {entitlements.length === 0 ? (
                  <p style={{ color: "var(--fl-muted)", fontSize: "13.5px" }}>No active entitlements found for that email.</p>
                ) : (
                  entitlements.map((ent) => (
                    <div key={ent.entitlement_id} className="fl-card-flat">
                      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                        <strong className="fl-mono">{ent.product_slug === "*" ? "ALL-ACCESS BUNDLE" : ent.product_slug.toUpperCase()} · {ent.tier_id.toUpperCase()}</strong>
                        <span className="fl-mono" style={{ fontSize: "12px", color: ent.revoked ? "var(--fl-danger)" : "var(--fl-signal)", fontWeight: 700 }}>
                          {ent.revoked ? "REVOKED" : `$${ent.amount_usd.toFixed(2)} USD · ACTIVE`}
                        </span>
                      </div>
                      <div className="fl-mono" style={{ fontSize: "11px", wordBreak: "break-all", marginTop: "8px", color: "var(--fl-ink-2)" }}>
                        {ent.license_key}
                      </div>
                      <button className="fl-btn fl-btn-sm" style={{ marginTop: "8px" }} onClick={() => navigator.clipboard?.writeText(ent.license_key)}>
                        <Copy size={12} /> Copy Key
                      </button>
                    </div>
                  ))
                )}
              </div>
            )}
          </div>
        )}

        {tab === "verify" && (
          <div className="fl-card">
            <div className="fl-kicker">Ed25519 Offline Cryptography</div>
            <h1 className="fl-h2">Verify any FORGE1 license key</h1>
            <form onSubmit={verifyKey} style={{ display: "flex", flexDirection: "column", gap: "12px", marginTop: "18px" }}>
              <textarea id="input-verify-key" className="fl-input fl-mono" rows={3} placeholder="FORGE1...." value={keyInput} onChange={(e) => setKeyInput(e.target.value)} />
              <div>
                <button id="btn-verify-key" type="submit" className="fl-btn fl-btn-primary"><KeyRound size={14} /> Verify Signature</button>
              </div>
            </form>
            {verifyRes && (
              <div className="fl-card-flat" style={{ marginTop: "16px" }}>
                <div style={{ display: "flex", alignItems: "center", gap: "8px", fontWeight: 700, color: verifyRes.valid ? "var(--fl-signal)" : "var(--fl-danger)" }}>
                  <ShieldCheck size={16} /> {verifyRes.valid ? "VALID ED25519 LICENSE" : `INVALID (${verifyRes.reason})`}
                </div>
                {verifyRes.payload && (
                  <pre className="fl-mono" style={{ fontSize: "11.5px", marginTop: "10px", overflow: "auto" }}>
                    {JSON.stringify(verifyRes.payload, null, 2)}
                  </pre>
                )}
              </div>
            )}
          </div>
        )}

        {tab === "affiliate" && (
          <div className="fl-card">
            <div className="fl-kicker">PartnerGrid · 20% Recurring USD Commission</div>
            <h1 className="fl-h2">Generate your referral link</h1>
            <form onSubmit={registerAffiliate} style={{ display: "flex", gap: "10px", marginTop: "18px" }}>
              <input className="fl-input" type="email" required placeholder="partner@company.com" value={affEmail} onChange={(e) => setAffEmail(e.target.value)} />
              <button type="submit" className="fl-btn fl-btn-primary" style={{ whiteSpace: "nowrap", flexShrink: 0 }}><Share2 size={14} /> Generate Link</button>
            </form>
            {affRes && (
              <div className="fl-card-flat" style={{ marginTop: "16px" }}>
                <div className="fl-mono" style={{ fontSize: "16px", fontWeight: 700, color: "var(--fl-signal)" }}>{affRes.referral_code}</div>
                <div className="fl-mono" style={{ fontSize: "12.5px", marginTop: "6px" }}>{affRes.share_url}</div>
                <div style={{ fontSize: "13px", color: "var(--fl-ink-2)", marginTop: "6px" }}>{affRes.reward}</div>
              </div>
            )}
          </div>
        )}

        {tab === "autoship" && (
          <div className="fl-card">
            <div className="fl-kicker">AutoShipper (FL.1) &amp; LaunchKit AI (FL.8)</div>
            <h1 className="fl-h2">Package any finished system into a listed SaaS</h1>
            <form onSubmit={previewAutoShip} style={{ display: "grid", gridTemplateColumns: "1fr 1fr 120px auto", gap: "10px", marginTop: "18px" }}>
              <input className="fl-input fl-mono" value={repoPath} onChange={(e) => setRepoPath(e.target.value)} placeholder="systems/01-apexaudit" />
              <input className="fl-input fl-mono" value={shipSlug} onChange={(e) => setShipSlug(e.target.value)} placeholder="apexaudit" />
              <input className="fl-input fl-mono" type="number" value={shipPrice} onChange={(e) => setShipPrice(Number(e.target.value) || 29)} />
              <button type="submit" className="fl-btn fl-btn-primary" style={{ whiteSpace: "nowrap", flexShrink: 0 }}><PackagePlus size={14} /> Scan Repo</button>
            </form>
            {shipOut && (
              <div className="fl-card-flat" style={{ marginTop: "16px" }}>
                <div style={{ fontSize: "12.5px", fontWeight: 700, marginBottom: "8px" }}>
                  Generated Manifest YAML ({shipOut.detected_api_routes} API routes detected)
                </div>
                <pre className="fl-mono" style={{ fontSize: "11px", maxHeight: "240px", overflow: "auto" }}>{shipOut.yaml}</pre>
              </div>
            )}
            {launchKit && (
              <div className="fl-card-flat" style={{ marginTop: "14px" }}>
                <div style={{ fontSize: "12.5px", fontWeight: 700, marginBottom: "8px", display: "inline-flex", alignItems: "center", gap: "6px" }}>
                  <Sparkles size={13} /> LaunchKit AI — Product Hunt, X Thread &amp; 60s Video Script
                </div>
                <pre className="fl-mono" style={{ fontSize: "11px", maxHeight: "240px", overflow: "auto" }}>{JSON.stringify(launchKit, null, 2)}</pre>
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  );
}
