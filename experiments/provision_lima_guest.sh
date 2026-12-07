#!/usr/bin/env bash
# Inside Ubuntu guest; stage /tmp/orca-sdk.tar.gz and the three scripts first.
set -euo pipefail
sudo apt-get update -qq
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    xvfb openbox xdotool x11-utils x11vnc novnc websockify scrot \
    python3-venv python3-pip python3-tk python3-pil fonts-dejavu-core fonts-noto-cjk
orca_sdk_dir="$HOME/orca-demo/sdk"
mkdir -p "$orca_sdk_dir"
tar -xzf /tmp/orca-sdk.tar.gz -C "$orca_sdk_dir"
cp /tmp/lima_desktop_fixture.py /tmp/orca-demo-stage/start_lima_test_desktop.sh \
    /tmp/orca-demo-stage/start_lima_device.py "$HOME/orca-demo/"
python3 -m venv "$orca_sdk_dir/.venv"
"$orca_sdk_dir/.venv/bin/pip" install "$orca_sdk_dir" Pillow==13.0.0 matplotlib==3.11.2
# Sandboxed file helpers need an interpreter outside the denied HOME.
sudo mkdir -p /opt/orca-device/.venv
sudo cp -a "$orca_sdk_dir/.venv/." /opt/orca-device/.venv/
sudo chown -R root:root /opt/orca-device
printf 'Guest dependencies installed; start desktop, pair, then start device.\n'
