#!/bin/bash
# Build plat.app into bin, with the files to try it (see SKILL.md).
# Usage: bash .claude/skills/rebuild/rebuild.sh
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
BIN="$ROOT/bin"
APP="$BIN/plat.app"
PYTHON="$ROOT/.venv/bin/python"

[ "$(uname)" = Darwin ] || { echo "This script only builds on macOS."; exit 1; }

# 1. The test files.
bash "$ROOT/.claude/skills/rebuild/test_files.sh" "$BIN/files_for_test"

# 2. The executable. An open app is never replaced.
app_is_open() { pgrep -f "^$APP/Contents/MacOS/plat" > /dev/null; }
stop_if_open() {
    if app_is_open; then
        echo "APP OPEN: close plat and run this again. The app was not updated."
        exit 2
    fi
}
stop_if_open
if ! "$PYTHON" -c "import PyInstaller, PyQt6, scipy, matplotlib, reportlab, docx, openpyxl, PIL"; then
    echo "NO BUILD ENVIRONMENT: see SKILL.md."
    exit 3
fi
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
echo "Building version $(cat "$ROOT/src/version_counter")..."
if ! "$PYTHON" "$ROOT/.claude/skills/rebuild/build_app.py" "$work/dist" \
        > "$work/build.log" 2>&1; then
    tail -30 "$work/build.log"
    echo "BUILD FAILED: the app in bin was not changed."
    exit 4
fi
codesign --verify --deep --strict "$work/dist/plat.app"
stop_if_open
if [ -e "$APP" ]; then /usr/bin/trash "$APP"; fi
mv "$work/dist/plat.app" "$APP"
echo "DONE: $APP is version $(cat "$ROOT/src/version_counter")."
