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
          Four Telstra network APIs feed one recovery engine, and people see and approve everything it does. Follow the numbers: when the network comes back, every alarm must prove it works,
          and every one that doesn't gets a named person.
        </p>
        <div className="mt-8"><ArchitectureDiagram /></div>
        <div className="mt-6 grid gap-3 text-[13px] text-slate-600 md:grid-cols-3 dark:text-slate-300">
          <div className="card p-4"><b className="text-ink dark:text-white">Real:</b> all four Telstra APIs, called from the CheckBack server (verified live 30 Nov 2026); the outage record itself; location answers by the sandbox's test numbers; the Copilot's Gemini answers.</div>
          <div className="card p-4"><b className="text-ink dark:text-white">Two ways to run:</b> the demo story (a synthetic Footscray fleet; a simulator plays the alarms, people and monitoring feed, labelled on screen), or operations mode: a provider's own fleet from a CSV, real time, real signals, nothing simulated.</div>
          <div className="card p-4"><b className="text-ink dark:text-white">Stack:</b> Python 3.11 + FastAPI engine and Telstra adapters, SQLite, WebSocket live updates; React + TypeScript + Tailwind web app and phone pages; Gemini Copilot with a rules fallback that works offline.</div>
        </div>
      </div>
    </div>
  );
}
