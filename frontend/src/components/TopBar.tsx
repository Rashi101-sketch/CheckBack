import { Activity, FileText, MoreHorizontal, Radio, ShieldCheck, Smartphone, Sparkles, Wifi, WifiOff } from "lucide-react";
import { Link, NavLink } from "react-router-dom";
import { Brand, ThemeToggle } from "./Brand";
import { cx, hhmm, phaseOf } from "../lib/format";
import type { Snapshot } from "../lib/types";

export function TopBar({ s, connected, onInspector, onPhones, onCopilot }: {
  s: Snapshot | null; connected: boolean; onInspector?: () => void; onPhones?: () => void; onCopilot?: () => void;
}) {
  const phase = s ? phaseOf(s) : "before";
  const phaseText = { before: s?.config.operations ? "Monitoring fleet" : "Ready to simulate", outage: "Area outage", recovery: "Recovery in progress", settled: "Recovery complete" }[phase];
  const pill = "inline-flex items-center gap-1.5 rounded-md px-2.5 py-1.5 text-xs font-medium";
  const menuItem = "flex w-full items-center gap-2 rounded-md px-3 py-2 text-left text-xs text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-white/10";
  function closeMenu(event: React.MouseEvent<HTMLElement>) { event.currentTarget.closest("details")?.removeAttribute("open"); }
  return <header className="sticky top-0 z-[700] border-b border-slate-200/80 bg-white/90 backdrop-blur-md dark:border-white/10 dark:bg-slate-950/90">
    <div className="mx-auto flex max-w-[1600px] flex-wrap items-center gap-x-4 gap-y-2 px-4 py-2.5">
      <Link to="/" aria-label="CheckBack home"><Brand /></Link>
      <nav aria-label="Main navigation" className="flex items-center gap-1 text-xs">
        {[{ to: "/console", label: "Console" }, { to: "/story", label: "Guided demo" }, { to: "/lab", label: "Fault lab" }].map((item) => <NavLink key={item.to} to={item.to}
          className={({ isActive }) => cx("rounded-md px-3 py-1.5 font-medium transition", isActive ? "bg-ink text-white dark:bg-white dark:text-ink" : "text-slate-500 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-white/10")}>{item.label}</NavLink>)}
      </nav>
      <div className="ml-auto flex items-center gap-2">
        {s && <span title={s.manual_outage ? "Manual simulated area outage" : `${s.scenario.suburb} ${s.scenario.postcode}`} className={cx(pill, "hidden sm:inline-flex", phase === "outage" ? "bg-rose-50 text-rose-700 dark:bg-rose-500/10 dark:text-rose-300" : "bg-slate-100 text-slate-600 dark:bg-white/5 dark:text-slate-300")}>
          <span className={cx("h-1.5 w-1.5 rounded-full", phase === "outage" ? "animate-pulse bg-red-500" : phase === "recovery" ? "bg-amber-500" : "bg-emerald-500")} />{phaseText}
        </span>}
        {s && <span className="hidden items-center gap-1 text-[11px] text-slate-400 md:inline-flex" title="API mode; individual calls show their actual source"><Radio size={12} />{s.mode === "live" ? "Live mode" : "Recorded sandbox"}</span>}
        {onInspector && <button onClick={onInspector} className={cx(pill, "border border-slate-200 text-slate-700 hover:bg-slate-50 dark:border-white/15 dark:text-slate-200 dark:hover:bg-white/10")}><Activity size={13} />APIs</button>}
        <span className="hidden items-center gap-1.5 text-[11px] tabular-nums text-slate-400 sm:inline-flex" title={connected ? "Console connected · Melbourne demo time" : "Console reconnecting"}>
          {connected ? <Wifi size={12} className="text-emerald-600" /> : <WifiOff size={12} className="text-amber-600" />}{s ? hhmm(s.now) : ""}
        </span>
        <details className="relative" onBlur={(e) => { if (!e.currentTarget.contains(e.relatedTarget)) e.currentTarget.removeAttribute("open"); }} onKeyDown={(e) => { if (e.key === "Escape") e.currentTarget.removeAttribute("open"); }}>
          <summary aria-label="More options" className="grid h-8 w-8 cursor-pointer list-none place-items-center rounded-md text-slate-500 hover:bg-slate-100 dark:hover:bg-white/10"><MoreHorizontal size={18} /></summary>
          <div className="absolute right-0 top-10 z-[900] w-52 rounded-xl border border-slate-200 bg-white p-1.5 shadow-xl dark:border-white/10 dark:bg-slate-900">
            <Link to="/proof" onClick={closeMenu} className={menuItem}><ShieldCheck size={14} />Recovery proof</Link>
            <Link to="/report" onClick={closeMenu} className={menuItem}><FileText size={14} />Outage report</Link>
            {onPhones && <button onClick={(e) => { closeMenu(e); onPhones(); }} className={menuItem}><Smartphone size={14} />Connect demo phones</button>}
            {onCopilot && <button onClick={(e) => { closeMenu(e); onCopilot(); }} className={menuItem}><Sparkles size={14} />Ask the Copilot</button>}
            <div className="mt-1 flex items-center justify-between border-t border-slate-100 px-3 pt-1.5 text-xs text-slate-500 dark:border-white/10">Appearance<ThemeToggle /></div>
          </div>
        </details>
      </div>
    </div>
  </header>;
}
