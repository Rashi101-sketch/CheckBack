import { ArrowRight, ChevronRight, Lightbulb, Loader2, MapPin, Radio, RefreshCw, ScanSearch, ShieldCheck, Timer, WifiOff, X, Zap } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { api } from "../lib/api";
import { cx, hhmm, sourceBadge } from "../lib/format";
import type { ApiRow, Snapshot } from "../lib/types";

const APIS = [
  { name: "Loss of Connectivity", Icon: WifiOff, role: "Which alarm lost its mobile connection?", decision: "Open a recovery case" },
  { name: "Network Availability", Icon: Radio, role: "Is there an outage in the area?", decision: "Separate outage from unexplained silence" },
  { name: "Location Verification", Icon: ShieldCheck, role: "Is the pendant inside the affected area?", decision: "Check whether the outage applies" },
  { name: "Location Retrieval", Icon: MapPin, role: "Where should we investigate next?", decision: "Find the area for the next network check" },
  { name: "IoT Connectivity Service", Icon: ScanSearch, role: "Is the SIM active, blocked, and when was it last connected?", decision: "A SIM problem is fixed with Telstra, never by calling the customer" },
  { name: "Control Center session", Icon: Timer, role: "Does the network still hold a session for this SIM?", decision: "Stale session: reconnect. No session: only the device can come back" },
  { name: "Reconnect nudge", Icon: RefreshCw, role: "Can the network make this SIM attach afresh?", decision: "Accepted and paced, or refused with the reason" },
];

export const PROPOSED = [
  { name: "Reconnect nudge", ask: "A guarded, paced API for the Cancel Location that Control Center already has. It refuses a SIM that is not registered, suspended, in an outage or working, and paces the rest.", why: "Recover stale SIMs without calling anyone, and without a signalling storm.", label: "Running here: reference implementation" },
  { name: "Attach attempts and reject cause", ask: "For a silent SIM: is the device trying to attach, and what did the network answer?", why: "Tell a locked-out modem from a dead one before sending anyone.", label: "Suggested capability" },
  { name: "Back-online event", ask: "Notify CheckBack when the SIM reconnects.", why: "Start delivery verification sooner.", label: "Suggested capability" },
  { name: "Settable detection time", ask: "Let providers choose the silent-loss detection window for critical alarms.", why: "Notice silent devices sooner.", label: "Suggested capability" },
  { name: "Outage webhooks", ask: "Push outage and restoration events instead of repeated polling.", why: "Reduce calls and start recovery promptly.", label: "Suggested capability" },
  { name: "Outage areas as polygons", ask: "Include the affected area in every outage response.", why: "Target the affected devices more precisely.", label: "Suggested capability" },
];

function Json({ text }: { text: string | null | undefined }) {
  if (!text) return <p className="rounded-lg bg-slate-100 p-3 text-xs text-slate-500 dark:bg-white/5">No body recorded.</p>;
  let pretty = text;
  try { pretty = JSON.stringify(JSON.parse(text), null, 2); } catch { /* retain the original response */ }
  return <pre className="max-h-56 overflow-auto rounded-lg bg-slate-950 p-3 text-[11px] leading-relaxed text-emerald-100">{pretty}</pre>;
}

function CallRow({ row }: { row: ApiRow }) {
  const [open, setOpen] = useState(false);
  const [full, setFull] = useState<ApiRow | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const badge = sourceBadge(row.mode);
  async function toggle() {
    setOpen(!open);
    if (open || full || loading) return;
    setLoading(true);
    setError(null);
    try { setFull(await api.apiCall(row.id)); }
    catch (err) { setError(err instanceof Error ? err.message : "Could not load this call."); }
    finally { setLoading(false); }
  }
  return <li className="overflow-hidden rounded-xl border border-slate-200 bg-white dark:border-white/10 dark:bg-slate-900">
    <button onClick={toggle} aria-expanded={open} className="flex w-full items-start gap-2.5 px-3 py-3 text-left">
      <ChevronRight size={14} className={cx("mt-1 shrink-0 text-slate-400 transition-transform", open && "rotate-90")} />
      <span className="min-w-0 flex-1">
        <span className="flex flex-wrap items-center gap-2">
          <span className="text-xs font-semibold text-ink dark:text-white">{row.api}</span>
          <span className={cx("rounded-full px-2 py-0.5 text-[10px] font-medium", badge.cls)}>{badge.label}</span>
          <span className="ml-auto text-[10px] tabular-nums text-slate-400">{hhmm(row.sim_ts)}</span>
        </span>
        <span title={row.summary} className="mt-1 block truncate text-xs text-slate-500 dark:text-slate-400">{row.summary}</span>
      </span>
      <span className={cx("mt-0.5 rounded-md px-1.5 py-0.5 font-mono text-[10px]", row.status >= 400 || !row.status ? "bg-rose-50 text-rose-700" : "bg-emerald-50 text-emerald-700")}>{row.status || "ERR"}</span>
    </button>
    {open && <div className="space-y-3 border-t border-slate-100 px-3 pb-3 pt-2 dark:border-white/10">
      <div className="flex items-center gap-2 text-[11px] text-slate-500"><span className="rounded bg-slate-100 px-1.5 py-0.5 font-semibold dark:bg-white/10">{row.method}</span><code className="min-w-0 break-all">{row.path}</code><span className="ml-auto shrink-0">{row.ms} ms</span></div>
      {loading ? <p role="status" className="flex items-center gap-2 py-2 text-xs text-slate-500"><Loader2 size={13} className="animate-spin" />Loading evidence…</p> : error ? <p role="alert" className="text-xs text-amber-700">{error}</p> : <div className="grid gap-3 sm:grid-cols-2">
        <div><p className="mb-1.5 text-[10px] font-semibold uppercase tracking-wider text-slate-400">Request</p><Json text={full?.request} /></div>
        <div><p className="mb-1.5 text-[10px] font-semibold uppercase tracking-wider text-slate-400">Response</p><Json text={full?.response} /></div>
      </div>}
      <p className="break-all text-[10px] text-slate-400">Correlation ID · {row.correlation_id}</p>
    </div>}
  </li>;
}

