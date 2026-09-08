# Air Traffic Control program

Primarily made for the AEAC 2027 competition.

> [!NOTE]
> Under development...

## Features (to do)

- [ ] Version 1:
  - [ ] Backend: Continuously listen to the webserver about live traffic info.
  - [ ] UI: Display all traffic, based on live traffic info from backend, relative to ground station (located at center of screen).
  - [ ] Simulation: Act as the official webserver that provides the live traffic info.
  - [ ] Simulation: 
- [ ] Version 2:
  - [ ] UI: Show circles indicating various radius from ground station (e.g. 10m, 20m, 30m, etc)
  - [ ] UI: Pan and zoom.
- [ ] Version 3:
  - [ ] UI: Display traffic trajectories as lines (or even curves), showing estimated positions of traffic, based on live traffic info that has been tracked over time.
  - [ ] UI (extra): Click to measure distances between 2 points

## Launching program

You will need to run `python atc.py`

The default lat/lon/alt of the ground control station is located at `49.8084898 -97.1339488 233.12` (Engineering atrium btw).

## Simulating air traffic

The simulation scripts acts as the webserver that provides the live traffic info.

You will need to run `python traffic_sim.py` and then type some commands to populate the simulated air traffic with aircraft.

### Simulation Commands

> [!NOTE]
> Not added yet

`{} = required, [] = optional`

`help`
Shows commands with descriptions.

`add {callsign} {lat} {lon} {alt} {heading} {speed}`
Adds aircraft with callsign with initial position (lat/lon), heading (deg) and speed (m/s).

- `{lat}` and `{lon}` use
- `{heading}` values: 0=north 90=east 180=south 270=west (clockwise).

`populate {quantity} {lat} {lon} {radius} [minalt=10] [maxalt=100] [minspeed=1] [maxspeed=5]`
Populate circular region, of specified radius (m) centered at lat/lon, with aircrafts based on specified quantity. Randomly assigns altitudes (m), headings, and speeds (m/s) within ranges.

`speed {callsign} {new speed} [t=0]`
Change speed (in m/s) of aircraft.

- `[t]` is transition time in seconds.

`alt {callsign} {new alt} [t=0]`
Change altitude (in m) of aircraft.

- `[t]` is transition time in seconds.

`head {callsign} {new heading} [t=0]`
Change heading of aircraft.

- `{heading}`: 0=north 90=east 180=south 270=west (clockwise).
- `[t]` is transition time in seconds.

`setpos {callsign} {lat} {lon} {alt} [heading]`
Instantly change position of aircraft. Optionally can specify direction as well.

`remove {callsign}`
Removes the specified aircraft from the simulation.
