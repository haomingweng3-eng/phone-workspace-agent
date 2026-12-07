"""Development-only planner bridge. A local operator supplies each model turn.

No private ChatGPT endpoint, session token or automatic model API is used.
Requests may contain personal context: keep the SQLite file local and private.
"""
import argparse
import asyncio
import json
import os
from pathlib import Path
import sqlite3
import time
import uuid

from work_agent_sdk.models import Finish, Model, TextDelta, ToolCallDelta


class PlannerQueue:
    def __init__(self, path):
        self.path = Path(path).expanduser().resolve()
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        fd = os.open(self.path, os.O_CREAT | os.O_RDWR, 0o600)
        os.close(fd)
        os.chmod(self.path, 0o600)
        with self.connect() as db:
            db.execute('''CREATE TABLE IF NOT EXISTS requests (
                id TEXT PRIMARY KEY, created REAL NOT NULL,
                state TEXT NOT NULL, request TEXT NOT NULL, response TEXT)''')

    def connect(self):
        return sqlite3.connect(self.path, timeout=10)

    def submit(self, request):
        request_id = uuid.uuid4().hex
        with self.connect() as db:
            db.execute('INSERT INTO requests VALUES (?,?,?,?,NULL)',
                       (request_id, time.time(), 'pending', json.dumps(request, ensure_ascii=False)))
        return request_id

    def pending(self):
        with self.connect() as db:
            return [{'id': x[0], 'created': x[1]} for x in db.execute(
                "SELECT id, created FROM requests WHERE state='pending' ORDER BY created")]

    def read(self, request_id):
        with self.connect() as db:
            row = db.execute('SELECT state, request, response FROM requests WHERE id=?', (request_id,)).fetchone()
        if row is None:
            raise KeyError(request_id)
        return {'state': row[0], 'request': json.loads(row[1]),
                'response': json.loads(row[2]) if row[2] else None}

    def answer(self, request_id, response):
        if not isinstance(response.get('text', ''), str):
            raise ValueError('text must be a string')
        for call in response.get('tool_calls', []):
            if not isinstance(call.get('name'), str) or not isinstance(call.get('args', {}), dict):
                raise ValueError('tool_calls require name and an args object')
        with self.connect() as db:
            changed = db.execute("UPDATE requests SET state='answered',response=? WHERE id=? AND state='pending'",
                                 (json.dumps(response, ensure_ascii=False), request_id)).rowcount
            if changed != 1:
                raise ValueError('Request is no longer pending')

    def finish(self, request_id, state):
        with self.connect() as db:
            db.execute("UPDATE requests SET state=? WHERE id=? AND state IN ('pending','answered')",
                       (state, request_id))


class AssistedPlanner(Model):
    def __init__(self, queue, timeout=600):
        super().__init__('development-assisted-planner', max_retries=0)
        self.queue = queue
        self.timeout = timeout

    async def stream(self, request):
        request_id = self.queue.submit(request.model_dump(mode='json', exclude={'model'}))
        completed = False
        try:
            if not any(m.role == 'assistant' and '开发协作模式：' in m.text for m in request.messages):
                yield TextDelta(text='开发协作模式：由演示助手协助规划。\n\n')
            deadline = time.monotonic() + self.timeout
            while time.monotonic() < deadline:
                row = self.queue.read(request_id)
                if row['state'] == 'answered':
                    response = row['response']
                    if response.get('text'):
                        yield TextDelta(text=response['text'])
                    calls = response.get('tool_calls', [])
                    for index, call in enumerate(calls):
                        yield ToolCallDelta(index=index, id='operator_'+uuid.uuid4().hex,
                                            name=call['name'], args=call.get('args', {}))
                    completed = True
                    self.queue.finish(request_id, 'consumed')
                    yield Finish(stop_reason='tool_calls' if calls else 'stop')
                    return
                await asyncio.sleep(0.2)
            raise TimeoutError('The development operator did not respond within ten minutes')
        finally:
            if not completed:
                self.queue.finish(request_id, 'cancelled')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--queue', default=os.environ.get('ORCA_PLANNER_QUEUE', '/tmp/orca-assisted/planner.db'))
    parser.add_argument('action', choices=['pending', 'read', 'answer'])
    parser.add_argument('request_id', nargs='?')
    parser.add_argument('--response-file')
    args = parser.parse_args()
    queue = PlannerQueue(args.queue)
    if args.action == 'pending':
        print(json.dumps(queue.pending(), ensure_ascii=False, indent=2))
    elif args.action == 'read':
        print(json.dumps(queue.read(args.request_id), ensure_ascii=False, indent=2))
    else:
        queue.answer(args.request_id, json.loads(Path(args.response_file).read_text()))
        print('answered')


if __name__ == '__main__':
    main()
