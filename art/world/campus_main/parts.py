"""几栋楼共用的零件：墙面开洞、尖拱窗、券门、线脚、栏杆、灯、台阶、管线。墙面零件都在墙面空间里（x 右、y 上、z 朝外）。"""
import math
from functools import lru_cache
import numpy as np
from kit import *


def loft(g, secs, surfs, closed=True, cap_top=None, cap_bot=None, smooth=False):
    """一层层截面连成的体（扶壁、尖塔、角楼）。secs 每层 (k,3)，从上往下看逆时针；surfs 每段一个表面。"""
    S = [np.asarray(s, float) for s in secs]
    for i in range(len(S)-1):
        a, b = S[i], S[i+1]; sf = surfs[i] if isinstance(surfs, (list, tuple)) else surfs
        if sf is None: continue
        an, bn = np.roll(a, -1, 0), np.roll(b, -1, 0)
        if not closed: a, b, an, bn = a[:-1], b[:-1], an[:-1], bn[:-1]
        Q = np.stack([a, an, bn, b], 1); w = np.linalg.norm(Q[:, 2]-Q[:, 3], axis=1) > 1e-6; v = np.linalg.norm(Q[:, 0]-Q[:, 1], axis=1) > 1e-6
        if (w & v).any(): g.quads(Q[w & v], sf)
        if (~w & v).any(): g.tris(Q[~w & v][:, :3], sf)
        if (w & ~v).any(): g.tris(Q[w & ~v][:, [0, 2, 3]], sf)
    up = 2
    if cap_top is not None: c = S[-1]; g.tris([[c[0], c[i], c[i+1]] for i in range(1, len(c)-1)], cap_top)
    if cap_bot is not None: c = S[0]; g.tris([[c[0], c[i+1], c[i]] for i in range(1, len(c)-1)], cap_bot)


def ngon(cx, cy, z, r, n=8, a0=None):
    a0 = math.pi/n if a0 is None else a0; return [(cx+r*math.cos(a0+TAU*i/n), cy+r*math.sin(a0+TAU*i/n), z) for i in range(n)]


def sq(cx, cy, z, hx, hy=None):
    hy = hx if hy is None else hy; return [(cx-hx, cy-hy, z), (cx+hx, cy-hy, z), (cx+hx, cy+hy, z), (cx-hx, cy+hy, z)]


# ---------------------------------------------------------------- 墙面
def cell(w, x0, x1, y0, y1, surf, op=None, z=0.0, step=2.6):
    """一块矩形墙，op=(cx,半宽,窗台,起拱,拱高,段数) 开一个尖拱洞；op=(cx,半宽,下,上) 开方洞。"""
    q = lambda a, b, c, d: w.quad((a, b, z), (c, b, z), (c, d, z), (a, d, z), surf) if c-a > 1e-4 and d-b > 1e-4 else None
    if op is None:
        nx, ny = max(1, math.ceil((x1-x0)/step)), max(1, math.ceil((y1-y0)/step)); w.grid((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), nx, ny, surf); return
    if len(op) == 4:
        cx, hw, s, t = op; a, b = cx-hw, cx+hw
        q(x0, y0, a, s); q(a, y0, b, s); q(b, y0, x1, s); q(x0, s, a, t); q(b, s, x1, t); q(x0, t, a, y1); q(a, t, b, y1); q(b, t, x1, y1); return
    cx, hw, s, sp, r, n = op; a, b = cx-hw, cx+hw; A = arch(cx, hw, sp, r, n)
    q(x0, y0, a, s); q(a, y0, b, s); q(b, y0, x1, s); q(x0, s, a, sp); q(b, s, x1, sp); q(x0, sp, a, y1); q(b, sp, x1, y1)
    w.quads([[(p1[0], p1[1], z), (p0[0], p0[1], z), (p0[0], y1, z), (p1[0], y1, z)] for p0, p1 in zip(A, A[1:])], surf)


HOOD = [(.13, 0), (.13, .05), (.07, .12), (.0, .12), (-.03, .03)]


