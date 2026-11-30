import { useId } from "react";
import { cx } from "../lib/format";

/**
 * CheckBack architecture as a flow graph: four lanes (people and devices, Telstra, the CheckBack server,
 * the alarm provider), every connection drawn, and the story's steps numbered 1-9. Theme-aware SVG.
 */

type Kind = "telstra" | "proposed" | "core" | "provider" | "external" | "person" | "device";
interface Node { x: number; y: number; w: number; h: number; title: string; sub?: string[]; kind: Kind; badge?: number; tag?: string }

const NODES: Node[] = [
  // People and devices
  { x: 25, y: 96, w: 185, h: 74, title: "Client's alarm", sub: ["pendant or home unit,", "SIM inside"], kind: "device" },
  { x: 25, y: 196, w: 185, h: 62, title: "Client", sub: ["presses the button,", "answers calls"], kind: "person" },
  // Telstra
  { x: 255, y: 96, w: 240, h: 54, title: "Telstra mobile network", sub: ["the alarm's SIM attaches here"], kind: "telstra" },
  { x: 255, y: 176, w: 240, h: 54, title: "Network Availability", sub: ["outage where, when, why; restored"], kind: "telstra", badge: 2, tag: "LIVE" },
  { x: 255, y: 244, w: 240, h: 54, title: "IoT Loss of Connectivity", sub: ["which alarm SIMs dropped, and why"], kind: "telstra", badge: 3, tag: "LIVE" },
  { x: 255, y: 312, w: 240, h: 54, title: "Location Verification", sub: ["in the outage area? yes/no/partly"], kind: "telstra", badge: 4, tag: "LIVE" },
  { x: 255, y: 380, w: 240, h: 54, title: "Location Retrieval", sub: ["roughly where a silent pendant is"], kind: "telstra", badge: 5, tag: "LIVE" },
  { x: 255, y: 462, w: 240, h: 54, title: "Reconnect nudge", sub: ["re-register a stuck SIM, paced"], kind: "proposed", tag: "PROPOSED" },
  { x: 255, y: 528, w: 240, h: 50, title: "Back-online event", sub: ["and outage webhooks"], kind: "proposed", tag: "PROPOSED" },
  // CheckBack server
  { x: 545, y: 96, w: 340, h: 74, title: "Web app & live updates", sub: ["React console, story, report and phone pages", "WebSocket live updates, polling fallback"], kind: "core" },
  { x: 545, y: 190, w: 340, h: 50, title: "Telstra adapters", sub: ["OAuth, retries, offline replay, every call logged"], kind: "core" },
  { x: 545, y: 500, w: 340, h: 48, title: "Case store", sub: ["fleet, cases, evidence trail, API log (SQLite)"], kind: "core" },
  { x: 545, y: 562, w: 340, h: 54, title: "Recovery Copilot", sub: ["Gemini with read-only tools: drafts, never acts"], kind: "core" },
  // Alarm provider and services
  { x: 935, y: 96, w: 280, h: 74, title: "Operator console", sub: ["queue by risk, evidence, approvals;", "the Copilot answers, people decide"], kind: "provider", badge: 8 },
  { x: 935, y: 287, w: 280, h: 54, title: "Fleet list", sub: ["CSV: clients, alarm SIMs, contacts"], kind: "provider", badge: 1 },
  { x: 935, y: 359, w: 280, h: 54, title: "Manager report", sub: ["time to protected, calls avoided"], kind: "provider", badge: 9 },
  { x: 935, y: 431, w: 280, h: 54, title: "Monitoring platform", sub: ["test signals → /api/device-signals"], kind: "provider", badge: 7 },
  { x: 935, y: 562, w: 280, h: 54, title: "Gemini API (Google)", sub: ["external AI behind the Copilot"], kind: "external" },
  // People CheckBack asks for help
  { x: 25, y: 624, w: 210, h: 60, title: "Family member", sub: ["restart text; 'got the test'"], kind: "person" },
  { x: 262, y: 624, w: 233, h: 60, title: "Field technician", sub: ["visit or replacement"], kind: "person" },
];

const STAGES = [
  { name: "Signal", what: "loss events, outage records, test feed" },
  { name: "Insight", what: "explained by the outage? really back?" },
  { name: "Decision", what: "priority: alone, high risk, no backup" },
  { name: "Action", what: "nudge, SMS command, text, call, visit", badge: 6 },
  { name: "Verify", what: "fresh test after restore reached a person" },
];

type Pt = [number, number];
interface Edge { pts: Pt[]; tone: "telstra" | "core" | "proof" | "human"; start?: boolean; end?: boolean; label?: { x: number; y: number; text: string; anchor?: "start" | "middle" | "end" } }

