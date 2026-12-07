"""Real Flutter touch -> WSS -> native Mac browser click -> hand-back.

Requires the isolated paired Mac test account in /tmp/orca-native-probe-session.json.
Resets only its dedicated browser tab using the visible address control. The tap
is derived from the recorded 390x844 screenshot, not a general webpage locator.
No model API, daily browser profile, account login or external send is used.
"""
import json,re,hashlib,os,time
from pathlib import Path
from playwright.sync_api import sync_playwright
state=json.loads(Path('/tmp/orca-native-probe-session.json').read_text())
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
 page=b.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,ignore_https_errors=True)
 frames=[];sent=[]
 def opened(ws):
  def received(data):
   if isinstance(data,bytes):frames.append({'image_bytes':len(data)})
   else:
    try:m=json.loads(data)
    except ValueError:return
    if m.get('type')=='frame':frames.append(m)
  def sending(data):
   if isinstance(data,str):sent.append(json.loads(data))
  ws.on('framereceived',received);ws.on('framesent',sending)
 page.on('websocket',opened)
 errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto(os.environ.get('ORCA_UI_URL','https://127.0.0.1:18443'),wait_until='domcontentloaded')
 page.locator('flt-glass-pane').wait_for(state='attached')
 page.get_by_role('button',name='Enable accessibility').dispatch_event('click')
 for label,value in [('Email',state['email']),('Password',state['password'])]:
  f=page.locator('[data-semantics-role="text-field"][aria-label="'+label+'"]');f.click();page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');f.fill(value)
 page.get_by_role('button',name=re.compile('^Sign in')).click()
 page.get_by_role('button',name='Chats',exact=True).click()
 page.get_by_role('button',name=re.compile('^本机电脑·真实网页与文件')).first.click()
 page.get_by_role('button',name='Cloud connections',exact=True).click()
 page.get_by_role('button',name=re.compile('^Take control')).first.click()
 page.get_by_role('button',name=re.compile('^Done, let')).wait_for()
 deadline=time.monotonic()+20
 while not any('image_bytes' in f for f in frames) and time.monotonic()<deadline:page.wait_for_timeout(100)
 assert any('image_bytes' in f for f in frames)
 source='https://muse.ai/blog/security-and-safety-for-ai-agents-our-approach-with-muse'
 page.get_by_role('button',name='Go to an address',exact=True).click()
 field=page.locator('[data-semantics-role="text-field"]:not([disabled])').last
 field.fill(source)
 field.press('Enter')
 deadline=time.monotonic()+30
 while time.monotonic()<deadline:
  meta=[f for f in frames if 'url' in f]
  if meta and meta[-1]['url']==source:break
  page.wait_for_timeout(100)
 else:raise AssertionError('Could not prepare the dedicated test tab')
 page.wait_for_timeout(1000)
 page.screenshot(path='/tmp/orca-native-takeover-before.png')
 frames.clear()
 cmd={'x':345,'y':327,'expected_url':'https://muse.ai/'}
 page.touchscreen.tap(cmd['x'],cmd['y'])
 deadline=time.monotonic()+25
 while time.monotonic()<deadline:
  if any(f.get('url')==cmd['expected_url'] for f in frames):break
  page.wait_for_timeout(100)
 else:raise AssertionError({'message':'Native browser URL did not change after UI touch','sent':sent,'meta':[f for f in frames if 'url' in f]})
 page.screenshot(path='/tmp/orca-native-takeover-after.png')
 page.get_by_role('button',name=re.compile('^Done, let')).click()
 page.get_by_role('button',name='Cloud connections',exact=True).wait_for()
 clicks=[m for m in sent if m.get('action')=='left_click']
 assert len(clicks)==1 and clicks[0]['x']>600 and clicks[0]['y']<60,clicks
 assert any(m.get('type')=='done' for m in sent)
 assert not errors,errors
 result={'native_mac_browser':True,'phone_sized_ui':True,'physical_phone_tested':False,'live_binary_frames':sum('image_bytes' in f for f in frames),'touch_click_sent':True,'input_messages':[m for m in sent if m.get('type')=='input'],'actual_browser_url_after_touch':cmd['expected_url'],'returned_to_chat':True,'page_errors':errors,'model_api_called':False}
 Path('/tmp/orca-native-takeover-result.json').write_text(json.dumps(result,indent=2));print(json.dumps(result),flush=True)
 b.close()
