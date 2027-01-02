"""Build battystudio-site/: a copy of the GitHub `site` folder with the draft images as real files,
both Readymag files pointed at them, and a local test page (work-strip-test.html)."""
import json, re, os, base64, shutil, urllib.parse, subprocess
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
OUT = 'battystudio-site'
shutil.rmtree(OUT, ignore_errors=True)
I = json.load(open('demo/imgs.json'))
SRC = 'brand/source/'                    # full-res frame the first thumbs were cut from

def put(rel, data):
    p = os.path.join(OUT, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'wb').write(data)

def from_data_uri(uri):
    head, b64 = uri.split(',', 1)
    return base64.b64decode(b64) if ';base64' in head else urllib.parse.unquote(b64).encode()

def crop_jpg(rel, src, box, w=1000, q=84):
    im = Image.open(src).convert('RGB').crop(box)
    if im.width > w: im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    p = os.path.join(OUT, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
    im.save(p, 'JPEG', quality=q, optimize=True, progressive=True)

# --- images: re-cut from the same full-res frames the drafts used (sharper than the inline copies) ---
# exact images embedded in Work strip draft 3
# thumbnails: full-resolution crops of your original tiles (same crop as the live site)
FULL = SRC + 'full.png'
for rel, box in (('assets/cubeflow/thumb-2.jpg', (84, 210, 1194, 1360)), ('assets/batty-sound/thumb-2.jpg', (1196, 210, 2330, 1360)),
                 ('assets/plume/thumb-2.jpg', (2332, 210, 3456, 1360))):
    crop_jpg(rel, FULL, box, w=1134, q=86)
# originals downloaded from battystudio.xyz (brand/site/), cropped exactly as Readymag crops them.
# New names (thumb-3, loop-1) so jsDelivr never serves the old cached files.
SITE = 'brand/site/'
RATIO = 0.977                                    # tile width / height in the strip
def fit_ratio(im, r=RATIO, left=False):          # crop to the strip ratio (centred, or kept to the left edge)
    w, h = im.size
    if w / h > r:
        nw = round(h * r); x = 0 if left else (w - nw) // 2
        return im.crop((x, 0, x + nw, h))
    nh = round(w / r); return im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
def save_thumb(im, rel, w=1134, left=False):
    im = fit_ratio(im.convert('RGB'), left=left)
    if im.width > w: im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    p = os.path.join(OUT, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
    im.save(p, 'JPEG', quality=88, optimize=True, progressive=True); print('  ', rel, im.size)
FROM_SITE = {}
if os.path.exists(SITE + 'plume.jpg'):          # Readymag: cX=711 cY=693 cW=656 cH=656
    save_thumb(Image.open(SITE + 'plume.jpg').crop((711, 693, 711 + 656, 693 + 656)), 'assets/plume/thumb-3.jpg', left=True); FROM_SITE['plume'] = 1   # live page cuts plume at the right edge
if os.path.exists(SITE + 'cubeflow.webp'):      # Readymag: cX=1284 cY=0 cW=3738 cH=3836
    save_thumb(Image.open(SITE + 'cubeflow.webp').crop((1284, 0, 1284 + 3738, 3836)), 'assets/cubeflow/thumb-3.jpg'); FROM_SITE['cubeflow'] = 1
# batty.sound: the live tile is a 380x351 video (object-fit cover) showing x 0..345 before plume covers it
BATTY_X = (0.0, 345.1 / 380)                     # visible part of the video box, as fractions of its width
if os.path.exists(SITE + 'batty-poster.jpg'):
    im = Image.open(SITE + 'batty-poster.jpg'); W, H = im.size
    sc = max(380 / W, 351 / H); off = (W * sc - 380) / 2
    x0, x1 = (BATTY_X[0] * 380 + off) / sc, (BATTY_X[1] * 380 + off) / sc
    save_thumb(im.crop((round(x0), 0, round(x1), H)), 'assets/batty-sound/thumb-3.jpg'); FROM_SITE['batty'] = (x0 / W, x1 / W)
if os.path.exists(SITE + 'batty-loop.ts') and 'batty' in FROM_SITE and shutil.which('ffmpeg'):   # skipped without ffmpeg (brew install ffmpeg)
    fx0, fx1 = FROM_SITE['batty']
    os.makedirs(os.path.join(OUT, 'assets/batty-sound'), exist_ok=True)
    # same crop as the poster, then centre-crop to the strip ratio; H.264, no audio, plays inline on iPhone
    vf = (f"crop=trunc(iw*{fx1 - fx0:.5f}/2)*2:ih:trunc(iw*{fx0:.5f}):0,"
          f"crop='trunc(min(iw,ih*{RATIO})/2)*2':'trunc(min(ih,iw/{RATIO})/2)*2',scale='min(1134,iw)':-2")
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', SITE + 'batty-loop.ts', '-vf', vf, '-an', '-c:v', 'libx264', '-preset', 'veryfast',
                    '-crf', '22', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', os.path.join(OUT, 'assets/batty-sound/loop-1.mp4')], check=True)
    FROM_SITE['video'] = 1; print('   assets/batty-sound/loop-1.mp4')
print('from battystudio.xyz:', sorted(FROM_SITE) or 'none yet (using crops of the recording)')
# lightbox images: as in draft 3
for rel, key in (('assets/cubeflow/01.jpg', 'cube_lb'),
                 ('assets/batty-sound/01.jpg', 'batty_lb1'),
                 ('assets/batty-sound/02.jpg', 'batty_lb2')):
    put(rel, from_data_uri(I[key]))
os.makedirs(os.path.join(OUT, 'assets/shared'), exist_ok=True)
for n in range(1, 5):
    # bat fitted to the live site: same size and 8.25° tilt, full resolution, rotation built in
    shutil.copy(f'bat/fit/bat-{n}.webp', os.path.join(OUT, 'assets/shared', f'bat-{n}.webp'))

def ph(n, hue, word):
    blobs = ''.join(
        f'<ellipse cx="{x}" cy="{y}" rx="{r}" ry="{r*0.8:.0f}" fill="none" stroke="#8d5be0" stroke-width="{w}" transform="rotate({a} {x} {y})"/>'
        for x, y, r, w, a in [(120, 140, 38, 14, 20), (430, 90, 26, 10, -30), (380, 420, 52, 16, 40), (90, 470, 22, 9, 0), (260, 300, 70, 18, -15)])
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 580"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0" stop-color="hsl({hue},60%,82%)"/><stop offset="1" stop-color="hsl({hue+20},55%,62%)"/></linearGradient></defs>'
            f'<rect width="560" height="580" fill="url(#g)"/>{blobs}'
            f'<text x="280" y="540" text-anchor="middle" font-family="Helvetica, Arial" font-size="30" fill="#0b0016">{n}</text>'
            f'<text x="280" y="70" text-anchor="middle" font-family="Helvetica, Arial" font-size="18" fill="#0b0016" opacity=".7">{word}</text></svg>\n').encode()
# placeholders: rendered to JPG exactly as the drafts drew them (SVG hsl() colours don't show right in Finder/Quick Look)
import subprocess, tempfile
tmp = tempfile.mkdtemp()
jobs = []
for k, hue, lbhue in ((() if os.path.exists(SITE + 'aspca-tile.jpg') and any(f.startswith('aspca-full.') for f in os.listdir(SITE)) else (('04', 270, 285),))):   # placeholder only if aspca's images are missing (needs node + playwright)
    for name, label, h, word in (('thumb', f'project {k}', hue, 'your thumb here'),
                                 ('01', f'project {k} / lightbox image', lbhue, 'different image than the thumb')):
        svg = os.path.join(tmp, f'{k}-{name}.svg'); open(svg, 'wb').write(ph(label, h, word))
        jobs.append((svg, os.path.join(tmp, f'{k}-{name}.png'), f'assets/project-{k}/{name}.jpg'))
js = os.path.join(tmp, 'render.js')
open(js, 'w').write("""const { chromium } = require('playwright');
(async () => { const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 560, height: 580 }, deviceScaleFactor: 2 });
for (const [svg, png] of JSON.parse(process.argv[2])) { await p.goto('file://' + svg); await p.screenshot({ path: png }); }
await b.close(); })();""")
if jobs: subprocess.run(['node', js, json.dumps([[a, b] for a, b, _ in jobs])], check=True, cwd=HERE)
for _, png, rel in jobs:
    out = os.path.join(OUT, rel); os.makedirs(os.path.dirname(out), exist_ok=True)
    Image.open(png).convert('RGB').resize((1000, 1036), Image.LANCZOS).save(out, 'JPEG', quality=86, optimize=True, progressive=True)

# --- PROJECTS blocks, all paths relative to ASSET ---
STRIP = '''  var PROJECTS = [
    { slug: "digital-aura", title: "digital aura", meta: "framer demo", type: "case", intro: "focus", tip: "view on framer",
      href: "https://digital-aura-demo.framer.website/", newTab: true, cursor: "visit",
      thumb: ASSET + "cubeflow/thumb-2.jpg" },
    { slug: "batty-sound", title: "batty.sound", meta: "subvert.fm", type: "case", intro: "signal", tip: "listen on subvert",
      href: "https://www.subvert.fm/darkcore-truth/ungated", newTab: true, cursor: "listen",   // same link as "my music"
      thumb: ASSET + "batty-sound/thumb-2.jpg",
      // the bat inside the tile (scrolls with it). Delete this line to keep the bat a Readymag widget.
      // the bat: floats above the strip (overhangs the top, clipped at this tile's right edge), cycles on hover.
      // first frame = the one showing before and after hover: bat-1, the heaviest line weight
      overlay: { float: true, frames: [ ASSET + "shared/bat-1.webp", ASSET + "shared/bat-2.webp", ASSET + "shared/bat-3.webp", ASSET + "shared/bat-4.webp" ],
                 fps: 12, left: "36.04%", top: "-7.54%", width: "80.07%" } },   // 9 design px down + right: clear of "FL"
    { slug: "plume", title: "plume", meta: "case study", type: "case", featured: true, cursor: "featured", intro: "pearl",   // the cursor takes over the bubble's word
      href: "/plume", thumb: ASSET + "plume/thumb-2.jpg" },
    // fx: how the lightbox opens from this tile (cascade | pixel | dissolve | fluid | mosaic | pushdown | scan | blinds | bloom | dither | hatch | bloomdither). Leave it out for the default (cascade).
    { slug: "aspca", title: "aspca", meta: "a/b pushdown", type: "lightbox", dark: true, fx: "bloomdither",
      thumb: ASSET + "aspca/thumb.jpg", images: [ ASSET + "aspca/01.jpg" ] },
    { slug: "slowly-slowly", title: "slowly slowly", meta: "brand tiles", type: "lightbox", pixel: true, fx: "pixel",   // dithered art: scale it up with hard pixels
      thumb: ASSET + "slowly-slowly/thumb.jpg", images: [ ASSET + "slowly-slowly/01.jpg" ] },
    { slug: "nrdc-our-planet", title: "nrdc", meta: "landing page", type: "lightbox", dark: true, fx: "fluid",
      thumb: ASSET + "nrdc-our-planet/thumb.jpg", images: [ NRDC_VIDEO ] }
  ];'''
if 'plume' in FROM_SITE: STRIP = STRIP.replace('plume/thumb-2.jpg', 'plume/thumb-3.jpg')
# 4th tile: aspca. Tile = your aspca tile; lightbox = the full-screen image once it's in brand/site/ (aspca-full.*), else the placeholder
os.makedirs(os.path.join(OUT, 'assets/aspca'), exist_ok=True)
shutil.copy(SITE + 'aspca-tile.jpg' if os.path.exists(SITE + 'aspca-tile.jpg') else os.path.join(OUT, 'assets/project-04/thumb.jpg'), os.path.join(OUT, 'assets/aspca/thumb.jpg'))
_full = [f for f in os.listdir(SITE) if f.startswith('aspca-full.')]
if _full:
    from PIL import Image as _I
    _I.open(SITE + _full[0]).convert('RGB').save(os.path.join(OUT, 'assets/aspca/01.jpg'), quality=88)
else:
    shutil.copy(os.path.join(OUT, 'assets/project-04/01.jpg'), os.path.join(OUT, 'assets/aspca/01.jpg'))
shutil.rmtree(os.path.join(OUT, 'assets/project-04'), ignore_errors=True)
# 5 slowly slowly, 6 nrdc (our planet)
from PIL import Image as _I
for slug, files in (('slowly-slowly', (('slowly-slowly-thumb.jpg', 'thumb.jpg'), ('slowly-slowly-full.jpg', '01.jpg'))),
                    ('nrdc-our-planet', (('nrdc-our-planet-thumb.jpg', 'thumb.jpg'),))):
    os.makedirs(os.path.join(OUT, 'assets', slug), exist_ok=True)
    for src, dst in files:   # small JPEGs are copied byte for byte (no re-compression); big ones / other formats -> q95 JPEG, full colour resolution
        if src.lower().endswith(('.jpg', '.jpeg')) and os.path.getsize(SITE + src) < 700_000: shutil.copyfile(SITE + src, os.path.join(OUT, 'assets', slug, dst))
        else: _I.open(SITE + src).convert('RGB').save(os.path.join(OUT, 'assets', slug, dst), 'JPEG', quality=95, subsampling=0, optimize=True, progressive=True)
# nrdc lightbox video: your file if it's in brand/site/ (nrdc-our-planet.mp4), else the Dribbble upload, linked straight from Dribbble's CDN
if os.path.exists(SITE + 'nrdc-our-planet.mp4'):
    shutil.copy(SITE + 'nrdc-our-planet.mp4', os.path.join(OUT, 'assets/nrdc-our-planet/01.mp4')); _NRDC = 'ASSET + "nrdc-our-planet/01.mp4"'
else:
    _NRDC = '"https://cdn.dribbble.com/userupload/17866456/file/original-86f7467f16421c1443e26f8bf8f6d581.mp4"'
STRIP = STRIP.replace('NRDC_VIDEO', _NRDC)
if 'cubeflow' in FROM_SITE: STRIP = STRIP.replace('cubeflow/thumb-2.jpg', 'cubeflow/thumb-3.jpg')
# cubeflow is now digital aura: same image for now, in a folder named for the project
_cf = 'thumb-3.jpg' if 'cubeflow' in FROM_SITE else 'thumb-2.jpg'
os.makedirs(os.path.join(OUT, 'assets/digital-aura'), exist_ok=True)
shutil.copy(os.path.join(OUT, 'assets/cubeflow', _cf), os.path.join(OUT, 'assets/digital-aura/thumb.jpg'))
shutil.rmtree(os.path.join(OUT, 'assets/cubeflow'))
STRIP = STRIP.replace('cubeflow/' + _cf, 'digital-aura/thumb.jpg')
if 'batty' in FROM_SITE: STRIP = STRIP.replace('batty-sound/thumb-2.jpg"', 'batty-sound/thumb-3.jpg"' + (', video: ASSET + "batty-sound/loop-1.mp4"' if 'video' in FROM_SITE else ''))
# (tone maps are no longer used: very dark tiles are flagged by hand with dark: true)
LIGHTBOX = '''  var PROJECTS = [
    { slug: "batty-sound", title: "batty.sound", meta: "subvert.fm", type: "lightbox",
      images: [ ASSET + "batty-sound/01.jpg", ASSET + "batty-sound/02.jpg" ] },
    { slug: "aspca", title: "aspca", meta: "placeholder", type: "lightbox",
      images: [ ASSET + "aspca/01.jpg" ] },
    { slug: "slowly-slowly", title: "slowly slowly", meta: "placeholder", type: "lightbox",
      images: [ ASSET + "slowly-slowly/01.jpg" ] },
    { slug: "nrdc-our-planet", title: "nrdc", meta: "our planet", type: "lightbox",
      images: [ NRDC_VIDEO ] }
  ];'''
LIGHTBOX = LIGHTBOX.replace('NRDC_VIDEO', _NRDC)
TEST_STRIP = (STRIP
  .replace('images: [ ASSET + "batty-sound/01.jpg", ASSET + "batty-sound/02.jpg" ]', 'images: [ { src: ASSET + "batty-sound/01.jpg", caption: "multi-image: arrow keys, swipe, or the arrows" }, { src: ASSET + "batty-sound/02.jpg", caption: "frame 2" } ]')
  .replace('href: "/plume"', 'href: "https://battystudio.xyz/plume"')
  .replace('meta: "placeholder"', 'meta: "new"'))
CDN_ASSET = '''  var GH_USER = "theybatty";   // your GitHub username
  var ASSET = "https://cdn.jsdelivr.net/gh/" + GH_USER + "/battystudio@main/assets/";'''

def swap(src, projects, asset):
    s = open(src).read()
    s = re.sub(r'  var ASSET = "[^"]*";', lambda m: asset, s, count=1)
    s = re.sub(r'/\*PROJECTS_START\*/.*?/\*PROJECTS_END\*/', lambda m: '/*PROJECTS_START*/\n' + projects + '\n  /*PROJECTS_END*/', s, flags=re.S)
    assert 'YOUR_REPO' not in s
    return s

RM = swap('readymag-work-strip.html', STRIP, CDN_ASSET)
put('readymag/readymag-work-strip.html', RM.encode())
# grid page (a duplicate of the homepage): row 1 where the strip is, row 2 in its own Code widget under the bio / logo
RM_GRID = RM.replace('layout: "rail",        // this page', 'layout: "grid",        // this page', 1)
RM_GRID = re.sub(r'^<!--.*?-->', '''<!--
  batty.studio: GRID PAGE, row 1 (first 3 projects, same place and size as the strip on the homepage).
  Paste everything in this file into a Code widget where the strip sits on the grid page. "Use iFrame" OFF.
  Projects 4+ go into the row 2 widget (readymag-work-grid-row2.html), placed right under the logo (y 562, full width);
  the bio moves below row 2 (y 975) and the contact line to y 1147.
  Keep PROJECTS in sync with the homepage file: copy the same block into both.
-->''', RM_GRID, count=1, flags=re.S)
assert 'layout: "grid"' in RM_GRID
put('readymag/readymag-work-grid.html', RM_GRID.encode())
put('readymag/readymag-work-grid-row2.html', b'''<!--
  batty.studio: GRID PAGE, row 2. Paste into a Code widget right under the logo on the grid page (y 562, full width, "Use iFrame" OFF); the bio goes below it.
  It stays empty on its own: the row 1 widget fills it with projects 4+. Its height: see the console ("row 2 height ...").
-->
<div data-bw-row2 style="width:100%;height:100%"></div>
''')

# --- local test page: same strip, images loaded from ./assets/ (open it by double-clicking) ---
strip = swap('readymag-work-strip.html', TEST_STRIP, '  var ASSET = "assets/";   // test page: images load from this folder')
strip = re.sub(r'^<!--.*?-->\s*', '', strip, flags=re.S)
# test page only: pick the load-in from the address (#intro=focus) and show switch links
strip = strip.replace('intro: "deal",', 'intro: (location.hash.match(/intro=(\\w+)/) || [])[1] || "deal",', 1)
assert 'location.hash.match' in strip
# test page: logo image when Adobe Fonts isn't set up yet
strip = strip.replace('img: "" },', 'img: ASSET + "shared/batty-studio-logo.png" },', 1)
# (no font file ships any more: Roanoke is outlined to SVG, see make_lettering.py)
# test pages: laid out exactly like the Readymag page (design px from battystudio.xyz, scaled like Readymag scales it)
shutil.copy('brand/it-gla-fl.svg', os.path.join(OUT, 'assets/shared/it-gla-fl.svg'))
shutil.copy('brand/batty-studio-logo.png', os.path.join(OUT, 'assets/shared/batty-studio-logo.png'))
shell = open('rm_shell.html').read()
# --- mini player tracks ---
# real tracks: drop mp3s in private/brand/audio/ named "01 ungated.mp3" (number = order, rest = title); they go on index/grid.
# test pages always get three generated test tones, so the player can be tried before the real files exist.
def _title(f): return re.sub(r'^\d+[ ._-]*', '', os.path.splitext(f)[0])
REAL_TRACKS = []
if os.path.isdir('brand/audio'):
    # brand/audio/tracks.json picks which masters go on the site, in order, with the title to show; without it, every file goes
    PICK = json.load(open('brand/audio/tracks.json')) if os.path.exists('brand/audio/tracks.json') else \
        [{'file': x, 'title': _title(x)} for x in sorted(os.listdir('brand/audio')) if os.path.isfile('brand/audio/' + x) and x.lower().endswith(('.mp3', '.wav', '.aif', '.aiff', '.m4a'))]
    for t in PICK:
        f = t['file']; slug = re.sub(r'[^a-z0-9]+', '-', t['title'].lower()).strip('-'); dst = os.path.join(OUT, 'assets/audio', slug + '.mp3')
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if f.lower().endswith('.mp3'): shutil.copyfile('brand/audio/' + f, dst)
        else:   # converted once, then reused from brand/audio/_cache/ until the master changes
            cache = os.path.join('brand/audio/_cache', slug + '.mp3'); os.makedirs(os.path.dirname(cache), exist_ok=True)
            if not os.path.exists(cache) or os.path.getmtime(cache) < os.path.getmtime('brand/audio/' + f):
                subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'brand/audio/' + f, '-codec:a', 'libmp3lame', '-b:a', '192k', cache], check=True)   # ~1.4 MB a minute
            shutil.copyfile(cache, dst)
        REAL_TRACKS.append({'title': t['title'], 'src': 'assets/audio/' + slug + '.mp3'})
