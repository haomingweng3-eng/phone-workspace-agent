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


for name in subprocess.check_output(["git", "ls-files"], cwd=repo, text=True).splitlines():
    add(repo / name, "project/" + name)

upstream_revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=sdk, text=True).strip()
assert upstream_revision == "b6185c674266d7d755330583a1297efa284feeb6", upstream_revision
for name in subprocess.check_output(["git", "ls-files"], cwd=sdk, text=True).splitlines():
    allowed = name.startswith("work_agent_sdk/") or name.startswith("examples/showcase/openmuse/")
    allowed = allowed or name in ("pyproject.toml", "README.md", "LICENSE")
    if allowed and not Path(name).name.startswith(".env"):
        add(sdk / name, "upstream/WorkAgentSDK/" + name)
add(sdk / "work_agent_sdk/browser/driver/images.py", "upstream/WorkAgentSDK/work_agent_sdk/browser/driver/images.py")
app = sdk / "examples/showcase/openmuse/app"
for name in ("lib/glass/assistant_avatar.dart", "lib/models/assistant_status.dart", "test/assistant_status_test.dart"):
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
readme = """语指事成 · 第一阶段审查包

先读 project/docs/GEMINI_REVIEW_HANDOFF.md。
这是执行与文件交付基础版，固定工具计划，尚未接真实模型 API。
上游 OpenMuse/WorkAgentSDK 为 Apache-2.0；许可证在 upstream/WorkAgentSDK/LICENSE。
upstream 目录是固定上游版本加已记录补丁的当前源码快照，不是 Muse/Grok Bot 内部源码。

可运行的网页在 upstream/WorkAgentSDK/examples/showcase/openmuse/app/build/web。
在该目录执行 python3 -m http.server 18871 --bind 127.0.0.1，可查看登录页。
完整功能还需 Python 后端与已配对执行设备，参阅交接文档。
包内不含测试账号、token、模型密钥或 VM 磁盘；不是跨电脑开箱即用安装包。
本机测试登录凭据另存在 /tmp/orca-ui-probe-login.json，不要上传给外部审查员。
MANIFEST.json 包含各文件 SHA-256，可用于核对快照。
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
