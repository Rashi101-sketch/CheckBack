import { cx, hhmm, SOURCE_STYLE } from "../lib/format";
import type { EventRow } from "../lib/types";
import { flowMessage } from "../lib/flow";
import type { ReactNode } from "react";

export function SourceChip({ source }: { source: string }) {
  return (
    <span className={cx("inline-block shrink-0 rounded px-1.5 py-0.5 text-[10px] font-medium ring-1", SOURCE_STYLE[source] || "bg-slate-50 text-slate-600 ring-slate-200 dark:bg-white/5 dark:text-slate-300 dark:ring-white/10")}>
      {source}
    </span>
  );
}

export function ActivityFeed({ events, onCase, limit = 40, collapsed = false, controls, expanded = false }: {
  events: EventRow[]; onCase?: (id: number) => void; limit?: number;
  collapsed?: boolean; controls?: ReactNode; expanded?: boolean;
}) {
  const rows = events.filter((e) => e.kind !== "status" && e.kind !== "setup").slice(0, limit);
  return (
    <div className="flex h-full min-h-0 flex-col rounded-xl bg-white shadow-card ring-1 ring-slate-200/70 dark:bg-slate-900 dark:ring-white/10">
      <div className="flex min-h-[48px] shrink-0 items-center gap-2 border-b border-slate-100 px-3 py-2 dark:border-white/5">
        <h2 className="text-sm font-semibold text-ink dark:text-white">What's happening</h2>
        <span className="inline-flex items-center gap-1 text-[10px] text-slate-400"><span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />Live</span>
        {controls}
      </div>
      {!collapsed && <ol className="min-h-0 flex-1 space-y-1 overflow-y-auto overscroll-contain p-3">
        {rows.length === 0 && <li className="px-2 py-6 text-center text-sm text-slate-500 dark:text-slate-400">No activity yet.</li>}
        {rows.map((e) => (
          <li key={e.id} className="flex animate-fadeUp gap-2.5 rounded-md px-2 py-1.5 text-[13px] hover:bg-slate-50 dark:hover:bg-white/5">
            <span className={`${expanded ? "w-14" : "w-10"} shrink-0 pt-0.5 text-[11px] tabular-nums text-slate-400`}>{expanded ? e.ts.slice(11, 19) : hhmm(e.ts)}</span>
            <span className="min-w-0 flex-1">
              <span title={e.text} className="text-slate-700 dark:text-slate-200">{flowMessage(e).title}</span>
              <span className="mt-1 flex flex-wrap items-center gap-1.5">
                <SourceChip source={e.source} />
                {e.case_id && onCase && (
                  <button onClick={() => onCase(e.case_id!)} className="text-[11px] font-medium text-checking hover:underline">
                    open case
                  </button>
                )}
              </span>
            </span>
          </li>
        ))}
      </ol>}
    </div>
  );
}