def surround(w, L, hw, sill, spring, rise, n, wide=.2, proud=.035, hood=True, stops=True, band='blocks'):
    """窗洞四周的券石和披水。"""
    A = arch(0, hw, spring, rise, n); path = [(hw, sill, 0)]+[(x, y, 0) for x, y in A]+[(-hw, sill, 0)]
    w.sweep(path, (0, 0, 1), [(wide, 0), (wide, proud), (.03, proud), (0, proud-.03), (0, -.06)], L.t(band, 2.4))
    if hood:
        o = wide+.01; k = (hw+o)/hw; B = arch(0, hw+o, spring, rise*k*.985, n); P = [(hw+o, spring-.22, 0)]+[(x, y, 0) for x, y in B]+[(-hw-o, spring-.22, 0)]
        w.sweep(P, (0, 0, 1), HOOD, L.t('plain', 3))
        if stops:
            for s in (-1, 1): w.box((s*(hw+o+.05)-.085, spring-.36, 0), (s*(hw+o+.05)+.085, spring-.2, .15), L.t('plain', 3), bevel=.03, skip='z')


@lru_cache(None)
def goth2(L, hw, spring, rise, art, n=6, deep=.36, hood=True, blind=False):
    """双联尖拱窗：石花格、中梃、四叶饰，玻璃退进去 deep。原点在窗台中点。"""
    w = Geo(up=1); out = lancet(0, hw, 0, spring, rise, n); st = L.t('plain', 3); w.rim(out, -deep, -.05, st, inward=True)
    w.poly(out, -deep, L.w(art), pic=(-hw, 0, hw, spring+rise)); z1, z0 = -deep+.17, -deep+.005
    m, f = .05, .075; lw = (hw-f-m)/2; cx = m+lw; holes = []; low = spring-.42*hw
    for s in (-1, 1): holes.append(lancet(s*cx, lw, .06, low, lw*1.5, 5))
    R = (hw*hw+rise*rise)/(2*hw); yq = spring+rise*.42; r = hw*.35; holes.append(foil(0, yq, r, 4, 4))
    for s in (-1, 1): holes.append(circle(s*hw*.54, spring+rise*.40, hw*.09, 8))
    w.poly(out, z1, st, holes)
    for h in holes: w.rim(h, z0, z1, st, inward=True)
    w.box((-.035, 0, z1), (.035, low+.12, z1+.055), st, bevel=.018, skip='zyY')
    surround(w, L, hw, 0, spring, rise, n, hood=hood); w.box((-hw-.26, -.2, -.02), (hw+.26, 0, .15), st, bevel=.035, skip='z'); w.quad((-hw, 0, -.02), (hw, 0, -.02), (hw, .07, -deep), (-hw, .07, -deep), st)
    return w


@lru_cache(None)
def goth3(L, hw, spring, rise, art, n=9, deep=.42):
    """三联大窗：两层窗格、三片四叶饰，正楼山墙用。"""
    w = Geo(up=1); out = lancet(0, hw, 0, spring, rise, n); st = L.t('plain', 3); w.rim(out, -deep, -.05, st, inward=True)
    w.poly(out, -deep, L.w(art), pic=(-hw, 0, hw, spring+rise)); z1, z0 = -deep+.2, -deep+.005; m, f = .055, .09; lw = (2*hw-2*f-4*m)/6; holes = []; mid = spring*.50; low = spring-.18*hw
    for i in (-1, 0, 1):
        cx = i*(2*lw+2*m); holes.append(lancet(cx, lw, .08, mid-lw*1.35, lw*1.2, 5)); holes.append(lancet(cx, lw, mid+.09, low+(.16 if i == 0 else -.12)*hw, lw*1.4, 5))
    y0 = spring+rise*.30; r = hw*.235
    for s in (-1, 1): holes.append(foil(s*hw*.40, y0+.02*hw, r, 4, 4))
    holes.append(foil(0, spring+rise*.635, r*.98, 4, 4))
    w.poly(out, z1, st, holes)
    for h in holes: w.rim(h, z0, z1, st, inward=True)
    for s in (-1, 1): w.box((s*(lw+m)-.04, 0, z1), (s*(lw+m)+.04, low+.1, z1+.07), st, bevel=.02, skip='zyY')
    surround(w, L, hw, 0, spring, rise, n, wide=.26); w.box((-hw-.34, -.24, -.02), (hw+.34, 0, .18), st, bevel=.04, skip='z'); w.quad((-hw, 0, -.02), (hw, 0, -.02), (hw, .08, -deep), (-hw, .08, -deep), st)
    return w


