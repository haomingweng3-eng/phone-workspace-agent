"""Apply the narrowly scoped Hypercorn 0.18 shutdown-order fix in this venv.

Based on upstream PR #388, commit 42c28dda3b0868cfe5d3431ecf229c2bbd379b24.
https://github.com/pgjones/hypercorn/pull/388
Hypercorn is MIT licensed; see licenses/Hypercorn-LICENSE.
"""
from importlib.metadata import version
from importlib.util import find_spec
from pathlib import Path
import hashlib

ORIGINAL_SHA256 = 'bf2ccecd84affc35ec69c243248347a5b50bf61ba44247e2a83e13517874456f'
FIRST_OLD = '            server.close()\n            await server.wait_closed()\n'
FIRST_NEW = '            server.close()\n'
LAST_OLD = '            await lifespan.wait_for_shutdown()\n'
LAST_NEW = '''            # Python 3.12+ waits for active connections too. Drain them
            # before wait_closed; also bound unfinished TLS handshakes.
            for server in servers:
                if hasattr(server, "abort_clients"):
                    server.abort_clients()
                try:
                    await asyncio.wait_for(server.wait_closed(), config.graceful_timeout)
                except asyncio.TimeoutError:
                    pass

            await lifespan.wait_for_shutdown()
'''


def apply():
    if version('hypercorn') != '0.18.0':
        raise RuntimeError('This local fix targets the pinned hypercorn==0.18.0 only')
    package=Path(next(iter(find_spec('hypercorn').submodule_search_locations)))
    target=package/'asyncio/run.py'
    source=target.read_text()
    if LAST_NEW in source and FIRST_OLD not in source:
        return 'already applied'
    if hashlib.sha256(target.read_bytes()).hexdigest() != ORIGINAL_SHA256:
        raise RuntimeError('Hypercorn source differs from the pinned wheel; review before applying this fix')
    patched=source.replace(FIRST_OLD,FIRST_NEW,1).replace(LAST_OLD,LAST_NEW,1)
    compile(patched,str(target),'exec')
    target.write_text(patched)
    return 'applied'


if __name__ == '__main__':
    print('Hypercorn shutdown compatibility fix: '+apply())
