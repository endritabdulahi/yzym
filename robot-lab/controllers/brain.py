"""One persistent Node process per robot. Every query runs the transformer."""
import atexit
import json
import math
import os
from pathlib import Path
from queue import Empty, Queue
import shutil
import subprocess
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]


class Brain:
    def __init__(self, task):
        self.task = task
        self.labels = set(json.loads((ROOT / "scenarios.json").read_text())[task])
        self.replies = Queue()
        bundled = ROOT.parent / "runtime/node/node.exe"
        node = str(bundled) if os.name == "nt" and bundled.exists() else shutil.which("node")
        if not node:
            raise RuntimeError("Node.js is required for stories260K")
        self.process = subprocess.Popen([node, str(ROOT / "policy.js")],
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        text=True, encoding="utf-8", bufsize=1)
        atexit.register(self.close)
        Thread(target=self._read, daemon=True).start()

    def _read(self):
        for line in self.process.stdout:
            self.replies.put(line)
        self.replies.put(None)

    def predict(self, text):
        try:
            self.process.stdin.write(json.dumps(dict(task=self.task, text=text)) + "\n")
            self.process.stdin.flush()
            line = self.replies.get(timeout=3)
            if not line:
                raise ValueError("Model process stopped")
            result = json.loads(line)
            scores = result.get("scores", {})
            if (set(scores) != self.labels or not all(math.isfinite(v) for v in scores.values())
                    or result.get("action") != max(scores, key=scores.get)):
                raise ValueError("Invalid model output")
            return result
        except (Empty, OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            self.close()
            raise RuntimeError("stories260K inference failed") from error

    def close(self):
        if self.process.poll() is None:
            self.process.terminate()
        self.process.wait()
        self.process.stdin.close()
        self.process.stdout.close()
        atexit.unregister(self.close)
