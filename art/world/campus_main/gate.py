"""校门：石砌门柱、敞开的铸铁门、横幅、花坛、门卫室，以及门内的校训石。"""
import math
import numpy as np
from kit import *
from parts import *
from trees import bush, tufts, petals
from data import G0

GY = -70.9              # 门柱中心线
PX, PH = 4.65, .85      # 门柱中心和半宽


def pillar(g, L, x, y, plaque):
    tr, st = L.t('plain', 3), L.stone; a = PH
    loft(g, [sq(x, y, 0, a+.16), sq(x, y, .62, a+.16), sq(x, y, .74, a+.04), sq(x, y, .80, a+.04), sq(x, y, .84, a)], [L.t('plinth', 3), tr, tr, tr])
    for n in ((0, -1), (1, 0), (0, 1), (-1, 0)):
        w = Geo(up=1); inner = [(-.52, 1.12), (.52, 1.12), (.52, 3.62), (-.52, 3.62)]; w.poly([(-a, .84), (a, .84), (a, 3.95), (-a, 3.95)], 0, st, [inner]); w.poly(inner, -.07, st); w.sweep([(p[0], p[1], 0) for p in inner], (0, 0, 1), [(.07, 0), (.07, .035), (.02, .05), (0, .02), (0, -.07)], tr, closed=True)
        if n[1]:
            w.box((-.36, 2.42, -.07), (.36, 3.5, -.045), tr, bevel=.01, skip='z'); q = L.k('crest'); w.quad((-.34, 2.43, -.028), (.34, 2.43, -.028), (.34, 3.49, -.028), (-.34, 3.49, -.028), q)
        if n == (0, -1):
            if plaque: w.box((-.235, 1.14, -.07), (.235, 2.35, .02), L.c('bronze'), bevel=.015, skip='z'); picture(w, L.p('plate_gate'), 0, 1.745, .024, .29, 1.15)
            else: w.box((-.36, 1.86, -.07), (.36, 2.12, -.02), L.c('oak_d'), bevel=.012, skip='z'); picture(w, L.p('plate_visit'), 0, 1.99, -.016, .66, .2); w.box((-.09, 1.36, -.07), (.09, 1.64, .0), L.c('alu_d'), bevel=.015, skip='z'); w.box((-.055, 1.55, 0), (.055, 1.6, .006), L.c('dim'), skip='z'); w.lathe([(.026, 0), (.026, .012), (0, .016)], (0, 1.44, 0), 8, L.c('gold'), axis=2)
        g.add(w, wall((x+n[0]*a, y+n[1]*a, 0), n))
    loft(g, [sq(x, y, 3.95, a), sq(x, y, 4.02, a+.05), sq(x, y, 4.12, a+.05), sq(x, y, 4.24, a+.20), sq(x, y, 4.38, a+.20), sq(x, y, 4.46, a+.11), sq(x, y, 4.60, a+.11), sq(x, y, 4.86, .40), sq(x, y, 5.0, .34), sq(x, y, 5.08, .40), sq(x, y, 5.14, .40)], [tr, L.t('leaf', 1.7), tr, tr, tr, tr, tr, tr, tr, tr], cap_top=tr); g.add(lantern(L, 1.55), shift(x, y, 5.13))


