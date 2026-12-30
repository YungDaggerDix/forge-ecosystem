import type { Metadata } from "next";
import { Inter, JetBrains_Mono, Newsreader } from "next/font/google";
import Script from "next/script";
import "./globals.css";

const inter = Inter({ subsets: ["latin"], variable: "--font-sans", display: "swap" });
const newsreader = Newsreader({ subsets: ["latin"], variable: "--font-serif", display: "swap" });
const mono = JetBrains_Mono({ subsets: ["latin"], variable: "--font-mono", display: "swap" });

export const metadata: Metadata = {
  title: "Foundry — Open-Core Quant, Agency & Automation Software",
  description:
    "Focused tools built for speed, ownership, and flat USD pricing. Instant Ed25519 license keys for AlphaDesk, OutreachAudit, MacroPulse, and ChartForge.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" data-fl-mode="dark" className={`${inter.variable} ${newsreader.variable} ${mono.variable}`}>
      <body>
        {children}
        <Script src="/api/forgelaunch/pulse.js" data-product="foundry" strategy="afterInteractive" />
      </body>
    </html>
  );
}
