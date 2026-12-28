"use client";

import { useCallback, useEffect, useState } from "react";
import {
  Activity,
  BookOpenCheck,
  Brain,
  CandlestickChart,
  FlaskConical,
  Radar,
} from "lucide-react";
import BacktestLabView from "@/components/BacktestLabView";
import ConsultantOpsView from "@/components/ConsultantOpsView";
import JournalView from "@/components/JournalView";
import ScannerView from "@/components/ScannerView";
import WatchlistView from "@/components/WatchlistView";
import { apiFetch } from "@/lib/api";
import type { HealthSnapshot } from "@/lib/types";

type DeskTab = "watchlist" | "backtest" | "scanner" | "journal" | "consultant";

export default function AlphaDeskTerminalPage() {
  const [activeTab, setActiveTab] = useState<DeskTab>("watchlist");
  const [selectedSymbol, setSelectedSymbol] = useState("BTCUSDT");
  const [health, setHealth] = useState<HealthSnapshot | null>(null);

  const loadHealth = useCallback(async () => {
    try {
      const h = await apiFetch<HealthSnapshot>("/api/health");
      setHealth(h);
    } catch {
      // backend still warming
    }
  }, []);

  useEffect(() => {
    loadHealth();
    const timer = setInterval(loadHealth, 25000);
    return () => clearInterval(timer);
  }, [loadHealth]);

  const navItems: { id: DeskTab; label: string; icon: React.ReactNode }[] = [
    { id: "watchlist", label: "Watchlist & Chart", icon: <CandlestickChart size={15} /> },
    { id: "backtest", label: "Strategy & Backtest Lab", icon: <FlaskConical size={15} /> },
    { id: "scanner", label: "Live Trigger Radar", icon: <Radar size={15} /> },
    { id: "journal", label: "Missed-Trade Journal", icon: <BookOpenCheck size={15} /> },
    { id: "consultant", label: "AI Consultant & GPU Ops", icon: <Brain size={15} /> },
  ];

  return (
    <div className="terminal-shell">
      {/* Top Institutional Telemetry Bar */}
      <header className="topbar">
        <div className="brand-cluster">
          <div className="brand-mark">AQ</div>
          <div>
            <div className="brand-title">AlphaDesk Quant</div>
            <div className="brand-sub">Forge System 03 · Open-Source Local-First</div>
          </div>
        </div>

        <div className="telemetry-strip mono">
          <span className="telemetry-chip">
            <span className={`status-dot ${health ? "online" : "warn"}`} />
            Feed: <strong>{health?.active_exchange?.toUpperCase() || "CONNECTING"}</strong>
          </span>
          <span className="telemetry-chip">
            Lakehouse: <strong>{health ? `${health.storage.used_mb} MB` : "—"}</strong>
          </span>
          <span className="telemetry-chip">
            ML Brain:{" "}
            <strong className={health?.ml_brain.trained ? "text-bull" : "text-amber"}>
              {health?.ml_brain.trained ? `AUC ${health.ml_brain.purged_cv_roc_auc?.toFixed(3)}` : "PRIOR"}
            </strong>
          </span>
          <span className="telemetry-chip">
            <Activity size={12} className="text-cyan" />
            MeshGPU:{" "}
            <strong>
              {health?.meshgpu.gaming_pause_active
                ? "PAUSED"
                : health?.meshgpu.local_ollama_online
                ? "5060Ti 16GB"
                : "CLOUD DEV"}
            </strong>
          </span>
        </div>
      </header>

      {/* Left Navigation Rail */}
      <aside className="sidebar">
        <div>
          <div className="nav-section-label">Trading Desks</div>
          <nav className="nav-list" aria-label="AlphaDesk Navigation">
            {navItems.map((item) => (
              <button
                key={item.id}
                id={`nav-${item.id}`}
                className={`nav-btn ${activeTab === item.id ? "active" : ""}`}
                onClick={() => setActiveTab(item.id)}
              >
                {item.icon}
                <span>{item.label}</span>
              </button>
            ))}
          </nav>
        </div>

        <div className="sidebar-footer">
          <div className="hw-card">
            <div className="hw-card-title">Target Home Rig</div>
            <div className="mono" style={{ fontSize: "11px", lineHeight: 1.55 }}>
              Ryzen 7 9700X · 32GB DDR5
              <br />
              RTX 5060 Ti 16GB GDDR7
              <br />
              Win11 WSL2 · $0/mo OSS
            </div>
          </div>
          <div className="text-muted" style={{ fontSize: "10.5px", padding: "0 4px" }}>
            Research &amp; journaling software only. Live order API execution is disabled.
          </div>
        </div>
      </aside>

      {/* Active Desk Workspace */}
      <main className="workspace">
        {activeTab === "watchlist" && (
          <WatchlistView selectedSymbol={selectedSymbol} onSelectSymbol={setSelectedSymbol} />
        )}
        {activeTab === "backtest" && <BacktestLabView defaultSymbol={selectedSymbol} />}
        {activeTab === "scanner" && <ScannerView onJournalChanged={loadHealth} />}
        {activeTab === "journal" && <JournalView />}
        {activeTab === "consultant" && (
          <ConsultantOpsView
            symbol={selectedSymbol}
            health={health}
            onRefreshHealth={loadHealth}
          />
        )}
      </main>
    </div>
  );
}
