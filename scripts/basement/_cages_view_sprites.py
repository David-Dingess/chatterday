"""(Kept from the plate view rebuild, 2026-11-23: not a scene, the basement script skips files starting with _.) Draw the cages' own pieces with the scene's art kit and pack them on one sheet for the plate view (nothing
in the repo is written). Run from anywhere: python -I export_sprites.py <repo> <outdir>"""
import base64, importlib.util, io, json, os, sys
import numpy as np
from PIL import Image

repo, out = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.join(repo, 'scripts'))
spec = importlib.util.spec_from_file_location('mc', os.path.join(repo, 'scripts', 'make-clubhouse.py'))
mc = importlib.util.module_from_spec(spec); spec.loader.exec_module(mc)
s2 = importlib.util.spec_from_file_location('cart', os.path.join(repo, 'scripts', 'basement', '_cages_art.py'))
art = importlib.util.module_from_spec(s2); s2.loader.exec_module(art)
s3 = importlib.util.spec_from_file_location('mb', os.path.join(repo, 'scripts', 'make-basement.py'))
mb = importlib.util.module_from_spec(s3); s3.loader.exec_module(mb)
mc = mb.mc
mc.sign, mc.sign_width = mb.sign, mb.sign_width
mc.SEASON = 'summer'
art.setup(mc)


def edged(cv):
    a = np.pad(cv.a, ((1, 1), (1, 1), (0, 0)))
    return mc.outline(a)


pieces = {
    'machine': edged(art.machine()),
    'screen': edged(art.l_screen()),
    'bucket': edged(art.ball_bucket(True)),
    'bucket2': edged(art.ball_bucket(False)),
    'rake': edged(art.rake()),
}
for v in (1, 2):
    tr, sh = mc.tree('pine', v)
    im_ = Image.fromarray(np.ascontiguousarray(edged(tr)), 'RGBA')
    im_ = im_.resize((round(im_.width * 0.6), round(im_.height * 0.6)), Image.NEAREST)
    pieces['pine%d' % v] = np.array(im_)
# the arm sheet's frames as the room has them (1x), to reuse
arm = art.arm_sheet().a
pass

# pack in a row (shelf)
x, y, rowh, W = 0, 0, 0, 160
rects = {}
for k, a in pieces.items():
    h, w = a.shape[:2]
    if x + w > W:
        x, y, rowh = 0, y + rowh + 1, 0
    rects[k] = [x, y, w, h]
    x += w + 1; rowh = max(rowh, h)
H = y + rowh
sheet = np.zeros((H, W, 4), np.uint8)
for k, a in pieces.items():
    x, y, w, h = rects[k]
    sheet[y:y + h, x:x + w] = a
im = Image.fromarray(sheet, 'RGBA')
buf = io.BytesIO(); im.save(buf, 'PNG', optimize=True)
os.makedirs(out, exist_ok=True)
im.save(os.path.join(out, 'sheet.png'))
im.resize((W * 3, H * 3), Image.NEAREST).save(os.path.join(out, 'sheet3.png'))
b64 = base64.b64encode(buf.getvalue()).decode()
json.dump({'rects': rects, 'w': W, 'h': H, 'b64': b64, 'pivot': art.PIVOT, 'armcell': art.ARM_CELL, 'armn': art.ARM_N}, open(os.path.join(out, 'sheet.json'), 'w'))
print(W, H, len(b64), rects)
