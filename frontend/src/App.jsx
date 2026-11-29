import { useCallback, useEffect, useMemo, useState } from "react";
import { api } from "./api.js";
import TopBar from "./components/TopBar.jsx";
import Kpis from "./components/Kpis.jsx";
import OutageMap from "./components/OutageMap.jsx";
import Board from "./components/Board.jsx";
import CaseDetail from "./components/CaseDetail.jsx";
import BottomTabs from "./components/BottomTabs.jsx";

function phaseOf(state) {
  if (!state) return "before";
  if (state.outages.some((o) => o.state_now === "current")) return "outage";
  const m = state.metrics;
  if (m && m.outage_state === "ended") return m.still_open > 0 ? "recovery" : "clear";
  return "before";
}

export default function App() {
  const [state, setState] = useState(null);
  const [error, setError] = useState(null);
  const [selectedId, setSelectedId] = useState(null);

  const refresh = useCallback(async () => {
    try {
      setState(await api.state());
      setError(null);
    } catch (e) {
      setError(e.message);
    }
  }, []);

  useEffect(() => {
    refresh();
    const timer = setInterval(refresh, 1000);
    return () => clearInterval(timer);
  }, [refresh]);

  const run = useCallback(
    async (fn) => {
      try {
        await fn();
        await refresh();
      } catch (e) {
        setError(e.message);
      }
    },
    [refresh],
  );

  const lookup = useMemo(() => {
    if (!state) return null;
    const clients = Object.fromEntries(state.clients.map((c) => [c.id, c]));
    const devices = Object.fromEntries(state.devices.map((d) => [d.id, d]));
    const caseByDevice = {};
    for (const c of state.cases) {
      const prev = caseByDevice[c.device_id];
      if (!prev || c.id > prev.id) caseByDevice[c.device_id] = c;
    }
    return { clients, devices, caseByDevice };
  }, [state]);

  if (!state || !lookup) {
    return (
      <div className="loading">
        {error
          ? `Can't reach the CheckBack server (${error}). Start the backend on port 8000.`
          : "Loading CheckBack…"}
      </div>
    );
  }

  const phase = phaseOf(state);
  const selected = state.cases.find((c) => c.id === selectedId) || null;

  return (
    <div className="app">
      <TopBar state={state} phase={phase} run={run} />
      {error && <div className="error-bar">{error}</div>}
      <Kpis metrics={state.metrics} phase={phase} />
      <main className="main">
        <section className="panel map-panel">
          <OutageMap state={state} lookup={lookup} selectedId={selectedId} onSelect={setSelectedId} />
        </section>
        <section className="panel board-panel">
          {selected ? (
            <CaseDetail
              key={selected.id}
              state={state}
              lookup={lookup}
              item={selected}
              onClose={() => setSelectedId(null)}
              run={run}
            />
          ) : (
            <Board state={state} lookup={lookup} onSelect={setSelectedId} phase={phase} />
          )}
        </section>
      </main>
      <BottomTabs state={state} lookup={lookup} onSelect={setSelectedId} />
      <footer className="footnote">
        {state.mode === "live" ? "Sandbox requests enabled. The recovery timeline and outage states are simulated; inspect each API log row for request results. "
          : "Telstra responses use local fixtures. "}
        Clients, alarms, timing, the provider's test feed and family/operator replies are simulated.
        The reconnect nudge is an API we propose to Telstra. Restart steps are examples a provider would replace.
      </footer>
    </div>
  );
}
