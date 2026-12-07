import os,sys,tempfile,secrets,json,time
from pathlib import Path
from fastapi.testclient import TestClient
root=Path.cwd()
sys.path.insert(0,str(root/'examples/showcase/openmuse/server'))
with tempfile.TemporaryDirectory() as d:
 os.environ['OPENMUSE_DATA_DIR']=d
 os.environ['OPENMUSE_NODE']='local'
 os.environ['OPENMUSE_DEVICE_WORKSPACE']=d+'/workspace'
 from main import app
 with TestClient(app) as client:
  r=client.post('/api/auth/register',json={'email':'control@local.example','password':secrets.token_urlsafe(24)})
  assert r.status_code==200,r.text
  token=r.json()['token'];headers={'Authorization':'Bearer '+token}
  chat=client.post('/api/chats',json={'title':'Control probe'},headers=headers).json()
  start=time.perf_counter()
  with client.websocket_connect('/api/control?target=browser&chat_id='+chat['id'],headers=headers) as ws:
   meta=ws.receive_json();print('frame_metadata',meta)
   frame=ws.receive_bytes();Path('/tmp/openmuse-websocket-frame.jpg').write_bytes(frame)
   print('first_frame_bytes',len(frame),'elapsed_ms',round((time.perf_counter()-start)*1000))
   ws.send_json({'type':'input','action':'unsupported-probe'})
   for i in range(30):
    msg=ws.receive()
    if msg.get('text'):
     value=json.loads(msg['text'])
     if value.get('type')=='error':
      print('input_validation',value);break
   ws.send_json({'type':'done'})
 print('control_probe_complete')
