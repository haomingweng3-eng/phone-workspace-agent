"""Real HTTP/SSE attachment-to-workspace-to-chat transport probe, no AI claim.

Requires file_delivery_probe_server on port 18870, and the already paired
test account stored by probe_lima_remote_control.py. Never prints credentials.
"""
import hashlib
import json
from pathlib import Path
import secrets
import time

import httpx

state = json.loads(Path("/tmp/orca-vm-probe-session.json").read_text())
headers = {"Authorization": "Bearer " + state["token"]}
payload = ("文件链路联调，不是模型生成结果。\n随机标记：" + secrets.token_hex(12)).encode()
with httpx.Client(base_url="http://127.0.0.1:18870", headers=headers, trust_env=False, timeout=45) as api:
    response = api.post("/api/chats", json={"title": "固定工具计划：附件真实回传"})
    response.raise_for_status()
    chat_id = response.json()["id"]
    started = time.perf_counter()
    response = api.post("/api/uploads", files={"file": ("transport-probe.txt", payload, "text/plain")})
    response.raise_for_status()
    source_id = response.json()["id"]
    response = api.post(f"/api/chats/{chat_id}/messages", json={
        "text": "[FILE_DELIVERY_PROBE] 文件联调：把附件原样返回，不进行 AI 分析。",
        "attachments": [source_id],
    })
    response.raise_for_status()
    output_id = None
    with api.stream("GET", f"/api/chats/{chat_id}/stream") as response:
        response.raise_for_status()
        for line in response.iter_lines():
            if time.perf_counter() - started > 45:
                raise TimeoutError("File delivery did not complete in the test deadline")
            if not line.startswith("data:"):
                continue
            event = json.loads(line[5:])
            if event.get("error"):
                raise RuntimeError(event["error"])
            messages = event.get("messages", [])
            if event.get("message"):
                messages.append(event["message"])
            for message in messages:
                if message.get("kind") == "openmuse.file":
                    output_id = message["data"]["id"]
            if output_id:
                break
    assert output_id and output_id != source_id, "No independently shared output file"
    downloaded = api.get(f"/api/uploads/{output_id}")
    downloaded.raise_for_status()
    assert downloaded.content == payload, "Download differs from uploaded bytes"
    rejected = httpx.get("http://127.0.0.1:18870/api/uploads/" + output_id, trust_env=False)
    assert rejected.status_code in (401, 403, 404)
    print(json.dumps({
        "upload_to_verified_download_ms": round((time.perf_counter() - started) * 1000),
        "sha256": hashlib.sha256(payload).hexdigest(), "bytes": len(payload),
        "separate_output_file": True, "unauthenticated_download_rejected": True,
        "mode": "fixed tool plan, no model API",
    }))
    Path("/tmp/orca-file-delivery-probe-result.json").write_text(json.dumps({"chat_id": chat_id, "output_id": output_id}))
