# -*- coding: utf-8 -*-
"""立面零件、商品、屋顶设备、街上的小件。全部写在立面坐标系里（+X 右，-Y 朝外，+Z 上，z=0 是地面）。"""
import math
from math import atan2, cos, degrees, hypot, pi, sin, tau

from geo import GROUND, arcpts, ccw, inset, k, lerp, ngon, rrect, starpts

H1, HU = 3.9, 3.1                      # 一楼层高、楼上层高
HI = 7.2                               # 三楼往上：线脚不倒角，窗框不做内侧
LAY = dict(spawns=[], doors=[], spots=[], stands=[], props=[], sounds=[], movers=[], areas=[])


# ---------------------------------------------------------------- 布局标记（坐标直接换成 Unity）
def upos(x, y, z=0.):
    p = k.to(x, y, z)
    return [round(p[0], 3), round(p[2], 3), round(p[1], 3)]


def uyaw(dx, dy):
    d = k.dir(dx, dy, 0)
    return round(degrees(atan2(d[0], d[1])) % 360, 1)


def uvec(x, y, z):
    d = k.dir(x, y, z)
    return [round(d[0], 4) + 0., round(d[2], 4) + 0., round(d[1], 4) + 0.]


def spot(id_, kind, name, x, y, z=0., face=(0, -1)):
    LAY['spots'].append(dict(id=id_, kind=kind, name=name, pos=upos(x, y, z), yaw=uyaw(*face)))


def stand(x, y, face=(0, -1), pose='stand', who='any', z=0.):
    LAY['stands'].append(dict(pos=upos(x, y, z), yaw=uyaw(*face), pose=pose, who=who))


def prop(id_, x, y, z=0., face=(0, -1), scale=1):
    LAY['props'].append(dict(id=id_, pos=upos(x, y, z), yaw=uyaw(*face), scale=scale))


def mover(obj, kind, axis, amount, seconds, on):
    LAY['movers'].append(dict(object=obj, kind=kind, axis=uvec(*axis), amount=amount, seconds=seconds, on=on))


def sound(kind, x, y, radius=25):
    LAY['sounds'].append(dict(kind=kind, pos=upos(x, y, 1.5), radius=radius))


# ---------------------------------------------------------------- 墙、线脚
def wall(x0, x1, z0, z1, t, holes=(), rt=None, rec=.14, y=0., cutx=(), cutz=()):
    """带洞的墙。holes: (x, z, 宽, 高[, 内缩])。按洞口边线切格子，没有 T 形接缝。"""
    hs = [(h[0], h[1], h[0] + h[2], h[1] + h[3], h[4] if len(h) > 4 else rec) for h in holes]
    xs = sorted({round(v, 4) for v in [x0, x1, *cutx] + [q for h in hs for q in (h[0], h[2])] if x0 - 1e-6 <= v <= x1 + 1e-6})
    zs = sorted({round(v, 4) for v in [z0, z1, *cutz] + [q for h in hs for q in (h[1], h[3])] if z0 - 1e-6 <= v <= z1 + 1e-6})
    e = k.reg[t]
    for a, b in zip(xs, xs[1:]):
        for c, d in zip(zs, zs[1:]):
            mx, mz = (a + b) / 2, (c + d) / 2
            if any(h[0] < mx < h[2] and h[1] < mz < h[3] for h in hs):
                continue
            part = None if e.strip or e.flat else ((a - x0) / (x1 - x0), (c - z0) / (z1 - z0), (b - x0) / (x1 - x0), (d - z0) / (z1 - z0))
            k.quad((a, y, c), (b, y, c), (b, y, d), (a, y, d), t, part, zr=(z0, z1))
    rt = rt or (t if not e.strip else 'c:cream')
    for a, c, b, d, r in hs:
        f = c + .004 if c < .01 else c                     # 落地的洞，门槛那一条抬一点，不和地面打架
        k.quad((a, y, c), (a, y + r, c), (a, y + r, d), (a, y, d), rt)
        k.quad((b, y + r, c), (b, y, c), (b, y, d), (b, y + r, d), rt)
        k.quad((a, y, d), (a, y + r, d), (b, y + r, d), (b, y, d), rt)
        k.quad((a, y, f), (b, y, f), (b, y + r, f), (a, y + r, f), rt)


def band(x0, x1, z, h, d, t, c=.015, ends='lr', y=0.):
    molding(x0, x1, z, z + h, d, t, c, ends, y)


def molding(x0, x1, z0, z1, d, t, c=.015, ends='lr', y=0., back=0.):
    """横向线脚：只在正面上下倒角。远处的（lod 1 以上）不倒角。"""
    f, b = y - d, y + back
    if k.lod or not c or z0 > HI:
        P = [(b, z0), (f, z0), (f, z1), (b, z1)]
    else:
        P = [(b, z0), (f + c, z0), (f, z0 + c), (f, z1 - c), (f + c, z1), (b, z1)]
    for p, q in zip(P, P[1:]):
        k.quad((x0, *p), (x1, *p), (x1, *q), (x0, *q), t)
    for e in ends:
        k.poly([(x0, *p) for p in P] if e == 'l' else [(x1, *p) for p in P[::-1]], t)


def pier(x0, x1, z0, z1, d, t, c=.015, ends='lr', y=0.):
    k.box(x0, y - d, z0, x1, y, z1, t, 'f' + ends + 't', c)


def ring4(x0, z0, x1, z1, b, yf, yb, t, outer=0.):
    """矩形框：正面四条斜接，内侧四面；outer>0 时外侧也有厚度。"""
    o = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    i = [(x0 + b, z0 + b), (x1 - b, z0 + b), (x1 - b, z1 - b), (x0 + b, z1 - b)]
    for q in range(4):
        r = (q + 1) % 4
        k.quad((o[q][0], yf, o[q][1]), (o[r][0], yf, o[r][1]), (i[r][0], yf, i[r][1]), (i[q][0], yf, i[q][1]), t)
        if not k.lod and z0 < HI:
            k.quad((i[q][0], yf, i[q][1]), (i[r][0], yf, i[r][1]), (i[r][0], yb, i[r][1]), (i[q][0], yb, i[q][1]), t)
        if outer:
            k.quad((o[r][0], yf, o[r][1]), (o[q][0], yf, o[q][1]), (o[q][0], yf + outer, o[q][1]), (o[r][0], yf + outer, o[r][1]), t)


def pane(x0, z0, x1, z1, y, kind, part=None, far=True):
    a = (x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)
    with k.one():
        k.quad(*a, 'w:' + kind, part)
        if far:
            k.farcard(*[(p[0], -.06, p[2]) for p in a], 'w:' + kind, part)


def win(x, z, w, h, kind, fr='c:white', rec=.14, sill='c:ivory', head=None, bar=.055, part=None):
    """窗框、窗面、窗台、窗楣；洞口由 wall 留好。"""
    pane(x, z, x + w, z + h, rec, kind, part)               # 顶到洞边，斜着看也不露缝
    ring4(x, z, x + w, z + h, bar, rec - .055, rec, fr)
    if sill:
        molding(x - .07, x + w + .07, z - .075, z + .012, .08, sill, .014, back=rec - .055)
    if head == 'flat':
        molding(x - .09, x + w + .09, z + h + .01, z + h + .12, .055, sill or fr, .012)
    elif head == 'hood':
        a, b = (x - .1, z + h + .04), (x + w + .1, z + h + .04)
        k.quad((a[0], -.34, a[1]), (b[0], -.34, b[1]), (b[0], 0, b[1] + .16), (a[0], 0, a[1] + .16), fr)
        k.quad((a[0], -.34, a[1] - .04), (b[0], -.34, b[1] - .04), (b[0], -.34, b[1]), (a[0], -.34, a[1]), fr)
        k.quad((a[0], 0, a[1] - .04), (b[0], 0, b[1] - .04), (b[0], -.34, b[1] - .04), (a[0], -.34, a[1] - .04), fr)
        for q in (a[0], b[0]):
            p = [(q, 0, a[1] - .04), (q, -.34, a[1] - .04), (q, -.34, a[1]), (q, 0, a[1] + .16)]
            k.poly(p if q == a[0] else p[::-1], fr)


def archopen(x, z, w, h, wallt, trim='c:white', rec=.16, n=10, key=False, tw=.12, jamb=True):
    """拱形洞口：矩形洞由 wall 留好，这里补两个拱肩、拱腹和一圈线脚。h 含拱顶。"""
    r = w / 2
    zs = z + h - r
    pts = arcpts(x + r, zs, r, 0, 180, n)
    top = k.reg[wallt]
    wt = 'c:cream' if top.strip else wallt
    e = k.reg[wt]
    for i in range(n):
        a, b = pts[i], pts[i + 1]
        c = (x + w, z + h) if i < n / 2 else (x, z + h)
        k.face([(a[0], 0, a[1]), (c[0], 0, c[1]), (b[0], 0, b[1])], (e.mid,) * 3, e.mat)
    k.rings([[(p[0], 0, p[1]) for p in pts], [(p[0], rec, p[1]) for p in pts]], wt, closed=False)
    if trim:
        o, i = arcpts(x + r, zs, r + tw, 0, 180, n), arcpts(x + r, zs, r + .01, 0, 180, n)
        for q in range(n):
            k.quad((i[q][0], -.05, i[q][1]), (o[q][0], -.05, o[q][1]), (o[q + 1][0], -.05, o[q + 1][1]), (i[q + 1][0], -.05, i[q + 1][1]), trim)
        k.rings([[(p[0], 0, p[1]) for p in o], [(p[0], -.05, p[1]) for p in o]], trim, closed=False)
        k.rings([[(p[0], -.05, p[1]) for p in i], [(p[0], 0, p[1]) for p in i]], trim, closed=False)
        if jamb:
            for q in (x - tw, x + w + .01):
                k.box(q, -.05, z, q + tw - .01, 0, zs, trim, 'flr')
        if key:
            k.box(x + r - .07, -.09, z + h - .02, x + r + .07, 0, z + h + .2, trim, 'flrtd', .012)
    return zs, pts


