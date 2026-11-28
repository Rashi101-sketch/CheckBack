import { useState } from "react";
import { api, hhmm, minutesBetween, STATUS_COLOURS } from "../api.js";

const title = (s) => (s || "").toLowerCase().replace(/\b\w/g, (ch) => ch.toUpperCase());

const BACKUP_TEXT = {
  not_recorded: "No alternate connection recorded",
  configured: "Backup configured (not yet proven)",
  verified: "Alert verified over backup",
  unknown: "Backup status unknown",
};

export default function CaseDetail({ state, lookup, item, onClose, run }) {
  const [owner, setOwner] = useState("");
  const dev = lookup.devices[item.device_id];
  const client = lookup.clients[dev.client_id];
  const model = state.models[dev.model];
  const events = state.events.filter((e) => e.case_id === item.id || (e.device_id === dev.id && !e.case_id)).slice().reverse();
  const lv = state.location_checks.filter((l) => l.device_id === dev.id);
  const open = !["verified", "closed"].includes(item.status);
  const act = (action, extra) => run(() => api.action(item.id, action, extra));

  return (
    <div className="detail">
      <div className="detail-head">
        <button className="btn btn-ghost" onClick={onClose}>← Board</button>
        <span className="status-tag" style={{ background: STATUS_COLOURS[item.status] }}>{item.status_label}</span>
      </div>
      <h2>
        {client.name}, {client.age} <span className="muted">· {title(client.suburb)} {client.postcode}</span>
      </h2>
      <div className="facts">
        <div><span>Device</span>{dev.model} ({dev.kind === "mobile_pendant" ? "mobile pendant" : "home unit"})</div>
        <div><span>SIM</span>{dev.carrier} · {dev.msisdn.slice(0, 5)}…{dev.msisdn.slice(-3)}</div>
        <div><span>Alerts go to</span>{client.monitoring === "family" ? `Family: ${client.contact_name}` : "Monitoring centre"}</div>
        <div><span>Lives alone</span>{client.lives_alone ? "Yes" : "No"} · {client.risk} risk</div>
        <div><span>Network backup</span>{BACKUP_TEXT[dev.backup_status] || dev.backup_status} ({dev.backup_route})</div>
        <div><span>Battery backup</span>about {dev.battery_hours} h (separate from network backup)</div>
        <div><span>Telstra reason</span>{item.reason_text ? `${item.reason_text} (code ${item.reason_code})` : "No loss event"}</div>
        <div>
          <span>Opened</span>
          {hhmm(item.opened_at)}
          {item.verified_at && ` · verified ${hhmm(item.verified_at)}`}
          {item.verified_at && minutesBetween(item.recovery_from, item.verified_at) != null &&
            ` (${minutesBetween(item.recovery_from, item.verified_at)} min after restore)`}
        </div>
        {item.fixed_by && <div><span>Fixed by</span>{item.fixed_by}</div>}
        {lv.length > 0 && (
          <div><span>Location Verification</span>{lv.map((l) => l.verificationResult).join(", ")} (inside outage area?)</div>
        )}
        {item.search_area && (
          <div><span>Location Retrieval</span>Last network area near {title(item.search_area.suburb)}, about {item.search_area.radius} m</div>
        )}
      </div>

      {open && (
        <div className="next">
          <div className="next-label">Next action{item.owner ? ` · owner: ${item.owner}` : ""}</div>
          <div className="next-text">{item.next_action}</div>
          {item.rung_label && <div className="muted">Recovery ladder: {item.rung_label}</div>}
        </div>
      )}

      {item.priority_why?.length > 0 && open && (
        <div className="why">
          <div className="section-label">Why this priority ({Math.round(item.priority)})</div>
          {item.priority_why.map(([label, pts]) => (
            <span key={label} className="why-chip">{label} +{pts}</span>
          ))}
        </div>
      )}

      <div className="steps">
        <div className="section-label">Approved restart steps · {dev.model}</div>
        <ol>{model.restart_steps.map((s) => <li key={s}>{s}</li>)}</ol>
        <div className="muted small">{model.note} Escalation path: {model.escalation.join(" → ")}.</div>
      </div>

      {open && (
        <div className="actions">
          <div className="section-label">Record what happened</div>
          <div className="action-row">
            <button className="btn" onClick={() => act("call_reached")}>Reached client</button>
            <button className="btn" onClick={() => act("call_unreachable")}>Couldn't reach</button>
            <button className="btn" onClick={() => act("restart_done")}>Restart done</button>
            <button className="btn" onClick={() => act("test_failed")}>Test failed</button>
            {item.family_test_pending ? (
              <button className="btn btn-primary" onClick={() => act("family_confirmed")}>Family confirmed test</button>
            ) : null}
          </div>
          <div className="action-row">
            <input
              className="input"
              placeholder="Assign owner (e.g. Field support - R. Patel)"
              value={owner}
              onChange={(e) => setOwner(e.target.value)}
            />
            <button className="btn" disabled={!owner} onClick={() => { act("assign", { owner }); setOwner(""); }}>Assign</button>
            {item.status === "needs_follow_up" && (
              <button className="btn btn-ghost" onClick={() => act("close")}>Close case</button>
            )}
          </div>
        </div>
      )}

      <div className="timeline">
        <div className="section-label">History</div>
        {events.length === 0 && <div className="muted">No events yet.</div>}
        {events.map((e) => (
          <div key={e.id} className={`tl tl-${e.kind}`}>
            <span className="tl-time">{hhmm(e.ts)}</span>
            <span className="tl-text">{e.text}</span>
            {e.actor !== "CheckBack" && <span className="tl-actor">{e.actor}</span>}
          </div>
        ))}
      </div>
    </div>
  );
}
