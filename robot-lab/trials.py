"""Matched trials on the same Webots seeds, with raw decisions for both sides."""
from pathlib import Path
import os
import json
import subprocess
import sys

root = Path(__file__).resolve().parent
out = root / "evidence"
out.mkdir(exist_ok=True)


def trial(seed, policy, gap=0.29):
    files = ["red.jsonl", "blue.jsonl", "match-PATROL.json"]
    env = dict(os.environ, RED_POLICY=policy)
    start = {name: (root / name).stat().st_mtime_ns if (root / name).exists() else None for name in files}
    subprocess.run([sys.executable, str(root/"launch.py"), "ring", "--batch", "--seed", str(seed), "--gap", str(gap)],
                   env=env, check=True, timeout=600)
    if any((root / name).stat().st_mtime_ns == start[name] for name in files):
        raise RuntimeError("Missing fresh match evidence")
    record = json.loads((root / files[2]).read_text())
    for color in ["red", "blue"]:
        rows = [json.loads(line) for line in (root / (color+".jsonl")).read_text().splitlines()]
        if not rows or any("error" in row for row in rows) or record["seconds"]-rows[-1]["t"] > 0.85:
            raise RuntimeError("Incomplete controller trace")
        if color == "red" and policy == "model" and not all("scores" in row for row in rows):
            raise RuntimeError("Missing model output")
        record[color] = rows
    record["seed"] = seed
    record["gap"] = gap
    (out / f"{policy}-{seed}.json").write_text(json.dumps(record, indent=2))
    print(seed, policy, record["winner"], record["points"], flush=True)


def flights():
    for layout in ["west", "detour", "standard"]:
        log = root / "webots-MAZE.json"
        before = log.stat().st_mtime_ns if log.exists() else None
        subprocess.run([sys.executable, str(root/"launch.py"), "maze", "--batch", "--layout", layout],
                       check=True, timeout=300)
        record = json.loads(log.read_text())
        if log.stat().st_mtime_ns == before or not record["completed"]:
            raise RuntimeError(f"Failed flight: {layout}")
        if layout != "standard":
            (out / f"maze-{layout}.json").write_bytes(log.read_bytes())
        print(layout, record["samples"][-1][:4], flush=True)


if __name__ == "__main__":
    flights()
    if json.loads((root/"ring-command.json").read_text())["action"] != "PATROL":
        sys.exit("Select PATROL before running the trials")
    for seed, gap in [(53, 0.48), (41, 0.38), (37, 0.29), (23, 0.29), (11, 0.29)]:
        for policy in ("rules", "model"):
            trial(seed, policy, gap)