# track titles are drawn in Roanoke Script for the player, outlined here (like the logo), so the page never needs the font.
# Size: Roanoke's x-height is ~0.185 em, Inter Tight's ~0.545, so at 32.4 design px its x-height matches the player's 11px text.
SCRIPT_SIZE = 32.4
def script_svg(title):
    if not os.path.exists('brand/fonts/RoanokeScript.ttf'): return None
    import make_lettering
    d, w, asc, desc = make_lettering.outline(title, SCRIPT_SIZE, -0.3)
    return {'svg': '<svg viewBox="0 %.2f %.2f %.2f" fill="currentColor" aria-hidden="true"><path d="%s"/></svg>' % (-asc, w, asc + desc, d),
            'w': round(w, 2), 'asc': round(asc, 2), 'desc': round(desc, 2)}
for t in REAL_TRACKS:
    sv = script_svg(t['title'])
    if sv: t['script'] = sv
TEST_TRACKS = []
for n, (hz, name) in enumerate(((220, 'test tone a'), (277, 'test tone b'), (330, 'test tone c')), 1):
    out = os.path.join(OUT, 'assets/audio/test-%d.mp3' % n); os.makedirs(os.path.dirname(out), exist_ok=True)
    if shutil.which('ffmpeg'):
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'sine=frequency=%d:duration=12' % hz, '-af', 'volume=0.15,afade=t=in:d=0.3,afade=t=out:st=11.5:d=0.5',
                        '-ac', '1', '-b:a', '32k', out], check=True)
        TEST_TRACKS.append({'title': name, 'src': 'assets/audio/test-%d.mp3' % n, **({'script': script_svg(name)} if script_svg(name) else {})})
