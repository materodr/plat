#!/bin/bash
# Build plat.app into bin, with the files to try it (see SKILL.md).
# Usage: bash .claude/skills/rebuild/rebuild.sh
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
BIN="$ROOT/bin"
APP="$BIN/plat.app"
PYTHON="$ROOT/.venv/bin/python"
SAVED="$ROOT/.claude/skills/rebuild/files_for_test"
MANAGERS="$ROOT/models/nasa_gtm/new_files_created_to_test_plat/model_manager"
TEST_FILES="$BIN/files_for_test"
LEAST_MODELS=100

[ "$(uname)" = Darwin ] || { echo "This script only builds on macOS."; exit 1; }

for folder in "$SAVED/plant_linear_models" "$SAVED/envelope_figs" "$MANAGERS"; do
    if [ ! -d "$folder" ]; then echo "MISSING SOURCE: $folder"; exit 1; fi
done

# 1. The test files. cp -n never replaces a file that is already there.
copy_missing() {
    local from="$1" to="$2"
    if [ -e "$to" ]; then return; fi
    if [ ! -e "$from" ]; then echo "MISSING SOURCE: $from"; exit 1; fi
    mkdir -p "$(dirname "$to")"
    cp -n "$from" "$to"
    copied=$((copied + 1))
}
copied=0
# The models and the figures have a copy inside this skill.
copy_saved_folder() {
    while IFS= read -r -d '' file; do
        copy_missing "$file" "$TEST_FILES/${file#"$SAVED/"}"
    done < <(find "$SAVED/$1" -type f -iname "$2" -print0)
}
count_models() {
    mkdir -p "$TEST_FILES/plant_linear_models"
    find "$TEST_FILES/plant_linear_models" -type f -iname "plm*.mat" \
        | wc -l | tr -d ' '
}
# Which linear models are there doesn't matter, only how many.
if [ "$(count_models)" -lt "$LEAST_MODELS" ]; then
    copy_saved_folder plant_linear_models 'plm*.mat'
fi
if [ "$(count_models)" -lt "$LEAST_MODELS" ]; then
    echo "TOO FEW MODELS: plant_linear_models has $(count_models) of $LEAST_MODELS."
    exit 1
fi
copy_saved_folder envelope_figs '*.fig'
# Both managers call version_information.m, so they need it beside them.
for name in vs_analysis_model.slx vs_analysis_model_manager.m \
            alt_analysis_model.slx alt_analysis_model_manager.m \
            version_information.m; do
    copy_missing "$MANAGERS/$name" \
        "$TEST_FILES/analysis_model/$name"
done
echo "Test files: $copied copied. Linear models: $(count_models)."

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
if ! "$PYTHON" -m PyInstaller --name plat --onedir --windowed --noconfirm \
        --icon "$ROOT/src/view/images/app_icon.icns" \
        --distpath "$work/dist" --workpath "$work/build" --specpath "$work" \
        --paths "$ROOT/src" --collect-data docx \
        --add-data "$ROOT/src/version_counter:." \
        --add-data "$ROOT/src/view/images:view/images" \
        --osx-bundle-identifier local.plat.app \
        "$ROOT/src/main.py" > "$work/build.log" 2>&1; then
    tail -30 "$work/build.log"
    echo "BUILD FAILED: the app in bin was not changed."
    exit 4
fi
codesign --verify --deep --strict "$work/dist/plat.app"
stop_if_open
if [ -e "$APP" ]; then /usr/bin/trash "$APP"; fi
mv "$work/dist/plat.app" "$APP"
echo "DONE: $APP is version $(cat "$ROOT/src/version_counter")."
