import { ArrowLeft, ArrowRight, CheckCircle2, Quote, RadioTower } from "lucide-react";
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { ArchitectureDiagram } from "../components/ArchitectureDiagram";
import { LogoMark, ThemeToggle } from "../components/Brand";
import { ThreeWays } from "../components/ThreeWays";

type Slide = { stage: string; notes: string; body: React.ReactNode };

const H = ({ children }: { children: React.ReactNode }) => (
  <h2 className="font-display text-[60px] leading-[1.02] text-ink dark:text-white">{children}</h2>
);
const P = ({ children }: { children: React.ReactNode }) => <p className="mt-6 max-w-[900px] text-[24px] leading-relaxed text-slate-600 dark:text-slate-300">{children}</p>;

const SLIDES: Slide[] = [
  {
    stage: "",
    notes: "0:00–0:20. Hook: picture an 84-year-old living alone; the network drops for four hours, then comes back. Is her alarm working again? Nobody knows. Introduce the team in one line.",
    body: (
      <div className="flex h-full flex-col justify-center">
        <LogoMark size={64} />
        <h1 className="mt-8 font-display text-[92px] leading-[0.98] text-ink dark:text-white">The network comes back.<br /><em className="text-brand-dark">Do the alarms?</em></h1>
        <P>CheckBack makes sure every personal alarm works again after a mobile outage, and that a named person is fixing the ones that don't.</P>
        <div className="mt-auto text-[18px] text-slate-500 dark:text-slate-400">Team NovaSync · Rashi Verma · Shivendra Prasad · Sonal Verma · Telstra IoT Fest 2026</div>
      </div>
    ),
  },
  {
    stage: "Problem",
    notes: "0:20–1:05. One pain number: 53 calls for one suburb. Say who we spoke to (5–6 providers) without naming them unless permitted. Keep it human.",
    body: (
      <div className="grid h-full grid-cols-[1.2fr_1fr] items-center gap-14">
        <div>
          <H>“After an outage, we call <em className="text-brand-dark">every</em> customer.”</H>
          <P>Two of the alarm providers we spoke to. Others told us customers must restart devices, and a technician goes out if that fails. Until each alarm misses its daily test, nobody knows which ones failed.</P>
        </div>
        <div className="space-y-4">
          <div className="card p-7"><div className="font-display text-[72px] leading-none text-ink dark:text-white">53 calls</div><div className="mt-2 text-[20px] text-slate-600 dark:text-slate-300">for one suburb, after one outage</div></div>
          <div className="card p-7"><div className="font-display text-[72px] leading-none text-ink dark:text-white">Up to 24 h</div><div className="mt-2 text-[20px] text-slate-600 dark:text-slate-300">before a silently failed alarm is noticed</div></div>
          <div className="flex items-start gap-3 rounded-2xl bg-checking-soft p-5 text-[18px] text-checking-ink"><RadioTower className="mt-1 shrink-0" /> To the network, alarms look like “ordinary data connections” (Telstra to the Senate, July 2026).</div>
        </div>
      </div>
    ),
  },
  {
    stage: "Idea",
    notes: "1:05–1:30. Say the 'Imagine if' line slowly. Telstra's own internal demo explains why devices are quiet; we prove they work again, act, and give every exception a person. Then: 'Let me show you.'",
    body: (
      <div className="flex h-full flex-col justify-center">
        <H>Imagine if every alarm had to <em className="text-brand-dark">prove</em> it works, and every one that doesn't had a <em className="text-brand-dark">named person</em> on it.</H>
        <div className="mt-12 grid grid-cols-5 gap-4">
          {[["Signal", "Which alarms dropped, where the outage is"], ["Insight", "Explained by the outage? Really back?"], ["Decision", "Who first, which step next"], ["Action", "Nudge, command, guided restart, visit"], ["Verify", "A fresh test that reached a person"]].map(([t, d], n) => (
            <div key={t} className="card p-5"><div className="grid h-10 w-10 place-items-center rounded-xl bg-brand-light text-[18px] font-semibold text-brand-dark">{n + 1}</div><div className="mt-4 text-[22px] font-semibold text-ink dark:text-white">{t}</div><div className="mt-1 text-[16px] text-slate-600 dark:text-slate-300">{d}</div></div>
          ))}
        </div>
      </div>
    ),
  },
  {
    stage: "Demonstrate",
    notes: "1:30–4:30. Switch to /story. Meet Arthur → outage → Ken (three APIs, one decision) → service back → Arthur (approve the text; phones restart and test) → proof. Fallback: 'No phones? Simulate it'.",
    body: (
      <div className="grid h-full grid-cols-2 items-center gap-12">
        <div>
          <H>Let me show you how this works.</H>
          <P>Live, on the Telstra sandbox's own outage record for Footscray 3011, called from our server.</P>
          <div className="mt-8 inline-flex rounded-full bg-ink px-6 py-3 text-[20px] font-semibold text-white dark:bg-white dark:text-ink">Story mode → /story</div>
        </div>
        <div className="space-y-4">
          <div className="card p-6"><div className="text-[14px] font-semibold uppercase tracking-wider text-urgent-ink">Ken · three APIs, one decision</div><p className="mt-2 text-[19px] text-slate-700 dark:text-slate-200">His pendant goes silent. Location Verification: <b>not</b> in the outage. Location Retrieval: in the city. Network Availability: no outage there. <b>A person calls his wife now.</b></p></div>
          <div className="card p-6"><div className="text-[14px] font-semibold uppercase tracking-wider text-protected-ink">Arthur · two real phones</div><p className="mt-2 text-[19px] text-slate-700 dark:text-slate-200">CheckBack drafts a text to his daughter Sam; <b>we approve it</b>. Sam restarts the pendant, it sends a fresh test, she confirms. <b>Arthur turns green.</b></p></div>
        </div>
      </div>
    ),
  },
  {
    stage: "System",
    notes: "Architecture in one breath: Telstra's signals in, a protected person out. People approve every action; the Copilot reads and drafts only.",
    body: (
      <div className="flex h-full flex-col">
        <H>Telstra's signals in, a protected person out.</H>
        <div className="mt-8 origin-top-left scale-[0.92]"><ArchitectureDiagram compact /></div>
      </div>
    ),
  },
  {
    stage: "Value",
    notes: "The 'from → to' line is what judges should repeat. Numbers come from one deterministic run on Telstra's real outage record with a synthetic fleet.",
    body: (
      <div className="grid h-full grid-cols-[1fr_1.15fr] items-center gap-12">
        <div>
          <H>Customers go from <em className="text-slate-400 line-through decoration-2">calling everyone</em> to <em className="text-brand-dark">a few named people</em>.</H>
          <P>Providers stop waiting a day. Families get a text that says exactly what to do. Every exception has an owner.</P>
        </div>
        <ThreeWays />
      </div>
    ),
  },
  {
    stage: "Why Telstra",
    notes: "Speak to each judge: TelstraDev (four APIs in one workflow), core network resilience (paced nudges protect signalling), IoT business (SIM migration), Cisco (Control Center nudge).",
    body: (
      <div className="flex h-full flex-col justify-center">
        <H>On Telstra, recovery is proven <em className="text-brand-dark">in minutes</em>. Elsewhere it waits for the daily test.</H>
        <div className="mt-10 grid grid-cols-3 gap-5">
          {[["Network signals only Telstra has", "Loss events, outage records and network location checks, combined into decisions."], ["A reason to choose Telstra SIMs", "Mixed fleets are real; alarms on other networks show as “not visible to Telstra”."], ["Safe by design", "Paced nudges protect signalling; people approve every action; when data is missing, it leans towards contacting people."]].map(([t, d]) => (
            <div key={t} className="card p-6"><CheckCircle2 className="text-brand" /><div className="mt-3 text-[22px] font-semibold text-ink dark:text-white">{t}</div><div className="mt-2 text-[17px] text-slate-600 dark:text-slate-300">{d}</div></div>
          ))}
        </div>
      </div>
    ),
  },
  {
    stage: "Scale",
    notes: "Lead with the realistic start (SOM), not a big TAM. End on the ask and thank the judges.",
    body: (
      <div className="flex h-full flex-col justify-center">
        <H>Start with one provider. Then every safety device.</H>
        <div className="mt-10 grid grid-cols-3 gap-5">
          <div className="rounded-2xl bg-ink p-7 text-white"><div className="text-[14px] font-semibold uppercase tracking-wider text-emerald-300">Start · pilot</div><div className="mt-3 text-[24px] font-semibold leading-snug">One Victorian monitoring provider, three postcodes, three months.</div><div className="mt-3 text-[17px] text-slate-300">Shadow mode; nothing switched off.</div></div>
          <div className="card p-7"><div className="text-[14px] font-semibold uppercase tracking-wider text-brand-dark">Then</div><div className="mt-3 text-[24px] font-semibold leading-snug text-ink dark:text-white">Personal-alarm and lone-worker fleets on mobile SIMs.</div></div>
          <div className="card p-7"><div className="text-[14px] font-semibold uppercase tracking-wider text-brand-dark">Later</div><div className="mt-3 text-[24px] font-semibold leading-snug text-ink dark:text-white">Any device where “back online” isn't “working”.</div></div>
        </div>
        <div className="mt-8 flex items-center gap-4 rounded-2xl bg-protected-soft p-6 text-[24px] text-protected-ink"><Quote /> <span><b>Our ask:</b> help us run that shadow pilot with one alarm provider.</span></div>
      </div>
    ),
  },
];

