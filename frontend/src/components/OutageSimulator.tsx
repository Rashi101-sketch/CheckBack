import L from "leaflet";
import { Hexagon, MapPin, RotateCcw, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Polygon, Tooltip, useMapEvents } from "react-leaflet";
import { api } from "../lib/api";
import type { Snapshot } from "../lib/types";

function hexagon(lat: number, lon: number, radius: number): [number, number][] {
  const p = lat * Math.PI / 180, l = lon * Math.PI / 180, d = radius / 6_371_000;
  return Array.from({ length: 6 }, (_, i) => {
    const bearing = i * Math.PI / 3;
    const y = Math.asin(Math.sin(p) * Math.cos(d) + Math.cos(p) * Math.sin(d) * Math.cos(bearing));
    const x = l + Math.atan2(Math.sin(bearing) * Math.sin(d) * Math.cos(p), Math.cos(d) - Math.sin(p) * Math.sin(y));
    return [y * 180 / Math.PI, x * 180 / Math.PI];
  });
}

function inside(lat: number, lon: number, ring: [number, number][]) {
  let hit = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [yi, xi] = ring[i], [yj, xj] = ring[j];
    if ((yi > lat) !== (yj > lat) && lon < (xj - xi) * (lat - yi) / (yj - yi) + xi) hit = !hit;
  }
  return hit;
}

