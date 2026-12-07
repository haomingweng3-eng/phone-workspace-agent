"""Real BrowserUse tool action must wait while the control WebSocket is held."""
import asyncio
import json
from pathlib import Path
import time
import httpx
import websockets
from assisted_planner import PlannerQueue

async def main():
    q=PlannerQueue('/tmp/orca-assisted/planner.db')
    assert not q.pending()
    token=json.loads(Path('/tmp/orca-vm-probe-session.json').read_text())['token']
    headers={'Authorization':'Bearer '+token}
    async with httpx.AsyncClient(base_url='http://127.0.0.1:18870',headers=headers,trust_env=False,timeout=20) as api:
        r=await api.post('/api/chats',json={'title':'浏览器接管互斥验证'});r.raise_for_status();chat=r.json()['id']
        async def next_plan(timeout=15):
            deadline=time.monotonic()+timeout
            while time.monotonic()<deadline:
                p=q.pending()
                if p:return p[0]['id'],q.read(p[0]['id'])['request']
                await asyncio.sleep(.05)
            raise TimeoutError('No planning request')
        r=await api.post('/api/chats/'+chat+'/messages',json={'text':'接管互斥测试：先观察页面，再导航到about:blank。'});r.raise_for_status()
        request_id,request=await next_plan()
        assert 'browser_navigate' in {t['name'] for t in request['tools']}
        uri='ws://127.0.0.1:18870/api/control?target=browser&chat_id='+chat
        async with websockets.connect(uri,additional_headers=headers,proxy=None,max_size=8*1024*1024) as ws:
            while True:
                event=await asyncio.wait_for(ws.recv(),45)
                if isinstance(event,bytes):break
                info=json.loads(event)
                assert info.get('type') not in ('closed','error'),info
            print('human_browser_frame_received',flush=True)
            async with websockets.connect(uri,additional_headers=headers,proxy=None,max_size=8*1024*1024) as second:
                refused=json.loads(await asyncio.wait_for(second.recv(),5))
                assert refused['type']=='closed' and '另一个' in refused['reason'],refused
            q.answer(request_id,{'tool_calls':[{'name':'browser_navigate','args':{'url':'about:blank'}}]})
            deadline=time.monotonic()+5
            while q.read(request_id)['state']!='consumed' and time.monotonic()<deadline:await asyncio.sleep(.05)
            assert q.read(request_id)['state']=='consumed'
            await asyncio.sleep(1)
            early=q.pending()
            if early:
                q.answer(early[0]['id'],{'text':'检测到接管期间工具没有等待，测试失败。'})
                raise AssertionError('Agent browser action completed while the user was in control')
            await ws.send(json.dumps({'type':'done'}))
        request_id,request=await next_plan()
        tool=[m for m in request['messages'] if m['role']=='tool'][-1]
        assert tool['tool_name']=='browser_navigate' and tool.get('error_code')=='user_took_control',tool
        q.answer(request_id,{'tool_calls':[{'name':'browser_read_page','args':{}}]})
        request_id,request=await next_plan()
        tool=[m for m in request['messages'] if m['role']=='tool'][-1]
        assert tool['tool_name']=='browser_read_page' and not tool.get('error'),tool.get('error')
        q.answer(request_id,{'tool_calls':[{'name':'browser_navigate','args':{'url':'about:blank'}}]})
        request_id,request=await next_plan()
        tool=[m for m in request['messages'] if m['role']=='tool'][-1]
        assert tool['tool_name']=='browser_navigate' and not tool.get('error'),tool.get('error')
        q.answer(request_id,{'text':'接管时暂停，归还后丢弃旧动作、重新观察，再完成导航。'})
        result={'real_browser_frame':True,'second_controller_rejected':True,
                'agent_waited_during_user_control':True,'stale_action_rejected_after_release':True,
                'fresh_observation_succeeded':True,'new_plan_navigation_succeeded':True,'model_api_called':False}
        Path('/tmp/orca-browser-handoff-result.json').write_text(json.dumps(result,indent=2))
        print(json.dumps(result))

asyncio.run(main())
