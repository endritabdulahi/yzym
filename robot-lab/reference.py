"""Deterministic point-mass check. Writes separate logs from Webots."""
import json
from pathlib import Path
from flight import Flight, MASS, ROUTES

root = Path(__file__).resolve().parent
for action in ROUTES:
    f = Flight(action)
    p, v = [0, 0, 0.12], [0, 0, 0]
    dt, samples = 0.016, []
    for tick in range(6000):
        force = f.update(p, v, dt)
        for j in range(3):
            gravity = 9.81 if j == 2 else 0
            v[j] += (force[j] / MASS - gravity) * dt
            p[j] += v[j] * dt
        if tick % 8 == 0 or f.done:
            samples.append([round((tick+1)*dt,3), *[round(x,5) for x in p], f.index])
        if f.done:
            break
    if not f.done:
        raise RuntimeError(action + " timed out")
    print(action, samples[-1])
    (root / ("reference-" + action + ".json")).write_text(json.dumps(samples))

