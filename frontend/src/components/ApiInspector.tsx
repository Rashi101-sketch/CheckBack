import { ChevronRight, Lightbulb, Loader2, PlugZap, X } from "lucide-react";
import { useState } from "react";
import { api } from "../lib/api";
import { cx, hhmm, sourceBadge } from "../lib/format";
import type { ApiRow, Snapshot } from "../lib/types";

const APIS = ["Network Availability", "Loss of Connectivity", "Location Verification", "Location Retrieval"];

const ROLE: Record<string, string> = {
  "Network Availability": "Is there an outage where this alarm is? When did service return?",
  "Loss of Connectivity": "Which alarm SIMs dropped off the network, and why (reason code).",
  "Location Verification": "Is this mobile pendant inside the outage area? (yes / no / partly)",
  "Location Retrieval": "Roughly where is a pendant whose silence isn't explained?",
};

export const PROPOSED = [
  { name: "Reconnect nudge", ask: "Expose Cisco Control Center's Cancel Location as a rate-limited API, so a stuck SIM can be told to re-register.", why: "Fixes stuck devices without anyone visiting. CheckBack paces nudges to protect network signalling." },
  { name: "Back-online event", ask: "Add a 'reconnected' notification to Loss of Connectivity.", why: "Today there is a loss event but no restore event, so recovery must be inferred." },
  { name: "Settable detection time", ask: "Let life-safety SIMs choose a shorter silent-loss detection time.", why: "A pendant that dies quietly should be noticed in minutes, not hours." },
  { name: "Outage webhooks", ask: "Push Network Availability changes (started, restored) instead of polling.", why: "Recovery checks start the moment Telstra marks service restored." },
  { name: "Outage areas as polygons", ask: "Return affected_area for every record (the sandbox sends none).", why: "Match alarms to an outage precisely instead of by postcode." },
];

function Json({ text }: { text: string | null | undefined }) {
  if (!text) return <div className="text-slate-400">–</div>;
  let pretty = text;
  try {
    pretty = JSON.stringify(JSON.parse(text), null, 2);
  } catch {
    /* show raw */
  }
  return <pre className="max-h-64 overflow-auto rounded-md bg-ink p-2.5 text-[11px] leading-relaxed text-emerald-100 dark:bg-white dark:text-ink">{pretty}</pre>;
}

function CallRow({ r }: { r: ApiRow }) {
  const [open, setOpen] = useState(false);
  const [full, setFull] = useState<ApiRow | null>(null);
  const badge = sourceBadge(r.mode);
  const toggle = () => {
    // The live snapshot carries summaries only; fetch this call's bodies when it's opened.
    if (!open && !full) fetch(`/api/telstra/calls/${r.id}`).then((x) => (x.ok ? x.json() : null)).then(setFull).catch(() => undefined);
    setOpen(!open);
  };
  return (
    <li className="rounded-lg border border-slate-200 bg-white dark:border-white/10 dark:bg-slate-900">
      <button onClick={toggle} className="flex w-full items-start gap-2 px-3 py-2 text-left">
        <ChevronRight size={14} className={cx("mt-0.5 shrink-0 text-slate-400 transition", open && "rotate-90")} />
        <span className="min-w-0 flex-1">
          <span className="flex flex-wrap items-center gap-1.5 text-[13px]">
            <span className="font-semibold text-ink dark:text-white">{r.api}</span>
            <span className={cx("rounded px-1.5 py-0.5 text-[10px] font-semibold", badge.cls)}>{badge.label}</span>
            <span className={cx("rounded px-1.5 py-0.5 font-mono text-[10px]", r.status >= 400 || r.status === 0 ? "bg-rose-100 text-rose-700" : "bg-slate-100 text-slate-600 dark:bg-white/10 dark:text-slate-300")}>
              {r.status || "ERR"}
            </span>
            <span className="ml-auto text-[11px] tabular-nums text-slate-400">{hhmm(r.sim_ts)} · {r.ms} ms</span>
          </span>
          <span className="mt-0.5 block truncate font-mono text-[11px] text-slate-500 dark:text-slate-400">{r.method} {r.path}</span>
          <span className="mt-0.5 block text-[12px] text-slate-600 dark:text-slate-300">{r.summary}</span>
        </span>
      </button>
      {open && (
        <div className="grid gap-2 border-t border-slate-100 p-3 text-[11px] dark:border-white/5">
          <div>
            <div className="mb-1 font-semibold text-slate-600 dark:text-slate-300">Request</div>
            <Json text={full ? full.request : "…"} />
          </div>
          <div>
            <div className="mb-1 font-semibold text-slate-600 dark:text-slate-300">Response</div>
            <Json text={full ? full.response : "…"} />
          </div>
          <div className="text-slate-400">Correlation ID {r.correlation_id}. Tokens are never logged.</div>
        </div>
      )}
    </li>
  );
}

