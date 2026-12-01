import { RefreshCw, TriangleAlert } from "lucide-react";

interface ErrorStateProps {
  message: string;
  onRetry?: () => void;
}

export function ErrorState({ message, onRetry }: ErrorStateProps) {
  return (
    <div
      role="alert"
      className="flex flex-col items-center gap-3 px-6 py-10 text-center text-sm text-stone-800"
    >
      <TriangleAlert className="size-6 text-accent" aria-hidden />
      <p className="max-w-md">{message}</p>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="inline-flex items-center gap-2 rounded-md border border-stone-400 px-3 py-1.5 text-xs font-medium text-stone-900 hover:bg-stone-200"
        >
          <RefreshCw className="size-3.5" aria-hidden /> Retry
        </button>
      )}
    </div>
  );
}
