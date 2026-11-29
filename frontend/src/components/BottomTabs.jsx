import { useState } from "react";
import { hhmm } from "../api.js";

const TABS = [
  ["compare", "Same outage, three ways"],
  ["api", "Telstra API log"],
  ["messages", "Messages"],
  ["events", "Event log"],
];

function Compare({ metrics }) {
  if (!metrics) {
    return <div className="muted pad">Run the outage to compare today's process with CheckBack.</div>;
  }
  const tones = ["neutral", "warn", "ok"];
  return (
    <div className="compare">
      <div className="compare-title">Same outage. More signals. Different outcome.</div>
      <div className="compare-cols">
        {metrics.three_ways.map((w, i) => (
          <div key={w.label} className={`compare-col compare-${tones[i]}`}>
            <div className="compare-label">{w.label}</div>
            <div className="compare-signals">{w.signals}</div>
            <div className="compare-result">{w.result}</div>
            <div className="compare-detail">{w.detail}</div>
            <div className="compare-calls">
              {w.calls == null ? "Calls: none until someone notices" : `People to contact: ${w.calls}`}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

function ApiLog({ rows }) {
  return (
    <table className="table">
      <thead>
        <tr><th>Time</th><th>API</th><th>Request</th><th>Status</th><th>Mode</th><th>Result</th></tr>
      </thead>
      <tbody>
        {rows.map((r) => (
          <tr key={r.id}>
            <td>{hhmm(r.sim_ts)}</td>
            <td className="nowrap">{r.api}</td>
            <td className="mono">{r.method} {r.path}</td>
            <td>{r.status || "—"}</td>
            <td><span className={`mode-tag ${r.mode.startsWith("live") ? (r.mode === "live" ? "tag-live" : "tag-fallback") : r.mode.startsWith("proposed") ? "tag-proposed" : "tag-mock"}`}>{r.mode}</span></td>
            <td>{r.summary}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function Messages({ rows }) {
  if (!rows.length) return <div className="muted pad">No messages yet.</div>;
  return (
    <div className="messages">
      {rows.map((m) => (
        <div key={m.id} className={`msg msg-${m.direction}`}>
          <div className="msg-meta">{hhmm(m.ts)} · {m.direction === "out" ? `to ${m.party}` : `from ${m.party}`} · {m.channel} (simulated)</div>
          <div className="msg-body">{m.body}</div>
        </div>
      ))}
    </div>
  );
}

function Events({ rows, lookup, onSelect }) {
  return (
    <div className="events">
      {rows.map((e) => (
        <div key={e.id} className={`tl tl-${e.kind}`} onClick={() => e.case_id && onSelect(e.case_id)}>
          <span className="tl-time">{hhmm(e.ts)}</span>
          <span className="tl-text">{e.text}</span>
          {e.actor !== "CheckBack" && <span className="tl-actor">{e.actor}</span>}
        </div>
      ))}
    </div>
  );
}

export default function BottomTabs({ state, lookup, onSelect }) {
  const [tab, setTab] = useState("compare");
  const [hidePolls, setHidePolls] = useState(true);
  let apiRows = state.api_log;
  if (hidePolls) {
    // Routine polls with nothing to report are hidden to keep the log readable.
    apiRows = apiRows.filter((r) => !(r.api === "Network Availability" && /current 0, past 0, (near future|next 24h) 0/.test(r.summary)));
  }
  return (
    <section className="panel tabs">
      <div className="tab-bar">
        {TABS.map(([key, label]) => (
          <button key={key} className={`tab ${tab === key ? "tab-on" : ""}`} onClick={() => setTab(key)}>
            {label}
          </button>
        ))}
        {tab === "api" && (
          <label className="toggle small">
            <input type="checkbox" checked={hidePolls} onChange={(e) => setHidePolls(e.target.checked)} />
            <span>Hide empty outage polls</span>
          </label>
        )}
      </div>
      <div className="tab-body">
        {tab === "compare" && <Compare metrics={state.metrics} />}
        {tab === "api" && <ApiLog rows={apiRows} />}
        {tab === "messages" && <Messages rows={state.messages} />}
        {tab === "events" && <Events rows={state.events} lookup={lookup} onSelect={onSelect} />}
      </div>
    </section>
  );
}
