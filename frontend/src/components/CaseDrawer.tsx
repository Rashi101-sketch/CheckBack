import { Check, CircleDashed, Loader2, MessageSquareText, Phone, Send, Smartphone, UserRound, X } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { api, type CaseActionName } from "../lib/api";
import { cx, GROUPS, hhmm } from "../lib/format";
import type { CaseDetail, Snapshot } from "../lib/types";
import { SourceChip } from "./ActivityFeed";
import { PhoneLinks } from "./PhoneLinks";
import { DeviceDiagnosis } from "./DeviceDiagnosis";
import { DiagnosisCard } from "./DiagnosisCard";

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="border-t border-slate-100 px-5 py-4 dark:border-white/5">
      <h3 className="mb-2 text-[11px] font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">{title}</h3>
      {children}
    </section>
  );
}

function Btn({ onClick, busy, children, tone = "secondary" }: { onClick: () => void; busy?: boolean; children: React.ReactNode; tone?: "primary" | "secondary" | "warn" }) {
  return (
    <button
      onClick={onClick}
      disabled={busy}
      className={cx(
        "inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-[13px] font-medium transition disabled:opacity-50",
        tone === "primary" && "bg-ink text-white hover:bg-ink-3 dark:bg-white dark:text-ink dark:hover:bg-slate-200",
        tone === "secondary" && "bg-white text-slate-700 ring-1 ring-slate-200 hover:bg-slate-50 dark:bg-slate-900 dark:text-slate-200 dark:ring-white/10 dark:hover:bg-white/5",
        tone === "warn" && "bg-white text-urgent-ink ring-1 ring-rose-200 hover:bg-rose-50 dark:bg-slate-900",
      )}
    >
      {children}
    </button>
  );
}

