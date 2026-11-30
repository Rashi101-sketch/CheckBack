export default function Kpis({ metrics, phase }) {
  const m = metrics || {};
  const has = Boolean(metrics);
  const items = [
    { label: "Potentially affected", value: has ? m.potentially_affected : "—", hint: "Alarms in the outage area" },
    { label: "Verified automatically", value: has ? m.verified_auto : "—", hint: "Fresh test, nobody had to act", tone: "ok" },
    { label: "Fixed remotely", value: has ? m.fixed_remotely : "—", hint: "Network nudge or device command", tone: "ok" },
    { label: "Guided restart", value: has ? m.fixed_guided : "—", hint: "Client, carer or family restarted it", tone: "ok" },
    { label: "Needs follow-up", value: has ? m.needs_follow_up : "—", hint: "Assigned to support", tone: m.needs_follow_up ? "bad" : "" },
    {
      label: "People needed",
      value: has ? `${m.people_needed} / ${m.potentially_affected}` : "—",
      hint: "Clients a person had to contact, vs calling everyone",
      tone: "accent",
    },
    {
      label: "Median time to verified",
      value: has && m.median_minutes_to_verified != null ? `${m.median_minutes_to_verified} min` : "—",
      hint: "From service restored to a fresh test",
      tone: "accent",
    },
    { label: "Telstra API calls", value: has ? m.telstra_api_calls : "-", hint: "Calls during the scenario, including local fixtures" },
  ];
  return (
    <div className="kpis">
      {items.map((k) => (
        <div key={k.label} className={`kpi ${k.tone ? `kpi-${k.tone}` : ""}`} title={k.hint}>
          <div className="kpi-value">{k.value}</div>
          <div className="kpi-label">{k.label}</div>
        </div>
      ))}
      {!has && phase === "before" && (
        <div className="kpi-note">Press Play: an unplanned Telstra outage hits Melbourne CBD at 05:00 and ends at 07:00.</div>
      )}
    </div>
  );
}
