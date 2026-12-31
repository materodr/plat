#!/bin/bash
# Put the files to try plat into a folder (see SKILL.md). The rebuild and
# the release skills use it.
# Usage: bash .claude/skills/rebuild/test_files.sh <folder>
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
SAVED="$ROOT/.claude/skills/rebuild/files_for_test"
MANAGERS="$ROOT/models/nasa_gtm/new_files_created_to_test_plat/model_manager"
TEST_FILES="$1"
LEAST_MODELS=100

for folder in "$SAVED/plant_linear_models" "$SAVED/envelope_figs" "$MANAGERS"; do
    if [ ! -d "$folder" ]; then echo "MISSING SOURCE: $folder"; exit 1; fi
done

# cp -n never replaces a file that is already there.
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
