"""四间房共用的家具和小物。单件正面朝 -Y，原点在底面中心；贴墙件原点在墙面上。"""
import math
import numpy as np
import kit as K
from kit import (S, cat, many, box, prism, cyl, lathe, tube, beam, surf, puff, ball, quad, flat, card, framed, leaf, loft, quad4, ring3, circ, rrect, U, uvof, rnd, pick, aspect, text3d)

def up(s): return s.at(rx=90)          # 把朝上的盘子立起来，正面朝 -Y
def lump(w, m, k=1., p=2.4, n=1): return puff(w, w, w * k, m, n, p, .2)
def pipe(p, r=.02, m='steel', n=6): return tube(p, r, n, m)
def curve(pts, k=5):
    """过点的光滑曲线（Catmull-Rom），给电线、软管用。"""
    P = np.asarray(pts, float); P = np.r_[[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]; out = []
    for i in range(1, len(P) - 2):
        for t in np.linspace(0, 1, k, endpoint=False): a, b, c, d = P[i-1:i+3]; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [P[-2]])
def cable(pts, r=.008, m='ink', n=5, k=5): return tube(curve(pts, k), r, n, m)
def sag(a, b, drop, k=7): a, b = np.array(a, float), np.array(b, float); t = np.linspace(0, 1, k)[:, None]; p = a + (b - a) * t; p[:, 2] -= drop * 4 * (t * (1 - t))[:, 0]; return p

# ---------- 餐桌、餐具 ----------
def long_table(L=2.6, W=.8, H=.72, top='tr:whitew', leg='slate'):
    o = [prism(rrect(W, L, .07, 2), .038, 'tr:oak', .009, cap=top).at(z=H - .038)]
    for y in (-L / 2 + .4, L / 2 - .4): o += [beam((-.32, y, .0175), (.32, y, .0175), .075, .035, leg, caps=True), beam((-.17, y, .03), (-.21, y, H - .038), .045, .06, leg), beam((.17, y, .03), (.21, y, H - .038), .045, .06, leg), beam((-.3, y, H - .055), (.3, y, H - .055), .06, .034, leg, caps=True)]
    return cat(o + [beam((0, -L / 2 + .4, H - .087), (0, L / 2 - .4, H - .087), .05, .035, leg)])
def bench(L=2.4, H=.44, seat='tr:oak', leg='slate', W=.32):
    o = [prism(rrect(W, L, .05, 1), .042, seat, .012).at(z=H - .042)]
    for y in (-L / 2 + .34, L / 2 - .34): o += [beam((x * W * .38, y, 0), (x * W * .38, y, H - .042), .03, .03, leg, (0, 1, 0)) for x in (-1, 1)] + [beam((-W * .38, y, .12), (W * .38, y, .12), .024, .024, leg)]
    return cat(o)
def tray(m='claude', w=.42, d=.31): r = lambda k, z: ring3(rrect(w - k, d - k, .045, 1), z); return loft([r(.05, 0), r(0, .021), r(.05, .008)], m, False, True)
def bowl(r=.065, h=.06, m='white', fill='rice', heap=.35, n=8, lvl=.86):
    o = lathe([(r * .5, 0), (r * .84, h * .5), (r, h), (r * .9, h * (lvl - .03))], n, m, 60)
    if fill: o = o + (lathe([(r * .92, h * lvl), (r * .62, h * (lvl + heap * .72)), (0, h * (lvl + heap))], n, fill, 60) if heap > .1 else lathe([(r * .92, h * lvl), (0, h * (lvl + heap))], n, fill))
    else: o = o + lathe([(r * .9, h * .83), (r * .5, h * .22), (0, h * .2)], n, m)
    return o
def pile(k, r=.1, dz=.014, m='white', n=9, deep=.017):
    """一叠碗或盘子：每个只露出一圈边，最上面一个封口。"""
    p = [(r * .6, 0)]
    for i in range(k): p += [(r, i * dz + deep), (r * .95, i * dz + deep + dz * .3)] if i < k - 1 else [(r, i * dz + deep)]
    z = (k - 1) * dz; return lathe(p + [(r * .62, z + deep * .45), (0, z + deep * .42)], n, m, 20)
def dish(r=.1, m='white', n=10): return lathe([(r * .55, 0), (r, .018), (r * .62, .008), (0, .008)], n, m)
def cup(r=.032, h=.08, m='ice', n=8, fill=None): return lathe([(r * .82, 0), (r, h), (r * .84, h * (.8 if fill else .3))] + ([] if fill else [(0, h * .3)]), n, m) + (lathe([(r * .86, h * .81), (0, h * .82)], n, fill) if fill else cat([]))
def sticks(L=.22, m='umber', gap=.014): return beam((-L/2, -gap/2, .005), (L/2, -gap * .3, .005), .006, .006, m) + beam((-L/2, gap/2, .005), (L/2, gap * .5, .005), .006, .006, m)
def scatter(n, rx, ry, z, w, ms, k=.8, dome=.0, prof=None):
    """撒一片小块，每块歪一点、陷进去一点。dome 是中间堆高的高度；prof 给出底下那堆东西的剖面 [(半径, 高)]，小块就贴着它走。"""
    o = []
    for i in range(n):
        a, q = rnd(0, math.tau), math.sqrt(rnd(0, 1)); x, y = math.cos(a) * q * rx, math.sin(a) * q * ry; s = w * rnd(.8, 1.25); h = z + dome * (1 - q * q)
        if prof: rr, zz = np.array(sorted(prof)).T; h = float(np.interp(q * rx, rr, zz)) - s * .08
        o.append(lump(s, ms[i % len(ms)], k).at(x, y, h - s * .1, rnd(0, 90), 10 * math.sin(i * 2.4 + 1), 10 * math.cos(i * 1.7)))
    return cat(o)
