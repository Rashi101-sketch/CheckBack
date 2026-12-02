import { Activity, ChevronDown } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { api } from "../lib/api";
import { cx } from "../lib/format";
import type { Diagnosis } from "../lib/types";

function time(value: string | null) {
  return value ? new Intl.DateTimeFormat("en-AU", { timeZone: "Australia/Melbourne", hour: "2-digit", minute: "2-digit", second: "2-digit" }).format(new Date(value)) : "Not observed";
}

function reading(key: string, value: string | number | boolean) {
  if (key === "battery") return `${value}%`;
  if (key === "rsrp_dbm") return `${value} dBm`;
  if (typeof value === "boolean") return value ? "Yes" : "No";
  return String(value).replaceAll("_", " ");
}

export function DeviceDiagnosis({ deviceId, version }: { deviceId: string; version: number }) {
  const [data, setData] = useState<Diagnosis | null>(null);
  const [error, setError] = useState<string | null>(null);
  const dirty = useRef(true);
  useEffect(() => { dirty.current = true; }, [version]);
  // Coalesce live event bursts; an idle panel refreshes only every 30 seconds for expiry checks.
  useEffect(() => {
    let alive = true;
    let loading = false;
    let lastRead = -Infinity;
    dirty.current = true;
    function load() {
      if (document.hidden || loading || (!dirty.current && performance.now() - lastRead < 30000)) return;
      loading = true;
      dirty.current = false;
      lastRead = performance.now();
      api.diagnosis(deviceId).then((value) => { if (alive) { setData(value); setError(null); } })
        .catch((err: Error) => { if (alive) setError(err.message); })
        .finally(() => { loading = false; });
    }
    setData(null);
    load();
    const timer = window.setInterval(load, 2000);
    return () => { alive = false; window.clearInterval(timer); };
  }, [deviceId]);

  if (!data) return <p className="mt-3 text-xs text-slate-500" role={error ? "alert" : "status"}>{error || "Reading last-known device health…"}</p>;
  const first = data.causes[0];
  const engineer = data.engineer === "recommended" ? "Technical / engineer review recommended" :
    data.engineer === "undetermined" ? "Engineer need not established" : "No engineer indicated by this evidence";
  return <details className="mt-3 rounded-lg border border-slate-200 bg-slate-50/70 text-xs dark:border-white/10 dark:bg-white/5">
    <summary className="flex cursor-pointer list-none items-start gap-2 px-3 py-2.5">
      <Activity size={14} className="mt-0.5 shrink-0 text-brand-dark" />
      <span className="min-w-0 flex-1"><span className="font-semibold">Why this happened</span>
        <span className="mt-0.5 block text-slate-600 dark:text-slate-300">{data.summary} · {first.certainty}</span>
      </span><ChevronDown size={14} className="mt-0.5 shrink-0 text-slate-400" />
    </summary>
    <div className="space-y-3 border-t border-slate-200 px-3 py-3 dark:border-white/10">
      <p className="text-[11px] text-slate-500 dark:text-slate-400">Evidence source · {data.source}{data.health_overdue ? " · health report overdue" : ""}</p>
      <p className="text-[11px] text-slate-500 dark:text-slate-400">{data.network ?
        `Network check · ${data.network.status.replaceAll("_", " ")} · ${time(data.network.checked_at)} · ${data.network.source}` : "Network evidence unavailable or stale"}</p>
      <dl className="grid grid-cols-2 gap-2 text-slate-600 dark:text-slate-300">
        <div><dt>Last healthy report</dt><dd className="mt-0.5 font-medium" title={data.last_healthy_at || ""}>{time(data.last_healthy_at)}</dd></div>
        <div><dt>Last disconnection</dt><dd className="mt-0.5 font-medium" title={data.last_loss_at || ""}>{time(data.last_loss_at)}</dd></div>
      </dl>
      <p className="text-[11px] text-slate-500 dark:text-slate-400">Last valid test signal · {time(data.last_test_signal_at)}. Family delivery additionally requires receipt.</p>
      {data.last_loss_at && <p className="text-[11px] text-slate-500 dark:text-slate-400">Loss signal · {data.loss_reason} · received {time(data.loss_received_at)}. Detection time can differ from the physical failure.</p>}
      <div className="overflow-x-auto"><table className="w-full text-left text-[11px]">
        <caption className="mb-1 text-left font-semibold">Last received service observations{data.last_loss_at ? " before the loss" : ""}</caption>
        <thead className="text-slate-500"><tr><th className="py-1 font-medium">Service</th><th className="font-medium">State</th><th className="font-medium">Observed</th></tr></thead>
        <tbody>{data.last_known_services.map((item) => <tr key={item.key} className="border-t border-slate-200/70 dark:border-white/10">
          <td className="py-1">{item.label}</td><td>{reading(item.key, item.value)}</td>
          <td title={item.at} className={cx("whitespace-nowrap", !item.fresh_at_loss && "text-amber-700 dark:text-amber-300")}>{time(item.at)}{!item.fresh_at_loss ? " · stale" : ""}</td>
        </tr>)}</tbody>
      </table>{data.last_known_services.length === 0 && <p className="mt-1 text-slate-500">No device-health observations were available.</p>}</div>
      <ol className="space-y-2">{data.causes.map((cause) => <li key={cause.code} className="rounded-md border border-slate-200 bg-white px-2.5 py-2 dark:border-white/10 dark:bg-slate-900">
        <p className="font-semibold">{cause.title} <span className="font-normal text-slate-500">· {cause.certainty}</span></p>
        {cause.evidence.map((line) => <p key={line} className="mt-1 text-slate-600 dark:text-slate-300">{line}</p>)}
        <p className="mt-1.5"><strong>Next check</strong> · {cause.next_check}</p>
      </li>)}</ol>
      <p className="font-medium">{engineer}</p>
      {data.current_findings.map((item) => <p key={item.title} className="rounded-md bg-amber-50 p-2 text-amber-900 dark:bg-amber-500/10 dark:text-amber-200">
        <strong>{item.title}</strong> · {time(item.at)}<br />{item.next_check}
      </p>)}
      <p className="text-emerald-700 dark:text-emerald-300">{data.delivery_verified ? `Fresh delivery verified at ${time(data.delivery_verified_at)}.` : "Alarm delivery still needs a fresh test."}</p>
      <p className="text-[11px] leading-relaxed text-slate-500 dark:text-slate-400">{data.limitations}</p>
      {error && <p role="alert" className="text-amber-700">Latest refresh failed · showing previously received evidence.</p>}
    </div>
  </details>;
}
