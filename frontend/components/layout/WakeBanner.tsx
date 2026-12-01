"use client";

import { useServerState } from "@/lib/wake";

export function WakeBanner() {
  if (useServerState() !== "waking") return null;
  return (
    <div
      role="status"
      className="border-b border-stone-300 bg-stone-100 px-4 py-2 text-center text-xs text-stone-800"
    >
      <span className="mr-2 inline-block size-2 animate-pulse rounded-full bg-accent align-middle" aria-hidden />
      The API server was asleep and is starting up. This takes about a minute on the free tier, and the page will fill in on its own.
      <span lang="ar" className="ms-2 text-stone-700">
        الخادم يشتغل الحين، انتظر دقيقة تقريبا
      </span>
    </div>
  );
}
