"""High-signal integration check of the real native document tool boundary.

Uses the live assisted backend, real paired device, and isolated test account.
No model API. Planner decisions are explicit test inputs, not AI evaluation.
"""
import json
from pathlib import Path
import time
import httpx
from assisted_planner import PlannerQueue

queue=PlannerQueue('/tmp/orca-assisted/planner.db')
state=json.loads(Path('/tmp/orca-vm-probe-session.json').read_text())
headers={'Authorization':'Bearer '+state['token']}
assert not queue.pending(), 'Finish the current operator request first'

def next_request():
    deadline=time.monotonic()+15
    while time.monotonic()<deadline:
        pending=queue.pending()
        if pending:
            assert len(pending)==1
            return pending[0]['id'],queue.read(pending[0]['id'])['request']
        time.sleep(.1)
    raise TimeoutError('No planner request')

def last_tool(request):
    return [m for m in request['messages'] if m['role']=='tool'][-1]

with httpx.Client(base_url='http://127.0.0.1:18870',headers=headers,trust_env=False,timeout=20) as api:
    api.patch('/api/me/settings',json={'workspace':True}).raise_for_status()
    chat=api.post('/api/chats',json={'title':'原生文档工具·权限验证'}).json()['id']
    api.post(f'/api/chats/{chat}/messages',json={'text':'原生文档接口联调：写入并读回测试文件。'}).raise_for_status()
    request_id,request=next_request()
    names={t['name'] for t in request['tools']}
    assert {'read_document','save_document','share_file'}.issubset(names)
    assert 'shell' not in names and 'shell_input' not in names
    content='native-document-tool-'+str(time.time_ns())
    queue.answer(request_id,{'tool_calls':[{'name':'save_document','args':{'path':'native-document-probe.txt','content':content}}]})
    request_id,request=next_request()
    saved=last_tool(request)
    assert not saved.get('error'),saved
    queue.answer(request_id,{'tool_calls':[{'name':'read_document','args':{'path':'native-document-probe.txt'}}]})
    request_id,request=next_request()
    read=last_tool(request)
    assert not read.get('error') and ''.join(x.get('text','') for x in read['content'])==content
    queue.answer(request_id,{'text':'原生文档写入与读回通过。'})
    try:
        api.patch('/api/me/settings',json={'workspace':False}).raise_for_status()
        api.post(f'/api/chats/{chat}/messages',json={'text':'关闭文件工作区后的能力检查。'}).raise_for_status()
        request_id,request=next_request()
        off_names={t['name'] for t in request['tools']}
        assert not {'read_document','save_document','share_file','shell','shell_input'} & off_names
        queue.answer(request_id,{'text':'工作区已关闭，文档工具不可用。'})
    finally:
        api.patch('/api/me/settings',json={'workspace':True}).raise_for_status()
    result={'formal_native_tools_registered':True,'real_device_write_read_match':True,
            'files_only_hides_commands':True,'workspace_off_hides_document_tools':True,
            'workspace_setting_restored':True,'model_api_called':False}
    Path('/tmp/orca-native-document-result.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result))
