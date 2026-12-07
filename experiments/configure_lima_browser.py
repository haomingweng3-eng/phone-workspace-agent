"""Inside the Ubuntu test guest: allow this Chromium binary to use its sandbox.

Follows Ubuntu's installed chrome/chromium AppArmor profile pattern. Leaves
the system-wide user namespace setting and Chromium sandbox enabled.
"""
from pathlib import Path
import subprocess

from work_agent_sdk.host.browser import find_executable

executable = find_executable()
if not executable:
    raise RuntimeError("Install Chromium first")
if '"' in executable or "\n" in executable:
    raise ValueError("Unsupported executable path")
profile = f'''abi <abi/5.0>,
include <tunables/global>

profile orca-playwright "{executable}" flags=(unconfined) {{
  userns,
  "{executable}" mr,
}}
'''
destination = "/etc/apparmor.d/orca-playwright"
subprocess.run(["sudo", "tee", destination], input=profile, text=True, stdout=subprocess.DEVNULL, check=True)
subprocess.run(["sudo", "apparmor_parser", "-r", destination], check=True)
print("chromium_userns_profile_loaded", True)
