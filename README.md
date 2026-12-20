# Spotter

Spotter helps a truck driver pick a safer route. Enter an origin, a destination, a departure time, and the load in pounds. The app builds up to three truck routes, scores weather along each road, recommends one route, and draws the trip on a map with a 48-hour corridor slider.

## Live demo

- **Deployed app:** https://spotter-production-53ed56ee.up.railway.app/
- **Walkthrough video (Loom):** _paste your Loom link here before submission_

A spoken demo script is in [WALKTHROUGH.md](WALKTHROUGH.md).

## What you need

- Python 3.12 or newer
- Node.js 20 or newer
- An OpenRouteService API key

Place search and weather use Open-Meteo. Those calls need no key. Truck roads use OpenRouteService (HeiGIT). The key stays in Django's environment. The browser never sees it.

On the host, set `ORS_API_KEY` or `OPENROUTESERVICE_API_KEY`. Railway logs will show a clear message if the key is missing.

## Run it

From the repo root:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
export ORS_API_KEY=your_key_here
cd backend
python manage.py runserver 127.0.0.1:8001
```

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173/`.

The page talks to Vite. Vite forwards `/api` to Django on port 8001 and strips the prefix, so Django keeps `/geocode/`, `/trip/`, and `/corridor/`.

If the routing key is missing, Find routes shows that the route service is unavailable. Place search still works.

On a disk that cannot create npm command links:

```bash
npm install --no-bin-links
npm run dev
```

## Production notes

- Set `DJANGO_SECRET_KEY` and `DJANGO_DEBUG=0` on the host. Railway must not use the checked-in dev secret.
- Django applies light per-IP rate limits on `/trip/`, `/corridor/`, and `/geocode/` to protect the OpenRouteService free quota. Excess traffic gets HTTP 429 with `{"error": "rate limit exceeded"}`.
- Upstream routing failures are logged on the server (status and trimmed message, no API key). Clients still see `{"error": "route service unavailable"}`.

## How a trip is scored

1. The page looks up each place and stores the chosen latitude and longitude.
2. Django asks OpenRouteService for truck roads that can carry the load.
3. At each checkpoint the search asks for up to three roads toward the destination, cuts each road at the next gap, and scores the weather at the start of that leg.
4. Checkpoints follow a repeating cycle: 10 miles, then 15, then 25. That lands stops on mile 0, 10, 25, 50, 60, and so on. The destination is the last stop and owns 0 road miles.
5. Weather at a stop owns the road ahead until the next stop. The forecast hour is the truck's arrival time at that stop, floored to the UTC clock hour.
6. Wind, rain, and snow are banded on their own. The highest band wins. A tie lists every cause.
7. Load can raise wind only:
   - 55 mph or more is No Travel for any load
   - 45–54 mph and a load over 30,000 lb is No Travel
   - 35–44 mph and a load over 40,000 lb is Severe
   - Exactly 30,000 lb or 40,000 lb does not raise the band
8. A route with any No Travel stop is dropped. No Travel miles are not counted as Severe.
9. Remaining routes sort by fewest Severe miles, fewest High miles, lowest mile-weighted average risk, then shortest travel time.
10. The search keeps the best three routes after each hop. A finished route keeps its seat. The first finished route is the recommendation. If every route is dropped, nothing is recommended.

Departure times from the form have no timezone. Django treats them as UTC.

## Map and corridor

The map draws every returned route, the checkpoints, risk levels, and ETAs. The recommended route is the thicker green line. Checkpoint popups show level, causes, ETA, and miles ahead.

After the routes arrive, the page asks Django once for corridor weather. Django samples points along each route and 20 miles to either side, then scores the next 48 hours from the current UTC hour. Those colors use the weather tables only. The load does not change them. The slider only picks which stored hour to draw.

Map and data attributions appear under the map: OpenStreetMap, Open-Meteo (CC BY 4.0), and openrouteservice / HeiGIT.

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/health/` | Server check |
| GET | `/geocode/?q=` | Place matches |
| POST | `/trip/` | Route search |
| POST | `/corridor/` | 48-hour corridor bands |

Public proxy endpoints may return HTTP 429 when per-IP rate limits are exceeded.