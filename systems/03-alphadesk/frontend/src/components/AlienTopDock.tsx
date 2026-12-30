"use client";

import { useEffect, useState } from "react";
import {
  Activity,
  BookOpenCheck,
  Brain,
  CandlestickChart,
  Command,
  FlaskConical,
  Globe2,
  Layers,
  Pin,
  PinOff,
  PlayCircle,
  Plus,
  Radar,
  SlidersHorizontal,
  X,
} from "lucide-react";
import type { AlienTheme, DeskKind, HealthSnapshot } from "@/lib/types";

export interface WorkspaceTab {
  id: string;
  kind: DeskKind;
  title: string;
  symbol?: string;
}

const DESK_CATALOG: { kind: DeskKind; label: string; short: string; shortcut: string; icon: React.ReactNode }[] = [
  { kind: "watchlist", label: "Watchlist & Chart", short: "Chart", shortcut: "Alt+1", icon: <CandlestickChart size={13} /> },
  { kind: "veloflow", label: "VeloFlow & 2D LiqMap", short: "Velo & Liq", shortcut: "Alt+2", icon: <Activity size={13} /> },
  { kind: "backtest", label: "Advanced Backtest Lab", short: "Backtest", shortcut: "Alt+3", icon: <FlaskConical size={13} /> },
  { kind: "builder", label: "System Builder & Vault", short: "Vault", shortcut: "Alt+4", icon: <Layers size={13} /> },
  { kind: "screener", label: "Screener & DerivPulse", short: "Screener", shortcut: "Alt+5", icon: <SlidersHorizontal size={13} /> },
  { kind: "macro", label: "MacroPulse & Trade Estimator", short: "Macro", shortcut: "Alt+6", icon: <Globe2 size={13} /> },
  { kind: "scanner", label: "Trigger Radar & SignalRelay", short: "Radar", shortcut: "Alt+7", icon: <Radar size={13} /> },
  { kind: "journal", label: "Journal, Sync & EdgeStats", short: "Journal", shortcut: "Alt+8", icon: <BookOpenCheck size={13} /> },
  { kind: "consultant", label: "AI Consultant & GPU Ops", short: "AI & GPU", shortcut: "Alt+9", icon: <Brain size={13} /> },
  { kind: "replay", label: "ChartForge Bar Replay", short: "Replay", shortcut: "Alt+0", icon: <PlayCircle size={13} /> },
];

function compactTitle(title: string, max = 26) {
  if (title.length <= max) return title;
  const cut = title.slice(0, max);
  const sp = cut.lastIndexOf(" ");
  return `${sp > 10 ? cut.slice(0, sp) : cut}…`;
}

export function deskIcon(kind: DeskKind) {
  return DESK_CATALOG.find((d) => d.kind === kind)?.icon ?? <CandlestickChart size={13} />;
}

interface AlienTopDockProps {
  tabs: WorkspaceTab[];
  activeTabId: string;
  onSelectTab: (id: string) => void;
  onAddTab: (kind: DeskKind) => void;
  onCloseTab: (id: string) => void;
  theme: AlienTheme;
  onToggleTheme: (t: AlienTheme) => void;
  pinned: boolean;
  onTogglePinned: () => void;
  health: HealthSnapshot | null;
  authEmail?: string | null;
  authFallbackUrl?: string | null;
  onSignIn?: () => void;
  onSignOut?: () => void;
  onOpenModal?: (modal: "glossary" | "tour" | "roadmap") => void;
  colorBlind?: boolean;
  onToggleColorBlind?: () => void;
}