def meal(kind='set', m=None):
    """一盘饭：set 定食，curry 咖喱，noodle 面，rice 只有米饭，done 吃完了。"""
    o = [tray(m or pick(['claude', 'azure', 'leafd', 'honey']))]; z = .009
    if kind == 'set': o += [bowl().at(-.12, -.05, z), dish(.095).at(.07, .03, z), scatter(6, .052, .048, z + .0095, .036, pick([['egg', 'tomato', 'yellow'], ['soy', 'bean', 'leafl'], ['tofu', 'chili', 'milk']]), .7, .007), bowl(.052, .045, 'claude', 'broth', .02).at(.14, -.09, z), sticks().at(0, -.13, z)]
    if kind == 'curry': o += [dish(.13).at(0, .01, z), puff(.12, .15, .07, 'rice', 2, 2.2, .3).at(-.055, .01, z + .01), puff(.13, .16, .03, 'curry', 2, 2.4, .3).at(.05, .01, z + .012), scatter(4, .04, .05, z + .034, .026, ['orange', 'custard']).at(.05, .01), cup(.03, .075, 'ice').at(.16, .1, z)]
    if kind == 'noodle': o += [bowl(.1, .08, 'red', 'broth', .02, 13).at(0, .01, z), scatter(4, .05, .05, z + .068, .03, ['lemon', 'veg', 'white', 'lemon'], .5).at(0, .01), sticks(.23).at(.02, .02, z + .078, 24)]
    if kind == 'rice': o += [bowl(.09, .075, 'white', 'rice', .7, 13).at(0, 0, z), sticks().at(0, -.12, z)]
    if kind == 'done': o += [bowl(fill=None).at(-.1, 0, z), dish(.09).at(.08, .03, z), sticks().at(.0, -.1, z, 12), cup().at(.15, -.08, z)]
    return cat(o)
def bottle(h=.17, r=.027, m='soy', cap='red', n=6, lab=None): o = lathe([(r, 0), (r, h * .58), (r * .42, h * .84)], n, m) + lathe([(r * .56, h * .82), (r * .5, h), (0, h)], n, cap); return o + (lathe([(r * 1.03, h * .14), (r * 1.03, h * .46)], n, lab) if lab else cat([]))
def condiments(k=0):
    """桌上的调料：酱油、辣酱、筷子筒、纸巾。k 换一种摆法。"""
    c = ('sky', 'sakura', 'mint')[k % 3]; s = 1 if k % 2 else -1; return cat([box(.21, .14, .014, 'tr:walnut', 0), bottle().at(s * .068, .032, .014), bottle(.145, .025, 'chili', 'white').at(s * .01, .036, .014), lathe([(.03, 0), (.034, .1), (.026, .06), (0, .06)], 6, 'honey').at(-s * .06, .03, .014)] + [beam((-s * .06, .03, .05), (-s * .06 + .016 * math.cos(a), .03 + .016 * math.sin(a), .2), .006, .006, 'umber') for a in (.3, 2.4, 4.4)] + [tissue(c).at(0, -.036, .014)])
def tissue(m='sky'): return box(.13, .07, .05, m, 0) + surf(np.array([[(-.03 + .06 * u, .007 * math.sin(u * 7) * v, .05 + .035 * v) for v in (0, 1)] for u in (0, .33, .66, 1)]), 'white', two=True)
def pendant(L=2.3, m='navy', r=.2): return cat([lathe([(r, 0), (r * .94, .045), (r * .5, .14), (.035, .175), (.03, .215), (0, .215)], 10, m, 60), lathe([(0, .17), (r * .5, .13), (r, 0)], 10, 'cream', 60), ball(.055, 'lamp:bulb', 6, 3, 1.5).at(0, 0, .09).tag(rnd()), beam((0, 0, .2), (0, 0, .2 + L), .014, .014, 'ink')])
def stool(r=.17, h=.44, m='sky', leg='slate'): return cat([lathe([(r * .94, 0), (r, .014), (r, .036), (r * .88, .055), (0, .055)], 10, m).at(z=h - .055)] + [beam((r * .45 * c, r * .45 * q, h - .05), (r * .92 * c, r * .92 * q, 0), .024, .024, leg) for c, q in ((.7, .7), (-.7, .7), (-.7, -.7), (.7, -.7))] + [beam((r * .72 * math.cos(a), r * .72 * math.sin(a), h * .4), (r * .72 * math.cos(a + math.pi / 2), r * .72 * math.sin(a + math.pi / 2), h * .4), .016, .016, leg) for a, h in zip(np.arange(4) * math.pi / 2 + math.pi / 4, (h, h * 1.16, h, h * 1.16))])
def bag(m='navy', w=.4): return cat([puff(w, .15, .3, m, 3, 4.5, .1), box(w * .8, .012, .13, m, .005, True).at(0, -.074, .06), tube([(-.08, 0, .28), (-.07, 0, .36), (.07, 0, .36), (.08, 0, .28)], .011, 5, 'umber'), box(.03, .014, .02, 'gold', .003, True).at(0, -.082, .15)])
def book(w=.15, d=.21, h=.022, m='azure'): return box(w, d, h, m, .002, fm={'f': 'paper', 'r': 'paper', 'k': 'paper'}, hl=False)
def paper(m='white', w=.21, d=.29): return flat(w, d, m, .8).at(z=.0025)

# ---------- 门窗、窗帘 ----------
def win(w, h, cols=2, rows=(.62,), fr='white', bar=.055, set_=.12, dp=.07, glass=True, sill=True, sillm='white'):
    """窗：框、竖梃、横档、玻璃、室内窗台。原点在洞口底边中点、内墙面上，往 +Y 是室外。"""
    y = set_; o = [beam((-w/2, y, bar/2), (w/2, y, bar/2), dp - .008, bar, fr), beam((-w/2, y, h - bar/2), (w/2, y, h - bar/2), dp - .008, bar, fr)] + [beam((x, y, 0), (x, y, h), bar, dp, fr, (0, 1, 0)) for x in (-w/2 + bar/2, w/2 - bar/2)]
    for i in range(1, cols): x = -w/2 + w * i / cols; o.append(beam((x, y, bar), (x, y, h - bar), bar * .8, dp * .8, fr, (0, 1, 0)))
    for q in rows: o.append(beam((-w/2, y, h * q), (w/2, y, h * q), dp * .7, bar * .7, fr))
    if glass:
        for i in range(cols): o.append(quad(w / cols, h, 'glass:pane').at(-w/2 + w * (i + .5) / cols, y + .01, 0))
    if sill: o.append(box(w + .12, set_ + .07, .035, sillm, .01, True).at(0, set_ / 2 - .035, -.03))
    return cat(o)
