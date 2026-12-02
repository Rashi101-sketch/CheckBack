import L from "leaflet";
import { useEffect, useMemo, useRef, useState, type MutableRefObject } from "react";
import { Circle, MapContainer, Marker, Polygon, TileLayer, Tooltip, useMap, ZoomControl } from "react-leaflet";
import { deviceGroups, GROUPS } from "../lib/format";
import type { Snapshot } from "../lib/types";
import { OutageSimulator } from "./OutageSimulator";

const FOOTSCRAY: [number, number] = [-37.8015, 144.8975];
// Footscray and its neighbouring suburbs: what the map shows until someone moves it.
const AREA_BOUNDS = L.latLngBounds([-37.8215, 144.8560], [-37.7745, 144.9300]);

const iconCache = new Map<string, L.DivIcon>();

function pinIcon(hex: string, opts: { big: boolean; pulse: boolean; selected: boolean; label?: string }) {
  const key = `${hex}|${opts.big}|${opts.pulse}|${opts.selected}|${opts.label ?? ""}`;
  const hit = iconCache.get(key);
  if (hit) return hit;
  const icon = buildIcon(hex, opts);
  iconCache.set(key, icon);
  return icon;
}

function buildIcon(hex: string, opts: { big: boolean; pulse: boolean; selected: boolean; label?: string }) {
  const size = opts.big ? 18 : 12;
  const ring = opts.pulse
    ? `<span class="absolute inset-0 rounded-full animate-pulseRing" style="background:${hex}"></span>`
    : "";
  const sel = opts.selected ? `box-shadow:0 0 0 3px #fff,0 0 0 5px ${hex};` : "box-shadow:0 0 0 2px #fff,0 1px 3px rgba(0,0,0,.35);";
  const label = opts.label
    ? `<span class="absolute left-1/2 top-full mt-0.5 -translate-x-1/2 whitespace-nowrap rounded bg-white/90 px-1 text-[10px] font-semibold text-slate-800 shadow-sm dark:bg-slate-900/90 dark:text-slate-100">${opts.label}</span>`
    : "";
  return L.divIcon({
    className: "",
    iconSize: [size, size],
    iconAnchor: [size / 2, size / 2],
    html: `<span class="relative block" style="width:${size}px;height:${size}px">${ring}<span class="absolute inset-0 rounded-full" style="background:${hex};${sel}"></span>${label}</span>`,
  });
}

function viewBounds(extra: [number, number][]) {
  const bounds = L.latLngBounds(AREA_BOUNDS.getSouthWest(), AREA_BOUNDS.getNorthEast());
  for (const p of extra) bounds.extend(p);
  return bounds;
}