export function OutageSimulator({ s, onPlacing }: { s: Snapshot; onPlacing: (on: boolean) => void }) {
  const outage = s.manual_outage;
  const active = Boolean(outage?.active);
  const [open, setOpen] = useState(false);
  const [placing, setPlacing] = useState(false);
  const [center, setCenter] = useState<[number, number]>([outage?.lat ?? -37.8015, outage?.lon ?? 144.8975]);
  const [radius, setRadius] = useState(outage?.radius_m ?? 1000);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const panel = useRef<HTMLDivElement>(null);
  const map = useMapEvents({
    click(event) {
      if (!placing || active) return;
      const { lat, lng } = event.latlng;
      if (lat < -37.88 || lat > -37.70 || lng < 144.80 || lng > 145.05) {
        setError("Place the hexagon in the Melbourne demo area.");
        return;
      }
      setCenter([lat, lng]);
      setPlacing(false);
      setError(null);
    },
  });
  useEffect(() => {
    const el = panel.current;
    if (el) { L.DomEvent.disableClickPropagation(el); L.DomEvent.disableScrollPropagation(el); }
  }, []);
  useEffect(() => {
    onPlacing(placing);
    const el = map.getContainer();
    const cursor = el.style.cursor;
    if (placing) el.style.cursor = "crosshair";
    function escape(event: KeyboardEvent) { if (event.key === "Escape") setPlacing(false); }
    window.addEventListener("keydown", escape);
    return () => { el.style.cursor = cursor; onPlacing(false); window.removeEventListener("keydown", escape); };
  }, [placing, map, onPlacing]);
  useEffect(() => { if (active) setPlacing(false); }, [active]);

  const ring = active && outage ? outage.ring : hexagon(center[0], center[1], radius);
  const preview = s.devices.filter((device) => {
    const client = s.clients.find((c) => c.id === device.client_id);
    return device.carrier === "Telstra" && client && inside(client.lat, client.lon, ring);
  });
  const affected = active && outage ? outage.device_ids.length : preview.length;
  const backedUp = (device: { backup_route: string }) => device.backup_route === "wifi" || device.backup_route === "ethernet";
  // Why not every alarm in the area goes offline: some have a second link at home, some are on another network.
  const onBackup = active && outage ? outage.backup_ids?.length ?? 0 : preview.filter(backedUp).length;
  const elsewhere = active && outage ? outage.other_network_ids?.length ?? 0 : s.devices.filter((device) => {
    const client = s.clients.find((c) => c.id === device.client_id);
    return device.carrier !== "Telstra" && client && inside(client.lat, client.lon, ring);
  }).length;
  const recovering = outage?.device_ids.filter((id) => s.battery_demos?.[id]?.stage !== "verified").length ?? 0;

  async function toggle() {
    setPending(true);
    setError(null);
    setPlacing(false);
    try { await api.outage(!active, { lat: center[0], lon: center[1], radius_m: radius }); }
    catch (err) { setError(err instanceof Error ? err.message : "Could not update the outage."); }
    finally { setPending(false); }
  }

  return <>
    {(active || open) && <Polygon positions={ring} interactive={false} pathOptions={{
      color: active ? "#dc2626" : "#d97706", fillColor: active ? "#ef4444" : "#f59e0b",
      fillOpacity: active ? 0.18 : 0.07, weight: 2, dashArray: active ? undefined : "6 5",
    }} />}
    {active && outage && <OutageLabel ring={outage.ring} offline={affected - onBackup} backup={onBackup} elsewhere={elsewhere} />}
    <div ref={panel} className="absolute left-2 top-12 z-[500] max-w-[calc(100%-4rem)] rounded-lg bg-white shadow-md ring-1 ring-slate-200 dark:bg-slate-900 dark:ring-white/10">
      <button type="button" aria-expanded={open} aria-controls="outage-controls" onClick={() => { setOpen(!open); setPlacing(false); }}
        className={`flex items-center gap-2 rounded-lg px-3 py-2 text-xs font-semibold ${active ? "text-red-700 dark:text-red-300" : "text-slate-700 dark:text-slate-200"}`}>
        <Hexagon size={15} /><span>{active ? `Outage active · ${affected - onBackup} offline` : "Outage simulator"}</span>
        {open ? <X size={13} /> : active ? <span className="h-2 w-2 rounded-full bg-red-500" /> : null}
      </button>
      {open && <div id="outage-controls" className="w-64 max-w-full space-y-3 border-t border-slate-200 p-3 text-xs dark:border-white/10">
        <p className="text-slate-600 dark:text-slate-300">A Telstra mobile outage inside the hexagon. Not every alarm there goes offline:</p>
        <ul className="space-y-1 text-slate-700 dark:text-slate-200">
          <li className="flex items-center gap-2"><span className="h-2 w-2 shrink-0 rounded-full bg-slate-500" /><b className="tabular-nums">{affected - onBackup}</b> have only their SIM, so they {active ? "are" : "will be"} offline</li>
          <li className="flex items-center gap-2"><span className="h-2 w-2 shrink-0 rounded-full bg-emerald-500" /><b className="tabular-nums">{onBackup}</b> have a home internet backup and stay connected</li>
          <li className="flex items-center gap-2"><span className="h-2 w-2 shrink-0 rounded-full bg-violet-500" /><b className="tabular-nums">{elsewhere}</b> use another network and are not affected</li>
        </ul>
        {!active && <>
          <button type="button" disabled={pending} aria-pressed={placing} onClick={() => setPlacing(!placing)}
            className={`flex w-full items-center justify-center gap-1.5 rounded-md border px-2 py-1.5 font-medium ${placing ? "border-amber-400 bg-amber-50 text-amber-900" : "border-slate-300 dark:border-white/20"}`}>
            <MapPin size={13} />{placing ? "Click the map · Esc to cancel" : "Place hexagon on map"}
          </button>
          <label className="flex items-center justify-between gap-3">Area radius
            <select aria-label="Outage radius" value={radius} disabled={pending} onChange={(e) => setRadius(Number(e.target.value))}
              className="rounded-md border border-slate-300 bg-transparent px-2 py-1 dark:border-white/20 dark:bg-slate-900">
              {[250, 500, 1000, 1500, 2500].map((r) => <option key={r} value={r}>{r < 1000 ? `${r} m` : `${r / 1000} km`}</option>)}
            </select>
          </label>
        </>}
        <button type="button" disabled={pending || (!active && (placing || affected === 0))} onClick={toggle}
          className={`flex w-full items-center justify-center gap-1.5 rounded-md px-3 py-2 font-semibold text-white disabled:opacity-50 ${active ? "bg-emerald-700 hover:bg-emerald-800" : "bg-red-700 hover:bg-red-800"}`}>
          {active ? <RotateCcw size={13} /> : <Hexagon size={13} />}
          {pending ? "Updating…" : active ? "End the outage" : "Start the outage"}
        </button>
        {!active && outage && <p className="text-emerald-700 dark:text-emerald-300" role="status">
          {recovering ? `Mobile is back. ${recovering} alarms have not proven themselves yet.` : "Mobile is back, and every affected alarm has passed a fresh test."}
        </p>}
        {error && <p role="alert" className="text-red-700 dark:text-red-300">{error}</p>}
      </div>}
    </div>
  </>;
}

function OutageLabel({ ring, offline, backup, elsewhere }: { ring: [number, number][]; offline: number; backup: number; elsewhere: number }) {
  // A transparent polygon keeps the label on the map without intercepting placement clicks.
  return <Polygon positions={ring} interactive={false} pathOptions={{ opacity: 0, fillOpacity: 0 }}>
    <Tooltip permanent direction="center" className="text-xs">Telstra mobile outage (simulated) · {offline} offline · {backup} on home backup · {elsewhere} on another network</Tooltip>
  </Polygon>;
}
