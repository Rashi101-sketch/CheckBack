import { ArrowDown, ArrowRight, Bot, BrainCircuit, CheckCircle2, Database, Home, MonitorSmartphone, Radar, Radio, RadioTower, Smartphone, Split, Users, Wrench, Zap } from "lucide-react";
import { cx } from "../lib/format";

const APIS = [
  { name: "Network Availability", what: "Outage where, when, why; service restored", live: true },
  { name: "IoT Loss of Connectivity", what: "Which alarm SIMs dropped, and the reason", live: true },
  { name: "Location Verification", what: "Is this pendant in the outage area?", live: true },
  { name: "Location Retrieval", what: "Roughly where a silent pendant is", live: true },
];
const STAGES = [
  { icon: Radar, name: "Signal", what: "Loss events, outage records, location, provider test feed" },
  { icon: BrainCircuit, name: "Insight", what: "Explained by the outage? Really back, or just reconnected?" },
  { icon: Split, name: "Decision", what: "Recovery ladder and priority: alone, high risk, no backup" },
  { icon: Wrench, name: "Action", what: "Paced nudge, SMS command, guided restart, visit" },
  { icon: CheckCircle2, name: "Verify", what: "Only a fresh test that reached a person counts" },
];
const PEOPLE = [
  { icon: MonitorSmartphone, name: "Monitoring centre", what: "Console: queue, evidence, approvals" },
  { icon: Smartphone, name: "Family", what: "Text with approved restart steps" },
  { icon: Home, name: "Client's alarm", what: "Restart and test (phone or ESP32 in the demo)" },
  { icon: Users, name: "Provider manager", what: "Outage report: time, calls avoided" },
];

function Arrow({ className = "" }: { className?: string }) {
  return (
    <div className={cx("grid place-items-center text-slate-300 dark:text-slate-600", className)}>
      <ArrowRight className="hidden lg:block" size={22} />
      <ArrowDown className="lg:hidden" size={22} />
    </div>
  );
}

/** CheckBack architecture: Telstra network APIs → recovery engine → people. Theme-aware, no images. */
export function ArchitectureDiagram({ compact = false }: { compact?: boolean }) {
  return (
    <div className="grid items-stretch gap-3 lg:grid-cols-[1fr_auto_1.35fr_auto_1fr]">
      <section className="rounded-2xl border border-emerald-200 bg-emerald-50/60 p-4 dark:border-emerald-500/20 dark:bg-emerald-500/5">
        <div className="mb-3 flex items-center gap-2 text-[12px] font-semibold uppercase tracking-[0.12em] text-emerald-800 dark:text-emerald-300">
          <RadioTower size={15} /> Telstra network APIs
        </div>
        <div className="space-y-2">
          {APIS.map((a) => (
            <div key={a.name} className="rounded-xl bg-white p-3 ring-1 ring-emerald-100 dark:bg-slate-900 dark:ring-white/10">
              <div className="flex items-center gap-2 text-[13px] font-semibold text-ink dark:text-white">
                {a.name}
                <span className="ml-auto inline-flex items-center gap-1 rounded-full bg-emerald-100 px-1.5 py-0.5 text-[10px] font-semibold text-emerald-800 dark:bg-emerald-500/15 dark:text-emerald-300">
                  <Radio size={10} /> live
                </span>
              </div>
              {!compact && <div className="mt-0.5 text-[12px] text-slate-500 dark:text-slate-400">{a.what}</div>}
            </div>
          ))}
          <div className="rounded-xl border border-dashed border-violet-300 p-3 dark:border-violet-400/30">
            <div className="flex items-center gap-2 text-[13px] font-semibold text-violet-800 dark:text-violet-300"><Zap size={13} /> Proposed: reconnect nudge</div>
            {!compact && <div className="mt-0.5 text-[12px] text-slate-500 dark:text-slate-400">Control Center Cancel Location, paced</div>}
          </div>
        </div>
      </section>

      <Arrow />

      <section className="rounded-2xl bg-ink p-4 text-white shadow-float dark:ring-1 dark:ring-white/10">
        <div className="mb-3 flex items-center gap-2 text-[12px] font-semibold uppercase tracking-[0.12em] text-emerald-300">
          <CheckCircle2 size={15} /> CheckBack recovery engine
        </div>
        <ol className="space-y-1.5">
          {STAGES.map((s, i) => (
            <li key={s.name} className="flex items-start gap-3 rounded-xl bg-white/5 p-2.5 ring-1 ring-white/10">
              <span className="grid h-7 w-7 shrink-0 place-items-center rounded-lg bg-emerald-400/15 text-emerald-300"><s.icon size={15} /></span>
              <span className="min-w-0">
                <span className="text-[13px] font-semibold">{i + 1}. {s.name}</span>
                {!compact && <span className="block text-[12px] text-slate-300">{s.what}</span>}
              </span>
            </li>
          ))}
        </ol>
        <div className="mt-3 grid grid-cols-2 gap-2 text-[12px]">
          <div className="rounded-xl bg-fuchsia-400/10 p-2.5 ring-1 ring-fuchsia-300/20">
            <div className="flex items-center gap-1.5 font-semibold text-fuchsia-200"><Bot size={13} /> Recovery Copilot</div>
            {!compact && <div className="mt-0.5 text-slate-300">Reads and drafts only; people approve</div>}
          </div>
          <div className="rounded-xl bg-white/5 p-2.5 ring-1 ring-white/10">
            <div className="flex items-center gap-1.5 font-semibold"><Database size={13} /> Evidence log</div>
            {!compact && <div className="mt-0.5 text-slate-300">Every step, with its source</div>}
          </div>
        </div>
      </section>

      <Arrow />

      <section className="rounded-2xl border border-sky-200 bg-sky-50/60 p-4 dark:border-sky-500/20 dark:bg-sky-500/5">
        <div className="mb-3 flex items-center gap-2 text-[12px] font-semibold uppercase tracking-[0.12em] text-sky-800 dark:text-sky-300">
          <Users size={15} /> People decide
        </div>
        <div className="space-y-2">
          {PEOPLE.map((p) => (
            <div key={p.name} className="flex items-start gap-2.5 rounded-xl bg-white p-3 ring-1 ring-sky-100 dark:bg-slate-900 dark:ring-white/10">
              <p.icon size={16} className="mt-0.5 shrink-0 text-sky-700 dark:text-sky-300" />
              <div>
                <div className="text-[13px] font-semibold text-ink dark:text-white">{p.name}</div>
                {!compact && <div className="text-[12px] text-slate-500 dark:text-slate-400">{p.what}</div>}
              </div>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