def leaf(L, w=3.52, h=3.75):
    """一扇铁门：门轴在 x=0，向 +x 展开；弧形上沿，中段一排圆环，下半加密短杆，金色矛尖。"""
    g = Geo(); ir, au = L.c('iron'), L.c('gold'); n = 23; xs = np.linspace(.13, w-.10, n); top = lambda x: h-.50*(x/w)**1.5
    C = np.stack([xs, np.zeros(n)], 1); g.bars(C, .0125, .12, np.array([top(x) for x in xs]), ir, 4, .20, au, 2.0); m = (xs[1:]+xs[:-1])/2; g.bars(np.stack([m, np.zeros(n-1)], 1), .0095, .12, np.full(n-1, 1.05), ir, 4, .12, ir, 1.8)
    for z, t in ((.12, .06), (.72, .035), (1.55, .045), (1.86, .045)): g.bar((0, 0, z), (w, 0, z), .045, ir, h=t)
    a = np.linspace(0, w, 13); g.tube([(x, 0, top(x)-.06) for x in a], .024, 5, ir); g.tube([(x, 0, top(x)-.30) for x in a], .017, 5, ir)
    k = 11
    for i in range(k): c = w*(i+.5)/k; g.tube([(c+.118*math.cos(t), 0, 1.705+.118*math.sin(t)) for t in np.linspace(0, TAU, 13)[:-1]], .011, 4, ir, closed=True)
    e = Geo(up=1); e.lathe([(.31, 0), (.31, .02), (.265, .035), (.255, .02), (0, .02)], (0, 0, 0), 24, au, axis=2); r = L.p('emblem').rect; e.poly(circle(0, 0, .255, 24), .024, L.p('emblem'), pic=(-.262, -.262, .262, .262))
    for s in (-1, 1): g.add(e, wall((w*.5, s*.016, 2.42), (0, s)))
    for x, hh, rr in ((0, h+.28, .05), (w, top(w)+.12, .036)): g.cyl((x, 0, .02), rr, hh-.02, 8, ir); g.lathe([(rr*1.5, 0), (rr*1.5, .04), (rr*.8, .07), (rr*1.7, .16), (rr*1.5, .23), (0, .32)], (x, 0, hh), 8, au)
    g.bar((w-.05, .0, .02), (w-.05, 0, .55), .03, ir); g.cbox((w-.12, 0, 1.25), (.2, .07, .26), ir, bevel=.01); g.tube([(w-.16, .035, 1.28), (w-.16, .10, 1.28), (w-.16, .10, 1.12)], .012, 5, au); return g


def banner(g, L):
    """横幅：两层布夹住，四角用绳子拴在门柱的吊环上。"""
    x0, z0, z1, y = 3.55, 3.18, 4.18, GY-.62; p = L.p('banner')
    def fn(P, U, V, s=1): k = np.sin(U*math.pi); P = P.copy(); P[..., 2] -= .10*k*(1-.35*V); P[..., 1] += s*0+(.10*np.sin(U*9.0+.6)*k*(1-V*.7)-.05*k); return P
    gg = lambda U, V: np.sin(U*math.pi)**.7*(1-V)*.55+.12*np.sin(U*math.pi)
    g.grid((-x0, y, z0), (x0, y, z0), (x0, y, z1), (-x0, y, z1), 26, 4, p, fn=fn, g=gg); g.grid((x0, y+.012, z0), (-x0, y+.012, z0), (-x0, y+.012, z1), (x0, y+.012, z1), 26, 4, p, fn=lambda P, U, V: fn(P, 1-U, V), g=gg)
    for s in (-1, 1):
        for z, zz in ((z0+.03, z0-.12), (z1-.03, z1+.16)): g.tube([(s*x0, y+.006, z), (s*(PX-PH-.02), y+.03, zz)], .012, 4, L.c('cream')); g.tube([(s*(PX-PH), y+.03+.05*math.cos(t), zz+.05*math.sin(t)) for t in np.linspace(0, TAU, 9)[:-1]], .012, 4, L.c('gold_d'), closed=True)
        g.tube([(s*x0, y+.006, z0-.02), (s*x0, y+.006, z1+.02)], .02, 5, L.c('oak'))


def planter(g, col, L, rng, x0, x1, y0, y1, h=.62, z=.0, n=None, flowers=True, t=.26):
    """石砌花坛：勒脚、石墙、压顶、土、灌木。"""
    tr = L.t('plain', 3); P = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; q = [(*p, z) for p in P]; g.sweep(q, (0, 0, 1), [(.05, 0), (.05, .16), (0, .2), (0, h-.12)], L.stone, closed=True); g.sweep(q, (0, 0, 1), [(0, h-.12), (.06, h-.10), (.06, h-.02), (.03, h), (-t+.03, h), (-t, h-.03), (-t, h-.16)], tr, closed=True); g.quad((x0+t, y0+t, z+h-.12), (x1-t, y0+t, z+h-.12), (x1-t, y1-t, z+h-.12), (x0+t, y1-t, z+h-.12), L.c('soil'))
    w, d = x1-x0-2*t, y1-y0-2*t; r = min(w, d)*.62; m = n or max(1, round(max(w, d)/(r*1.15)))
    for i in range(m):
        c = (i+.5)/m; bx, by = (x0+t+w*c, (y0+y1)/2) if w >= d else ((x0+x1)/2, y0+t+d*c); bush(g, L, rng, bx+rng.uniform(-.05, .05), by+rng.uniform(-.04, .04), z+h-.12, r*rng.uniform(.88, 1.1), .82, 14, ('bush',) if flowers else ('leaf0', 'leaf1'))
    if col: col.box((x0-.05, y0-.05, 0), (x1+.05, y1+.05, z+h+.35))