def archwin(x, z, w, h, kind, wallt, fr='c:white', rec=.16, sill='c:ivory', trim='c:white', n=8, key=True, jamb=False):
    """拱窗。"""
    r = w / 2
    zs, pts = archopen(x, z, w, h, wallt, trim, rec, n, key, .12, jamb)
    pane(x + .03, z + .03, x + w - .03, z + h, rec, kind)
    path = [(x, z), (x + w, z)] + pts + [(x, z)]
    ip = [(x + .06, z + .06), (x + w - .06, z + .06)] + arcpts(x + r, zs, r - .06, 0, 180, n) + [(x + .06, z + .06)]
    for a, b, c, d in zip(path, path[1:], ip[1:], ip):
        k.quad((a[0], rec - .05, a[1]), (b[0], rec - .05, b[1]), (c[0], rec - .05, c[1]), (d[0], rec - .05, d[1]), fr)
        k.quad((d[0], rec - .05, d[1]), (c[0], rec - .05, c[1]), (c[0], rec, c[1]), (d[0], rec, d[1]), fr)
    if sill:
        k.box(x - .08, -.09, z - .09, x + w + .08, rec - .05, z + .012, sill, 'flrtd', .014)


def downpipe(x, z0, z1, t='c:gray1', y=-.07, r=.045):
    far = k.lod or z0 > 3
    k.tube([(x, y, z1), (x, y, z0 + .22), (x, y - .1, z0 + .08)] if not far else [(x, y, z1), (x, y, z0)], r, t, 5 if not far else 4)
    k.box(x - .09, y - .08, z1 - .02, x + .09, y + .07, z1 + .2, t, 'flrd')
    n = max(2, int((z1 - z0) / (3.2 if not far else 5)))
    for i in range(n):
        z = lerp(z0 + .7, z1 - .4, i / (n - 1))
        k.box(x - .07, y - .055, z, x + .07, 0, z + .05, t, 'flr' if not far else 'fl')


def ac(x, z, y=0., bracket=True, pipe=1.1, w=.82, turn=0):
    """墙上的空调外机。"""
    d = .32
    far = k.lod or z > 3.4
    with k.at(x, y - .12, z):
        k.box(-w / 2, -d, 0, w / 2, 0, .58, {'f': 'd:ac_front', 'l': 'd:ac_side', 'r': 'd:ac_side', '*': 'c:ivory', 'e': 'c:ivory'}, 'flrtd', 0 if far else .02)
        if bracket:
            for q in (-w / 2 + .12, w / 2 - .16):        # 三角托架：两个侧面加斜底
                a, b, c = (.12, -.3), (.12, 0), (-d + .06, 0)
                k.tri((q, *a), (q, *c), (q, *b), 'c:steel')
                k.tri((q + .04, *a), (q + .04, *b), (q + .04, *c), 'c:steel')
                k.quad((q, *a), (q + .04, *a), (q + .04, *c), (q, *c), 'c:steel')
        if pipe:
            s = w / 2 + .05
            k.tube([(w / 2 - .02, -d * .5, .14), (s + .06, -d * .5, .14), (s + .06, .07, .14), (s + .06, .07, .14 + pipe)] if not far else [(w / 2 - .02, -.02, .14), (s + .06, .06, .14), (s + .06, .06, .14 + pipe)], .032, 'c:ivory', 3 if far else 5)


def meter(x, z):
    k.box(x - .13, -.12, z, x + .13, 0, z + .36, {'f': 'd:meter', '*': 'c:gray1', 'e': 'c:gray1'}, 'flrtd', .015)
    k.rod((x, -.05, z + .36), (x, -.05, z + 1.3), .018, 'c:gray1', 5)


def elecbox(x, z, w=.5, h=.7):
    k.box(x - w / 2, -.2, z, x + w / 2, 0, z + h, {'f': 'd:elecbox', '*': 'c:gray1', 'e': 'c:gray1'}, 'flrtd', .015)
    for q in (-.12, 0, .12):
        k.rod((x + q, -.08, z + h), (x + q, -.08, z + h + .5), .02, 'c:gray2', 5)


def vent(x, z, w=.5, h=.36):
    k.box(x - w / 2, -.06, z, x + w / 2, 0, z + h, {'f': 'd:louver', '*': 'c:gray1', 'e': 'c:gray1'}, 'flrtd', .01)


def gooseneck(x, z, reach=.62, col='c:brass', shade='c:brass', y=0., lamp=True):
    """招牌上方的鹅颈灯。"""
    k.tube([(x, y, z), (x, y - reach * .55, z + .18), (x, y - reach, z + .04)], .016, col, 4)
    k.lathe(x, y - reach, [(.15, z - .1), (.05, z + .02), (.02, z + .06)], shade, 8)
    k.poly([(x + .13 * cos(-tau * i / 8), y - reach + .13 * sin(-tau * i / 8), z - .095) for i in range(8)], 'l:warm')
    k.box(x - .05, y - .02, z - .05, x + .05, y, z + .05, col, 'flrtd')
    if lamp:
        k.lamp(x, y - reach, z - .2, '#FFD9A0', 4.5, 'street')


def walllamp(x, z, col='c:charcoal', lit='l:warm', y=0., rng=5):
    """门边的壁灯：托座、灯笼罩。"""
    k.box(x - .05, y - .03, z - .1, x + .05, y, z + .12, col, 'flrtd')
    k.tube([(x, y - .02, z + .06), (x, y - .12, z + .14), (x, y - .2, z + .1)], .012, col, 3)
    k.lathe(x, y - .2, [(.045, z - .19), (.085, z - .02), (.07, z + .02)], lit, 6)
    k.lathe(x, y - .2, [(.115, z + .015), (.02, z + .1)], col, 6)
    k.lathe(x, y - .2, [(.05, z - .2), (.052, z - .185)], col, 6, 'b')
    k.lamp(x, y - .25, z - .05, '#FFD9A0', rng, 'street')


def spots(x0, x1, z, n, y=-.3, col='c:charcoal'):
    """檐下的小射灯。"""
    for i in range(n):
        x = lerp(x0, x1, (i + .5) / n)
        k.cyl(x, y, z - .12, z, .045, col, 6, cap='')
        k.poly([(x + .038 * cos(-tau * j / 6), y + .038 * sin(-tau * j / 6), z - .115) for j in range(6)], 'l:warm')


def led(x0, z0, x1, z1, y, t='l:warm', d=.03):
    """贴墙的发光条。"""
    k.box(x0, y - d, z0, x1, y, z1, t, 'flrtd')


def neonrect(x0, z0, x1, z1, y, t, r=.022, gap=0):
    k.tube([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], r, t, 4, closed=True)


# ---------------------------------------------------------------- 招牌
def farsign(x0, z0, x1, z1, key, y=-.3):
    k.farcard((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), key)


def signbox(key, cx, z0, w, d=.18, y=0., rim='c:white', b=.05, h=None, neon=None, pill=False, part=None, legs=False, back=None):
    """横向灯箱：边框、内缩的面板、侧面；悬空的要给 back 封背。返回 (x0, x1, z0, z1)。"""
    a = k.asp('s:' + key)
    h = h or (w - 2 * b) / a + 2 * b
    x0, x1, z1 = cx - w / 2, cx + w / 2, z0 + h
    f = y - d
    with k.one():
        if pill:
            k.plate(rrect(x0, z0, x1, z1, min(h, w) * .32, 5), f, y, 's:' + key, rim, c=.02)
        else:
            ring4(x0, z0, x1, z1, b, f, f + .02, rim, outer=d)
            k.quad((x0 + b, f + .02, z0 + b), (x1 - b, f + .02, z0 + b), (x1 - b, f + .02, z1 - b), (x0 + b, f + .02, z1 - b), 's:' + key, part)
        farsign(x0, z0, x1, z1, 's:' + key, f - .04)
    if back:
        k.quad((x1, y, z0), (x0, y, z0), (x0, y, z1), (x1, y, z1), back)
    if neon:
        neonrect(x0 - .03, z0 - .03, x1 + .03, z1 + .03, f + .03, neon)
    if legs:
        for q in (lerp(x0, x1, .15), lerp(x0, x1, .85)):
            k.box(q - .03, y, z0 + .1, q + .03, y + .2, z1 - .1, 'c:steel', 'flrtd')
    return x0, x1, z0, z1


def vsign(key, x, z0, h, off=.28, d=.2, rim='c:white', neon=None, b=.045, w=None, back=None, root=0.):
    """伸出墙外的竖招：两面都有字，两根支架，可以加霓虹边。root 是支架生根的地方（挂在阳台外沿时给负值）。"""
    a = k.asp('s:' + key)
    w = w or (h - 2 * b) * a + 2 * b
    y1, y0 = -off, -off - w
    z1 = z0 + h
    with k.one():
        for sg in (-1, 1):
            xf = x + sg * d / 2
            p = (lambda y, z, xx=xf: (xx, y, z))
            ya, yb = (y1, y0) if sg < 0 else (y0, y1)     # 从这一面看的左、右
            s = 1 if ya < yb else -1
            o = [(ya, z0), (yb, z0), (yb, z1), (ya, z1)]
            i = [(ya + s * b, z0 + b), (yb - s * b, z0 + b), (yb - s * b, z1 - b), (ya + s * b, z1 - b)]
            for q in range(4):
                r = (q + 1) % 4
                k.quad(p(*o[q]), p(*o[r]), p(*i[r]), p(*i[q]), rim)
            k.quad(*(p(*q, xf - sg * .006) for q in i), 's:' + (back if back and sg > 0 else key))
        k.farcard((x - .2, y1, z0), (x - .2, y0, z0), (x - .2, y0, z1), (x - .2, y1, z1), 's:' + key)
        k.farcard((x + .2, y0, z0), (x + .2, y1, z0), (x + .2, y1, z1), (x + .2, y0, z1), 's:' + key)
    k.box(x - d / 2, y0, z0, x + d / 2, y1, z1, rim, 'fbtd')
    for z in (z0 + h * .14, z0 + h * .82):
        k.box(x - .03, y1, z, x + .03, root, z + .06, 'c:steel', 'lrtd')
        k.box(x - .1, root - .03, z - .08, x + .1, root, z + .14, 'c:steel', 'flrtd')
    if neon:
        for sg in (-1, 1):
            xf = x + sg * (d / 2 + .015)
            k.tube([(xf, y1 + .02, z0 - .02), (xf, y0 - .02, z0 - .02), (xf, y0 - .02, z1 + .02), (xf, y1 + .02, z1 + .02)], .02, neon, 4, closed=True)


