#
# Air Traffic Control program - written for AEAC 2027 competition - UMUAS
#
# Features (to do):
# - [ ] Version 1:
#   - [ ] Backend: Continuously listen from web server about live traffic info.
#   - [ ] UI: Display all traffic, based on live traffic info from backend, relative to ground station (located at center of screen).
# - [ ] Version 2:
#   - [ ] UI: Show circles indicating various radius from ground station (e.g. 10m, 20m, 30m, etc)
#   - [ ] UI: Pan and zoom.
# - [ ] Version 3:
#   - [ ] UI: Distance measurements between 2 points
#   - [ ] UI: 

import sys
import argparse
import socket

from PySide6.QtWidgets import QApplication

class Backend():

    def __inif__(self, args):
        self.args = args

    def start(self):
        self.running = True
        ...

    def end(self):
        self.running = False
        ...

class GroundStation:
    gcs_lat = 49.8084898  
    gcs_lon = -97.1339488
    gcs_alt = 234

if __name__ == "__main__":
    print('Under construction!')
    ...