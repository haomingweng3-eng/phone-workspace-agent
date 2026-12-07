"""Real mobile-sized Flutter approval -> Lima SRT -> ZIP delivery.

Planner/tool calls are explicit test inputs, not a model benchmark. Uses the
isolated --sandbox service on 18872 and /tmp/orca-sandbox/session.json.
"""
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import time
import zipfile

import httpx
from playwright.sync_api import sync_playwright
from assisted_planner import PlannerQueue

queue=PlannerQueue('/tmp/orca-sandbox/planner.db')
state=json.loads(Path('/tmp/orca-sandbox/session.json').read_text())
root=Path('/tmp/orca-sandbox')
SCRIPT='''import csv,json,zipfile
from decimal import Decimal,InvalidOperation
from pathlib import Path
rows=list(csv.DictReader(Path("费用.csv").open(encoding="utf-8")))
known=Decimal(0);unknown=[]
for row in rows:
 try:known+=Decimal(row["金额"])
 except InvalidOperation:unknown.append(row["项目"])
result={"known_total":str(known),"limit":1200,"known_over_budget":str(max(Decimal(0),known-1200)),"unknown_items":unknown,"final_total_confirmed":not unknown}
out=Path("预算分析");out.mkdir(exist_ok=True)
(out/"汇总.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
(out/"明细.csv").write_bytes(Path("费用.csv").read_bytes())
(out/"待办.md").write_text("# 经费核对\\n\\n已知金额"+str(known)+"元，预算上限1200元。\\n待确认项目："+"、".join(unknown)+"。最终总额尚未确认。\\n",encoding="utf-8")
with zipfile.ZipFile("预算分析结果.zip","w",zipfile.ZIP_DEFLATED) as z:
 for f in sorted(out.iterdir()):z.write(f,f.name)
print(json.dumps(result,ensure_ascii=False))
'''
CSV='项目,金额\n海报,150\n材料,480\n交通,100\n打印,120\n展架,400\n备用电源,待确认\n'


def guest_zip():
    return subprocess.check_output(['limactl','shell','--workdir=/tmp','orca-workspace','python3','-c',
        'from pathlib import Path;import sys;p=Path.home()/"orca-sandbox-workspace/预算分析结果.zip";sys.stdout.buffer.write(p.read_bytes() if p.exists() else b"")'])


def next_plan(page):
    deadline=time.monotonic()+30
    while time.monotonic()<deadline:
        pending=queue.pending()
        if pending:
            assert len(pending)==1,pending
            item=pending[0]['id'];return item,queue.read(item)['request']
        page.wait_for_timeout(70)
    raise TimeoutError('No planning request')


assert not queue.pending()
assert not guest_zip(),'Use a fresh isolated workspace for the approval proof'
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
    page=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
    errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
    page.goto('http://127.0.0.1:18872',wait_until='domcontentloaded')
    page.locator('flt-glass-pane').wait_for(state='attached')
    page.get_by_role('button',name='Enable accessibility').dispatch_event('click')
    for label,value in [('Email',state['email']),('Password',state['password'])]:
        field=page.locator('[data-semantics-role="text-field"][aria-label="'+label+'"]');field.click()
        page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');field.fill(value)
    page.get_by_role('button',name=re.compile('^Sign in')).click()
    page.get_by_role('button',name='New chat',exact=True).click()
    def send(text):
        field=page.locator('[data-semantics-role="text-field"]:not([disabled])').first
        field.click();page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');field.fill(text)
        page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
        with page.expect_response(lambda r:r.url.endswith('/messages') and r.request.method=='POST') as info:
            page.get_by_role('button',name='Send',exact=True).click()
        response=info.value;assert response.status==200
        return response.url.split('/chats/')[1].split('/')[0]
    chat=send('分析这份经费：海报150、材料480、交通100、打印120、展架400元，备用电源金额待确认；预算上限1200元。请用脚本生成明细、汇总和待办，打包给我，运行命令前让我确认。')
    request_id,request=next_plan(page);assert any(t['name']=='shell' for t in request['tools'])
    queue.answer(request_id,{'text':'我会整理CSV与分析脚本，运行前请你确认。','tool_calls':[
        {'name':'save_document','args':{'path':'费用.csv','content':CSV}},
        {'name':'save_document','args':{'path':'预算分析.py','content':SCRIPT}}]})
    request_id,request=next_plan(page)
    assert all(not m.get('error') for m in [m for m in request['messages'] if m['role']=='tool'][-2:])
    queue.answer(request_id,{'tool_calls':[{'name':'shell','args':{'command':'python3 预算分析.py'}}]})
    page.get_by_role('button',name=re.compile('^Deny')).wait_for(timeout=30000)
    assert not guest_zip()
    page.get_by_role('button',name=re.compile('^Deny')).click()
    request_id,request=next_plan(page);denied=[m for m in request['messages'] if m['role']=='tool'][-1]
    assert denied.get('error') and 'approve' in str(denied).lower(),denied
    assert not guest_zip()
    queue.answer(request_id,{'text':'已拒绝运行，分析脚本没有执行，也没有生成结果包。'})
    page.get_by_role('button',name='Stop',exact=True).wait_for(state='hidden')
    send('现在请重新提出运行同一个分析脚本，我会在卡片中批准。')
    request_id,request=next_plan(page)
    queue.answer(request_id,{'tool_calls':[{'name':'shell','args':{'command':'python3 预算分析.py'}}]})
    page.get_by_role('button',name=re.compile('^Approve')).wait_for(timeout=30000)
    assert not guest_zip()
    page.screenshot(path=str(root/'shell-approval-mobile.png'))
    page.get_by_role('button',name=re.compile('^Approve')).click()
    request_id,request=next_plan(page);executed=[m for m in request['messages'] if m['role']=='tool'][-1]
    print('approved_shell_tool',str(executed)[:2200],flush=True)
    assert not executed.get('error'),executed
    data=guest_zip();assert data
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        summary=json.loads(archive.read('汇总.json'))
    assert summary['known_total']=='1250' and summary['known_over_budget']=='50'
    assert summary['unknown_items']==['备用电源'] and not summary['final_total_confirmed']
    queue.answer(request_id,{'tool_calls':[{'name':'share_file','args':{'path':'预算分析结果.zip'}}]})
    request_id,request=next_plan(page)
    assert not [m for m in request['messages'] if m['role']=='tool'][-1].get('error')
    queue.answer(request_id,{'text':'脚本已执行：已知费用1250元，已超预算50元；备用电源仍待确认。明细、汇总和待办已打包，可直接下载。'})
    artifact=page.get_by_role('button',name=re.compile('^Open 预算分析结果'))
    artifact.wait_for();page.get_by_role('button',name='Stop',exact=True).wait_for(state='hidden')
    with page.expect_download() as info:artifact.click()
    downloaded=Path(info.value.path()).read_bytes();assert downloaded==data
    (root/'预算分析结果.zip').write_bytes(downloaded)
    page.screenshot(path=str(root/'shell-delivered-mobile.png'))
    assert not errors,errors
    result={'isolated_sandbox_profile':True,'real_mobile_sized_flutter_page':True,'rejection_no_command_artifact':True,
        'artifact_absent_before_approval':True,'approved_shell_executed_in_lima_srt':True,
        'zip_download_matches_guest':True,'summary':summary,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),
        'page_errors':errors,'planning':'explicit integration test inputs','model_api_called':False,'physical_phone_tested':False}
    (root/'shell-approval-result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print(json.dumps(result,ensure_ascii=False),flush=True)
    browser.close()
