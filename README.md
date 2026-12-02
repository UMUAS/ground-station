# UMUAS Ground Station

Ground station software for UMUAS, built for the AEAC 2027 competition. The current project is an **Air Traffic Control (ATC) platform** that shows our drone and the other drones around it, live, relative to the ground control station (GCS).

> [!NOTE]
> Early development. The architecture and tech stack are defined, but the ATC application has not been built yet. See [Stage completed](#stage-completed).

## Description

The platform will combine two live feeds:

- **Our drone's telemetry**, received over the radio link (assumed to be MAVLink).
- **Traffic data from the competition web server**, covering other drones in the area.

Team members will watch a radar-style view, centred on the GCS, from a phone or laptop browser on the field network. A simulator will stand in for the competition server during development.

Features are planned in three versions:

| Version | Features |
|---|---|
| **V1** | Receive live traffic, display it relative to the GCS, and simulate the competition server |
| **V2** | Range rings, pan and zoom |
| **V3** | Traffic trajectories with estimated positions, and distance measurement between two points |

Our drone's live telemetry is also in scope but has not been assigned to a version. The detailed feature list and planned simulator commands are in the [ATC README](custom/atc/README.md).

## Architecture

This is the planned design. Dotted lines are simulated sources used for development.

```mermaid
flowchart LR
  UAV["Our drone"] -- "MAVLink" --> MAV["Telemetry adapter"]
  WEB["Competition<br/>web server"] -- "WebSocket / HTTP" --> TRF["Traffic adapter"]
  SITL["ArduPilot/PX4 SITL"] -.-> MAV
  SIM["traffic_sim.py"] -.-> TRF

  MAV -- "ZeroMQ" --> CORE["ATC core<br/>track store, prediction,<br/>conflict detection, health"]
  TRF -- "ZeroMQ" --> CORE
  CORE --> REC[("Flight recorder")]
  CORE -- "ZeroMQ" --> GW["Web gateway<br/>FastAPI"]
  GW -- "WebSocket" --> WEBUI["Phone and laptop<br/>browsers"]
```

- **Adapters** convert each source into one shared `TrackUpdate` message.
- **ATC core** keeps the latest state of every aircraft, predicts movement, checks separation and monitors the health of each feed.
- **Flight recorder** logs traffic for replay and testing.
- **Web gateway** pushes live data to read-only browser clients, without needing internet at the field.

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the full design.

## Tools required

| Area | Tools |
|---|---|
| Backend | Python 3.12+ (`asyncio`), `pymavlink`, `mavlink-router`, `pyzmq`, `msgspec`, `pyproj` |
| Competition feed | `websockets` or `httpx`, depending on the server's protocol |
| Prediction (V3) | `numpy`, `filterpy` |
| Web gateway | FastAPI, `uvicorn` |
| Web client | Node.js, Vite, TypeScript, HTML Canvas, MapLibre GL JS (optional map) |
| Simulation | `traffic_sim.py` with `rich`, ArduPilot SITL |
| Flight control | QGroundControl or Mission Planner, run alongside the ATC |
| Testing and CI | `pytest`, `pytest-asyncio`, GitHub Actions |
| Hardware | Ground station laptop, 915 MHz telemetry radio pair, optional travel router for viewers |

All the chosen software is free. See [docs/TECH_STACK.md](docs/TECH_STACK.md) for alternatives and costs.

Install Python 3.12, then install the dependencies and run the current simulator prototype:

```bash
cd custom/atc
python3.12 -m venv .venv         # Windows: py -3.12 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python traffic_sim.py            # Ctrl+C to stop
```

## Stage completed

Last updated: 2026-12-02

| Stage | Status |
|---|---|
| Architecture design | Done |
| Tools and technology selection | Done; some choices depend on the open decisions below |
| Traffic simulator | In progress: terminal prototype with a fixed two-aircraft scenario |
| Telemetry and traffic adapters | Not started |
| ATC core | Not started; `atc.py` is a placeholder |
| Web gateway and web client | Not started |
| Automated tests and CI | Not started |

**Known simulator issues**
- No Code has been Completed yet.

**Open decisions**

- The competition server's protocol and update rate.
- Whether our flight controller uses MAVLink.
- Whether members need to watch from outside the field network.
- The radio range needed at the competition field.

## License

[MIT](LICENSE)
