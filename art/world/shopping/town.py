# -*- coding: utf-8 -*-
"""镜原站前商店街总装。局部坐标：x 东、y 北，地面 z=0.12，范围 ±73。"""
import math
from math import atan2, cos, degrees, hypot, pi, sin, tau

import shops as S
from kit import *

A, C, E = 4.9, 4.3, 71.9                # 主街、横街立面线，外圈立面线
ARC_C, ARC_R, ARC_N = (-14.5, -13.9), 9.6, 7
BLD = []


# ---------------------------------------------------------------- 楼的登记
RED = {'crepe', 'hotel', 'florist', 'teahouse', 'pet', 'karaoke', 'toy', 'photo', 'music', 'ne_e2', 'nw_w1', 'nw_n2', 'se_e1', 'se_s2', 'sw_w2', 'sw_s2', 'ne_i2', 'sw_i1'}      # 砖红屋面的楼


def add(name, poly, nf, fronts, wallp='pl:cream', cop='c:white', floor='c:roofgray', want=(), par=.75, alley=None):
    poly = ccw(poly)
    floor = 'c:roofred' if name in RED else floor
    BLD.append(dict(name=name, raw=poly, poly=inset(poly, .04), nf=nf, top=H1 + nf * HU, fronts=fronts, wall=wallp, cop=cop, floor=floor, want=want, par=par))


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]          # 边 0 南 1 东 2 北 3 西


def inside(p, poly):
    return all((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) >= -1e-9 for a, b in zip(poly, poly[1:] + poly[:1]))


ALLEYS = [(4.9, 43.5, 29, 46.5), (26, 4.3, 29, 58), (-36, -45, -4.9, -42), (-36, -56, -33, -4.3)]


def register():
    BLD.clear()
    arc = [(ARC_C[0] + ARC_R * cos(pi / 2 * i / ARC_N), ARC_C[1] + ARC_R * sin(pi / 2 * i / ARC_N)) for i in range(ARC_N + 1)]
    # 东北
    add('arcade', [(14.5, C), (26, C), (26, 25), (A, 25), (A, 13.9)], 3, {0: lambda w, n: S.arcade_side(w, n, 'S'), 3: S.arcade_side, 4: S.arcade_front}, 'pl:navy', 'c:magenta', 'c:roofblue', ('cond', 'vents'))
    add('homeware', rect(A, 25, 26, 35), 2, {3: S.homeware}, 'pl:cream', 'c:ivory', 'c:roofgreen', ('garden', 'line'))
    add('sushi', rect(A, 35, 26, 43.5), 2, {3: S.sushi}, 'pl:cream', 'c:brown', 'c:roofblue', ('tank', 'cond'))
    add('optician', rect(A, 46.5, 26, 55), 3, {3: S.optician}, 'pl:white', 'c:white', 'c:roofgray', ('panel', 'solar'))
    add('crepe', rect(A, 55, 26, 65), 4, {3: S.crepe}, 'pl:peach', 'c:white', 'c:roofgreen', ('tank', 'line'))
    add('gyudon', rect(6.4, 65, 26, E), 3, {3: S.gyudon, 2: north_e}, 'pl:sand', 'c:white', 'c:roofgray', ('cond', 'dish'))
    add('tako', rect(29, C, 38, 17), 2, {0: S.tako}, 'pl:peach', 'c:white', 'c:roofgreen', ('line',))
    add('travel', rect(38, C, 48, 17), 4, {0: S.travel}, 'pl:white', 'c:white', 'c:roofgray', ('panel', 'cond'))
    add('elec', rect(48, C, 58, 17), 3, {0: S.elec}, 'pl:bluegray', 'c:white', 'c:roofblue', ('solar', 'cond'))
    add('hotel', rect(58, C, E, 17), 5, {0: S.hotel, 1: outer('lobby', 'pl:sand', 'c:brown', 'sash')}, 'pl:sand', 'c:ivory', 'c:roofgreen', ('tank', 'garden'))
    add('ne_e1', rect(58, 17, E, 34), 3, {1: outer('garage', 'pl:bluegray', 'c:teal', 'ribbon')}, 'pl:bluegray')
    add('ne_e2', rect(58, 34, E, 52), 4, {1: outer('lobby', 'pl:cream', 'c:navy', 'balc')}, 'pl:cream', want=('tank', 'line'))
    add('ne_c', rect(58, 52, E, E), 3, {1: outer('office', 'pl:white', 'c:sky', 'curtain'), 2: outer('office', 'pl:white', 'c:sky', 'ribbon')}, 'pl:white')
    add('ne_n1', rect(26, 58, 42, E), 3, {2: outer('lobby', 'pl:peach', 'c:brown', 'balc')}, 'pl:peach')
    add('ne_n2', rect(42, 58, 58, E), 2, {2: outer('garage', 'pl:mint', 'c:teal', 'sash')}, 'pl:mint', floor='c:roofgreen')
    add('ne_i1', rect(29, 17, 40, 36), 2, {}, 'pl:gray', floor='c:roofblue')
    add('ne_i2', rect(29, 36, 40, 58), 3, {}, 'pl:cream', floor='c:roofgray')
    # 西北
    add('tower', [(-25, C), (-14.5, C), (-A, 13.9), (-A, 25), (-25, 25)], 5, {0: tower_side, 1: tower_front, 2: tower_main}, 'pl:white', 'c:white', 'c:roofgray', ('tank', 'cond', 'dish'))
    add('bookshop', rect(-25, 25, -A, 35), 2, {1: S.bookshop}, 'pl:cream', 'c:darkwood', 'c:roofgreen', ('garden', 'tank'))
    add('accessory', rect(-25, 35, -A, 45), 2, {1: S.accessory}, 'pl:lavender', 'c:silver', 'c:roofblue', ('line', 'garden'))
    add('record', rect(-25, 45, -A, 55), 3, {1: S.record}, 'st:brickdark', 'c:ivory', 'c:roofgray', ('tank', 'cond'))
    add('florist', rect(-25, 55, -A, 65), 2, {1: S.florist}, 'pl:mint', 'c:white', 'c:roofgreen', ('garden', 'solar'))
    add('wagashi', rect(-25, 65, -6.4, E), 3, {1: S.wagashi, 2: north_w}, 'pl:ivory', 'c:brown', 'c:roofblue', ('line', 'vents'))
    add('teahouse', rect(-34, C, -25, 17), 2, {0: S.teahouse}, 'pl:ivory', 'c:brown', 'c:roofblue', ('panel',))
    add('laundry', rect(-44, C, -34, 17), 3, {0: S.laundry_shop}, 'pl:white', 'c:sky', 'c:roofgray', ('line', 'tank'))
    add('pet', rect(-54, C, -44, 17), 2, {0: S.pet}, 'pl:cream', 'c:orange', 'c:roofgreen', ('solar', 'cond'))
    add('udon', rect(-62, C, -54, 17), 2, {0: S.udon}, 'pl:cream', 'c:brown', 'c:roofblue', ('cond',))
    add('clock', rect(-E, C, -62, 17), 3, {0: S.clockshop, 3: outer('garage', 'st:brick', 'c:darkwood', 'sash')}, 'st:brick', 'c:ivory', 'c:roofgray', ('tank',))
    add('nw_w1', rect(-E, 17, -58, 36), 3, {3: outer('lobby', 'pl:yellow', 'c:navy', 'balc')}, 'pl:yellow')
    add('nw_w2', rect(-E, 36, -58, 54), 2, {3: outer('garage', 'pl:white', 'c:sky', 'ribbon')}, 'pl:white', floor='c:roofblue')
    add('nw_c', rect(-E, 54, -58, E), 4, {3: outer('office', 'pl:bluegray', 'c:sky', 'fin'), 2: outer('office', 'pl:bluegray', 'c:sky', 'fin')}, 'pl:bluegray')
    add('nw_n1', rect(-58, 58, -42, E), 2, {2: outer('garage', 'pl:pink', 'c:coral', 'sash')}, 'pl:pink', floor='c:roofgreen')
    add('nw_n2', rect(-42, 58, -25, E), 3, {2: outer('lobby', 'pl:cream', 'c:deepgreen', 'balc')}, 'pl:cream')
    add('nw_i1', rect(-38, 20, -25, 40), 2, {}, 'pl:gray', floor='c:roofgreen')
    # 东南
    add('conbini', [(A, -25), (25, -25), (25, -C), (14.5, -C), (A, -13.9)], 3, {2: cb_cross, 3: cb_diag, 4: cb_main}, 'pl:white', 'c:white', 'c:roofgray', ('panel', 'cond', 'solar'))
    add('phone', rect(A, -35, 25, -25), 3, {3: S.phone_shop}, 'pl:white', 'c:white', 'c:roofgray', ('solar', 'cond'))
    add('tea', rect(A, -43, 25, -35), 2, {3: S.tea}, 'pl:sky', 'c:white', 'c:roofgreen', ('garden',))
    add('karaoke', rect(A, -53, 25, -43), 5, {3: S.karaoke}, 'pl:plum', 'c:gold', 'c:roofblue', ('tank', 'cond'))
    add('stationery', rect(A, -62, 25, -53), 2, {3: S.stationery}, 'pl:yellow', 'c:white', 'c:roofgreen', ('line', 'panel'))
    add('seafood', rect(6.4, -E, 25, -62), 2, {3: S.seafood, 0: outer('lobby', 'pl:white', 'c:blue', 'ribbon')}, 'pl:white', 'c:white', 'c:roofgray', ('none',), .35)
    add('fruit', rect(25, -17, 34, -C), 2, {2: S.fruit}, 'pl:yellow', 'c:white', 'c:roofgreen', ('line',))
    add('chicken', rect(34, -17, 44, -C), 3, {2: S.chicken}, 'pl:cream', 'c:white', 'c:roofgray', ('tank', 'cond'))
    add('music', rect(44, -17, 54, -C), 4, {2: S.music}, 'pl:green', 'c:ivory', 'c:roofblue', ('panel', 'dish'))
    add('bank', rect(54, -17, E, -C), 4, {2: S.bank, 1: outer('office', 'pl:white', 'c:navy', 'fin')}, 'pl:white', 'c:ivory', 'c:roofgray', ('cond', 'solar', 'dish'))
    add('se_e1', rect(58, -35, E, -17), 3, {1: outer('lobby', 'pl:peach', 'c:navy', 'balc')}, 'pl:peach')
    add('se_e2', rect(58, -53, E, -35), 2, {1: outer('garage', 'pl:cream', 'c:orange', 'ribbon')}, 'pl:cream', floor='c:roofgreen')
    add('se_c', rect(58, -E, E, -53), 3, {1: outer('office', 'pl:white', 'c:mint', 'curtain'), 0: outer('office', 'pl:white', 'c:mint', 'ribbon')}, 'pl:white')
    add('se_s1', rect(25, -E, 42, -60), 2, {0: outer('lobby', 'pl:sky', 'c:blue', 'balc')}, 'pl:sky', floor='c:roofblue')
    add('se_s2', rect(42, -E, 58, -60), 3, {0: outer('garage', 'pl:ivory', 'c:teal', 'sash')}, 'pl:ivory')
    add('se_i1', rect(25, -40, 38, -17), 2, {}, 'pl:gray', floor='c:roofblue')
    # 西南
    add('boutique', [(-25, -25), (-A, -25)] + arc + [(-25, -C)], 2, dict([(1, S_boutique_side)] + [(2 + i, bout_bay(i)) for i in range(ARC_N)] + [(2 + ARC_N, S_boutique_side)]), 'pl:ivory', 'c:coral', 'c:roofgreen', ('garden', 'cond', 'vents'))
    add('barber', rect(-33, -34, -A, -25), 2, {1: S.barber}, 'pl:cream', 'c:mint', 'c:roofgreen', ('line', 'tank'))
    add('toy', rect(-33, -42, -A, -34), 3, {1: S.toy}, 'pl:peach', 'c:red', 'c:roofblue', ('vents', 'solar'))
    add('curry', rect(-33, -54, -A, -45), 3, {1: S.curry}, 'pl:sand', 'c:ivory', 'c:roofgray', ('tank', 'cond', 'line'))
    add('shoes', rect(-33, -63, -A, -54), 4, {1: S.shoes}, 'pl:slate', 'c:white', 'c:roofgray', ('panel', 'cond'))
    add('photo', rect(-33, -E, -6.4, -63), 2, {1: S.photo, 0: outer('office', 'pl:bluegray', 'c:navy', 'sash')}, 'pl:bluegray', 'c:white', 'c:roofblue', ('garden', 'solar'))
    add('fabric', rect(-33, -25, -25, -C), 2, {2: S.fabric}, 'pl:pink', 'c:white', 'c:roofgreen', ('line',))
    add('izakaya', rect(-45, -17, -36, -C), 2, {2: S.izakaya}, 'pl:sand', 'c:brown', 'c:roofblue', ('cond', 'tank'))
    add('closed', rect(-55, -17, -45, -C), 2, {2: S.closed}, 'pl:gray', 'c:gray1', 'c:roofgray', ('line', 'solar'))
    add('boardgame', rect(-63, -17, -55, -C), 3, {2: S.boardgame}, 'pl:lavender', 'c:white', 'c:roofgreen', ('panel',))
    add('sw_apt', rect(-E, -17, -63, -C), 2, {2: outer('lobby', 'pl:mint', 'c:deepgreen', 'sash'), 3: outer('garage', 'pl:mint', 'c:deepgreen', 'sash')}, 'pl:mint', floor='c:roofblue')
    add('sw_w1', rect(-E, -36, -58, -17), 3, {3: outer('garage', 'pl:sand', 'c:brick', 'sash')}, 'pl:sand')
    add('sw_w2', rect(-E, -54, -58, -36), 4, {3: outer('lobby', 'pl:white', 'c:sky', 'balc')}, 'pl:white', want=('tank', 'line'))
    add('sw_c', rect(-E, -E, -58, -54), 2, {3: outer('office', 'pl:lavender', 'c:violet', 'ribbon'), 0: outer('office', 'pl:lavender', 'c:violet', 'ribbon')}, 'pl:lavender', floor='c:roofgreen')
    add('sw_s1', rect(-58, -E, -42, -60), 2, {0: outer('garage', 'pl:cream', 'c:red', 'sash')}, 'pl:cream', floor='c:roofgreen')
    add('sw_s2', rect(-42, -E, -33, -56), 3, {0: outer('lobby', 'pl:bluegray', 'c:navy', 'balc')}, 'pl:bluegray')
    add('sw_i1', rect(-47, -36, -36, -17), 3, {}, 'pl:cream', floor='c:roofgray')
    add('sw_i2', rect(-47, -56, -36, -36), 2, {}, 'pl:gray', floor='c:roofblue')


def outer(kind, wallp, acc, style, **more):
    """外圈临马路的立面。"""
    def fn(W, nf):
        n = max(2, int(round((W - 1) / (3.8 if style in ('balc', 'sash') else 3.2))))
        kw = dict(n=n, m=.5, acs=.35, kinds=('cream', 'sheer', 'blinds', 'pink', 'mint', 'plants', 'office' if kind == 'office' else 'cream'))
        if style == 'balc':
            kw.update(ww=1.9, d=.85, rail=k.rng.choice(['panel', 'bars', 'glass']))
        if style == 'curtain':
            kw['kinds'] = ('office', 'blinds', 'sheer')
        kw.update(more)
        f = dict(lobby=S.lobby, garage=S.garage, office=S.office)[kind]
        if kind == 'lobby':
            return f(W, nf, wallp, k.rng.choice(['st:tilesand', 'st:tile', 'st:brick', 'st:tileblue']), 'c:white', style, acc, **kw)
        return f(W, nf, wallp, 'c:white', style, acc, **kw)
    fn.lod = 1
    return fn


