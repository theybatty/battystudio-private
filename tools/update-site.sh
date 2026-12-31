#!/bin/bash
# update-site.sh: put the newest battystudio-site download into the public repo, safely.
#   bash "$HOME/Batty Studio/07 Builds/battystudio/private/tools/update-site.sh"
# It finds the newest "battystudio-site…" in Downloads (a .zip, or the folder Safari unzips it into),
# shows what would change, asks before changing anything, then prints git status. Committing stays yours.
set -euo pipefail

SITE="$HOME/Batty Studio/07 Builds/battystudio/site"         # the public repo (theybatty/battystudio)
BUILD="$HOME/Batty Studio/07 Builds/battystudio/_build"      # scratch copy of the download; rebuilt every run
KEEP=(--exclude .git --exclude .gitignore --exclude CNAME --exclude README.md --exclude local-fonts)   # repo-only files: never touched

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

# 4. apply, then show git's view (check: no CNAME / README.md / local-fonts in the D lines)
rsync -a --delete "${KEEP[@]}" "$BUILD/" "$SITE/"
echo; git -C "$SITE" status --short
echo; echo "Next: commit and push (see the Site update routine doc)."
