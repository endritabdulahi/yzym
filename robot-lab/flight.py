"""Position controller shared by the Webots ideal-thrust drone and reference plant."""
from math import dist, sqrt

MASS = 0.5
ALT = 1.3
ROUTES = {
    "FLY_SQUARE": [(2, 0), (2, 2), (0, 2), (0, 0)],
    "FLY_TRIANGLE": [(2, 0), (1, sqrt(3)), (0, 0)],
}

class Flight:
    def __init__(self, action):
        self.targets = [(0, 0, ALT)] + [(x, y, ALT) for x, y in ROUTES[action]]
        self.index = 0
        self.done = False
        self.settled = 0

    def update(self, pos, velocity, dt):
        target = self.targets[self.index]
        close = dist(pos, target) < 0.12 and dist(velocity, (0, 0, 0)) < 0.15
        self.settled = self.settled + dt if close else 0
        if self.settled >= 0.25:
            if self.index == len(self.targets) - 1:
                self.done = True
            else:
                self.index += 1
            self.settled = 0
        # Ideal inner loop supplies bounded acceleration along each world axis.
        target = self.targets[self.index]
        acceleration = [max(-6.0, min(6.0, 7.0*(t-p) - 4.6*v))
                        for t, p, v in zip(target, pos, velocity)]
        acceleration[2] += 9.81
        return [MASS*a for a in acceleration]

