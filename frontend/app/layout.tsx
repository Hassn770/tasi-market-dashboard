import type { Metadata, Viewport } from "next";
import { IBM_Plex_Sans_Arabic, JetBrains_Mono, Manrope, Space_Grotesk } from "next/font/google";
import type { ReactNode } from "react";

import { Navbar } from "@/components/layout/Navbar";
import { WakeBanner } from "@/components/layout/WakeBanner";

import "./globals.css";
import { Providers } from "./providers";

const body = Manrope({ subsets: ["latin"], variable: "--font-body", display: "swap" });
const grotesk = Space_Grotesk({ subsets: ["latin"], variable: "--font-grotesk", display: "swap" });
const mono = JetBrains_Mono({ subsets: ["latin"], variable: "--font-jb", display: "swap" });
const arabic = IBM_Plex_Sans_Arabic({
  subsets: ["arabic"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-ar",
  display: "swap",
});

export const metadata: Metadata = {
  title: {
    default: "TASI Tracker | Saudi Market Analytics",
    template: "%s | TASI Tracker",
  },
  description:
    "Technical analytics, 1-10 opportunity scores and unusual-volume alerts for the Saudi stock market (TASI).",
  icons: { icon: "/favicon.svg" },
};

export const viewport: Viewport = {
  themeColor: "#dad6cd",
  colorScheme: "dark",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html
      lang="en"
      className={`dark ${body.variable} ${grotesk.variable} ${mono.variable} ${arabic.variable}`}
    >
      <body className="min-h-screen">
        <Providers>
          <WakeBanner />
          <Navbar />
          <main className="mx-auto w-full max-w-[1600px] px-4 pb-16 pt-6 sm:px-6">{children}</main>
          <footer className="mx-auto flex max-w-[1600px] flex-wrap items-center justify-between gap-2 border-t border-stone-200 px-6 py-6 text-xs text-stone-700">
            <span>Data from Yahoo Finance (may be delayed). Educational project, not investment advice.</span>
            <span lang="ar">صُنع للسوق السعودي ✦ تاسي</span>
          </footer>
        </Providers>
      </body>
    </html>
  );
}
