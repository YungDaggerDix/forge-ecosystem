import type { Metadata } from "next";
import { Space_Grotesk, JetBrains_Mono } from "next/font/google";
import "./globals.css";

const spaceGrotesk = Space_Grotesk({
  subsets: ["latin"],
  variable: "--font-sans",
  display: "swap",
});

const jetbrainsMono = JetBrains_Mono({
  subsets: ["latin"],
  variable: "--font-mono",
  display: "swap",
});

export const metadata: Metadata = {
  title: "AlphaDesk Quant v2 — Alien Obsidian Crypto Terminal & Macro AI Engine",
  description:
    "Open-source quantitative crypto terminal: ForexFactory macro calendar, crypto news outcome estimator, anti-lookahead multi-criteria backtester, portfolio & parameter heatmaps, missed-trade journal, and Dual-Brain AI consultant.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" data-theme="obsidian-silver" className={`${spaceGrotesk.variable} ${jetbrainsMono.variable}`}>
      <body>{children}</body>
    </html>
  );
}
