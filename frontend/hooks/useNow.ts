"use client";

import { useSyncExternalStore } from "react";

const TICK_MS = 15_000;
let current = Date.now();
const listeners = new Set<() => void>();
let timer: ReturnType<typeof setInterval> | null = null;

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  if (timer === null) {
    current = Date.now();
    timer = setInterval(() => {
      current = Date.now();
      listeners.forEach((l) => l());
    }, TICK_MS);
  }
  return () => {
    listeners.delete(listener);
    if (listeners.size === 0 && timer !== null) {
      clearInterval(timer);
      timer = null;
    }
  };
}

/** Current time that ticks every 15 s on the client; `null` during server rendering. */
export function useNow(): Date | null {
  const ms = useSyncExternalStore(
    subscribe,
    () => current,
    () => null,
  );
  return ms === null ? null : new Date(ms);
}
