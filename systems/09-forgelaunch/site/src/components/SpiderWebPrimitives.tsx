"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { Menu, Moon, Sun, X } from "lucide-react";

/** Custom geometric 64x64 Atelier SVG marks — zero two-letter text boxes. */
export function BrandLogo({ slug = "foundry", size = 30 }: { slug?: string; size?: number }) {
  const key = slug.toLowerCase();
  if (key === "alphadesk") {
    return (
      <svg viewBox="0 0 64 64" width={size} height={size} fill="none" aria-label="AlphaDesk logo" style={{ flexShrink: 0 }}>
        <rect width="64" height="64" rx="14" fill="#0f141b" stroke="rgba(255,255,255,0.12)" strokeWidth="1.5" />
        <path d="M19 46V26" stroke="#f1f5f9" strokeWidth="2.5" strokeLinecap="round" />
        <rect x="14.5" y="31" width="9" height="10" rx="2" fill="#f43f5e" />
        <path d="M32 48V18" stroke="#f1f5f9" strokeWidth="2.5" strokeLinecap="round" />
        <rect x="27.5" y="23" width="9" height="16" rx="2" fill="#10b981" />
        <path d="M45 42V15" stroke="#10b981" strokeWidth="2.5" strokeLinecap="round" />
        <path d="M45 14l7 11H38l7-11z" fill="#10b981" />
      </svg>
    );
  }
  if (key === "outreachaudit" || key === "apexaudit") {
    return (
      <svg viewBox="0 0 64 64" width={size} height={size} fill="none" aria-label="OutreachAudit logo" style={{ flexShrink: 0 }}>
        <rect width="64" height="64" rx="14" fill="#121722" stroke="rgba(255,255,255,0.12)" strokeWidth="1.5" />
        <path d="M32 13a19 19 0 0 0-16.5 9.6" stroke="#f59e0b" strokeWidth="3.5" strokeLinecap="round" strokeDasharray="4 4" />
        <path d="M13 32a19 19 0 0 0 19 19" stroke="#f43f5e" strokeWidth="3.5" strokeLinecap="round" strokeDasharray="5 5" />
        <path d="M32 13a19 19 0 0 1 0 38" stroke="#10b981" strokeWidth="4" strokeLinecap="round" />
        <path d="M32 21l11 11-11 11V21z" fill="#10b981" />
        <circle cx="26" cy="32" r="4" fill="#f1f5f9" />
      </svg>
    );
  }
  if (key === "macropulse") {
    return (
      <svg viewBox="0 0 64 64" width={size} height={size} fill="none" aria-label="MacroPulse logo" style={{ flexShrink: 0 }}>
        <rect width="64" height="64" rx="14" fill="#101a2d" stroke="rgba(234,179,8,0.28)" strokeWidth="1.5" />
        <circle cx="32" cy="32" r="19" stroke="#eab308" strokeWidth="3" />
        <ellipse cx="32" cy="32" rx="9" ry="19" stroke="#f8fafc" strokeOpacity="0.3" strokeWidth="2" />
        <path d="M11 33h11l4-9 6 17 5-12 4 4h12" stroke="#22c55e" strokeWidth="3.2" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    );
  }
  if (key === "chartforge") {
    return (
      <svg viewBox="0 0 64 64" width={size} height={size} fill="none" aria-label="ChartForge logo" style={{ flexShrink: 0 }}>
        <rect width="64" height="64" rx="14" fill="#12171f" stroke="rgba(20,184,166,0.28)" strokeWidth="1.5" />
        <rect x="13" y="34" width="7" height="15" rx="2" fill="#64748b" />
        <rect x="23" y="27" width="7" height="22" rx="2" fill="#14b8a6" fillOpacity="0.65" />
        <rect x="33" y="20" width="7" height="29" rx="2" fill="#14b8a6" />
        <path d="M44 19l9 13-9 13V19z" fill="#f1f5f9" />
      </svg>
    );
  }
  return (
    <svg viewBox="0 0 64 64" width={size} height={size} fill="none" aria-label="Foundry logo" style={{ flexShrink: 0 }}>
      <rect width="64" height="64" rx="14" fill="#0e131c" stroke="rgba(255,255,255,0.14)" strokeWidth="1.5" />
      <path d="M16 17h32l-5 9H21l-5-9z" fill="#10b981" />
      <path d="M21 29h22l-4 8H21v-8z" fill="#f1f5f9" />
      <path d="M21 37h9v11h-9V37z" fill="#f1f5f9" />
      <path d="M36 41l10-12v19H36v-7z" fill="#10b981" fillOpacity="0.38" />
    </svg>
  );
}

