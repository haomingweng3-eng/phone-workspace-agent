"""Submit a real public-web research task through the touch-sized Flutter UI.

An operator supplies each planning decision using the local queue. No API key.
"""
import asyncio
import hashlib
import json
from pathlib import Path
import re
from playwright.async_api import async_playwright

async def main():
    login=json.loads(Path('/tmp/orca-ui-probe-login.json').read_text())
    async with async_playwright() as p:
        browser=await p.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
        page=await browser.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,ignore_https_errors=True)
        errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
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
        field=page.locator('[data-semantics-role="text-field"]:not([disabled])').first
        await field.click()
        await page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
        await field.fill('打开Muse和Grok Bot官方说明，比较工作电脑、工具接口和人工接管机制。给我们生成一份简短的架构对照笔记，附上来源链接，并区分官方披露与我们自己的建议。不要登录或发送任何信息。')
        await page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
        async with page.expect_response(lambda r:r.url.endswith('/messages') and r.request.method=='POST') as info:
            await page.get_by_role('button',name='Send',exact=True).click()
        response=await info.value;assert response.status==200
        chat=response.url.split('/chats/')[1].split('/')[0]
        Path('/tmp/orca-web-research-chat.json').write_text(json.dumps({'chat_id':chat}))
        print('web_research_submitted',chat,flush=True)
        file=page.get_by_role('button',name=re.compile('^Open muse-grok-notes'))
        await file.wait_for(timeout=300000)
        await page.get_by_role('button',name='Stop',exact=True).wait_for(state='hidden',timeout=300000)
        await page.screenshot(path='/tmp/orca-web-research-mobile.png')
        async with page.expect_download() as download:
            await file.click()
        data=Path(await (await download.value).path()).read_bytes()
        Path('/tmp/orca-web-research-notes.md').write_bytes(data)
        assert 'https://muse.ai/blog/' in data.decode() and 'https://docs.grok.com/' in data.decode()
        assert not errors,errors
        result={'ui_submission':True,'artifact_downloaded':True,'bytes':len(data),
                'sha256':hashlib.sha256(data).hexdigest(),'page_errors':errors,
                'planning':'live development assistant','model_api_called':False}
        Path('/tmp/orca-web-research-result.json').write_text(json.dumps(result,indent=2))
        print(json.dumps(result),flush=True)
        await browser.close()

asyncio.run(main())
