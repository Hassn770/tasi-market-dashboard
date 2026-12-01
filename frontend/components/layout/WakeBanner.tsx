"use client";

import { useEffect, useState } from "react";
import { useSWRConfig } from "swr";

import { buildUrl } from "@/lib/api";

// The API runs on a free Render instance that sleeps after 15 idle minutes and takes
// roughly a minute to boot. If the liveness probe is slow, tell the visitor why and
// refetch everything as soon as the server answers.
const SLOW_AFTER_MS = 4_000;
const RETRY_EVERY_MS = 5_000;
const GIVE_UP_AFTER_MS = 180_000;

export function WakeBanner() {
  const { mutate } = useSWRConfig();
  const [waking, setWaking] = useState(false);

  useEffect(() => {
    let cancelled = false;
    let shown = false;
    const started = Date.now();
    const slowTimer = setTimeout(() => {
      shown = true;
      if (!cancelled) setWaking(true);
    }, SLOW_AFTER_MS);

    async function probe(): Promise<void> {
      while (!cancelled && Date.now() - started < GIVE_UP_AFTER_MS) {
        try {
          const res = await fetch(buildUrl("/ping"), { cache: "no-store" });
          if (res.ok) {
            clearTimeout(slowTimer);
            if (!cancelled) {
              setWaking(false);
              if (shown) await mutate(() => true);
            }
            return;
          }
        } catch {
          // Server still booting; try again shortly.
        }
        await new Promise((resolve) => setTimeout(resolve, RETRY_EVERY_MS));
      }
      clearTimeout(slowTimer);
      if (!cancelled) setWaking(false);
    }

    void probe();
    return () => {
      cancelled = true;
      clearTimeout(slowTimer);
    };
  }, [mutate]);

  if (!waking) return null;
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
