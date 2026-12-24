# -*- coding: utf-8 -*-
"""三点咖啡的三十只钟：一年买一只，买回来就拨到三点整。西墙 26 只，拐过墙角、书架上方和旁边再挂 4 只。

每只钟一个函数，局部坐标以钟面中心为原点，背面贴墙（y=0），正面朝 -Y。要增减或挪位置，改最下面的 OLD / WEST / BACK 三张表。
"""
import random
from math import atan2, cos, pi, sin, tau

from kit import G, archpoly, box, cyl, disc, frame, lathe, prism
from paint import al, mix, rgb, tone
from props import board

INK, BRASS = '#2B3432', '#E0B45C'
PPM = 420                                 # 新钟贴图：每米多少像素
HUNG = []                                 # 挂上去的每一只：(墙, 沿墙位置, 高度, 款式)，验收时数一数

ROMAN = ('XII', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI')
# 指针外形：(横向, 朝前) 按表盘半径算；先分针，后时针
HANDS = {
    'bar': ([(-.036, -.16), (.036, -.16), (.026, .80), (-.026, .80)], [(-.056, -.14), (.056, -.14), (.044, .52), (-.044, .52)]),
    'leaf': ([(-.014, -.12), (.014, -.12), (.058, .32), (0, .86), (-.058, .32)], [(-.018, -.12), (.018, -.12), (.080, .26), (0, .58), (-.080, .26)]),
    'spade': ([(-.020, -.10), (.020, -.10), (.020, .50), (.070, .59), (0, .86), (-.070, .59), (-.020, .50)], [(-.026, -.10), (.026, -.10), (.026, .27), (.100, .37), (0, .61), (-.100, .37), (-.026, .27)]),
}


# ------------------------------------------------------------------ 画钟面

def hands(c, x, y, R, col, kind='bar', hub=None):
    """分针朝 12，时针朝 3，一分不差。"""
    m, h = HANDS[kind]
    for d, q in ((1, al('#4A3A70', .28)), (0, col)):
        dx, dy = d * R * .035, d * R * .06
        c.poly([(x + dx + v * R, y + dy + u * R) for u, v in h], q)
        c.poly([(x + dx + u * R, y + dy - v * R) for u, v in m], q)
    c.ell(x, y, R * .095, None, hub or col)
    c.ell(x, y, R * .035, None, tone(hub or col, .14))


def face(c, x, y, R, bg, ink, marks='line', num='xiaowei', fs=.29):
    """表盘底子和刻度。左上留一弯影子，像陷在框里。"""
    c.ell(x, y, R, None, mix(bg, '#5E4C8A', .28))
    c.ell(x + R * .02, y + R * .05, R * .965, R * .95, bg)
    for i in range(60 if marks == 'min' else 12):
        a = tau * i / (60 if marks == 'min' else 12)
        ux, uy = sin(a), -cos(a)
        at = lambda k: (x + ux * R * k, y + uy * R * k)
        big = i % (15 if marks == 'min' else 3) == 0
        if marks == 'min':
            c.line([at(.92), at(.70 if big else .77 if i % 5 == 0 else .86)], ink, R * (.066 if big else .046 if i % 5 == 0 else .016))
        elif marks == 'line':
            c.line([at(.88), at(.68 if big else .77)], ink, R * (.070 if big else .036))
        elif marks == 'dot':
            c.ell(*at(.79), R * (.078 if big else .046), None, ink)
        elif marks == 'four' and not big:
            c.ell(*at(.80), R * .036, None, ink)
        else:
            t = ROMAN[i] if marks == 'roman' else str(i or 12)
            c.text(*at(.745), t, num, R * (fs * .80 if marks == 'roman' else fs), ink)


def shine(c, x, y, R):
    """玻璃罩上的两道反光。"""
    c.arc(x, y, R * .84, R * .84, 200, 242, al('#FFFFFF', .75), R * .055, 10)
    c.arc(x, y, R * .84, R * .84, 250, 258, al('#FFFFFF', .75), R * .055, 4)


# ------------------------------------------------------------------ 搭外形

def ngon(r, n, off=0.0):
    return [(sin(-tau * i / n + off) * r, cos(-tau * i / n + off) * r) for i in range(n)]


def dial(P):
    """嵌在框里的表盘：整张只做成一个面，烘阴影时才会按面心取光，不会被框沿压黑。"""
    g = G()
    x0, x1, z0, z1 = min(p[0] for p in P), max(p[0] for p in P), min(p[1] for p in P), max(p[1] for p in P)
    g.dim = (x1 - x0, 0, z1 - z0)
    g.face([g.p(x, 0, z) for x, z in P], [((x - x0) / (x1 - x0), (z - z0) / (z1 - z0), x, z) for x, z in P], 'f', 'xz')
    return g


def plate(K, key, P, depth, art, side=None, bev=0.0, holes=None, y=0.0):
    """一块按剪影裁出来的板。正面按外形的包围盒贴一张画，art(c, X, Z, s) 里 X/Z 把米换成画布坐标。side=None 只要正面（嵌在框里的表盘）。"""
    xs, zs = [p[0] for p in P], [p[1] for p in P]
    x0, z1 = min(xs), max(zs)
    w, h = max(xs) - x0, z1 - min(zs)
    q = K.cell('ck_' + key, int(round(w * PPM)), int(round(h * PPM)), lambda c: art(c, lambda v: (v - x0) * PPM, lambda v: (z1 - v) * PPM, PPM))
    K.b.put(prism(P, depth, bev, holes=holes) if side is not None else dial(P), {'f': q, 'bev': q, '*': side or q}, 0, y - depth, 0)


def framed(K, key, P, k, depth, rim, art, sink=.035, bev=0.0):
    """有框的钟：框从墙面凸出 depth，表盘退进去 sink。"""
    Q = [(x * k, z * k) for x, z in P]
    K.b.put(frame(P, Q, depth, bev), rim, 0, -depth, 0)
    plate(K, key, Q, .004, art, y=-(depth - sink) + .004)


def rimmed(K, key, r, n, depth, bev, rims, side, bg, ink, marks, hand, kind, hub=None, more=None, fs=.29, num='xiaowei'):
    """最常见的圆钟：一块带倒角的圆饼，外圈几道颜色画在贴图上。rims 是从外往里的 (占半径比例, 颜色)。"""
    def art(c, X, Z, s):
        x, y, R = X(0), Z(0), r * s
        c.rect(0, 0, c.w, c.h, rims[0][1])
        for k, col in rims:
            c.ell(x, y, R * k, None, col)
        q = R * (rims[-1][0] - .02)
        face(c, x, y, q, bg, ink, marks, num, fs)
        if more:
            more(c, x, y, q)
        hands(c, x, y, q, hand, kind, hub)
        shine(c, x, y, q)
    plate(K, key, ngon(r, n), depth, art, side, bev)


# ------------------------------------------------------------------ 二十三只新钟

def station(K):
    """站台上退下来的大钟，红秒针带个圆头。"""
    def art(c, X, Z, s):
        x, y, R = X(0), Z(0), .23 * s
        c.rect(0, 0, c.w, c.h, '#FBFAF4')
        face(c, x, y, R * 1.03, '#FBFAF4', '#23282C', 'min')
        c.text(x, y + R * .40, '镜原站', 'xiaowei', R * .17, '#23282C', sp=2)
        hands(c, x, y, R, '#23282C')
        c.line([(x, y + R * .26), (x, y - R * .52)], '#D8402F', R * .030)
        c.ell(x, y - R * .58, R * .082, None, '#D8402F')
        c.ell(x, y, R * .058, None, '#D8402F')
        shine(c, x, y, R)
    framed(K, 'station', ngon(.26, 18), .885, .070, K.sw('#34424E', hi='#A9BACB'), art, .030)


def brassy(K):
    rimmed(K, 'brassy', .165, 14, .045, .014, ((1, '#C08F3A'), (.97, '#F0CE86'), (.90, '#D9A950'), (.86, '#A87A30')), K.brass, '#FFF6E2', '#3A3040', 'roman', '#2F3F6B', 'spade', BRASS)


def kitchen(K):
    rimmed(K, 'kitchen', .145, 12, .045, .012, ((1, '#B93A30'), (.96, '#E4594A'), (.84, '#9E2F28')), K.sw('#C94F43'), '#FFFDF6', '#4A3A34', 'num', '#2B2A33', 'bar', '#D8402F', fs=.31, num='kuaile')


def mint(K):
    rimmed(K, 'mint', .120, 12, .040, .012, ((1, '#6FB79C'), (.95, '#A6DCC6'), (.82, '#6FB79C')), K.sw('#8FD0B8'), '#FFFDF4', '#E9785C', 'dot', '#3B6350', 'bar', '#E9785C')


def ringlog(K):
    """锯下来的一截树，年轮就是表盘。"""
    rg = random.Random(7)
    P = [(x * (1 + rg.uniform(-.045, .045)), z * (1 + rg.uniform(-.045, .045))) for x, z in ngon(.180, 13)]

    def art(c, X, Z, s):
        x, y, g = X(0), Z(0), random.Random(3)
        c.rect(0, 0, c.w, c.h, '#6E4A34')
        c.poly([(X(a * .925), Z(b * .925)) for a, b in P], '#E3BC86')
        for i in range(10):
            k = .88 - i * .083
            c.poly(c.curve([(X(a * k) + g.uniform(-1, 1), Z(b * k) + g.uniform(-1, 1)) for a, b in P + P[:1]], 4), ('#EBC896', '#DDB27A')[i % 2], '#B98450', .9)
        for a, l in ((2.2, .150), (4.4, .120), (5.3, .155)):
            c.stroke([(x + sin(a) * l * s, y - cos(a) * l * s), (x + sin(a) * l * .35 * s, y - cos(a) * l * .35 * s)], 2.6, .5, '#9A6A40')
        for i in range(12):
            a = tau * i / 12
            c.ell(x + sin(a) * .132 * s, y - cos(a) * .132 * s, (5.2 if i % 3 == 0 else 3.4), None, '#F2CF82', '#8A6430', 1)
        hands(c, x, y, .150 * s, '#3E2A22', 'leaf', BRASS)
    plate(K, 'ringlog', P, .034, art, K.sw('#6E4A34'))


def vinyl(K):
    """跳针跳得没法听的唱片，装上机芯接着用。"""
    def art(c, X, Z, s):
        x, y, R = X(0), Z(0), .150 * s
        c.rect(0, 0, c.w, c.h, '#24232D')
        for i in range(9):
            c.ell(x, y, R * (.95 - i * .062), None, None, al('#8E8AA6', .42), .8)
        for a in (28, 208):
            c.poly([(x, y)] + [(x + R * .97 * cos((a + t) * pi / 180), y + R * .97 * sin((a + t) * pi / 180)) for t in range(0, 25, 4)], al('#C9C4E0', .22))
        c.ell(x, y, R * .36, None, '#E9785C')
        c.ell(x, y, R * .31, None, None, '#FFE2C8', 1.2)
        for i in range(12):
            a = tau * i / 12
            c.ell(x + sin(a) * R * .84, y - cos(a) * R * .84, R * (.052 if i % 3 == 0 else .030), None, '#FFF3DC')
        hands(c, x, y, R * .92, '#FFF8EA', 'bar', '#E0B45C')
    plate(K, 'vinyl', ngon(.150, 14), .012, art, K.sw('#23222B'))


def porthole(K):
    """船上拆下来的舷窗钟，黄铜圈上一圈铆钉。"""
    P, k = ngon(.165, 12), .74
    Q = [(x * k, z * k) for x, z in P]

    def rim(c):
        m = c.w / 2
        c.rect(0, 0, c.w, c.h, '#C2923C')
        c.ell(m, m, m * .97, None, '#EBC677')
        c.ell(m, m, m * .82, None, '#D2A24A')
        for i in range(8):
            a = tau * (i + .5) / 8
            c.ell(m + sin(a) * m * .88 + .6, m - cos(a) * m * .88 + 1, m * .060, None, '#8E6426')
            c.ell(m + sin(a) * m * .88, m - cos(a) * m * .88, m * .056, None, '#FBE6AE')

    def art(c, X, Z, s):
        x, y, R = X(0), Z(0), .165 * k * s
        c.rect(0, 0, c.w, c.h, '#25406E')
        face(c, x, y, R * 1.03, '#25406E', '#FFF0C8', 'line')
        for i in range(5):
            c.arc(x - R * .56 + i * R * .28, y + R * .62, R * .15, R * .12, 180, 360, '#7FB3E0', 1.6, 8)
        hands(c, x, y, R, '#FFF6DE', 'bar', BRASS)
        shine(c, x, y, R)
    K.b.put(frame(P, Q, .055, 0), {'f': K.cell('ck_portrim', 139, 139, rim), '*': K.brass}, 0, -.055, 0)
    plate(K, 'porthole', Q, .004, art, y=-.020)


def pocket(K):
    """放大了的怀表，顶上还有表把和吊环。"""
    b, sv = K.b, K.sw('#BFC3D4', hi='#FFFFFF')

    def sub(c, x, y, q):
        c.ell(x, y + q * .42, q * .20, None, '#ECE8F0', '#8E8AA6', .9)
        c.line([(x, y + q * .42), (x, y + q * .27)], '#4A4660', 1)
    rimmed(K, 'pocket', .115, 12, .032, .010, ((1, '#9EA2B8'), (.96, '#E6E8F2'), (.86, '#9296AE')), sv, '#FFFEFA', '#3A3848', 'roman', '#2F3F6B', 'spade', more=sub, fs=.31)
    b.put(box(.034, .024, .034, 0, 'kb'), sv, 0, -.016, .108)
    b.put(frame([(x, z + .166) for x, z in ngon(.034, 6)], [(x, z + .166) for x, z in ngon(.021, 6)], .010, 0), sv, 0, -.021, 0)


def china(K):
    """青花盘子钻了个眼。"""
    def art(c, X, Z, s):
        x, y, R, bl = X(0), Z(0), .160 * s, '#3A5FB0'
        c.rect(0, 0, c.w, c.h, '#FDFDFB')
        c.ell(x, y, R * .985, None, None, bl, 2.4)
        for i in range(16):
            a = 360 * i / 16
            ux, uy = cos(a * pi / 180), sin(a * pi / 180)
            c.arc(x + ux * R * .80, y + uy * R * .80, R * .115, R * .115, a - 95, a + 95, bl, 1.6, 10)
            c.ell(x + ux * R * .84, y + uy * R * .84, R * .032, None, bl)
        c.ell(x, y, R * .72, None, '#F1F4FB', bl, 1.6)
        c.ell(x + R * .012, y + R * .03, R * .69, R * .685, '#FFFFFF')
        for i in range(12):
            a = tau * i / 12
            c.ell(x + sin(a) * R * .60, y - cos(a) * R * .60, R * (.050 if i % 3 == 0 else .028), None, bl)
        c.whale(x - R * .06, y + R * .34, R * .15, bl, '#DCE6F8', '#FFFFFF')
        hands(c, x, y, R * .74, '#2A4684', 'leaf', '#C94F43')
    plate(K, 'china', ngon(.160, 14), .024, art, K.sw('#EDEFF6'), .018)


def sunburst(K):
    """太阳钟，长短两圈铜光芒。"""
    n = 24
    P = []
    for i in range(n):
        r = .112 if i % 2 else .205 if i % 4 else .265
        P.append((sin(-tau * i / n) * r, cos(-tau * i / n) * r))

    def rays(c, X, Z, s):
        c.rect(0, 0, c.w, c.h, '#D9A64A')
        for i in range(0, n, 2):
            t, a, b_ = P[i], P[i - 1], P[(i + 1) % n]
            c.poly([(X(0), Z(0)), (X(a[0]), Z(a[1])), (X(t[0]), Z(t[1]))], '#C08C36')
            c.poly([(X(0), Z(0)), (X(b_[0]), Z(b_[1])), (X(t[0]), Z(t[1]))], '#F3CF80')
    plate(K, 'sunray', P, .012, rays, K.brass)
    rimmed(K, 'sundial', .108, 12, .036, .010, ((1, '#B98635'), (.95, '#F0CC82'), (.84, '#A87A30')), K.brass, '#FFF7E4', '#7A4A2C', 'line', '#7A3E2C', 'bar', '#D8402F')


def oak(K):
    """北欧款方钟，橡木框。"""
    def art(c, X, Z, s):
        x, y, R = X(0), Z(0), .130 * s
        c.rect(0, 0, c.w, c.h, '#FBF7EC')
        c.rect(0, 0, c.w, 5, al('#6E5C96', .22))
        c.rect(0, 0, 4, c.h, al('#6E5C96', .16))
        for i in range(12):
            a = tau * i / 12
            c.line([(x + sin(a) * R * .88, y - cos(a) * R * .88), (x + sin(a) * R * .70, y - cos(a) * R * .70)], '#5A4636', 2.6 if i % 3 == 0 else 1.3)
        hands(c, x, y, R * .94, '#5A4636', 'bar', '#E9785C')
    framed(K, 'oak', [(-.150, -.150), (.150, -.150), (.150, .150), (-.150, .150)], .87, .045, K.OAK, art, .022, .008)


def tile(K):
    """花砖，斜着挂。"""
    h = .180

    def art(c, X, Z, s):
        x, y, te, mu = X(0), Z(0), '#3F8C86', '#E8B45E'
        c.rect(0, 0, c.w, c.h, '#F6EEDC')
        c.line([(X(0), Z(h * .93)), (X(h * .93), Z(0)), (X(0), Z(-h * .93)), (X(-h * .93), Z(0))], te, 3, True)
        for ux, uy in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            c.ell(X(ux * h), Z(uy * h), .082 * s, None, te)
            c.ell(X(ux * h), Z(uy * h), .056 * s, None, mu)
            c.ell(X(ux * h), Z(uy * h), .030 * s, None, '#F6EEDC')
        for ux, uy in ((1, 1), (1, -1), (-1, -1), (-1, 1)):
            for t in (-24, 0, 24):
                c.leaf(X(ux * .056), Z(uy * .056), .036 * s, .013 * s, atan2(-uy, ux) * 180 / pi + t, ('#C94F43', te)[t != 0])
        c.ell(x, y, .084 * s, None, te)
        face(c, x, y, .078 * s, '#FFFBF0', '#2F5E5A', 'four', fs=.36)
        hands(c, x, y, .078 * s, '#2F5E5A', 'leaf', '#C94F43')
    plate(K, 'tile', [(0, h), (-h, 0), (0, -h), (h, 0)], .022, art, K.sw('#E9DFC8'), .006)


def regulator(K):
    """老式长挂钟，玻璃窗里吊着钟摆。"""
    b, w, h, zb = K.b, .24, .60, -.44

    def art(c):
        W, H, m = c.w, c.h, c.w / 2
        c.vgrad(0, 0, W, H, '#8A5638', '#6E4230')
        for i in range(9):
            c.line([(6 + i * 11, 0), (8 + i * 11 - i % 3, H)], al('#5A3424', .35), 1)
        c.rect(5, 5, W - 5, H - 5, None, 4, '#B98450', 1.6)
        R = W * .385
        c.ell(m, H * .185, R * 1.12, None, '#4A2C20')
        c.ell(m, H * .185, R * 1.06, None, BRASS)
        face(c, m, H * .185, R, '#FFF8E6', '#3A2A26', 'roman', fs=.30)
        hands(c, m, H * .185, R, '#2B2A33', 'spade')
        x0, y0, x1, y1 = W * .20, H * .43, W * .80, H * .92
        c.rect(x0 - 4, y0 - 4, x1 + 4, y1 + 4, '#4A2C20', 5)
        c.vgrad(x0, y0, x1, y1, '#2E2430', '#46323A', 3)
        c.line([(m, y0), (m, y1 - 26)], '#F0CE86', 2.4)
        c.ell(m + 1.4, y1 - 23, 14.5, None, '#8E6426')
        c.ell(m, y1 - 25, 14.5, None, '#EBC677')
        c.ell(m - 4, y1 - 29, 5, None, '#FFF1C4')
        for k in (0, 9):
            c.poly([(x0 + 8 + k, y1), (x0 + 26 + k, y0), (x0 + 31 + k, y0), (x0 + 13 + k, y1)], al('#FFFFFF', .13))
    b.put(box(w, .095, h, .008, 'k'), {'f': K.cell('ck_regulator', int(w * PPM), int(h * PPM), art), '*': K.WAL}, 0, -.0475, zb)
    b.put(prism([(-.142, 0), (.142, 0), (.142, .026), (.085, .040), (.045, .082), (0, .096), (-.045, .082), (-.085, .040), (-.142, .026)], .112, 0), K.WAL, 0, -.112, zb + h - .004)
    b.put(prism([(-.118, 0), (-.070, -.045), (.070, -.045), (.118, 0)], .080, 0), K.WAL, 0, -.080, zb + .004)
    b.put(cyl(.018, .016, 8, .004), K.brass, 0, -.1115, zb + h + .040, rx=90)


def cuckoo(K):
    """布谷鸟钟：正好三点，小鸟永远探着头。"""
    b = K.b
    P = [(-.110, -.150), (.110, -.150), (.110, .060), (0, .185), (-.110, .060)]

    def art(c, X, Z, s):
        c.vgrad(0, 0, c.w, c.h, '#9A6440', '#7A4B34')
        for i in range(7):
            c.line([(X(-.110 + i * .036), 0), (X(-.110 + i * .036), c.h)], '#6A3F2C', 1.2)
        c.rect(X(-.034), Z(.140), X(.034), Z(.066), '#2E2024', 3)
        for k in (-1, 1):
            c.poly([(X(k * .034), Z(.140)), (X(k * .062), Z(.132)), (X(k * .062), Z(.060)), (X(k * .034), Z(.066))], '#C94F43', '#7E2E28', 1)
        c.ell(X(0), Z(.092), .021 * s, .023 * s, '#5B9CD8')
        c.ell(X(0), Z(.083), .013 * s, .012 * s, '#FFF6E4')
        for k in (-1, 1):
            c.ell(X(k * .008), Z(.101), 1.8, None, '#23222B')
        c.poly([(X(-.006), Z(.095)), (X(.006), Z(.095)), (X(0), Z(.082))], '#F2A03C')
        c.ell(X(0), Z(-.045), .088 * s, None, '#5A3424')
        face(c, X(0), Z(-.045), .081 * s, '#FFF3D6', '#7A3E2C', 'roman', fs=.32)
        hands(c, X(0), Z(-.045), .081 * s, '#FFFDF4', 'spade', '#C94F43')
        hands(c, X(0), Z(-.045), .077 * s, '#5A3424', 'spade', '#C94F43')
        for k in (-1, 1):
            for x, z, t, l in ((.092, -.135, 118, .045), (.100, -.128, 62, .045), (.086, -.140, 176, .040), (.098, .030, 250, .036), (.098, .030, 200, .032)):
                c.leaf(X(k * x), Z(z), l * s, .019 * s, 180 - t if k > 0 else t, ('#5C9A5E', '#7FB86E')[t % 4 == 0], '#CFE4B0')
    plate(K, 'cuckoo', P, .095, art, K.WAL)
    a = atan2(.125, .110)
    for k in (-1, 1):
        d, e = .1010, .0040                                          # 沿坡往下多少、往里吃进多少
        b.put(box(.210, .130, .016), K.sw('#5E3A2C', hi='#A9745A'), k * (d * cos(a) - e * sin(a)), -.065, .185 - d * sin(a) - e * cos(a), ry=k * a * 180 / pi)
        b.put(box(.004, .004, (.22, .17)[k > 0], 0, 'tb'), K.brass, k * .042, -.045, -.145 - (.22, .17)[k > 0])
        b.put(lathe([(0, 0), (.015, .012), (.017, .034), (.004, .062)], 6, crease=80), K.sw('#8A5638'), k * .042, -.045, -.195 - (.22, .17)[k > 0])


def honey(K):
    """六角蜂巢钟。"""
    def art(c, X, Z, s):
        x, y, R = X(0), Z(0), .125 * s
        c.rect(0, 0, c.w, c.h, '#FFF1C8')
        q = .030 * s
        for i in range(-3, 4):
            for j in range(-3, 4):
                hx_, hy = x + i * q * 1.5, y + (j + .5 * (i % 2)) * q * 1.732
                c.poly([(hx_ + cos(tau * t / 6) * q * .90, hy + sin(tau * t / 6) * q * .90) for t in range(6)], ('#FFE4A0', '#FFEBB6', '#FFD986')[(i * 2 + j) % 3])
        for i in range(12):
            a = tau * i / 12
            c.line([(x + sin(a) * R * .84, y - cos(a) * R * .84), (x + sin(a) * R * (.62 if i % 3 == 0 else .72), y - cos(a) * R * (.62 if i % 3 == 0 else .72))], '#8A5A24', 3.4 if i % 3 == 0 else 1.8)
        for k in (-1, 1):
            c.ell(x - R * .30 + k * 3.4, y + R * .36, 3.6, 5.4, al('#FFFFFF', .95))
        c.ell(x - R * .30, y + R * .43, 6.6, 4.8, '#F2B43C')
        for k in (-1, 1, 3):
            c.line([(x - R * .30 + k * 1.7, y + R * .43 - 4), (x - R * .30 + k * 1.7, y + R * .43 + 4)], '#4A3424', 1.5)
        hands(c, x, y, R * .90, '#6A4220', 'bar', '#E9785C')
    framed(K, 'honey', ngon(.158, 6, pi / 6), .84, .045, K.sw('#E3A53E', hi='#FFE3A0'), art, .024)


def dropdial(K):
    """八角挂钟，下面拖一只小摆箱。"""
    b, off = K.b, pi / 8

    def art(c, X, Z, s):
        x, y, R = X(0), Z(0), .142 * s
        c.rect(0, 0, c.w, c.h, '#4A2C20')
        c.ell(x, y, R * .985, None, BRASS)
        face(c, x, y, R * .93, '#FFF8E8', '#33302E', 'num', fs=.27)
        hands(c, x, y, R * .93, '#33302E', 'spade')
        shine(c, x, y, R * .93)

    def door(c):
        W, H = c.w, c.h
        c.vgrad(0, 0, W, H, '#8A5638', '#734630')
        c.rect(8, 9, W - 8, H - 9, '#4A2C20', 5)
        c.vgrad(11, 12, W - 11, H - 12, '#3A2A36', '#54404A', 4)
        c.line([(W / 2, 12), (W / 2, H - 28)], '#F0CE86', 2)
        c.ell(W / 2, H - 27, 10, None, '#EBC677', '#8E6426', 1)
        c.poly([(16, H - 13), (30, 13), (36, 13), (22, H - 13)], al('#FFFFFF', .16))
    framed(K, 'dropdial', ngon(.178, 8, off), .855, .065, K.WAL, art, .028)
    b.put(box(.165, .050, .170, .006, 'kt'), {'f': K.cell('ck_dropdoor', int(.165 * PPM), int(.170 * PPM), door), '*': K.WAL}, 0, -.025, -.318)


def cathedral(K):
    """拱顶座钟，站在自己的小搁板上。"""
    b, zb = K.b, -.175

    def art(c, X, Z, s):
        c.vgrad(0, 0, c.w, c.h, '#A2483C', '#7E332E')
        A = [(X(x * .86), Z(z * .91 + zb + .012)) for x, z in archpoly(.230, .310, 14)]
        c.line(A, '#E8C06A', 2, True)
        c.ell(X(0), Z(.010), .088 * s, None, '#5E2420')
        c.ell(X(0), Z(.010), .083 * s, None, BRASS)
        face(c, X(0), Z(.010), .076 * s, '#FFF9EA', '#4A2A24', 'four', fs=.36)
        hands(c, X(0), Z(.010), .076 * s, '#3A2A3A', 'leaf', '#C94F43')
        c.moon(X(-.004), Z(-.122), .018 * s, '#F2D08A', '#86382F')
        for k in (-1, 1):
            c.star(X(k * .048), Z(-.122), .011 * s, '#F2D08A')
    plate(K, 'cathedral', [(x, z + zb) for x, z in archpoly(.230, .310, 8)], .078, art, K.sw('#8A3E34', hi='#D98A78'), .006)
    b.put(box(.290, .100, .018, .004, 'k'), K.WAL, 0, -.050, zb - .016)
    for s in (-1, 1):
        b.put(prism([(0, 0), (.060, 0), (.060, -.010), (.010, -.055), (0, -.055)], .012, 0, back=True).turn(rz=-90), K.WAL, s * .100, 0, zb - .014, k=(1, 1, 1))


def cat(K):
    """店猫拿铁的同款钟，尾巴当摆。"""
    half = [(.060, -.125), (.105, -.075), (.113, -.010), (.086, .058), (.099, .105), (.094, .155), (.086, .216), (.038, .182)]
    P = half + [(-x, z) for x, z in half[::-1]]
    d = '#D27F32'

    def art(c, X, Z, s):
        c.vgrad(0, 0, c.w, c.h, '#F2A652', '#EE9A45')
        for k in (-1, 1):
            for i in range(3):
                c.stroke([(X(k * .116), Z(.030 - i * .042)), (X(k * .080), Z(.022 - i * .042))], 8, 1, d)
            c.stroke([(X(k * .102), Z(.128)), (X(k * .070), Z(.122))], 7, 1, d)
            c.poly([(X(k * .083), Z(.204)), (X(k * .087), Z(.168)), (X(k * .053), Z(.184))], '#F7B9A4')
            c.ell(X(k * .038), Z(.130), .0215 * s, .0235 * s, '#FFFDF0', '#8A4A20', 1)
            c.ell(X(k * .038 + .0085), Z(.130), .0085 * s, .0165 * s, '#2B2A33')
            c.ell(X(k * .038 + .0065), Z(.137), 1.5, None, '#FFFFFF')
            for t in (0, 1):
                c.line([(X(k * .046), Z(.097 - t * .007)), (X(k * .090), Z(.102 - t * .016))], '#FFF6E4', 1.2)
        for q in (-1, 0, 1):
            c.stroke([(X(q * .020), Z(.186)), (X(q * .015), Z(.156))], 5, 1, d)
        c.ell(X(0), Z(.093), .031 * s, .018 * s, '#FFF6E4')
        c.poly([(X(-.008), Z(.106)), (X(.008), Z(.106)), (X(0), Z(.097))], '#D9685A')
        for k in (-1, 1):
            c.arc(X(k * .0075), Z(.0955), .0075 * s, .006 * s, 10, 170, '#6A3A24', 1.4, 8)
        c.rect(X(-.092), Z(.066), X(.092), Z(.050), '#C94F43')
        c.ell(X(0), Z(-.036), .083 * s, None, '#B9642A')
        face(c, X(0), Z(-.036), .077 * s, '#FFF9EC', '#7A3E2C', 'four', fs=.34, num='kuaile')
        hands(c, X(0), Z(-.036), .077 * s, '#5A3424', 'bar', '#C94F43')
        c.ell(X(0), Z(.050), .012 * s, None, '#F2CF6A', '#A87A30', 1)
    plate(K, 'cat', P, .036, art, K.sw(d))
    K.b.put(prism([(-.011, -.112), (.012, -.112), (.013, -.180), (.040, -.216), (.030, -.238), (-.009, -.202)], .018, 0), K.sw(d), 0, -.018, 0)


def mug(K):
    """马克杯钟。"""
    P = [(-.120, .100), (-.108, -.078), (-.082, -.108), (.082, -.108), (.106, -.082), (.110, -.054), (.156, -.046), (.186, -.012), (.186, .038), (.158, .070), (.118, .074), (.120, .100)]
    H = [(.1125, -.022), (.142, -.018), (.157, .002), (.157, .026), (.143, .042), (.1165, .044)]

    def art(c, X, Z, s):
        c.vgrad(0, 0, c.w, c.h, '#FFFEFA', '#F1ECF2')
        c.rect(0, Z(.100), X(.121), Z(.084), '#6A3E2A')
        c.rect(0, Z(-.070), X(.112), Z(-.088), '#5B8A70')
        c.ell(X(0), Z(.004), .076 * s, None, '#5B8A70')
        face(c, X(0), Z(.004), .070 * s, '#FFFDF4', '#2F5245', 'dot')
        hands(c, X(0), Z(.004), .070 * s, '#2F5245', 'bar', '#E9785C')
    plate(K, 'mug', P, .040, art, K.sw('#F4F0F2'), holes=[H])


def moon(K):
    """弯月抱着一小片夜空。"""
    R, r, d = .175, .134, .078
    x = (d * d + R * R - r * r) / 2 / d
    a, e = atan2((R * R - x * x) ** .5, x), atan2((R * R - x * x) ** .5, x - d)
    P = [(cos(a + (tau - 2 * a) * i / 10) * R, sin(a + (tau - 2 * a) * i / 10) * R) for i in range(11)]
    P += [(d + cos(-e - (tau - 2 * e) * i / 7) * r, sin(-e - (tau - 2 * e) * i / 7) * r) for i in range(1, 7)]

    def art(c, X, Z, s):
        c.vgrad(0, 0, c.w, c.h, '#FBE3A0', '#F0C566')
        for u, v, q in ((-.120, .080, .013), (-.142, -.030, .010), (-.090, -.118, .015), (.010, .152, .009)):
            c.ell(X(u), Z(v), q * s, None, '#E6B658')
            c.ell(X(u) + 1, Z(v) + 1.2, q * s * .8, None, '#F0CB78')
        c.arc(X(-.098), Z(.022), .016 * s, .010 * s, 15, 165, '#8A5A24', 2, 8)
        c.arc(X(-.086), Z(-.030), .012 * s, .009 * s, 20, 150, '#8A5A24', 1.8, 8)
        c.ell(X(-.112), Z(-.012), .012 * s, .008 * s, al('#F09A7A', .75))
    plate(K, 'moon', P, .030, art, K.sw('#D9A64A'))

    def sky(c, X, Z, s):
        x_, y = X(0), Z(0)
        c.rect(0, 0, c.w, c.h, '#F6D98E')
        face(c, x_, y, .082 * s, '#2B3A66', '#FFF0C8', 'dot')
        for u, v, q in ((-.030, -.034, 3.4), (.030, -.040, 2.4), (-.036, .026, 2.2)):
            c.star(X(u), Z(v), q, '#F6D98E')
        hands(c, x_, y, .082 * s, '#FFFDF4', 'leaf', BRASS)
    with K.b.at(.076, 0, 0):
        plate(K, 'moonsky', ngon(.090, 12), .024, sky, K.brass)


def whale(K):
    """小鲸钟，和拉面店那只是一家的。"""
    q = .165
    O = [(-1.0, .05), (-.96, -.28), (-.7, -.52), (-.3, -.6), (.1, -.5), (.42, -.24), (.66, -.12), (.80, -.30), (.78, -.62), (1.03, -.37), (1.32, -.62), (1.30, -.24), (.98, .08), (.78, .30), (.42, .48), (-.1, .56), (-.6, .5), (-.9, .32)]

    def art(c, X, Z, s):
        c.rect(0, 0, c.w, c.h, '#4C86CC')
        belly = [(-1.02, .10), (-.70, .20), (-.20, .24), (.30, .20), (.64, .10), (.54, .40), (.30, .54), (-.10, .62), (-.62, .56), (-.98, .34), (-1.02, .10)]
        c.poly(c.curve([(X(x * q), Z(-z * q)) for x, z in belly]), '#EAF3FF')
        for i in range(3):                                          # 肚皮上的褶
            c.arc(X((-.60 + i * .05) * q), Z((-.10 + i * .02) * q), (.30 - i * .05) * q * s, (.34 - i * .05) * q * s, 62, 150, '#BCD2EC', 1.3, 10)
        c.ell(X(-.66 * q), Z(.08 * q), 4.2, 5.0, '#FFFFFF')
        c.ell(X(-.665 * q), Z(.07 * q), 2.6, 3.4, '#22345C')
        c.ell(X(-.78 * q), Z(-.06 * q), 4.4, 2.6, al('#F09A9A', .8))
        c.ell(X(.03 * q), Z(.05 * q), .41 * q * s, None, '#2F5C9C')
        face(c, X(.03 * q), Z(.05 * q), .365 * q * s, '#FFFDF6', '#2F5C9C', 'dot')
        hands(c, X(.03 * q), Z(.05 * q), .365 * q * s, '#22345C', 'bar', '#E9785C')
    plate(K, 'whale', [(x * q, -z * q) for x, z in O], .036, art, K.sw('#3E74B8'))


def sakura(K):
    """五瓣樱花。"""
    P = []
    for i in range(5):
        for da, r in ((-36, .082), (-15, .150), (0, .131), (15, .150)):
            a = (72 * i + da) * pi / 180
            P.append((sin(a) * r, cos(a) * r))

    def art(c, X, Z, s):
        c.rect(0, 0, c.w, c.h, '#F4AFC6')
        for i in range(5):
            a = 72 * i * pi / 180
            c.ell(X(sin(a) * .100), Z(cos(a) * .100), .046 * s, None, '#FACBDA')
            for t in (-.20, 0, .20):
                c.line([(X(sin(a + t) * .075), Z(cos(a + t) * .075)), (X(sin(a + t * .8) * .122), Z(cos(a + t * .8) * .122))], '#EC92B0', 1.3)
        c.ell(X(0), Z(0), .080 * s, None, '#E8829F')
        face(c, X(0), Z(0), .074 * s, '#FFFAFA', '#E0708F', 'dot')
        hands(c, X(0), Z(0), .074 * s, '#7A3E54', 'leaf', '#F2C75C')
    plate(K, 'sakura', P, .026, art, K.sw('#E592AE'))


def flip(K):
    """翻页钟，翻到 3:00 就不翻了。"""
    def art(c):
        W, H = c.w, c.h
        c.vgrad(0, 0, W, H, '#F6EBD4', '#E6D6BC')
        c.rect(7, 8, W - 7, H - 8, '#2B2A33', 6)
        for k, t in enumerate(('3', '00')):
            x0 = 12 + k * (W - 22) * .36
            x1 = 12 + (W - 24) * (.34 if k == 0 else 1)
            c.vgrad(x0, 13, x1, H / 2 - .8, '#4A4856', '#3E3C4A', 3)
            c.vgrad(x0, H / 2 + .8, x1, H - 13, '#34323E', '#3E3C4A', 3)
            c.text((x0 + x1) / 2, H / 2, t, 'sansb', H * .56, '#FFF6E4')
            c.line([(x0, H / 2), (x1, H / 2)], '#1E1D25', 1.8)
        c.ell(W * .368, H * .40, 2.2, None, '#F2C75C')
        c.ell(W * .368, H * .60, 2.2, None, '#F2C75C')
    b = K.b
    b.put(box(.300, .070, .150, .012, 'k'), {'f': K.cell('ck_flip', int(.300 * PPM), int(.150 * PPM), art), '*': K.sw('#EADBC0')}, 0, -.035, -.075)
    b.put(cyl(.014, .012, 8, .003), K.sw('#E9785C'), .1535, -.035, .010, ry=90)


# ------------------------------------------------------------------ 最早的七只：城市牌子写着各地时间，其实都一样

OLD = [('num', '#FBF4E2', INK, 'round', .20, '#7A4B34', '镜原'), ('line', '#33524A', '#F6EBD4', 'round', .155, BRASS, '东京'), ('roman', '#FFF9EC', '#4A3A34', 'oct', .19, '#3E2E2A', '巴黎'),
       ('dot', '#E9785C', '#FFF6E4', 'round', .15, '#F6EBD4', '纽约'), ('moon', '#2B3A66', '#FFF0C8', 'round', .215, BRASS, '月球'), ('num', '#CFE0D2', '#2F5245', 'square', .16, '#5B8A70', '海底'), ('line', '#FFFDF4', '#B9543C', 'round', .18, '#B9543C', '这里')]


def clockface(c, style, bg, ink):
    w = c.w
    m = w / 2
    c.rect(0, 0, w, w, bg)
    c.ell(m, m, m * .97, m * .97, tone(bg, .02))
    with c.soft(3):
        c.ell(m, m + m * .15, m * .7, m * .7, al('#FFFFFF', .35 if sum(rgb(bg)) > 380 else .07))
    for i in range(60):
        a = tau * i / 60
        l = .10 if i % 5 == 0 else .045
        if style == 'dot':
            if i % 5 == 0:
                c.ell(m + sin(a) * m * .80, m - cos(a) * m * .80, 4 if i % 15 else 6, None, ink)
        elif style != 'num' or i % 5:
            c.line([(m + sin(a) * m * .90, m - cos(a) * m * .90), (m + sin(a) * m * (.90 - l), m - cos(a) * m * (.90 - l))], ink, 3 if i % 5 == 0 else 1.2)
    if style in ('num', 'roman'):
        for i in range(12):
            a = tau * i / 12
            c.text(m + sin(a) * m * .70, m - cos(a) * m * .70, str(i or 12) if style == 'num' else ROMAN[i], 'xiaowei', 15 if style == 'num' else 11, ink)
    if style == 'moon':
        c.moon(m, m + m * .36, 11, '#F2C75C', bg)
        c.star(m - 22, m + 18, 4, '#F2C75C')
        c.star(m + 20, m + 26, 3, '#F2C75C')


def old(K, i):
    b, sw = K.b, K.sw
    st, bg, ink, shp, rr, fc, city = OLD[i]
    fcell = K.cell('clk%d' % i, 128, 128, lambda c: clockface(c, st, bg, ink))
    n = {'round': 16 if rr > .17 else 14, 'oct': 8, 'square': 4}[shp]
    off = {'round': 0, 'oct': pi / 8, 'square': pi / 4}[shp]
    k = {'round': 1, 'oct': 1.05, 'square': 1.32}[shp]
    P = ngon(rr * k, n, off)
    Q = [(x * .84, z * .84) for x, z in P]
    b.put(frame(P, Q, .055, .010), sw(fc), 0, -.055, 0)
    b.put(dial(Q), fcell, 0, -.030, 0)
    hc = sw(ink)
    b.put(box(.012, .004, rr * .60, 0, 'k'), hc, 0, -.036, -rr * .08)
    b.put(box(.016, .004, rr * .44, 0, 'k'), hc, -rr * .068, -.041, 0, ry=90)
    b.put(disc(.011, 6, raw=True).turn(rx=90), sw(BRASS), 0, -.0462, 0)
    board(K, K.cell('city%d' % i, 100, 40, lambda c, t=city: [c.rect(0, 0, 100, 40, '#EBC983', 3), c.rect(2.5, 2.5, 97.5, 37.5, None, 2, '#9C7434', 1.2), c.text(50, 20, t, 'xiaowei', 27, '#4A3420', sp=5)]), .28, .112, 0, 0, -.42 + (-.05 if i % 2 else .03), t=.010, edge='#C99A4A')


# ------------------------------------------------------------------ 挂上墙

WEST = [  # 款式, 离正门多远, 钟面中心离地多高
    (mint, .70, 2.36), (cuckoo, 1.26, 2.72), (moon, 1.28, 1.76), (pocket, 1.70, 2.30), (oak, 1.80, 2.93), (china, 1.92, 1.55),
    (brassy, 2.42, 2.88), (mug, 2.44, 1.58), (honey, 2.98, 3.02), (station, 3.62, 2.90), (tile, 4.02, 1.50), (sakura, 4.24, 2.83),
    (dropdial, 4.66, 1.64), (cathedral, 4.80, 2.92), (ringlog, 5.27, 1.53), (porthole, 5.36, 2.96), (cat, 5.90, 2.90), (vinyl, 7.06, 2.62), (flip, 7.74, 2.56),
]
BACK = [  # 款式, x, 高度
    (whale, -3.28, 2.78), (sunburst, -2.58, 2.86), (kitchen, -1.95, 2.72), (regulator, -1.37, 2.06),
]


def hang(K, x0, D):
    b = K.b
    HUNG.clear()
    y = 2.0
    for i, q in enumerate(OLD):
        rr, z = q[4], 2.36 + (.05 if i % 2 else -.03)
        with b.at(x0, y + rr, z, face=90, name='钟.' + q[6]):
            old(K, i)
        HUNG.append(('west', round(y + rr, 3), round(z, 3), 'old%d' % i))
        y += rr * 2 + .30
    for fn, u, z in WEST:
        with b.at(x0, u, z, face=90, name='钟.' + fn.__name__):
            fn(K)
        HUNG.append(('west', u, z, fn.__name__))
    for fn, u, z in BACK:
        with b.at(u, D, z, name='钟.' + fn.__name__):
            fn(K)
        HUNG.append(('back', u, z, fn.__name__))
    assert len(HUNG) == 30, len(HUNG)
