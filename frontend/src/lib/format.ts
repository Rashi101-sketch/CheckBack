import type { Case, Group, Snapshot } from "./types";

export const GROUPS: Record<Group, { label: string; short: string; hex: string; bg: string; text: string; ring: string }> = {
  protected: { label: "Protected", short: "Protected", hex: "#059669", bg: "bg-protected-soft", text: "text-protected-ink", ring: "ring-protected/30" },
  checking: { label: "Checking", short: "Checking", hex: "#2563EB", bg: "bg-checking-soft", text: "text-checking-ink", ring: "ring-checking/30" },
  person: { label: "Needs a person", short: "Person", hex: "#D97706", bg: "bg-person-soft", text: "text-person-ink", ring: "ring-person/30" },
  urgent: { label: "Silent: no outage here", short: "Silent", hex: "#DC2626", bg: "bg-urgent-soft", text: "text-urgent-ink", ring: "ring-urgent/30" },
  offline: { label: "Offline: outage", short: "Offline", hex: "#64748B", bg: "bg-offline-soft", text: "text-offline-ink", ring: "ring-offline/30" },
  hidden: { label: "Not visible to Telstra", short: "Not visible", hex: "#7C3AED", bg: "bg-hidden-soft", text: "text-hidden-ink", ring: "ring-hidden/30" },
  ok: { label: "Checked in", short: "OK", hex: "#10B981", bg: "bg-protected-soft", text: "text-protected-ink", ring: "ring-protected/20" },
  outside: { label: "Outside the outage", short: "Outside", hex: "#94A3B8", bg: "bg-slate-100", text: "text-slate-600", ring: "ring-slate-300" },
};

export function hhmm(iso?: string | null): string {
  return iso ? iso.slice(11, 16) : "–";
}

export function minutesBetween(a?: string | null, b?: string | null): number | null {
  if (!a || !b) return null;
  return Math.round((new Date(b).getTime() - new Date(a).getTime()) / 60000);
}

export function duration(mins: number | null): string {
  if (mins === null) return "–";
  if (mins < 60) return `${mins} min`;
  const h = Math.floor(mins / 60);
  const m = mins % 60;
  return m ? `${h} h ${m} min` : `${h} h`;
}

export type Phase = "before" | "outage" | "recovery" | "settled";

/** Where the story is: before the outage, during it, recovering, or settled. */
export function phaseOf(s: Snapshot): Phase {
  if (s.manual_outage?.active) return "outage";
  if (s.manual_outage) {
    const pending = s.manual_outage.device_ids.some((id) => s.battery_demos?.[id]?.stage !== "verified");
    return pending ? "recovery" : "settled";
  }
  const o = s.outages.find((x) => x.postcode === s.scenario.postcode && x.state_now !== "upcoming");
  if (!o) return "before";
  if (o.state_now === "current") return "outage";
  const open = s.cases.filter((c) => ["checking", "offline", "urgent"].includes(c.group)).length;
  return open > 0 ? "recovery" : "settled";
}

export interface DeviceView {
  deviceId: string;
  clientId: string;
  name: string;
  group: Group;
  case?: Case;
}

/** The status group every device is shown in (map pins, counters, queue). */
export function deviceGroups(s: Snapshot): Map<string, DeviceView> {
  const out = new Map<string, DeviceView>();
  const clients = new Map(s.clients.map((c) => [c.id, c]));
  const latestCase = new Map<string, Case>();
  for (const c of [...s.cases].sort((a, b) => a.id - b.id)) latestCase.set(c.device_id, c);
  const outageStarted = s.outages.some((o) => o.postcode === s.scenario.postcode && o.state_now !== "upcoming");
  for (const d of s.devices) {
    const client = clients.get(d.client_id)!;
    const demoStage = s.battery_demos?.[d.id]?.stage;
    const deviceChanging = demoStage === "powering_off" || demoStage === "device_changed";
    const c = deviceChanging ? undefined : latestCase.get(d.id);
    let group: Group;
    if (deviceChanging) group = "checking";
    else if (c) group = c.group;
    else if (client.postcode !== s.scenario.postcode) group = "outside";
    else if (d.carrier !== "Telstra" && outageStarted) group = "hidden";
    else group = "ok";
    out.set(d.id, { deviceId: d.id, clientId: client.id, name: client.name, group, case: c });
  }
  return out;
}