TRACKS_TEST_JS = '/*TRACKS*/' + json.dumps(TEST_TRACKS)
TRACKS_REAL_JS = '/*TRACKS*/' + json.dumps(REAL_TRACKS)
assert '/*TRACKS*/[]' in shell
shell = shell.replace('/*TRACKS*/[]', TRACKS_TEST_JS, 1)
shell = shell.replace('</title>', '</title>\n<script src="https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/gsap.min.js"></script>', 1)   # same GSAP as the live site
ADOBE = """<script>
/* Logo font. The live site sets batty.studio in P22 Roanoke Script (Adobe Fonts, 1 style).
   Paste your Adobe Fonts web project ID below to show it as real text; leave it empty to keep the image. */
var ADOBE_KIT = "";                  // the code in your embed link: https://use.typekit.net/THIS.css
var ADOBE_FAMILY = "p22-roanoke-script"; // the CSS name your web project lists for the font
</script>"""
ADOBE_RUN = """<script>
(function () {
  // Roanoke Script from local-fonts/ (or your Adobe kit): once it's loaded, the logo becomes live text instead of the image
  function useText(fam) {
    var img = document.querySelector("img.sig"); if (!img) return;
    var t = document.createElement("span"); t.className = "sig-text"; t.textContent = "batty.studio"; if (fam) t.style.fontFamily = fam; img.replaceWith(t);
  }
  if (document.fonts) document.fonts.load('57px "Roanoke Script"').then(function (f) { if (f.length) useText(); else console.info("[test page] Roanoke Script not loaded (Chrome blocks fonts from disk: use Safari or a local server); logo stays an image"); });
  if (!ADOBE_KIT) return;
  var l = document.createElement("link"); l.rel = "stylesheet"; l.href = "https://use.typekit.net/" + ADOBE_KIT + ".css";
  document.head.appendChild(l);
  document.documentElement.style.setProperty("--adobe-family", '"' + ADOBE_FAMILY + '"');
  l.onload = function () {
    document.fonts.load('57px "' + ADOBE_FAMILY + '"').then(function (f) {
      if (!f.length) { console.warn("[test page] Adobe font '" + ADOBE_FAMILY + "' not in kit " + ADOBE_KIT + ", keeping the logo image"); return; }
      var img = document.querySelector("img.sig"); if (!img) return;
      var t = document.createElement("span"); t.className = "sig-text"; t.textContent = "batty.studio";
      img.replaceWith(t);
    });
  };
  l.onerror = function () { console.warn("[test page] Adobe Fonts kit " + ADOBE_KIT + " did not load, keeping the logo image"); };
})();
</script>"""
# Readymag scroll animations on the homepage, same numbers:
#  "background change": #AA89DC rectangle, opacity 0 → 100%, ease-both, done ~95 design px into the scroll
#  contact line: move dy -70 + opacity 0 → 100%, ease-both, speed 1, starts when its top reaches the bottom of the window
SCROLL_FX = """<script>
(function () {
  var ct = document.querySelector(".contact"), A = [221, 213, 233], B = [170, 137, 220];   // #ddd5e9 → #aa89dc
  function paint(p) { document.documentElement.style.setProperty("--page", "rgb(" + A.map(function (a, i) { return Math.round(a + (B[i] - a) * p); }).join(",") + ")"); }
  if (!ct) return;
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) { paint(1); ct.style.opacity = 1; ct.classList.add("ct-in"); return; }
  var ease = function (t) { t = Math.max(0, Math.min(1, t)); return t < .5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2; };
  function frame() {
    var y = scrollY, k = innerWidth / 1026, phone = innerWidth <= 640;   // k = one design px on this screen
    // the darker purple only once there's a third row of projects to scroll into (grid page); otherwise stay lavender
    var grid = !!document.querySelector("[data-bw-row2]"), rows = Math.ceil(document.querySelectorAll(".bw-tile").length / 3);
    paint(grid && rows >= 3 ? ease(y / (95 * k)) : 0);
    if (phone) { ct.style.opacity = 1; ct.style.transform = "none"; return; }   // phones: the CTA row animates itself (rm_shell)
    var top = ct.offsetTop + (ct.offsetParent ? ct.offsetParent.offsetTop : 0);   // resting position (transforms don't move offsetTop)
    var p = ease((y + innerHeight - top) / (70 * (phone ? 1 : k)));
    ct.style.opacity = p.toFixed(3);
    if (p > .96) ct.classList.add("ct-in");                                   // risen: the underline draws in (once)
    ct.style.transform = "translateY(" + (-70 * (phone ? .5 : k) * p).toFixed(1) + "px)";
  }
  addEventListener("scroll", frame, { passive: true });
  addEventListener("resize", frame);
  frame();
})();
</script>"""
def LINK(k, v):   # demo-bar link that keeps the other #settings (intro / motion / hover combine)
    return f'<a href="#{k}={v}" onclick="return bwP(\'{k}\',\'{v}\')" style="color:#000;text-decoration:underline">{v}</a>'