export function CaseDrawer({ caseId, s, onClose, onError }: { caseId: number; s: Snapshot; onClose: () => void; onError: (m: string) => void }) {
  const [d, setD] = useState<CaseDetail | null>(null);
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState("");
  const [owner, setOwner] = useState("");

  const load = useCallback(() => {
    api.caseDetail(caseId).then(setD).catch((e: Error) => onError(e.message));
  }, [caseId, onError]);
  // Refresh whenever anything changes in the demo (the snapshot version moves).
  useEffect(load, [load, s.version]);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  const act = async (fn: () => Promise<unknown>) => {
    setBusy(true);
    try {
      await fn();
      load();
    } catch (e) {
      onError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };
  const action = (name: CaseActionName, extra: { owner?: string; note?: string } = {}) => act(() => api.action(caseId, name, extra));

  const c = d?.case;
  const g = c ? GROUPS[c.group] : null;
  const draft = d?.messages.find((m) => m.direction === "draft");
  const open = c && !["verified", "closed"].includes(c.status);
  const lv = d?.location_checks[d.location_checks.length - 1];

  return (
    <div className="fixed inset-0 z-[1000] flex justify-end bg-ink/30 backdrop-blur-[1px] dark:bg-black/50" onClick={onClose}>
      <aside onClick={(e) => e.stopPropagation()} className="flex h-full w-full max-w-[540px] animate-slideIn flex-col overflow-hidden bg-white shadow-2xl">
        {!d || !c || !g ? (
          <div className="grid flex-1 place-items-center text-slate-400"><Loader2 className="animate-spin" /></div>
        ) : (
          <>
            <header className="flex items-start gap-3 px-5 pb-4 pt-5">
              <div className="grid h-11 w-11 shrink-0 place-items-center rounded-full text-lg font-semibold text-white" style={{ background: g.hex }}>
                {d.client.name[0]}
              </div>
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <h2 className="text-xl font-semibold text-ink dark:text-white">{d.client.name}, {d.client.age}</h2>
                  <span className={cx("rounded-full px-2.5 py-0.5 text-[12px] font-medium", g.bg, g.text)}>{c.status_label}</span>
                </div>
                <p className="mt-0.5 text-[13px] text-slate-500 dark:text-slate-400">
                  {d.client.lives_alone ? "Lives alone · " : ""}
                  {d.client.risk} risk · {d.client.monitoring === "family" ? `monitored by ${d.client.contact_name || "family"}` : "monitoring centre"} ·{" "}
                  {d.model.name} on {d.device.carrier}
                </p>
                {d.client.story && <p className="mt-1.5 text-[13px] italic text-slate-600 dark:text-slate-300">{d.client.story}</p>}
              </div>
              <button onClick={onClose} className="rounded-md p-1.5 text-slate-500 hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-white/10" aria-label="Close">
                <X size={18} />
              </button>
            </header>

            <div className="min-h-0 flex-1 overflow-y-auto">
              {c.diagnosis && <div className="mx-5 mb-3"><DiagnosisCard v={c.diagnosis} reconnect={d.reconnect} /></div>}
              <div className="mx-5 mb-3"><DeviceDiagnosis deviceId={d.device.id} version={s.version} /></div>
              <div className={cx("mx-5 mb-4 rounded-xl p-4", g.bg)}>
                <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">{open ? "Next" : "Outcome"}</div>
                <div className="mt-1 font-medium text-ink dark:text-white">{open ? c.next_action : `Protected at ${hhmm(c.verified_at)}: ${c.fixed_by}`}</div>
                {c.owner && (
                  <div className="mt-2 inline-flex items-center gap-1 rounded bg-white/70 px-2 py-0.5 text-[12px] font-medium text-slate-700 dark:bg-slate-900/70 dark:text-slate-200">
                    <UserRound size={12} /> {c.owner}
                  </div>
                )}
                {draft && (
                  <div className="mt-3 rounded-lg bg-white p-3 shadow-sm dark:bg-slate-900">
                    <div className="mb-1 flex items-center gap-1.5 text-[12px] font-semibold text-slate-600 dark:text-slate-300">
                      <MessageSquareText size={14} /> Draft text to {draft.party}
                    </div>
                    <p className="text-[13px] text-slate-700 dark:text-slate-200">{draft.body}</p>
                    <div className="mt-2.5">
                      <Btn tone="primary" busy={busy} onClick={() => act(() => api.approveFamilyText(caseId))}>
                        <Send size={14} /> Approve and send
                      </Btn>
                    </div>
                  </div>
                )}
                {open && !draft && (
                  <div className="mt-3 flex flex-wrap gap-2">
                    {c.family_test_pending ? (
                      <Btn tone="primary" busy={busy} onClick={() => action("family_confirmed")}><Check size={14} /> Family confirmed the test arrived</Btn>
                    ) : null}
                    {c.rung === "guided_restart" && d.client.monitoring === "centre" && (
                      <>
                        <Btn busy={busy} onClick={() => action("call_reached")}><Phone size={14} /> Reached them</Btn>
                        <Btn busy={busy} onClick={() => action("restart_done")}>Restarted it</Btn>
                        <Btn tone="warn" busy={busy} onClick={() => action("test_failed")}>Test didn't arrive</Btn>
                        <Btn tone="warn" busy={busy} onClick={() => action("call_unreachable")}>Couldn't reach</Btn>
                      </>
                    )}
                    {(c.group === "person" || c.group === "urgent") && (
                      <span className="flex items-center gap-1.5">
                        <input value={owner} onChange={(e) => setOwner(e.target.value)} placeholder="Assign to…" className="w-40 rounded-lg border border-slate-200 px-2.5 py-1.5 text-[13px] dark:border-white/10" />
                        <Btn busy={busy || !owner.trim()} onClick={() => action("assign", { owner: owner.trim() }).then(() => setOwner(""))}>Assign</Btn>
                      </span>
                    )}
                  </div>
                )}
                {!open && c.status === "verified" && (
                  <div className="mt-3"><Btn busy={busy} onClick={() => action("close")}>Close case</Btn></div>
                )}
              </div>

              <Section title="Why it's on the list">
                <ul className="space-y-1.5 text-[13px] text-slate-700 dark:text-slate-200">
                  {c.reason_text && <li>• Telstra Loss of Connectivity: {c.reason_text}{c.reason_code !== null ? ` (code ${c.reason_code})` : ""}</li>}
                  <li>
                    • {c.outage_id ? "Silence explained by the Telstra outage" : c.diagnosis && c.explained ? `Explained by the diagnosis: ${c.diagnosis.title}` : "Silence NOT explained by any Telstra outage"}
                    {lv?.verificationResult && <> · Location Verification <b>{lv.verificationResult}</b>{lv.matchRate ? ` (${lv.matchRate}% match)` : ""}</>}
                  </li>
                  {c.search_area && <li>• Location Retrieval: near {c.search_area.suburb.toLowerCase().replace(/\b\w/g, (x) => x.toUpperCase())} (an area ~{Math.round(c.search_area.radius)} m across)</li>}
                </ul>
                {c.priority_why.length > 0 && open && (
                  <div className="mt-3 space-y-1">
                    <div className="text-[12px] text-slate-500 dark:text-slate-400">Priority {Math.round(c.priority)}, because:</div>
                    {c.priority_why.map(([why, pts]) => (
                      <div key={why} className="flex items-center gap-2 text-[12px]">
                        <div className="h-1.5 rounded-full bg-ink/70" style={{ width: `${Math.max(4, pts * 2)}px` }} />
                        <span className="text-slate-600 dark:text-slate-300">{why}</span>
                        <span className="tabular-nums text-slate-400">+{pts}</span>
                      </div>
                    ))}
                  </div>
                )}
              </Section>

              <Section title="Recovery ladder">
                <ol className="flex flex-wrap gap-1.5">
                  {d.ladder.map((r, i) => (
                    <li
                      key={r.id}
                      className={cx(
                        "flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-[12px]",
                        r.state === "done" && "bg-slate-100 text-slate-700 dark:bg-white/10 dark:text-slate-200",
                        r.state === "now" && "bg-ink text-white dark:bg-white dark:text-ink",
                        r.state === "next" && "text-slate-500 ring-1 ring-slate-200 dark:text-slate-400 dark:ring-white/10",
                        (r.state === "n/a" || r.state === "not needed") && "text-slate-300 line-through ring-1 ring-slate-100 dark:ring-white/5",
                        r.state === "skipped" && "bg-violet-50 text-violet-500 line-through ring-1 ring-violet-200 dark:bg-violet-500/10 dark:text-violet-300 dark:ring-violet-400/30",
                      )}
                      title={r.state === "skipped" ? `Skipped by the diagnosis. ${r.why || ""}` : r.state === "n/a" ? "This device can't use this step" : r.state}
                    >
                      {r.state === "done" ? <Check size={12} /> : r.state === "now" ? <Loader2 size={12} className="animate-spin" /> : <CircleDashed size={12} />}
                      {i + 1}. {r.label}
                    </li>
                  ))}
                </ol>
                {d.ladder.some((r) => r.state === "skipped") && (
                  <p className="mt-2 text-[12px] text-violet-700 dark:text-violet-300">Struck through in violet: steps the diagnosis showed could not work, so no time was spent on them.</p>
                )}
              </Section>

              <Section title={`Approved restart steps · ${d.model.name}`}>
                <ol className="list-decimal space-y-1 pl-5 text-[13px] text-slate-700 dark:text-slate-200">
                  {d.model.restart_steps.map((step) => <li key={step}>{step}</li>)}
                </ol>
                <p className="mt-1.5 text-[11px] text-slate-400">{d.model.note}</p>
              </Section>

              {d.messages.length > 0 && (
                <Section title="Messages">
                  <div className="space-y-2">
                    {d.messages.map((m) => (
                      <div key={m.id} className={cx("max-w-[88%] rounded-2xl px-3 py-2 text-[13px]", m.direction === "in" ? "bg-slate-100 text-slate-800 dark:bg-white/10 dark:text-slate-100" : m.direction === "draft" ? "ml-auto border border-dashed border-slate-300 text-slate-500 dark:border-white/15 dark:text-slate-400" : "ml-auto bg-checking text-white")}>
                        <div className="mb-0.5 text-[10px] opacity-70">{m.direction === "in" ? m.party : `${m.channel} to ${m.party}`} · {hhmm(m.ts)}{m.direction === "draft" ? " · draft" : ""}</div>
                        {m.body}
                      </div>
                    ))}
                  </div>
                </Section>
              )}

              <Section title="Use real phones for this alarm">
                <PhoneLinks deviceId={d.device.id} name={d.client.name} contact={d.client.contact_name} family={d.client.monitoring === "family"} manual={s.manual} />
              </Section>

              <Section title="Evidence trail">
                <ol className="space-y-2">
                  {d.history.filter((e) => e.kind !== "status" || e.case_id === caseId).map((e) => (
                    <li key={e.id} className="flex gap-2.5 text-[13px]">
                      <span className="w-10 shrink-0 pt-0.5 text-[11px] tabular-nums text-slate-400">{hhmm(e.ts)}</span>
                      <span className="min-w-0 flex-1">
                        <span className="text-slate-700 dark:text-slate-200">{e.text}</span>
                        <span className="mt-1 flex items-center gap-1.5"><SourceChip source={e.source} />{e.actor !== "CheckBack" && <span className="text-[11px] text-slate-400">{e.actor}</span>}</span>
                      </span>
                    </li>
                  ))}
                </ol>
              </Section>

              <Section title="Add a note">
                <div className="flex gap-2">
                  <input value={note} onChange={(e) => setNote(e.target.value)} placeholder="e.g. Spoke to neighbour Lee, will check at 6 pm" className="min-w-0 flex-1 rounded-lg border border-slate-200 px-3 py-2 text-[13px] dark:border-white/10" />
                  <Btn busy={busy || !note.trim()} onClick={() => action("note", { note: note.trim() }).then(() => setNote(""))}>
                    <Smartphone size={14} className="hidden" /> Save
                  </Btn>
                </div>
              </Section>
            </div>
          </>
        )}
      </aside>
    </div>
  );
}
