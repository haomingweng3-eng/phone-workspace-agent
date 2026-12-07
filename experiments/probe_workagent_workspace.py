import asyncio,tempfile,time,json
from pathlib import Path
from work_agent_sdk import Agent,Runner,Workspace,SRT
from work_agent_sdk.models import Model,Finish
class NoInference(Model):
 async def stream(self,request):
  raise RuntimeError('No model inference in this infrastructure probe')
  yield Finish(stop_reason='stop')
async def main():
 started=time.perf_counter()
 with tempfile.TemporaryDirectory(prefix='orca-workspace-') as d:
  async with Runner(agents=[Agent('probe',model=NoInference('unused'))],data_dir=d+'/runner') as r:
   s=await r.new_session(workspace=Workspace(d+'/files',sandbox=SRT(network=[])))
   w=await s.workspace()
   await w.files.write('notification.txt','实验时间：周五下午。请携带电脑，提前安装 Python。'.encode())
   program="from pathlib import Path\ns=Path('notification.txt').read_text()\nassert 'Python' in s\nPath('preparation.md').write_text('# 实验准备清单\\n\\n- 携带电脑\\n- 提前安装 Python\\n\\n来源：'+s)\nprint('document_ready')\n"
   await w.files.write('make_document.py',program.encode())
   result=await w.run('/usr/bin/python3 make_document.py',timeout=20)
   print('command_result',result.exit_code,result.stdout,result.stderr)
   assert result.exit_code==0
   content=await w.files.read_file('preparation.md',10000)
   assert '准备清单' in content.decode()
   Path('/tmp/orca-workspace-preparation.md').write_bytes(content)
   await s.close()
 print(json.dumps({'flow_total_ms':round((time.perf_counter()-started)*1000),'mode':'human-authored fixed plan, no model','artifact':'/tmp/orca-workspace-preparation.md'}))
asyncio.run(main())
