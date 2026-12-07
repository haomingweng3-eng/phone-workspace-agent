"""OpenMuse development demo: real operator decisions, real SDK tool execution."""
import os
from pathlib import Path
import sys
from typing import Annotated

sys.path.insert(0, str(Path.cwd() / 'examples/showcase/openmuse/server'))
from pydantic import Field
from work_agent_sdk import NoSandbox, tool
import main as upstream
from openmuse import resources
from openmuse.relay import Relay
from assisted_planner import AssistedPlanner, PlannerQueue

queue = PlannerQueue(os.environ.get('ORCA_PLANNER_QUEUE', '/tmp/orca-assisted/planner.db'))
upstream.make_model = lambda settings: AssistedPlanner(queue)
original_workspace = resources.workspace_for
resources.workspace_for = lambda user, settings: original_workspace(user, settings).model_copy(
    update={'sandbox': NoSandbox()})  # direct scoped file channel; commands stay disabled on device


@tool(description='Read a UTF-8 text document from the workspace.', requires=['workspace'])
async def read_document(ctx, path: Annotated[str, Field(description='Relative workspace path')]) -> str:
    return (await ctx.workspace.files.read_file(path, 1024*1024)).decode('utf-8')


@tool(description='Save a UTF-8 text or Markdown document in the workspace. Use share_file afterwards to deliver it.', requires=['workspace'])
async def save_document(ctx, path: Annotated[str, Field(description='Relative workspace path')], content: str) -> str:
    await ctx.workspace.files.write(path, content.encode('utf-8'))
    saved = await ctx.workspace.files.read_file(path, 1024*1024)
    if saved.decode('utf-8') != content:
        raise RuntimeError('Saved document did not match the intended content')
    return f'Saved and read back {len(saved)} bytes: {path}'


original_agent = upstream.build_agent

def build_agent(settings, model):
    agent = original_agent(settings, model)
    agent.tools.extend([read_document, save_document])
    return agent

upstream.build_agent = build_agent

async def literal_title(self, chat_id, user_id, first_text):
    self.state.db.rename_chat(chat_id, first_text[:28], titled=True)
    self.notify(user_id, 'chats')

Relay._make_title = literal_title
app = upstream.app
