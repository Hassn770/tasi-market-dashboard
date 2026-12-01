import clsx from "clsx";

import { tickerCode } from "@/lib/format";
import type { Company } from "@/lib/types";

interface CompanyNameProps {
  company: Company;
  size?: "sm" | "lg";
  showSector?: boolean;
}

/** Bilingual company label: English name + ticker on one line, Arabic name (RTL) beneath. */
export function CompanyName({ company, size = "sm", showSector = false }: CompanyNameProps) {
  const large = size === "lg";
  return (
    <div className="min-w-0">
      <div className="flex items-baseline gap-2">
        <span
          className={clsx(
            "truncate font-semibold text-stone-900",
            large ? "font-display text-3xl sm:text-4xl" : "text-sm",
          )}
        >
          {company.name_en}
        </span>
        <span
          className={clsx(
            "tabular shrink-0 rounded bg-stone-200 px-1.5 text-stone-800",
            large ? "py-0.5 text-sm" : "text-[11px]",
          )}
        >
          {company.is_index ? company.ticker : tickerCode(company.ticker)}
        </span>
      </div>
      <div
        className={clsx("flex items-center gap-2 text-stone-700", large ? "mt-1 text-lg text-accent" : "text-xs")}
      >
        <span lang="ar" dir="rtl" className="truncate">
          {company.name_ar}
        </span>
        {showSector && (
          <>
            <span aria-hidden>·</span>
            <span className="truncate">
              {company.sector_en} / <span lang="ar">{company.sector_ar}</span>
            </span>
          </>
        )}
      </div>
    </div>
  );
}
