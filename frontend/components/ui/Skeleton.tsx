import clsx from "clsx";

export function Skeleton({ className }: { className?: string }) {
  return <div aria-hidden className={clsx("skeleton rounded-md", className)} />;
}

export function TableSkeleton({ rows = 10 }: { rows?: number }) {
  return (
    <div className="divide-y divide-stone-200" role="status" aria-label="Loading stocks">
      {Array.from({ length: rows }, (_, i) => (
        <div key={i} className="flex items-center gap-4 px-4 py-3">
          <Skeleton className="h-4 w-4" />
          <div className="flex-1 space-y-2">
            <Skeleton className="h-3.5 w-40" />
            <Skeleton className="h-3 w-24" />
          </div>
          <Skeleton className="hidden h-4 w-16 sm:block" />
          <Skeleton className="h-4 w-14" />
          <Skeleton className="hidden h-4 w-16 md:block" />
          <Skeleton className="hidden h-4 w-10 md:block" />
          <Skeleton className="h-7 w-10 rounded-full" />
        </div>
      ))}
    </div>
  );
}
