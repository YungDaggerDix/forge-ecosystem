"use client";

import { useState } from "react";
import { CheckCircle2, Link2, ShieldCheck, Upload } from "lucide-react";
import { apiFetch, fmtR } from "@/lib/api";

interface SyncResponse {
  venue: string;
  fetched_fills: number;
  newly_logged_to_journal: number;
  wins: number;
  losses: number;
  net_r: number;
}

export default function ExchangeSyncPanel({ onSynced }: { onSynced?: () => void }) {
  const [venue, setVenue] = useState<"HYPERLIQUID" | "BYBIT" | "BINANCE" | "CSV">("HYPERLIQUID");
  const [walletAddress, setWalletAddress] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [apiSecret, setApiSecret] = useState("");
  const [symbol, setSymbol] = useState("BTCUSDT");
  const [riskUsd, setRiskUsd] = useState(100);
  const [csvText, setCsvText] = useState(
    "id,symbol,direction,entry_price,realized_pnl,fee,time\nfill_101,BTCUSDT,LONG,93150,220.00,3.50,2026-12-28T12:00:00Z\nfill_102,SOLUSDT,SHORT,191.20,-95.00,2.10,2026-12-29T08:30:00Z"
  );
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<SyncResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function runSync(overrideVenue?: string) {
    setBusy(true);
    setError(null);
    setResult(null);
    try {
      const res = await apiFetch<SyncResponse>("/api/exchangesync/import", {
        method: "POST",
        body: JSON.stringify({
          venue: overrideVenue || venue,
          wallet_address: walletAddress,
          api_key: apiKey,
          api_secret: apiSecret,
          symbol,
          csv_text: csvText,
          default_risk_usd: riskUsd,
        }),
      });
      setResult(res);
      onSynced?.();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Exchange trade sync failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="panel">
      <div className="panel-header" style={{ flexWrap: "wrap", gap: "8px" }}>
        <span className="panel-title">
          <Link2 size={14} className="text-cyan" /> ExchangeSync — Automatic Account Trade Tracker &amp; Journal Importer
        </span>
        <div style={{ display: "flex", gap: "6px", alignItems: "center" }}>
          <span className="badge bull mono">
            <ShieldCheck size={11} style={{ marginRight: "4px" }} /> READ-ONLY · NON-CUSTODIAL
          </span>
          <button
            id="btn-exchangesync-demo"
            className="btn btn-sm btn-violet"
            onClick={() => runSync("DEMO_SAMPLE")}
            disabled={busy}
          >
            1-Click Demo Account Sync
          </button>
        </div>
      </div>

      <div className="panel-body" style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
        <div style={{ display: "flex", gap: "6px", flexWrap: "wrap", alignItems: "center" }}>
          <div className="seg-group">
            {(["HYPERLIQUID", "BYBIT", "BINANCE", "CSV"] as const).map((v) => (
              <button key={v} className={`seg-btn mono ${venue === v ? "active" : ""}`} onClick={() => setVenue(v)}>
                {v === "HYPERLIQUID" ? "Hyperliquid (Keyless 0x)" : v === "CSV" ? "Exchange CSV Import" : `${v} Read-Only API`}
              </button>
            ))}
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: "6px", marginLeft: "auto" }}>
            <span className="field-label">1R Risk Basis ($):</span>
            <input
              type="number"
              className="input mono"
              style={{ width: "90px" }}
              value={riskUsd}
              onChange={(e) => setRiskUsd(Number(e.target.value) || 100)}
            />
          </div>
        </div>

        {error && <div className="alert-banner">{error}</div>}

        {venue === "HYPERLIQUID" && (
          <div style={{ display: "flex", gap: "8px", flexWrap: "wrap", alignItems: "end" }}>
            <div className="field-group" style={{ flex: 1, minWidth: "260px" }}>
              <label className="field-label">Public Hyperliquid Wallet Address (0x... — Zero API Secret Required!)</label>
              <input
                className="input mono"
                placeholder="0x..."
                value={walletAddress}
                onChange={(e) => setWalletAddress(e.target.value)}
              />
            </div>
            <button className="btn btn-cyan" onClick={() => runSync()} disabled={busy || !walletAddress.trim()}>
              Sync Hyperliquid Fills
            </button>
          </div>
        )}

        {(venue === "BYBIT" || venue === "BINANCE") && (
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: "8px", alignItems: "end" }}>
            <div className="field-group">
              <label className="field-label">{venue} Read-Only API Key</label>
              <input className="input mono" value={apiKey} onChange={(e) => setApiKey(e.target.value)} placeholder="Read-only key" />
            </div>
            <div className="field-group">
              <label className="field-label">{venue} Read-Only Secret (Transient In-Memory)</label>
              <input
                type="password"
                className="input mono"
                value={apiSecret}
                onChange={(e) => setApiSecret(e.target.value)}
                placeholder="Never written to disk"
              />
            </div>
            {venue === "BINANCE" && (
              <div className="field-group">
                <label className="field-label">Futures Pair</label>
                <input className="input mono" value={symbol} onChange={(e) => setSymbol(e.target.value.toUpperCase())} />
              </div>
            )}
            <button className="btn btn-cyan" onClick={() => runSync()} disabled={busy || !apiKey.trim() || !apiSecret.trim()}>
              Pull Closed Trades
            </button>
          </div>
        )}

        {venue === "CSV" && (
          <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
            <label className="field-label">Paste Exported Trade CSV (Binance / Bybit / OKX / Bitget)</label>
            <textarea className="textarea mono" rows={4} value={csvText} onChange={(e) => setCsvText(e.target.value)} />
            <button id="btn-import-csv-fills" className="btn btn-cyan" style={{ alignSelf: "flex-start" }} onClick={() => runSync()} disabled={busy}>
              <Upload size={13} /> Import CSV Fills into Journal &amp; EdgeStats
            </button>
          </div>
        )}

        {result && (
          <div
            style={{
              padding: "10px 12px",
              borderRadius: "var(--radius-md)",
              background: "var(--bull-dim)",
              border: "1px solid rgba(16,185,129,0.4)",
            }}
            className="mono"
          >
            <CheckCircle2 size={14} className="text-bull" style={{ verticalAlign: "middle", marginRight: "6px" }} />
            Synced <strong>{result.fetched_fills}</strong> closed fill(s) from <strong>{result.venue}</strong> ({result.newly_logged_to_journal} newly added):{" "}
            <span className="text-bull">{result.wins}W</span> / <span className="text-bear">{result.losses}L</span> · Net{" "}
            <strong className={result.net_r >= 0 ? "text-bull" : "text-bear"}>{fmtR(result.net_r)}</strong>. Open <strong>Shadow Journal</strong> or <strong>EdgeStats</strong> to view updated analytics!
          </div>
        )}
      </div>
    </section>
  );
}
