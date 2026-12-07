"""Test-only real Flutter UI upload/send/restore/download exercise.

Requires isolated test credentials in /tmp/orca-ui-probe-login.json and an
already paired guest. Uses the fixed-plan server; no model API calls.
The Files tile uses a screenshot-derived coordinate at 1100x820 because the
current Flutter modal exposes only its scrim to accessibility automation.
"""
import asyncio,json,re,httpx,hashlib,time,os
from pathlib import Path
from playwright.async_api import async_playwright
async def main():
 login=json.loads(Path('/tmp/orca-ui-probe-login.json').read_text())
 state=json.loads(Path('/tmp/orca-vm-probe-session.json').read_text())
 async with async_playwright() as p:
  browser=await p.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
  page=await browser.new_page(viewport={'width':1100,'height':820},ignore_https_errors=True)
  errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  async def ready():
   await page.locator('flt-glass-pane').wait_for(state='attached')
   placeholder=page.get_by_role('button',name='Enable accessibility')
   if await placeholder.count():await placeholder.dispatch_event('click')
   await page.get_by_role('textbox').first.wait_for()
  await page.goto(os.environ.get('ORCA_UI_URL','http://127.0.0.1:18870'),wait_until='networkidle');await ready()
  for label,value in [('Email',login['email']),('Password',login['password'])]:
   field=page.locator('[data-semantics-role="text-field"][aria-label="'+label+'"]')
   await field.click();await page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
   await field.fill(value);await page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
  async with page.expect_response(lambda r:r.url.endswith('/api/auth/login')) as response:
   await page.get_by_role('button',name=re.compile('^Sign in')).click()
  assert (await response.value).status==200
  await page.get_by_role('button',name='New chat',exact=True).click()
  await page.get_by_role('button',name='Attach files',exact=True).click()
  await page.evaluate('()=>new Promise(r=>setTimeout(r,400))')
  async with page.expect_file_chooser() as chooser:
   await page.mouse.click(700,750)
  payload='界面真实上传验证\n随机标记：'+str(time.time_ns())
  async with page.expect_response(lambda r:r.url.endswith('/api/uploads') and r.request.method=='POST') as upload:
   await (await chooser.value).set_files({'name':'ui-review-note.txt','mimeType':'text/plain','buffer':payload.encode()})
  assert (await upload.value).status==200
  field=page.locator('[data-semantics-role="text-field"]').first
  await field.click();await page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
  await field.fill('[FILE_DELIVERY_PROBE] 原样回传附件；固定工具计划，不做 AI 分析。')
  await page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
  started=time.perf_counter()
  async with page.expect_response(lambda r:r.url.endswith('/messages') and r.request.method=='POST') as submitted:
   await page.get_by_role('button',name='Send',exact=True).click()
  sent=await submitted.value
  assert sent.status==200
  assert sent.request.post_data_json['text'].startswith('[FILE_DELIVERY_PROBE]')
  assert len(sent.request.post_data_json['attachments'])==1
  chat_id=sent.url.split('/chats/')[1].split('/')[0]
  with httpx.Client(base_url='http://127.0.0.1:18870',trust_env=False) as api:
   api.patch('/api/chats/'+chat_id,headers={'Authorization':'Bearer '+state['token']},json={'title':'文件交付联调 · 固定计划'}).raise_for_status()
  print('ui_submit_status',sent.status)
  await page.get_by_text('联调文件：原始附件回传，非 AI 生成',exact=False).first.wait_for(timeout=20000)
  print('chat_body',await page.locator('body').inner_text())
  await page.screenshot(path='/tmp/orca-ui-delivery-desktop.png')
  await page.reload(wait_until='networkidle');await ready()
  if not await page.get_by_text('联调文件：原始附件回传，非 AI 生成',exact=False).count():
   await page.get_by_role('button',name=re.compile('^文件交付联调')).first.click()
  await page.get_by_text('联调文件：原始附件回传，非 AI 生成',exact=False).first.wait_for()
  print('after_reload',await page.locator('body').inner_text())
  await page.screenshot(path='/tmp/orca-ui-delivery-reload.png')
  await page.set_viewport_size({'width':390,'height':844})
  await page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
  await page.screenshot(path='/tmp/orca-ui-delivery-mobile.png')
  file_button=page.get_by_role('button',name=re.compile('^Open ui-review-note-'))
  async with page.expect_download(timeout=15000) as info:
   await file_button.last.click()
  download=await info.value
  downloaded=Path(await download.path()).read_bytes()
  assert downloaded==payload.encode()
  print('ui_submit_to_download_ms',round((time.perf_counter()-started)*1000))
  print('ui_file_download_bytes',len(downloaded))
  print('ui_file_download_sha256',hashlib.sha256(downloaded).hexdigest())
  print('page_errors',errors)
  assert not errors
  await browser.close()
asyncio.run(main())
