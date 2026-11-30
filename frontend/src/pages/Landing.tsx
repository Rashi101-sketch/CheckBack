import { ArrowRight, BrainCircuit, CheckCircle2, MonitorPlay, Radar, Split, Wrench } from "lucide-react";
import { Link } from "react-router-dom";
import { Brand } from "../components/Brand";
import { PROPOSED } from "../components/ApiInspector";
import { api } from "../lib/api";
import { useLive } from "../lib/live";
import type { Snapshot } from "../lib/types";

const APIS = [
  { name: "Network Availability", decides: "Is there an outage where this alarm is? When did service return? That starts the recovery check." },
  { name: "IoT Loss of Connectivity", decides: "Exactly which alarm SIMs dropped, and why (reason code), so nobody guesses which clients are affected." },
  { name: "Location Verification", decides: "Is this mobile pendant inside the outage area? If not, its silence isn't explained, and a person acts now." },
  { name: "Location Retrieval", decides: "Roughly where an unexplained pendant is, so the welfare call starts with a place, not a blank." },
];

const STAGES = [
  { icon: Radar, name: "Signal", text: "Telstra outage records, loss events and location checks, plus the provider's own test signals." },
  { icon: BrainCircuit, name: "Insight", text: "Is the silence explained by the outage? Is the alarm really back, or just reconnected?" },
  { icon: Split, name: "Decision", text: "The next step on the recovery ladder, and who goes first: lives alone, high risk, no backup." },
  { icon: Wrench, name: "Action", text: "Paced network nudge, SMS command, guided restart by family or operator, or a visit." },
  { icon: CheckCircle2, name: "Verify", text: "Only a fresh test that reached its recipient counts. Every exception keeps a named owner." },
];

