import { ArrowLeft, ArrowRight, CheckCircle2, Loader2, PhoneCall, Radio, Send, ShieldCheck, Wand2, X } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { Brand, ThemeToggle } from "../components/Brand";
import { Counters } from "../components/Counters";
import { FleetMap } from "../components/FleetMap";
import { PhoneLinks } from "../components/PhoneLinks";
import { CityScene, HomeScene, StatusDot } from "../components/Scenes";
import { ThreeWays } from "../components/ThreeWays";
import { api } from "../lib/api";
import { cx, hhmm, sourceBadge } from "../lib/format";
import { useLive } from "../lib/live";
import type { Case, Message, Snapshot } from "../lib/types";

type Beat = {
  id: "problem" | "idea" | "outage" | "ken" | "restore" | "recovery" | "proof" | "scale";
  label: string;
  stage: "Problem" | "Idea" | "Demonstrate" | "Value" | "Scale";
  chapter?: "before" | "outage" | "ken" | "restore" | "recovery" | "proof";
  speed?: number; // demo clock speed on this beat; 0 = paused
};

const BEATS: Beat[] = [
  { id: "problem", label: "Meet Arthur", stage: "Problem", chapter: "before", speed: 0 },
  { id: "idea", label: "Imagine if", stage: "Idea" },
  { id: "outage", label: "The outage", stage: "Demonstrate", chapter: "outage", speed: 30 },
  { id: "ken", label: "Ken", stage: "Demonstrate", chapter: "ken", speed: 0 },
  { id: "restore", label: "Service back", stage: "Demonstrate", chapter: "restore", speed: 60 },
  { id: "recovery", label: "Arthur", stage: "Demonstrate", chapter: "recovery", speed: 0 },
  { id: "proof", label: "Proof", stage: "Value", chapter: "proof", speed: 0 },
  { id: "scale", label: "Pilot", stage: "Scale" },
];

interface FamilyView { messages: Message[]; case: Case | null; twin: { online: boolean; restarting: boolean } }

function Signal({ api: name, says, mode }: { api: string; says: string; mode?: string }) {
  const badge = mode ? sourceBadge(mode) : null;
  return (
    <div className="animate-fadeUp rounded-xl bg-white p-3.5 ring-1 ring-slate-200 dark:bg-slate-900 dark:ring-white/10">
      <div className="flex items-center gap-2 text-[11px] font-semibold uppercase tracking-wide text-brand-dark">
        <Radio size={12} /> {name}
        {badge && <span className={cx("ml-auto rounded px-1.5 py-0.5 text-[10px] normal-case tracking-normal", badge.cls)}>{badge.label}</span>}
      </div>
      <div className="mt-1 text-[15px] text-ink dark:text-white">{says}</div>
    </div>
  );
}

/** Sam's phone, with the real messages the provider sends her. */
function SamPhone({ fam }: { fam: FamilyView | null }) {
  const msgs = (fam?.messages || []).filter((m) => m.direction !== "draft").slice(-4);
  return (
    <div className="mx-auto w-full max-w-[260px] rounded-[2rem] bg-ink p-2 shadow-float">
      <div className="rounded-[1.6rem] bg-slate-50 p-3 dark:bg-slate-900">
        <div className="mb-2 text-center text-[11px] font-semibold text-slate-500 dark:text-slate-400">Sam · Arthur's daughter</div>
        <div className="min-h-[120px] space-y-1.5">
          {msgs.length === 0 && <div className="pt-8 text-center text-[12px] text-slate-400">No messages</div>}
          {msgs.map((m) =>
            m.direction === "in" ? (
              <div key={m.id} className="ml-auto w-fit max-w-[85%] animate-fadeUp rounded-2xl rounded-br-md bg-checking px-2.5 py-1.5 text-[11.5px] text-white">{m.body}</div>
            ) : (
              <div key={m.id} className={cx("max-w-[92%] animate-fadeUp rounded-2xl rounded-bl-md px-2.5 py-1.5 text-[11.5px]", m.channel === "Alarm test" ? "bg-amber-100 text-amber-900" : "bg-white text-slate-800 ring-1 ring-slate-200 dark:bg-slate-800 dark:text-slate-100 dark:ring-white/10")}>
                {m.body.length > 150 ? m.body.slice(0, 150) + "…" : m.body}
              </div>
            ),
          )}
        </div>
      </div>
    </div>
  );
}

