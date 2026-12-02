import { cx, deviceGroups, GROUPS, minutesBetween, duration, phaseOf } from "../lib/format";
import type { Group, Snapshot } from "../lib/types";

const ORDER: { g: Group; hint: string }[] = [
  { g: "protected", hint: "A fresh test reached its recipient after service returned" },
  { g: "checking", hint: "Being fixed automatically: waiting, nudging, or asking the device for a test" },
  { g: "person", hint: "A named person is on it: a call, a family restart, or a visit" },
  { g: "urgent", hint: "Silent where there is no outage: someone checks on them now" },
  { g: "offline", hint: "Offline because of an area outage: waiting for service to return" },
  { g: "hidden", hint: "On another network: Telstra can't see these alarms, so they wait for the daily test" },
];

export function Counters({ s }: { s: Snapshot }) {
  const groups = deviceGroups(s);
  const views = [...groups.values()];
  const counts = new Map<Group, number>();
  for (const v of views) counts.set(v.group, (counts.get(v.group) || 0) + 1);
  const phase = phaseOf(s);
  // Same population as the tiles: every alarm with a case (outage-affected, plus any unexplained silence).
  const affected = views.filter((v) => v.case).length;
  const protectedN = counts.get("protected") || 0;
  const pct = affected ? Math.round((protectedN / affected) * 100) : 0;
  const sinceRestore = !s.manual_outage && (phase === "recovery" || phase === "settled") ? minutesBetween(s.scenario.outage_end, s.now) : null;
  const areaClients = new Set(s.clients.filter((c) => c.postcode === s.scenario.postcode).map((c) => c.id));
  const areaDevices = s.devices.filter((d) => areaClients.has(d.client_id));
  const inArea = areaDevices.length;
  const areaChecking = areaDevices.filter((d) => {
    const view = groups.get(d.id);
    return !d.connected || (view?.case && view.group !== "protected");
  }).length;

  if (phase === "before") {
    return (
      <div className="flex flex-wrap items-center gap-4 rounded-xl bg-white px-5 py-4 shadow-card ring-1 ring-slate-200/70 dark:bg-slate-900 dark:ring-white/10">
        <div className="text-3xl font-semibold tabular-nums text-ink dark:text-white">{inArea}</div>
        <div className="text-sm text-slate-600 dark:text-slate-300">
          alarms in {s.scenario.suburb} {s.scenario.postcode}. {areaChecking ? `${areaChecking} awaiting recovery.` : "All checked in."}{" "}
          <span className="text-slate-400">{s.devices.length - inArea} more in neighbouring suburbs.</span>
        </div>
      </div>
    );
  }

  return (
    <div className="rounded-xl bg-white p-3 shadow-card ring-1 ring-slate-200/70 dark:bg-slate-900 dark:ring-white/10">
      <div className="grid grid-cols-3 gap-2 lg:grid-cols-6">
        {ORDER.map(({ g, hint }) => {
          const n = counts.get(g) || 0;
          const style = GROUPS[g];
          return (
            <div key={g} title={hint} className={cx("rounded-lg px-3 py-2 transition", n ? style.bg : "bg-slate-50 dark:bg-white/5")}>
              <div className="flex items-center gap-1.5 text-[11px] font-medium uppercase tracking-wide text-slate-500 dark:text-slate-400">
                <span className="h-2 w-2 rounded-full" style={{ background: style.hex }} />
                {style.label}
              </div>
              <div className={cx("mt-0.5 text-2xl font-semibold tabular-nums", n ? style.text : "text-slate-300")}>{n}</div>
            </div>
          );
        })}
      </div>
      <div className="mt-3 flex items-center gap-3 px-1">
        <div className="h-2.5 flex-1 overflow-hidden rounded-full bg-slate-100 dark:bg-white/10">
          <div className="h-full rounded-full bg-protected transition-all duration-700" style={{ width: `${pct}%` }} />
        </div>
        <div className="shrink-0 text-xs tabular-nums text-slate-600 dark:text-slate-300">
          <span className="font-semibold text-protected-ink">{protectedN}</span> of {affected} alarms on the list proven protected
          {sinceRestore !== null && <span className="text-slate-400"> · {duration(sinceRestore)} since service returned</span>}
        </div>
      </div>
    </div>
  );
}
