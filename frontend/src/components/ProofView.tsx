import { CircleHelp, PhoneCall, ShieldCheck } from "lucide-react";
import { cx } from "../lib/format";
import type { Snapshot } from "../lib/types";

/** "Same outage, three ways": the demo's one proof point, built from the run's own numbers. */
export function ProofView({ s, dark = false }: { s: Snapshot; dark?: boolean }) {
  const m = s.metrics;
  if (!m) return <div className={dark ? "text-slate-400" : "text-slate-500"}>Run the outage first: the comparison appears once Telstra reports it.</div>;
  const [today, dataOnly, checkback] = m.three_ways;
  const calls = dataOnly.calls || 0;
  const people = checkback.calls || 0;
  const hours = Math.round(((calls * m.call_minutes_assumed) / 60) * 10) / 10;
  const peopleHours = Math.round(((people * m.call_minutes_assumed) / 60) * 10) / 10;
  const card = dark ? "bg-white/5 ring-white/10" : "bg-white ring-slate-200 shadow-card";
  const sub = dark ? "text-slate-400" : "text-slate-500";
  const body = dark ? "text-slate-200" : "text-slate-700";

  return (
    <div>
      <div className="grid gap-4 md:grid-cols-3">
        <div className={cx("rounded-2xl p-5 ring-1", card)}>
          <div className={cx("flex items-center gap-2 text-sm font-semibold uppercase tracking-wide", sub)}><CircleHelp size={16} /> {today.label}</div>
          <div className={cx("mt-3 text-4xl font-semibold", dark ? "text-white" : "text-ink")}>Unknown</div>
          <div className={cx("mt-1 text-sm", sub)}>for up to a day</div>
          <p className={cx("mt-4 text-[15px]", body)}>{today.detail}</p>
        </div>
        <div className={cx("rounded-2xl p-5 ring-1", card)}>
          <div className={cx("flex items-center gap-2 text-sm font-semibold uppercase tracking-wide", sub)}><PhoneCall size={16} /> {dataOnly.label}</div>
          <div className={cx("mt-3 text-4xl font-semibold tabular-nums", dark ? "text-white" : "text-ink")}>{calls} calls</div>
          <div className={cx("mt-1 text-sm", sub)}>about {hours} staff-hours*</div>
          <p className={cx("mt-4 text-[15px]", body)}>{dataOnly.detail}</p>
        </div>
        <div className={cx("rounded-2xl p-5 ring-2", dark ? "bg-emerald-500/10 ring-emerald-400/60" : "bg-protected-soft ring-protected/40")}>
          <div className={cx("flex items-center gap-2 text-sm font-semibold uppercase tracking-wide", dark ? "text-emerald-300" : "text-protected-ink")}><ShieldCheck size={16} /> {checkback.label}</div>
          <div className={cx("mt-3 text-4xl font-semibold tabular-nums", dark ? "text-white" : "text-ink")}>{people} people</div>
          <div className={cx("mt-1 text-sm", dark ? "text-emerald-200" : "text-protected-ink")}>
            {checkback.result}
            {m.median_minutes_to_verified !== null ? ` · median ${m.median_minutes_to_verified} min after restore` : ""}
          </div>
          <p className={cx("mt-4 text-[15px]", body)}>{checkback.detail}</p>
        </div>
      </div>

      <div className={cx("mt-5 rounded-2xl p-5 ring-1", card)}>
        <div className={cx("mb-3 text-sm font-semibold", dark ? "text-white" : "text-ink")}>Calls the provider has to make</div>
        {[
          { label: "Outage data only", n: calls, cls: dark ? "bg-slate-400" : "bg-slate-400" },
          { label: "CheckBack", n: people, cls: "bg-protected" },
        ].map((b) => (
          <div key={b.label} className="mb-2 flex items-center gap-3">
            <div className={cx("w-36 shrink-0 text-sm", body)}>{b.label}</div>
            <div className={cx("h-7 flex-1 overflow-hidden rounded-md", dark ? "bg-white/5" : "bg-slate-100")}>
              <div className={cx("flex h-full items-center rounded-md px-2 text-sm font-semibold text-white transition-all duration-700", b.cls)} style={{ width: `${Math.max(4, (b.n / Math.max(calls, 1)) * 100)}%` }}>
                {b.n}
              </div>
            </div>
          </div>
        ))}
        <p className={cx("mt-3 text-[12px]", sub)}>
          From this demo run: {m.clients_in_area} alarms in {s.scenario.suburb} {s.scenario.postcode}, a synthetic fleet on the Telstra sandbox's own outage record.
          * Assumes {m.call_minutes_assumed} minutes per check-in call ({hours} h vs {peopleHours} h). Replace with a provider's real figures.
        </p>
      </div>
    </div>
  );
}