def curtain(w, h, folds, amp=.045, m='peach', tie=None, side=0, rows=6, seed=0):
    """布帘：上沿挂在 z=h。tie 是束腰高度比例，side 是束向哪一侧（-1 左、1 右）。摆动量写进顶点色 G。"""
    nu = folds * 4 + 1; u = np.linspace(0, 1, nu); v = np.linspace(0, 1, rows); P3 = np.zeros((nu, rows, 3)); ph = rnd(0, 6)
    for j, q in enumerate(v):
        wd = 1.; cx = 0.
        if tie is not None: d = (q - tie); wd = .34 + .66 * min(1, (abs(d) / (1 - tie if d > 0 else tie)) ** (1.2 if d > 0 else .8) * (1. if d > 0 else .62)); cx = side * w * (1 - wd) / 2
        a = amp * (1.15 - .45 * q) * (1.25 - .25 * wd); P3[:, j, 0] = cx + (u - .5) * w * wd; P3[:, j, 1] = -a * np.sin(u * folds * math.tau + ph + .3 * np.sin(q * 3 + u * 5)); P3[:, j, 2] = h * q
    fold = P3[:, :, 1] / (amp * 1.2); t = np.clip(.5 + .42 * -fold, 0, 1); g = np.broadcast_to(((1 - v) ** 1.4 * .8)[None], (nu, rows)); s = surf(P3, m, t=t, g=g, flip=False)
    s = _face(s, (0, -1, 0))
    if tie is None: return s
    wd = .34; a = amp * (1.15 - .45 * tie) * (1.25 - .25 * wd); E = circ(1, 14) * [w * wd / 2 + .006, a + .003]; x = side * w * (1 - wd) / 2; zt = h * tie  # 束带贴着帘子绕一圈，再挂到墙上的小钩
    return s + (loft([ring3(E, -.022), ring3(E * 1.05, 0), ring3(E, .022)], m) + tube([(side * w * wd * .46, a * .5, 0), (side * (w * wd / 2 + .03), .06, .02), (side * (w * wd / 2 + .035), .1, .05)], .008, 5, m)).at(x, 0, zt)
def _face(s, d): return s if (s.n.reshape(-1, 3) @ np.array(d, float)).mean() > 0 else s.back()
def rail(w, m='brass', r=.014): return cat([tube([(-w/2, 0, 0), (w/2, 0, 0)], r, 6, m, caps=True)] + [ball(r * 2., m, 7, 5).at(x, 0, 0) for x in (-w/2, w/2)] + [beam((x, 0, 0), (x, .1, 0), .015, .015, m) for x in (-w * .42, w * .42)])
def blinds(w, h, drop, m='white', n=None):
    """百叶：drop 是放下的长度。"""
    n = n or max(3, int(drop / .055)); o = [box(w, .045, .04, 'silver', .006, True).at(0, 0, h - .04)]
    for i in range(n): z = h - .06 - i * drop / n; c = .018; o.append(S(*_slat(w, z, c), U(m).mat))
    return cat(o + [beam((x, -.012, h - .05 - drop), (x, -.012, h - .03), .005, .005, 'grey') for x in (-w * .36, w * .36)] + [box(w, .03, .022, 'silver', .005, True).at(0, 0, h - .075 - drop), beam((w * .46, -.02, h - .05), (w * .46, -.02, h - .6), .006, .006, 'white')])
def _slat(w, z, c):
    p = np.array([[(-w/2, -c, z + c * .75), (w/2, -c, z + c * .75), (w/2, c, z - c * .75)], [(-w/2, -c, z + c * .75), (w/2, c, z - c * .75), (-w/2, c, z - c * .75)]]); p = np.concatenate([p, p[:, ::-1]]); n = np.array([[(0, .6, .8)] * 3] * 2 + [[(0, -.6, -.8)] * 3] * 2); t = np.array([[.95] * 3] * 2 + [[.55] * 3] * 2); return p, n, uvof('white', t, t, 1, 1, t)
def door_frame(w, h, m='tr:honey', dep=.24, bw=.09):
    """门套：两边立框和上槛，包住墙厚。原点在门槛中点。"""
    return cat([box(bw, dep + .06, h + bw, m, .008).at(s * (w + bw) / 2, 0, 0) for s in (-1, 1)] + [box(w, dep + .06, bw, m, .008, True).at(0, 0, h), box(w, dep, .012, 'silver', .004)]).hung()
def slide_door(w=1.24, h=2.08, m='tr:honey', panel='tr:whitew', glassz=(1.1, 1.85), handle=-1, sign=None):
    """推拉门扇：外框、上半玻璃、下半嵌板、凹拉手，两面都建。"""
    t = .04; st = .1; z0, z1 = glassz; o = [box(st, t, h, m, .006, True).at(s * (w - st) / 2) for s in (-1, 1)] + [box(w - 2 * st, t, zz, m, .006, True).at(0, 0, z) for z, zz in ((0, .16), (z0 - .1, .1), (z1, h - z1))]
    for y, rz in ((-t * .22, 0), (t * .22, 180)): o.append(quad(w - 2 * st, z0 - .26, panel).at(0, y, .16, rz)); o.append(quad(w - 2 * st, z1 - z0, 'glass:pane').at(0, y, z0, rz))
    for y in (-t / 2 - .004, t / 2 + .004): o += [box(.045, .008, .16, 'gun', .003, True).at(handle * (w - st) / 2, y, 1.0)]
    if sign: o.append(card(sign, .34).at(0, -t * .24, z1 - .22) + quad(.34, .34 * aspect(sign), 'paper').at(0, -t * .24, z1 - .22, 180))
    return cat(o)

# ---------- 墙上的零碎 ----------
def clock_face(r=.17): return up(prism(circ(r, 20), .035, 'navy', .008, False, 'pr:clock') + lathe([(.006, .03), (.006, .054)], 5, 'navy'))
def clock_hand(L, w, m='navy', y=-.045): return beam((0, y, -L * .18), (0, y, L), w, .006, m, (0, 1, 0), True)
def add_clock(R, side, a, z, r=.17, tag='', off=0.):
    """墙钟和两根会走的针，针的转轴在钟心。"""
    R.hang(clock_face(r), side, a, z, off); w = R.wall_at(side, a, z, off); ax = {'N': (0, 0, -1), 'S': (0, 0, 1), 'E': (-1, 0, 0), 'W': (1, 0, 0)}[side]
    for n, L, wd, y, sec, a0 in (('ClockHour', r * .5, r * .075, -.042, 43200, 110), ('ClockMin', r * .74, r * .05, -.05, 3600, 270)): h = clock_hand(L, wd, 'navy', y).at(ry=a0) + (up(cyl(r * .07, .012, 'red', 8, .002)).at(0, -.046, 0) if n == 'ClockMin' else cat([])); R.mover(n + tag, h, (w['x'], w['y'], z), 'turn', ax, 360, sec, 'loop', rz=w['rz'])