export default function Landing() {
  const { data: s } = useLive<Snapshot>("console", "", api.state);
  const m = s?.metrics;
  return (
    <div className="min-h-screen bg-white">
      <section className="bg-gradient-to-br from-ink via-ink to-[#06211d] text-white">
        <div className="mx-auto max-w-6xl px-6 pb-20 pt-6">
          <nav className="flex items-center gap-4">
            <Brand />
            <div className="ml-auto flex items-center gap-2 text-sm">
              <Link to="/console" className="rounded-lg px-3 py-2 text-slate-300 hover:bg-white/10 hover:text-white">Console</Link>
              <Link to="/report" className="rounded-lg px-3 py-2 text-slate-300 hover:bg-white/10 hover:text-white">Report</Link>
              <Link to="/judge" className="rounded-lg bg-emerald-400 px-3 py-2 font-semibold text-ink hover:bg-emerald-300">Judge mode</Link>
            </div>
          </nav>
          <div className="mt-20 max-w-3xl">
            <div className="mb-4 inline-flex rounded-full bg-white/10 px-3 py-1 text-[13px] text-emerald-200">Telstra IoT Fest 2026 · Team NovaSync</div>
            <h1 className="text-[clamp(2.4rem,5.5vw,4.2rem)] font-semibold leading-[1.05] tracking-tight">
              When the network comes back, CheckBack makes sure <span className="text-emerald-400">every alarm does too.</span>
            </h1>
            <p className="mt-6 text-xl text-slate-300">And that a named person is fixing the ones that don't. Built for personal-alarm providers on Telstra's IoT network APIs.</p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link to="/judge" className="inline-flex items-center gap-2 rounded-xl bg-emerald-400 px-5 py-3 font-semibold text-ink hover:bg-emerald-300">
                <MonitorPlay size={18} /> Watch the 3-minute story
              </Link>
              <Link to="/console" className="inline-flex items-center gap-2 rounded-xl bg-white/10 px-5 py-3 font-medium text-white ring-1 ring-white/20 hover:bg-white/15">
                Open the live console <ArrowRight size={18} />
              </Link>
            </div>
          </div>
          <div className="mt-14 grid gap-3 sm:grid-cols-3">
            {[
              [m ? `${m.clients_in_area} → ${m.people_needed}` : "53 → 6", "calls after one suburb's outage"],
              [m ? `${m.protected} of ${m.potentially_affected}` : "46 of 47", "affected alarms proven to work"],
              ["4 Telstra APIs", s?.mode === "live" ? "called live from our server" : "real sandbox answers (recorded)"],
            ].map(([big, small]) => (
              <div key={small} className="rounded-2xl bg-white/5 p-5 ring-1 ring-white/10">
                <div className="text-3xl font-semibold tabular-nums">{big}</div>
                <div className="mt-1 text-sm text-slate-400">{small}</div>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-6 py-16">
        <h2 className="text-3xl font-semibold tracking-tight text-ink">The problem providers told us about</h2>
        <div className="mt-6 grid gap-4 md:grid-cols-3">
          {[
            ["“After an outage we call every customer.”", "Two personal-alarm providers"],
            ["“Customers have to restart the device. If it still doesn't work, we send someone.”", "Monitoring-centre and self-monitored providers"],
            ["“We have our own monitoring, but not on Telstra.”", "A provider with a mixed fleet"],
          ].map(([q, who]) => (
            <figure key={q} className="rounded-2xl bg-slate-50 p-5 ring-1 ring-slate-200">
              <blockquote className="text-lg text-ink">{q}</blockquote>
              <figcaption className="mt-3 text-sm text-slate-500">{who} (paraphrased, anonymised)</figcaption>
            </figure>
          ))}
        </div>
        <p className="mt-4 max-w-3xl text-slate-600">
          The network coming back isn't the same as each alarm coming back. Some reconnect but never send a test. Some need a restart. Some need a visit. Today nobody knows which until the next daily test, so providers ring everyone.
        </p>
      </section>

      <section className="bg-slate-50 py-16">
        <div className="mx-auto max-w-6xl px-6">
          <h2 className="text-3xl font-semibold tracking-tight text-ink">How it works</h2>
          <div className="mt-6 grid gap-3 md:grid-cols-5">
            {STAGES.map(({ icon: Icon, name, text }) => (
              <div key={name} className="rounded-2xl bg-white p-5 shadow-card ring-1 ring-slate-200/70">
                <Icon className="text-brand-dark" />
                <div className="mt-3 font-semibold text-ink">{name}</div>
                <p className="mt-1 text-sm text-slate-600">{text}</p>
              </div>
            ))}
          </div>
          <h3 className="mt-12 text-xl font-semibold text-ink">Every Telstra API changes a decision</h3>
          <div className="mt-4 grid gap-3 md:grid-cols-2">
            {APIS.map((a) => (
              <div key={a.name} className="rounded-2xl bg-white p-5 ring-1 ring-slate-200">
                <div className="font-semibold text-ink">{a.name}</div>
                <p className="mt-1 text-slate-600">{a.decides}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-6 py-16">
        <h2 className="text-3xl font-semibold tracking-tight text-ink">Beyond "why is it quiet?"</h2>
        <div className="mt-6 overflow-x-auto">
          <table className="w-full min-w-[640px] text-left">
            <thead><tr className="text-sm uppercase tracking-wide text-slate-500"><th className="pb-3">Outage triage</th><th className="pb-3">CheckBack</th></tr></thead>
            <tbody className="text-ink">
              {[
                ["Why did a device go quiet?", "Is it working again, proven by a fresh test that reached a person?"],
                ["A colour-coded status", "A recovery ladder that acts: nudge, command, guided restart, visit"],
                ["Assets: meters, sensors, plant", "People whose safety depends on the device"],
                ["A dashboard and a chatbot", "A Copilot that drafts messages, with people approving every action, plus the family's own phone"],
              ].map(([a, b]) => (
                <tr key={a} className="border-t border-slate-200"><td className="py-3 pr-6 text-slate-500">{a}</td><td className="py-3 font-medium">{b}</td></tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="bg-ink py-16 text-white">
        <div className="mx-auto grid max-w-6xl gap-8 px-6 md:grid-cols-2">
          <div>
            <h2 className="text-3xl font-semibold tracking-tight">Pilot, then scale</h2>
            <p className="mt-4 text-slate-300">
              <b className="text-white">Start:</b> one Victorian monitoring provider, three postcodes, a three-month shadow pilot. CheckBack runs beside their current process; nothing is switched off.
            </p>
            <p className="mt-3 text-slate-300">
              <b className="text-white">Then:</b> personal-alarm and lone-worker fleets on mobile SIMs, and any safety device where "back online" isn't "working".
            </p>
            <p className="mt-3 text-slate-300">
              <b className="text-white">For Telstra:</b> four network APIs called on every outage, and a reason for life-safety fleets to choose Telstra SIMs: on Telstra, recovery is proven in minutes; elsewhere, it waits for the daily test.
            </p>
          </div>
          <div>
            <h3 className="text-xl font-semibold">Five APIs we'd ask Telstra for</h3>
            <ul className="mt-4 space-y-2">
              {PROPOSED.map((p) => (
                <li key={p.name} className="rounded-xl bg-white/5 p-3 ring-1 ring-white/10"><b>{p.name}:</b> <span className="text-slate-300">{p.ask}</span></li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      <footer className="mx-auto max-w-6xl px-6 py-8 text-sm text-slate-500">
        CheckBack by Team NovaSync for Telstra IoT Fest 2026. Clients, alarms and recovery actions are simulated. Telstra API answers are real sandbox responses, live or recorded. The first prototype is at <a href="/legacy" className="underline">/legacy</a>.
      </footer>
    </div>
  );
}
