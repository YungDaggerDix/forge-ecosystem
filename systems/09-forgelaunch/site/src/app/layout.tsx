import type { Metadata } from "next";
import Script from "next/script";
import "./globals.css";

export const metadata: Metadata = {
  title: "ForgeLaunch — Sovereign Open-Core Quant & AI SaaS Suite",
  description:
    "Launchpad, ZAR/USD Paystack + LemonSqueezy GateKeeper, Ed25519 offline licenses, ConciergeBot RAG, and cookieless PulseMetrics.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        {children}
        <Script src="/api/forgelaunch/pulse.js" data-product="forgelaunch" strategy="afterInteractive" />
      </body>
    </html>
  );
}
