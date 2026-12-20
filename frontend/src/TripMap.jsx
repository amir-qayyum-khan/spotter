import { useEffect } from "react";
import {
  Circle,
  CircleMarker,
  MapContainer,
  Polyline,
  Popup,
  TileLayer,
  useMap,
} from "react-leaflet";
import "leaflet/dist/leaflet.css";

const LEVEL_COLOR = {
  Low: "#2f6b4f",
  Moderate: "#b8860b",
  High: "#d06a1a",
  Severe: "#b42318",
  "No Travel": "#1c1915",
};

const OTHER_COLORS = ["#3d5a80", "#8a5a2b"];

// About 14 miles. Wide enough to fill the 20-mile corridor offsets.
const HEAT_RADIUS_METERS = 22000;

/**
 * Draw the trip routes, checkpoints, destination, and corridor band.
 *
 * ``routes`` is the list from ``POST /trip/``. Each ``line`` point is
 * ``[longitude, latitude]``. Leaflet wants latitude first, so the pairs
 * are swapped before drawing. The recommended route is drawn last so it
 * stays on top. ``corridor`` is the 48 hour band. ``hour`` picks which
 * stored level to color. Changing the hour does not fetch again.
 */
export function TripMap({ routes, corridor, hour }) {
  const drawn = [...routes].sort((left, right) => {
    if (left.recommended === right.recommended) {
      return 0;
    }
    return left.recommended ? 1 : -1;
  });

  return (
    <div className="map-stack">
      <div className="map">
      <MapContainer center={[39.5, -98.35]} zoom={4} scrollWheelZoom>
        <TileLayer
          attribution={MAP_ATTRIBUTION}
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <FitRoutes routes={routes} />
        {corridor ? <HeatBand points={corridor.points} hour={hour} /> : null}
        {drawn.map((route, index) => (
          <RouteLayer key={route.name} route={route} colorIndex={index} />
        ))}
      </MapContainer>
      </div>
      <p className="attributions">
        <AttributionLinks />
      </p>
    </div>
  );
}

const MAP_ATTRIBUTION =
  '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors · ' +
  'Weather <a href="https://open-meteo.com/">Open-Meteo</a> (<a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>) · ' +
  'Routes <a href="https://openrouteservice.org/">openrouteservice</a> / ' +
  '<a href="https://heigit.org/">HeiGIT</a>';

function AttributionLinks() {
  return (
    <>
      &copy;{" "}
      <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors · Weather{" "}
      <a href="https://open-meteo.com/">Open-Meteo</a> (
      <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>) · Routes{" "}
      <a href="https://openrouteservice.org/">openrouteservice</a> /{" "}
      <a href="https://heigit.org/">HeiGIT</a>
    </>
  );
}

function HeatBand({ points, hour }) {
  return points.map((point, index) => {
    const level = point.levels[hour] ?? "Low";
    return (
      <Circle
        key={`heat-${index}`}
        center={[point.latitude, point.longitude]}
        radius={HEAT_RADIUS_METERS}
        pathOptions={{
          stroke: false,
          fillColor: LEVEL_COLOR[level] ?? "#5c564c",
          fillOpacity: 0.28,
        }}
      />
    );
  });
}

function RouteLayer({ route, colorIndex }) {
  const positions = route.line.map(([lon, lat]) => [lat, lon]);
  const color = route.recommended
    ? "#2f6b4f"
    : OTHER_COLORS[colorIndex % OTHER_COLORS.length];
  const end = positions[positions.length - 1];

  return (
    <>
      <Polyline
        positions={positions}
        pathOptions={{
          color,
          weight: route.recommended ? 6 : 3,
          opacity: route.recommended ? 0.95 : 0.7,
        }}
      />
      {route.stops.map((stop, index) => (
        <CircleMarker
          key={`${route.name}-stop-${index}`}
          center={[stop.latitude, stop.longitude]}
          radius={route.recommended ? 7 : 5}
          pathOptions={{
            color: "#fff",
            weight: 1,
            fillColor: LEVEL_COLOR[stop.level] ?? "#5c564c",
            fillOpacity: 0.95,
          }}
        >
          <Popup>
            <strong>{stop.level}</strong>
            <br />
            {stop.causes.length ? stop.causes.join(", ") : "No cause"}
            <br />
            ETA {formatEta(stop.eta)}
            <br />
            {Math.round(stop.miles_owned)} mi ahead
            <br />
            {route.recommended ? "Recommended" : route.name}
          </Popup>
        </CircleMarker>
      ))}
      {end ? (
        <CircleMarker
          center={end}
          radius={6}
          pathOptions={{
            color: "#1c1915",
            weight: 2,
            fillColor: "#f4f0e8",
            fillOpacity: 1,
          }}
        >
          <Popup>
            Destination
            <br />
            ETA {formatEta(route.arrival)}
            <br />
            {route.recommended ? "Recommended" : route.name}
          </Popup>
        </CircleMarker>
      ) : null}
    </>
  );
}

function FitRoutes({ routes }) {
  const map = useMap();

  useEffect(() => {
    const points = [];
    for (const route of routes) {
      for (const [lon, lat] of route.line) {
        points.push([lat, lon]);
      }
    }
    if (points.length > 0) {
      map.fitBounds(points, { padding: [28, 28] });
    }
  }, [map, routes]);

  return null;
}

function formatEta(iso) {
  if (!iso) {
    return "unknown";
  }
  return `${iso.replace("T", " ").replace("+00:00", "")} UTC`;
}