def ledwall(cx, z, w, neon='l:pink'):
    """贴在墙上的小号大屏，和广场那块放同一张画。"""
    h = w / 2
    k.box(cx - w / 2 - .18, -.36, z - .18, cx + w / 2 + .18, 0, z + h + .18, 'c:charcoal', 'flrtd', .03)
    ring4(cx - w / 2 - .05, z - .05, cx + w / 2 + .05, z + h + .05, .05, -.41, -.36, 'c:gray3', outer=.05)
    with k.one(.9):
        k.quad((cx - w / 2, -.38, z), (cx + w / 2, -.38, z), (cx + w / 2, -.38, z + h), (cx - w / 2, -.38, z + h), 'screen')
        k.farcard((cx - w / 2, -.45, z), (cx + w / 2, -.45, z), (cx + w / 2, -.45, z + h), (cx - w / 2, -.45, z + h), 'screen')
    neonrect(cx - w / 2 - .13, z - .13, cx + w / 2 + .13, z + h + .13, -.385, neon, .025)
    for s in (-1, 1):
        k.bar((cx + s * w * .36, -.05, z - .5), (cx + s * w * .36, -.34, z - .18), .07, .07, 'c:steel', 'lrfb')
    k.lamp(cx, -1.0, z + h * .4, '#BFE0FF', 10, 'neon')


def north_e(W, nf):
    """牌坊东侧朝站前的一面：一块大屏盖住二楼靠牌坊的两扇窗。"""
    zt = outer('office', 'pl:sand', 'c:orange', 'sash', acs=0)(W, nf)
    ledwall(W - 4.22, 4.5, 6.0)
    signbox('v_drug', .5 + (W - 1) / 5, 4.8, 1.4, .2, 0, 'c:teal', .05, neon='l:green')
    return zt


def north_w(W, nf):
    """牌坊西侧朝站前的一面：导览图、公告、竖招。"""
    zt = outer('lobby', 'pl:ivory', 'c:brown', 'sash', at=.74, acs=0)(W, nf)
    x = 2.45
    r = signbox('guide_map', x, .92, 2.7, .1, 0, 'c:rose', .05)
    canopy(x - 1.55, x + 1.55, r[3] + .08, .5, 'c:rose', .1, lights=3)
    spot('guide_map', 'look', '商店街导览图', x, -.72)
    for i, key in enumerate(('p_fes', 'p_live', 'p_movie')):
        poster(key, 5.0 + i * .98, 1.12 + .05 * (i % 2), .76)
    k.box(4.5, -.07, 1.0, 7.5, 0, 1.06, 'c:wood', 'flrtd', .01)
    gooseneck(6.0, 2.62, .5, 'c:charcoal', 'c:charcoal')
    signbox('v_ktv', .5 + (W - 1) / 5, 4.8, 1.5, .2, 0, 'c:gold', .05, neon='l:magenta')
    signbox('v_izakaya', .5 + (W - 1) / 5 * 3, 4.9, 1.3, .2, 0, 'c:charcoal', .05, neon='l:red')
    k.lamp(x, -1.0, 2.3, '#FFE9C8', 6, 'street')
    return zt


north_e.lod = north_w.lod = 1


# ---------------------------------------------------------------- 山墙、后墙
def side(b, i):
    """不临街的边：量出邻居多高，只砌露出来的部分；临巷的做成后巷墙。"""
    P, Q = b['poly'][i], b['poly'][(i + 1) % len(b['poly'])]
    L = hypot(Q[0] - P[0], Q[1] - P[1])
    d = ((Q[0] - P[0]) / L, (Q[1] - P[1]) / L)
    o = (d[1], -d[0])
    zt = b['top'] + b['par']
    m = max(2, int(L / .5))
    runs = []
    for j in range(m):
        t = L * (j + .5) / m
        p = (P[0] + d[0] * t + o[0] * .3, P[1] + d[1] * t + o[1] * .3)
        h = max([0.] + [q['top'] + q['par'] for q in BLD if q is not b and inside(p, q['raw'])])
        kind = 'alley' if any(r[0] < p[0] < r[2] and r[1] < p[1] < r[3] for r in ALLEYS) else 'open'
        key = (round(h, 2), kind if h == 0 else 'party')
        if runs and runs[-1][2] == key:
            runs[-1][1] = L * (j + 1) / m
        else:
            runs.append([L * j / m, L * (j + 1) / m, key])
    with k.edge(P, Q):
        for a, c, (h, kind) in runs:
            if h > 0:
                z0 = h - .5
                if z0 < zt - .02:
                    with k.at(a), k.detail(1):
                        party(c - a, z0, zt, b)
            else:
                b.setdefault('open', []).append((i, a, c))
                with k.at(a), k.detail(0 if kind == 'alley' else 2):
                    if kind == 'alley':                   # 乙巷尽头那面墙留给涂鸦和猫窝，不发牌
                        m0 = (a + c) / 2
                        alleywall(c - a, zt, b, hypot(P[0] + d[0] * m0 + 34.5, P[1] + d[1] * m0 + 56) < 1.6)
                    else:
                        backwall(c - a, zt, b)


def party(w, z0, zt, b):
    """高出邻居的山墙：竖管、小窗、层线、空调。"""
    r = k.rng
    hs = []
    f = H1
    while f < b['top'] - 1 and w > 2.4:
        if f + .9 > z0 + .7:
            n = max(1, int(w / 5))
            for i in range(n):
                if r.random() < .6:
                    hs.append((w * (i + .5) / n - .45, f + 1.0, .9, 1.05))
        f += HU
    wall(0, w, z0, zt, b['wall'], hs, rec=.1, cutz=(b['top'],))
    for x, z, ww, h in hs:
        win(x, z, ww, h, r.choice(['sheer', 'blinds', 'cream', 'mint']), 'c:white', .1, 'c:ivory', bar=.05)
        if r.random() < .4 and w > 4:
            ac(x + 1.7, z + .1)
    band(0, w, b['top'] - .08, .14, .06, b['cop'])
    if w > 3 and zt - z0 > 3:
        downpipe(w * r.uniform(.12, .3), z0 + .4, b['top'], 'c:gray1')


def backwall(w, zt, b):
    """院子里的后墙，只从高处看得到：窗贴在墙面上，不挖洞。"""
    n = max(1, int(w / 3.8))
    wall(0, w, 0, zt, b['wall'])
    for j in range(b['nf'] + 1):
        z = 1.0 if j == 0 else H1 + (j - 1) * HU + .95
        for i in range(n):
            x = w * (i + .5) / n - .6
            pane(x, z, x + 1.2, z + 1.25, -.012, k.rng.choice(['sheer', 'blinds', 'cream', 'mint', 'pink']), far=False)
            ring4(x - .06, z - .06, x + 1.26, z + 1.31, .07, -.05, 0, 'c:ivory')
            k.box(x - .1, -.12, z - .1, x + 1.3, 0, z - .05, 'c:ivory', 'ft')
    band(0, w, b['top'] - .08, .14, .06, b['cop'])
    downpipe(.3, 0, b['top'], 'c:gray1')
    for i in range(int(w / 7)):
        ac(w * (i + .5) / max(1, int(w / 7)) + 1.5, H1 + HU * (i % max(1, b['nf'])) + .9, pipe=0)


DECK = ['door', 'acs', 'poster', 'win', 'bar', 'vent', 'pipes', 'graf', 'door', 'win', 'acs', 'shut', 'poster', 'pipes', 'bar', 'win']
DEAL = [0]


def alleywall(w, zt, b, bare=False):
    """后巷的墙。一层按 3 米多一个开间，轮着发牌：后门、铁栏窗、外机组、海报、小酒馆、排风、管线、涂鸦、卷帘。"""
    r = k.rng
    base = r.choice(['st:tilesand', 'st:tile', 'st:ribbeige', 'st:brickdark', 'st:brick', 'st:tileteal'])
    zb = 2.62
    n = max(1, int(round(w / 3.3)))
    bays = []
    for i in range(n):
        q = DECK[DEAL[0] % len(DECK)]
        DEAL[0] += 1
        if w / n < 2.6 and q in ('bar', 'shut', 'poster'):
            q = 'vent'
        bays.append(('bare' if bare else q, w * (i + .5) / n))
    hs = [(c - .55, 1.2, 1.1, 1.0, .1) for q, c in bays if q == 'win']
    hs += [(c - .5, 0, 1.0, 2.2, .22) for q, c in bays if q == 'bar']
    hs += [(c - 1.1, 0, 2.2, 2.3, .14) for q, c in bays if q == 'shut']
    up = [(w * (i + .5) / n - .55, H1 + j * HU + .95, 1.1, 1.15) for j in range(b['nf']) for i in range(n) if r.random() < .78]
    wall(0, w, 0, zb, base, hs, 'c:gray2', cutz=(.4,))
    band(0, w, zb - .02, .1, .05, 'c:gray1')
    wall(0, w, zb + .08, zt, b['wall'], up, rec=.1, cutz=(H1, b['top']))
    for x, z, ww, h in up:
        win(x, z, ww, h, r.choice(['sheer', 'blinds', 'cream', 'mint', 'kitty', 'plants']), 'c:white', .1, 'c:ivory', bar=.05)
        q = r.random()
        if q < .45:
            ac(x + ww + .55 if x + ww + 1.2 < w else x - .55, z - .15, pipe=.9)
        elif q < .62 and x > .3:
            k.box(x - .1, -.5, z - .1, x + ww + .1, 0, z - .05, 'c:steel', 'flrtd')
            railing(x - .1, x + ww + .1, -.48, z - .1, .5, 'bars', 'c:steel', ends=.46, step=.2)
            flowerpot(x + .3, -.28, z - .05, .4)
            flowerpot(x + .8, -.26, z - .05, .34, 'c:white')
    posters = ['p_cat', 'p_live', 'p_plan', 'p_fes', 'p_job', 'p_noise', 'p_moon', 'p_movie']
    for q, c in bays:
        if q == 'win':
            x, z, ww, h = c - .55, 1.2, 1.1, 1.0
            win(x, z, ww, h, r.choice(['blinds', 'sheer', 'cafe', 'cream', 'kitty']), 'c:gray1', .1, 'c:gray1', bar=.05, part=(.05, .1, .95, .9))
            for i in range(6):
                u = x + ww * (i + .5) / 6
                k.box(u - .01, -.05, z, u + .01, -.03, z + h, 'c:steel', 'flr')
            k.box(x - .04, -.06, z + h * .5, x + ww + .04, -.02, z + h * .5 + .03, 'c:steel', 'ftd')
            if r.random() < .6:
                flowerpot(x + .25, -.2, 0, .5, r.choice(['c:terracotta', 'c:sky', 'c:white']))
                flowerpot(x + .8, -.18, 0, .38, r.choice(['c:rose', 'c:charcoal', 'c:mint']))
        elif q == 'door':
            S.service_door(c, r.choice(['d:door_steel', 'd:door_green', 'd:door_red', 'd:door_wood']))
            k.quad((c - .7, -.6, 2.38), (c + .7, -.6, 2.38), (c + .7, 0, 2.54), (c - .7, 0, 2.54), r.choice(['c:teal', 'c:coral', 'c:gray1', 'c:navy']))
            k.quad((c + .7, -.6, 2.36), (c - .7, -.6, 2.36), (c - .7, 0, 2.52), (c + .7, 0, 2.52), 'c:gray2')
            for s in (-.66, .66):
                k.bar((c + s, 0, 2.14), (c + s, -.52, 2.36), .02, .02, 'c:steel', 'lr')
            walllamp(c + .85, 1.95, rng=5)
            meter(c - .95, 1.25)
        elif q == 'acs':
            for x, z in ((c - .52, .12), (c + .5, .12), (c, 1.3)):
                ac(x, z, 0, z > 1, .8 if z > 1 else 0)
            k.box(c - 1.0, -.46, .0, c + 1.0, -.06, .1, 'c:gray2', 'flrt')
            for i in range(3):
                k.tube([(c + .9 + i * .1, -.06, .3 + i * .1), (c + .9 + i * .1, -.06, 2.6)], .03, ['c:ivory', 'c:gray1', 'c:steel'][i], 4)
        elif q == 'poster':
            a = r.sample(posters, 3)
            for i, p in enumerate(a):
                with k.at(c - .8 + i * .78, 0, 1.0 + .06 * (i % 2), 0, 0, r.uniform(-3, 3)):
                    poster(p, 0, 0, .62)
            gooseneck(c, 2.3, .4, 'c:charcoal', 'c:charcoal')
        elif q == 'bar':
            k.quad((c - .5, .22, 0), (c + .5, .22, 0), (c + .5, .22, 2.2), (c - .5, .22, 2.2), 'd:door_wood')
            ring4(c - .56, 0, c + .56, 2.26, .07, -.04, 0, 'c:darkwood', outer=.04)
            noren(r.choice(['n_izakaya', 'n_sushi', 'n_udon']), c - .56, c + .56, 2.2, -.08, 2)
            k.box(c - .75, -.42, 2.34, c + .75, 0, 2.42, 'c:darkwood', 'flrtd')
            for s in (-1, 1):
                lantern(c + s * .84, -.26, 1.98, .15, 'l:red' if s < 0 else 'l:warm', 'c:charcoal', .34, s < 0)
                k.bar((c + s * .84, 0, 2.52), (c + s * .84, -.3, 2.52), .03, .03, 'c:darkwood', 'lrtd')
            plate2(r.choice(['b_sushi', 'b_pan', 'b_waga', 'b_tea']), c + 1.25, 2.05, .4)
            k.lathe(c + 1.1, -.3, [(.16, .42), (.16, .47)], 'c:wood', 9, 't')
            k.lathe(c + 1.1, -.3, [(.12, 0), (.04, .05), (.04, .42)], 'c:charcoal', 6)
        elif q == 'graf':
            wd = 1.9
            h = wd / k.asp('s:graf_tag')
            k.quad((c - wd / 2, -.012, .7), (c + wd / 2, -.012, .7), (c + wd / 2, -.012, .7 + h), (c - wd / 2, -.012, .7 + h), 's:graf_tag')
            k.box(c + 1.05, -.4, 0, c + 1.45, -.04, .74, r.choice(['c:teal', 'c:sky']), 'flrt', .03)
            k.box(c + 1.02, -.43, .74, c + 1.48, -.02, .82, 'c:gray2', 'flrt')
        elif q == 'shut':
            shutter(c - 1.1, c + 1.1, 2.0, .1, 'graf_shutter' if r.random() < .6 else None)
            walllamp(c + 1.35, 2.0, rng=4)
        elif q == 'vent':
            name = f"A_fan_{b['name']}_{int(c * 10)}"
            with k.at(c, -.04, 1.95):
                ring4(-.36, -.36, .36, .36, .05, -.12, .04, 'c:steel', outer=.12)
                k.quad((-.34, .02, -.34), (.34, .02, -.34), (.34, .02, .34), (-.34, .02, .34), 'c:charcoal')
                if len([o for o in k.objs if o.startswith('A_fan')]) < 6:
                    with k.obj(name, 0, -.05, 0), k.at(0, -.05, 0, rx=90):
                        k.cyl(0, 0, -.03, .03, .06, 'c:gray2', 7, cap='tb')
                        for i in range(4):
                            a = tau * i / 4
                            p = [(.04 * cos(a - .6), .04 * sin(a - .6), -.02), (.29 * cos(a - .34), .29 * sin(a - .34), -.02), (.29 * cos(a + .34), .29 * sin(a + .34), .02), (.04 * cos(a + .6), .04 * sin(a + .6), .02)]
                            k.poly(p, 'c:gray1')
                            k.poly([(u, v, w_ - .006) for u, v, w_ in p[::-1]], 'c:gray1')
                    mover(name, 'turn', (0, 1, 0), 360, .8, 'loop')
                else:
                    for i in range(5):
                        k.box(-.3, -.09, -.28 + i * .12, .3, -.04, -.2 + i * .12, 'c:gray1', 'ftd')
            vent(c - .8, .5, .5, .3)
            for i, t in enumerate(r.sample(['c:sky', 'c:gray1', 'c:mint', 'c:coral'], 2)):       # 垃圾桶
                x = c + .1 + i * .52
                k.lathe(x, -.3, [(.19, 0), (.22, .62), None, (.24, .62), (.24, .68), (.06, .75)], t, 9)
        elif q == 'pipes':
            for i in range(3):
                x = c - .2 + i * .14
                k.tube([(x, -.06, .0), (x, -.06, 1.1 + .25 * i), (x + .5, -.06, 1.35 + .25 * i), (x + .5, -.06, 2.6)], .03, ['c:gray1', 'c:steel', 'c:ivory'][i], 4)
            elecbox(c - .85, .9)
            meter(c + 1.0, 1.2)
            meter(c + 1.32, 1.2)
    # 横走的管线
    z = 3.3
    k.rod((.1, -.1, z), (w - .1, -.1, z), .05, 'c:gray1', 5, '01')
    k.rod((.1, -.07, z + .17), (w - .1, -.07, z + .17), .03, 'c:steel', 4, '01')
    for i in range(max(2, int(w / 3))):
        x = lerp(.4, w - .4, i / max(1, int(w / 3) - 1))
        k.box(x - .03, -.17, z - .08, x + .03, 0, z + .24, 'c:steel', 'flrd')
    downpipe(.14, .0, b['top'], 'c:gray1')
    band(0, w, b['top'] - .08, .14, .06, b['cop'])


