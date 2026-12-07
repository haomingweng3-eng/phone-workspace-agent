"""Local OpenMuse registration/restoration probe. No model calls; test accounts only."""
import asyncio,json,secrets,time,re
from pathlib import Path
from playwright.async_api import async_playwright
async def main():
 async with async_playwright() as p:
  browser=await p.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
  page=await browser.new_page(viewport={'width':1100,'height':820})
  errors=[]
  page.on('pageerror',lambda e:errors.append(str(e)))
  page.on('console',lambda m: print('console',m.type,m.text))
  page.on('requestfailed',lambda r: print('request_failed',r.url.split('?')[0],r.failure))
  await page.goto('http://127.0.0.1:18871',wait_until='networkidle')
  try:
   await page.locator('flt-glass-pane').wait_for(state='attached',timeout=30000)
  except Exception as e: print('render_wait',str(e))
  await page.screenshot(path='/tmp/orca-openmuse-login.png')
  print('title',await page.title())
  print('semantics',await page.locator('body').inner_text())
  print('accessibility_count',await page.get_by_role('button',name='Enable accessibility').count())
  if await page.get_by_role('button',name='Enable accessibility').count():
   await page.get_by_role('button',name='Enable accessibility').dispatch_event('click')
  await page.get_by_role('textbox').first.wait_for(timeout=20000)
  print('rendered',await page.locator('body').inner_text())
  print('textboxes', await page.get_by_role('textbox').count())
  await page.screenshot(path='/tmp/orca-openmuse-login.png')
  await page.get_by_text('New here? Create an account',exact=True).click()
  await page.get_by_role('textbox').nth(2).wait_for()
  email='ui-'+secrets.token_hex(4)+'@local.example'
  password=secrets.token_urlsafe(18)
  for label,value in [('Name','Orca Demo'),('Email',email),('Password (8+ characters)',password)]:
   await page.locator('[data-semantics-role="text-field"][aria-label="'+label+'"]').click()
   # Flutter connects the semantic input asynchronously after focus changes.
   await page.evaluate('() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))')
   editor=page.locator('[data-semantics-role="text-field"][aria-label="'+label+'"]')
   await editor.fill(value)
   await page.evaluate('() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))')
  print('register_buttons',await page.get_by_role('button').all_text_contents())
  await page.screenshot(path='/tmp/orca-openmuse-register.png')
  started=time.perf_counter()
  async with page.expect_response(lambda r:r.url.endswith('/api/auth/register')) as response:
   await page.get_by_role('button',name=re.compile(r'^Create account')).click()
  registration=await response.value
  assert registration.status==200
  sent=registration.request.post_data_json
  assert sent['email']==email, 'UI lost email input characters'
  assert sent['password']==password, 'UI lost password input characters'
  token=(await registration.json())['token']
  print('register_status',registration.status)
  await page.get_by_role('textbox').first.wait_for(timeout=20000)
  print('after_register',await page.locator('body').inner_text())
  await page.screenshot(path='/tmp/orca-openmuse-chat.png')
  print('register_to_chat_ms',round((time.perf_counter()-started)*1000))
  await page.reload(wait_until='networkidle')
  await page.locator('flt-glass-pane').wait_for(state='attached')
  if await page.get_by_role('button',name='Enable accessibility').count():
   await page.get_by_role('button',name='Enable accessibility').dispatch_event('click')
  await page.get_by_role('textbox').first.wait_for(timeout=20000)
  print('after_reload',await page.locator('body').inner_text())
  await page.set_viewport_size({'width':390,'height':844})
  await page.screenshot(path='/tmp/orca-openmuse-mobile-chat.png')
  print('mobile_chat_text',await page.locator('body').inner_text())
  assert not errors,errors
  print('page_errors',json.dumps(errors))
  logout=await page.request.post('http://127.0.0.1:18870/api/auth/logout',headers={'Authorization':'Bearer '+token})
  assert logout.status==200
  print('probe_session_revoked',True)
  await browser.close()
asyncio.run(main())