def socket(): return box(.075, .012, .115, 'white', .004, True, fm={'k': None}).at(0, -.006, 0) + cat([box(.012, .004, .018, 'dark', 0, True).at(x, -.013, z) for x in (-.014, .014) for z in (.03, .068)])
def switch(n=2): return box(.05 * n + .02, .012, .11, 'white', .004, True, fm={'k': None}).at(0, -.006, 0) + cat([box(.036, .01, .06, 'cream', .003, True).at((i - (n - 1) / 2) * .046, -.014, .025) for i in range(n)])
def exit_sign(w=.42): return box(w + .04, .05, w * .34 + .03, 'white', .006, True, fm={'k': None}).at(0, -.025, 0) + quad(w, w * .34, 'sg:exit').at(0, -.052, .015).tag(rnd())
def speaker_box(w=.24, h=.34, d=.2, m='white', g='dark'): return box(w, d, h, m, .012, True).at(0, -d/2, 0) + quad(w * .84, h * .86, g).at(0, -d - .002, h * .07) + up(lathe([(.0, 0), (w * .14, .004), (w * .3, .016), (w * .34, .012)][::-1], 12, 'slate')).at(0, -d - .004, h * .34) 
def tube_light(L=1.2, w=.16): return box(L, w, .05, 'wall:white', .012, True).at(z=-.05) + cat([box(L - .06, .035, .03, 'lamp:bulbw', .008, True).at(0, y, -.08) for y in (-.04, .04)]).tag(rnd())
def panel_light(w=1.2, d=.3): return cat([beam((-w/2, y, -.012), (w/2, y, -.012), .03, .024, 'wall:silver') for y in (-d/2, d/2)] + [beam((x, -d/2, -.012), (x, d/2, -.012), .03, .024, 'wall:silver') for x in (-w/2, w/2)] + [flat(w - .03, d - .03, 'lamp:bulbw').at(z=-.008, rx=180).tag(rnd())])

# ---------- 植物 ----------
def pot(r=.16, h=.28, m='brick', n=11): return lathe([(r * .72, 0), (r * .96, h * .9), (r * 1.04, h * .9), (r * 1.04, h), (r * .92, h), (r * .88, h * .84), (0, h * .86)], n, m) + lathe([(r * .885, h * .862), (0, h * .875)], n, 'umber')
def plant_leafy(h=1.1, n=16, L=.42, W=.17, m=('leaf', 'leafd', 'leafl'), r=.16, pm='brick', ph=.28):
    o = [pot(r, ph, pm)]
    for i in range(n): a = i * 137.5; q = i / n; z = ph * .85 + (h - ph) * q * .55; k = 1 - .35 * abs(q - .4); o.append(leaf(L * k * rnd(.85, 1.1), W * k, rnd(.32, .5), m[i % len(m)], 3, 78 - 40 * (1 - q)).at(.02 * math.cos(math.radians(a)), .02 * math.sin(math.radians(a)), z, a).sway(ph, h + .2, .5)); o.append(beam((0, 0, ph * .8), (.02 * math.cos(math.radians(a)), .02 * math.sin(math.radians(a)), z + .01), .01, .01, 'leafd'))
    return cat(o)
def plant_blade(h=.7, n=8, r=.13, pm='white', ph=.22):
    o = [pot(r, ph, pm)]
    for i in range(n): a = i * 137.5; H = h * rnd(.65, 1) - ph; w = .05; P3 = np.array([[(s * w * math.sin(math.pi * min(1, q * .8 + .18)) , .012 * abs(s) + .05 * q * q, H * q) for q in (0, .35, .7, 1)] for s in (-1, 0, 1)]); P3[:, -1, 0] *= .1; o.append(surf(P3, 'leafd' if i % 2 else 'leaf', t=np.array([1, .3, 1.])[:, None], two=True).at(r * .45 * math.cos(math.radians(a)) * (i > 0), r * .45 * math.sin(math.radians(a)) * (i > 0), ph * .84, a + 90, rx=-rnd(2, 10)))
    return cat(o)
def tree_indoor(h=3., seed=0, crown=1., n=150, pm='white'):
    """室内大树：弯曲树干加几丛叶子，每片叶子是对折的菱形。"""
    o = [prism(rrect(.7, .7, .1, 2), .5, pm, .015, cap='umber'), tube(curve([(0, 0, .45), (.05, .02, h * .3), (-.03, .03, h * .52), (.04, 0, h * .72)], 3), np.linspace(.055, .03, 10), 7, 'umber')]; C = [(0, 0, h * .82, .62), (.42, .1, h * .7, .42), (-.4, .16, h * .72, .44), (.08, -.4, h * .68, .42), (-.08, .42, h * .74, .4)]
    for x, y, z, r in C[1:]: o.append(tube([(0, 0, h * .5), (x * .6 * crown, y * .6 * crown, z - .1)], [.026, .014], 5, 'umber'))
    P3, NN, UV, MM = [], [], [], []
    for i in range(n):
        x, y, z, r = C[i % len(C)]; v = np.array([rnd(-1, 1), rnd(-1, 1), rnd(-1, 1)]); v /= max(np.linalg.norm(v), .2); c = np.array([x * crown, y * crown, z]) + v * r * crown * rnd(.62, 1) * [1, 1, .72]; d = v + np.array([rnd(-.5, .5), rnd(-.5, .5), rnd(-.9, .1)]); d /= np.linalg.norm(d); sd = np.cross(d, v + [0, 0, .3]); sd /= max(np.linalg.norm(sd), 1e-6); nr = np.cross(sd, d); nr *= np.sign(nr @ v) or 1; L, w = rnd(.2, .3), rnd(.05, .075); a, b = c - d * L / 2, c + d * L / 2; m = pick(['leaf', 'leaf', 'leafd', 'leafl']); src = U(m)
        for s in (-1, 1): e = c + sd * w * s + nr * .025; t3 = np.array([a, b, e]); nn = nr * .8 + v * .6; nn /= np.linalg.norm(nn); P3 += [t3, t3[::-1]]; NN += [np.repeat([nn], 3, 0), np.repeat([-nn], 3, 0)]; q = uvof(m, [0, 0, 0], [0, 0, 0], 1, 1, [.9, .45, .75] if s > 0 else [.7, .3, .5]); UV += [q, q[::-1]]; MM += [src.mat] * 2
    lv = S(np.array(P3), np.array(NN), np.array(UV), np.array(MM)); c = np.cross(lv.p[:, 1] - lv.p[:, 0], lv.p[:, 2] - lv.p[:, 0]); w = (c * lv.n[:, 0]).sum(1) < 0; lv.p[w] = lv.p[w][:, ::-1]; lv.uv[w] = lv.uv[w][:, ::-1]; return cat(o + [lv.sway(h * .45, h, .4)])