DEMO_BAR = (
  '<nav class="bw-demo" style="position:fixed;left:50%;transform:translateX(-50%);bottom:8px;z-index:60;opacity:.85;font:14px/1 Helvetica,Arial,sans-serif;background:#ddd5e9;border:1px solid #000;border-radius:99px;padding:10px 14px">'
  'test page · build ' + __import__('datetime').datetime.now(__import__('datetime').timezone.utc).strftime('%m-%d %H:%M') + ' UTC · load-in: '
  + ' / '.join(LINK('intro', k) for k in ('deal', 'focus', 'none'))
  + '</nav>'
  + '<script>if(!/demo/.test(location.hash))document.querySelector(".bw-demo").remove();</script>'   # the test bar only shows with #demo in the address (the player has the corner now)
  + '<script>function bwP(k,v){var h=location.hash.slice(1).split("&").filter(function(x){return x&&x.indexOf(k+"=")!==0});h.push(k+"="+v);location.hash=h.join("&");location.reload();return false}</script>')
shell = shell.replace('</title>', '</title>\n<meta name="robots" content="noindex">', 1)   # dev link: keep it out of search results
BUILD = __import__('datetime').datetime.now(__import__('datetime').timezone.utc).strftime('%m-%d %H:%M')
shell = shell.replace('<head>', '<head>\n<!-- build %s UTC -->' % BUILD, 1)   # the stamp update-site.sh prints; also in the console
shell = shell.replace('</body>', '<script>console.info("batty.studio build %s UTC")</script>\n</body>' % BUILD, 1)
SCROLL_DEBUG = r'''<script>
/* add #debug to the address: a live panel that shows every wheel event and every scroll, so we can see on your Mac
   exactly where a flick goes. Nothing runs without #debug. */
if (/debug/.test(location.hash)) (function () {
  var box = document.createElement("pre");
  box.style.cssText = "position:fixed;left:8px;top:8px;z-index:2147483647;margin:0;padding:8px 10px;max-width:46vw;font:11px/1.35 ui-monospace,Menlo,monospace;background:rgba(255,255,255,.92);color:#000;border:1px solid #000;border-radius:6px;pointer-events:none;white-space:pre-wrap";
  document.body.appendChild(box);
  var log = [], t0 = performance.now(), sc = 0, lastY = scrollY;
  function who(el) { if (!el || !el.tagName) return "?"; return el.tagName.toLowerCase() + (el.className && typeof el.className === "string" ? "." + el.className.trim().split(/\s+/).slice(0, 2).join(".") : ""); }
  function scroller(el) { for (; el && el !== document.documentElement; el = el.parentElement) { var cs = getComputedStyle(el); if (/(auto|scroll|hidden)/.test(cs.overflowY + cs.overflowX) && (el.scrollHeight > el.clientHeight + 1 || el.scrollWidth > el.clientWidth + 1)) return who(el) + " (" + cs.overflowX + "/" + cs.overflowY + ")"; } return "page"; }
  function line(s) { log.unshift(((performance.now() - t0) / 1000).toFixed(2) + "s " + s); log.length = Math.min(log.length, 14); draw(); }
  function draw() {
    var de = document.scrollingElement || document.documentElement;
    box.textContent = navigator.userAgent.replace(/^.*\) /, "").slice(0, 60) + "\nscrollY " + Math.round(scrollY) + " of " + (de.scrollHeight - innerHeight) + "  (page " + de.scrollHeight + " tall, window " + innerHeight + ")  scroll events " + sc + "\n\n" + log.join("\n");
  }
  addEventListener("wheel", function (e) {
    var tgt = who(e.target), sc2 = scroller(e.target);
    setTimeout(function () { line("wheel dx " + e.deltaX.toFixed(1) + " dy " + e.deltaY.toFixed(1) + " mode " + e.deltaMode + (e.defaultPrevented ? " BLOCKED" : "") + "  on " + tgt + "  -> " + sc2); }, 0);
  }, { passive: true, capture: true });
  addEventListener("scroll", function () { sc++; var y = scrollY; if (Math.abs(y - lastY) > 0) line("page scrolled to " + Math.round(y)); lastY = y; }, { passive: true });
  document.addEventListener("scroll", function (e) { if (e.target !== document) line("scroll inside " + who(e.target)); }, { passive: true, capture: true });
  draw();
})();
</script>'''
shell = shell.replace('</body>', DEMO_BAR + '\n' + SCROLL_FX + '\n' + SCROLL_DEBUG + '\n</body>', 1)
# brand icons from Simple Icons (CC0, simpleicons.org), inlined: <!--ICON:name--> in the shell
for name in re.findall(r'<!--ICON:([a-z0-9-]+)-->', shell):
    svg = open('brand/icons/%s.svg' % name).read()
    svg = re.sub(r'<title>.*?</title>', '', svg).replace('<svg ', '<svg class="ico" aria-hidden="true" focusable="false" fill="currentColor" ', 1)
    shell = shell.replace('<!--ICON:%s-->' % name, svg)
