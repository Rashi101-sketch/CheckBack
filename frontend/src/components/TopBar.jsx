import { api, hhmm } from "../api.js";

const PHASES = {
  before: { label: "Network normal", cls: "pill-neutral" },
  outage: { label: "Telstra outage in progress", cls: "pill-warn" },
  recovery: { label: "Service restored · recovery check running", cls: "pill-info" },
  clear: { label: "Recovery check complete", cls: "pill-ok" },
};

const SPEEDS = [60, 120, 240, 480];

export default function TopBar({ state, phase, run }) {
  const p = PHASES[phase];
  // Show the Melbourne date from the ISO string itself, not the viewer's own time zone.
  const day = new Date(`${state.now.slice(0, 10)}T12:00:00Z`).toLocaleDateString("en-AU", {
    weekday: "short", day: "numeric", month: "short", timeZone: "UTC",
  });
  return (
    <header className="topbar">
      <div className="brand">
        <span className="logo" aria-hidden="true">✓</span>
        <div>
          <div className="brand-name">CheckBack</div>
          <div className="brand-sub">Post-outage recovery for personal alarms</div>
        </div>
      </div>

      <div className={`pill ${p.cls}`}>{p.label}</div>

      <div className="clock">
        <div className="clock-time">{hhmm(state.now)}</div>
        <div className="clock-sub">{day} · AEDT · simulated</div>
      </div>

      <div className="controls">
        {state.running ? (
          <button className="btn" onClick={() => run(api.pause)}>Pause</button>
        ) : (
          <button className="btn btn-primary" onClick={() => run(api.play)}>Play</button>
        )}
        <label className="speed">
          <span>Speed</span>
          <select value={state.speed} onChange={(e) => run(() => api.speed(Number(e.target.value)))}>
            {SPEEDS.map((s) => (
              <option key={s} value={s}>{s}×</option>
            ))}
          </select>
        </label>
        <button className="btn" onClick={() => run(() => api.jump("outage_start"))} title="Jump to just before the outage starts">
          ⏭ Outage start
        </button>
        <button className="btn" onClick={() => run(() => api.jump("outage_end"))} title="Jump to just before service is restored">
          ⏭ Restore
        </button>
        <label className="toggle" title="Scripted family and operator replies for a hands-free demo">
          <input type="checkbox" checked={state.autopilot} onChange={(e) => run(() => api.autopilot(e.target.checked))} />
          <span>Autopilot</span>
        </label>
        <button className="btn btn-ghost" onClick={() => run(api.reset)}>Reset</button>
        <a className="btn" href="/pitch" target="_blank" rel="noopener">Presentation</a>
        <span className={`mode ${state.mode === "live" ? "mode-live" : "mode-mock"}`}>
          {state.mode === "live" ? "Sandbox requests enabled" : "Local simulation"}
        </span>
      </div>
    </header>
  );
}