def plate2(key, x, z, s=.56, off=.12, col='c:charcoal', arm=True, z_top=None):
    """小挂牌：圆角方牌，两面图标，挂在铁艺支架下。"""
    y = -off - s / 2 - .06
    with k.one():
        for sg in (-1, 1):
            with k.at(x + sg * .022, y, z, 90 if sg > 0 else -90):
                k.plate(rrect(-s / 2, -s / 2, s / 2, s / 2, s * .16, 2), 0, .022, 's:' + key, col)
    if arm:
        zt = z + s / 2 + .12
        k.rod((x, 0, zt), (x, y - s / 2 - .05, zt), .014, col, 5, '1')
        k.tube([(x, 0, zt - .26), (x, -off * .9, zt - .2), (x, -off - .2, zt - .02)], .01, col, 4)
        for q in (-.7, .7):
            k.rod((x, y + q * s / 2, zt), (x, y + q * s / 2, z + s / 2 - .01), .006, col, 4)
        k.box(x - .04, -.02, zt - .32, x + .04, 0, zt + .08, col, 'flrtd')


def awning(x0, x1, z, d, drop, t1, t2, n=None, val=.24, y=0., scallop=True, under='c:cream', posts=False):
    """条纹布篷：斜面分条、扇贝下摆、两侧封三角、骨架。"""
    n = n or max(3, int(round((x1 - x0) / .34)))
    zf = z - drop
    for i in range(n):
        a, b = lerp(x0, x1, i / n), lerp(x0, x1, (i + 1) / n)
        t = t1 if i % 2 == 0 else t2
        k.quad((a, y - d, zf), (b, y - d, zf), (b, y, z), (a, y, z), t)
        if scallop:
            m, r = (a + b) / 2, (b - a) / 2
            low = [(m + r * cos(q), zf - val + .09 - .09 * sin(q)) for q in (pi, pi * .72, pi * .5, pi * .28, 0)]
            pts = [(p[0], y - d, p[1]) for p in low] + [(b, y - d, zf), (a, y - d, zf)]
            g = [.5] * 5 + [0, 0]
            k.face(pts, (k.reg[t].mid,) * 7, k.reg[t].mat, g)
            k.face([(p[0], y - d + .012, p[2]) for p in pts[::-1]], (k.reg[t].mid,) * 7, k.reg[t].mat, g[::-1])
        else:
            k.quad((a, y - d, zf - val), (b, y - d, zf - val), (b, y - d, zf), (a, y - d, zf), t, g=(.4, .4, 0, 0))
            k.quad((b, y - d + .012, zf - val), (a, y - d + .012, zf - val), (a, y - d + .012, zf), (b, y - d + .012, zf), t, g=(.4, .4, 0, 0))
    k.quad((x0, y, z - .02), (x1, y, z - .02), (x1, y - d, zf - .02), (x0, y - d, zf - .02), under)
    k.tri((x0, y, zf), (x0, y - d, zf), (x0, y, z), t1)
    k.tri((x1, y - d, zf), (x1, y, zf), (x1, y, z), t1)
    k.rod((x0, y - d, zf), (x1, y - d, zf), .018, 'c:steel', 4)
    for q in (x0 + .03, x1 - .03):
        k.rod((q, y, zf - .05), (q, y - d, zf - .01), .012, 'c:steel', 4)


def canopy(x0, x1, z, d, t='c:white', h=.14, y=0., soffit='c:cream', edge=None, lights=3):
    """平板雨篷，带檐口和底灯。"""
    k.box(x0, y - d, z, x1, y, z + h, {'*': t, 'd': soffit, 'e': t, 'f': edge or t}, 'flrtd', .02)
    for i in range(lights):
        x = lerp(x0, x1, (i + .5) / lights)
        k.poly([(x + .07 * cos(-tau * j / 8), y - d * .55 + .07 * sin(-tau * j / 8), z - .006) for j in range(8)], 'l:warm')


def noren(key, x0, x1, ztop, y=-.12, slits=None, h=None, rod='c:wood'):
    """门口的布帘：分片、随风，横杆挂着。"""
    w = x1 - x0
    h = h or w / k.asp('s:' + key)
    n = slits or max(2, int(round(w / .55)))
    k.rod((x0 - .1, y + .006, ztop + .02), (x1 + .1, y + .006, ztop + .02), .018, rod, 6, '01')
    for q in (x0 - .05, x1 + .05):
        k.box(q - .02, y, ztop - .01, q + .02, .02, ztop + .05, rod, 'flrtd')
    with k.one():
        for i in range(n):
            a, b = i / n, (i + 1) / n
            gap = .008
            k.cloth(lerp(x0, x1, a) + gap, lerp(x0, x1, b) - gap, ztop - h, ztop, y + (.012 if i % 2 else 0), 's:' + key, 1, 3, .7, .02 * (1 if i % 2 else -1), part=(a + .003, 0, b - .003, 1))


def nobori(key, x, y, face=0, h=2.35, pole='c:white'):
    """道旗：底座、旗杆、横杆、布面。face 是旗面朝向（度）。"""
    with k.at(x, y, 0, face):
        k.lathe(0, 0, [(.2, 0), (.2, .07), (.15, .12)], 'c:gray3', 8, 't')
        k.rod((0, 0, .1), (0, 0, h), .014, pole, 5, '1')
        w = .5
        ch = w / k.asp('s:' + key)
        k.rod((0, 0, h - .05), (w + .03, 0, h - .05), .01, pole, 4, '1')
        with k.one():
            k.cloth(.02, w + .02, h - .07 - ch, h - .07, -.006, 's:' + key, 1, 4, .6, .03)


def aboard(key, x, y, face=0, w=.62, back=None, t='c:wood'):
    """A 字立牌，两面有画。"""
    h = w / k.asp('s:' + key)
    with k.at(x, y, 0, face):
        for sg in (0, 1):
            with k.at(0, 0, 0, 180 * sg):
                with k.at(0, -.24, .05, rx=-13):
                    ring4(-w / 2 - .04, -.05, w / 2 + .04, h + .04, .04, -.012, 0, t, outer=.03)
                    with k.one():
                        k.quad((-w / 2, 0, -.01), (w / 2, 0, -.01), (w / 2, 0, h), (-w / 2, 0, h), 's:' + (back if back and sg else key))
                    k.quad((w / 2, .018, 0), (-w / 2, .018, 0), (-w / 2, .018, h), (w / 2, .018, h), t)
        k.solid(-w / 2, -.25, 0, w / 2, .25, .9)


def poster(key, x, z, w=.6, y=0., fr='c:white'):
    h = w / k.asp('s:' + key)
    ring4(x - w / 2 - .025, z - .025, x + w / 2 + .025, z + h + .025, .03, y - .025, y - .01, fr, outer=.025)
    k.quad((x - w / 2, y - .012, z), (x + w / 2, y - .012, z), (x + w / 2, y - .012, z + h), (x - w / 2, y - .012, z + h), 's:' + key)


# ---------------------------------------------------------------- 店面
def showbox(x0, x1, z0, z1, d, card, floor='d:floorwood', side='sh:gcream', ceil='sh:gceil', y0=0., led_='l:warm', reps=None, y1=None):
    """橱窗里的空间：地、顶、两侧、背景画和顶灯。"""
    yb = y0 + d
    k.quad((x0, y0, z0), (x1, y0, z0), (x1, yb, z0), (x0, yb, z0), floor)
    k.quad((x0, yb, z1), (x1, yb, z1), (x1, y0, z1), (x0, y0, z1), ceil)
    art = card[:3] == 'sh:' and not k.reg[card].flat
    a = k.asp(card) if art else 99
    n = reps or max(1, round((x1 - x0) / (z1 - z0) / a))
    f = min(1., d / ((x1 - x0) / n))                      # 两侧接着画背景的货架，不留一块纯色
    k.quad((x0, y0, z0), (x0, yb, z0), (x0, yb, z1), (x0, y0, z1), card if art else side, (1 - f, 0, 1, 1) if art else None)
    k.quad((x1, yb, z0), (x1, y0, z0), (x1, y0, z1), (x1, yb, z1), card if art else side, (0, 0, f, 1) if art else None)
    for i in range(n):
        p, q = lerp(x0, x1, i / n), lerp(x0, x1, (i + 1) / n)
        k.quad((p, yb, z0), (q, yb, z0), (q, yb, z1), (p, yb, z1), card)
    if led_:
        k.box(x0 + .15, y0 + .16, z1 - .05, x1 - .15, y0 + .24, z1, led_, 'fbd')


def glazing(x0, x1, z0, z1, y, n, fr='c:white', bar=.055, d=.08, transom=None, glass='glass', bottom=True):
    """玻璃门面：外框、竖梃、横梃、一整片玻璃。"""
    ring4(x0, z0, x1, z1, bar, y, y + d, fr)
    for i in range(1, n):
        x = lerp(x0, x1, i / n)
        k.box(x - bar / 2, y, z0 + bar, x + bar / 2, y + d, z1 - bar, fr, 'flr')
    if transom:
        k.box(x0 + bar, y + .006, transom - bar / 2, x1 - bar, y + d, transom + bar / 2, fr, 'ftd')
    if glass:
        k.quad((x0 + bar, y + d * .6, z0 + bar), (x1 - bar, y + d * .6, z0 + bar), (x1 - bar, y + d * .6, z1 - bar), (x0 + bar, y + d * .6, z1 - bar), glass)


def kick(x0, x1, h, t, y=0., cap='c:white', d=.06):
    """橱窗下的矮墙和台面。"""
    k.quad((x0, y, 0), (x1, y, 0), (x1, y, h), (x0, y, h), t)
    k.box(x0, y - .05, h, x1, y + .12, h + d, cap, 'flrt', .012)


