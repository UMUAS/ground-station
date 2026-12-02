# ATC System Architecture

Architecture for the UMUAS Air Traffic Control (ATC) platform, built for the AEAC 2027 competition. The platform combines:

- **Live telemetry from our own drone** (assumed MAVLink, from an ArduPilot or PX4 flight controller).
- **Live traffic data from the competition web server** about other drones in the area.

Both feeds are shown relative to the ground control station (GCS), whose default location is the U of M Engineering atrium (`49.8084898, -97.1339488, 233.12 m`).

Design goals: **low latency**, **high reliability**, and **scalability** to more data sources.

> [!NOTE]
> Open assumptions:
> - Our drone's flight controller speaks MAVLink. Confirm this.
> - The competition server's protocol (REST polling, WebSocket, or something else) and update rate are still unknown. That feed sits behind its own adapter, so only the adapter changes once the format is known.

## 1. System overview

```mermaid
flowchart LR
  subgraph SRC["Live data sources"]
    UAV["Our drone<br/>flight controller"]
    WEB["Competition traffic<br/>web server"]
  end

  subgraph SIM["Simulation (dev/test only)"]
    TSIM["traffic_sim.py<br/>mock web server, same API"]
    SITL["ArduPilot/PX4 SITL<br/>mock telemetry"]
  end

  subgraph ING["Ingestion: one process per source"]
    MAV["Telemetry adapter<br/>MAVLink over UDP"]
    TRF["Traffic adapter<br/>WebSocket or HTTP poll"]
  end

  subgraph CORE["ATC core process"]
    NORM["Normalizer<br/>validate, timestamp,<br/>lat/lon/alt to local ENU (pyproj)"]
    TS["Track store<br/>latest state per callsign"]
    PRED["Predictor<br/>dead reckoning / trajectories (V3)"]
    CD["Conflict detector<br/>separation alerts"]
    HM["Health monitor<br/>heartbeats, staleness"]
  end

  subgraph GW["Web gateway process"]
    API["FastAPI + uvicorn<br/>serves the web app,<br/>WebSocket fan-out"]
  end

  subgraph CLIENTS["Browsers: phones and laptops on the field network"]
    RAD["Radar view<br/>GCS centred, range rings,<br/>pan/zoom, measure tool"]
    TBL["Track table + alerts<br/>link status"]
  end

  REC[("Flight recorder<br/>append-only log")]
  SUP["Supervisor<br/>starts and restarts processes"]

  UAV -- "radio / UDP" --> MAV
  SITL -. "UDP" .-> MAV
  WEB -- "WebSocket / HTTP" --> TRF
  TSIM -. "WebSocket / HTTP" .-> TRF

  MAV -- "ZeroMQ PUB<br/>TrackUpdate" --> NORM
  TRF -- "ZeroMQ PUB<br/>TrackUpdate" --> NORM
  MAV -- "heartbeat" --> HM
  TRF -- "heartbeat" --> HM

  NORM --> TS
  TS --> PRED
  TS --> CD
  PRED --> CD

  TS -- "ZeroMQ PUB<br/>snapshot @ 30 Hz" --> API
  CD -- "alerts" --> API
  HM -- "link status" --> API
  API -- "WebSocket JSON" --> RAD
  API -- "WebSocket JSON" --> TBL

  NORM --> REC
  REC -. "replay mode" .-> NORM

  SUP -. "monitors" .-> ING
  SUP -. "monitors" .-> CORE
  SUP -. "monitors" .-> GW
```

### Components

| Component | Responsibility |
|---|---|
| **Telemetry adapter** | Reads MAVLink from our drone over the radio/UDP link (or SITL in development) and publishes `TrackUpdate` messages plus a heartbeat. |
| **Traffic adapter** | Connects to the competition server (or `traffic_sim.py`), parses its format and publishes `TrackUpdate` messages plus a heartbeat. The only component that knows the server's protocol. |
| **Normalizer** | Validates messages, stamps the local receive time and converts WGS84 lat/lon/alt into local East-North-Up metres around the GCS using `pyproj`. |
| **Track store** | Keeps the newest state for each callsign. This is the single source of truth for what is in the air. |
| **Predictor** | Projects tracks forward from heading and speed. Fills gaps while a source is stale and draws trajectories (roadmap Version 3). |
| **Conflict detector** | Checks separation between tracks, especially between our drone and others, and raises alerts. |
| **Health monitor** | Tracks heartbeats and data age for each source and drives the health states in section 3. |
| **Web gateway** | FastAPI server on the ground station laptop. Serves the web app, takes the latest snapshot, alerts and link status from the core, and pushes them to every connected browser over WebSocket. Read-only for viewers. |
| **Web client** | Runs in any phone or laptop browser on the field network. Radar view centred on the GCS with range rings, pan/zoom and a measure tool (roadmap Versions 1 to 3), plus a track table, alerts and link status. |
| **Flight recorder** | Logs every normalized message to an append-only file. Replay mode feeds a log back through the core for debugging and repeatable tests. |
| **Supervisor** | Starts every process, watches them and restarts any that crash. |

