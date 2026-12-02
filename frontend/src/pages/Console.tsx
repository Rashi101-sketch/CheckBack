import { useState } from "react";
import { ActivityFeed } from "../components/ActivityFeed";
import { ApiInspector } from "../components/ApiInspector";
import { CaseDrawer } from "../components/CaseDrawer";
import { CopilotButton, CopilotPanel } from "../components/CopilotPanel";
import { Counters } from "../components/Counters";
import { DeviceDemo } from "../components/DeviceDemo";
import { FleetMap } from "../components/FleetMap";
import { PhonesModal } from "../components/PhonesModal";
import { Pipeline } from "../components/Pipeline";
import { Queue } from "../components/Queue";
import { Timeline } from "../components/Timeline";
import { TopBar } from "../components/TopBar";
import { Toast } from "../components/Toast";
import { api } from "../lib/api";
import { useLive } from "../lib/live";
import type { Snapshot } from "../lib/types";

export default function Console() {
  const { data: s, connected, error } = useLive<Snapshot>("console", "", api.state);
  const [selected, setSelected] = useState<number | null>(null);
  const [demoId, setDemoId] = useState<string | null>(null);
  const [inspector, setInspector] = useState(false);
  const [phones, setPhones] = useState(false);
  const [copilot, setCopilot] = useState(false);
  const [toast, setToast] = useState<string | null>(null);
  const demoDevice = s?.devices.find((device) => device.id === demoId);
  const activeDemos = Object.entries(s?.battery_demos ?? {}).filter(([, demo]) => !demo.last_event_id);

  function openDemo(id: string) {
    setSelected(null);
    setDemoId(id);
  }

  return (
    <div className="flex min-h-screen flex-col bg-paper lg:h-screen lg:overflow-hidden">
      <TopBar s={s} connected={connected} onInspector={() => setInspector(true)} onPhones={() => setPhones(true)} />
      {!s ? (
        <div className="grid flex-1 place-items-center text-sm text-slate-500 dark:text-slate-400">{error || "Connecting to CheckBack…"}</div>
      ) : (
        // Large screens: one fixed-height screen, each panel scrolls inside itself.
        <main className="mx-auto grid w-full max-w-[1600px] flex-1 grid-cols-1 gap-3 p-3 lg:min-h-0 lg:grid-cols-[minmax(0,1fr)_420px] lg:grid-rows-[auto_auto_minmax(0,1fr)_auto]">
          <div className="lg:col-span-2">
            <Pipeline s={s} />
          </div>
          <div className="lg:col-span-2">
            <Counters s={s} />
          </div>
          <div className="relative h-[420px] min-w-0 lg:h-auto lg:min-h-0">
            <FleetMap s={s} selectedCase={selected} onSelectCase={setSelected} onSelectDevice={s.config.operations ? undefined : openDemo} simulateOutage />
            {!s.config.operations && (
              <div className="absolute left-2 top-2 z-[400] rounded-lg bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 shadow dark:bg-slate-900 dark:text-slate-200">
                {activeDemos.length > 0 ? (
                  <select aria-label="Resume a device simulation" value="" onChange={(e) => openDemo(e.target.value)}
                    className="max-w-56 bg-transparent text-xs font-medium text-brand-dark outline-offset-2 dark:bg-slate-900">
                    <option value="" disabled>Resume simulation ({activeDemos.length})</option>
                    {activeDemos.map(([id]) => {
                      const device = s.devices.find((item) => item.id === id);
                      const client = s.clients.find((item) => item.id === device?.client_id);
                      return <option key={id} value={id}>{client?.name || id}'s alarm</option>;
                    })}
                  </select>
                ) : "Select a green alarm to simulate it"}
              </div>
            )}
          </div>
          <div className="h-[680px] min-w-0 lg:row-span-2 lg:h-auto lg:min-h-0">
            <div className="grid h-full grid-cols-1 grid-rows-[minmax(0,3fr)_minmax(0,2fr)] gap-3">
              <Queue s={s} selected={selected} onSelect={setSelected} />
              <ActivityFeed events={s.events} onCase={setSelected} />
            </div>
          </div>
          <div>
            {s.config.operations ? (
              <div className="card flex flex-wrap items-center gap-x-4 gap-y-1 px-4 py-3 text-[13px] text-slate-600 dark:text-slate-300">
                <span className="inline-flex items-center gap-1.5 rounded-full bg-protected-soft px-2.5 py-1 text-[12px] font-semibold text-protected-ink">
                  <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-protected" /> Operations mode
                </span>
                <span><b className="text-ink dark:text-white">{s.devices.length}</b> alarms from <b className="text-ink dark:text-white">{s.config.fleet_file}</b></span>
                <span>Real time · nothing simulated · Telstra: {s.mode === "live" ? "live sandbox" : "recorded sandbox answers"}</span>
                <span className="text-slate-400">Test signals arrive from the provider's feed at /api/device-signals</span>
              </div>
            ) : (
              <Timeline s={s} onError={setToast} />
            )}
          </div>
        </main>
      )}
      {s && selected !== null && <CaseDrawer caseId={selected} s={s} onClose={() => setSelected(null)} onError={setToast} />}
      {s && demoDevice && !s.config.operations && (
        <DeviceDemo key={demoDevice.id} device={demoDevice} s={s} onClose={() => setDemoId(null)}
          onCase={(id) => { setDemoId(null); setSelected(id); }} />
      )}
      {s && inspector && <ApiInspector s={s} onClose={() => setInspector(false)} />}
      {s && phones && <PhonesModal s={s} onClose={() => setPhones(false)} />}
      {s && (copilot ? <CopilotPanel onClose={() => setCopilot(false)} onOpenCase={setSelected} /> : <CopilotButton onClick={() => setCopilot(true)} />)}
      <Toast message={toast} onDone={() => setToast(null)} />
    </div>
  );
}
