import asyncio,threading,tempfile,uuid
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from work_agent_sdk import Agent,Browser,BrowserPolicy,Runner
from work_agent_sdk.models import Model,Finish
class NoInference(Model):
 async def stream(self,request):
  raise RuntimeError('No inference in this probe')
  yield Finish(stop_reason='stop')
class Handler(BaseHTTPRequestHandler):
 def do_GET(self):
  self.send_response(200)
  if self.path=='/login':self.send_header('Set-Cookie','demo_session=ready; Path=/; Max-Age=3600')
  self.send_header('Content-Type','text/plain');self.end_headers()
  self.wfile.write(b'authenticated' if 'demo_session=ready' in self.headers.get('Cookie','') else b'anonymous')
 def log_message(self,*args):pass
async def main():
 http=ThreadingHTTPServer(('127.0.0.1',0),Handler)
 threading.Thread(target=http.serve_forever,daemon=True).start()
 profile='probe-'+uuid.uuid4().hex[:12]
 try:
  with tempfile.TemporaryDirectory() as d:
   for stage in ['login','check']:
    async with Runner(agents=[Agent('probe',model=NoInference('unused'))],data_dir=d) as runner:
     s=await runner.new_session(browser=Browser(node='local',headless=True,executable='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',profile=profile,policy=BrowserPolicy.standard(private=['127.0.0.1:*'])))
     b=await s.browser()
     await b.perform('navigate',{'url':f'http://127.0.0.1:{http.server_port}/{stage}'})
     text=(await b.perform('get_page_text',{}))['text']
     print(stage,text)
     if stage=='check':assert 'authenticated' in text
     await s.close()
 finally:http.shutdown();http.server_close()
asyncio.run(main())
