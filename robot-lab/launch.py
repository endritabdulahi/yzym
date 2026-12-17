"""Start a local Webots run with the packaged Windows dependencies."""
import argparse
import ctypes
import os
from pathlib import Path
import subprocess
import shutil
import sys

root = Path(__file__).resolve().parent
runtime = root.parent / "runtime"
parser = argparse.ArgumentParser()
parser.add_argument("robot", choices=["drone","ring","maze"])
parser.add_argument("phrase", nargs="*")
parser.add_argument("--layout", choices=["standard", "west", "detour"], default="standard")
parser.add_argument("--gap", type=float, choices=[0.29, 0.38, 0.48], default=0.29)
parser.add_argument("--seed", type=int, metavar="N")
parser.add_argument("--batch", action="store_true", help="Exit when the flight or match finishes")
args = parser.parse_args()
if args.seed is not None and not 1 <= args.seed <= 9999:
    parser.error("seed must be in 1..9999")
if args.robot != "maze" and args.layout != "standard":
    parser.error("--layout is only for the maze")
if args.robot != "ring" and args.gap != 0.29:
    parser.error("--gap is only for the ring")
if args.robot == "maze" and args.phrase:
    parser.error("maze uses live sensor readings")
if args.phrase:
    bundled = runtime / "node/node.exe"
    node = str(bundled) if os.name == "nt" and bundled.exists() else shutil.which("node")
    if not node:
        parser.error("Install Node.js or extract Windows-runtime.zip")
    subprocess.run([node, str(root / "lab.js"), "command", args.robot, " ".join(args.phrase)], check=True)
env = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONDONTWRITEBYTECODE="1")
env.pop("ROBOT_LAB_BATCH", None)
home = Path(os.getenv("WEBOTS_HOME", runtime / "Webots"))
if os.name == "nt":
    bin_dir = home / "msys64/mingw64/bin"
    executable = bin_dir / "webots.exe"
    env["WEBOTS_HOME"] = str(home)
    env["PATH"] = os.pathsep.join(map(str, [runtime / "python", bin_dir, bin_dir / "cpp",
                                           home / "msys64/usr/bin", home / "lib/controller",env["PATH"]]))
    env["QT_PLUGIN_PATH"] = str(home / "msys64/mingw64/share/qt6/plugins")
    ctypes.windll.kernel32.SetErrorMode(3)
else:
    executable = home / "webots" if (home / "webots").is_file() else shutil.which("webots")
if not executable or not Path(executable).is_file():
    parser.error("Webots R2023b missing. Set WEBOTS_HOME or extract Windows-runtime.zip")
world = {"drone": "drone.wbt", "ring": "wrestling.wbt", "maze": "maze.wbt"}[args.robot]
cmd = [str(executable)]
if args.batch:
    env["ROBOT_LAB_BATCH"]="1"
    cmd.extend(["--batch","--minimize","--no-rendering","--stdout","--stderr","--mode=fast"])
elif args.robot == "ring":
    # A previous no-rendering run can persist a hidden central 3D view.
    layout = root / "worlds/.wrestling.wbproj"
    if layout.is_file():
        old = layout.read_bytes()
        restored = old.replace(b"centralWidgetVisible: 0", b"centralWidgetVisible: 1")
        if restored != old:
            with layout.open("r+b") as stream:
                stream.write(restored)
    cmd.extend(["--batch", "--mode=realtime", "--stdout", "--stderr"])
scene = root / "worlds" / world
if args.seed or args.gap != 0.29 or args.layout != "standard":
    if not args.batch:
        parser.error("Trial options require --batch")
    from tempfile import NamedTemporaryFile
    with NamedTemporaryFile("w", suffix=".wbt", dir=scene.parent, delete=False) as temp:
        content = scene.read_text()
        if args.seed:
            content = content.replace("WorldInfo {", f"WorldInfo {{ randomSeed {args.seed} ")
        if args.robot == "ring":
            content = content.replace("0.145 0 0.384", f"{args.gap / 2} 0 0.384")
        if args.layout != "standard":
            # Move walls in the simulator. No layout identifier reaches the pilot.
            if args.layout == "west":
                content = content.replace("translation 0.5 1 0.85", "translation 0.5 2 0.85")
            else:
                content = content.replace("translation 2 2.5 0.85", "translation 3 2.5 0.85")
        temp.write(content)
        scene = Path(temp.name)
cmd.append(str(scene))
try:
    sys.exit(subprocess.call(cmd, env=env))
finally:
    if args.seed or args.gap != 0.29 or args.layout != "standard":
        scene.unlink(missing_ok=True)
        scene.with_name("." + scene.stem + ".wbproj").unlink(missing_ok=True)

