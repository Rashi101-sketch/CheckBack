import {
  ArrowDown, ArrowLeft, ArrowRight, Ban, BatteryCharging, Building2, Check, ChevronRight, Clock, Cpu, EyeOff, Github,
  HeartHandshake, Lock, MapPin, PhoneCall, RadioTower, RefreshCw, Search, User, Wifi, WifiOff, X, type LucideIcon,
} from "lucide-react";
import { QRCodeSVG } from "qrcode.react";
import { useEffect, useLayoutEffect, useState } from "react";
import consoleShot from "../assets/deck/console.jpg";
import copilotPanel from "../assets/deck/copilot-panel.jpg";
import inspectorPanel from "../assets/deck/inspector-panel.jpg";
import kenPanel from "../assets/deck/ken-panel.jpg";
import phoneFamily from "../assets/deck/phone-family.jpg";
import phonePendant from "../assets/deck/phone-pendant.jpg";
import { ArchitectureDiagram } from "../components/ArchitectureDiagram";
import { LogoMark, ThemeToggle } from "../components/Brand";
import { cx } from "../lib/format";

/**
 * The pitch deck: 11 slides in the Gjallarhorn / SIH order (cover → problem → solution → architecture →
 * APIs → live demo → impact and business → what exists → ask and thank you). Every slide names the
 * judging criterion it answers. Screenshots are real captures of the running app (src/assets/deck).
 * Ctrl+P prints one slide per page (1280×720), which is how docs/submission/pitch.pdf is made.
 */

const REPO = "https://github.com/Rashi101-sketch/CheckBack";

const J = {
  value: "Customer value",
  innov: "Innovation & system thinking",
  apis: "Use of network APIs",
  tech: "Technical execution & demo",
  feas: "Feasibility & commercial",
  ai: "Bonus: agentic AI",
  newapi: "Bonus: new APIs",
} as const;

type Tone = "urgent" | "protected" | "offline" | "person" | "checking" | "hidden";
const TONE: Record<Tone, string> = {
  urgent: "bg-urgent-soft text-urgent-ink",
  protected: "bg-protected-soft text-protected-ink",
  offline: "bg-offline-soft text-offline-ink",
  person: "bg-person-soft text-person-ink",
  checking: "bg-checking-soft text-checking-ink",
  hidden: "bg-hidden-soft text-hidden-ink",
};

type Slide = { stage: string; crit?: string[]; title?: React.ReactNode; notes: string; body: React.ReactNode };

/* ---------- small building blocks ---------- */

const Label = ({ children, className = "" }: { children: React.ReactNode; className?: string }) => (
  <div className={cx("text-[11px] font-bold uppercase tracking-[0.12em] text-slate-500 dark:text-slate-400", className)}>{children}</div>
);

const Shot = ({ src, alt, className = "", imgClass = "" }: { src: string; alt: string; className?: string; imgClass?: string }) => (
  <div className={cx("overflow-hidden rounded-xl bg-white shadow-card ring-1 ring-slate-200 dark:ring-white/10", className)}>
    <img src={src} alt={alt} className={cx("block w-full", imgClass)} />
  </div>
);

const Marker = ({ n, x, y }: { n: number; x: number; y: number }) => (
  <span
    className="absolute grid h-7 w-7 -translate-x-1/2 -translate-y-1/2 place-items-center rounded-full bg-brand-coral text-[13px] font-bold text-white shadow-lg ring-2 ring-white"
    style={{ left: `${x}%`, top: `${y}%` }}
  >
    {n}
  </span>
);

const Dot = ({ n }: { n: number }) => (
  <span className="grid h-6 w-6 shrink-0 place-items-center rounded-full bg-brand-coral text-[12px] font-bold text-white">{n}</span>
);

function Tick({ v }: { v: "y" | "p" | "n" }) {
  if (v === "y") return <span className="mx-auto grid h-6 w-6 place-items-center rounded-full bg-protected text-white"><Check size={14} strokeWidth={3} /></span>;
  if (v === "p") return <span className="mx-auto grid h-6 w-6 place-items-center rounded-full bg-person-soft text-[13px] font-bold text-person-ink">½</span>;
  return <span className="mx-auto grid h-6 w-6 place-items-center rounded-full bg-slate-100 text-slate-400 dark:bg-white/10"><X size={13} strokeWidth={3} /></span>;
}

const Arrow = () => <ChevronRight className="mx-0.5 shrink-0 text-slate-300 dark:text-slate-600" size={22} />;

/* ---------- slide 2: the problem as a chain ---------- */

const CHAIN: { icon: LucideIcon; tone: Tone; t: string; d: string }[] = [
  { icon: RadioTower, tone: "urgent", t: "Mobile outage", d: "alarm SIMs drop off the network" },
  { icon: Wifi, tone: "protected", t: "Network restored", d: "most devices reconnect" },
  { icon: WifiOff, tone: "offline", t: "Some alarms stay stuck", d: "they need a restart or a visit" },
  { icon: EyeOff, tone: "person", t: "Nobody knows which", d: "the daily test finds them up to ~24 h later" },
  { icon: PhoneCall, tone: "urgent", t: "So providers call everyone", d: "53 calls for one suburb" },
];

function Donut() {
  // 53 calls today; 6 of them needed a person in our demo.
  const r = 52, c = 2 * Math.PI * r, part = (6 / 53) * c;
  return (
    <svg viewBox="0 0 128 128" className="h-[128px] w-[128px] shrink-0">
      <circle cx="64" cy="64" r={r} fill="none" strokeWidth="14" className="stroke-person-soft" />
      <circle cx="64" cy="64" r={r} fill="none" strokeWidth="14" strokeDasharray={`${part} ${c - part}`} strokeLinecap="round" transform="rotate(-90 64 64)" className="stroke-protected" />
      <text x="64" y="66" textAnchor="middle" className="fill-ink text-[34px] font-semibold dark:fill-white">53</text>
      <text x="64" y="86" textAnchor="middle" className="fill-slate-500 text-[11px] dark:fill-slate-400">calls</text>
    </svg>
  );
}

/* ---------- slide 3: the five stages and the ladder ---------- */

const STAGES = [
  { t: "Signal", d: "Telstra: outage area, loss events, location", tone: "bg-ink" },
  { t: "Insight", d: "Explained by the outage? Really back?", tone: "bg-ink-2" },
  { t: "Decision", d: "Who first: alone, high risk, no backup", tone: "bg-ink-3" },
  { t: "Action", d: "Cheapest step first, people approve", tone: "bg-[#155E75]" },
  { t: "Verify", d: "A fresh test that reached a person", tone: "bg-protected" },
];

const LADDER: { t: string; who: string; h: number; tone: Tone }[] = [
  { t: "Wait for it to come back", who: "automatic; most stop here", h: 44, tone: "protected" },
  { t: "Network nudge", who: "only for a stale session; paced (proposed API)", h: 56, tone: "checking" },
  { t: "Command to the device", who: "only when it is attached: SMS", h: 68, tone: "checking" },
  { t: "Guided restart", who: "family or client, the ask fits the cause", h: 82, tone: "person" },
  { t: "Visit or replacement", who: "field technician, named", h: 94, tone: "urgent" },
];

/* ---------- slide 4: the diagnosis ---------- */

