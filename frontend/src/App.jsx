import { useState } from "react";
import { API_BASE } from "./api.js";
import { PlaceField } from "./PlaceField.jsx";
import { TripMap } from "./TripMap.jsx";

/**
 * Collect the trip and show the routes Django returns.
 *
 * After a successful search, the map draws the routes, stops, and ETAs.
 * The corridor is fetched once. The slider only picks which stored hour
 * to color.
 */
export function App() {
  const [origin, setOrigin] = useState(null);
  const [destination, setDestination] = useState(null);
  const [departure, setDeparture] = useState("");
  const [load, setLoad] = useState("30000");
  const [routes, setRoutes] = useState(null);
  const [corridor, setCorridor] = useState(null);
  const [hour, setHour] = useState(0);
  const [message, setMessage] = useState("");
  const [heatMessage, setHeatMessage] = useState("");
  const [pending, setPending] = useState(false);

  const loadLb = Number(load);
  const ready =
    origin &&
    destination &&
    departure &&
    Number.isFinite(loadLb) &&
    loadLb >= 0 &&
    !pending;

  async function onSubmit(event) {
    event.preventDefault();
    setPending(true);
    setMessage("");
    setHeatMessage("");
    setRoutes(null);
    setCorridor(null);
    setHour(0);
    try {
      const response = await fetch(`${API_BASE}/trip/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          origin_lon: origin.longitude,
          origin_lat: origin.latitude,
          destination_lon: destination.longitude,
          destination_lat: destination.latitude,
          departure,
          load_lb: loadLb,
        }),
      });
      const body = await response.json();
      if (response.status === 429) {
        setMessage("Too many route searches. Wait a minute and try again.");
        return;
      }
      if (response.status === 502) {
        setMessage("The route service is unavailable.");
        return;
      }
      if (!response.ok) {
        setMessage("Check the places, departure, and load.");
        return;
      }
      const nextRoutes = body.routes ?? [];
      setRoutes(nextRoutes);
      if (nextRoutes.length > 0) {
        await loadCorridor(nextRoutes);
      }
    } catch {
      setMessage("The route service is unavailable.");
    } finally {
      setPending(false);
    }
  }

  async function loadCorridor(nextRoutes) {
    try {
      const response = await fetch(`${API_BASE}/corridor/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          lines: nextRoutes.map((route) => route.line),
        }),
      });
      if (response.status === 429) {
        setHeatMessage("Too many corridor requests. Wait a minute and try again.");
        return;
      }
      if (!response.ok) {
        setHeatMessage("Corridor weather is unavailable.");
        return;
      }
      setCorridor(await response.json());
    } catch {
      setHeatMessage("Corridor weather is unavailable.");
    }
  }

  return (
    <main>
      <header>
        <h1>Spotter</h1>
        <p>
          Pick two places, a departure, and the load. The map shows the routes, checkpoints, and
          corridor weather.
        </p>
      </header>
      <form onSubmit={onSubmit}>
        <PlaceField label="Origin" selected={origin} onSelect={setOrigin} />
        <PlaceField label="Destination" selected={destination} onSelect={setDestination} />
        <label className="field">
          <span>Departure</span>
          <input
            type="datetime-local"
            value={departure}
            onChange={(event) => setDeparture(event.target.value)}
            required
          />
          <p className="hint">Sent as UTC.</p>
        </label>
        <label className="field">
          <span>Load, pounds</span>
          <input
            type="number"
            min="0"
            step="1"
            value={load}
            onChange={(event) => setLoad(event.target.value)}
            required
          />
        </label>
        <button type="submit" disabled={!ready}>
          {pending ? "Searching…" : "Find routes"}
        </button>
      </form>
      {message ? <p className="banner">{message}</p> : null}
      {heatMessage ? <p className="banner">{heatMessage}</p> : null}
      {routes && routes.length > 0 ? (
        <TripMap routes={routes} corridor={corridor} hour={hour} />
      ) : null}
      {corridor ? (
        <label className="slider">
          <span>
            Corridor hour {hour} · {formatEta(corridor.hours[hour])}
          </span>
          <input
            type="range"
            min="0"
            max={Math.max(corridor.hours.length - 1, 0)}
            value={hour}
            onChange={(event) => setHour(Number(event.target.value))}
          />
        </label>
      ) : null}
      {routes ? <RouteList routes={routes} /> : null}
    </main>
  );
}

function RouteList({ routes }) {
  if (routes.length === 0) {
    return <p className="banner">Nothing is recommended.</p>;
  }
  return (
    <ol className="routes">
      {routes.map((route) => (
        <li key={route.name} className={route.recommended ? "recommended" : ""}>
          <h2>{route.recommended ? "Recommended" : route.name}</h2>
          <p>
            {route.finished ? "Finished" : "Not finished"} · {formatMiles(route.miles)} ·{" "}
            {formatDuration(route.travel_seconds)}
            {route.arrival ? ` · ETA ${formatEta(route.arrival)}` : ""}
          </p>
          <ul>
            {route.stops.map((stop, index) => (
              <li key={`${route.name}-${index}`}>
                {stop.level}
                {stop.causes.length ? ` · ${stop.causes.join(", ")}` : ""} ·{" "}
                {formatMiles(stop.miles_owned)}
                {stop.eta ? ` · ETA ${formatEta(stop.eta)}` : ""}
              </li>
            ))}
          </ul>
        </li>
      ))}
    </ol>
  );
}

function formatMiles(miles) {
  return `${Math.round(miles)} mi`;
}

function formatEta(iso) {
  return `${iso.replace("T", " ").replace("+00:00", "")} UTC`;
}

function formatDuration(seconds) {
  const minutes = Math.round(seconds / 60);
  const hours = Math.floor(minutes / 60);
  const rest = minutes % 60;
  if (hours === 0) {
    return `${rest} min`;
  }
  return `${hours} h ${rest} min`;
}
