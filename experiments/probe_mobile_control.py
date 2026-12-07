"""Real Flutter touch UI -> authenticated WSS -> Lima desktop -> file readback.

The fixture coordinates are derived from a 390x844 screenshot, not a general
GUI locator. Uses only the isolated test account; makes no model API call.
TLS bypass is limited to this self-signed local test context.
"""
import asyncio
import json
import os
from pathlib import Path
import re
import subprocess
import time
import uuid

from playwright.async_api import async_playwright


def saved_note():
    return subprocess.check_output([
        'limactl', 'shell', '--workdir=/tmp', 'orca-workspace',
        'bash', '-lc', 'cat "$HOME/orca-workspace/fixture-note.txt"',
    ], text=True)


async def main():
    login = json.loads(Path('/tmp/orca-ui-probe-login.json').read_text())
    note = ' | phone-ui-' + uuid.uuid4().hex[:8]
    before = await asyncio.to_thread(saved_note)
    sent = []
    received_frames = 0
    errors = []
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
            headless=True,
        )
        page = await browser.new_page(
            viewport={'width': 390, 'height': 844}, is_mobile=True,
            has_touch=True, ignore_https_errors=True,
        )
        page.on('pageerror', lambda error: errors.append(str(error)))

        def socket_opened(ws):
            def on_sent(payload):
                if isinstance(payload, str):
                    message = json.loads(payload)
                    if message.get('type') in ('input', 'done'):
                        sent.append(message)
            def on_received(payload):
                nonlocal received_frames
                if isinstance(payload, bytes):
                    received_frames += 1
            ws.on('framesent', on_sent)
            ws.on('framereceived', on_received)
        page.on('websocket', socket_opened)
        url = os.environ.get('ORCA_UI_URL', 'https://127.0.0.1:18443')
        await page.goto(url, wait_until='domcontentloaded')
        await page.locator('flt-glass-pane').wait_for(state='attached')
        await page.get_by_role('button', name='Enable accessibility').dispatch_event('click')
        for label, value in [('Email', login['email']), ('Password', login['password'])]:
            field = page.locator('[data-semantics-role="text-field"][aria-label="'+label+'"]')
            await field.click()
            await page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
            await field.fill(value)
        async with page.expect_response(lambda r: r.url.endswith('/api/auth/login')) as response:
            await page.get_by_role('button', name=re.compile('^Sign in')).click()
        assert (await response.value).status == 200
        started = time.perf_counter()
        await page.get_by_role('button', name='Cloud connections', exact=True).click()
        await page.get_by_role('button', name=re.compile('^Take control')).first.click()
        await page.get_by_text("You're in control", exact=True).wait_for()
        deadline = time.monotonic() + 15
        while not received_frames and time.monotonic() < deadline:
            await asyncio.sleep(0.05)
        assert received_frames, 'No real desktop frame'
        await page.screenshot(path='/tmp/orca-take-control-mobile.png')
        await page.touchscreen.tap(265, 380)  # right end of the fixture entry
        await page.get_by_role('button', name='Keyboard', exact=True).click()
        field = page.locator('[data-semantics-role="text-field"]').first
        await field.fill(note)
        await page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
        await page.get_by_role('button', name='Hide keyboard', exact=True).first.click()
        await page.touchscreen.tap(172, 405)  # fixture Save note
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            actual = await asyncio.to_thread(saved_note)
            if actual == before + note:
                break
            await asyncio.sleep(0.1)
        else:
            raise AssertionError('Desktop did not save the exact new content')
        elapsed_ms = round((time.perf_counter() - started) * 1000)
        await page.screenshot(path='/tmp/orca-mobile-control-saved.png')
        await page.get_by_role('button', name=re.compile('^Done, let')).click()
        await page.get_by_role('button', name='Cloud connections', exact=True).wait_for()
        assert any(x.get('action') == 'type' and x.get('text') == note for x in sent)
        assert sum(x.get('action') == 'left_click' for x in sent) >= 2
        assert any(x.get('type') == 'done' for x in sent)
        assert not errors, errors
        result = {'mode': 'touch-emulated mobile UI, real VM, developer-directed',
                  'viewport': '390x844', 'tls_same_origin': True,
                  'vm_file_readback': True, 'returned_to_chat': True,
                  'received_frames': received_frames, 'flow_ms': elapsed_ms,
                  'page_errors': errors, 'model_api_called': False}
        Path('/tmp/orca-mobile-control-result.json').write_text(json.dumps(result, indent=2))
        print(json.dumps(result))
        await browser.close()

asyncio.run(main())
