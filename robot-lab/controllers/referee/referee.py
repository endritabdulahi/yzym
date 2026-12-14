# Copyright 1996-2023 Cyberbotics Ltd.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Referee supervisor controller for the Robot Wrestling Tournament."""

import math
import os
import time
from controller import Supervisor


def decide_match(scores, ko_ms):
    knocked_out = [i for i,count in enumerate(ko_ms) if count > 10000]
    if len(knocked_out) == 1:
        winner, reason = 1-knocked_out[0], "knockout"
    elif scores[0] != scores[1]:
        winner, reason = int(scores[1] > scores[0]), "points"
    else:
        winner, reason = None, "draw"
    return winner, reason


class Referee (Supervisor):
    def init(self):
        self.robot = [0] * 2
        self.robot[0] = self.getFromDef('WRESTLER_RED').getFromProtoDef('HEAD_SLOT')
        self.robot[1] = self.getFromDef('WRESTLER_BLUE').getFromProtoDef('HEAD_SLOT')
        self.bodies = [self.getFromDef("WRESTLER_"+color) for color in ("RED","BLUE")]
        self.frames = [body.getField("customData") for body in self.bodies]
        self.restarts = [0,0]
        self.edge_breaks = 0
        self.down_ms = [0,0]
        self.assists = [0,0]
        for body in self.bodies:
            body.saveState("demo-standing")
        self.falls = [0,0]
        self.was_down = [False,False]
        self.scores = [0, 0]
        self.active_punch = [None, None]
        self.events = self.getDevice("punch events")
        self.gloves = [[body.getFromProtoDef(side+"_GLOVE") for side in ("LEFT", "RIGHT")]
                       for body in self.bodies]
        self.touching = [[False, False], [False, False]]
        self.ko_count = [0] * 2

    def assist_fallen(self, i, head, dt):
        # Allow a full physical get-up before restoring the local demo pose.
        if head[2] >= 0.39 or max(abs(head[0]), abs(head[1])) >= 1:
            self.down_ms[i] = 0
            return
        self.down_ms[i] += dt
        if self.down_ms[i] < 6800:
            return
        other = self.bodies[1-i].getPosition()
        # Restore a fallen robot facing the opponent, at a clear distance inside the ring.
        spots = [(-0.30,0), (0.30,0), (0,0.30), (0,-0.30)]
        x,y = min(spots, key=lambda p: abs(math.dist(p,other[:2]) - 0.42))
        self.place(i, x, y, math.atan2(other[1]-y, other[0]-x))
        self.down_ms[i] = 0
        self.assists[i] += 1
        print("Demo recovery assist", i, round(self.getTime(),2), flush=True)

    def place(self, i, x, y, yaw):
        body = self.bodies[i]
        body.loadState("demo-standing")
        body.getField("translation").setSFVec3f([x,y,0.384])
        body.getField("rotation").setSFRotation([0,0,1,yaw])
        body.resetPhysics()
        self.active_punch[i] = None
        self.restarts[i] += 1
        self.was_down[i] = False
        self.frames[i].setSFString(f"{self.restarts[i]} 0 0 0 0")

    def guide(self, poses, heads):
        xy = [(p[3],p[7]) for p in poses]
        if any(max(abs(x),abs(y)) > 0.82 for x,y in xy):
            # A local exhibition restarts at center after an edge break.
            self.place(0,-0.145,0,0)
            self.place(1,0.145,0,math.pi)
            self.down_ms[:] = [0,0]
            self.ko_count[:] = [0,0]
            self.edge_breaks += 1
            return
        for i,p in enumerate(poses):
            j = 1-i
            dx,dy = xy[j][0]-xy[i][0], xy[j][1]-xy[i][1]
            angle = math.atan2(dy,dx) - math.atan2(p[4],p[0])
            bearing = math.atan2(math.sin(angle), math.cos(angle))
            # Mild turning assistance follows the rival without pinning either torso.
            if p[10] > 0.78 and heads[i][2] > 0.42:
                wx,wy,wz = self.bodies[i].getVelocity()[3:]
                self.bodies[i].addTorque([
                    max(-1.4,min(1.4,3*p[6]-0.38*wx)),
                    max(-1.4,min(1.4,-3*p[2]-0.38*wy)),
                    max(-0.8,min(0.8,1.6*bearing-0.28*wz))],False)
            ready = int(heads[j][2] > 0.42 and poses[j][10] > 0.65)
            self.frames[i].setSFString(f"{self.restarts[i]} {bearing:.3f} {math.hypot(dx,dy):.3f} {ready} 0")

    @staticmethod
    def contact_points(node, descendants):
        return {tuple(round(v, 5) for v in contact.point)
                for contact in node.getContactPoints(descendants)}

    def count_punches(self, now, upright):
        while self.events.getQueueLength():
            fighter, hand, start, generation = self.events.getBytes().decode("ascii").split()
            self.events.nextPacket()
            i = int(fighter)
            if int(generation) == self.restarts[i]:
                self.active_punch[i] = (int(hand == "R"), float(start))
        for i in range(2):
            opponent = self.contact_points(self.bodies[1-i], True)
            for hand, glove in enumerate(self.gloves[i]):
                contact = bool(self.contact_points(glove, False) & opponent)
                fresh = contact and not self.touching[i][hand]
                self.touching[i][hand] = contact
                punch = self.active_punch[i]
                if fresh and all(upright) and punch and hand == punch[0] and 0.0 < now-punch[1] <= 0.32:
                    self.scores[i] += 1
                    self.active_punch[i] = None
                    self.show_score(i)
                    print("Point", i, hand, round(now,2), self.scores, flush=True)

    def show_score(self, i):
        name = ("KIRMIZI", "MAVİ")[i]
        self.setLabel(2+i, f"{name}    {self.scores[i]} PUAN    |    {self.falls[i]} DÜŞÜŞ", 0.02, 0.015+0.055*i,
                      0.092, (0xff5656,0x72aaff)[i], 0, "Arial")

    def display_time(self, minutes, seconds):
        self.setLabel(9, f"{minutes}:{seconds:02}", 0.46, 0.02, 0.10, 0xffffff, 0, "Arial")

    def run(self, CI):
        # Performance output used by automated CI script
        game_duration = 3 * 60 * 1000  # a game lasts 3 minutes
        # retrieves the WorldInfo.basicTimeTime (ms) from the world file
        time_step = 2 * int(self.getBasicTimeStep())
        self.events.enable(time_step)
        for node in self.robot + self.bodies:
            node.enablePoseTracking(time_step)
        for row in range(2):
            self.setLabel(row, "█"*34, 0.005, 0.006+0.055*row, 0.10, 0x151b23, 0.12, "Arial")
        for i,body in enumerate(self.bodies):
            body.enableContactPointsTracking(time_step, True)
            for glove in self.gloves[i]:
                glove.enableContactPointsTracking(time_step, False)
            self.show_score(i)
        time = 0
        while True:
            if time % (1000) == 0:
                self.display_time(time//60000, time//1000%60)
            positions = [head.getPose()[3:12:4] for head in self.robot]
            poses = [body.getPose() for body in self.bodies]
            self.count_punches(self.getTime(), [h[2]>0.42 and p[10]>0.65 for h,p in zip(positions,poses)])
            self.guide(poses, positions)
            for i,position in enumerate(positions):
                if position[2] < 0.36 and poses[i][10] < 0.6 and not self.was_down[i]:
                    self.was_down[i] = True
                    self.falls[i] += 1
                    self.show_score(i)
                elif position[2] > 0.45 and poses[i][10] > 0.85:
                    self.was_down[i] = False
                self.assist_fallen(i, position, time_step)
                other_height = positions[1-i][2]
                # position of the head below threshold (0.45) or outside the stage or in the sky (likely exploded)
                if position[2] < other_height and (position[2] < 0.45 or
                                                   abs(position[0]) > 1 or
                                                   abs(position[1]) > 1 or
                                                   position[2] > 1.05):
                    self.ko_count[i] = self.ko_count[i] + time_step
                elif position[2] > 0.45:
                    self.ko_count[i] = 0
                counter = 10 - self.ko_count[i] // 1000
                string = '' if self.ko_count[i] == 0 else str(counter) if counter > 0 else 'KO'
                ko_color = (0xff5656,0x72aaff)[i] if position[2] < other_height else 0x808080
                self.setLabel(6 + i, string, 0.7 - len(string) * 0.01, 0.003 + 0.048 * i, 0.08, ko_color, 0, 'Arial')

            if time >= game_duration or max(self.ko_count) > 10000:
                break
            if self.step(time_step) == -1:
                return
            time += time_step
        for field in self.frames:
            field.setSFString("0 0 0 0 1")
        winner, reason = decide_match(self.scores, self.ko_count)
        from pathlib import Path
        import json
        root = Path(__file__).resolve().parents[2]
        command = json.loads((root / "ring-command.json").read_text())
        record = {"strategy": command["action"], "winner": ("red", "blue")[winner] if winner is not None else "draw",
                  "falls": self.falls, "seconds": time / 1000, "points": self.scores, "decision": reason, "ko_ms": self.ko_count, "demo_assists": self.assists, "edge_breaks": self.edge_breaks}
        (root / ("match-" + command["action"] + ".json")).write_text(json.dumps(record, indent=2))
        print(record, flush=True)
        result = "BERABERE" if winner is None else ("KIRMIZI", "MAVİ")[winner] + (" · NAKAVT" if reason == "knockout" else " · PUANLA KAZANDI")
        self.setLabel(10, result, 0.24, 0.14, 0.08, 0xffffff, 0, "Arial")
        if CI:
            self.step(3000)  # wait 3 seconds to display the result
            self.animationStopRecording()  # stop the recording of the animation
            self.step(time_step)
            print(f'performance:{0.5 if winner is None else int(winner == 0)}')


# create the referee instance and run main loop
CI = os.environ.get("CI")
referee = Referee()
referee.init()
if CI:
    time.sleep(3)  # leave some time for extern controllers to start-up and connect
referee.run(CI)
if CI:
    referee.simulationSetMode(referee.SIMULATION_MODE_PAUSE)
if os.environ.get("ROBOT_LAB_BATCH"):
    referee.simulationQuit(0)