def guardhouse(g, col, L, rng, cx, cy, lay):
    hx, hy, h = 1.8, 1.6, 2.75; tr = L.t('plain', 3); wh = L.c('cream'); wd = L.c('oak'); z = G0
    g.box((cx-hx-.25, cy-hy-.25, 0), (cx+hx+.25, cy+hy+.25, z+.12), tr, bevel=.03, skip='z'); zf = z+.12
    sides = [((-1, 0), hy), ((0, -1), hx), ((1, 0), hy), ((0, 1), hx)]
    for k, (n, hw) in enumerate(sides):
        w = Geo(up=1); op = [(0, 1.05, 1.0, 2.15), (0, .95, 1.0, 2.15), None, (-.55, .45, 0, 2.1)][k]
        if op is None: cell(w, -hw, hw, 0, h, L.conc)
        else: cell(w, -hw, hw, 0, h, L.conc, op)
        if op:
            c, b, s, t = op; r = [(c-b, s+.004), (c+b, s+.004), (c+b, t), (c-b, t)]; w.rim(r, -.14, 0, tr, inward=True)
            if k < 2:
                w.poly(r, -.14, L.w('guard'), pic=(c-b, s, c+b, t), b=.95); w.box((c-.03, s, -.14), (c+.03, t, -.07), wd, bevel=.01, skip='zyY'); w.box((c-b-.1, s-.10, -.05), (c+b+.1, s+.012, .26 if k == 0 else .12), wd, bevel=.02, skip='z')
                w.sweep([(p[0], p[1], 0) for p in r], (0, 0, 1), [(.09, 0), (.09, .035), (0, .035), (0, -.02)], wd, closed=True)
            else:
                w.box((c-b+.02, .03, -.12), (c+b-.02, t-.02, -.07), L.c('sky_d'), bevel=.012, skip='z'); w.box((c-.24, 1.25, -.07), (c+.24, 1.85, -.062), L.c('alu'), skip='z'); w.quad((c-.21, 1.28, -.058), (c+.21, 1.28, -.058), (c+.21, 1.82, -.058), (c-.21, 1.82, -.058), L.w('frost'), b=.95); w.cbox((c+.30, 1.02, -.03), (.03, .16, .06), L.c('steel'), bevel=.008); w.box((c-b-.08, -.0, -.12), (c+b+.08, .035, .16), tr, bevel=.01, skip='y')
        # 石勒脚、木腰线
        if k < 3: w.box((-hw-.05, 0, 0), (hw+.05, .75, .06), L.stone, skip='zxXy'); w.box((-hw-.09, .75, 0), (hw+.09, .84, .10), tr, bevel=.02, skip='zxX')
        if k == 0: w.box((-.62, 2.28, 0), (.62, 2.64, .05), wd, bevel=.012, skip='z'); picture(w, L.p('plate_guard'), 0, 2.46, .055, 1.1, .3); w.lathe([(.05, 0), (.05, .02), (.0, .02)], (0, 0, 0), 6, wd, axis=2); w.add(wall_lantern(L, .62), shift(1.35, 1.95))
        if k == 1: picture(w, L.p('plate_visit'), 0, .5, .066, .8, .24)
        if k == 2: w.add(ac_unit(L), shift(.5, .5, .0)); picture(w, L.p('meter'), -.9, 1.6, .06, .3, .37); w.box((-1.08, 1.38, 0), (-.72, 1.82, .055), L.c('alu_d'), skip='z'); downpipe(w, L, -1.35, 0, h-.2, .08, 'steel')
        if k == 3: picture(w, L.p('note3'), .55, 1.55, .012, .42, .56, wd, .03, .02); w.box((.2, .84, 0), (1.3, .9, .3), wd, bevel=.015, skip='z')
        g.add(w, wall((cx+n[0]*hx, cy+n[1]*hy, zf), n))
    # 四角木柱、出檐、四坡石板顶
    for sx in (-1, 1):
        for sy in (-1, 1): g.box((cx+sx*hx-.09, cy+sy*hy-.09, zf), (cx+sx*hx+.09, cy+sy*hy+.09, zf+h), wd, bevel=.015, skip='zZ')
    z1 = zf+h; e = .5; A = [(cx-hx-e, cy-hy-e), (cx+hx+e, cy-hy-e), (cx+hx+e, cy+hy+e), (cx-hx-e, cy+hy+e)]; g.quad(*[(*p, z1-.06) for p in A[::-1]], L.b('plank_w', 5)); g.sweep([(*p, z1-.06) for p in A], (0, 0, 1), [(0, 0), (.05, .02), (.05, .13), (0, .16)], wd, closed=True); r0, r1 = (cx-.35, cy, z1+1.25), (cx+.35, cy, z1+1.25); B = [(p[0]+(-.04 if p[0] < cx else .04), p[1]+(-.04 if p[1] < cy else .04), z1+.09) for p in A]
    g.quads([[B[0], B[1], r1, r0], [B[2], B[3], r0, r1]], L.slate); g.tris([[B[1], B[2], r1], [B[3], B[0], r0]], L.slate)
    for p, r in ((B[0], r0), (B[1], r1), (B[2], r1), (B[3], r0)): g.tube([p, r], .055, 5, L.c('roofnavy'))
    g.tube([r0, r1], .07, 6, L.c('roofnavy')); g.add(finial(L, .6, 'iron'), shift(cx-.35, cy, z1+1.22)); g.add(finial(L, .6, 'iron'), shift(cx+.35, cy, z1+1.22)); g.cyl((cx+1.0, cy+.7, z1+.2), .09, 1.06, 8, L.c('steel')); g.lathe([(0, .02), (.16, -.005), (.16, .01), (.0, .12)], (cx+1.0, cy+.7, z1+1.2), 8, L.c('steel_d'))
    col.box((cx-hx-.3, cy-hy-.3, 0), (cx+hx+.3, cy+hy+.3, 5)); lay.lamp((cx-hx-.45, cy-1.35, zf+2.0), range=6)
    lay.spot('guard_window', 'talk', '门卫室窗口', (cx-hx-1.15, cy, G0), 90); lay.stand((cx-hx-1.0, cy-1.25), 45, 'stand', 'staff'); lay.prop('mailbox', cx-hx-.75, cy+hy+.6, 270); lay.prop('bins', cx+.4, cy+hy+1.0, 0)


