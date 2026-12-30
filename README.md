# battystudio-private

Private source for battystudio.xyz. Keep this repo **private**. It holds what can't go in the public `battystudio` repo:

| Folder | What it is |
|---|---|
| `brand/fonts/` | Roanoke Script (licensed, never public) |
| `brand/site/` | original exports the tiles and lightboxes are cut from |
| `brand/source/` | full-res frame the first thumbs came from |
| `bat/` | bat drawing frames and exports |
| `demo/` | images from the early drafts |
| `notes/` | private working docs (client, NDA, decisions not for the public repo) |

The build source (`build_site.py`, `rm_shell.html`, `readymag-work-strip.html`) lives here **for now**. It moves to the public repo in the setup step, when this repo becomes the private inputs only.

## Build

```bash
cd "$HOME/Batty Studio/07 Builds/battystudio/private"
python3 -m pip install --user pillow numpy
python3 build_site.py
```

Output goes to `battystudio-site/` (git ignores it). The batty.sound loop needs `ffmpeg`; without it, that step is skipped.
