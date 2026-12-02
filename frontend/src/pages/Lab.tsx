import { Ban, BatteryWarning, Check, Code2, Cpu, Loader2, Play, RefreshCw, ShieldCheck, Sparkles, Zap } from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { useMemo, useState } from "react";
import { ApiInspector } from "../components/ApiInspector";
import { DiagnosisCard } from "../components/DiagnosisCard";
import { Toast } from "../components/Toast";
import { TopBar } from "../components/TopBar";
import { api } from "../lib/api";
import { cx, deviceGroups, GROUPS, hhmm } from "../lib/format";
import { useLive } from "../lib/live";
import type { Case, Fault, Snapshot } from "../lib/types";

const FAULTS: { id: Fault; title: string; today: string; Icon: LucideIcon; tone: string; wantsCommand?: boolean }[] = [
  { id: "stale_session", title: "Stale session", Icon: RefreshCw, tone: "text-blue-600 dark:text-blue-300",
    today: "The network still holds an old data session and nothing flows through it. Today: a call, and \"please switch it off and on\"." },
  { id: "app_hung", title: "Alarm software hung", Icon: Cpu, tone: "text-amber-600 dark:text-amber-300", wantsCommand: true,
    today: "The modem is back on the network but the alarm says nothing. Today: nobody knows until the daily test." },
  { id: "sim_suspended", title: "SIM suspended", Icon: Ban, tone: "text-violet-600 dark:text-violet-300",
    today: "The plan lapsed or the SIM was barred. Today: the customer restarts an alarm that can never come back." },
  { id: "powered_off", title: "Switched off or flat", Icon: BatteryWarning, tone: "text-orange-600 dark:text-orange-300",
    today: "It detached cleanly and never returned. Today: the same restart script as every other fault." },
];

function Json({ value }: { value: unknown }) {
  return <pre className="max-h-64 overflow-auto rounded-lg bg-slate-950 p-3 text-[11px] leading-relaxed text-emerald-100">{JSON.stringify(value, null, 2)}</pre>;
}

function LabCase({ c, s, onError }: { c: Case; s: Snapshot; onError: (m: string) => void }) {
  const device = s.devices.find((d) => d.id === c.device_id)!;
  const client = s.clients.find((x) => x.id === device.client_id)!;
  const [busy, setBusy] = useState<string | null>(null);
  const [refusal, setRefusal] = useState<{ status: number; body: Record<string, unknown> } | null>(null);
  const [report, setReport] = useState<unknown>(null);
  const v = c.diagnosis!;
  const group = GROUPS[c.group];
  const open = c.group !== "protected";
  const run = async (name: string, fn: () => Promise<void>) => {
    setBusy(name);
    try { await fn(); } catch (e) { onError((e as Error).message); } finally { setBusy(null); }
  };
  const fixedByPerson = v.code === "SIM_BLOCKED" ? "SIM reactivated with Telstra" : v.action === "guided_charge" ? "They charged it and switched it on" : "They did it";
  return (
    <article className="animate-fadeUp rounded-2xl bg-white p-4 shadow-card ring-1 ring-slate-200/70 dark:bg-slate-900 dark:ring-white/10">
      <header className="mb-3 flex flex-wrap items-center gap-x-3 gap-y-1">
        <div className="grid h-10 w-10 place-items-center rounded-full text-base font-semibold text-white" style={{ background: group.hex }}>{client.name[0]}</div>
        <div className="min-w-0 flex-1">
          <h2 className="text-lg font-semibold leading-tight text-ink dark:text-white">{client.name}, {client.age}</h2>
          <p className="text-[12px] text-slate-500 dark:text-slate-400">{device.model} · silent since {hhmm(c.opened_at)}{c.reason_text ? ` · Telstra: ${c.reason_text} (code ${c.reason_code})` : ""}</p>
        </div>
        <span className={cx("rounded-full px-3 py-1 text-[13px] font-semibold", group.bg, group.text)}>
          {open ? c.status_label : `Protected ${hhmm(c.verified_at)}`}
        </span>
      </header>

      <DiagnosisCard v={v} big />

      <div className={cx("mt-3 flex flex-wrap items-center gap-2 rounded-xl px-3.5 py-2.5 text-[14px]", open ? "bg-slate-50 text-slate-700 dark:bg-white/5 dark:text-slate-200" : "bg-protected-soft text-protected-ink")}>
        {open ? <Loader2 size={16} className="animate-spin text-slate-400" /> : <ShieldCheck size={18} />}
        <span className="min-w-0 flex-1 font-medium">
          {open ? c.next_action : `Proof: a fresh test reached its recipient at ${hhmm(c.verified_at)} (${c.fixed_by}).`}
        </span>
        {c.owner && open && <span className="rounded bg-white px-2 py-0.5 text-[12px] font-medium text-slate-700 ring-1 ring-slate-200 dark:bg-slate-900 dark:text-slate-200 dark:ring-white/10">{c.owner}</span>}
      </div>

      <div className="mt-3 flex flex-wrap gap-2">
        {open && (v.customer_contact || v.code === "SIM_BLOCKED") && (
          <button disabled={!!busy} onClick={() => run("fix", async () => { await api.fault(device.id, "clear"); })}
            className="inline-flex items-center gap-1.5 rounded-lg bg-ink px-3 py-2 text-[13px] font-medium text-white disabled:opacity-50 dark:bg-white dark:text-ink">
            <Check size={14} /> {fixedByPerson}
          </button>
        )}
        {open && v.action !== "nudge" && (
          <button disabled={!!busy} onClick={() => run("reconnect", async () => setRefusal(await api.reconnect("+" + device.msisdn)))}
            className="inline-flex items-center gap-1.5 rounded-lg bg-white px-3 py-2 text-[13px] font-medium text-slate-700 ring-1 ring-slate-200 hover:bg-slate-50 disabled:opacity-50 dark:bg-slate-900 dark:text-slate-200 dark:ring-white/10">
            <RefreshCw size={14} /> Try a network reconnect anyway
          </button>
        )}
        <button disabled={!!busy} onClick={() => run("triage", async () => setReport(report ? null : await api.triage(device.msisdn)))}
          className="inline-flex items-center gap-1.5 rounded-lg bg-white px-3 py-2 text-[13px] font-medium text-slate-700 ring-1 ring-slate-200 hover:bg-slate-50 disabled:opacity-50 dark:bg-slate-900 dark:text-slate-200 dark:ring-white/10">
          <Code2 size={14} /> {report ? "Hide the API answer" : "What a monitoring platform gets"}
        </button>
      </div>

      {refusal && (
        <div className="mt-3 rounded-xl border border-violet-200 bg-violet-50 p-3 dark:border-violet-500/20 dark:bg-violet-500/5">
          <p className="mb-2 flex flex-wrap items-center gap-2 text-[13px] font-semibold text-violet-900 dark:text-violet-200">
            <span className={cx("rounded px-1.5 py-0.5 font-mono text-[12px]", refusal.status === 202 ? "bg-emerald-100 text-emerald-800" : "bg-rose-100 text-rose-800")}>{refusal.status}</span>
            POST /api/proposed/reconnect/v0/requests
            <span className="font-normal text-violet-700 dark:text-violet-300">{refusal.status === 202 ? "accepted and queued" : "refused, and the refusal says why"}</span>
          </p>
          <Json value={refusal.body} />
        </div>
      )}
      {report !== null && (
        <div className="mt-3">
          <p className="mb-1.5 text-[12px] font-medium text-slate-500 dark:text-slate-400">POST /api/v1/triage · read-only: the SIM record, the session and the verdict in one call</p>
          <Json value={report} />
        </div>
      )}
    </article>
  );
}

