import { Ban, BatteryCharging, Check, CircleHelp, Cpu, PhoneOff, Radio, RefreshCw, Signal, UserRound, Wrench, X } from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { cx, hhmm } from "../lib/format";
import type { ReconnectStatus, Verdict } from "../lib/types";
import { SourceChip } from "./ActivityFeed";

/** One colour and icon per cause: whose problem the silence is. */
export const CAUSES: Record<Verdict["cause"], { Icon: LucideIcon; chip: string; bar: string }> = {
  network: { Icon: Radio, chip: "bg-slate-100 text-slate-700 dark:bg-white/10 dark:text-slate-200", bar: "bg-slate-400" },
  subscription: { Icon: Ban, chip: "bg-violet-100 text-violet-800 dark:bg-violet-500/15 dark:text-violet-300", bar: "bg-violet-500" },
  connection: { Icon: RefreshCw, chip: "bg-blue-100 text-blue-800 dark:bg-blue-500/15 dark:text-blue-300", bar: "bg-blue-500" },
  device: { Icon: Cpu, chip: "bg-amber-100 text-amber-800 dark:bg-amber-500/15 dark:text-amber-300", bar: "bg-amber-500" },
  power: { Icon: BatteryCharging, chip: "bg-orange-100 text-orange-800 dark:bg-orange-500/15 dark:text-orange-300", bar: "bg-orange-500" },
  unknown: { Icon: CircleHelp, chip: "bg-rose-100 text-rose-800 dark:bg-rose-500/15 dark:text-rose-300", bar: "bg-rose-500" },
};

const RUNGS: Record<string, string> = { nudge: "Network reconnect", device_command: "SMS command", guided_restart: "Asking someone to restart it" };

export function actionLabel(v: Verdict): { text: string; Icon: LucideIcon } {
  switch (v.action) {
    case "wait": return { text: "Wait and look again", Icon: Signal };
    case "nudge": return { text: "Network reconnect", Icon: RefreshCw };
    case "device_command": return { text: "SMS command to the alarm", Icon: Signal };
    case "guided_charge": return { text: "A person charges it and switches it on", Icon: BatteryCharging };
    case "sim_admin": return { text: "Fix the SIM with Telstra", Icon: Wrench };
    case "visit": return { text: "Technician visit or replacement", Icon: Wrench };
    case "person": return { text: "A person checks the device", Icon: UserRound };
    default: return { text: v.code === "CONNECTED_NO_TEST" ? "A person asks for one test press" : "A person restarts it", Icon: UserRound };
  }
}

export function ContactBadge({ v, big }: { v: Verdict; big?: boolean }) {
  return v.customer_contact ? (
    <span className={cx("inline-flex items-center gap-1.5 rounded-full bg-person-soft font-semibold text-person-ink", big ? "px-3 py-1 text-sm" : "px-2 py-0.5 text-[11px]")}>
      <UserRound size={big ? 15 : 12} /> A person is needed
    </span>
  ) : (
    <span className={cx("inline-flex items-center gap-1.5 rounded-full bg-protected-soft font-semibold text-protected-ink", big ? "px-3 py-1 text-sm" : "px-2 py-0.5 text-[11px]")}>
      <PhoneOff size={big ? 15 : 12} /> Nobody is called
    </span>
  );
}

/** The diagnosis for one silent alarm: evidence, verdict, the step chosen and the steps not wasted. */
export function DiagnosisCard({ v, reconnect, big }: { v: Verdict; reconnect?: ReconnectStatus | null; big?: boolean }) {
  const cause = CAUSES[v.cause];
  const action = actionLabel(v);
  const text = big ? "text-[15px]" : "text-[13px]";
  return (
    <div className="overflow-hidden rounded-xl bg-white ring-1 ring-slate-200 dark:bg-slate-900 dark:ring-white/10">
      <div className="flex items-start gap-3 px-4 pt-3.5">
        <span className={cx("grid shrink-0 place-items-center rounded-lg", big ? "h-11 w-11" : "h-9 w-9", cause.chip)}><cause.Icon size={big ? 22 : 18} /></span>
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-[10px] font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">Diagnosis{v.at ? ` · ${hhmm(v.at)}` : ""}</span>
            <span className={cx("rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide", cause.chip)}>{v.cause_label}</span>
            <span className="text-[11px] text-slate-400">{v.confidence}</span>
          </div>
          <h3 className={cx("mt-0.5 font-semibold leading-snug text-ink dark:text-white", big ? "text-2xl" : "text-base")}>{v.title}</h3>
        </div>
      </div>

      <ul className={cx("mt-3 space-y-2 px-4", text)}>
        {v.evidence.map((line) => (
          <li key={line.text} className="flex items-start gap-2">
            <Check size={big ? 16 : 14} className="mt-0.5 shrink-0 text-brand-dark" />
            <span className="min-w-0 flex-1 text-slate-700 dark:text-slate-200">{line.text} <SourceChip source={line.source} /></span>
          </li>
        ))}
        {v.ruled_out.map((line) => (
          <li key={line} className="flex items-start gap-2 text-slate-400">
            <X size={big ? 16 : 14} className="mt-0.5 shrink-0" />
            <span>Ruled out. {line}</span>
          </li>
        ))}
      </ul>

      <div className="mt-3.5 border-t border-slate-100 bg-slate-50/70 px-4 py-3 dark:border-white/5 dark:bg-white/[0.03]">
        <div className="flex flex-wrap items-center gap-2">
          <span className={cx("inline-flex items-center gap-1.5 font-semibold text-ink dark:text-white", big ? "text-lg" : "text-sm")}><action.Icon size={big ? 18 : 15} />{action.text}</span>
          <ContactBadge v={v} big={big} />
          {reconnect && (
            <span className="rounded-full bg-violet-100 px-2 py-0.5 text-[11px] font-semibold text-violet-800 dark:bg-violet-500/15 dark:text-violet-300" title={`Reconnect request ${reconnect.requestId}`}>
              Reconnect {reconnect.status === "QUEUED" ? `queued, position ${reconnect.queuePosition} at ${reconnect.pace.perMinute}/min` : reconnect.status === "REATTACHED" ? `re-attached at ${hhmm(reconnect.reattachedAt)}` : reconnect.status.toLowerCase().replace("_", " ")}
            </span>
          )}
        </div>
        <p className={cx("mt-1 text-slate-600 dark:text-slate-300", text)}>{v.why_action}</p>
        {v.skipped.length > 0 && (
          <ul className="mt-2 space-y-1">
            {v.skipped.map((s) => (
              <li key={s.rung} className="flex items-start gap-2 text-[12px] text-slate-500 dark:text-slate-400">
                <span className="mt-px shrink-0 rounded bg-slate-200/70 px-1.5 py-px font-medium line-through dark:bg-white/10">{RUNGS[s.rung] || s.rung}</span>
                <span>Not tried. {s.why}{s.minutes ? ` (${s.minutes} min not spent waiting)` : ""}</span>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
