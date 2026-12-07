"""Real TLS peers exercise Hypercorn close-timeout cleanup, not log filtering.

Uses the existing local demo certificate (private, never bundled). The first
client completes TLS and sends HTTP, then deliberately does not process the
server's close_notify. Only this test listener shortens SSL shutdown to .2s.
"""
import asyncio
import json
import io
import logging
import socket
import ssl
import time
from pathlib import Path

from hypercorn.app_wrappers import ASGIWrapper
from hypercorn.asyncio.tcp_server import TCPServer
from hypercorn.asyncio.worker_context import WorkerContext
from hypercorn.config import Config


def uncooperative_client(port, close_wait_timeout=3):
    context = ssl._create_unverified_context()
    incoming, outgoing = ssl.MemoryBIO(), ssl.MemoryBIO()
    tls = context.wrap_bio(incoming, outgoing, server_hostname='localhost')
    with socket.create_connection(('127.0.0.1', port), timeout=3) as wire:
        while True:
            try:
                tls.do_handshake()
                if outgoing.pending: wire.sendall(outgoing.read())
                break
            except ssl.SSLWantReadError:
                if outgoing.pending: wire.sendall(outgoing.read())
                data = wire.recv(65536)
                if not data: raise ConnectionError('TLS handshake ended early')
                incoming.write(data)
        tls.write(b'GET / HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n')
        wire.sendall(outgoing.read())
        wire.settimeout(close_wait_timeout)
        received = 0
        # Leave TLS response/close_notify unprocessed: the peer cannot finish
        # orderly TLS shutdown. The server must abort and clean up this socket.
        while data := wire.recv(65536):
            received += len(data)
        return received


def normal_client(port, path="/", expected_status=200):
    context = ssl._create_unverified_context()
    with socket.create_connection(('127.0.0.1', port), timeout=3) as wire:
        with context.wrap_socket(wire, server_hostname='localhost') as tls:
            tls.sendall(f'GET {path} HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n'.encode())
            response = b''
            while data := tls.recv(65536): response += data
            # Explicitly complete the SSL shutdown handshake too.
            tls.unwrap()
            assert str(expected_status).encode()+b' ' in response, response
            if expected_status==200: assert response.endswith(b'cleanup-ok'), response


async def main():
    errors, callbacks, requests = [], [], []
    async def app(scope, receive, send):
        requests.append(scope['path'])
        if scope['path']=='/intentional-error':
            raise ValueError('deliberate-application-failure-sentinel')
        await send({'type':'http.response.start','status':200,'headers':[(b'content-length',b'10')]})
        await send({'type':'http.response.body','body':b'cleanup-ok'})

    loop = asyncio.get_running_loop()
    config = Config(); config.keep_alive_timeout = 1
    log_output = io.StringIO()
    test_logger = logging.getLogger('orca-tls-probe'); test_logger.propagate = False
    test_logger.handlers = [logging.StreamHandler(log_output)]; test_logger.setLevel(logging.ERROR)
    config.errorlog = test_logger
    context = WorkerContext(None)
    async def handle(reader, writer):
        began = time.monotonic()
        try:
            await TCPServer(ASGIWrapper(app),loop,config,context,{},reader,writer)
        except Exception as error:
            errors.append({'type':type(error).__name__,'message':str(error)})
        finally:
            callbacks.append(round((time.monotonic()-began)*1000))

    cert = Path('/tmp/orca-demo-tls')
    tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    tls.load_cert_chain(cert/'cert.pem',cert/'key.pem')
    tls.set_alpn_protocols(['http/1.1'])
    server = await asyncio.start_server(handle,'127.0.0.1',0,ssl=tls,ssl_shutdown_timeout=.2)
    port = server.sockets[0].getsockname()[1]
    try:
        wire_bytes = await asyncio.to_thread(uncooperative_client,port)
        await asyncio.to_thread(normal_client,port)
        await asyncio.to_thread(normal_client,port,'/intentional-error',500)
        deadline = time.monotonic()+3
        while len(callbacks)<3 and time.monotonic()<deadline: await asyncio.sleep(.02)
        result={'three_real_tls_requests_received':len(requests)==3,'all_connection_callbacks_finished':len(callbacks)==3,'callback_duration_ms':callbacks,'uncooperative_peer_received_encrypted_response_bytes':wire_bytes,'normal_tls_request_after_timeout_succeeded':True,'connection_errors':errors,'log_filters_added':False,'ordinary_application_error_still_logged': 'deliberate-application-failure-sentinel' in log_output.getvalue()}
        Path('/tmp/orca-tls-cleanup-result.json').write_text(json.dumps(result,indent=2))
        print(json.dumps(result),flush=True)
        assert len(requests)==3 and len(callbacks)==3 and wire_bytes>0
        assert not errors,errors
        assert 'deliberate-application-failure-sentinel' in log_output.getvalue()
        assert 'SSL shutdown timed out' not in log_output.getvalue()
    finally:
        server.close(); await server.wait_closed()


if __name__ == "__main__":
    asyncio.run(main())