export function sourceBadge(mode: string): { label: string; cls: string } {
  if (mode.startsWith("simulated (network twin")) return { label: "Network twin, real API format", cls: "bg-amber-100 text-amber-800 dark:bg-amber-500/15 dark:text-amber-300" };
  if (mode === "simulated") return { label: "Simulated, Telstra format", cls: "bg-amber-100 text-amber-800 dark:bg-amber-500/15 dark:text-amber-300" };
  if (mode.startsWith("live failed")) return { label: "Live failed → recorded", cls: "bg-amber-100 text-amber-800 dark:bg-amber-500/15 dark:text-amber-300" };
  if (mode.includes("simulated timeline")) return { label: "Live + demo clock", cls: "bg-emerald-100 text-emerald-800 dark:bg-emerald-500/15 dark:text-emerald-300" };
  if (mode.startsWith("live")) return { label: "Live sandbox", cls: "bg-emerald-100 text-emerald-800 dark:bg-emerald-500/15 dark:text-emerald-300" };
  if (mode.startsWith("proposed")) return { label: "Proposed API, running", cls: "bg-violet-100 text-violet-800 dark:bg-violet-500/15 dark:text-violet-300" };
  return { label: "Recorded sandbox", cls: "bg-sky-100 text-sky-800 dark:bg-sky-500/15 dark:text-sky-300" };
}

export const SOURCE_STYLE: Record<string, string> = {
  "Outage simulator": "bg-amber-50 text-amber-800 ring-amber-200 dark:bg-amber-500/10 dark:text-amber-300 dark:ring-amber-400/30",
  "Loss of Connectivity": "bg-rose-50 text-rose-700 ring-rose-200 dark:bg-rose-500/10 dark:text-rose-300 dark:ring-rose-400/30",
  "Network Availability": "bg-sky-50 text-sky-700 ring-sky-200 dark:bg-sky-500/10 dark:text-sky-300 dark:ring-sky-400/30",
  "Location Verification": "bg-teal-50 text-teal-700 ring-teal-200 dark:bg-teal-500/10 dark:text-teal-300 dark:ring-teal-400/30",
  "Location Retrieval": "bg-cyan-50 text-cyan-700 ring-cyan-200 dark:bg-cyan-500/10 dark:text-cyan-300 dark:ring-cyan-400/30",
  "Provider test feed": "bg-slate-50 text-slate-700 ring-slate-200 dark:bg-slate-500/10 dark:text-slate-300 dark:ring-slate-400/30",
  "IoT Connectivity Service": "bg-blue-50 text-blue-700 ring-blue-200 dark:bg-blue-500/10 dark:text-blue-300 dark:ring-blue-400/30",
  "Control Center": "bg-indigo-50 text-indigo-700 ring-indigo-200 dark:bg-indigo-500/10 dark:text-indigo-300 dark:ring-indigo-400/30",
  "Proposed API: reconnect nudge": "bg-violet-50 text-violet-700 ring-violet-200 dark:bg-violet-500/10 dark:text-violet-300 dark:ring-violet-400/30",
  "SMS to device": "bg-indigo-50 text-indigo-700 ring-indigo-200 dark:bg-indigo-500/10 dark:text-indigo-300 dark:ring-indigo-400/30",
  "SMS to family": "bg-amber-50 text-amber-700 ring-amber-200 dark:bg-amber-500/10 dark:text-amber-300 dark:ring-amber-400/30",
  Person: "bg-orange-50 text-orange-700 ring-orange-200 dark:bg-orange-500/10 dark:text-orange-300 dark:ring-orange-400/30",
  "CheckBack rules": "bg-emerald-50 text-emerald-700 ring-emerald-200 dark:bg-emerald-500/10 dark:text-emerald-300 dark:ring-emerald-400/30",
  "Device simulator": "bg-amber-50 text-amber-800 ring-amber-200 dark:bg-amber-500/10 dark:text-amber-300 dark:ring-amber-400/30",
  "Recovery Copilot": "bg-fuchsia-50 text-fuchsia-700 ring-fuchsia-200 dark:bg-fuchsia-500/10 dark:text-fuchsia-300 dark:ring-fuchsia-400/30",
};

export function cx(...parts: (string | false | null | undefined)[]): string {
  return parts.filter(Boolean).join(" ");
}