def motto(g, col, L, rng, cx, cy, yaw, lay):
    """校训石：一块立着的天然石，嵌「静水流深」。"""
    m = rotz(-math.radians(yaw)+math.pi, (cx, cy, 0)); g.push(m); tr = L.t('plain', 3); st = L.c('stone')
    g.box((-1.75, -.65, 0), (1.75, .65, .38), L.stone, bevel=.05, skip='z'); g.box((-1.85, -.75, .38), (1.85, .75, .50), tr, bevel=.04, skip='')
    n = 14; secs = []
    for z, sx, sy in ((.5, 1.42, .42), (.9, 1.52, .45), (1.4, 1.46, .42), (1.8, 1.28, .37), (2.08, .95, .28), (2.2, .52, .16)): secs.append([(sx*math.copysign(abs(math.cos(a))**.62, math.cos(a))*(1+.05*math.sin(a*3+z*2)), sy*math.copysign(abs(math.sin(a))**.62, math.sin(a))*(1+.07*math.cos(a*2+z*3)), z+.05*math.sin(a*2+z)) for a in np.arange(n)*TAU/n])
    loft(g, secs, L.stone, cap_top=L.stone); w = Geo(up=1); w.box((-1.12, .98, -.1), (1.12, 1.72, .075), L.c('stone_d'), bevel=.03, skip='z'); picture(w, L.p('motto'), 0, 1.35, .08, 2.10, .64); g.add(w, wall((0, -.42, 0), (0, -1)))
    for x, r in ((-1.45, .42), (1.42, .46), (-.9, .30), (.95, .32)): bush(g, L, rng, x, -1.05, .12, r, .8, 9)
    g.pop(); a = math.radians(-yaw)+math.pi; c, s = math.cos(a), math.sin(a); f = lambda x, y: (cx+x*c-y*s, cy+x*s+y*c); col.prism([f(-1.9, -1.4), f(1.9, -1.4), f(1.9, .8), f(-1.9, .8)], 0, 2.2)


