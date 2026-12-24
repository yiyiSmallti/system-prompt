"""石造正楼：60×16 米三层哥特式，正中 30 米钟楼，拱廊穿堂，两翼山墙门（西边是图书馆）。"""
import math
import numpy as np
from kit import *
from parts import *

T = 0.60                # 平台高度
F1, F2, F3 = 1.2, 4.7, 7.85     # 各层窗台（相对平台）
ST1, ST2, EAVE, PAR = 4.0, 7.35, 9.62, 10.8


def wing_bay(w, L, x0, x1, k, door=False, cx=None):
    """一个标准开间：三层窗加墙。"""
    cx = (x0+x1)/2 if cx is None else cx; s = L.stone; art = ('goth0', 'goth1', 'goth2', 'goth3')[k % 4]; a2 = ('goth3', 'goth2', 'goth0', 'goth1')[k % 4]
    if door:
        o, r, d = 1.05+.42, 1.25+.42*1.19*.72, .5; cell(w, x0, x1, 0, ST1, s, (cx, o, 0.0, 2.2, r, 9))
    else:
        cell(w, x0, x1, 0, ST1, s, (cx, .95, F1, F1+1.4, 1.1, 6)); w.add(goth2(L, .95, 1.4, 1.1, art), shift(cx, F1), b=float(np.random.default_rng(k*7+1).random()))
    cell(w, x0, x1, ST1, ST2, s, (cx, .95, F2, F2+1.35, 1.1, 6)); w.add(goth2(L, .95, 1.35, 1.1, a2), shift(cx, F2), b=float(np.random.default_rng(k*7+2).random()))
    # 三层一对小窗：把开间分成两半各开一个洞
    for sg in (-1, 1):
        c = cx+sg*.57; a, b = (x0, cx) if sg < 0 else (cx, x1); cell(w, a, b, ST2, EAVE, s, (c, .36, F3, F3+.85, .55, 5))
    w.add(pair(L, art=('lanc0', 'lanc1')[k % 2]), shift(cx, F3), b=float(np.random.default_rng(k*7+3).random()))


BUT = [(0, 1.0, .37), (.75, 1.0, .37), (.88, .9, .31), (3.6, .9, .31), (4.15, .66, .31), (6.9, .66, .31), (7.45, .44, .31), (9.35, .44, .31), (9.75, .34, .29), (PAR+.1, .34, .29)]


def eave_run(g, L, path, closed=False):
    """楼身四周的基座、两道腰线、檐口。path 逆时针（楼在左手）。"""
    z = lambda h: [(x, y, T+h) for x, y in path]; tr = L.t('plain', 3)
    g.sweep(z(0), (0, 0, 1), [(.18, 0), (.18, .62), (.02, .78)], L.t('plinth', 4), closed=closed)
    for h in (ST1-.09, ST2-.09): g.sweep(z(h), (0, 0, 1), [(0, 0), (.10, .02), (.16, .10), (.16, .17), (.0, .27)], tr, closed=closed)
    g.sweep(z(EAVE-.42), (0, 0, 1), [(.0, 0), (.05, 0), (.05, .42)], L.t('leaf', 1.6), closed=closed)
    g.sweep(z(EAVE), (0, 0, 1), [(.05, 0), (.14, .05), (.26, .20), (.30, .22), (.30, .36), (.16, .46), (.10, .46)], tr, closed=closed)


def parapet(w, L, x0, x1, y=EAVE+.46, z=.1, h=.62):
    """镂花女儿墙：四叶饰石板、压顶、垛口。"""
    tr = L.t('plain', 3); n = max(1, round((x1-x0)/1.13))
    w.box((x0, y, z-.24), (x1, y+h, z), tr, skip='yYxX', front={'Z': L.t('quatre', 4.8), 'z': tr}); w.box((x0, y+h, z-.32), (x1, y+h+.12, z+.07), tr, bevel=.03, skip='xX')
    for i in range(n):
        c = x0+(x1-x0)*(i+.5)/n; w.box((c-.33, y+h+.12, z-.27), (c+.33, y+h+.44, z+.02), tr, bevel=.03, skip='y'); w.box((c-.39, y+h+.44, z-.33), (c+.39, y+h+.53, z+.08), tr, bevel=.025, skip='')


def dormer(L, k=0):
    """屋面上的小老虎窗，墙面空间，原点在窗底中点。"""
    w = Geo(up=1); st, tr, sl = L.stone, L.t('plain', 3), L.slate; hw, h, ap = .72, 1.25, 2.25; o = lancet(0, .36, .25, .85, .5, 5)
    w.poly([(-hw, 0), (hw, 0), (hw, h), (0, ap), (-hw, h)], 0, st, [o]); w.rim(o, -.2, 0, tr, inward=True); w.poly(o, -.2, L.w(('lanc0', 'lanc1')[k % 2]), pic=(-.36, .25, .36, 1.35)); surround(w, L, .36, .25, .85, .5, 5, wide=.12, hood=False); w.box((-.55, .1, 0), (.55, .25, .1), tr, bevel=.025, skip='z')
    d = 2.6
    for s in (-1, 1):
        w.quads([[(s*hw, 0, 0), (s*hw, 0, -d), (s*hw, h, -d), (s*hw, h, 0)][::s]], st); e = [(s*(hw+.14), h-.19, .06), (s*(hw+.14), h-.19, -d), (0, ap+.02, -d), (0, ap+.02, .06)]; w.quads([e[::s]], sl)
    w.sweep([(hw+.16, h-.22, 0), (0, ap, 0), (-hw-.16, h-.22, 0)], (0, 0, 1), [(.13, -.12), (.13, .10), (0, .10), (0, 0)], tr); m = np.eye(4); m[:3, :3] = [[1, 0, 0], [0, 0, 1], [0, -1, 0]]; m[:3, 3] = (0, ap+.1, 0); w.add(finial(L, .55), m); w.tube([(0, ap+.06, -.05), (0, ap+.06, -d)], .07, 5, L.c('roofnavy'), caps=False); return w