# Roanoke lettering as inline SVG (outlined by make_lettering.py from the licensed font, which never ships)
LET = json.load(open('brand/lettering/lettering.json'))
for name, m in LET.items():
    svg = open('brand/lettering/%s.svg' % name).read().replace('<svg ', '<svg class="lt" aria-hidden="true" focusable="false" style="width:calc(var(--u) * %s);height:calc(var(--u) * %s);vertical-align:calc(var(--u) * -%s)" ' % (m['width'], m['ascent'] + m['descent'], m['descent']), 1)
    assert '<!--LETTER:%s-->' % name in shell, name
    shell = shell.replace('<!--LETTER:%s-->' % name, svg)   # the logo appears twice: desktop spot + phone header
page = shell.replace('<!--SNIPPET-->', '\n' + strip + '\n')
SCROLL_PAGE = (page.replace('scrollPage: "/",', 'scrollPage: "work-strip-test.html",', 1).replace('gridPage: "/grid",', 'gridPage: "work-grid-test.html",', 1)
  )
assert 'work-grid-test.html' in SCROLL_PAGE
put('work-strip-test.html', SCROLL_PAGE.replace('<!--ROW2-->', '').encode())
# WebGL test page: same page, webgl on, "vhs" load-in. Card images are inlined as data: URIs so WebGL may read them
# even when the page is opened straight from Finder (browsers block WebGL from reading files off disk otherwise).
def inline(m):
    kind, rel = m.group(1), m.group(2)
    fp = os.path.join(OUT, 'assets', rel)
    mime = {'jpg': 'image/jpeg', 'jpeg': 'image/jpeg', 'png': 'image/png', 'webp': 'image/webp', 'mp4': 'video/mp4'}[rel.rsplit('.', 1)[1].lower()]
    return '%s: "data:%s;base64,%s"' % (kind, mime, base64.b64encode(open(fp, 'rb').read()).decode())
