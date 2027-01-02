# Adding or changing a project

Every tile on the strip is one entry in the `PROJECTS` list near the top of `build_site.py`, written as a JavaScript object
(the build pastes it into the page). Order in the list = order on the strip.

```js
{ slug: "aspca",                    // id: folder name under assets/, used in links (#lb-aspca) and data-slug
  title: "aspca",                   // the label under the tile
  meta: "a/b pushdown",             // the small bracketed text after the title (hidden on phones)
  type: "lightbox",                 // "lightbox" opens images/video over the page; "case" links out (see href)
  href: "https://…", newTab: true,  // case only: where it goes; newTab adds the ↗ arrow
  cursor: "visit",                  // word in the hover bubble (case only; default "view")
  featured: true,                   // the black "featured" bubble (one project)
  dark: true,                       // very dark thumb: bubble and badge switch to lavender on it
  pixel: true,                      // pixel art / dither: scale with hard pixels, never blurred
  intro: "pearl",                   // load-in on the strip: focus | signal | pearl | any lightbox effect (default dither)
  tip: "view on framer",            // tooltip on the title under the tile
  fxPal: ["#e85d24", "#ddd5e9"],    // optional: colours for dither/bloom (otherwise taken from the images automatically)
  fx: "dither",                     // lightbox entrance: cascade | pixel | dissolve | fluid | mosaic | pushdown | scan | blinds | bloom | dither | hatch | bloomdither | none (plain fade)
  thumb: ASSET + "aspca/thumb.jpg",
  images: [ ASSET + "aspca/01.jpg" ] }   // lightbox: one or more images, or a video (.mp4); the first one is what the entrance lands on
```

## Trying a lightbox entrance before you choose

Add `?fx=` to the address on any page: `http://localhost:8000/?fx=fluid`. That overrides every project's `fx` until you
remove it, so you can open each tile with each effect. Then write the one you like into the project's `fx`.

## Files

- Thumbs and full images: `brand/site/` (the build copies them into `assets/<slug>/`).
- Video: must live on the site itself (`brand/site/<slug>.mp4`). Streamed from another site (Dribbble, Vimeo) it plays, but
  WebGL isn't allowed to read it, so that project falls back to the plain fade.
- Compress video before adding it (1080p, H.264, no audio track for muted loops). Command:

```bash
ffmpeg -i "$HOME/Downloads/source.mp4" -an -c:v libx264 -preset veryfast -crf 23 -pix_fmt yuv420p -movflags +faststart "$HOME/Downloads/output.mp4"
```