export function AnimatedNumber({
  value,
  prefix = "",
  suffix = "",
  decimals = 0,
  durationMs = 760,
}: {
  value: number;
  prefix?: string;
  suffix?: string;
  decimals?: number;
  durationMs?: number;
}) {
  const [disp, setDisp] = useState(0);
  const prevRef = useRef(0);

  useEffect(() => {
    const start = prevRef.current;
    const t0 = performance.now();
    let raf = 0;
    const step = (now: number) => {
      const p = Math.min(1, (now - t0) / durationMs);
      const eased = 1 - Math.pow(1 - p, 3);
      setDisp(start + (value - start) * eased);
      if (p < 1) raf = requestAnimationFrame(step);
      else prevRef.current = value;
    };
    raf = requestAnimationFrame(step);
    return () => cancelAnimationFrame(raf);
  }, [value, durationMs]);

  const out = decimals > 0 ? disp.toFixed(decimals) : Math.round(disp).toLocaleString();
  return <span className="fl-mono">{prefix}{out}{suffix}</span>;
}

export function ScrollReveal({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  const ref = useRef<HTMLDivElement>(null);
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    const el = ref.current;
    if (!el || typeof IntersectionObserver === "undefined") {
      setVisible(true);
      return;
    }
    const io = new IntersectionObserver(
      (entries) => {
        if (entries[0]?.isIntersecting) {
          setVisible(true);
          io.disconnect();
        }
      },
      { threshold: 0.01, rootMargin: "80px 0px" }
    );
    io.observe(el);
    return () => io.disconnect();
  }, []);

  return (
    <div ref={ref} className={`sw-reveal ${visible ? "sw-in" : ""} ${className}`}>
      {children}
    </div>
  );
}

export function useFoundryMode(): ["dark" | "light", () => void] {
  const [mode, setMode] = useState<"dark" | "light">("dark");

  useEffect(() => {
    const saved = typeof window !== "undefined" ? localStorage.getItem("foundry_mode") : null;
    const init = saved === "light" ? "light" : "dark";
    setMode(init);
    document.documentElement.setAttribute("data-fl-mode", init);
  }, []);

  const toggle = () => {
    const next = mode === "dark" ? "light" : "dark";
    setMode(next);
    document.documentElement.setAttribute("data-fl-mode", next);
    if (typeof window !== "undefined") localStorage.setItem("foundry_mode", next);
  };

  return [mode, toggle];
}

export function FoundryHeader({
  brandSlug = "foundry",
  brandName = "Foundry",
  backToSuite = false,
  links,
  actions,
  mode,
  onToggleMode,
}: {
  brandSlug?: string;
  brandName?: string;
  backToSuite?: boolean;
  links: Array<{ href: string; label: string }>;
  actions?: React.ReactNode;
  mode: "dark" | "light";
  onToggleMode: () => void;
}) {
  const [scrolled, setScrolled] = useState(false);
  const [progress, setProgress] = useState(0);
  const [menuOpen, setMenuOpen] = useState(false);

  useEffect(() => {
    const onScroll = () => {
      const y = window.scrollY || 0;
      setScrolled(y > 20);
      const h = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
      setProgress(Math.min(100, (y / h) * 100));
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    onScroll();
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  return (
    <>
      <div className="fl-progress" style={{ width: `${progress}%` }} />
      <header className={`fl-nav ${scrolled ? "scrolled" : ""}`}>
        <div className="fl-nav-inner">
          <div style={{ display: "flex", alignItems: "center", gap: 10, minWidth: 0 }}>
            {backToSuite && (
              <>
                <Link href="/" style={{ fontSize: 12.5, color: "var(--fl-muted)", fontWeight: 600, whiteSpace: "nowrap" }}>
                  ← Foundry
                </Link>
                <span style={{ color: "var(--fl-border-strong)" }}>/</span>
              </>
            )}
            <Link href={backToSuite ? "#" : "/"} className="fl-brand">
              <BrandLogo slug={brandSlug} size={30} />
              <span>{brandName}</span>
            </Link>
          </div>

          <nav className="fl-nav-links" aria-label="Primary">
            {links.map((l) =>
              l.href.startsWith("#") ? (
                <a key={l.href} href={l.href}>{l.label}</a>
              ) : (
                <Link key={l.href} href={l.href}>{l.label}</Link>
              )
            )}
          </nav>

          <div style={{ display: "flex", alignItems: "center", gap: 8, flexShrink: 0 }}>
            <button
              type="button"
              id="btn-foundry-theme"
              className="fl-btn fl-btn-sm"
              aria-label="Toggle dark or light mode"
              onClick={onToggleMode}
              style={{ width: 34, height: 34, padding: 0 }}
            >
              {mode === "dark" ? <Sun size={14} /> : <Moon size={14} />}
            </button>
            <div className="fl-nav-desk-actions">
              {actions}
            </div>
            <button
              type="button"
              className="fl-btn fl-btn-sm fl-mobile-trigger"
              aria-label="Toggle menu"
              onClick={() => setMenuOpen((o) => !o)}
              style={{ width: 34, height: 34, padding: 0 }}
            >
              {menuOpen ? <X size={15} /> : <Menu size={15} />}
            </button>
          </div>
        </div>

        <div className={`fl-mobile-drawer ${menuOpen ? "open" : ""}`}>
          {links.map((l) => (
            <a key={l.href} href={l.href} onClick={() => setMenuOpen(false)} style={{ fontSize: 15, fontWeight: 600 }}>
              {l.label}
            </a>
          ))}
          {actions}
        </div>
      </header>
    </>
  );
}
