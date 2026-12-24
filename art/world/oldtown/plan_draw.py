"""把 plan.py 画成平面图，检查用。"""
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
import plan as P
K = 12
def draw(path, lots=(), pts=(), k=K):
    S = int(146 * k) + 80
    im = Image.new('RGB', (S, S), '#cfc7b4'); d = ImageDraw.Draw(im)
    T = lambda q: [((x + 73) * k + 40, (73 - y) * k + 40) for x, y in np.atleast_2d(q)]
    f = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', 13)
    d.polygon(T(P.HILL), fill='#b6c49a'); d.polygon(T(P.TOP), fill='#98b07c')
    for n, l in P.LANES.items(): d.polygon(T(l.poly()), fill='#e6dcc8')
    d.polygon(T(P.MAIN.poly()), fill='#f0dcc0'); d.polygon(T(P.PLAZA), fill='#f6e4c4')
    d.polygon(T(P.CANAL.poly()), fill='#6fb4d8')
    st = [np.array([P.bs(a, -P.W_ST), P.bs(b, -P.W_ST), P.bs(b, P.W_ST), P.bs(a, P.W_ST)]) for a, b in ((P.S1A, P.S1B), (P.S2A, P.S2B))]
    for q in st: d.polygon(T(q), fill='#ffffff', outline='#777')
    d.polygon(T([P.bs(-4.2, -1.6), P.bs(4.2, -1.6), P.bs(4.2, 1.6), P.bs(-4.2, 1.6)]), fill='#d8a070')
    for l in lots:
        c = l.get('col', '#e8a890'); q = l['poly']
        d.polygon(T(q), fill=c, outline='#603020'); d.line(T(q[:2]), fill='#d02020', width=4)
        m = q.mean(0); d.text(T(m)[0], l['id'], font=f, fill='#201010', anchor='mm')
    for x, y, t in pts:
        a = T((x, y))[0]; d.ellipse([a[0] - 4, a[1] - 4, a[0] + 4, a[1] + 4], fill='#c02080'); d.text((a[0] + 6, a[1]), t, font=f, fill='#801050', anchor='lm')
    for v in range(-70, 71, 10):
        d.line(T([(v, -73), (v, 73)]), fill=('#00000060' if v else '#c00000'), width=1); d.line(T([(-73, v), (73, v)]), fill=('#000000' if v else '#c00000'), width=1)
        d.text(T((v, 73))[0], str(v), font=f, fill='#000', anchor='mb'); d.text((36, T((0, v))[0][1]), str(v), font=f, fill='#000', anchor='rm')
    im.save(path)
if __name__ == '__main__': draw(sys.argv[1])
