import { ArrowLeft, ArrowRight, CheckCircle2, Loader2, MapPin, Radio, Send, Wand2 } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { LogoMark } from "../components/Brand";
import { Counters } from "../components/Counters";
import { FleetMap } from "../components/FleetMap";
import { PhoneLinks } from "../components/PhoneLinks";
import { ProofView } from "../components/ProofView";
import { api } from "../lib/api";
import { cx, hhmm, sourceBadge } from "../lib/format";
import { useLive } from "../lib/live";
import type { Snapshot } from "../lib/types";

type Step = {
  id: string;
  beat: "Problem" | "Idea" | "Demonstrate" | "Value" | "Scale";
  title: string;
  chapter?: "before" | "outage" | "ken" | "restore" | "recovery" | "proof";
  speed?: number; // demo clock speed while on this step; 0 = paused
};

const STEPS: Step[] = [
  { id: "problem", beat: "Problem", title: "The network comes back. Do the alarms?" },
  { id: "idea", beat: "Idea", title: "Imagine if every alarm had to prove it works" },
  { id: "before", beat: "Demonstrate", title: "A normal afternoon in Footscray", chapter: "before", speed: 0 },
  { id: "outage", beat: "Demonstrate", title: "Telstra reports an outage", chapter: "outage", speed: 30 },
  { id: "ken", beat: "Demonstrate", title: "Three Telstra APIs change one decision", chapter: "ken", speed: 0 },
  { id: "restore", beat: "Demonstrate", title: "Service is back. Are the alarms?", chapter: "restore", speed: 60 },
  { id: "recovery", beat: "Demonstrate", title: "Arthur's pendant is still stuck", chapter: "recovery", speed: 0 },
  { id: "proof", beat: "Value", title: "Same outage, three ways", chapter: "proof", speed: 0 },
  { id: "scale", beat: "Scale", title: "Start with one provider. Then every safety device.", speed: 0 },
];
const BEATS = ["Problem", "Idea", "Demonstrate", "Value", "Scale"] as const;

function Signal({ api: name, says, mode }: { api: string; says: string; mode?: string }) {
  const badge = mode ? sourceBadge(mode) : null;
  return (
    <div className="rounded-xl bg-white/5 p-3.5 ring-1 ring-white/10">
      <div className="flex items-center gap-2 text-[12px] font-semibold uppercase tracking-wide text-emerald-300">
        <Radio size={13} /> {name}
        {badge && <span className={cx("ml-auto rounded px-1.5 py-0.5 text-[10px] normal-case tracking-normal", badge.cls)}>{badge.label}</span>}
      </div>
      <div className="mt-1 text-[15px] text-white">{says}</div>
    </div>
  );
}

