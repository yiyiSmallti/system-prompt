"""快速看图：读 .cache/scene.pkl，用 tracer.py 渲一组机位，拼成联系表。

    机位可以写名字，也可以写 x/y/z>x/y/z（站位的眼睛坐标 > 看向）
    python look.py 输出.jpg [--views a,b,c] [--size 640x360] [--cols 4] [--night] [--clay] [--noao] [--one 目录]
"""
import multiprocessing as mp
import sys
import time
import build
import numpy as np
from PIL import Image, ImageDraw
from render import VIEWS, look
from tracer import Tracer

_t = None


def _shot(j):
    n, W, H, ss, night, clay = j; t = time.time(); p, q = look(n) if isinstance(n, str) else n; im = _t.render(p, q, W, H, ss=ss, night=night, clay=clay); return n, im, time.time() - t


def tracer(ao=True):
    c = build.load_cache(); tex = build.textures(); A = c['ao'] if ao else None; o = [(a, (0, 0, 0), A[n] if A else None) for n, a in c['parts'].items()] + [(a, p, A[n] if A else None) for n, (a, p) in c['moving'].items()]; return Tracer(o, str(tex))


def shots(views, W=640, H=360, ss=2, night=False, clay=False, ao=True, n=4):
    global _t
    _t = _t or tracer(ao)
    with mp.get_context('fork').Pool(n) as p: return p.map(_shot, [(v, W, H, ss, night, clay) for v in views], chunksize=1)


def sheet(res, cols, path, names=None):
    W, H = res[0][1].size; R = -(-len(res) // cols); im = Image.new('RGB', (cols * W, R * H), 'white'); d = ImageDraw.Draw(im)
    for i, (n, q, _) in enumerate(res): x, y = i % cols * W, i // cols * H; im.paste(q, (x, y)); d.rectangle((x, y, x + 9 * len(str(n)) + 8, y + 15), fill=(30, 26, 60)); d.text((x + 4, y + 2), str(n), fill='white')
    im.save(path, quality=88)


if __name__ == '__main__':
    a = sys.argv[1:]; g = lambda k, d: a[a.index(k) + 1] if k in a else d; t = time.time(); W, H = map(int, g('--size', '640x360').split('x')); v = g('--views', ','.join(VIEWS)).split(','); v = [k if '>' not in k else tuple(tuple(map(float, q.split('/'))) for q in k.split('>')) for k in v]; r = shots(v, W, H, int(g('--ss', 2)), '--night' in a, '--clay' in a, '--noao' not in a); print('渲染', len(r), '张', round(time.time() - t, 1), '秒，单张', round(max(q[2] for q in r), 1))
    if '--one' in a: import os; os.makedirs(g('--one', ''), exist_ok=True); [q[1].save('%s/%s.jpg' % (g('--one', ''), q[0]), quality=92) for q in r]
    else: sheet(r, int(g('--cols', 4)), a[0])
