"""Upload mixed PDF/DOCX/scan materials through the live Flutter interface.

Requires a paired isolated native test account. A live development operator
supplies planner/tool decisions; this script contains no model answers.
"""
import json,re,hashlib,time
from pathlib import Path
from playwright.sync_api import sync_playwright
state=json.loads(Path('/tmp/orca-native-probe-session.json').read_text())
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
 page=b.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,ignore_https_errors=True)
 errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto('https://127.0.0.1:18443',wait_until='domcontentloaded')
 page.locator('flt-glass-pane').wait_for(state='attached')
 page.get_by_role('button',name='Enable accessibility').dispatch_event('click')
 for label,value in [('Email',state['email']),('Password',state['password'])]:
  f=page.locator('[data-semantics-role="text-field"][aria-label="'+label+'"]');f.click();page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');f.fill(value)
 page.get_by_role('button',name=re.compile('^Sign in')).click()
 page.get_by_role('button',name='New chat',exact=True).click()
 page.get_by_role('button',name='Attach files',exact=True).click();page.wait_for_timeout(400)
 with page.expect_file_chooser() as info:page.get_by_role('button',name=re.compile('^Files')).click()
 info.value.set_files([str(Path(__file__).parent/'fixtures/document-formats'/n) for n in ['活动通知.pdf','预算与场地.docx','扫描件.pdf']])
 for name in ['活动通知','预算与场地','扫描件']:page.get_by_role('button',name=re.compile('^'+name)).wait_for()
 field=page.locator('[data-semantics-role="text-field"]:not([disabled])').first;field.click();page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
 field.fill('读取这份两页PDF通知、Word预算与场地回复，以及扫描件。保留PDF页码和Word表格信息，核对时间冲突和预算，生成“文档核对.md”供下载。无法识别的内容明确告诉我，不要编造扫描件的内容。')
 page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
 with page.expect_response(lambda r:r.url.endswith('/messages') and r.request.method=='POST') as info:page.get_by_role('button',name='Send',exact=True).click()
 r=info.value;assert r.status==200
 chat=r.url.split('/chats/')[1].split('/')[0];Path('/tmp/orca-document-formats/chat.json').write_text(json.dumps({'chat_id':chat}));print('formats_submitted',chat,flush=True)
 file=page.get_by_role('button',name=re.compile('^Open 文档核对'))
 file.wait_for(timeout=300000)
 page.get_by_role('button',name='Stop',exact=True).wait_for(state='hidden',timeout=300000)
 with page.expect_download() as info:file.click()
 data=Path(info.value.path()).read_bytes();Path('/tmp/orca-document-formats/文档核对.md').write_bytes(data)
 assert data==Path('~/orca-workspace/文档核对.md').expanduser().read_bytes()
 page.screenshot(path='/tmp/orca-document-formats/result-mobile.png')
 assert not errors,errors
 print('formats_download_matches_mac',len(data),flush=True)
 b.close()
