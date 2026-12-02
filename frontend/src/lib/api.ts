import type { ApiRow, BatteryAction, CaseDetail, DeviceConditions, Diagnosis, Fault, Snapshot, TriageReport } from "./types";

const KEY = "checkback.operator";

export function operatorKey(): string {
  try {
    return sessionStorage.getItem(KEY) || "";
  } catch {
    return "";
  }
}

export function setOperatorKey(value: string): void {
  try {
    sessionStorage.setItem(KEY, value);
  } catch {
    /* private mode: the key just isn't remembered */
  }
}

async function call<T>(path: string, body?: unknown): Promise<T> {
  const key = operatorKey();
  const res = await fetch(path, {
    method: body === undefined ? "GET" : "POST",
    headers: {
      ...(body === undefined ? {} : { "Content-Type": "application/json" }),
      ...(key ? { "X-CheckBack-Key": key } : {}),
    },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!res.ok) {
    const detail = await res.json().catch(() => ({}));
    if (res.status === 401) throw new Error("This workspace needs an access key.");
    if (res.status === 404 && path.startsWith("/api/devices/") && path.endsWith("/diagnosis") &&
        (!detail.detail || detail.detail === "Not Found")) {
      throw new Error("Health diagnosis needs the updated server. Restart CheckBack with .\\start.ps1, then refresh this page.");
    }
    if (res.status === 404 && path.startsWith("/api/sim/device/") && path.endsWith("/conditions") &&
        (!detail.detail || detail.detail === "Not Found")) {
      throw new Error("Device controls need the updated server. Restart CheckBack with .\\start.ps1, then refresh this page.");
    }
    throw new Error(typeof detail.detail === "string" ? detail.detail : `Request failed (${res.status})`);
  }
  return res.json() as Promise<T>;
}

export type CaseActionName =
  | "call_reached"
  | "call_unreachable"
  | "restart_done"
  | "test_failed"
  | "family_confirmed"
  | "assign"
  | "note"
  | "close";

export const api = {
  state: () => call<Snapshot>("/api/state"),
  diagnosis: (deviceId: string) => call<Diagnosis>(`/api/devices/${encodeURIComponent(deviceId)}/diagnosis`),
  apiCall: (id: number) => call<ApiRow>(`/api/telstra/calls/${id}`),
  caseDetail: (id: number) => call<CaseDetail>(`/api/cases/${id}`),
  action: (id: number, action: CaseActionName, extra: { owner?: string; note?: string } = {}) =>
    call<{ ok: boolean }>(`/api/cases/${id}/action`, { action, actor: "Operator (you)", ...extra }),
  play: () => call("/api/sim/play", {}),
  pause: () => call("/api/sim/pause", {}),
  outage: (on: boolean, area?: { lat: number; lon: number; radius_m: number }) =>
    call<{ ok: boolean }>("/api/sim/outage", { on, ...area }),
  reset: () => call("/api/sim/reset", {}),
  speed: (speed: number) => call("/api/sim/speed", { speed }),
  autopilot: (on: boolean) => call("/api/sim/autopilot", { on }),
  chapter: (id: string) => call<{ chapter: string; now: string }>("/api/sim/chapter", { id }),
  battery: (deviceId: string, action: BatteryAction) =>
    call<{ ok: boolean }>(`/api/sim/device/${encodeURIComponent(deviceId)}/battery`, { action }),
  deviceConditions: (deviceId: string, changes: Partial<DeviceConditions>) =>
    call<{ ok: boolean }>(`/api/sim/device/${encodeURIComponent(deviceId)}/conditions`, changes),
  liveCheck: () => call<{ all_live: boolean; calls: unknown[] }>("/api/telstra/live-check", {}),
  twinRestart: (deviceId: string) => call(`/api/twin/${deviceId}/restart`, {}),
  twinTest: (deviceId: string) => call(`/api/twin/${deviceId}/test`, {}),
  twinClaim: (deviceId: string, role: "pendant" | "family", on: boolean) => call(`/api/twin/${deviceId}/claim`, { role, on }),
  familyReply: (deviceId: string, reply: "DONE" | "GOT IT") => call(`/api/twin/${deviceId}/family-reply`, { reply }),
  approveFamilyText: (caseId: number) => call(`/api/cases/${caseId}/approve-text`, {}),
  twinAutocomplete: (deviceId: string) => call(`/api/twin/${deviceId}/autocomplete`, {}),
  triage: (msisdn: string) => call<TriageReport>("/api/v1/triage", { msisdn }),
  fault: (deviceId: string, fault: Fault) => call<{ ok: boolean }>(`/api/sim/network/${encodeURIComponent(deviceId)}`, { fault }),
  /** The proposed reconnect API. A refusal is an answer too, so it comes back as data, not an error. */
  reconnect: async (phoneNumber: string): Promise<{ status: number; body: Record<string, unknown> }> => {
    const key = operatorKey();
    const res = await fetch("/api/proposed/reconnect/v0/requests", {
      method: "POST",
      headers: { "Content-Type": "application/json", ...(key ? { "X-CheckBack-Key": key } : {}) },
      body: JSON.stringify({ device: { phoneNumber }, reason: "operator request" }),
    });
    return { status: res.status, body: await res.json().catch(() => ({})) };
  },
};
