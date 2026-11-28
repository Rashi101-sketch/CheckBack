import { useEffect, useState } from "react";
import { Circle, CircleMarker, MapContainer, Polygon, TileLayer, Tooltip, useMap } from "react-leaflet";
import { STATUS_COLOURS } from "../api.js";

const CENTRE = [-37.8105, 144.9655];

function FlyToSelected({ target }) {
  const map = useMap();
  const key = target ? `${target[0]},${target[1]}` : "";
  useEffect(() => {
    if (target) map.flyTo(target, Math.max(map.getZoom(), 15), { duration: 0.6 });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);
  return null;
}

export default function OutageMap({ state, lookup, selectedId, onSelect }) {
  const [streetMap, setStreetMap] = useState(navigator.onLine);
  useEffect(() => {
    const offline = () => setStreetMap(false);
    window.addEventListener("offline", offline);
    return () => window.removeEventListener("offline", offline);
  }, []);
  const outages = state.outages.filter((o) => o.state_now !== "upcoming");
  const selected = state.cases.find((c) => c.id === selectedId);
  let target = null;
  if (selected) {
    target = selected.search_area
      ? [selected.search_area.lat, selected.search_area.lon]
      : (() => {
          const client = lookup.clients[lookup.devices[selected.device_id].client_id];
          return [client.lat, client.lon];
        })();
  }
  return (
    <div className="map-wrap">
      <div className="map-status">
        <span>{streetMap ? "Melbourne · street map" : "Local map · device and outage positions"}</span>
        <button className="btn" onClick={() => setStreetMap(!streetMap)}>
          {streetMap ? "Use local map" : "Try street map"}
        </button>
      </div>
      <MapContainer center={CENTRE} zoom={14.5} zoomSnap={0.5} scrollWheelZoom className="map">
        <FlyToSelected target={target} />
        {streetMap && <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          eventHandlers={{ tileerror: () => setStreetMap(false) }}
        />}
        {outages.map((o) => (
          <Polygon
            key={o.id}
            positions={o.rings}
            pathOptions={{
              color: o.state_now === "current" ? "#d64545" : "#7b8794",
              fillColor: o.state_now === "current" ? "#d64545" : "#9aa5b1",
              fillOpacity: o.state_now === "current" ? 0.18 : 0.08,
              weight: 2,
            }}
          >
            <Tooltip sticky>
              {o.state_now === "current" ? "Telstra outage (Network Availability)" : "Outage area (ended)"} · {o.suburb} {o.postcode}
            </Tooltip>
          </Polygon>
        ))}
        {outages
          .filter((o) => o.lv_circle && o.state_now === "current")
          .map((o) => (
            <Circle
              key={`lv-${o.id}`}
              center={[o.lv_circle.lat, o.lv_circle.lon]}
              radius={o.lv_circle.radius}
              pathOptions={{ color: "#2f80ed", weight: 1, dashArray: "6 6", fill: false }}
            >
              <Tooltip sticky>Location Verification circle ({Math.round(o.lv_circle.radius)} m)</Tooltip>
            </Circle>
          ))}
        {state.cases
          .filter((c) => c.search_area)
          .map((c) => (
            <Circle
              key={`sa-${c.id}`}
              center={[c.search_area.lat, c.search_area.lon]}
              radius={c.search_area.radius}
              pathOptions={{ color: "#8e44ad", weight: 2, fillOpacity: 0.12 }}
              eventHandlers={{ click: () => onSelect(c.id) }}
            >
              <Tooltip sticky>Location Retrieval: last network area for {lookup.clients[lookup.devices[c.device_id].client_id].name}</Tooltip>
            </Circle>
          ))}
        {state.devices.map((d) => {
          const client = lookup.clients[d.client_id];
          const c = lookup.caseByDevice[d.id];
          const other = d.carrier !== "Telstra";
          const colour = other ? STATUS_COLOURS.other_network : STATUS_COLOURS[c ? c.status : "none"];
          const isSel = c && c.id === selectedId;
          return (
            <CircleMarker
              key={d.id}
              center={[client.lat, client.lon]}
              radius={isSel ? 11 : 7}
              pathOptions={{
                color: other ? "#52606d" : isSel ? "#102a43" : "#ffffff",
                weight: isSel ? 3 : 1.5,
                fillColor: colour,
                fillOpacity: 0.95,
              }}
              eventHandlers={{ click: () => c && onSelect(c.id) }}
            >
              <Tooltip direction="top" offset={[0, -6]}>
                <strong>{client.name}, {client.age}</strong> · {d.model}
                <br />
                {other ? `${d.carrier} SIM: not visible to Telstra APIs` : c ? c.status_label : "No issue"}
              </Tooltip>
            </CircleMarker>
          );
        })}
      </MapContainer>
      <div className="legend">
        {[
          ["Offline / awaiting test", STATUS_COLOURS.awaiting_test],
          ["Reconnected · test pending", STATUS_COLOURS.reconnected_test_pending],
          ["Verified", STATUS_COLOURS.verified],
          ["Needs follow-up", STATUS_COLOURS.needs_follow_up],
          ["Unexplained silence", STATUS_COLOURS.offline_unexplained],
          ["No issue", STATUS_COLOURS.none],
        ].map(([label, col]) => (
          <span key={label} className="legend-item">
            <span className="dot" style={{ background: col }} />
            {label}
          </span>
        ))}
        <span className="legend-item">
          <span className="dot dot-hollow" />
          Other network
        </span>
      </div>
    </div>
  );
}
