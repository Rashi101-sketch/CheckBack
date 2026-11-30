import { BatteryMedium, Loader2, Power, SignalHigh, SignalZero } from "lucide-react";
import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { LogoMark } from "../components/Brand";
import { api } from "../lib/api";
import { cx } from "../lib/format";
import { useLive } from "../lib/live";
import type { Case, Device } from "../lib/types";

interface PendantView {
  view: "pendant";
  now: string;
  device: Device;
  client: { name: string; monitoring: "centre" | "family" };
  case: Case | null;
  twin: { online: boolean; battery: number; manual: boolean; restarting: boolean };
  error?: string;
}

const CASE_TEXT: Record<string, string> = {
  offline_explained: "Offline: Telstra outage",
  offline_unexplained: "Silent: someone is checking",
  awaiting_test: "Waiting for a test",
  reconnected_test_pending: "Back online: press TEST",
  needs_follow_up: "A person is on it",
  verified: "Protected ✓",
  closed: "Protected ✓",
};

export default function Pendant() {
  const { deviceId = "" } = useParams();
  const { data: v, connected } = useLive<PendantView>("pendant", deviceId);
  const [msg, setMsg] = useState<{ text: string; ok: boolean } | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    // Opening this page means a person now plays this pendant.
    api.twinClaim(deviceId, "pendant", true).catch(() => undefined);
  }, [deviceId]);
  useEffect(() => {
    if (!msg) return;
    const t = window.setTimeout(() => setMsg(null), 4000);
    return () => window.clearTimeout(t);
  }, [msg]);

  if (!v || v.error) {
    return <div className="grid min-h-screen place-items-center bg-ink text-slate-400">{v?.error || "Connecting…"}</div>;
  }
  const t = v.twin;
  const state = t.restarting ? "restarting" : t.online ? "online" : "offline";

  const test = async () => {
    setBusy(true);
    try {
      const r = (await api.twinTest(deviceId)) as { sent: boolean; reason?: string };
      if (r.sent) {
        navigator.vibrate?.(200);
        setMsg({ ok: true, text: v.client.monitoring === "family" ? "Test sent to the family" : "Test sent to the monitoring centre" });
      } else setMsg({ ok: false, text: r.reason || "Not sent" });
    } catch (e) {
      setMsg({ ok: false, text: (e as Error).message });
    } finally {
      setBusy(false);
    }
  };
  const restart = async () => {
    setBusy(true);
    try {
      await api.twinRestart(deviceId);
      setMsg({ ok: true, text: "Restarting… wait for the green light" });
    } catch (e) {
      setMsg({ ok: false, text: (e as Error).message });
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex min-h-screen flex-col items-center bg-gradient-to-b from-ink to-[#05101b] px-5 pb-8 pt-6 text-white">
      <div className="flex w-full max-w-sm items-center gap-2 text-[12px] text-slate-400">
        <LogoMark size={20} /> CheckBack demo · this phone is {v.client.name}'s pendant
        <span className={cx("ml-auto h-2 w-2 rounded-full", connected ? "bg-emerald-400" : "bg-amber-400")} />
      </div>

      <div className="mt-6 w-full max-w-sm rounded-[2.5rem] bg-gradient-to-b from-slate-700 to-slate-800 p-6 shadow-2xl ring-1 ring-white/10">
        <div className="flex items-center justify-between text-[12px] text-slate-300">
          <span>{v.device.model}</span>
          <span className="flex items-center gap-1"><BatteryMedium size={16} /> {Math.round(t.battery * 100)}%</span>
        </div>

        <div className="mt-6 flex flex-col items-center">
          <div
            className={cx(
              "relative grid h-24 w-24 place-items-center rounded-full ring-4 transition-colors duration-500",
              state === "online" && "bg-emerald-500/20 ring-emerald-400",
              state === "offline" && "bg-slate-600/40 ring-slate-500",
              state === "restarting" && "bg-amber-500/20 ring-amber-400",
            )}
          >
            {state === "online" && <span className="absolute inset-0 animate-pulseRing rounded-full bg-emerald-400/40" />}
            {state === "online" && <SignalHigh size={36} className="text-emerald-300" />}
            {state === "offline" && <SignalZero size={36} className="text-slate-400" />}
            {state === "restarting" && <Loader2 size={36} className="animate-spin text-amber-300" />}
          </div>
          <div className="mt-3 text-lg font-semibold">
            {state === "online" ? "Connected" : state === "restarting" ? "Restarting…" : "No network"}
          </div>
          <div className="text-[13px] text-slate-400">
            {state === "offline" ? "Stuck after the outage. Hold the power button to restart it." : state === "online" ? "Press TEST so CheckBack can confirm it works." : "Looking for the Telstra network"}
          </div>
        </div>

        <button
          onClick={test}
          disabled={busy}
          className={cx(
            "mx-auto mt-7 grid h-36 w-36 place-items-center rounded-full text-2xl font-bold tracking-wide shadow-[0_10px_30px_rgba(220,38,38,.45)] transition active:scale-95",
            state === "online" ? "bg-red-600 text-white" : "bg-red-900/60 text-red-200/60",
          )}
        >
          SOS
          <span className="-mt-8 text-[11px] font-semibold tracking-widest">TEST</span>
        </button>

        <button
          onClick={restart}
          disabled={busy || t.restarting}
          className="mt-7 flex w-full items-center justify-center gap-2 rounded-2xl bg-white/10 py-3.5 text-[15px] font-medium hover:bg-white/15 disabled:opacity-50"
        >
          <Power size={18} /> Restart pendant
        </button>
      </div>

      <div className="mt-5 h-12 w-full max-w-sm">
        {msg && (
          <div className={cx("animate-fadeUp rounded-xl px-4 py-3 text-center text-[14px] font-medium", msg.ok ? "bg-emerald-500/15 text-emerald-200" : "bg-amber-500/15 text-amber-200")}>
            {msg.text}
          </div>
        )}
      </div>

      <div className="mt-3 w-full max-w-sm rounded-xl bg-white/5 px-4 py-3 text-[13px] text-slate-300">
        CheckBack sees: <b className="text-white">{v.case ? CASE_TEXT[v.case.status] ?? v.case.status : "Checked in"}</b>
      </div>
      <button onClick={() => api.twinClaim(deviceId, "pendant", false).then(() => setMsg({ ok: true, text: "Back to the simulation" }))} className="mt-6 text-[12px] text-slate-500 underline">
        Stop playing this pendant
      </button>
    </div>
  );
}
