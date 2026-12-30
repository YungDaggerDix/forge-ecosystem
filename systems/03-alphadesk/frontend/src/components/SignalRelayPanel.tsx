"use client";

import { useCallback, useEffect, useState } from "react";
import { KeyRound, Radio, Send } from "lucide-react";
import { apiFetch } from "@/lib/api";

interface RelayStatus {
  free_delay_min: number;
  pro_channels: string[];
  free_channels: string[];
  queued_free: number;
  license_gate: boolean;
  mode: string;
}

export default function SignalRelayPanel() {
  const [status, setStatus] = useState<RelayStatus | null>(null);
  const [preview, setPreview] = useState<{ proText: string; freeText: string } | null>(null);
  const [licenseKey, setLicenseKey] = useState("");
  const [joinRes, setJoinRes] = useState<{ tier: string; delay_min: number; invite_url: string | null; note?: string } | null>(null);
  const [busy, setBusy] = useState(false);

  const loadStatus = useCallback(async () => {
    try {
      const s = await apiFetch<RelayStatus>("/api/signalrelay/status");
      setStatus(s);
    } catch {
      // ignore
    }
  }, []);

  useEffect(() => {
    loadStatus();
  }, [loadStatus]);

  async function handleSampleBroadcast() {
    setBusy(true);
    try {
      const res = await apiFetch<{
        pro: { text: string; channels: string[] };
        free_queued: { text: string; release_at: number };
      }>("/api/signalrelay/broadcast", {
        method: "POST",
        body: JSON.stringify({
          alert: {
            symbol: "BTCUSDT",
            timeframe: "4h",
            direction: "LONG",
            strategy_name: "4H Bidirectional Structure Reversal",
            regime: "TRENDING_UP",
            entry_price: 94250,
            stop_loss: 92800,
            take_profits: [96425, 97875, 100050],
            risk_reward_primary: 2.5,
            backtest_ev_r: 0.34,
            ml_confidence: 0.68,
          },
        }),
      });
      setPreview({ proText: res.pro.text, freeText: res.free_queued.text });
      await loadStatus();
    } finally {
      setBusy(false);
    }
  }

  async function handleVerifyLicense() {
    const res = await apiFetch<{ tier: string; delay_min: number; invite_url: string | null; note?: string }>(
      "/api/signalrelay/join",
      {
        method: "POST",
        body: JSON.stringify({ license_key: licenseKey.trim() || null }),
      }
    );
    setJoinRes(res);
  }

  return (
    <section className="panel">
      <div className="panel-header" style={{ flexWrap: "wrap", gap: "8px" }}>
        <span className="panel-title">
          <Radio size={14} /> SignalRelay Tiered Broadcast (Pro Instant vs Free {status?.free_delay_min ?? 30}m Delayed)
        </span>
        <div style={{ display: "flex", gap: "6px", alignItems: "center" }}>
          <span className="badge cyan mono">{status?.mode || "syncing"}</span>
          <span className="badge mono">Queued Free: {status?.queued_free ?? 0}</span>
          <button id="btn-test-signalrelay" className="btn btn-sm btn-primary" onClick={handleSampleBroadcast} disabled={busy}>
            <Send size={11} /> Preview Pro vs Free Dispatch
          </button>
        </div>
      </div>

      <div className="panel-body" style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
        {preview && (
          <div className="grid-2">
            <div style={{ background: "var(--bg-inset)", padding: "10px 12px", borderRadius: "var(--radius-sm)", border: "1px solid rgba(45,212,155,0.35)" }}>
              <div className="badge bull mono" style={{ marginBottom: "6px" }}>PRO ROOM (0s INSTANT · FULL LEVELS)</div>
              <pre className="mono" style={{ margin: 0, whiteSpace: "pre-wrap", fontSize: "11.5px", lineHeight: 1.45 }}>{preview.proText}</pre>
            </div>
            <div style={{ background: "var(--bg-inset)", padding: "10px 12px", borderRadius: "var(--radius-sm)", border: "1px solid var(--border-subtle)" }}>
              <div className="badge amber mono" style={{ marginBottom: "6px" }}>FREE ROOM (+{status?.free_delay_min ?? 30}m DELAY · REDACTED)</div>
              <pre className="mono" style={{ margin: 0, whiteSpace: "pre-wrap", fontSize: "11.5px", lineHeight: 1.45 }}>{preview.freeText}</pre>
            </div>
          </div>
        )}

        <div style={{ display: "flex", gap: "8px", alignItems: "center", flexWrap: "wrap" }}>
          <KeyRound size={14} className="text-secondary" />
          <input
            aria-label="ForgeLaunch license key"
            className="input mono"
            style={{ flex: 1, minWidth: "220px" }}
            placeholder="Paste ForgeLaunch Ed25519 License Key (FORGE1....) or leave blank for Free tier"
            value={licenseKey}
            onChange={(e) => setLicenseKey(e.target.value)}
          />
          <button id="btn-verify-signal-license" className="btn btn-sm" onClick={handleVerifyLicense}>
            Verify Room Access
          </button>
          {joinRes && (
            <span className={`badge mono ${joinRes.tier === "pro" ? "bull" : "amber"}`}>
              TIER: {joinRes.tier.toUpperCase()} ({joinRes.delay_min}m delay) {joinRes.note ? `· ${joinRes.note}` : ""}
            </span>
          )}
        </div>
      </div>
    </section>
  );
}
