"use client";

import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { useSWRConfig } from "swr";

import { buildUrl } from "./api";

// The API runs on a free Render instance that sleeps after 15 idle minutes and takes
// about a minute to boot. While we do not yet know it is up, network errors are expected,
// so components show a loading state instead of an error and everything is refetched
// as soon as the liveness probe answers.
export type ServerState = "probing" | "waking" | "up" | "down";

const SLOW_AFTER_MS = 4_000;
const RETRY_EVERY_MS = 5_000;
const GIVE_UP_AFTER_MS = 180_000;

const WakeContext = createContext<ServerState>("up");

export function useServerState(): ServerState {
  return useContext(WakeContext);
}

/** True while API errors are expected because the server is still starting. */
export function useServerStarting(): boolean {
  const state = useServerState();
  return state === "probing" || state === "waking";
}

export function WakeProvider({ children }: { children: ReactNode }) {
  const { mutate } = useSWRConfig();
  const [state, setState] = useState<ServerState>("probing");

  useEffect(() => {
    let cancelled = false;
    const started = Date.now();
    const slowTimer = setTimeout(() => {
      if (!cancelled) setState((s) => (s === "probing" ? "waking" : s));
    }, SLOW_AFTER_MS);

    async function probe(): Promise<void> {
      let failed = false;
      while (!cancelled && Date.now() - started < GIVE_UP_AFTER_MS) {
        try {
          const res = await fetch(buildUrl("/ping"), { cache: "no-store" });
          if (res.ok) {
            clearTimeout(slowTimer);
            if (cancelled) return;
            setState("up");
            // Anything that failed while the server was booting gets a fresh request.
            if (failed || Date.now() - started > SLOW_AFTER_MS) await mutate(() => true);
            return;
          }
        } catch {
          // Server still booting.
        }
        failed = true;
        await new Promise((resolve) => setTimeout(resolve, RETRY_EVERY_MS));
      }
      clearTimeout(slowTimer);
      if (!cancelled) setState("down");
    }

    void probe();
    return () => {
      cancelled = true;
      clearTimeout(slowTimer);
    };
  }, [mutate]);

  return <WakeContext.Provider value={state}>{children}</WakeContext.Provider>;
}
