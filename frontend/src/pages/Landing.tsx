import {
  ArrowRight, BellRing, Bot, BrainCircuit, Building2, CheckCircle2, Clock3, HeartHandshake, MonitorPlay, PhoneCall,
  Quote, Radar, Radio, RadioTower, ShieldCheck, Sparkles, Split, Users, Wrench,
} from "lucide-react";
import { Link } from "react-router-dom";
import { ArchitectureDiagram } from "../components/ArchitectureDiagram";
import { Brand, LogoMark, ThemeToggle } from "../components/Brand";
import { FleetMap } from "../components/FleetMap";
import { ThreeWays } from "../components/ThreeWays";
import { api } from "../lib/api";
import { cx, deviceGroups, GROUPS, phaseOf } from "../lib/format";
import { useLive } from "../lib/live";
import type { Group, Snapshot } from "../lib/types";

const NAV = [
  ["#why", "Why it matters"],
  ["#who", "Who it's for"],
  ["#how", "How it works"],
  ["#architecture", "Architecture"],
  ["#judges", "For the judges"],
];

function Section({ id, eyebrow, title, lead, children, className = "" }: { id: string; eyebrow: string; title: React.ReactNode; lead?: string; children: React.ReactNode; className?: string }) {
  return (
    <section id={id} className={cx("scroll-mt-20 px-5 py-20 sm:px-8", className)}>
      <div className="mx-auto max-w-6xl">
        <div className="eyebrow">{eyebrow}</div>
        <h2 className="mt-3 max-w-3xl font-display text-[clamp(2rem,4.2vw,3.25rem)] leading-[1.05] text-ink dark:text-white">{title}</h2>
        {lead && <p className="mt-4 max-w-2xl text-lg text-slate-600 dark:text-slate-300">{lead}</p>}
        <div className="mt-10">{children}</div>
      </div>
    </section>
  );
}

/** The real product, live, in the hero: counters, the map, and the two story moments as floating cards. */
function LiveProduct({ s }: { s: Snapshot | null }) {
  const counts = new Map<Group, number>();
  if (s) for (const v of deviceGroups(s).values()) counts.set(v.group, (counts.get(v.group) || 0) + 1);
  const phase = s ? phaseOf(s) : "before";
  const tiles: Group[] = ["protected", "checking", "person", "offline"];
  return (
    <div className="relative">
      <div className="overflow-hidden rounded-2xl bg-white shadow-float ring-1 ring-slate-200 dark:bg-slate-900 dark:ring-white/10">
        <div className="flex items-center gap-2 border-b border-slate-100 px-4 py-2.5 dark:border-white/10">
          <span className="h-2.5 w-2.5 rounded-full bg-rose-400" /><span className="h-2.5 w-2.5 rounded-full bg-amber-400" /><span className="h-2.5 w-2.5 rounded-full bg-emerald-400" />
          <span className="ml-3 truncate text-[12px] text-slate-500 dark:text-slate-400">checkback · recovery console · Footscray 3011</span>
          <span className={cx("ml-auto inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-semibold", s?.mode === "live" ? "bg-protected-soft text-protected-ink" : "bg-checking-soft text-checking-ink")}>
            <Radio size={10} /> {s?.mode === "live" ? "LIVE Telstra sandbox" : "Recorded sandbox"}
          </span>
        </div>
        <div className="grid grid-cols-4 gap-1.5 p-3">
          {tiles.map((g) => (
            <div key={g} className={cx("rounded-lg px-2.5 py-2", (counts.get(g) || 0) ? GROUPS[g].bg : "bg-slate-50 dark:bg-white/5")}>
              <div className="flex items-center gap-1 text-[10px] font-medium uppercase tracking-wide text-slate-500 dark:text-slate-400">
                <span className="h-1.5 w-1.5 rounded-full" style={{ background: GROUPS[g].hex }} /> {GROUPS[g].short}
              </div>
              <div className={cx("text-xl font-semibold tabular-nums", (counts.get(g) || 0) ? GROUPS[g].text : "text-slate-300 dark:text-slate-600")}>
                {phase === "before" && g === "protected" ? (counts.get("ok") || 0) : counts.get(g) || 0}
              </div>
            </div>
          ))}
        </div>
        <div className="h-[300px] px-3 pb-3">{s ? <FleetMap s={s} selectedCase={null} onSelectCase={() => undefined} minimal /> : <div className="h-full animate-pulse rounded-xl bg-slate-100 dark:bg-white/5" />}</div>
      </div>
      <div className="absolute -left-6 top-24 z-[1000] hidden w-64 animate-float rounded-2xl bg-white p-3.5 shadow-float ring-1 ring-slate-200 sm:block dark:bg-slate-900 dark:ring-white/10">
        <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wide text-urgent-ink"><span className="h-2 w-2 rounded-full bg-urgent" /> Ken · silent, no outage here</div>
        <p className="mt-1 text-[13px] text-slate-700 dark:text-slate-200">Location Verification: <b>not</b> in the outage area. Location Retrieval: in the city. <b>A person calls his wife now.</b></p>
      </div>
      <div className="absolute -bottom-8 -right-4 z-[1000] hidden w-60 rounded-[1.6rem] bg-white p-3 shadow-float ring-1 ring-slate-200 [animation-delay:1.5s] sm:block sm:animate-float dark:bg-slate-900 dark:ring-white/10">
        <div className="text-[11px] font-semibold text-slate-500 dark:text-slate-400">Sam · Arthur's daughter</div>
        <div className="mt-1.5 rounded-2xl rounded-bl-md bg-slate-100 px-3 py-2 text-[12.5px] text-slate-800 dark:bg-white/10 dark:text-slate-100">Arthur's alarm hasn't confirmed it's working after today's outage. Please restart it: 1) hold the power button…</div>
        <div className="mt-1.5 ml-auto w-fit rounded-2xl rounded-br-md bg-checking px-3 py-1.5 text-[12.5px] text-white">DONE, restarted it</div>
        <div className="mt-1.5 flex items-center gap-1 text-[11px] font-semibold text-protected-ink"><CheckCircle2 size={12} /> Arthur is protected</div>
      </div>
    </div>
  );
}

