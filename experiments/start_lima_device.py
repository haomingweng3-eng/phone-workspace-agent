"""Run inside the paired test guest, using the SDK virtualenv Python."""
import argparse
import json
import os
from pathlib import Path
import sys

parser = argparse.ArgumentParser()
parser.add_argument("--browser", action="store_true", help="Expose installed Chromium to the backend")
parser.add_argument("--sandbox", action="store_true", help="Enable the prepared Linux SRT command sandbox")
parser.add_argument("--config", type=Path, help="Use a separate paired-device config")
parser.add_argument("--workspace", type=Path, help="Override the paired workspace directory")
args = parser.parse_args()
if args.sandbox and Path(sys.executable).is_relative_to(Path.home()):
    trusted_python = Path("/opt/orca-device/.venv/bin/python")
    if not trusted_python.is_file():
        parser.error("Prepare the trusted device runtime in /opt/orca-device/.venv first")
    os.execv(str(trusted_python), [str(trusted_python), __file__, *sys.argv[1:]])
config_path = args.config.expanduser() if args.config else Path.home() / ".openmuse" / "device.json"
config = json.loads(config_path.read_text())
if args.sandbox:
    os.environ["PATH"] = str(Path(sys.executable).parent) + os.pathsep + os.environ.get("PATH", "")
os.environ["DISPLAY"] = ":1"
os.environ.setdefault("WORK_AGENT_DEVICE_RECONNECT_MAX_DELAY", "3")
os.environ["NO_PROXY"] = "localhost,127.0.0.1,host.lima.internal"
os.environ["no_proxy"] = os.environ["NO_PROXY"]
os.environ["WORK_AGENT_DEVICE_TOKEN"] = config["token"]
command = [
    sys.executable, "-m", "work_agent_sdk.cli", "device",
    "--name", config["name"], "--url", config["url"],
    "--workspace", str((args.workspace or Path(config.get("workspace") or "~/orca-workspace")).expanduser()),
    "--screen", "--headless", "--screen-max-tier", "full",
    "--audit-log", str(config_path.parent / "audit.jsonl"),
]
if args.sandbox:
    command.extend(["--sandbox", "srt", "--srt-binary", "/opt/orca-srt/bin/srt",
                    "--srt-settings", "/opt/orca-srt/runtime-settings.json", "--network", ""])
if args.browser:
    command.append("--browser")
os.execv(sys.executable, command)