export default function Deck() {
  const [i, setI] = useState(() => Math.max(0, Math.min(SLIDES.length - 1, (parseInt(location.hash.slice(1), 10) || 1) - 1)));
  const [notes, setNotes] = useState(false);
  const [scale, setScale] = useState(1);
  const stage = useRef<HTMLDivElement>(null);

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
    <div className="deck-slide relative h-[720px] w-[1280px] overflow-hidden bg-paper px-20 py-16">
      <div className="pointer-events-none absolute -right-48 -top-48 h-[520px] w-[520px] rounded-full bg-emerald-300/25 blur-3xl dark:bg-emerald-500/10" />
      {s.stage && <div className="eyebrow relative text-[15px]">{s.stage}</div>}
      <div className="relative h-[calc(100%-3rem)] pt-4">{s.body}</div>
      <div className="absolute bottom-6 left-20 right-20 flex items-center gap-3 text-[14px] text-slate-400">
        <LogoMark size={20} /> CheckBack <span className="ml-auto tabular-nums">{n + 1} / {SLIDES.length}</span>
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
            <button onClick={() => setI((x) => Math.min(SLIDES.length - 1, x + 1))} className="grid h-9 w-9 place-items-center rounded-full ring-1 ring-slate-300 dark:ring-white/20" aria-label="Next"><ArrowRight size={16} /></button>
            <ThemeToggle />
          </div>
        </div>
        <div ref={stage} className="grid place-items-center" style={{ height: "calc(100vh - 56px)" }}>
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