@lru_cache(None)
def pair(L, hw=.36, gap=.42, spring=.85, rise=.55, art='lanc0', deep=.26):
    """三层的一对小尖窗，共用一道披水。"""
    w = Geo(up=1); st = L.t('plain', 3)
    for s in (-1, 1):
        o = lancet(s*(gap/2+hw), hw, 0, spring, rise, 5); w.rim(o, -deep, 0, st, inward=True); cx = s*(gap/2+hw); w.poly(o, -deep, L.w(art), pic=(cx-hw, 0, cx+hw, spring+rise)); w.box((cx-.022, 0, -deep), (cx+.022, spring+rise*.8, -deep+.05), st, skip='zyY')
        with w.push(shift(cx)): surround(w, L, hw, 0, spring, rise, 5, wide=.13, hood=True, stops=False)
    W = gap/2+2*hw+.2; w.box((-W, -.14, 0), (W, 0, .12), st, bevel=.03, skip='z'); return w


@lru_cache(None)
def slit(L, hw=.2, h=1.2, art='lanc1'):
    w = Geo(up=1); st = L.t('plain', 3); o = lancet(0, hw, 0, h, hw*1.5, 4); w.rim(o, -.2, 0, st, inward=True); w.poly(o, -.2, L.w(art), pic=(-hw, 0, hw, h+hw*1.5)); surround(w, L, hw, 0, h, hw*1.5, 4, wide=.12, hood=False); w.box((-hw-.16, -.12, 0), (hw+.16, 0, .1), st, bevel=.025, skip='z'); return w


def portal(w, L, hw, spring, rise, n=9, steps=3, tread=.2, depth=.26, shafts=True, hood=True):
    """层层退进的券门洞，返回 (最外圈半宽, 最外圈拱高, 总深)。墙洞要按外圈开。"""
    A = arch(0, hw, spring, rise, n); path = [(hw, 0, 0)]+[(x, y, 0) for x, y in A]+[(-hw, 0, 0)]; T = steps*tread; D = steps*depth; st = L.t('plain', 3)
    pr = [(T+.26, 0), (T+.26, .05), (T+.02, .05), (T-.02, .02), (T-.02, 0)]; w.sweep(path, (0, 0, 1), pr, L.t('blocks', 2.4))
    p = []
    for k in range(steps): a = T-k*tread; b = -k*depth; p += [(a, b+.0), (a-.06, b), (a-.10, b-.05), (a-.10, b-depth+.04), (a-tread*.9, b-depth)]
    p[0] = (T, .02); p.append((0, -D)); p = [q for i, q in enumerate(p) if i == 0 or q != p[i-1]]; w.sweep(path, (0, 0, 1), p, st, prof_smooth=0)
    if hood:
        o = T+.27; k = (hw+o)/hw; B = arch(0, hw+o, spring, rise+o*1.02, n); w.sweep([(hw+o, spring-.1, 0)]+[(x, y, 0) for x, y in B]+[(-hw-o, spring-.1, 0)], (0, 0, 1), [(.16, 0), (.16, .08), (.08, .17), (0, .17), (-.03, .04)], st)
        for s in (-1, 1): w.box((s*(hw+o+.06)-.13, spring-.32, 0), (s*(hw+o+.06)+.13, spring-.05, .22), st, bevel=.04, skip='z')
    if shafts:
        for k in range(steps):
            x = hw+T-k*tread-.10; z = -k*depth-depth+.11
            for s in (-1, 1):
                w.lathe([(.10, .0), (.10, .10), (.075, .16), (.058, .2), (.058, spring-.22), (.075, spring-.2), (.075, spring-.16), (.11, spring-.03), (.11, spring)], (s*x, 0, z), 7, st, axis=1)
    return hw+T, rise+T*(rise/hw)*.72, D