export default function Lab() {
  const { data: s, connected, error } = useLive<Snapshot>("console", "", api.state);
  const [toast, setToast] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [inspector, setInspector] = useState(false);

  const cases = useMemo(() => (s ? s.cases.filter((c) => c.diagnosis && !c.outage_id && c.opened_at > s.scenario.outage_end).sort((a, b) => b.id - a.id) : []), [s]);
  const eligible = useMemo(() => {
    if (!s) return [];
    const groups = deviceGroups(s);
    return s.devices.filter((d) => {
      const view = groups.get(d.id);
      const demo = s.battery_demos?.[d.id];
      return d.carrier === "Telstra" && d.connected && (!view?.case || view.group === "protected")
        && !s.manual.includes(d.id) && !(demo && !demo.last_event_id);
    });
  }, [s]);

  if (!s) return <div className="min-h-screen bg-paper"><TopBar s={null} connected={connected} /><p className="p-10 text-center text-sm text-slate-500">{error || "Connecting to CheckBack…"}</p></div>;

  const ready = !s.config.operations && !s.manual_outage?.active && s.outages.some((o) => o.postcode === s.scenario.postcode && o.state_now === "ended");
  const act = async (name: string, fn: () => Promise<unknown>) => {
    setBusy(name);
    try { await fn(); } catch (e) { setToast((e as Error).message); } finally { setBusy(null); }
  };
  const stage = () => act("stage", async () => { await api.chapter("proof"); await api.speed(60); await api.play(); });
  const breakOne = (fault: Fault, wantsCommand?: boolean) => act(fault, async () => {
    const used = new Set(cases.map((c) => c.device_id));
    const pool = eligible.filter((d) => !used.has(d.id));
    const pick = (wantsCommand ? pool.find((d) => d.model.includes("SMS")) : pool.find((d) => !d.model.includes("SMS"))) || pool[0] || eligible[0];
    if (!pick) throw new Error("No working alarm is free to break right now.");
    await api.fault(pick.id, fault);
  });

  const noCall = cases.filter((c) => !c.diagnosis!.customer_contact).length;
  const proven = cases.filter((c) => c.group === "protected").length;
  const saved = cases.reduce((n, c) => n + c.diagnosis!.skipped.reduce((m, x) => m + (x.minutes || 0), 0), 0);

  return (
    <div className="min-h-screen bg-paper">
      <TopBar s={s} connected={connected} onInspector={() => setInspector(true)} />
      <main className="mx-auto max-w-[1500px] p-4 lg:p-6">
        <div className="mb-5 flex flex-wrap items-end gap-4">
          <div className="min-w-0 flex-1">
            <p className="text-[12px] font-semibold uppercase tracking-widest text-brand-dark">Fault lab · any day, no outage needed</p>
            <h1 className="font-display text-4xl leading-tight text-ink dark:text-white lg:text-5xl">An alarm goes silent. Whose problem is it?</h1>
            <p className="mt-2 max-w-3xl text-[15px] text-slate-600 dark:text-slate-300">
              Providers told us they ring the customer and ask them to restart it, whatever the cause. Break a working alarm the way real ones break.
              CheckBack reads the network, names the cause, and takes the one step that can work.
            </p>
          </div>
          <div className="grid grid-cols-4 gap-2 text-center">
            {[["Diagnosed", cases.length], ["Nobody called", noCall], ["Proven back", proven], ["Min not wasted", saved]].map(([label, n]) => (
              <div key={label} className="rounded-xl bg-white px-4 py-2.5 shadow-card ring-1 ring-slate-200/70 dark:bg-slate-900 dark:ring-white/10">
                <div className="text-2xl font-semibold tabular-nums text-ink dark:text-white">{n}</div>
                <div className="text-[10px] font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">{label}</div>
              </div>
            ))}
          </div>
        </div>

        {!ready ? (
          <div className="mx-auto max-w-xl rounded-2xl bg-white p-8 text-center shadow-card ring-1 ring-slate-200/70 dark:bg-slate-900 dark:ring-white/10">
            <Sparkles className="mx-auto text-brand-dark" size={28} />
            <h2 className="mt-3 text-xl font-semibold text-ink dark:text-white">{s.config.operations ? "The lab is a demo control" : "Set the stage"}</h2>
            <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">
              {s.config.operations ? "Operations mode runs on real signals, so nothing here can be broken on purpose."
                : "The lab is about a silence that no outage explains. This plays the Footscray outage to its end, so the area is healthy and every alarm is working again."}
            </p>
            {!s.config.operations && (
              <button onClick={stage} disabled={!!busy} className="mt-5 inline-flex items-center gap-2 rounded-xl bg-ink px-5 py-3 text-sm font-semibold text-white disabled:opacity-50 dark:bg-white dark:text-ink">
                {busy === "stage" ? <Loader2 size={16} className="animate-spin" /> : <Play size={16} />} Run the outage to its end
              </button>
            )}
          </div>
        ) : (
          <div className="grid gap-5 lg:grid-cols-[340px_minmax(0,1fr)]">
            <aside className="space-y-3 lg:sticky lg:top-20 lg:self-start">
              <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">Break an alarm · {eligible.length} working</p>
              {FAULTS.map((f) => (
                <button key={f.id} disabled={!!busy} onClick={() => breakOne(f.id, f.wantsCommand)}
                  className="group block w-full rounded-2xl bg-white p-4 text-left shadow-card ring-1 ring-slate-200/70 transition hover:-translate-y-0.5 hover:ring-ink/30 disabled:opacity-60 dark:bg-slate-900 dark:ring-white/10 dark:hover:ring-white/30">
                  <span className="flex items-center gap-2.5">
                    <f.Icon size={20} className={f.tone} />
                    <span className="flex-1 text-base font-semibold text-ink dark:text-white">{f.title}</span>
                    {busy === f.id ? <Loader2 size={16} className="animate-spin text-slate-400" /> : <Zap size={16} className="text-slate-300 transition group-hover:text-brand-coral" />}
                  </span>
                  <span className="mt-1.5 block text-[13px] leading-snug text-slate-600 dark:text-slate-300">{f.today}</span>
                </button>
              ))}
              <p className="px-1 text-[11px] leading-relaxed text-slate-400">
                The alarms and the network's answers are simulated, in the documented format of Telstra's IoT Connectivity Service and Cisco Control Center session APIs.
                The rules, the reconnect API and its refusals are the real code.
              </p>
            </aside>
            <section className="space-y-4">
              {cases.length === 0 && (
                <div className="rounded-2xl border-2 border-dashed border-slate-300 p-12 text-center text-slate-500 dark:border-white/15 dark:text-slate-400">
                  Pick a fault on the left. Every alarm here is working, so nothing is on the list yet.
                </div>
              )}
              {cases.map((c) => <LabCase key={c.id} c={c} s={s} onError={setToast} />)}
            </section>
          </div>
        )}
      </main>
      {inspector && <ApiInspector s={s} onClose={() => setInspector(false)} />}
      <Toast message={toast} onDone={() => setToast(null)} />
    </div>
  );
}
