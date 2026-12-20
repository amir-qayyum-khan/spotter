import { useEffect, useState } from "react";
import { API_BASE } from "./api.js";

/**
 * A place name field backed by GET /api/geocode/.
 *
 * The parent owns the chosen match. Typing again clears that choice.
 * A query shorter than two letters does not call Django.
 */
export function PlaceField({ label, selected, onSelect }) {
  const [text, setText] = useState(selected ? placeLabel(selected) : "");
  const [matches, setMatches] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    if (selected && text === placeLabel(selected)) {
      return undefined;
    }
    if (text.trim().length < 2) {
      setMatches([]);
      return undefined;
    }

    let cancelled = false;
    const timer = setTimeout(() => {
      const query = new URLSearchParams({ q: text.trim() });
      fetch(`${API_BASE}/geocode/?${query}`)
        .then(async (response) => {
          if (response.status === 429) {
            throw new Error("Place search rate limit exceeded");
          }
          if (!response.ok) {
            throw new Error("Place search is unavailable");
          }
          return response.json();
        })
        .then((body) => {
          if (cancelled) {
            return;
          }
          setMatches(body.results ?? []);
          setError("");
        })
        .catch((reason) => {
          if (cancelled) {
            return;
          }
          setMatches([]);
          const message =
            reason instanceof Error && reason.message.includes("rate limit")
              ? "Too many place searches. Wait a minute."
              : "Place search is unavailable";
          setError(message);
        });
    }, 300);

    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [text, selected]);

  function choose(place) {
    setText(placeLabel(place));
    setMatches([]);
    onSelect(place);
  }

  return (
    <label className="field">
      <span>{label}</span>
      <input
        value={text}
        onChange={(event) => {
          setText(event.target.value);
          onSelect(null);
        }}
        placeholder="City or place"
        autoComplete="off"
      />
      {error ? <p className="hint error">{error}</p> : null}
      {matches.length > 0 ? (
        <ul className="matches">
          {matches.map((place) => (
            <li key={`${place.name}-${place.latitude}-${place.longitude}`}>
              <button type="button" onClick={() => choose(place)}>
                <strong>{place.name}</strong>
                <span>{place.region}</span>
              </button>
            </li>
          ))}
        </ul>
      ) : null}
    </label>
  );
}

function placeLabel(place) {
  return place.region ? `${place.name}, ${place.region}` : place.name;
}
