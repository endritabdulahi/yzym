"""Offline regression checks for the submitted models, raw runs and safety guards."""
import json
from math import dist, isclose
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "controllers"))
from brain import Brain
from drone.maze import Explorer
from drone.rotors import mix
from perception import describe, baseline


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf8"))


class ProjectTests(unittest.TestCase):
    def test_live_policy(self):
        model = Brain("ring")
        self.addCleanup(model.close)
        for sensor, expected in [(None, "guard"), ((0,0.3,0), "strike"), ((0,0.6,0), "advance"),
                                 ((0.8,0.7,0), "left"), ((-0.8,0.7,0), "right"),
                                 ((0,0.13,0), "retreat"), ((0,0.2,-0.25), "guard")]:
            self.assertEqual(model.predict(describe(sensor))["action"], expected)

    def test_navigation(self):
        model = Brain("maze")
        self.addCleanup(model.close)
        nav = Explorer(model)
        blocked = dict(east=0.45, west=0.45, north=0.45, south=0.45)
        with self.assertRaises(RuntimeError):
            nav.choose(blocked)
        with self.assertRaises(ValueError):
            nav.choose(dict(blocked, west=float("nan")))
        self.assertEqual(nav.choose(dict(blocked, north=1.4))[0], (0,1))
        self.assertEqual(nav.choose(dict(blocked, south=1.4))[0], (0,0))

    def test_hover(self):
        zero = (0,0,0)
        motors = mix(zero,zero,zero,zero,zero)
        self.assertAlmostEqual(sum(v*v*0.0001 for v in motors), 0.5*9.81)
        self.assertEqual(len(set(motors)), 1)

    def test_flight_logs(self):
        for name in ["webots-MAZE", "evidence/maze-west", "evidence/maze-detour",
                     "webots-FLY_SQUARE", "webots-FLY_TRIANGLE"]:
            data = read(name+".json")
            self.assertTrue(data["completed"])
            samples = data["samples"]
            self.assertLess(dist(samples[-1][1:4], data["targets"][-1]), 0.09)
            self.assertTrue(all(len(s)==9 and all(0 <= v <= 210 for v in s[5:]) for s in samples))
            if data["action"] == "MAZE":
                self.assertGreater(samples[-1][2], 3.5)
                self.assertLess(max(s[3] for s in samples), 1.7)
                for d in data["decisions"]:
                    pick = max(d["options"], key=lambda opt: opt["value"])
                    self.assertEqual(pick["cell"], d["next"])
                    self.assertGreaterEqual(d["ranges"][pick["direction"]], 0.77)
                self.assertTrue(any(d["next"] == [1,0] for d in data["decisions"][1:]))

    def test_match_logs(self):
        for seed in [11,23,37,41,53]:
            for policy in ["rules","model"]:
                data = read(f"evidence/{policy}-{seed}.json")
                self.assertEqual(data["red_policy"], policy)
                for side in ["red","blue"]:
                    rows = data[side]
                    self.assertLessEqual(data["seconds"]-rows[-1]["t"], 0.85)
                    for prev, row in zip(rows, rows[1:]):
                        self.assertTrue(isclose(row["t"]-prev["t"], 0.8))
                    for row in rows:
                        self.assertEqual(row["text"], describe(row["sensor"]))
                        if side == "red" and policy == "model":
                            scores = row["scores"]
                            self.assertEqual(row["action"], max(scores, key=scores.get))
                        else:
                            self.assertEqual(row["action"], baseline(row["sensor"]))

    def test_unaided(self):
        source = (ROOT/"controllers/referee/referee.py").read_text(encoding="utf8")
        for forbidden in ["addTorque(", "addForce(", "loadState(", "resetPhysics(", "setSFVec3f(", "setSFRotation("]:
            self.assertNotIn(forbidden, source)
        self.assertEqual([s.strip() for s in source.splitlines() if "setSFString" in s],
                         ['field.setSFString("finished")'])

    def test_decisions_replay(self):
        # Recompute every distinct submitted observation with the bundled weights.
        for task in ["ring","maze"]:
            model = Brain(task)
            self.addCleanup(model.close)
            seen = {}
            if task == "ring":
                for path in (ROOT/"evidence").glob("model-*.json"):
                    for row in read(path)["red"]:
                        seen[row["text"]] = row["scores"]
            else:
                for path in ["webots-MAZE.json","evidence/maze-west.json","evidence/maze-detour.json"]:
                    for step in read(path)["decisions"]:
                        for option in step["options"]:
                            seen[option["text"]] = option["scores"]
            self.assertGreater(len(seen), 2)
            for text, recorded in seen.items():
                result = model.predict(text)
                for key, score in recorded.items():
                    self.assertAlmostEqual(result["scores"][key], score, places=5)

    def test_original_comparison(self):
        rows = read("results.json")["rows"]
        self.assertEqual(len(rows), 32)
        bank = {t for examples in read("commands.json").values() for t in examples}
        self.assertFalse(bank.intersection(row["phrase"] for row in rows))
        for key, expected in [("model",26), ("baseline",24)]:
            self.assertEqual(sum(x[key] == x["expected"] for x in rows), expected)


if __name__ == "__main__":
    unittest.main(verbosity=2)