function Focus({ step, s }: { step: Step; s: Snapshot }) {
  const lastNa = s.api_log.find((r) => r.api === "Network Availability");
  const lost = s.events.filter((e) => e.source === "Loss of Connectivity" && e.kind === "signal").length;
  const ken = s.cases.find((c) => c.device_id === "D104");
  const arthurDev = s.devices.find((d) => s.clients.find((c) => c.id === d.client_id)?.spotlight === "B");
  const arthur = arthurDev && s.cases.find((c) => c.device_id === arthurDev.id);
  const lv = s.location_checks.find((x) => x.device_id === "D104");
  const [busy, setBusy] = useState(false);
  const run = async (fn: () => Promise<unknown>) => {
    setBusy(true);
    try { await fn(); } finally { setBusy(false); }
  };

  if (step.id === "before") {
    const nv = s.devices.filter((d) => d.carrier !== "Telstra").length;
    return (
      <div className="space-y-3">
        <p className="text-lg text-slate-200">One alarm provider's clients in Footscray. Most alarms are on Telstra SIMs; {nv} are on another network.</p>
        <Signal api="Loss of Connectivity" says={`Every Telstra alarm SIM is subscribed for loss events.`} mode={s.api_log.find((r) => r.api === "Loss of Connectivity")?.mode} />
        <p className="text-sm text-slate-400">All people and alarms are synthetic. Every Telstra answer is a real sandbox response (live or recorded).</p>
      </div>
    );
  }
  if (step.id === "outage") {
    return (
      <div className="space-y-3">
        <Signal api="Network Availability" says={`${s.scenario.technology} outage in ${s.scenario.suburb} ${s.scenario.postcode} since ${hhmm(s.scenario.outage_start)} (${s.scenario.root_cause}).`} mode={lastNa?.mode} />
        <Signal api="Loss of Connectivity" says={`${lost} alarm SIMs dropped off the network. CheckBack knows exactly which ones.`} mode="simulated" />
        <Signal api="Location Verification" says="Mobile pendants: is each one inside the outage area? Yes for all but two." mode={s.api_log.find((r) => r.api === "Location Verification")?.mode} />
      </div>
    );
  }
  if (step.id === "ken") {
    return (
      <div className="space-y-3">
        <Signal api="Loss of Connectivity" says={`Ken's pendant goes silent at ${hhmm(ken?.opened_at)}, during the outage.`} mode="simulated" />
        <Signal api="Location Verification" says={`Is Ken in the outage area? ${lv?.verificationResult === "FALSE" ? "FALSE." : (lv?.verificationResult ?? "checking…")}`} mode={s.api_log.find((r) => r.api === "Location Verification")?.mode} />
        <Signal api="Location Retrieval" says={ken?.search_area ? `Somewhere near ${ken.search_area.suburb.toLowerCase().replace(/\b\w/g, (x) => x.toUpperCase())} (an area, not a point).` : "Where is the pendant?"} mode={s.api_log.find((r) => r.api === "Location Retrieval")?.mode} />
        <div className="rounded-xl bg-rose-500/15 p-3.5 text-[15px] text-rose-100 ring-1 ring-rose-400/40">
          <b>Decision:</b> no outage where Ken is, so his silence isn't explained. Without these APIs he'd wait hours with everyone else. <b>A person calls his wife now.</b>
        </div>
      </div>
    );
  }
  if (step.id === "restore") {
    return (
      <div className="space-y-3">
        <Signal api="Network Availability" says={`Service restored in ${s.scenario.suburb} at ${hhmm(s.scenario.outage_end)}.`} mode={lastNa?.mode} />
        <p className="text-lg text-slate-200">Reconnecting isn't enough. CheckBack's rule: an alarm is protected only when a <b className="text-white">fresh test sent after service returned</b> has reached its recipient.</p>
        <p className="text-sm text-slate-400">Watch the counters: most alarms prove themselves; stuck SIMs get a paced network nudge or a command; the rest go to named people.</p>
      </div>
    );
  }
  if (step.id === "recovery" && arthurDev) {
    const done = arthur && ["verified", "closed"].includes(arthur.status);
    const draft = arthur?.owner === "Operator: approve text";
    const client = s.clients.find((c) => c.id === arthurDev.client_id)!;
    return (
      <div className="space-y-3">
        {done ? (
          <div className="flex items-center gap-3 rounded-xl bg-emerald-500/15 p-4 text-emerald-100 ring-1 ring-emerald-400/50">
            <CheckCircle2 size={36} className="text-emerald-300" />
            <div><div className="text-xl font-semibold text-white">Arthur is protected.</div><div>{arthur?.fixed_by}</div></div>
          </div>
        ) : (
          <>
            <p className="text-lg text-slate-200">{arthur?.next_action || "Waiting for the recovery ladder…"}</p>
            <div className="flex flex-wrap gap-2">
              {draft && (
                <button disabled={busy} onClick={() => run(() => api.approveFamilyText(arthur!.id))} className="inline-flex items-center gap-2 rounded-xl bg-white px-4 py-2.5 font-semibold text-ink disabled:opacity-50">
                  <Send size={16} /> Approve the text to Sam
                </button>
              )}
              <button disabled={busy} onClick={() => run(async () => { await api.twinAutocomplete(arthurDev.id); await api.speed(60); })} className="inline-flex items-center gap-2 rounded-xl bg-white/10 px-4 py-2.5 text-white ring-1 ring-white/20 hover:bg-white/15 disabled:opacity-50">
                <Wand2 size={16} /> No phones? Simulate it
              </button>
            </div>
          </>
        )}
        <div className="rounded-xl bg-white p-3">
          <PhoneLinks deviceId={arthurDev.id} name="Arthur" contact={client.contact_name} family manual={s.manual} />
        </div>
      </div>
    );
  }
  return null;
}

