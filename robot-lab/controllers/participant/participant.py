import json
from pathlib import Path
import sys

controllers = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(controllers))
from wrestler import run

command = json.loads((controllers.parent / "ring-command.json").read_text())
run(command["action"])
