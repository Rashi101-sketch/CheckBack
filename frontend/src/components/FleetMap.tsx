import L from "leaflet";
import { useEffect, useMemo, useState } from "react";
import { Circle, MapContainer, Marker, Polygon, TileLayer, Tooltip, useMap } from "react-leaflet";
import { deviceGroups, GROUPS } from "../lib/format";
import type { Snapshot } from "../lib/types";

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

function KeepSized({ extra }: { extra: [number, number][] }) {
  // Leaflet measures its box once. Re-measure whenever the layout changes it, and keep the whole
  // area (plus any open search area, like Ken's in the city) in view until the user moves the map.
  const map = useMap();
  const key = extra.map((p) => p.join(",")).join(";");
  useEffect(() => {
    let userMoved = false;
    const mark = () => { userMoved = true; };
    map.on("dragstart", mark);
    map.getContainer().addEventListener("wheel", mark, { passive: true });
    const bounds = L.latLngBounds(AREA_BOUNDS.getSouthWest(), AREA_BOUNDS.getNorthEast());
    for (const p of extra) bounds.extend(p);
    const fit = () => {
      map.invalidateSize({ pan: false });
      if (!userMoved) map.fitBounds(bounds, { padding: [24, 24], animate: false });
    };
    fit();
    const ro = new ResizeObserver(fit);
    ro.observe(map.getContainer());
    return () => {
      ro.disconnect();
      map.off("dragstart", mark);
      map.getContainer().removeEventListener("wheel", mark);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [map, key]);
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

export function FleetMap({ s, selectedCase, onSelectCase, minimal = false }: {
  s: Snapshot;
  selectedCase: number | null;
  onSelectCase: (id: number) => void;
  minimal?: boolean; // embedded previews: no zoom buttons, no legend
}) {
  const [tiles, setTiles] = useState(true);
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
      <MapContainer center={FOOTSCRAY} zoom={14} zoomSnap={0.5} scrollWheelZoom={!minimal} zoomControl={!minimal} className="h-full w-full bg-slate-100 dark:bg-white/10" attributionControl>
        <KeepSized extra={extra} />
        <FlyTo target={target} />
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
          return (
            <Marker
              key={d.id}
              position={[cl.lat, cl.lon]}
              zIndexOffset={spotlight ? 500 : v.group === "outside" ? -200 : 0}
              icon={pinIcon(style.hex, {
                big: spotlight,
                pulse: v.group === "urgent" || v.group === "person",
                selected: !!v.case && v.case.id === selectedCase,
                label: spotlight ? cl.name : undefined,
              })}
              eventHandlers={{ click: () => v.case && onSelectCase(v.case.id) }}
            >
              <Tooltip direction="top" offset={[0, -6]}>
                <b>{cl.name}</b>, {cl.age} · {style.label}
                {d.carrier !== "Telstra" ? ` · ${d.carrier}` : ""}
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
        <div className="absolute right-2 top-2 z-[400] rounded bg-white/90 px-2 py-1 text-[11px] text-slate-500 shadow-sm dark:bg-slate-900/90 dark:text-slate-400">Offline map: positions only</div>
      )}
    </div>
  );
}