def door_pair(w, L, hw, h, z, art='door_oak', handle='gold', frame=.0):
    """双开门扇、门槛、门环和踢脚铁板。"""
    P = L.p(art)
    for s in (-1, 1):
        x0, x1 = (0.012, hw) if s > 0 else (-hw, -.012); w.box((x0, .05, z-.09), (x1, h, z), L.c('oak_d'), bevel=.012, skip='zy')
        r = P if s < 0 else Pic(P.mat, (P.rect[2], P.rect[1], P.rect[0], P.rect[3])); w.quad((x0+.012, .06, z+.004), (x1-.012, .06, z+.004), (x1-.012, h-.012, z+.004), (x0+.012, h-.012, z+.004), r)
        cx = s*.15; w.cbox((cx, 1.05, z+.012), (.09, .34, .02), L.c(handle), bevel=.006); w.tube([(cx+.075*math.cos(t), 1.0+.075*math.sin(t), z+.045) for t in np.linspace(0, TAU, 11)[:-1]], .013, 5, L.c(handle), closed=True); w.cbox((cx, 1.08, z+.035), (.035, .035, .04), L.c(handle))
        w.box((x0+.03, .07, z+.004), (x1-.03, .24, z+.016), L.c('iron_l'), skip='z')
    w.box((-hw-.12, 0, z-.1), (hw+.12, .05, z+.34), L.t('plinth', 3), bevel=.015, skip='y')


# ---------------------------------------------------------------- 灯、栏杆、台阶、管子
@lru_cache(None)
def lantern(L, s=1.0, hang=False, top_ring=True):
    """六角铸铁提灯；原点在底（hang 时在顶）。照着参考图里门柱上的灯做。"""
    g = Geo(); ir, au = L.c('iron'), L.c('gold'); z = 0.0; H = .92*s; g.push(shift(z=-H-.12*s) if hang else np.eye(4))
    loft(g, [ngon(0, 0, 0, .16*s, 6), ngon(0, 0, .05*s, .16*s, 6), ngon(0, 0, .09*s, .10*s, 6), ngon(0, 0, .14*s, .19*s, 6)], ir, cap_bot=ir)
    loft(g, [ngon(0, 0, .15*s, .155*s, 6), ngon(0, 0, .58*s, .245*s, 6)], L.lamp)
    a, b = np.array(ngon(0, 0, .14*s, .175*s, 6)), np.array(ngon(0, 0, .59*s, .268*s, 6))
    for p, q in zip(a, b): g.bar(p, q, .026*s, ir)
    for r, zz in ((.18, .145), (.275, .59)): R = np.array(ngon(0, 0, zz*s, r*s, 6)); [g.bar(R[i], R[(i+1) % 6], .035*s, ir) for i in range(6)]
    loft(g, [ngon(0, 0, .60*s, .31*s, 6), ngon(0, 0, .64*s, .30*s, 6), ngon(0, 0, .76*s, .13*s, 6), ngon(0, 0, .80*s, .15*s, 6), ngon(0, 0, .87*s, .05*s, 6)], ir, cap_bot=ir)
    g.lathe([(.05*s, .86*s), (.055*s, .9*s), (.02*s, .95*s), (.035*s, 1.0*s), (0, 1.1*s)] if not hang else [(.05*s, .86*s), (.02*s, .95*s), (.02*s, 1.05*s)], (0, 0, 0), 6, au)
    g.pop(); return g


@lru_cache(None)
def wall_lantern(L, s=.8):
    """墙上的挑臂灯，墙面空间，原点在墙上支架处。"""
    w = Geo(up=1); ir = L.c('iron'); w.box((-.07*s, -.22*s, 0), (.07*s, .22*s, .03), ir, bevel=.01, skip='z'); w.tube([(0, -.1*s, .02), (0, .04*s, .2*s), (0, .22*s, .34*s), (0, .3*s, .5*s)], .018*s+.004, 5, ir)
    m = np.eye(4); m[:3, :3] = [[1, 0, 0], [0, 0, 1], [0, -1, 0]]; m[:3, 3] = (0, .28*s, .5*s); w.add(lantern(L, s, hang=True), m); return w


