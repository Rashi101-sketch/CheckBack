import { Pause, Play, RotateCcw, Settings2 } from "lucide-react";
import { useState } from "react";
import { api } from "../lib/api";
import { cx, hhmm } from "../lib/format";
import type { Snapshot } from "../lib/types";

export function currentChapter(s: Snapshot) {
  let cur = s.chapters[0];
  for (const c of s.chapters) if (s.now >= c.at) cur = c;
  return cur;
}

export function Timeline({ s, onError }: { s: Snapshot; onError: (m: string) => void }) {
  const [busy, setBusy] = useState(false);
  const [settings, setSettings] = useState(false);
  const run = async (fn: () => Promise<unknown>) => {
    setBusy(true);
    try {
      await fn();
    } catch (e) {
      onError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };
  const start = new Date(s.chapters[0].at).getTime();
  const end = new Date(s.chapters[s.chapters.length - 1].at).getTime();
  const now = new Date(s.now).getTime();
  const pct = Math.max(0, Math.min(100, ((now - start) / (end - start)) * 100));
  const cur = currentChapter(s);
  const batteryRunning = Object.values(s.battery_demos ?? {}).some((run) => !run.last_event_id);
  const simulationRunning = batteryRunning || Boolean(s.manual_outage?.active);
  let caption = cur.caption;
  if (s.manual_outage?.active) caption = "Manual area outage active. Restore service from the map to start automatic recovery.";
  else if (batteryRunning) caption = "Fleet playback is paused during the device simulation.";
  else if (cur.id === "before" && Object.keys(s.battery_demos ?? {}).length) caption = "Select a green alarm to try another recovery.";

  return (
    <div className="rounded-xl bg-white px-3 py-2.5 shadow-card ring-1 ring-slate-200/70 dark:bg-slate-900 dark:ring-white/10">
      <div className="flex flex-wrap items-center gap-2">
        <button
          disabled={busy || simulationRunning}
          onClick={() => run(s.running ? api.pause : api.play)}
          className="inline-flex h-8 items-center gap-1.5 rounded-md bg-ink px-2.5 text-xs font-medium text-white hover:bg-ink-3 disabled:opacity-50 dark:bg-white dark:text-ink dark:hover:bg-slate-200"
        >
          {s.running ? <Pause size={15} /> : <Play size={15} />} {s.running ? "Pause" : "Play"}
        </button>
        <div className="flex flex-wrap items-center gap-1">
          {s.chapters.map((c) => (
            <button
              key={c.id}
              disabled={busy || simulationRunning}
              title={c.caption}
              onClick={() => run(() => api.chapter(c.id))}
              className={cx(
                "rounded-md px-2 py-1.5 text-xs font-medium transition disabled:opacity-50",
                cur.id === c.id ? "bg-brand-light text-brand-dark ring-1 ring-brand/40" : "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-white/10",
              )}
            >
              {c.label}
            </button>
          ))}
        </div>
        <div className="ml-auto flex items-center gap-1">
          <button disabled={busy} onClick={() => run(api.reset)} aria-label="Reset demo" title="Start the demo again" className="rounded-md p-2 text-slate-500 hover:bg-slate-100 disabled:opacity-50 dark:text-slate-400 dark:hover:bg-white/10">
            <RotateCcw size={16} />
          </button>
          <button onClick={() => setSettings(!settings)} aria-label="Demo settings" aria-expanded={settings} title="Demo settings" className={cx("rounded-md p-2 hover:bg-slate-100 dark:hover:bg-white/10", settings ? "text-ink dark:text-white" : "text-slate-500 dark:text-slate-400")}>
            <Settings2 size={16} />
          </button>
        </div>
      </div>
      <div className="relative mt-2.5 h-1.5 rounded-full bg-slate-100 dark:bg-white/10">
        <div className="absolute inset-y-0 left-0 rounded-full bg-brand transition-all duration-500" style={{ width: `${pct}%` }} />
      </div>
      <p className="mt-2 text-[13px] text-slate-600 dark:text-slate-300">{caption}</p>
      {settings && (
        <div className="mt-3 flex flex-wrap items-center gap-4 border-t border-slate-100 pt-3 text-[13px] text-slate-600 dark:border-white/5 dark:text-slate-300">
          <span className="font-medium text-slate-700 dark:text-slate-200">Demo settings</span>
          <label className="flex items-center gap-2">
            Speed
            <select
              value={s.speed}
              onChange={(e) => run(() => api.speed(Number(e.target.value)))}
              className="rounded-md border border-slate-200 bg-white px-2 py-1 dark:border-white/10 dark:bg-slate-900"
            >
              {[30, 60, 120, 240, 480].map((v) => (
                <option key={v} value={v}>{v}× ({Math.round(v / 60 * 10) / 10} min per second)</option>
              ))}
            </select>
          </label>
          <label className="flex items-center gap-2">
            <input type="checkbox" checked={s.autopilot} onChange={(e) => run(() => api.autopilot(e.target.checked))} />
            Simulated people reply by themselves
          </label>
          <span className="text-slate-400">Next scripted event: {hhmm(s.scenario.next_sim_event)}</span>
        </div>
      )}
    </div>
  );
}