export default function AlienTopDock({
  tabs,
  activeTabId,
  onSelectTab,
  onAddTab,
  onCloseTab,
  theme,
  onToggleTheme,
  pinned,
  onTogglePinned,
  health,
  authEmail,
  authFallbackUrl,
  onSignIn,
  onSignOut,
  onOpenModal,
  colorBlind,
  onToggleColorBlind,
}: AlienTopDockProps) {
  const [hovered, setHovered] = useState(false);
  const [showAddMenu, setShowAddMenu] = useState(false);
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [paletteQuery, setPaletteQuery] = useState("");

  const visible = pinned || hovered || showAddMenu || paletteOpen;

  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setPaletteOpen((v) => !v);
      } else if (e.key === "Escape") {
        setPaletteOpen(false);
        setShowAddMenu(false);
      } else if (e.altKey && e.key >= "0" && e.key <= "9") {
        const idx = e.key === "0" ? 9 : Number(e.key) - 1;
        if (tabs[idx]) {
          e.preventDefault();
          onSelectTab(tabs[idx].id);
        }
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [tabs, onSelectTab]);

  const nextEv = health?.next_macro_event;
  const formatEta = (mins: number) => {
    if (mins < 0) return "LIVE NOW";
    if (mins < 60) return `T-${mins}m`;
    const h = Math.floor(mins / 60);
    const m = mins % 60;
    return `T-${h}h ${m}m`;
  };

  const activeTab = tabs.find((t) => t.id === activeTabId);

  return (
    <>
      {/* Optical Hover Sensor Zone at top of viewport */}
      <div
        className={`dock-sensor-zone ${!pinned ? "auto-hidden" : ""}`}
        onMouseEnter={() => setHovered(true)}
        onMouseLeave={() => {
          setHovered(false);
          setShowAddMenu(false);
        }}
      >
        {/* Ultra-slim metallic filament shown when dock is retracted */}
        {!visible && (
          <div
            id="dock-reveal-filament"
            className="dock-filament-bar"
            onClick={() => setHovered(true)}
            title="Hover or click to reveal AlphaDesk Command Dock"
          >
            <span className="dock-filament-micro mono">
              <span>ALPHADESK // {activeTab?.title || "TERMINAL"}</span>
              <span className="dock-filament-line" />
              <span>HOVER TOP EDGE FOR DOCK · CTRL+K</span>
              {nextEv && (
                <span className="text-bear" title={`${nextEv.country} ${nextEv.title}`}>
                  {nextEv.country} {compactTitle(nextEv.title, 24)} {formatEta(nextEv.minutes_until)}
                </span>
              )}
            </span>
          </div>
        )}

        {/* Sliding Obsidian Glass Horizontal Command Dock */}
        <header id="alien-top-dock" className={`dock-drawer ${visible ? "" : "retracted"}`}>
          <div className="dock-top-row">
            <div className="dock-brand">
              <div className="alien-emblem">AQ</div>
              <div>
                <div className="brand-name">AlphaDesk Quant</div>
                <div className="brand-ver mono">Forge Sys-03 v6 · EyeHawk HUD</div>
              </div>
            </div>

            <div className="telemetry-strip mono">
              <button
                id="btn-open-roadmap-400"
                className="telemetry-chip"
                style={{ cursor: "pointer", borderColor: "rgba(34,211,238,0.4)", color: "var(--cyan)" }}
                onClick={() => onOpenModal?.("roadmap")}
                title="View live 400-Item Next-Gen Roadmap Implementation Ledger"
              >
                v6: <strong>400 Plan</strong>
              </button>
              {nextEv && (
                <span
                  className={`telemetry-chip ${nextEv.impact === "HIGH" ? "red-alert" : ""}`}
                  title={`${nextEv.country} ${nextEv.title}`}
                >
                  <span>{nextEv.impact === "HIGH" ? "RED" : "MACRO"}:</span>
                  <strong>
                    {nextEv.country} {compactTitle(nextEv.title, 24)} ({formatEta(nextEv.minutes_until)})
                  </strong>
                </span>
              )}
              <span className="telemetry-chip">
                <span className={`status-dot ${health ? "online" : "warn"}`} />
                Feed: <strong>{health?.active_exchange?.toUpperCase() || "SYNC"}</strong>
              </span>
              <span className="telemetry-chip">
                Lakehouse: <strong>{health ? `${health.storage.used_mb} MB` : "—"}</strong>
              </span>
              <span className="telemetry-chip">
                ML:{" "}
                <strong className={health?.ml_brain.trained ? "text-bull" : "text-amber"}>
                  {health?.ml_brain.trained ? `AUC ${health.ml_brain.purged_cv_roc_auc?.toFixed(3)}` : "PRIOR"}
                </strong>
              </span>
              <span className="telemetry-chip">
                <Activity size={11} className="text-cyan" />
                GPU:{" "}
                <strong>
                  {health?.meshgpu.gaming_pause_active
                    ? "PAUSED"
                    : health?.meshgpu.local_ollama_online
                    ? "5060Ti 16GB"
                    : "CLOUD"}
                </strong>
              </span>
            </div>

            <div className="dock-controls">
              {authEmail ? (
                <button
                  id="btn-firebase-signout"
                  className="btn btn-sm btn-bull mono"
                  onClick={onSignOut}
                  title={`Cloud synced as ${authEmail} — click to sign out`}
                >
                  SYNC: {authEmail.split("@")[0].slice(0, 10)}
                </button>
              ) : authFallbackUrl ? (
                <a
                  href={authFallbackUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="btn btn-sm btn-amber mono"
                  style={{ textDecoration: "none" }}
                >
                  Open in Browser to Sign In
                </a>
              ) : (
                <button
                  id="btn-firebase-signin"
                  className="btn btn-sm mono"
                  onClick={onSignIn}
                  title="Sign in with Google to sync Watchlist, Profile & Journal to Firestore"
                >
                  Google Sync
                </button>
              )}

              {/* Black/Silver vs Black/Gold Metallic Switch */}
              <div className="seg-group" role="group" aria-label="Metallic Theme Switch">
                <button
                  id="btn-theme-silver"
                  className={`seg-btn ${theme === "obsidian-silver" ? "active" : ""}`}
                  onClick={() => onToggleTheme("obsidian-silver")}
                >
                  SILVER
                </button>
                <button
                  id="btn-theme-gold"
                  className={`seg-btn ${theme === "obsidian-gold" ? "active" : ""}`}
                  onClick={() => onToggleTheme("obsidian-gold")}
                >
                  GOLD
                </button>
              </div>

              <button
                id="btn-cmd-palette"
                className="btn btn-sm mono"
                onClick={() => setPaletteOpen(true)}
                title="Open Command Palette (Ctrl+K)"
              >
                <Command size={11} /> K
              </button>

              <button
                id="btn-toggle-dock-pin"
                className={`btn btn-sm mono ${pinned ? "" : "btn-primary"}`}
                onClick={onTogglePinned}
                title={pinned ? "Switch to Auto-Hide Hover Mode" : "Pin Horizontal Dock"}
              >
                {pinned ? (
                  <>
                    <Pin size={11} /> PINNED
                  </>
                ) : (
                  <>
                    <PinOff size={11} /> AUTO-HIDE
                  </>
                )}
              </button>
            </div>
          </div>

          {/* Horizontal Multi-Tab Switching Rail */}
          <div className="dock-tabs-row">
            <nav className="tab-strip" aria-label="Workspace Tabs">
              {tabs.map((tab) => {
                const isActive = tab.id === activeTabId;
                return (
                  <div
                    key={tab.id}
                    id={`ws-tab-${tab.id}`}
                    className={`ws-tab ${isActive ? "active" : ""}`}
                    onClick={() => onSelectTab(tab.id)}
                    role="tab"
                    aria-selected={isActive}
                  >
                    {deskIcon(tab.kind)}
                    <span>{tab.title}</span>
                    {tabs.length > 1 && (
                      <button
                        className="tab-close"
                        aria-label={`Close ${tab.title}`}
                        onClick={(e) => {
                          e.stopPropagation();
                          onCloseTab(tab.id);
                        }}
                      >
                        <X size={11} />
                      </button>
                    )}
                  </div>
                );
              })}

              {/* Spawn New / Parallel Tab */}
              <div style={{ position: "relative" }}>
                <button
                  id="btn-new-ws-tab"
                  className="btn btn-sm"
                  onClick={() => setShowAddMenu((v) => !v)}
                  title="Open another parallel tab (state preserved independently)"
                >
                  <Plus size={12} /> Tab
                </button>
                {showAddMenu && (
                  <div
                    style={{
                      position: "fixed",
                      marginTop: "6px",
                      background: "var(--bg-surface)",
                      border: "1px solid var(--border-metallic)",
                      borderRadius: "var(--radius-sm)",
                      padding: "4px",
                      minWidth: "220px",
                      boxShadow: "0 16px 36px rgba(0,0,0,0.85)",
                      zIndex: 90,
                      display: "flex",
                      flexDirection: "column",
                      gap: "2px",
                    }}
                  >
                    {DESK_CATALOG.map((d) => (
                      <button
                        key={d.kind}
                        className="ws-tab"
                        style={{ justifyContent: "space-between", width: "100%" }}
                        onClick={() => {
                          onAddTab(d.kind);
                          setShowAddMenu(false);
                        }}
                      >
                        <span style={{ display: "inline-flex", alignItems: "center", gap: "7px" }}>
                          {d.icon} {d.label}
                        </span>
                        <span className="mono text-muted" style={{ fontSize: "10px" }}>+NEW</span>
                      </button>
                    ))}
                  </div>
                )}
              </div>
            </nav>

            <span className="mono text-muted dock-shortcut-hint">
              5060 Ti 16GB READY · ALT+1..9
            </span>
          </div>
        </header>
      </div>

      {/* Ctrl+K Alien Command Palette */}
      {paletteOpen && (
        <div className="cmd-backdrop" onClick={() => setPaletteOpen(false)}>
          <div className="cmd-modal" onClick={(e) => e.stopPropagation()}>
            <div style={{ padding: "10px 14px", borderBottom: "1px solid var(--border-subtle)" }}>
              <input
                autoFocus
                className="input mono"
                placeholder="Jump to desk, spawn parallel tab, or toggle theme (Silver / Gold)..."
                value={paletteQuery}
                onChange={(e) => setPaletteQuery(e.target.value)}
              />
            </div>
            <div style={{ padding: "8px", display: "flex", flexDirection: "column", gap: "4px" }}>
              {DESK_CATALOG.filter((d) => d.label.toLowerCase().includes(paletteQuery.toLowerCase())).map((d) => (
                <button
                  key={d.kind}
                  className="ws-tab"
                  style={{ justifyContent: "space-between", width: "100%", padding: "8px 10px" }}
                  onClick={() => {
                    const existing = tabs.find((t) => t.kind === d.kind);
                    if (existing) onSelectTab(existing.id);
                    else onAddTab(d.kind);
                    setPaletteOpen(false);
                    setPaletteQuery("");
                  }}
                >
                  <span style={{ display: "inline-flex", alignItems: "center", gap: "8px" }}>
                    {d.icon} {d.label}
                  </span>
                  <span className="mono text-muted" style={{ fontSize: "10.5px" }}>{d.shortcut}</span>
                </button>
              ))}
              <div style={{ borderTop: "1px solid var(--border-subtle)", margin: "4px 0", paddingTop: "6px", display: "flex", gap: "6px", flexWrap: "wrap" }}>
                {(["obsidian-silver", "obsidian-gold", "obsidian-emerald", "obsidian-ruby"] as AlienTheme[]).map((t) => (
                  <button
                    key={t}
                    className={`btn btn-sm mono ${theme === t ? "btn-primary" : ""}`}
                    onClick={() => {
                      onToggleTheme(t);
                      setPaletteOpen(false);
                    }}
                  >
                    {t.replace("obsidian-", "").toUpperCase()}
                  </button>
                ))}
                <button
                  className={`btn btn-sm mono ${colorBlind ? "btn-cyan" : ""}`}
                  onClick={() => {
                    onToggleColorBlind?.();
                    setPaletteOpen(false);
                  }}
                >
                  Color-Blind Safe: {colorBlind ? "ON" : "OFF"}
                </button>
                <button
                  className="btn btn-sm"
                  onClick={() => {
                    onTogglePinned();
                    setPaletteOpen(false);
                  }}
                >
                  Dock ({pinned ? "Auto-Hide" : "Pin"})
                </button>
              </div>
              <div style={{ borderTop: "1px solid var(--border-subtle)", marginTop: "4px", paddingTop: "6px", display: "flex", gap: "6px", flexWrap: "wrap" }}>
                <button className="btn btn-sm btn-cyan" onClick={() => { onOpenModal?.("roadmap"); setPaletteOpen(false); }}>
                  400-Item Roadmap Ledger
                </button>
                <button className="btn btn-sm" onClick={() => { onOpenModal?.("glossary"); setPaletteOpen(false); }}>
                  Quant Glossary
                </button>
                <button className="btn btn-sm" onClick={() => { onOpenModal?.("tour"); setPaletteOpen(false); }}>
                  5-Step Quick Tour
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