const EDGES: Edge[] = [
  { pts: [[210, 123], [255, 123]], tone: "telstra", end: true },
  { pts: [[117, 170], [117, 196]], tone: "core", start: true, end: true },
  // Telstra APIs share one HTTPS bus into the adapters.
  ...[203, 271, 339, 407, 489].map((y): Edge => ({ pts: [[495, y], [518, y]], tone: "telstra" })),
  { pts: [[518, 203], [518, 489]], tone: "telstra" },
  { pts: [[518, 215], [545, 215]], tone: "telstra", start: true, end: true },
  { pts: [[715, 240], [715, 262]], tone: "core", start: true, end: true },
  { pts: [[715, 482], [715, 500]], tone: "core", start: true, end: true },
  { pts: [[715, 548], [715, 562]], tone: "core", start: true, end: true },
  { pts: [[885, 133], [935, 133]], tone: "core", start: true, end: true },
  { pts: [[935, 314], [885, 314]], tone: "core", end: true },
  { pts: [[885, 386], [935, 386]], tone: "core", end: true },
  { pts: [[935, 458], [885, 458]], tone: "proof", end: true },
  { pts: [[885, 589], [935, 589]], tone: "core", start: true, end: true },
  // The proof: a fresh test travels over the network to the provider's monitoring platform.
  { pts: [[375, 96], [375, 86], [1224, 86], [1224, 458], [1215, 458]], tone: "proof", end: true,
    label: { x: 905, y: 80, text: "7  fresh test signal, after the network is back", anchor: "middle" } },
  // Actions that need people.
  { pts: [[545, 422], [533, 422], [533, 654], [495, 654]], tone: "human", end: true },
  { pts: [[533, 602], [130, 602], [130, 624]], tone: "human", start: true, end: true },
];

const NODE_STYLE: Record<Kind, string> = {
  telstra: "fill-emerald-50 stroke-emerald-300 dark:fill-emerald-500/10 dark:stroke-emerald-400/40",
  proposed: "fill-violet-50/50 stroke-violet-400 dark:fill-violet-500/5 dark:stroke-violet-400/60",
  core: "fill-white stroke-brand/50 dark:fill-slate-900 dark:stroke-emerald-300/40",
  provider: "fill-white stroke-slate-300 dark:fill-slate-900 dark:stroke-white/20",
  external: "fill-white stroke-sky-300 dark:fill-slate-900 dark:stroke-sky-400/40",
  person: "fill-amber-50 stroke-amber-300 dark:fill-amber-500/10 dark:stroke-amber-400/40",
  device: "fill-white stroke-slate-300 dark:fill-slate-900 dark:stroke-white/20",
};
const EDGE_STYLE = {
  telstra: "stroke-emerald-500 dark:stroke-emerald-400",
  core: "stroke-slate-400 dark:stroke-slate-500",
  proof: "stroke-brand dark:stroke-emerald-300",
  human: "stroke-amber-500 dark:stroke-amber-400",
};
const MARK_STYLE = {
  telstra: "fill-emerald-500 dark:fill-emerald-400",
  core: "fill-slate-400 dark:fill-slate-500",
  proof: "fill-brand dark:fill-emerald-300",
  human: "fill-amber-500 dark:fill-amber-400",
};

const LANES = [
  { x: 10, y: 40, w: 215, h: 548, title: "People & devices", cls: "fill-slate-100/70 dark:fill-white/[0.03]" },
  { x: 240, y: 40, w: 270, h: 548, title: "Telstra network & APIs", cls: "fill-emerald-50/60 dark:fill-emerald-500/[0.04]" },
  { x: 530, y: 40, w: 370, h: 672, title: "CheckBack server", cls: "fill-brand-light/40 dark:fill-emerald-500/[0.06]" },
  { x: 920, y: 40, w: 310, h: 672, title: "Alarm provider & services", cls: "fill-slate-100/70 dark:fill-white/[0.03]" },
  { x: 10, y: 592, w: 500, h: 120, title: "", cls: "fill-amber-50/50 dark:fill-amber-500/[0.04]" },
];

