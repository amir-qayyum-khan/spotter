# Spotter walkthrough

This is a 5–10 minute demo script for the Loom recording. You can run locally (`http://127.0.0.1:5173/` with `ORS_API_KEY` set) or use the live Railway app:

**https://spotter-production-53ed56ee.up.railway.app/**

Before you record, confirm **Find routes** works (Chicago → Milwaukee is a good smoke test). If you see *The route service is unavailable*, set `ORS_API_KEY` or `OPENROUTESERVICE_API_KEY` on Railway and redeploy.

## 1. What the app does (about 1 minute)

Spotter is for a truck driver. The driver enters origin, destination, departure, and load. The app returns up to three routes, recommends one, and shows weather risk on a map.

Say that the **browser talks only to Django**. Django calls **Open-Meteo** for places and weather, and **OpenRouteService (HeiGIT)** for truck roads. The API key never ships to the client.

Mention **rate limiting**: Django caps how often one IP can hit `/trip/`, `/corridor/`, and `/geocode/` so the free routing quota is not exhausted. That is a deliberate trade-off for a public demo.

## 2. Pick the trip (about 1 minute)

1. Type `Chicago` in **Origin**. Show that Illinois and other regions are separate matches. Pick **Chicago, Illinois, United States**.
2. Type `Milwaukee` in **Destination**. Pick **Milwaukee, Wisconsin, United States** (or use Denver → Colorado Springs if you prefer mountains).
3. Set a departure (e.g. `2026-12-20T08:00`). Point out that the form sends the time as **UTC**.
4. Leave the load at `30000`, or raise it above `40000` if you want to talk about wind rules for heavy loads.
5. Click **Find routes**.

If the route service is unavailable, fix the Railway key or local `ORS_API_KEY` before continuing.

## 3. Read the recommendation (about 2 minutes)

Show the route list below the map.

- The first **finished** route is marked **Recommended**.
- Each route shows miles, travel time, and arrival ETA.
- Each stop lists risk level, causes, miles that stop owns, and ETA.

Explain scoring: wind, rain, and snow are banded separately; the highest band wins. Weather at a stop covers the road until the next stop. Checkpoints follow **10, then 15, then 25 miles**, repeating.

Explain ranking: drop any route with a **No Travel** stop, then prefer fewer Severe miles, fewer High miles, lower average risk, and shorter time.

## 4. Use the map (about 2 minutes)

Show the map.

- Each route is a polyline. The **recommended route is the thicker green line** drawn on top.
- Checkpoint circles are colored by risk. **Click a checkpoint** and read the popup: level, causes, ETA, and miles ahead.
- The destination marker shows route arrival and whether the line is recommended.

Scroll below the map and briefly point to **attributions**: OpenStreetMap tiles, Open-Meteo (CC BY 4.0), and openrouteservice / HeiGIT for routing.

If two cities share a name, say the **region on the place list** is what pins the correct coordinates.

## 5. Move the corridor slider (about 2 minutes)

After routes load, the colored **corridor band** appears around the lines.

- Hour **0** is the current UTC hour when Django fetched the corridor.
- Drag the slider forward. Colors change from **data already loaded**; the page does **not** call Django again.
- Corridor colors use the weather tables only. **Load still affects checkpoint scores** on the route list, not the corridor band.

## 6. Close (about 1 minute)

Repeat which route is recommended and why it won under the ranking rules.

Optional: raise load above `40000` lb and rerun the same trip; compare how wind bands change at stops.

Optional: mention that a long trip or heavy demo traffic might hit **rate limit** or OpenRouteService limits; waiting a minute or choosing a shorter trip avoids that.

## Test data

Use these three short trips. Each returned three finished routes on 20 Dec 2026 at 08:00 UTC with a 30,000 lb load. Pick the **United States** match when a name has several regions. Very long trips can hit ORS alternative-route limits or demo rate limits; stick to these for a smooth recording.

### 1. Chicago to Milwaukee

- **Origin:** Chicago, Illinois, United States
- **Destination:** Milwaukee, Wisconsin, United States
- **Departure:** `2026-12-20T08:00`
- **Load:** `30000`
- **Expect:** three finished routes, ~90 miles, ~2 hours. First route **Recommended**. Chicago may list Illinois, Jalisco, Mozambique, etc.

### 2. Denver to Colorado Springs

- **Origin:** Denver, Colorado, United States
- **Destination:** Colorado Springs, Colorado, United States
- **Departure:** `2026-12-20T08:00`
- **Load:** `30000`
- **Expect:** three finished routes, ~69 miles. First route **Recommended**.

### 3. Milwaukee to Madison

- **Origin:** Milwaukee, Wisconsin, United States
- **Destination:** Madison, Wisconsin, United States
- **Departure:** `2026-12-20T08:00`
- **Load:** `30000`
- **Expect:** three finished routes, ~83 miles. First route **Recommended**.

## Timing

| Section | Time |
|---|---|
| What the app does | 1 min |
| Pick the trip | 1 min |
| Recommendation | 2 min |
| Map + attributions | 2 min |
| Corridor slider | 2 min |
| Close | 1 min |

## After recording

1. Paste the Loom URL into **README.md** under *Walkthrough video (Loom)*.
2. Submit the assessment with the README link and the live Railway URL.