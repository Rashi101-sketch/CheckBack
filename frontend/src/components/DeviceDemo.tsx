import { Activity, BatteryCharging, BatteryLow, Check, Loader2, Power, Radio, ShieldCheck, Wifi, Workflow, Wrench, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { api } from "../lib/api";
import { cx, sourceBadge } from "../lib/format";
import { flowMessage, shortAction } from "../lib/flow";
import type { BatteryAction, BatteryDemo, Device, DeviceConditions, Snapshot } from "../lib/types";
import { SourceChip } from "./ActivityFeed";
import { DeviceDiagnosis } from "./DeviceDiagnosis";
import "./device-demo.css";

const STAGES: Record<BatteryDemo["stage"], { label: string; hint: string }> = {
  powering_off: { label: "Shutting down", hint: "The server has not noticed yet." },
  checking: { label: "Server is checking the area", hint: "Is there an outage where this alarm is?" },
  off: { label: "Battery at 0%", hint: "Charge it and it switches itself on." },
  charging: { label: "Charging", hint: "It switches itself on once it has charge." },
  restarting: { label: "Switching itself on", hint: "Charged. Starting up." },
  reconnecting: { label: "Reconnecting", hint: "Joining the network it can reach." },
  ready: { label: "Connected · not proven yet", hint: "Press SOS on the alarm to send a test." },
  testing: { label: "Test on its way", hint: "The server is checking the test is fresh." },
  awaiting_fresh_test: { label: "Old test rejected", hint: "A replayed test proves nothing. Send a new one." },
  family: { label: "Waiting for the family", hint: "The test only counts once they confirm it arrived." },
  verified: { label: "Proven: the alarm works", hint: "A fresh test reached its recipient." },
  unverified: { label: "Not proven yet", hint: "Open the recovery case to see why." },
  device_changed: { label: "Something just happened", hint: "Waiting to see what reaches the server." },
  routing: { label: "Server is deciding", hint: "Working out what this alarm needs." },
  attention: { label: "Needs a hand", hint: "The server has said what it needs." },
  monitoring: { label: "Still connected", hint: "Nothing to recover. Try something else." },
  sending: { label: "Sending a fresh test", hint: "The alarm is sending a test." },
  verifying: { label: "Test arrived", hint: "Checking it reached the right recipient." },
  confirming: { label: "Family confirming", hint: "Recording their confirmation." },
  family_verifying: { label: "Confirmation received", hint: "Finishing the check." },
};

/** Each control is something that really happens to an alarm. `verbs[0]` is offered while the value is false. */
const ACTIONS: { key: keyof DeviceConditions; what: string; Icon: typeof Power; states: [string, string]; verbs: [string, string]; faultWhen?: boolean }[] = [
  { key: "power", what: "Power", Icon: Power, states: ["Off", "On"], verbs: ["Switch it back on", "Switch it off"], faultWhen: false },
  { key: "low_battery", what: "Battery", Icon: BatteryLow, states: ["Charged", "0%"], verbs: ["Drain the battery to 0%", "Charge the battery"], faultWhen: true },
  { key: "radio", what: "Mobile", Icon: Radio, states: ["Turned off", "On"], verbs: ["Turn its mobile back on", "Turn its mobile off"], faultWhen: false },
  { key: "wifi", what: "Home backup", Icon: Wifi, states: ["None", "Connected"], verbs: ["Connect a home internet backup", "Disconnect the backup"] },
  { key: "damaged", what: "Hardware", Icon: Wrench, states: ["Working", "Damaged"], verbs: ["Drop it in water", "Replace the alarm"], faultWhen: true },
];

const WAITING_STAGES = new Set<BatteryDemo["stage"]>([
  "powering_off", "device_changed", "checking", "routing", "charging", "restarting", "reconnecting", "sending", "testing", "verifying", "confirming", "family_verifying",
]);

/** Who is speaking on each line of the flow. */
const WHO: Record<string, string> = {
  action: "At the alarm", signal: "Reached the server", insight: "Server worked out", decision: "Server decided", message: "From a person", verified: "Proof",
};

const EVENT_ICONS: Record<string, typeof Activity> = {
  action: Power, signal: Radio, insight: Activity, decision: Workflow, message: Check, verified: ShieldCheck,
};

function DeviceModel({ device, light, pluggedIn, damaged, canTest, onTest }: {
  device: Device; light: string; pluggedIn: boolean; damaged: boolean; canTest: boolean; onTest: () => void;
}) {
  const stage = useRef<HTMLDivElement>(null);

  return (
    <div
      ref={stage}
      className="demo-model-stage"
      role="group"
      aria-label="Interactive alarm"
      onPointerMove={(e) => {
        if (e.pointerType !== "mouse" || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
        const { left, width, top, height } = e.currentTarget.getBoundingClientRect();
        stage.current?.style.setProperty("--tilt-x", `${((top + height / 2 - e.clientY) / height) * 12}deg`);
        stage.current?.style.setProperty("--tilt-y", `${((e.clientX - left - width / 2) / width) * 18}deg`);
      }}
      onPointerLeave={() => {
        stage.current?.style.removeProperty("--tilt-x");
        stage.current?.style.removeProperty("--tilt-y");
      }}
    >
      <div className="demo-model-floor" aria-hidden="true" />
      <div className={cx("demo-model", device.kind === "home_unit" && "demo-model-home", damaged && "demo-model-damaged")} data-light={light}>
        <div className="demo-model-loop" />
        <div className="demo-model-shell" />
        <div className="demo-model-face">
          <i className="demo-model-led" />
          <button type="button" className="demo-model-button" aria-label="Send alarm test"
            title={canTest ? "Send a fresh alarm test" : "The alarm must reconnect before testing"}
            disabled={!canTest} onClick={onTest}>SOS</button>
          <div className="demo-model-speaker"><i /><i /><i /><i /><i /></div>
          {damaged && <span className="demo-model-crack" aria-hidden="true" />}
        </div>
        {pluggedIn && <div className="demo-model-cable" />}
      </div>
    </div>
  );
}

export function DeviceDemo({ device, s, onClose, onCase }: {
  device: Device;
  s: Snapshot;
  onClose: () => void;
  onCase: (id: number) => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const eventList = useRef<HTMLOListElement>(null);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const demo = s.battery_demos?.[device.id];
  const stage = demo?.stage;
  const recoveryCase = s.cases.find((item) => item.id === demo?.case_id);
  const rejected = stage === "awaiting_fresh_test";
  const areaBlocked = Boolean(s.manual_outage?.active && s.manual_outage.device_ids.includes(device.id));
  const defaultStatus = stage ? STAGES[stage] : { label: device.connected ? "Working normally" : "Offline",
    hint: "Do something to the alarm below, then watch what the server sees and decides." };
  const status = areaBlocked && stage === "attention" && !demo?.route && demo?.conditions?.power && !demo.conditions.damaged && !demo.conditions.low_battery ?
    { label: "Offline: area outage", hint: "End the outage from the map, or connect a home internet backup. A fresh test follows by itself." } :
    demo?.auto_test_pending ? { label: rejected ? "Old test rejected" : "Back · not proven yet", hint: "The server is asking for a fresh test." } :
    demo?.auto_receipt_pending ? { label: "Waiting for the family", hint: "The family contact is confirming the test arrived." } : defaultStatus;
  const client = s.clients.find((c) => c.id === device.client_id)!;
  const hasBackup = device.backup_route === "wifi" || device.backup_route === "ethernet";
  const activeHere = Boolean(demo && !demo.last_event_id);
  const outage = device.carrier === "Telstra" && s.outages.some((o) => o.state_now === "current" && o.postcode === client.postcode);
  const unavailable = s.manual.includes(device.id) ? "This alarm is currently being played by a linked phone." :
    !activeHere && ((!device.connected && !demo?.route) || outage) ? "Choose a checked-in alarm outside the current outage." : null;
  const conditions: DeviceConditions = demo?.conditions ?? {
    power: !["off", "powering_off", "checking"].includes(stage ?? ""), radio: true, wifi: hasBackup,
    charging: stage === "charging", low_battery: (demo?.battery_percent ?? 90) <= 10, damaged: false,
  };
  const online = demo?.conditions ? Boolean(demo.route) : Boolean(device.connected);
  const connecting = !online && (Boolean(demo?.connecting_route) || stage === "reconnecting");
  const canTest = online && (stage === "ready" || rejected);
  const connectionLabel = online ? demo?.route === "wifi" ? "Home internet backup" : "Mobile" :
    connecting ? demo?.connecting_route === "wifi" ? "Joining home backup" : "Joining mobile" : areaBlocked ? "Offline: area outage" : "Offline";
  const flat = demo?.battery_percent === 0 || (conditions.low_battery && !conditions.charging);
  // Only offer what could really happen next.
  const blocked = (key: keyof DeviceConditions): string | null =>
    conditions.damaged && key !== "damaged" ? "It is damaged: nothing else will respond until it is replaced." :
    key === "power" && flat ? "The battery is at 0%: charge it and the alarm switches itself on." : null;
  const otherNetwork = Boolean(s.manual_outage?.active && s.manual_outage.other_network_ids?.includes(device.id));
  const areaNote = otherNetwork ? "There is a Telstra outage here, but this SIM is on another network, so it is not affected." :
    !areaBlocked ? null : demo?.route === "wifi" ? "Mobile is down in this area. Its home internet backup is carrying the alarm instead." :
    hasBackup || conditions.wifi ? "Mobile is down in this area. It is switching to its home internet backup." :
    "Mobile is down in this area, and this alarm has no other way out.";
  const verified = stage === "verified" && Boolean(recoveryCase?.verified_at);
  const awaitingProof = Boolean(demo && stage !== "monitoring" && !verified);
  const light = conditions.damaged ? "damaged" : !conditions.power ? "off" : online ? "online" : connecting ? "searching" : "off";
  const waiting = Boolean((stage && WAITING_STAGES.has(stage)) || demo?.auto_test_pending || demo?.auto_receipt_pending);
  const events = demo ? s.events.filter((e) => e.device_id === device.id && e.kind !== "status" &&
    e.id >= demo.first_event_id && (!demo.last_event_id || e.id <= demo.last_event_id)).reverse() : [];
  const networkCall = s.api_log.find((r) => r.id === demo?.network_call_id);
  const progress = stage === "verified" ? 4 : stage && ["ready", "sending", "testing", "verifying", "family", "confirming", "family_verifying", "awaiting_fresh_test"].includes(stage) ? 3 :
    stage && ["off", "attention", "routing", "charging", "restarting", "reconnecting"].includes(stage) ? 2 : stage && ["checking"].includes(stage) ? 1 : 0;

  useEffect(() => {
    const el = dialog.current;
    if (!el) return;
    el.showModal();
    return () => el.close();
  }, []);

  useEffect(() => {
    const el = eventList.current;
    if (el) el.scrollTo({ top: el.scrollHeight, behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth" });
  }, [events[events.length - 1]?.id]);

  async function runAction(action: BatteryAction) {
    setError(null);
    setPending(true);
    try {
      await api.battery(device.id, action);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not reach CheckBack.");
    } finally {
      setPending(false);
    }
  }

  async function toggleCondition(key: keyof DeviceConditions) {
    setError(null);
    setPending(true);
    try {
      await api.deviceConditions(device.id, { [key]: !conditions[key] });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not update the simulated device.");
    } finally {
      setPending(false);
    }
  }

  return (
    <dialog
      ref={dialog}
      aria-labelledby="device-demo-title"
      onCancel={(e) => { e.preventDefault(); onClose(); }}
      onClick={(e) => { if (e.target === e.currentTarget) onClose(); }}
      className="demo-dialog w-[calc(100%_-_1.5rem)] max-w-[880px] overflow-auto rounded-2xl bg-white p-0 text-slate-900 shadow-2xl dark:bg-slate-950 dark:text-slate-100"
    >
      <div>
        <header className="flex items-center justify-between gap-4 border-b border-slate-200 px-5 py-3 dark:border-white/10">
          <div>
            <h2 id="device-demo-title" className="text-lg font-semibold tracking-tight">{client.name}'s alarm</h2>
            <p className="mt-0.5 text-sm text-slate-600 dark:text-slate-400">{device.model} · {client.suburb} {client.postcode}</p>
          </div>
          <button type="button" autoFocus onClick={onClose} aria-label="Close device simulation" className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-white/10">
            <X size={19} />
          </button>
        </header>
        <div className="grid md:grid-cols-[320px_minmax(0,1fr)]">
          <section aria-label="Alarm controls" className="demo-device-panel px-5 pb-5 pt-4 text-white">
            <div className="flex items-center justify-between gap-2 text-sm">
              <span className="inline-flex items-center gap-1.5 text-xs text-slate-300"><Radio size={13} /> {device.carrier}</span>
              <span className={cx("inline-flex items-center gap-1 text-xs", flat ? "text-amber-200" : "text-slate-300")}>
                {conditions.charging ? <BatteryCharging size={13} /> : <BatteryLow size={13} />}
                {flat ? "Battery 0%" : "Battery charged"}
              </span>
            </div>
            <DeviceModel device={device} light={light} pluggedIn={conditions.charging} damaged={conditions.damaged}
              canTest={canTest && !pending} onTest={() => void runAction("fresh_test")} />
            <div className="border-t border-white/10 pt-3">
              <p aria-live="polite" className={cx("text-sm font-semibold", verified || (!stage && online) ? "text-emerald-200" : "text-amber-200")}>
                {waiting && <Loader2 size={13} className="mr-1.5 inline animate-spin" />}
                {stage === "attention" && conditions.damaged ? "Damaged: needs replacing" : status.label}
              </p>
              {areaNote && <p className="mt-1 rounded-md bg-white/10 px-2 py-1.5 text-[11px] leading-snug text-sky-100">{areaNote}</p>}
              <p className="mb-3 mt-1 min-h-8 text-xs leading-relaxed text-slate-300">{shortAction(stage === "attention" ? recoveryCase?.next_action || status.hint : status.hint)}</p>
              <p className="mb-2 text-[11px] font-medium text-slate-400">Do something to the alarm</p>
              <div className="demo-controls" aria-label="Things that can happen to the alarm">
                {ACTIONS.map(({ key, what, Icon, states, verbs, faultWhen }) => {
                  const on = conditions[key];
                  const why = blocked(key);
                  const state = key === "radio" && on && areaBlocked ? "On, but no service here" : states[Number(on)];
                  return (
                    <button key={key} type="button" aria-label={`${what}: ${state}. ${verbs[Number(on)]}`} title={why || verbs[Number(on)]}
                      disabled={pending || Boolean(unavailable) || Boolean(why)} onClick={() => void toggleCondition(key)}
                      className={cx("demo-control", faultWhen === on && "demo-control-fault")}>
                      <span className="min-w-0">
                        <span className="flex items-center gap-1.5 text-[10px] font-medium uppercase tracking-wide opacity-70"><Icon size={11} />{what} · {state}</span>
                        <span className="mt-0.5 block text-[12px] font-semibold leading-tight">{verbs[Number(on)]}</span>
                      </span>
                    </button>
                  );
                })}
              </div>
              {canTest && !demo?.auto_test_pending && (
                <div className="flex flex-wrap items-center gap-2">
                  <span className="mt-2 inline-flex items-center gap-1.5 text-xs font-medium text-emerald-200"><Radio size={14} /> {demo?.auto_test_pending ? "Automatic test queued" : "Press SOS above"}</span>
                </div>
              )}
              {stage === "ready" && <details className="mt-2 text-[11px] text-slate-400"><summary className="cursor-pointer">Advanced test</summary>
                <button type="button" disabled={pending} onClick={() => void runAction("replay_test")} className="mt-2 rounded-md border border-white/15 px-2 py-1.5 text-slate-300 hover:bg-white/10">Replay old test</button>
              </details>}
              {unavailable && <p className="mt-2 text-xs text-amber-200">{unavailable}</p>}
              {error && <p role="alert" className="mt-2 text-sm text-amber-200">{error}</p>}
            </div>
          </section>
          <section aria-labelledby="device-flow-title" className="flex min-w-0 flex-col px-5 pb-4 pt-4">
            <div className="flex items-center gap-2">
              <Workflow size={18} className="text-brand-dark" />
              <h3 id="device-flow-title" className="font-semibold">What the server sees and does</h3>
              <span className="ml-auto rounded-full bg-slate-100 px-2 py-1 text-[10px] font-medium text-slate-500 dark:bg-white/10 dark:text-slate-400">Simulated device</span>
            </div>
            <ol aria-label="Recovery progress" className="mt-3 grid grid-cols-5 gap-1">
              {["Noticed", "Cause", "Fix", "Fresh test", "Proven"].map((label, index) => <li key={label} aria-current={index === progress ? "step" : undefined}
                className={cx("border-t-2 pt-1 text-center text-[10px] font-medium", stage && index <= progress ? "border-emerald-500 text-emerald-700 dark:text-emerald-300" : "border-slate-200 text-slate-400 dark:border-white/10")}>{label}</li>)}
            </ol>
            <dl aria-live="polite" className="mt-3 grid grid-cols-2 gap-2">
              <div className={cx("rounded-lg border px-3 py-2 transition-colors duration-300", online ? "border-emerald-500/30 bg-protected-soft" : "border-slate-200 dark:border-white/15")}>
                <dt className="flex items-center gap-1.5 text-xs font-medium text-slate-600 dark:text-slate-400"><Radio size={13} /> Connection</dt>
                <dd className={cx("mt-1 flex items-center gap-2 text-sm font-semibold", online ? "text-protected-ink" : connecting ? "text-person-ink" : "text-slate-600 dark:text-slate-400")}>
                  <span aria-hidden="true" className={cx("h-2 w-2 shrink-0 rounded-full transition-colors duration-300", online ? "bg-emerald-500 shadow-[0_0_8px_#10b98188]" : connecting ? "animate-pulse bg-amber-400" : "bg-slate-400")} />
                  {connectionLabel}
                </dd>
              </div>
              <div className={cx("rounded-lg border px-3 py-2", verified ? "border-emerald-500/30 bg-protected-soft text-protected-ink" : awaitingProof ? "border-amber-500/40 bg-person-soft text-person-ink" : "border-slate-200 dark:border-white/15")}>
                <dt className="flex items-center gap-1.5 text-xs font-medium"><ShieldCheck size={13} /> Would an alarm get through?</dt>
                <dd className="mt-1 text-sm font-semibold">{verified ? "Proven by a fresh test" : rejected ? "Old test rejected" : awaitingProof ? "Not proven yet" : stage === "monitoring" ? "Nothing to recover" : "Working"}</dd>
              </div>
            </dl>
            {demo && <DeviceDiagnosis deviceId={device.id} version={s.version} ranked />}
            {events.length === 0 ? (
              <div className="my-5 flex min-h-32 flex-1 flex-col justify-center rounded-xl border border-dashed border-slate-300 bg-slate-50 px-4 py-5 dark:border-white/15 dark:bg-white/5">
                <p className="text-sm font-medium">Do something to the alarm on the left.</p>
                <p className="mt-1 text-xs text-slate-600 dark:text-slate-400">Each line here is what reached the server, what it worked out, and what it did about it.</p>
              </div>
            ) : (
              <ol ref={eventList} role="log" aria-live="polite" className="demo-flow my-3 max-h-[380px] min-h-28 flex-1 space-y-3 overflow-auto pr-2">
                {events.map((e) => {
                  const Icon = EVENT_ICONS[e.kind] ?? Activity;
                  const origin = e.source === "Network Availability" && networkCall ? sourceBadge(networkCall.mode) : null;
                  const message = flowMessage(e);
                  return (
                    <li key={e.id} className="demo-flow-event relative flex items-start gap-3 pb-1.5">
                      <span className={cx("relative grid h-8 w-8 shrink-0 place-items-center rounded-full", e.kind === "verified" ? "bg-protected-soft text-protected-ink" : "bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300")}>
                        <Icon size={15} />
                      </span>
                      <div className="min-w-0 flex-1 pt-0.5">
                        <p title={e.text} className="text-[13px] font-medium leading-snug text-slate-800 dark:text-slate-200">{message.title}</p>
                        {message.detail && <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">{message.detail}</p>}
                        <div className="mt-1.5 flex flex-wrap items-center gap-1.5">
                          <SourceChip source={e.source} />
                          {origin && <span className={cx("rounded px-1.5 py-0.5 text-[10px] font-medium", origin.cls)}>{networkCall?.method} · {origin.label}</span>}
                          <span className="text-[10px] font-medium text-slate-400">{WHO[e.kind] ?? ""}</span>
                        </div>
                      </div>
                      <time dateTime={e.ts} className="pt-1 text-[11px] tabular-nums text-slate-500 dark:text-slate-400">{e.ts.slice(11, 19)}</time>
                    </li>
                  );
                })}
              </ol>
            )}
            {stage === "family" && (
              <div className="mb-3 rounded-lg border border-emerald-500/30 bg-protected-soft px-3 py-2.5">
                <p className="text-xs font-medium text-protected-ink">Test sent to {client.contact_name || "family contact"}</p>
                <button type="button" disabled={pending} onClick={() => void runAction("confirm_receipt")}
                  className="mt-2 inline-flex h-8 items-center gap-1.5 rounded-md bg-emerald-700 px-2.5 text-xs font-medium text-white hover:bg-emerald-800 disabled:opacity-50">
                  {pending ? <Loader2 size={13} className="animate-spin" /> : <Check size={13} />} Confirm receipt
                </button>
              </div>
            )}
            <div className="mt-auto flex flex-wrap items-center justify-between gap-2 border-t border-slate-200 pt-3 text-xs text-slate-600 dark:border-white/10 dark:text-slate-400">
              <span>Recipient · {client.monitoring === "family" ? client.contact_name || "Family contact" : "Monitoring centre"}</span>
              {demo?.case_id && <button onClick={() => onCase(demo.case_id!)} className="rounded px-1 py-1 font-semibold text-brand-dark hover:underline">Open recovery case</button>}
            </div>
          </section>
        </div>
      </div>
    </dialog>
  );
}
