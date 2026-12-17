"""Shared NAO match controller. Recovery motions take exclusive control of the joints."""
from math import sin, pi, isfinite
from pathlib import Path
import json
import os
from brain import Brain, ROOT
from perception import observe, describe, baseline
from controller import Motion, Robot

MOTIONS = Path(__file__).resolve().parent / "motions"

def run(strategy, blue=False):
    robot = Robot()
    step = 2 * int(robot.getBasicTimeStep())
    sensor = robot.getDevice("accelerometer")
    sensor.enable(step)
    events = robot.getDevice("super_emitter")
    next_punch = 0.0
    punch_start = -10.0
    lead = "R" if blue else "L"
    arms = {side + joint: robot.getDevice(side + joint)
            for side in ("L", "R") for joint in ("ShoulderPitch", "ShoulderRoll", "ElbowRoll", "ElbowYaw")}
    motions = {name: Motion(str(MOTIONS / (name + ".motion")))
               for name in ("Backwards", "Forwards50", "TurnLeft20", "TurnRight20", "Stand", "GetUpFront", "GetUpBack")}
    active = None
    def play(name):
        nonlocal active
        if active:
            active.stop()
        active = motions[name]
        active.setTime(0)
        active.play()

    state = "settle"
    deadline = robot.getTime() + 0.56
    footwork = None
    tilted = 0
    filtered = [0.0, 0.0, -9.81]
    beacon = robot.getDevice("emitter")
    receiver = robot.getDevice("receiver")
    receiver.enable(step)
    model = None
    if not blue and strategy == "PATROL" and os.getenv("RED_POLICY", "model") == "model":
        model = Brain("ring")
    log = (ROOT / ("blue.jsonl" if blue else "red.jsonl")).open("w", buffering=1)
    next_choice = 0.60
    action = "guard"
    moves = {"advance": "Forwards50", "left": "TurnLeft20", "right": "TurnRight20",
             "guard": "Stand", "strike": "Stand", "retreat": "Backwards"}
    retention = 0.88 ** (step / 10)
    play("Stand")
    while robot.step(step) != -1:
        now = robot.getTime()
        if robot.getCustomData() == "finished":
            break
        beacon.send(b"1")
        observation = observe(receiver)
        if now + 1e-6 >= next_choice and strategy == "PATROL":
            next_choice = now + 0.8
            text = describe(observation)
            try:
                prediction = model.predict(text) if model else {"action": baseline(observation)}
            except RuntimeError as error:
                print(error, flush=True)
                prediction = {"action": "guard", "error": str(error)}
                strategy = "STAND"
            action = prediction["action"]
            if action not in moves:
                action = "guard"
            log.write(json.dumps(dict(t=round(now, 3), sensor=observation, text=text,
                                      state=state, **prediction)) + "\n")
        values = sensor.getValues()
        if not all(isfinite(v) for v in values):
            continue
        filtered = [retention*a + (1-retention)*b for a,b in zip(filtered, values)]
        x,y,z = filtered
        fallen = max(abs(x), abs(y)) > 6.5 and abs(z) < 7.1
        if state == "rise":
            if active.isOver():
                play("Stand")
                state, deadline = "settle", now + 0.45
            continue
        if state == "settle" and now < deadline:
            continue
        tilted = tilted + step if fallen else 0
        if tilted >= 180:
            if abs(y) > abs(x) and state != "roll":
                active.stop()
                side = "L" if y > 0 else "R"
                arms[side+"ShoulderRoll"].setPosition(1.25 if side == "L" else -1.25)
                state, deadline = "roll", now + 0.6
            elif state != "roll" or now >= deadline:
                name = "GetUpFront" if x < -1 else "GetUpBack"
                print(robot.getName(), name, round(now,2), flush=True)
                play(name)
                state, tilted = "rise", 0
            continue
        if state == "roll" and now < deadline:
            continue
        if state != "walk":
            footwork = None
            state = "walk"
        desired = moves[action]
        if desired != footwork or (desired != "Stand" and active.isOver()):
            footwork = desired
            play(desired)
        if action == "strike" and now >= next_punch:
            lead = "R" if lead == "L" else "L"
            punch_start = now
            next_punch = now + 0.52
            events.send(f"{int(blue)} {lead} {now:.3f}")
            print(robot.getName(), "punch", lead, round(now,2), flush=True)
        progress = (now - punch_start) / 0.40
        # Counter-swing the arms and vary their width and elbow bend over the gait.
        phase = now * 2*pi*0.8 + (pi/2 if blue else 0)
        for side, sign in (("L",1),("R",-1)):
            if side == lead and 0 <= progress < 1:
                reach = sin(pi * progress) ** 2
                arms[side+"ShoulderPitch"].setPosition(0.68 - 0.92*reach)
                arms[side+"ShoulderRoll"].setPosition(sign*(0.24 - 0.10*reach))
                arms[side+"ElbowRoll"].setPosition(-sign*(1.08 - 1.00*reach))
                arms[side+"ElbowYaw"].setPosition(-sign*0.82)
                continue
            if action == "guard":
                arms[side+"ShoulderPitch"].setPosition(0.8)
                arms[side+"ShoulderRoll"].setPosition(sign*0.22)
                arms[side+"ElbowRoll"].setPosition(-sign*1.12)
                arms[side+"ElbowYaw"].setPosition(-sign*0.82)
                continue
            swing = sign*sin(phase)
            arms[side+"ShoulderPitch"].setPosition(0.80 + 0.67*swing)
            arms[side+"ShoulderRoll"].setPosition(sign*(0.30 + 0.14*sin(phase*0.5)))
            arms[side+"ElbowRoll"].setPosition(-sign*(0.62 - 0.33*swing))
            arms[side+"ElbowYaw"].setPosition(-sign*(0.64 + 0.25*sin(phase*0.5)))
    log.close()
    if model:
        model.close()
    active.stop()
    play("Stand")
    while robot.step(step) != -1:
        pass