/** Today's process, as providers described it: ring every customer, one by one. */
function CallingEveryone({ names }: { names: string[] }) {
  const [n, setN] = useState(1);
  useEffect(() => {
    const t = window.setInterval(() => setN((x) => (x >= 53 ? 1 : x + 1)), 420);
    return () => window.clearInterval(t);
  }, []);
  const rows = Array.from({ length: 5 }, (_, i) => n - i).filter((x) => x > 0);
  return (
    <div className="card p-5">
      <div className="flex items-center gap-2 text-[12px] font-semibold uppercase tracking-wide text-person-ink"><PhoneCall size={14} /> Today, after every outage</div>
      <div className="mt-3 font-display text-5xl text-ink dark:text-white">Call {n} of 53</div>
      <ul className="mt-4 space-y-1.5">
        {rows.map((x, i) => (
          <li key={x} className={cx("flex items-center gap-2 rounded-lg px-3 py-2 text-[13px] transition", i === 0 ? "bg-person-soft text-person-ink" : "text-slate-500 dark:text-slate-400")}>
            <PhoneCall size={13} /> Ringing {names[(x - 1) % Math.max(1, names.length)] || "a customer"}… {i === 0 ? "" : "checked"}
          </li>
        ))}
      </ul>
      <p className="mt-3 text-[12px] text-slate-500 dark:text-slate-400">How two providers told us they check alarms after an outage. Illustration.</p>
    </div>
  );
}

