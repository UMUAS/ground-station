print('under development')

from dataclasses import dataclass, field

import time
import asyncio
import math
import json

from rich.live import Live
from rich.table import Table

from atc import GroundStation

@dataclass
class Transition:
    start_val: float = 0.0
    end_val: float = 0.0
    start_time: float = 0.0
    duration: float = 0.0
    active: bool = False

    def start(self, current, target, duration):
        self.start_val = current
        self.end_val = target
        self.start_time = time.time()
        self.duration = duration
        self.active = True

    def update(self):
        if not self.active or self.duration <= 0:
            self.active = False
            return self.end_val

        elapsed = time.time() - self.start_time
        progress = min(elapsed / self.duration, 1.0)

        value = self.start_val + progress*(self.end_val-self.start_val)

        if(progress >= 1.0):
            self.active = False

        return value

earth_R = 6371e3

@dataclass
class Aircraft:
    callsign: str
    lat: float
    lon: float
    alt: float
    heading: float
    speed: float
    time_now: float = time.time()

    speed_transition: Transition = field(default_factory=Transition)
    alt_transition: Transition = field(default_factory=Transition)
    heading_transition: Transition = field(default_factory=Transition)

    def __post_init__(self):
        aircrafts[self.callsign] = self

    def update(self):
        #for more info: https://www.movable-type.co.uk/scripts/latlong.html
        time_now = time.time()
        dist = self.speed*(time_now-self.time_now)
        ang_dist = dist/(earth_R+self.alt)
        heading_rad = math.radians(self.heading)

        lat2 = math.asin(math.sin(self.lat) * math.cos(ang_dist) + math.cos(self.lat) * math.sin(ang_dist) * math.cos(heading_rad))
        lon2 = self.lon + math.atan2(math.sin(heading_rad) * math.sin(ang_dist) * math.cos(self.lat), math.cos(ang_dist) - math.sin(self.lat) * math.sin(lat2))

        self.lat = lat2
        self.lon = lon2

        #update transitions
        if self.speed_transition.active:
            self.speed = self.speed_transition.update()

        if self.alt_transition.active:
            self.alt = self.alt_transition.update()

        if self.heading_transition.active:
            self.heading = self.heading_transition.update()

    def set_speed(self, new_speed, transition_time=0):
        self.speed_transition.start(self.speed, new_speed, transition_time)

        if transition_time <= 0: #not needed?
            self.speed = new_speed

    def set_alt(self, new_alt, transition_time=0):
        self.alt_transition.start(self.alt, new_alt, transition_time)

    def set_heading(self, new_heading, transition_time=0):
        self.heading_transition.start(self.heading, new_heading, transition_time)


aircrafts: dict[str, Aircraft] = dict()

def gen_table() -> Table:

    table = Table(title='Air Traffic')
    table.add_column('Callsign')
    table.add_column('Lat')
    table.add_column('Lon')
    table.add_column('Alt')
    table.add_column('Heading')
    table.add_column('Speed')

    for aircraft in aircrafts.values():
        table.add_row(
            aircraft.callsign,
            str(aircraft.lat),
            str(aircraft.lon),
            str(aircraft.alt),
            str(aircraft.heading),
            str(aircraft.speed)
        )

    return table

async def simulate_traffic():
    while True:
        for aircraft in aircrafts.values():
            aircraft.update()
        
        await asyncio.sleep(1)

async def add_traffic():
    f15 = Aircraft('F-15', GroundStation.gcs_lat, GroundStation.gcs_lon, GroundStation.gcs_alt, 0, 10)

    await asyncio.sleep(3)

    f35 = Aircraft('F-35', GroundStation.gcs_lat, GroundStation.gcs_lon, GroundStation.gcs_alt, 90, 10)

    await asyncio.sleep(3)

    f35.set_alt(300, 10)

async def main():
    current_table = gen_table()

    task1 = asyncio.create_task(add_traffic())
    task2 = asyncio.create_task(simulate_traffic())

    with Live(current_table, refresh_per_second=4) as live:
        while True:
            live.update(gen_table())
            await asyncio.sleep(1)  


    task1.cancel()
    task2.cancel()
    
if __name__ == '__main__':
    asyncio.run(main())