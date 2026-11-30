import { BellRing, CheckCircle2, ChevronLeft, ShieldCheck } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useParams } from "react-router-dom";
import { api } from "../lib/api";
import { cx, hhmm } from "../lib/format";
import { useLive } from "../lib/live";
import type { Case, Client, Device, Message } from "../lib/types";

interface FamilyView {
  view: "family";
  now: string;
  client: Client;
  device: Device;
  case: Case | null;
  messages: Message[];
  steps: string[];
  twin: { online: boolean };
  error?: string;
}

export default function Family() {
  const { deviceId = "" } = useParams();
  const { data: v } = useLive<FamilyView>("family", deviceId);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [checked, setChecked] = useState<number[]>([]);
  const bottom = useRef<HTMLDivElement>(null);

  useEffect(() => {
    // Opening this page means a person now plays the family contact (no scripted replies).
    api.twinClaim(deviceId, "family", true).catch(() => undefined);
  }, [deviceId]);
  const visible = (v?.messages || []).filter((m) => m.direction !== "draft");
  useEffect(() => {
    // Braces matter: newer browsers return a Promise from scrollIntoView, and React would call it as cleanup.
    bottom.current?.scrollIntoView({ behavior: "smooth" });
  }, [visible.length]);

  if (!v || v.error) return <div className="grid min-h-screen place-items-center bg-slate-100 text-slate-500">{v?.error || "Connecting…"}</div>;
  const contact = (v.client.contact_name || "Family").split(" ")[0];
  const askedToRestart = visible.some((m) => m.direction === "out" && m.channel === "SMS");
  const saidDone = visible.some((m) => m.direction === "in" && m.body.startsWith("DONE"));
  const c = v.case;
  const protectedNow = c && ["verified", "closed"].includes(c.status);

  const reply = async (r: "DONE" | "GOT IT") => {
    setBusy(true);
    setError(null);
    try {
      await api.familyReply(deviceId, r);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="mx-auto flex min-h-screen max-w-md flex-col bg-slate-100">
      <header className="sticky top-0 z-10 flex items-center gap-3 border-b border-slate-200 bg-white/95 px-4 py-3 backdrop-blur">
        <ChevronLeft className="text-checking" />
        <div className="grid h-9 w-9 place-items-center rounded-full bg-ink text-white"><ShieldCheck size={18} className="text-brand" /></div>
        <div className="leading-tight">
          <div className="font-semibold text-ink">{v.client.name}'s alarm</div>
          <div className="text-[12px] text-slate-500">Texts from the alarm provider · demo phone for {contact}</div>
        </div>
      </header>

      <main className="flex-1 space-y-2.5 px-3 py-4">
        {visible.length === 0 && (
          <div className="mt-10 text-center text-[14px] text-slate-500">
            No messages. If {v.client.name}'s alarm needs help after an outage, you'll get a text here.
          </div>
        )}
        {visible.map((m) =>
          m.direction === "in" ? (
            <div key={m.id} className="ml-auto max-w-[80%] animate-fadeUp rounded-2xl rounded-br-md bg-checking px-3.5 py-2 text-[15px] text-white">
              {m.body}
              <div className="mt-0.5 text-right text-[10px] opacity-70">{hhmm(m.ts)}</div>
            </div>
          ) : (
            <div key={m.id} className={cx("max-w-[85%] animate-fadeUp rounded-2xl rounded-bl-md px-3.5 py-2 text-[15px]", m.channel === "Alarm test" ? "bg-amber-100 text-amber-900" : "bg-white text-slate-800 shadow-sm")}>
              {m.channel === "Alarm test" && <div className="mb-0.5 flex items-center gap-1 text-[12px] font-semibold"><BellRing size={14} /> Alarm alert</div>}
              {m.body}
              <div className="mt-0.5 text-[10px] text-slate-400">{hhmm(m.ts)}</div>
            </div>
          ),
        )}
        <div ref={bottom} />
      </main>

      <footer className="sticky bottom-0 border-t border-slate-200 bg-white px-4 pb-6 pt-3">
        {error && <div className="mb-2 rounded-lg bg-amber-50 px-3 py-2 text-[13px] text-amber-800">{error}</div>}
        {protectedNow ? (
          <div className="flex items-center gap-3 rounded-xl bg-protected-soft px-4 py-3 text-protected-ink">
            <CheckCircle2 /> <div><b>{v.client.name}'s alarm is working again.</b><div className="text-[13px]">The test reached you, so CheckBack has closed the loop.</div></div>
          </div>
        ) : c?.family_test_pending ? (
          <div className="space-y-2">
            <div className="text-[14px] font-medium text-ink">Did you just get an alert from {v.client.name}'s alarm?</div>
            <button disabled={busy} onClick={() => reply("GOT IT")} className="w-full rounded-xl bg-protected py-3.5 text-[16px] font-semibold text-white disabled:opacity-50">
              Yes, I got the test alert
            </button>
          </div>
        ) : askedToRestart && !saidDone ? (
          <div className="space-y-2">
            <ol className="space-y-1.5">
              {v.steps.map((step, i) => (
                <li key={step}>
                  <label className="flex items-start gap-2.5 rounded-lg bg-slate-50 px-3 py-2 text-[14px] text-slate-700">
                    <input type="checkbox" className="mt-1" checked={checked.includes(i)} onChange={(e) => setChecked(e.target.checked ? [...checked, i] : checked.filter((x) => x !== i))} />
                    <span><b>{i + 1}.</b> {step}</span>
                  </label>
                </li>
              ))}
            </ol>
            <button disabled={busy} onClick={() => reply("DONE")} className="w-full rounded-xl bg-checking py-3.5 text-[16px] font-semibold text-white disabled:opacity-50">
              Done, I've restarted it
            </button>
          </div>
        ) : saidDone ? (
          <div className="rounded-xl bg-slate-50 px-4 py-3 text-[14px] text-slate-600">Thanks. Waiting for the alarm to send its test alert…</div>
        ) : (
          <div className="rounded-xl bg-slate-50 px-4 py-3 text-[14px] text-slate-600">Nothing to do right now.</div>
        )}
      </footer>
    </div>
  );
}