GL_PAGE = SCROLL_PAGE.replace('<!--ROW2-->', '')
GL_PAGE = re.sub(r'(thumb|video): ASSET \+ "([^"]+)"', inline, GL_PAGE)
GL_PAGE = (GL_PAGE.replace('webgl: false,', 'webgl: true,', 1)
  .replace('glMotion: "ribbon-in-curve-drag",', 'glMotion: (location.hash.match(/motion=([\\w-]+)/) || [])[1] || "ribbon-in-curve-drag",', 1)
  .replace('scrollPage: "work-strip-test.html",', 'scrollPage: "work-strip-webgl-test.html",', 1)
  .replace('<title>Work strip test</title>', '<title>Work strip test (WebGL)</title>', 1)
  .replace('</nav>', ' · motion: ' + ' / '.join(LINK('motion', m) for m in ('ribbon-in-curve-drag', 'curve', 'ribbon', 'flex')) + '</nav>', 1))
assert 'webgl: true' in GL_PAGE and 'data:image/jpeg;base64' in GL_PAGE and 'motion=' in GL_PAGE
put('work-strip-webgl-test.html', GL_PAGE.encode())
# --- share set (the hosted link): index.html (WebGL strip) + grid.html, linked to each other, no inlined images
#     (over https the browser lets WebGL read the real files, so the page is ~2MB lighter)
SHARE_TITLE = '<title>batty.studio — work</title>'
def share(html):
    html = html.replace(TRACKS_TEST_JS, TRACKS_REAL_JS, 1)     # hosted pages: only real tracks (none yet = no player)
    return (html.replace('scrollPage: "work-strip-webgl-test.html",', 'scrollPage: "index.html",', 1)
                .replace('scrollPage: "work-strip-test.html",', 'scrollPage: "index.html",', 1)
                .replace('gridPage: "work-grid-test.html",', 'gridPage: "grid.html",', 1))
