import clsx from "clsx";
import type { ReactNode } from "react";

interface CardProps {
  children: ReactNode;
  className?: string;
  title?: ReactNode;
  subtitle?: ReactNode;
  action?: ReactNode;
}

export function Card({ children, className, title, subtitle, action }: CardProps) {
  return (
    <section
      className={clsx(
        "panel overflow-hidden",
        className,
      )}
    >
      {(title || action) && (
        <header className="flex items-center justify-between gap-3 border-b border-stone-300/70 px-5 py-4">
          <div className="min-w-0">
            {title && <h2 className="font-display text-base font-semibold text-stone-900">{title}</h2>}
            {subtitle && <p className="text-xs text-stone-700">{subtitle}</p>}
          </div>
          {action}
        </header>
      )}
      {children}
    </section>
  );
}
