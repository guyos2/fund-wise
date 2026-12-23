#!/usr/bin/env bash
# GemelWise installer for macOS / Linux.
#
#   curl -fsSL https://raw.githubusercontent.com/guyos2/fund-wise/main/docs/install.sh | bash
#
# What it does (no admin password, nothing installed system-wide):
#   1. Uses uv (https://docs.astral.sh/uv) to get Python. If uv is missing it is installed
#      into ~/.local/bin. If a suitable Python (3.10+) already exists it is reused,
#      otherwise uv downloads a private copy. Node is not needed.
#   2. Downloads the latest GemelWise release into the app folder and installs its
#      dependencies in a private virtual environment.
#   3. Creates a launcher (an app in ~/Applications on macOS, a menu entry on Linux).
#   4. Starts GemelWise and opens it in the browser.
# Running it again updates to the latest version. Your portfolio (funds.db) lives next to
# the app folder, not inside it, so updates never touch it.
#
# Messages are in English on purpose: Terminal does not render Hebrew right-to-left.
set -euo pipefail

REPO="guyos2/fund-wise"
ZIP_URL="${GEMELWISE_ZIP_URL:-https://github.com/${REPO}/releases/latest/download/gemelwise.zip}"
PY_REQ=">=3.10,<3.16"   # tested up to 3.15

say()  { printf '\033[1;33m==>\033[0m %s\n' "$*"; }
fail() { printf '\033[1;31mError:\033[0m %s\n' "$*" >&2; exit 1; }

case "$(uname -s)" in
  Darwin) OS=mac;   DEFAULT_HOME="$HOME/Library/Application Support/GemelWise" ;;
  Linux)  OS=linux; DEFAULT_HOME="${XDG_DATA_HOME:-$HOME/.local/share}/gemelwise" ;;
  *) fail "Unsupported system $(uname -s). On Windows use install.ps1 (see the website)." ;;
esac
BASE="${GEMELWISE_HOME:-$DEFAULT_HOME}"
APP="$BASE/app"
command -v curl >/dev/null || fail "curl is required."

say "Installing GemelWise into: $BASE"
mkdir -p "$BASE"
touch "$BASE/.gemelwise"   # marks the data folder; start.py keeps funds.db here

# --- 1. uv (provides Python without admin rights) ---
UV="$(command -v uv || true)"
if [ -z "$UV" ] && [ -x "$HOME/.local/bin/uv" ]; then UV="$HOME/.local/bin/uv"; fi
if [ -z "$UV" ]; then
  say "Installing uv (Python manager, user folder only)..."
  curl -LsSf https://astral.sh/uv/install.sh | env UV_NO_MODIFY_PATH=1 sh >/dev/null
  UV="$HOME/.local/bin/uv"
  [ -x "$UV" ] || fail "uv installation failed."
fi

# --- 2. Download the app ---
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
say "Downloading the latest version..."
if [ -f "$ZIP_URL" ]; then cp "$ZIP_URL" "$TMP/gemelwise.zip"     # local file (testing)
else curl -fL --progress-bar "$ZIP_URL" -o "$TMP/gemelwise.zip" || fail "Download failed: $ZIP_URL"; fi
mkdir "$TMP/app"
if command -v unzip >/dev/null; then unzip -q "$TMP/gemelwise.zip" -d "$TMP/app"
else "$UV" run -q --no-project --python "$PY_REQ" python -m zipfile -e "$TMP/gemelwise.zip" "$TMP/app"; fi
[ -f "$TMP/app/start.py" ] || fail "The downloaded package is invalid."

# Stop a running copy before replacing its files.
if [ -x "$APP/.venv/bin/python" ] && [ -f "$APP/start.py" ]; then
  "$APP/.venv/bin/python" "$APP/start.py" stop >/dev/null 2>&1 || true
fi

# Swap in the new version; put the old one back if anything below fails.
rm -rf "$BASE/app.old"
[ -d "$APP" ] && mv "$APP" "$BASE/app.old"
mv "$TMP/app" "$APP"
restore() {
  rm -rf "$APP"
  [ -d "$BASE/app.old" ] && mv "$BASE/app.old" "$APP"
  fail "Installation failed, the previous version was kept."
}
trap 'restore' ERR

say "Setting up Python and dependencies (first time can take a minute)..."
"$UV" venv -q --python "$PY_REQ" "$APP/.venv"
"$UV" pip install -q --python "$APP/.venv/bin/python" -r "$APP/requirements-local.txt"
trap - ERR
rm -rf "$BASE/app.old"

# --- 3. Launcher ---
if [ "$OS" = mac ]; then
  BUNDLE="$HOME/Applications/GemelWise.app"
  rm -rf "$BUNDLE"
  mkdir -p "$BUNDLE/Contents/MacOS" "$BUNDLE/Contents/Resources"
  cp "$APP/icons/gemelwise.icns" "$BUNDLE/Contents/Resources/gemelwise.icns"
  cat > "$BUNDLE/Contents/MacOS/GemelWise" <<EOF
#!/bin/bash
exec "$APP/.venv/bin/python" "$APP/start.py"
EOF
  chmod +x "$BUNDLE/Contents/MacOS/GemelWise"
  cat > "$BUNDLE/Contents/Info.plist" <<'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>CFBundleName</key><string>GemelWise</string>
  <key>CFBundleDisplayName</key><string>גמלע Wise</string>
  <key>CFBundleIdentifier</key><string>io.github.guyos2.gemelwise</string>
  <key>CFBundleExecutable</key><string>GemelWise</string>
  <key>CFBundleIconFile</key><string>gemelwise</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleShortVersionString</key><string>1.0</string>
  <key>LSUIElement</key><true/>
</dict></plist>
EOF
  touch "$BUNDLE"
  WHERE="the GemelWise app (Applications folder, or search \"GemelWise\" in Spotlight)"
else
  DESK="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
  mkdir -p "$DESK"
  cat > "$DESK/gemelwise.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=GemelWise
Comment=Compare your pension and savings funds
Exec="$APP/.venv/bin/python" "$APP/start.py"
Icon=$APP/icons/gemelwise.png
Terminal=false
Categories=Office;Finance;
EOF
  WHERE="GemelWise in your applications menu"
fi

# --- 4. Start ---
say "Starting GemelWise..."
"$APP/.venv/bin/python" "$APP/start.py"
echo
say "Done! Next time, open $WHERE."
say "To update later, run the same install command again."