INDEX = (SCROLL_PAGE.replace('<!--ROW2-->', '').replace('webgl: false,', 'webgl: true,', 1)
  .replace('<title>Work strip test</title>', SHARE_TITLE, 1))
# opened from Finder (file://) the browser won't let WebGL read the images, so the curve can't run:
# send local double-clicks to the self-contained WebGL test page instead. Hosted, this line does nothing.
INDEX = INDEX.replace('<meta name="robots" content="noindex">', '<meta name="robots" content="noindex">\n<script>if(location.protocol==="file:")location.replace("work-strip-webgl-test.html"+location.hash)</script>', 1)
assert 'location.protocol==="file:")location.replace' in INDEX
put('index.html', share(INDEX).encode())
# grid page: same header, nav and row 1; row 2 under the bio / logo; contact + footer move down to make room
GRID_PH = 1190
GRID_PAGE = (SCROLL_PAGE.replace('layout: "rail",        // this page', 'layout: "grid",        // this page', 1)
  .replace('<title>Work strip test</title>', '<title>Work grid test</title>', 1)
  .replace('<main class="pg">', '<main class="pg" style="--ph:%d">' % GRID_PH, 1)
  .replace('<!--ROW2-->', '<div class="w strip" style="--x:0;--y:622;--w:1026"><div data-bw-row2></div></div>', 1)
  .replace('<p class="w contact" style="--x:614;--y:642;--w:399">', '<p class="w contact" style="--x:614;--y:1100;--w:399">', 1))