def gapfill(b, i, W):
    """相邻两栋之间的细缝：两侧收边，深处一块暗板。转角和临巷的一头没有邻居，不做。"""
    h = b['top'] + b['par']
    P, Q = b['poly'][i], b['poly'][(i + 1) % len(b['poly'])]
    d = ((Q[0] - P[0]) / W, (Q[1] - P[1]) / W)
    near = [any(inside((e[0] + s * d[0] * .3 - d[1] * .3, e[1] + s * d[1] * .3 + d[0] * .3), q['raw']) for q in BLD if q is not b) for e, s in ((P, -1), (Q, 1))]
    for x, s in ((0, 0), (W, 1)):
        if not near[s]:
            continue
        p = [(x, .3, 0), (x, 0, 0), (x, 0, h), (x, .3, h)]
        k.quad(*(p if not s else [p[1], p[0], p[3], p[2]]), b['wall'] if not k.reg[b['wall']].strip else 'c:brick')
    if near[1]:
        k.quad((W - .02, .28, 0), (W + .1, .28, 0), (W + .1, .28, h - .8), (W - .02, .28, h - .8), 'c:charcoal')


def glow(b, i):
    """檐口霓虹的颜色：一段街一个颜色，有秩序；拱廊里和自带霓虹的不加。"""
    if b['name'] in ('conbini', 'boutique'):
        return {'conbini': 'l:green', 'boutique': 'l:orange'}[b['name']]
    if b['name'] in ('arcade', 'tower', 'karaoke'):
        return None
    x, y = (sum(p[q] for p in b['raw']) / len(b['raw']) for q in (0, 1))
    return 'l:sakura' if y < -25 else 'l:cyan' if x > 26 else 'l:amber' if x < -25 else None


# ---------------------------------------------------------------- 四个街角的特别立面
def cb_upper(W, nf, n, kinds, **kw):
    return upper(W, H1, nf, 'ribbon', 'pl:white', 'c:white', 'c:gray3', n, 0, 1.5, .95, kinds, .45, accent='c:green', **kw)


def cb_cross(W, nf):
    S.conbini_side(W, kind=1)
    zt = cb_upper(W, nf, 4, ('cram1', 'cram2', 'cram3', 'blinds'))
    nobori('fl_onigiri', 1.2, -1.0, 6)
    prop('bins', W - 1.6, -.42)
    prop('bike_rack', W * .45, -.95)
    plate2('b_24', W - .5, 4.75, .66, col='c:green')
    return zt


def cb_diag(W, nf):
    S.conbini_side(W, True, True)
    zt = cb_upper(W, nf, 5, ('cram1', 'cram2', 'cram3'))
    signbox('cram_main', W / 2, H1 + HU - .62, 6.4, .2, 0, 'c:red', .05)
    spot('conbini_shop', 'shop', '缓存便利店', W / 2, -1.2)
    k.box(1.1, -1.0, 0, 2.5, -.55, .86, 'c:white', 'fblrt', .04)          # 门口冰柜
    k.box(1.15, -.98, .86, 2.45, -.57, .93, {'t': 'c:sky', '*': 'c:sky'}, 'fblrt', .02)
    k.box(1.2, -1.012, .2, 2.4, -1.0, .7, 'c:green', 'flrtd')
    k.solid(1.1, -1.0, 0, 2.5, -.5, .93)
    stand(W / 2 + 2.6, -1.4, (.3, -1), 'phone', 'student')
    stand(W / 2 - 3.1, -1.7, (-.2, -1), 'chat', 'student')
    return zt


def cb_main(W, nf):
    S.conbini_side(W, True, wide=False)
    zt = cb_upper(W, nf, 4, ('cram2', 'cram1', 'blinds', 'cram3'))
    vsign('conbini_pole', .5, 4.25, 2.6, .55, .26, 'c:white')
    vsign('v_cram', W - .5, 5.6, 5.4, .24, .26, 'c:white', 'l:red')
    nobori('fl_onigiri', W - 1.0, -.8, -8)
    return zt


def tower_side(W, nf):
    S.drug(W, nf, False)
    zt = upper(W, H1, nf, 'curtain', 'pl:white', 'c:white', 'c:gray1', 4, kinds=('office', 'blinds', 'sheer'), m=.45, accent='c:sky')
    vsign('v_drug', .5, 5.4, 5.0, .26, .26, 'c:teal', 'l:green')
    return zt


def tower_main(W, nf):
    S.drug(W, nf, True)
    zt = upper(W, H1, nf, 'curtain', 'pl:white', 'c:white', 'c:gray1', 4, kinds=('office', 'blinds', 'sheer', 'office'), m=.45, accent='c:sky')
    nobori('fl_sale', W - .9, -.75, -8)
    stand(W * .5, -1.2, (0, -1), 'work', 'staff')
    return zt


def tower_front(W, nf):
    """斜角：舞台背板、大屏、上部幕墙。"""
    zt = H1 + nf * HU
    c = W / 2
    wall(0, W, 0, zt + .75, 'pl:white', [(1.3, .0, W - 2.6, 5.3, .7), (1.2, 13.1, W - 2.4, zt - 13.5, .12)], 'c:gray1', cutz=(6.2, 12.8))
    k.box(0, -.06, 0, 1.3, 0, .5, 'c:gray3', 'flrt', .015)
    k.box(W - 1.3, -.06, 0, W, 0, .5, 'c:gray3', 'flrt', .015)
    # 背板：渐变竖条
    n = 21
    cols = ['c:violet', 'c:rose', 'c:sakura', 'c:coral', 'c:sakura', 'c:rose', 'c:violet']
    for i in range(n):
        a, b = lerp(1.3, W - 1.3, i / n), lerp(1.3, W - 1.3, (i + 1) / n)
        t = cols[int(i / n * len(cols))]
        k.box(a + .03, .5 + .1 * (i % 2), .45, b - .03, .7, 5.3, t, 'flr')
        k.quad((a, .7, 0), (b, .7, 0), (b, .7, 5.3), (a, .7, 5.3), 'c:plum')
    for i in range(1, 7):
        x = lerp(1.3, W - 1.3, i / 7)
        k.box(x - .025, .44, .5, x + .025, .5, 5.2, ('l:sakura', 'l:white', 'l:cyan')[i % 3], 'flr')
    k.box(1.3, .1, 5.2, W - 1.3, .2, 5.3, 'l:white', 'fd')
    # 樱花大圆徽
    k.plate(ngon(c, 2.75, 1.45, 28), .28, .5, 'c:white', 'c:white', c=.03)
    k.plate(sakurapts(c, 2.75, 1.2), .2, .28, 'l:sakura', 'c:sakura')
    k.plate(ngon(c, 2.75, .2, 10), .17, .2, 'l:yellow')
    # 大屏
    w, h, z = 10.6, 5.3, 7.0
    k.box(c - w / 2 - .28, -.5, z - .28, c + w / 2 + .28, 0, z + h + .28, 'c:charcoal', 'flrtd', .05)
    ring4(c - w / 2 - .06, z - .06, c + w / 2 + .06, z + h + .06, .06, -.56, -.5, 'c:gray3', outer=.06)
    with k.one(.9):
        k.quad((c - w / 2, -.53, z), (c + w / 2, -.53, z), (c + w / 2, -.53, z + h), (c - w / 2, -.53, z + h), 'screen')
        k.farcard((c - w / 2, -.6, z), (c + w / 2, -.6, z), (c + w / 2, -.6, z + h), (c - w / 2, -.6, z + h), 'screen')
    neonrect(c - w / 2 - .2, z - .2, c + w / 2 + .2, z + h + .2, -.53, 'l:cyan', .03)
    for x in (c - 4, c, c + 4):
        k.box(x - .06, -.95, z + h + .3, x + .06, -.0, z + h + .36, 'c:steel', 'flrtd')
        k.box(x - .3, -1.05, z + h + .26, x + .3, -.85, z + h + .42, {'d': 'l:white', '*': 'c:charcoal'}, 'fblrtd')
    # 上部幕墙
    x0, x1, z0, z1 = 1.2, W - 1.2, 13.1, zt - .4
    m = 7
    for j in range(2):
        for i in range(m):
            a, b = lerp(x0, x1, i / m), lerp(x0, x1, (i + 1) / m)
            pane(a + .03, lerp(z0, z1, j / 2) + .03, b - .03, lerp(z0, z1, (j + 1) / 2) - .03, .11, k.rng.choice(['office', 'blinds', 'sheer']))
    for i in range(m + 1):
        x = min(max(lerp(x0, x1, i / m), x0 + .04), x1 - .04)
        k.box(x - .04, -.06, z0, x + .04, .11, z1, 'c:gray1', 'flr')
    for q in (z0, (z0 + z1) / 2 - .05, z1 - .1):
        k.box(x0, -.03, q, x1, .11, q + .1, 'c:gray1', 'ftd')
    band(-.02, W + .02, zt - .08, .2, .2, 'c:white', .02)
    band(-.02, W + .02, 5.9, .16, .12, 'c:white', .02)
    # 舞台
    with k.at(c, -.12):
        pts = [(-4, 0), (4, 0), (4, -2.3)] + [(3.2 + .8 * cos(a), -2.3 - .8 * sin(a)) for a in (pi / 8, pi / 4, pi * 3 / 8, pi / 2)] + [(-3.2 + .8 * cos(a), -2.3 - .8 * sin(a)) for a in (pi / 2, pi * 5 / 8, pi * 3 / 4, pi * 7 / 8)] + [(-4, -2.3)]
        pts = pts[::-1]
        k.prism(pts, 0, .41, 'c:navy', None)
        o = inset(ccw(pts), -.05)
        k.prism(o, .41, .47, 'c:white', 'd:stagetop', 'c:gray1', .015)
        o = ccw(pts)
        for a, b in zip(o, o[1:] + o[:1]):
            if max(a[1], b[1]) > -.05 and min(a[1], b[1]) > -.05:
                continue
            l = hypot(b[0] - a[0], b[1] - a[1])
            with k.at(a[0], a[1], 0, degrees(atan2(b[1] - a[1], b[0] - a[0]))):
                k.box(0, -.03, .3, l, 0, .35, 'l:sakura', 'ftd')
        k.hull(pts, 0, .47)
        for s in (-1, 1):                                 # 两侧台阶
            x0, x1 = sorted((s * 4.05, s * 4.35))
            k.box(x0, -1.9, 0, x1, -.7, .314, 'c:gray1', 'fblrt', .01)
            x0, x1 = sorted((s * 4.35, s * 4.65))
            k.box(x0, -1.9, 0, x1, -.7, .157, 'c:gray1', 'fblrt', .01)
            ramp = [k.to(s * 4.95, -1.9, 0), k.to(s * 4.95, -.7, 0), k.to(s * 4.02, -.7, .47), k.to(s * 4.02, -1.9, .47)]
            k.sol.append(ramp if s > 0 else ramp[::-1])
            for y in (-1.9, -.7):
                a, b_, d_ = (s * 4.95, y, 0), (s * 4.02, y, 0), (s * 4.02, y, .47)
                tri = [k.to(*a), k.to(*b_), k.to(*d_)]
                k.sol.append(tri if (y < -1) == (s < 0) else tri[::-1])
            # 音箱
            k.box(s * 3.35 - .32, -.95, .47, s * 3.35 + .32, -.4, 1.75, 'c:charcoal', 'fblrt', .03)
            for z, r in ((.82, .2), (1.36, .24)):
                with k.at(s * 3.35, -.955, z, rx=90):
                    k.lathe(0, 0, [(r, 0), (r * .9, .015), (r * .35, -.05), (.01, -.02)], 'c:gray3', 14)
            k.solid(s * 3.35 - .32, -.95, .47, s * 3.35 + .32, -.4, 1.75)
            # 桁架柱
            truss((s * 4.35, -2.75, 0), (s * 4.35, -2.75, 4.9))
            k.solid(s * 4.35 - .16, -2.91, 0, s * 4.35 + .16, -2.59, 3)
            k.box(s * 4.35 - .3, -3.05, 0, s * 4.35 + .3, -2.45, .06, 'c:gray3', 'fblrt')
        truss((-4.5, -2.75, 4.75), (4.5, -2.75, 4.75))
        for s in (-1, 1):
            truss((s * 4.35, -2.7, 4.75), (s * 4.35, .1, 4.75))
        signbox('stage_main', 0, 4.55, 4.3, .14, -2.92, 'c:navy', neon='l:pink', back='c:navy')
        for i in range(6):                                # 聚光灯
            x = -3.6 + i * 1.44
            with k.at(x, -2.75, 4.52, 0, 28):
                k.cyl(0, 0, -.32, 0, .1, 'c:charcoal', 9, cap='t')
                k.poly([(.085 * cos(-tau * j / 9), .085 * sin(-tau * j / 9), -.31) for j in range(9)], ('l:warm', 'l:pink', 'l:cyan')[i % 3])
        # 话筒架照唱歌的动作（art/motions 的 Sing，人站在 stage 那个点上）摆：网头离台面 1.35 米、在脸前 22 厘米，手正好握得住
        k.lathe(0, -1.905, [(.13, .47), (.13, .488), (.011, .50), (.011, 1.72)], 'c:gray3', 8)
        k.rod((0, -1.83, 1.808), (0, -1.935, 1.685), .0145, 'c:charcoal', 6)
        k.ball(0, -1.82, 1.82, .027, 'c:steel', 7, 4)
        # 后排中间 x ±1、y -.03 到 -1.43 空着，游戏在这儿放架子鼓；返送音箱和琴让到两边
        k.box(-2.05, -.95, .47, -1.35, -.5, 1.0, 'c:gray3', 'fblrt', .02)
        k.box(1.3, -1.35, 1.28, 2.6, -1.0, 1.38, {'t': 'c:white', '*': 'c:charcoal'}, 'fblrtd', .015)
        for x in (1.45, 2.4):
            k.rod((x, -1.3, .47), (x + .12, -1.05, 1.28), .015, 'c:steel', 4)
            k.rod((x + .12, -1.3, .47), (x, -1.05, 1.28), .015, 'c:steel', 4)
        for i in range(12):
            k.box(1.38 + i * .095, -1.34, 1.38, 1.43 + i * .095, -1.2, 1.395, 'c:charcoal', 'flrt')
        k.solid(1.3, -1.35, .47, 2.6, -.95, 1.4)
        k.solid(-2.05, -.95, .47, -1.35, -.5, 1.0)
        spot('stage', 'talk', '广场舞台', 0, -1.6, .47)
        stand(0, -1.95, (0, -1), 'work', 'student', .47)
        stand(1.95, -.68, (0, -1), 'work', 'student', .47)
        for x, y, w_ in ((-2.2, -5.4, 'student'), (-.8, -5.9, 'student'), (.9, -5.5, 'adult'), (2.3, -6.1, 'child')):
            stand(x, y, (0, 1), 'stand', w_)
    k.lamp(c, -3.2, 4.2, '#FFC8E0', 9, 'neon')
    k.lamp(c, -2.4, 9.5, '#BFE0FF', 12, 'neon')
    k.lamp(c - 4, -2.4, 7.5, '#BFE0FF', 9, 'neon')
    k.lamp(c + 4, -2.4, 7.5, '#BFE0FF', 9, 'neon')
    poster('p_live', .65, 1.2, .8)
    poster('p_fes', W - .65, 1.2, .8)
    return zt


