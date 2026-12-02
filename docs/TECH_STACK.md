# ATC Tech Stack

Tools and technology for the UMUAS Air Traffic Control (ATC) platform, with options compared by cost. See [ARCHITECTURE.md](ARCHITECTURE.md) for how the pieces fit together.

**Decision:** the client is a **web UI**, so team members can watch live traffic and simulations from their own phones or laptops.

**Bottom line:** the software is **$0**; every choice below is free and open source. The only required spend is a telemetry radio pair (about **$60–100**), plus a laptop the team already has.

> [!NOTE]
> Prices are rough 2026 street prices in USD. Check current pricing before buying.

## 1. Chosen stack

| Layer | Choice |
|---|---|
| Backend language | Python 3.12+ with `asyncio` |
| Own-drone telemetry | `pymavlink`, with `mavlink-router` to share the radio link with QGroundControl |
| Competition traffic feed | `websockets` or `httpx`, depending on the server's protocol |
| Messaging between processes | `pyzmq` (ZeroMQ) |
| Message schema | `msgspec` |
| Coordinates | `pyproj` |
| Prediction (V3) | `numpy` + `filterpy` |
| Flight recorder | JSON Lines files |
| Web gateway | FastAPI + `uvicorn`, WebSocket push |
| Web client | Vite + TypeScript, HTML Canvas radar, MapLibre GL JS for an optional map layer |
| Simulation | `traffic_sim.py` + ArduPilot SITL |
| Flight control (separate) | QGroundControl or Mission Planner |
| Testing and CI | `pytest`, `pytest-asyncio`, GitHub Actions |

Python dependencies are in [custom/atc/requirements.txt](../custom/atc/requirements.txt) and [custom/atc/requirements-dev.txt](../custom/atc/requirements-dev.txt). Front-end dependencies will go in a `package.json` once the web client is started.

## 2. Backend options

| Need | Chosen (free) | Alternatives | Notes |
|---|---|---|---|
| Language/runtime | **Python 3.12+ with `asyncio`** | — | Matches the existing code and team skills. |
| MAVLink (own drone) | **`pymavlink`** | `MAVSDK-Python` (free) | `pymavlink` gives low-level, low-latency access to raw messages. MAVSDK is higher-level but adds a background server process. |
| Sharing the radio link | **`mavlink-router`** | — | One radio feeds both QGroundControl and the ATC at once. System tool, not a pip package. |
| Messaging between processes | **`pyzmq`** | NATS or Redis (free, but each needs a server running) | ZeroMQ needs no broker, which makes it the lowest-latency option. |
| Competition server client | **`websockets`** or **`httpx`** | `aiohttp` | Pick once the server protocol is known. |
| Message schema/validation | **`msgspec`** | `pydantic` | `msgspec` is much faster for high-rate telemetry. |
| Coordinates | **`pyproj`** | — | Converts lat/lon/alt to local metres around the GCS. |
| Prediction (V3) | **`numpy` + `filterpy`** | — | Start with simple dead reckoning; add a Kalman filter later. |
| Flight recorder | **JSON Lines** or **SQLite** | InfluxDB or TimescaleDB (free self-hosted, ~$25+/month in the cloud) | A database server is overkill at competition scale. |
| Process supervision | **Python `multiprocessing`** or **`supervisord`** | `systemd` on Linux | — |
| Simulation | **ArduPilot SITL** + `traffic_sim.py` | Gazebo (free, heavier, 3D) | Fully simulated drone with no hardware. |

## 3. Client options

| Option | Cost | Pros | Cons |
|---|---|---|---|
| **Web UI** (chosen) | Free | Anyone on the field network watches from a phone or laptop with no install; easy map layers | Two languages (Python and TypeScript); browser adds a little latency |
| PySide6 desktop app | Free (LGPL license) | Lowest latency, all Python | One screen only, unless networking is added |
| Plugin for QGroundControl or Mission Planner | Free | Reuses a mature ground station | C++/Qt or C# plugin APIs are painful; tied to their release cycle |

Whichever UI the ATC uses, the pilot flies with **QGroundControl or Mission Planner** running alongside it. The ATC is for situational awareness, not flight control.

### Web client details

| Part | Choice | Why |
|---|---|---|
| Server | **FastAPI + `uvicorn`** | Async Python, built-in WebSocket support, serves the built front end as static files. |
| Build tool | **Vite + TypeScript** | Fast builds, and the output is plain static files the gateway can serve offline. |
| Radar drawing | **HTML Canvas 2D** | Smooth at 30–60 fps even on phones with dozens of tracks. |
| Panels (track table, alerts) | Plain TypeScript to start; add **React** if the panels grow complex | Avoids framework weight until it's needed. |
| Map layer (optional) | **MapLibre GL JS** with offline tiles | Free and open; works with no internet at the field. |
| Phone layout | Responsive CSS, radar full-screen with collapsible panels | Most viewers will be on phones. |

Requirements specific to the web UI:

- **Offline:** all JavaScript, CSS and map tiles are served from the laptop. No CDN links, because the field may have no internet.
- **Read-only viewers:** browsers only receive data. Any future control actions, such as simulator commands, sit behind a separate operator page.
- **Access token:** a simple shared token in the URL stops other people on a shared venue network from viewing the feed.
- **Auto-reconnect:** browsers reconnect on their own after Wi-Fi drops and pick up the latest snapshot.

### Map background options

| Option | Cost | Notes |
|---|---|---|
| No map, radar rings around the GCS only | Free | Enough for V1 and V2. |
| **Pre-downloaded OpenStreetMap tiles** (MBTiles) | Free | Works offline. OSM's public tile servers don't allow bulk downloading, so generate tiles with a tool like `tilemaker` or take them from an open extract. |
| MapTiler or Mapbox | Free tiers, then pay-as-you-go | Satellite imagery is nice but needs internet at the field. |
| Google Maps | Paid beyond its free credit | Not recommended: licensing restrictions and internet dependency. |

## 4. Hardware

| Item | Budget | Mid | High-end |
|---|---|---|---|
| Telemetry radio pair (915 MHz, legal in Canada) | Generic SiK clone, ~$30–60 | Holybro SiK V3, ~$60–100 | RFD900x, a few hundred dollars; much longer range and more reliable |
| Ground station laptop | Existing team laptop, $0 | — | Rugged or sunlight-readable laptop, $1,000+ |
| Field network for viewers | Laptop or phone hotspot, $0 | Travel router, ~$30–60 | Outdoor access point, ~$100+ |

A travel router is worth buying once more than a few people are watching. Phone hotspots limit the number of clients and drain batteries.

## 5. Development tools and hosting

| Need | Free | Paid |
|---|---|---|
| Source control and CI | GitHub with GitHub Actions (free for public repos; a free monthly allowance for private ones) | — |
| Testing | `pytest`, `pytest-asyncio` | — |
| Node.js for building the web client | Free | — |
| Hosting the simulator so members can watch from home | Laptop on the team's network, $0 | Small cloud server, ~$5–10/month |

## 6. Still to decide

1. **Competition server protocol:** decides between `websockets` and `httpx` for the traffic adapter.
2. **Remote viewing:** if members need to watch simulations from home rather than on the same network, budget for a small cloud server.
3. **Radio range:** if the competition field is large, consider the RFD900x over SiK radios.
