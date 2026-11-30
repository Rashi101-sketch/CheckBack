import { Activity, Radio, Smartphone, Wifi, WifiOff } from "lucide-react";
import { NavLink } from "react-router-dom";
import { Brand } from "./Brand";
import { cx, hhmm, phaseOf } from "../lib/format";
import type { Snapshot } from "../lib/types";

const NAV = [
  { to: "/console", label: "Console" },
  { to: "/judge", label: "Judge mode" },
  { to: "/proof", label: "Proof" },
  { to: "/report", label: "Report" },
];

export function TopBar({ s, connected, onInspector, onPhones }: { s: Snapshot | null; connected: boolean; onInspector?: () => void; onPhones?: () => void }) {
  const phase = s ? phaseOf(s) : "before";
  const sc = s?.scenario;
  const phaseText = {
    before: "No outage reported",
    outage: "Outage in progress",
    recovery: "Service restored: checking every alarm",
    settled: "Recovery complete",
  }[phase];
  const phaseCls = {
    before: "bg-slate-700 text-slate-200",
    outage: "bg-rose-500/20 text-rose-200 ring-1 ring-rose-400/40",
    recovery: "bg-sky-500/20 text-sky-200 ring-1 ring-sky-400/40",
    settled: "bg-emerald-500/20 text-emerald-200 ring-1 ring-emerald-400/40",
  }[phase];
  return (
    <header className="bg-ink text-white">
      <div className="mx-auto flex max-w-[1600px] flex-wrap items-center gap-x-6 gap-y-2 px-4 py-2.5">
        <Brand />
        <nav className="flex items-center gap-1 text-sm">
          {NAV.map((n) => (
            <NavLink
              key={n.to}
              to={n.to}
              className={({ isActive }) =>
                cx("rounded-md px-2.5 py-1.5 transition", isActive ? "bg-white/10 text-white" : "text-slate-300 hover:bg-white/5 hover:text-white")
              }
            >
              {n.label}
            </NavLink>
          ))}
        </nav>
        <div className="ml-auto flex flex-wrap items-center gap-2 text-xs">
          {sc && (
            <span className={cx("inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 font-medium", phaseCls)}>
              {phase === "outage" && <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-rose-400" />}
              {sc.suburb} {sc.postcode} · {sc.technology} · {phaseText}
            </span>
          )}
          {sc && (
            <span
              title={sc.source === "live" ? "This outage record came from the Telstra sandbox just now" : "Recorded Telstra sandbox answer (offline replay)"}
              className={cx(
                "inline-flex items-center gap-1 rounded-full px-2.5 py-1 font-medium",
                s?.mode === "live" ? "bg-emerald-500/15 text-emerald-300" : "bg-sky-500/15 text-sky-200",
              )}
            >
              <Radio size={12} /> {s?.mode === "live" ? "LIVE Telstra sandbox" : "Recorded sandbox"}
            </span>
          )}
          {onPhones && (
            <button onClick={onPhones} className="inline-flex items-center gap-1 rounded-full bg-white/10 px-2.5 py-1 font-medium text-slate-100 hover:bg-white/15">
              <Smartphone size={12} /> Phones
            </button>
          )}
          {onInspector && (
            <button onClick={onInspector} className="inline-flex items-center gap-1 rounded-full bg-white/10 px-2.5 py-1 font-medium text-slate-100 hover:bg-white/15">
              <Activity size={12} /> API inspector
            </button>
          )}
          <span className="tabular-nums text-slate-300" title="Demo clock (Melbourne time)">
            {s ? `${new Date(s.now).toLocaleDateString("en-AU", { weekday: "short", day: "numeric", month: "short", timeZone: "Australia/Melbourne" })} · ${hhmm(s.now)}` : "–"}
          </span>
          <span title={connected ? "Live updates connected" : "Reconnecting… (polling meanwhile)"} className={connected ? "text-emerald-400" : "text-amber-400"}>
            {connected ? <Wifi size={14} /> : <WifiOff size={14} />}
          </span>
        </div>
      </div>
    </header>
  );
}