const STEPS = [
  { n: 1, title: "Fleet list", text: "The provider's clients and alarm SIMs load from a CSV export of their monitoring platform." },
  { n: 2, title: "Network Availability", text: "CheckBack polls every postcode in the fleet. A current outage starts tracking; 'past' starts recovery." },
  { n: 3, title: "Loss of Connectivity", text: "Telstra says which alarm SIMs dropped off, and why (no signal, switched off, detection timer)." },
  { n: 4, title: "Location Verification", text: "Is each mobile pendant inside the outage area? Yes or no, never a position. If not, the silence is unexplained." },
  { n: 5, title: "Location Retrieval", text: "Where is a silent pendant, roughly, and is there an outage there? If not, a person checks on them now." },
  { n: 6, title: "Actions, cheapest first", text: "Paced reconnect nudge (proposed API), SMS command, a text to family that an operator approves, a call, a visit." },
  { n: 7, title: "Proof", text: "Only a fresh test sent after the network is back, which reached the centre or a family member, makes an alarm 'protected'." },
  { n: 8, title: "Operator console", text: "Every case ranked by risk, with the evidence behind each decision. The Copilot (Gemini) explains and drafts; people approve." },
  { n: 9, title: "Manager report", text: "After each outage: time to protected, people needed, calls avoided, as a page and a CSV." },
];

function Badge({ x, y, n }: { x: number; y: number; n: number }) {
  return (
    <g>
      <circle cx={x} cy={y} r={10} className="fill-brand dark:fill-emerald-400" />
      <text x={x} y={y + 4} textAnchor="middle" className="fill-white text-[11.5px] font-bold dark:fill-slate-900">{n}</text>
    </g>
  );
}

function Box({ n }: { n: Node }) {
  const tx = n.x + (n.badge ? 34 : 12);
  return (
    <g>
      <rect x={n.x} y={n.y} width={n.w} height={n.h} rx={10} strokeWidth={1.4}
        strokeDasharray={n.kind === "proposed" ? "6 4" : undefined} className={NODE_STYLE[n.kind]} />
      {n.badge && <Badge x={n.x + 18} y={n.y + 18} n={n.badge} />}
      <text x={tx} y={n.y + 22} className="fill-ink text-[14px] font-semibold dark:fill-white">{n.title}</text>
      {n.tag && (
        <text x={n.x + n.w - 10} y={n.y + 15} textAnchor="end"
          className={cx("text-[9px] font-bold tracking-[0.08em]", n.tag === "LIVE" ? "fill-emerald-700 dark:fill-emerald-300" : "fill-violet-700 dark:fill-violet-300")}>
          {n.tag}
        </text>
      )}
      {n.sub?.map((line, i) => (
        <text key={i} x={tx} y={n.y + 39 + i * 15} className="fill-slate-500 text-[11.5px] dark:fill-slate-400">{line}</text>
      ))}
    </g>
  );
}

