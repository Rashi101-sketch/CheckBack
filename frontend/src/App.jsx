import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { api } from "./api.js";
import TopBar from "./components/WorkspaceBar.jsx";
import Kpis from "./components/Kpis.jsx";
import OutageMap from "./components/OutageMap.jsx";
import Board from "./components/Board.jsx";
import CaseDetail from "./components/CaseDetail.jsx";
import BottomTabs from "./components/BottomTabs.jsx";
import Landing, { Mark } from "./Landing.jsx";

function phaseOf(state) {
  if (!state) return "before";
  if (state.outages.some((o) => o.state_now === "current")) return "outage";
  const m = state.metrics;
  if (m && m.outage_state === "ended") return m.still_open > 0 ? "recovery" : "clear";
  return "before";
}

function Console() {
  const [state, setState] = useState(null);
  const [error, setError] = useState(null);
  const [selectedId, setSelectedId] = useState(null);
  const [busy, setBusy] = useState(false);
  const refreshing = useRef(false);

  const refresh = useCallback(async () => {
    if (refreshing.current) return;
    refreshing.current = true;
    try {
      setState(await api.state());
      setError(null);
    } catch (e) {
      setError(e.message);
    } finally {
      refreshing.current = false;
    }
  }, []);

  useEffect(() => {
    refresh();
    const timer = setInterval(refresh, 1000);
    return () => clearInterval(timer);
  }, [refresh]);

  const run = useCallback(
    async (fn) => {
      setBusy(true);
      try {
        await fn();
        await refresh();
      } catch (e) {
        setError(e.message);
      } finally {
        setBusy(false);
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
      <TopBar state={state} phase={phase} run={run} busy={busy} />
      {error && <div className="error-bar" role="alert">{error}</div>}
      <div className="workspace-intro"><div><span className="eyebrow">RECOVERY OPERATIONS</span><h1>Confirm every alarm. Own every exception.</h1></div><p role="status">{busy ? "Working through the scenario…" : "Synthetic clients · traceable decisions · fresh test evidence"}</p></div>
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

function Workspace() {
  const [config, setConfig] = useState(null);
  const [error, setError] = useState("");
  const [key, setKey] = useState("");
  const [ready, setReady] = useState(false);
  useEffect(() => { api.config().then(async value => {
    setConfig(value);
    if (!value.auth_required) setReady(true);
    else if (sessionStorage.getItem("checkback.operator")) {
      try { await api.state(); setReady(true); } catch { sessionStorage.removeItem("checkback.operator"); }
    }
  }).catch(e => setError(e.message)); }, []);
  async function unlock(event) {
    event.preventDefault(); sessionStorage.setItem("checkback.operator", key);
    try { await api.state(); setReady(true); setKey(""); setError(""); }
    catch (e) { sessionStorage.removeItem("checkback.operator"); setError(e.message); }
  }
  if (ready) return <><div className="workspace-nav"><a href="/">CheckBack home</a><span>{config.public_demo ? "Public simulation · shared synthetic workspace" : "Hackathon operator workspace · synthetic data"}</span>{config.auth_required && <button onClick={()=>{sessionStorage.removeItem("checkback.operator");setReady(false);}}>Lock workspace</button>}</div><Console/></>;
  return <main className="access-page"><a className="site-brand" href="/"><Mark/>CheckBack</a><div className="access-card"><span className="eyebrow">OPERATOR WORKSPACE</span><h1>{config ? "Unlock the workspace" : "Connecting to CheckBack"}</h1><p>{config ? "Use the operator access key configured by the deployment owner. This is separate from a Telstra API token." : "The service is preparing the synthetic recovery scenario."}</p>{config?.auth_required && <form onSubmit={unlock}><label htmlFor="operator-key">Operator access key</label><input id="operator-key" type="password" required autoComplete="off" value={key} onChange={e=>setKey(e.target.value)}/><button className="site-button">Unlock workspace</button></form>}{error && <p role="alert" className="access-error">{error}</p>}<a href="/">Back to the project</a></div></main>;
}

export default function App() { return window.location.pathname === "/console" ? <Workspace/> : <Landing/>; }
