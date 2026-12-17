"""Both robots observe identical, content-free radio beacons."""
from math import atan2, hypot, isfinite, sqrt


def observe(receiver):
    observation = None
    while receiver.getQueueLength():
        x, y, z = receiver.getEmitterDirection()[:3]
        strength = receiver.getSignalStrength()
        receiver.nextPacket()
        if strength > 0 and all(isfinite(v) for v in (x, y, z, strength)):
            observation = (atan2(y, x), hypot(x, y) / sqrt(strength), z / sqrt(strength))
    return observation


def describe(observation):
    if observation is None:
        return "signal lost"
    angle, distance, height = observation
    if height < -0.17:
        return "rival on floor"
    direction = "ahead" if abs(angle) <= 0.43 else ("left" if angle > 0 else "right")
    size = "far" if distance > 0.335 else "near"
    if direction == "ahead" and distance < 0.19:
        size = "pressed"
    return f"rival {size} {direction}"


def baseline(observation):
    if observation is None:
        return "guard"
    angle, distance, height = observation
    if height < -0.17 or distance < 0.19:
        return "retreat"
    if abs(angle) > 0.38:
        return "left" if angle > 0 else "right"
    return "advance" if distance > 0.34 else "strike"
