"use client";

import type { ReactNode } from "react";
import { SWRConfig } from "swr";

import { WakeProvider } from "@/lib/wake";

export function Providers({ children }: { children: ReactNode }) {
  return (
    <SWRConfig
      value={{
        refreshInterval: 60_000,
        revalidateOnFocus: true,
        dedupingInterval: 5_000,
        errorRetryCount: 3,
        keepPreviousData: true,
      }}
    >
      <WakeProvider>{children}</WakeProvider>
    </SWRConfig>
  );
}
