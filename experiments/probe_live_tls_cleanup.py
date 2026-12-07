"""Check the running demo HTTPS listener with its normal 30s SSL close timeout.

Requires the private local probe session and server log from this prepared
single-user environment. No log filtering or production timeout change.
"""
import time,sys,json,httpx
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from probe_tls_cleanup import uncooperative_client
start=time.perf_counter();data=uncooperative_client(18443,40);elapsed=round((time.perf_counter()-start)*1000)
assert 29000<=elapsed<40000,elapsed
state=json.loads(Path('/tmp/orca-native-probe-session.json').read_text())
with httpx.Client(base_url='https://127.0.0.1:18443',verify=False,headers={'Authorization':'Bearer '+state['token']},trust_env=False) as a:
 assert a.get('/api/health').status_code==200
 assert a.get('/api/device').json()['info']['online']
errors=[line for line in Path('/tmp/orca-tls-fixed-server.log').read_text().splitlines() if ' ERROR ' in line or 'Traceback (most recent call last)' in line]
assert not errors,errors
result={'real_demo_https_listener':True,'production_tls_shutdown_timeout_unchanged_seconds':30,'uncooperative_peer_closed_after_ms':elapsed,'encrypted_response_bytes_received':data,'subsequent_health_request_200':True,'native_device_still_online':True,'server_error_lines':0}
Path('/tmp/orca-live-tls-result.json').write_text(json.dumps(result,indent=2));print(json.dumps(result),flush=True)
