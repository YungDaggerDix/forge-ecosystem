"use client";

import { useCallback, useEffect, useState } from "react";
import { Plus, RefreshCw, Trash2, TrendingDown, TrendingUp } from "lucide-react";
import MarketChart from "@/components/MarketChart";
import { apiFetch, fmtPct, fmtPrice, fmtUsd } from "@/lib/api";
import type { MarketCandlesResponse, Timeframe, WatchlistItem } from "@/lib/types";

const TIMEFRAMES: Timeframe[] = ["5m", "15m", "30m", "1h", "4h", "1d"];

interface WatchlistViewProps {
  selectedSymbol: string;
  onSelectSymbol: (symbol: string) => void;
}

export default function WatchlistView({ selectedSymbol, onSelectSymbol }: WatchlistViewProps) {
  const [items, setItems] = useState<WatchlistItem[]>([]);
  const [timeframe, setTimeframe] = useState<Timeframe>("30m");
  const [htfTimeframe, setHtfTimeframe] = useState<Timeframe>("4h");
  const [chartData, setChartData] = useState<MarketCandlesResponse | null>(null);
  const [showEmas, setShowEmas] = useState(true);
  const [showLevels, setShowLevels] = useState(true);
  const [newSymbol, setNewSymbol] = useState("");
  const [newGroup, setNewGroup] = useState("Core Majors");
  const [loadingChart, setLoadingChart] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadWatchlist = useCallback(async () => {
    try {
      const res = await apiFetch<{ items: WatchlistItem[] }>("/api/watchlist");
      setItems(res.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load watchlist");
    }
  }, []);

  const loadChart = useCallback(async () => {
    setLoadingChart(true);
    setError(null);
    try {
      const data = await apiFetch<MarketCandlesResponse>(
        `/api/market/candles/${encodeURIComponent(selectedSymbol)}?timeframe=${timeframe}&htf_timeframe=${htfTimeframe}&days=30&limit=360`
      );
      setChartData(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load market candles");
    } finally {
      setLoadingChart(false);
    }
  }, [selectedSymbol, timeframe, htfTimeframe]);

  useEffect(() => {
    loadWatchlist();
    const timer = setInterval(loadWatchlist, 15000);
    return () => clearInterval(timer);
  }, [loadWatchlist]);

  useEffect(() => {
    loadChart();
  }, [loadChart]);

  async function handleAddPair(e: React.FormEvent) {
    e.preventDefault();
    const clean = newSymbol.trim().toUpperCase().replace(/[^A-Z0-9]/g, "");
    if (!clean) return;
    const sym = clean.endsWith("USDT") || clean.endsWith("USD") ? clean : `${clean}USDT`;
    await apiFetch("/api/watchlist", {
      method: "POST",
      body: JSON.stringify({ symbol: sym, group_name: newGroup, notes: "Added via Watchlist Desk" }),
    });
    setNewSymbol("");
    await loadWatchlist();
    onSelectSymbol(sym);
  }

  async function handleRemovePair(sym: string, e: React.MouseEvent) {
    e.stopPropagation();
    await apiFetch(`/api/watchlist/${encodeURIComponent(sym)}`, { method: "DELETE" });
    await loadWatchlist();
  }

  const activeItem = items.find((i) => i.symbol === selectedSymbol);
  const lastCandle = chartData?.candles[chartData.candles.length - 1];

  return (
    <>
      <div className="page-header">
        <div>
          <h1>Watchlist &amp; Multi-Timeframe Market Desk</h1>
          <p>
            Customizable live crypto watchlist backed by free public feeds, ZSTD Parquet caching, causal 12/21 EMA ribbons, and confirmed HTF key structure.
          </p>
        </div>
        <button id="btn-refresh-market" className="btn" onClick={() => { loadWatchlist(); loadChart(); }}>
          <RefreshCw size={13} /> Refresh Feeds
        </button>
      </div>

      {error && <div className="alert-banner">{error}</div>}

      <div className="split-market">
        {/* Left: Customizable Watchlist */}
        <section className="panel">
          <div className="panel-header">
            <span className="panel-title">Crypto Watchlist ({items.length})</span>
            <span className="badge mono">{activeItem?.exchange?.toUpperCase() || "AUTO"}</span>
          </div>

          <form
            onSubmit={handleAddPair}
            style={{
              display: "grid",
              gridTemplateColumns: "1fr auto",
              gap: "6px",
              padding: "10px 12px",
              borderBottom: "1px solid var(--border-subtle)",
            }}
          >
            <input
              id="input-add-watchlist"
              className="input mono"
              placeholder="Add pair (e.g. NEARUSDT)"
              value={newSymbol}
              onChange={(e) => setNewSymbol(e.target.value)}
            />
            <button id="btn-add-watchlist" className="btn btn-primary btn-sm" type="submit">
              <Plus size={13} /> Add
            </button>
            <select
              className="select"
              value={newGroup}
              onChange={(e) => setNewGroup(e.target.value)}
              style={{ gridColumn: "1 / -1", fontSize: "11.5px", padding: "5px 8px" }}
            >
              <option value="Core Majors">Core Majors</option>
              <option value="High Momentum">High Momentum</option>
              <option value="DeFi / Infra">DeFi / Infra</option>
              <option value="Custom Watch">Custom Watch</option>
            </select>
          </form>

          <div style={{ maxHeight: "510px", overflowY: "auto" }}>
            {items.map((item) => {
              const chg = item.change_24h_pct ?? 0;
              const isPos = chg >= 0;
              return (
                <div
                  key={item.symbol}
                  id={`watchlist-row-${item.symbol}`}
                  className={`watchlist-item ${item.symbol === selectedSymbol ? "selected" : ""}`}
                  onClick={() => onSelectSymbol(item.symbol)}
                >
                  <div style={{ display: "flex", flexDirection: "column", gap: "2px", minWidth: 0 }}>
                    <div style={{ display: "flex", alignItems: "center", gap: "6px" }}>
                      <strong className="mono" style={{ fontSize: "13px" }}>{item.symbol}</strong>
                      <span className={`badge ${item.trend_bias === "BULLISH" ? "bull" : item.trend_bias === "BEARISH" ? "bear" : ""}`} style={{ fontSize: "10px", padding: "1px 5px" }}>
                        {item.trend_bias}
                      </span>
                    </div>
                    <span className="text-muted" style={{ fontSize: "11px" }}>
                      {item.group_name} · Fund {item.funding_rate_pct !== null ? `${item.funding_rate_pct >= 0 ? "+" : ""}${item.funding_rate_pct.toFixed(4)}%` : "—"}
                    </span>
                  </div>

                  <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                    <div style={{ textAlign: "right" }}>
                      <div className="mono" style={{ fontWeight: 600 }}>{fmtPrice(item.last_price)}</div>
                      <div className={`mono ${isPos ? "text-bull" : "text-bear"}`} style={{ fontSize: "11.5px" }}>
                        {item.change_24h_pct !== null ? fmtPct(item.change_24h_pct) : "—"}
                      </div>
                    </div>
                    {items.length > 1 && (
                      <button
                        className="btn btn-sm"
                        style={{ padding: "4px", border: "none", background: "transparent", color: "var(--text-muted)" }}
                        title={`Remove ${item.symbol}`}
                        onClick={(e) => handleRemovePair(item.symbol, e)}
                      >
                        <Trash2 size={12} />
                      </button>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </section>

        {/* Right: Multi-Timeframe Chart & Causal Telemetry */}
        <section className="panel">
          <div className="panel-header">
            <div style={{ display: "flex", alignItems: "center", gap: "10px", flexWrap: "wrap" }}>
              <span className="mono" style={{ fontSize: "15px", fontWeight: 700 }}>{selectedSymbol}</span>
              <span className="mono" style={{ fontSize: "15px", fontWeight: 600 }}>
                {fmtPrice(activeItem?.last_price ?? lastCandle?.close)}
              </span>
              {chartData && (
                <span className={`badge ${chartData.regime === "TRENDING_UP" ? "bull" : chartData.regime === "TRENDING_DOWN" ? "bear" : chartData.regime === "HIGH_VOL_CHOP" ? "amber" : "cyan"}`}>
                  {chartData.regime}
                </span>
              )}
              {activeItem?.volume_24h_usd && (
                <span className="text-muted mono" style={{ fontSize: "11.5px" }}>
                  24h Vol {fmtUsd(activeItem.volume_24h_usd)}
                </span>
              )}
            </div>

            <div style={{ display: "flex", alignItems: "center", gap: "8px", flexWrap: "wrap" }}>
              <div className="seg-group">
                {TIMEFRAMES.map((tf) => (
                  <button
                    key={tf}
                    id={`tf-btn-${tf}`}
                    className={`seg-btn ${timeframe === tf ? "active" : ""}`}
                    onClick={() => setTimeframe(tf)}
                  >
                    {tf}
                  </button>
                ))}
              </div>
              <select
                aria-label="Higher Timeframe Key Levels"
                className="select mono"
                style={{ width: "auto", padding: "4px 8px", fontSize: "11.5px" }}
                value={htfTimeframe}
                onChange={(e) => setHtfTimeframe(e.target.value as Timeframe)}
              >
                <option value="1h">HTF: 1H Levels</option>
                <option value="4h">HTF: 4H Levels</option>
                <option value="1d">HTF: 1D Levels</option>
              </select>
              <button className={`btn btn-sm ${showEmas ? "btn-bull" : ""}`} onClick={() => setShowEmas((v) => !v)}>
                12/21 EMA
              </button>
              <button className={`btn btn-sm ${showLevels ? "btn-amber" : ""}`} onClick={() => setShowLevels((v) => !v)}>
                HTF Levels
              </button>
            </div>
          </div>

          <div style={{ position: "relative", minHeight: "430px", background: "#0c1117" }}>
            {loadingChart && !chartData ? (
              <div style={{ padding: "48px", textAlign: "center", color: "var(--text-secondary)" }}>
                Syncing Parquet lakehouse &amp; live exchange candles for {selectedSymbol}...
              </div>
            ) : chartData ? (
              <MarketChart
                candles={chartData.candles}
                keyLevels={chartData.key_levels}
                showEmas={showEmas}
                showLevels={showLevels}
                height={430}
              />
            ) : null}
          </div>

          {/* Bottom Strip: EMA Ribbon, Causal HTF Key Levels & Quant ML Probabilities */}
          {chartData && lastCandle && (
            <div
              className="panel-body"
              style={{
                borderTop: "1px solid var(--border-subtle)",
                display: "grid",
                gridTemplateColumns: "repeat(auto-fit, minmax(210px, 1fr))",
                gap: "12px",
              }}
            >
              <div>
                <div className="kpi-label">12 / 21 EMA Stack ({timeframe})</div>
                <div className="mono" style={{ marginTop: "4px", fontSize: "13px" }}>
                  <span className="text-cyan">EMA12 {fmtPrice(lastCandle.ema12)}</span>
                  {" · "}
                  <span style={{ color: "var(--gold)" }}>EMA21 {fmtPrice(lastCandle.ema21)}</span>
                </div>
                <div className="kpi-sub" style={{ marginTop: "2px" }}>
                  {lastCandle.close > lastCandle.ema12 && lastCandle.ema12 > lastCandle.ema21 ? (
                    <span className="text-bull"><TrendingUp size={12} style={{ verticalAlign: "middle" }} /> Bullish continuation alignment</span>
                  ) : lastCandle.close < lastCandle.ema12 && lastCandle.ema12 < lastCandle.ema21 ? (
                    <span className="text-bear"><TrendingDown size={12} style={{ verticalAlign: "middle" }} /> Bearish stack alignment</span>
                  ) : (
                    <span>Neutral / ribbon compression</span>
                  )}
                </div>
              </div>

              <div>
                <div className="kpi-label">Quant ML Setup Probability (Causal)</div>
                <div className="mono" style={{ display: "flex", gap: "12px", marginTop: "4px", fontSize: "13px" }}>
                  <span className="text-bull">LONG {(chartData.ml_long_confidence * 100).toFixed(1)}%</span>
                  <span className="text-bear">SHORT {(chartData.ml_short_confidence * 100).toFixed(1)}%</span>
                </div>
                <div className="meter-track" style={{ marginTop: "6px" }}>
                  <div className="meter-fill bull" style={{ width: `${Math.round(chartData.ml_long_confidence * 100)}%` }} />
                </div>
              </div>

              <div>
                <div className="kpi-label">Confirmed Causal {htfTimeframe.toUpperCase()} Key Levels</div>
                <div style={{ display: "flex", gap: "6px", flexWrap: "wrap", marginTop: "5px" }}>
                  {chartData.key_levels.slice(0, 4).map((lvl, idx) => (
                    <span key={idx} className={`badge mono ${lvl.level_type === "RESISTANCE" ? "bear" : "bull"}`}>
                      {lvl.level_type === "RESISTANCE" ? "R" : "S"} {fmtPrice(lvl.price)}
                    </span>
                  ))}
                  {chartData.key_levels.length === 0 && <span className="text-muted">Computing pivots...</span>}
                </div>
              </div>
            </div>
          )}
        </section>
      </div>
    </>
  );
}
