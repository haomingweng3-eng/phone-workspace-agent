"""Apply narrowly scoped Hypercorn 0.18 shutdown fixes in this venv.

Based on upstream PR #388, commit 42c28dda3b0868cfe5d3431ecf229c2bbd379b24.
https://github.com/pgjones/hypercorn/pull/388
TLS cleanup follows PR #342, commit 1066939e30cda96decac5aedf3447402a2717e72.
https://github.com/pgjones/hypercorn/pull/342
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


TCP_ORIGINAL_SHA256 = 'a1919b81b107506829ca9d13f2a10df31da21cc86e83e3fc49a94f902d1b4fa4'
CLOSE_OLD = '            await self.writer.wait_closed()\n        except (\n'
CLOSE_NEW = '            await self.writer.wait_closed()\n        except TimeoutError:\n            # A peer that never completes close_notify has already lost its\n            # connection. Finish resource cleanup at this terminal boundary.\n            self.writer.transport.abort()\n        except (\n'


def apply():
    if version('hypercorn') != '0.18.0':
        raise RuntimeError('This local fix targets the pinned hypercorn==0.18.0 only')
    package=Path(next(iter(find_spec('hypercorn').submodule_search_locations)))
    target=package/'asyncio/run.py'
    source=target.read_text()
    if LAST_NEW in source and FIRST_OLD not in source:
        shutdown_status = 'already applied'
    else:
        shutdown_status = None
    if shutdown_status is None and hashlib.sha256(target.read_bytes()).hexdigest() != ORIGINAL_SHA256:
        raise RuntimeError('Hypercorn source differs from the pinned wheel; review before applying this fix')
    if shutdown_status is None:
        patched=source.replace(FIRST_OLD,FIRST_NEW,1).replace(LAST_OLD,LAST_NEW,1)
        compile(patched,str(target),'exec')
        target.write_text(patched)
        shutdown_status = 'applied'

    target=package/'asyncio/tcp_server.py'
    source=target.read_text()
    if CLOSE_NEW in source:
        close_status = 'already applied'
    else:
        if hashlib.sha256(target.read_bytes()).hexdigest() != TCP_ORIGINAL_SHA256:
            raise RuntimeError('Hypercorn TCP source differs from the pinned wheel; review before applying the TLS close fix')
        assert source.count(CLOSE_OLD) == 1
        patched=source.replace(CLOSE_OLD,CLOSE_NEW,1)
        compile(patched,str(target),'exec')
        target.write_text(patched)
        close_status = 'applied'
    return f'shutdown order {shutdown_status}; TLS close {close_status}'


if __name__ == '__main__':
    print('Hypercorn shutdown compatibility fix: '+apply())
