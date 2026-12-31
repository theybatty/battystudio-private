#!/bin/bash
# update-private.sh: copy the newest private-update download over the private repo (adds and overwrites, never deletes).
#   bash "$HOME/Batty Studio/07 Builds/battystudio/private/tools/update-private.sh"
set -euo pipefail
PRIV="$HOME/Batty Studio/07 Builds/battystudio/private"
SRC=$(ls -td "$HOME/Downloads"/private-update* 2>/dev/null | head -1 || true)
[ -n "$SRC" ] || { echo "No private-update download found in Downloads."; exit 1; }
echo "Using: $SRC"
if [[ "$SRC" == *.zip ]]; then unzip -o -q "$SRC" -d "$PRIV"; else cp -R "$SRC"/. "$PRIV"/; fi
git -C "$PRIV" status --short
