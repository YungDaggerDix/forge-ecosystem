"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import type { User } from "firebase/auth";
import AlienTopDock, { type WorkspaceTab } from "@/components/AlienTopDock";
import BacktestLabView from "@/components/BacktestLabView";
import ChartForgeView from "@/components/ChartForgeView";
import ConsultantOpsView from "@/components/ConsultantOpsView";
import EyeHawkHUD from "@/components/EyeHawkHUD";
import JournalView from "@/components/JournalView";
import NewsMacroView from "@/components/NewsMacroView";
import ScannerView from "@/components/ScannerView";
import ScreenerView from "@/components/ScreenerView";
import SystemBuilderView from "@/components/SystemBuilderView";
import VeloFlowAndLiqMapView from "@/components/VeloFlowAndLiqMapView";
import WatchlistView from "@/components/WatchlistView";
import WorkspaceModals from "@/components/WorkspaceModals";
import { apiFetch } from "@/lib/api";
import {
  saveUserProfileCloud,
  signInWithGooglePopup,
  signOutFirebase,
  subscribeAuth,
  syncVaultStrategyCloud,
} from "@/lib/firebase";
import type { AlienTheme, DeskKind, EyeHawkScreenContext, HealthSnapshot, ScreenerRow, StrategySpec } from "@/lib/types";

const INITIAL_TABS: WorkspaceTab[] = [
  { id: "tab-watchlist", kind: "watchlist", title: "Chart" },
  { id: "tab-veloflow", kind: "veloflow", title: "Velo & Liq" },
  { id: "tab-backtest", kind: "backtest", title: "Backtest" },
  { id: "tab-builder", kind: "builder", title: "Vault" },
  { id: "tab-screener", kind: "screener", title: "Screener" },
  { id: "tab-macro", kind: "macro", title: "Macro" },
  { id: "tab-scanner", kind: "scanner", title: "Radar" },
  { id: "tab-journal", kind: "journal", title: "Journal" },
  { id: "tab-consultant", kind: "consultant", title: "AI & GPU" },
  { id: "tab-replay", kind: "replay", title: "Replay" },
];

const KIND_LABELS: Record<DeskKind, string> = {
  watchlist: "Chart",
  veloflow: "Velo & Liq",
  replay: "Replay",
  backtest: "Backtest",
  builder: "Vault",
  screener: "Screener",
  macro: "Macro",
  scanner: "Radar",
  journal: "Journal",
  consultant: "AI & GPU",
};