function Story({ step }: { step: Step }) {
  if (step.id === "problem") {
    return (
      <div className="mx-auto max-w-4xl space-y-8 text-center">
        <div className="text-[clamp(2.5rem,7vw,5.5rem)] font-semibold leading-none tracking-tight text-white">
          Call <span className="text-emerald-400">every</span> customer.
        </div>
        <p className="text-xl text-slate-300">
          That's what alarm providers told us they do after a mobile outage, because the network coming back doesn't mean each personal alarm did. Some need a restart. Some need a visit. Today nobody knows which until the daily test.
        </p>
        <p className="text-sm text-slate-500">Source: our conversations with Australian personal-alarm providers. Telstra told the Senate in July 2026 that alarms look like "ordinary data connections" to the network.</p>
      </div>
    );
  }
  if (step.id === "idea") {
    return (
      <div className="mx-auto max-w-4xl space-y-6 text-center">
        <div className="text-[clamp(2rem,5vw,4rem)] font-semibold leading-tight text-white">
          Imagine if every alarm had to <span className="text-emerald-400">prove</span> it works,
          and every one that doesn't had a <span className="text-emerald-400">named person</span> on it.
        </div>
        <p className="text-xl text-slate-300">Telstra's APIs can tell you why a device went quiet. CheckBack makes sure the people relying on those devices are protected again.</p>
        <div className="flex flex-wrap justify-center gap-2 pt-2 text-sm">
          {["Signal", "Insight", "Decision", "Action", "Verify"].map((x, i) => (
            <span key={x} className="rounded-full bg-white/10 px-4 py-1.5 text-white">{i + 1}. {x}</span>
          ))}
        </div>
      </div>
    );
  }
  return (
    <div className="mx-auto grid max-w-5xl gap-6 md:grid-cols-2">
      <div className="space-y-4">
        <h3 className="text-sm font-semibold uppercase tracking-wide text-emerald-300">From → to</h3>
        {[
          ["Providers", "calling everyone and waiting a day", "calling the few named people, within minutes"],
          ["Families", "not knowing", "a text that says exactly what to do"],
          ["Telstra", "alarms look like ordinary data", "a reason to put life-safety fleets on Telstra"],
        ].map(([who, from, to]) => (
          <div key={who} className="rounded-xl bg-white/5 p-4 ring-1 ring-white/10">
            <div className="font-semibold text-white">{who}</div>
            <div className="text-slate-300">from <s className="text-slate-500">{from}</s> to <b className="text-emerald-300">{to}</b></div>
          </div>
        ))}
      </div>
      <div className="space-y-4">
        <h3 className="text-sm font-semibold uppercase tracking-wide text-emerald-300">Scale, starting small</h3>
        <div className="rounded-xl bg-white/5 p-4 ring-1 ring-white/10 text-slate-200">
          <b className="text-white">Pilot ask:</b> one Victorian monitoring provider, three postcodes, a three-month shadow pilot. CheckBack runs beside their current process; nothing is switched off.
        </div>
        <div className="rounded-xl bg-white/5 p-4 ring-1 ring-white/10 text-slate-200">
          <b className="text-white">Then:</b> every personal-alarm and lone-worker fleet on mobile SIMs, then any safety device where "back online" isn't the same as "working".
        </div>
        <div className="rounded-xl bg-white/5 p-4 ring-1 ring-white/10 text-slate-200">
          <b className="text-white">For Telstra:</b> four network APIs called on every outage, plus SIMs that move to Telstra because only there recovery is proven in minutes.
        </div>
      </div>
    </div>
  );
}

