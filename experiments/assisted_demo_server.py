"""OpenMuse development demo: real operator decisions, real SDK tool execution."""
import os
from pathlib import Path
import sys
os.environ.setdefault('OPENMUSE_FILES_ONLY', 'true')
sys.path.insert(0, str(Path.cwd() / 'examples/showcase/openmuse/server'))
import main as upstream
from openmuse.relay import Relay
from assisted_planner import AssistedPlanner, PlannerQueue

queue = PlannerQueue(os.environ.get('ORCA_PLANNER_QUEUE', '/tmp/orca-assisted/planner.db'))
upstream.make_model = lambda settings: AssistedPlanner(queue)

async def literal_title(self, chat_id, user_id, first_text):
    self.state.db.rename_chat(chat_id, first_text[:28], titled=True)
    self.notify(user_id, 'chats')

Relay._make_title = literal_title
app = upstream.app