def truss(p, q, w=.26, t='c:silver'):
    """铝合金桁架：四根主管加斜撑。"""
    v = (q[0] - p[0], q[1] - p[1], q[2] - p[2])
    L = math.sqrt(sum(a * a for a in v))
    u = tuple(a / L for a in v)
    a = (1, 0, 0) if abs(u[0]) < .9 else (0, 1, 0)
    s = (u[1] * a[2] - u[2] * a[1], u[2] * a[0] - u[0] * a[2], u[0] * a[1] - u[1] * a[0])
    e = (u[1] * s[2] - u[2] * s[1], u[2] * s[0] - u[0] * s[2], u[0] * s[1] - u[1] * s[0])
    pt = lambda f, i, j: tuple(p[m] + v[m] * f + (s[m] * i + e[m] * j) * w / 2 for m in range(3))
    for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        k.rod(pt(0, i, j), pt(1, i, j), .024, t, 5)
    n = max(2, int(L / .55))
    C4 = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for m in range(n):
        for r in range(4):
            if (m + r) % 2 == 0:
                k.rod(pt(m / n, *C4[r]), pt((m + 1) / n, *C4[(r + 1) % 4]), .011, t, 3)


def sakurapts(cx, cz, r):
    out = []
    for i in range(5):
        a = 90 + 72 * i
        for d, q in ((-36, .34), (-23, .8), (-10, 1.), (0, .87), (10, 1.), (23, .8)):
            t = math.radians(a + d)
            out.append((cx + r * q * cos(t), cz + r * q * sin(t)))
    return out


