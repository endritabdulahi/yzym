"""Webots rigid body with an ideal vector-thrust actuator."""
import json
import os
from pathlib import Path
import sys
from controller import Supervisor

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root))
from flight import Flight, ROUTES

robot = Supervisor()
body = robot.getSelf()
dt = int(robot.getBasicTimeStep())
action = json.loads((root / "drone-command.json").read_text())["action"]
flight = Flight(action) if action in ROUTES else None
print("Flight command", action, flush=True)
trace = []
reported = False
while robot.step(dt) != -1:
    if flight is None:
        if os.environ.get("ROBOT_LAB_BATCH"):
            robot.simulationQuit(0)
            break
        continue
    position = body.getPosition()
    body.addForce(flight.update(position, body.getVelocity()[:3], dt / 1000), False)
    if not reported:
        trace.append([round(robot.getTime(), 3), *position, flight.index])
        if flight.done or robot.getTime() > 90:
            record = dict(action=action, completed=flight.done, samples=trace)
            (root / ("webots-" + action + ".json")).write_text(json.dumps(record))
            print("Flight completed" if flight.done else "Flight timed out", flush=True)
            reported = True

            if os.environ.get("ROBOT_LAB_BATCH"):
                robot.simulationQuit(0 if flight.done else 1)
                break
