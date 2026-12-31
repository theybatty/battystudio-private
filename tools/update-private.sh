#!/bin/bash
# update-private.sh: copy the newest private-update download over the private repo (adds and overwrites, never deletes),
# then stage, offer the suggested commit message (y / n = your own / q) and ask before pushing.
#   bash "$HOME/Batty Studio/07 Builds/battystudio/private/tools/update-private.sh"
set -euo pipefail
PRIV="$HOME/Batty Studio/07 Builds/battystudio/private"
SRC=$(ls -td "$HOME/Downloads"/private-update* 2>/dev/null | head -1 || true)
[ -n "$SRC" ] || { echo "No private-update download found in Downloads."; exit 1; }
echo "Using: $SRC"
if [[ "$SRC" == *.zip ]]; then unzip -o -q "$SRC" -d "$PRIV" -x _commit.txt; MSG=$(unzip -p "$SRC" _commit.txt 2>/dev/null | head -1 || true)
else rsync -a --exclude _commit.txt "$SRC"/ "$PRIV"/; MSG=$(head -1 "$SRC/_commit.txt" 2>/dev/null || true); fi
cd "$PRIV"
git add .
git status --short
if git diff --cached --quiet; then echo "Nothing to commit."; exit 0; fi
if [ -n "$MSG" ]; then echo; echo "Suggested commit message: $MSG"; read -r -p "Use it? [y = yes / n = write my own / q = stop here] " a; else a=n; fi
case "$a" in y|Y) ;; n|N) read -r -p "Commit message: " MSG ;; *) echo "Stopped: changes are staged, not committed."; exit 0 ;; esac
[ -n "$MSG" ] || { echo "Empty message: stopped, nothing committed."; exit 0; }
git commit -q -m "$MSG" && echo "Committed: $MSG"
read -r -p "Push to GitHub now? [y/N] " p
if [[ "$p" == y || "$p" == Y ]]; then git push -u origin HEAD; else echo "Not pushed. When ready: git push -u origin HEAD"; fi   # HEAD = the branch you are on (main, or a feature branch)
