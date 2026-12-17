"""The supervisor privilege is used only to end unattended runs."""
import json
import os
import sys
from pathlib import Path
from math import dist, isfinite
from controller import Supervisor
from maze import Explorer, DIRECTIONS
from rotors import mix

root = Path(__file__).resolve().parents[2]
sys.path.extend([str(root), str(root / "controllers")])
from brain import Brain
from flight import ALT, ROUTES


def run(robot):
    dt = int(robot.getBasicTimeStep())
    maze = "maze" in sys.argv
    action = "MAZE" if maze else json.loads((root / "drone-command.json").read_text())["action"]
    if not maze and action not in ROUTES:
        return False
    sensors = {name: robot.getDevice(name) for name in ["gps", "gyro", "inertial unit", *DIRECTIONS]}
    for sensor in sensors.values():
        sensor.enable(dt)
    motors = [robot.getDevice(f"motor{i}") for i in range(4)]
    for motor in motors:
        motor.setPosition(float("inf"))
        motor.setVelocity(0)
    brain = Brain("maze") if maze else None
    explorer = Explorer(brain) if maze else None
    targets = [(0,0,ALT)] + [(x,y,ALT) for x,y in ROUTES.get(action, [])]
    samples, decisions = [], []
    index = settled = 0
    finished = False
    while robot.step(dt) != -1:
        pos = sensors["gps"].getValues()
        speed = sensors["gps"].getSpeedVector()
        rpy = sensors["inertial unit"].getRollPitchYaw()
        rates = sensors["gyro"].getValues()
        if not all(isfinite(v) for v in [*pos,*speed,*rpy,*rates]):
            if robot.getTime() < 0.2:
                continue
            raise RuntimeError("Invalid flight sensor")
        commands = mix(targets[index], pos, speed, rpy, rates)
        for motor, value in zip(motors, commands):
            motor.setVelocity(value)
        if finished:
            continue
        now = round(robot.getTime(),3)
        samples.append([now, *pos, index, *commands])
        close = dist(pos,targets[index]) < 0.09 and dist(speed,(0,0,0)) < 0.12
        settled = settled + dt if close else 0
        if settled >= 250:
            settled = 0
            if maze and pos[1] < 3.5:
                ranges = {name: sensors[name].getValue() for name in DIRECTIONS}
                try:
                    cell, options = explorer.choose(ranges)
                except (ValueError, RuntimeError) as error:
                    print("Holding position:", error, flush=True)
                    brain.close()
                    if os.environ.get("ROBOT_LAB_BATCH"):
                        return False
                    finished = True
                    continue
                decisions.append(dict(t=now, origin=targets[index], ranges=ranges, options=options, next=cell))
                targets.append((*cell,ALT))
            if index == len(targets)-1:
                finished = True
            else:
                index += 1
        if finished or now > 150 or abs(rpy[0]) > 1 or abs(rpy[1]) > 1:
            record = dict(action=action, completed=finished, samples=samples, decisions=decisions, targets=targets)
            (root / ("webots-" + action + ".json")).write_text(json.dumps(record))
            print(action, finished, samples[-1], rpy, flush=True)
            if brain:
                brain.close()
            if not finished or os.environ.get("ROBOT_LAB_BATCH"):
                return finished


robot = Supervisor()
try:
    success = run(robot)
except Exception:
    if os.environ.get("ROBOT_LAB_BATCH"):
        robot.simulationQuit(1)
    raise
if os.environ.get("ROBOT_LAB_BATCH"):
    robot.simulationQuit(0 if success else 1)