def leaf(x0, x1, z0, z1, y, fr, d=.05, stile=.09, rail=.2, handle='c:steel', hx=None, mid=None, glass='glass', both=True):
    """一扇玻璃门：边框、玻璃、拉手，正反面都有。"""
    o = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    i = [(x0 + stile, z0 + rail), (x1 - stile, z0 + rail), (x1 - stile, z1 - stile), (x0 + stile, z1 - stile)]
    for sg in ((0, 1) if both else (0,)):
        yy = y if not sg else y + d
        for q in range(4):
            r = (q + 1) % 4
            p = [(o[q][0], yy, o[q][1]), (o[r][0], yy, o[r][1]), (i[r][0], yy, i[r][1]), (i[q][0], yy, i[q][1])]
            k.quad(*(p if not sg else [p[1], p[0], p[3], p[2]]), fr)
    for q in range(4):
        r = (q + 1) % 4
        k.quad((i[q][0], y, i[q][1]), (i[r][0], y, i[r][1]), (i[r][0], y + d, i[r][1]), (i[q][0], y + d, i[q][1]), fr)
    for x, s in ((x0, 0), (x1, 1)):
        p = [(x, y + d, z0), (x, y, z0), (x, y, z1), (x, y + d, z1)]
        k.quad(*(p if not s else [p[1], p[0], p[3], p[2]]), fr)
    if mid:
        k.box(x0 + stile, y + .004, mid, x1 - stile, y + d - .004, mid + .07, fr, 'fbtd')
    if glass:
        k.quad((i[0][0], y + d / 2, i[0][1]), (i[1][0], y + d / 2, i[1][1]), (i[2][0], y + d / 2, i[2][1]), (i[3][0], y + d / 2, i[3][1]), glass)
    if handle:
        h = hx if hx is not None else x1 - stile / 2
        for yy, s in ((y - .045, -1), (y + d + .045, 1)) if both else ((y - .045, -1),):
            k.rod((h, yy, .85), (h, yy, 1.35), .014, handle, 5, '01')
            for z in (.92, 1.28):
                k.rod((h, yy, z), (h, yy - s * .045, z), .009, handle, 4)


def threshold(x0, x1, y0=-.03, y1=.2, t='c:steel'):
    k.box(x0, y0, .002, x1, y1, .022, t, 'flrt', .008)


def mat_(cx, w=1.3, d=.8, y=-.55, t='d:mat_cache'):
    k.box(cx - w / 2, y - d / 2, .002, cx + w / 2, y + d / 2, .016, {'t': t, '*': 'c:gray3'}, 'flrt')


def autodoor(id_, name, cx, w, h, y=.1, fr='c:white', handle=None, stripe='c:green', header=True, seconds=1.1, enter=True, matt='d:mat_cache'):
    """双开自动推拉门：两扇活动门、上轨箱、门槛、地垫、碰撞体，并登记到 layout。"""
    hw = w / 2
    for side, sg in (('l', -1), ('r', 1)):
        nm = f'A_{id_}_door_{side}'
        a, b = (cx - hw, cx - .004) if sg < 0 else (cx + .004, cx + hw)
        with k.obj(nm, (a + b) / 2, y + .02, .02):
            leaf(a, b, .025, h, y, fr, .045, .075, .16, handle or 'c:steel', cx + sg * .1)
            for s in (0, 1):
                yy = y + (.028 if s else .018)
                p = [(a + .075, yy, 1.0), (b - .075, yy, 1.0), (b - .075, yy, 1.12), (a + .075, yy, 1.12)]
                k.quad(*(p if not s else [p[1], p[0], p[3], p[2]]), stripe)
        k.solid(a, y - .01, 0, b, y + .07, h, 'fblrt', to='C_' + nm)
        mover(nm, 'slide', (sg, 0, 0), round(hw * .94, 2), seconds, 'near')
    if header:
        k.box(cx - hw - .06, y - .06, h + .005, cx + hw + .06, y + .1, h + .16, fr, 'flrtd', .012)
        k.box(cx - .1, y - .1, h + .04, cx + .1, y - .06, h + .1, 'c:charcoal', 'flrtd')
    threshold(cx - hw, cx + hw, -.02, y + .16)
    if matt:
        mat_(cx, min(1.5, w), .85, -.62, matt)
    if enter:
        LAY['doors'].append(dict(id=id_, name=name, pos=upos(cx, 0, 0), yaw=uyaw(0, -1), width=round(w, 2)))


def swing(cx, w, h, y=.12, t='c:brown', glass=True, hside=1, mid=None, fr=None, transom=None, open_='b_open', wood=False):
    """关着的平开门：门套、门扇、门把手、门槛，可以挂「营业中」。"""
    x0, x1 = cx - w / 2, cx + w / 2
    fr = fr or t
    ring = .07
    k.box(x0 - ring, y - .06, 0, x0, y + .06, h + ring, fr, 'flrt', .01)
    k.box(x1, y - .06, 0, x1 + ring, y + .06, h + ring, fr, 'flrt', .01)
    k.box(x0, y - .06, h, x1, y + .06, h + ring, fr, 'ftd', .0)
    if glass:
        leaf(x0, x1, .025, h, y - .02, t, .05, .1, .3 if mid is None else .2, None, mid=mid, both=False)
    else:
        k.quad((x0, y, .02), (x1, y, .02), (x1, y, h), (x0, y, h), 'd:door_wood' if wood else t)
        for a, b, c, d in ((.14, .2, .86, .46), (.14, .54, .86, .92)):
            ring4(lerp(x0, x1, a), h * b, lerp(x0, x1, c), h * d, .03, y - .018, y, t)
    hx = x1 - .06 if hside > 0 else x0 + .06
    k.rod((hx, y - .075, .92), (hx, y - .075, 1.3), .015, 'c:brass', 5, '01')
    for z in (.96, 1.26):
        k.rod((hx, y - .075, z), (hx, y, z), .01, 'c:brass', 4)
    k.box(hx - .035, y - .032, .84, hx + .035, y - .02, 1.38, 'c:brass', 'flrtd')
    threshold(x0 - ring, x1 + ring, -.02, y + .05)
    if open_ and glass:
        with k.one():
            k.box(cx - .17, y - .045, 1.42, cx + .17, y - .03, 1.59, {'f': 's:' + open_, '*': 'c:white', 'e': 'c:white'}, 'flrtd')


def shutter(x0, x1, z1, y=.1, art=None, t='st:shutter'):
    """卷帘门：导轨、卷筒箱、把手，可以有涂鸦。"""
    k.quad((x0, y, .05), (x1, y, .05), (x1, y, z1), (x0, y, z1), t)
    for q in (x0, x1 - .07):
        k.box(q, y - .05, 0, q + .07, y, z1, 'c:gray2', 'flr')
    k.box(x0, y - .02, 0, x1, y, .06, 'c:gray3', 'ft')
    k.box(x0 - .04, -.16, z1, x1 + .04, y, z1 + .34, 'c:gray1', 'flrtd', .02)
    k.box((x0 + x1) / 2 - .1, y - .04, .16, (x0 + x1) / 2 + .1, y, .2, 'c:gray3', 'flrtd')
    if art:
        w = min((x1 - x0) - .3, (z1 - .3) * k.asp('s:' + art))
        h = w / k.asp('s:' + art)
        c = (x0 + x1) / 2
        k.quad((c - w / 2, y - .008, .18), (c + w / 2, y - .008, .18), (c + w / 2, y - .008, .18 + h), (c - w / 2, y - .008, .18 + h), 's:' + art)


# ---------------------------------------------------------------- 商品（材质多用 M_Show，夜里会亮）
BR = ['sh:gred', 'sh:gorange', 'sh:gyellow', 'sh:ggreen', 'sh:gteal', 'sh:gblue', 'sh:gviolet', 'sh:gpink', 'sh:gwhite']


def boxes(x0, x1, y, z, cols=BR, lo=.1, hi=.26, d=.16, gap=.02):
    x = x0
    while x < x1 - lo:
        w = min(k.rng.uniform(.1, .22), x1 - x)
        h = k.rng.uniform(lo, hi)
        k.box(x, y - d / 2, z, x + w, y + d / 2, z + h, k.rng.choice(cols), 'flrt')
        x += w + gap


def bottles(x0, x1, y, z, cols=BR, h=.26, r=.045, step=.16):
    n = max(1, int((x1 - x0) / step))
    for i in range(n):
        x = lerp(x0, x1, (i + .5) / n)
        q = h * k.rng.uniform(.8, 1.1)
        k.lathe(x, y, [(r, z), (r, z + q * .7), (r * .42, z + q)], k.rng.choice(cols), 4, 't', smooth=False)


def books(x0, x1, y, z, d=.17, h=(.2, .28), tilt=True):
    """一排立着的书，偶尔夹一本斜的。"""
    x = x0
    while x < x1 - .03:
        w = k.rng.uniform(.028, .06)
        q = k.rng.uniform(*h)
        c = k.rng.choice(['sh:gred', 'sh:gteal', 'sh:gblue', 'sh:gyellow', 'sh:gwood', 'sh:gcream', 'sh:ggreen', 'sh:gviolet', 'sh:gdark', 'sh:gorange'])
        k.box(x, y - d / 2, z, x + w, y + d / 2, z + q, {'*': c, 't': 'sh:gcream'}, 'flrt')
        x += w + .003


def bookface(x, y, z, i, w=.2, tilt=-14):
    """封面朝外的书，斜靠着。"""
    h = w * 1.34
    with k.at(x, y, z, rx=tilt):
        k.box(-w / 2, -.018, 0, w / 2, .018, h, {'f': f'sh:cover{i % 6}', '*': 'sh:gcream'}, 'flrt')


def bookpile(x, y, z, n, w=.2):
    for i in range(n):
        with k.at(x, y, z + i * .045, k.rng.uniform(-12, 12)):
            k.box(-w / 2, -.14, 0, w / 2, .14, .043, k.rng.choice(BR), 'fblrt')


def pot(x, y, z, r, t, lid=True, n=8):
    k.lathe(x, y, [(r * .92, z), (r, z + r * .12), (r, z + r * 1.05)], t, n)
    if lid:
        k.lathe(x, y, [(r * 1.05, z + r * 1.05), (r * .8, z + r * 1.22), (r * .1, z + r * 1.32)], t, n, 't')
        k.ball(x, y, z + r * 1.42, r * .13, 'sh:gdark', 5, 2)
    for sg in (-1, 1):
        k.box(x + sg * r * 1.12 - r * .16, y - r * .3, z + r * .74, x + sg * r * 1.12 + r * .16, y + r * .3, z + r * .86, 'sh:gdark', 'flrtd')


def pan(x, y, z, r, t, inner='sh:gdark', ang=90, n=14, d=.22):
    """挂着的平底锅：正面朝外，手柄朝 ang。"""
    with k.at(x, y, z, 0, 0, -(ang - 90)):
        with k.at(rx=90):
            k.lathe(0, 0, [(r * .84, 0), (r, r * d)], t, n, 'b')
            k.lathe(0, 0, [(r, r * d), (r * .95, r * d), (r * .8, r * .06)], inner, n)
            k.poly([(r * .8 * cos(tau * i / n), r * .8 * sin(tau * i / n), r * .06) for i in range(n)], inner)
        k.box(-r * .1, -r * d, r * .96, r * .1, -r * d * .35, r * 2.1, 'sh:gdark', 'fblrtd', r * .03)


