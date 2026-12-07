"""Synthetic multi-document scenario through the real UI; planner supplied live.

Start assisted_demo_server. This script submits the request and waits while
an operator reads the planner queue and supplies actual tool decisions.
"""
import asyncio
import json
import re
from pathlib import Path
from playwright.async_api import async_playwright

async def main():
    login=json.loads(Path('/tmp/orca-ui-probe-login.json').read_text())
    async with async_playwright() as p:
        browser=await p.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
        page=await browser.new_page(viewport={'width':1100,'height':820},ignore_https_errors=True)
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        await page.goto('https://127.0.0.1:18443',wait_until='domcontentloaded')
        await page.locator('flt-glass-pane').wait_for(state='attached')
        await page.get_by_role('button',name='Enable accessibility').dispatch_event('click')
        for label,value in [('Email',login['email']),('Password',login['password'])]:
            field=page.locator('[data-semantics-role="text-field"][aria-label="'+label+'"]')
            await field.click()
            await page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
            await field.fill(value)
        await page.get_by_role('button',name=re.compile('^Sign in')).click()
        await page.get_by_role('button',name='New chat',exact=True).click()
        await page.get_by_role('button',name='Attach files',exact=True).click()
        await page.wait_for_timeout(400)
        async with page.expect_file_chooser() as chooser:
            await page.get_by_role('button',name=re.compile('^Files')).click()
        picker=await chooser.value
        assert picker.is_multiple(), 'The document picker must support multiple materials'
        await picker.set_files([str(Path(__file__).parent/'fixtures/orca-assisted-notice.txt'),str(Path(__file__).parent/'fixtures/orca-assisted-team.txt')])
        await page.get_by_role('button',name=re.compile('^orca-assisted-notice')).wait_for()
        await page.get_by_role('button',name=re.compile('^orca-assisted-team')).wait_for()
        await page.set_viewport_size({'width':390,'height':844})
        field=page.locator('[data-semantics-role="text-field"]').first
        await field.click()
        await page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
        await field.fill('合并这两份材料，整理12月10日展示前的待办、负责人和时间冲突；生成准备清单和给老师的邮件草稿，收件人未知请标为待确认，不要发送。')
        await page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
        async with page.expect_response(lambda r:r.url.endswith('/messages') and r.request.method=='POST') as submitted:
            await page.get_by_role('button',name='Send',exact=True).click()
        response=await submitted.value
        assert response.status==200
        chat_id=response.url.split('/chats/')[1].split('/')[0]
        Path('/tmp/orca-assisted-ui-chat.json').write_text(json.dumps({'chat_id':chat_id}))
        print('submitted_assisted_task',chat_id,flush=True)
        await page.get_by_role('button',name=re.compile('^Open preparation-checklist')).wait_for(timeout=240000)
        await page.get_by_role('button',name=re.compile('^Open teacher-email-draft')).wait_for(timeout=240000)
        await page.get_by_role('button',name='Stop',exact=True).wait_for(state='hidden',timeout=240000)
        await page.screenshot(path='/tmp/orca-assisted-mobile.png')
        downloaded=[]
        for prefix in ['preparation-checklist','teacher-email-draft']:
            async with page.expect_download() as info:
                await page.get_by_role('button',name=re.compile('^Open '+prefix)).last.click()
            dl=await info.value
            data=Path(await dl.path()).read_text()
            Path('/tmp/orca-assisted-'+prefix+'.md').write_text(data)
            downloaded.append({'file':prefix,'bytes':len(data.encode())})
        assert not errors,errors
        print(json.dumps({'files':downloaded,'page_errors':errors,'model_api_called':False}),flush=True)
        await browser.close()
asyncio.run(main())
