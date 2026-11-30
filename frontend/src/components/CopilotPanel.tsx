import { Bot, Loader2, Send, Sparkles, Wrench, X } from "lucide-react";
import { Fragment, useEffect, useRef, useState } from "react";
import { cx } from "../lib/format";

interface ToolCall { tool: string; input: Record<string, unknown>; summary: string }
interface Draft { to: string; about: string; case: number | null; body: string; status: string }
interface Answer { answer: string; mode: "claude" | "rules"; model: string | null; tool_calls: ToolCall[]; drafts: Draft[]; note: string }
interface Turn { role: "user" | "assistant"; text: string; meta?: Answer }

/** Tiny, safe formatter: **bold**, line breaks and "- " bullets. No HTML is injected. */
function Rich({ text }: { text: string }) {
  return (
    <>
      {text.split("\n").map((line, i) => {
        const bullet = line.startsWith("- ");
        const parts = (bullet ? line.slice(2) : line).split(/(\*\*[^*]+\*\*)/g);
        const body = parts.map((p, j) => (p.startsWith("**") && p.endsWith("**") ? <b key={j}>{p.slice(2, -2)}</b> : <Fragment key={j}>{p.replace(/\*/g, "")}</Fragment>));
        return bullet ? <div key={i} className="ml-1 flex gap-1.5"><span>•</span><span>{body}</span></div> : <p key={i} className={i ? "mt-1.5" : ""}>{body}</p>;
      })}
    </>
  );
}

