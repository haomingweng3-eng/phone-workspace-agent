"""Exercise real device + browser + planning shutdown, restart and saved files.

Requires the prepared isolated test account/guest. Owns the demo listener while
running. Planner responses below are explicit test inputs, not an AI benchmark.
"""
import hashlib
import json
import os
from pathlib import Path
import signal
import sqlite3
import subprocess
import sys
import time

import httpx
import re
from playwright.sync_api import sync_playwright
from assisted_planner import PlannerQueue

repo=Path(__file__).resolve().parents[1]
data_dir=Path('/tmp/orca-vm-demo')
state=json.loads(Path('/tmp/orca-vm-probe-session.json').read_text())
headers={'Authorization':'Bearer '+state['token']}
queue=PlannerQueue('/tmp/orca-assisted/planner.db')
env=os.environ.copy()
env['OPENMUSE_BROWSER_PRIVATE_HOSTS']='muse.ai,docs.grok.com'
env['WORK_AGENT_BROWSER_IMAGE_FORMAT']='png'
command=[sys.executable,str(repo/'experiments/run_demo.py'),'--data-dir',str(data_dir),
         '--host','0.0.0.0','--tls-cert','/tmp/orca-demo-tls/cert.pem',
         '--tls-key','/tmp/orca-demo-tls/key.pem','--public-url','http://host.lima.internal:18870']
log_path=Path('/tmp/orca-restart-recovery.log')
log_fd=os.open(log_path,os.O_CREAT|os.O_TRUNC|os.O_WRONLY,0o600)


def wait_until(check,timeout=20):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        try:
            value=check()
            if value:return value
        except (httpx.HTTPError,ConnectionError):
            pass
        time.sleep(.1)
    raise TimeoutError('Condition did not become ready')


def start():
    process=subprocess.Popen(command,cwd=repo,env=env,stdout=log_fd,stderr=subprocess.STDOUT)
    wait_until(lambda: httpx.get('http://127.0.0.1:18870/api/health',trust_env=False,timeout=.4).status_code==200)
    return process


def stop(process):
    began=time.perf_counter()
    process.send_signal(signal.SIGTERM)
    process.wait(timeout=15)
    assert process.returncode==0,process.returncode
    return round((time.perf_counter()-began)*1000)


def next_plan():
    pending=wait_until(queue.pending)
    assert len(pending)==1
    return pending[0]['id'],queue.read(pending[0]['id'])['request']


