import { Activity, Radio, Smartphone, Wifi, WifiOff } from "lucide-react";
import { Link, NavLink } from "react-router-dom";
import { Brand, ThemeToggle } from "./Brand";
import { cx, hhmm, phaseOf } from "../lib/format";
import type { Snapshot } from "../lib/types";

const NAV = [
  { to: "/console", label: "Console" },
  { to: "/story", label: "Story" },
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
    before: "bg-slate-100 text-slate-600 dark:bg-white/10 dark:text-slate-300",
    outage: "bg-urgent-soft text-urgent-ink",
    recovery: "bg-checking-soft text-checking-ink",
    settled: "bg-protected-soft text-protected-ink",
  }[phase];
  const pill = "inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 font-medium";
  return (
    <header className="sticky top-0 z-[700] border-b border-slate-200/80 bg-white/80 backdrop-blur-md dark:border-white/10 dark:bg-slate-950/80">
      <div className="mx-auto flex max-w-[1600px] flex-wrap items-center gap-x-5 gap-y-2 px-4 py-2.5">
        <Link to="/" aria-label="CheckBack home"><Brand /></Link>
        <nav className="flex items-center gap-0.5 text-sm">
          {NAV.map((n) => (
            <NavLink
              key={n.to}
              to={n.to}
              className={({ isActive }) =>
                cx(
                  "rounded-full px-3 py-1.5 transition",
                  isActive
                    ? "bg-ink text-white dark:bg-white dark:text-ink"
                    : "text-slate-600 hover:bg-slate-100 hover:text-ink dark:text-slate-300 dark:hover:bg-white/10 dark:hover:text-white",
                )
              }
            >
              {n.label}
            </NavLink>
          ))}
        </nav>
        <div className="ml-auto flex flex-wrap items-center gap-2 text-xs">
          {sc && (
            <span className={cx(pill, phaseCls)}>
              {phase === "outage" && <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-urgent" />}
              {s?.manual_outage ? `Simulated hexagon · ${phaseText}` : `${sc.suburb} ${sc.postcode} · ${sc.technology} · ${phaseText}`}
            </span>
          )}
          {sc && (
            <span
              title={s?.mode === "live" ? "Telstra answers come from the TDev sandbox right now" : "Recorded Telstra sandbox answers (offline replay)"}
              className={cx(pill, s?.mode === "live" ? "bg-protected-soft text-protected-ink" : "bg-checking-soft text-checking-ink")}
            >
              <Radio size={12} /> {s?.mode === "live" ? "LIVE Telstra sandbox" : "Recorded sandbox"}
            </span>
          )}
          {onPhones && (
            <button onClick={onPhones} className={cx(pill, "text-slate-700 ring-1 ring-slate-200 hover:bg-slate-100 dark:text-slate-200 dark:ring-white/15 dark:hover:bg-white/10")}>
              <Smartphone size={12} /> Phones
            </button>
          )}
          {onInspector && (
            <button onClick={onInspector} className={cx(pill, "text-slate-700 ring-1 ring-slate-200 hover:bg-slate-100 dark:text-slate-200 dark:ring-white/15 dark:hover:bg-white/10")}>
              <Activity size={12} /> API inspector
            </button>
          )}
          <span className="tabular-nums text-slate-500 dark:text-slate-400" title="Demo clock (Melbourne time)">
            {s ? `${new Date(s.now).toLocaleDateString("en-AU", { weekday: "short", day: "numeric", month: "short", timeZone: "Australia/Melbourne" })} · ${hhmm(s.now)}` : "–"}
          </span>
          <span title={connected ? "Live updates connected" : "Reconnecting… (polling meanwhile)"} className={connected ? "text-protected" : "text-person"}>
            {connected ? <Wifi size={14} /> : <WifiOff size={14} />}
          </span>
          <ThemeToggle />
        </div>
      </div>
    </header>
  );
}
