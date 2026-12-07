"""Run inside the paired test guest, using the SDK virtualenv Python."""
import json
import os
from pathlib import Path
import sys

config_path = Path.home() / ".openmuse" / "device.json"
config = json.loads(config_path.read_text())
os.environ["DISPLAY"] = ":1"
os.environ["NO_PROXY"] = "localhost,127.0.0.1,host.lima.internal"
os.environ["no_proxy"] = os.environ["NO_PROXY"]
os.environ["WORK_AGENT_DEVICE_TOKEN"] = config["token"]
os.execv(sys.executable, [
    sys.executable, "-m", "work_agent_sdk.cli", "device",
    "--name", config["name"], "--url", config["url"],
    "--workspace", str(Path.home() / "orca-workspace"),
    "--screen", "--headless", "--screen-max-tier", "full",
    "--audit-log", str(config_path.parent / "audit.jsonl"),
])
