#!/usr/bin/env python3
"""Write js/glyphw.js: the advance of every glyph of the map's name font (fonts/Atlas Sans Bold, built by
tools/make_glyphs.cjs) in the units MapLibre lays text out in (24 per em).

js/prepare.js lays out a name's lines the way MapLibre does (balanced line breaks within text-max-width) to know
the size of its box before the map places it: where a name that moves aside from a marker will stand.

Usage: python3 -s tools/glyph_widths.py    (again after tools/make_glyphs.cjs changes the font)
"""
import glob
import json
import os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
FONT = os.path.join(ROOT, 'fonts', 'Atlas Sans Bold')
OUT = os.path.join(ROOT, 'js', 'glyphw.js')


def varint(b, i):
    r = s = 0
    while True:
        x = b[i]
        i += 1
        r |= (x & 0x7f) << s
        s += 7
        if x < 0x80:
            return r, i


def fields(b):
    """The fields of a protocol buffer message: [(field number, value)]."""
    i, out = 0, []
    while i < len(b):
        k, i = varint(b, i)
        f, w = k >> 3, k & 7
        if w == 0:
            v, i = varint(b, i)
        elif w == 2:
            n, i = varint(b, i)
            v = b[i:i + n]
            i += n
        elif w == 5:
            v, i = b[i:i + 4], i + 4
        elif w == 1:
            v, i = b[i:i + 8], i + 8
        else:
            raise ValueError('wire type %d' % w)
        out.append((f, v))
    return out


def main():
    adv = {}
    for path in sorted(glob.glob(os.path.join(FONT, '*.pbf'))):
        with open(path, 'rb') as fh:
            data = fh.read()
        for f, stack in fields(data):           # glyphs { stacks = 1 { glyphs = 3 { id = 1, advance = 7 } } }
            if f != 1:
                continue
            for f2, glyph in fields(stack):
                if f2 != 3:
                    continue
                g = {a: c for a, c in fields(glyph) if a != 2}
                adv[g[1]] = g.get(7, 0)
    starts = sorted({cp // 256 * 256 for cp in adv})
    top = max(adv.values())
    assert top < 80, top
    # one character per code point of each 256 block: '0' + the advance ('0' where the font has no glyph)
    blocks = {s: ''.join(chr(48 + adv.get(s + i, 0)) for i in range(256)) for s in starts}
    js = ('// The advance of each glyph of "Atlas Sans Bold" (fonts/, 24 units per em): for each block of 256 code points,\n'
          '// one character per code point, its char code less 48. Written by tools/glyph_widths.py from the glyph files.\n'
          'export const BOLD_ADV = ' + json.dumps(blocks, separators=(',', ':')) + ';\n')
    with open(OUT, 'w', encoding='utf-8') as fh:
        fh.write(js)
    print('wrote %s: %d glyphs in %d blocks, %d bytes' % (os.path.relpath(OUT, ROOT), len(adv), len(blocks), len(js)))


if __name__ == '__main__':
    main()