export default function Landing() {
  const { data: s } = useLive<Snapshot>("console", "", api.state);
  const m = s?.metrics;

  return (
    <div className="min-h-screen bg-paper text-slate-800 dark:text-slate-200">
      {/* Nav */}
      <header className="sticky top-0 z-[800] border-b border-slate-200/70 bg-paper/80 backdrop-blur-md dark:border-white/10">
        <div className="mx-auto flex max-w-6xl items-center gap-6 px-5 py-3 sm:px-8">
          <Brand sub={false} />
          <nav className="hidden items-center gap-1 text-[14px] lg:flex">
            {NAV.map(([href, label]) => (
              <a key={href} href={href} className="rounded-full px-3 py-1.5 text-slate-600 hover:bg-slate-900/5 hover:text-ink dark:text-slate-300 dark:hover:bg-white/10 dark:hover:text-white">{label}</a>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-2">
            <ThemeToggle />
            <Link to="/console" className="hidden rounded-full px-4 py-2 text-[14px] font-medium text-ink ring-1 ring-slate-300 hover:bg-white sm:block dark:text-white dark:ring-white/20 dark:hover:bg-white/10">Console</Link>
            <Link to="/story" className="rounded-full bg-ink px-4 py-2 text-[14px] font-medium text-white hover:bg-ink-3 dark:bg-white dark:text-ink dark:hover:bg-slate-200">Watch the story</Link>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="relative overflow-hidden px-5 pb-24 pt-16 sm:px-8">
        <div className="pointer-events-none absolute -right-40 -top-40 h-[520px] w-[520px] rounded-full bg-emerald-300/30 blur-3xl dark:bg-emerald-500/10" />
        <div className="pointer-events-none absolute -bottom-40 -left-32 h-[420px] w-[420px] rounded-full bg-orange-200/40 blur-3xl dark:bg-orange-500/5" />
        <div className="relative mx-auto grid max-w-6xl items-center gap-14 lg:grid-cols-[1.05fr_1fr]">
          <div className="animate-rise">
            <div className="inline-flex items-center gap-2 rounded-full bg-white px-3 py-1 text-[13px] text-slate-600 ring-1 ring-slate-200 dark:bg-white/5 dark:text-slate-300 dark:ring-white/10">
              <span className="h-1.5 w-1.5 rounded-full bg-brand" /> Telstra IoT Fest 2026 · Team NovaSync
            </div>
            <h1 className="mt-6 font-display text-[clamp(2.9rem,6.4vw,5.4rem)] leading-[0.98] text-ink dark:text-white">
              When the network comes back, <em className="text-brand-dark">every alarm</em> should too.
            </h1>
            <p className="mt-6 max-w-xl text-[19px] leading-relaxed text-slate-600 dark:text-slate-300">
              When a personal alarm goes silent, providers ring the customer and ask them to switch it off and on, whatever is wrong. CheckBack asks Telstra's network whose problem it is, takes the one step that can work, proves the alarm is back, and gives every remaining case to a named person.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link to="/story" className="inline-flex items-center gap-2 rounded-full bg-ink px-6 py-3.5 font-medium text-white shadow-lg hover:bg-ink-3 dark:bg-white dark:text-ink dark:hover:bg-slate-200">
                <MonitorPlay size={18} /> Watch the 3-minute story
              </Link>
              <Link to="/console" className="inline-flex items-center gap-2 rounded-full px-6 py-3.5 font-medium text-ink ring-1 ring-slate-300 hover:bg-white dark:text-white dark:ring-white/20 dark:hover:bg-white/10">
                Open the live console <ArrowRight size={18} />
              </Link>
              <Link to="/lab" className="inline-flex items-center gap-2 rounded-full px-6 py-3.5 font-medium text-ink ring-1 ring-slate-300 hover:bg-white dark:text-white dark:ring-white/20 dark:hover:bg-white/10">
                Break an alarm yourself <ArrowRight size={18} />
              </Link>
            </div>
            <div className="mt-10 flex flex-wrap items-center gap-x-5 gap-y-2 text-[13px] text-slate-500 dark:text-slate-400">
              <span className="font-medium text-slate-700 dark:text-slate-200">Built on Telstra's IoT network APIs</span>
              {["Network Availability", "Loss of Connectivity", "Location Verification", "Location Retrieval"].map((a) => (
                <span key={a} className="inline-flex items-center gap-1.5"><span className="h-1.5 w-1.5 rounded-full bg-brand" /> {a}</span>
              ))}
            </div>
          </div>
          <div className="animate-rise [animation-delay:.15s]"><LiveProduct s={s} /></div>
        </div>
      </section>

      {/* Why it matters */}
      <Section id="why" eyebrow="Why it matters" title={<>The network is back. <em>Nobody knows</em> if the alarm is.</>}
        lead="A personal alarm is the lifeline of an older person living alone. After an outage, some come back by themselves, some need a restart, some need a visit, and today a provider can't tell which.">
        <div className="grid gap-4 md:grid-cols-3">
          <div className="card p-7 md:col-span-2">
            <Clock3 className="text-urgent" />
            <div className="mt-4 font-display text-6xl text-ink dark:text-white">Up to 24 hours</div>
            <p className="mt-2 max-w-lg text-slate-600 dark:text-slate-300">before a silently failed alarm is noticed, because it only shows up when it misses its next daily test.</p>
          </div>
          <div className="card p-7">
            <PhoneCall className="text-person" />
            <div className="mt-4 font-display text-6xl text-ink dark:text-white">{m?.clients_in_area ?? 53} calls</div>
            <p className="mt-2 text-slate-600 dark:text-slate-300">to check one suburb after one outage, one customer at a time.</p>
          </div>
          <div className="card p-7">
            <Quote className="text-brand-dark" />
            <p className="mt-4 font-display text-[28px] leading-snug text-ink dark:text-white">“After an outage, we call every customer.”</p>
            <p className="mt-3 text-sm text-slate-500 dark:text-slate-400">Two of the alarm providers we spoke to (anonymised)</p>
          </div>
          <div className="card p-7 md:col-span-2">
            <RadioTower className="text-checking" />
            <p className="mt-4 font-display text-[28px] leading-snug text-ink dark:text-white">To the network, an alarm looks like an “ordinary data connection”.</p>
            <p className="mt-3 text-sm text-slate-500 dark:text-slate-400">What Telstra told the Senate inquiry into the July 2026 outage. CheckBack is how a provider tells them apart, and proves they're back.</p>
          </div>
        </div>
      </Section>

      {/* Who it's for */}
      <Section id="who" eyebrow="Who it's for" title="Built for the people who answer the alarm, and the people who wear it." className="bg-white/60 dark:bg-white/[0.02]">
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
          {[
            { icon: Building2, who: "Monitoring centres", role: "The user", get: "One ranked list of who still needs a person, with the evidence and the approved steps. No more ringing everyone." },
            { icon: HeartHandshake, who: "Families and carers", role: "Self-monitored alarms", get: "A text that says exactly what to do, then a confirmation that the test came through." },
            { icon: Users, who: "Alarm providers", role: "The payer", get: "Time to all-protected, calls and visits avoided, and which device models get stuck, after every outage." },
            { icon: RadioTower, who: "Telstra", role: "The network", get: "Four network APIs on every outage, and a reason for life-safety fleets to choose Telstra SIMs." },
          ].map((c) => (
            <div key={c.who} className="card flex flex-col p-6">
              <c.icon className="text-brand-dark" />
              <div className="mt-4 text-lg font-semibold text-ink dark:text-white">{c.who}</div>
              <div className="text-[13px] font-medium text-slate-500 dark:text-slate-400">{c.role}</div>
              <p className="mt-3 text-[15px] text-slate-600 dark:text-slate-300">{c.get}</p>
            </div>
          ))}
        </div>
        <div className="mt-4 flex items-center gap-3 rounded-2xl bg-protected-soft px-6 py-4 text-protected-ink">
          <ShieldCheck /> <span className="text-[15px]"><b>Protected:</b> older people living alone, whose alarm is their way to call for help.</span>
        </div>
      </Section>

      {/* How it works */}
      <Section id="how" eyebrow="How it works" title={<>Not a dashboard. A system that <em>reacts and decides</em>.</>}
        lead="Five steps, from Telstra's signals to an alarm proven to work. Every step is written into the case with the signal or person that caused it.">
        <ol className="grid gap-3 md:grid-cols-5">
          {[
            { icon: Radar, name: "Signal", text: "Loss of Connectivity says which alarm SIMs dropped. Network Availability says where the outage is." },
            { icon: BrainCircuit, name: "Insight", text: "Is the silence explained by the outage? Location Verification checks pendants that move." },
            { icon: Split, name: "Decision", text: "Recovery ladder and priority: lives alone, high risk, no backup, unexplained." },
            { icon: Wrench, name: "Action", text: "Paced network nudge, SMS command, guided restart by family or operator, visit." },
            { icon: CheckCircle2, name: "Verify", text: "Only a fresh test that reached a person closes a case. Every exception has an owner." },
          ].map((st, i) => (
            <li key={st.name} className="card relative p-5">
              <div className="flex items-center gap-2">
                <span className="grid h-9 w-9 place-items-center rounded-xl bg-brand-light text-brand-dark"><st.icon size={18} /></span>
                <span className="text-[12px] font-semibold text-slate-400">0{i + 1}</span>
              </div>
              <div className="mt-4 font-semibold text-ink dark:text-white">{st.name}</div>
              <p className="mt-1 text-[14px] text-slate-600 dark:text-slate-300">{st.text}</p>
            </li>
          ))}
        </ol>
        <div className="mt-12 grid items-center gap-10 lg:grid-cols-[1fr_1.1fr]">
          <div>
            <div className="eyebrow">The proof point</div>
            <h3 className="mt-3 font-display text-4xl leading-tight text-ink dark:text-white">Same outage, three ways.</h3>
            <p className="mt-4 text-lg text-slate-600 dark:text-slate-300">
              Providers go from <b className="text-ink dark:text-white">calling everyone and waiting a day</b> to <b className="text-ink dark:text-white">calling a few named people within minutes</b>. Families go from not knowing to a text that tells them exactly what to do.
            </p>
            <Link to="/proof" className="mt-6 inline-flex items-center gap-2 font-medium text-brand-dark hover:underline">See it on the live run <ArrowRight size={16} /></Link>
          </div>
          <ThreeWays s={s} />
        </div>
      </Section>

      {/* Architecture */}
      <Section id="architecture" eyebrow="Architecture" title="Telstra's signals in, a protected person out." className="bg-white/60 dark:bg-white/[0.02]"
        lead="Four Telstra network APIs feed one recovery engine. People see and approve everything it does. Offline, the same story replays recorded sandbox answers.">
        <ArchitectureDiagram />
        <div className="mt-6 flex flex-wrap gap-3 text-[13px]">
          <Link to="/architecture" className="rounded-full px-4 py-2 ring-1 ring-slate-300 hover:bg-white dark:ring-white/20 dark:hover:bg-white/10">Full-screen diagram</Link>
          <span className="rounded-full bg-protected-soft px-4 py-2 text-protected-ink">All four APIs verified live from our server on 30 Nov 2026</span>
        </div>
      </Section>

      {/* For the judges */}
      <Section id="judges" eyebrow="For the judges" title="The evidence for each criterion, in one place."
        lead="So nobody has to search for it. Each card links to the moment in the product that shows it.">
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {[
            { n: "01", t: "Innovation & system thinking", q: "Not just a dashboard, but a system that reacts and decides.", e: ["Signals combined into decisions: Ken's case uses three APIs", "A recovery ladder that acts, paced to protect the network", "A Copilot that drafts; people approve"], to: "/story?step=ken", cta: "Ken's decision" },
            { n: "02", t: "Customer value & use case", q: "Why this matters.", e: ["Problem from provider calls: they ring every customer", "53 calls become 6 named people in the demo", "Families get exact steps, not worry"], to: "/proof", cta: "Same outage, three ways" },
            { n: "03", t: "Use of network APIs & signals", q: "APIs are core to the solution, not add-ons.", e: ["Every API changes a decision", "All four called live from our server", "Two more read the SIM and its session for the diagnosis"], to: "/lab", cta: "Break an alarm in the fault lab" },
            { n: "04", t: "Technical execution & demo", q: "I can see this working in the real world.", e: ["Live sandbox, real phones as pendant and family", "Same result every run; works offline", "49 automated tests"], to: "/story", cta: "Watch the story" },
            { n: "05", t: "Feasibility & commercial", q: "Telstra could actually pilot this.", e: ["Shadow pilot: 1 provider, 3 postcodes, 3 months", "Provider pays per device; Telstra earns API calls + SIMs", "Outage report a manager can use"], to: "/report", cta: "Outage report" },
            { n: "★", t: "Bonus: agentic AI, simulation, new APIs", q: "What the organisers asked to see.", e: ["Recovery Copilot with read-only tools", "Repeatable outage simulation on real records", "The reconnect API we propose runs here, and refuses what it can't fix"], to: "/lab", cta: "See the API say no" },
          ].map((c) => (
            <div key={c.t} className="card flex flex-col p-6">
              <div className="flex items-baseline gap-3"><span className="font-display text-3xl text-brand-dark">{c.n}</span><span className="font-semibold text-ink dark:text-white">{c.t}</span></div>
              <p className="mt-3 rounded-xl bg-slate-50 px-3 py-2 text-[14px] italic text-slate-600 dark:bg-white/5 dark:text-slate-300">“{c.q}”</p>
              <ul className="mt-4 space-y-1.5 text-[14px] text-slate-700 dark:text-slate-200">
                {c.e.map((x) => <li key={x} className="flex gap-2"><CheckCircle2 size={16} className="mt-0.5 shrink-0 text-brand" />{x}</li>)}
              </ul>
              <Link to={c.to} className="mt-auto inline-flex items-center gap-1.5 pt-5 text-[14px] font-medium text-brand-dark hover:underline">{c.cta} <ArrowRight size={15} /></Link>
            </div>
          ))}
        </div>
      </Section>

      {/* Pilot & scale */}
      <Section id="scale" eyebrow="Pilot and scale" title="Start with one provider. Then every safety device." className="bg-white/60 dark:bg-white/[0.02]">
        <div className="grid gap-4 lg:grid-cols-3">
          {[
            { tag: "Start · the pilot", t: "One Victorian monitoring provider, three postcodes, three months.", d: "Shadow mode beside their current process: nothing is switched off. Measure time to all-protected, calls and visits avoided.", hi: true },
            { tag: "Then", t: "Personal-alarm and lone-worker fleets on mobile SIMs.", d: "The same engine, the same Telstra APIs, a second market of employers with staff working alone." },
            { tag: "Later", t: "Any device where “back online” isn't “working”.", d: "Lift phones, fire panels, health monitors: anything people rely on to call for help." },
          ].map((c) => (
            <div key={c.tag} className={cx("rounded-2xl p-7", c.hi ? "bg-ink text-white shadow-float dark:ring-1 dark:ring-white/10" : "card")}>
              <div className={cx("text-[12px] font-semibold uppercase tracking-[0.14em]", c.hi ? "text-emerald-300" : "text-brand-dark")}>{c.tag}</div>
              <div className={cx("mt-3 text-xl font-semibold leading-snug", c.hi ? "" : "text-ink dark:text-white")}>{c.t}</div>
              <p className={cx("mt-3 text-[15px]", c.hi ? "text-slate-300" : "text-slate-600 dark:text-slate-300")}>{c.d}</p>
            </div>
          ))}
        </div>
        <div className="mt-4 grid gap-4 md:grid-cols-3">
          <div className="card flex items-start gap-3 p-5"><Sparkles className="shrink-0 text-fuchsia-500" /><p className="text-[14px] text-slate-600 dark:text-slate-300"><b className="text-ink dark:text-white">Recovery Copilot.</b> Explains any case and drafts texts, call scripts and handovers. It can't send or close anything.</p></div>
          <div className="card flex items-start gap-3 p-5"><BellRing className="shrink-0 text-person" /><p className="text-[14px] text-slate-600 dark:text-slate-300"><b className="text-ink dark:text-white">Fail-safe by design.</b> Never hides an alarm; when data is missing it leans towards contacting people.</p></div>
          <div className="card flex items-start gap-3 p-5"><Bot className="shrink-0 text-checking" /><p className="text-[14px] text-slate-600 dark:text-slate-300"><b className="text-ink dark:text-white">Honest demo.</b> Every Telstra answer is labelled live, recorded or simulated; the people and alarms are synthetic.</p></div>
        </div>
      </Section>

      {/* Closing CTA + team */}
      <section className="px-5 py-20 sm:px-8">
        <div className="mx-auto max-w-6xl overflow-hidden rounded-3xl bg-ink px-8 py-14 text-white shadow-float dark:ring-1 dark:ring-white/10 sm:px-14">
          <div className="grid items-center gap-10 lg:grid-cols-[1.3fr_1fr]">
            <div>
              <LogoMark size={44} />
              <h2 className="mt-6 font-display text-[clamp(2rem,4vw,3.2rem)] leading-tight">On Telstra, recovery is proven <em className="text-emerald-300">in minutes</em>.</h2>
              <p className="mt-4 text-lg text-slate-300">We're asking for a three-month shadow pilot with one alarm provider.</p>
              <div className="mt-8 flex flex-wrap gap-3">
                <Link to="/story" className="rounded-full bg-white px-6 py-3 font-medium text-ink hover:bg-slate-200">Watch the story</Link>
                <a href="/pitch" className="rounded-full px-6 py-3 font-medium ring-1 ring-white/25 hover:bg-white/10">Pitch deck</a>
              </div>
            </div>
            <div className="rounded-2xl bg-white/5 p-6 ring-1 ring-white/10">
              <div className="text-[12px] font-semibold uppercase tracking-[0.14em] text-emerald-300">Team NovaSync</div>
              <ul className="mt-4 space-y-3">
                {[["Rashi Verma", "Project lead"], ["Shivendra Prasad", "Team member"], ["Sonal Verma", "Team member"]].map(([n, r]) => (
                  <li key={n} className="flex items-center gap-3">
                    <span className="grid h-9 w-9 place-items-center rounded-full bg-emerald-400/15 font-semibold text-emerald-200">{n[0]}</span>
                    <span><span className="block font-medium">{n}</span><span className="text-[13px] text-slate-400">{r}</span></span>
                  </li>
                ))}
              </ul>
              <div className="mt-5 text-[13px] text-slate-400">Telstra IoT Fest 2026 · entry D1850 · Safety & Risk Reduction</div>
            </div>
          </div>
        </div>
      </section>

      <footer className="px-5 pb-10 sm:px-8">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-4 border-t border-slate-200 pt-6 text-[13px] text-slate-500 dark:border-white/10 dark:text-slate-400">
          <Brand sub={false} />
          <span>Clients, alarms and recovery actions are simulated; Telstra answers are real sandbox responses, live or recorded.</span>
          <span className="ml-auto flex gap-4"><Link to="/console" className="hover:underline">Console</Link><Link to="/report" className="hover:underline">Report</Link></span>
        </div>
      </footer>
    </div>
  );
}