export default function Story() {
  const { data: s } = useLive<Snapshot>("console", "", api.state);
  const { data: fam } = useLive<FamilyView>("family", "D102");
  const [i, setI] = useState(() => Math.max(0, BEATS.findIndex((x) => x.id === new URLSearchParams(location.search).get("step"))));
  const [moving, setMoving] = useState(false);
  const [busy, setBusy] = useState(false);
  const entered = useRef("");
  const beat = BEATS[i];

  const go = useCallback(async (to: number) => {
    const next = BEATS[Math.max(0, Math.min(BEATS.length - 1, to))];
    setI(BEATS.indexOf(next));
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
    // The left panel is Sam's phone, so the story plays Sam: CheckBack drafts her text and waits for a
    // person to approve it on screen (a real phone scanning her QR code takes the same role).
    api.twinClaim("D102", "family", true).catch(() => undefined);
    if (BEATS[i].chapter) go(i); // a ?step= link puts the system at that moment too
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (["ArrowRight", " ", "PageDown"].includes(e.key)) { e.preventDefault(); go(i + 1); }
      if (["ArrowLeft", "PageUp"].includes(e.key)) { e.preventDefault(); entered.current = ""; go(i - 1); }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [i, go]);

  const run = async (fn: () => Promise<unknown>) => { setBusy(true); try { await fn(); } finally { setBusy(false); } };

  // Live facts for the story
  const arthurDev = s?.devices.find((d) => s.clients.find((c) => c.id === d.client_id)?.spotlight === "B");
  const arthur = arthurDev && s?.cases.find((c) => c.device_id === arthurDev.id);
  const ken = s?.cases.find((c) => c.device_id === "D104");
  const lv = s?.location_checks.find((x) => x.device_id === "D104");
  const lastNa = s?.api_log.find((r) => r.api === "Network Availability");
  const outageNow = s?.outages.some((o) => o.state_now === "current");
  const arthurSafe = !!arthur && ["verified", "closed"].includes(arthur.status);
  const pendantState: "ok" | "offline" | "checking" | "restarting" = fam?.twin.restarting ? "restarting" : arthurSafe || !arthur ? "ok" : fam?.twin.online ? "checking" : "offline";
  const draft = arthur?.owner === "Operator: approve text";
  const names = (s?.clients || []).filter((c) => c.postcode === "3011").map((c) => c.name);

  const narrative: Record<Beat["id"], React.ReactNode> = {
    problem: <>Meet Arthur. He's 79, lives alone in Footscray, and his pendant is how he <em>calls for help</em>.</>,
    idea: <>Imagine if every alarm had to <em>prove</em> it works, and every one that doesn't had a <em>named person</em> on it.</>,
    outage: <>{hhmm(s?.scenario.outage_start)}. Telstra reports a mobile outage in Footscray. Arthur's pendant drops off the network. <em>He doesn't notice.</em></>,
    ken: <>Meanwhile, Ken's pendant goes silent in the city. The network says he's <em>not</em> in the outage.</>,
    restore: <>{hhmm(s?.scenario.outage_end)}. Service is back. The network is fine. <em>Are the alarms?</em></>,
    recovery: arthurSafe ? <>Arthur's pendant sends a fresh test, and Sam confirms it arrived. <em>Arthur is protected.</em></> : <>Arthur's pendant is still stuck. CheckBack drafts a text to his daughter Sam, and <em>a person approves it</em>.</>,
    proof: <>Same outage. More signals. <em>Different outcome.</em></>,
    scale: <>Start with one provider. Then <em>every safety device</em>.</>,
  };

  const wide = beat.id === "proof" || beat.id === "scale";

  if (s?.config.operations) {
    return (
      <div className="grid min-h-screen place-items-center bg-paper p-6">
        <div className="card max-w-lg p-6">
          <Brand sub={false} />
          <h1 className="mt-4 text-xl font-semibold text-ink dark:text-white">Story mode runs on the demo fleet</h1>
          <p className="mt-2 text-slate-600 dark:text-slate-300">
            This server is in operations mode, running {s.config.fleet_file}. Start it without <code>-Fleet</code> to tell the
            Footscray story, or open the <Link to="/console" className="font-medium text-brand-dark underline">recovery console</Link>.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="flex min-h-screen flex-col bg-paper lg:h-screen lg:overflow-hidden">
      <header className="flex flex-wrap items-center gap-4 border-b border-slate-200/70 px-5 py-3 dark:border-white/10">
        <Link to="/" aria-label="CheckBack home"><Brand sub={false} /></Link>
        <ol className="flex flex-1 flex-wrap items-center justify-center gap-1">
          {BEATS.map((b, n) => (
            <li key={b.id}>
              <button
                onClick={() => { entered.current = ""; go(n); }}
                className={cx("rounded-full px-3 py-1 text-[12px] transition", n === i ? "bg-ink font-semibold text-white dark:bg-white dark:text-ink" : n < i ? "text-slate-700 hover:bg-slate-900/5 dark:text-slate-300 dark:hover:bg-white/10" : "text-slate-400 hover:bg-slate-900/5 dark:hover:bg-white/10")}
              >
                {b.label}
              </button>
            </li>
          ))}
        </ol>
        <div className="flex items-center gap-2 text-[12px]">
          {s && <span className="tabular-nums text-slate-500 dark:text-slate-400">{hhmm(s.now)}</span>}
          {s && <span className={cx("rounded-full px-2 py-0.5 font-semibold", s.mode === "live" ? "bg-protected-soft text-protected-ink" : "bg-checking-soft text-checking-ink")}>{s.mode === "live" ? "LIVE sandbox" : "Recorded sandbox"}</span>}
          <ThemeToggle />
          <Link to="/console" title="Exit to the console" className="grid h-9 w-9 place-items-center rounded-full text-slate-500 ring-1 ring-slate-200 hover:bg-slate-100 dark:ring-white/15 dark:hover:bg-white/10"><X size={16} /></Link>
        </div>
      </header>

      <main className="flex min-h-0 flex-1 flex-col px-5 pb-3 pt-6">
        <div className="mx-auto mb-5 w-full max-w-[1500px]">
          <div className="eyebrow">{beat.stage}</div>
          <h1 key={beat.id} className="mt-2 max-w-5xl animate-rise font-display text-[clamp(1.9rem,3.4vw,3.1rem)] leading-[1.08] text-ink dark:text-white">{narrative[beat.id]}</h1>
        </div>

        {!s ? (
          <div className="grid flex-1 place-items-center text-slate-400"><Loader2 className="animate-spin" /></div>
        ) : wide ? (
          <div className="mx-auto w-full max-w-6xl overflow-y-auto">
            {beat.id === "proof" ? (
              <div className="grid items-start gap-5 lg:grid-cols-[1.15fr_1fr]">
                <ThreeWays s={s} />
                <div className="space-y-3">
                  {[
                    { who: "Arthur", what: arthur?.fixed_by ? `Protected: ${arthur.fixed_by}` : "Protected after a guided restart, confirmed by Sam", tone: "ok" as const },
                    { who: "Ken", what: "Checked on straight away, because three Telstra APIs said his silence wasn't the outage", tone: "ok" as const },
                    { who: "Margaret", what: "Restart failed: a field visit booked, owner R. Patel", tone: "warn" as const },
                    { who: "Bill", what: "Another network: Telstra can't see his alarm; he waits for the daily test", tone: "info" as const },
                  ].map((p) => (
                    <div key={p.who} className="card flex items-start gap-3 p-4">
                      <span className="grid h-10 w-10 shrink-0 place-items-center rounded-full bg-slate-100 font-semibold text-ink dark:bg-white/10 dark:text-white">{p.who[0]}</span>
                      <div><div className="font-semibold text-ink dark:text-white">{p.who}</div><div className="text-[14px] text-slate-600 dark:text-slate-300">{p.what}</div></div>
                      <span className="ml-auto"><StatusDot tone={p.tone} label={p.tone === "ok" ? "Protected" : p.tone === "warn" ? "Owner named" : "Not visible"} /></span>
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              <div className="grid gap-4 lg:grid-cols-3">
                {[
                  { tag: "Start · the pilot", t: "One Victorian monitoring provider, three postcodes, three months.", d: "Shadow mode beside their current process; nothing is switched off. Measure time to all-protected, calls and visits avoided.", hi: true },
                  { tag: "Then", t: "Personal-alarm and lone-worker fleets on mobile SIMs.", d: "The same engine and the same Telstra APIs, for employers with staff working alone." },
                  { tag: "Later", t: "Any device where “back online” isn't “working”.", d: "Lift phones, fire panels, health monitors: anything people rely on to call for help." },
                ].map((c) => (
                  <div key={c.tag} className={cx("rounded-2xl p-6", c.hi ? "bg-ink text-white shadow-float" : "card")}>
                    <div className={cx("text-[12px] font-semibold uppercase tracking-[0.14em]", c.hi ? "text-emerald-300" : "text-brand-dark")}>{c.tag}</div>
                    <div className={cx("mt-3 text-xl font-semibold leading-snug", !c.hi && "text-ink dark:text-white")}>{c.t}</div>
                    <p className={cx("mt-3 text-[15px]", c.hi ? "text-slate-300" : "text-slate-600 dark:text-slate-300")}>{c.d}</p>
                  </div>
                ))}
                <div className="card flex items-center gap-4 p-6 lg:col-span-3">
                  <ShieldCheck className="shrink-0 text-brand-dark" size={28} />
                  <p className="text-lg text-slate-700 dark:text-slate-200"><b className="text-ink dark:text-white">Our ask:</b> help us run a three-month shadow pilot with one alarm provider. On Telstra SIMs, recovery is proven in minutes; elsewhere it waits for the daily test.</p>
                  <Link to="/lab" className="ml-auto shrink-0 rounded-full bg-ink px-5 py-3 text-sm font-semibold text-white hover:bg-ink-3 dark:bg-white dark:text-ink">Now break an alarm live →</Link>
                </div>
              </div>
            )}
          </div>
        ) : (
          <div className="mx-auto grid min-h-0 w-full max-w-[1500px] flex-1 gap-4 lg:grid-cols-[minmax(320px,0.8fr)_minmax(0,1.6fr)]">
            {/* Left: the customer's world */}
            <section className="card flex min-h-0 flex-col gap-3 overflow-y-auto p-4">
              <div className="text-[11px] font-semibold uppercase tracking-[0.14em] text-slate-500 dark:text-slate-400">{beat.id === "ken" ? "Ken's world" : "Arthur's world"}</div>
              {beat.id === "ken" ? (
                <>
                  <div className="flex items-center gap-3">
                    <span className="grid h-11 w-11 place-items-center rounded-full bg-indigo-100 font-semibold text-indigo-800 dark:bg-indigo-500/20 dark:text-indigo-200">K</span>
                    <div><div className="font-semibold text-ink dark:text-white">Ken, 76</div><div className="text-[13px] text-slate-500 dark:text-slate-400">Out in the city · wife Pat at home</div></div>
                    <span className="ml-auto"><StatusDot tone="bad" label="Pendant silent" /></span>
                  </div>
                  <CityScene found={!!ken?.search_area} />
                  <p className="text-[14px] text-slate-600 dark:text-slate-300">His pendant goes quiet at {hhmm(ken?.opened_at) || "…"}. Without network signals he'd look like one more outage case, and wait hours.</p>
                </>
              ) : (
                <>
                  <div className="flex items-center gap-3">
                    <span className="grid h-11 w-11 place-items-center rounded-full bg-amber-100 font-semibold text-amber-900 dark:bg-amber-500/20 dark:text-amber-200">A</span>
                    <div><div className="font-semibold text-ink dark:text-white">Arthur, 79</div><div className="text-[13px] text-slate-500 dark:text-slate-400">Lives alone · Footscray · daughter Sam</div></div>
                    <span className="ml-auto">
                      {pendantState === "ok" ? <StatusDot tone="ok" label={arthurSafe ? "Protected" : "Alarm OK"} /> : pendantState === "offline" ? <StatusDot tone="bad" label="No network" /> : pendantState === "restarting" ? <StatusDot tone="warn" label="Restarting" /> : <StatusDot tone="info" label="Back online, no test yet" />}
                    </span>
                  </div>
                  <HomeScene network={outageNow ? "down" : "up"} pendant={pendantState} />
                  <SamPhone fam={fam} />
                </>
              )}
            </section>

            {/* Right: what the network and CheckBack see */}
            <section className="flex min-h-0 flex-col gap-3">
              <div className="text-[11px] font-semibold uppercase tracking-[0.14em] text-slate-500 dark:text-slate-400">What the network and CheckBack see</div>
              {beat.id === "problem" ? (
                <div className="grid min-h-0 flex-1 gap-3 lg:grid-cols-[1fr_1.1fr]">
                  <CallingEveryone names={names} />
                  <div className="relative min-h-[260px] overflow-hidden rounded-2xl"><FleetMap s={s} selectedCase={null} onSelectCase={() => undefined} minimal /></div>
                </div>
              ) : beat.id === "idea" ? (
                <div className="grid flex-1 content-start gap-2.5">
                  {[
                    ["Signal", "Telstra says which alarm SIMs dropped, where the outage is, and whether a pendant is inside it."],
                    ["Insight", "Is each silence explained by the outage? Is each alarm really back, or just reconnected?"],
                    ["Decision", "Who goes first: lives alone, high risk, no backup. Which step next on the recovery ladder."],
                    ["Action", "A paced network nudge, an SMS command, a guided restart by family, or a visit."],
                    ["Verify", "Only a fresh test that reached a person closes a case. Every exception has an owner."],
                  ].map(([t, d], n) => (
                    <div key={t} className="card flex animate-rise items-start gap-4 p-4" style={{ animationDelay: `${n * 90}ms` }}>
                      <span className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-brand-light font-semibold text-brand-dark">{n + 1}</span>
                      <div><div className="font-semibold text-ink dark:text-white">{t}</div><div className="text-[14px] text-slate-600 dark:text-slate-300">{d}</div></div>
                    </div>
                  ))}
                </div>
              ) : (
                <>
                  <Counters s={s} />
                  <div className="grid min-h-0 flex-1 gap-3 xl:grid-cols-[minmax(0,1.3fr)_minmax(280px,1fr)]">
                    <div className="relative min-h-[280px] overflow-hidden rounded-2xl">
                      <FleetMap s={s} selectedCase={null} onSelectCase={() => undefined} minimal />
                      {moving && <div className="absolute inset-0 z-[500] grid place-items-center bg-ink/40"><Loader2 className="animate-spin text-white" /></div>}
                    </div>
                    <div className="min-h-0 space-y-2.5 overflow-y-auto">
                      {beat.id === "outage" && (
                        <>
                          <Signal api="Network Availability" says={`${s.scenario.technology} outage in ${s.scenario.suburb} ${s.scenario.postcode} since ${hhmm(s.scenario.outage_start)}.`} mode={lastNa?.mode} />
                          <Signal api="Loss of Connectivity" says={`${s.events.filter((e) => e.source === "Loss of Connectivity" && e.kind === "signal").length} alarm SIMs dropped. CheckBack knows exactly which ones.`} mode="simulated" />
                          <Signal api="Location Verification" says="Mobile pendants: is each one inside the outage area? Yes for all but two." mode={s.api_log.find((r) => r.api === "Location Verification")?.mode} />
                        </>
                      )}
                      {beat.id === "ken" && (
                        <>
                          <Signal api="Location Verification" says={`Is Ken in the outage area? ${lv?.verificationResult ?? "checking…"}`} mode={s.api_log.find((r) => r.api === "Location Verification")?.mode} />
                          <Signal api="Location Retrieval" says={ken?.search_area ? "Somewhere near the CBD (an area, not a point)." : "Where is the pendant?"} mode={s.api_log.find((r) => r.api === "Location Retrieval")?.mode} />
                          <Signal api="Network Availability" says="No outage in Melbourne 3000." mode={lastNa?.mode} />
                          <div className="animate-fadeUp rounded-xl bg-urgent-soft p-3.5 text-[15px] text-urgent-ink">
                            <b>Decision:</b> his silence isn't explained by any outage, so a person calls his wife now.
                          </div>
                        </>
                      )}
                      {beat.id === "restore" && (
                        <>
                          <Signal api="Network Availability" says={`Service restored in ${s.scenario.suburb} at ${hhmm(s.scenario.outage_end)}.`} mode={lastNa?.mode} />
                          <div className="card p-3.5 text-[15px] text-slate-700 dark:text-slate-200">Reconnecting isn't enough. An alarm counts as protected only when a <b className="text-ink dark:text-white">fresh test sent after service returned</b> reaches a person.</div>
                          <div className="card p-3.5 text-[14px] text-slate-600 dark:text-slate-300">Watch the counters: most alarms prove themselves; stuck SIMs get a paced network nudge or an SMS command; the rest go to named people.</div>
                        </>
                      )}
                      {beat.id === "recovery" && arthurDev && (
                        <>
                          {arthurSafe ? (
                            <div className="flex items-center gap-3 rounded-xl bg-protected-soft p-4 text-protected-ink"><CheckCircle2 size={30} /><div><div className="text-lg font-semibold">Arthur is protected</div><div className="text-[13px]">{arthur?.fixed_by}</div></div></div>
                          ) : (
                            <div className="card space-y-3 p-4">
                              <div className="text-[14px] text-slate-700 dark:text-slate-200">{arthur?.next_action || "Waiting for the recovery ladder…"}</div>
                              <div className="flex flex-wrap gap-2">
                                {draft && (
                                  <button disabled={busy} onClick={() => run(() => api.approveFamilyText(arthur!.id))} className="inline-flex items-center gap-2 rounded-full bg-ink px-4 py-2 text-[14px] font-semibold text-white disabled:opacity-50 dark:bg-white dark:text-ink">
                                    <Send size={15} /> Approve the text to Sam
                                  </button>
                                )}
                                <button disabled={busy} onClick={() => run(async () => { await api.twinAutocomplete(arthurDev.id); await api.speed(60); })} className="inline-flex items-center gap-2 rounded-full px-4 py-2 text-[14px] text-slate-700 ring-1 ring-slate-300 hover:bg-white disabled:opacity-50 dark:text-slate-200 dark:ring-white/20 dark:hover:bg-white/10">
                                  <Wand2 size={15} /> No phones? Simulate it
                                </button>
                              </div>
                            </div>
                          )}
                          <div className="card p-3"><PhoneLinks deviceId={arthurDev.id} name="Arthur" contact={s.clients.find((c) => c.id === arthurDev.client_id)?.contact_name || "Sam"} family manual={s.manual} /></div>
                        </>
                      )}
                    </div>
                  </div>
                </>
              )}
            </section>
          </div>
        )}
      </main>

      <footer className="flex items-center gap-3 border-t border-slate-200/70 px-5 py-2.5 dark:border-white/10">
        <button onClick={() => { entered.current = ""; go(i - 1); }} disabled={i === 0} className="inline-flex items-center gap-1.5 rounded-full px-3 py-2 text-sm text-slate-600 hover:bg-slate-900/5 disabled:opacity-30 dark:text-slate-300 dark:hover:bg-white/10">
          <ArrowLeft size={16} /> Back
        </button>
        <div className="mx-auto h-1.5 w-full max-w-md overflow-hidden rounded-full bg-slate-200 dark:bg-white/10">
          <div className="h-full rounded-full bg-brand transition-all duration-500" style={{ width: `${((i + 1) / BEATS.length) * 100}%` }} />
        </div>
        <button onClick={() => go(i + 1)} disabled={i === BEATS.length - 1} className="inline-flex items-center gap-1.5 rounded-full bg-ink px-5 py-2 text-sm font-semibold text-white hover:bg-ink-3 disabled:opacity-30 dark:bg-white dark:text-ink">
          Next <ArrowRight size={16} />
        </button>
      </footer>
    </div>
  );
}
