"""Package a source-review checkpoint, excluding runtime data and credentials.

Usage: python3 experiments/build_review_bundle.py /absolute/path/output.zip
Requires the adjacent fixed-version WorkAgentSDK checkout and built web app.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import zipfile

repo = Path(__file__).resolve().parents[1]
sdk = repo.parent / "research-sources/WorkAgentSDK"
output = Path(sys.argv[1]).resolve()
output.parent.mkdir(parents=True, exist_ok=True)
entries = {}


def add(path, target):
    if not path.is_file() or path.is_symlink():
        return
    if any(p in ("__pycache__", ".git", ".venv", "node_modules") for p in path.parts):
        raise ValueError("Unexpected runtime path in bundle: " + str(target))
    if path.is_relative_to(sdk / "examples/showcase/openmuse/server/data"):
        raise ValueError("Server database directory must not be packaged")
    entries[str(target)] = path


for name in subprocess.check_output(["git", "ls-files", "-z"], cwd=repo, text=True).rstrip("\0").split("\0"):
    add(repo / name, "project/" + name)

upstream_revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=sdk, text=True).strip()
assert upstream_revision == "b6185c674266d7d755330583a1297efa284feeb6", upstream_revision
for name in subprocess.check_output(["git", "ls-files", "-z"], cwd=sdk, text=True).rstrip("\0").split("\0"):
    allowed = name.startswith("work_agent_sdk/") or name.startswith("examples/showcase/openmuse/")
    allowed = allowed or name in ("pyproject.toml", "README.md", "LICENSE")
    if allowed and not Path(name).name.startswith(".env"):
        add(sdk / name, "upstream/WorkAgentSDK/" + name)
add(sdk / "work_agent_sdk/browser/driver/images.py", "upstream/WorkAgentSDK/work_agent_sdk/browser/driver/images.py")
add(sdk / "examples/showcase/openmuse/server/openmuse/document_tools.py", "upstream/WorkAgentSDK/examples/showcase/openmuse/server/openmuse/document_tools.py")
add(sdk / "examples/showcase/openmuse/server/openmuse/browser_handoff.py", "upstream/WorkAgentSDK/examples/showcase/openmuse/server/openmuse/browser_handoff.py")
add(sdk / "examples/showcase/openmuse/server/openmuse/calendar_tools.py", "upstream/WorkAgentSDK/examples/showcase/openmuse/server/openmuse/calendar_tools.py")
add(sdk / "examples/showcase/openmuse/server/openmuse/mcp_tools.py", "upstream/WorkAgentSDK/examples/showcase/openmuse/server/openmuse/mcp_tools.py")
app = sdk / "examples/showcase/openmuse/app"
for name in ("lib/glass/assistant_avatar.dart", "lib/models/assistant_status.dart", "lib/state/reconnect_policy.dart", "test/assistant_status_test.dart", "lib/utils/calendar_preview.dart", "test/review_semantics_test.dart"):
    add(app / name, "upstream/WorkAgentSDK/examples/showcase/openmuse/app/" + name)
for parent in ("web", "build/web"):
    for path in (app / parent).rglob("*"):
        if path.is_file():
            add(path, "upstream/WorkAgentSDK/examples/showcase/openmuse/app/" + str(path.relative_to(app)))
add(app / "pubspec.lock", "upstream/WorkAgentSDK/examples/showcase/openmuse/app/pubspec.lock")

manifest = {
    "project_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip(),
    "upstream_base_commit": upstream_revision,
    "upstream_local_changes": "included patched current files; see project/experiments/*.patch",
    "model_api_called": False,
    "included": "project docs/scripts/evidence, attributed upstream source and prebuilt web app",
    "excluded": "credentials, account databases, browser profiles, VM disk, virtualenv, node_modules",
    "files": {target: hashlib.sha256(path.read_bytes()).hexdigest() for target, path in entries.items()},
}
readme = """语指事成 · 第三阶段审查包

先读 project/docs/GEMINI_REVIEW_HANDOFF.md。
当前版本：中文对话与审批、Memory/Fetch MCP、Lima图表、日历ICS、接管与后台提醒；仍使用开发协作规划。
规划由当前开发助手逐轮提供；没有接独立模型 API。按最新目标使用本机 Mac + Lima，不租云服务器。
上游 OpenMuse/WorkAgentSDK 为 Apache-2.0；许可证在 upstream/WorkAgentSDK/LICENSE。
upstream 是固定上游加项目补丁，不是 Muse/Grok Bot 内部源码。

网页预构建在 upstream/WorkAgentSDK/examples/showcase/openmuse/app/build/web。
正式联调由同一服务提供 Web/API/SSE/WSS，启动入口 project/experiments/run_demo.py。
单独静态服务只能查看登录页；业务还需后端与已配对执行节点。
包内不含账号、token、模型密钥、私钥、VM 磁盘或 venv。
MANIFEST.json 记录源码版本与每个文件 SHA-256。
"""

with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
    for target, path in entries.items():
        archive.write(path, target)
    archive.writestr("START_HERE.txt", readme)
    archive.writestr("MANIFEST.json", json.dumps(manifest, ensure_ascii=False, indent=2))
with zipfile.ZipFile(output) as archive:
    assert archive.testzip() is None
    for target, digest in manifest["files"].items():
        assert hashlib.sha256(archive.read(target)).hexdigest() == digest
print(json.dumps({"bundle": str(output), "bytes": output.stat().st_size, "files": len(entries),
                  "sha256": hashlib.sha256(output.read_bytes()).hexdigest()}, ensure_ascii=False))