export function AlphaDeskWorkspace({ initialKind = "watchlist" }: { initialKind?: DeskKind }) {
  const [tabs, setTabs] = useState<WorkspaceTab[]>(INITIAL_TABS);
  const [activeTabId, setActiveTabId] = useState<string>(() => {
    const match = INITIAL_TABS.find((t) => t.kind === initialKind);
    return match ? match.id : "tab-watchlist";
  });
  const [selectedSymbol, setSelectedSymbol] = useState("BTCUSDT");
  const [focusedScreenerRow, setFocusedScreenerRow] = useState<ScreenerRow | null>(null);
  const [theme, setTheme] = useState<AlienTheme>("obsidian-silver");
  const [colorBlind, setColorBlind] = useState<boolean>(false);
  const [activeModal, setActiveModal] = useState<"glossary" | "tour" | "roadmap" | null>(null);
  const [dockPinned, setDockPinned] = useState<boolean>(true);
  const [health, setHealth] = useState<HealthSnapshot | null>(null);
  const [incomingAIPrompt, setIncomingAIPrompt] = useState<string | null>(null);
  const [incomingBacktestSpec, setIncomingBacktestSpec] = useState<StrategySpec | null>(null);
  const [vaultRevision, setVaultRevision] = useState<number>(0);
  const [authUser, setAuthUser] = useState<User | null>(null);
  const [authFallbackUrl, setAuthFallbackUrl] = useState<string | null>(null);

  useEffect(() => {
    try {
      const savedTheme = localStorage.getItem("alphadesk_theme") as AlienTheme | null;
      if (savedTheme === "obsidian-silver" || savedTheme === "obsidian-gold" || savedTheme === "obsidian-emerald" || savedTheme === "obsidian-ruby") setTheme(savedTheme);
      const savedPin = localStorage.getItem("alphadesk_dock_pinned");
      if (savedPin === "true" || savedPin === "false") setDockPinned(savedPin === "true");
      const savedCb = localStorage.getItem("alphadesk_colorblind");
      if (savedCb === "true") setColorBlind(true);
    } catch {
      // ignore storage errors
    }
  }, []);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    document.documentElement.setAttribute("data-colorblind", String(colorBlind));
    try {
      localStorage.setItem("alphadesk_theme", theme);
      localStorage.setItem("alphadesk_colorblind", String(colorBlind));
    } catch {
      // ignore
    }
    if (authUser) {
      saveUserProfileCloud(authUser, {
        tradingStyle: "INTRADAY",
        accountEquityUsd: 10000,
        riskPerTradePct: 1.0,
        theme: theme === "obsidian-gold" ? "obsidian-gold" : "obsidian-silver",
      }).catch(() => {});
    }
  }, [theme, colorBlind, authUser]);

  useEffect(() => {
    try {
      localStorage.setItem("alphadesk_dock_pinned", String(dockPinned));
    } catch {
      // ignore
    }
  }, [dockPinned]);

  useEffect(() => {
    const unsub = subscribeAuth((user) => {
      setAuthUser(user);
      if (user) setAuthFallbackUrl(null);
    });
    return () => unsub();
  }, []);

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

  const handleSignIn = useCallback(async () => {
    const res = await signInWithGooglePopup();
    if (res.user) {
      setAuthUser(res.user);
      setAuthFallbackUrl(null);
      saveUserProfileCloud(res.user, {
        tradingStyle: "INTRADAY",
        accountEquityUsd: 10000,
        riskPerTradePct: 1.0,
        theme: theme === "obsidian-gold" ? "obsidian-gold" : "obsidian-silver",
      }).catch(() => {});
    } else if (res.fallbackUrl) {
      setAuthFallbackUrl(res.fallbackUrl);
    }
  }, [theme]);

  const handleSignOut = useCallback(async () => {
    await signOutFirebase();
    setAuthUser(null);
  }, []);

  const focusOrOpenDesk = useCallback(
    (kind: DeskKind) => {
      const existing = tabs.find((t) => t.kind === kind);
      if (existing) {
        setActiveTabId(existing.id);
      } else {
        const newId = `tab-${kind}-${Date.now().toString(36)}`;
        setTabs((prev) => [...prev, { id: newId, kind, title: KIND_LABELS[kind] }]);
        setActiveTabId(newId);
      }
    },
    [tabs]
  );

  const handleAddTab = useCallback(
    (kind: DeskKind) => {
      const count = tabs.filter((t) => t.kind === kind).length + 1;
      const newId = `tab-${kind}-${Date.now().toString(36)}`;
      const title = count > 1 ? `${KIND_LABELS[kind]} #${count}` : KIND_LABELS[kind];
      setTabs((prev) => [...prev, { id: newId, kind, title }]);
      setActiveTabId(newId);
    },
    [tabs]
  );

  const handleCloseTab = useCallback(
    (id: string) => {
      setTabs((prev) => {
        if (prev.length <= 1) return prev;
        const idx = prev.findIndex((t) => t.id === id);
        const next = prev.filter((t) => t.id !== id);
        if (id === activeTabId) {
          const fallback = next[Math.max(0, idx - 1)] || next[0];
          setActiveTabId(fallback.id);
        }
        return next;
      });
    },
    [activeTabId]
  );

  const handleAskAIWithPrompt = useCallback(
    (prompt: string) => {
      setIncomingAIPrompt(prompt);
      focusOrOpenDesk("consultant");
    },
    [focusOrOpenDesk]
  );

  const handleSendToBacktest = useCallback(
    (spec: StrategySpec) => {
      if (spec.symbols?.[0]) setSelectedSymbol(spec.symbols[0]);
      setIncomingBacktestSpec(spec);
      focusOrOpenDesk("backtest");
    },
    [focusOrOpenDesk]
  );

  const handlePromotedToVault = useCallback(
    (spec?: StrategySpec) => {
      setVaultRevision((v) => v + 1);
      if (authUser && spec) {
        syncVaultStrategyCloud(authUser, spec).catch(() => {});
      }
    },
    [authUser]
  );

  const activeTabObj = useMemo(() => tabs.find((t) => t.id === activeTabId) || tabs[0], [tabs, activeTabId]);

  const eyehawkContext: EyeHawkScreenContext = useMemo(() => {
    const isScreener = activeTabObj?.kind === "screener";
    const row = isScreener ? focusedScreenerRow : null;
    return {
      active_tab: activeTabObj?.title || "Chart",
      selected_symbol: row?.symbol || selectedSymbol,
      timeframe: row?.timeframe || "1h",
      focus_rsi: row ? row.rsi14 : null,
      focus_choch: row ? row.recent_choch : null,
      summary: row
        ? `Screener focus: ${row.symbol} (${row.timeframe}) RSI=${row.rsi14}, CHoCH=${row.recent_choch}, Sweep=${row.recent_sweep}, Regime=${row.regime}, LongRatio=${row.long_ratio_pct}%`
        : `Active desk: ${activeTabObj?.title || "Chart"} on ${selectedSymbol}`,
    };
  }, [activeTabObj, focusedScreenerRow, selectedSymbol]);

  return (
    <div className="alien-shell">
      <AlienTopDock
        tabs={tabs}
        activeTabId={activeTabId}
        onSelectTab={setActiveTabId}
        onAddTab={handleAddTab}
        onCloseTab={handleCloseTab}
        theme={theme}
        onToggleTheme={setTheme}
        pinned={dockPinned}
        onTogglePinned={() => setDockPinned((v) => !v)}
        health={health}
        authEmail={authUser?.email || null}
        authFallbackUrl={authFallbackUrl}
        onSignIn={handleSignIn}
        onSignOut={handleSignOut}
        onOpenModal={setActiveModal}
        colorBlind={colorBlind}
        onToggleColorBlind={() => setColorBlind((v) => !v)}
      />

      <main className={`alien-workspace ${dockPinned ? "dock-pinned" : ""}`}>
        {tabs.map((tab) => {
          const isActive = tab.id === activeTabId;
          return (
            <div key={tab.id} style={{ display: isActive ? "flex" : "none", flexDirection: "column", gap: "16px" }}>
              {tab.kind === "watchlist" && (
                <WatchlistView selectedSymbol={selectedSymbol} onSelectSymbol={setSelectedSymbol} />
              )}
              {tab.kind === "veloflow" && (
                <VeloFlowAndLiqMapView defaultSymbol={selectedSymbol} onAskEyeHawk={handleAskAIWithPrompt} />
              )}
              {tab.kind === "replay" && <ChartForgeView defaultSymbol={selectedSymbol} />}
              {tab.kind === "backtest" && (
                <BacktestLabView
                  defaultSymbol={selectedSymbol}
                  incomingSpec={incomingBacktestSpec}
                  onClearIncomingSpec={() => setIncomingBacktestSpec(null)}
                  onPromotedToVault={handlePromotedToVault}
                />
              )}
              {tab.kind === "builder" && (
                <SystemBuilderView
                  onSendToBacktest={handleSendToBacktest}
                  onOpenRadar={() => focusOrOpenDesk("scanner")}
                  onVaultChanged={handlePromotedToVault}
                  vaultRevision={vaultRevision}
                />
              )}
              {tab.kind === "screener" && (
                <ScreenerView
                  onFocusRow={setFocusedScreenerRow}
                  onOpenChart={(sym) => {
                    setSelectedSymbol(sym);
                    focusOrOpenDesk("watchlist");
                  }}
                  onBacktestSymbol={(sym) => {
                    setSelectedSymbol(sym);
                    focusOrOpenDesk("backtest");
                  }}
                />
              )}
              {tab.kind === "macro" && (
                <NewsMacroView
                  defaultSymbol={selectedSymbol}
                  onAskAIWithPrompt={handleAskAIWithPrompt}
                  onLoggedManualTrade={loadHealth}
                />
              )}
              {tab.kind === "scanner" && (
                <ScannerView onJournalChanged={loadHealth} vaultRevision={vaultRevision} />
              )}
              {tab.kind === "journal" && <JournalView />}
              {tab.kind === "consultant" && (
                <ConsultantOpsView
                  symbol={selectedSymbol}
                  health={health}
                  onRefreshHealth={loadHealth}
                  incomingPrompt={incomingAIPrompt}
                  onClearIncomingPrompt={() => setIncomingAIPrompt(null)}
                  onLoadRecommendedStrategy={handleSendToBacktest}
                />
              )}
            </div>
          );
        })}
      </main>

      <EyeHawkHUD screenContext={eyehawkContext} onLoadRecommendedStrategy={handleSendToBacktest} />
      <WorkspaceModals activeModal={activeModal} onClose={() => setActiveModal(null)} />
    </div>
  );
}

export default function AlphaDeskTerminalPage() {
  return <AlphaDeskWorkspace initialKind="watchlist" />;
}
