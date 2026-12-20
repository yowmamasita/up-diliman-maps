"""Portable outlined labels, with the original wording in SVG titles."""

from functools import lru_cache
from html import escape

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

font = TTFont("source/SourceSans3.ttf")
cmap = font.getBestCmap()
units = font["head"].unitsPerEm


@lru_cache(None)
def glyphs(weight):
    return font.getGlyphSet(location={"wght": weight})


def width(text, size, weight, tracking=0):
    gs = glyphs(weight)
    return (
        sum(gs[cmap[ord(c)]].width for c in text) * size / units
        + max(0, len(text) - 1) * tracking
    )


def line(text, x, y, size, weight, color, align="middle", tracking=0, halo=0):
    gs = glyphs(weight)
    factor = size / units
    x -= {"start": 0, "middle": 0.5, "end": 1}[align] * width(
        text, size, weight, tracking
    )
    pen = SVGPathPen(gs, ntos=lambda v: str(round(v)))
    advance = 0
    for ch in text:
        glyph = gs[cmap[ord(ch)]]
        glyph.draw(TransformPen(pen, (1, 0, 0, 1, advance, 0)))
        advance += glyph.width + tracking / factor
    stroke = (
        f' stroke="#fffef6" stroke-width="{halo / factor:.1f}" paint-order="stroke fill" stroke-linejoin="round"'
        if halo
        else ""
    )
    return f'<path fill-rule="nonzero" transform="translate({x:.2f} {y:.2f}) scale({factor:.7f} {-factor:.7f})" fill="{color}"{stroke} d="{pen.getCommands()}"><title>{escape(text)}</title></path>'