def railing(g, L, pts, h=1.05, post=1.8, surf='steel', gap=.13, r=.022, rail=.05, mid=True, ends=True, bars=True, posts=True):
    """扶手栏杆：立柱、上下横杆、竖条，可以跟着坡走。"""
    s = L.c(surf); P = np.asarray(pts, float); up = np.array([0, 0, 1.0])
    for a, b in zip(P, P[1:]):
        v = b-a; l = np.linalg.norm(v[:2]); n = max(1, round(l/post))
        g.bar(a+up*h, b+up*h, rail, s, h=rail*.8, caps=ends); g.bar(a+up*.12, b+up*.12, rail*.6, s)
        if posts:
            for i in range(n+1):
                if i == n and not np.allclose(b, P[-1]): continue
                p = a+v*i/n; g.box((p[0]-.024, p[1]-.024, p[2]), (p[0]+.024, p[1]+.024, p[2]+h), s, skip='zZ')
        if bars:
            m = max(1, int(l/gap)); t = (np.arange(m)+.5)/m; C = a[None, :2]+v[None, :2]*t[:, None]; z = a[2]+v[2]*t
            th = np.arange(4)*TAU/4+TAU/8; o = np.stack([np.cos(th), np.sin(th)], 1)*r*.62; i, j = np.arange(4), (np.arange(4)+1) % 4
            A = np.concatenate([C[:, None]+o[None], np.repeat((z+.13)[:, None, None], 4, 1)], 2); B = np.concatenate([C[:, None]+o[None], np.repeat((z+h-.03)[:, None, None], 4, 1)], 2)
            g.quads(np.stack([A[:, i], A[:, j], B[:, j], B[:, i]], 2).reshape(-1, 4, 3), s)


def steps(g, x0, x1, y0, z0, n, rise, tread, surf, dirn=1, axis='y', side=None, bevel=.02):
    """一跑台阶：从 (y0,z0) 起往 dirn 方向升 n 级，每级是一整块石板。"""
    for i in range(n):
        a = y0+dirn*i*tread; b = y0+dirn*n*tread; lo, hi = min(a, b), max(a, b)
        bx = ((x0, lo, z0+i*rise-(.02 if i else 0)), (x1, hi, z0+(i+1)*rise)) if axis == 'y' else ((lo, x0, z0+i*rise-(.02 if i else 0)), (hi, x1, z0+(i+1)*rise))
        # 每级只露出踏面前缘和立面，里面的部分被上一级盖住
        front = (b-dirn*0, ) ; g.box(*bx, surf, bevel=bevel, skip='z')


def downpipe(w, L, x, y0, y1, z=.1, surf='iron_l', hopper=True):
    s = L.c(surf); w.tube([(x, y0+.12, z+.12), (x, y0+.22, z), (x, y1, z)], .05, 6, s)
    for y in np.arange(y0+1.2, y1-.3, 2.6): w.cbox((x, y, z*.55), (.15, .05, z*1.1), s)
    if hopper: loft(w, [[(x-.07, y1, z-.07), (x-.07, y1, z+.07), (x+.07, y1, z+.07), (x+.07, y1, z-.07)], [(x-.15, y1+.2, z-.09), (x-.15, y1+.2, z+.13), (x+.15, y1+.2, z+.13), (x+.15, y1+.2, z-.09)], [(x-.15, y1+.32, z-.09), (x-.15, y1+.32, z+.13), (x+.15, y1+.32, z+.13), (x+.15, y1+.32, z-.09)]], s)


@lru_cache(None)
def ac_unit(L, v=0):
    """墙上的空调外机，带支架和风扇罩。墙面空间，原点在背面下沿中点。"""
    w = Geo(up=1); b = L.c('white'); w.box((-.4, 0, .06), (.4, .58, .36), b, bevel=.02, skip=''); d = L.c('alu_d'); w.lathe([(.225, 0), (.225, .02), (.2, .03), (0, .03)], (-.12, .29, .355), 14, L.c('dim'), axis=2)
    for r in (.21, .14, .07): w.tube([(-.12+r*math.cos(t), .29+r*math.sin(t), .392) for t in np.linspace(0, TAU, 13)[:-1]], .006, 3, L.c('alu'), closed=True)
    for k in range(4): w.box((.18, .12+.1*k, .36), (.36, .14+.1*k, .366), d, skip='z')
    for x in (-.28, .28): w.box((x-.02, -.05, 0), (x+.02, 0, .36), L.c('steel_d')); w.bar((x, -.28, .01), (x, -.03, .3), .025, L.c('steel_d'))
    w.tube([(.4, .12, .16), (.5, .12, .16), (.5, -.5, .10), (.5, -.9, .06)], .028, 5, L.c('cream')); return w


