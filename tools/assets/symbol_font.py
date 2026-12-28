"""Makes assets/fonts/Symbols.ttf: the five small signs Vazirmatn doesn't have.
A browser can't borrow them from another font, so the game brings its own.
Needs fontTools (pip install fonttools), so build_all.sh doesn't run it.
"""
import math, os, sys
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from manifest import record
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "fonts", "Symbols.ttf")


def shape(*outlines):
    pen = TTGlyphPen(None)
    for points in outlines:
        pen.moveTo(points[0])
        for p in points[1:]:
            pen.lineTo(p)
        pen.closePath()
    return pen.glyph()


def ring(cx, cy, rx, ry=None, hole=False):
    turn = 1 if hole else -1                       # Holes are drawn the other way round
    return [(round(cx + rx * math.cos(turn * a * math.pi / 24)), round(cy + (ry or rx) * math.sin(turn * a * math.pi / 24))) for a in range(48)]


glyphs = {
    ".notdef": shape(),
    "arrow": shape([(80, 350), (380, 620), (380, 420), (860, 420), (860, 280), (380, 280), (380, 80)]),
    "tick": shape([(90, 350), (180, 440), (360, 260), (740, 660), (830, 570), (360, 80)]),
    "circle": shape(ring(430, 350, 300), ring(430, 350, 225, hole=True)),
    "dot": shape(ring(430, 350, 300)),
    "note": shape(ring(250, 90, 170, 130), [(340, 90), (340, 760), (420, 760), (640, 560), (640, 380), (420, 540), (420, 90)]),
}
f = FontBuilder(1000, isTTF=True)
f.setupGlyphOrder(list(glyphs))
f.setupCharacterMap({0x2190: "arrow", 0x2713: "tick", 0x25CB: "circle", 0x25CF: "dot", 0x266A: "note"})
f.setupGlyf(glyphs)
f.setupHorizontalMetrics({g: (940 if g == "arrow" else 880, 0) for g in glyphs})
f.setupHorizontalHeader(ascent=900, descent=-200)
f.setupNameTable({"familyName": "Isfahan Symbols", "styleName": "Regular"})
f.setupOS2(sTypoAscender=900, sTypoDescender=-200, usWinAscent=900, usWinDescent=200)
f.setupPost()
f.save(OUT)
record([{"id": "symbols", "type": "font", "source": "tools/assets/symbol_font.py", "output": "assets/fonts/Symbols.ttf"}])
