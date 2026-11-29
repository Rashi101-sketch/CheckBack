import { api, hhmm } from "../api.js";
import { Mark } from "../Landing.jsx";
const PHASES = {
  before: { label: "Before the outage", cls: "pill-neutral" },
  outage: { label: "Outage in progress", cls: "pill-warn" },
  recovery: { label: "Service restored | verification in progress", cls: "pill-info" },
  clear: { label: "Recovery check complete", cls: "pill-ok" },
};
export default function WorkspaceBar({ state, phase, run, busy }) {
  const p = PHASES[phase];
  const day = new Date(`${state.now.slice(0, 10)}T12:00:00Z`).toLocaleDateString("en-AU", { weekday: "short", day: "numeric", month: "short", timeZone: "UTC" });
  return <header className="topbar"><div className="brand"><span className="logo"><Mark/></span><div><div className="brand-name">CheckBack</div><div className="brand-sub">Recovery workspace</div></div></div><div className={`pill ${p.cls}`}>{p.label}</div><div className="clock"><div className="clock-time">{hhmm(state.now)}</div><div className="clock-sub">{day} · AEDT · simulated</div></div>
    <fieldset className="controls" disabled={busy}><legend className="sr-only">Simulation controls</legend>
      <button className="btn btn-primary" onClick={()=>run(state.running ? api.pause : api.play)}>{state.running ? "Pause" : "Play"}</button>
      <label className="speed"><span>Speed</span><select value={state.speed} onChange={e=>run(()=>api.speed(Number(e.target.value)))}>{[60,120,240,480].map(s=><option key={s} value={s}>{s}x</option>)}</select></label>
      <button className="btn" onClick={()=>run(()=>api.jump("outage_start"))}>Outage start</button><button className="btn" onClick={()=>run(()=>api.jump("outage_end"))}>Restore</button>
      <button className="btn proof-button" disabled={state.mode === "live"} title="Reset and run the complete deterministic simulation" onClick={()=>run(api.rehearse)}>Run proof point</button>
      <label className="toggle"><input type="checkbox" checked={state.autopilot} onChange={e=>run(()=>api.autopilot(e.target.checked))}/><span>Scripted replies</span></label>
      <button className="btn btn-ghost" onClick={()=>run(api.reset)}>Reset</button><a className="btn" href="/pitch" target="_blank" rel="noopener">Presentation</a>
      <span className={`mode ${state.mode === "live" ? "mode-live" : "mode-mock"}`}>{state.mode === "live" ? "Sandbox requests enabled" : "Local simulation"}</span>
    </fieldset></header>;
}
