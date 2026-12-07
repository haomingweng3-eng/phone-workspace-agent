"""Record a real mobile-sized, live-operator-assisted task; no scripted replies."""
import asyncio,json,re,time,hashlib
from pathlib import Path
from playwright.async_api import async_playwright

base=Path('/tmp/orca-record-story');base.mkdir(exist_ok=True)
fixtures={
'活动通知.txt':'''【演示用模拟材料】学院科普展通知
2026年12月12日14:00—16:30，A楼101教室举办科普展，12:30开始布展。
经费上限1200元。12月10日18:00前提交活动方案与预算。
安排一段5分钟的软件演示，需现场网络；学校通知尚未确认Wi-Fi。
''',
'场地回复.txt':'''【演示用模拟材料】场地方回复
A楼101教室12月12日15:30开始封闭检修，所有人员必须在15:30前离场。
现有通知写活动结束16:30，请主办方协调；场地方尚未同意延长使用。
可免费借用2个展架，须在12月10日17:00前预约。
现场Wi-Fi能否使用尚待网络中心回复。
''',
'小组记录.txt':'''【演示用模拟材料】小组筹备记录
翁：讲解与展示页面；李：设备、网络与录屏；陈：物料和预算。
翁12月12日13:30—15:00考试，不能同时负责开场讲解；替代人选尚未确认。
现有预算：海报150元、材料480元、交通100元、打印120元、购买展架400元。
材料预计12月12日13:30送到，尚未确认能否提前。若要购买展架，仍需确认预算。
所有人可在12月11日19:00参加彩排。尚未向场地方发确认邮件。
'''}
for name,text in fixtures.items():(base/name).write_text(text)

async def main():
 login=json.loads(Path('/tmp/orca-native-probe-session.json').read_text());errors=[];timings={}
 async with async_playwright() as p:
  browser=await p.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
  loginctx=await browser.new_context(ignore_https_errors=True)
  loginpage=await loginctx.new_page()
  async def accessible(page):
   await page.locator('flt-glass-pane').wait_for(state='attached')
   toggle=page.get_by_role('button',name='Enable accessibility')
   if await toggle.count():await toggle.dispatch_event('click')
  async def settle(page):await page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
  await loginpage.goto('https://127.0.0.1:18443',wait_until='domcontentloaded');await accessible(loginpage)
  for label,value in [('Email',login['email']),('Password',login['password'])]:
   f=loginpage.locator('[data-semantics-role="text-field"][aria-label="'+label+'"]');await f.click();await settle(loginpage);await f.fill(value)
  await loginpage.get_by_role('button',name=re.compile('^Sign in')).click()
  await loginpage.get_by_role('button',name='New chat',exact=True).wait_for()
  storage=await loginctx.storage_state()
  ctx=await browser.new_context(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,ignore_https_errors=True,storage_state=storage,record_video_dir=str(base/'video'),record_video_size={'width':390,'height':844})
  page=await ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)))
  await page.goto('https://127.0.0.1:18443',wait_until='domcontentloaded');await accessible(page)
  await page.get_by_role('button',name='New chat',exact=True).click()
  await page.get_by_role('button',name='Attach files',exact=True).click();await page.wait_for_timeout(400)
  async with page.expect_file_chooser() as info:await page.get_by_role('button',name=re.compile('^Files')).click()
  await (await info.value).set_files([str(base/n) for n in fixtures])
  for n in fixtures:await page.get_by_role('button',name=re.compile('^'+re.escape(n[:-4]))).wait_for()
  async def send(text):
   f=page.locator('[data-semantics-role="text-field"]:not([disabled])').first
   await f.click();await settle(page);await f.fill(text);await settle(page)
   async with page.expect_response(lambda r:r.url.endswith('/messages') and r.request.method=='POST') as info:await page.get_by_role('button',name='Send',exact=True).click()
   response=await info.value;assert response.status==200
   return response.url.split('/chats/')[1].split('/')[0]
  start=time.monotonic()
  chat=await send('根据这三份模拟材料，帮我们筹备科普展：核对时间、人员、预算和网络的冲突，计算经费是否超支，列出有负责人的待办。不要擅自改时间或替我们承诺。生成“科普展-执行清单.md”和给场地方的“科普展-沟通草稿.md”，邮件只写草稿。')
  (base/'chat.json').write_text(json.dumps({'chat_id':chat,'submitted_at':time.time()}));print('story_submitted',chat,flush=True)
  names=['科普展-执行清单','科普展-沟通草稿']
  for n in names:await page.get_by_role('button',name=re.compile('^Open '+n)).wait_for(timeout=300000)
  await page.get_by_role('button',name='Stop',exact=True).wait_for(state='hidden',timeout=300000)
  timings['first_turn_submit_to_completion_ms_including_operator_wait']=round((time.monotonic()-start)*1000)
  await page.screenshot(path=str(base/'first-turn.png'))
  downloads={}
  async def download(name):
   async with page.expect_download() as info:await page.get_by_role('button',name=re.compile('^Open '+name)).last.click()
   d=await info.value;data=Path(await d.path()).read_bytes();(base/(name+'.md')).write_bytes(data)
   actual=Path('~/orca-workspace').expanduser()/(name+'.md');assert data==actual.read_bytes()
   downloads[name]={'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'filename':d.suggested_filename};return data
  for n in names:await download(n)
  original=Path('~/orca-workspace/科普展-沟通草稿.md').expanduser().read_bytes()
  start=time.monotonic();await send('把刚才给场地方的邮件压缩到120字以内，保留15:30关闭与16:30结束的冲突，以及展架预约的问题。另存“科普展-沟通短版.md”，原稿保留，不要发送。')
  print('story_followup_submitted',flush=True)
  await page.get_by_role('button',name=re.compile('^Open 科普展-沟通短版')).wait_for(timeout=300000)
  await page.get_by_role('button',name='Stop',exact=True).wait_for(state='hidden',timeout=300000)
  timings['followup_submit_to_completion_ms_including_operator_wait']=round((time.monotonic()-start)*1000)
  await download('科普展-沟通短版')
  assert original==Path('~/orca-workspace/科普展-沟通草稿.md').expanduser().read_bytes()
  await page.screenshot(path=str(base/'followup.png'));await page.wait_for_timeout(1800)
  assert not errors,errors
  video=page.video;await ctx.close();path=await video.path();(base/'video-path.txt').write_text(str(path))
  result={'real_ui_submission':True,'three_synthetic_attachments':True,'native_mac_execution':True,'downloads_match_mac_files':True,'original_draft_preserved':True,'downloads':downloads,'timings':timings,'page_errors':errors,'planning':'live development assistant','model_api_called':False,'physical_phone_tested':False,'recording':'continuous original Playwright video; no acceleration or splicing'}
  (base/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print(json.dumps(result,ensure_ascii=False),flush=True)
  await browser.close()
asyncio.run(main())