def bout_bay(i):
    def fn(W, nf):
        S.boutique_bay(W, i, ARC_N, i == ARC_N // 2)
        zt = upper(W, H1, nf, 'ribbon', 'pl:ivory', 'c:white', 'c:white', 1, 0, 1.75, .8, ('pink', 'sheer', 'grand', 'cream'), .18, accent='c:coral', pip=False, bandd=.14)
        j = i - (ARC_N // 2 - 1)
        if 0 <= j < 3:                                    # 弧形招牌分三段
            z0, h = 3.53, .93                             # 抬到圆顶篷上沿之上，字不被挡
            with k.one(.8):
                k.box(-.02, -.3, z0 - .06, W + .02, 0, z0 + h + .06, {'f': 'c:coral', '*': 'c:white', 'e': 'c:white'}, 'ftd' + ('l' if j == 0 else '') + ('r' if j == 2 else ''))
                k.quad((0, -.31, z0), (W, -.31, z0), (W, -.31, z0 + h), (0, -.31, z0 + h), 's:bout_main', (j / 3, 0, (j + 1) / 3, 1))
                k.farcard((0, -.36, z0), (W, -.36, z0), (W, -.36, z0 + h), (0, -.36, z0 + h), 's:bout_main', (j / 3, 0, (j + 1) / 3, 1))
            k.box(-.02, -.33, z0 - .1, W + .02, -.29, z0 - .06, 'l:warm', 'fd')
        else:
            band(-.02, W + .02, 3.72, .16, .14, 'c:coral', .02)
        if i:                                             # 二三楼之间一圈挑出来的布旗，顺着街两头都看得见
            key = 's:ban_spring' if i % 2 else 's:ban_sakura'
            w, z1 = .86, 8.15
            z0 = z1 - w / k.asp(key)
            with k.at(0, 0, 0, -90):
                for z in (z1 + .02, z0 - .02):
                    k.rod((-.02, 0, z), (w + .2, 0, z), .02, 'c:brass', 5, '1')
                k.ball(w + .22, 0, z1 + .02, .045, 'c:brass', 6, 4)
                k.cloth(.14, .14 + w, z0, z1, 0, key, 1, 3, .35, .03)
        if i == ARC_N // 2:
            spot('boutique_shop', 'shop', '换季 WARDROBE', W / 2, -1.3)
        return zt
    return fn


def S_boutique_side(W, nf):
    """时装店两侧的直墙：拱形橱窗。"""
    hs = []
    n = 3
    for i in range(n):
        c = .5 + (W - 1) * (i + .5) / n
        hs.append((c - 1.25, .45, 2.5, 2.45, .2))
    wall(0, W, 0, H1, 'pl:ivory', hs, 'c:ivory')
    k.box(0, -.05, 0, W, 0, .32, 'c:coral', 'flrt', .015)
    sets = [('sh:gcoral', 'sh:gwhite', 'sh:gwood'), ('sh:gsky', 'sh:gcream', None), ('sh:gwhite', 'sh:gyellow', 'sh:gcream'), ('sh:gmint', 'sh:gcoral', None), ('sh:gpink', 'sh:gwhite', None), ('sh:gcream', 'sh:gsky', 'sh:gwood')]
    for i, (x, z, w, h, _) in enumerate(hs):
        S.archopen(x, z, w, h, 'c:ivory', 'c:coral', .2, 12)
        showbox(x - .05, x + w + .05, z, z + h + .02, 1.2, 'sh:bout', 'sh:gcream', y0=.2, reps=1)
        k.quad((x, .14, z), (x + w, .14, z), (x + w, .14, z + h), (x, .14, z + h), 'glass')
        k.box(x - .1, -.12, z - .08, x + w + .1, .1, z, 'c:white', 'flrtd', .015)
        a, b, q = sets[(i * 2) % 6]
        mannequin(x + w * .3, .6, z, a, b, 1.6, -8, 1, q)
        a, b, q = sets[(i * 2 + 1) % 6]
        mannequin(x + w * .7, .72, z, a, b, 1.55, 10, -1, q)
        k.lamp(x + w / 2, -.8, 2.3, '#FFE1C9', 5, 'street')
    band(-.02, W + .02, 3.72, .16, .14, 'c:coral', .02)
    for i in range(n - 1):
        x = .5 + (W - 1) * (i + 1) / n
        planter(x - .3, x + .3, -.3, 0, .36, .46, 'c:white', 'bush', .5, ('fl_pink',))
    return upper(W, H1, nf, 'ribbon', 'pl:ivory', 'c:white', 'c:white', 4, 0, 1.75, .8, ('pink', 'sheer', 'grand', 'cream'), .5, accent='c:coral', bandd=.14)


# ---------------------------------------------------------------- 铺地
def strip(t, x0, y0, x1, y1, along='y', flip=False, step=6.5):
    """带状铺装。along 是花纹的走向。"""
    n = max(1, int(round((y1 - y0 if along == 'y' else x1 - x0) / step)))
    su = (0, -1 if flip else 1, 0) if along == 'y' else (-1 if flip else 1, 0, 0)
    for i in range(n):
        if along == 'y':
            a, b = lerp(y0, y1, i / n), lerp(y0, y1, (i + 1) / n)
            p = [(x0, a, 0), (x1, a, 0), (x1, b, 0), (x0, b, 0)]
        else:
            a, b = lerp(x0, x1, i / n), lerp(x0, x1, (i + 1) / n)
            p = [(a, y0, 0), (b, y0, 0), (b, y1, 0), (a, y1, 0)]
        k.poly(p, t, su=su)


def clip(poly, planes):
    for (a, b, c) in planes:                              # a x + b y <= c
        out = []
        for i in range(len(poly)):
            p, q = poly[i], poly[(i + 1) % len(poly)]
            d, e = a * p[0] + b * p[1] - c, a * q[0] + b * q[1] - c
            if d <= 1e-9:
                out.append(p)
            if (d < -1e-9 and e > 1e-9) or (d > 1e-9 and e < -1e-9):
                f = d / (d - e)
                out.append((lerp(p[0], q[0], f), lerp(p[1], q[1], f)))
        poly = out
        if len(poly) < 3:
            return []
    return poly


def ground():
    ends = ((13.9, 73), (-73, -13.9))
    for y0, y1 in ends:                                   # 主街
        strip('g:center', -.75, y0, .75, y1)
        for s in (-1, 1):
            q = lambda a, b: (min(s * a, s * b), max(s * a, s * b))
            xs = [('g:border', .75, .9375), ('g:field', .9375, 2.0), ('g:tactile' if s > 0 else 'g:field', 2.0, 2.375), ('g:field', 2.375, 3.55), ('g:border', 3.55, 3.7375), ('g:drain', 3.7375, 4.05), ('g:apron', 4.05, A + .06)]
            for t, a, b in xs:
                u, v = q(a, b)
                strip(t, u, y0, v, y1, flip=s < 0)
    for y0, y1 in ((65, 73), (-73, -62)):                 # 两头街口放宽的两条
        for s in (-1, 1):
            u, v = sorted((s * (A + .06), s * 6.46))
            strip('g:apron', u, y0, v, y1, flip=s < 0)
    for x0, x1 in ((14.5, 73), (-73, -14.5)):             # 横街
        strip('g:fieldb', x0, -3.1, x1, 1.6, 'x')
        strip('g:tactile', x0, 1.6, x1, 1.975, 'x')
        strip('g:fieldb', x0, 1.975, x1, 3.1, 'x')
        for s in (-1, 1):
            for t, a, b in (('g:border', 3.1, 3.2875), ('g:drain', 3.2875, 3.6), ('g:apron', 3.6, C + .06)):
                u, v = sorted((s * a, s * b))
                strip(t, x0, u, x1, v, 'x', flip=s > 0)
    # 广场：同心圆铺装，裁到八边形
    planes = [(1, 0, 14.5), (-1, 0, 14.5), (0, 1, 13.9), (0, -1, 13.9)] + [(sx, sy, 18.86) for sx in (-1, 1) for sy in (-1, 1)]
    bands = [('g:apron', 2.38, 2.95), ('g:border', 2.95, 3.35), ('g:ring', 3.35, 4.35), ('g:border', 4.35, 4.54), ('g:center', 4.54, 6.04), ('g:border', 6.04, 6.23), ('g:field', 6.23, 8.23), ('g:border', 8.23, 8.42), ('g:ring', 8.42, 9.42), ('g:border', 9.42, 9.61), ('g:field', 9.61, 16.61)]
    n = 48
    for t, r0, r1 in bands:
        e = k.reg[t]
        rows = max(1, round((r1 - r0) / e.h)) if e.per else 1
        for j in range(rows):
            a, b = lerp(r0, r1, j / rows), lerp(r0, r1, (j + 1) / rows)
            m = max(1, round(tau * (a + b) / 2 / 8))
            off = .5 / n * m if j % 2 else 0
            for i in range(n):
                t0, t1 = tau * i / n, tau * (i + 1) / n
                P = clip([(a * cos(t0), a * sin(t0)), (b * cos(t0), b * sin(t0)), (b * cos(t1), b * sin(t1)), (a * cos(t1), a * sin(t1))], planes)
                if len(P) < 3:
                    continue
                uv = []
                for x, y in P:
                    th = atan2(y, x) % tau
                    if i == n - 1 and th < 1:
                        th += tau
                    r = hypot(x, y)
                    f = min(1, max(0, (r - a * cos(pi / n)) / (b - a * cos(pi / n))))
                    uv.append((th / tau * m + off, lerp(e.v[0], e.v[1], f)))
                k.face([(x, y, 0) for x, y in P], uv, e.mat)
    # 后巷
    for x0, y0, x1, y1, al in ((A, 43.5, 29.06, 46.5, 'x'), (26, C, 29, 43.5, 'y'), (26, 46.5, 29, 58, 'y'), (-36.06, -45, -A, -42, 'x'), (-36, -42, -33, -C, 'y'), (-36, -56, -33, -45, 'y')):
        if al == 'x':
            m = (y0 + y1) / 2
            strip('g:alley', x0, y0 - .05, x1, m, 'x')
            strip('g:alley', x0, m, x1, y1 + .05, 'x', True)
        else:
            m = (x0 + x1) / 2
            strip('g:alley', x0 - .05, y0, m, y1, 'y', True)
            strip('g:alley', m, y0, x1 + .05, y1, 'y')
    # 外圈贴着马路的一条
    for s in (-1, 1):
        u, v = sorted((s * (E - .06), s * 73))
        strip('g:apron', u, C + .06, v, 73, flip=s < 0)
        strip('g:apron', u, -73, v, -C - .06, flip=s < 0)
        for a, b in ((-E + .06, -6.46), (6.46, E - .06)):
            strip('g:apron', a, u, b, v, 'x', flip=s > 0)
    # 井盖
    for x, y in ((1.5, 28.2), (-2.8, 51), (2.8, -22.5), (-1.6, -39), (22, .8), (-29, -1.1), (47, -1.6), (-52, .7), (27.5, 21), (-34.5, -30)):
        r = .34
        k.poly([(x + r * cos(tau * i / 16), y + r * sin(tau * i / 16), .008) for i in range(16)], 'd:manhole')
    # 天井
    for r in ((40, 17, 58, 58), (-58, 17, -38, 58), (-38, 40, -25, 58), (-38, 17, -25, 20), (38, -60, 58, -17), (25, -60, 38, -40), (-58, -60, -47, -17), (-47, -60, -42, -56)):
        k.quad((r[0], r[1], 0), (r[2], r[1], 0), (r[2], r[3], 0), (r[0], r[3], 0), 'c:gray1')


# ---------------------------------------------------------------- 拱廊
def arcade():
    Y = [15 + 5 * i for i in range(11)]
    cx, zs, zc = 4.5, 6.95, 9.05
    s = zc - zs
    R = (cx * cx + s * s) / (2 * s)
    z0 = zc - R
    h = degrees(math.asin(cx / R))
    arc = lambda r, n: arcpts(0, z0, R + r, 90 - h, 90 + h, n)
    iv, pk = 'c:ivory', 'c:sakura'
    # 柱子避开巷口
    cols = [(sx, y) for y in (15, 25, 35, 55, 65) for sx in (-1, 1)] + [(-1, 45), (1, 43.25), (1, 46.75)]
    for sx, y in cols:
        x = sx * 4.35
        k.lathe(x, y, [(.2, 0), (.2, .1), (.15, .16), (.15, .62), None, (.12, .64), (.1, .72)], 'c:rose', 10)
        k.lathe(x, y, [(.09, .7), (.085, 6.5)], iv, 10)
        k.lathe(x, y, [(.09, 6.2), (.15, 6.42), (.15, 6.66)], iv, 10)
        k.lathe(x, y, [(.115, 2.75), (.115, 2.9)], 'c:rose', 10, 't')
        k.solid(x - .13, y - .13, 0, x + .13, y + .13, 6.6)
        for d in (-1, 1):                                 # 弧形斜撑
            if (y == 15 and d < 0) or (y == 65 and d > 0):
                continue
            k.tube([(x, y + d * (.06 + .9 * sin(a)), 5.75 + .9 * (1 - cos(a))) for a in (0, .4, .8, 1.2, 1.5)], .035, iv, 5)
        # 吊篮和抱柱灯
        k.tube([(x, y, 3.55), (x - sx * .3, y, 3.7), (x - sx * .5, y, 3.6)], .014, 'c:charcoal', 4)
        hangbasket(x - sx * .5, y, 3.58, .5)
        k.lathe(x, y, [(.13, 4.3), (.17, 4.36), (.17, 4.74), (.13, 4.8)], 'l:warm', 10)
        k.lathe(x, y, [(.19, 4.8), (.1, 4.9)], 'c:rose', 10)
        k.lathe(x, y, [(.12, 4.22), (.19, 4.3)], 'c:rose', 10)
        k.lamp(x - sx * .45, y, 4.5, '#FFE0B0', 7, 'street')
    for sx in (-1, 1):                                    # 纵梁和灯带
        x = sx * 4.35
        for a, b in zip(Y, Y[1:]):
            k.box(x - .1, a, 6.66, x + .1, b, 6.98, iv, 'lrtd')
            k.box(x - sx * .1 - .03, a + .05, 6.7, x - sx * .1 + .03, b - .05, 6.78, 'l:warm', 'lrtd')
            k.box(x - .13, a, 6.98, x + .13, b, 7.03, 'c:rose', 'lrtd')
        for y, sg in ((15, -1), (65, 1)):
            k.box(x - .13, min(y, y + sg * .05), 6.62, x + .13, max(y, y + sg * .05), 7.03, 'c:rose', 'fblrtd')
    ban = ['ban_sakura', 'ban_street', 'ban_spring', 'ban_wel']
    for i, y in enumerate(Y):
        n = 12
        o, q = arc(.07, n), arc(-.07, n)                  # 拱肋
        for j in range(n):
            for yy, f in ((y - .07, 1), (y + .07, 0)):
                p = [(q[j][0], yy, q[j][1]), (o[j][0], yy, o[j][1]), (o[j + 1][0], yy, o[j + 1][1]), (q[j + 1][0], yy, q[j + 1][1])]
                k.quad(*(p if f else p[::-1]), iv)
            k.quad((q[j + 1][0], y - .07, q[j + 1][1]), (q[j + 1][0], y + .07, q[j + 1][1]), (q[j][0], y + .07, q[j][1]), (q[j][0], y - .07, q[j][1]), 'l:white' if 0 < j < n - 1 else iv)
            k.quad((o[j][0], y - .07, o[j][1]), (o[j][0], y + .07, o[j][1]), (o[j + 1][0], y + .07, o[j + 1][1]), (o[j + 1][0], y - .07, o[j + 1][1]), iv)
        k.rod((-4.35, y, 7.0), (4.35, y, 7.0), .032, iv, 6)
        for x in (-2.3, 2.3):
            zt = z0 + math.sqrt(R * R - x * x)
            k.rod((x, y, 7.0), (x, y, zt - .05), .014, iv, 4)
        k.rod((0, y, 7.0), (0, y, 7.25), .014, iv, 4)
        k.rod((0, y, 8.15), (0, y, zc - .05), .014, iv, 4)
        if 0 < i < 10:
            with k.at(0, y, 0):
                k.plate(sakurapts(0, 7.72, .5), -.05, .05, 'l:sakura', 'c:rose', 'l:sakura')
                k.plate(ngon(0, 7.72, .1, 8), -.07, -.05, 'l:yellow', 'l:yellow')
                with k.at(0, 0, 0, 180):
                    k.plate(ngon(0, 7.72, .1, 8), -.07, -.05, 'l:yellow', 'l:yellow')
                for x, key in ((-2.3, ban[i % 4]), (2.3, ban[(i + 2) % 4])):
                    w = .82
                    hh = w / k.asp('s:' + key)
                    k.rod((x - w / 2 - .05, 0, 6.72), (x + w / 2 + .05, 0, 6.72), .016, 'c:wood', 5, '01')
                    for sx in (-1, 1):
                        k.rod((x + sx * w * .4, 0, 6.72), (x + sx * w * .4, 0, 6.98), .006, 'c:charcoal', 3)
                    with k.one():
                        k.cloth(x - w / 2, x + w / 2, 6.7 - hh, 6.7, -.006, 's:' + key, 1, 3, .55, .03)
            k.lamp(0, y, 7.4, '#FFD6E6', 8, 'street')
    n = 12
    out, inn = arc(.12, n), arc(.09, n)
    for a, b in zip(Y, Y[1:]):                            # 半透明顶
        for j in range(n):
            u, v = R * math.radians(2 * h) * j / n, R * math.radians(2 * h) * (j + 1) / n
            e = k.reg['roofpane']
            uv = ((u / 2, a / 2), (u / 2, b / 2), (v / 2, b / 2), (v / 2, a / 2))
            k.face([(out[j][0], a + .07, out[j][1]), (out[j][0], b - .07, out[j][1]), (out[j + 1][0], b - .07, out[j + 1][1]), (out[j + 1][0], a + .07, out[j + 1][1])], uv, e.mat)
            k.face([(inn[j + 1][0], a + .07, inn[j + 1][1]), (inn[j + 1][0], b - .07, inn[j + 1][1]), (inn[j][0], b - .07, inn[j][1]), (inn[j][0], a + .07, inn[j][1])], (uv[3], uv[2], uv[1], uv[0]), e.mat)
    for j in (2, 4, 8, 10):                               # 檩条
        x, z = arc(.0, n)[j]
        for a, b in zip(Y, Y[1:]):
            k.box(x - .03, a + .07, z - .03, x + .03, b - .07, z + .06, iv, 'lrd')
    # 屋脊透气楼
    for a, b in zip(Y, Y[1:]):
        for sx in (-1, 1):
            u, v = sorted((sx * .62, sx * .56))
            k.box(u, a, zc + .02, v, b, zc + .38, 'c:gray1', 'lrd')
        k.box(-.75, a, zc + .38, .75, b, zc + .44, 'c:rose', 'lrtd')
    for y, f in ((15, 0), (65, 1)):
        k.box(-.75, y - .02 if f else y - .04, zc + .1, .75, y + .04 if f else y + .02, zc + .44, 'c:rose', 'fblrtd')
    # 两端的门脸
    for y, rz in ((14.86, 0), (65.14, 180)):
        with k.at(0, y, 0, rz):
            lune = arc(.12, 18) + [(-4.5, 6.72), (4.5, 6.72)]
            k.plate(lune, -.1, .06, 'c:rose', 'c:rose', 'c:rose', c=.02)
            k.tube([(x, -.13, z) for x, z in arc(.02, 20)], .03, 'l:sakura', 5)
            k.tube([(x, -.13, z) for x, z in arc(-.16, 20)], .022, 'l:white', 5)
            signbox('arcade_portal', 0, 7.02, 5.5, .14, -.1, 'c:white', .04, neon='l:cyan')
            for sx in (-1, 1):
                k.plate(sakurapts(sx * 3.25, 7.32, .34), -.16, -.1, 'l:sakura', 'c:white')
                k.plate(ngon(sx * 3.25, 7.32, .07, 8), -.18, -.16, 'l:yellow')
            k.box(-4.55, -.14, 6.62, 4.55, -.1, 6.7, 'l:warm', 'ftd')
            k.lamp(0, -1.2, 6.6, '#FFD0E2', 9, 'neon')
            k.farcard((-4.5, -.2, 6.7), (4.5, -.2, 6.7), (4.5, -.2, 8.9), (-4.5, -.2, 8.9), 'c:rose')
    # 拱廊里的大钟（朝广场一面在柱间挂着）
    with k.at(0, 40, 0):
        for rz in (0, 180):
            with k.at(0, 0, 0, rz):
                S.bigclock(f'arcade{rz // 180}', 0, -.16, 5.95, .5)
        k.lathe(0, 0, [(.02, 6.4), (.02, 6.98)], 'c:brass', 6)
        with k.at(0, 0, 5.95, rx=90):
            k.lathe(0, 0, [(.53, -.13), (.53, .13)], 'c:brass', 24)


# ---------------------------------------------------------------- 牌坊和三个口子
def gate():
    with k.at(0, 69, 0, 180):                             # 正面朝北
        rd, gd = 'c:rose', 'c:gold'
        for s in (-1, 1):
            x = s * 5.35
            k.box(x - .58, -.58, 0, x + .58, .58, .16, 'c:gray2', 'fblrt', .03)
            k.box(x - .5, -.5, .16, x + .5, .5, 1.05, 'st:stone', 'fblr')
            k.box(x - .55, -.55, 1.05, x + .55, .55, 1.17, 'c:ivory', 'fblrt', .03)
            k.box(x - .39, -.39, 1.17, x + .39, .39, 6.1, 'c:white', 'fblr', .05)
            k.box(x - .44, -.44, 1.5, x + .44, .44, 1.62, gd, 'fblrtd', .02)
            k.box(x - .44, -.44, 5.35, x + .44, .44, 5.47, gd, 'fblrtd', .02)
            k.solid(x - .58, -.58, 0, x + .58, .58, 6)
            for rz, key in ((0, 'gate_left' if s > 0 else 'gate_right'), (180, 'gate_right' if s > 0 else 'gate_left')):
                with k.at(x, 0, 0, rz):
                    signbox(key, 0, 2.0, .84, .1, -.39, rd, .04)
            for y in (-.42, .42):                         # 柱角霓虹
                for q in (-.42, .42):
                    k.box(x + q - .018, y - .018, 1.65, x + q + .018, y + .018, 5.32, 'l:sakura', 'fblr')
            prop('planter', x - s * .1, -1.2)
        # 上下横梁
        for z, w, h_, d in ((6.1, 12.4, .34, .9), (8.25, 13.0, .3, 1.0)):
            k.box(-w / 2, -d / 2, z, w / 2, d / 2, z + h_, rd, 'fblrtd', .04)
            for s in (-1, 1):
                u, v = sorted((s * (w / 2), s * (w / 2 + .1)))
                k.box(u, -d / 2 - .04, z - .05, v, d / 2 + .04, z + h_ + .05, gd, 'fblrtd', .02)
        r = signbox('gate_main', 0, 6.52, 9.9, .22, -.16, gd, .06, neon='l:pink')
        with k.at(0, 0, 0, 180):
            signbox('gate_back', 0, 6.52, 9.4, .22, -.16, gd, .06, neon='l:cyan')
        for s in (-1, 1):
            k.box(s * 5.35 - .2, -.3, 6.44, s * 5.35 + .2, .3, 8.25, 'c:white', 'fblr', .03)
            for y in (-.31, .31):
                with k.at(s * 5.35, y, 0, 0 if y < 0 else 180):
                    k.plate(sakurapts(0, 7.36, .34), -.06, 0, 'l:sakura', rd)
        # 翘角瓦顶
        prof = [(-7.4, 9.35), (-6.3, 8.98), (-4.5, 8.74), (-2.2, 8.62), (0, 8.6), (2.2, 8.62), (4.5, 8.74), (6.3, 8.98), (7.4, 9.35)]
        for (x0, za), (x1, zb) in zip(prof, prof[1:]):
            for s in (-1, 1):
                p = [(x0, s * 1.05, za - .02), (x1, s * 1.05, zb - .02), (x1, 0, zb + .5), (x0, 0, za + .5)]
                k.quad(*(p if s < 0 else [p[1], p[0], p[3], p[2]]), 'd:rooftile')
                e_ = [(x0, s * 1.05, za - .14), (x1, s * 1.05, zb - .14), (x1, s * 1.05, zb - .02), (x0, s * 1.05, za - .02)]
                k.quad(*(e_ if s < 0 else [e_[1], e_[0], e_[3], e_[2]]), gd)
                u = [(x0, 0, za - .14), (x1, 0, zb - .14), (x1, s * 1.05, zb - .14), (x0, s * 1.05, za - .14)]
                k.quad(*(u[::-1] if s > 0 else u), rd)
            k.bar((x0, 0, za + .54), (x1, 0, zb + .54), .2, .18, 'c:roofblue', 'fbtd')
        for s in (-1, 1):
            x, z = s * 7.4, 9.35
            p = [(x, -1.05, z - .14), (x, 1.05, z - .14), (x, 1.05, z - .02), (x, 0, z + .5), (x, -1.05, z - .02)]
            k.poly(p if s > 0 else p[::-1], gd)
            k.ball(x, 0, z + .66, .16, gd, 8, 5)
        # 正中的圆徽
        for rz in (0, 180):
            with k.at(0, 0, 0, rz):
                k.plate(ngon(0, 9.95, .92, 26), -.12, 0, 'c:white', gd, c=.03)
                k.tube([(.9 * cos(tau * i / 24), -.13, 9.95 + .9 * sin(tau * i / 24)) for i in range(24)], .05, 'l:warm', 5, closed=True)
                k.plate(sakurapts(0, 9.95, .74), -.2, -.12, 'l:sakura', rd)
                k.plate(ngon(0, 9.95, .13, 10), -.23, -.2, 'l:yellow')
        for i in range(7):                                # 灯笼一排
            x = -4.2 + 1.4 * i
            lantern(x, 0, 5.55, .24, 'l:red' if i % 2 == 0 else 'l:warm', 'c:gold', .26, i % 2 == 1)
        k.lamp(0, -2, 7.2, '#FFC0D8', 11, 'neon')
        k.lamp(0, 2, 7.2, '#BFE8FF', 9, 'neon')
        spot('gate_photo', 'photo', '商店街牌坊', 0, -2.6, face=(0, 1))


def openings():
    # 南口：海风口
    with k.at(0, -68.2, 0, 180):
        for s in (-1, 1):
            k.lathe(s * 5.5, 0, [(.42, 0), (.42, .5), (.3, .56)], 'c:blue', 14, 't')
            k.lathe(s * 5.5, 0, [(.17, .56), (.14, 4.4)], 'c:white', 12)
            k.solid(s * 5.5 - .4, -.4, 0, s * 5.5 + .4, .4, 4)
        P = [(5.5, 4.4), (5.2, 5.4), (4.2, 6.15), (2.4, 6.6), (0, 6.75), (-2.4, 6.6), (-4.2, 6.15), (-5.2, 5.4), (-5.5, 4.4)]
        k.tube([(x, 0, z) for x, z in P], .15, 'c:white', 10)
        k.tube([(x * .93, 0, z - .42) for x, z in P[1:-1]], .09, 'c:sky', 8)
        k.tube([(x * .99, -.17, z + .02) for x, z in P], .025, 'l:cyan', 4)
        k.tube([(x * .99, .17, z + .02) for x, z in P], .025, 'l:cyan', 4)
        for rz in (0, 180):
            with k.at(0, 0, 0, rz):
                signbox('south_gate', 0, 4.95, 4.7, .16, -.02, 'c:white', neon='l:blue')
        for x in (-1.9, 1.9):
            k.rod((x, 0, 5.9), (x, 0, 6.55), .02, 'c:steel', 5)
        for i, x in enumerate((-3.7, 3.7)):               # 小鱼
            fish(x, 0, 5.45, .5, ('c:coral', 'c:yellow')[i])
        k.lamp(0, -1.4, 5.2, '#BFE8FF', 8, 'neon')
        k.lamp(0, 1.4, 5.2, '#BFE8FF', 8, 'neon')
    spot('sea_view', 'look', '海风口看海', 2.2, -71.6, face=(0, -1))
    # 东西两口
    for sx, key, t, nl in ((1, 'east_gate', 'c:sky', 'l:cyan'), (-1, 'west_gate', 'c:coral', 'l:orange')):
        with k.at(sx * 69.6, 0, 0, 90 * sx):              # 外面朝路
            for s in (-1, 1):
                x = s * 3.75
                k.box(x - .3, -.3, 0, x + .3, .3, .6, 'st:stone', 'fblr')
                k.box(x - .34, -.34, .6, x + .34, .34, .7, 'c:ivory', 'fblrt', .02)
                k.box(x - .16, -.16, .7, x + .16, .16, 5.2, 'c:white', 'fblr', .03)
                k.box(x - .2, -.2, 4.2, x + .2, .2, 4.32, t, 'fblrtd', .015)
                k.solid(x - .3, -.3, 0, x + .3, .3, 5)
                for y in (-.17, .17):
                    k.box(x - .02, y - .012, .8, x + .02, y + .012, 4.15, nl, 'fblr')
            k.box(-4.3, -.2, 5.2, 4.3, .2, 5.42, t, 'fblrtd', .04)
            k.box(-3.6, -.12, 4.36, 3.6, .12, 4.5, 'c:white', 'fblrtd', .03)
            for i in range(9):
                x = -3.2 + i * .8
                k.box(x - .02, -.02, 4.5, x + .02, .02, 5.2, 'c:white', 'fblr')
            for rz in (0, 180):
                with k.at(0, 0, 0, rz):
                    signbox(key, 0, 5.5, 4.6, .16, -.02, 'c:white', neon=nl)
            for s in (-1, 1):
                k.plate(sakurapts(s * 3.0, 6.0, .4), -.08, .08, 'l:sakura', 'c:rose', 'l:sakura')
                k.rod((s * 3.0, 0, 5.4), (s * 3.0, 0, 5.7), .02, 'c:steel', 5)
            k.lamp(0, -1.3, 5.2, '#D8F0FF' if sx > 0 else '#FFD2A8', 8, 'neon')
            k.lamp(0, 1.3, 5.2, '#D8F0FF' if sx > 0 else '#FFD2A8', 8, 'neon')
            for s in (-1, 1):
                prop('bollard', s * 3.4, -2.2)


def fish(x, y, z, s, t):
    with k.at(x, y, z, sc=s):
        k.ball(0, 0, 0, .55, t, 12, 7, .62, sy=.42)
        k.plate([(.42, 0), (.95, .38), (.82, 0), (.95, -.38)], -.05, .05, t, t, t)
        k.plate([(-.05, .28), (.28, .28), (.2, .55)], -.04, .04, t, t, t)
        for q in (-1, 1):
            k.ball(-.34, q * .19, .08, .07, 'c:white', 6, 4)
            k.ball(-.37, q * .235, .08, .035, 'c:charcoal', 5, 3)


# ---------------------------------------------------------------- 广场
def plaza():
    n = 32
    ang = [tau * i / n for i in range(n)]
    ring = lambda r, z: [(r * cos(a), r * sin(a), z) for a in ang]
    # 花坛外壁、压顶、环形木凳
    k.rings([ring(2.42, 0), ring(2.36, .62)], 'c:ivory')
    k.rings([ring(2.46, .62), ring(2.46, .7)], 'c:white')
    for a, b in (((2.46, .7), (2.1, .7)), ((2.42, .62), (2.46, .62))):
        P, Q = ring(*a), ring(*b)
        for i in range(n):
            j = (i + 1) % n
            k.quad(P[i], P[j], Q[j], Q[i], 'c:white')
    k.rings([ring(2.1, .7), ring(2.1, .56)], 'c:ivory')
    k.poly(ring(2.1, .58), 'c:soil')
    for i in range(n):                                    # 木条坐面
        if i % 8 == 7:
            continue
        a0, a1 = tau * (i + .06) / n, tau * (i + .94) / n
        for r0, r1 in ((2.56, 2.76), (2.79, 2.99), (3.02, 3.2)):
            p = [(r0 * cos(a0), r0 * sin(a0)), (r1 * cos(a0), r1 * sin(a0)), (r1 * cos(a1), r1 * sin(a1)), (r0 * cos(a1), r0 * sin(a1))]
            k.prism(p, .4, .45, 'c:wood', 'c:wood', 'c:brown')
    for i in range(16):
        if i % 4 == 3:
            continue
        a = tau * (i + .25) / 16
        with k.at(2.88 * cos(a), 2.88 * sin(a), 0, degrees(a)):
            k.box(-.3, -.05, 0, .3, .05, .4, 'c:gray3', 'fblr', .01)
    for i in range(4):                                    # 缺口处放灯柱小花箱
        a = tau * (i * 8 + 7.5) / n
        with k.at(2.85 * cos(a), 2.85 * sin(a), 0, degrees(a)):
            k.lathe(0, 0, [(.2, 0), (.24, .4), None, (.27, .4), (.27, .47), (.2, .47)], 'c:rose', 10)
            k.poly([(.21 * cos(tau * q / 10), .21 * sin(tau * q / 10), .44) for q in range(10)], 'c:soil')
            bush(0, 0, .42, .6, .5, kind=('fl_pink', 'fl_white', 'fl_yellow', 'fl_violet')[i])
    k.rings([ring(2.5, .02), ring(2.5, .07)], 'l:warm')
    # 花：一圈一圈
    ks = ['fl_pink', 'fl_white', 'fl_violet', 'fl_yellow', 'fl_red']
    for r, m, off, hh in ((1.82, 22, 0, .46), (1.42, 17, .4, .56), (1.02, 11, .1, .62)):
        for i in range(m):
            a = tau * (i + off) / m
            w = tau * r / m * .72
            x, y = r * cos(a), r * sin(a)
            dx, dy = -sin(a) * w, cos(a) * w
            k.card((x - dx, y - dy, .55), (x + dx, y + dy, .55), (x + dx, y + dy, .55 + hh), (x - dx, y - dy, .55 + hh), 'lf:' + ks[(i * 2 + int(r * 10)) % 5 if r < 1.8 else i % 2], (0, 0, .5, .5))
    for i in range(6):
        bush(.55 * cos(i * 1.05), .55 * sin(i * 1.05), .55, .7, .42)
    prop('sakura_young', 0, 0, .58)                       # 矮一点，隔着花坛也看得到大屏
    k.hull([(3.2 * cos(a), 3.2 * sin(a)) for a in ang[::2]], 0, .45)
    k.hull([(2.46 * cos(a), 2.46 * sin(a)) for a in ang[::2]], .45, .8)
    for i, a in enumerate((20, 110, 200, 290, 65, 245)):
        t = math.radians(a)
        if i < 4:
            spot(f'ring_bench_{i + 1}', 'sit', '樱花树下的圆凳', 2.88 * cos(t), 2.88 * sin(t), .45, (cos(t), sin(t)))
        else:
            stand(2.9 * cos(t), 2.9 * sin(t), (cos(t), sin(t)), 'sit', 'any', .45)
    # 边角：信息牌、路标、长椅、咖啡座
    prop('notice_board', -16.4, 3.75, face=(0, -1))
    spot('plaza_board', 'board', '广场布告栏', -16.4, 2.5, face=(0, 1))
    prop('phone_booth', 15.0, 3.7)                        # 贴着像素乐园南墙，不挡扭蛋机
    spot('phone_booth', 'phone', '电话亭', 15.0, 2.4, face=(0, 1))
    prop('lamp_retro', 5.2, 10.4, face=(-1, -1))
    prop('lamp_retro', -10.6, 3.6, face=(1, -1))
    prop('lamp_retro', 10.6, -3.6, face=(-1, 1))
    prop('lamp_retro', -3.6, -10.8, face=(1, 1))
    prop('cafe_set', 6.6, -8.9)
    prop('cafe_set', 9.2, -6.6)
    prop('vending_a', 13.9, -5.05, face=(-.7, .7))
    prop('vending_b', 13.05, -5.9, face=(-.7, .7))
    spot('plaza_wifi', 'wifi', '广场信标', 7.4, 1.2, face=(-1, 0))
    prop('mailbox', -4.35, 12.4, face=(1, 0))
    signpost(-4.25, -13.1)
    stand(6.0, -5.4, (-1, .3), 'chat', 'student')
    stand(5.2, -5.0, (1, -.3), 'chat', 'student')
    stand(-6.2, -3.6, (1, .8), 'phone', 'adult')
    stand(-1.0, 8.4, (-.7, 1), 'stand', 'student')
    stand(-5.4, .9, (1, 0), 'stand', 'elder')
    # 广场上空的灯串：四角拉到中间的树上方
    for p, q in (((5.2, 14.2, 7.2), (14.8, -4.6, 6.6)), ((-5.2, 14.2, 7.2), (-14.8, -4.6, 6.6)), ((5.2, -14.2, 6.6), (-14.6, 4.6, 7.0)), ((-5.2, -14.2, 6.6), (14.6, 4.6, 7.0))):
        festoon(p, q, 16, .8, ('l:warm', 'l:sakura', 'l:warm', 'l:ice'), ('c:sakura', 'c:sky', 'c:white', 'c:mint'))


def signpost(x, y):
    """路标：立柱上四块方向牌。"""
    with k.at(x, y):
        k.lathe(0, 0, [(.18, 0), (.18, .1), (.06, .16)], 'c:charcoal', 10)
        k.rod((0, 0, .1), (0, 0, 2.95), .045, 'c:charcoal', 8)
        k.ball(0, 0, 3.0, .08, 'c:brass', 8, 5)
        for i, (rz, t) in enumerate(((90, 'c:sakura'), (0, 'c:sky'), (-90, 'c:teal'), (180, 'c:coral'))):
            with k.at(0, 0, 2.7 - i * .24, rz):
                k.plate([(.06, -.09), (.78, -.09), (.9, 0), (.78, .09), (.06, .09)], -.02, .02, t, 'c:white', t)
                k.box(.14, -.026, -.02, .62, -.02, .02, 'c:white', 'f')
                k.box(.14, .02, -.02, .62, .026, .02, 'c:white', 'b')
        k.solid(-.12, -.12, 0, .12, .12, 2.9)


# 主街南段的绿岛：(y, 长, 有没有树)。都压在两家店的交界上，不挡招牌
ISLES = [(-25, 3.6, False), (-34.5, 4.4, True), (-53.5, 4.4, True), (-62.6, 3.6, False)]
# 横街的树箱，同样放在交界处
BOXES = [(24.8, .9), (46.0, -.9), (57.0, .9), (-25.0, -.9), (-44.5, .9), (-62.5, -.9)]


def island(y, L=4.4, w=1.3, tree=True, flowers=('fl_pink', 'fl_white', 'fl_yellow')):
    """主街南段中间的绿岛：石圈、花、两侧长凳。"""
    with k.at(0, y):
        o = rrect(-w / 2, -L / 2, w / 2, L / 2, .4, 4)
        k.prism(o, 0, .46, 'c:ivory', None)
        k.prism(inset(ccw(o), -.03), .46, .53, 'c:white', 'c:white', 'c:white', .015, holes=[inset(ccw(o), .16)])
        k.prism(inset(ccw(o), .16), .3, .47, None, 'c:soil')
        m = int(L / .55)
        for i in range(m):
            yy = lerp(-L / 2 + .4, L / 2 - .4, i / (m - 1))
            for s in (-1, 1):
                x = s * w * .2
                k.card((x, yy - .3, .44), (x, yy + .3, .44), (x + .04 * s, yy + .3, .92), (x + .04 * s, yy - .3, .92), 'lf:' + (flowers[i % len(flowers)] if (i + s) % 3 else 'bush'), (0, 0, .5, .5))
            k.card((-w * .34, yy, .44), (w * .34, yy, .44), (w * .34, yy, .86), (-w * .34, yy, .86), 'lf:bush', (0, 0, .4, .4))
        k.hull(o, 0, .53)
        for s in (-1, 1):                                 # 石圈脚下一道暖光
            x, a = s * (w / 2 + .012), s * (L / 2 - .42)
            k.quad((x, -a, .05), (x, a, .05), (x, a, .1), (x, -a, .1), 'l:warm')
        for s in (-1, 1):                                 # 贴着石圈的木坐面
            u, v = sorted((s * (w / 2 + .04), s * (w / 2 + .44)))
            for j in range(3):
                a, b = lerp(u, v, j / 3) + .01, lerp(u, v, (j + 1) / 3) - .01
                k.box(a, -.85, .4, b, .85, .45, 'c:wood', 'fblrtd')
            for yy in (-.65, .6):
                k.box(u, yy, 0, v, yy + .06, .4, 'c:gray3', 'fblr')
            k.solid(u, -.85, 0, v, .85, .45)
        if tree:
            prop('sakura_young', 0, 0, .47)


def street():
    """街上的零散东西。"""
    for i, (y, L, tree) in enumerate(ISLES):
        island(y, L, 1.3, tree, (('fl_yellow', 'fl_white', 'fl_pink'), ('fl_pink', 'fl_white', 'fl_yellow'), ('fl_white', 'fl_red', 'fl_yellow'), ('fl_violet', 'fl_white', 'fl_red'))[i])
    spot('south_bench_1', 'sit', '主街长凳', .89, -34.5, .45, (1, 0))
    spot('south_bench_2', 'sit', '主街长凳', -.89, -53.5, .45, (-1, 0))
    stand(-.89, -34.2, (-1, 0), 'sit', 'student', .45)
    stand(.89, -53.9, (1, 0), 'sit', 'elder', .45)
    stand(.89, -25.2, (1, 0), 'sit', 'student', .45)
    for y, sx in ((-19, 1), (-27.5, -1), (-37.5, 1), (-44.0, 1), (-55, -1), (-64.5, 1), (-64.5, -1)):
        prop('lamp_retro', sx * 3.75, y, face=(-sx, 0))
    # 主街南段的灯串
    for y in (-18.5, -24.5, -36.4, -43.6, -53.8, -61.4):
        festoon((-4.95, y, 6.1), (4.95, y - .9, 6.3), 9, .75, ('l:warm', 'l:sakura', 'l:ice'), ('c:sakura', 'c:white', 'c:sky'))
        k.lamp(0, y - .4, 5.2, '#FFD9A8', 9, 'street')
    # 横街的灯串和路灯
    for i, x in enumerate((19.5, 27.6, 37.9, 47.8, 57.8, 66)):
        for sx in (-1, 1):
            festoon((sx * x, -4.35, 6.0), (sx * (x + 1), 4.35, 6.0), 8, .7, ('l:warm', 'l:ice', 'l:sakura'), ('c:mint', 'c:white', 'c:sakura') if sx > 0 else ('c:yellow', 'c:coral', 'c:white'))
            k.lamp(sx * (x + .5), 0, 5.0, '#FFD9A8', 9, 'street')
            prop('lamp_retro', sx * (x + 3.6), 3.35 if i % 2 else -3.35, face=(0, -1 if i % 2 else 1))
    # 树箱、长椅
    for x, y in BOXES:
        with k.at(x, y):
            k.box(-.7, -.7, 0, .7, .7, .5, 'c:ivory', 'fblr', .04)
            ringbox(-.75, -.75, .75, .75, .46, .56, .14, 'c:white')
            k.quad((-.62, -.62, .48), (.62, -.62, .48), (.62, .62, .48), (-.62, .62, .48), 'c:soil')
            k.box(-.715, -.715, .05, .715, .715, .1, 'l:warm', 'fblr')
            for i in range(4):
                a = tau * i / 4 + .3
                bush(.42 * cos(a), .42 * sin(a), .46, .5, .38, kind=('fl_white', 'bush', 'fl_pink', 'bush')[i])
            k.solid(-.75, -.75, 0, .75, .75, .56)
            prop('sakura_young', 0, 0, .48)
            for s in (-1, 1):
                k.box(min(s * .8, s * 1.2), -.6, .4, max(s * .8, s * 1.2), .6, .45, 'c:wood', 'fblrtd', .01)
                for q in (-.5, .42):
                    k.box(min(s * .82, s * 1.18), q, 0, max(s * .82, s * 1.18), q + .07, .4, 'c:gray3', 'fblr')
                k.solid(min(s * .75, s * 1.2), -.6, 0, max(s * .75, s * 1.2), .6, .45)
    spot('cross_bench_e', 'sit', '横街树箱长凳', 47.0, -.9, .45, (1, 0))
    spot('cross_bench_w', 'sit', '横街树箱长凳', -45.5, .9, .45, (-1, 0))
    for x, y, f in ((43.5, 3.2, (0, -1)), (-40.5, 3.25, (0, -1)), (62.5, -3.2, (0, 1)), (-67.0, -3.2, (0, 1))):
        prop('bench_wood', x, y, face=f)
    prop('vending_a', -49.2, -3.85, face=(0, 1))
    prop('vending_b', -50.5, -3.85, face=(0, 1))
    prop('bike_rack', -57.2, 3.45, face=(0, -1))
    prop('bike_a', 24.0, 3.5, face=(1, .2))
    prop('bike_b', -40.2, -3.4, face=(1, .1))
    prop('scooter', 61.0, 3.35, face=(1, 0))
    prop('bins', -3.9, 62.2, face=(1, 0))
    prop('bins', 34.35, -3.75, face=(0, 1))
    prop('flag', 6.0, 72.0)
    prop('flag', -6.0, 72.0)
    for x, y, f, p, w in ((1.8, 61.5, (0, -1), 'stand', 'adult'), (-1.6, 57.8, (.4, 1), 'phone', 'student'), (-2.2, 47.4, (1, 0), 'chat', 'student'), (-1.2, 47.5, (-1, 0), 'chat', 'student'), (1.4, 38.5, (-1, .2), 'stand', 'child'), (2.4, 38.2, (-1, .4), 'stand', 'adult'), (-1.0, 21.2, (0, -1), 'phone', 'student'),
                          (2.6, -20.2, (0, -1), 'stand', 'student'), (-3.3, -39.6, (1, -.3), 'chat', 'adult'), (-2.4, -39.9, (-1, .3), 'chat', 'adult'), (-2.8, -66.6, (0, -1), 'stand', 'student'), (21.5, -1.4, (-1, 0), 'phone', 'adult'), (40.5, .4, (0, 1), 'chat', 'student'), (40.6, 1.5, (0, -1), 'chat', 'student'),
                          (53.4, 1.5, (0, 1), 'stand', 'elder'), (67.2, -.8, (1, 0), 'stand', 'adult'), (-21.5, 1.2, (1, .2), 'stand', 'student'), (-37.4, -1.3, (0, -1), 'phone', 'student'), (-54.5, 1.4, (0, 1), 'stand', 'adult'), (-66.4, 1.0, (-1, 0), 'stand', 'child')):
        stand(x, y, f, p, w)


# ---------------------------------------------------------------- 后巷
def alleys():
    """两条后巷里的东西：贴一侧放，另一侧留出两米以上。"""
    def beer(x, y, n, yaw=0, t='d:crate_red', fill='bottle'):
        for i in range(n):
            crate(x, y, i * .3, .48, .36, .3, t, yaw + (4 if i % 2 else -3), fill if i == n - 1 else None)
        k.solid(x - .26, y - .26, 0, x + .26, y + .26, n * .3)
    # 甲巷（啤酒箱巷）
    for x, y, n, w, t in ((9.0, 43.86, 3, 0, 'd:crate_red'), (9.55, 43.86, 2, 0, 'd:crate'), (10.1, 43.86, 1, 0, 'd:crate_red'), (15.2, 46.14, 4, 0, 'd:crate'), (15.75, 46.14, 2, 0, 'd:crate_red'), (26.36, 39.2, 3, 90, 'd:crate_red'), (26.36, 39.75, 4, 90, 'd:crate'), (26.36, 40.3, 2, 90, 'd:crate_red'), (28.64, 30.4, 2, 90, 'd:crate'), (28.64, 12.4, 3, 90, 'd:crate_red'), (28.64, 12.95, 1, 90, 'd:crate_red')):
        beer(x, y, n, w, t)
    for x, y, s in ((6.4, 46.05, .6), (6.95, 46.1, .45), (18.3, 43.9, .55), (18.8, 43.86, .4), (26.4, 33.0, .6), (28.6, 25.2, .55), (28.62, 24.6, .4), (26.42, 9.4, .6)):
        flowerpot(x, y, 0, s, k.rng.choice(['c:terracotta', 'c:sky', 'c:white', 'c:charcoal']))
        k.solid(x - s * .3, y - s * .3, 0, x + s * .3, y + s * .3, s)
    prop('ac_unit', 12.4, 43.72, face=(0, 1))
    prop('ac_unit', 21.2, 46.3, face=(0, -1))
    prop('boxes', 23.2, 43.95, face=(0, 1))
    prop('bins', 28.72, 35.2, face=(-1, 0))
    prop('bike_a', 26.42, 18.6, face=(0, 1))
    lantern_line = [((A, 45, 3.9), (15, 45, 3.7)), ((15, 45, 3.7), (27.5, 45, 3.9)), ((27.5, 43.6, 3.9), (27.5, 33, 3.8)), ((27.5, 22, 3.8), (27.5, 12, 3.8))]
    for p, q in lantern_line:
        festoon(p, q, 7, .35, ('l:warm', 'l:red', 'l:amber'))
    festoon((26.1, 47.4, 3.5), (28.9, 50.4, 3.4), 6, .25, ('l:warm', 'l:red'))
    festoon((28.9, 50.4, 3.4), (26.1, 53.4, 3.5), 6, .25, ('l:warm', 'l:ice'))
    festoon((26.1, 53.4, 3.5), (28.9, 56.6, 3.4), 6, .25, ('l:warm', 'l:sakura'))
    k.lamp(27.5, 51, 3.1, '#FFC890', 6, 'lantern')
    k.lamp(27.5, 55.6, 2.9, '#FFC890', 6, 'lantern')
    for i in range(3):
        k.tube([(26, 48.2 + i * .22, 4.7 + i * .12), (27.5, 48.4 + i * .22, 4.45 + i * .1), (29, 48.2 + i * .22, 4.8)], .016, 'c:charcoal', 3)
        k.tube([(26, 34.4 + i * .22, 4.9), (27.5, 34.6 + i * .22, 4.6 + i * .1), (29, 34.4 + i * .22, 4.8)], .016, 'c:charcoal', 3)
    beer(26.36, 52.2, 3, 90, 'd:crate_red')
    beer(26.36, 52.75, 2, 90, 'd:crate')
    beer(28.64, 52.6, 1, 90, 'd:crate')
    for x, y in ((10, 45), (21, 45), (27.5, 38), (27.5, 17), (27.5, 28)):
        k.lamp(x, y, 3.2, '#FFC890', 6, 'lantern')
    for y in (50.6, 36.8, 20.4):                          # 跨巷晾衣绳
        laundry(26.05, 28.95, y, 6.4 + .3 * (y > 40), 4)
    k.tube([(26.0, 31.2, 4.6), (27.5, 31.2, 4.75), (29.0, 31.2, 4.6)], .06, 'c:gray1', 6)
    k.tube([(14.2, 43.5, 4.9), (14.2, 45, 5.05), (14.2, 46.5, 4.9)], .06, 'c:gray1', 6)
    k.tube([(14.5, 43.5, 4.9), (14.5, 45, 5.05), (14.5, 46.5, 4.9)], .035, 'c:steel', 5)
    # 甲巷北端：墙画、啤酒箱凳、串灯
    with k.edge((26, 57.96), (29, 57.96), 0):             # 外面已经抬到地面高度了
        w = 2.7
        h = w / k.asp('s:mural')
        k.quad((.15, -.03, .75), (.15 + w, -.03, .75), (.15 + w, -.03, .75 + h), (.15, -.03, .75 + h), 's:mural')
        gooseneck(.8, 2.75, .5, 'c:charcoal', 'c:charcoal')
        gooseneck(2.2, 2.75, .5, 'c:charcoal', 'c:charcoal')
    for x, y in ((26.4, 56.2), (28.55, 55.4)):
        crate(x, y, 0, .48, .36, .32, 'd:crate', 90)
        k.box(x - .2, y - .26, .33, x + .2, y + .26, .38, 'c:wood', 'fblrt', .01)
        k.solid(x - .22, y - .26, 0, x + .22, y + .26, .38)
    flowerpot(26.38, 57.5, 0, .7, 'c:terracotta')
    k.solid(26.0, 57.2, 0, 26.7, 57.9, .8)
    spot('alley_a_look', 'look', '后巷尽头的墙画', 27.5, 56.6, face=(0, 1))
    spot('alley_a_seat', 'sit', '啤酒箱凳子', 28.55, 55.4, .38, (-1, 0))
    spot('alley_a_cat', 'cat', '啤酒箱上的猫', 27.0, 39.7, face=(1, 0))
    k.box(26.13, 40.04, .7, 26.6, 40.56, .73, 'd:carton', 'fblrtd')      # 瓶口上垫一块纸板，猫由游戏放
    stand(28.7, 48.8, (-1, 0), 'lean', 'staff')
    stand(12.8, 45.6, (0, -1), 'phone', 'staff')
    # 乙巷（猫巷）
    for x, y, n, w, t in ((-8.2, -42.36, 2, 0, 'd:crate'), (-8.75, -42.36, 3, 0, 'd:crate_red'), (-17.4, -44.64, 3, 0, 'd:crate'), (-17.95, -44.64, 1, 0, 'd:crate_red'), (-33.36, -48.4, 2, 90, 'd:crate_red'), (-35.64, -20.2, 3, 90, 'd:crate'), (-35.64, -20.75, 2, 90, 'd:crate_red'), (-33.36, -11.2, 2, 90, 'd:crate')):
        beer(x, y, n, w, t)
    for x, y, s in ((-6.3, -44.6, .6), (-6.85, -44.62, .42), (-22.6, -42.4, .55), (-23.2, -42.36, .4), (-33.4, -28.2, .55), (-35.6, -33.4, .6), (-35.62, -34.0, .42), (-33.42, -15.6, .6), (-35.6, -8.0, .55)):
        flowerpot(x, y, 0, s, k.rng.choice(['c:terracotta', 'c:sky', 'c:white', 'c:rose']))
        k.solid(x - s * .3, y - s * .3, 0, x + s * .3, y + s * .3, s)
    prop('ac_unit', -13.0, -42.22, face=(0, -1))
    prop('crates', -26.5, -44.62, face=(0, 1))
    prop('bins', -33.32, -38.6, face=(-1, 0))
    prop('bike_b', -35.55, -14.5, face=(0, 1))
    for p, q in (((-A, -43.5, 3.9), (-16, -43.5, 3.7)), ((-16, -43.5, 3.7), (-34.5, -43.5, 3.9)), ((-34.5, -42, 3.9), (-34.5, -30, 3.8)), ((-34.5, -20, 3.8), (-34.5, -8, 3.8))):
        festoon(p, q, 7, .35, ('l:warm', 'l:ice', 'l:amber'))
    festoon((-35.9, -46.2, 3.5), (-33.1, -49.0, 3.4), 6, .25, ('l:warm', 'l:sakura'))
    festoon((-33.1, -49.0, 3.4), (-35.9, -52.0, 3.5), 6, .25, ('l:warm', 'l:ice'))
    festoon((-35.9, -52.0, 3.5), (-33.1, -54.8, 3.4), 6, .25, ('l:warm', 'l:amber'))
    k.lamp(-34.5, -49.5, 3.1, '#FFC890', 6, 'lantern')
    k.lamp(-34.5, -53.8, 2.9, '#FFC890', 6, 'lantern')
    for i in range(3):
        k.tube([(-36, -47.0 - i * .22, 4.7 + i * .12), (-34.5, -47.2 - i * .22, 4.45 + i * .1), (-33, -47.0 - i * .22, 4.8)], .016, 'c:charcoal', 3)
        k.tube([(-36, -27.0 - i * .22, 4.7), (-34.5, -27.2 - i * .22, 4.5 + i * .1), (-33, -27.0 - i * .22, 4.8)], .016, 'c:charcoal', 3)
    beer(-35.64, -51.2, 2, 90, 'd:crate')
    beer(-33.36, -52.4, 1, 90, 'd:crate_red')
    for x, y in ((-10, -43.5), (-22, -43.5), (-34.5, -36), (-34.5, -14), (-34.5, -25)):
        k.lamp(x, y, 3.2, '#FFC890', 6, 'lantern')
    for y in (-48.6, -31.0, -17.2):
        laundry(-35.95, -33.05, y, 6.3, 4)
    k.tube([(-20.0, -42, 4.8), (-20.0, -43.5, 4.95), (-20.0, -45, 4.8)], .06, 'c:gray1', 6)
    k.tube([(-36, -24.6, 4.7), (-34.5, -24.6, 4.85), (-33, -24.6, 4.7)], .06, 'c:gray1', 6)
    with k.edge((-33, -55.96), (-36, -55.96), 0):            # 乙巷南端：猫窝和涂鸦
        w = 2.1
        h = w / k.asp('s:graf_tag')
        k.quad((.45, -.03, 1.35), (.45 + w, -.03, 1.35), (.45 + w, -.03, 1.35 + h), (.45, -.03, 1.35 + h), 's:graf_tag')
        walllamp(.25, 2.4)
        for i, (x, t) in enumerate(((.7, 'c:sakura'), (1.6, 'c:sky'))):
            k.box(x - .32, -.75, 0, x + .32, -.1, .5, 'd:carton' if i else 'c:wood', 'fblr', 0)
            k.quad((x - .4, -.82, .48), (x + .4, -.82, .48), (x + .4, -.42, .72), (x - .4, -.42, .72), t)
            k.quad((x + .4, -.03, .48), (x - .4, -.03, .48), (x - .4, -.42, .72), (x + .4, -.42, .72), t)
            k.plate(ngon(x, .24, .16, 12), -.758, -.75, 'c:charcoal')
            k.solid(x - .36, -.78, 0, x + .36, 0, .7)
        k.lathe(2.3, -.5, [(.12, .0), (.15, .05), (.13, .055), (.1, .02)], 'c:coral', 10)
        k.lathe(2.65, -.42, [(.12, .0), (.15, .05), (.13, .055), (.1, .02)], 'c:sky', 10)
        S.alleycat(2.02, -.62, 0, 14, 'c:charcoal', 'c:white')
        S.alleycat(.7, -.7, 0, 0, 'c:gray2', 'c:white', 'peek')
        spot('alley_b_cat', 'cat', '猫窝前', 2.3, -1.1, face=(0, 1))
        spot('alley_b_look', 'look', '猫巷尽头的涂鸦', 1.5, -1.6, face=(0, 1))
    spot('alley_b_cat2', 'cat', '花盆边的猫', -34.9, -33.2, face=(1, 0))
    S.alleycat(-35.5, -32.55, 0, 70, 'c:ivory', 'c:white', 'loaf')
    stand(-34.2, -47.0, (-1, .2), 'stand', 'child')
    stand(-30.0, -44.7, (0, 1), 'lean', 'staff')


# ---------------------------------------------------------------- 屋顶广告、院子
# 屋顶广告牌：画、位置、哪栋楼、宽、朝向、离屋面高
BILLS = [('bb_soda', -11.3, 12.0, 'tower', 7.2, 45, 1.3), ('bb_sea', 8.2, -48, 'karaoke', 6.4, -90, 1.4), ('bb_beauty', -8.0, -58.5, 'shoes', 6.0, 90, 1.3), ('bb_school', 63.0, 6.4, 'hotel', 6.4, 0, 1.3),
         ('bb_sea', 64.0, -70.2, 'se_c', 7.4, 0, 1.2), ('bb_soda', -64.0, 70.2, 'nw_c', 7.4, 180, 1.2), ('bb_beauty', 70.2, 43.0, 'ne_e2', 7.0, 90, 1.2), ('bb_school', -70.2, -45.0, 'sw_w2', 7.0, -90, 1.2),
         (None, 10.6, 11.2, 'arcade', 7.0, 0, 0)]


def rooftops():
    T = {b['name']: b['top'] for b in BLD}.__getitem__
    for key, x, y, on, w, yaw, up in BILLS:
        if key:
            billboard(key, x, y, T(on), w, yaw, up)
    # 像素乐园屋顶：摇杆和金币
    with k.at(10.6, 11.2, T('arcade'), -45):
        k.box(-1.7, -1.3, .0, 1.7, 1.3, .9, 'c:plum', 'fblrt', .12)
        k.box(-1.72, -1.34, .2, 1.72, -1.3, .32, 'l:cyan', 'flrtd')
        k.lathe(0, 0, [(.62, .9), (.55, 1.05), (.2, 1.12)], 'c:charcoal', 16)
        k.rod((0, 0, 1.0), (.42, -.1, 3.1), .13, 'c:silver', 10)
        k.ball(.5, -.12, 3.55, .56, 'c:magenta', 16, 9)
        k.ball(.32, -.5, 3.78, .12, 'c:white', 7, 4)
        for i, t in enumerate(('l:yellow', 'l:cyan')):
            k.lathe(-1.1 + i * 2.2, -.75, [(.27, .9), (.27, 1.04), (.2, 1.1)], t, 12, 't')
        with k.obj('A_coin', 2.9, .3, 2.3):
            with k.at(2.9, .3, 2.3, rx=90):
                k.lathe(0, 0, [(.95, -.12), (1.0, -.08), (1.0, .08), (.95, .12)], 'c:gold', 24)
                for s in (0, 1):
                    with k.at(0, 0, 0, 0, 180 * s):
                        k.lathe(0, 0, [(.95, .12), (.8, .12), None, (.8, .08), (.01, .08)], 'c:gold', 24)
                        k.box(-.12, -.45, .08, .12, .45, .16, 'l:yellow', 'fblrt', .03)
        mover('A_coin', 'turn', (0, 0, 1), 360, 5, 'loop')
        k.lathe(2.9, .3, [(.4, 0), (.4, .3), (.1, .4), (.08, 1.3)], 'c:plum', 12)
        k.lamp(.5, -1.4, 3.4, '#FF6BD0', 9, 'neon')


def yards():
    """四个天井：球场和停车位、菜地和鱼池、小游乐场、自行车棚。路人进不去，从楼上和俯视图看得到。"""
    def flat(x0, y0, x1, y1, t, z=.03):
        k.quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), t)

    def hoop(x, y, r, t, z=.05, w=.1, n=20, a0=0, a1=360):
        p = [(x + q * cos(a), y + q * sin(a), z) for a in [math.radians(lerp(a0, a1, i / n)) for i in range(n + 1)] for q in (r, r - w)]
        for i in range(n):
            k.quad(p[2 * i], p[2 * i + 2], p[2 * i + 3], p[2 * i + 1], t)

    def frame(x0, y0, x1, y1, t='c:white', w=.1, z=.05):
        for r in ((x0, y0, x1, y0 + w), (x0, y1 - w, x1, y1), (x0, y0, x0 + w, y1), (x1 - w, y0, x1, y1)):
            flat(*r, t, z)

    def tree(kind, x, y):
        prop(kind, x, y)
        k.lathe(x, y, [(1.5, 0), (1.5, .3), None, (1.3, .3), (1.3, .2)], 'c:ivory', 8)
        k.poly([(x + 1.32 * cos(tau * i / 8), y + 1.32 * sin(tau * i / 8), .22) for i in range(8)], 'c:turf')

    def lawn(x0, y0, x1, y1):
        k.box(x0, y0, 0, x1, y1, .16, 'c:turf', 'fblrt')
        k.box(x0 - .12, y0 - .12, 0, x1 + .12, y1 + .12, .1, 'c:ivory', 'fblr')
    # 东北：半场篮球和停车位
    lawn(42, 19, 56, 22)
    flat(42, 25, 56, 39, 'c:teal')
    frame(42, 25, 56, 39)
    flat(47, 33.4, 51, 38.9, 'c:coral', .04)
    frame(47, 33.4, 51, 39)
    hoop(49, 33.4, 1.8, 'c:white', a0=180)
    hoop(49, 37.8, 5.6, 'c:white', a0=180, n=16)
    k.rod((49, 40.2, 0), (49, 39.6, 3.0), .07, 'c:charcoal', 6)
    k.box(48.1, 39.1, 2.7, 49.9, 39.2, 3.8, 'c:white', 'flrtbd')
    flat(41, 43, 57, 57.4, 'c:gray3')
    for x0, x1 in ((41.4, 46), (52, 56.6)):
        for i in range(6):
            flat(x0, 43.6 + i * 2.6, x1, 43.72 + i * 2.6, 'c:white', .05)
    for i in range(3):
        flat(48.8, 45 + i * 4.2, 49.2, 47 + i * 4.2, 'c:yellow', .05)
    # 西北：菜地、晾衣场、鱼池
    for i in range(6):
        x = -56 + i * 2.5
        k.box(x, 19.6, 0, x + 1.7, 30.5, .22, 'c:soil', 'fblrt')
        for j in range(2):
            k.box(x + .3 + j * .75, 20, .2, x + .65 + j * .75, 30.1, .46, ('c:leaf', 'c:turf', 'c:green')[(i + j) % 3], 'fblrt', .08)
    for i in range(3):
        clothesline(-52.5 + i * 4.2, 35.5, 0, 3.4, 90)
    k.lathe(-49, 49, [(3.0, 0), (3.0, .38), (2.6, .42), (2.6, .2)], 'c:ivory', 20)
    k.poly([(-49 + 2.62 * cos(tau * i / 20), 49 + 2.62 * sin(tau * i / 20), .26) for i in range(20)], 'c:sky')
    for x, y, t in ((-50, 49.8, 'c:turf'), (-47.7, 48.2, 'c:leaf'), (-48.6, 50.3, 'c:sakura')):
        k.lathe(x, y, [(.42, .28), (.01, .3)], t, 9)
    lawn(-36, 43, -28, 55)
    # 东南：小游乐场
    flat(41, -33, 56, -19, 'c:peach')
    for x, y, r, t in ((44.5, -23, 2.6, 'c:sky'), (51.8, -28.5, 3.2, 'c:mint'), (46.5, -29.6, 1.7, 'c:sakura')):
        k.poly([(x + r * cos(tau * i / 20), y + r * sin(tau * i / 20), .045) for i in range(20)], t)
    k.box(50, -24.4, 0, 54.6, -20.4, .3, 'c:yellow', 'fblrt')
    k.box(50.3, -24.1, .28, 54.3, -20.7, .32, 'c:cream', 't')
    for x in (43.1, 45.9):                                # 秋千架
        for s in (-1, 1):
            k.rod((x, -23 + s * .8, 0), (x, -23, 2.3), .05, 'c:coral', 6)
    k.rod((43.0, -23, 2.3), (46.0, -23, 2.3), .05, 'c:coral', 6)
    for x in (43.9, 45.1):
        for s in (-.2, .2):
            k.rod((x + s, -23, .5), (x + s, -23, 2.3), .015, 'c:steel', 4)
        k.box(x - .25, -23.12, .44, x + .25, -22.88, .5, 'c:blue', 'fblrt')
    k.box(51.2, -29.4, 0, 52.2, -28.2, 1.5, 'c:coral', 'fblrt', .04)
    k.quad((52.2, -29.2, 1.45), (54.8, -29.2, .12), (54.8, -28.4, .12), (52.2, -28.4, 1.45), 'c:yellow')
    lawn(41, -47, 55, -42)
    lawn(27, -57, 36, -44)
    # 西南：自行车棚和草坪
    k.box(-57.6, -42, 2.2, -54.6, -21, 2.3, 'c:sky', 'fblrtd', .03)
    for y in (-41.5, -35, -28, -21.5):
        k.rod((-54.9, y, 0), (-54.9, y, 2.2), .05, 'c:white', 6)
    lawn(-52, -54, -48.6, -19.5)
    for kind, x, y in (('tree_green_a', 45, 20.5), ('sakura_b', 53, 20.5), ('tree_green_b', -40.5, 34), ('sakura_b', -44, 54), ('tree_green_a', -32, 49.4), ('sakura_b', 44.5, -44.5), ('tree_green_a', 51.5, -44.5), ('tree_green_b', 47, -54),
                       ('sakura_b', 31.5, -50), ('tree_green_a', -50.3, -24), ('sakura_b', -50.3, -37), ('tree_green_b', -50.3, -50)):
        tree(kind, x, y)


