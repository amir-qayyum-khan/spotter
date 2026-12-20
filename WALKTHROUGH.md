# Spotter walkthrough

This is a 5–10 minute demo script. Run Django and the React page first, with `ORS_API_KEY` set. Open `http://127.0.0.1:5173/`.

## 1. What the app does (about 1 minute)

Spotter is for a truck driver. The driver enters origin, destination, departure, and load. The app returns up to three routes, recommends one, and shows weather risk on a map.

Say that the browser talks only to Django. Django calls Open-Meteo for places and weather, and OpenRouteService for truck roads.

## 2. Pick the trip (about 1 minute)

1. Type `Chicago` in Origin. Show that Illinois and other regions are separate matches. Pick Chicago, Illinois.
2. Type `Denver` in Destination. Pick Denver, Colorado.
3. Set a departure. Point out that the form sends the time as UTC.
4. Leave the load at `30000`, or raise it above `40000` if you want to talk about the wind rules.
5. Click **Find routes**.

If the route service is unavailable, the key is missing or OpenRouteService failed. Stop and fix that before continuing.

## 3. Read the recommendation (about 2 minutes)

Show the route list.

- The first finished route is marked Recommended.
- Each route shows miles, travel time, and arrival ETA.
- Each stop shows the risk level, the causes, the miles that stop owns, and the ETA.

Say how a stop is scored: wind, rain, and snow are banded separately, and the highest band wins. Weather at a stop covers the road until the next stop. Checkpoints follow 10, then 15, then 25 miles, repeating.

Say how routes are ranked: drop any route with a No Travel stop, then prefer fewer Severe miles, fewer High miles, lower average risk, and shorter time.

## 4. Use the map (about 2 minutes)

Show the map.

- Each route is a line. The recommended route is the thicker green line.
- Checkpoint circles are colored by risk. Click one and read the level, causes, ETA, and miles ahead.
- The destination mark shows the route arrival.

If two Springfields or two Denvers came up earlier, mention that the region on the place list is what keeps the coordinates right.

## 5. Move the corridor slider (about 2 minutes)

Show the colored band around the routes.

- Hour 0 is the current UTC hour.
- Drag the slider forward. The band recolors from the hours already fetched. The page does not call Django again.
- Say that corridor colors use the weather tables only. The load still changes the stop scores on the routes.

## 6. Close (about 1 minute)

Repeat the recommendation and why it won. Mention that a trip with no drivable route shows that nothing is recommended.

Optional: raise the load above 40,000 lb and run the same trip again, then compare the stop levels.

## Test data

Use these three short trips. Each one returned three finished routes on 20 Dec 2026 at 08:00 UTC with a 30,000 lb load. Pick the United States match when a name has several regions. A longer trip, such as Chicago to Indianapolis, can fail with **The route service is unavailable** when OpenRouteService rate-limits the search.

### 1. Chicago to Milwaukee

- **Origin:** Chicago, Illinois, United States
- **Destination:** Milwaukee, Wisconsin, United States
- **Departure:** `2026-12-20T08:00`
- **Load:** `30000`
- **What you should see:** three finished routes, about 90 miles and just under 2 hours. The first is **Recommended**. Chicago also shows several place matches, including Illinois, Jalisco, and Mozambique.

### 2. Denver to Colorado Springs

- **Origin:** Denver, Colorado, United States
- **Destination:** Colorado Springs, Colorado, United States
- **Departure:** `2026-12-20T08:00`
- **Load:** `30000`
- **What you should see:** three finished routes, about 69 miles. The first is **Recommended**. Denver also shows several regions, including Colorado, Pennsylvania, and North Carolina.

### 3. Milwaukee to Madison

- **Origin:** Milwaukee, Wisconsin, United States
- **Destination:** Madison, Wisconsin, United States
- **Departure:** `2026-12-20T08:00`
- **Load:** `30000`
- **What you should see:** three finished routes, about 83 miles. The first is **Recommended**. Milwaukee also shows Wisconsin, North Carolina, and Pennsylvania. Madison also shows Wisconsin, Indiana, and South Dakota.

## Timing

| Section | Time |
|---|---|
| What the app does | 1 min |
| Pick the trip | 1 min |
| Recommendation | 2 min |
| Map | 2 min |
| Corridor slider | 2 min |
| Close | 1 min |
