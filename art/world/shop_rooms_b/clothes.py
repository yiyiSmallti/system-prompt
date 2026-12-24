# -*- coding: utf-8 -*-
"""衣服、人台、帽子、鞋、包。衣服一律用截面放样：衣身、袖子、领子各是立体的，正背两面分别画版型和褶皱。
挂着的衣服原点在领口正中，往下长；衣架钩往上勾住局部 y 方向的横杆（杆心在 z=HOOK）。正面朝 -Y。"""
import math
import random

from kit import (G, ball, box, card, cyl, disc, lathe, lerp, loft, prism, rrect, sheet, slab, smooth_path, soft, tube)
from paint import al, hx, mix, rgb, tone

sin, cos, pi, tau = math.sin, math.cos, math.pi, math.tau
HOOK = .088
CREAM, CORAL, INK = '#FFF6EA', '#F0826E', '#4A3A40'


def body(rings, n=14, rip=0, sq=.78, crease=70, fan=99):
    """rings: [(z, 半宽, 半厚, 前后偏移, 褶幅)] 由下往上。u 从左侧缝经正面绕到背面，v 由下摆到领口。
    最下面 fan 环的贴图铺满整圈（裙摆的褶跟着收腰）；再往上按裁片取：窄的地方只用前后片中间一段，花纹不挤。"""
    g = G(crease)
    P = []
    for z, hw, hd, cy, am in rings:
        row = []
        for j in range(n + 1):
            t = pi + tau * j / n
            c_, s_ = cos(t), sin(t)
            k = 1 + am * cos(rip * t + .6) if rip else 1
            row.append((hw * math.copysign(abs(c_) ** sq, c_) * k, hd * math.copysign(abs(s_) ** sq, s_) * k + cy, z))
        P.append(row)
    S_ = []
    for row in P:                                    # 横向按弧长分，侧面不挤
        s = [0]
        for a, b in zip(row, row[1:]):
            s.append(s[-1] + math.dist(a, b))
        S_.append(s)
    ref = max([s[-1] for s in S_[fan:]] or [1])
    W = [1 if i < fan else s[-1] / ref for i, s in enumerate(S_)]

    def U(i, j, back):
        return .25 + .5 * back + (S_[i][j] / S_[i][-1] - .25 - .5 * back) * W[i]
    V = [0]
    for a, b in zip(rings, rings[1:]):
        V.append(V[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    V = [v / V[-1] for v in V]                       # 纵向也按轮廓长度分，肩头不拉伸
    z0, z1 = rings[0][0], rings[-1][0]
    g.dim = (max(r[1] for r in rings) * 2, max(r[2] for r in rings) * 2, z1 - z0)
    for i in range(len(P) - 1):
        for j in range(n):
            q = [P[i][j], P[i][j + 1], P[i + 1][j + 1], P[i + 1][j]]
            v0, v1, bk = V[i], V[i + 1], j + .5 > n / 2
            g.face([g.p(*e) for e in q], [(U(i, j, bk), v0, 0, 0), (U(i, j + 1, bk), v0, 0, 0), (U(i + 1, j + 1, bk), v1, 0, 0), (U(i + 1, j, bk), v1, 0, 0)], 'side', 'cl')
    return g


def inside(rings, n=14, rip=0, sq=.78, k=.94, lip=None):
    """领口、下摆里侧看得见的一圈（法线朝内）。lip 是接在布边上的那一圈，不缩。"""
    g = body([(z, a * (1 if i == lip else k), d * (1 if i == lip else k), cy, am) for i, (z, a, d, cy, am) in enumerate(rings)], n, rip, sq)
    g.f = [f[::-1] for f in g.f]
    g.c = [c[::-1] for c in g.c]
    return g


def lid(ring, n, rip, sq, up=False):
    """密挂的衣服不做里子：下摆口、领口、腰口各用一片深色封住。"""
    z, a, d, cy, am = ring
    q = body([(z, a, d, cy, am), (z + .1, a, d, cy, am)], n, rip, sq)
    g = G()
    g.dim = (a * 2, d * 2, 0)
    P = [q.v[f[0]] for f in q.f[:n]]
    g.face([g.p(*p) for p in (P if up else P[::-1])], [(.5, .5, 0, 0)] * n, 't' if up else 'b')
    return g


# ------------------------------------------------------------------ 布料贴图：左半是正面，右半是背面

def _fabric(c, col, alt, motif, seed=1):
    w, h = c.w, c.h
    rg = random.Random(seed)
    c.vgrad(0, 0, w, h, tone(col, .025), tone(col, -.03))
    if motif == 'stripe':
        n = 9
        for i in range(n):
            c.rect(0, h * (.10 + i * .1), w, h * (.10 + i * .1) + h * .034, alt)
    elif motif == 'pin':
        for i in range(int(w / 7)):
            c.line([(i * 7 + 2, 0), (i * 7 + 2, h)], al(alt, .85), 1.5)
    elif motif == 'plaid':
        for i in range(7):
            c.rect(w * i / 7 + 3, 0, w * i / 7 + 11, h, al(alt, .38))
        for i in range(6):
            c.rect(0, h * i / 6 + 4, w, h * i / 6 + 13, al(alt, .38))
        for i in range(7):
            c.line([(w * i / 7 + 17, 0), (w * i / 7 + 17, h)], al('#FFFFFF', .6), 1.1)
    elif motif == 'dot':
        for i in range(17):
            for j in range(11):
                c.ell(w * (i + .5 * (j % 2)) / 16, h * j / 10, 2.4, None, alt)
    elif motif == 'floral':
        for i in range(46):
            x, y, q = rg.uniform(0, w), rg.uniform(0, h), rg.uniform(3.4, 5.6)
            cc = rg.choice([alt, '#FFFFFF', tone(alt, .10)])
            for k in range(5):
                a = tau * k / 5 + i
                c.ell(x + cos(a) * q * .62, y + sin(a) * q * .62, q * .5, None, cc)
            c.ell(x, y, q * .32, None, '#F6D27A')
            if i % 2:
                c.leaf(x + q, y + q * .6, 7, 3.2, 35, '#8FB37E')
    elif motif == 'knit':
        for i in range(int(w / 4) + 1):
            for j in range(int(h / 4) + 1):
                x, y = i * 4, j * 4
                c.line([(x - 1.8, y - 1.5), (x, y + 1.2), (x + 1.8, y - 1.5)], al(tone(col, -.07), .5), .8)
        for k in (.13, .25, .37, .63, .75, .87):
            for j in range(int(h / 11) + 1):
                y = j * 11
                c.arc(w * k - 2, y, 4, 5.8, 270, 450, al(tone(col, -.08), .75), 1.2)
                c.arc(w * k + 2, y + 5.5, 4, 5.8, 90, 270, al(tone(col, .07), .8), 1.2)
    elif motif == 'denim':
        for i in range(150):
            x, y = rg.uniform(0, w), rg.uniform(0, h)
            c.line([(x, y), (x + 5, y + 6)], al('#FFFFFF', .10), 1)
        with c.soft(8):
            c.ell(w * .25, h * .45, 15, h * .3, al('#FFFFFF', .22))
    # 褶皱：下摆往上、腋下斜向的柔和暗线
    dk = tone(mix(col, '#7A5A90', .22), -.10)
    with c.soft(2.2):
        for i in range(8):
            x = w * (i + rg.uniform(.2, .8)) / 8
            l = h * rg.uniform(.22, .5)
            c.poly(c.curve([(x - 3.4, h), (x + rg.uniform(-3, 3), h - l), (x + 3.4, h)], 5), al(dk, .42))
        for x0, k in ((.03, 1), (.47, -1), (.53, 1), (.97, -1)):
            for q in range(2):
                c.poly(c.curve([(w * x0, h * (.26 + q * .07)), (w * x0 + k * 17, h * (.36 + q * .09)), (w * x0, h * (.31 + q * .07))], 5), al(dk, .40))


def cloth(c, kind, col, alt, motif, mark=None, seed=1):
    w, h = c.w, c.h
    m, dk, lt = w * .25, tone(mix(col, '#6A4A80', .25), -.13), tone(col, .08)
    _fabric(c, col, alt, motif, seed)
    hem = lambda t, cc: (c.rect(0, h * (1 - t), w, h, cc), c.line([(0, h * (1 - t)), (w, h * (1 - t))], al(dk, .8), 1))

    def placket(x0, x1=None, n=5, y0=.05, y1=.95, bc='#FFFFFF'):
        c.line([(m - 5, h * y0), (m - 5, h * y1)], al(dk, .75), 1.2)
        c.line([(m + 5, h * y0), (m + 5, h * y1)], al(dk, .55), 1)
        for i in range(n):
            y = h * lerp(y0 + .05, y1 - .08, i / max(1, n - 1))
            c.ell(m, y, 2.3, None, bc, dk, .8)

    def pocket(x, y, a, b, flap=False):
        c.rect(x, y, x + a, y + b, None, 2, al(dk, .85), 1.3)
        if flap:
            c.rect(x - 1, y - 1, x + a + 1, y + b * .34, tone(col, .03), 1.5, al(dk, .85), 1.2)

    if kind == 'tee':
        hem(.045, tone(col, -.03))
        c.arc(m, 0, w * .085, h * .075, 0, 180, dk, 2.2)
        if mark == 'whale':
            c.whale(m - 1, h * .36, 15, '#5B9CF0', '#FFFFFF', spout='#8CC8F4')
        elif mark == 'heart':
            c.heart(m, h * .34, 10, CORAL)
        elif mark == 'text':
            c.text(m, h * .33, '换季', 'xiaowei', 19, alt)
            c.text(m, h * .46, 'WARDROBE', 'sansb', 5.5, alt)
        elif mark == 'sun':
            c.ell(m, h * .34, 9, None, '#F6C95C')
            for i in range(10):
                a = tau * i / 10
                c.line([(m + cos(a) * 11.5, h * .34 + sin(a) * 11.5), (m + cos(a) * 15, h * .34 + sin(a) * 15)], '#F6C95C', 1.8)
    elif kind == 'shirt':
        hem(.035, tone(col, -.02))
        placket(0, n=6)
        pocket(m + 11, h * .24, 15, 17)
        c.line([(w * .75, h * .08), (w * .75, h * .95)], al(dk, .35), 1)
        c.line([(w * .54, h * .09), (w * .96, h * .09)], al(dk, .6), 1)
    elif kind == 'knit':
        hem(.09, tone(col, -.05))
        for i in range(int(w / 3)):
            c.line([(i * 3, h * .915), (i * 3, h)], al(dk, .45), .9)
        if mark == 'cardigan':
            c.poly([(m - 13, 0), (m + 13, 0), (m, h * .34)], CREAM)
            c.line([(m - 13, 0), (m, h * .34), (m + 13, 0)], tone(col, -.08), 3)
            c.line([(m, h * .34), (m, h)], tone(col, -.10), 6)
            for i in range(4):
                c.ell(m, h * (.42 + i * .14), 2.6, None, '#FFF6E0', dk, .9)
        else:
            c.arc(m, 0, w * .09, h * .08, 0, 180, tone(col, -.10), 4)
    elif kind == 'hoodie':
        hem(.09, tone(col, -.05))
        for i in range(int(w / 3)):
            c.line([(i * 3, h * .915), (i * 3, h)], al(dk, .4), .9)
        c.poly([(m - 22, h * .86), (m - 15, h * .60), (m + 15, h * .60), (m + 22, h * .86)], tone(col, .02), al(dk, .9), 1.4)
        for k in (-1, 1):
            c.line(c.curve([(m + k * 5, h * .06), (m + k * 6, h * .16), (m + k * 5, h * .26)]), CREAM, 1.8)
        if mark:
            c.text(m, h * .43, mark, 'huangyou', 15, alt)
    elif kind == 'blazer':
        c.poly([(m - 12, 0), (m + 12, 0), (m, h * .40)], alt)
        c.line([(m, h * .10), (m, h * .38)], al(dk, .4), 1)
        for k in (-1, 1):
            c.poly([(m + k * 12, 0), (m + k * 24, h * .10), (m + k * 17, h * .15), (m + k * 20, h * .19), (m, h * .42)], tone(col, .035), al(dk, .9), 1.2)
            pocket(m + k * 20 - 8.5, h * .60, 17, 13, True)
        c.line([(m, h * .42), (m + 1.5, h)], al(dk, .9), 1.4)
        for i in range(2):
            c.ell(m + 4, h * (.46 + i * .13), 2.7, None, '#E9C98C', dk, .9)
        c.line([(w * .75, h * .10), (w * .75, h)], al(dk, .5), 1.1)
    elif kind == 'coat':
        for k in (-1, 1):
            c.poly([(m + k * 5, 0), (m + k * 25, h * .055), (m + k * 20, h * .10), (m + k * 24, h * .125), (m + k * 3, h * .24)], tone(col, .04), al(dk, .9), 1.2)
            pocket(m + k * 21 - 6, h * .52, 12, 16)
            for i in range(4):
                c.ell(m + k * 8, h * (.27 + i * .10), 2.4, None, '#8A5A48', dk, .8)
        c.line([(m + 13, h * .20), (m + 13, h)], al(dk, .9), 1.3)
        c.line([(w * .75, h * .48), (w * .75, h)], al(dk, .8), 1.2)
        c.poly([(w * .56, 0), (w * .94, 0), (w * .92, h * .16), (w * .75, h * .19), (w * .58, h * .16)], tone(col, .025), al(dk, .8), 1.1)
        hem(.02, tone(col, -.03))
    elif kind == 'dress':
        c.arc(m, 0, w * .10, h * .075, 0, 180, tone(col, -.10), 2)
        c.rect(0, h * .37, w, h * .40, tone(alt if motif == 'plain' else col, -.06))
        with c.soft(1.8):
            for i in range(18):
                x = w * (i + .5) / 18
                c.poly([(x, h * .40), (x - 3.2, h), (x + 3.2, h)], al(dk, .34))
        if mark == 'buttons':
            for i in range(4):
                c.ell(m, h * (.10 + i * .065), 2, None, '#FFFFFF', dk, .8)
        hem(.02, lt)
    elif kind == 'skirt':
        n = 22
        for i in range(n):
            x0, x1 = w * i / n, w * (i + 1) / n
            c.vgrad(x0, h * .10, x1, h, tone(col, .05), tone(col, -.10), horiz=True)
            c.line([(x0 + .5, h * .10), (x0 + .5, h)], al(dk, .75), 1.2)
        if motif == 'plaid':
            for i in range(5):
                c.rect(0, h * (.22 + i * .17), w, h * (.25 + i * .17), al(alt, .6))
        c.rect(0, 0, w, h * .11, tone(col, -.05))
        c.line([(0, h * .11), (w, h * .11)], dk, 1.2)
        c.ell(m, h * .055, 2.4, None, '#FFF6E0', dk, .8)
    elif kind == 'jeans':
        c.rect(0, 0, w, h * .09, tone(col, -.05))
        c.line([(0, h * .09), (w, h * .09)], '#E9B870', 1.2)
        c.ell(m, h * .045, 2.6, None, '#E9C98C')
        c.line([(m, h * .09), (m, h * .34)], '#E9B870', 1.2)
        for k in (-1, 1):
            c.arc(m + k * 25, h * .09, 13, h * .13, 0, 180, '#E9B870', 1.3)
            pocket(w * .75 + k * 12 - 8, h * .20, 16, h * .20)


def cloth_cell(K, kind, col, alt, motif='plain', mark=None, zoom=1.0):
    w, h = (196, 132) if kind not in ('coat', 'dress') else (196, 190)
    if kind == 'jeans':
        w, h = 196, 74
    key = f'cl_{kind}_{col}_{alt}_{motif}_{mark}'
    return K.cell(key, w, h, lambda c: cloth(c, kind, col, alt, motif, mark, len(key)), ss=3, zoom=zoom)


# ------------------------------------------------------------------ 挂着的衣服

LONG = {'coat', 'dress', 'jeans'}

RINGS = {
    # (z, 半宽, 半厚, 偏移, 褶幅)：由下摆到领口
    'tee': [(-.64, .235, .054, 0, .05), (-.40, .222, .052, 0, .02), (-.21, .222, .058, 0, 0), (-.085, .205, .048, 0, 0), (-.030, .115, .042, 0, 0), (0, .078, .036, 0, 0)],
    'shirt': [(-.72, .232, .054, 0, .06), (-.42, .220, .052, 0, .02), (-.21, .222, .058, 0, 0), (-.080, .208, .048, 0, 0), (-.026, .110, .042, 0, 0), (.004, .066, .036, 0, 0)],
    'knit': [(-.62, .222, .064, 0, .02), (-.57, .240, .074, 0, .03), (-.38, .238, .070, 0, .02), (-.21, .236, .070, 0, 0), (-.090, .216, .056, 0, 0), (-.030, .118, .048, 0, 0), (.002, .080, .042, 0, 0)],
    'hoodie': [(-.64, .228, .066, 0, .02), (-.585, .250, .080, 0, .03), (-.38, .246, .076, 0, .02), (-.21, .242, .074, 0, 0), (-.090, .222, .060, 0, 0), (-.030, .122, .050, 0, 0), (.004, .084, .046, 0, 0)],
    'blazer': [(-.72, .238, .062, 0, .02), (-.44, .212, .060, 0, 0), (-.22, .232, .066, 0, 0), (-.075, .222, .054, 0, 0), (-.026, .118, .046, 0, 0), (.002, .072, .040, 0, 0)],
    'coat': [(-1.06, .272, .080, 0, .06), (-.74, .246, .070, 0, .03), (-.46, .210, .060, 0, 0), (-.22, .238, .070, 0, 0), (-.075, .226, .056, 0, 0), (-.026, .120, .048, 0, 0), (.002, .074, .042, 0, 0)],
    'dress': [(-1.06, .300, .096, 0, .13), (-.72, .236, .074, 0, .10), (-.42, .160, .054, 0, .02), (-.22, .184, .060, 0, 0), (-.080, .176, .048, 0, 0), (-.026, .112, .040, 0, 0), (0, .086, .036, 0, 0)],
}
SLEEVE = {'tee': 'short', 'shirt': 'long', 'knit': 'long', 'hoodie': 'long', 'blazer': 'long', 'coat': 'long', 'dress': 'puff'}


def collar(b, p, z, hw=.070, hd=.042, h=.036, out=.026, gap=40, n=9):
    """翻领：绕领口一圈，正面留口，外翻。"""
    g = G(60)
    g.dim = (hw * 2, hd * 2, h)
    R = [(z - .004, 0), (z + h, .004), (z + h * .2, out)]
    pt = lambda t, k: (sin(t) * (hw + R[k][1]), -cos(t) * (hd + R[k][1]) , R[k][0] - (.016 if k == 2 else 0) * max(0, cos(t)))
    a0, a1 = math.radians(gap), math.radians(360 - gap)
    for i in range(n):
        t0, t1 = lerp(a0, a1, i / n), lerp(a0, a1, (i + 1) / n)
        for k in range(2):
            q = [pt(t0, k), pt(t1, k), pt(t1, k + 1), pt(t0, k + 1)]
            c = [(i / n, k / 2, 0, 0), ((i + 1) / n, k / 2, 0, 0), ((i + 1) / n, (k + 1) / 2, 0, 0), (i / n, (k + 1) / 2, 0, 0)]
            if k == 0:                              # 领座：里侧看得见
                g.face([g.p(*e) for e in q][::-1], c[::-1], 'side', 'cl')
            else:
                g.face([g.p(*e, 1) for e in q][::-1], c[::-1], 'side', 'cl')
    for t, rev in ((a0, False), (a1, True)):         # 两头封口，从开口处看不到里面
        q = [g.p(*pt(t, k), 2) for k in range(3)]
        g.face(q[::-1] if rev else q, [(.5, .5, 0, 0)] * 3, 'side', 'cl')
    b.put(g, p)


def sleeve_cell(K, kind, col, alt, motif, p, sp, zoom):
    """有花纹的料子，袖子单独裁一片，花纹和衣身一样大；素色直接借衣身背面那块。"""
    if motif == 'plain':
        return p.part(*sp)
    st = SLEEVE[kind]
    w, h = (80, 130) if st == 'long' else (92, 56)
    H = 190 if kind in ('coat', 'dress') else 132

    def fn(c):
        c.w, c.h = 196, H                            # 花纹按衣身那一整片的尺寸画，只裁一角
        _fabric(c, col, alt, motif, 5)
        c.w, c.h = w, h
    return K.cell(f'sl_{st}_{H}_{col}_{alt}_{motif}', w, h, fn, ss=3, zoom=zoom)


def sleeves(b, kind, p, R, lod, cuff=None, spread=1.0):
    """袖子从肩里长出来：第一环藏在衣身里，肩头自然圆过去，再略微前弯垂下。"""
    st = SLEEVE[kind]
    sh = R[-3]
    x0, z0 = sh[1] * .90, sh[0] - .030
    r0 = min(.066, sh[2] * 1.25)
    n = 5 if lod == 2 else 6 if lod else 8
    end = (False, cuff is None or st != 'long')
    for s in (-1, 1):
        q = lambda x, y, z: (s * (x0 + x * spread), y, z0 + z)
        if st == 'short':
            pts = [q(-.062, 0, .056), q(.006, 0, .020), q(.050, -.004, -.080), q(.072, -.006, -.165)]
            rr = [r0 * .52, r0 * .98, r0 * 1.06, r0 * 1.08]
        elif st == 'puff':
            pts = [q(-.056, 0, .054), q(.012, 0, .030), q(.044, -.002, -.040), q(.044, -.004, -.108), q(.036, -.004, -.146)]
            rr = [r0 * .50, r0 * 1.10, r0 * 1.28, r0 * 1.08, r0 * .72]
        else:
            pts = [q(-.062, 0, .056), q(.008, 0, .018), q(.044, -.006, -.140), q(.058, -.017, -.330), q(.054, -.031, -.520)]
            rr = [r0 * .52, r0 * .98, r0 * .97, r0 * .85, r0 * .70]
        b.put(tube(pts, rr, n, end, up=(0, 1, 0), crease=88), p)
        if cuff is not None and st == 'long':
            a, c_ = pts[-1], pts[-2]
            d = [a[i] - c_[i] for i in range(3)]
            l = math.sqrt(sum(t * t for t in d))
            e = tuple(a[i] + d[i] / l * .034 for i in range(3))
            b.put(tube([tuple(a[i] - d[i] / l * .004 for i in range(3)), e], [rr[-1] * 1.05, rr[-1] * 1.0], n, (False, True), up=(0, 1, 0), crease=70), cuff)


def hanger(b, wood, metal, w=.17, clip=0):
    """木衣架：两肩和金属钩。clip 是裤夹的厚度，夹住腰头前后两面。"""
    b.put(tube([(0, 0, .0), (0, 0, HOOK - .020), (.018, 0, HOOK + .002), (-.006, 0, HOOK + .017)], .0036, 3, False, up=(0, 1, 0)), metal)
    if clip:
        b.put(box(w * 2, .012, .018, .003), wood, 0, 0, -.010)
        for s in (-1, 1):
            b.put(box(.022, clip, .050, .003), metal, s * w * .72, 0, -.054)
    else:
        b.put(prism([(-w, -.075), (-w, -.088), (-.02, -.012), (.02, -.012), (w, -.088), (w, -.075), (.022, .010), (-.022, .010)], .016, 0), wood, 0, -.008, 0)


def garment(K, kind, col, alt=CREAM, motif='plain', mark=None, lod=True, hung=True, zoom=1.0):
    """一件挂着的衣服。lod=True 用在密挂的横杆上，False 用在正挂和人台旁。"""
    b, sw = K.b, K.sw
    n = 6 if lod == 2 else 10 if lod else 18
    wood, metal = sw('#D9A872'), sw('#E3B870', hi='#FFF2C8')
    p = cloth_cell(K, kind, col, alt, motif, mark, zoom)
    dk = sw(tone(mix(col, '#5A4068', .25), -.14)).flat(.4)
    if kind == 'skirt':
        R = [(-.56, .262, .082, 0, .10), (-.30, .206, .062, 0, .07), (-.075, .150, .036, 0, 0), (-.035, .146, .034, 0, 0)]
        g = body(R, (12 if lod == 2 else 16) if lod else 32, 10 if not lod else 5, .80)
        b.put(g, p)
        if lod:
            q = (12 if lod == 2 else 16, 5, .80)
            b.put(lid(R[0], *q), dk)
            b.put(lid(R[-1], *q, up=True), dk)
        else:
            b.put(inside(R[:2], 32, 10, .8, .86, 0), dk)
        if hung:
            hanger(b, wood, metal, .16, .066)
        return .56
    if kind == 'jeans':
        R = [(-.30, .192, .058, 0, 0), (-.16, .186, .056, 0, 0), (-.035, .160, .042, 0, 0)]
        b.put(body(R, n, 0, .72), p)
        b.put(lid(R[-1], n, 0, .72, up=True), dk)
        for s in (-1, 1):
            g = body([(-1.02, .080, .036, 0, 0), (-.62, .086, .040, 0, 0), (-.27, .096, .054, 0, 0)], 8, 0, .70)
            b.put(g, p.part(.10, .02, .24, .60), s * .098)
            b.put(tube([(s * .098 - .079, 0, -1.02), (s * .098 + .079, 0, -1.02)], [.034, .034], 6, True, up=(0, 1, 0)), sw(tone(col, .10)))
        if hung:
            hanger(b, wood, metal, .15, .084)
        return 1.02
    R = RINGS[kind]
    g = body(R, n if kind != 'dress' else n + 6, 6 if kind == 'dress' else 4, .74 if kind != 'dress' else .82, fan=3 if kind == 'dress' else 0)
    b.put(g, p, sway=lambda x, y, z: min(1, max(0, -z - .3)) * .25)
    if lod:
        q = (n, 4, .74) if kind != 'dress' else (n + 6, 6, .82)
        b.put(lid(R[0], *q), dk)
        b.put(lid(R[-1], *q, up=True), dk)
    else:
        b.put(inside(R[-2:], n, 0, .74, .94, 1), dk)
        b.put(inside([R[0], (R[0][0] + .05, *R[1][1:])], n if kind != 'dress' else n + 6, 6 if kind == 'dress' else 4, .74 if kind != 'dress' else .82, .87 if kind == 'dress' else .92, 0), dk)
    sp = {'tee': (.52, .55, .86, .80), 'shirt': (.52, .2, .70, .80), 'knit': (.52, .15, .72, .85), 'hoodie': (.52, .2, .70, .80), 'blazer': (.52, .3, .70, .80), 'coat': (.52, .3, .70, .70), 'dress': (.52, .66, .70, .90)}[kind]
    ps = sleeve_cell(K, kind, col, alt, motif, p, sp, zoom)
    if kind in ('knit', 'hoodie'):
        sleeves(b, kind, ps, R, lod, sw(tone(col, -.05)))
    else:
        sleeves(b, kind, ps, R, lod, sw(tone(col, -.03)) if kind in ('shirt', 'coat') else None)
    if kind in ('shirt', 'coat') or (kind == 'blazer' and not lod):
        cc = sw(tone(col, .05))
        k = 1.25 if kind != 'shirt' else 1.0
        collar(b, cc, -.002, .070, .040, .036 * k, .024 * k, 34 if kind == 'shirt' else 46, 7 if lod else 11)
    elif kind == 'hoodie':
        b.put(ball(.115, .070, .085, 8 if lod else 14, 4 if lod else 5, z0=-.8), sw(tone(col, .02)), 0, .050, -.040, rx=18)
        b.put(tube([(sin(t) * .080, -cos(t) * .048 - .006, .004 - .040 * max(0, cos(t))) for t in [math.radians(-150 + 300 * i / 6) for i in range(7)]], .015, 4), sw(tone(col, .02)))
    elif kind == 'knit':
        if mark != 'cardigan':
            b.put(tube([(sin(tau * i / 10) * .076, -cos(tau * i / 10) * .040, .004) for i in range(10)], .012, 4, closed=True, up=(0, 0, 1)), sw(tone(col, -.05)))
    if kind == 'coat':
        belt(b, R, sw(tone(col, -.08)), sw('#C08A5A'), -.44, lod)
    if hung:
        hanger(b, wood, metal, R[-3][1] * .80)
    return -R[0][0]


def belt(b, R, p, buckle, z, lod, k=1.07, h=.036, sq=.74):
    """腰带：贴着衣身一圈，正面打结垂下。"""
    lo = next(i for i in range(len(R) - 1) if R[i][0] <= z <= R[i + 1][0])
    t = (z - R[lo][0]) / (R[lo + 1][0] - R[lo][0])
    hw, hd, cy = (lerp(R[lo][i], R[lo + 1][i], t) for i in (1, 2, 3))
    b.put(body([(z - h / 2, hw * k, hd * k + .004, cy, 0), (z + h / 2, hw * k, hd * k + .004, cy, 0)], 12 if lod else 18, 0, sq), p)
    y = -hd * k - .010 + cy
    b.put(box(.050, .018, .048, .006), buckle, .010, y, z - .024)
    b.put(prism([(-.014, -.20), (.012, -.21), (.016, 0), (-.014, 0)], .006, 0, back=True), p, .034, y - .006, z - .010, ry=8)


# ------------------------------------------------------------------ 人台

FORM = [(0, .158, .108, 0, 0), (.055, .172, .122, 0, 0), (.13, .168, .120, 0, 0), (.24, .122, .092, 0, 0), (.32, .134, .102, -.006, 0), (.395, .156, .122, -.018, 0), (.46, .158, .104, -.006, 0), (.520, .152, .078, .004, 0), (.552, .100, .062, .008, 0), (.575, .054, .050, .008, 0), (.650, .047, .046, .004, 0)]


def _linen(c, col):
    w, h = c.w, c.h
    c.vgrad(0, 0, w, h, tone(col, .02), tone(col, -.03))
    for i in range(0, int(w), 3):
        c.line([(i, 0), (i, h)], al('#FFFFFF', .16), .8)
    for i in range(0, int(h), 3):
        c.line([(0, i), (w, i)], al('#B99C84', .10), .8)
    for x in (.125, .25, .375, .625, .75, .875):
        c.line(c.curve([(w * x, 0), (w * (x + (.012 if x < .5 else -.012)), h * .62), (w * x, h)], 6), al('#A98A74', .75), 1.3)
    for y in (.40, .63):
        c.line([(0, h * y), (w, h * y)], al('#A98A74', .55), 1.1)


def mannequin(K, x, y, z, yaw, outfit=(), col='#F1E4D2', base='round', h0=.93, seg=11):
    """无脸的半身人台：亚麻布面、木顶帽、金属立杆。outfit 是一串 (种类, 颜色, 配色, 花纹, 图案)。"""
    b, sw = K.b, K.sw
    brass, wood = sw('#DDB06A', hi='#FFF1C8'), sw('#C98F5C')
    with b.at(x, y, z, face=yaw, name='人台'):
        if base == 'round':
            b.put(lathe([(.170, 0), (.166, .014), (.030, .030), (.016, .06)], 15, crease=45), brass)
            b.put(tube([(0, 0, .05), (0, 0, h0 + .02)], .014, 9, False), brass)
        else:
            for i in range(3):
                a = tau * i / 3 + .5
                b.put(tube(smooth_path([(0, 0, .34), (sin(a) * .09, -cos(a) * .09, .22), (sin(a) * .20, -cos(a) * .20, .0052)], 2), [.016, .015, .014, .013, .012], 6), wood)
            b.put(tube([(0, 0, .30), (0, 0, h0 + .02)], .018, 9, False), wood)
        with b.at(0, 0, h0):
            p = K.cell('linen_' + col, 200, 206, lambda c: _linen(c, col))
            bare = not outfit
            g = body(FORM if bare else FORM[-5:], seg, 0, .92, 80)
            if not bare:
                z0 = FORM[-5][0] / FORM[-1][0]
                g.c = [[(u, z0 + v * (1 - z0), a, q) for u, v, a, q in c] for c in g.c]
            b.put(g, p)
            if bare:
                b.put(disc(1, seg, 0, up=False), wood, 0, 0, .002, k=(.150, .102, 1))
            b.put(cyl(.050, .014, 11), wood, 0, .004, .648)
            b.put(ball(.018, seg=7, rows=4), wood, 0, .004, .678)
            for o in outfit:
                worn(K, *o)


def worn(K, kind, col, alt=CREAM, motif='plain', mark=None):
    """穿在人台上的衣服：贴着人台的截面往外放一点。"""
    b, sw = K.b, K.sw
    F = lambda k, add, rows: [(z, a * k + add, d * k + add, cy, am) for z, a, d, cy, am in rows]
    top = FORM[3:9]
    dk = sw(tone(mix(col, '#5A4068', .25), -.14)).flat(.4)
    p = cloth_cell(K, 'skirt' if kind == 'longskirt' else kind, col, alt, motif, mark, 1.25)
    if kind in ('skirt', 'longskirt'):
        L = -.42 if kind == 'skirt' else -.68
        R = [(L, .285, .240, 0, .07), (L * .45, .232, .186, 0, .045), (.10, .186, .138, 0, .01), (.215, .136, .106, 0, 0), (.262, .132, .102, 0, 0)]
        b.put(body(R, 24, 8, .96), p, sway=lambda x, y, z: min(1, max(0, .1 - z)) * .4)
        b.put(inside([R[0], (R[0][0] + .16, .262, .216, 0, 0)], 24, 8, .96, .89, 0), dk)
        return
    if kind == 'dress':
        R = [(-.62, .310, .262, 0, .08), (-.24, .244, .196, 0, .055), (.08, .190, .142, 0, .02)] + F(1.0, .012, FORM[3:8]) + [(.545, .118, .070, .006, 0)]
        n = 21
    elif kind == 'coat':
        R = [(-.44, .262, .214, 0, .03), (-.12, .226, .176, 0, .02), (.10, .200, .150, 0, 0)] + F(1.04, .024, FORM[3:8]) + [(.560, .118, .082, .008, 0)]
        n = 18
    elif kind == 'blazer':
        R = [(-.055, .222, .173, 0, .01), (.10, .200, .152, 0, 0)] + F(1.03, .020, FORM[3:8]) + [(.556, .114, .078, .008, 0)]
        n = 17
    else:
        lo = {'tee': .05, 'shirt': -.02, 'knit': .02, 'hoodie': -.02}[kind]
        pad = {'tee': .010, 'shirt': .013, 'knit': .024, 'hoodie': .030}[kind]
        hm = (.205, .157) if kind in ('tee', 'shirt') else (.186, .134)  # 下摆要罩得住里面的裙褶
        R = [(lo, hm[0] + pad, hm[1] + pad, 0, .02), (.14, .176 + pad, .128 + pad, 0, .01)] + F(1.02, pad + .012, FORM[3:4]) + F(1.0, pad, FORM[4:8]) + [(.553, .104, .066, .008, 0)]
        n = 17
    g = body(R, n, 9 if kind == 'dress' else 5, .90, fan=4 if kind == 'dress' else 0)
    b.put(g, p, sway=lambda x, y, z: min(1, max(0, -z)) * .3)
    b.put(inside(R[:2], n, 9 if kind == 'dress' else 5, .90, .885 if kind == 'dress' else .92, 0), dk)
    ps = sleeve_cell(K, kind, col, alt, motif, p, (.52, .66, .70, .90) if kind == 'dress' else (.52, .55, .86, .80) if kind == 'tee' else (.52, .3, .70, .80), 1.25)
    sh = [(.505, .152 + (R[-2][1] - .152), .078, 0, 0)] + [(.55, .1, .06, 0, 0), (.56, .08, .05, 0, 0)]
    with b.at(0, .004, .0):
        sleeves(b, kind, ps, sh, False, sw(tone(col, -.05)) if kind in ('knit', 'hoodie', 'shirt', 'coat') else None, 1.0)
    if kind in ('shirt', 'coat', 'blazer'):
        k = 1.35 if kind != 'shirt' else 1.0
        collar(b, sw(tone(col, .05)), .552, .080, .060, .040 * k, .030 * k, 34 if kind == 'shirt' else 48, 13)
    elif kind == 'hoodie':
        b.put(ball(.120, .080, .090, 14, 6, z0=-.8), sw(tone(col, .02)), 0, .075, .520, rx=16)
    if kind == 'coat':
        belt(b, R, sw(tone(col, -.08)), sw('#C08A5A'), .235, False, 1.03, .040, .90)


# ------------------------------------------------------------------ 叠好的衣服

def folded(K, cols, w=.30, d=.24, h=.042, seed=1, k=1):
    """一摞叠好的针织：圆边、略歪，最上面看得见领口。"""
    b, sw = K.b, K.sw
    rg = random.Random(seed)
    for i, c in enumerate(cols):
        last = i == len(cols) - 1
        W, D_ = w * rg.uniform(.97, 1.03), d * rg.uniform(.97, 1.03)
        rings = [[(x, y, z) for x, y in rrect(W - 2 * e, D_ - 2 * e, .03, k)] for e, z in ((h * .36, 0), (0, h * .34), (0, h * .66), (h * .36, h))]
        g = loft(rings, caps=(False, False), crease=80)
        x_, y_, r_ = rg.uniform(-.006, .006), rg.uniform(-.006, .006), rg.uniform(-3, 3)
        b.put(g, sw(c), x_, y_, i * h, rz=r_)
        if last:
            e = h * .36
            b.put(slab(rrect(W - 2 * e, D_ - 2 * e, .03, k), .001, 0), {'t': K.cell(f'fold_{c}', 90, 72, lambda q, c=c: fold(q, c, True)), '*': False}, x_, y_, i * h + h - .001, rz=r_)
    return len(cols) * h


def fold(c, col, top):
    w, h = c.w, c.h
    dk = tone(mix(col, '#6A4A80', .25), -.13)
    c.rect(0, 0, w, h, tone(col, .02))
    for i in range(int(w / 5)):
        c.line([(i * 5, 0), (i * 5, h)], al(dk, .16), 1)
    if top:
        c.arc(w / 2, 6, 17, 13, 0, 180, dk, 2.4)
        c.ell(w / 2, 4, 14, 9, tone(col, -.10))
        c.line([(w * .16, 0), (w * .22, h)], al(dk, .7), 1.4)
        c.line([(w * .84, 0), (w * .78, h)], al(dk, .7), 1.4)


# ------------------------------------------------------------------ 帽子

def hat(K, kind, col, band=CORAL, seg=12):
    b, sw = K.b, K.sw
    p = sw(col)
    if kind in ('boater', 'wide'):
        r, br = (.088, .150) if kind == 'boater' else (.086, .205)
        h = .085 if kind == 'boater' else .105
        q = K.cell('straw_' + col, 120, 60, lambda c: strawhat(c, col))
        top = [(r, .010), (r * .98, h * .9), (r * .90, h), (0, h)] if kind == 'boater' else [(r, .010), (r * .92, h * .7), (r * .62, h), (0, h * .96)]
        dr = .004 if kind == 'boater' else -.024
        b.put(lathe([(r * .96, .002), (br, dr), (br, dr + .010), (r, .012)] + top[1:], seg, crease=48), q)
        b.put(lathe([(r * 1.012, .014), (r * 1.005, .044)], seg), sw(band))
        b.put(disc(r * .97, seg, .003, up=False), sw(tone(col, -.22)).flat(.5))
        b.put(ball(.018, .010, .012, 6, 4), sw(band), r * .72, -r * .74, .030, rz=45)
    elif kind == 'bucket':
        b.put(lathe([(.142, -.030), (.146, -.026), (.098, .024), (.090, .092), (.076, .104), (0, .106)], seg, crease=44), p)
        b.put(lathe([(.1018, .020), (.1000, .040)], seg), sw(tone(col, -.10)))
        b.put(lathe([(0, .012), (.090, .012), (.142, -.030)], seg, crease=30), sw(tone(col, -.20)).flat(.5))
        b.put(box(.030, .003, .018, 0, 'k'), sw(CREAM), 0, -.0975, .050)
    elif kind == 'beret':
        b.put(lathe([(.080, 0), (.084, .010), (.135, .034), (.132, .054), (.075, .078), (0, .082)], seg, crease=80), p, rx=8, ry=9)
        b.put(tube([(0, 0, .078), (.006, 0, .100)], .005, 5), p, rx=8, ry=9)
    else:                                            # cap
        b.put(ball(.092, .098, .100, seg, 5, z0=0), p, 0, 0, .004)
        b.put(disc(1, seg, .004, up=False, raw=True), sw(tone(col, -.20)).flat(.5), k=(.092, .098, 1))
        b.put(ball(.012, .012, .007, 7, 3, z0=0), sw(band), 0, 0, .102)
        P = [(-.075, 0), (-.070, -.060), (-.036, -.095), (0, -.102), (.036, -.095), (.070, -.060), (.075, 0)]
        b.put(slab(P, .008, .002, bottom=True), sw(band), 0, -.058, .006, rx=9)
        b.put(card(.050, .040), K.cell('capmark_' + col, 40, 32, lambda c: [c.rect(0, 0, 40, 32, col), c.heart(20, 17, 9, band)]), 0, -.0915, .034, rx=-17)


def strawhat(c, col):
    c.rect(0, 0, c.w, c.h, col)
    for j in range(12):
        c.line([(0, j * 5 + 2), (c.w, j * 5 + 2)], tone(col, -.09), 1.2)
    for i in range(30):
        c.line([(i * 4, 0), (i * 4 + 3, c.h)], al('#FFFFFF', .28), 1)


def hatstand(K, h=.16):
    b = K.b
    p = K.sw('#DDB06A', hi='#FFF1C8')
    b.put(lathe([(.057, 0), (.052, .010), (.007, .014), (.007, h)], 9, crease=40), p)
    b.put(ball(.060, .060, .050, 8, 3, z0=0), K.sw('#F1E4D2'), 0, 0, h - .006)
    b.put(disc(.060, 8, h - .006, up=False, raw=True), K.sw('#F1E4D2'))
    return h


# ------------------------------------------------------------------ 鞋

def shoe(K, kind, col, s=1, sole='#FFFFFF', alt=None, lod=True):
    """一只鞋，鞋头朝 -Y，原点在鞋底中心。s=±1 左右脚。"""
    b, sw = K.b, K.sw
    alt = alt or tone(col, .10)
    out = [(-.030, .125), (-.038, .070), (-.034, .015), (-.043, -.050), (-.040, -.100), (-.018, -.135), (.012, -.136), (.034, -.110), (.042, -.060), (.036, .010), (.037, .070), (.030, .125)]
    out = [(x * s, y) for x, y in out]
    if s < 0:
        out = out[::-1]
    lift = {'pump': .058, 'sandal': .034}.get(kind, 0)
    up = lambda y: lift * max(0, min(1, (y + .055) / .15)) ** 1.1
    if kind == 'sneaker':
        b.put(slab(out, .026, 0 if lod else .005), sw(sole))
        base = .024
    elif kind == 'boot':
        b.put(slab(out, .020, 0), sw(tone(col, -.16)))
        base = .018
    else:
        g = slab(out, .010, 0, bottom=lift > 0)
        g = g.warp(lambda x, y, z: (x, y, z + up(y)))
        b.put(g, sw('#E3BE92') if kind == 'sandal' else sw(tone(col, -.14)))
        base = .009
        if kind == 'pump':
            b.put(cyl(.0085, .056, 8, 0, r2=.017), sw(tone(col, -.12)), 0, .098, 0)
    if kind == 'sandal':
        for y, w in ((-.075, .043), (-.028, .040)):
            P = [(sin(t) * w, y, .012 + up(y) + cos(t) * .040) for t in [math.radians(-88 + 176 * i / 6) for i in range(7)]]
            b.put(tube(P, .010, 4, False, up=(0, 1, 0), flat=.5), sw(col))
        P = [(sin(t) * .036, .070 + cos(t) * .048, .052 + up(.1)) for t in [math.radians(-120 + 240 * i / 7) for i in range(8)]]
        b.put(tube(P, .007, 4, True, up=(0, 0, 1)), sw(col))
        return
    # 鞋面：沿长度的半圆截面
    tops = {'sneaker': [(.118, .029, .066), (.080, .036, .078), (.030, .035, .064), (-.030, .039, .052), (-.080, .040, .038), (-.118, .026, .026), (-.131, .010, .012)],
            'loafer': [(.118, .028, .048), (.080, .034, .050), (.030, .033, .040), (-.030, .038, .044), (-.080, .038, .032), (-.118, .024, .022), (-.131, .010, .010)],
            'pump': [(.118, .027, .044), (.080, .033, .038), (.030, .032, .022), (-.040, .036, .026), (-.085, .036, .026), (-.118, .022, .018), (-.131, .009, .009)],
            'boot': [(.116, .030, .085), (.080, .037, .090), (.030, .036, .080), (-.030, .039, .056), (-.080, .039, .040), (-.118, .025, .026), (-.131, .010, .012)]}[kind]
    rings = []
    m = 6 if lod else 8
    if lod:
        tops = [tops[i] for i in (0, 1, 2, 4, 5, 6)]
    for y, hw, h in tops:
        rings.append([(cos(pi * j / (m - 1)) * hw + (.004 * s if y < -.05 else 0), y, base + up(y) + sin(pi * j / (m - 1)) ** .8 * h) for j in range(m)])
    g = loft(rings, caps=(True, True), crease=60, closed=False)
    cell = K.cell(f'shoe_{kind}_{col}_{alt}', 96, 60, lambda c: shoeart(c, kind, col, alt))
    lo = -.131
    g.c = [[((g.v[i][1] - lo) / .25, min(1, max(0, (math.atan2(g.v[i][2] - base - up(g.v[i][1]), g.v[i][0] * s) / pi))), 0, 0) for i in f] for f in g.f]
    b.put(g, cell)
    if kind == 'boot':
        b.put(lathe([(.040, .07), (.046, .235), (.040, .235), (.036, .20)], 9, crease=50), cell.part(.66, .10, .98, .9), 0, .072, 0, k=(1, 1.12, 1))
    elif kind in ('sneaker', 'loafer'):
        z = tops[1][2] + base
        P = [(sin(t) * .027, .062 + -cos(t) * .046, z - .010 - .012 * max(0, cos(t))) for t in [tau * i / 7 for i in range(7)]]
        b.put(tube(P, .008, 3, closed=True, up=(0, 0, 1)), sw(alt if kind == 'sneaker' else tone(col, -.08)))
        b.put(disc(1, 7, 0), sw(tone(col, -.22)).flat(.4), 0, .062, z - .008, k=(.023, .040, 1))


def shoeart(c, kind, col, alt):
    w, h = c.w, c.h
    c.vgrad(0, 0, w, h, tone(col, .03), tone(col, -.03))
    # u：鞋头 0 → 鞋跟 1；v：绕鞋面，中间是鞋背
    if kind == 'sneaker':
        c.rect(0, h * .30, w * .14, h * .70, tone(col, -.06), 6)
        for i in range(5):
            x = w * (.24 + i * .075)
            c.line([(x, h * .40), (x + 4, h * .60)], '#FFFFFF', 2.4)
        for y in (.12, .88):
            c.poly([(w * .42, h * y - 6), (w * .72, h * y - 9), (w * .70, h * y + 3), (w * .46, h * y + 7)], alt)
        c.rect(w * .90, h * .1, w, h * .9, alt, 3)
    elif kind == 'loafer':
        c.arc(w * .10, h * .5, w * .30, h * .26, -90, 90, tone(col, -.13), 1.8)
        c.rect(w * .34, h * .22, w * .43, h * .78, alt, 2)
        c.rect(w * .37, h * .44, w * .40, h * .56, '#F2D08A')
    elif kind == 'boot':
        for i in range(5):
            c.line([(w * (.30 + i * .07), h * .42), (w * (.33 + i * .07), h * .58)], alt, 2)
        c.line([(0, h * .5), (w * .26, h * .5)], tone(col, -.1), 1.2)
    else:
        c.heart(w * .16, h * .5, 6, alt)


def pair(K, kind, col, x, y, z, yaw=180, sole='#FFFFFF', alt=None, k=1.0, gap=.055):
    b = K.b
    with b.at(x, y, z, face=yaw, k=k, name='鞋'):
        for s in (-1, 1):
            with b.at(s * gap, (s + 1) * .010, 0, face=180 + s * 5):
                shoe(K, kind, col, s, sole, alt)


# ------------------------------------------------------------------ 包

def bag(K, kind, col, alt='#E3B870', k=1.0):
    b, sw = K.b, K.sw
    p, hw = sw(col), sw(alt, hi='#FFF1C8')
    with b.at(0, 0, 0, k=k):
        if kind == 'tote':
            R = [[(x, y, z) for x, y in rrect(w, d, .02, 2)] for w, d, z in ((.24, .10, 0), (.27, .115, .04), (.29, .10, .20), (.30, .075, .25))]
            b.put(loft(R, caps=(False, True), crease=60), {'side': K.cell('tote_' + col, 180, 60, lambda c: totebag(c, col)), '*': sw(tone(col, -.18)).flat(.4)})
            for y in (-.030, .030):
                b.put(tube(smooth_path([(-.07, y, .22), (-.065, y * 1.1, .36), (0, y * 1.2, .405), (.065, y * 1.1, .36), (.07, y, .22)], 2), .0065, 4, False), sw(tone(col, -.12)))
        elif kind == 'bucket':
            b.put(lathe([(.075, 0), (.092, .02), (.100, .15), (.082, .20), (.088, .215), (.076, .20), (0, .188)], 14, crease=60), p)
            b.put(tube([(sin(tau * i / 12) * .087, -cos(tau * i / 12) * .087, .178) for i in range(12)], .005, 4, closed=True, up=(0, 0, 1)), hw)
            wire = smooth_path([(-.085, 0, .19), (-.06, 0, .33), (0, 0, .385), (.06, 0, .33), (.085, 0, .19)], 2)
            b.put(tube(wire, .007, 4, False), sw(tone(col, -.10)))
        else:                                        # 小方包：翻盖、金扣、链条
            b.put(soft(.21, .075, .145, .025, 1), p)
            b.put(prism(rrect(.216, .088, .03, 3), .012, .003), sw(tone(col, .03)), 0, -.046, .102)
            b.put(box(.208, .073, .012, .004, 'b'), sw(tone(col, .03)), 0, -.0065, .1385)
            b.put(cyl(.014, .008, 9), hw, 0, -.046, .072, rx=90)
            wire = smooth_path([(-.095, 0, .13), (-.075, .01, .26), (0, .015, .315), (.075, .01, .26), (.095, 0, .13)], 2)
            b.put(tube(wire, .0052, 4, False), hw)


def totebag(c, col):
    w, h = c.w, c.h
    c.vgrad(0, 0, w, h, tone(col, .03), tone(col, -.03))
    light = sum(rgb(col)[:3]) > 560
    t = CORAL if light else CREAM
    # 四面展开：印花落在朝 -Y 的那一面
    for x in (.825, .325):
        c.text(w * x, h * .46, '换季', 'xiaowei', 21, t)
        c.text(w * x, h * .76, 'WARDROBE', 'sansb', 5.2, t)