def chimney(L):
    g = Geo(); st, tr = L.stone, L.t('plain', 3); a, b = .82, .42
    loft(g, [sq(0, 0, -1.6, a, b), sq(0, 0, 1.0, a, b), sq(0, 0, 1.12, a-.08, b-.08), sq(0, 0, 2.2, a-.08, b-.08), sq(0, 0, 2.3, a+.04, b+.04), sq(0, 0, 2.42, a+.10, b+.10), sq(0, 0, 2.54, a+.10, b+.10), sq(0, 0, 2.62, a-.02, b-.02)], [st, tr, st, tr, tr, tr, tr], cap_top=L.c('dim'))
    for x in (-.5, 0, .5): g.lathe([(.14, 2.6), (.13, 2.95), (.16, 3.0), (.16, 3.08), (.12, 3.1), (.1, 3.04)], (x, 0, 0), 8, L.c('terra'))
    return g


def gable_wing(g, L, cx, front, name, rng, k):
    """两翼的山墙门廊：底层券门，上面三联大窗，山尖三叶窗。"""
    hw = 3.7; w = Geo(up=1); st, tr = L.stone, L.t('plain', 3); o, r, D = 1.05+.42, 0, 0
    o, r, D = portal(w, L, 1.05, 2.2, 1.25, steps=3, tread=.14, depth=.22)
    cell(w, -hw, hw, 0, ST1+.9, st, (0, o, 0.0, 2.2, r, 9)); door_pair(w, L, 1.05, 2.2, -D+.02)
    A = [(1.05, 2.2)]+arch(0, 1.05, 2.2, 1.25, 9)[1:]; tym = [(-1.05, 2.2), (1.05, 2.2)]+arch(0, 1.05, 2.2, 1.25, 7)[1:-1]
    h3 = [foil(0, 2.72, .33, 3, 5, math.pi/2)]+[circle(s*.58, 2.48, .13, 8) for s in (-1, 1)]; w.poly(tym, -D+.10, tr, h3); w.poly(tym, -D, L.w('goth2'), pic=(-1.05, 2.0, 1.05, 3.6))
    for h in h3: w.rim(h, -D, -D+.10, tr, inward=True)
    w.box((-1.1, 2.14, -D-.02), (1.1, 2.3, -D+.16), L.c('oak_d'), bevel=.02, skip='z')
    cell(w, -hw, hw, ST1+.9, EAVE+.45, st, (0, 1.55, 5.35, 7.75, 1.95, 9)); w.add(goth3(L, 1.55, 2.4, 1.95, 'tall%d' % (k % 2)), shift(0, 5.35), b=float(rng.random()))
    y0, y1 = EAVE+.45, 14.1; tre = foil(0, 11.35, .62, 3, 5, math.pi/2); w.poly([(-hw, y0), (hw, y0), (0, y1)], 0, st, [tre], extra=[(-1.5, y0+.8), (1.5, y0+.8)]); w.rim(tre, -.25, 0, tr, inward=True); w.poly(tre, -.25, L.w('goth1'), pic=(-.7, 10.6, .7, 12.1)); w.lathe([(.86, 0), (.86, .05), (.76, .09), (.72, .02)], (0, 11.35, 0), 18, tr, axis=2)
    gable_coping(w, L, hw, y0, y1, crockets=5)
    # 门头的发光馆名牌和两盏挑臂灯
    if name == 'library': pic = L.g('library')
    else: pic = L.p('plate_staff')
    w.box((-1.12, 4.28, 0), (1.12, 4.98, .10), L.c('bronze'), bevel=.02, skip='z'); picture(w, pic, 0, 4.63, .105, 2.06, .58, b=.99)
    for s in (-1, 1): w.add(wall_lantern(L, .95), shift(s*2.45, 2.55))
    m = wall((cx, front, T), (0, -1)); g.add(w, m)
    for s in (-1, 1):                                   # 山墙两角的扶壁和小尖塔
        b = Geo(up=1); buttress(b, L, [(h, d*.92, q) for h, d, q in BUT[:-2]]+[(9.75, .4, .30), (10.7, .4, .30)]); g.add(b, m @ shift(s*(hw-.05))); g.add(pinnacle(L, .23, .9, 1.5), shift(cx+s*(hw-.05), front-.2, T+10.7))
        side = wall((cx+s*hw, (front-5)/2, T), (s, 0)); h = Geo(up=1); d = abs(front+5)/2; cell(h, -d, d, 0, EAVE+.45, st); g.add(h, side)
    # 山墙屋面，往后插进主屋面
    ze, zr, y_in = T+EAVE+.35, T+13.9, -.9
    for s in (-1, 1): q = [(cx+s*(hw+.05), front+.1, ze), (cx+s*(hw+.05), y_in, ze), (cx, y_in, zr), (cx, front+.1, zr)]; g.quads([q[::s]], L.slate)
    ridge_tiles(g, L, (cx, front+.3, zr+.02), (cx, y_in, zr+.02), .11, fin=False)
    return cx


def clock_face(L):
    """钟面：金圈、浮雕角花、发光表盘。墙面空间，原点在钟心。"""
    w = Geo(up=1); tr = L.t('plain', 3); R = 1.45; r = L.g('dial').rect; c = [(R*math.cos(a), R*math.sin(a)) for a in np.linspace(0, TAU, 37)[:-1]]
    P = Pic('M_Sign', r); w.poly(c, .06, P, pic=(-R, -R, R, R), b=.98); w.lathe([(.06, .06), (.06, .172), (0, .172)], (0, 0, 0), 8, L.c('gold')); w.lathe([(R+.24, 0), (R+.24, .10), (R+.16, .20), (R+.06, .20), (R, .14), (R-.02, .06)], (0, 0, 0), 36, tr); w.lathe([(R+.03, .15), (R+.03, .22), (R-.05, .22), (R-.05, .06)], (0, 0, 0), 36, L.c('gold'))
    S = 1.86; f = [((-S, S-.16), (S, S)), ((-S, -S), (S, -S+.16)), ((-S, -S+.16), (-S+.16, S-.16)), ((S-.16, -S+.16), (S, S-.16))]
    for a, b in f: w.box((*a, 0), (*b, .12), tr, bevel=.03, skip='z')
    for sx in (-1, 1):
        for sy in (-1, 1): q = foil(sx*(S-.47), sy*(S-.47), .27, 4, 3); w.slab(q, 0, .07, tr); w.ball((sx*(S-.47), sy*(S-.47), .07), .07, L.c('gold'), 6, 4)
    return w


