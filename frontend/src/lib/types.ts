export type Group = "protected" | "checking" | "person" | "urgent" | "offline" | "hidden" | "ok" | "outside";

export interface Client {
  id: string;
  name: string;
  age: number;
  suburb: string;
  state: string;
  postcode: string;
  lat: number;
  lon: number;
  lives_alone: number;
  risk: "high" | "medium" | "low";
  monitoring: "centre" | "family";
  contact_name: string;
  contact_phone: string;
  spotlight: string | null;
  story: string | null;
}

export interface Diagnosis {
  device_id: string;
  last_loss_at: string | null;
  loss_received_at: string | null;
  loss_reason: string | null;
  network: { status: string; source: string; checked_at: string } | null;
  last_healthy_at: string | null;
  last_report_at: string | null;
  last_test_signal_at: string | null;
  health_overdue: boolean;
  current_findings: { title: string; at: string; next_check: string }[];
  /** The usual causes of a silent alarm, ordered by how well the evidence supports each. */
  ranking?: {
    silent: boolean;
    ranked: { code: string; title: string; score: number; rank: string; why: string }[];
    top: { code: string; title: string; why: string } | null;
    do: string;
    dont: string;
  };
  source: string;
  last_known_services: { key: string; label: string; value: string | number | boolean; at: string; fresh_at_loss: boolean }[];
  causes: { code: string; title: string; certainty: string; evidence: string[]; next_check: string; engineer: string }[];
  delivery_verified: boolean;
  delivery_verified_at: string | null;
  summary: string;
  next_action: string;
  engineer: string;
  limitations: string;
}

/** The verdict from app/triage.py: whose problem it is, the evidence, and the step that can work. */
export interface Verdict {
  code: string;
  title: string;
  cause: "network" | "subscription" | "connection" | "device" | "power" | "unknown";
  cause_label: string;
  confidence: string;
  action: "wait" | "nudge" | "device_command" | "guided_restart" | "guided_charge" | "sim_admin" | "visit" | "person";
  why_action: string;
  customer_contact: boolean;
  evidence: { text: string; source: string }[];
  ruled_out: string[];
  skipped: { rung: string; why: string; minutes: number }[];
  source: string;
  at?: string;
}

export interface ReconnectStatus {
  requestId: string;
  status: "QUEUED" | "SENT" | "REATTACHED" | "NO_EFFECT" | "CANCELLED";
  queuePosition: number | null;
  pace: { perMinute: number };
  requestedAt: string;
  sentAt: string | null;
  reattachedAt: string | null;
}

export interface TriageReport {
  device_id: string;
  as_of: string;
  silent: boolean;
  case_id: number | null;
  network: { sim: Record<string, unknown> | null; session: Record<string, unknown> | null };
  verdict: Verdict | null;
}

export type Fault = "sim_suspended" | "sim_blocked" | "stale_session" | "app_hung" | "powered_off" | "clear";

export interface Device {
  id: string;
  client_id: string;
  msisdn: string;
  sandbox_msisdn: string;
  model: string;
  kind: "home_unit" | "mobile_pendant";
  carrier: string;
  backup_route: string;
  backup_status: string;
  battery_hours: number;
  connected: number;
  last_seen: string | null;
  last_test_at: string | null;
  last_test_seq: number;
}

export interface SearchArea {
  lat: number;
  lon: number;
  radius: number;
  suburb: string;
  polygon: [number, number][] | null;
}

export interface Case {
  id: number;
  device_id: string;
  outage_id: string | null;
  status: string;
  status_label: string;
  group: Group;
  rung: string | null;
  rung_label: string;
  rung_started_at: string | null;
  opened_at: string;
  recovery_from: string | null;
  reconnected_at: string | null;
  verified_at: string | null;
  explained: number;
  reason_code: number | null;
  reason_text: string | null;
  owner: string | null;
  next_action: string;
  priority: number;
  priority_why: [string, number][];
  search_area: SearchArea | null;
  fixed_by: string | null;
  family_test_pending: number;
  people_needed: number;
  diagnosis: Verdict | null;
  tried: string[];
}

export interface Outage {
  id: string;
  suburb: string;
  state: string;
  postcode: string;
  start_ts: string;
  end_ts: string | null;
  root_cause: string;
  description: string;
  is_planned: number;
  technology: string;
  state_now: "upcoming" | "current" | "ended";
  rings: [number, number][][];
  area_is_approximate: boolean;
  lv_circle: { lat: number; lon: number; radius: number } | null;
}

export interface EventRow {
  id: number;
  ts: string;
  kind: string;
  device_id: string | null;
  case_id: number | null;
  text: string;
  actor: string;
  source: string;
}

