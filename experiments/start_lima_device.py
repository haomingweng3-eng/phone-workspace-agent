"""Run inside the paired test guest, using the SDK virtualenv Python."""
import argparse
import json
import os
from pathlib import Path
import sys

parser = argparse.ArgumentParser()
parser.add_argument("--browser", action="store_true", help="Expose installed Chromium to the backend")
args = parser.parse_args()
config_path = Path.home() / ".openmuse" / "device.json"
config = json.loads(config_path.read_text())
os.environ["DISPLAY"] = ":1"
os.environ.setdefault("WORK_AGENT_DEVICE_RECONNECT_MAX_DELAY", "3")
os.environ["NO_PROXY"] = "localhost,127.0.0.1,host.lima.internal"
os.environ["no_proxy"] = os.environ["NO_PROXY"]
os.environ["WORK_AGENT_DEVICE_TOKEN"] = config["token"]
command = [
    sys.executable, "-m", "work_agent_sdk.cli", "device",
    "--name", config["name"], "--url", config["url"],
    "--workspace", str(Path.home() / "orca-workspace"),
    "--screen", "--headless", "--screen-max-tier", "full",
    "--audit-log", str(config_path.parent / "audit.jsonl"),
]
if args.browser:
    command.append("--browser")
os.execv(sys.executable, command)
