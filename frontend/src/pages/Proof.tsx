import { useState } from "react";
import { ProofView } from "../components/ProofView";
import { TopBar } from "../components/TopBar";
import { api } from "../lib/api";
import { phaseOf } from "../lib/format";
import { useLive } from "../lib/live";
import type { Snapshot } from "../lib/types";

export default function Proof() {
  const { data: s, connected } = useLive<Snapshot>("console", "", api.state);
  const [busy, setBusy] = useState(false);
  const notDone = s && phaseOf(s) !== "settled";
  return (
    <div className="min-h-screen bg-paper">
      <TopBar s={s} connected={connected} />
      <main className="mx-auto max-w-6xl space-y-5 p-6">
        <div className="flex flex-wrap items-end gap-3">
          <div>
            <h1 className="text-3xl font-semibold tracking-tight text-ink dark:text-white">Same outage, three ways</h1>
            <p className="mt-1 text-slate-600 dark:text-slate-300">One Telstra outage in {s?.scenario.suburb ?? "Footscray"}. What a provider knows, and what it has to do, with each approach.</p>
          </div>
          {notDone && (
            <button
              disabled={busy}
              onClick={async () => { setBusy(true); try { await api.chapter("proof"); } finally { setBusy(false); } }}
              className="ml-auto rounded-lg bg-ink px-4 py-2 text-sm font-medium text-white disabled:opacity-50 dark:bg-white dark:text-ink"
            >
              {busy ? "Running the recovery…" : "Run to the end of the recovery"}
            </button>
          )}
        </div>
        {s && <ProofView s={s} />}
      </main>
    </div>
  );
}
