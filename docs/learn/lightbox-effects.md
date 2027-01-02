# How the lightbox entrances work

The code is in `readymag-work-strip.html`, section "lightbox entrance". About 150 lines: `fxMode`, `fxInit`, `fxTex`,
`cascade`. This walks through it in the order it runs.

## 1. The click

The page-wide click handler (section "routing") already opens the lightbox for links to `#lb-<slug>`. When the link is a
tile, it also passes `{ tile, x, y }`: which tile, and where the pointer was. `open()` hands that to `cascade()` instead of
showing the lightbox straight away.

`fxMode(project)` picks the effect: `?fx=` in the address first (for trying), then the project's `fx`, then
`OPTIONS.lbFx`, then `cascade`.

## 2. Waiting for the full image, without a blank screen

`cascade()` loads the full image (or the video's first frame) in the background. The lightbox only opens (`start()`) once
the textures are on the GPU, so the tile stays in view until the effect can start. Hovering a tile preloads its image
(the `pointerover` listener), so this wait is usually zero. After 0.9s (1.5s for video) it gives up and does the plain
fade: a slow network never gets a stuck page.

## 3. One canvas on top of everything

A full-screen `<canvas class="bw-lbfx">` sits above the lightbox (`z-index` one higher) with `pointer-events: none`.
WebGL draws into it; the real `<img>`/`<video>` is in the lightbox underneath, hidden (`.bw-fx` class) until the end.

Two textures: `uA` = the thumb (exactly as cropped in the tile: `uCrop` repeats the tile's `object-fit: cover`),
`uB` = the full image or video frame.

## 4. Two rectangles, one animation

- `S` = where the thumb is now (the tile's rectangle on screen).
- `D` = where the image will sit in the lightbox (fitted inside `.bw-lb-fig`, never upscaled, like the CSS does).

Every frame, `R` = a mix of `S` and `D` (cubic ease over 1s). Everything is drawn inside `R`, and its corners round from
0 to 22px (the `ROUND` line in the fragment shaders: a rounded-rectangle distance test that discards pixels outside).

## 5. Two kinds of effect

**Tiles** (`cascade`, `pixel`): the vertex shader does the work. `R` is cut into a grid (14 tiles across for cascade, 64
for pixel). Each tile gets a delay: its distance from the click, plus a little random. When its time comes, it turns
180° around its vertical middle: `cos(angle)` squeezes its width to nothing and back, `sin(angle)` darkens it and adds a
hint of perspective. Past 90° (`cos < 0`) the back face shows, which samples the full image.

**Per-pixel** (`dissolve`, `fluid`, `mosaic`): one rectangle, and the fragment shader decides every pixel:

- `dissolve`: each 3×3px block gets a fixed random number. A "front" moves out from the click; a block switches to the
  full image once the front passes its number. Random numbers + a moving threshold = a dithered dissolve.
- `fluid`: `fbm` (layered smooth noise) makes a flowing direction field. Both images are sampled slightly displaced
  along it, strongest mid-way (`sin` of progress), so they look liquid; a noisy front from the click blends one into
  the other.
- `mosaic`: the pixel's position is snapped to a grid (`floor(p / size) * size`) before sampling, so each block shows
  one colour. The block size steps 16 → 8 → 4 → 2 → 1px (`exp2` of a level) while the thumb crossfades to the image:
  real pixelation resolving.
- `pushdown`: a line `b` eases from the top to the bottom (with a little overshoot). Above it, the full image is drawn
  shifted up so its bottom edge sits on the line; below it, the thumb is drawn shifted down by the same amount. The thumb
  is pushed out of the frame by the image, like a pushdown banner. A soft dark band under the line fakes a shadow.
- `scan`: rows 4px tall. Even rows switch over top to bottom, odd rows bottom to top, so the two images interlace
  mid-way. Near each switching edge, the row's sample position is nudged sideways by a random amount that changes 30
  times a second: the glitch.
- `blinds`: 12 horizontal slats. Each turns over around its middle (same `cos` squeeze as cascade, but vertical), with a
  delay from the clicked row. Pixels outside the squeezed slat are discarded, so you see through the gaps.
- `bloom`: a cheap blur: 24 samples on two rings around each pixel, ring size rising and falling with `sin(progress·π)`.
  The bright parts of the blur (`max(blur - .35, 0)`) are added back on top (that's what makes light "bloom"), and a
  screen blend with the page lavender washes it out near the click. As the rings shrink to nothing the image is sharp.
- `dither`: a Bayer matrix (`b8`, an 8×8 grid of thresholds built from a tiny 2×2 one) gives every 2px cell a fixed
  number. Cells switch to the image when the front passes their number: an ordered pattern, not random like `dissolve`.
  The colours come from the images themselves: `fxPalette()` shrinks the thumb and the full image to 40×40, runs k-means
  (8 clusters, most common first) and sends them as `uPal`. Each pixel finds its two nearest palette colours and the
  Bayer number picks between them, so it reads as a print in the project's own inks. The palette starts at 3 colours,
  grows to 8, then fades into the real image. A project can set its own with `fxPal: ["#e85d24", …]`.
- `bloom`: the glow colour (`uTint`) is the lightest colour of that same palette, so it glows in the thumb's own light
  tone instead of white.
- `bloomdither`: dither with a glow on top. The glow uses the same ring blur as `bloom`, but on the two source images
  (not the dithered pixels, which would cost 12× the work), and it peaks earlier (`uP·1.35`), so the print is clear of it
  before it resolves.
- `hatch`: `fract((x + y) / 9px)` gives diagonal stripes 9px apart. A stripe shows the image where that value is below
  the front, so the lines start as hairlines and thicken until they touch; subtracting time makes them drift.

## 6. Handing over

When the last tile has landed (or 1.25s for the per-pixel ones), `done()` removes `.bw-fx` (the real image appears,
exactly where the canvas drew it) and the canvas fades out over 0.18s.

## Knobs

| Where | What it changes |
|---|---|
| `cols` in `cascade()` | tile count (14 / 64 across) |
| `dur` | how long one tile takes to flip (0.5 / 0.32s) |
| `.55` / `.5` next to `Math.sqrt(dx*dx+dy*dy)` | how far apart in time the ripple spreads |
| `Math.random() * .14` | how ragged the ripple is |
| `MOVE` | how long the grow from tile to lightbox takes (1s) |
| `floor(vP/3.)` in dissolve | dissolve grain size (3px) |
| `*.3` in fluid (`float s=`) | how strongly fluid warps |
| `mix(4.99, 0., …)` in mosaic | the biggest block (2^4 = 16px) |

## Things that went wrong on the way (worth knowing)

- **"program not linked":** a uniform used in both shaders (`uR`) must have the same precision in both. The fragment
  shader said `mediump`, the vertex shader defaults to `highp`. Fix: `precision highp float` in the fragment shader.
  Always check `LINK_STATUS` and log `getProgramInfoLog`.
- **Images from another site or from `file://`** can be shown but not read by WebGL (`texImage2D` throws a security
  error). The code catches it and falls back. That's why the test server (`python3 -m http.server`) is needed locally.
- **Same idea, two coordinate systems:** positions are in CSS pixels (`uV` = viewport size) and only converted to WebGL's
  −1…1 at the very end of the vertex shader. Texture coordinates run 0…1 with 0 at the top (no `UNPACK_FLIP_Y`).

## The strip's load-in uses the same shader

`tileFx()` borrows the lightbox canvas for the page's first seconds. It sits inside the strip (absolute, z-index 50), and
every frame draws each tile on screen as one rectangle, inside its 1.25px frame, with the same per-pixel program:

- `uA` is a 1×1 texture of the tile's plain background, `uB` is the thumb, cropped like the tile (`uCropB`). So any
  lightbox effect also works as a load-in ("from nothing to the picture"): `dither` is the default.
- Each project picks its own with `intro:` (see `docs/projects.md`). Tiles start 0.16s apart, each takes 1.3s, then the
  canvas fades off the real pictures in 0.3s.
- The three custom ones share a rule: no per-frame randomness (it reads as choppy, old video). Each move is one eased
  curve, `k = 1 - (1 - progress)^3`, and `a = 1 - k` fades every effect term out, so the last frame is the picture.
- `focus` (digital aura): `BL()` (a 24-sample soft blur) with a radius that clears from the subject outwards, so the
  edges sharpen last, like the image's own progressive blur; the picture also settles from 5% larger, and a little lift
  of the exposure fades. (First version was `gloss`, with a diagonal streak: cut.)
- `signal` (batty.sound): 9 horizontal slices (their edges wobble a little along smooth noise), each with one fixed
  sideways offset from `h()` that shrinks with `a²`, so they slide home instead of jittering. The copies to each side
  are turned to luminance and tinted with the picture's most saturated colour (`uAcc`): its own red fringes. Soft
  sine scanlines fade out.
- `pearl` (plume): a double exposure settling, as in the case study header: a pale, desaturated copy off to the right (its darks read as grey ghosts) slides into register, some columns (picked by smooth noise) are stretched downward like wet paint and draw back up, and a lavender wash and a faint thin-film sheen lift off.
  pearl white) that lifts with `a²`, a lavender multiply, and a faint cosine-palette thin-film sheen that peaks halfway.
