"use client";

import { ErrorState } from "@/components/ui/ErrorState";

export default function GlobalError({ error, reset }: { error: Error; reset: () => void }) {
  return (
    <div className="rounded-xl border border-stone-300 bg-stone-50">
      <ErrorState message={error.message || "Something went wrong."} onRetry={reset} />
    </div>
  );
}