def hands(L):
    """时针分针，12 点方向；墙面空间，绕 z 轴（朝外）顺时针转。"""
    out = []
    for ln, wd, z in ((.86, .085, .0), (1.26, .058, .035)):
        w = Geo(up=1); s = L.c('black'); o = [(-wd*.7, -.26), (wd*.7, -.26), (wd*.42, 0), (wd*.62, ln*.52), (wd*1.7, ln*.66), (wd*.5, ln*.78), (0, ln), (-wd*.5, ln*.78), (-wd*1.7, ln*.66), (-wd*.62, ln*.52), (-wd*.42, 0)]
        w.slab(o, 0, .022, s); w.lathe([(.12, 0), (.12, .03), (.08, .05), (0, .05)], (0, 0, 0), 10, L.c('gold')); out.append((w, z))
    return out


def tower(g, L, rng, A):
    tr, st = L.t('plain', 3), L.stone; Y0, Y1 = -7.0, 2.2; yc = (Y0+Y1)/2; H = 4.6; z = lambda h: T+h
    stage = [(0, 7.6, 4.6), (7.6, 16.1, 4.38), (16.1, 20.3, 4.2)]           # 每段半宽
    # 正面券门和名匾
    w = Geo(up=1); o, r, D = portal(w, L, 2.7, 2.9, 2.75, n=12, steps=3, tread=.25, depth=.30); cell(w, -H, H, 0, 7.6, st, (0, o, 0.0, 2.9, r, 12))
    w.box((-2.0, 6.62, 0), (2.0, 7.34, .14), L.c('bronze'), bevel=.03, skip='z'); picture(w, L.p('plate_tower'), 0, 6.98, .145, 3.0, .60)
    for s in (-1, 1): w.add(wall_lantern(L, 1.15), shift(s*3.95, 3.5)); w.box((s*1.75-.1, 6.88, .14), (s*1.75+.1, 7.08, .19), L.c('gold'), bevel=.04, skip='z')
    g.add(w, wall((0, Y0, T), (0, -1)))
    # 侧面底段（突出主楼的两米）和背面出屋面以上
    for s in (-1, 1): h = Geo(up=1); cell(h, -1.0, 1.0, 0, 7.6, st, (0, .2, 2.6, 4.2, .3, 4)); h.add(slit(L, .2, 1.6), shift(0, 2.6), b=float(rng.random())); g.add(h, wall((s*H, Y0+1.0, T), (s, 0)))
    # 玫瑰窗段（正面）
    h2 = 4.38; w = Geo(up=1); R = 1.98; cy = 10.05; ring = circle(0, cy, R, 48)
    w.poly([(-h2, 7.6), (h2, 7.6), (h2, 12.55), (-h2, 12.55)], 0, st, [ring], extra=[(2.75*math.cos(t), cy+2.75*math.sin(t)) for t in np.linspace(0, TAU, 20, endpoint=False) if abs(math.sin(t)) < .82]); w.rim(ring, -.55, 0, tr, inward=True); P = L.w('rose'); w.poly(ring, -.5, P, pic=(-R, cy-R, R, cy+R), b=.93)
    hol = [foil(0, cy, .42, 6, 4, 0.0)]
    for i in range(12):
        a = i*TAU/12+math.pi/2; ca, sa = math.cos(a), math.sin(a); r0, r1 = .60, 1.30; e0, e1 = .085, .27; loc = [(r0, -e0), (r1, -e1)]+[(r1+e1*math.sin(t)*.95, -e1*math.cos(t)) for t in np.linspace(0, math.pi, 6)[1:-1]]+[(r1, e1), (r0, e0)]
        hol.append([(ca*u-sa*v, cy+sa*u+ca*v) for u, v in loc]); b = a+TAU/24; hol.append(circle(1.70*math.cos(b), cy+1.70*math.sin(b), .165, 9))
    z1 = -.24; w.poly(ring, z1, tr, hol)
    for q in hol: w.rim(q, -.49, z1, tr, inward=True)
    for i in range(12): a = i*TAU/12+TAU/24+math.pi/2; w.bar((.52*math.cos(a), cy+.52*math.sin(a), z1+.02), (1.45*math.cos(a), cy+1.45*math.sin(a), z1+.02), .055, tr, up=(0, 0, 1))
    w.lathe([(R+.42, 0), (R+.42, .08), (R+.30, .20), (R+.16, .20), (R+.10, .10), (R+.02, .10), (R-.04, .02), (R-.04, -.12)], (0, cy, 0), 48, tr); w.lathe([(.5, 0), (.5, .06), (.44, .08), (.42, 0)], (0, cy, z1), 18, tr)
    for sx in (-1, 1):
        for sy in (-1, 1): q = foil(sx*2.05, cy+sy*1.86, .34, 3, 4, math.atan2(-sy, -sx)); w.slab(q, 0, .06, tr)
        w.lathe([(.21, 7.55), (.21, 7.88), (.15, 7.97), (.10, 8.04), (.10, 11.96), (.135, 12.02), (.11, 12.10), (.20, 12.28), (.22, 12.30), (.22, 12.45), (0, 12.45)], (sx*3.2, 0, .13), 10, tr, axis=1)      # 两侧细柱
    g.add(w, wall((0, yc-h2, T), (0, -1)))
    # 其余三面同段：正面以外露出屋面的只有上半
    for n, (dx, dy) in enumerate(((1, 0), (-1, 0), (0, 1))):
        h = Geo(up=1); cell(h, -h2, h2, 7.6, 12.55, st); g.add(h, wall((dx*h2, yc+dy*h2, T), (dx, dy)))
    # 钟室百叶窗段、钟面段：四面一样
    F = clock_face(L); lou = Geo(up=1); hw = .62; o = lancet(0, hw, 0, 1.75, 1.0, 7); lou.rim(o, -.4, -.06, tr, inward=True); lou.poly(o, -.4, L.c('dim'))
    for i in range(7): y = .18+i*.34; lou.box((-hw+.0, y, -.34), (hw, y+.05, -.08), tr, skip='xXz')
    lou.box((-.04, 0, -.1), (.04, 2.55, .0), tr, bevel=.02, skip='yYz'); surround(lou, L, hw, 0, 1.75, 1.0, 7, wide=.2); lou.box((-hw-.26, -.2, -.07), (hw+.26, 0, .14), tr, bevel=.03, skip='z')
    for n, (dx, dy) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
        h = Geo(up=1); h.box((-h2, 12.72, 0), (h2, 13.42, .05), L.t('quatre', 5.6), skip='zxX'); cell(h, -h2, h2, 12.55, 13.5, st)
        for s in (-1, 1): a, b = (-h2, 0) if s < 0 else (0, h2); cell(h, a, b, 13.5, 16.9, st, (s*1.25, hw, 13.7, 15.45, 1.0, 7)); h.add(lou, shift(s*1.25, 13.7))
        g.add(h, wall((dx*h2, yc+dy*h2, T), (dx, dy))); q = stage[2][2]; h = Geo(up=1); cell(h, -q, q, 16.9, 21.0, st); h.add(F, shift(0, 18.95)); m = wall((dx*q, yc+dy*q, T), (dx, dy)); g.add(h, m)
        for (hd, zz), nm in zip(hands(L), ('Hour', 'Minute')):
            hd2 = Geo(up=1); hd2.add(hd); piv = m @ np.array([0, 18.95, .10+zz, 1]); R_ = m.copy(); R_[:3, 3] = 0; wd = Geo(); wd.add(hd2, R_); A[f'A_Clock{nm}_{"SENW"[n]}'] = (wd, piv[:3])
    # 各段腰线、挑檐、雉堞
    sq_ = lambda q: [(-q, yc-q), (q, yc-q), (q, yc+q), (-q, yc+q)]
    def ring_(h, q, pr, s=tr): g.sweep([(x, y, z(h)) for x, y in sq_(q)], (0, 0, 1), pr, s, closed=True)
    ring_(7.45, 4.38, [(.22, -.02), (.34, .06), (.34, .18), (.0, .42)]); ring_(12.42, 4.38, [(0, 0), (.14, .06), (.2, .14), (.2, .2), (0, .3)]); ring_(13.4, 4.38, [(0, 0), (.12, .04), (.12, .1), (0, .18)]); ring_(16.75, 4.2, [(.18, -.02), (.32, .06), (.32, .16), (.0, .40)])
    ring_(20.45, 4.2, [(0, 0), (.10, .04), (.10, .62)], L.t('arcade', 5.4)); ring_(21.07, 4.2, [(.10, 0), (.30, .16), (.40, .20), (.40, .36), (.28, .44), (.28, .44)]); q = 4.36
    for n, (dx, dy) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
        w = Geo(up=1); w.box((-q, 21.5, -.26), (q, 21.9, .0), tr, skip='yxX', front={'Z': L.t('quatre', 5.6)})
        for i in range(5): c = (i-2)*1.44; w.box((c-.42, 21.9, -.28), (c+.42, 22.32, .02), tr, bevel=.03, skip='y'); w.box((c-.49, 22.32, -.34), (c+.49, 22.43, .08), tr, bevel=.03, skip='')
        g.add(w, wall((dx*q, yc+dy*q, T), (dx, dy)))
    g.quad(*[(x, y, z(21.52)) for x, y in sq_(q)], L.c('roofgray'))
    # 四角八角小塔
    for sx in (-1, 1):
        for sy in (-1, 1):
            c = (sx*4.42, yc+sy*4.42); lo = 0 if sy < 0 else 9.5; R0 = .92 if sy < 0 else .8; S = []; sf = []
            def lv(h, r, s): S.append(ngon(*c, z(h), r)); sf.append(s)
            if lo == 0: lv(0, 1.12, L.t('plinth', 4)); lv(.7, 1.12, tr); lv(.85, .92, st)
            else: lv(lo, .8, st)
            for h, r in ((7.45, .92), (12.42, .84), (16.75, .78)):
                if h > lo: lv(h, r, tr); lv(h+.10, r+.12, tr); lv(h+.24, r+.12, tr); lv(h+.42, max(.72, r-.08), st)
            lv(21.0, .72, tr); lv(21.25, .95, tr); lv(21.55, .95, tr); lv(21.7, .74, st); lv(22.75, .74, tr); lv(22.9, .92, tr); lv(23.05, .92, L.slate); lv(25.9, .05, tr); loft(g, S, sf[:-1]); g.add(finial(L, .85), shift(*c, z(25.8)))
            for k in range(8):                                  # 小塔顶层的一圈盲窗
                a = math.pi/8+TAU*(k+.5)/8; n_ = (math.cos(a), math.sin(a)); r = .74*math.cos(math.pi/8); w = Geo(up=1); w.poly(lancet(0, .13, 0, .45, .22, 3), .012, L.c('dim')); g.add(w, wall((c[0]+n_[0]*r, c[1]+n_[1]*r, z(21.88)), n_))
    # 尖顶：四面坡、小老虎窗、铁尖饰（到 30 米）
    b = 3.95; ap = 28.35; zb = 21.56; pts = lambda h, q: [(x, y+0, z(h)) for x, y in sq_(q)]
    loft(g, [pts(zb, b), pts(zb+.8, b*.82), pts(ap, .12)], [L.slate, L.slate])
    for i, (x, y) in enumerate(sq_(1)): g.tube([(x*b, yc+(y-yc)*b, z(zb)), (x*b*.82, yc+(y-yc)*b*.82, z(zb+.8)), (x*.12, yc+(y-yc)*.12, z(ap))], .075, 5, L.c('roofnavy'), caps=False)
    for n, (dx, dy) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
        w = Geo(up=1); w.poly([(-.42, 0), (.42, 0), (.42, .7), (0, 1.35), (-.42, .7)], 0, tr, [lancet(0, .2, .15, .55, .3, 4)]); w.rim(lancet(0, .2, .15, .55, .3, 4), -.1, 0, tr, inward=True); w.poly(lancet(0, .2, .15, .55, .3, 4), -.1, L.c('dim')); d = 1.5
        for s in (-1, 1): e = [(s*.52, .58, .05), (s*.52, .58, -d), (0, 1.38, -d), (0, 1.38, .05)]; w.quads([e[::s]], L.slate); w.quads([[(s*.42, 0, 0), (s*.42, 0, -d), (s*.42, .7, -d), (s*.42, .7, 0)][::s]], tr)
        k = b*.82*(1-.17); g.add(w, wall((dx*(k+.16), yc+dy*(k+.16), z(zb+1.75)), (dx, dy)))
    top = z(ap)-.15; g.lathe([(.22, 0), (.24, .1), (.1, .25), (.06, .5), (.13, .62), (.05, .74), (.035, 1.35), (0, 30.0-top)], (0, yc, top), 8, L.c('gold')); return yc