assert 'data-bw-row2' in GRID_PAGE and 'layout: "grid"' in GRID_PAGE and '--y:1100' in GRID_PAGE
put('work-grid-v1-test.html', GRID_PAGE.encode())   # the first grid (row 2 under the bio): kept for reference, no longer linked
# the grid (was "grid 2"): row 2 straight under row 1 (logo stays put, so only the top of row 2 shows in the first screen); bio moves below row 2
G2_ROW2, G2_BIO = 552, 965           # row 2 tucked 10 design px closer to the logo (bio follows)
G2_CONTACT = G2_BIO + 172            # same gap as bio -> contact on the homepage (470 -> 642)
GRID2_PAGE = (SCROLL_PAGE.replace('layout: "rail",        // this page', 'layout: "grid",        // this page', 1)
  .replace('scrollPage: "work-strip-test.html",', 'scrollPage: "work-strip-webgl-test.html",', 1)   # back to the WebGL strip, not the flat one
  .replace('<title>Work strip test</title>', '<title>Work grid test</title>', 1)
  .replace('<main class="pg">', '<main class="pg" style="--ph:%d">' % (G2_CONTACT + 90), 1)
  .replace('<!--ROW2-->', '<div class="w strip" style="--x:0;--y:%d;--w:1026"><div data-bw-row2></div></div>' % G2_ROW2, 1)
  .replace('<p class="w bio" style="--x:14;--y:470;--w:435"', '<p class="w bio" style="--x:14;--y:%d;--w:435"' % G2_BIO, 1)
  .replace('<p class="w contact" style="--x:614;--y:642;--w:399">', '<p class="w contact" style="--x:614;--y:%d;--w:399">' % G2_CONTACT, 1))
assert '--y:%d;--w:435' % G2_BIO in GRID2_PAGE and 'data-bw-row2' in GRID2_PAGE
# row 2 must peek in the first screen, or switching to grid looks like nothing happened. The page is laid out in width units
# (like Readymag), so on wide, short windows (1920x950) row 2 falls below the fold, and there is no room to lift it: the logo
# sits in the gap. So when less than 72px of row 2 shows, the page eases down just enough to show 120px, once, after the load-in.
PEEK = '''<script>
(function () {
  var r2 = document.querySelector("[data-bw-row2]"); if (!r2 || innerWidth <= 640) return;
  var moved = false; ["wheel", "touchstart", "keydown", "pointerdown"].forEach(function (e) { addEventListener(e, function () { moved = true; }, { once: true, passive: true }); });
  addEventListener("load", function () { setTimeout(function () {
    if (moved || scrollY > 0) return;
    var show = innerHeight - r2.getBoundingClientRect().top;
    if (show < 72) scrollTo({ top: 120 - show, behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
  }, 1100); });
})();
</script>'''
GRID2_PAGE = GRID2_PAGE.replace('</body>', PEEK + '\n</body>', 1)
put('work-grid-test.html', GRID2_PAGE.encode())   # the grid: row 2 under the logo, bio below it
put('grid.html', share(GRID2_PAGE).replace('<title>Work grid test</title>', SHARE_TITLE, 1).encode())
# the full-screen overlay version, kept for reference
OVERLAY_PAGE = page.replace('<!--ROW2-->', '').replace('gridMode: "page",', 'gridMode: "overlay",', 1).replace('<title>Work strip test</title>', '<title>Work strip test (grid overlay)</title>', 1)
assert 'gridMode: "overlay"' in OVERLAY_PAGE
put('work-strip-overlay-test.html', OVERLAY_PAGE.encode())
# the commit message for this build (I write it in commit-msg.txt); update-site.sh offers it and never copies it into the repo
if os.path.exists('commit-msg.txt'): shutil.copyfile('commit-msg.txt', os.path.join(OUT, '_commit.txt'))
print('built', OUT)
# the recording crops are only a fallback: drop them where the battystudio.xyz originals exist
for d in ('batty-sound', 'plume'):
    if os.path.exists(os.path.join(OUT, 'assets', d, 'thumb-3.jpg')):
        os.remove(os.path.join(OUT, 'assets', d, 'thumb-2.jpg'))