def bowlstack(x, y, z, r, cols, n=3):
    for i in range(n):
        q = z + i * r * .42
        k.lathe(x, y, [(r * .45, q), (r * .5, q + r * .12), (r, q + r * .75)], cols[i % len(cols)], 9)
    k.lathe(x, y, [(r, z + (n - 1) * r * .42 + r * .75), (r * .5, z + (n - 1) * r * .42 + r * .3)], 'sh:gwhite', 9, 't')


def cup(x, y, z, h=.2, t='sh:gpink', top='sh:gwhite'):
    r = h * .32
    k.lathe(x, y, [(r * .72, z), (r, z + h * .8)], t, 7)
    k.lathe(x, y, [(r * 1.1, z + h * .8), (r * 1.1, z + h * .86), (r * .5, z + h)], top, 7, 't')
    k.rod((x, y, z + h), (x + h * .12, y, z + h * 1.35), h * .035, 'sh:gred', 4)


def plush(x, y, z, s, t, face=-90):
    """小熊玩偶。"""
    with k.at(x, y, z, face + 90, sc=s):
        k.ball(0, 0, .3, .29, t, 7, 3)
        k.ball(0, -.02, .74, .26, t, 7, 4)
        for sg in (-1, 1):
            k.lathe(sg * .19, 0, [(.1, .86), (.005, 1.05)], t, 5)
            k.ball(sg * .2, -.18, .12, .13, t, 5, 2)
            k.ball(sg * .28, -.08, .42, .1, t, 5, 2)
            k.quad((sg * .09 - .03, -.272, .755), (sg * .09 + .03, -.272, .755), (sg * .09 + .03, -.268, .815), (sg * .09 - .03, -.268, .815), 'sh:gdark')
        k.ball(0, -.22, .67, .09, 'sh:gcream', 5, 2)


def shoe(x, y, z, t, s=.26, face=0):
    with k.at(x, y, z, face, sc=s):
        k.box(-.5, -.17, 0, .5, .17, .12, 'sh:gwhite', 'fblrt', .03)
        p = [(-.48, .12), (.48, .12), (.46, .24), (.1, .36), (-.06, .58), (-.46, .56)]
        k.plate(p, -.15, .15, t, t, t)


def mannequin(x, y, z, top, skirt, h=1.66, face=0, pose=1, hat=None, stand='sh:gsilver'):
    """人台：底盘、裙装、上身、头和手臂。"""
    with k.at(x, y, z, face, sc=h / 1.66):
        k.lathe(0, 0, [(.2, 0), (.03, .04), (.02, .5)], stand, 6)
        k.lathe(0, 0, [(.27, .5), (.235, .72), (.15, .98)], skirt, 8, 'b', sy=.8)
        k.lathe(0, 0, [(.15, .98), (.175, 1.22), (.17, 1.31), (.05, 1.4), (.045, 1.46)], top, 8, sy=.68, colour=lambda i, j: 'sh:gskin' if i == 3 else top)
        k.ball(0, 0, 1.55, .1, 'sh:gskin', 7, 4, 1.22)
        for sg in (-1, 1):
            a = [(sg * .17, 0, 1.31), (sg * .27, -.03 * pose, 1.08), (sg * (.2 if sg * pose > 0 else .3), -.14 * pose, .9)]
            k.tube(a, .038, top, 4, colour=lambda i, j: 'sh:gskin' if i else top)
        if hat:
            k.lathe(0, 0, [(.2, 1.6), (.2, 1.615), (.11, 1.63), (.1, 1.74)], hat, 8, 't')


def bouquet(x, y, z, kind, s=.42, pot_='c:steel', r=.12, h=.24, tall=None):
    """水桶里的花：两张十字镂空卡片。"""
    k.lathe(x, y, [(r * .8, z), (r, z + h)], pot_, 8)
    k.poly([(x + r * .92 * cos(tau * i / 8), y + r * .92 * sin(tau * i / 8), z + h * .86) for i in range(8)], 'c:deepgreen')
    a0 = k.rng.uniform(0, 90)
    for a in (a0, a0 + 90):
        c, q = cos(math.radians(a)) * s / 2, sin(math.radians(a)) * s / 2
        k.card((x - c, y - q, z + h * .7), (x + c, y + q, z + h * .7), (x + c, y + q, z + h * .7 + (tall or s)), (x - c, y - q, z + h * .7 + (tall or s)), 'lf:' + kind, (0, 0, .5, .5))


def bush(x, y, z, w, h, d=None, kind='bush', n=2):
    """灌木：交叉卡片。"""
    d = d or w
    for i in range(n):
        a = pi * i / n + .4
        c, q = cos(a) * w / 2, sin(a) * d / 2
        k.card((x - c, y - q, z), (x + c, y + q, z), (x + c, y + q, z + h), (x - c, y - q, z + h), 'lf:' + kind, (0, 0, .45, .45))


def planter(x0, x1, y, z, d=.34, h=.4, t='c:terracotta', plant='bush', ph=.45, flowers=(), rim=True, solid=True):
    """条形花箱。"""
    k.box(x0, y - d / 2, z, x1, y + d / 2, z + h, t, 'fblr', 0 if k.lod or z > 3 else .02)
    if rim:
        ringbox(x0 - .02, y - d / 2 - .02, x1 + .02, y + d / 2 + .02, z + h - .06, z + h, .05, t)
    k.quad((x0 + .02, y - d / 2 + .02, z + h - .05), (x1 - .02, y - d / 2 + .02, z + h - .05), (x1 - .02, y + d / 2 - .02, z + h - .05), (x0 + .02, y + d / 2 - .02, z + h - .05), 'c:soil')
    n = max(1, int(round((x1 - x0) / (ph * 1.5))))
    for i in range(n):
        a, b = lerp(x0, x1, i / n), lerp(x0, x1, (i + 1) / n)
        if plant:
            j = (i % 2) * .04
            k.card((a - .06, y - d * .12 - j, z + h - .06), (b + .06, y - d * .12 - j, z + h - .06), (b + .06, y - d * .12 - j, z + h + ph), (a - .06, y - d * .12 - j, z + h + ph), 'lf:' + plant, (0, 0, .4, .4))
            m = (a + b) / 2
            k.card((m, y + d * .45, z + h - .06), (m, y - d * .45, z + h - .06), (m, y - d * .45, z + h + ph * .9), (m, y + d * .45, z + h + ph * .9), 'lf:' + plant, (0, 0, .4, .4))
    for i, f in enumerate(flowers):
        m = lerp(x0, x1, (i + .5) / len(flowers))
        k.card((m - .2, y - d * .34, z + h - .08), (m + .2, y - d * .34, z + h - .08), (m + .2, y - d * .4, z + h + .32), (m - .2, y - d * .4, z + h + .32), 'lf:' + f, (0, 0, .4, .4))
    if solid and z < .2:
        k.solid(x0, y - d / 2, z, x1, y + d / 2, z + h)


def ringbox(x0, y0, x1, y1, z0, z1, b, t):
    """空心方圈（花箱沿、箱口）。"""
    o, i = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], [(x0 + b, y0 + b), (x1 - b, y0 + b), (x1 - b, y1 - b), (x0 + b, y1 - b)]
    for q in range(4):
        r = (q + 1) % 4
        k.quad((*o[q], z0), (*o[r], z0), (*o[r], z1), (*o[q], z1), t)
        k.quad((*o[q], z1), (*o[r], z1), (*i[r], z1), (*i[q], z1), t)
        k.quad((*i[r], z0), (*i[q], z0), (*i[q], z1), (*i[r], z1), t)


def flowerpot(x, y, z, s=.5, t='c:terracotta', plant='bush', solid=False):
    far = k.lod or z > 3
    r, n = s * .3, 6 if far else 8
    if far:
        k.lathe(x, y, [(r * .74, z), (r * 1.08, z + s * .58)], t, n)
    else:
        k.lathe(x, y, [(r * .72, z), (r, z + s * .5), None, (r * 1.12, z + s * .5), (r * 1.12, z + s * .6), (r * .88, z + s * .56)], t, n)
    k.poly([(x + r * .9 * cos(tau * i / n), y + r * .9 * sin(tau * i / n), z + s * .555) for i in range(n)], 'c:soil')
    bush(x, y, z + s * .5, s * 1.25, s * 1.0, kind=plant)
    if solid:
        k.solid(x - r, y - r, z, x + r, y + r, z + s)


def hangbasket(x, y, z, s=.62):
    """吊篮。z 是挂点。"""
    k.card((x - s / 2, y, z - s * 1.76), (x + s / 2, y, z - s * 1.76), (x + s / 2, y, z), (x - s / 2, y, z), 'lf:hang', (.5, .5, 0, 0))
    k.card((x, y - s / 2, z - s * 1.76), (x, y + s / 2, z - s * 1.76), (x, y + s / 2, z), (x, y - s / 2, z), 'lf:hang', (.5, .5, 0, 0))


def crate(x, y, z, w=.46, d=.34, h=.3, t='d:crate', yaw=0, fill=None):
    """塑料周转箱，空心；fill 是瓶盖或水果。"""
    with k.at(x, y, z, yaw):
        k.box(-w / 2, -d / 2, 0, w / 2, d / 2, h, t, 'fblr', .0)
        ringbox(-w / 2, -d / 2, w / 2, d / 2, h - .03, h + .006, .03, 'c:gray1' if t == 'd:crate' else 'c:red')
        q = h - .03
        k.quad((-w / 2 + .03, -d / 2 + .03, q), (w / 2 - .03, -d / 2 + .03, q), (w / 2 - .03, d / 2 - .03, q), (-w / 2 + .03, d / 2 - .03, q), 'c:charcoal')
        if fill == 'bottle':
            for i in range(4):
                for j in range(3):
                    k.lathe(lerp(-w / 2, w / 2, (i + .5) / 4), lerp(-d / 2, d / 2, (j + .5) / 3), [(.03, q), (.03, h + .03), (.013, h + .08)], 'c:brown' if (i + j) % 2 else 'c:deepgreen', 3, 't')
        elif fill:
            fruits(-w / 2 + .05, w / 2 - .05, -d / 2 + .05, d / 2 - .05, h * .78, fill)


def fruits(x0, x1, y0, y1, z, t, r=.055, top=True):
    nx, ny = max(1, int((x1 - x0) / (r * 1.95))), max(1, int((y1 - y0) / (r * 1.95)))
    for lay in range(2 if top else 1):
        for i in range(nx - lay):
            for j in range(ny - lay):
                k.ball(lerp(x0, x1, (i + .5 + lay * .5) / nx), lerp(y0, y1, (j + .5 + lay * .5) / ny), z + lay * r * 1.4, r, t if isinstance(t, str) else k.rng.choice(t), 5, 2, lo=-20)


