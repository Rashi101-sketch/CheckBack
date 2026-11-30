import { STATUS_COLOURS, hhmm } from "../api.js";

const COLUMNS = [
  { key: "offline", label: "Offline", statuses: ["offline_unexplained", "offline_explained"] },
  { key: "awaiting_test", label: "Awaiting test", statuses: ["awaiting_test"] },
  { key: "reconnected", label: "Reconnected · test pending", statuses: ["reconnected_test_pending"] },
  { key: "follow", label: "Needs follow-up", statuses: ["needs_follow_up"] },
];

function Card({ c, lookup, onSelect }) {
  const dev = lookup.devices[c.device_id];
  const client = lookup.clients[dev.client_id];
  return (
    <button className="card" onClick={() => onSelect(c.id)} style={{ borderLeftColor: STATUS_COLOURS[c.status] }}>
      <div className="card-top">
        <span className="card-name">{client.name}, {client.age}</span>
        <span className="card-score" title="Priority score">{Math.round(c.priority)}</span>
      </div>
      <div className="card-sub">
        {dev.model} · {client.monitoring === "family" ? "family-monitored" : "monitoring centre"}
      </div>
      {c.rung_label && <div className="card-rung">{c.rung_label}</div>}
      {c.status === "offline_unexplained" && <div className="card-flag">Not explained by an outage</div>}
      <div className="card-next">{c.next_action}</div>
      {c.owner && <div className="card-owner">Owner: {c.owner}</div>}
    </button>
  );
}

export default function Board({ state, lookup, onSelect, phase }) {
  const open = state.cases.filter((c) => !["verified", "closed"].includes(c.status));
  const done = state.cases.filter((c) => ["verified", "closed"].includes(c.status));
  return (
    <div className="board">
      <div className="board-head">
        <h2>Recovery board</h2>
        <span className="muted">
          {open.length} open · {done.length} verified · highest priority first
          {state.nudge_queue > 0 && ` · ${state.nudge_queue} nudges queued (${state.nudge_rate}/min)`}
        </span>
      </div>
      {state.cases.length === 0 && (
        <div className="empty">
          {phase === "before"
            ? "No alarms need attention. Press Play to run the outage."
            : "Waiting for Telstra signals…"}
        </div>
      )}
      <div className="columns">
        {COLUMNS.map((col) => {
          const items = open.filter((c) => col.statuses.includes(c.status));
          return (
            <div key={col.key} className="column">
              <div className="column-head">
                <span>{col.label}</span>
                <span className="count">{items.length}</span>
              </div>
              <div className="column-body">
                {items.map((c) => (
                  <Card key={c.id} c={c} lookup={lookup} onSelect={onSelect} />
                ))}
              </div>
            </div>
          );
        })}
      </div>
      {done.length > 0 && (
        <div className="verified">
          <div className="column-head">
            <span>Verified</span>
            <span className="count count-ok">{done.length}</span>
          </div>
          <div className="verified-list">
            {done.map((c) => {
              const dev = lookup.devices[c.device_id];
              const client = lookup.clients[dev.client_id];
              return (
                <button key={c.id} className="chip" onClick={() => onSelect(c.id)} title={c.fixed_by || ""}>
                  ✓ {client.name} <span className="chip-sub">{hhmm(c.verified_at)} · {c.fixed_by}</span>
                </button>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
