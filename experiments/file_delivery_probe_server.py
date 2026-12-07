"""TEST ONLY: run the original OpenMuse app with a labelled fixed tool plan.

This adapter copies no business logic and makes no model API calls. Its only
plan is to call the existing share_file tool for an uploaded attachment.
Start from the fixed SDK checkout with uvicorn and this directory as app-dir.
"""
import json
from pathlib import Path
import re
import sys
import uuid

sys.path.insert(0, str(Path.cwd() / "examples/showcase/openmuse/server"))
from work_agent_sdk import NoSandbox
from work_agent_sdk.models import Finish, Model, TextDelta, ToolCallDelta
import main as upstream
from openmuse import resources

MARKER = "[FILE_DELIVERY_PROBE]"
LABEL = "文件链路联调：固定工具计划，未接模型 API。"


class FileDeliveryProbe(Model):
    async def stream(self, request):
        last_user = next((i for i in range(len(request.messages) - 1, -1, -1)
                          if request.messages[i].role == "user" and MARKER in request.messages[i].text), None)
        if last_user is None or MARKER not in request.messages[last_user].text:
            yield TextDelta(text=LABEL + "这里只验证带标记的附件原样交付，不提供 AI 回答。")
            yield Finish(stop_reason="stop")
            return
        if any(m.role == "tool" and m.tool_name == "share_file" for m in request.messages[last_user + 1:]):
            yield TextDelta(text=LABEL + "已调用真实文件交付工具，请打开文件核对；没有进行 AI 内容分析。")
            yield Finish(stop_reason="stop")
            return
        note = request.messages[last_user].text
        match = re.search(r"uploads/[A-Za-z0-9_.-]+", note)
        if match is None:
            yield TextDelta(text=LABEL + "请附上一个测试文本文件。")
            yield Finish(stop_reason="stop")
            return
        yield TextDelta(text=LABEL + "正在从真实工作区回传原始附件。")
        yield ToolCallDelta(index=0, id="probe_" + uuid.uuid4().hex,
                            name="share_file", args=json.dumps({
                                "path": match.group(),
                                "caption": "联调文件：原始附件回传，非 AI 生成",
                            }, ensure_ascii=False))
        yield Finish(stop_reason="tool_calls")


upstream.make_model = lambda settings: FileDeliveryProbe("fixed-file-delivery-probe")
original_workspace_for = resources.workspace_for


def file_only_workspace(user, settings):
    # Device permissions still restrict paths and reject every command. The
    # original SRT file wrapper needs commands, so use the direct file channel
    # for this deliberately file-only transport probe.
    return original_workspace_for(user, settings).model_copy(update={"sandbox": NoSandbox()})


resources.workspace_for = file_only_workspace
app = upstream.app