export default function Judge() {
  const { data: s } = useLive<Snapshot>("console", "", api.state);
  // ?step=ken opens a moment directly (presenters, video recording).
  const [i, setI] = useState(() => Math.max(0, STEPS.findIndex((x) => x.id === new URLSearchParams(location.search).get("step"))));
  const [moving, setMoving] = useState(false);
  const step = STEPS[i];
  const entered = useRef<string>("");

  const go = useCallback(async (to: number) => {
    const next = STEPS[Math.max(0, Math.min(STEPS.length - 1, to))];
    setI(STEPS.indexOf(next));
    if (!next.chapter || entered.current === next.id) return;
    entered.current = next.id;
    setMoving(true);
    try {
      await api.pause();
      await api.chapter(next.chapter);
      if (next.speed) {
        await api.speed(next.speed);
        await api.play();
      }
    } finally {
      setMoving(false);
    }
  }, []);

  useEffect(() => {
    // Opening a demo step by link puts the system at that moment too.
    if (STEPS[i].chapter) go(i);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "ArrowRight" || e.key === " " || e.key === "PageDown") { e.preventDefault(); go(i + 1); }
      if (e.key === "ArrowLeft" || e.key === "PageUp") { e.preventDefault(); entered.current = ""; go(i - 1); }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [i, go]);

  const demo = !!step.chapter && step.id !== "proof";
  return (
    <div className="flex min-h-screen flex-col bg-gradient-to-br from-ink via-ink to-[#06211d] text-white lg:h-screen lg:overflow-hidden">
      <header className="flex flex-wrap items-center gap-4 px-6 py-4">
        <Link to="/" className="flex items-center gap-2 text-sm font-semibold"><LogoMark size={24} /> CheckBack</Link>
        <ol className="flex flex-1 flex-wrap justify-center gap-1.5 text-[12px]">
          {BEATS.map((b) => (
            <li key={b} className={cx("rounded-full px-3 py-1", step.beat === b ? "bg-emerald-400 font-semibold text-ink" : "bg-white/5 text-slate-400")}>{b}</li>
          ))}
        </ol>
        <div className="flex items-center gap-2 text-sm text-slate-400">
          {s && <span className="tabular-nums">{hhmm(s.now)}</span>}
          {s && (
            <span className={cx("rounded-full px-2 py-0.5 text-[11px]", s.mode === "live" ? "bg-emerald-500/20 text-emerald-300" : "bg-sky-500/20 text-sky-200")}>
              {s.mode === "live" ? "LIVE sandbox" : "Recorded sandbox"}
            </span>
          )}
        </div>
      </header>

      <main className="flex min-h-0 flex-1 flex-col px-6 pb-4">
        <h1 className="mb-4 text-center text-[clamp(1.5rem,3vw,2.5rem)] font-semibold tracking-tight">{step.title}</h1>
        {!s ? (
          <div className="grid flex-1 place-items-center text-slate-400"><Loader2 className="animate-spin" /></div>
        ) : demo ? (
          <div className="grid min-h-0 flex-1 gap-4 lg:grid-cols-[minmax(0,1fr)_440px]">
            <div className="flex min-h-[380px] flex-col gap-3">
              <div className="text-ink"><Counters s={s} /></div>
              <div className="relative min-h-[300px] flex-1 overflow-hidden rounded-xl text-ink">
                <FleetMap s={s} selectedCase={null} onSelectCase={() => undefined} />
                {moving && <div className="absolute inset-0 z-[500] grid place-items-center bg-ink/40"><Loader2 className="animate-spin" /></div>}
              </div>
            </div>
            <aside className="min-h-0 overflow-y-auto">
              <p className="mb-3 flex items-start gap-2 text-[15px] text-slate-300"><MapPin size={18} className="mt-0.5 shrink-0 text-emerald-400" />{s.chapters.find((c) => c.id === step.chapter)?.caption}</p>
              <Focus step={step} s={s} />
            </aside>
          </div>
        ) : step.id === "proof" ? (
          <div className="mx-auto w-full max-w-6xl overflow-y-auto"><ProofView s={s} dark /></div>
        ) : (
          <div className="grid flex-1 place-items-center"><Story step={step} /></div>
        )}
      </main>

      <footer className="flex items-center gap-3 border-t border-white/10 px-6 py-3">
        <button onClick={() => { entered.current = ""; go(i - 1); }} disabled={i === 0} className="inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm text-slate-300 hover:bg-white/10 disabled:opacity-30">
          <ArrowLeft size={16} /> Back
        </button>
        <div className="flex flex-1 justify-center gap-1.5">
          {STEPS.map((x, n) => (
            <button key={x.id} onClick={() => { entered.current = ""; go(n); }} title={x.title} className={cx("h-2 rounded-full transition-all", n === i ? "w-8 bg-emerald-400" : "w-2 bg-white/25 hover:bg-white/40")} />
          ))}
        </div>
        <button onClick={() => go(i + 1)} disabled={i === STEPS.length - 1} className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-400 px-4 py-2 text-sm font-semibold text-ink hover:bg-emerald-300 disabled:opacity-30">
          Next <ArrowRight size={16} />
        </button>
      </footer>
    </div>
  );
}
