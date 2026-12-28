"use client";

import { useCallback, useEffect, useState } from "react";
import type { User } from "firebase/auth";
import AlienTopDock, { type WorkspaceTab } from "@/components/AlienTopDock";
import BacktestLabView from "@/components/BacktestLabView";
import ConsultantOpsView from "@/components/ConsultantOpsView";
import JournalView from "@/components/JournalView";
import NewsMacroView from "@/components/NewsMacroView";
import ScannerView from "@/components/ScannerView";
import ScreenerView from "@/components/ScreenerView";
import SystemBuilderView from "@/components/SystemBuilderView";
import WatchlistView from "@/components/WatchlistView";
import { apiFetch } from "@/lib/api";
import {
  saveUserProfileCloud,
  signInWithGooglePopup,
  signOutFirebase,
  subscribeAuth,
  syncVaultStrategyCloud,
} from "@/lib/firebase";
import type { AlienTheme, DeskKind, HealthSnapshot, StrategySpec } from "@/lib/types";

const INITIAL_TABS: WorkspaceTab[] = [
  { id: "tab-watchlist", kind: "watchlist", title: "Watchlist & Chart" },
  { id: "tab-backtest", kind: "backtest", title: "Backtest Lab" },
  { id: "tab-builder", kind: "builder", title: "System Vault" },
  { id: "tab-screener", kind: "screener", title: "Screener" },
  { id: "tab-macro", kind: "macro", title: "Macro & News" },
  { id: "tab-scanner", kind: "scanner", title: "Trigger Radar" },
  { id: "tab-journal", kind: "journal", title: "Journal" },
  { id: "tab-consultant", kind: "consultant", title: "AI & 5060Ti" },
];

const KIND_LABELS: Record<DeskKind, string> = {
  watchlist: "Watchlist & Chart",
  backtest: "Backtest Lab",
  builder: "System Vault",
  screener: "Screener",
  macro: "Macro & News",
  scanner: "Trigger Radar",
  journal: "Journal",
  consultant: "AI & 5060Ti",
};

export function AlphaDeskWorkspace({ initialKind = "watchlist" }: { initialKind?: DeskKind }) {
  const [tabs, setTabs] = useState<WorkspaceTab[]>(INITIAL_TABS);
  const [activeTabId, setActiveTabId] = useState<string>(() => {
    const match = INITIAL_TABS.find((t) => t.kind === initialKind);
    return match ? match.id : "tab-watchlist";
  });
  const [selectedSymbol, setSelectedSymbol] = useState("BTCUSDT");
  const [theme, setTheme] = useState<AlienTheme>("obsidian-silver");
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
      if (savedTheme === "obsidian-silver" || savedTheme === "obsidian-gold") setTheme(savedTheme);
      const savedPin = localStorage.getItem("alphadesk_dock_pinned");
      if (savedPin === "true" || savedPin === "false") setDockPinned(savedPin === "true");
    } catch {
      // ignore storage errors
    }
  }, []);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    try {
      localStorage.setItem("alphadesk_theme", theme);
    } catch {
      // ignore
    }
    if (authUser) {
      saveUserProfileCloud(authUser, {
        tradingStyle: "INTRADAY",
        accountEquityUsd: 10000,
        riskPerTradePct: 1.0,
        theme,
      }).catch(() => {});
    }
  }, [theme, authUser]);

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
        theme,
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
      />

      <main className={`alien-workspace ${dockPinned ? "dock-pinned" : ""}`}>
        {tabs.map((tab) => {
          const isActive = tab.id === activeTabId;
          return (
            <div key={tab.id} style={{ display: isActive ? "flex" : "none", flexDirection: "column", gap: "16px" }}>
              {tab.kind === "watchlist" && (
                <WatchlistView selectedSymbol={selectedSymbol} onSelectSymbol={setSelectedSymbol} />
              )}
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
                />
              )}
            </div>
          );
        })}
      </main>
    </div>
  );
}

export default function AlphaDeskTerminalPage() {
  return <AlphaDeskWorkspace initialKind="watchlist" />;
}
