import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";

import { Navbar } from "@/components/layout/Navbar";

import "./globals.css";
import { Providers } from "./providers";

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
  themeColor: "#07090d",
  colorScheme: "dark",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen">
        <Providers>
          <Navbar />
          <main className="mx-auto w-full max-w-[1600px] px-4 pb-16 pt-4 sm:px-6">{children}</main>
          <footer className="mx-auto max-w-[1600px] px-6 pb-8 text-xs text-ink-400">
            Data from Yahoo Finance (may be delayed). For educational purposes only, not
            investment advice.
          </footer>
        </Providers>
      </body>
    </html>
  );
}
