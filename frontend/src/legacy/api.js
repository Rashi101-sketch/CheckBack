async function call(path, body) {
  const key = sessionStorage.getItem("checkback.operator") || "";
  const res = await fetch(path, {
    method: body === undefined ? "GET" : "POST",
    headers: { ...(body === undefined ? {} : { "Content-Type": "application/json" }),
      ...(key ? { "X-CheckBack-Key": key } : {}) },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!res.ok) {
    const detail = await res.json().catch(() => ({}));
    throw new Error(res.status === 401 ? "Access key required. Unlock the workspace to continue." : (typeof detail.detail === "string" ? detail.detail : `Request failed (${res.status})`));
  }
  return res.json();
}

export const api = {
  config: () => call("/api/config"),
  rehearse: () => call("/api/sim/rehearse", {}),
  state: () => call("/api/state"),
  play: () => call("/api/sim/play", {}),
  pause: () => call("/api/sim/pause", {}),
  reset: () => call("/api/sim/reset", {}),
  speed: (speed) => call("/api/sim/speed", { speed }),
  jump: (target, minutes = 0) => call("/api/sim/jump", { target, minutes }),
  autopilot: (on) => call("/api/sim/autopilot", { on }),
  action: (caseId, action, extra = {}) =>
    call(`/api/cases/${caseId}/action`, { action, actor: "Operator (you)", ...extra }),
};

export const STATUS_ORDER = [
  "offline_unexplained",
  "offline_explained",
  "awaiting_test",
  "reconnected_test_pending",
  "needs_follow_up",
  "verified",
];

export const STATUS_COLOURS = {
  none: "#9aa5b1",
  offline_explained: "#e9a23b",
  offline_unexplained: "#8e44ad",
  awaiting_test: "#e9a23b",
  reconnected_test_pending: "#2f80ed",
  needs_follow_up: "#d64545",
  verified: "#1f9d6b",
  closed: "#1f9d6b",
  other_network: "#ffffff",
};

export function hhmm(iso) {
  if (!iso) return "—";
  return iso.slice(11, 16);
}

export function minutesBetween(a, b) {
  if (!a || !b) return null;
  return Math.round((new Date(b) - new Date(a)) / 60000);
}