# ---------------------------------------------------------------- 路网、区域、声音
def network():
    N, Ed = [], []

    def node(x, y):
        N.append([round(x, 2), GROUND, round(y, 2)])
        return len(N) - 1

    def chain(pts, w, first=None):
        last = first
        for p in pts:
            i = node(*p) if not isinstance(p, int) else p
            if last is not None:
                Ed.append([last, i, w])
            last = i
        return last
    ringn = [node(5.9 * cos(math.radians(a)), 5.9 * sin(math.radians(a))) for a in range(0, 360, 45)]
    for i in range(8):
        Ed.append([ringn[i], ringn[(i + 1) % 8], 3.0])
    st = len(N)
    chain([(0, 11), (0, 17), (0, 24), (0, 31), (0, 38), (0, 45), (0, 52), (0, 59), (0, 65), (0, 69), (0, 73)], 5.0, ringn[2])
    j45 = st + 5
    # 横街：绕开树箱，走它对面那一侧
    e = chain([(11, 0), (16, 0)], 4.5, ringn[0])
    east = chain([(20.6, -.8), (24.8, -1.7), (28.5, -1.2)], 3.4, e)
    chain([(34, 0), (41.5, .5), (46, 1.7), (51.5, .2), (57, -1.7), (62, 0), (67, 0), (73, 0)], 3.4, east)
    e = chain([(-11, 0), (-16, 0)], 4.5, ringn[4])
    west = chain([(-20.6, .8), (-25, 1.7), (-30, .2), (-34.5, -1.4)], 3.4, e)
    chain([(-39.6, -.8), (-44.5, -1.7), (-50, 0), (-57.8, .8), (-62.5, 1.7), (-67.5, 0), (-73, 0)], 3.4, west)

    def around(first, yc, L):
        """绕过绿岛：两侧各走一条，拐角离石圈一米以上。"""
        top, low = yc + L / 2, yc - L / 2
        last = node(0, low - 1.4)
        for s in (-1, 1):
            chain([(s * 2.6, top + .6), (s * 2.6, yc), (s * 2.6, low - .6), last], 2.4, first)
        return last
    m = chain([(0, -11), (0, -17)], 5.0, ringn[6])
    j43 = None
    for yc, L, _ in ISLES:
        start = [(0, yc + L / 2 + 1.4)]
        if yc < -43.5 and j43 is None:
            j43 = m = chain([(0, -43.5)], 5.0, m)
        m = around(chain(start, 5.0, m), yc, L)
    m5 = m
    chain([(0, -69), (0, -73)], 5.0, m5)
    # 甲巷：主街 → 横街，加北端
    c1 = chain([(6.5, 45), (14, 45), (21, 45), (27.5, 45)], 1.8, j45)
    chain([(27.5, 51), (27.5, 55.6)], 1.6, c1)
    s1 = chain([(27.5, 38), (27.5, 31), (27.5, 24), (27.5, 17), (27.5, 10), (27.5, 5)], 1.6, c1)
    Ed.append([s1, east, 2.0])
    # 乙巷
    c2 = chain([(-6.5, -43.5), (-14, -43.5), (-22, -43.5), (-29, -43.5), (-34.5, -43.5)], 1.8, j43)
    chain([(-34.5, -49), (-34.5, -53.6)], 1.6, c2)
    s2 = chain([(-34.5, -37), (-34.5, -30), (-34.5, -23), (-34.5, -16), (-34.5, -9), (-34.5, -5)], 1.6, c2)
    Ed.append([s2, west, 2.0])
    LAY['walk'] = dict(nodes=N, edges=Ed)
    LAY['spawns'] += [dict(id='north_gate', pos=[0, GROUND, 63.0], yaw=180), dict(id='plaza', pos=[0, GROUND, -8.2], yaw=0), dict(id='station_side', pos=[64.0, GROUND, 0], yaw=270), dict(id='oldtown_side', pos=[-64.0, GROUND, 0], yaw=90), dict(id='sea_side', pos=[0, GROUND, -66.0], yaw=0)]
    LAY['areas'] += [dict(name='镜原站前商店街', center=[0, 0], size=[146, 146]), dict(name='站前拱廊', center=[0, 40], size=[10, 50]), dict(name='广场', center=[0, 0], size=[29, 28]), dict(name='南主街', center=[0, -43.5], size=[10, 59]), dict(name='东横街', center=[43.7, 0], size=[58, 8.6]), dict(name='西横街', center=[-43.7, 0], size=[58, 8.6]),
                     dict(name='啤酒箱巷', center=[17, 45], size=[24, 3]), dict(name='猫巷', center=[-34.5, -30], size=[3, 52])]
    for kind, x, y, r in (('street', 0, 40, 30), ('street', 0, 0, 24), ('street', 0, -40, 30), ('street', 42, 0, 28), ('street', -42, 0, 28), ('station', 72, -20, 30)):
        sound(kind, x, y, r)