def screen(x, y, z, i, w=.075, tilt=-20, stand_='sh:gwhite'):
    """展示台上的手机。"""
    h = w * 1.95
    with k.at(x, y, z, rx=tilt):
        k.box(-w / 2, -.006, .02, w / 2, .006, .02 + h, {'f': f'sh:screen{i % 4}', '*': 'sh:gdark'}, 'flrt')
    k.box(x - w * .3, y, z, x + w * .3, y + .05, z + .03, stand_, 'flrt')


def lantern(x, y, z, r=.2, t='l:red', cap='c:charcoal', cord=.3, lamp=False, h=None):
    """挂着的灯笼。z 是灯笼中心。"""
    h = h or r * 1.25
    k.lathe(x, y, [(r * .56, z - h), (r * .98, z - h * .42), (r * .98, z + h * .42), (r * .56, z + h)], t, 8)
    for a, b in ((-h - r * .16, -h), (h, h + r * .16)):
        k.cyl(x, y, z + a, z + b, r * .56, cap, 8, cap='t')
    k.poly([(x + r * .56 * cos(-tau * i / 8), y + r * .56 * sin(-tau * i / 8), z - h - r * .16) for i in range(8)], cap)
    if cord:
        k.rod((x, y, z + h), (x, y, z + h + cord), .008, cap, 3)
    if lamp:
        k.lamp(x, y, z, '#FF9A6B', 4.5, 'lantern')


def festoon(p0, p1, n=9, sag=.5, cols=('l:warm',), flags=None, r=.045):
    """拉在街上的灯串，可以夹小旗。"""
    pt = lambda f: (lerp(p0[0], p1[0], f), lerp(p0[1], p1[1], f), lerp(p0[2], p1[2], f) - 4 * sag * f * (1 - f))
    m = max(6, min(n, 9))
    k.tube([pt(i / m) for i in range(m + 1)], .009, 'c:charcoal', 3)
    for i in range(n):
        x, y, z = pt((i + .5) / n)
        k.lathe(x, y, [(.001, z - r * 2.5), (r * 1.08, z - r * 1.3), (.012, z)], cols[i % len(cols)], 4)
    if flags:
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        l = math.hypot(dx, dy)
        dx, dy = dx / l * .13, dy / l * .13
        for i in range(n + 1):
            x, y, z = pt(min(max(i / n, .03), .97))
            t = flags[i % len(flags)]
            e = k.reg[t]
            a = [(x - dx, y - dy, z - .015), (x, y, z - .34), (x + dx, y + dy, z - .015)]
            k.face(a, (e.mid,) * 3, e.mat, (0, .7, 0))
            k.face([(p[0] - dy * .06, p[1] + dx * .06, p[2]) for p in a[::-1]], (e.mid,) * 3, e.mat, (0, .7, 0))


# ---------------------------------------------------------------- 阳台、楼上立面
def railing(x0, x1, y, z, h=1.0, style='bars', t='c:white', ends=None, d=.9, step=.17):
    """栏杆：横在 y 处，两端可以回到墙上（ends=深度）。"""
    k.box(x0, y - .03, z + h - .05, x1, y + .03, z + h, t, 'fbtdlr')
    k.box(x0, y - .02, z + .08, x1, y + .02, z + .12, t, 'fbtd')
    step *= 1.2 if not k.lod and z < HI else 1.5
    fs = 'fb' if k.lod else 'flr'
    if style == 'bars':
        n = max(2, int((x1 - x0) / step))
        for i in range(n + 1):
            x = lerp(x0 + .015, x1 - .015, i / n)
            k.box(x - .011, y - .011, z + .1, x + .011, y + .011, z + h - .04, t, fs)
    elif style == 'glass':
        k.quad((x0 + .05, y, z + .12), (x1 - .05, y, z + .12), (x1 - .05, y, z + h - .05), (x0 + .05, y, z + h - .05), 'glass')
        for i in range(max(2, int((x1 - x0) / 1.4)) + 1):
            x = lerp(x0 + .02, x1 - .02, i / max(2, int((x1 - x0) / 1.4)))
            k.box(x - .02, y - .025, z, x + .02, y + .025, z + h - .03, t, 'fblr')
    if ends:
        for x in (x0, x1):
            k.box(x - .02, y, z + h - .05, x + .02, y + ends, z + h, t, 'lrtd')
            k.box(x - .015, y, z + .08, x + .015, y + ends, z + .12, t, 'lrtd')
            m = max(1, int(ends / step))
            for i in range(1, m):
                q = y + ends * i / m
                k.box(x - .011, q - .011, z + .1, x + .011, q + .011, z + h - .04, t, 'lr')


def balcony(x0, x1, z, d=.95, style='panel', t='c:white', slab='c:ivory', deco=None):
    """阳台：板、栏板或栏杆、底面滴水线。"""
    k.box(x0, -d, z - .16, x1, 0, z, slab, 'flrtd', .02)
    if style == 'panel':
        k.box(x0, -d, z, x1, -d + .1, z + .98, t, 'fbt', .0)
        k.box(x0, -d + .1, z, x0 + .1, 0, z + .98, t, 'lrt')
        k.box(x1 - .1, -d + .1, z, x1, 0, z + .98, t, 'lrt')
        k.box(x0 - .02, -d - .025, z + .98, x1 + .02, -d + .13, z + 1.05, slab, 'fblrtd', .012)
        for q in (x0, x1):
            k.box(q - (.02 if q == x0 else .13), -d + .13, z + .98, q + (.13 if q == x0 else .02), 0, z + 1.05, slab, 'lrt')
        if deco:
            k.box(x0 + .12, -d - .03, z + .28, x1 - .12, -d, z + .72, deco, 'flrtd', .012)
    else:
        railing(x0 + .03, x1 - .03, -d + .06, z, 1.02, style, t, ends=d - .08)


def laundry(x0, x1, y, z, n=4):
    """晾衣杆和衣服。"""
    k.rod((x0, y, z), (x1, y, z), .014, 'c:steel', 3 if k.lod else 5, '01')
    kinds = ['shirt', 'tee', 'towel', 'pants', 'sheet']
    x = x0 + .12
    while n and x < x1 - .4:
        c = k.rng.choice(kinds)
        r = k.reg['lf:' + c].rect
        w = {'sheet': 1.0, 'towel': .5, 'pants': .46}.get(c, .62)
        h = w * (r[3] - r[1]) / (r[2] - r[0])
        if x + w > x1 - .05:
            break
        k.card((x, y, z - h), (x + w, y, z - h), (x + w, y, z + .01), (x, y, z + .01), 'lf:' + c, (.8, .8, 0, 0))
        x += w + k.rng.uniform(.06, .2)
        n -= 1


