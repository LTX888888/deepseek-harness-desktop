#!/usr/bin/env bash
# DeepSeek Harness Desktop for Linux - one-command installer.
# Usage: ./install.sh [--prefix DIR] [--port PORT] [--host HOST]
set -euo pipefail

PREFIX="${DSH_PREFIX:-$HOME/.local/share/deepseek-harness-desktop}"
BIN_DIR="$HOME/.local/bin"
HOST="${DSH_HOST:-127.0.0.1}"
PORT="${DSH_PORT:-3080}"
SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

while [ $# -gt 0 ]; do
  case "$1" in
    --prefix) PREFIX="$2"; shift 2 ;;
    --host) HOST="$2"; shift 2 ;;
    --port) PORT="$2"; shift 2 ;;
    *) echo "Unknown option: $1" >&2; exit 2 ;;
  esac
done

echo "[1/5] Checking system dependencies (GTK3 + WebKit2GTK + Python GI)..."
if ! python3 -c "import gi; gi.require_version('Gtk','3.0'); gi.require_version('WebKit2','4.1'); from gi.repository import Gtk, WebKit2" 2>/dev/null; then
  echo "Missing GTK3/WebKit2GTK Python bindings. Trying to install..."
  if command -v apt-get >/dev/null; then
    sudo apt-get update && sudo apt-get install -y python3-gi gir1.2-gtk-3.0 gir1.2-webkit2-4.1
  elif command -v dnf >/dev/null; then
    sudo dnf install -y python3-gobject gtk3 webkit2gtk4.1
  elif command -v pacman >/dev/null; then
    sudo pacman -Sy --noconfirm python-gobject gtk3 webkit2gtk-4.1
  else
    echo "Please install GTK3, WebKit2GTK 4.1 and Python GI bindings for your distro, then re-run." >&2
    exit 1
  fi
fi
echo "Dependencies OK."

echo "[2/5] Checking the official dsh engine..."
if command -v dsh >/dev/null; then
  DSH_BIN="$(command -v dsh)"
elif [ -x "$HOME/.local/bin/dsh" ]; then
  DSH_BIN="$HOME/.local/bin/dsh"
else
  echo "Official 'dsh' engine not found in PATH."
  echo "Install DeepSeek Harness first (see https://github.com/deepseek-ai/deepseek-harness),"
  echo "make sure 'dsh' is on your PATH, then re-run ./install.sh"
  exit 1
fi
echo "Engine: $DSH_BIN"

echo "[3/5] Installing desktop shell to $PREFIX ..."
mkdir -p "$PREFIX" "$BIN_DIR" "$HOME/.config/systemd/user" "$HOME/.local/share/applications" "$HOME/Desktop"
cp "$SRC_DIR/src/dsh_app.py" "$PREFIX/dsh_app.py"
[ -f "$SRC_DIR/assets/icon.png" ] && cp "$SRC_DIR/assets/icon.png" "$PREFIX/icon.png" || echo "icon.png not in checkout; continuing without custom icon"

cat > "$BIN_DIR/deepseek-harness-desktop" <<EOF
#!/usr/bin/env bash
export DSH_HOST="\${DSH_HOST:-$HOST}"
export DSH_PORT="\${DSH_PORT:-$PORT}"
export DSH_ICON="$PREFIX/icon.png"
exec python3 "$PREFIX/dsh_app.py" "\$@"
EOF
chmod +x "$BIN_DIR/deepseek-harness-desktop"

echo "[4/5] Writing systemd user service (dsh-web.service)..."
mkdir -p "$HOME/deepseek-harness-workspace"
cat > "$HOME/.config/systemd/user/dsh-web.service" <<EOF
[Unit]
Description=DeepSeek Harness web UI
After=network-online.target

[Service]
Type=simple
WorkingDirectory=$HOME/deepseek-harness-workspace
ExecStart=$DSH_BIN web --host $HOST --port $PORT --no-open --trusted-host $HOST:$PORT
Restart=on-failure
RestartSec=5

[Install]
WantedBy=default.target
EOF
if command -v systemctl >/dev/null && systemctl --user show-environment >/dev/null 2>&1; then
  systemctl --user daemon-reload
  systemctl --user enable --now dsh-web.service || echo "Service enable failed; start it later with: systemctl --user start dsh-web"
else
  echo "systemd user session not available; service file written, start the engine manually:"
  echo "  dsh web --host $HOST --port $PORT --no-open"
fi

echo "[5/5] Creating desktop entry..."
for dest in "$HOME/.local/share/applications/deepseek-harness-desktop.desktop" "$HOME/Desktop/DeepSeek-Harness.desktop"; do
  cat > "$dest" <<EOF
[Desktop Entry]
Type=Application
Name=DeepSeek Harness
Comment=DeepSeek Harness desktop app for Linux
Exec=$BIN_DIR/deepseek-harness-desktop
Icon=$PREFIX/icon.png
Terminal=false
Categories=Development;
StartupWMClass=deepseek-harness
EOF
  chmod +x "$dest"
done

echo ""
echo "Done. Launch it from your desktop icon, or run:"
echo "  deepseek-harness-desktop"
echo "Service: http://$HOST:$PORT/ (systemctl --user status dsh-web)"