# ---------------------------------------------------------------- 总装
def collide(b):
    """楼体碰撞：临街和临巷的边砌墙，门洞处挖一个 1.2 米深的小门廊。"""
    raw, z1 = b['raw'], b['top'] + b['par']
    doors = [(d['pos'][0], d['pos'][2], d['width']) for d in LAY['doors']]
    for i in range(len(raw)):
        P, Q = raw[i], raw[(i + 1) % len(raw)]
        L = hypot(Q[0] - P[0], Q[1] - P[1])
        d = ((Q[0] - P[0]) / L, (Q[1] - P[1]) / L)
        runs = [(0, L)] if i in b['fronts'] else [(a, c) for j, a, c in b.get('open', []) if j == i]
        with k.edge(P, Q):
            w = lambda x0, x1, y0, y1, za, zb: k.sol.append([k.to(x0, y0, za), k.to(x1, y1, za), k.to(x1, y1, zb), k.to(x0, y0, zb)])
            for a, c in runs:
                a, c = (0 if a < .3 else a), (L if c > L - .3 else c)
                cut = []
                for x, y, ww in doors:
                    t, o = (x - P[0]) * d[0] + (y - P[1]) * d[1], (x - P[0]) * d[1] - (y - P[1]) * d[0]
                    if abs(o) < .4 and a < t < c:
                        cut.append((t, ww))
                cur = a
                for t, ww in sorted(cut):
                    p, q = t - ww / 2, t + ww / 2
                    w(cur, p, 0, 0, 0, z1)
                    w(p, q, 0, 0, 2.5, z1)
                    w(p, p, 0, 1.25, 0, 2.5)
                    w(p, q, 1.25, 1.25, 0, 2.5)
                    w(q, q, 1.25, 0, 0, 2.5)
                    k.sol.append([k.to(p, 0, 2.5), k.to(p, 1.25, 2.5), k.to(q, 1.25, 2.5), k.to(q, 0, 2.5)])
                    cur = q
                w(cur, c, 0, 0, 0, z1)
    with k.at(z=GROUND):
        for t in k.tess([raw])[1]:
            k.sol.append([k.to(raw[j][0], raw[j][1], b['top']) for j in t])


