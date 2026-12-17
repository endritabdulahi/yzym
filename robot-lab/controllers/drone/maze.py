"""Local exploration with four range sensors and a memory of visited cells."""
from math import isfinite

DIRECTIONS = {"east": (1,0), "north": (0,1), "west": (-1,0), "south": (0,-1)}


class Explorer:
    def __init__(self, brain):
        self.brain = brain
        self.path = [(0,0)]
        self.visited = {(0,0)}

    def choose(self, ranges):
        if set(ranges) != set(DIRECTIONS) or not all(isfinite(v) and v >= 0 for v in ranges.values()):
            raise ValueError("Invalid distance readings")
        x,y = self.path[-1]
        options = []
        for name,(dx,dy) in DIRECTIONS.items():
            cell = (x+dx, y+dy)
            if ranges[name] < 0.77:
                continue
            text = f"open new path {name}"
            if cell in self.visited:
                text = "open parent path" if self.path[-2:-1] == [cell] else "open visited path"
            prediction = self.brain.predict(text)
            scores = prediction["scores"]
            value = scores["explore"] - scores["avoid"]
            options.append(dict(cell=cell, text=text, direction=name, value=value, **prediction))
        if not options:
            raise RuntimeError("No open passage")
        best = max(options, key=lambda option: option["value"])
        if best["action"] == "avoid":
            raise RuntimeError("No remaining paths")
        cell = best["cell"]
        if cell in self.visited:
            if self.path[-2:-1] != [cell]:
                raise RuntimeError("Invalid return")
            self.path.pop()
        else:
            self.path.append(cell)
            self.visited.add(cell)
        return cell, options
