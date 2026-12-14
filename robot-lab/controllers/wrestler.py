"""Shared NAO match controller. Recovery motions take exclusive control of the joints."""
from math import sin, pi, isfinite
from pathlib import Path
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
               for name in ("Backwards", "SideStepLeftLoop", "SideStepRightLoop", "Forwards50", "TurnLeft20", "TurnRight20", "Stand", "GetUpFront", "GetUpBack")}
    active = None
    def play(name):
        nonlocal active
        if active:
            active.stop()
        active = motions[name]
        active.setTime(0)
        active.play()

    state = "settle"
    deadline = robot.getTime() + (0.80 if blue else 0.56)
    footwork = None
    tilted = 0
    filtered = [0.0, 0.0, -9.81]
    last_assist = 0
    retention = 0.88 ** (step / 10)
    play("Stand")
    while robot.step(step) != -1:
        now = robot.getTime()
        # The local referee broadcasts opponent bearing and separation in arena coordinates.
        frame = robot.getCustomData().split()
        if len(frame) != 5:
            continue
        assist, bearing, distance, ready, finished = map(float, frame)
        if finished:
            active.stop()
            play("Stand")
            while robot.step(step) != -1:
                pass
            return
        if assist != last_assist:
            # The referee restored the rigid body. Release the old recovery motion too.
            last_assist = assist
            play("Stand")
            state, deadline, tilted, footwork = "settle", now + 0.6, 0, None
            punch_start = -10.0
            filtered = [0.0, 0.0, -9.81]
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
        desired = "Stand"
        phase_time = (now + (1.8 if blue else 0)) % 7.6
        clinch = ready and strategy == "PATROL" and distance < 0.34 and abs(bearing)<0.45 and 2.6 <= phase_time < 3.45
        if ready and strategy == "PATROL":
            if abs(bearing) > 0.38:
                desired = "TurnLeft20" if bearing > 0 else "TurnRight20"
            elif distance > 0.34 or clinch:
                desired = "Forwards50"
            elif phase_time >= 6.9:
                desired = "Backwards"
            elif 4.6 <= phase_time < 6.1:
                desired = "SideStepLeftLoop" if (int(now/7.6)+blue)%2 else "SideStepRightLoop"
        if desired != footwork or (desired != "Stand" and active.isOver()):
            footwork = desired
            play(desired)
        if not clinch and strategy == "PATROL" and ready and abs(bearing) < 0.55 and distance < 0.35 and now >= next_punch:
            lead = "R" if lead == "L" else "L"
            punch_start = now
            next_punch = now + 0.52
            events.send(f"{int(blue)} {lead} {now:.3f} {int(assist)}")
            print(robot.getName(), "punch", lead, round(now,2), flush=True)
        progress = (now - punch_start) / 0.40
        # Counter-swing the arms and vary their width and elbow bend over the gait.
        phase = now * 2*pi*0.8 + (pi/2 if blue else 0)
        for side, sign in (("L",1),("R",-1)):
            if clinch:
                # Both gloves close around the other robot while the legs drive forward.
                arms[side+"ShoulderPitch"].setPosition(0.26)
                arms[side+"ShoulderRoll"].setPosition(sign*0.10)
                arms[side+"ElbowRoll"].setPosition(-sign*0.92)
                arms[side+"ElbowYaw"].setPosition(-sign*1.20)
                continue
            if side == lead and 0 <= progress < 1:
                reach = sin(pi * progress) ** 2
                arms[side+"ShoulderPitch"].setPosition(0.68 - 0.92*reach)
                arms[side+"ShoulderRoll"].setPosition(sign*(0.24 - 0.10*reach))
                arms[side+"ElbowRoll"].setPosition(-sign*(1.08 - 1.00*reach))
                arms[side+"ElbowYaw"].setPosition(-sign*0.82)
                continue
            swing = sign*sin(phase)
            arms[side+"ShoulderPitch"].setPosition(0.80 + 0.67*swing)
            arms[side+"ShoulderRoll"].setPosition(sign*(0.30 + 0.14*sin(phase*0.5)))
            arms[side+"ElbowRoll"].setPosition(-sign*(0.62 - 0.33*swing))
            arms[side+"ElbowYaw"].setPosition(-sign*(0.64 + 0.25*sin(phase*0.5)))
