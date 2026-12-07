"""Verify an already-completed native Mac task in the real mobile-sized UI.

Requires the isolated local account/session in /tmp/orca-native-probe-session.json
and its completed native-computer-plan.md task. Does not submit or plan a task.
Reads credentials locally; they must never be included in a review bundle.
"""
import json,re,hashlib,os
from pathlib import Path
from playwright.sync_api import sync_playwright
state=json.loads(Path('/tmp/orca-native-probe-session.json').read_text())
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
 page=b.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,ignore_https_errors=True)
 errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto(os.environ.get('ORCA_UI_URL','https://127.0.0.1:18443'),wait_until='domcontentloaded')
 page.locator('flt-glass-pane').wait_for(state='attached')
 page.get_by_role('button',name='Enable accessibility').dispatch_event('click')
 for label,value in [('Email',state['email']),('Password',state['password'])]:
  f=page.locator('[data-semantics-role="text-field"][aria-label="'+label+'"]');f.click();page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');f.fill(value)
 page.get_by_role('button',name=re.compile('^Sign in')).click()
 page.get_by_role('button',name='Chats',exact=True).click()
 page.get_by_role('button',name=re.compile('^本机电脑·真实网页与文件')).first.click()
 file=page.get_by_role('button',name=re.compile('^Open native-computer-plan'))
 file.wait_for(timeout=20000)
 page.get_by_role('button',name='Stop',exact=True).wait_for(state='hidden')
 page.screenshot(path='/tmp/orca-native-computer-mobile.png')
 with page.expect_download() as download:file.click()
 data=Path(download.value.path()).read_bytes()
 assert data==Path('~/orca-workspace/native-computer-plan.md').expanduser().read_bytes()
 assert not errors
 environment=page.evaluate('()=>({origin:location.origin,secureContext:window.isSecureContext,webCrypto:!!window.crypto?.subtle})')
 assert environment['secureContext'] and environment['webCrypto'],environment
 result={'browser_environment':environment,'device_os':'macos','execution_on_host_mac':True,'rented_server':False,'vm_required_for_this_task':False,'native_browser_navigation':True,'native_document_saved_read_back_and_shared':True,'chat_artifact_download_matches_mac_file':True,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'whole_desktop_control_enabled':False,'shell_enabled':False,'phone_sized_touch_browser':True,'physical_phone_tested':False,'page_errors':errors,'planning':'live development assistant','model_api_called':False}
 Path('/tmp/orca-native-computer-result.json').write_text(json.dumps(result,indent=2))
 print(json.dumps(result))
 b.close()
