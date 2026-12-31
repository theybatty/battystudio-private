#!/bin/bash
# update-site.sh: put the newest battystudio-site download into the public repo, safely.
#   bash "$HOME/Batty Studio/07 Builds/battystudio/private/tools/update-site.sh"
# It finds the newest "battystudio-site…" in Downloads (a .zip, or the folder Safari unzips it into),
# shows what would change, asks before changing anything, then stages it, offers the build's suggested commit message
# (y = use it, n = type your own, q = stop) and asks before pushing.
set -euo pipefail

SITE="$HOME/Batty Studio/07 Builds/battystudio/site"         # the public repo (theybatty/battystudio)
BUILD="$HOME/Batty Studio/07 Builds/battystudio/_build"      # scratch copy of the download; rebuilt every run
KEEP=(--exclude .git --exclude .gitignore --exclude CNAME --exclude README.md --exclude local-fonts --exclude _commit.txt)   # repo-only files: never touched

# 1. newest download: zip or Safari's unzipped folder ("battystudio-site 3")
SRC=$(ls -td "$HOME/Downloads"/battystudio-site* 2>/dev/null | head -1 || true)
[ -n "$SRC" ] || { echo "No battystudio-site download found in Downloads."; exit 1; }
echo "Using: $SRC"

# 2. stage it in _build (wiped first: it only ever holds a copy)
rm -rf "$BUILD"; mkdir -p "$BUILD"
if [[ "$SRC" == *.zip ]]; then unzip -q "$SRC" -d "$BUILD"; else cp -R "$SRC"/. "$BUILD"/; fi
grep -ho 'build [0-9-]* [0-9:]* UTC' "$BUILD/work-strip-webgl-test.html" | head -1 || true

# 3. preview: one line per file that would be added (>f+++), changed (>f.st) or deleted (*deleting)
echo; echo "Changes to the repo:"
rsync -a --delete --dry-run --itemize-changes "${KEEP[@]}" "$BUILD/" "$SITE/" | grep -v '^\.d' || echo "(nothing)"
echo
read -r -p "Apply these changes? [y/N] " ok
[[ "$ok" == y || "$ok" == Y ]] || { echo "Nothing changed."; exit 0; }

# 4. apply and stage
rsync -a --delete "${KEEP[@]}" "$BUILD/" "$SITE/"
cd "$SITE"
git add .
echo; git status --short
if git diff --cached --quiet; then echo "Nothing to commit."; exit 0; fi
# safety net: never commit the loss of a repo-only file
if git diff --cached --name-status | grep -E '^D[[:space:]]+(CNAME|README\.md|local-fonts/)'; then
  echo "STOP: a protected file is staged for deletion (above). Nothing committed. See 'If something looks wrong' in the doc."; exit 1
fi

# 5. commit: the build's suggested message, or your own
MSG=""; [ -f "$BUILD/_commit.txt" ] && MSG=$(head -1 "$BUILD/_commit.txt")
if [ -n "$MSG" ]; then
  echo; echo "Suggested commit message: $MSG"
  read -r -p "Use it? [y = yes / n = write my own / q = stop here] " a
else a=n; fi
case "$a" in
  y|Y) ;;
  n|N) read -r -p "Commit message: " MSG ;;
  *) echo "Stopped: changes are staged, not committed."; exit 0 ;;
esac
[ -n "$MSG" ] || { echo "Empty message: stopped, nothing committed."; exit 0; }
git commit -q -m "$MSG" && echo "Committed: $MSG"

# 6. push
read -r -p "Push to GitHub now? [y/N] " p
if [[ "$p" == y || "$p" == Y ]]; then git push -u origin HEAD; else echo "Not pushed. When ready: git push -u origin HEAD"; fi   # HEAD = the branch you are on (main, or a feature branch)
