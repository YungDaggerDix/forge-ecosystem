import type { Metadata } from "next";
import { Inter, JetBrains_Mono, Newsreader } from "next/font/google";
import Script from "next/script";
import "./globals.css";

const inter = Inter({ subsets: ["latin"], variable: "--font-sans", display: "swap" });
const newsreader = Newsreader({ subsets: ["latin"], variable: "--font-serif", display: "swap" });
const mono = JetBrains_Mono({ subsets: ["latin"], variable: "--font-mono", display: "swap" });

export const metadata: Metadata = {
  title: "ForgeLaunch — Open-Core Quant, Agency & Automation Software",
  description:
    "Focused software tools built for performance, full self-hosting ownership, and transparent USD pricing. Instant Ed25519 license activation.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${inter.variable} ${newsreader.variable} ${mono.variable}`}>
      <body>
        {children}
        <Script src="/api/forgelaunch/pulse.js" data-product="forgelaunch" strategy="afterInteractive" />
      </body>
    </html>
  );
}