function KeepSized({ extra, moved, wheelOnClick }: { extra: [number, number][]; moved: MutableRefObject<boolean>; wheelOnClick: boolean }) {
  // Leaflet measures its box once. Re-measure whenever the layout changes it, and keep the whole
  // area (plus any open search area, like Ken's in the city) in view until the user moves or zooms.
  const map = useMap();
  const key = extra.map((p) => p.join(",")).join(";");
  useEffect(() => {
    const el = map.getContainer();
    const mark = () => { moved.current = true; };
    // Embedded maps (landing page, story) only take the scroll wheel after a click, so scrolling
    // the page doesn't get stuck zooming the map.
    const wheelOn = () => { if (wheelOnClick) map.scrollWheelZoom.enable(); };
    const wheelOff = () => { if (wheelOnClick) map.scrollWheelZoom.disable(); };
    el.addEventListener("pointerdown", mark);
    el.addEventListener("pointerdown", wheelOn);
    el.addEventListener("mouseleave", wheelOff);
    el.addEventListener("wheel", mark, { passive: true });
    const bounds = viewBounds(extra);
    const fit = () => {
      map.invalidateSize({ pan: false });
      if (!moved.current) map.fitBounds(bounds, { padding: [24, 24], animate: false });
    };
    fit();
    const ro = new ResizeObserver(fit);
    ro.observe(el);
    return () => {
      ro.disconnect();
      el.removeEventListener("pointerdown", mark);
      el.removeEventListener("pointerdown", wheelOn);
      el.removeEventListener("mouseleave", wheelOff);
      el.removeEventListener("wheel", mark);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [map, key]);
  return null;
}

const RESET_ICON =
  '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="display:inline-block;vertical-align:middle;margin-top:-3px" aria-hidden="true"><path d="M3 8V5a2 2 0 0 1 2-2h3M16 3h3a2 2 0 0 1 2 2v3M21 16v3a2 2 0 0 1-2 2h-3M8 21H5a2 2 0 0 1-2-2v-3"/><circle cx="12" cy="12" r="3"/></svg>';

function ResetControl({ onReset }: { onReset: (map: L.Map) => void }) {
  // A standard Leaflet button under + and -, so it looks and stacks like the zoom buttons.
  const map = useMap();
  const cb = useRef(onReset);
  cb.current = onReset;
  useEffect(() => {
    const Ctl = L.Control.extend({
      onAdd() {
        const bar = L.DomUtil.create("div", "leaflet-bar leaflet-control");
        const a = L.DomUtil.create("a", "", bar) as HTMLAnchorElement;
        a.href = "#";
        a.title = "Reset view";
        a.setAttribute("role", "button");
        a.setAttribute("aria-label", "Reset view");
        a.innerHTML = RESET_ICON;
        L.DomEvent.disableClickPropagation(bar);
        L.DomEvent.on(a, "click", (e) => {
          L.DomEvent.preventDefault(e);
          cb.current(map);
        });
        return bar;
      },
    });
    const ctl = new Ctl({ position: "topright" });
    ctl.addTo(map);
    return () => { ctl.remove(); };
  }, [map]);
  return null;
}

function FlyTo({ target }: { target: [number, number] | null }) {
  const map = useMap();
  const key = target ? target.join(",") : "";
  useEffect(() => {
    if (target) map.flyTo(target, Math.max(map.getZoom(), 14), { duration: 0.7 });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);
  return null;
}

export function FleetMap({ s, selectedCase, onSelectCase, onSelectDevice, simulateOutage = false, minimal = false }: {
  s: Snapshot;
  selectedCase: number | null;
  onSelectCase: (id: number) => void;
  onSelectDevice?: (id: string) => void;
  simulateOutage?: boolean;
  minimal?: boolean; // embedded previews: no legend, wheel zoom only after a click
}) {
  const [tiles, setTiles] = useState(true);
  const [outagePlacing, setOutagePlacing] = useState(false);
  const moved = useRef(false);
  const views = useMemo(() => deviceGroups(s), [s]);
  const clients = useMemo(() => new Map(s.clients.map((c) => [c.id, c])), [s.clients]);
  const outages = s.outages.filter((o) => o.state_now !== "upcoming");
  const selected = s.cases.find((c) => c.id === selectedCase) || null;
  let target: [number, number] | null = null;
  if (selected?.search_area) target = [selected.search_area.lat, selected.search_area.lon];
  else if (selected) {
    const dev = s.devices.find((d) => d.id === selected.device_id);
    const cl = dev && clients.get(dev.client_id);
    if (cl) target = [cl.lat, cl.lon];
  }
  // Only open cases: once a person is protected, their search area goes away.
  const searchCases = s.cases.filter((c) => c.search_area && c.group !== "protected");
  // Fit the whole search area (its polygon, or its circle's extent), not just its centre.
  const extra = searchCases.flatMap((c) => {
    const a = c.search_area!;
    if (a.polygon?.length) return a.polygon;
    const d = a.radius / 111_000;
    return [[a.lat - d, a.lon - d], [a.lat + d, a.lon + d]] as [number, number][];
  });

  return (
    <div className="relative h-full overflow-hidden rounded-xl shadow-card ring-1 ring-slate-200/70 dark:ring-white/10">
      <MapContainer
        center={FOOTSCRAY}
        zoom={14}
        zoomSnap={0.5}
        minZoom={10}
        maxZoom={19}
        scrollWheelZoom={!minimal}
        doubleClickZoom
        touchZoom
        zoomControl={false}
        className="h-full w-full bg-slate-100 dark:bg-white/10"
        attributionControl
      >
        <ZoomControl position="topright" />
        <ResetControl
          onReset={(map) => {
            moved.current = false;
            map.fitBounds(viewBounds(extra), { padding: [24, 24] });
          }}
        />
        <KeepSized extra={extra} moved={moved} wheelOnClick={minimal} />
        <FlyTo target={target} />
        {simulateOutage && !s.config.operations && <OutageSimulator s={s} onPlacing={setOutagePlacing} />}
        {tiles && (
          <TileLayer
            className="muted-tiles"
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
            url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
            // OpenStreetMap's tile policy blocks requests without a Referer. The app sends none by default
            // (security header), so tiles opt in to sending just this site's origin.
            referrerPolicy="strict-origin-when-cross-origin"
            maxZoom={19}
            eventHandlers={{ tileerror: () => setTiles(false) }}
          />
        )}
        {outages.map((o) => (
          <Polygon
            key={o.id}
            positions={o.rings}
            pathOptions={{
              color: o.state_now === "current" ? "#DC2626" : "#64748B",
              fillColor: o.state_now === "current" ? "#DC2626" : "#94A3B8",
              fillOpacity: o.state_now === "current" ? 0.12 : 0.05,
              weight: 2,
              dashArray: o.area_is_approximate ? "6 6" : undefined,
            }}
          >
            <Tooltip sticky>
              {o.suburb} {o.postcode}: {o.state_now === "current" ? "outage now" : "service restored"}
              {o.area_is_approximate ? " (approximate postcode outline: Telstra sent no polygon)" : ""}
            </Tooltip>
          </Polygon>
        ))}
        {searchCases.map((c) =>
          c.search_area!.polygon ? (
            <Polygon key={`sa${c.id}`} positions={c.search_area!.polygon} pathOptions={{ color: "#DC2626", weight: 2, fillOpacity: 0.15, dashArray: "3 5" }}>
              <Tooltip permanent direction="top">Location Retrieval: pendant is somewhere here</Tooltip>
            </Polygon>
          ) : (
            <Circle key={`sa${c.id}`} center={[c.search_area!.lat, c.search_area!.lon]} radius={c.search_area!.radius} pathOptions={{ color: "#DC2626", weight: 2, fillOpacity: 0.12 }} />
          ),
        )}
        {s.devices.map((d) => {
          const v = views.get(d.id);
          const cl = clients.get(d.client_id);
          if (!v || !cl) return null;
          const style = GROUPS[v.group];
          const spotlight = !!cl.spotlight;
          const demo = s.battery_demos?.[d.id];
          const canOpenDevice = v.group === "ok" || v.group === "protected" || (demo && !demo.last_event_id);
          const hasBackup = d.backup_route === "wifi" || d.backup_route === "ethernet";
          // Why this alarm is, or is not, affected by the outage drawn on the map.
          const area = s.manual_outage?.active ? s.manual_outage : null;
          const why = area?.other_network_ids?.includes(d.id) ? "On another network: the Telstra outage does not touch it"
            : area?.backup_ids?.includes(d.id) ? "Mobile is down here: connected through its home internet backup"
            : area?.device_ids.includes(d.id) ? "Mobile is down here and it has no backup"
            : d.carrier !== "Telstra" ? `SIM on ${d.carrier.toLowerCase()}: Telstra cannot see it`
            : hasBackup ? "Has a home internet backup as well as its SIM" : "";
          return (
            <Marker
              key={`${d.id}-${outagePlacing}`}
              interactive={!outagePlacing}
              position={[cl.lat, cl.lon]}
              title={onSelectDevice && canOpenDevice ? `Simulate ${cl.name}'s alarm` : `${cl.name}'s alarm`}
              zIndexOffset={spotlight ? 500 : v.group === "outside" ? -200 : 0}
              icon={pinIcon(style.hex, {
                big: spotlight,
                pulse: v.group === "urgent" || v.group === "person",
                selected: !!v.case && v.case.id === selectedCase,
                label: spotlight ? cl.name : undefined,
              })}
              eventHandlers={{ click: () => {
                if (onSelectDevice && canOpenDevice) onSelectDevice(d.id);
                else if (v.case) onSelectCase(v.case.id);
              } }}
            >
              <Tooltip direction="top" offset={[0, -6]}>
                <b>{cl.name}</b>, {cl.age} · {style.label}
                {why && <><br />{why}</>}
              </Tooltip>
            </Marker>
          );
        })}
      </MapContainer>
      {!minimal && <div className="pointer-events-none absolute bottom-2 left-2 z-[400] flex flex-wrap gap-1.5 rounded-lg bg-white/90 px-2 py-1.5 text-[11px] shadow-sm backdrop-blur dark:bg-slate-900/90">
        {(["protected", "checking", "person", "urgent", "offline", "hidden"] as const).map((g) => (
          <span key={g} className="inline-flex items-center gap-1 text-slate-600 dark:text-slate-300">
            <span className="h-2 w-2 rounded-full" style={{ background: GROUPS[g].hex }} /> {GROUPS[g].short}
          </span>
        ))}
      </div>}
      {!tiles && (
        <div className="absolute left-2 top-2 z-[400] rounded bg-white/90 px-2 py-1 text-[11px] text-slate-500 shadow-sm dark:bg-slate-900/90 dark:text-slate-400">Offline map: positions only</div>
      )}
    </div>
  );
}
