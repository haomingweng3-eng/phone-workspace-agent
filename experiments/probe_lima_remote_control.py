"""Exercise OpenMuse's real remote computer route against a test Lima guest.

No model API calls. Pairing credentials stay in private temporary/guest files.
Run with the WorkAgentSDK venv; start its backend in device mode first.
"""
import argparse
import asyncio
import json
import os
from pathlib import Path
import secrets
import subprocess
import time

import httpx
import websockets

BASE = "http://127.0.0.1:18870"
STATE = Path("/tmp/orca-vm-probe-session.json")


def guest(*args, **kwargs):
    return subprocess.run(
        ["limactl", "shell", "--workdir=/tmp", "orca-workspace", *args],
        check=True, capture_output=True, text=True, **kwargs,
    )


def pair():
    if STATE.exists():
        raise RuntimeError("Probe state already exists; reuse it or clean up this test session explicitly")
    with httpx.Client(base_url=BASE, trust_env=False, timeout=15) as api:
        response = api.post("/api/auth/register", json={
            "name": "VM Probe", "email": "vm-" + secrets.token_hex(6) + "@local.example",
            "password": secrets.token_urlsafe(24),
        })
        response.raise_for_status()
        token = response.json()["token"]
        headers = {"Authorization": "Bearer " + token}
        response = api.post("/api/device/code", headers=headers)
        response.raise_for_status()
        response = api.post("/api/device/claim", json={"code": response.json()["code"]})
        response.raise_for_status()
        config = response.json()
        guest("python3", "-c", """
import json, os, pathlib, sys
p=pathlib.Path.home()/'.openmuse'
p.mkdir(mode=0o700,exist_ok=True)
config=json.load(sys.stdin)
fd=os.open(p/'device.json',os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
with os.fdopen(fd,'w') as f: json.dump(config,f)
""", input=json.dumps(config))
        response = api.post("/api/chats", headers=headers, json={"title": "Linux VM control probe"})
        response.raise_for_status()
        fd = os.open(STATE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as f:
            json.dump({"token": token, "chat_id": response.json()["id"]}, f)
    print("paired_test_guest", True)


async def control(args):
    state = json.loads(STATE.read_text())
    headers = {"Authorization": "Bearer " + state["token"]}
    async with httpx.AsyncClient(base_url=BASE, trust_env=False, timeout=10) as api:
        response = await api.get("/api/device", headers=headers)
        response.raise_for_status()
        info = response.json()["info"]
        print("device", {k: info.get(k) for k in ("online", "os", "screen", "browser")})
        capability = "screen" if args.target == "computer" else "browser"
        assert info.get("online") and info.get(capability), "Guest capability is not ready"
    if args.navigate and args.target != "browser":
        raise ValueError("--navigate requires --target browser")
    actions = json.loads(Path(args.actions).read_text()) if args.actions else []
    if actions and not args.expected_note:
        raise ValueError("Use --expected-note to verify fixture actions")
    if args.expected_note:
        previous = await asyncio.to_thread(subprocess.run, [
            "limactl", "shell", "--workdir=/tmp", "orca-workspace", "bash", "-lc",
            'cat "$HOME/orca-workspace/fixture-note.txt"',
        ], capture_output=True, text=True)
        if previous.returncode == 0 and previous.stdout == args.expected_note:
            raise ValueError("Use a fresh expected note; an old file cannot prove a new action succeeded")
    started = time.perf_counter()
    url = BASE.replace("http://", "ws://") + "/api/control?target=" + args.target + "&chat_id=" + state["chat_id"]
    async with websockets.connect(url, additional_headers=headers, max_size=8 * 1024 * 1024, proxy=None) as ws:
        metadata = {}
        async def frame():
            nonlocal metadata
            while True:
                packet = await asyncio.wait_for(ws.recv(), 30)
                if isinstance(packet, bytes):
                    return packet
                event = json.loads(packet)
                if event.get("type") in ("error", "closed"):
                    raise RuntimeError(event)
                metadata = event
                print("frame_metadata", event)

        picture = await frame()
        Path(args.output).write_bytes(picture)
        print("first_frame_ms", round((time.perf_counter() - started) * 1000))
        if args.navigate:
            await ws.send(json.dumps({"type": "input", "action": "navigate", "url": args.navigate}))
            deadline = time.monotonic() + 45
            while time.monotonic() < deadline:
                picture = await frame()
                if metadata.get("url", "").rstrip("/") == args.navigate.rstrip("/"):
                    Path(args.output).write_bytes(picture)
                    print("browser_navigated", True)
                    break
            else:
                raise TimeoutError("Browser did not reach the requested URL")
        for action in actions:
            await ws.send(json.dumps({**action, "type": "input"}))
        if args.expected_note:
            # Read back the file produced by the GUI button, never write it here.
            deadline = time.monotonic() + 15
            found = False
            while time.monotonic() < deadline:
                result = await asyncio.to_thread(subprocess.run, [
                    "limactl", "shell", "--workdir=/tmp", "orca-workspace", "bash", "-lc",
                    'cat "$HOME/orca-workspace/fixture-note.txt"',
                ], capture_output=True, text=True)
                if result.returncode == 0 and result.stdout == args.expected_note:
                    found = True
                    break
                await asyncio.sleep(0.1)
            assert found, "GUI did not save the expected note"
            # Collect the newest screen, including any explicit input error.
            deadline = time.monotonic() + 3
            while time.monotonic() < deadline:
                try:
                    picture = await asyncio.wait_for(frame(), 0.7)
                except TimeoutError:
                    break
            Path(args.output).write_bytes(picture)
            print("gui_note_readback", True)
        await ws.send(json.dumps({"type": "done"}))
    print("control_flow_ms", round((time.perf_counter() - started) * 1000))
    print("mode", "developer-directed fixture actions; no model inference")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--pair", action="store_true")
    parser.add_argument("--target", choices=("computer", "browser"), default="computer")
    parser.add_argument("--navigate", help="Public URL to open through the browser control route")
    parser.add_argument("--actions", help="JSON array of input events for the local test fixture")
    parser.add_argument("--expected-note")
    parser.add_argument("--output", default="/tmp/orca-vm-screen.jpg")
    args = parser.parse_args()
    if args.pair:
        pair()
    else:
        asyncio.run(control(args))
