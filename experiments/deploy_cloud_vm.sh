#!/usr/bin/env bash
# One-click Ubuntu 24.04 cloud VM bootstrap for Orca / OpenMuse (Muse & Grok Bot style).
# Sets up: system deps, Caddy (automatic HTTPS), Playwright Chromium, SRT sandbox runtime,
# WorkAgentSDK + OpenMuse server, and a persistent systemd service.
set -euo pipefail

APP_DIR="${ORCA_APP_DIR:-/opt/orca}"
DATA_DIR="${ORCA_DATA_DIR:-/var/lib/orca}"
WORKSPACE_DIR="${ORCA_WORKSPACE_DIR:-/var/lib/orca/workspace}"
DOMAIN="${ORCA_DOMAIN:-}"
MODEL_API="${OPENMUSE_MODEL_API:-compatible}"
MODEL_NAME="${OPENMUSE_MODEL:-deepseek-chat}"
BASE_URL="${OPENMUSE_BASE_URL:-https://api.deepseek.com/v1}"
API_KEY="${OPENMUSE_API_KEY:-}"
PLANNER="${ORCA_PLANNER:-assisted}"
case "$PLANNER" in assisted|api) ;; *) echo "ORCA_PLANNER must be assisted or api" >&2; exit 2;; esac

if [[ $EUID -ne 0 ]]; then
  echo "Please run as root (sudo bash $0)" >&2
  exit 1
fi

echo "[1/6] Installing Ubuntu base packages & Caddy..."
apt-get update -qq
apt-get install --no-install-recommends -y -qq curl git ca-certificates gnupg python3 python3-venv python3-pip \
  apparmor bubblewrap socat ripgrep xvfb x11vnc debian-keyring debian-archive-keyring apt-transport-https

if ! command -v caddy >/dev/null 2>&1; then
  curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
  curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' > /etc/apt/sources.list.d/caddy-stable.list
  apt-get update -qq && apt-get install -y -qq caddy
fi

echo "[2/6] Installing Node 22 & SRT sandbox runtime (/opt/orca-srt)..."
if ! command -v node >/dev/null 2>&1 || ! command -v npm >/dev/null 2>&1 || ! node -e 'const [a,b]=process.versions.node.split(".").map(Number);process.exit(a>22||(a===22&&b>=12)?0:1)'; then
  curl -fsSL https://deb.nodesource.com/setup_22.x | bash -
  apt-get install -y -qq nodejs
fi
mkdir -p /opt/orca-srt/bin
export PATH="/opt/orca-srt/node_modules/.bin:$PATH"
if [[ ! -x /opt/orca-srt/node_modules/.bin/srt ]]; then
  npm --prefix /opt/orca-srt install --no-audit --no-fund @anthropic-ai/sandbox-runtime@0.0.83
fi
if [[ -L /opt/orca-srt/bin/bwrap ]]; then rm /opt/orca-srt/bin/bwrap; fi
install -m 0755 /usr/bin/bwrap /opt/orca-srt/bin/bwrap

if [[ -f "${APP_DIR}/agent-vision/experiments/srt-linux/orca-srt-bwrap.profile" ]]; then
  cp "${APP_DIR}/agent-vision/experiments/srt-linux/orca-srt-bwrap.profile" /etc/apparmor.d/orca-srt-bwrap
  apparmor_parser -r /etc/apparmor.d/orca-srt-bwrap
fi
# Dedicated bwrap is first in service PATH; SDK supplies filesystem/network policy.
cat > /opt/orca-srt/bin/srt <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
exec node /opt/orca-srt/node_modules/@anthropic-ai/sandbox-runtime/dist/cli.js "$@"
EOF
chmod 755 /opt/orca-srt/bin/srt

echo "[3/6] Preparing Python virtualenv & Playwright Chromium..."
SDK_DIR="${APP_DIR}/WorkAgentSDK"
if [[ ! -d "${SDK_DIR}" ]]; then
  echo "Expected WorkAgentSDK at ${SDK_DIR}. Copy/clone your repo into ${APP_DIR} first." >&2
  exit 1