def upper(W, z0, nf, st='sash', wall_='pl:cream', trim='c:white', fr='c:white', n=3, ww=1.5, wh=1.5, sill=.9, kinds=('cream', 'pink', 'sheer', 'blinds'),
          m=.45, head=None, rec=.15, h=HU, top=.75, bands=True, accent=None, rail='panel', acs=.35, corner=.0, pip=True, wall2=None, d=.9, bandd=.09):
    """楼上立面，从 z0 起 nf 层，墙一直做到女儿墙。返回屋面高度。"""
    r = k.rng
    zt = z0 + nf * h
    pitch = (W - 2 * m) / n
    cx = [m + pitch * (i + .5) for i in range(n)]
    last = [None]

    def pick():                                           # 相邻两扇不重样
        last[0] = r.choice([q for q in kinds if q != last[0]] or kinds)
        return last[0]
    floors = [z0 + i * h for i in range(nf)]
    ctz = [] if k.lod else [z0 + .3, zt + top - .3]
    if st in ('sash', 'grid', 'arch', 'wood'):
        hs = [(c - ww / 2, f + sill, ww, wh) for f in floors for c in cx]
        wall(0, W, z0, zt + top, wall_, hs, rec=rec, cutz=ctz, rt=trim if st == 'grid' else None)
        for i, (x, z, w, hh) in enumerate(hs):
            if st == 'arch':
                archwin(x, z, w, hh, pick(), wall_ if not k.reg[wall_].strip else 'c:cream', fr, rec, trim, trim)
            else:
                win(x, z, w, hh, pick(), fr, rec, None if st == 'grid' else trim, head)
            if st == 'grid':
                q = .11
                k.box(x - q, -.2, z - q, x + w + q, 0, z - .0, accent or trim, 'flrtd', .015)
                k.box(x - q, -.2, z + hh, x + w + q, 0, z + hh + q, accent or trim, 'flrtd', .015)
                k.box(x - q, -.2, z, x, 0, z + hh, accent or trim, 'flr', .0)
                k.box(x + w, -.2, z, x + w + q, 0, z + hh, accent or trim, 'flr', .0)
            if st == 'wood':
                for j in range(int(w / .16)):
                    q = x + .08 + j * .16
                    k.box(q - .025, -.07, z - .05, q + .025, -.02, z + hh + .05, accent or 'c:brown', 'flr')
                for q in (z - .06, z + hh - .02):
                    k.box(x - .06, -.09, q, x + w + .06, 0, q + .08, accent or 'c:brown', 'flrtd')
            if st == 'sash' and r.random() < acs and ww < pitch - .95:
                ac(x + w + .5 if i % n < n - 1 else x - .5, z - .1)
            elif st in ('sash', 'arch') and r.random() < .3:
                planter(x + .08, x + w - .08, -.2, z + .012, .2, .18, r.choice(['c:terracotta', 'c:white', 'c:wood']), 'bush', .24, r.sample(['fl_pink', 'fl_yellow', 'fl_red', 'fl_white', 'fl_violet'], 2), rim=False, solid=False)
    elif st == 'ribbon':
        x0, x1 = m, W - m
        hs = [(x0, f + sill, x1 - x0, wh) for f in floors]
        wall(0, W, z0, zt + top, wall_, hs, rec=rec, cutz=ctz)
        for f in floors:
            z = f + sill
            for i in range(n):
                a, b = lerp(x0, x1, i / n), lerp(x0, x1, (i + 1) / n)
                pane(a, z, b, z + wh, rec, pick())
                if i:
                    k.box(a - .05, rec - .1, z, a + .05, rec, z + wh, fr, 'flr')
            ring4(x0, z, x1, z + wh, .055, rec - .06, rec, fr)
            k.box(x0 - .1, -.16, z - .12, x1 + .1, rec - .06, z + .01, trim, 'flrtd', .02)
            k.box(x0 - .1, -.22, z + wh, x1 + .1, 0, z + wh + .1, accent or trim, 'flrtd', .02)
    elif st == 'balc':
        hs = [(c - ww / 2, f + .06, ww, 2.15) for f in floors for c in cx]
        wall(0, W, z0, zt + top, wall_, hs, rec=rec, cutz=ctz)
        for j, f in enumerate(floors):
            for i, c in enumerate(cx):
                win(c - ww / 2, f + .06, ww, 2.15, r.choice(['tall_cream', 'tall_blue', 'cream', 'sheer', 'mint']), fr, rec, None)
            balcony(m * .5, W - m * .5, f + .02, d, rail, accent or trim, trim if rail == 'panel' else 'c:ivory', wall2)
            for i, c in enumerate(cx):
                if i:
                    x = m + pitch * i
                    k.box(x - .03, -d + .12, f + .02, x + .03, 0, f + 1.9, 'c:gray1', 'flrt')
                q = r.random()
                if q < .4:
                    ac(c + pitch * .5 - .62, f + .03, -.05, False, .7)
                elif q < .75:
                    laundry(m + pitch * i + .15, m + pitch * (i + 1) - .15, -d * .55, f + 1.95, 3)
                else:
                    flowerpot(c + pitch * .3, -d + .35, f + .02, .5, r.choice(['c:terracotta', 'c:white']))
    elif st == 'bay':
        wall(0, W, z0, zt + top, wall_, [], cutz=ctz, cutx=[c + s * ww / 2 for c in cx for s in (-1, 1)])
        for c in cx:
            for f in floors:
                bay(c, f + sill - .12, ww, wh + .24, pick(), fr, trim, accent or trim)
    elif st == 'fin':
        hs = [(c - ww / 2, f + sill, ww, wh) for f in floors for c in cx]
        wall(0, W, z0, zt + top, wall_, hs, rec=rec, cutz=ctz)
        for x, z, w, hh in hs:
            win(x, z, w, hh, pick(), fr, rec, None)
            if accent:
                k.box(x + .02, -.03, z - sill + .12, x + w - .02, 0, z - .08, accent, 'flrtd', .012)
        for i in range(n + 1):
            x = m + pitch * i
            k.box(x - .07, -.26, z0 + .1, x + .07, 0, zt + top - .2, trim, 'flrtd', .02)
    elif st == 'curtain':
        x0, x1 = m, W - m
        hs = [(x0, z0 + .25, x1 - x0, nf * h - .45, .1)]
        wall(0, W, z0, zt + top, wall_, hs, cutz=ctz)
        for f in floors:
            for i in range(n):
                a, b = lerp(x0, x1, i / n), lerp(x0, x1, (i + 1) / n)
                zl, zh = (f + .25 if f == floors[0] else f), min(f + h, zt - .2)
                pane(a, zl + .8, b, zh, .1, pick())
                k.quad((a, .09, zl), (b, .09, zl), (b, .09, zl + .8), (a, .09, zl + .8), accent or 'c:sky')
        for i in range(n + 1):
            x = min(max(lerp(x0, x1, i / n), x0 + .035), x1 - .035)
            k.box(x - .035, -.05, z0 + .25, x + .035, .1, zt - .2, fr, 'flr')
        for f in floors:
            for z in ((f + .25 if f == floors[0] else f) + .78, f + h - .04 if f != floors[-1] else zt - .24):
                k.box(x0, -.03, z, x1, .1, z + .06, fr, 'ftd')
    if bands and st not in ('curtain',):
        for f in floors[1:] if st != 'balc' else []:
            band(0, W, f - .06, .12, bandd * .6, trim, .012)
    band(-.02, W + .02, zt - .08, .2, bandd + .07, trim, .02)
    if corner:
        for a, b in ((0, corner), (W - corner, W)):
            pier(a, b, z0, zt - .08, .06, trim)
    if pip:
        downpipe(.16 if r.random() < .5 else W - .16, z0 - .3, zt + .05, 'c:gray1' if r.random() < .6 else 'c:ivory')
    return zt


def bay(c, z, w, h, kind, fr='c:white', trim='c:white', roof='c:roofblue', d=.5):
    """凸窗：底托、三面窗、小坡顶。"""
    x0, x1, s = c - w / 2, c + w / 2, .28
    p = [(x0, 0), (x0 + s, -d), (x1 - s, -d), (x1, 0)]
    for (a, b), part in zip(zip(p, p[1:]), ((0, 0, .22, 1), (.1, 0, .9, 1), (.78, 0, 1, 1))):
        k.quad((*a, z), (*b, z), (*b, z + h), (*a, z + h), trim)
        l = math.hypot(b[0] - a[0], b[1] - a[1])
        with k.at(a[0], a[1], 0, degrees(atan2(b[1] - a[1], b[0] - a[0]))):
            pane(.08, z + .14, l - .08, z + h - .1, -.012, kind, part, far=False)
            ring4(.04, z + .1, l - .04, z + h - .06, .05, -.045, -.012, fr, outer=.045)
    with k.at():
        k.farcard((x0, -d - .02, z), (x1, -d - .02, z), (x1, -d - .02, z + h), (x0, -d - .02, z + h), 'w:' + kind)
    q = [(x0 - .08, 0), (x0 + s - .05, -d - .1), (x1 - s + .05, -d - .1), (x1 + .08, 0)]
    k.prism(q, z - .1, z + .02, trim, trim, trim)
    for a, b in zip(p, p[1:]):
        m = lerp(a[0], c, .45), a[1] * .25
        n = lerp(b[0], c, .45), b[1] * .25
        k.quad((*m, z - .5), (*n, z - .5), (*b, z - .1), (*a, z - .1), trim)
    k.prism(q, z + h, z + h + .08, trim, None, trim)
    for a, b in zip(q, q[1:]):
        k.quad((*a, z + h + .08), (*b, z + h + .08), (lerp(b[0], c, .25), 0, z + h + .42), (lerp(a[0], c, .25), 0, z + h + .42), roof)


# ---------------------------------------------------------------- 屋顶
def roof(poly, z, h=.75, wt='c:cream', cop='c:white', floor='c:roofgreen', w=.18):
    """屋面、女儿墙内侧、压顶。"""
    poly = ccw(poly)
    inn = inset(poly, w)
    mid = inset(inn, .9)                                  # 中间一块、四周一圈：女儿墙脚下的暗部不会糊到整个屋面
    k.poly([(*p, z) for p in mid], floor)
    for q in range(len(inn)):
        r = (q + 1) % len(inn)
        k.quad((*inn[q], z), (*inn[r], z), (*mid[r], z), (*mid[q], z), floor)
    o, i2 = inset(poly, -.045), inset(poly, w + .035)
    zc = z + h
    for q in range(len(poly)):
        r = (q + 1) % len(poly)
        k.quad((*inn[r], z), (*inn[q], z), (*inn[q], zc), (*inn[r], zc), wt)
        k.quad((*o[q], zc + .07), (*o[r], zc + .07), (*i2[r], zc + .07), (*i2[q], zc + .07), cop)
        k.quad((*o[q], zc - .03), (*o[r], zc - .03), (*o[r], zc + .07), (*o[q], zc + .07), cop)
        k.quad((*i2[r], zc - .03), (*i2[q], zc - .03), (*i2[q], zc + .07), (*i2[r], zc + .07), cop)
        k.quad((*poly[q], zc - .03), (*poly[r], zc - .03), (*o[r], zc - .03), (*o[q], zc - .03), cop)


def legs(x, y, z, w, d, h, t='c:steel'):
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box(x + sx * w - .04, y + sy * d - .04, z, x + sx * w + .04, y + sy * d + .04, z + h, t, 'fblr')
    for sy in (-1, 1):
        k.bar((x - w, y + sy * d, z + .15), (x + w, y + sy * d, z + h - .15), .035, .035, t, 'fb')


def tank_round(x, y, z, r=.95, h=1.9, t='c:sky', up=1.3):
    legs(x, y, z, r * .66, r * .66, up)
    k.box(x - r * .85, y - r * .85, z + up, x + r * .85, y + r * .85, z + up + .1, 'c:gray2', 'fblrd')
    b, n = z + up + .1, 10
    k.lathe(x, y, [(r, b), (r, b + h), (r * .6, b + h + .22), (.01, b + h + .3)], t, n)
    for f in (.34, .7):
        k.lathe(x, y, [(r * 1.03, b + h * f), (r * 1.03, b + h * f + .1)], t, n)
    k.cyl(x, y, b + h + .24, b + h + .4, .2, 'c:gray1', 6)
    for q in (-.17, .17):
        k.box(x + q - .018, y - r - .1, z + .1, x + q + .018, y - r - .08, b + h + .3, 'c:gray2', 'fl')
    for i in range(5):
        k.quad((x - .17, y - r - .09, z + .5 + i * .56), (x + .17, y - r - .09, z + .5 + i * .56), (x + .17, y - r - .09, z + .53 + i * .56), (x - .17, y - r - .09, z + .53 + i * .56), 'c:gray2')
    k.tube([(x + r * .5, y + r * .2, z + up), (x + r * .5, y + r * .2, z + .16), (x + r * 1.7, y + r * .2, z + .16)], .05, 'c:gray1', 4)


def tank_panel(x, y, z, w=2., d=1.5, h=1.5, up=.6):
    legs(x, y, z, w * .42, d * .42, up)
    k.box(x - w / 2, y - d / 2, z + up, x + w / 2, y + d / 2, z + up + h, {'*': 'd:tankpanel', 't': 'c:ivory', 'e': 'c:ivory', 'd': 'c:gray2'}, 'fblrtd', .03)
    k.cyl(x + w * .22, y, z + up + h, z + up + h + .12, .25, 'c:gray1', 7)
    k.tube([(x - w / 2 + .2, y - d / 2 - .06, z + up + h * .8), (x - w / 2 + .2, y - d / 2 - .06, z + .14), (x - w * 1.1, y - d / 2 - .06, z + .14)], .04, 'c:gray1', 4)


