"""Exercise a follow-up, reload during planning, real download and cancellation.

Requires the existing successful assisted demo chat and a live operator.
"""
import asyncio
import hashlib
import json
from pathlib import Path
import re

from playwright.async_api import async_playwright
from assisted_planner import PlannerQueue

async def main():
    login=json.loads(Path('/tmp/orca-ui-probe-login.json').read_text())
    queue=PlannerQueue('/tmp/orca-assisted/planner.db')
    errors=[]
    async with async_playwright() as p:
        browser=await p.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
        page=await browser.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,ignore_https_errors=True)
        page.on('pageerror',lambda e:errors.append(str(e)))
        async def accessible():
            await page.locator('flt-glass-pane').wait_for(state='attached')
            toggle=page.get_by_role('button',name='Enable accessibility')
            if await toggle.count(): await toggle.dispatch_event('click')
        async def select_chat():
            await page.get_by_role('button',name='Chats',exact=True).click()
            await page.get_by_role('button',name=re.compile('^合并这两份材料')).first.click()
        async def send(text):
            field=page.locator('[data-semantics-role="text-field"]:not([disabled])').first
            await field.click()
            await page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
            await field.fill(text)
            await page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
            async with page.expect_response(lambda r:r.url.endswith('/messages') and r.request.method=='POST') as info:
                await page.get_by_role('button',name='Send',exact=True).click()
            assert (await info.value).status==200
        await page.goto('https://127.0.0.1:18443',wait_until='domcontentloaded')
        await accessible()
        for label,value in [('Email',login['email']),('Password',login['password'])]:
            field=page.locator('[data-semantics-role="text-field"][aria-label="'+label+'"]')
            await field.click()
            await page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
            await field.fill(value)
        await page.get_by_role('button',name=re.compile('^Sign in')).click()
        await select_chat()
        await send('把刚才给老师的邮件缩成100字以内，保留考试冲突和询问出场时间；另存一版，原文件不要覆盖，也不要发送。')
        await page.get_by_role('button',name='Stop',exact=True).wait_for()
        for _ in range(30):
            initial={x['id'] for x in queue.pending()}
            if initial: break
            await asyncio.sleep(.1)
        assert initial,'No live planning request'
        print('followup_submitted',flush=True)
        await page.reload(wait_until='domcontentloaded')
        await accessible()
        await select_chat()
        await page.get_by_role('button',name='Stop',exact=True).wait_for()
        assert initial.issubset({x['id'] for x in queue.pending()}),'Reload replaced or cancelled planning request'
        print('reload_preserved_planning_request',flush=True)
        file=page.get_by_role('button',name=re.compile('^Open teacher-email-short'))
        await file.wait_for(timeout=240000)
        await page.get_by_role('button',name='Stop',exact=True).wait_for(state='hidden',timeout=240000)
        async with page.expect_download() as info:
            await file.click()
        data=Path(await (await info.value).path()).read_bytes()
        Path('/tmp/orca-followup-short.md').write_bytes(data)
        await page.screenshot(path='/tmp/orca-followup-mobile.png')
        print('followup_downloaded',len(data),flush=True)
        await send('为取消按钮测试等待下一步，请暂时不要调用任何工具。')
        await page.get_by_role('button',name='Stop',exact=True).wait_for()
        for _ in range(30):
            pending=queue.pending()
            if pending: break
            await asyncio.sleep(.1)
        assert pending
        ids=[x['id'] for x in pending]
        await page.get_by_role('button',name='Stop',exact=True).click()
        await page.get_by_role('button',name='Stop',exact=True).wait_for(state='hidden')
        for _ in range(30):
            if all(queue.read(x)['state']=='cancelled' for x in ids): break
            await asyncio.sleep(.1)
        assert all(queue.read(x)['state']=='cancelled' for x in ids)
        assert not errors,errors
        result={'followup_downloaded':True,'reload_kept_same_request':True,
                'cancelled_request_rejected':False,'page_errors':errors,
                'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}
        try:
            queue.answer(ids[0],{'text':'This stale reply must not be delivered'})
        except ValueError:
            result['cancelled_request_rejected']=True
        assert result['cancelled_request_rejected']
        Path('/tmp/orca-followup-result.json').write_text(json.dumps(result,indent=2))
        print(json.dumps(result),flush=True)
        await browser.close()

asyncio.run(main())