export function ArchitectureDiagram({ compact = false }: { compact?: boolean }) {
  const id = useId().replace(/:/g, "");
  const marker = (tone: keyof typeof MARK_STYLE) => `url(#${id}-${tone})`;
  return (
    <div>
      <div className="overflow-x-auto rounded-2xl bg-white p-2 shadow-card ring-1 ring-slate-200/70 dark:bg-slate-950 dark:ring-white/10">
        <svg viewBox="0 0 1240 720" className={cx("h-auto w-full", !compact && "min-w-[880px]")} role="img"
          aria-label="CheckBack architecture: the alarm and its SIM on the Telstra network; four Telstra APIs feed the CheckBack server's recovery engine; the provider's fleet list, monitoring platform, operator console and manager report connect to it; actions go to family and field technicians.">
          <defs>
            {(Object.keys(MARK_STYLE) as (keyof typeof MARK_STYLE)[]).map((tone) => (
              <marker key={tone} id={`${id}-${tone}`} viewBox="0 0 10 10" refX={9} refY={5} markerWidth={7} markerHeight={7} orient="auto-start-reverse">
                <path d="M0,0 L10,5 L0,10 z" className={MARK_STYLE[tone]} />
              </marker>
            ))}
          </defs>

          {LANES.map((l, i) => (
            <g key={i}>
              <rect x={l.x} y={l.y} width={l.w} height={l.h} rx={14} className={l.cls} />
              {l.title && <text x={l.x + 15} y={l.y + 26} className="fill-slate-500 text-[11px] font-bold uppercase tracking-[0.12em] dark:fill-slate-400">{l.title}</text>}
            </g>
          ))}
          <text x={495} y={618} textAnchor="end" className="fill-amber-700 text-[11px] font-bold uppercase tracking-[0.12em] dark:fill-amber-300">People who help</text>

          {/* The provider's trust boundary */}
          <rect x={538} y={90} width={355} height={536} rx={12} fill="none" strokeWidth={1.2} strokeDasharray="3 4" className="stroke-brand/60 dark:stroke-emerald-300/50" />
          <text x={545} y={648} className="fill-slate-600 text-[11.5px] font-semibold dark:fill-slate-300">Inside the provider's boundary: names, risk, contacts.</text>
          <text x={545} y={666} className="fill-slate-500 text-[11px] dark:fill-slate-400">To Telstra: SIM numbers and postcodes only.</text>
          <text x={545} y={682} className="fill-slate-500 text-[11px] dark:fill-slate-400">To Gemini: case facts, never phone numbers.</text>

          {EDGES.map((e, i) => (
            <g key={i}>
              <polyline points={e.pts.map((p) => p.join(",")).join(" ")} fill="none" strokeWidth={1.7} strokeLinejoin="round"
                className={EDGE_STYLE[e.tone]} markerStart={e.start ? marker(e.tone) : undefined} markerEnd={e.end ? marker(e.tone) : undefined} />
              {e.label && (
                <text x={e.label.x} y={e.label.y} textAnchor={e.label.anchor ?? "start"} className="fill-brand-dark text-[11.5px] font-semibold dark:fill-emerald-300">{e.label.text}</text>
              )}
            </g>
          ))}

          {NODES.map((n, i) => <Box key={i} n={n} />)}

          {/* The recovery engine */}
          <rect x={545} y={262} width={340} height={220} rx={12} strokeWidth={1.8} className="fill-white stroke-brand dark:fill-slate-900 dark:stroke-emerald-300" />
          <text x={560} y={284} className="fill-ink text-[14px] font-semibold dark:fill-white">Recovery engine</text>
          <text x={872} y={284} textAnchor="end" className="fill-slate-500 text-[11px] dark:fill-slate-400">Python, FastAPI</text>
          {STAGES.map((st, i) => {
            const y = 298 + i * 36;
            return (
              <g key={st.name}>
                <rect x={557} y={y} width={316} height={32} rx={8} className="fill-brand-light/60 dark:fill-emerald-500/10" />
                <text x={569} y={y + 21} className="fill-brand-dark text-[12.5px] font-bold dark:fill-emerald-300">{st.name}</text>
                <text x={641} y={y + 21} className="fill-slate-600 text-[11.5px] dark:fill-slate-300">{st.what}</text>
                {st.badge && <Badge x={861} y={y + 16} n={st.badge} />}
              </g>
            );
          })}

          {/* Demo note */}
          <rect x={25} y={292} width={185} height={132} rx={10} fill="none" strokeDasharray="4 4" strokeWidth={1.2} className="stroke-slate-300 dark:stroke-white/20" />
          {["In the demo: two phones", "play Arthur's pendant and", "his daughter; a simulator", "plays everyone else.", "Operations mode: real", "alarms and people only."].map((line, i) => (
            <text key={i} x={37} y={315 + i * 17} className={cx("text-[11.5px]", i === 0 || i === 4 ? "fill-slate-700 font-semibold dark:fill-slate-200" : "fill-slate-500 dark:fill-slate-400")}>{line}</text>
          ))}
        </svg>
      </div>

      <div className="mt-3 flex flex-wrap gap-x-5 gap-y-1.5 text-[12px] text-slate-600 dark:text-slate-300">
        <span className="inline-flex items-center gap-1.5"><span className="h-2.5 w-5 rounded-sm bg-emerald-500" /> Telstra API, called live (sandbox)</span>
        <span className="inline-flex items-center gap-1.5"><span className="h-2.5 w-5 rounded-sm border-2 border-dashed border-violet-400" /> API we propose Telstra adds</span>
        <span className="inline-flex items-center gap-1.5"><span className="h-2.5 w-5 rounded-sm bg-brand" /> The proof: a fresh test</span>
        <span className="inline-flex items-center gap-1.5"><span className="h-2.5 w-5 rounded-sm bg-amber-500" /> A person acts (an operator approves first)</span>
        <span className="inline-flex items-center gap-1.5"><span className="grid h-4 w-4 place-items-center rounded-full bg-brand text-[9px] font-bold text-white">1</span> Step in the flow</span>
      </div>

      {!compact && (
        <ol className="mt-5 grid gap-x-6 gap-y-3 text-[13px] sm:grid-cols-2 lg:grid-cols-3">
          {STEPS.map((s) => (
            <li key={s.n} className="flex gap-2.5">
              <span className="mt-0.5 grid h-5 w-5 shrink-0 place-items-center rounded-full bg-brand text-[11px] font-bold text-white dark:bg-emerald-400 dark:text-slate-900">{s.n}</span>
              <span className="text-slate-600 dark:text-slate-300"><b className="text-ink dark:text-white">{s.title}.</b> {s.text}</span>
            </li>
          ))}
        </ol>
      )}
    </div>
  );
}