def build(g, col, L, rng, A, lay):
    tr = L.t('plain', 3)
    for s in (-1, 1): pillar(g, L, s*PX, GY, s > 0); col.box((s*PX-PH-.16, GY-PH-.16, 0), (s*PX+PH+.16, GY+PH+.16, 7)); lay.lamp((s*PX, GY, 5.85), range=9)
    d = leaf(L); th = math.radians(80)
    for s, nm in ((-1, 'L'), (1, 'R')):
        x = s*(PX-PH-.09); w = Geo(); w.add(d, rotz(th if s < 0 else math.pi-th)); name = f'A_Gate_{nm}'; A[name] = (w, np.array([x, GY, G0+.02])); c, q = math.cos(th)*(1 if s < 0 else -1), math.sin(th); col.into('C_'+name[0:]).wall((x, GY+.02), (x+c*3.52, GY+q*3.52), 4.0, t=.14); col.into(None); lay.mover(name, 'turn', (0, 1, 0), 80 if s < 0 else -80, 2.4, 'switch')
        for z in (.55, 3.35): g.box((s*(PX-PH-.10)-.06, GY-.07, z), (s*(PX-PH+.02)+.06, GY+.07, z+.12), L.c('iron'), bevel=.01)
    g.box((-PX+PH, GY-.05, G0-.02), (PX-PH, GY+.05, G0+.012), L.c('steel_d'), skip='zxX'); g.box((-PX+PH, GY-.62, G0-.02), (PX-PH, GY-.50, G0+.008), L.t('plain', 3), skip='zxX'); banner(g, L)
    # 门柱两边：矮墙铁栅栏往里收一截，前面是花坛
    from ground import low_wall, railings, pier
    for s in (-1, 1):
        a, b = s*(PX+PH), s*12.6; p, q = (min(a, b), GY), (max(a, b), GY); low_wall(g, L, p, q, 1.18, .46); railings(g, L, (p[0]+.02, GY), (q[0]-.35 if s > 0 else q[0]-.02, GY), 1.2, 2.75, .15, 4, tip=.22) if s > 0 else railings(g, L, (p[0]+.35, GY), (q[0]-.02, GY), 1.2, 2.75, .15, 4, tip=.22)
        pier(g, L, b, GY, .82, 3.15, ball=True); pier(g, L, b, -72.45, .78, 2.9, ball=True); lo, hi = GY, -72.45; low_wall(g, L, (b, hi+.3), (b, lo-.3), .92, .42); railings(g, L, (b, hi+.35), (b, lo-.35), .95, 2.3, .15, 4)
        planter(g, col, L, rng, *sorted((s*6.05, s*12.1)), -72.78, GY-.52, .62, 0, 5); col.box((min(a, b)-.2, GY-.36, 0), (max(a, b)+.2, GY+.36, 7)); col.box((b-.4, -73, 0), (b+.4, GY+.3, 7))
    guardhouse(g, col, L, rng, 10.4, -66.6, lay); motto(g, col, L, rng, -8.9, -65.4, 150, lay)
    lay.spot('gate_photo', 'photo', '校门前合影', (0, -66.0), 0); lay.spot('motto', 'look', '校训石', (-7.6, -67.9), 330)