## 2. Hot path and latency budget

```mermaid
sequenceDiagram
  autonumber
  participant D as Drone / Web server
  participant A as Adapter
  participant C as ATC core
  participant G as Web gateway
  participant B as Browser

  D->>A: MAVLink GLOBAL_POSITION_INT (10 Hz) / traffic push
  Note over A: decode + stamp t_received<br/>< 1 ms
  A->>C: TrackUpdate over ZeroMQ (IPC)
  Note over C: normalize to ENU, upsert track,<br/>predict, check separation<br/>< 2 ms
  C-->>G: latest snapshot (conflated, newest wins)
  G-->>B: WebSocket JSON frame
  Note over G,B: field Wi-Fi: ~5-30 ms
  Note over B: requestAnimationFrame render,<br/>draws whatever is newest
  Note over D,B: Target: sensor to pixel < 100 ms,<br/>excluding radio link time
```

## 3. Source health

```mermaid
stateDiagram-v2
  [*] --> Connecting
  Connecting --> Live: first valid message
  Live --> Stale: no data for 2 s
  Stale --> Live: data resumes
  Stale --> Lost: no data for 10 s
  Lost --> Connecting: reconnect with exponential backoff
  Live --> Connecting: socket error
  note right of Stale: tracks drawn greyed out,<br/>position extrapolated
  note right of Lost: tracks removed,<br/>operator alarm raised
```

The 2 s and 10 s thresholds are starting values. Tune them once the real update rates are known.

## 4. Shared message schema

Every adapter publishes the same message, so the core never needs to know where data came from:

```python
@dataclass
class TrackUpdate:
    source: str          # "own_mavlink" | "comp_server" | "sim"
    callsign: str
    lat: float           # WGS84, degrees
    lon: float           # WGS84, degrees
    alt_m: float         # metres
    heading_deg: float   # 0 = north, clockwise
    speed_mps: float
    t_source: float      # timestamp from the sender
    t_received: float    # local monotonic clock, used for staleness
    is_own: bool = False # True for our drone
```

## 5. How the design meets the goals

| Goal | How it's met |
|---|---|
| **Low latency** | MAVLink arrives over UDP with no extra hops. ZeroMQ over IPC adds microseconds and needs no broker. Each source keeps only its newest value (ZeroMQ's `CONFLATE` option), so old data never queues up. The gateway sends each browser only the newest snapshot, so a slow phone skips frames instead of falling behind. Browsers draw on their own animation loop, so a burst of incoming data can't freeze the display. |
| **High reliability** | Each source runs in its own process, so a parser crash in the web server adapter can't take down our drone's telemetry or the gateway. The supervisor restarts crashed processes, adapters reconnect with backoff, and the health states show stale or lost data. Browsers reconnect automatically, and one viewer dropping off doesn't affect the others. The web app is served from the laptop with no internet or CDN needed. The recorder keeps every flight for replay. |
| **Scalability** | A new data source (ADS-B, a second drone, another feed) is one more adapter publishing `TrackUpdate`. The track store is a dict keyed by callsign. Tens of drones cost nothing; past a few hundred, add a spatial index to the conflict detector. |
| **Testability** | `traffic_sim.py` serves the same API as the competition server and SITL stands in for the drone, so everything can be tested with no hardware. Replay mode turns recorded flights into repeatable tests. |

### A note on scale

At competition size (one drone plus roughly 5 to 20 others), a single `asyncio` process would be fast enough. The multi-process split exists mainly for **fault isolation**, not raw speed. For v1, the components can run as tasks in one process as long as they communicate only through `TrackUpdate`. They can be split into separate processes later without rewriting anything.

## 6. Mapping to the README roadmap

| Roadmap item | Component |
|---|---|
| V1: Backend listens to the web server | Traffic adapter, Normalizer, Track store |
| V1: UI shows traffic relative to the GCS | Web gateway, Radar view |
| V1: Simulation acts as the official web server | `traffic_sim.py` (mock server, same API) |
| V2: Range rings, pan and zoom | Radar view |
| V3: Trajectories and estimated positions | Predictor, Radar view |
| V3: Click to measure distance | Radar view (measure tool) |
| New: live telemetry from our drone | Telemetry adapter (MAVLink) |
