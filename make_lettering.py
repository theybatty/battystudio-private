"""Outline the two bits of Roanoke Script lettering (logo + footer) into SVG paths, so the hosted pages
never need the font file or an Adobe Fonts kit. Shaped with HarfBuzz (kerning, ligatures) like a browser,
with the same CSS letter-spacing. Output: brand/lettering/<name>.svg + lettering.json (sizes in design px)."""
import json, os
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, 'brand/fonts/RoanokeScript.ttf')
OUT = os.path.join(HERE, 'brand/lettering')
JOBS = {   # name: (text, font size, letter-spacing) in design px, as the live site sets them
    'logo': ('batty.studio', 57, -1),
    'human-designer': ('human designer', 26, -1),
}

def outline(text, size, spacing):
    blob = hb.Blob.from_file_path(FONT); face = hb.Face(blob); font = hb.Font(face)
    buf = hb.Buffer(); buf.add_str(text); buf.guess_segment_properties()
    hb.shape(font, buf, {'kern': True, 'liga': True, 'calt': True})
    tt = TTFont(FONT); gs = tt.getGlyphSet(); order = tt.getGlyphOrder()
    upm = tt['head'].unitsPerEm; k = size / upm
    asc, desc = tt['hhea'].ascent * k, -tt['hhea'].descent * k        # browsers on macOS use hhea for the line box
    pen = SVGPathPen(gs, ntos=lambda v: ('%.2f' % v).rstrip('0').rstrip('.')); x = 0.0   # 0.01px precision
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        name = order[info.codepoint]
        # font units -> px, flip y (fonts go up, SVG goes down); baseline at y = 0
        t = TransformPen(pen, (k, 0, 0, -k, x + pos.x_offset * k, -pos.y_offset * k))
        gs[name].draw(t)
        x += pos.x_advance * k + spacing                               # CSS adds letter-spacing after every glyph
    return pen.getCommands(), x, asc, desc

def main():
  os.makedirs(OUT, exist_ok=True); meta = {}
  for name, (text, size, spacing) in JOBS.items():
      d, w, asc, desc = outline(text, size, spacing)
      vb = '0 %.2f %.2f %.2f' % (-asc, w, asc + desc)
      svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="%s" fill="currentColor"><path d="%s"/></svg>' % (vb, d)
      open(os.path.join(OUT, name + '.svg'), 'w').write(svg)
      meta[name] = {'text': text, 'size': size, 'width': round(w, 2), 'ascent': round(asc, 2), 'descent': round(desc, 2), 'viewBox': vb}
      print(name, meta[name])
  json.dump(meta, open(os.path.join(OUT, 'lettering.json'), 'w'), indent=1)

if __name__ == '__main__': main()