@lru_cache(None)
def finial(L, s=1.0, surf='trim'):
    g = Geo(); st = L.t('plain', 3) if surf == 'trim' else L.c(surf)
    g.lathe([(.10*s, 0), (.07*s, .10*s), (.05*s, .2*s), (.13*s, .32*s), (.14*s, .38*s), (.05*s, .5*s), (.045*s, .58*s), (.09*s, .68*s), (.03*s, .82*s), (0, .95*s)], (0, 0, 0), 6, st, smooth=False); return g


@lru_cache(None)
def pinnacle(L, w=.21, shaft=.85, spire=1.35):
    """扶壁顶上的小尖塔：四面小山墙、四棱锥、卷叶。"""
    g = Geo(); st, tr = L.stone, L.t('plain', 3); loft(g, [sq(0, 0, 0, w), sq(0, 0, shaft, w)], tr); e = w*1.28
    loft(g, [sq(0, 0, shaft-.1, w), sq(0, 0, shaft-.06, e), sq(0, 0, shaft, e), sq(0, 0, shaft+.03, w)], tr)
    for k in range(4):
        with g.push(rotz(k*math.pi/2)):
            g.tris([[(-w, -w-.03, shaft), (w, -w-.03, shaft), (0, -w-.03, shaft+w*2.0)]], tr); g.quads([[(w, -w-.03, shaft), (w, 0, shaft), (0, 0, shaft+w*2.0), (0, -w-.03, shaft+w*2.0)], [(-w, 0, shaft), (-w, -w-.03, shaft), (0, -w-.03, shaft+w*2.0), (0, 0, shaft+w*2.0)]], tr)
    b = w*.86; loft(g, [sq(0, 0, shaft+.05, b), sq(0, 0, shaft+spire, .03)], tr)
    for t in (.36, .58, .78):
        r = b*(1-t)+.03*t; z = shaft+.05+(spire-.05)*t
        for sx in (-1, 1):
            for sy in (-1, 1): c = np.array([sx*r, sy*r, z]); o = np.array([sx, sy, .5])*.062; g.tris([[c+(sx*.0, 0, -.05), c+o, c+(-sx*.05, 0, .03)], [c+(0, 0, -.05), c+(0, -sy*.05, .03), c+o]][:: 1 if sx*sy > 0 else -1] if sx*sy > 0 else [[c+(0, 0, -.05), c+(-sx*.05, 0, .03), c+o], [c+(0, 0, -.05), c+o, c+(0, -sy*.05, .03)]], tr)
    g.add(finial(L, .42), shift(z=shaft+spire-.06)); return g


def buttress(w, L, secs, hw=.31, c=.05):
    """分级收进的扶壁，secs=[(高, 出挑, 半宽)…]，竖段用石墙、斜面用素石。"""
    def ring(h, d, b): return [(-b, h, 0), (-b, h, d-c), (-b+c, h, d), (b-c, h, d), (b, h, d-c), (b, h, 0)]
    S = [ring(h, d, b) for h, d, b in secs]; surf = [L.stone if abs(a[1]-b[1]) < 1e-6 and abs(a[2]-b[2]) < 1e-6 else L.t('plain', 3) for a, b in zip(secs, secs[1:])]
    loft(w, S, surf, closed=False)