def condensers(x, y, z, n=3, yaw=0):
    """屋顶空调机组，带风扇口。"""
    with k.at(x, y, z, yaw):
        k.box(-n * .55, -.4, 0, n * .55, .4, .1, 'c:gray3', 'fblrt')
        for i in range(n):
            q = (i - n / 2 + .5) * 1.06
            k.box(q - .46, -.36, .1, q + .46, .36, 1.12, {'f': 'd:ac_front', 'b': 'd:louver', 'l': 'd:ac_side', 'r': 'd:ac_side', '*': 'c:ivory'}, 'fblrt')
            k.lathe(q, 0, [(.33, 1.12), (.28, 1.2)], 'c:gray2', 8, smooth=False)
            k.poly([(q + .28 * cos(tau * j / 8), .28 * sin(tau * j / 8), 1.2) for j in range(8)], 'c:charcoal')
        k.tube([(-n * .53, .42, .5), (-n * .53 - .4, .42, .06), (-n * .53 - .4, 1.7, .06)], .05, 'c:ivory', 3)


def stairhouse(x, y, z, w=2.8, d=3.2, h=2.5, t='c:cream', cop='c:white', door='d:door_steel', face=0):
    with k.at(x, y, z, face):
        k.box(-w / 2, -d / 2, 0, w / 2, d / 2, h, t, 'fblr')
        k.box(-w / 2 - .14, -d / 2 - .2, h, w / 2 + .14, d / 2 + .14, h + .16, {'t': 'c:gray1', '*': cop}, 'fblrtd')
        k.box(-.5, -d / 2 - .04, .1, .5, -d / 2, 2.15, {'f': door, '*': 'c:gray2'}, 'flrt')
        k.box(-.6, -d / 2 - .4, 0, .6, -d / 2, .1, 'c:gray2', 'flrt')
        k.box(-.62, -d / 2 - .5, 2.3, .62, -d / 2, 2.36, cop, 'flrtd')
        k.box(.78, -d / 2 - .1, 1.8, .94, -d / 2, 1.98, {'f': 'l:warm', '*': 'c:gray3'}, 'flrt')
        k.box(w / 2, -.04, 0, w / 2 + .08, .04, h, 'c:gray1', 'fbr')


def solar(x, y, z, n=3, yaw=0):
    with k.at(x, y, z, yaw):
        for i in range(n):
            with k.at((i - n / 2 + .5) * 1.12, 0, .25, rx=24):
                k.box(-.52, -.85, 0, .52, .85, .05, {'t': 'd:solar', '*': 'c:silver'}, 'fblrt')
        for sx in (-n * .5, n * .5):
            k.box(sx - .025, .67, 0, sx + .025, .72, .58, 'c:steel', 'fblr')


def antenna(x, y, z, h=2.6):
    k.rod((x, y, z), (x, y, z + h), .025, 'c:gray2', 4, '1')
    for i, w in enumerate((.9, .7, .5)):
        k.rod((x - w / 2, y, z + h - .25 - i * .24), (x + w / 2, y, z + h - .25 - i * .24), .014, 'c:gray2', 3)
    k.box(x - .1, y - .1, z, x + .1, y + .1, z + .12, 'c:gray3', 'fblrt')


def dish(x, y, z, r=.4, yaw=0):
    k.rod((x, y, z), (x, y, z + .7), .03, 'c:gray2', 4)
    with k.at(x, y, z + .85, yaw, 62):
        k.lathe(0, 0, [(.03, 0), (r, .2)], 'c:gray1', 8)
        k.lathe(0, 0, [(r, .2), (.01, .03)], 'c:white', 8)
        k.rod((0, 0, .02), (0, 0, .36), .014, 'c:gray2', 3)


def vents(x, y, z, n=2):
    for i in range(n):
        q = x + i * .8
        k.cyl(q, y, z, z + .5, .12, 'c:gray1', 5, cap='')
        k.lathe(q, y, [(.24, z + .54), (.24, z + .68), (.01, z + .82)], 'c:silver', 6)


def roofpipes(x0, x1, y, z, n=2):
    for i in range(n):
        q = y + i * .16
        k.rod((x0, q, z + .12), (x1, q, z + .12), .045, 'c:gray1' if i % 2 else 'c:ivory', 4, '01')
    m = max(2, int(abs(x1 - x0) / 1.6))
    for i in range(m):
        x = lerp(x0 + .2, x1 - .2, i / (m - 1))
        k.box(x - .06, y - .12, z, x + .06, y + n * .16 - .04, z + .07, 'c:gray3', 'fblrt')


def clothesline(x, y, z, w=3.4, yaw=0, rows=2):
    with k.at(x, y, z, yaw):
        for sx in (-w / 2, w / 2):
            k.rod((sx, 0, 0), (sx, 0, 2.05), .03, 'c:steel', 4, '1')
            k.rod((sx, -.5, 1.98), (sx, .5, 1.98), .02, 'c:steel', 3, '01')
            k.box(sx - .16, -.16, 0, sx + .16, .16, .1, 'c:gray2', 'fblrt')
        for i in range(rows):
            laundry(-w / 2, w / 2, lerp(-.42, .42, i / max(rows - 1, 1)), 1.98, 6)


def billboard(key, x, y, z, w=5., yaw=0, up=1.2, lights=4, back='c:gray2'):
    """屋顶广告架：钢架、检修板、上方射灯。"""
    h = w / k.asp('s:' + key)
    with k.at(x, y, z, yaw):
        signbox(key, 0, up, w, .16, 0, 'c:white', .06)
        k.quad((w / 2, 0, up), (-w / 2, 0, up), (-w / 2, 0, up + h), (w / 2, 0, up + h), back)
        for i in range(3):
            q = lerp(-w / 2 + .3, w / 2 - .3, i / 2)
            k.box(q - .05, .0, 0, q + .05, .1, up + h - .1, 'c:steel', 'fblr')
            k.bar((q, 1.3, .05), (q, .1, up + h * .72), .07, .07, 'c:steel', 'fbtd')
            k.box(q - .14, 1.16, 0, q + .14, 1.44, .08, 'c:gray3', 'fblrt')
        k.bar((-w / 2 + .3, .06, up * .5), (w / 2 - .3, .06, up * .5), .06, .06, 'c:steel')
        k.box(-w / 2, -.6, up - .16, w / 2, -.16, up - .11, 'd:grate', 'flrtd')
        for i in range(lights):
            q = lerp(-w / 2, w / 2, (i + .5) / lights)
            k.tube([(q, -.12, up + h), (q, -.6, up + h + .22), (q, -.85, up + h + .1)], .015, 'c:steel', 4)
            k.box(q - .12, -.95, up + h + .03, q + .12, -.78, up + h + .1, {'d': 'l:white', '*': 'c:charcoal'}, 'fblrtd')


def garden(x, y, z, w=3.4, d=2.4):
    """屋顶小花园：木地台、花箱、长椅。"""
    k.box(x - w / 2, y - d / 2, z, x + w / 2, y + d / 2, z + .08, {'t': 'd:deck', '*': 'c:wood'}, 'fblrt')
    planter(x - w / 2 + .1, x + w / 2 - .1, y + d / 2 - .25, z + .08, .34, .4, 'c:wood', 'bush', .5, ('fl_pink', 'fl_white', 'fl_yellow'), solid=False)
    k.box(x - .7, y - .35, z + .46, x + .7, y + .0, z + .52, 'c:wood', 'fblrtd', .012)
    for q in (-.55, .5):
        k.box(x + q, y - .3, z + .08, x + q + .06, y - .05, z + .46, 'c:gray3', 'fblr')


def dress_roof(poly, z, most=5, want=(), h=.75, keep=()):
    """按外接矩形往屋顶上摆设备；want 指定一定要有的，most 是件数上限。
    整格都要在女儿墙里，也不能压着招牌（keep：(x, y, 半径)）和立面函数已经摆上来的东西。"""
    X, Y = [p[0] for p in poly], [p[1] for p in poly]
    x0, x1, y0, y1 = min(X) + 1.2, max(X) - 1.2, min(Y) + 1.2, max(Y) - 1.2
    r = k.rng
    kinds = list(want) + r.sample(['tank', 'panel', 'cond', 'solar', 'line', 'garden', 'vents', 'dish'], 5)
    cells = []
    nx, ny = max(1, int((x1 - x0) / 4.0)), max(1, int((y1 - y0) / 4.0))
    for i in range(nx):
        for j in range(ny):
            cells.append((lerp(x0, x1, (i + .5) / nx), lerp(y0, y1, (j + .5) / ny)))
    edge = inset(ccw(poly), .3)
    side = list(zip(edge, edge[1:] + edge[:1]))
    room = lambda x, y: all((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0]) >= 0 for a, b in side)
    up = [p for p in k.built() if p[2] > z + h + GROUND + .3]
    free = lambda x, y: all(room(x + u, y + v) for u in (-1.7, 1.7) for v in (-1.7, 1.7)) and not any(abs(p[0] - x) < 1.8 and abs(p[1] - y) < 1.8 for p in up) and all(hypot(x - a, y - b) > r + 1.5 for a, b, r in keep)
    cells = [c for c in cells if free(*c)]
    if not cells:
        return
    if not want:
        r.shuffle(cells)
    kinds = ['stair'] + kinds if len(cells) > 1 else kinds
    step = max(1, len(cells) // most)                     # 均匀散开，不挤在一头
    cells = cells[::step] + [c for i, c in enumerate(cells) if i % step]
    seen = set()
    for (x, y), q in zip(cells[:most], kinds):
        if q in seen:
            q = 'vents'
        seen.add(q)
        if q == 'stair':
            stairhouse(x, y, z, 2.6, 2.9, 2.4, r.choice(['c:cream', 'c:ivory', 'c:gray1']), 'c:white', 'd:door_steel', r.choice([0, 90, 180, 270]))
        elif q == 'tank':
            tank_round(x, y, z, .85, 1.6, r.choice(['c:sky', 'c:ivory', 'c:mint']), 1.1)
        elif q == 'panel':
            tank_panel(x, y, z)
        elif q == 'cond':
            condensers(x, y, z, 3, r.choice([0, 90]))
        elif q == 'solar':
            solar(x, y, z, 3)
        elif q == 'line':
            clothesline(x, y, z, 3.2, r.choice([0, 90]))
        elif q == 'garden':
            garden(x, y, z)
        elif q == 'vents':
            vents(x, y, z, 2)
            roofpipes(x - 1.4, x + 1.4, y + .8, z)
        elif q == 'dish':
            dish(x, y, z, .45, r.uniform(120, 220))
            antenna(x + .9, y + .3, z, 2.4)