const CAUSES: { shows: string; api: string; verdict: string; icon: LucideIcon; tone: Tone; step: string; who: string; nobody?: boolean }[] = [
  { shows: "An old data session is still open, and nothing has moved since", api: "Control Center session", verdict: "Stale session", icon: RefreshCw, tone: "checking", step: "Network reconnect, paced", who: "Nobody", nobody: true },
  { shows: "The SIM is back on the network, but the alarm says nothing", api: "Session + provider feed", verdict: "Alarm not reporting", icon: Cpu, tone: "person", step: "SMS command to the alarm", who: "Nobody", nobody: true },
  { shows: "The SIM is suspended, deactivated or blocked", api: "IoT Connectivity Service", verdict: "SIM or plan", icon: Ban, tone: "hidden", step: "Fix it with Telstra. A restart can't.", who: "Nobody", nobody: true },
  { shows: "It detached cleanly, and there is no outage", api: "Loss of Connectivity reason", verdict: "Switched off or flat", icon: BatteryCharging, tone: "urgent", step: "Charge it and switch it on", who: "Family, the right ask" },
  { shows: "No session, no return, while the neighbours are back", api: "Service record + the fleet", verdict: "Device not returning", icon: WifiOff, tone: "offline", step: "Restart now: two remote steps skipped", who: "A person, sooner" },
];

const REFUSALS = [
  { status: 202, ok: true, code: "QUEUED", says: "position 3, sent at 4 a minute" },
  { status: 409, ok: false, code: "NOT_REGISTERED", says: "nothing to reset: the device must attach by itself" },
  { status: 409, ok: false, code: "SIM_NOT_ACTIVE", says: "fix the subscription; a reconnect can't" },
  { status: 409, ok: false, code: "NOT_SILENT", says: "a working alarm is never reset" },
  { status: 409, ok: false, code: "OUTAGE_IN_PROGRESS", says: "wait for service to return" },
];

/* ---------- slide 5: APIs and Ken's chain ---------- */

const APIS: { icon: LucideIcon; name: string; tells: string; decides: string; proposed?: boolean }[] = [
  { icon: RadioTower, name: "Network Availability", tells: "Outage where, when and why, and when it's over", decides: "Which silences the outage explains; when to start checking for proof" },
  { icon: WifiOff, name: "IoT Loss of Connectivity", tells: "Which alarm SIMs dropped, with a reason code", decides: "A case for every affected alarm, so nobody is missed" },
  { icon: MapPin, name: "Location Verification", tells: "Is this SIM in the outage area? yes / no / partly", decides: "Explained by the outage, or a welfare check now" },
  { icon: Search, name: "Location Retrieval", tells: "Roughly where a silent pendant is: an area, not a point", decides: "Where to look, and whether there's an outage there" },
  { icon: Wifi, name: "Reconnect nudge", tells: "A guarded, paced Cancel Location. Runs in our app; refuses what it can't fix", decides: "Fix stale SIMs with nobody called, and no signalling storm", proposed: true },
  { icon: Check, name: "Back-online event", tells: "A push when a SIM is back on the network", decides: "Start checking for proof the moment it reconnects", proposed: true },
];

const KEN: { t: string; d: string; kind: "box" | "ask" | "end" }[] = [
  { t: "Ken's pendant goes silent", d: "Loss of Connectivity: lost signal (code 2)", kind: "box" },
  { t: "In the outage area?", d: "Location Verification: FALSE", kind: "ask" },
  { t: "Then where is it?", d: "Location Retrieval: near the CBD, an area ~425 m across", kind: "box" },
  { t: "Any outage there?", d: "Network Availability: none in Melbourne 3000", kind: "ask" },
  { t: "Not explained: a person calls his wife, Pat, now", d: "instead of waiting hours with everyone else", kind: "end" },
];

/* ---------- slide 6: the labelled console ---------- */

const PARTS: { n: number; x: number; y: number; t: string; d: string }[] = [
  { n: 1, x: 1.6, y: 8.6, t: "The pipeline", d: "Signal → Insight → Decision → Action → Verify, live counts" },
  { n: 2, x: 1.6, y: 17.6, t: "Status counters", d: "every alarm in one group, with progress to protected" },
  { n: 3, x: 1.6, y: 30.8, t: "The map", d: "alarms, the outage area, search areas; zoom and pan" },
  { n: 4, x: 73.6, y: 30.8, t: "Recovery queue", d: "who needs a person first, and why; click to open" },
  { n: 5, x: 73.6, y: 72.4, t: "What's happening", d: "every line with its source: Telstra, device, person" },
  { n: 6, x: 1.6, y: 87.6, t: "Timeline", d: "play the outage, or jump to any moment" },
  { n: 7, x: 89.4, y: 92, t: "Ask the Copilot", d: "questions answered from the evidence (Gemini)" },
  { n: 8, x: 75.4, y: 3.2, t: "Phones · API inspector", d: "real phones join; every Telstra call is shown" },
];

/* ---------- slide 9: what exists ---------- */

const EXISTS = ["Heartbeat checks", "SIM outage tools", "CSL Gemini", "Manual follow-up", "CheckBack"];
const EXISTS_SUB = ["Tunstall, Patriot", "emnify, rSIM", "UK security alarms", "Legrand Care, Spain 2025", "this project"];
const ROWS: { t: string; v: ("y" | "p" | "n")[] }[] = [
  { t: "Knows which alarms an outage hit", v: ["n", "p", "y", "p", "y"] },
  { t: "Uses the carrier's network signals", v: ["n", "p", "n", "n", "y"] },
  { t: "Explains a silence outside the outage", v: ["n", "n", "n", "n", "y"] },
  { t: "Proves the alarm works: a test reached a person", v: ["p", "n", "n", "p", "y"] },
  { t: "A named person for every open case", v: ["n", "n", "n", "p", "y"] },
];

const TIMELINE = [
  { when: "Apr 2025", what: "Legrand Care: “thousands of user calls” after Spain's blackout, just to confirm devices worked" },
  { when: "Jul 2026", what: "Telstra outage: senators hear alarms look like “ordinary data connections”" },
  { when: "Jul 2026", what: "Chiptech publishes “Lessons from the Telstra Outage”" },
  { when: "Oct 2026", what: "UK guidance asks for alarm connectivity data “using … an API”" },
  { when: "Nov 2026", what: "Our calls: 2 of the providers we spoke to call every customer" },
];

const REFS = [
  "Provider conversations, Nov 2026 (5–6 Australian alarm providers; anonymous)",
  "Telstra evidence to the Senate, Jul 2026 (TelSoc / CommsDay); ABC and SBS reports on the 8 Jul 2026 outage",
  "ACMA, Customer Communications for Outages Standard: excludes IoT data-only services (acma.gov.au)",
  "CSL DigiAir / Gemini platform (csl-group.com/support/digiair)",
  "Legrand Care blog, 30 Apr 2025: improving lives even during outages",
  "Tunstall Lifeline Smart Hub DMP guide; Patriot Systems tests documentation",
  "emnify product pages; rSIM telecare outage case study",
  "CAMARA Device Reachability Status (camaraproject.org)",
  "GOV.UK digital telecare commissioning guidelines, 2026",
  "Chiptech, Lessons from the Telstra Outage, 29 Jul 2026",
  "Telstra TDev: Network Availability, IoT Loss of Connectivity, Location Verification, Location Retrieval",
  "Public monitoring prices: MePACS, MedicAlert (Tunstall), VitalCALL, Rosie, Guardian",
];

/* ---------- the slides ---------- */

