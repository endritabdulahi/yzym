"""Package the website for opening directly from disk, with no network access."""
import base64
import json
from pathlib import Path

root = Path(__file__).resolve().parent
def read(name):
    return json.loads((root / name).read_text())
def binary(name):
    return base64.b64encode((root / "model" / name).read_bytes()).decode()
traces = {}
for action in ["FLY_SQUARE", "FLY_TRIANGLE", "MAZE"]:
    measured = root / ("webots-" + action + ".json")
    if measured.exists() and read(measured)["completed"]:
        traces[action] = dict(samples=read(measured)["samples"][::4] + [read(measured)["samples"][-1]], source="Webots uçuş kaydı")
    elif action == "MAZE":
        raise RuntimeError("Run a complete maze flight before publishing")
    else:
        traces[action] = dict(samples=read("reference-" + action + ".json"), source="Noktasal kütle referans kaydı")
match = root / "match.txt"
data = dict(weights=binary("stories260K.bin"), tokenizer=binary("tok512.bin"),
            bank=read("bank.json"), results=read("results.json"), traces=traces,
            match=match.read_text(encoding="utf-8").strip() if match.exists() else "Henüz maç sonucu kaydedilmedi.")
html = (root / "site-template.html").read_text(encoding="utf-8")
for tag, source in [("ENCODER","model.js"), ("ROUTER","router.js")]:
    html = html.replace("/*"+tag+"*/",(root/source).read_text())
(root / "index.html").write_text(html.replace("/*BUNDLE*/", json.dumps(data)), encoding="utf-8")


