"""Launch the single-user demo with the shared Web/API/event/control server."""
import argparse
import os
import subprocess
from pathlib import Path

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--sdk',type=Path,default=Path(__file__).resolve().parents[2]/'research-sources/WorkAgentSDK')
parser.add_argument('--data-dir',type=Path,required=True)
parser.add_argument('--planner',choices=['assisted','api'],default='assisted')
parser.add_argument('--host',default='127.0.0.1',help='Use 0.0.0.0 for an authorized LAN demo')
parser.add_argument('--http-port',type=int,default=18870)
parser.add_argument('--https-port',type=int,default=18443)
parser.add_argument('--tls-cert',type=Path)
parser.add_argument('--tls-key',type=Path)
parser.add_argument('--public-url',help='Address reachable by a newly paired execution device')
parser.add_argument('--workspace',default='~/orca-workspace')
parser.add_argument('--sandbox',action='store_true',help='Enable sandboxed Shell tool (sets OPENMUSE_FILES_ONLY=false)')
parser.add_argument('--node',choices=['device','local'],help='Override OPENMUSE_NODE (device or local)')
parser.add_argument('--model',help='Override OPENMUSE_MODEL when using --planner api')
parser.add_argument('--model-api',choices=['dashscope','compatible','openai'],help='Override OPENMUSE_MODEL_API')
parser.add_argument('--base-url',help='Override OPENMUSE_BASE_URL for OpenAI-compatible providers')
args=parser.parse_args()
if bool(args.tls_cert) != bool(args.tls_key): parser.error('Provide both --tls-cert and --tls-key')
sdk=args.sdk.expanduser().resolve()
python=sdk/'.venv/bin/python'
if not python.is_file(): parser.error('Install SDK/server dependencies into the SDK .venv first')
experiments=Path(__file__).resolve().parent
env=os.environ.copy()
env['PYTHONPATH']=os.pathsep.join([str(experiments),env.get('PYTHONPATH','')])
env['OPENMUSE_WEB_DIR']=str(sdk/'examples/showcase/openmuse/app/build/web')
env['OPENMUSE_DATA_DIR']=str(args.data_dir.expanduser().resolve())
if args.node:
    env['OPENMUSE_NODE']=args.node
else:
    env.setdefault('OPENMUSE_NODE','device')
if args.sandbox:
    env['OPENMUSE_FILES_ONLY']='false'
else:
    env.setdefault('OPENMUSE_FILES_ONLY','true')
env['OPENMUSE_DEVICE_WORKSPACE']=args.workspace
if args.public_url: env['OPENMUSE_PUBLIC_URL']=args.public_url
if args.model: env['OPENMUSE_MODEL']=args.model
if args.model_api: env['OPENMUSE_MODEL_API']=args.model_api
if args.base_url: env['OPENMUSE_BASE_URL']=args.base_url
if args.planner=='assisted':
    env['OPENMUSE_MODEL']='development-assisted-planner'
    app='assisted_demo_server:app'
else:
    env['PYTHONPATH']=os.pathsep.join([str(sdk/'examples/showcase/openmuse/server'),env['PYTHONPATH']])
    app='main:app'
command=[str(python),'-m','hypercorn','--config',str(experiments/'demo_hypercorn.toml'),app]
if args.tls_cert:
    command+=['--bind',f'{args.host}:{args.https_port}','--insecure-bind',f'127.0.0.1:{args.http_port}',
              '--certfile',str(args.tls_cert.expanduser().resolve()),'--keyfile',str(args.tls_key.expanduser().resolve())]
else:
    command+=['--bind',f'{args.host}:{args.http_port}']
subprocess.run([str(python),str(experiments/'apply_runtime_fixes.py')],env=env,check=True)
os.chdir(sdk)
os.execve(python,command,env)