def vine(L=.7, n=9, m=('leaf', 'leafl')): p = [(.03 * math.sin(i * 1.7), -.03 - .02 * math.cos(i), -L * i / 6) for i in range(7)]; return tube(p, .005, 4, 'leafd') + cat([skylit(quad(.1, .1, 'cut:ivy').two().at(ry=rnd(125, 235)).at(*[np.interp((i + .5) / n, np.linspace(0, 1, 7), np.array(p)[:, j]) for j in range(3)], rnd(-50, 50), rnd(8, 40))) for i in range(n)]).sway(-L, 0, 0)
def bouquet(r=.3, n=34, ms=('bloom1', 'bloom2', 'bloom3'), h=.27, s=.17, lm='leafd', nl=8, ky=1., pn=3):
    """一大捧花：先做一团叶子，再往它的表面一朵朵贴花片，边上垂几片长叶。原点在花球底部。"""
    from mathutils.bvhtree import BVHTree
    b = puff(r * 1.86, r * 1.74 * ky, h * 1.95, lm, pn, 2.2, .35); T = BVHTree.FromPolygons(b.p.reshape(-1, 3).tolist(), np.arange(len(b) * 3).reshape(-1, 3).tolist(), all_triangles=True); lo, hi = b.box(); c = (lo + hi) / 2; c[2] = lo[2] + (hi[2] - lo[2]) * .4; o = [b]; on = {}
    for i in range(n):
        a, e = math.radians(i * 137.5), math.radians(-16 + 102 * (i / n) ** .9); d = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a) * ky, math.sin(e)]); d /= np.linalg.norm(d); hit, nn, fi, _ = T.ray_cast(tuple(c + d * 2), tuple(-d)); kk = tuple(np.round(nn, 2)); on[kk] = on.get(kk, 0) + 1; nn = np.array(nn); nn = nn if nn @ d > 0 else -nn; q = np.array(hit) + nn * (.0006 + .0016 * on[kk])
        o.append(quad(s, s, 'cut:' + ms[(i * 2 + i // 5) % len(ms)]).at(0, 0, -s / 2).at(ry=rnd(0, 72)).at(*q, math.degrees(math.atan2(nn[1], nn[0])) + 90, -math.degrees(math.asin(np.clip(nn[2], -1, 1)))))
    return cat(o + [leaf(r * .75, r * .26, .75, ('leaf', 'leafl')[i % 2], 3, 28).at(r * .62 * math.cos(i * .785), r * .6 * ky * math.sin(i * .785), h * .32, i * 45) for i in range(nl)])
def petals(pts, m='sakura'): return cat([leaf(.045, .035, .1, m, 2, 12, .1, False).at(x, y, .004, rnd(0, 360)) for x, y in pts])

# ---------- 布艺 ----------
def sofa(w=1.9, d=.85, m='teal', legs='umber', arm=.18):
    n = 2; sw = (w - 2 * arm) / n; o = [box(w - .06, d - .1, .2, m, .03, True).at(0, .02, .12)] + [puff(sw - .01, d - .2, .2, m, 4, 4.5).at(-w/2 + arm + sw * (i + .5), -.06, .28) for i in range(n)] + [puff(sw - .02, .24, .46, m, 4, 4.).at(-w/2 + arm + sw * (i + .5), d/2 - .16, .4, rx=-10) for i in range(n)] + [puff(arm + .02, d - .02, .5, m, 4, 5., .1).at(s * (w - arm) / 2, 0, .13) for s in (-1, 1)] + [box(w - .04, .14, .66, m, .04, True).at(0, d/2 - .07, .13)]
    return cat(o + [cyl(.022, .13, legs, 7, .002).at(x, y) for x in (-w/2 + .1, w/2 - .1) for y in (-d/2 + .1, d/2 - .1)])
def cushion(w=.4, m='amber', k=.16, n=7):
    """方靠垫：四边略收、四角捏尖、中间鼓。平放，原点在底面中心。"""
    g = np.linspace(-1, 1, n); A, B = np.meshgrid(g, g, indexing='ij'); f = ((1 - np.abs(A) ** 2.6) * (1 - np.abs(B) ** 2.6)) ** .52; X, Y = w / 2 * A * (1 - .07 * (1 - B ** 2)), w / 2 * B * (1 - .07 * (1 - A ** 2))
    return surf(np.stack([X, Y, k / 2 * (1 + f)], -1), m, t=.45 + .45 * f) + surf(np.stack([X, Y, k / 2 * (1 - f)], -1), m, t=.45 - .3 * f, flip=True)
def skylit(s, k=.4):
    """花叶的法线大多朝上：正反两面都亮，不会一转身就整片变暗。"""
    n = np.cross(s.p[:, 1] - s.p[:, 0], s.p[:, 2] - s.p[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12); n = n * k + [0, 0, 1.]; s.n = np.repeat((n / np.linalg.norm(n, axis=1, keepdims=True))[:, None], 3, 1); return s
def coil(m='ink', r=.1, w=2, th=.0065):
    """一卷线，挂在 z=0 的钩子上，贴墙那面在 y=0。"""
    return cat([tube([((r + .0045 * i) * .82 * math.cos(a) + .004 * i, -.012 - .0137 * i, -r * 1.05 + (r + .0045 * i) * 1.05 * math.sin(a)) for a in np.arange(13) * math.tau / 13], th, 5, m, True) for i in range(w)] + [tube([(0, 0, .004), (0, -.05, .002), (0, -.055, .02)], .006, 5, 'chrome')])
def kettle(m='chrome'): return cat([lathe([(.075, 0), (.082, .03), (.066, .15), (.03, .17), (0, .172)], 12, m, vm='n' if m == 'chrome' else 'h'), tube([(-.07, 0, .14), (-.115, 0, .13), (-.115, 0, .05), (-.078, 0, .035)], .01, 5, 'ink'), tube([(.062, 0, .1), (.105, 0, .15)], [.014, .008], 6, m), ball(.012, 'ink', 6, 4).at(0, 0, .178)])
def tin_can(): return lathe([(.036, 0), (.036, .1), (.033, .1), (.033, .01), (0, .01)], 11, 'silver') + cat([tube([(.012 * math.cos(a), .012 * math.sin(a), .012), (.03 * math.cos(a), .03 * math.sin(a), rnd(.15, .19))], .0045, 5, m, caps=True) for a, m in ((.3, 'red'), (1.8, 'azure'), (3.4, 'amber'), (4.9, 'green'))])
def crumple(r=.035, m='white'): return lump(r, m, .85, 1.7)
def power_strip(L=.32, plugs=('ink', 'ink', 'white')):
    o = [box(L, .052, .036, 'white', .005)]
    for i, m in enumerate(plugs): x = -L / 2 + .05 + i * .075; o += [box(.036, .034, .03, m, .004, True).at(x, 0, .035), tube([(x, 0, .06), (x, -.02, .085), (x + .01, -.07, .05), (x + .02, -.11, .008)], .0055, 4, m)]
    return cat(o + [box(.02, .03, .006, 'red', 0, True).at(L / 2 - .028, 0, .036)])
def slippers(m='sakura'): return cat([(prism(blob([(-.035, -.1), (.035, -.1), (.045, .0), (.035, .11), (-.03, .115), (-.04, .0)], 2), .018, 'cream', .003) + surf(np.array([[(.047 * math.cos(a), y, .016 + h * math.sin(a)) for y, h in ((-.105, .012), (-.05, .05), (.01, .06))] for a in np.linspace(math.pi, 0, 5)]), m, two=True)).at(s * .058, rnd(-.02, .02), 0, s * -5 + rnd(-6, 6)) for s in (-1, 1)])
def bean_grid(r=.47, nu=21):
    """懒人沙发的曲面网格：正面朝 -Y，坐垫塌下去、背后鼓起来，尖顶在背上。"""
    F = [(1.02, 0), (1.20, .10), (1.25, .30), (1.15, .50), (.93, .60), (.68, .61), (.46, .74), (.27, 1.06), (.11, 1.38), (0, 1.45)]; S_ = [(.74, 0), (.91, .12), (.97, .34), (.91, .57), (.77, .74), (.60, .87), (.43, 1.01), (.27, 1.20), (.12, 1.40), (0, 1.45)]; B = [(.36, 0), (.51, .14), (.58, .38), (.56, .64), (.49, .87), (.40, 1.05), (.31, 1.20), (.21, 1.33), (.10, 1.43), (0, 1.45)]
    F, S_, B = map(np.array, (F, S_, B)); P = np.zeros((nu, 10, 3))
    for i, a in enumerate(np.linspace(0, math.tau, nu)):
        c = math.sin(a); q = F if c < 0 else B; w = c * c; p = S_ * (1 - w) + q * w; k = 1 + .022 * np.sin(5 * a + np.arange(10) * .9) * (np.arange(10) < 8); P[i] = np.stack([p[:, 0] * k * math.cos(a), p[:, 0] * k * math.sin(a) + .42, p[:, 1]], 1) * r
    P[-1] = P[0]; return P
def beanbag(m='sky', r=.47):
    P = bean_grid(r); return surf(P, m, t=np.array([.1, .25, .45, .7, .85, .8, .82, .9, .97, 1.])[None]) + box(.05, .014, .03, 'white', .002, True).at(0, r * .985, r * .4)
def bean_blanket(r=.47, m='cloth:rose', m2='cloth:white', i0=14, i1=22, j1=8):
    """搭在懒人沙发上的毯子：贴着沙发的曲面往外让一点，下摆拖在地上。i0–i1 是绕一圈的起止格。"""
    P = bean_grid(r); I = np.arange(i0, i1) % 20; G = P[I, :j1]; du, dv = (P[(I + 1) % 20] - P[(I - 1) % 20])[:, :j1], np.gradient(P, axis=1)[I, :j1]; N = np.cross(du, dv); N /= np.linalg.norm(N, axis=-1, keepdims=True); n = len(I); k = np.arange(n)[:, None]; G = G + N * (.014 + .006 * np.sin(k * 2.1 + np.arange(j1)[None] * 1.7))[..., None]; D = N[:, 0] * [1, 1, 0]; D /= np.linalg.norm(D, axis=1, keepdims=True); G[:, 0, 2] = .035
    sk = G[:, 0] + D * (.05 + .02 * np.sin(k * 1.9)); sk[:, 2] = .012; s2 = sk + D * .1; s2[:, 2] = .009; G = np.concatenate([s2[:, None], sk[:, None], G], 1); t = np.array([.92, .5] * 9)[:G.shape[1]][None]; o = surf(G, m, t=t); q = surf(G, m2, t=t); c = np.arange(len(o)) // (2 * (G.shape[1] - 1)) % 2 == 1; o.uv = np.where(c[:, None, None], q.uv, o.uv); return o.two()
def office_chair(m='navy', arms=False, rz=0):
    o = [puff(.46, .46, .09, m, 3, 4.).at(0, 0, .43), puff(.42, .08, .5, m, 3, 4.).at(0, .23, .56, rx=-8), beam((0, .2, .47), (0, .27, .72), .06, .02, 'dark'), tube([(0, 0, .12), (0, 0, .44)], .025, 7, 'chrome')]
    for i in range(5): a = i * 72 + 18; c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); o += [beam((0, 0, .11), (.27 * c, .27 * s, .07), .045, .03, 'dark'), up(cyl(.03, .03, 'ink', 8, .004, True)).at(.27 * c, .27 * s, .032, a)]
    if arms: o += [tube([(s * .23, -.05, .46), (s * .27, -.05, .64), (s * .27, .12, .64)], .014, 5, 'dark') for s in (-1, 1)]
    return cat(o)
def fold_chair(m='azure', open_=True):
    if not open_: return cat([box(.44, .035, .8, m, .01), tube([(-.21, .03, 0), (-.21, .03, .84), (.21, .03, .84), (.21, .03, 0)], .012, 5, 'steel')])
    o = [box(.4, .38, .028, m, .01, True).at(0, 0, .42), box(.4, .024, .2, m, .008, True).at(0, .2, .62, rx=-10)]
    for s in (-1, 1): o += [tube([(s * .205, -.21, 0), (s * .205, .17, .47), (s * .205, .235, .84)], .011, 5, 'steel'), tube([(s * .19, .23, 0), (s * .19, -.14, .43)], .011, 5, 'steel')]
    return cat(o + [tube([(-.205, .235, .84), (.205, .235, .84)], .011, 5, 'steel'), beam((-.19, .19, .07), (.19, .19, .07), .012, .012, 'steel')])
def carton(m, w=.46, d=.34, h=.3, open_=False): return box(w, d, h, 'tan', .006, fm={'f': m, 'k': m, 't': 'sand'}, hl=False) + flat(w * .98, .05, 'sand').at(0, 0, h + .002)
def shelf_unit(w, d, h, n, m='tr:honey', back='tr:honey', t=.024):
    """开放书架：两块侧板、n 层板、背板。返回模型和每层顶面高度。"""
    zs = [.07 + (h - .07 - t) * i / n for i in range(n + 1)]; o = [box(t, d, h, m, .005).at(s * (w - t) / 2) for s in (-1, 1)] + [box(w - 2 * t, d - .01, t, m, .004, True, fm={'k': None, 'l': None, 'r': None}).at(0, .003, z) for z in zs] + [quad(w - 2 * t, h - .07, back).at(0, d/2 - .008, .07), box(w - 2 * t, .015, .07, m, .003).at(0, -d/2 + .03)]
    return cat(o), [z + t for z in zs[:-1]]
def books(L, h=.24, d=.17, src='pr:spines', part=None):
    """一排书：正面用书脊图，露出书口。part=(起,止) 取书脊图的一段。"""
    s = U(src); 
    if part: r = s.r; s = K.Src(K.MNAME[s.mat], 'pr', [r[0] + (r[2] - r[0]) * part[0], r[1], r[0] + (r[2] - r[0]) * part[1], r[3]])
    return box(L, d, h, 'paper', 0, fm={'f': s, 'l': 'navy', 'r': 'amber'})
def bulletin(w, h, m='tan', fr='honey'): return framed(m, w, h, fr, .035, .03)
def extinguisher(): return cat([lathe([(.07, 0), (.075, .02), (.075, .36), (.05, .43), (.022, .45), (.022, .48), (0, .48)], 12, 'glossred', vm='h'), box(.05, .11, .02, 'ink', .004, True).at(0, -.03, .49), tube(curve([(.0, .015, .5), (.085, .02, .42), (.082, 0, .2)], 4), .01, 5, 'ink'), quad(.075, .1, 'white').at(0, -.0765, .18)])
def bucket(r=.2, h=.36, m='azure', band='white', fill=None): return lathe([(r * .8, 0), (r, h), (r * 1.06, h), (r * 1.06, h * .95), (r * 1.0, h * .95)], 16, m) + lathe([(r * 1.0, h), (r * .92, h * .95), (r * .84, h * .3), (0, h * .28)] if not fill else [(r * 1.0, h), (r * .95, h * .82), (0, h * .84)], 16, fill or m) + tube([(r * 1.02 * math.cos(a), r * 1.02 * math.sin(a), h * .9 + .16 * math.sin(a) * 0) for a in np.linspace(0, math.pi, 7)], .008, 4, 'silver')
def wisp(h, w, amp, ph, k=9):
    """一缕热气：两头收尖、左右轻轻摆的窄带，中间叠一条更窄的，边缘就显得淡。"""
    o = []
    for kw, off, a, b in ((1., 0., 0., 1.), (.45, .004, .1, .86)): t = np.linspace(a, b, k); u = (t - a) / (b - a); cx = amp * np.sin(ph + t * 5.) * (.25 + .75 * t); cy = amp * .5 * np.cos(ph + t * 3.2) * t + off; ww = w * kw * np.sin(np.clip(u, 0, 1) * math.pi) ** .75 * (1 - .25 * u) / 2; o.append(surf(np.stack([np.stack([cx + q * ww, cy, t * h], 1) for q in (-1, 1)], 0), 'haze:white', t=.9, two=True))
    return cat(o)
def steam(k=1.): return cat([wisp(H * k, .1 * k, .05 * k, p).at(.075 * k * math.cos(a), .075 * k * math.sin(a), z * k, math.degrees(a) + 60) for H, z, p, a in ((.6, 0, .3, .4), (.45, .015, 2.2, 2.5), (.33, .04, 4.1, 4.6))])

# ---------- 两间部室共用 ----------
def fairy(a, b, drop, n, r=.024):
    """一串小灯：电线下垂，每 30 来厘米一颗。"""
    P = sag(a, b, drop, 11); t = np.linspace(0, 1, 11); o = [tube(P, .004, 3, 'ink')]
    for i in range(n): q = (i + .5) / n; p = [np.interp(q, t, P[:, j]) for j in range(3)]; o.append((lathe([(.009, .012), (.009, .034), (0, .034)], 5, 'ink') + ball(r, 'lamp:bulb', 6, 4, 1.15).tag(rnd())).at(p[0], p[1], p[2] - .034))
    return cat(o)
def bunting(a, b, drop, n, w=.2, h=.24, ms=('sakura', 'sky', 'lemon', 'mint', 'coral')):
    P = sag(a, b, drop, 13); t = np.linspace(0, 1, 13); o = [tube(P, .004, 3, 'white')]
    for i in range(n): q0, q1 = (i + .1) / n, (i + .9) / n; u, v = ([np.interp(q, t, P[:, j]) for j in range(3)] for q in (q0, q1)); c = [(u[j] + v[j]) / 2 for j in range(3)]; o.append(tri3([u, [c[0], c[1], c[2] - h], v], ms[i % len(ms)], (.8, .15, .8)))
    return cat(o)
def jacket(m='navy', tie='red'):
    """挂在钩子上的校服外套，原点在挂钩处。"""
    b = cat([puff(.4, .13, .6, m, 4, 3.2).at(0, -.085, -.66)] + [puff(.12, .11, .52, m, 3, 2.8).at(s * .2, -.085, -.62, 0, 0, s * -7) for s in (-1, 1)] + [quad4([(-.055, -.1425, -.12), (0, -.1535, -.3), (.055, -.1425, -.12), (0, -.122, -.07)], 'white'), box(.05, .02, .034, tie, .006, True).at(0, -.151, -.17)] + [ball(.009, 'gold', 5, 4).at(.0, -.152, z) for z in (-.38, -.47)] + [box(.09, .006, .012, 'dark', 0, True).at(s * .1, -.15, -.5) for s in (-1, 1)]); return b
def sheen(s, m, t0=.22, t1=.8, d=(.35, .94)):
    """给朝上的大面重新按斜向渐变取色，漆面看着有光泽。"""
    q = s.n[..., 2].min(1) > .9; v = s.p[q][..., 0] * d[0] + s.p[q][..., 1] * d[1]; t = (v - v.min()) / (np.ptp(v) or 1.); s.uv[q] = uvof(m, t, t, 1, 1, t0 + (t1 - t0) * t); return s
def blob(P, k=3):
    """过这些点的光滑闭合轮廓，逆时针。"""
    P = np.asarray(P, float); n = len(P); o = []
    for i in range(n):
        a, b, c, d = (P[(i + j) % n] for j in (-1, 0, 1, 2)); o += [.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for t in np.linspace(0, 1, k, endpoint=False)]
    o = np.array(o); return o if np.dot(o[:, 0], np.roll(o[:, 1], -1)) > np.dot(o[:, 1], np.roll(o[:, 0], -1)) else o[::-1]
def tri3(p, m, t=(.9, .9, .3), two=True): p = np.array([p], float); n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); n /= np.linalg.norm(n); s = S(p, np.repeat(n[:, None], 3, 1), uvof(m, [[0, 1, .5]], [[1, 1, 0]], 1, 1, [list(t)]), U(m).mat); return s.two() if two else s
def heap(n, w, d, r, z0=0., tries=70):
    """把 n 个球一个个放进筐里：每个都落到能放下的最低处，挨着下面的球。返回球心。"""
    P = []; q = r * .965
    for _ in range(n):
        best = None
        for _ in range(tries):
            x, y = rnd(-w / 2 + r, w / 2 - r), rnd(-d / 2 + r, d / 2 - r); z = z0 + q
            for a, b, c in P: e = 4 * q * q - (x - a) ** 2 - (y - b) ** 2; z = max(z, c + math.sqrt(e)) if e > 0 else z
            if best is None or z < best[2]: best = (x, y, z)
        P.append(best)
    return P
def plush_whale(L=.42, m='navy', belly='ice'):
    """鲸鱼抱枕：圆身子、浅肚皮、翘尾巴，头朝 -Y。"""
    o = [puff(L * .6, L * .84, L * .5, m, 4, 2.3).at(0, 0, 0), puff(L * .5, L * .62, L * .3, belly, 3, 2.3).at(0, -L * .125, -.004)]; T = [(0, L * .36, L * .22), (0, L * .5, L * .3), (0, L * .56, L * .46)]; o.append(tube(curve(T, 3), np.linspace(L * .13, L * .05, 7), 7, m))
    for s in (-1, 1): o += [puff(L * .3, L * .17, L * .05, m, 2, 2.3).at(s * L * .13, L * .57, L * .44, s * 28, 0, -s * 14), puff(L * .22, L * .12, L * .04, m, 2, 2.3).at(s * L * .34, -L * .06, L * .1, -s * 24, 0, s * 26), ball(L * .034, 'ink', 6, 4).at(s * L * .235, -L * .255, L * .25), ball(L * .013, 'white', 5, 3).at(s * L * .252, -L * .278, L * .268)]
    return cat(o)
def radiator(w=1.8, h=.62):
    n = int(w / .085); return cat([box(.07, .1, h - .12, 'white', .015, True).at(-w/2 + .0425 + i * .085, 0, .1) for i in range(n)] + [beam((-w/2, 0, z), (w/2, 0, z), .06, .05, 'cream', caps=True) for z in (.16, h - .09)] + [box(.05, .14, .1, 'silver', .006).at(s * (w/2 - .2), 0, 0) for s in (-1, 1)] + [tube([(w/2, 0, .16), (w/2 + .1, 0, .16), (w/2 + .1, .0, 0)], .016, 6, 'silver'), cyl(.03, .05, 'red', 8, .006, True).at(w/2 + .1, 0, .16)])
def club_door(R, sign, m='tr:honey', panel='tr:whitew'):
    """部室的推拉门：门套、往走廊一侧滑开的门扇、门牌，和门外的一小段走廊。"""
    from kit import rect
    R.add(door_frame(1.2, 2.1, m)); R.mover('Door', slide_door(1.26, 2.1, m, panel, handle=-1, sign=sign), (0, -.178, .014), 'slide', (1, 0, 0), 1.14, .9, 'near'); R.col(-.64, -.2, 0, .64, -.1, 2.1, to='C_A_Door')
    X, y = 5., -1.64; R.floor([(rect(-X, y, X, -.12), 'tile')], feet=[], grid=1.5)
    R.add(cat([K.quad4([(b, y, z0), (a, y, z0), (a, y, z1), (b, y, z1)], 'wall:cream') for a, b, z0, z1 in ((-X, X, 0, .95), (-X, -1.0, .95, 2.6), (1.0, X, .95, 2.6), (-X, X, 2.6, 3.0))] + [K.quad4([(s * X, y, 0), (s * X, -.12, 0), (s * X, -.12, 3.0), (s * X, y, 3.0)][::-s], 'wall:cream') for s in (-1, 1)] + [K.quad4([(-X, -.12, 3.), (X, -.12, 3.), (X, y, 3.), (-X, y, 3.)], 'wall:white', t=.8)]).tag(10)); R.add(win(2.0, 1.65, 2, (.6,), 'white', .05, .06, .06).at(0, y, .95, 180)); K.vista(R, 'S', -14, 14, 8., -3.9, 14., off=1.8)
def note(m, w=.076, curl=.012):
    """便签：上边贴着，下边翘起来一点。"""
    z = np.array([w, w * .45, 0]); y = np.array([-.0015, -.003, -curl]); P3 = np.array([[(x, y[j], z[j]) for j in range(3)] for x in (-w / 2, w / 2)])[:, ::-1]; return _face(surf(P3, m), (0, -1, 0))
def globe(L=.6, r=.13, m='brass'): return cat([ball(r, 'lamp:bulb', 11, 8).at(0, 0, 0).tag(rnd()), lathe([(r * .55, r * .8), (r * .5, r * 1.05), (r * .2, r * 1.2), (0, r * 1.2)], 10, m, vm='n'), beam((0, 0, r * 1.1), (0, 0, r + L), .012, .012, 'ink'), lathe([(.012, r + L - .04), (.05, r + L - .025), (.055, r + L)], 9, m)])
