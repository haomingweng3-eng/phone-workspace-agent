"""Install pinned upstream MCP servers outside the checkout; never changes Lima/SRT.

Usage: python3 experiments/setup_mcp_runtime.py --sdk ../research-sources/WorkAgentSDK
Add --search to install the optional DuckDuckGo browser backend.
MCP subprocesses execute on the Mac runner, outside the workspace sandbox.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import shutil
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path, default=Path.home() / '.local/share/openmuse/mcp')
    parser.add_argument('--sdk', type=Path, help='Install missing native MCP client dependency in this SDK venv')
    parser.add_argument('--search', action='store_true', help='Also install optional DuckDuckGo MCP with browser TLS backend')
    args = parser.parse_args()
    node = shutil.which('node')
    if not node or int(subprocess.check_output([node, '--version'], text=True).lstrip('v').split('.')[0]) < 24:
        parser.error('Official Memory 2.2.2 needs Node >=24 on the Mac runner; do not upgrade Lima/SRT for this.')
    runtime = args.runtime.expanduser().resolve()
    runtime.mkdir(parents=True, exist_ok=True)
    subprocess.run(['npm', 'install', '--prefix', str(runtime / 'node'), '--save-exact', '@modelcontextprotocol/server-memory@2.2.2'], check=True)
    python = runtime / 'python/bin/python'
    if not python.exists():
        subprocess.run(['uv', 'venv', '--python', '3.11', str(runtime / 'python')], check=True)
    packages = ['mcp-server-fetch==2026.11.27']
    if args.search:
        packages.extend(['duckduckgo-mcp-server[browser]==0.7.0', 'curl-cffi==0.17.0'])
    subprocess.run(['uv', 'pip', 'install', '--python', str(python), *packages], check=True)
    if args.sdk:
        subprocess.run(['uv', 'pip', 'install', '--python', str(args.sdk.expanduser().resolve() / '.venv/bin/python'), 'mcp==2.3.0'], check=True)
    print(f'OPENMUSE_MCP_RUNTIME_DIR={runtime}')
    print(f'OPENMUSE_MCP_NODE={node}')
    print('OPENMUSE_MCP_MEMORY=true\nOPENMUSE_MCP_FETCH=true')
    print('Search is optional: install with --search, then enable OPENMUSE_MCP_SEARCH=true only after a real query succeeds on this network.')
    print('For fake-IP DNS, explicitly set OPENMUSE_MCP_FETCH_ALLOWED_HOSTS to public official domains and OPENMUSE_MCP_FETCH_ALLOW_PRIVATE_IPS=true; both are required.')


if __name__ == '__main__':
    main()