def far_blocks():
    """远景：楼体、屋顶、街道、拱廊顶。"""
    F = k.far
    flat = lambda t: (k.reg[t].mid,) * 4

    def q(pts, t):
        F.append((pts, flat(t) if not k.reg[t].strip else tuple((p[0] / 8, k.reg[t].v[0]) for p in pts), k.reg[t].mat, .5))
    for b in BLD:
        raw, z1 = b['raw'], b['top'] + b['par'] + GROUND
        t = b['wall'] if not k.reg[b['wall']].strip else ('c:brick' if b['wall'] == 'st:brick' else 'c:brown')
        for P, Q in zip(raw, raw[1:] + raw[:1]):
            q([(P[0], P[1], GROUND), (Q[0], Q[1], GROUND), (Q[0], Q[1], z1), (P[0], P[1], z1)], t)
        for tr in k.tess([raw])[1]:
            F.append(([(raw[j][0], raw[j][1], z1) for j in tr], (k.reg[b['floor']].mid,) * 3, k.reg[b['floor']].mat, .5))
    for x0, y0, x1, y1, t in ((-73, -73, 73, 73, 'c:sand'),):
        q([(x0, y0, GROUND), (x1, y0, GROUND), (x1, y1, GROUND), (x0, y1, GROUND)], t)
    prof = [(4.6, 6.9), (3.4, 7.95), (1.8, 8.75), (0, 9.1), (-1.8, 8.75), (-3.4, 7.95), (-4.6, 6.9)]
    for a, b in zip(prof, prof[1:]):
        for y0, y1 in ((15, 40), (40, 65)):
            q([(a[0], y0, a[1]), (a[0], y1, a[1]), (b[0], y1, b[1]), (b[0], y0, b[1])], 'c:sakura')
    for s in (-1, 1):
        for x0, x1 in ((s * 5.7, s * 4.95),):
            a, b = sorted((x0, x1))
            q([(b, 69.5, GROUND), (a, 69.5, GROUND), (a, 69.5, 6.2), (b, 69.5, 6.2)], 'c:white')
            q([(a, 68.5, GROUND), (b, 68.5, GROUND), (b, 68.5, 6.2), (a, 68.5, 6.2)], 'c:white')
    q([(6.4, 69.5, 6.2), (-6.4, 69.5, 6.2), (-6.4, 69.5, 9), (6.4, 69.5, 9)], 'c:rose')
    q([(-6.4, 68.5, 6.2), (6.4, 68.5, 6.2), (6.4, 68.5, 9), (-6.4, 68.5, 9)], 'c:rose')


def build(only=None):
    """按标签逐块生成。only 给一组名字时只做这些楼（调试用）。"""
    for v in LAY.values():
        if isinstance(v, list):
            v.clear()
    DEAL[0] = 0
    register()
    with k.tag('ground'), k.at(z=GROUND):
        ground()
    for b in BLD:
        if only and b['name'] not in only:
            continue
        with k.tag(b['name']):
            for i, fn in sorted(b['fronts'].items()):
                P, Q = b['poly'][i], b['poly'][(i + 1) % len(b['poly'])]
                with k.edge(P, Q), k.detail(getattr(fn, 'lod', 0)):
                    W = hypot(Q[0] - P[0], Q[1] - P[1])
                    zt = fn(W, b['nf'])
                    assert zt is None or abs(zt - b['top']) < 1e-6, (b['name'], zt, b['top'])
                    gapfill(b, i, W)
                    t = glow(b, i) if not getattr(fn, 'lod', 0) else None
                    if t:                                 # 檐口下一道霓虹，夜里把楼沿勾出来
                        k.box(-.01, -.17, zt - .15, W + .01, -.1, zt - .1, t, 'fd')
            for i in range(len(b['poly'])):
                if i not in b['fronts']:
                    side(b, i)
            with k.at(z=GROUND), k.detail(1):
                roof(b['poly'], b['top'], b['par'], b['wall'] if not k.reg[b['wall']].strip else 'c:brown', b['cop'], b['floor'])
                if b['want'] != ('none',):
                    inner = b['name'][2:3] == '_'                          # 外圈和院子里的楼
                    with k.detail(2):
                        dress_roof(b['poly'], b['top'], 3 if inner else 5, b['want'], b['par'], [(q[1], q[2], q[4] / 2 + .3) for q in BILLS if q[3] == b['name']])
        with k.tag('col'):
            collide(b)
    if only:
        return
    for name, fn in (('arch', arcade), ('gate', gate), ('openings', openings), ('plaza', plaza), ('street', street), ('alleys', alleys), ('rooftops', rooftops), ('yards', yards)):
        with k.tag(name), k.at(z=GROUND):
            fn()
    with k.at(z=GROUND):
        network()
    k.sol.append([(-73, -73, GROUND), (73, -73, GROUND), (73, 73, GROUND), (-73, 73, GROUND)])
    far_blocks()