export function CopilotPanel({ onClose, onOpenCase }: { onClose: () => void; onOpenCase: (id: number) => void }) {
  const [info, setInfo] = useState<{ claude: boolean; model: string; suggestions: string[] } | null>(null);
  const [turns, setTurns] = useState<Turn[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const end = useRef<HTMLDivElement>(null);

  useEffect(() => {
    fetch("/api/copilot").then((r) => r.json()).then(setInfo).catch(() => setInfo(null));
  }, []);
  useEffect(() => {
    end.current?.scrollIntoView({ behavior: "smooth" });
  }, [turns.length, busy]);

  const ask = async (q: string) => {
    if (!q.trim() || busy) return;
    const history = turns.map((t) => ({ role: t.role, content: t.text }));
    setTurns((t) => [...t, { role: "user", text: q }]);
    setInput("");
    setBusy(true);
    try {
      const res = await fetch("/api/copilot", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ question: q, history }) });
      const data = (await res.json()) as Answer;
      if (!res.ok) throw new Error((data as unknown as { detail?: string }).detail || "The Copilot couldn't answer");
      setTurns((t) => [...t, { role: "assistant", text: data.answer, meta: data }]);
    } catch (e) {
      setTurns((t) => [...t, { role: "assistant", text: (e as Error).message }]);
    } finally {
      setBusy(false);
    }
  };

  return (
    <aside className="fixed bottom-4 right-4 z-[900] flex h-[min(640px,calc(100vh-6rem))] w-[min(440px,calc(100vw-2rem))] animate-fadeUp flex-col overflow-hidden rounded-2xl bg-white shadow-2xl ring-1 ring-slate-200">
      <header className="flex items-center gap-2.5 bg-ink px-4 py-3 text-white dark:bg-white dark:text-ink">
        <div className="grid h-8 w-8 place-items-center rounded-lg bg-brand/20"><Sparkles size={16} className="text-brand" /></div>
        <div className="leading-tight">
          <div className="font-semibold">Recovery Copilot</div>
          <div className="text-[11px] text-slate-300">
            {info ? (info.claude ? `Claude (${info.model}) · uses CheckBack's tools` : "Rule-based mode (no AI key) · same tools") : "…"}
          </div>
        </div>
        <button onClick={onClose} className="ml-auto rounded-md p-1.5 text-slate-300 hover:bg-white/10" aria-label="Close"><X size={18} /></button>
      </header>

      <div className="min-h-0 flex-1 space-y-3 overflow-y-auto bg-slate-50 p-3 dark:bg-white/5">
        {turns.length === 0 && (
          <div className="rounded-xl bg-white p-3 text-[13px] text-slate-600 ring-1 ring-slate-200 dark:bg-slate-900 dark:text-slate-300 dark:ring-white/10">
            Ask about the outage or anyone on the list. I read CheckBack's data and Telstra's APIs, and I can draft messages.
            <b> I can't send anything or close a case:</b> people approve those.
          </div>
        )}
        {turns.map((t, i) =>
          t.role === "user" ? (
            <div key={i} className="ml-auto max-w-[85%] rounded-2xl rounded-br-md bg-checking px-3 py-2 text-[13px] text-white">{t.text}</div>
          ) : (
            <div key={i} className="max-w-[95%] space-y-2">
              {t.meta && t.meta.tool_calls.length > 0 && (
                <div className="flex flex-wrap gap-1">
                  {t.meta.tool_calls.map((c, j) => (
                    <span key={j} title={JSON.stringify(c.input)} className="inline-flex items-center gap-1 rounded-md bg-white px-1.5 py-0.5 font-mono text-[10px] text-slate-600 ring-1 ring-slate-200 dark:bg-slate-900 dark:text-slate-300 dark:ring-white/10">
                      <Wrench size={10} /> {c.tool}{Object.keys(c.input).length ? `(${Object.values(c.input).join(", ")})` : "()"} → {c.summary}
                    </span>
                  ))}
                </div>
              )}
              <div className="rounded-2xl rounded-bl-md bg-white px-3 py-2 text-[13px] text-slate-800 shadow-sm ring-1 ring-slate-200 dark:bg-slate-900 dark:text-slate-100 dark:ring-white/10">
                <div className="mb-1 flex items-center gap-1 text-[10px] font-medium text-slate-400"><Bot size={11} /> {t.meta?.mode === "claude" ? "Claude" : "Rules"}</div>
                <Rich text={t.text} />
                {t.meta?.note && <div className="mt-1.5 text-[11px] text-slate-400">{t.meta.note}</div>}
              </div>
              {t.meta?.drafts.map((d, j) => (
                <div key={j} className="rounded-xl border border-dashed border-amber-300 bg-amber-50 p-3 text-[13px]">
                  <div className="text-[11px] font-semibold uppercase tracking-wide text-amber-700">Draft to {d.to} · not sent</div>
                  <p className="mt-1 text-slate-800 dark:text-slate-100">{d.body}</p>
                  {d.case && (
                    <button onClick={() => onOpenCase(d.case!)} className="mt-2 text-[12px] font-medium text-checking hover:underline">
                      Open {d.about}'s case to approve →
                    </button>
                  )}
                </div>
              ))}
            </div>
          ),
        )}
        {busy && <div className="flex items-center gap-2 text-[13px] text-slate-500 dark:text-slate-400"><Loader2 size={14} className="animate-spin" /> Looking it up…</div>}
        <div ref={end} />
      </div>

      <div className="border-t border-slate-200 bg-white p-3 dark:border-white/10 dark:bg-slate-900">
        <div className="mb-2 flex flex-wrap gap-1.5">
          {(info?.suggestions || []).map((s) => (
            <button key={s} disabled={busy} onClick={() => ask(s)} className="rounded-full bg-slate-100 px-2.5 py-1 text-[12px] text-slate-700 hover:bg-slate-200 disabled:opacity-50 dark:bg-white/10 dark:text-slate-200 dark:hover:bg-white/15">
              {s}
            </button>
          ))}
        </div>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            ask(input);
          }}
          className="flex gap-2"
        >
          <input value={input} onChange={(e) => setInput(e.target.value)} maxLength={600} placeholder="Ask anything about this outage…" className="min-w-0 flex-1 rounded-xl border border-slate-200 px-3 py-2 text-[13px] outline-none focus:border-ink dark:border-white/10" />
          <button disabled={busy || !input.trim()} className={cx("grid h-9 w-9 place-items-center rounded-xl bg-ink text-white disabled:opacity-40 dark:bg-white dark:text-ink")} aria-label="Ask">
            <Send size={15} />
          </button>
        </form>
      </div>
    </aside>
  );
}

export function CopilotButton({ onClick }: { onClick: () => void }) {
  return (
    <button onClick={onClick} className="fixed bottom-4 right-4 z-[800] inline-flex items-center gap-2 rounded-full bg-ink px-4 py-3 text-sm font-medium text-white shadow-xl ring-1 ring-white/10 hover:bg-ink-3 dark:bg-white dark:text-ink dark:hover:bg-slate-200">
      <Sparkles size={16} className="text-brand" /> Ask the Copilot
    </button>
  );
}
