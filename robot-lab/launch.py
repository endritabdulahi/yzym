"""Start a local Webots run with the packaged Windows dependencies."""
import argparse
import ctypes
import os
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parent
runtime = root.parent / "runtime"
parser = argparse.ArgumentParser()
parser.add_argument("robot", choices=["drone","ring"])
parser.add_argument("phrase", nargs="*")
parser.add_argument("--batch", action="store_true", help="Exit when the flight or match finishes")
args = parser.parse_args()
if args.phrase:
    subprocess.run([str(runtime / "node/node.exe"), str(root / "lab.js"), "command", args.robot, " ".join(args.phrase)], check=True)
home = runtime / "Webots"
bin_dir = home / "msys64/mingw64/bin"
env = dict(os.environ, WEBOTS_HOME=str(home), PYTHONUNBUFFERED="1", PYTHONDONTWRITEBYTECODE="1")
env["PATH"] = os.pathsep.join(map(str,[runtime / "python", bin_dir, bin_dir / "cpp",home / "msys64/usr/bin",home / "lib/controller",env["PATH"]]))
env["QT_PLUGIN_PATH"] = str(home / "msys64/mingw64/share/qt6/plugins")
world = "drone.wbt" if args.robot == "drone" else "wrestling.wbt"
cmd = [str(bin_dir / "webots.exe")]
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
cmd.append(str(root / "worlds" / world))
ctypes.windll.kernel32.SetErrorMode(3)
sys.exit(subprocess.call(cmd,env=env))

