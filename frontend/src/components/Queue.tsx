import { ChevronDown, Star, UserRound } from "lucide-react";
import { useMemo, useState, type ReactNode } from "react";
import { cx, deviceGroups, GROUPS, hhmm } from "../lib/format";
import { CAUSES } from "./DiagnosisCard";
import type { Case, Client, Snapshot } from "../lib/types";
import { shortAction } from "../lib/flow";

const LADDER = ["wait", "nudge", "device_command", "guided_restart", "visit"];

function LadderDots({ c }: { c: Case }) {
  const at = c.rung ? LADDER.indexOf(c.rung) : -1;
  return (
    <div className="flex items-center gap-0.5" title={c.rung_label || ""}>
      {LADDER.map((r, i) => (
        <span key={r} className={cx("h-1.5 w-3 rounded-full", i < at ? "bg-slate-400" : i === at ? "bg-ink dark:bg-white dark:text-ink" : "bg-slate-200 dark:bg-white/15")} />
      ))}
    </div>
  );
}

function Row({ c, client, selected, onSelect }: { c: Case; client?: Client; selected: boolean; onSelect: () => void }) {
  const g = GROUPS[c.group];
  return (
    <button
      onClick={onSelect}
      className={cx(
        "group flex w-full animate-fadeUp items-stretch gap-3 rounded-lg border px-3 py-2.5 text-left transition",
        selected ? "border-ink/40 bg-slate-50 ring-2 ring-ink/10 dark:border-white/30 dark:bg-white/5 dark:ring-white/10" : "border-slate-200 bg-white hover:border-slate-300 hover:bg-slate-50 dark:border-white/10 dark:bg-slate-900 dark:hover:bg-white/5",
      )}
    >
      <span className="w-1 shrink-0 rounded-full" style={{ background: g.hex }} />
      <span className="min-w-0 flex-1">
        <span className="flex flex-wrap items-center gap-x-1.5 gap-y-1">
          {client?.spotlight && <Star size={12} className="fill-amber-400 text-amber-400" />}
          <span className="font-semibold text-ink dark:text-white">{client?.name ?? c.device_id}</span>
          <span className="text-xs text-slate-500 dark:text-slate-400">
            {client?.age}
            {client?.lives_alone ? " · lives alone" : ""}
            {client?.monitoring === "family" ? " · family-monitored" : ""}
          </span>
          <span className={cx("ml-auto rounded-full px-2 py-0.5 text-[11px] font-medium", g.bg, g.text)}>{c.status_label}</span>
        </span>
        <span className="mt-1 block text-[13px] leading-relaxed text-slate-600 dark:text-slate-300">{shortAction(c.next_action || (c.fixed_by ? `Fixed: ${c.fixed_by}` : ""))}</span>
        <span className="mt-1.5 flex flex-wrap items-center gap-x-2 gap-y-1 text-[11px] text-slate-500 dark:text-slate-400">
          {c.owner && (
            <span className="inline-flex items-center gap-1 rounded bg-slate-100 px-1.5 py-0.5 font-medium text-slate-700 dark:bg-white/10 dark:text-slate-200">
              <UserRound size={11} /> {c.owner}
            </span>
          )}
          {c.diagnosis && (
            <span title={c.diagnosis.evidence.map((e) => e.text).join("\n")} className={cx("inline-block max-w-full rounded px-1.5 py-0.5 font-medium", CAUSES[c.diagnosis.cause].chip)}>
              {c.diagnosis.title}
            </span>
          )}
          {c.group !== "protected" && <LadderDots c={c} />}
          <span className="ml-auto tabular-nums" title={c.priority_why.map(([w, p]) => `${w} (+${p})`).join("\n")}>
            {c.group === "protected" ? `protected ${hhmm(c.verified_at)}` : `priority ${Math.round(c.priority)}`}
          </span>
        </span>
      </span>
    </button>
  );
}

export function Queue({ s, selected, onSelect, collapsed = false, controls, showDone: controlledDone, onToggleDone }: {
  s: Snapshot; selected: number | null; onSelect: (id: number) => void;
  collapsed?: boolean; controls?: ReactNode; showDone?: boolean; onToggleDone?: () => void;
}) {
  const [localDone, setLocalDone] = useState(false);
  const showDone = controlledDone ?? localDone;
  const clientOf = useMemo(() => {
    const clients = new Map(s.clients.map((c) => [c.id, c]));
    const byDevice = new Map(s.devices.map((d) => [d.id, clients.get(d.client_id)]));
    return (c: Case) => byDevice.get(c.device_id);
  }, [s.clients, s.devices]);
  const groups = deviceGroups(s);
  const latest = s.cases.filter((c) => c.id === groups.get(c.device_id)?.case?.id);
  const open = latest.filter((c) => c.group !== "protected" && c.group !== "offline");
  const waiting = latest.filter((c) => c.group === "offline");
  const done = latest.filter((c) => c.group === "protected");

  return (
    <div className="flex h-full min-h-0 flex-col rounded-xl bg-white shadow-card ring-1 ring-slate-200/70 dark:bg-slate-900 dark:ring-white/10">
      <div className="flex min-h-[48px] shrink-0 items-center gap-2 border-b border-slate-100 px-3 py-2 dark:border-white/5">
        <h2 title="Highest priority first" className="text-sm font-semibold text-ink dark:text-white">Recovery queue</h2>
        <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] tabular-nums text-slate-500 dark:bg-white/5 dark:text-slate-400">{open.length + waiting.length} open</span>
        {controls}
      </div>
      {!collapsed && <div className="min-h-0 flex-1 space-y-2 overflow-y-auto overscroll-contain p-3">
        {open.length === 0 && waiting.length === 0 && done.length === 0 && (
          <div className="px-2 py-10 text-center text-sm text-slate-400">
            No alarms need recovery right now.
          </div>
        )}
        {open.map((c) => (
          <Row key={c.id} c={c} client={clientOf(c)} selected={selected === c.id} onSelect={() => onSelect(c.id)} />
        ))}
        {waiting.length > 0 && (
          <div className="rounded-lg border border-dashed border-slate-300 bg-slate-50 px-3 py-2.5 text-[13px] text-slate-600 dark:border-white/15 dark:bg-white/5 dark:text-slate-300">
            <b className="text-slate-700 dark:text-slate-200">{waiting.length} alarms affected by the outage.</b> Recovery starts when area service returns.
          </div>
        )}
        {done.length > 0 && (
          <div>
            <button onClick={onToggleDone ?? (() => setLocalDone(!localDone))} aria-expanded={showDone} className="flex w-full items-center gap-2 rounded-lg px-2 py-2 text-[13px] font-medium text-protected-ink hover:bg-protected-soft/50">
              <span className="h-2 w-2 rounded-full bg-protected" /> {done.length} protected: a fresh test reached its recipient
              <ChevronDown size={14} className={cx("ml-auto transition", showDone && "rotate-180")} />
            </button>
            {showDone && (
              <div className="mt-1 space-y-2">
                {done.map((c) => (
                  <Row key={c.id} c={c} client={clientOf(c)} selected={selected === c.id} onSelect={() => onSelect(c.id)} />
                ))}
              </div>
            )}
          </div>
        )}
      </div>}
    </div>
  );
}