export function ApiInspector({ s, onClose }: { s: Snapshot; onClose: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [tab, setTab] = useState<"used" | "suggested">("used");
  const [filter, setFilter] = useState("all");
  const [checking, setChecking] = useState(false);
  const [check, setCheck] = useState<{ ok: boolean; text: string } | null>(null);
  const rows = s.api_log.filter((row) => filter === "all" || row.api === filter);
  const used = APIS.filter((item) => (s.pipeline.api_calls[item.name] || 0) > 0).length;
  useEffect(() => {
    const element = dialog.current;
    element?.showModal();
    return () => element?.close();
  }, []);
  async function liveCheck() {
    setChecking(true);
    setCheck(null);
    try {
      const result = await api.liveCheck();
      setCheck({ ok: result.all_live, text: result.all_live ? "All four APIs answered live." : "Some calls used recorded responses. See the evidence below." });
      setFilter("all");
    } catch (err) { setCheck({ ok: false, text: err instanceof Error ? err.message : "Sandbox check failed." }); }
    finally { setChecking(false); }
  }
  return <dialog ref={dialog} aria-labelledby="api-panel-title" onCancel={(event) => { event.preventDefault(); onClose(); }}
    onClick={(event) => { if (event.target === event.currentTarget) onClose(); }}
    className="fixed inset-y-0 left-auto right-0 m-0 h-full max-h-none w-full max-w-3xl border-0 bg-slate-50 p-0 text-ink shadow-2xl backdrop:bg-ink/40 backdrop:backdrop-blur-sm dark:bg-slate-950 dark:text-white">
    <div className="flex h-full min-h-0 flex-col">
      <header className="flex items-start gap-3 border-b border-slate-200 bg-white px-5 py-4 dark:border-white/10 dark:bg-slate-900">
        <span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-emerald-50 text-emerald-700 dark:bg-emerald-500/10 dark:text-emerald-300"><Radio size={19} /></span>
        <div className="min-w-0 flex-1"><h2 id="api-panel-title" className="text-lg font-semibold tracking-tight">Network intelligence</h2><p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">The signals behind each recovery decision.</p></div>
        <button autoFocus onClick={onClose} aria-label="Close API panel" className="rounded-lg p-2 text-slate-500 hover:bg-slate-100 dark:hover:bg-white/10"><X size={18} /></button>
      </header>
      <div role="tablist" aria-label="API sections" className="flex gap-5 border-b border-slate-200 bg-white px-5 dark:border-white/10 dark:bg-slate-900">
        {(["used", "suggested"] as const).map((item) => <button key={item} role="tab" id={`api-tab-${item}`} aria-controls={`api-panel-${item}`} aria-selected={tab === item}
          tabIndex={tab === item ? 0 : -1}
          onClick={() => setTab(item)} onKeyDown={(event) => { if (event.key === "ArrowRight" || event.key === "ArrowLeft") { const next = item === "used" ? "suggested" : "used"; setTab(next); document.getElementById(`api-tab-${next}`)?.focus(); } }}
          className={cx("border-b-2 py-3 text-xs font-semibold", tab === item ? "border-emerald-600 text-emerald-700 dark:text-emerald-300" : "border-transparent text-slate-400")}>
          {item === "used" ? "APIs used" : "Suggested APIs"}<span className="ml-2 rounded-md bg-slate-100 px-1.5 py-0.5 text-[10px] text-slate-500 dark:bg-white/10">{item === "used" ? used : PROPOSED.length}</span>
        </button>)}
      </div>
      <div role="tabpanel" id={`api-panel-${tab}`} aria-labelledby={`api-tab-${tab}`} className="min-h-0 flex-1 overflow-y-auto p-5">
        {tab === "used" ? <>
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2"><p className="text-xs text-slate-500 dark:text-slate-400">Four featured Telstra APIs, two more for the diagnosis, and the API we propose. Each answers a different question.</p>
            <span className="rounded-full border border-slate-200 bg-white px-2.5 py-1 text-[10px] font-medium text-slate-500 dark:border-white/10 dark:bg-slate-900">{s.mode === "live" ? "Check each call for its source" : "Recorded sandbox responses"}</span>
          </div>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">{APIS.map(({ name, Icon, role, decision }) => {
            const latest = s.api_log.find((row) => row.api === name);
            const badge = latest ? sourceBadge(latest.mode) : null;
            return <button key={name} aria-pressed={filter === name} onClick={() => setFilter(filter === name ? "all" : name)}
              className={cx("rounded-xl border bg-white p-3.5 text-left transition dark:bg-slate-900", filter === name ? "border-emerald-500 ring-1 ring-emerald-500/20" : "border-slate-200 hover:border-emerald-400 dark:border-white/10")}>
              <span className="flex items-center gap-2"><span className="grid h-8 w-8 place-items-center rounded-lg bg-slate-100 text-slate-600 dark:bg-white/5 dark:text-slate-300"><Icon size={16} /></span><span className="flex-1 text-xs font-semibold">{name}</span><span className="text-xs tabular-nums text-slate-400">{s.pipeline.api_calls[name] || 0}</span></span>
              <span className="mt-3 block text-[13px] font-medium leading-snug">{role}</span>
              <span className="mt-1.5 flex items-start gap-1.5 text-[11px] text-slate-500 dark:text-slate-400"><ArrowRight size={12} className="mt-0.5 shrink-0" />{decision}</span>
              <span className={cx("mt-3 inline-block rounded-full px-2 py-0.5 text-[10px] font-medium", badge?.cls || "bg-slate-100 text-slate-400 dark:bg-white/5")}>{badge?.label || "Not called yet"}</span>
            </button>;
          })}</div>
          <div className="mb-3 mt-6 flex items-center justify-between gap-3"><h3 className="text-xs font-semibold">Call evidence <span className="ml-1 font-normal text-slate-400">{rows.length}</span></h3>
            {filter !== "all" && <button onClick={() => setFilter("all")} className="text-[11px] font-medium text-emerald-700 dark:text-emerald-300">Show all APIs</button>}
            {s.config.live_capable && <button onClick={liveCheck} disabled={checking} className="ml-auto inline-flex items-center gap-1.5 rounded-md border border-slate-200 bg-white px-2.5 py-1.5 text-[11px] font-medium disabled:opacity-50 dark:border-white/10 dark:bg-slate-900">{checking ? <Loader2 size={12} className="animate-spin" /> : <Zap size={12} />}Check sandbox</button>}
          </div>
          {check && <p role="status" className={cx("mb-3 rounded-lg p-2.5 text-xs", check.ok ? "bg-emerald-50 text-emerald-800" : "bg-amber-50 text-amber-800")}>{check.text}</p>}
          <ul className="space-y-2">{rows.map((row) => <CallRow key={row.id} row={row} />)}{rows.length === 0 && <li className="rounded-xl border border-dashed border-slate-300 py-8 text-center text-xs text-slate-400">No calls for this API yet.</li>}</ul>
        </> : <>
          <div className="mb-4 rounded-xl border border-violet-200 bg-violet-50 p-4 dark:border-violet-500/20 dark:bg-violet-500/5"><p className="flex items-center gap-2 text-sm font-semibold text-violet-900 dark:text-violet-200"><Lightbulb size={16} />What would make recovery faster?</p><p className="mt-1.5 text-xs leading-relaxed text-violet-700 dark:text-violet-300">Six additions to Telstra’s APIs. The reconnect nudge runs in this app as a reference implementation: open one of its calls under “APIs used” to see real requests, queue positions and refusals.</p></div>
          <ol className="space-y-3">{PROPOSED.map((proposal, index) => <li key={proposal.name} className="flex gap-3 rounded-xl border border-slate-200 bg-white p-4 dark:border-white/10 dark:bg-slate-900">
            <span className="mt-0.5 grid h-7 w-7 shrink-0 place-items-center rounded-lg bg-violet-50 text-[11px] font-semibold text-violet-600 dark:bg-violet-500/10 dark:text-violet-300">{String(index + 1).padStart(2, "0")}</span>
            <div className="min-w-0 flex-1"><div className="flex flex-wrap items-center gap-2"><h3 className="text-sm font-semibold">{proposal.name}</h3><span className="rounded-full bg-slate-100 px-2 py-0.5 text-[9px] font-medium text-slate-500 dark:bg-white/5">{proposal.label}</span></div><p className="mt-1.5 text-xs leading-relaxed text-slate-500 dark:text-slate-400">{proposal.ask}</p><p className="mt-3 flex items-center gap-1.5 text-xs font-medium text-emerald-700 dark:text-emerald-300"><ArrowRight size={12} />{proposal.why}</p></div>
          </li>)}</ol>
        </>}
      </div>
    </div>
  </dialog>;
}