export interface ApiRow {
  id: number;
  sim_ts: string;
  api: string;
  method: string;
  path: string;
  status: number;
  ms: number;
  correlation_id: string;
  mode: string;
  summary: string;
  request?: string | null;  // only from /api/telstra/calls/{id}
  response?: string | null;
}

export interface Message {
  id: number;
  ts: string;
  direction: "in" | "out" | "draft";
  channel: string;
  party: string;
  device_id: string;
  case_id: number;
  body: string;
}

export type BatteryAction = "drain" | "charge" | "charge_manual" | "charge_with_replay" | "fresh_test" | "replay_test" | "confirm_receipt";

export interface DeviceConditions {
  power: boolean;
  radio: boolean;
  wifi: boolean;
  low_battery: boolean;
  damaged: boolean;
  charging: boolean;
}

export interface BatteryDemo {
  stage: "powering_off" | "checking" | "off" | "charging" | "restarting" | "reconnecting" | "ready" | "testing" | "awaiting_fresh_test" | "family" | "verified" | "unverified" | "device_changed" | "routing" | "attention" | "monitoring" | "sending" | "verifying" | "confirming" | "family_verifying";
  first_event_id: number;
  last_event_id: number | null;
  network_call_id: number | null;
  case_id: number | null;
  conditions?: DeviceConditions | null;
  battery_percent?: number;
  power_requested?: boolean;
  route?: "cellular" | "wifi" | null;
  connecting_route?: "cellular" | "wifi" | null;
  auto_test_pending?: boolean;
  auto_receipt_pending?: boolean;
}

export interface ThreeWays {
  label: string;
  signals: string;
  result: string;
  detail: string;
  calls: number | null;
}

export interface Metrics {
  outage_id: string;
  outage_state: string;
  potentially_affected: number;
  protected: number;
  verified_auto: number;
  fixed_remotely: number;
  fixed_guided: number;
  needs_follow_up: number;
  still_open: number;
  people_needed: number;
  median_minutes_to_verified: number | null;
  not_visible: number;
  clients_in_area: number;
  telstra_api_calls: number;
  call_minutes_assumed: number;
  causes: { code: string; title: string; cause: string; count: number; protected: number; contacted: number }[];
  diagnosed: number;
  fixed_without_contact: number;
  steps_skipped: number;
  minutes_not_wasted: number;
  three_ways: ThreeWays[];
}

export interface Chapter {
  id: "before" | "outage" | "ken" | "restore" | "recovery" | "proof";
  label: string;
  at: string;
  caption: string;
}

export interface NotVisible {
  device_id: string;
  carrier: string;
  model: string;
  client_id: string;
  name: string;
  age: number;
  lat: number;
  lon: number;
  next_daily_test: string;
  hours_unknown: number;
}

export interface Snapshot {
  manual_outage?: {
    active: boolean;
    lat: number;
    lon: number;
    radius_m: number;
    ring: [number, number][];
    device_ids: string[];
    backup_ids?: string[];          // Telstra alarms here that stay connected through a home internet backup
    other_network_ids?: string[];   // alarms here on another network: a Telstra outage does not touch them
  } | null;
  now: string;
  running: boolean;
  speed: number;
  mode: "live" | "mock";
  autopilot: boolean;
  manual: string[];
  version: number;
  scenario: {
    outage_start: string;
    outage_end: string;
    suburb: string;
    postcode: string;
    technology: string;
    is_planned: boolean;
    root_cause: string;
    source: "live" | "replay";
    next_sim_event: string | null;
  };
  ladder: { id: string; label: string }[];
  outages: Outage[];
  clients: Client[];
  devices: Device[];
  cases: Case[];
  location_checks: { outage_id: string; device_id: string; verificationResult?: string; matchRate?: number }[];
  events: EventRow[];
  battery_demos?: Record<string, BatteryDemo>;
  api_log: ApiRow[];
  messages: Message[];
  metrics: Metrics | null;
  pipeline: { signal: number; insight: number; decision: number; action: number; verify: number; api_calls: Record<string, number> };
  not_visible: NotVisible[];
  chapters: Chapter[];
  config: { public_demo: boolean; live_capable: boolean; operations?: boolean; fleet_file?: string };
  nudge_queue: number;
  nudge_rate: number;
  reconnect_available?: boolean;
}

export interface LadderStep {
  id: string;
  label: string;
  state: "done" | "now" | "next" | "n/a" | "not needed" | "skipped";
  why?: string | null;
}

export interface CaseDetail {
  case: Case;
  device: Device;
  client: Client;
  ladder: LadderStep[];
  model: {
    name: string;
    maker: string;
    kind: string;
    remote_command: string | null;
    restart_steps: string[];
    escalation: string[];
    note: string;
  };
  location_checks: { outage_id: string; verificationResult?: string; matchRate?: number }[];
  reconnect: ReconnectStatus | null;
  history: EventRow[];
  messages: Message[];
}
