"""Redraws only what people hold (client/src/clubhouse-drinks.png) and its order in client/src/clubhouse.gen.ts
(`drinks`, `held`), from the pictures in make-clubhouse.py's drinks_sheet(), without redrawing the house.

    python scripts/make-drinks.py            (from the repo root)
    python scripts/make-drinks.py --preview  (also writes drinks-preview.png in the temp folder, every picture eight times the size)
"""
import importlib.util
import json
import os
import re
import sys
import tempfile

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
spec = importlib.util.spec_from_file_location('club', os.path.join(HERE, 'make-clubhouse.py'))
club = importlib.util.module_from_spec(spec)
spec.loader.exec_module(club)                    # (its main() only runs as a script: nothing of the house is drawn)

sheet = club.drinks_sheet()
club.big(sheet).save(os.path.join(ROOT, 'client', 'src', 'clubhouse-drinks.png'))

gen = os.path.join(ROOT, 'client', 'src', 'clubhouse.gen.ts')
with open(gen, encoding='utf8') as fh:
    text = fh.read()
held = dict(fridge=club.DRINKS, coffee=club.TABLE_THINGS, microwave=club.MICROWAVE_THINGS, console=club.CONSOLE_THINGS)
for key, value in (('drinks', club.HELD_SHEET), ('held', held)):
    pat = re.compile(r'"%s": (\[[^\]]*\]|\{[^}]*\})' % key)
    assert len(pat.findall(text)) == 1, key
    text = pat.sub(lambda _m, v=value, k=key: '"%s": %s' % (k, json.dumps(v)), text)
with open(gen, 'w', encoding='utf8', newline='\n') as fh:
    fh.write(text)

if '--preview' in sys.argv:
    im = Image.fromarray(sheet, 'RGBA')
    bg = Image.new('RGBA', im.size, (70, 74, 90, 255))
    bg.alpha_composite(im)
    out = os.path.join(tempfile.gettempdir(), 'drinks-preview.png')
    bg.resize((im.width * 8, im.height * 8), Image.NEAREST).save(out)
    print('preview:', out)
print('drinks written:', len(club.HELD_SHEET), 'pictures')
