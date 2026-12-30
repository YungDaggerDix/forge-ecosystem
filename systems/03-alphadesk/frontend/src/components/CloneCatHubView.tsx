"use client";

import { useCallback, useEffect, useState } from "react";
import { Bot, Clock, Database, Flame, Grid3X3, Radio, RefreshCw, Search, Webhook } from "lucide-react";
import { apiFetch, fmtPct, fmtPrice, fmtUsd } from "@/lib/api";

interface HeatmapTile {
  symbol: string;
  base: string;
  sector: string;
  last_price: number;
  change_24h_pct: number;
  volume_24h_usd: number;
  heat_tier: string;
}

interface KillzoneResp {
  utc_time: string;
  sast_time: string;
  active_killzones: string[];
  next_killzone: string;
  minutes_to_next: number;
  windows: { name: string; utc_window: string; sast_window: string; is_active: boolean; minutes_until: number; bias_note: string }[];
}

export default function CloneCatHubView({ defaultSymbol = "BTCUSDT" }: { defaultSymbol?: string }) {
  const [tool, setTool] = useState<"heatmap" | "killzones" | "defi" | "signal" | "grid" | "sql" | "whale">("heatmap");
  const [heatmap, setHeatmap] = useState<{ tiles: HeatmapTile[]; advancers: number; decliners: number; breadth_pct: number } | null>(null);
  const [killzones, setKillzones] = useState<KillzoneResp | null>(null);
  const [defi, setDefi] = useState<{ source: string; top_chains_tvl: { name: string; symbol: string; tvl_usd: number }[]; upcoming_catalysts: { asset: string; kind: string; cadence: string; impact: string; note: string }[] } | null>(null);
  const [sigText, setSigText] = useState("LONG SOLUSDT Entry 185.5 SL 179.0 TP1 195.0 TP2 210.0");
  const [sigRes, setSigRes] = useState<Record<string, unknown> | null>(null);
  const [gridMode, setGridMode] = useState<"GRID" | "DCA">("GRID");
  const [gridRes, setGridRes] = useState<Record<string, unknown> | null>(null);
  const [sqlQuery, setSqlQuery] = useState("SELECT timestamp, open, high, low, close, volume FROM candles ORDER BY timestamp DESC LIMIT 12");
  const [sqlRes, setSqlRes] = useState<{ columns: string[]; row_count: number; rows: Record<string, unknown>[] } | null>(null);
  const [whaleWallet, setWhaleWallet] = useState("");
  const [whaleRes, setWhaleRes] = useState<Record<string, unknown> | null>(null);
  const [tvStatus, setTvStatus] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const loadBasics = useCallback(async () => {
    setBusy(true);
    setErr(null);
    try {
      const [hm, kz, df] = await Promise.all([
        apiFetch<{ tiles: HeatmapTile[]; advancers: number; decliners: number; breadth_pct: number }>("/api/clonecat/heatmap"),
        apiFetch<KillzoneResp>("/api/clonecat/killzones"),
        apiFetch<{ source: string; top_chains_tvl: { name: string; symbol: string; tvl_usd: number }[]; upcoming_catalysts: { asset: string; kind: string; cadence: string; impact: string; note: string }[] }>("/api/clonecat/defi-catalysts"),
      ]);
      setHeatmap(hm);
      setKillzones(kz);
      setDefi(df);
    } catch (e) {
      setErr(e instanceof Error ? e.message : "CloneCat load failed");
    } finally {
      setBusy(false);
    }
  }, []);

  useEffect(() => {
    loadBasics();
  }, [loadBasics]);

  async function runSignalParse() {
    setErr(null);
    const r = await apiFetch<Record<string, unknown>>("/api/clonecat/parse-signal", {
      method: "POST",
      body: JSON.stringify({ text: sigText, account_equity_usd: 10000, risk_pct: 1.0 }),
    });
    setSigRes(r);
  }

  async function testTvWebhook() {
    setErr(null);
    const r = await apiFetch<{ accepted: boolean; alert_id: string }>("/api/webhooks/tradingview", {
      method: "POST",
      body: JSON.stringify({ ticker: defaultSymbol, action: "BUY", price: 94200, interval: "1h", strategy: "TV Webhook Bridge Test" }),
    });
    setTvStatus(`Accepted TradingView alert #${r.alert_id} into Radar & Journal!`);
  }

  async function runGridSim() {
    setBusy(true);
    setErr(null);
    try {
      const r = await apiFetch<Record<string, unknown>>("/api/clonecat/grid-dca-sim", {
        method: "POST",
        body: JSON.stringify({ symbol: defaultSymbol, timeframe: "1h", days: 45, mode: gridMode, initial_capital: 10000, grids: 10, range_pct: 12 }),
      });
      setGridRes(r);
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Grid sim failed");
    } finally {
      setBusy(false);
    }
  }

  async function runSql() {
    setBusy(true);
    setErr(null);
    try {
      const r = await apiFetch<{ columns: string[]; row_count: number; rows: Record<string, unknown>[] }>("/api/clonecat/sql-explorer", {
        method: "POST",
        body: JSON.stringify({ symbol: defaultSymbol, timeframe: "4h", days: 60, sql: sqlQuery }),
      });
      setSqlRes(r);
    } catch (e) {
      setErr(e instanceof Error ? e.message : "SQL query error");
    } finally {
      setBusy(false);
    }
  }

  async function inspectWhale() {
    setBusy(true);
    setErr(null);
    try {
      const r = await apiFetch<Record<string, unknown>>(`/api/clonecat/hyperliquid-whale?wallet=${encodeURIComponent(whaleWallet.trim())}`);
      setWhaleRes(r);
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Whale lookup error");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="panel" style={{ borderColor: "rgba(168, 85, 247, 0.35)" }}>
      <div className="panel-header" style={{ flexWrap: "wrap", gap: "8px" }}>
        <span className="panel-title" style={{ color: "var(--violet)", display: "inline-flex", alignItems: "center", gap: "7px" }}>
          <Flame size={14} /> CloneCat Subsystems Suite ($0/mo Clean-Room Tools)
        </span>
        <div className="seg-group" style={{ flexWrap: "wrap" }}>
          <button className={`seg-btn ${tool === "heatmap" ? "active" : ""}`} onClick={() => setTool("heatmap")}><Grid3X3 size={11} /> Finviz Map</button>
          <button className={`seg-btn ${tool === "killzones" ? "active" : ""}`} onClick={() => setTool("killzones")}><Clock size={11} /> ICT Killzones</button>
          <button className={`seg-btn ${tool === "defi" ? "active" : ""}`} onClick={() => setTool("defi")}><Radio size={11} /> DeFi &amp; Unlocks</button>
          <button className={`seg-btn ${tool === "signal" ? "active" : ""}`} onClick={() => setTool("signal")}><Webhook size={11} /> Signal &amp; TV Bridge</button>
          <button className={`seg-btn ${tool === "grid" ? "active" : ""}`} onClick={() => setTool("grid")}><Bot size={11} /> Grid / DCA Sim</button>
          <button className={`seg-btn ${tool === "sql" ? "active" : ""}`} onClick={() => setTool("sql")}><Database size={11} /> Dune SQL</button>
          <button className={`seg-btn ${tool === "whale" ? "active" : ""}`} onClick={() => setTool("whale")}><Search size={11} /> HL Whales</button>
        </div>
        <button className="btn btn-sm" onClick={loadBasics} disabled={busy}><RefreshCw size={11} /> Sync</button>
      </div>

      <div className="panel-body" style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
        {err && <div className="alert-banner">{err}</div>}

        {/* 1. Finviz Sector Heatmap (#379) */}
        {tool === "heatmap" && heatmap && (
          <>
            <div style={{ display: "flex", gap: "12px", fontSize: "12px" }} className="mono">
              <span>Breadth: <strong className={heatmap.breadth_pct >= 50 ? "text-bull" : "text-bear"}>{heatmap.breadth_pct}%</strong></span>
              <span className="text-bull">Advancers: {heatmap.advancers}</span>
              <span className="text-bear">Decliners: {heatmap.decliners}</span>
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(128px, 1fr))", gap: "8px" }}>
              {heatmap.tiles.map((t) => {
                const bg =
                  t.heat_tier === "STRONG_BULL"
                    ? "rgba(16, 185, 129, 0.34)"
                    : t.heat_tier === "BULL"
                    ? "rgba(16, 185, 129, 0.16)"
                    : t.heat_tier === "STRONG_BEAR"
                    ? "rgba(244, 63, 94, 0.36)"
                    : t.heat_tier === "BEAR"
                    ? "rgba(244, 63, 94, 0.16)"
                    : "var(--bg-inset)";
                return (
                  <div
                    key={t.symbol}
                    style={{
                      background: bg,
                      border: "1px solid var(--border-subtle)",
                      borderRadius: "5px",
                      padding: "9px",
                      display: "flex",
                      flexDirection: "column",
                      gap: "2px",
                    }}
                    className="mono"
                  >
                    <div style={{ display: "flex", justifyContent: "space-between", fontWeight: 700, fontSize: "12.5px" }}>
                      <span>{t.base}</span>
                      <span className={t.change_24h_pct >= 0 ? "text-bull" : "text-bear"}>{fmtPct(t.change_24h_pct)}</span>
                    </div>
                    <div style={{ fontSize: "11px" }}>{fmtPrice(t.last_price)}</div>
                    <div className="text-muted" style={{ fontSize: "10px" }}>{t.sector} · {fmtUsd(t.volume_24h_usd)}</div>
                  </div>
                );
              })}
            </div>
          </>
        )}

        {/* 2. ICT Session Killzones SAST + UTC (#396) */}
        {tool === "killzones" && killzones && (
          <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
            <div className="kpi-strip">
              <div className="kpi-tile">
                <div className="kpi-label">South Africa Time (SAST)</div>
                <div className="kpi-value mono text-cyan">{killzones.sast_time}</div>
                <div className="kpi-sub mono">{killzones.utc_time}</div>
              </div>
              <div className="kpi-tile">
                <div className="kpi-label">Active Killzone Now</div>
                <div className="kpi-value mono text-bull">{killzones.active_killzones.length > 0 ? killzones.active_killzones.join(" · ") : "Between Windows"}</div>
              </div>
              <div className="kpi-tile">
                <div className="kpi-label">Next ICT Window</div>
                <div className="kpi-value mono text-amber">{killzones.next_killzone}</div>
                <div className="kpi-sub mono">Starts in {Math.floor(killzones.minutes_to_next / 60)}h {killzones.minutes_to_next % 60}m</div>
              </div>
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))", gap: "8px" }}>
              {killzones.windows.map((w) => (
                <div key={w.name} className="hw-card" style={{ borderColor: w.is_active ? "var(--bull)" : undefined }}>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                    <strong style={{ fontSize: "12px" }}>{w.name}</strong>
                    <span className={`badge ${w.is_active ? "bull" : ""}`}>{w.is_active ? "ACTIVE NOW" : w.sast_window}</span>
                  </div>
                  <div className="mono text-cyan" style={{ fontSize: "11px", marginTop: "3px" }}>{w.sast_window} ({w.utc_window})</div>
                  <div className="text-secondary" style={{ fontSize: "11px", marginTop: "4px" }}>{w.bias_note}</div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* 3. DeFiLlama TVL & Token Unlocks (#370, #371, #380) */}
        {tool === "defi" && defi && (
          <div className="split-2col">
            <div className="hw-card">
              <strong style={{ fontSize: "12px", color: "var(--cyan)" }}>Top Chain DeFi TVL ({defi.source})</strong>
              <table className="data-table" style={{ marginTop: "8px" }}>
                <thead><tr><th>Chain</th><th>Token</th><th>TVL (USD)</th></tr></thead>
                <tbody className="mono">
                  {defi.top_chains_tvl.map((c) => (
                    <tr key={c.name}><td>{c.name}</td><td>{c.symbol}</td><td className="text-bull">{fmtUsd(c.tvl_usd)}</td></tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="hw-card">
              <strong style={{ fontSize: "12px", color: "var(--amber)" }}>Token Unlocks &amp; Crypto Event Calendar</strong>
              <div style={{ display: "flex", flexDirection: "column", gap: "7px", marginTop: "8px" }}>
                {defi.upcoming_catalysts.map((c, idx) => (
                  <div key={idx} style={{ padding: "7px", border: "1px solid var(--border-subtle)", borderRadius: "4px", fontSize: "11.5px" }}>
                    <div style={{ display: "flex", justifyContent: "space-between" }} className="mono">
                      <strong>{c.asset} · {c.kind}</strong>
                      <span className={`badge ${c.impact === "HIGH" ? "bear" : "amber"}`}>{c.cadence}</span>
                    </div>
                    <div className="text-secondary" style={{ marginTop: "2px" }}>{c.note}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* 4. Telegram/Discord Signal Parser + TradingView Webhook Bridge (#389, #398) */}
        {tool === "signal" && (
          <div className="split-2col">
            <div className="hw-card" style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
              <strong style={{ fontSize: "12px", color: "var(--cyan)" }}>External Telegram / Discord Signal Parser (Exact 1R Audit)</strong>
              <textarea className="input mono" rows={3} value={sigText} onChange={(e) => setSigText(e.target.value)} />
              <button className="btn btn-primary btn-sm" onClick={runSignalParse}>Parse &amp; Compute Exact-1R Position Size</button>
              {sigRes && (
                <pre className="mono" style={{ fontSize: "11px", background: "var(--bg-inset)", padding: "8px", borderRadius: "4px", overflow: "auto" }}>
                  {JSON.stringify(sigRes, null, 2)}
                </pre>
              )}
            </div>
            <div className="hw-card" style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
              <strong style={{ fontSize: "12px", color: "var(--violet)" }}>TradingView Alert Webhook Bridge → AlphaDesk Radar</strong>
              <p className="text-secondary" style={{ fontSize: "11.5px" }}>
                Point any TradingView alert webhook to <code>POST /api/webhooks/tradingview</code> with JSON payload <code>{"{\"ticker\":\"{{ticker}}\",\"action\":\"BUY\",\"price\":{{close}}}"}</code> to auto-log setups in Radar &amp; Journal.
              </p>
              <button className="btn btn-sm btn-primary" onClick={testTvWebhook}>Send Test TradingView Webhook</button>
              {tvStatus && <div className="text-bull mono" style={{ fontSize: "11.5px" }}>{tvStatus}</div>}
            </div>
          </div>
        )}

        {/* 5. 3Commas-Lite Paper Grid / DCA Simulator (#376) */}
        {tool === "grid" && (
          <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
            <div style={{ display: "flex", gap: "8px", alignItems: "center" }}>
              <div className="seg-group">
                <button className={`seg-btn ${gridMode === "GRID" ? "active" : ""}`} onClick={() => setGridMode("GRID")}>Arithmetic Grid Bot</button>
                <button className={`seg-btn ${gridMode === "DCA" ? "active" : ""}`} onClick={() => setGridMode("DCA")}>Periodic DCA Bot</button>
              </div>
              <button className="btn btn-primary btn-sm" onClick={runGridSim} disabled={busy}>
                Simulate {gridMode} Bot on {defaultSymbol} (45d)
              </button>
            </div>
            {gridRes && (
              <pre className="mono" style={{ fontSize: "11.5px", background: "var(--bg-inset)", padding: "10px", borderRadius: "4px" }}>
                {JSON.stringify(gridRes, null, 2)}
              </pre>
            )}
          </div>
        )}

        {/* 6. Dune-Lite Read-Only Lakehouse SQL Explorer (#387) */}
        {tool === "sql" && (
          <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
            <textarea className="input mono" rows={2} value={sqlQuery} onChange={(e) => setSqlQuery(e.target.value)} />
            <div>
              <button className="btn btn-primary btn-sm" onClick={runSql} disabled={busy}>Run Read-Only SQL on {defaultSymbol} Candles</button>
            </div>
            {sqlRes && (
              <div className="data-table-wrap">
                <table className="data-table mono">
                  <thead><tr>{sqlRes.columns.map((c) => <th key={c}>{c}</th>)}</tr></thead>
                  <tbody>
                    {sqlRes.rows.slice(0, 12).map((row, idx) => (
                      <tr key={idx}>{sqlRes.columns.map((c) => <td key={c}>{String(row[c] ?? "")}</td>)}</tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}

        {/* 7. Hyperliquid Keyless On-Chain Whale Position Tracker (#170, #171, #397) */}
        {tool === "whale" && (
          <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
            <div style={{ display: "flex", gap: "8px" }}>
              <input
                className="input mono"
                placeholder="Paste any public 0x... Hyperliquid whale or trader address"
                value={whaleWallet}
                onChange={(e) => setWhaleWallet(e.target.value)}
              />
              <button className="btn btn-primary btn-sm" onClick={inspectWhale} disabled={busy || whaleWallet.trim().length !== 42}>
                Inspect Open Positions
              </button>
            </div>
            {whaleRes && (
              <pre className="mono" style={{ fontSize: "11px", background: "var(--bg-inset)", padding: "10px", borderRadius: "4px", maxHeight: "240px", overflow: "auto" }}>
                {JSON.stringify(whaleRes, null, 2)}
              </pre>
            )}
          </div>
        )}
      </div>
    </section>
  );
}
