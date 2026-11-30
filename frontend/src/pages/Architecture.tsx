import { Link } from "react-router-dom";
import { ArchitectureDiagram } from "../components/ArchitectureDiagram";
import { Brand, ThemeToggle } from "../components/Brand";

/** Full-screen architecture (also the source of the submission PNG/PDF). */
export default function Architecture() {
  return (
    <div className="flex min-h-screen flex-col bg-paper px-6 py-6 sm:px-10">
      <div className="flex items-center gap-4">
        <Link to="/"><Brand /></Link>
        <div className="ml-auto flex items-center gap-2"><ThemeToggle /></div>
      </div>
      <div className="mx-auto mt-8 w-full max-w-7xl flex-1">
        <div className="eyebrow">Architecture</div>
        <h1 className="mt-2 font-display text-[clamp(2rem,3.6vw,3rem)] leading-tight text-ink dark:text-white">
          Signal → Insight → Decision → Action → Verify
        </h1>
        <p className="mt-2 max-w-3xl text-slate-600 dark:text-slate-300">
          Four Telstra network APIs feed one recovery engine; people see and approve everything it does. When the network comes back, every alarm must prove it works,
          and every one that doesn't gets a named person.
        </p>
        <div className="mt-8"><ArchitectureDiagram /></div>
        <div className="mt-6 grid gap-3 text-[13px] text-slate-600 md:grid-cols-3 dark:text-slate-300">
          <div className="card p-4"><b className="text-ink dark:text-white">Real:</b> all four Telstra APIs called from the CheckBack server (verified 30 Nov 2026); the outage record itself; location answers by sandbox test number.</div>
          <div className="card p-4"><b className="text-ink dark:text-white">Simulated, labelled:</b> the provider's clients and alarms, loss events (the sandbox never posts them), the outage ending, people's replies unless a phone plays them.</div>
          <div className="card p-4"><b className="text-ink dark:text-white">Stack:</b> Python FastAPI engine and Telstra adapters, WebSocket live updates, React + TypeScript console and phone pages, Claude-based Copilot with a rules fallback.</div>
        </div>
      </div>
    </div>
  );
}
