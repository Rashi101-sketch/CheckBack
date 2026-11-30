import { CircleHelp, PhoneCall, ShieldCheck } from "lucide-react";
import { cx, phaseOf } from "../lib/format";
import type { Snapshot } from "../lib/types";

/**
 * The one proof point, in the shape of the organisers' own example ("same transfer, more signals,
 * different outcome"): same outage, more signals, different outcome. Uses the run's numbers when there are any.
 */
export function ThreeWays({ s }: { s?: Snapshot | null }) {
  // Mid-run numbers would be misleading here: use the run's figures only once its recovery has finished.
  const m = s && phaseOf(s) === "settled" ? s.metrics : null;
  const area = m?.clients_in_area ?? 53;
  const people = m?.people_needed ?? 6;
  const prot = m ? `${m.protected} of ${m.potentially_affected}` : "46 of 47";
  const rows = [
    { icon: CircleHelp, title: "Today", sub: "Wait for each alarm's daily test", verdict: "UNKNOWN", note: "for up to a day", tone: "muted" },
    { icon: PhoneCall, title: "+ Network Availability", sub: "We know the suburb had an outage", verdict: `CALL ALL ${area}`, note: `≈${Math.round((area * 10) / 6) / 10} staff-hours*`, tone: "muted" },
    { icon: ShieldCheck, title: "+ CheckBack", sub: "Loss events, location checks, fresh tests, remote fixes", verdict: `${people} PEOPLE`, note: `${prot} proven protected`, tone: "win" },
  ] as const;
  return (
    <div className="rounded-3xl bg-ink p-5 text-white shadow-float ring-1 ring-white/10 sm:p-6">
      <div className="text-[12px] font-semibold uppercase tracking-[0.16em] text-emerald-300">The proof point</div>
      <div className="mt-1 text-xl font-semibold leading-snug sm:text-2xl">Same outage. More signals. Different outcome.</div>
      <div className="mt-5 space-y-2.5">
        {rows.map((r, i) => (
          <div key={r.title}>
            <div className={cx("flex items-center gap-3 rounded-2xl p-4", r.tone === "win" ? "bg-gradient-to-r from-emerald-500 to-teal-500 text-white shadow-lg" : "bg-white/[0.06] ring-1 ring-white/10")}>
              <r.icon size={22} className={r.tone === "win" ? "text-white" : "text-slate-300"} />
              <div className="min-w-0 flex-1">
                <div className="font-semibold">{r.title}</div>
                <div className={cx("text-[13px]", r.tone === "win" ? "text-emerald-50" : "text-slate-400")}>{r.sub}</div>
              </div>
              <div className="text-right">
                <div className="text-[13px] font-bold tracking-wider">{r.verdict}</div>
                <div className={cx("text-[11px]", r.tone === "win" ? "text-emerald-50" : "text-slate-400")}>{r.note}</div>
              </div>
            </div>
            {i < rows.length - 1 && <div className="ml-7 h-2.5 w-px bg-white/20" />}
          </div>
        ))}
      </div>
      <p className="mt-4 text-[11px] text-slate-400">
        One run on the Telstra sandbox's own Footscray outage record with a synthetic fleet. *10 minutes per check-in call, an assumption to replace with a provider's figure.
      </p>
    </div>
  );
}