def passage(g, L, rng, lamps):
    """穿堂：尖拱顶、横肋、盲券、展柜、石凳、三盏吊灯。"""
    hw, sp, ri = 2.7, 2.9, 2.75; y0, y1 = -7.0+.88, 11.9-.88; st, tr = L.stone, L.t('plain', 3); g.push(basis((0, 0, T), (1, 0, 0), (0, 0, 1), (0, -1, 0))); n = 6; seg = np.linspace(y0, y1, n+1)
    prof = [(hw, 0)]+arch(0, hw, sp, ri, 10)+[(-hw, 0)]
    for a, b in zip(seg, seg[1:]):
        g.rim(prof[:2], -b, -a, st, inward=True, closed=False); g.rim(prof[1:-1], -b, -a, st, inward=True, closed=False); g.rim(prof[-2:], -b, -a, st, inward=True, closed=False)
    for y in seg:
        A = arch(0, hw, sp, ri, 10); d = .17
        g.sweep([(x, q, -y) for x, q in A], (0, 0, 1), [(.02, -d), (-.2, -d), (-.24, -d+.06), (-.24, d-.06), (-.2, d), (.02, d)], tr, flip=True)
        for s in (-1, 1): g.box((min(s*(hw-.22), s*hw), .5, -y-.16), (max(s*(hw-.22), s*hw), sp-.25, -y+.16), tr, bevel=.05, skip='yY'+('X' if s > 0 else 'x')); g.box((min(s*(hw-.30), s*hw), 0, -y-.22), (max(s*(hw-.30), s*hw), .5, -y+.22), L.t('plinth', 3), bevel=.04, skip='y'+('X' if s > 0 else 'x')); g.box((min(s*(hw-.32), s*hw), sp-.25, -y-.24), (max(s*(hw-.32), s*hw), sp, -y+.24), tr, bevel=.05, skip=('X' if s > 0 else 'x'))
    g.pop()
    for s in (-1, 1):                                              # 两侧盲券里的展柜、石凳
        for i, (a, b) in enumerate(zip(seg, seg[1:])):
            c = (a+b)/2; w = Geo(up=1); W = (b-a)/2-.3
            surround(w, L, W-.12, .6, 1.95, 1.0, 6, wide=.14, hood=False)
            if i in (1, 4): w.box((-W+.12, .62, .0), (W-.12, 2.3, .10), L.c('oak_d'), bevel=.02, skip='z'); picture(w, L.p('board_a' if (s > 0) == (i == 1) else 'board_b'), 0, 1.46, .105, 2*W-.44, 1.42, L.c('oak'), .06, .04); w.box((-W+.2, 2.36, 0), (W-.2, 2.42, .22), L.c('iron_l'), skip='z'); w.box((-W+.28, 2.335, .06), (W-.28, 2.36, .18), L.lamp, skip='z')
            elif i in (0, 3): p = L.p('poster%d' % (i*2+(s > 0))); picture(w, p, -.42, 1.6, .03, .6, .84, L.c('gold_d'), .03, .02); picture(w, L.p('poster%d' % (i+5+(s > 0))), .42, 1.6, .03, .6, .84, L.c('gold_d'), .03, .02)
            if i in (0, 2, 3, 5): w.box((-W+.1, .40, 0), (W-.1, .5, .48), L.t('blocks', 3), bevel=.025, skip='z'); [w.box((q-.11, 0, .04), (q+.11, .40, .42), tr, bevel=.02, skip='zyY') for q in (-W+.3, W-.3)]
            g.add(w, wall((s*hw, c, T), (-s, 0)))
    for i in (1, 3, 5):
        y = (seg[i-1]+seg[i])/2; p = (0, y, T+sp+ri-.05); g.tube([(0, y, T+sp+ri+.03), (0, y, p[2]-1.1)], .012, 4, L.c('iron')); g.add(lantern(L, 1.05, hang=True), shift(0, y, p[2]-1.0)); lamps.append(dict(pos=(0, y, p[2]-1.6), color='#FFD9A0', range=8, kind='lantern'))


