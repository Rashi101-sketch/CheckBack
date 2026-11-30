import { BrainCircuit, CheckCircle2, ChevronRight, Radar, Split, Wrench } from "lucide-react";
import { cx, phaseOf } from "../lib/format";
import type { Snapshot } from "../lib/types";

const STAGES = [
  { id: "signal", label: "Signal", icon: Radar, hint: "Loss of Connectivity, Network Availability, location checks, test feed" },
  { id: "insight", label: "Insight", icon: BrainCircuit, hint: "Is the silence explained by an outage? Is the alarm back?" },
  { id: "decision", label: "Decision", icon: Split, hint: "Next step on the recovery ladder, and who goes first" },
  { id: "action", label: "Action", icon: Wrench, hint: "Network nudge, device command, guided restart, visit" },
  { id: "verify", label: "Verify", icon: CheckCircle2, hint: "Only a fresh test that reached its recipient counts" },
] as const;

export function Pipeline({ s }: { s: Snapshot }) {
  const phase = phaseOf(s);
  const lit = { before: 0, outage: 3, recovery: 5, settled: 5 }[phase];
  return (
    <div className="flex items-stretch gap-1 overflow-x-auto rounded-xl bg-white p-1.5 shadow-card ring-1 ring-slate-200/70 dark:bg-slate-900 dark:ring-white/10">
      {STAGES.map((st, i) => {
        const on = i < lit;
        const Icon = st.icon;
        const n = s.pipeline[st.id];
        return (
          <div key={st.id} className="flex min-w-0 flex-1 items-center gap-1">
            <div
              title={st.hint}
              className={cx(
                "flex min-w-[120px] flex-1 items-center gap-2 rounded-lg px-3 py-2 transition-colors duration-500",
                on ? "bg-ink text-white dark:bg-brand/15 dark:text-white dark:ring-1 dark:ring-brand/30" : "bg-slate-50 text-slate-400 dark:bg-white/5 dark:text-slate-500",
              )}
            >
              <Icon size={16} className={on ? "text-brand" : ""} />
              <div className="min-w-0">
                <div className="text-[13px] font-semibold leading-tight">{st.label}</div>
                <div className={cx("truncate text-[11px] tabular-nums", on ? "text-slate-300" : "text-slate-400")}>
                  {n} {st.id === "verify" ? "proven" : "events"}
                </div>
              </div>
            </div>
            {i < STAGES.length - 1 && <ChevronRight size={14} className="shrink-0 text-slate-300" />}
          </div>
        );
      })}
    </div>
  );
}
