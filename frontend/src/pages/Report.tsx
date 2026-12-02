import { Download } from "lucide-react";
import { useMemo } from "react";
import { TopBar } from "../components/TopBar";
import { api } from "../lib/api";
import { cx, GROUPS, hhmm, minutesBetween } from "../lib/format";
import { useLive } from "../lib/live";
import type { Snapshot } from "../lib/types";

function Tile({ label, value, hint, tone = "ink" }: { label: string; value: string | number; hint?: string; tone?: "ink" | "good" }) {
  return (
    <div className="rounded-xl bg-white p-4 shadow-card ring-1 ring-slate-200/70 dark:bg-slate-900 dark:ring-white/10">
      <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">{label}</div>
      <div className={cx("mt-1 text-3xl font-semibold tabular-nums", tone === "good" ? "text-protected-ink" : "text-ink dark:text-white")}>{value}</div>
      {hint && <div className="mt-0.5 text-[12px] text-slate-500 dark:text-slate-400">{hint}</div>}
    </div>
  );
}

export default function Report() {
  const { data: s, connected } = useLive<Snapshot>("console", "", api.state);

  const rows = useMemo(() => {
    if (!s) return [];
    const clients = new Map(s.clients.map((c) => [c.id, c]));
    const devices = new Map(s.devices.map((d) => [d.id, d]));
    return s.cases
      .filter((c) => c.outage_id || !c.explained)
      .map((c) => {
        const d = devices.get(c.device_id)!;
        const cl = clients.get(d.client_id)!;
        return {
          name: cl.name, age: cl.age, model: d.model, group: c.group, status: c.status_label,
          fixed: c.fixed_by ? c.fixed_by.split(",")[0] : "", owner: c.owner || "",
          minutes: c.verified_at ? minutesBetween(c.recovery_from || c.opened_at, c.verified_at) : null,
          person: !!c.people_needed,
        };
      })
      .sort((a, b) => (a.group === "protected" ? 1 : 0) - (b.group === "protected" ? 1 : 0) || a.name.localeCompare(b.name));
  }, [s]);

  if (!s) return <div className="min-h-screen bg-paper"><TopBar s={null} connected={connected} /></div>;
  const m = s.metrics;
  const byFix = new Map<string, number>();
  for (const r of rows) {
    const k = r.group === "protected" ? r.fixed || "came back by itself" : "still open";
    byFix.set(k, (byFix.get(k) || 0) + 1);
  }
  const maxFix = Math.max(1, ...byFix.values());
  const byModel = new Map<string, { total: number; person: number }>();
  for (const r of rows) {
    const e = byModel.get(r.model) || { total: 0, person: 0 };
    e.total += 1;
    if (r.person) e.person += 1;
    byModel.set(r.model, e);
  }

  const csv = () => {
    const head = ["name", "age", "device", "status", "fixed_by", "minutes_to_protected", "owner", "needed_a_person"];
    const body = rows.map((r) => [r.name, r.age, r.model, r.status, r.fixed, r.minutes ?? "", r.owner, r.person ? "yes" : "no"]
      .map((v) => `"${String(v).replace(/"/g, '""')}"`).join(","));
    const blob = new Blob([[head.join(","), ...body].join("\n")], { type: "text/csv" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `checkback-outage-${s.scenario.postcode}.csv`;
    a.click();
    URL.revokeObjectURL(a.href);
  };

  return (
    <div className="min-h-screen bg-paper">
      <TopBar s={s} connected={connected} />
      <main className="mx-auto max-w-6xl space-y-5 p-6">
        <div className="flex flex-wrap items-end gap-3">
          <div>
            <div className="text-[12px] font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">Outage report</div>
            <h1 className="text-3xl font-semibold tracking-tight text-ink dark:text-white">{s.scenario.suburb} {s.scenario.postcode} · {s.scenario.technology}</h1>
            <p className="mt-1 text-slate-600 dark:text-slate-300">
              Telstra outage {hhmm(s.scenario.outage_start)} to {hhmm(s.scenario.outage_end)} ({s.scenario.is_planned ? "planned" : "unplanned"}, {s.scenario.root_cause}). Record from the {s.scenario.source === "live" ? "live" : "recorded"} Telstra sandbox. Clients and alarms are synthetic.
            </p>
          </div>
          <button onClick={csv} disabled={!rows.length} className="ml-auto inline-flex items-center gap-1.5 rounded-lg bg-ink px-4 py-2 text-sm font-medium text-white disabled:opacity-40 dark:bg-white dark:text-ink">
            <Download size={15} /> Export CSV
          </button>
        </div>

        {!m ? (
          <div className="rounded-xl bg-white p-8 text-center text-slate-500 shadow-card dark:bg-slate-900 dark:text-slate-400">No outage has started yet in this demo run.</div>
        ) : (
          <>
            <div className="grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-6">
              <Tile label="Affected" value={m.potentially_affected} hint={`of ${m.clients_in_area} in the area`} />
              <Tile label="Protected" value={`${m.protected}`} hint={`${Math.round((m.protected / Math.max(1, m.potentially_affected)) * 100)}% proven by a fresh test`} tone="good" />
              <Tile label="Median to protected" value={m.median_minutes_to_verified !== null ? `${m.median_minutes_to_verified} min` : "–"} hint="after service returned" />
              <Tile label="People needed" value={m.people_needed} hint="each with a named owner" />
              <Tile label="Calls avoided" value={Math.max(0, m.clients_in_area - m.people_needed)} hint="vs calling everyone" tone="good" />
              <Tile label="Not visible" value={m.not_visible} hint="other networks: daily test" />
            </div>

            {(m.causes?.length ?? 0) > 0 && (
              <section className="rounded-xl bg-white p-5 shadow-card ring-1 ring-slate-200/70 dark:bg-slate-900 dark:ring-white/10">
                <div className="flex flex-wrap items-baseline gap-x-3">
                  <h2 className="font-semibold text-ink dark:text-white">What was actually wrong</h2>
                  <p className="text-[13px] text-slate-500 dark:text-slate-400">
                    {m.diagnosed} alarms did not come back by themselves. Each was diagnosed from network evidence before anyone was called.
                  </p>
                </div>
                <div className="mt-3 overflow-x-auto">
                  <table className="w-full min-w-[640px] text-sm">
                    <thead><tr className="text-left text-[12px] uppercase tracking-wide text-slate-500 dark:text-slate-400"><th className="pb-2">Cause found</th><th className="pb-2">Whose problem</th><th className="pb-2 text-right">Alarms</th><th className="pb-2 text-right">Protected</th><th className="pb-2 text-right">People contacted</th></tr></thead>
                    <tbody>
                      {m.causes.map((c) => (
                        <tr key={c.code} className="border-t border-slate-100 dark:border-white/5">
                          <td className="py-2 font-medium text-ink dark:text-white">{c.title}</td>
                          <td className="py-2 text-slate-600 dark:text-slate-300">{c.cause}</td>
                          <td className="py-2 text-right tabular-nums">{c.count}</td>
                          <td className="py-2 text-right tabular-nums text-protected-ink">{c.protected}</td>
                          <td className={cx("py-2 text-right tabular-nums", c.contacted ? "text-person-ink" : "text-protected-ink")}>{c.contacted || "none"}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <p className="mt-3 text-[13px] text-slate-600 dark:text-slate-300">
                  <b className="text-ink dark:text-white">{m.fixed_without_contact}</b> were fixed without contacting anyone.{" "}
                  <b className="text-ink dark:text-white">{m.steps_skipped}</b> remote steps that could not have worked were never tried, so a person reached those alarms{" "}
                  <b className="text-ink dark:text-white">{m.minutes_not_wasted} alarm-minutes</b> sooner than a fixed order of steps would have.
                </p>
              </section>
            )}

            <div className="grid gap-4 lg:grid-cols-2">
              <section className="rounded-xl bg-white p-5 shadow-card ring-1 ring-slate-200/70 dark:bg-slate-900 dark:ring-white/10">
                <h2 className="mb-3 font-semibold text-ink dark:text-white">How each alarm was protected</h2>
                {[...byFix.entries()].sort((a, b) => b[1] - a[1]).map(([k, n]) => (
                  <div key={k} className="mb-2 flex items-center gap-3 text-sm">
                    <div className="w-44 shrink-0 capitalize text-slate-700 dark:text-slate-200">{k}</div>
                    <div className="h-5 flex-1 rounded bg-slate-100 dark:bg-white/10">
                      <div className={cx("h-full rounded", k === "still open" ? "bg-person" : "bg-protected")} style={{ width: `${(n / maxFix) * 100}%` }} />
                    </div>
                    <div className="w-8 text-right tabular-nums text-slate-600 dark:text-slate-300">{n}</div>
                  </div>
                ))}
              </section>
              <section className="rounded-xl bg-white p-5 shadow-card ring-1 ring-slate-200/70 dark:bg-slate-900 dark:ring-white/10">
                <h2 className="mb-3 font-semibold text-ink dark:text-white">Device models that needed help</h2>
                <table className="w-full text-sm">
                  <thead><tr className="text-left text-[12px] uppercase tracking-wide text-slate-500 dark:text-slate-400"><th className="pb-2">Model</th><th className="pb-2 text-right">Affected</th><th className="pb-2 text-right">Needed a person</th></tr></thead>
                  <tbody>
                    {[...byModel.entries()].sort((a, b) => b[1].person - a[1].person).map(([model, e]) => (
                      <tr key={model} className="border-t border-slate-100 dark:border-white/5"><td className="py-1.5 text-slate-700 dark:text-slate-200">{model}</td><td className="py-1.5 text-right tabular-nums">{e.total}</td><td className="py-1.5 text-right tabular-nums">{e.person}</td></tr>
                    ))}
                  </tbody>
                </table>
                <p className="mt-3 text-[12px] text-slate-500 dark:text-slate-400">Models that keep needing restarts are a firmware or supplier conversation, with evidence.</p>
              </section>
            </div>

            <section className="overflow-hidden rounded-xl bg-white shadow-card ring-1 ring-slate-200/70 dark:bg-slate-900 dark:ring-white/10">
              <h2 className="px-5 pt-4 font-semibold text-ink dark:text-white">Every affected alarm</h2>
              <div className="overflow-x-auto p-3">
                <table className="w-full min-w-[720px] text-sm">
                  <thead><tr className="text-left text-[12px] uppercase tracking-wide text-slate-500 dark:text-slate-400"><th className="p-2">Client</th><th className="p-2">Device</th><th className="p-2">Status</th><th className="p-2">Fixed by</th><th className="p-2 text-right">Minutes</th><th className="p-2">Owner</th></tr></thead>
                  <tbody>
                    {rows.map((r) => (
                      <tr key={r.name + r.model} className="border-t border-slate-100 dark:border-white/5">
                        <td className="p-2 font-medium text-ink dark:text-white">{r.name}, {r.age}</td>
                        <td className="p-2 text-slate-600 dark:text-slate-300">{r.model}</td>
                        <td className="p-2"><span className={cx("rounded-full px-2 py-0.5 text-[12px] font-medium", GROUPS[r.group].bg, GROUPS[r.group].text)}>{r.status}</span></td>
                        <td className="p-2 text-slate-600 dark:text-slate-300">{r.fixed || "–"}</td>
                        <td className="p-2 text-right tabular-nums text-slate-600 dark:text-slate-300">{r.minutes ?? "–"}</td>
                        <td className="p-2 text-slate-600 dark:text-slate-300">{r.owner || "–"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          </>
        )}
      </main>
    </div>
  );
}
