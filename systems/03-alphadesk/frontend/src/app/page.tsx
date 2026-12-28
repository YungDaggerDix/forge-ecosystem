"use client";

import { useCallback, useEffect, useState } from "react";
import type { User } from "firebase/auth";
import AlienTopDock, { type WorkspaceTab } from "@/components/AlienTopDock";
import BacktestLabView from "@/components/BacktestLabView";
import ConsultantOpsView from "@/components/ConsultantOpsView";
import JournalView from "@/components/JournalView";
import NewsMacroView from "@/components/NewsMacroView";
import ScannerView from "@/components/ScannerView";
import WatchlistView from "@/components/WatchlistView";
import { apiFetch } from "@/lib/api";
import {
  saveUserProfileCloud,
  signInWithGooglePopup,
  signOutFirebase,
  subscribeAuth,
} from "@/lib/firebase";
import type { AlienTheme, DeskKind, HealthSnapshot } from "@/lib/types";

const INITIAL_TABS: WorkspaceTab[] = [
  { id: "tab-watchlist", kind: "watchlist", title: "Watchlist & Chart" },
  { id: "tab-backtest", kind: "backtest", title: "Backtest Workbench" },
  { id: "tab-macro", kind: "macro", title: "Macro & News Estimator" },
  { id: "tab-scanner", kind: "scanner", title: "Trigger Radar" },
  { id: "tab-journal", kind: "journal", title: "Missed-Trade Journal" },
  { id: "tab-consultant", kind: "consultant", title: "AI Consultant & GPU" },
];

const KIND_LABELS: Record<DeskKind, string> = {
  watchlist: "Watchlist & Chart",
  backtest: "Backtest Workbench",
  macro: "Macro & News Estimator",
  scanner: "Trigger Radar",
  journal: "Missed-Trade Journal",
  consultant: "AI Consultant & GPU",
};

export function AlphaDeskWorkspace({ initialKind = "watchlist" }: { initialKind?: DeskKind }) {
  const [tabs, setTabs] = useState<WorkspaceTab[]>(INITIAL_TABS);
  const [activeTabId, setActiveTabId] = useState<string>(() => {
    const match = INITIAL_TABS.find((t) => t.kind === initialKind);
    return match ? match.id : "tab-watchlist";
  });
  const [selectedSymbol, setSelectedSymbol] = useState("BTCUSDT");
  const [theme, setTheme] = useState<AlienTheme>("obsidian-silver");
  const [dockPinned, setDockPinned] = useState<boolean>(false);
  const [health, setHealth] = useState<HealthSnapshot | null>(null);
  const [incomingAIPrompt, setIncomingAIPrompt] = useState<string | null>(null);
  const [authUser, setAuthUser] = useState<User | null>(null);
  const [authFallbackUrl, setAuthFallbackUrl] = useState<string | null>(null);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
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
      const aiTab = tabs.find((t) => t.kind === "consultant");
      if (aiTab) {
        setActiveTabId(aiTab.id);
      } else {
        const newId = `tab-consultant-${Date.now().toString(36)}`;
        setTabs((prev) => [...prev, { id: newId, kind: "consultant", title: KIND_LABELS.consultant }]);
        setActiveTabId(newId);
      }
    },
    [tabs]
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
              {tab.kind === "backtest" && <BacktestLabView defaultSymbol={selectedSymbol} />}
              {tab.kind === "macro" && (
                <NewsMacroView
                  defaultSymbol={selectedSymbol}
                  onAskAIWithPrompt={handleAskAIWithPrompt}
                  onLoggedManualTrade={loadHealth}
                />
              )}
              {tab.kind === "scanner" && <ScannerView onJournalChanged={loadHealth} />}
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