def gable_coping(w, L, hw, y0, y1, d=.3, z=0.0, kneel=True, crockets=0, back=.35, fin=1.0):
    """山墙压顶：两条斜石、墙角托石、顶上尖饰，crockets 是每边的卷叶数。z 是墙面位置。"""
    st = L.t('plain', 3); P = [(hw+.16, y0-.10, z), (0, y1, z), (-hw-.16, y0-.10, z)]
    w.sweep(P, (0, 0, 1), [(-.04, -back), (.13, -back), (.17, -back+.05), (.17, d-.05), (.13, d), (.02, d), (-.04, .05)], st)
    if kneel:
        for s in (-1, 1): w.box((s*(hw+.1)-.24, y0-.42, z-back*.6), (s*(hw+.1)+.24, y0-.04, z+d+.02), st, bevel=.04, skip='')
    if crockets:
        dx, dy = hw, y1-y0; ln = math.hypot(dx, dy); n = np.array([dy, dx])/ln
        for s in (-1, 1):
            for i in range(crockets):
                t = (i+.7)/(crockets+.4); x, y = s*hw*(1-t), y0+(y1-y0)*t; w.ball((x+s*n[0]*.2, y+n[1]*.2, z+d*.35), .085, st, 5, 3, 1.25)
    if fin:
        m = np.eye(4); m[:3, :3] = [[1, 0, 0], [0, 0, 1], [0, -1, 0]]; m[:3, 3] = (0, y1+.12, z+d*.3); w.add(finial(L, fin), m)


def ridge_tiles(g, L, a, b, r=.13, surf='slate_c', fin=True):
    s = L.c('roofnavy'); g.tube([a, b], r, 6, s)
    if fin:
        for p in (a, b): g.add(finial(L, .8, 'iron'), shift(*p))


def picture(w, surf, x, y, z, ww, h, frame=None, fw=.04, fd=.03, b=.5):
    """贴一张画（招牌、海报），可以带框。"""
    w.quad((x-ww/2, y-h/2, z), (x+ww/2, y-h/2, z), (x+ww/2, y+h/2, z), (x-ww/2, y+h/2, z), surf, b=b)
    if frame:
        for q in (((x-ww/2-fw, y+h/2, z-.01), (x+ww/2+fw, y+h/2+fw, z+fd)), ((x-ww/2-fw, y-h/2-fw, z-.01), (x+ww/2+fw, y-h/2, z+fd)), ((x-ww/2-fw, y-h/2, z-.01), (x-ww/2, y+h/2, z+fd)), ((x+ww/2, y-h/2, z-.01), (x+ww/2+fw, y+h/2, z+fd))): w.box(*q, frame, bevel=.006, skip='z')


def ivy(w, L, rng, x0, x1, h, vines=5, step=.34, size=.62):
    """爬墙的常春藤：几条藤从墙根往上爬、边爬边分叉，叶片团沿藤一路叠上去，下密上疏。墙面空间，墙根 y=0。"""
    k = L.k('ivy'); C, N, G = [], [], []
    def leaf(x, y, s):
        a = rng.uniform(-.6, .6); c, q = math.cos(a)*s, math.sin(a)*s; z = .03+.09*rng.random(); n = np.array([rng.uniform(-.55, .55), rng.uniform(.15, .55), .9]); n /= np.linalg.norm(n)
        C.append([(x+u*c-v*q, y+u*q+v*c, z+.10*(v+.5)*rng.uniform(.4, 1.4)) for u, v in ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5))]); N.append([n]*4); G.append([.04, .04, .22, .22])
    def climb(x, y, d, s, top, depth):
        while y < top:
            t = y/h; leaf(x, y, s*rng.uniform(.8, 1.2)*(1.12-.5*t))
            if t < .45: leaf(x+rng.uniform(-.34, .34), y+rng.uniform(-.2, .2), s*rng.uniform(.8, 1.15))
            d = d*.8+rng.uniform(-.30, .30); d = max(-1.0, min(1.0, d)); x = x+d*step*.8; y += step*rng.uniform(.6, 1.1)
            if x < x0 or x > x1: d = -d; x = min(max(x, x0), x1)
            if depth < 2 and rng.random() < .16: climb(x, y, -d+rng.uniform(-.4, .4), s*.86, min(top, y+rng.uniform(.6, 1.8)), depth+1)
    for i in range(vines): climb(x0+(x1-x0)*(i+rng.uniform(.2, .8))/vines, .12, rng.uniform(-.5, .5), size, h*rng.uniform(.45, 1.0), 0)
    for i in range(int((x1-x0)/.32)): leaf(x0+(i+.5)*.32+rng.uniform(-.1, .1), .16+.10*rng.random(), size*1.05)
    w.quads(C, k, N=np.array(N), g=np.array(G))
