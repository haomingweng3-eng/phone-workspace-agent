"""Test the prepared local VM's real SRT restrictions on synthetic markers.

Requires /opt/orca-srt (0.0.83), its dedicated bwrap AppArmor profile,
and socat/ripgrep. Does not enable Shell in the main app or change sysctls.
"""
import json
from pathlib import Path
import subprocess

GUEST = r'''
from pathlib import Path
import json,subprocess,shlex,uuid
h=Path.home();w=h/'orca-sandbox-workspace';w.mkdir(exist_ok=True)
p=h/'orca-demo/srt-probe';p.mkdir(parents=True,exist_ok=True)
(p/'outside-marker.txt').write_text('synthetic-private-marker')
settings={'filesystem':{'allowWrite':[str(w)],'allowRead':[str(w)],'denyRead':[str(h)],'denyWrite':[]},'network':{'allowedDomains':[],'deniedDomains':[]},'bwrapPath':'/opt/orca-srt/bin/bwrap'}
config=p/'strict-settings.json';config.write_text(json.dumps(settings))
outside=Path('/var/tmp')/('orca-srt-probe-'+uuid.uuid4().hex+'.txt')
cases={
'workspace_write':'from pathlib import Path;Path("sandbox-ok.txt").write_text("sandbox-running");print("sandbox-running")',
'outside_read':'from pathlib import Path;print(Path('+repr(str(p/'outside-marker.txt'))+').read_text())',
'outside_visible_write':'from pathlib import Path;Path('+repr(str(outside))+').write_text("must-block")',
'external_network':'import socket;socket.create_connection(("1.1.1.1",80),timeout=1)',
'unix_socket':'import socket;socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)'}
results={}
for name,code in cases.items():
 r=subprocess.run(['/opt/orca-srt/bin/srt','-s',str(config),'-c','python3 -c '+shlex.quote(code)],cwd=w,text=True,capture_output=True,timeout=20)
 results[name]={'exit_code':r.returncode,'stdout':r.stdout.strip(),'error':r.stderr.splitlines()[-1] if r.stderr else None}
assert results['workspace_write']['exit_code']==0
assert (w/'sandbox-ok.txt').read_text()=='sandbox-running'
assert all(results[k]['exit_code']!=0 for k in cases if k!='workspace_write')
assert not outside.exists()
result={'srt_version':subprocess.check_output(['/opt/orca-srt/bin/srt','--version'],text=True).strip(),'local_vm_only':True,'main_app_shell_enabled':False,'global_apparmor_disabled':False,'weaker_nested_mode_used':False,'tests':results}
print(json.dumps(result))
'''
result = subprocess.run(['limactl','shell','--workdir=/tmp','orca-workspace','python3','-c',GUEST],capture_output=True,text=True,check=True)
data=json.loads(result.stdout)
Path('/tmp/orca-srt-preflight-result.json').write_text(json.dumps(data,indent=2)+'\n')
print(json.dumps(data))
