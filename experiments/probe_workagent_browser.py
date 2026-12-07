import asyncio, threading, tempfile, time, json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from work_agent_sdk import Agent, Browser, BrowserPolicy, BrowserUse, Runner
from work_agent_sdk.models import Model, Finish

class UnusedModel(Model):
 async def stream(self,request):
  raise RuntimeError('Model inference is intentionally absent in this browser infrastructure probe')
  yield Finish(stop_reason='stop')
class Handler(BaseHTTPRequestHandler):
 def do_GET(self):
  body=b'<html><body><h1>Workspace probe</h1><input aria-label="Note"><button onclick="document.body.dataset.saved=1;this.innerText=\'Saved\'">Save</button></body></html>'
  self.send_response(200);self.send_header('Content-Type','text/html');self.end_headers();self.wfile.write(body)
 def log_message(self,*args): pass
async def main():
 server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
 threading.Thread(target=server.serve_forever,daemon=True).start()
 try:
  with tempfile.TemporaryDirectory() as d:
   async with Runner(agents=[Agent('probe',model=UnusedModel('unused'),tools=[BrowserUse()])],data_dir=d) as runner:
    session=await runner.new_session(browser=Browser(node='local',headless=True,executable='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',profile='probe',policy=BrowserPolicy.standard(private=['127.0.0.1:*'])))
    b=await session.browser();start=time.perf_counter()
    await b.perform('navigate',{'url':f'http://127.0.0.1:{server.server_port}'})
    print('page',await b.perform('get_page_text',{}))
    print('structure',await b.perform('read_page',{}))
    await b.perform('form_input',{'target':{'type':'ref','ref':'ref_1'},'value':'hello from SDK'})
    await b.user_input('left_click',{'target':{'type':'ref','ref':'ref_2'}})
    print('after_user_input',await b.perform('get_page_text',{}))
    data=await b.screenshot();Path('/tmp/workagent-browser-probe.jpg').write_bytes(data)
    print(json.dumps({'browser_ready_ms':round((time.perf_counter()-start)*1000),'screenshot_bytes':len(data)}))
    stream=b.watch(max_fps=3)
    frame=await asyncio.wait_for(anext(stream),10)
    print('live_frame',len(frame.image),frame.width,frame.height)
    await stream.aclose()
    await session.close()
 finally: server.shutdown();server.server_close()
asyncio.run(main())