fi
python3 -m venv "${SDK_DIR}/.venv"
"${SDK_DIR}/.venv/bin/pip" install -q --upgrade pip
"${SDK_DIR}/.venv/bin/pip" install -q -e "${SDK_DIR}"
"${SDK_DIR}/.venv/bin/pip" install -q -r "${SDK_DIR}/examples/showcase/openmuse/server/requirements.txt"
"${SDK_DIR}/.venv/bin/pip" install -q -r "${APP_DIR}/agent-vision/experiments/requirements-demo.txt"
PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers "${SDK_DIR}/.venv/bin/playwright" install chromium
"${SDK_DIR}/.venv/bin/playwright" install-deps chromium

"${SDK_DIR}/.venv/bin/python" "${APP_DIR}/agent-vision/experiments/apply_runtime_fixes.py"
# Chromium keeps its own sandbox; this scoped profile enables user namespaces.
cat > /etc/apparmor.d/orca-playwright <<'EOF'
abi <abi/4.0>,
include <tunables/global>
profile orca-playwright /opt/pw-browsers/chromium-*/chrome-linux*/chrome flags=(unconfined) {
  userns,
}
EOF
apparmor_parser -r /etc/apparmor.d/orca-playwright

echo "[4/6] Writing environment file (${DATA_DIR}/.env)..."
mkdir -p "${DATA_DIR}" "${WORKSPACE_DIR}"
if ! id orca >/dev/null 2>&1; then useradd --system --home-dir "${DATA_DIR}" --shell /usr/sbin/nologin orca; fi
chown -R orca:orca "${DATA_DIR}"
chmod 700 "${DATA_DIR}" "${WORKSPACE_DIR}"
cat > "${DATA_DIR}/.env" <<EOF
ORCA_PLANNER=${PLANNER}
ORCA_PLANNER_QUEUE=${DATA_DIR}/planner.db
OPENMUSE_NODE=local
OPENMUSE_FILES_ONLY=false
OPENMUSE_SANDBOX_DENY_HOME=true
OPENMUSE_SANDBOX_NETWORK=
PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers
HOME=${DATA_DIR}
OPENMUSE_DATA_DIR=${DATA_DIR}
OPENMUSE_DEVICE_WORKSPACE=${WORKSPACE_DIR}
OPENMUSE_WEB_DIR=${SDK_DIR}/examples/showcase/openmuse/app/build/web
OPENMUSE_MODEL_API=${MODEL_API}
OPENMUSE_MODEL=${MODEL_NAME}
OPENMUSE_BASE_URL=${BASE_URL}
OPENMUSE_API_KEY=${API_KEY}
OPENMUSE_TIMEZONE=Asia/Shanghai
OPENMUSE_APP_NAME=语指事成
PATH=/opt/orca-srt/bin:/opt/orca-srt/node_modules/.bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
EOF
chmod 600 "${DATA_DIR}/.env"

echo "[5/6] Installing systemd service (orca-agent.service)..."
cat > /etc/systemd/system/orca-agent.service <<EOF
[Unit]
Description=Orca Personal Cloud VM Agent (OpenMuse)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=orca
Group=orca
UMask=0077
WorkingDirectory=${SDK_DIR}/examples/showcase/openmuse/server
EnvironmentFile=${DATA_DIR}/.env
ExecStart=${SDK_DIR}/.venv/bin/python ${APP_DIR}/agent-vision/experiments/run_demo.py --sdk ${SDK_DIR} --data-dir ${DATA_DIR} --node local --sandbox --workspace ${WORKSPACE_DIR} --planner \${ORCA_PLANNER}
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable --now orca-agent.service

echo "[6/6] Configuring Caddy reverse proxy..."
if [[ -n "${DOMAIN}" ]]; then
  cat > /etc/caddy/Caddyfile <<EOF
${DOMAIN} {
    reverse_proxy 127.0.0.1:18870 {
        flush_interval -1
    }
}
EOF
else
  cat > /etc/caddy/Caddyfile <<EOF
:80 {
    reverse_proxy 127.0.0.1:18870 {
        flush_interval -1
    }
}
EOF
fi
systemctl reload caddy

echo "Done. Check status with: systemctl status orca-agent --no-pager"
if [[ -n "${DOMAIN}" ]]; then
  echo "Open https://${DOMAIN} on your phone."
else
  echo "Open http://<YOUR_SERVER_IP> on your phone (set ORCA_DOMAIN for automatic HTTPS)."
fi