first_started=time.perf_counter()
server=start()
print('first_server_started',flush=True)
# Start only the test guest's known daemon if it is not already connected.
with httpx.Client(base_url='http://127.0.0.1:18870',headers=headers,trust_env=False,timeout=15) as api:
    if not api.get('/api/device').json().get('info',{}).get('online'):
        guest_code='''from pathlib import Path
import subprocess,os
h=Path.home()
existing=[]
for p in Path('/proc').iterdir():
 if not p.name.isdigit():continue
 try:args=(p/'cmdline').read_bytes().split(b'\\0')
 except (FileNotFoundError,PermissionError,ProcessLookupError):continue
 if b'work_agent_sdk.cli' in args and b'device' in args:existing.append(int(p.name))
assert len(existing)<=1, 'Stop duplicate test daemons before continuing'
if existing:
 print('reuse_test_device_pid',existing[0])
 raise SystemExit(0)
fd=os.open(h/'.openmuse/device-runtime.log',os.O_CREAT|os.O_WRONLY|os.O_APPEND,0o600)
p=subprocess.Popen([str(h/'orca-demo/sdk/.venv/bin/python'),str(h/'orca-demo/start_lima_device.py'),'--browser'],stdin=subprocess.DEVNULL,stdout=fd,stderr=subprocess.STDOUT,start_new_session=True)
print('test_device_pid',p.pid)
'''
        subprocess.run(['limactl','shell','--workdir=/tmp','orca-workspace','python3','-c',guest_code],check=True)
    wait_until(lambda:api.get('/api/device').json().get('info',{}).get('online'),timeout=45)
    for prior in api.get('/api/chats').json()['chats']:
        if prior.get('title')=='重启恢复·真实设备验证':
            api.post('/api/chats/'+prior['id']+'/stop').raise_for_status()
    for item in queue.pending():
        messages=queue.read(item['id'])['request']['messages']
        if any(m.get('role')=='user' and any(c.get('text','').startswith('重启实验：') for c in m.get('content',[])) for m in messages):
            queue.finish(item['id'],'cancelled')
    assert not queue.pending()
    with httpx.Client(http2=True,verify=False,trust_env=False) as tls:
        protocol=tls.get('https://127.0.0.1:18443/api/health').http_version
    assert protocol=='HTTP/1.1',protocol
    first_ready_ms=round((time.perf_counter()-first_started)*1000)
    before={x['id'] for x in api.get('/api/chats').json()['chats']}
    with sqlite3.connect(data_dir/'openmuse.db') as db:
        file_id=db.execute("SELECT id FROM uploads WHERE name='muse-grok-notes.md' ORDER BY created_at DESC LIMIT 1").fetchone()[0]
    original=api.get('/api/uploads/'+file_id);original.raise_for_status();original=original.content
    assert hashlib.sha256(original).hexdigest()=='03af0820172e09f3599b07b48e790c9132aaa7f8eb61dab07c5ae86a27a3089c'
    response=api.post('/api/chats',json={'title':'重启恢复·真实设备验证'});response.raise_for_status();chat=response.json()['id']
    api.post('/api/chats/'+chat+'/messages',json={'text':'重启实验：读取对照笔记并打开测试浏览器，再等待补充要求，不要修改文件。'}).raise_for_status()
    request_id,request=next_plan()
    queue.answer(request_id,{'tool_calls':[{'name':'read_document','args':{'path':'muse-grok-notes.md'}},{'name':'browser_navigate','args':{'url':'about:blank'}}]})
    request_id,request=next_plan()
    tools=[m for m in request['messages'] if m['role']=='tool'][-2:]
    assert {m['tool_name'] for m in tools}=={'read_document','browser_navigate'}
    assert all(not m.get('error') for m in tools),tools
    old_plan=request_id
    playwright=sync_playwright().start()
    browser=playwright.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
    page=browser.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,ignore_https_errors=True)
    page_errors=[]
    page.on('pageerror',lambda e:page_errors.append(str(e)))
    page.goto('https://127.0.0.1:18443',wait_until='domcontentloaded')
    page.locator('flt-glass-pane').wait_for(state='attached')
    page.get_by_role('button',name='Enable accessibility').dispatch_event('click')
    login=json.loads(Path('/tmp/orca-ui-probe-login.json').read_text())
    for label,value in [('Email',login['email']),('Password',login['password'])]:
        field=page.locator('[data-semantics-role="text-field"][aria-label="'+label+'"]')
        field.click()
        page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
        field.fill(value)
    page.get_by_role('button',name=re.compile('^Sign in')).click()
    page.get_by_role('button',name='Chats',exact=True).click()
    page.get_by_role('button',name=re.compile('^重启恢复·真实设备验证')).first.click()
    page.get_by_role('button',name='Stop',exact=True).wait_for()
    page.screenshot(path='/tmp/orca-restart-before.png')
    print('real_browser_file_tools_and_live_ui_waiting',flush=True)
    first_ms=stop(server)
    print('first_shutdown_ms',first_ms,flush=True)
    assert queue.read(old_plan)['state']=='cancelled'
    outage_seconds=18
    page.wait_for_timeout(3500)
    page.get_by_text('正在重新连接…',exact=False).wait_for(timeout=10000)
    page.screenshot(path='/tmp/orca-offline-after-fix.png')
    time.sleep(outage_seconds)
    assert page.get_by_text('正在重新连接…',exact=False).is_visible()
    restart_started=time.perf_counter()
    server=start()
    wait_until(lambda:api.get('/api/device').json().get('info',{}).get('online'),timeout=45)
    assert before.issubset({x['id'] for x in api.get('/api/chats').json()['chats']})
    restored=api.get('/api/uploads/'+file_id);restored.raise_for_status()
    assert restored.content==original
    with sqlite3.connect(data_dir/'openmuse.db') as db:
        run_status=db.execute('SELECT status FROM runs WHERE chat_id=? ORDER BY started_at DESC LIMIT 1',(chat,)).fetchone()[0]
    pending=queue.pending()
    result={'https_protocol':protocol,'initial_device_ready_ms':first_ready_ms,'restart_to_ready_ms':round((time.perf_counter()-restart_started)*1000),'first_shutdown_ms':first_ms,'shutdown_exit_code':0,'authenticated_history_restored':True,
            'prior_file_download_unchanged':True,'device_reconnected':True,
            'old_plan_state':queue.read(old_plan)['state'],'run_status_after_restart':run_status,
            'new_pending_plan_count':len(pending),'model_api_called':False}
    assert len(pending)==1, 'Expected the interrupted model wait to resume once'
    recovered=queue.read(pending[0]['id'])['request']
    recovered_tools=[m for m in recovered['messages'] if m['role']=='tool']
    assert sum(m.get('tool_name')=='read_document' for m in recovered_tools)==1
    assert sum(m.get('tool_name')=='browser_navigate' for m in recovered_tools)==1
    queue.answer(pending[0]['id'],{'text':'服务重启后已接着完成这轮检查：先前的文档与浏览器操作记录都在，原文件未修改。'})
    def completed():
        with sqlite3.connect(data_dir/'openmuse.db') as db:
            row=db.execute('SELECT status FROM runs WHERE chat_id=? ORDER BY started_at DESC LIMIT 1',(chat,)).fetchone()
        return row and row[0]=='completed'
    wait_until(completed)
    page.get_by_role('button',name='Stop',exact=True).wait_for(state='hidden',timeout=20000)
    page.get_by_text('随时可以开始',exact=False).wait_for(timeout=15000)
    result.update({'outage_seconds':outage_seconds,'offline_status_truthful':True,'restart_to_ui_ready_ms':round((time.perf_counter()-restart_started)*1000)})
    page.screenshot(path='/tmp/orca-restart-after.png')
    assert not page_errors,page_errors
    result.update({'resumed_with_prior_tool_context':True,'prior_tools_not_reexecuted':True,
                   'resumed_turn_completed':True,'live_ui_reconnected_without_reload':True,'page_errors':page_errors})
    result['second_shutdown_ms']=stop(server)
    browser.close()
    playwright.stop()
    log_errors=[line for line in log_path.read_text().splitlines() if ' ERROR ' in line or 'Traceback (most recent call last)' in line]
    assert not log_errors,log_errors
    result['server_error_lines']=0
    Path('/tmp/orca-restart-recovery-result.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result),flush=True)
os.close(log_fd)
