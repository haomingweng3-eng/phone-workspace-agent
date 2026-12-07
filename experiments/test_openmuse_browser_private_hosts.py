"""Check the development proxy exception stays scoped to configured hosts.

Run from the WorkAgentSDK root with its .venv Python after applying the patch.
No model or browser process is started.
"""
import asyncio
import os
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd() / "examples/showcase/openmuse/server"))
from openmuse.config import load_settings
from openmuse.resources import browser_for
from work_agent_sdk.browser.driver.network import url_rules

user = SimpleNamespace(id=1, device="test-proxy", settings={})


async def main():
    with patch.dict(os.environ, {"OPENMUSE_BROWSER_PRIVATE_HOSTS": ""}):
        settings = load_settings()
        assert settings.browser_private_hosts == []
        assert browser_for(user, settings).policy.private is False
    with patch.dict(os.environ, {"OPENMUSE_BROWSER_PRIVATE_HOSTS": "example.com"}):
        settings = load_settings()
        assert settings.browser_private_hosts == ["example.com"]
        rules = url_rules(browser_for(user, settings).policy)
        assert await rules.check("https://example.com") is None
        assert await rules.check("http://127.0.0.1") is not None
        assert await rules.check("http://169.254.169.254") is not None
        assert await rules.check("http://example.com.evil.invalid") is not None
    print("proxy_exception_scoped_and_default_unchanged", True)


asyncio.run(main())