export function ApiInspector({ s, onClose }: { s: Snapshot; onClose: () => void }) {
  const [tab, setTab] = useState<"calls" | "proposed">("calls");
  const [filter, setFilter] = useState<string>("all");
  const [checking, setChecking] = useState(false);
  const [check, setCheck] = useState<{ ok: boolean; text: string } | null>(null);
  const rows = s.api_log.filter((r) => filter === "all" || r.api === filter);
  const counts = s.pipeline.api_calls;

  const liveCheck = async () => {
    setChecking(true);
    setCheck(null);
    try {
      const res = await api.liveCheck();
      setCheck({ ok: res.all_live, text: res.all_live ? `All ${res.calls.length} calls answered live by the Telstra sandbox just now.` : "Some calls fell back to recorded answers. See the list." });
      setFilter("all");
    } catch (e) {
      setCheck({ ok: false, text: (e as Error).message });
    } finally {
      setChecking(false);
    }
  };

  return (
    <div className="fixed inset-0 z-[1000] flex justify-end bg-ink/30 backdrop-blur-[1px] dark:bg-black/50" onClick={onClose}>
      <aside onClick={(e) => e.stopPropagation()} className="flex h-full w-full max-w-[560px] animate-slideIn flex-col bg-slate-50 shadow-2xl">
        <div className="flex items-center gap-2 border-b border-slate-200 bg-white px-4 py-3 dark:border-white/10 dark:bg-slate-900">
          <PlugZap size={18} className="text-brand-dark" />
          <h2 className="font-semibold text-ink dark:text-white">Telstra API inspector</h2>
          <button onClick={onClose} className="ml-auto rounded-md p-1.5 text-slate-500 hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-white/10" aria-label="Close">
            <X size={18} />
          </button>
        </div>
        <div className="flex gap-1 border-b border-slate-200 bg-white px-3 dark:border-white/10 dark:bg-slate-900">
          {(["calls", "proposed"] as const).map((t) => (
            <button key={t} onClick={() => setTab(t)} className={cx("border-b-2 px-3 py-2 text-[13px] font-medium", tab === t ? "border-brand text-ink dark:text-white" : "border-transparent text-slate-500 dark:text-slate-400")}>
              {t === "calls" ? "Calls this demo made" : "APIs we propose"}
            </button>
          ))}
        </div>
        {tab === "calls" ? (
          <div className="flex min-h-0 flex-1 flex-col">
            <div className="space-y-2 border-b border-slate-200 bg-white p-3 dark:border-white/10 dark:bg-slate-900">
              <div className="grid grid-cols-2 gap-2">
                {APIS.map((a) => (
                  <button key={a} onClick={() => setFilter(filter === a ? "all" : a)} className={cx("rounded-lg border px-2.5 py-2 text-left transition", filter === a ? "border-ink bg-slate-50 dark:bg-white/5" : "border-slate-200 hover:bg-slate-50 dark:border-white/10 dark:hover:bg-white/5")}>
                    <div className="flex items-center justify-between text-[12px] font-semibold text-ink dark:text-white">
                      {a} <span className="tabular-nums text-slate-500 dark:text-slate-400">{counts[a] || 0}</span>
                    </div>
                    <div className="mt-0.5 text-[11px] leading-snug text-slate-500 dark:text-slate-400">{ROLE[a]}</div>
                  </button>
                ))}
              </div>
              <div className="flex items-center gap-2">
                <button
                  onClick={liveCheck}
                  disabled={checking || !s.config.live_capable}
                  title={s.config.live_capable ? "Call all four APIs against the Telstra sandbox now" : "This server has no sandbox credentials (offline replay)"}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-brand-dark px-3 py-1.5 text-[13px] font-medium text-white hover:bg-emerald-800 disabled:opacity-40"
                >
                  {checking ? <Loader2 size={14} className="animate-spin" /> : <PlugZap size={14} />} Run live check
                </button>
                {check && <span className={cx("text-[12px]", check.ok ? "text-emerald-700" : "text-amber-700")}>{check.text}</span>}
                {!s.config.live_capable && !check && <span className="text-[12px] text-slate-500 dark:text-slate-400">Offline: showing recorded sandbox answers.</span>}
              </div>
            </div>
            <ul className="min-h-0 flex-1 space-y-2 overflow-y-auto p-3">
              {rows.map((r) => <CallRow key={r.id} r={r} />)}
              {rows.length === 0 && <li className="py-8 text-center text-sm text-slate-400">No calls yet.</li>}
            </ul>
          </div>
        ) : (
          <div className="min-h-0 flex-1 space-y-3 overflow-y-auto p-4">
            <p className="text-[13px] text-slate-600 dark:text-slate-300">
              What CheckBack would do with five small additions to Telstra's APIs. The reconnect nudge runs in this demo as a
              <b> simulated proposed API</b>, labelled as such in the call list.
            </p>
            {PROPOSED.map((p) => (
              <div key={p.name} className="rounded-lg border border-violet-200 bg-white p-3 dark:bg-slate-900">
                <div className="flex items-center gap-2 font-semibold text-ink dark:text-white">
                  <Lightbulb size={15} className="text-violet-600" /> {p.name}
                </div>
                <div className="mt-1 text-[13px] text-slate-700 dark:text-slate-200">{p.ask}</div>
                <div className="mt-1 text-[12px] text-slate-500 dark:text-slate-400">{p.why}</div>
              </div>
            ))}
          </div>
        )}
      </aside>
    </div>
  );
}