const SLIDES: Slide[] = [
  {
    stage: "",
    notes: "Cover. One line: when the network comes back, we prove every alarm did too. Introduce the team. Point at the four proof chips: these are the numbers the rest of the deck backs up.",
    body: (
      <div className="flex h-full flex-col">
        <div className="grid flex-1 grid-cols-[1fr_1.12fr] items-center gap-10">
          <div>
            <div className="flex flex-wrap gap-2 text-[11px] font-bold uppercase tracking-[0.12em]">
              <span className="rounded-full bg-ink px-3 py-1 text-white dark:bg-white dark:text-ink">Telstra IoT Fest 2026</span>
              <span className="rounded-full bg-white px-3 py-1 text-brand-dark ring-1 ring-slate-200 dark:bg-white/5 dark:ring-white/10">Card D1850 · Safety &amp; risk reduction</span>
            </div>
            <div className="mt-6 flex items-center gap-4">
              <LogoMark size={60} />
              <span className="text-[60px] font-semibold tracking-tight text-ink dark:text-white">CheckBack</span>
            </div>
            <h1 className="mt-3 font-display text-[42px] leading-[1.05] text-ink dark:text-white">
              When the network comes back, <em className="text-brand-dark">prove every alarm did too.</em>
            </h1>
            <p className="mt-4 max-w-[520px] text-[16px] leading-relaxed text-slate-600 dark:text-slate-300">
              Outage recovery for personal alarms. Telstra's network APIs show which alarms an outage hit; CheckBack proves each one works
              again, and gives every one that doesn't a named person.
            </p>
            <div className="mt-6 grid grid-cols-[auto_auto_1fr] gap-2 text-[13px]">
              {[["Team", "NovaSync"], ["Lead", "Rashi Verma"], ["Members", "Shivendra Prasad · Sonal Verma"]].map(([k, v]) => (
                <div key={k} className="rounded-lg bg-white px-3 py-2 ring-1 ring-slate-200 dark:bg-white/5 dark:ring-white/10">
                  <Label className="text-[9.5px]">{k}</Label>
                  <div className="font-semibold text-ink dark:text-white">{v}</div>
                </div>
              ))}
            </div>
          </div>
          <div className="relative">
            <div className="overflow-hidden rounded-xl bg-white shadow-float ring-1 ring-slate-200 dark:ring-white/10">
              <div className="flex items-center gap-1.5 border-b border-slate-100 px-3 py-2">
                <span className="h-2 w-2 rounded-full bg-rose-400" /><span className="h-2 w-2 rounded-full bg-amber-400" /><span className="h-2 w-2 rounded-full bg-emerald-400" />
                <span className="ml-2 text-[10.5px] text-slate-400">checkback · recovery console · Footscray 3011 · live Telstra sandbox</span>
              </div>
              <img src={consoleShot} alt="The CheckBack console after the outage" className="block w-full" />
            </div>
            <div className="absolute -left-8 top-[52%] w-56 rounded-xl bg-white p-3 shadow-float ring-1 ring-slate-200 dark:bg-slate-900 dark:ring-white/10">
              <div className="flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-wide text-urgent-ink"><span className="h-2 w-2 rounded-full bg-urgent" /> Ken · silent, no outage here</div>
              <div className="mt-1 text-[12px] text-slate-700 dark:text-slate-200">Location Verification FALSE → <b>a person calls his wife now</b></div>
            </div>
            <div className="absolute -bottom-5 -right-3 w-56 rounded-xl bg-white p-3 shadow-float ring-1 ring-slate-200 dark:bg-slate-900 dark:ring-white/10">
              <div className="flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-wide text-protected-ink"><Check size={12} strokeWidth={3} /> Arthur · protected</div>
              <div className="mt-1 text-[12px] text-slate-700 dark:text-slate-200">A fresh test after the outage <b>reached his daughter Sam</b></div>
            </div>
          </div>
        </div>
        <div className="mt-6 grid grid-cols-4 gap-3">
          {[
            ["4 Telstra APIs", "called live from our server, on the sandbox's own outage record"],
            ["53 → 6", "calls to everyone → people actually needed"],
            ["46 of 47", "Telstra alarms proven working by a fresh test"],
            ["~8 min", "median from service back to proven (simulated time)"],
          ].map(([k, v]) => (
            <div key={k} className="flex items-center gap-3 rounded-xl bg-white px-4 py-3 shadow-card ring-1 ring-slate-200 dark:bg-white/5 dark:ring-white/10">
              <span className="grid h-8 w-8 shrink-0 place-items-center rounded-lg bg-brand-light text-brand-dark"><Check size={16} strokeWidth={3} /></span>
              <div><div className="text-[18px] font-semibold text-ink dark:text-white">{k}</div><div className="text-[11.5px] leading-snug text-slate-500 dark:text-slate-400">{v}</div></div>
            </div>
          ))}
        </div>
      </div>
    ),
  },
  {
    stage: "The problem",
    crit: [J.value],
    title: <>The network comes back. The alarm doesn't. <em className="text-brand-dark">Nobody knows.</em></>,
    notes: "Walk the chain left to right. Then the donut: 53 calls for one suburb, when only 6 needed a person. What providers told us is from our own calls. Who it's for: Arthur first, then the provider, the family, and Telstra.",
    body: (
      <div className="flex h-full flex-col gap-4">
        <div className="flex items-stretch">
          {CHAIN.map((c, k) => (
            <div key={c.t} className="flex flex-1 items-center">
              <div className="card flex h-full flex-1 flex-col p-4">
                <span className={cx("grid h-10 w-10 place-items-center rounded-xl", TONE[c.tone])}><c.icon size={20} /></span>
                <div className="mt-3 text-[16px] font-semibold leading-tight text-ink dark:text-white">{c.t}</div>
                <div className="mt-1 text-[12.5px] leading-snug text-slate-500 dark:text-slate-400">{c.d}</div>
              </div>
              {k < CHAIN.length - 1 && <Arrow />}
            </div>
          ))}
        </div>
        <div className="grid flex-1 grid-cols-[1fr_1.05fr_1.15fr] gap-4">
          <div className="card flex flex-col p-5">
            <Label>One suburb, one outage</Label>
            <div className="mt-3 flex items-center gap-4">
              <Donut />
              <div className="text-[14px] leading-snug text-slate-600 dark:text-slate-300">
                Calls to check every customer today. In our demo only <b className="text-protected-ink">6</b> of them needed a person.
              </div>
            </div>
            <div className="mt-auto flex items-start gap-2 rounded-lg bg-checking-soft p-3 text-[12.5px] text-checking-ink">
              <RadioTower size={15} className="mt-0.5 shrink-0" /> To Telstra's network, alarms look like &ldquo;ordinary data connections&rdquo; (Telstra to the Senate, July 2026).
            </div>
          </div>
          <div className="rounded-2xl bg-ink p-5 text-white">
            <Label className="text-emerald-300">What providers told us · Nov 2026</Label>
            <ul className="mt-3 space-y-2.5 text-[14px] leading-snug">
              <li className="flex gap-2"><span className="text-emerald-300">●</span><span>2 of the 5–6 providers we spoke to <b>call every customer</b> after an outage</span></li>
              <li className="flex gap-2"><span className="text-emerald-300">●</span><span>1 runs its own monitoring, but not on Telstra</span></li>
              <li className="flex gap-2"><span className="text-emerald-300">●</span><span>Customers often have to restart devices; a technician goes if that fails</span></li>
            </ul>
            <Label className="mt-5 text-emerald-300">Why today's tools miss it</Label>
            <ul className="mt-2 space-y-1.5 text-[13px] leading-snug text-slate-300">
              <li>Outage data names a suburb, not an alarm</li>
              <li>Monitoring flags silence after the daily test: up to a day</li>
              <li>Reconnected doesn't mean working</li>
            </ul>
          </div>
          <div className="card p-5">
            <Label>Who it's for, and what they get</Label>
            <div className="mt-3 space-y-2.5">
              {([
                [User, "Arthur, 79, lives alone", "his alarm works again sooner, with proof"],
                [Building2, "Monitoring centres", "6 named cases instead of 53 calls"],
                [HeartHandshake, "Families, like his daughter Sam", "the exact restart steps, when it matters"],
                [RadioTower, "Telstra", "a reason to carry life-safety fleets: recovery proven in minutes"],
              ] as [LucideIcon, string, string][]).map(([I, t, d]) => (
                <div key={t} className="flex items-start gap-3">
                  <span className="grid h-8 w-8 shrink-0 place-items-center rounded-lg bg-brand-light text-brand-dark"><I size={16} /></span>
                  <div><div className="text-[14px] font-semibold text-ink dark:text-white">{t}</div><div className="text-[12.5px] text-slate-500 dark:text-slate-400">{d}</div></div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    ),
  },
  {
    stage: "Our solution",
    crit: [J.innov],
    title: <>Every alarm <em className="text-brand-dark">proves</em> it works. Every one that doesn't gets a <em className="text-brand-dark">person</em>.</>,
    notes: "Five stages, Telstra's own Signal → Insight → Decision → Action framing, plus Verify. The ladder: cheapest step first; most alarms stop at step 1. The rule on the right is what's new: reconnecting isn't enough.",
    body: (
      <div className="flex h-full flex-col gap-4">
        <div className="flex">
          {STAGES.map((s, k) => (
            <div
              key={s.t}
              className={cx("flex-1 py-4 pl-9 pr-8 text-white", s.tone, k === 0 ? "rounded-l-xl pl-5" : "-ml-3")}
              style={{ clipPath: k === STAGES.length - 1 ? "polygon(0 0,100% 0,100% 100%,0 100%,18px 50%)" : k === 0 ? "polygon(0 0,calc(100% - 18px) 0,100% 50%,calc(100% - 18px) 100%,0 100%)" : "polygon(0 0,calc(100% - 18px) 0,100% 50%,calc(100% - 18px) 100%,0 100%,18px 50%)" }}
            >
              <div className="text-[11px] font-bold uppercase tracking-[0.14em] text-white/60">{k + 1}</div>
              <div className="text-[20px] font-semibold">{s.t}</div>
              <div className="mt-0.5 text-[12.5px] leading-snug text-white/80">{s.d}</div>
            </div>
          ))}
        </div>
        <div className="grid flex-1 grid-cols-[1.3fr_1fr] gap-4">
          <div className="card flex flex-col p-5">
            <div className="flex items-baseline justify-between"><Label>The recovery ladder: the cause picks the step</Label><span className="text-[12px] text-slate-400">steps that can't work are skipped</span></div>
            <div className="mt-3 flex flex-1 items-end gap-2.5">
              {LADDER.map((s, k) => (
                <div key={s.t} className="flex h-full flex-1 flex-col justify-end">
                  <div className={cx("flex flex-col rounded-t-lg p-3", TONE[s.tone])} style={{ height: `${s.h}%` }}>
                    <span className="text-[22px] font-semibold leading-none">{k + 1}</span>
                    <span className="mt-1.5 text-[13.5px] font-semibold leading-tight">{s.t}</span>
                    <span className="mt-1 text-[11.5px] leading-snug opacity-80">{s.who}</span>
                  </div>
                </div>
              ))}
            </div>
            <div className="mt-2 h-1 rounded-full bg-slate-200 dark:bg-white/10" />
          </div>
          <div className="flex flex-col gap-4">
            <div className="flex-1 rounded-2xl bg-protected p-5 text-white">
              <Label className="text-white/70">The one rule that's new</Label>
              <div className="mt-2 font-display text-[30px] leading-[1.1]">Protected = a fresh test, sent after service returned, that reached the centre or a family member.</div>
              <div className="mt-3 space-y-1 text-[13.5px] text-white/85">
                <div><s>Reconnected</s> isn't enough.</div>
                <div><s>Old buffered data</s> isn't enough.</div>
              </div>
            </div>
            <div className="card flex items-start gap-3 p-4">
              <span className="grid h-9 w-9 shrink-0 place-items-center rounded-lg bg-ink text-white dark:bg-white dark:text-ink"><Lock size={16} /></span>
              <div className="text-[13px] leading-snug text-slate-600 dark:text-slate-300"><b className="text-ink dark:text-white">People stay in charge.</b> An operator approves every text; the AI Copilot only reads and drafts; when data is missing, CheckBack leans towards contacting people.</div>
            </div>
          </div>
        </div>
      </div>
    ),
  },
  {
    stage: "The new part · diagnosis before anyone is called",
    crit: [J.innov, J.apis, J.newapi],
    title: <>Whose problem is the silence? <em className="text-brand-dark">The network already knows.</em></>,
    notes: "This is the slide that came from the provider calls. Today every silent alarm gets the same phone call: please switch it off and on. Read one row: a suspended SIM, where a restart can never work, so nobody is called. Then the right side: the reconnect API refuses what it can't fix, and the refusal is itself the diagnosis. Finish on the four numbers, then go to the fault lab and break one live.",
    body: (
      <div className="grid h-full grid-cols-[1.62fr_1fr] gap-5">
        <div className="flex flex-col">
          <div className="grid grid-cols-[1.25fr_0.9fr_1fr_0.72fr] gap-3 px-3 pb-1.5"><Label>What the network shows</Label><Label>Verdict</Label><Label>The step that can work</Label><Label>Who is called</Label></div>
          <div className="flex flex-1 flex-col justify-between gap-1.5">
            {CAUSES.map((c) => (
              <div key={c.verdict} className="grid flex-1 grid-cols-[1.25fr_0.9fr_1fr_0.72fr] items-center gap-3 rounded-xl bg-white px-3 py-2 shadow-card ring-1 ring-slate-200 dark:bg-white/5 dark:ring-white/10">
                <div>
                  <div className="text-[13px] font-medium leading-snug text-ink dark:text-white">{c.shows}</div>
                  <div className="mt-0.5 text-[10.5px] font-semibold uppercase tracking-wide text-slate-400">{c.api}</div>
                </div>
                <div className="flex items-center gap-2">
                  <span className={cx("grid h-8 w-8 shrink-0 place-items-center rounded-lg", TONE[c.tone])}><c.icon size={16} /></span>
                  <span className="text-[13.5px] font-semibold leading-tight text-ink dark:text-white">{c.verdict}</span>
                </div>
                <div className="flex items-start gap-1.5 text-[12.5px] font-medium leading-snug text-ink dark:text-white"><ArrowRight size={13} className="mt-0.5 shrink-0 text-brand-dark" />{c.step}</div>
                <span className={cx("justify-self-start rounded-full px-2.5 py-1 text-[11.5px] font-bold leading-tight", c.nobody ? TONE.protected : TONE.person)}>{c.who}</span>
              </div>
            ))}
          </div>
          <div className="mt-2 text-[11.5px] leading-snug text-slate-500 dark:text-slate-400">
            Evidence comes from Telstra's IoT Connectivity Service and Loss of Connectivity APIs, Cisco Control Center session details, and the provider's own test feed. Silence is never read as a medical event: an unexplained one goes to a person, by priority.
          </div>
        </div>
        <div className="flex flex-col gap-3">
          <div className="rounded-2xl bg-ink p-5 text-white">
            <Label className="text-white/60">What providers told us they do today</Label>
            <div className="mt-2 font-display text-[27px] leading-[1.12]">Ring the customer. "Please switch it off and on." Whatever the cause.</div>
          </div>
          <div className="card flex-1 p-4">
            <Label>The API we propose runs here, and it says no</Label>
            <div className="mt-2 space-y-1.5 font-mono text-[11.5px] leading-snug">
              {REFUSALS.map((r) => (
                <div key={r.code} className="flex items-start gap-2">
                  <span className={cx("shrink-0 rounded px-1.5 py-px font-bold", r.ok ? TONE.protected : TONE.urgent)}>{r.status}</span>
                  <span className="text-slate-700 dark:text-slate-200"><b>{r.code}</b> <span className="font-sans text-slate-500 dark:text-slate-400">{r.says}</span></span>
                </div>
              ))}
            </div>
            <div className="mt-2 text-[12px] leading-snug text-slate-600 dark:text-slate-300">A guarded, paced Cancel Location. The operation already exists in Control Center; Verizon, emnify and 1NCE publish it as an API. <b className="text-ink dark:text-white">The refusal is a diagnosis.</b></div>
          </div>
          <div className="grid grid-cols-4 gap-2">
            {[["20", "stuck alarms diagnosed"], ["14", "fixed, nobody called"], ["9", "useless steps never tried"], ["72", "alarm-minutes sooner"]].map(([n, t]) => (
              <div key={t} className="rounded-xl bg-protected-soft p-2.5 text-center text-protected-ink">
                <div className="text-[26px] font-semibold leading-none">{n}</div>
                <div className="mt-1 text-[10.5px] font-semibold leading-tight">{t}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    ),
  },
  {
    stage: "System architecture · data flow · tech stack",
    crit: [J.innov, J.tech],
    title: <>Telstra's signals in, a <em className="text-brand-dark">protected person</em> out.</>,
    notes: "Follow the numbers 1 to 9: the same order as the demo. Point at the dashed boundary: names stay with the provider, Telstra only gets SIM numbers and postcodes. LIVE boxes are called from our server today; PROPOSED are the two new APIs.",
    body: (
      <div className="grid h-full grid-cols-[880px_1fr] grid-rows-1 gap-5">
        {/* Drawn at 1035px so its legend fits on one line, then scaled to the 880px column. */}
        <div className="w-[1035px] origin-top-left scale-[0.85]"><ArchitectureDiagram compact /></div>
        <div className="flex flex-col">
          <Label>How one case flows</Label>
          <ol className="mt-2 space-y-1.5 text-[12.5px] leading-snug text-slate-600 dark:text-slate-300">
            {[
              "Fleet list from the provider (CSV)",
              "Network Availability: is there an outage?",
              "Loss of Connectivity: which SIMs dropped",
              "Location Verification: in the outage area?",
              "Location Retrieval: if not, where?",
              "Actions, cheapest first",
              "Proof: a fresh test reached a person",
              "Operator console; Copilot drafts",
              "Manager report after each outage",
            ].map((t, k) => (
              <li key={t} className="flex items-start gap-2"><span className="grid h-5 w-5 shrink-0 place-items-center rounded-full bg-brand-dark text-[10.5px] font-bold text-white dark:text-ink">{k + 1}</span>{t}</li>
            ))}
          </ol>
          <Label className="mt-4">Built with</Label>
          <div className="mt-2 flex flex-wrap gap-1.5 text-[11.5px]">
            {["FastAPI · Python", "SQLite", "WebSockets", "React · TypeScript", "Tailwind", "Leaflet · OpenStreetMap", "Google Gemini", "Docker · Render"].map((t) => (
              <span key={t} className="rounded-md bg-white px-2 py-1 font-medium text-slate-700 ring-1 ring-slate-200 dark:bg-white/5 dark:text-slate-200 dark:ring-white/10">{t}</span>
            ))}
          </div>
          <div className="mt-auto rounded-lg bg-brand-light/60 p-3 text-[12px] leading-snug text-brand-dark">
            <b>Live</b>: called from our server today. <b>Proposed</b>: new APIs we suggest. Simulated parts (the fleet, loss events, replies) are labelled in the app.
          </div>
        </div>
      </div>
    ),
  },
  {
    stage: "How the APIs drive decisions",
    crit: [J.apis, J.newapi],
    title: <>Four Telstra APIs, and the <em className="text-brand-dark">decision</em> each one drives.</>,
    notes: "Each API answers one question and drives one decision. Then Ken: three APIs, one decision. Without them his silence looks like the outage and he waits hours. The two dashed rows are the APIs we propose.",
    body: (
      <div className="grid h-full grid-cols-[1.6fr_1fr] gap-5">
        <div className="flex flex-col">
          <div className="grid grid-cols-[180px_1fr_1.2fr_74px] gap-3 px-3 pb-1.5"><Label>Telstra API</Label><Label>Tells us</Label><Label>CheckBack decides</Label><span /></div>
          <div className="space-y-1.5">
            {APIS.map((a) => (
              <div key={a.name} className={cx("grid grid-cols-[180px_1fr_1.2fr_74px] items-center gap-3 rounded-xl px-3 py-2", a.proposed ? "border-2 border-dashed border-hidden/40 bg-white/50 dark:bg-white/[0.02]" : "bg-white shadow-card ring-1 ring-slate-200 dark:bg-white/5 dark:ring-white/10")}>
                <div className="flex items-center gap-2.5">
                  <span className={cx("grid h-8 w-8 shrink-0 place-items-center rounded-lg", a.proposed ? TONE.hidden : TONE.protected)}><a.icon size={16} /></span>
                  <span className="text-[13.5px] font-semibold leading-tight text-ink dark:text-white">{a.name}</span>
                </div>
                <div className="text-[12.5px] leading-snug text-slate-600 dark:text-slate-300">{a.tells}</div>
                <div className="flex items-start gap-1.5 text-[12.5px] font-medium leading-snug text-ink dark:text-white"><ArrowRight size={13} className="mt-0.5 shrink-0 text-brand-dark" />{a.decides}</div>
                <span className={cx("justify-self-end rounded-full px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide", a.proposed ? TONE.hidden : TONE.protected)}>{a.proposed ? "Proposed" : "Live"}</span>
              </div>
            ))}
          </div>
          <div className="mt-auto flex items-center gap-3 rounded-xl bg-white p-2 pr-4 shadow-card ring-1 ring-slate-200 dark:bg-white/5 dark:ring-white/10">
            <img src={inspectorPanel} alt="The API inspector" className="h-[46px] w-[130px] rounded-md object-cover object-top ring-1 ring-slate-200" />
            <div className="text-[12.5px] leading-snug text-slate-600 dark:text-slate-300">Every call is logged in the console's <b className="text-ink dark:text-white">API inspector</b>, badged <i>Live sandbox</i>, <i>Recorded</i> or <i>Simulated</i>, and <b className="text-ink dark:text-white">Run live check</b> calls all four on the spot.</div>
          </div>
        </div>
        <div className="card flex flex-col p-5">
          <Label>Ken, 76: three APIs, one decision</Label>
          <div className="mt-3 flex flex-1 flex-col justify-between">
            {KEN.map((k, n) => (
              <div key={k.t}>
                <div className={cx("rounded-xl px-4 py-2.5", k.kind === "ask" ? "border-2 border-checking/40 bg-checking-soft text-checking-ink" : k.kind === "end" ? "bg-urgent text-white" : "bg-offline-soft text-offline-ink")}>
                  <div className="text-[14px] font-semibold leading-tight">{k.kind === "ask" ? "◆ " : ""}{k.t}</div>
                  <div className={cx("text-[12px] leading-snug", k.kind === "end" ? "text-white/85" : "opacity-85")}>{k.d}</div>
                </div>
                {n < KEN.length - 1 && <div className="flex items-center gap-1.5 py-0.5 pl-5 text-[10.5px] font-bold uppercase tracking-wide text-slate-400"><ArrowDown size={14} />{k.kind === "ask" ? "no" : ""}</div>}
              </div>
            ))}
          </div>
        </div>
      </div>
    ),
  },
  {
    stage: "Live demo · the console",
    crit: [J.tech],
    title: <>One console: every alarm, every decision <em className="text-brand-dark">explained</em>.</>,
    notes: "This is the real console, captured from the running app. Walk 1 to 8 quickly, then show the 'how to try it' row: anyone can open the link, use story mode with the arrow keys, then click around the console.",
    body: (
      <div className="grid h-full grid-cols-[800px_1fr] gap-5">
        <div className="flex flex-col gap-3">
          <div className="relative">
            <Shot src={consoleShot} alt="The CheckBack recovery console, labelled" />
            {PARTS.map((p) => <Marker key={p.n} n={p.n} x={p.x} y={p.y} />)}
          </div>
          <div className="flex flex-1 items-center gap-1.5 rounded-xl bg-ink px-4 text-[12px] text-white dark:bg-white/10">
            <span className="mr-1 whitespace-nowrap text-[10.5px] font-bold uppercase tracking-[0.14em] text-emerald-300">Try it</span>
            {["Open the demo link", "Story mode: ← → keys", "Console: press Play or a chapter", "Click a case, Approve its text", "Phones: scan, become Arthur or Sam"].map((t, k) => (
              <span key={t} className="flex items-center gap-1.5">{k > 0 && <ChevronRight size={13} className="text-white/40" />}<span className="text-emerald-300">{k + 1}</span> {t}</span>
            ))}
          </div>
        </div>
        <div className="flex flex-col justify-between">
          {PARTS.map((p) => (
            <div key={p.n} className="flex items-start gap-2.5">
              <Dot n={p.n} />
              <div><div className="text-[14px] font-semibold leading-tight text-ink dark:text-white">{p.t}</div><div className="text-[12px] leading-snug text-slate-500 dark:text-slate-400">{p.d}</div></div>
            </div>
          ))}
        </div>
      </div>
    ),
  },
  {
    stage: "Live demo · three moments",
    crit: [J.tech, J.ai],
    title: <>Ken is checked on, Arthur is fixed, the Copilot <em className="text-brand-dark">explains</em>.</>,
    notes: "Three zoomed moments from the live run. Ken: the evidence panel and the Next box. Arthur: two real phones, Sam's and the pendant. The Copilot: Gemini answering from read-only tools, every tool call shown.",
    body: (
      <div className="grid h-full grid-cols-3 gap-4">
        {[
          { n: 1, t: "Ken: silent, but not in the outage", d: "Location Verification FALSE, Location Retrieval in the city, no outage there. The Next box: call his wife now.", img: <Shot src={kenPanel} alt="Ken's case evidence" className="h-[400px]" imgClass="h-full object-cover object-top" /> },
          {
            n: 2, t: "Arthur: fixed with two real phones", d: "The operator approves the drafted text. Sam gets the steps; Arthur restarts and presses SOS; the test reaches Sam. Arthur turns green.",
            img: (
              <div className="grid h-[400px] grid-cols-2 gap-2">
                <Shot src={phoneFamily} alt="Sam's phone with the restart text" className="h-full rounded-2xl" imgClass="h-full object-cover object-top" />
                <Shot src={phonePendant} alt="Arthur's pendant on a phone" className="h-full rounded-2xl" imgClass="h-full object-cover object-top" />
              </div>
            ),
          },
          { n: 3, t: "The Copilot answers from evidence", d: "Gemini with read-only tools: every tool call is shown, it drafts but never acts. People approve every action.", img: <Shot src={copilotPanel} alt="The Copilot answering" className="h-[400px]" imgClass="h-full object-cover object-top" /> },
        ].map((m) => (
          <div key={m.n} className="card flex flex-col p-4">
            <div className="mb-3 flex items-center gap-2.5"><Dot n={m.n} /><span className="text-[15px] font-semibold text-ink dark:text-white">{m.t}</span></div>
            {m.img}
            <p className="mt-3 text-[12.5px] leading-snug text-slate-600 dark:text-slate-300">{m.d}</p>
          </div>
        ))}
      </div>
    ),
  },
  {
    stage: "Impact · business model · scale",
    crit: [J.value, J.feas],
    title: <>From 53 calls to <em className="text-brand-dark">6 named people</em>, and who pays.</>,
    notes: "Left: the same outage three ways, then every alarm as a dot: 46 proven, 1 still open with a named owner, 5 on another network that Telstra can't see. Right: the provider pays a small add-on, Telstra earns three ways; start with one provider (SOM), not a big TAM. Prices are public; the add-on price is our estimate to test in the pilot.",
    body: (
      <div className="grid h-full grid-cols-[1.08fr_1fr] gap-5">
        <div className="card flex flex-col p-5">
          <Label>Same outage, three ways</Label>
          <div className="mt-3 space-y-2.5">
            {[
              { t: "Wait for the daily test", v: "unknown for up to a day", w: 100, cls: "bg-[repeating-linear-gradient(135deg,#e2e8f0_0_8px,#f1f5f9_8px_16px)] text-slate-500" },
              { t: "Call every customer", v: "53 calls", w: 100, cls: "bg-person text-white" },
              { t: "CheckBack", v: "6 people, each named", w: 11.3, cls: "bg-protected", outside: true },
            ].map((r) => (
              <div key={r.t} className="grid grid-cols-[150px_1fr] items-center gap-3">
                <span className="text-[13px] font-semibold text-ink dark:text-white">{r.t}</span>
                <div className="flex h-8 items-center rounded-lg bg-slate-100 dark:bg-white/5">
                  <div className={cx("flex h-full items-center rounded-lg px-3 text-[12.5px] font-semibold", r.cls)} style={{ width: `${r.w}%` }}>{r.outside ? "" : r.v}</div>
                  {r.outside && <span className="ml-3 text-[12.5px] font-semibold text-protected-ink">{r.v}</span>}
                </div>
              </div>
            ))}
          </div>
          <Label className="mt-5">Every alarm in the outage</Label>
          <div className="mt-2.5 flex flex-wrap gap-[7px]">
            {Array.from({ length: 52 }, (_, k) => (
              <span key={k} className={cx("h-[24px] w-[24px] rounded-full", k < 46 ? "bg-protected" : k === 46 ? "bg-person ring-[3px] ring-person/30" : "bg-hidden/70")} />
            ))}
          </div>
          <div className="mt-2.5 flex flex-wrap gap-x-4 gap-y-1 text-[12px] text-slate-600 dark:text-slate-300">
            <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full bg-protected" /> 46 proven by a fresh test</span>
            <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full bg-person" /> 1 open, owner named (restart failed → field visit)</span>
            <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full bg-hidden/70" /> 5 on another network: wait for the daily test</span>
          </div>
          <div className="mt-auto flex items-center gap-2 rounded-lg bg-protected-soft px-3 py-2 text-[12.5px] text-protected-ink"><Clock size={14} className="shrink-0" /> Median ~8 min from service back to proven (simulated time). Synthetic fleet on Telstra's real Footscray outage record.</div>
        </div>
        <div className="flex flex-col gap-4">
          <div className="card p-5">
            <Label>Who pays, who earns</Label>
            <div className="mt-3 flex items-stretch">
              {[
                ["Alarm provider", "pays a small add-on per alarm per month"],
                ["CheckBack", "on Telstra IoT SIMs, with Telstra's APIs"],
                ["Telstra earns", "the add-on, API usage, and SIMs won from other networks"],
              ].map(([t, d], k) => (
                <div key={t} className="flex flex-1 items-center">
                  <div className={cx("h-full flex-1 rounded-xl p-3", k === 1 ? "bg-ink text-white dark:bg-white/10" : "bg-brand-light/60 text-brand-dark")}>
                    <div className="text-[13.5px] font-semibold">{t}</div><div className="mt-0.5 text-[11.5px] leading-snug opacity-80">{d}</div>
                  </div>
                  {k < 2 && <Arrow />}
                </div>
              ))}
            </div>
            <div className="mt-4 text-[12px] text-slate-500 dark:text-slate-400">Public monitoring fees: A$31–68 a month. An add-on of A$0.50–1.00 is 1–3% of that (our estimate, to test in the pilot).</div>
            <div className="mt-1.5 flex h-6 overflow-hidden rounded-md text-[10.5px] font-semibold">
              <div className="flex flex-1 items-center bg-slate-200 px-2 text-slate-600 dark:bg-white/10 dark:text-slate-300">monitoring fee A$31–68</div>
              <div className="flex w-[9%] items-center justify-center bg-protected text-white">+2%</div>
            </div>
          </div>
          <div className="card flex flex-1 flex-col p-5">
            <Label>Start small, then scale</Label>
            <div className="mt-3 flex flex-1 flex-col items-center justify-center gap-1.5 text-[12px] leading-snug">
              {[
                ["Later", "Other life-safety IoT on Telstra: security alarms, lift phones, EV chargers", "w-full bg-brand-light/50 text-brand-dark"],
                ["Then", "~100,000 personal-alarm SIMs on Telstra (our estimate), of ~400,000 alarm users in Australia (industry estimate)", "w-[84%] bg-brand-light text-brand-dark"],
                ["Start · pilot", "1 Victorian provider, 3 postcodes, 2,000–5,000 alarms, 3 months in shadow mode", "w-[66%] bg-protected text-white"],
              ].map(([k, v, cls]) => (
                <div key={k} className={cx("rounded-xl px-4 py-2.5 text-center", cls)}><b>{k}.</b> {v}</div>
              ))}
            </div>
          </div>
        </div>
      </div>
    ),
  },
  {
    stage: "Credibility · what exists · what's new",
    crit: [J.innov, J.feas],
    title: <>Pieces of this exist. <em className="text-brand-dark">Nobody joins them</em>, and none on Telstra.</>,
    notes: "Be honest: each piece exists. The closest is CSL's Gemini, for UK security alarms, on its own polling. We found nothing that joins carrier signals, proof and a named person for personal alarms, and nothing on Telstra's APIs. Say 'we found nothing', never 'first in the world'. Then why now: the gap nobody owns, and the demand signals. Sources are on the last slide.",
    body: (
      <div className="grid h-full grid-cols-[1.42fr_1fr] gap-5">
        <div className="flex flex-col">
          <div className="card overflow-hidden">
            <div className="grid grid-cols-[1.6fr_repeat(5,1fr)] items-end gap-1 border-b border-slate-100 px-4 py-3 dark:border-white/10">
              <span />
              {EXISTS.map((e, k) => (
                <div key={e} className={cx("rounded-lg px-1 py-1.5 text-center", k === 4 && "bg-protected text-white")}>
                  <div className={cx("text-[12px] font-semibold leading-tight", k === 4 ? "text-white" : "text-ink dark:text-white")}>{e}</div>
                  <div className={cx("text-[10px] leading-tight", k === 4 ? "text-white/80" : "text-slate-500 dark:text-slate-400")}>{EXISTS_SUB[k]}</div>
                </div>
              ))}
            </div>
            {ROWS.map((r) => (
              <div key={r.t} className="grid grid-cols-[1.6fr_repeat(5,1fr)] items-center gap-1 border-b border-slate-100 px-4 py-3.5 last:border-0 dark:border-white/10">
                <span className="text-[13px] font-medium leading-snug text-ink dark:text-white">{r.t}</span>
                {r.v.map((v, k) => <div key={k} className={cx("py-0.5", k === 4 && "rounded-md bg-protected-soft")}><Tick v={v} /></div>)}
              </div>
            ))}
          </div>
          <div className="mt-2 flex gap-4 text-[11px] text-slate-500 dark:text-slate-400">
            <span className="flex items-center gap-1"><Tick v="y" /> yes</span><span className="flex items-center gap-1"><Tick v="p" /> partly</span><span className="flex items-center gap-1"><Tick v="n" /> no</span>
            <span className="ml-auto self-center">From public docs, ~40 searches, 30 Nov 2026</span>
          </div>
          <div className="mt-auto rounded-xl bg-ink p-4 text-[13.5px] leading-snug text-white dark:bg-white/10">
            <b className="text-emerald-300">What's new:</b> each piece exists. We found nothing that joins carrier signals, proof that an alarm works and a named person, for personal alarms, and nothing built on Telstra's APIs. A new combination of existing parts, not a new technology.
          </div>
        </div>
        <div className="flex flex-col gap-4">
          <div className="card p-4">
            <Label>Why build it: the gap nobody owns</Label>
            <div className="mt-3 grid grid-cols-[1fr_auto_1fr] items-center gap-2 text-[12px] leading-snug">
              <div className="rounded-lg bg-checking-soft p-2.5 text-checking-ink"><b>Telstra</b> sees the outage, but alarms look like &ldquo;ordinary data connections&rdquo;</div>
              <span className="text-[20px] font-bold text-urgent">?</span>
              <div className="rounded-lg bg-person-soft p-2.5 text-person-ink"><b>The provider</b> knows its clients, but can't see the network</div>
            </div>
            <div className="mx-auto mt-2 w-[80%] rounded-lg bg-protected p-2 text-center text-[12.5px] font-semibold text-white">CheckBack joins the two</div>
            <div className="mt-2 text-[11.5px] text-slate-500 dark:text-slate-400">Australia's outage-communication rules exclude IoT data-only services, so no one is required to check these alarms.</div>
          </div>
          <div className="card flex-1 p-4">
            <Label>Signs of demand</Label>
            <div className="relative mt-3 space-y-2.5 pl-4">
              <span className="absolute bottom-1 left-[5px] top-1 w-px bg-slate-200 dark:bg-white/10" />
              {TIMELINE.map((t) => (
                <div key={t.what} className="relative">
                  <span className="absolute -left-[15px] top-1 h-2.5 w-2.5 rounded-full bg-brand ring-2 ring-white dark:ring-slate-900" />
                  <div className="text-[10.5px] font-bold uppercase tracking-wide text-brand-dark">{t.when}</div>
                  <div className="text-[12px] leading-snug text-slate-600 dark:text-slate-300">{t.what}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    ),
  },
  {
    stage: "The ask · next steps · references",
    crit: [J.feas],
    title: <>Help us run the pilot. <em className="text-brand-dark">Thank you.</em></>,
    notes: "The ask first: a three-month shadow pilot with one Victorian provider. Then what already runs, what a pilot still needs, and the risks we've planned for. Sources for every claim in the deck are on the right. Thank the judges.",
    body: (
      <div className="grid h-full grid-cols-[1.12fr_1fr] gap-5">
        <div className="flex flex-col gap-3">
          <div className="rounded-2xl bg-ink p-5 text-white dark:bg-white/10">
            <Label className="text-emerald-300">Our ask</Label>
            <div className="mt-1.5 text-[19px] font-semibold leading-snug">A 3-month shadow pilot with one Victorian alarm provider, 3 postcodes, alongside their current process. Nothing is switched off.</div>
            <div className="mt-2 text-[12.5px] text-slate-300">We'd measure: time until every alarm is proven or owned · staff-hours · alarms caught that the old way missed · false alarms.</div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div className="card p-4">
              <Label>Ready today</Label>
              <ul className="mt-2 space-y-1.5 text-[12.5px] leading-snug text-slate-600 dark:text-slate-300">
                {["All 4 Telstra APIs called live from our server", "Story mode, console, phones and Copilot, end to end", "Automated tests, including the full scenario", "Runs offline on recorded sandbox answers"].map((t) => (
                  <li key={t} className="flex gap-1.5"><Check size={14} className="mt-0.5 shrink-0 text-protected" strokeWidth={3} />{t}</li>
                ))}
              </ul>
            </div>
            <div className="card p-4">
              <Label>Before a real pilot</Label>
              <ul className="mt-2 space-y-1.5 text-[12.5px] leading-snug text-slate-600 dark:text-slate-300">
                {["A connector to the provider's test feed", "A real SMS gateway", "Operator sign-in and audit retention", "Real loss-event callbacks; approved restart steps per device"].map((t) => (
                  <li key={t} className="flex gap-1.5"><ArrowRight size={14} className="mt-0.5 shrink-0 text-brand-dark" />{t}</li>
                ))}
              </ul>
            </div>
          </div>
          <div className="card flex-1 p-4">
            <Label>Risks we've planned for</Label>
            <div className="mt-2 grid grid-cols-2 gap-x-4 gap-y-2 text-[12px] leading-snug">
              {[
                ["Signalling storm", "nudges are paced, and Telstra controls them"],
                ["Privacy", "location is yes/no or an area; names stay with the provider"],
                ["A false “protected”", "only a fresh test that reached a person counts"],
                ["Mixed fleets", "other networks are shown as not visible, honestly"],
              ].map(([r, f]) => (
                <div key={r}><b className="text-ink dark:text-white">{r}:</b> <span className="text-slate-600 dark:text-slate-300">{f}</span></div>
              ))}
            </div>
          </div>
        </div>
        <div className="flex flex-col gap-3">
          <div className="card flex-1 p-4">
            <Label>References</Label>
            <ol className="mt-2 list-decimal space-y-1 pl-4 text-[11px] leading-snug text-slate-600 dark:text-slate-300">
              {REFS.map((r) => <li key={r}>{r}</li>)}
            </ol>
          </div>
          <div className="flex items-center gap-4 rounded-2xl bg-protected p-4 text-white">
            <div className="rounded-lg bg-white p-1.5"><QRCodeSVG value={REPO} size={76} /></div>
            <div>
              <div className="font-display text-[34px] leading-none">Thank you</div>
              <div className="mt-1.5 text-[12.5px] text-white/85">Team NovaSync · Rashi Verma · Shivendra Prasad · Sonal Verma</div>
              <div className="mt-1 flex items-center gap-1.5 text-[12px] font-semibold"><Github size={13} /> github.com/Rashi101-sketch/CheckBack</div>
            </div>
          </div>
        </div>
      </div>
    ),
  },
];

/* ---------- the deck shell: one slide on screen, every slide when printing ---------- */

export default function Deck() {
  const [i, setI] = useState(() => Math.max(0, Math.min(SLIDES.length - 1, (parseInt(location.hash.slice(1), 10) || 1) - 1)));
  const [notes, setNotes] = useState(false);
  const [scale, setScale] = useState(1);

  useLayoutEffect(() => {
    const fit = () => setScale(Math.min(window.innerWidth / 1280, (window.innerHeight - 56) / 720));
    fit();
    window.addEventListener("resize", fit);
    return () => window.removeEventListener("resize", fit);
  }, []);
  useEffect(() => {
    history.replaceState(null, "", `#${i + 1}`);
  }, [i]);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (["ArrowRight", "PageDown", " "].includes(e.key)) { e.preventDefault(); setI((x) => Math.min(SLIDES.length - 1, x + 1)); }
      if (["ArrowLeft", "PageUp"].includes(e.key)) { e.preventDefault(); setI((x) => Math.max(0, x - 1)); }
      if (e.key === "n" || e.key === "N") setNotes((x) => !x);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const slide = (s: Slide, n: number) => (
    <div className="deck-slide relative h-[720px] w-[1280px] overflow-hidden bg-paper px-14 pb-14 pt-9">
      <div className="pointer-events-none absolute -right-40 -top-48 h-[460px] w-[460px] rounded-full bg-emerald-300/20 blur-3xl dark:bg-emerald-500/10" />
      {s.stage && (
        <div className="relative flex items-center gap-2.5">
          <span className="eyebrow text-[12.5px]">{s.stage}</span>
          {s.crit?.map((c) => (
            <span key={c} className="rounded-full bg-white px-2.5 py-0.5 text-[10.5px] font-semibold text-slate-500 ring-1 ring-slate-200 dark:bg-white/5 dark:text-slate-300 dark:ring-white/10">Judging · {c}</span>
          ))}
        </div>
      )}
      {s.title && <h2 className="relative mt-1 font-display text-[38px] leading-[1.1] text-ink dark:text-white">{s.title}</h2>}
      <div className={cx("relative", s.title ? "mt-4 h-[calc(100%-82px)]" : "h-full")}>{s.body}</div>
      <div className="absolute bottom-5 left-14 right-14 flex items-center gap-2.5 text-[11.5px] text-slate-400">
        <LogoMark size={16} /> CheckBack · Team NovaSync · Telstra IoT Fest 2026 <span className="ml-auto tabular-nums">{n + 1} / {SLIDES.length}</span>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-slate-200 dark:bg-black">
      {/* Screen: one slide, scaled to fit */}
      <div className="print:hidden">
        <div className="flex h-14 items-center gap-3 px-4 text-[13px] text-slate-600 dark:text-slate-300">
          <LogoMark size={24} /> <span className="font-semibold text-ink dark:text-white">CheckBack · pitch</span>
          <span className="ml-3 text-slate-400">← → to move · N for notes · Ctrl+P for PDF</span>
          <div className="ml-auto flex items-center gap-2">
            <button onClick={() => setI((x) => Math.max(0, x - 1))} className="grid h-9 w-9 place-items-center rounded-full ring-1 ring-slate-300 dark:ring-white/20" aria-label="Previous"><ArrowLeft size={16} /></button>
            <span className="w-12 text-center tabular-nums">{i + 1} / {SLIDES.length}</span>
            <button onClick={() => setI((x) => Math.min(SLIDES.length - 1, x + 1))} className="grid h-9 w-9 place-items-center rounded-full ring-1 ring-slate-300 dark:ring-white/20" aria-label="Next"><ArrowRight size={16} /></button>
            <ThemeToggle />
          </div>
        </div>
        <div className="grid place-items-center" style={{ height: "calc(100vh - 56px)" }}>
          <div style={{ width: 1280 * scale, height: 720 * scale }}>
            <div className="origin-top-left shadow-2xl" style={{ transform: `scale(${scale})` }}>{slide(SLIDES[i], i)}</div>
          </div>
        </div>
        {notes && <div className="fixed inset-x-0 bottom-0 z-50 max-h-[30vh] overflow-auto bg-white p-4 text-[15px] text-slate-800 shadow-2xl dark:bg-slate-900 dark:text-slate-100"><b>Notes:</b> {SLIDES[i].notes}</div>}
      </div>
      {/* Print: every slide, one per page */}
      <div className="hidden print:block">
        {SLIDES.map((s, n) => <div key={n} className="break-after-page">{slide(s, n)}</div>)}
      </div>
    </div>
  );
}
