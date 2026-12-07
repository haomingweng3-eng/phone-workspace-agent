#!/usr/bin/env bash
# Run inside the test Lima guest after installing X11 and the SDK venv.
set -euo pipefail
orca_demo_dir="$HOME/orca-demo"
mkdir -p "$orca_demo_dir/logs" "$HOME/orca-workspace"
export DISPLAY=:1
if ! xdpyinfo >/dev/null 2>&1; then
    nohup Xvfb :1 -screen 0 1024x768x24 -nolisten tcp \
        >"$orca_demo_dir/logs/xvfb.log" 2>&1 </dev/null &
fi
for attempt in $(seq 1 50); do
    xdpyinfo >/dev/null 2>&1 && break
    sleep 0.1
done
xdpyinfo >/dev/null 2>&1
if ! pgrep -x openbox >/dev/null; then
    nohup openbox >"$orca_demo_dir/logs/openbox.log" 2>&1 </dev/null &
fi
if ! pgrep -f '[l]ima_desktop_fixture.py' >/dev/null; then
    nohup python3 "$orca_demo_dir/lima_desktop_fixture.py" \
        >"$orca_demo_dir/logs/fixture.log" 2>&1 </dev/null &
fi
printf 'X11 test desktop ready on DISPLAY=:1\n'
