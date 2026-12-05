"""WebP copies of the flag images the site shows (the build keeps writing PNG; the page loads these, which are
about 40% of the PNG size):
  data/flags/b/<id>.png   -> data/flags/w/<id>.webp   (the flag of a state at the time: map badges, panels)
  data/flags/now.png      -> data/flags/now.webp       (today's countries' flags, tools/make_now_flags.cjs)
Lossy at quality 90 (flags are flat colours; at the sizes shown the difference cannot be seen). Files whose PNG
did not change are left alone; WebP files without a PNG are removed. Run after tools/build_flags.py or
tools/make_now_flags.cjs, before tools/build_version.py.
"""
import glob
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FLAGS = os.path.join(ROOT, 'data', 'flags')


def convert(src, dst):
    if os.path.exists(dst) and os.path.getmtime(dst) >= os.path.getmtime(src):
        return False
    im = Image.open(src)
    im.load()
    tmp = dst + '.tmp'
    im.save(tmp, 'WEBP', quality=90, method=6)
    os.replace(tmp, dst)
    return True


def main():
    out = os.path.join(FLAGS, 'w')
    os.makedirs(out, exist_ok=True)
    pngs = sorted(glob.glob(os.path.join(FLAGS, 'b', '*.png')))
    want = set()
    n = 0
    for p in pngs:
        name = os.path.basename(p)[:-4] + '.webp'
        want.add(name)
        n += convert(p, os.path.join(out, name))
    gone = [f for f in os.listdir(out) if f.endswith('.webp') and f not in want]
    for f in gone:
        os.remove(os.path.join(out, f))
    n += convert(os.path.join(FLAGS, 'now.png'), os.path.join(FLAGS, 'now.webp'))
    kb = lambda files: sum(os.path.getsize(f) for f in files) // 1024
    print(f'webp: {len(pngs)} flags ({kb(pngs)} KB png -> {kb(glob.glob(os.path.join(out, "*.webp")))} KB webp), {n} written, {len(gone)} removed')


if __name__ == '__main__':
    main()