def build(g, col, L, rng, A, lamps):
    tr, st = L.t('plain', 3), L.stone
    # ---- 南立面：两翼
    for s in (-1, 1):
        w = Geo(up=1); X = [(4.5, 8.4), (8.4, 11.8), (19.2, 22.6), (22.6, 26.0)]
        for k, (a, b) in enumerate(X): a, b = (a, b) if s > 0 else (-b, -a); wing_bay(w, L, a, b, k+(4 if s > 0 else 0), cx=s*6.85 if k == 0 else None)
        a, b = (26.0, 28.6) if s > 0 else (-28.6, -26.0); cell(w, a, b, 0, EAVE, st)
        for h in (F1+.3, F2+.3, F3+.1): w.add(slit(L, .24, 1.0), shift((a+b)/2-s*.25, h), b=float(rng.random()))
        for x in (8.4, 22.6, 26.0): b_ = Geo(up=1); buttress(b_, L, BUT); w.add(b_, shift(s*x))
        for x0, x1 in ((5.0, 11.8), (19.2, 28.4)): a, b = sorted((s*x0, s*x1)); parapet(w, L, a, b)
        downpipe(w, L, s*11.35, .1, EAVE-.3, .1); downpipe(w, L, s*19.65, .1, EAVE-.3, .1); g.add(w, wall((0, -5, T), (0, -1)))
        for x in (8.4, 22.6, 26.0): g.add(pinnacle(L), shift(s*x, -5.17, T+PAR+.1))
        run = [(-30, -5), (-19.2, -5), (-19.2, -6.3), (-11.8, -6.3), (-11.8, -5), (-4.6, -5)] if s < 0 else [(4.6, -5), (11.8, -5), (11.8, -6.3), (19.2, -6.3), (19.2, -5), (30, -5)]
        z = lambda h, r=run: [(x, y, T+h) for x, y in r]
        # 基座在券门处断开
        cxg = s*15.5; parts = [[p for p in run if p[0] <= cxg]+[(cxg-1.78, -6.3)], [(cxg+1.78, -6.3)]+[p for p in run if p[0] >= cxg]]
        for r in parts: g.sweep([(x, y, T) for x, y in r], (0, 0, 1), [(.18, 0), (.18, .62), (.02, .78)], L.t('plinth', 4), caps=True)
        main = [[p for p in run if abs(p[0]) >= 19.2 and p[1] == -5], [p for p in run if abs(p[0]) <= 11.8 and p[1] == -5]]
        for r in main:
            r = sorted(r); q = lambda h: [(x, y, T+h) for x, y in r]
            for h in (ST1-.09, ST2-.09): g.sweep(q(h), (0, 0, 1), [(0, 0), (.10, .02), (.16, .10), (.16, .17), (.0, .27)], tr)
            g.sweep(q(EAVE-.42), (0, 0, 1), [(.0, 0), (.05, 0), (.05, .42)], L.t('leaf', 1.6)); g.sweep(q(EAVE), (0, 0, 1), [(.05, 0), (.14, .05), (.26, .20), (.30, .22), (.30, .36), (.16, .46), (.10, .46)], tr)
        gr = [(cxg-3.7, -5), (cxg-3.7, -6.3), (cxg+3.7, -6.3), (cxg+3.7, -5)]
        for h, pr, sf in ((ST1-.02, [(0, 0), (.10, .02), (.16, .10), (.16, .17), (.0, .27)], tr), (EAVE, [(.05, 0), (.14, .05), (.26, .20), (.30, .22), (.30, .36), (.10, .5)], tr)): g.sweep([(x, y, T+h) for x, y in (gr if h > 5 else gr)], (0, 0, 1), pr, sf) if h > 5 else [g.sweep([(x, y, T+h) for x, y in rr], (0, 0, 1), pr, sf) for rr in ([(cxg-3.7, -5), (cxg-3.7, -6.3), (cxg-1.9, -6.3)], [(cxg+1.9, -6.3), (cxg+3.7, -6.3), (cxg+3.7, -5)])]
        gable_wing(g, L, cxg, -6.3, 'library' if s < 0 else 'staff', rng, 0 if s < 0 else 1)
        for x in (-2.45, 2.45): lamps.append(dict(pos=(cxg+x, -6.85, T+2.5), color='#FFD9A0', range=6, kind='lantern'))
    # ---- 北立面
    bays = [4.5]+[5.2+3.4*k for k in range(1, 8)]
    for s in (-1, 1):
        w = Geo(up=1)
        for k in range(7):
            a, b = bays[k], bays[k+1]; a, b = (a, b) if s > 0 else (-b, -a); wing_bay(w, L, a, b, k+3+(5 if s > 0 else 0), door=(s > 0 and k == 3), cx=s*6.9 if k == 0 else None)
        # 墙面空间里 x 往西为正：x_wall = -x_world
        cell(w, *(sorted((s*29.0, s*30.0))), 0, EAVE, st)
        for k in range(1, 8): b_ = Geo(up=1); buttress(b_, L, BUT); w.add(b_, shift(s*bays[k]))
        a, b = sorted((s*5.2, s*29.7)); parapet(w, L, a, b)
        for x in (9.0, 15.8, 22.6): downpipe(w, L, s*(x+.62), .1, EAVE-.3, .1)
        g.add(w, wall((0, 11, T), (0, 1)))
        for k in range(1, 8): g.add(pinnacle(L), shift(s*bays[k], 11.17, T+PAR+.1))
        r = [(30, 11), (4.9, 11)] if s > 0 else [(-4.9, 11), (-30, 11)]; dx = -17.1
        rp = [r] if s > 0 else [[(-4.9, 11), (dx+1.78, 11)], [(dx-1.78, 11), (-30, 11)]]
        for q in rp: g.sweep([(x, y, T) for x, y in q], (0, 0, 1), [(.18, 0), (.18, .62), (.02, .78)], L.t('plinth', 4), caps=True)
        q = lambda h: [(x, y, T+h) for x, y in r]
        for h in (ST1-.09, ST2-.09): g.sweep(q(h), (0, 0, 1), [(0, 0), (.10, .02), (.16, .10), (.16, .17), (.0, .27)], tr)
        g.sweep(q(EAVE-.42), (0, 0, 1), [(.0, 0), (.05, 0), (.05, .42)], L.t('leaf', 1.6)); g.sweep(q(EAVE), (0, 0, 1), [(.05, 0), (.14, .05), (.26, .20), (.30, .22), (.30, .36), (.16, .46), (.10, .46)], tr)
    # 北面小门（通连廊）
    w = Geo(up=1); o, r, D = portal(w, L, 1.05, 2.2, 1.25, steps=3, tread=.14, depth=.16, hood=False, shafts=False); door_pair(w, L, 1.05, 2.2, -D+.02); tym = [(-1.05, 2.2), (1.05, 2.2)]+arch(0, 1.05, 2.2, 1.25, 7)[1:-1]; w.poly(tym, -D+.06, tr, [foil(0, 2.72, .33, 3, 5, math.pi/2)]); w.poly(tym, -D, L.w('goth2'), pic=(-1.05, 2, 1.05, 3.6)); w.box((-1.1, 2.14, -D-.02), (1.1, 2.3, -D+.12), L.c('oak_d'), bevel=.02, skip='z'); g.add(w, wall((-17.1, 11, T), (0, 1)))
    # 北面正中：拱廊出口，山墙大窗
    w = Geo(up=1); hw = 4.6; o, r, D = portal(w, L, 2.7, 2.9, 2.75, n=12, steps=3, tread=.25, depth=.30); cell(w, -hw, hw, 0, 6.9, st, (0, o, 0, 2.9, r, 12))
    cell(w, -hw, hw, 6.9, 11.2, st, (0, 1.75, 7.25, 8.75, 1.95, 9)); w.add(goth3(L, 1.75, 1.5, 1.95, 'tall0'), shift(0, 7.25), b=.71); y0, y1 = 11.2, 14.3; w.poly([(-hw, y0), (hw, y0), (0, y1)], 0, st, [circle(0, 12.25, .5, 14)], extra=[(-2, y0+.6), (2, y0+.6)]); w.rim(circle(0, 12.25, .5, 14), -.2, 0, tr, inward=True); w.poly(circle(0, 12.25, .5, 14), -.2, L.w('goth1'), pic=(-.5, 11.7, .5, 12.8)); w.lathe([(.7, 0), (.7, .05), (.62, .1), (.56, .02)], (0, 12.25, 0), 16, tr, axis=2)
    gable_coping(w, L, hw, y0, y1, crockets=5); [w.add(wall_lantern(L, 1.1), shift(s*3.95, 3.3)) for s in (-1, 1)]; g.add(w, wall((0, 11.9, T), (0, 1)))
    for s in (-1, 1):
        lamps.append(dict(pos=(s*3.95, 12.5, T+3.2), color='#FFD9A0', range=7, kind='lantern')); lamps.append(dict(pos=(s*3.95, -7.7, T+3.4), color='#FFD9A0', range=7, kind='lantern'))
        b_ = Geo(up=1); buttress(b_, L, BUT[:-2]+[(10.2, .4, .31), (11.5, .4, .31)]); g.add(b_, wall((s*(hw-.05), 11.9, T), (0, 1))); g.add(pinnacle(L, .24, 1.0, 1.7), shift(s*(hw-.05), 12.1, T+11.5)); h = Geo(up=1); cell(h, -.45, .45, 0, 11.2, st); g.add(h, wall((s*hw, 11.45, T), (s, 0)))
        q = [(s*(hw+.05), 11.9-.1, T+10.9), (s*(hw+.05), 6.9, T+10.9), (0, 6.9, T+14.1), (0, 11.8, T+14.1)]; g.quads([q[::-s]], L.slate)
        for r in ([(s*(hw), 11.9), (s*3.6, 11.9)],): g.sweep([(x, y, T) for x, y in (r if s > 0 else r[::-1])], (0, 0, 1), [(.18, 0), (.18, .62), (.02, .78)], L.t('plinth', 4), caps=True)
    g.sweep([(hw+.0, 11.0, T+6.82), (hw, 11.9, T+6.82), (-hw, 11.9, T+6.82), (-hw, 11.0, T+6.82)], (0, 0, 1), [(0, 0), (.10, .02), (.16, .10), (.16, .17), (.0, .27)], tr); ridge_tiles(g, L, (0, 11.7, T+14.12), (0, 6.9, T+14.12), .11, fin=False)
    # ---- 东西山墙：两个并排的尖山墙
    for s in (-1, 1):
        for j, yc in enumerate((-1.0, 7.0)):
            w = Geo(up=1); W = 4.0; k = j+(2 if s > 0 else 0)
            cell(w, -W, W, 0, ST1, st, (0, .95, F1, F1+1.4, 1.1, 6)); w.add(goth2(L, .95, 1.4, 1.1, 'goth%d' % (k % 4)), shift(0, F1), b=float(rng.random())); cell(w, -W, W, ST1, EAVE+.46, st, (0, 1.35, F2, 7.2, 1.75, 9)); w.add(goth3(L, 1.35, 2.5, 1.75, 'tall%d' % (k % 2)), shift(0, F2), b=float(rng.random()))
            y0, y1 = EAVE+.46, 14.2; o = foil(0, 11.4, .5, 4, 4); w.poly([(-W, y0), (W, y0), (0, y1)], 0, st, [o], extra=[(-1.6, y0+.8), (1.6, y0+.8)]); w.rim(o, -.2, 0, tr, inward=True); w.poly(o, -.2, L.w('goth1'), pic=(-.6, 10.8, .6, 12)); w.lathe([(.72, 0), (.72, .05), (.64, .1), (.58, .02)], (0, 11.4, 0), 16, tr, axis=2); gable_coping(w, L, W-.1, y0, y1, crockets=4)
            g.add(w, wall((s*30, yc, T), (s, 0)))
        for y, sc in ((3.0, 1.0), (11.0, 1.0)):
            b_ = Geo(up=1); buttress(b_, L, BUT); g.add(b_, wall((s*30, y-(.31 if y > 5 else 0), T), (s, 0))); g.add(pinnacle(L, .23, .9, 1.5), shift(s*30.17, y-(.31 if y > 5 else 0), T+PAR+.1))
        r = [(30, -5), (30, 11)] if s > 0 else [(-30, 11), (-30, -5)]; q = lambda h: [(x, y, T+h) for x, y in r]
        g.sweep(q(0), (0, 0, 1), [(.18, 0), (.18, .62), (.02, .78)], L.t('plinth', 4))
        for h in (ST1-.09,): g.sweep(q(h), (0, 0, 1), [(0, 0), (.10, .02), (.16, .10), (.16, .17), (.0, .27)], tr)
        w = Geo(up=1); downpipe(w, L, .62, .1, 9.4, .1); picture(w, L.p('meter'), -.75, 1.5, .1, .36, .44); w.box((-.95, 1.26, 0), (-.55, 1.74, .095), L.c('alu_d'), skip='z'); g.add(w, wall((s*30, 3, T), (s, 0)))
        # 正面转角的八角角楼
        c = (s*29.35, -4.35); S, sf = [], []
        def lv(h, r, sr): S.append(ngon(*c, T+h, r)); sf.append(sr)
        lv(0, 1.62, L.t('plinth', 4)); lv(.7, 1.62, tr); lv(.86, 1.42, st)
        for h in (ST1-.09, ST2-.09, EAVE): lv(h, 1.42, tr); lv(h+.1, 1.57, tr); lv(h+.2, 1.57, tr); lv(h+.34, 1.42, st)
        lv(11.4, 1.42, L.t('arcade', 2.6)); lv(12.1, 1.42, tr); lv(12.3, 1.66, tr); lv(12.5, 1.66, tr); lv(12.6, 1.52, L.slate); lv(16.4, .06, tr); loft(g, S, sf[:-1]); g.add(finial(L, 1.1, 'gold'), shift(*c, T+16.25))
        for k in range(8):
            a = math.pi/8+TAU*(k+.5)/8-math.pi/8+0; a = TAU*(k)/8; n_ = (math.cos(a), math.sin(a)); r = 1.42*math.cos(math.pi/8)
            if n_[0]*s < -.8 or n_[1] > .8: continue
            for h in ((F1+.4, F2+.4, F3+.1) if k % 2 == 0 else (10.1,)): g.add(slit(L, .17, .95 if h < 10 else .7), wall((c[0]+n_[0]*r, c[1]+n_[1]*r, T+h), n_), b=float(rng.random()))
    # ---- 屋面：两道平行的坡顶，中间天沟
    e, rz = T+EAVE+.35, T+13.95
    for yr, (ya, yb) in ((-1.0, (-4.95, 2.95)), (7.0, (3.05, 10.95))):
        for a, b in ((-29.9, 29.9),):
            xs = np.linspace(a, b, 13)
            for x0, x1 in zip(xs, xs[1:]): g.quads([[(x0, ya, e), (x1, ya, e), (x1, yr, rz), (x0, yr, rz)], [(x1, yb, e), (x0, yb, e), (x0, yr, rz), (x1, yr, rz)]], L.slate)
        g.tube([(-29.8, yr, rz+.02), (29.8, yr, rz+.02)], .12, 6, L.c('roofnavy'))
        for i, x in enumerate(np.arange(-28.5, 29, 1.5)):                  # 屋脊上的铁花尖
            if abs(x) > 5.2 or yr > 5: g.bars([(x, yr)], .022, rz+.1, rz+.34, L.c('iron'), tip=.12)
    for k, x in enumerate((-24.3, -20.9, -10.1, -6.7, 6.7, 10.1, 20.9, 24.3)): g.add(dormer(L, k), wall((x, -4.05, e+.95), (0, -1)), b=float(rng.random()))
    for k, x in enumerate((-25.6, -18.8, -12.0, 12.0, 18.8, 25.6)): g.add(dormer(L, k), wall((x, 10.05, e+.95), (0, 1)), b=float(rng.random()))
    ch = chimney(L)
    for x, y in ((-26.9, -1), (26.9, -1), (-14.2, 7), (14.2, 7)): g.add(ch, shift(x, y, rz-.4))
    yc = tower(g, L, rng, A); passage(g, L, rng, lamps)
    # 常春藤：西南角、西山墙、东山墙、北面东头
    for o, n_, x0, x1, h, v in (((0, -5, T), (0, -1), -28.0, -26.35, 7.6, 5), ((-30, 7, T), (-1, 0), -3.4, .9, 8.6, 8), ((30, 7, T), (1, 0), 1.3, 3.7, 6.8, 6), ((0, 11, T), (0, 1), -28.7, -26.6, 5.2, 5)):
        w = Geo(up=1); ivy(w, L, rng, x0, x1, h, v); g.add(w, wall(o, n_))
    # ---- 碰撞体
    H = T+11
    for s in (-1, 1): col.box((s*2.7, -5, 0), (s*30, 11, H)); [col.box((s*a, -6.3, 0), (s*b, -5, H)) for a, b in ((11.8, 14.42), (16.58, 19.2))]; col.box((s*14.4, -5.66, 0), (s*16.6, -5, H)); col.box((s*14.4, -6.3, T+3.4), (s*16.6, -5, H), bottom=True); col.box((s*2.7, -7.0, 0), (s*4.6, -5, H)); col.box((s*2.7, 11, 0), (s*4.6, 11.9, H)); col.prism(ngon(s*29.35, -4.35, 0, 1.6), 0, H); col.prism(ngon(s*4.42, -6.8, 0, 1.12), 0, H); [col.box((s*x-.37, -6.0, 0), (s*x+.37, -5, 4)) for x in (8.4, 22.6, 26.0)]; [col.box((s*x-.37, 11, 0), (s*x+.37, 12.0, 4)) for x in bays[1:]]; [col.box((s*30, y-.7, 0), (s*31.0, y+.1, 4)) for y in (3.3, 11.0)]; [col.box((s*(15.5+q)-.35, -7.25, 0), (s*(15.5+q)+.35, -6.3, 4)) for q in (-3.65, 3.65)]; col.box((s*4.55-.33, 11.9, 0), (s*4.55+.33, 12.85, 4))
    col.box((-2.75, -7, T+5.0), (2.75, 11.9, H)); col.box((-4.6, -7, H), (4.6, 2.2, T+22))
