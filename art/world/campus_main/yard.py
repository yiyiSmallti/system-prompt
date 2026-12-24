"""院子里的东西：正楼平台、喷泉、公告栏、旗杆、社团摊位、大樱花和环形长椅、水池、连廊、售货机角、紫藤架、车棚、温室、焚化炉角落。"""
import math
import numpy as np
from kit import *
from parts import *
from trees import cards, petals, tufts
from trees import *
from data import G0
from ground import FX, FY, SAK, POND, HALL_X, HALL_Y0, HALL_Y1, flower_arc, rect

T = 0.60


def bench_seat(g, L, pts, w=.46, z=.45, slats=3, th=.05, name='wood'):
    """沿一条线铺的木条坐面。"""
    p = np.asarray(pts, float); s = L.c(name)
    for k in range(slats):
        a = -w/2+w*(k+.5)/slats; hw = w/slats*.44; path = np.concatenate([p[:, :2], np.full((len(p), 1), z-th)], 1); g.sweep(path, (0, 0, 1), [(a-hw, 0), (a+hw, 0), (a+hw, th-.012), (a+hw-.012, th), (a-hw+.012, th), (a-hw, th-.012), (a-hw, 0)], s, caps=True)


def balustrade(g, col, L, a, b, z=T, h=.62, ends=True):
    """平台边上的矮石栏：四叶饰栏板、压顶、小墩。"""
    a, b = np.asarray(a, float), np.asarray(b, float); d = b-a; l = np.linalg.norm(d); d /= l; tr = L.t('plain', 3); P = [(*a, z), (*b, z)]
    for sg, p in ((1, P), (-1, P[::-1])): g.sweep(p, (0, 0, 1), [(.13, 0), (.13, .10), (.09, .12)], tr); g.sweep(p, (0, 0, 1), [(.09, .12), (.09, h-.12)], L.t('quatre', 3.0)); g.sweep(p, (0, 0, 1), [(.09, h-.12), (.17, h-.09), (.17, h-.02), (.13, h), (0, h)], tr)
    n = max(1, round(l/4.2))
    for i in range(n+1):
        if not ends and i in (0, n): continue
        c = a+d*l*i/n; loft(g, [sq(*c, z, .23), sq(*c, z+.14, .23), sq(*c, z+.16, .20), sq(*c, z+h-.02, .20), sq(*c, z+h+.02, .26), sq(*c, z+h+.12, .26), sq(*c, z+h+.26, .05)], tr, cap_top=tr)
    col.wall(a, b, z+1.1, t=.4)


def hall_base(g, col, L, rng, lay):
    """正楼脚下的石台：0.6 米高，三级台阶，边上矮石栏和花坛。"""
    tr = L.t('plain', 3); st = L.t('blocks', 3); O = rect(-HALL_X, HALL_Y0, HALL_X, HALL_Y1); H = [[(-29.8, -4.8), (-2.95, -4.8), (-2.95, 10.8), (-29.8, 10.8)], [(2.95, -4.8), (29.8, -4.8), (29.8, 10.8), (2.95, 10.8)]]; ex = []
    for x in np.arange(-32, 32.1, 1.6): ex += [(x, y) for y in (-11, -9.2, -7.6, -6.5, -5.6, 11.6, 12.8)]
    for y in np.arange(-4, 13, 1.6): ex += [(x, y) for x in (-32, -30.7, 30.7, 32, -2, 0, 2)]
    ex = [p for p in ex if not any(inside([p], h)[0] for h in H)]; g.poly(O, T, L.pave2, H, extra=ex)
    # 立面：石勒脚加压边
    for a, b in (((HALL_X, HALL_Y0), (HALL_X, HALL_Y1)), ((HALL_X, HALL_Y1), (19.2, HALL_Y1)), ((19.2, HALL_Y1), (6, HALL_Y1)), ((-6, HALL_Y1), (-15.0, HALL_Y1)), ((-19.2, HALL_Y1), (-HALL_X, HALL_Y1)), ((-HALL_X, HALL_Y1), (-HALL_X, HALL_Y0)), ((-HALL_X, HALL_Y0), (-24, HALL_Y0)), ((24, HALL_Y0), (HALL_X, HALL_Y0))): g.sweep([(*a, 0), (*b, 0)], (0, 0, 1), [(.10, 0), (.10, .20), (.03, .26), (.03, T-.12), (.08, T-.09), (.08, T-.01), (.05, T+.002), (-.3, T+.002)], st, caps=True)
    def flight(x0, x1, y, d):
        for i in (0, 1): a = y+d*(.66-.33*i); g.box((x0+.002*i, min(a, y), G0+.16*i-.02), (x1-.002*i, max(a, y), G0+.16*(i+1)), st, bevel=.022, skip='z'+('Y' if d < 0 else 'y'))
        g.box((x0+.004, min(y, y-d*.32), .42), (x1-.004, max(y, y-d*.32), T+.004), st, bevel=.022, skip='z'+('Y' if d < 0 else 'y')); col.ramp(x0, x1, y+.80, y-.12, G0, T) if d > 0 else col.ramp(x0, x1, y-.80, y+.12, G0, T)
    flight(-24, 24, HALL_Y0, -1); flight(-6, 6, HALL_Y1, 1); flight(-19.0, -15.2, HALL_Y1, 1)
    # 台阶两头的石墩子
    for x, y in ((-24.4, HALL_Y0-.32), (24.4, HALL_Y0-.32), (-6.35, HALL_Y1+.32), (6.35, HALL_Y1+.32)):
        g.box((x-.36, y-.42, 0), (x+.36, y+.42, .86), L.stone, bevel=.03, skip='z'); g.box((x-.42, y-.48, .86), (x+.42, y+.48, .97), tr, bevel=.03); g.lathe([(.17, .97), (.2, 1.02), (.12, 1.1), (.14, 1.18), (.30, 1.34), (.33, 1.5), (.35, 1.54), (.31, 1.56), (.28, 1.5)], (x, y, 0), 12, tr); g.lathe([(.29, 1.50), (0, 1.50)], (x, y, 0), 12, L.c('soil')); bush(g, L, rng, x, y, 1.46, .32, .85, 9); col.box((x-.42, y-.48, 0), (x+.42, y+.48, 2))
    balustrade(g, col, L, (-HALL_X+.2, HALL_Y0+.25), (-24.6, HALL_Y0+.25)); balustrade(g, col, L, (24.6, HALL_Y0+.25), (HALL_X-.2, HALL_Y0+.25))
    for s in (-1, 1): balustrade(g, col, L, (s*(HALL_X-.2), HALL_Y0+.25), (s*(HALL_X-.2), HALL_Y1-.25))
    balustrade(g, col, L, (6.7, HALL_Y1-.25), (HALL_X-.2, HALL_Y1-.25)); balustrade(g, col, L, (-14.9, HALL_Y1-.25), (-6.7, HALL_Y1-.25)); balustrade(g, col, L, (-HALL_X+.2, HALL_Y1-.25), (-19.3, HALL_Y1-.25))
    # 南墙根的长花坛
    from gate import planter
    for x0, x1 in ((-29.9+3.0, -23.1), (-22.1, -19.9), (-11.2, -8.9), (-7.9, -6.1), (6.1, 7.9), (8.9, 11.2), (19.9, 22.1), (23.1, 26.9-1.0)): planter(g, col, L, rng, x0, x1, -6.6, -5.45, .46, T-.02, None, True, .16)
    col.prism([(-HALL_X, HALL_Y0), (HALL_X, HALL_Y0), (HALL_X, HALL_Y1), (-HALL_X, HALL_Y1)], 0, T)
    # 校徽地砖
    w = Geo(); w.lathe([(1.5, 0), (1.5, .008), (0, .008)], (0, 0, 0), 32, L.t('blocks', 2.4)); g.add(w, shift(0, -15.3, G0)); w = Geo(up=1); w.poly(circle(0, 0, 1.28, 36), 0, L.p('emblem'), pic=(-1.3, -1.3, 1.3, 1.3)); m = np.eye(4); m[:3, 3] = (0, -15.3, G0+.012); g.add(w, m)


def fountain(g, col, L, rng, lay):
    c = (FX, FY, 0); tr = L.t('plain', 3); g.lathe([(4.36, 0), (4.36, .14), (4.22, .18)], c, 40, L.t('plinth', 3)); g.lathe([(4.20, .16), (4.20, .44)], c, 40, L.t('quatre', 3.3)); g.lathe([(4.20, .43), (4.34, .47), (4.34, .56), (4.28, .60), (3.82, .60), (3.76, .56), (3.76, .1)], c, 40, tr); g.lathe([(3.78, .47), (0, .47)], c, 40, L.water)
    g.lathe([(1.25, .1), (1.25, .56), (1.12, .64), (.72, .70), (.46, .86), (.36, 1.02), (.42, 1.10), (.50, 1.14), (1.36, 1.38), (1.60, 1.50), (1.64, 1.56), (1.58, 1.60), (1.50, 1.56), (1.3, 1.5)], c, 28, tr); g.lathe([(1.52, 1.55), (0, 1.55)], c, 28, L.water)
    g.lathe([(.34, 1.5), (.24, 1.62), (.20, 1.84), (.26, 1.92), (.70, 2.10), (.80, 2.18), (.82, 2.23), (.77, 2.26), (.72, 2.22), (.6, 2.18)], c, 20, tr); g.lathe([(.74, 2.22), (0, 2.22)], c, 20, L.water); g.lathe([(.16, 2.2), (.12, 2.36), (.20, 2.46), (.10, 2.56), (.06, 2.7)], c, 10, L.c('gold_d'))
    for k in range(5): a = k*TAU/5; o = np.array([FX, FY, 2.72]); d = np.array([math.cos(a), math.sin(a), 0]); q = np.array([-d[1], d[0], 0]); t = o+d*.30+[0, 0, .16]; m = o+d*.17+[0, 0, .02]; g.tris([[o, m-q*.11, t], [o, t, m+q*.11], [o, t, m-q*.11], [o, m+q*.11, t]], L.c('gold'))
    g.ball((FX, FY, 2.80), .075, L.c('gold'), 8, 5)
    for prof, n in (([(1.86, .47), (1.82, .9), (1.75, 1.3), (1.66, 1.555)], 36), ([(.99, 1.56), (.96, 1.85), (.89, 2.12), (.82, 2.232)], 22)): g.lathe(prof, c, n, L.glass)
    for k in range(8): a = k*TAU/8+TAU/16; t = np.linspace(0, 1, 9); r = 3.35-1.25*t; z = .50+4*1.0*t*(1-t)*1.0; g.tube(np.stack([FX+r*np.cos(a), FY+r*np.sin(a), z], 1), np.linspace(.022, .034, 9), 5, L.glass, caps=False); g.lathe([(.05, .44), (.035, .53), (0, .53)], (FX+3.38*math.cos(a), FY+3.38*math.sin(a), 0), 6, L.c('gold_d'))
    ring = [(FX+4.36*math.cos(t), FY+4.36*math.sin(t)) for t in np.linspace(0, TAU, 21)[:-1]]; col.prism(ring, 0, 1.2)
    # 四段弧形石凳，背后各一丛花
    for k in range(4):
        a = math.pi/4+k*math.pi/2; th = np.linspace(a-.27, a+.27, 9); r = 10.55; P = np.stack([FX+r*np.cos(th), FY+r*np.sin(th)], 1); bench_seat(g, L, P, .48, .45+G0, 4)
        for t in (a-.21, a, a+.21): x, y = FX+r*math.cos(t), FY+r*math.sin(t); g.push(rotz(t, (x, y, 0))); g.box((-.2, -.13, G0-.02), (.2, .13, G0+.40), tr, bevel=.03, skip='zZ'); g.pop()
        o = [(FX+q*math.cos(t), FY+q*math.sin(t)) for q, tt in ((10.86, np.linspace(a-.30, a+.30, 7)), (10.26, np.linspace(a+.30, a-.30, 7))) for t in tt]; col.prism(o, 0, G0+.45)
        x, y = FX+r*math.cos(a), FY+r*math.sin(a); yaw = math.degrees(math.atan2(-math.cos(a), -math.sin(a))); lay.spot(f'fountain_seat_{k+1}', 'sit', '喷泉长椅', (x, y, G0+.45), yaw)
        for t in (a-.2, a+.2): lay.stand((FX+r*math.cos(t), FY+r*math.sin(t), G0+.45), yaw, 'sit', 'student')
    for k in range(4): flower_arc(g, L, rng, (FX, FY), 12.95, 14.75, math.pi/4+k*math.pi/2, .30)
    lay.spot('fountain', 'look', '樱花喷泉', (0, FY-5.4), 0); lay.sound('river', (FX, FY, .6), 14)


def bulletin(g, col, L, x, y, yaw, art, lay, id, name):
    """带小瓦顶的公告栏。"""
    m = rotz(math.pi-math.radians(yaw), (x, y, 0)); g.push(m); w, wd = L.c('oak'), L.c('oak_d'); hw = 1.95
    g.box((-hw-.22, -.28, 0), (hw+.22, .28, G0+.12), L.t('blocks', 3), bevel=.03, skip='z')
    for s in (-1, 1): g.box((s*hw-.08, -.08, G0+.1), (s*hw+.08, .08, 2.89), wd, bevel=.015, skip='z')
    f = Geo(up=1); f.box((-hw+.08, .78, -.06), (hw-.08, 2.3, .06), w, bevel=.02, skip=''); picture(f, L.p(art), 0, 1.54, .066, 3.42, 1.32, wd, .05, .03); f.box((-hw+.2, 2.34, .02), (hw-.2, 2.39, .16), L.c('iron_l')); f.box((-hw+.3, 2.325, .05), (hw-.3, 2.34, .13), L.lamp, skip='z'); g.add(f, wall((0, 0, G0), (0, -1)))
    f = Geo(up=1); picture(f, L.p('emblem_s'), 0, 1.54, .066, .9, .9); g.add(f, wall((0, 0, G0), (0, 1)))
    for s in (-1, 1): q = [(-hw-.45, s*.52, 2.56), (hw+.45, s*.52, 2.56), (hw+.45, 0, 2.95), (-hw-.45, 0, 2.95)]; g.quads([q if s < 0 else q[::-1]], L.slate); q = [(-hw-.45, s*.52, 2.50), (hw+.45, s*.52, 2.50), (hw+.45, 0, 2.88), (-hw-.45, 0, 2.88)]; g.quads([q[::-1] if s < 0 else q], wd); g.bar((-hw-.45, s*.52, 2.53), (hw+.45, s*.52, 2.53), .07, wd, caps=True)
    for s in (-1, 1): [g.tris([[(s*(hw+.43)-s*k*.03, -.5, 2.52), (s*(hw+.43)-s*k*.03, .5, 2.52), (s*(hw+.43)-s*k*.03, 0, 2.92)][::s*(1-2*k)]], wd) for k in (0, 1)]
    g.tube([(-hw-.5, 0, 2.95), (hw+.5, 0, 2.95)], .055, 6, L.c('roofnavy')); g.pop(); a = math.pi-math.radians(yaw); c, s = math.cos(a), math.sin(a); f = lambda u, v: (x+u*c-v*s, y+u*s+v*c); col.prism([f(-hw-.25, -.3), f(hw+.25, -.3), f(hw+.25, .3), f(-hw-.25, .3)], 0, 3); r = math.radians(yaw); fx, fy = math.sin(r), math.cos(r)
    lay.spot(id, 'board', name, (x+fx*1.25, y+fy*1.25), yaw+180); lay.lamp((x+fx*.25, y+fy*.25, 2.4), '#FFF0D0', 4, 'indoor')
    for k in (-1.0, .9): lay.stand((x+fx*1.5+fy*k, y+fy*1.5-fx*k), yaw+180, 'stand', 'student')


def flags(g, col, L, A, lay):
    x0, y = -24.5, -21.8; tr = L.t('plain', 3); g.box((x0-3.4, y-.85, 0), (x0+3.4, y+.85, .34), L.t('blocks', 3), bevel=.04, skip='z'); g.box((x0-3.0, y-.6, .34), (x0+3.0, y+.6, .48), tr, bevel=.03, skip='z'); col.box((x0-3.4, y-.85, 0), (x0+3.4, y+.85, 1.4))
    for i, dx in enumerate((-2.3, 0, 2.3)):
        x = x0+dx; hh = 10.4 if i == 1 else 9.6; g.lathe([(.16, .48), (.16, .60), (.09, .68), (.06, .72), (.055, 4), (.036, hh), (.0, hh)], (x, y, 0), 8, L.c('alu')); g.ball((x, y, hh+.09), .10, L.c('gold'), 8, 6); g.tube([(x+.085, y, .95), (x+.075, y, hh-.1)], .008, 3, L.c('cream')); g.cbox((x+.08, y, 1.1), (.05, .03, .2), L.c('steel'))
        w = Geo(); W, H = 2.25, 1.5; p = L.p(f'flag{i}')
        fn = lambda P, U, V, k=i: P+np.stack([-.05*U, (.16*np.sin(U*6.2+k*1.3)+.05*np.sin(U*11+V*2))*U**.7, -.10*U*U-.03*np.sin(U*6)*U], 2)
        gg = lambda U, V: U*.85
        w.grid((0, 0, 0), (W, 0, 0), (W, 0, H), (0, 0, H), 14, 4, p, fn=fn, g=gg); r = Pic(p.mat, (p.rect[2], p.rect[1], p.rect[0], p.rect[3])); w.grid((W, .008, 0), (0, .008, 0), (0, .008, H), (W, .008, H), 14, 4, r if i else r, fn=lambda P, U, V: fn(P, 1-U, V), g=lambda U, V: gg(1-U, V)); n = f'A_Flag_{i+1}'; A[n] = (w, np.array([x+.07, y, hh-.25-H])); lay.mover(n, 'turn', (0, 1, 0), 12, 3.4+.5*i, 'loop')
    lay.spot('flags', 'look', '旗杆', (x0, y-1.9), 0)


def signpost(g, col, L, x, y, lay):
    g.lathe([(.22, 0), (.22, .16), (.14, .24), (.075, .30), (.065, 3.0), (.09, 3.04), (.09, 3.12), (.0, 3.22)], (x, y, 0), 8, L.c('iron_l')); g.ball((x, y, 3.24), .09, L.c('gold'), 8, 5)
    for i, (z, yaw) in enumerate(((2.72, 315), (2.46, 0), (2.20, 90), (1.94, 8))):
        a = math.radians(90-yaw); d = np.array([math.cos(a), math.sin(a)]); n = np.array([d[1], -d[0]]); L_ = 1.02
        for s in (-1, 1):
            w = Geo(up=1); o = [(0, -.11), (L_, -.11), (L_+.15, 0), (L_, .11), (0, .11)]; o = o if s > 0 else [(-p[0], p[1]) for p in o[::-1]]; w.slab(o, 0, .022, L.c(('oak', 'navy', 'green', 'pink_d')[i])); cx = L_*.53*s; w.quad((cx-.40, -.085, .024), (cx+.40, -.085, .024), (cx+.40, .085, .024), (cx-.40, .085, .024), L.p(f'dir{i}')); g.add(w, wall((x+d[0]*.05, y+d[1]*.05, z), tuple(n*s)))
    col.prism(circle(x, y, .22, 8), 0, 3); lay.spot('signpost', 'look', '路牌', (x-.9, y-.6), 60)


def stall(g, col, L, rng, x, y, k, lay):
    """社团招新的帐篷摊位，正面朝南。"""
    s = 1.35; cl = ('pink', 'green', 'sky_d', 'yellow')[k % 4]; wh = L.c('white')
    for sx in (-1, 1):
        for sy in (-1, 1): g.box((x+sx*s-.025, y+sy*s-.025, G0), (x+sx*s+.025, y+sy*s+.025, 2.322), L.c('alu'), skip='zZ'); g.cbox((x+sx*s, y+sy*s, G0+.02), (.16, .16, .04), L.c('steel'), bevel=.01)
    e = s+.08; C = [(x-e, y-e), (x+e, y-e), (x+e, y+e), (x-e, y+e)]; ap = (x, y, 3.08); n = 5
    for i in range(4):
        a, b = np.array(C[i]), np.array(C[(i+1) % 4]); out = np.array([b[1]-a[1], -(b[0]-a[0])]); out = out/np.linalg.norm(out)
        for j in range(n):                                   # 帐顶略往下垂，条纹相间
            u0, u1 = j/n, (j+1)/n; p = a+(b-a)*u0; q = a+(b-a)*u1; z = 2.30; mid = lambda r, t: (r[0]*(1-t)+x*t, r[1]*(1-t)+y*t, z+(ap[2]-z)*t-.10*math.sin(math.pi*t)); sf = wh if j % 2 else L.c(cl); g.quads([[(*p, z), (*q, z), mid(q, .5), mid(p, .5)]], sf); g.tris([[mid(p, .5), mid(q, .5), ap]], sf); lo = lambda v: (v[0], v[1], v[2]-.012); g.quads([[lo((*q, z)), lo((*p, z)), lo(mid(p, .5)), lo(mid(q, .5))]], L.c('cream')); g.tris([[lo(mid(q, .5)), lo(mid(p, .5)), lo(ap)]], L.c('cream'))
        w = Geo(up=1); w.box((-e, -.27, 0), (e, 0.02, .02), wh, skip='', bevel=.004)
        if i in (0, 1, 3): picture(w, L.p(f'stall{k % 4}'), 0, -.125, .024, 1.36, .25)
        g.add(w, wall(((a[0]+b[0])/2, (a[1]+b[1])/2, 2.30), out))
    g.ball((x, y, 3.10), .05, L.c('gold'), 6, 4)
    ty = y-.72; [g.box((x+q*.98-.02, ty+r*.29-.02, G0), (x+q*.98+.02, ty+r*.29+.02, G0+.70), L.c('steel'), skip='zZ') for q in (-1, 1) for r in (-1, 1)]; g.box((x-1.05, ty-.36, G0+.70), (x+1.05, ty+.36, G0+.74), wh, bevel=.008); w = Geo(up=1)
    for q, nn, hw in (((x, ty-.36), (0, -1), 1.06), ((x-1.05, ty), (-1, 0), .37), ((x+1.05, ty), (1, 0), .37)): w = Geo(up=1); fc = lambda P, U, V: P+np.stack([U*0, U*0, .025*np.sin(U*34)*(1-V)+.012], 2); w.grid((-hw, .06, .0), (hw, .06, .0), (hw, .735, .005), (-hw, .735, .005), 10 if hw > 1 else 4, 1, L.c(cl), fn=fc); w.grid((hw, .06, -.004), (-hw, .06, -.004), (-hw, .735, .001), (hw, .735, .001), 10 if hw > 1 else 4, 1, L.c('cream'), fn=lambda P, U, V: fc(P, 1-U, V)); g.add(w, wall((*q, G0), nn))
    p = (0, 1, 2, 4)[k % 4]; w = Geo(up=1); w.box((-.26, 0, -.02), (.26, .72, 0), wh); picture(w, L.p(f'poster{p}'), 0, .37, .004, .46, .65); m = wall((x-.62, ty-.05, G0+.74), (0, -1)); r = np.eye(4); r[1:3, 1:3] = [[math.cos(.22), math.sin(.22)], [-math.sin(.22), math.cos(.22)]]; g.add(w, m @ r)
    for i in range(3): g.box((x+.12+i*.03, ty-.15+i*.02, G0+.74+i*.035), (x+.36+i*.03, ty+.17+i*.02, G0+.775+i*.035), L.c(('red', 'sky', 'cream')[(i+k) % 3]), bevel=.005)
    if k % 4 == 0: guitar(g, L, x+.78, ty+.1, G0+.74)
    elif k % 4 == 1: g.box((x+.52, ty-.02, G0+.74), (x+.94, ty+.26, G0+.76), L.c('alu')); w = Geo(up=1); w.box((-.21, 0, 0), (.21, .28, .015), L.c('alu_d')); w.box((-.19, .02, .015), (.19, .26, .018), L.c('dark')); w.box((-.15, .19, .018), (.02, .205, .02), L.c('lime')); w.box((-.15, .14, .018), (.09, .155, .02), L.c('green')); g.add(w, wall((x+.73, ty+.24, G0+.76), (0, -1)))
    elif k % 4 == 2: telescope(g, L, x+.80, ty+.02, G0+.74, .55)
    else: g.lathe([(.10, 0), (.13, .17), (.14, .19), (.11, .18)], (x+.72, ty, G0+.74), 10, L.c('terra')); bush(g, L, rng, x+.72, ty, G0+.90, .20, 1.1, 8, ('flora', 'leaf0'))
    for sx in (-.5, .5): chair(g, L, x+sx, y+.35, 180)
    w = Geo(up=1); w.grid((-s, .3, 0), (s, .3, 0), (s, 2.05, 0), (-s, 2.05, 0), 9, 2, L.c('cream'), fn=lambda P, U, V: P+np.stack([U*0, U*0, .03*np.sin(U*24)], 2), g=lambda U, V: (1-V)*.25); b = Geo(up=1); b.grid((s, .3, -.01), (-s, .3, -.01), (-s, 2.05, -.01), (s, 2.05, -.01), 9, 2, L.c(cl), fn=lambda P, U, V: P+np.stack([U*0, U*0, .03*np.sin((1-U)*24)], 2), g=lambda U, V: (1-V)*.25); m = wall((x, y+s, G0), (0, -1)); g.add(w, m); g.add(b, m)
    col.box((x-1.1, ty-.4, 0), (x+1.1, ty+.4, 1.2)); [col.box((x+sx*s-.06, y+sy*s-.06, 0), (x+sx*s+.06, y+sy*s+.06, 2.6)) for sx in (-1, 1) for sy in (-1, 1)]; col.box((x-s, y+s-.05, 0), (x+s, y+s+.05, 2.2))
    nm = ('轻音部', '电脑部', '天文部', '园艺部')[k % 4]; lay.spot(f'stall_{("music", "computer", "astro", "garden")[k % 4]}', 'stall', nm+'招新摊位', (x, ty-1.15), 0); lay.stand((x-.35, ty+.72), 180, 'work', 'student'); lay.stand((x+.5, ty-1.05), 10, 'chat', 'student')


def guitar(g, L, x, y, z):
    s = L.c('wood'); w = Geo(up=1); o = [(.17*math.cos(t)*(1-.18*math.cos(2*t+math.pi)), .0+.24*math.sin(t)) for t in np.linspace(0, TAU, 17)[:-1]]; w.slab(o, 0, .07, s, side=L.c('bark_d'), back=True); w.poly(circle(0, .06, .05, 10), .073, L.c('dim')); w.box((-.022, .2, .05), (.022, .74, .085), L.c('bark_d')); w.box((-.04, .74, .045), (.04, .86, .075), L.c('bark_d')); m = wall((x, y, z+.24), (0, -1)); r = np.eye(4); r[:2, :2] = [[math.cos(.25), -math.sin(.25)], [math.sin(.25), math.cos(.25)]]; g.add(w, m @ r)


def telescope(g, L, x, y, z, s=1.0, el=.7, az=.6):
    for k in range(3): a = k*TAU/3+.3; g.bar((x, y, z+.75*s), (x+.34*s*math.cos(a), y+.34*s*math.sin(a), z), .035*s, L.c('bark_d'))
    d = np.array([math.cos(el)*math.cos(az), math.cos(el)*math.sin(az), math.sin(el)]); c = np.array([x, y, z+.86*s]); g.tube([c-d*.42*s, c+d*.40*s], .075*s, 10, L.c('white')); g.tube([c+d*.38*s, c+d*.56*s], .092*s, 10, L.c('navy')); g.tube([c-d*.55*s, c-d*.42*s], .035*s, 8, L.c('dark')); g.cbox(c-[0, 0, .08*s], (.07*s, .07*s, .12*s), L.c('steel_d'))


def chair(g, L, x, y, yaw, z=G0, s='steel', seat='wood'):
    """教室里那种钢管木椅。"""
    a = -math.radians(yaw)+math.pi; g.push(rotz(a, (x, y, z))); t, w = L.c(s), L.c(seat)
    for sx in (-.17, .17): g.tube([(sx, -.18, 0), (sx, -.17, .42), (sx, .17, .42), (sx, .19, 0)], .013, 5, t); g.tube([(sx, .16, .42), (sx, .21, .80)], .013, 5, t)
    g.box((-.19, -.2, .425), (.19, .19, .447), w, bevel=.006); g.box((-.19, .18, .62), (.19, .205, .80), w, bevel=.006); g.pop()


def desk(g, L, x, y, yaw, z=G0, up=1):
    a = -math.radians(yaw)+math.pi; g.push(rotz(a, (x, y, z)) @ (np.eye(4) if up > 0 else shift(0, 0, .72) @ np.diag([1, -1, -1, 1.0])))
    for sx in (-.27, .27): g.tube([(sx, -.17, 0), (sx, -.17, .68)], .014, 5, L.c('steel')); g.tube([(sx, .17, 0), (sx, .17, .68)], .014, 5, L.c('steel')); g.bar((sx, -.17, .06), (sx, .17, .06), .022, L.c('steel'))
    g.box((-.32, -.22, .69), (.32, .22, .72), L.c('wood'), bevel=.008); g.box((-.27, -.19, .54), (.27, .18, .68), L.c('alu_d'), skip='Zy'); g.pop()


def courtyard(g, col, L, rng, lay):
    """中庭：大樱花、环形长椅、落花、灯、水池。"""
    cx, cy = SAK; tr = L.t('plain', 3); c = (cx, cy, 0)
    g.lathe([(2.62, 0), (2.62, .60), (2.68, .63), (2.68, .72), (2.62, .76), (2.36, .76), (2.32, .72), (2.32, .5)], c, 44, tr); g.lathe([(2.34, .60), (1.4, .74), (0, .86)], c, 26, L.grass)
    for r in (2.80, 2.955, 3.11, 3.265): g.lathe([(r+.068, .50), (r+.068, .545), (r+.056, .557), (r-.056, .557), (r-.068, .545), (r-.068, .50)], c, 44, L.c('wood'))
    for k in range(12): a = k*TAU/12+.13; g.push(rotz(a, c)); g.box((2.64, -.09, G0-.02), (3.26, .09, .50), tr, bevel=.025, skip='zx'); g.pop()
    g.push(shift(cx, cy, .72)); cherry(g, L, rng); g.pop(); tufts(g, L, rng, [(cx+q*math.cos(a), cy+q*math.sin(a)) for q, a in zip(rng.uniform(1.0, 2.1, 26), rng.uniform(0, TAU, 26))], 'flora', .34, .3, .66)
    P = scatter(rng, 46, lambda: (lambda q, a: (cx+q*math.cos(a), cy+q*math.sin(a)))(3.6+6.0*rng.random()**1.4, rng.uniform(0, TAU)), 1.25); petals(g, L, rng, P, G0)
    col.prism(circle(cx, cy, 2.66, 20), 0, 3.0); col.prism(circle(cx, cy, 3.34, 24), 0, .557)
    for k in range(8):
        a = k*TAU/8+TAU/16; x, y = cx+3.02*math.cos(a), cy+3.02*math.sin(a); yaw = 90-math.degrees(a)
        if k in (1, 4, 6): lay.spot(f'sakura_seat_{k}', 'sit', '大樱花下', (x, y, .557), yaw)
        elif k != 3: lay.stand((x, y, .557), yaw, 'sit', 'student')
    lay.spot('sakura', 'photo', '中庭大樱花', (cx-1.2, cy-7.2), 10); lay.stand((cx+4.6, cy-3.4), 300, 'chat', 'student'); lay.stand((cx+3.9, cy-2.7), 135, 'chat', 'student'); lay.stand((cx-5.6, cy+3.0), 120, 'phone', 'student'); lay.sound('park', (cx, cy, 3), 28)
    for x, y in ((-9.0, 18.4), (9.0, 18.4), (-9.0, 34.8), (9.0, 34.8)): lay.prop('lamp_retro', x, y)
    for x, y, a in ((9.2, 22.4, 270), (9.2, 31.4, 270), (-9.2, 22.0, 90), (-9.2, 31.8, 90)): lay.prop('bench_wood', x, y, a)
    lay.spot('court_bench_e', 'sit', '中庭长椅', (9.2, 22.4, G0+.45), 270); lay.spot('wifi_court', 'wifi', '中庭信标', (5.6, 17.0), 0); lay.prop('wifi_beacon', 5.6, 17.0, 0)
    pond(g, col, L, rng, lay)


def rock(g, L, rng, x, y, z, r, s='stone_d'):
    n = 7; S = []; a0 = rng.uniform(0, 6)
    for h, q in ((-.35, .82), (.12, 1.0), (.52, .74), (.70, .34)): S.append([(x+r*q*math.cos(a0+k*TAU/n)*rng.uniform(.88, 1.12), y+r*q*math.sin(a0+k*TAU/n)*rng.uniform(.75, 1.0), z+r*h*rng.uniform(.92, 1.08)) for k in range(n)])
    loft(g, S, L.c(s), cap_top=L.c(s))


def pond(g, col, L, rng, lay):
    P = np.array(POND); w = L.c('oak'); n = len(P); g.poly(POND, .02, L.water); zz = lambda z: np.concatenate([P, np.full((n, 1), z)], 1); g.sweep(zz(-.02), (0, 0, 1), [(-.02, -.0), (-.02, .04), (.05, G0+.09), (.14, G0+.10), (.34, G0+.07), (.40, G0+.0)], L.t('plain', 3), closed=True, flip=True)
    out = P-P.mean(0); out /= np.linalg.norm(out, axis=1, keepdims=True); deck = (12.9, 25.3, 17.6, 28.7)
    for i in range(0, n):
        q = P[i]+out[i]*.12
        if deck[1]-.5 < q[1] < deck[3]+.5 and q[0] < 17: continue
        if rng.random() < .82: rock(g, L, rng, *q, .10, rng.uniform(.22, .52), ('stone_d', 'stone', 'gravel')[i % 3])
    # 伸进水里的木平台
    x0, y0, x1, y1 = deck; z = G0+.12; m = 24
    for i in range(m): a = x0+(x1-x0)*i/m; g.box((a+.008, y0, z-.05), (a+(x1-x0)/m-.008, y1, z), w if i % 3 else L.c('wood'), bevel=.008, skip='z')
    for y in (y0+.12, y1-.12): g.bar((x0+.1, y, z-.10), (x1, y, z-.10), .1, L.c('oak_d'), caps=True)
    for x in (15.2, x1-.12):
        for y in (y0+.12, y1-.12): g.cyl((x, y, -.4), .08, z+.36, 7, L.c('oak_d'))
    rl = [(14.4, y0+.08, z), (x1-.08, y0+.08, z), (x1-.08, y1-.08, z), (14.4, y1-.08, z)]; railing(g, L, rl, 1.0, 1.6, 'oak', .30, .02, .07); col.box((x0, y0, 0), (x1, y1, z)); [col.wall(a, b, z+1.3, t=.14) for a, b in zip(rl, rl[1:])]
    # 水池四周的碰撞墙：从平台一侧绕到另一侧
    R = [tuple(P[i]+out[i]*.35) for i in range(n)]; keep = [i for i in range(n) if not (P[i][0] < 17 and deck[1]-.3 < P[i][1] < deck[3]+.3)]; k0 = next(i for i in keep if (i-1) % n not in keep); seq = [R[(k0+j) % n] for j in range(len(keep))]; seq = [(14.4, y0-.02)]+seq if abs(seq[0][1]-y0) < abs(seq[0][1]-y1) else [(14.4, y1+.02)]+seq; seq += [(14.4, y1+.02) if seq[0][1] < 27 else (14.4, y0-.02)]
    for a, b in zip(seq[::1], seq[1:]): col.wall(a, b, 1.5, t=.2)
    ok = lambda x, y: inside([(x, y)], [tuple(p) for p in P.mean(0)+(P-P.mean(0))*.84])[0] and not (x < x1+.6 and y0-.5 < y < y1+.5)
    S = scatter(rng, 24, lambda: (lambda x, y: (x, y) if ok(x, y) else None)(rng.uniform(14, 27), rng.uniform(21, 33)), .75)
    for i, (x, y) in enumerate(S): lily(g, L, rng, x, y, .035, rng.uniform(.22, .40), i % 5 == 0)
    for i in range(6):
        x, y = S[i*3]+rng.uniform(-.5, .5, 2)
        if not ok(x, y): continue
        a = rng.uniform(0, TAU); d = np.array([math.cos(a), math.sin(a), 0]); q = np.array([-d[1], d[0], 0]); o = np.array([x, y, .028]); c = L.c(('orange', 'white', 'red')[i % 3]); g.tris([[o+d*.22, o+q*.06, o-q*.06], [o+q*.06, o-d*.16, o-q*.06], [o-d*.13, o-d*.27+q*.07, o-d*.27-q*.07]], c)
    B = [(27.0, 23.0), (26.6, 31.4), (21.6, 33.4), (17.0, 32.6), (15.4, 21.6), (22.0, 20.9)]
    for x, y in B: bush(g, L, rng, x+rng.uniform(-.2, .2), y, G0, rng.uniform(.55, .8), .8, 13); 
    tufts(g, L, rng, [(P[i][0]+out[i][0]*rng.uniform(.5, .9), P[i][1]+out[i][1]*rng.uniform(.5, .9)) for i in range(0, n) if not (P[i][0] < 17 and 24.6 < P[i][1] < 29.4)], 'flora', .5, .4, G0+.03)
    lay.spot('pond', 'look', '睡莲池', (16.9, 27.0, z), 90); lay.stand((16.6, 26.0, z), 80, 'lean', 'student'); lay.sound('river', (20, 27, 0), 10)


def walkway(g, col, L, lay):
    """连廊：正楼北门到教学楼玄关，白钢柱、木吊顶、灰蓝金属顶。"""
    w = L.c('white'); hw = 1.75; zb, zt = 2.96, 3.26; path = [(-17.1, 12.35), (-17.1, 38.4), (-7.9, 38.4)]; p = np.array(path); pts = np.concatenate([p, np.zeros((3, 1))], 1)
    q = lambda z: pts+[0, 0, z]; g.sweep(q(zb), (0, 0, 1), [(-hw, 0), (hw, 0)], L.b('plank', 6)); g.sweep(q(zb), (0, 0, 1), [(hw, 0), (hw+.05, .02), (hw+.05, .20), (hw, .24)], w, caps=True); g.sweep(q(zb), (0, 0, 1), [(-hw, .24), (-hw-.05, .20), (-hw-.05, .02), (-hw, 0)], w, caps=True)
    g.sweep(q(zb+.24), (0, 0, 1), [(hw, 0), (.05, .14), (-.05, .14), (-hw, 0)], L.c('steel'), caps=False)
    for a, b, n in ((path[0], path[1], 7), (path[1], path[2], 2)):
        a, b = np.array(a), np.array(b); d = (b-a)/np.linalg.norm(b-a); r = np.array([d[1], -d[0]]); l = np.linalg.norm(b-a); lo = .9 if n == 7 else 3.4; hi = l-(2.6 if n == 7 else .9)
        for t in np.linspace(lo, hi, n+1 if n == 7 else n+1):
            for s in (-1, 1):
                x, y = a+d*t+r*s*(hw-.22); z0 = T if y < 14.05 and x < -10 else G0; g.lathe([(.14, z0), (.14, z0+.05), (.075, z0+.09), (.065, z0+.2), (.065, zb-.2), (.09, zb-.02)], (x, y, 0), 8, w); col.prism(circle(x, y, .13, 6), 0, 3)
            u, v = a+d*t-r*(hw-.05), a+d*t+r*(hw-.05); g.bar((*u, zb-.05), (*v, zb-.05), .09, w, h=.12, caps=True)
        for t in np.arange(lo+1.6, hi, 3.35): x, y = a+d*t; g.push(rotz(math.atan2(d[1], d[0]), (x, y, 0))); g.box((-.6, -.07, zb-.035), (.6, .07, zb-.002), L.lamp, bevel=.01, skip='Z'); g.pop(); lay.lamp((x, y, zb-.1), '#FFF1D6', 6, 'indoor')
    g.box((-17.1-hw-.06, 12.30, zb-.01), (-17.1+hw+.06, 12.37, zb+.39), w, bevel=.01); g.box((-7.94, 38.4-hw-.06, zb-.01), (-7.87, 38.4+hw+.06, zb+.39), w, bevel=.01)
    f = Geo(up=1); picture(f, L.p('dir0'), 0, .0, .03, 1.1, .30, L.c('oak_d'), .03, .02); f.box((-.55, -.15, 0), (.55, .15, .03), L.c('oak_d')); g.add(f, wall((-17.1, 36.45, zb-.30), (0, 1))); [g.bar((-17.1+s*.45, 36.43, zb-.15), (-17.1+s*.45, 36.43, zb), .02, L.c('steel')) for s in (-1, 1)]
    for y in (21.30, 30.97): lay.prop('bench_wood', -15.65, y, 270)          # 正好在两根柱子当中


def rest_corner(g, col, L, rng, lay):
    """自动售货机角：木格墙、斜顶、发光招牌，朝东对着大樱花。"""
    x0, x1, y0, y1 = -26.5, -23.7, 24.4, 32.8; o, d = L.c('oak'), L.c('oak_d'); z = G0+.10; g.box((x0-.1, y0-.1, 0), (x1+.15, y1+.1, z), L.t('blocks', 3), bevel=.03, skip='z'); g.quad((x0, y0, z+.002), (x1, y0, z+.002), (x1, y1, z+.002), (x0, y1, z+.002), L.pave2)
    for y in (y0+.1, (y0+y1)/2, y1-.1):
        for x in (x0+.1, x1-.1): g.box((x-.07, y-.07, z), (x+.07, y+.07, 2.62 if x < -25 else 2.92), d, bevel=.012, skip='zZ')
        g.bar((x0-.3, y, 2.62), (x1+.55, y, 3.02), .1, d, h=.14, caps=True)
    w = Geo(up=1); W = (y1-y0)/2-.17; w.box((-W, .0, 0), (W, 2.42, .05), L.b('plank', 6), skip='zxX'); w.box((-W, .0, .05), (W, .14, .08), d, skip='z'); [picture(w, L.p(f'poster{p}'), x, 1.62, .075, .5, .7, o, .025, .015) for p, x in ((9, 1.72), (8, 2.42), (3, 3.12))]; g.add(w, wall((x0+.02, (y0+y1)/2, z), (1, 0))); w = Geo(up=1); w.box((-W, .0, 0), (W, 2.42, .05), L.b('plank', 6), skip='zxX'); g.add(w, wall((x0+.02, (y0+y1)/2, z), (-1, 0)))
    for y, n in ((y0+.1, -1), (y1-.1, 1)):
        for k in range(7): zz = z+.35+k*.30; g.box((x0+.17, y-.02, zz), (x1-.17, y+.02, zz+.12), o, skip='')
    A = [(x0-.4, y0-.45), (x1+.65, y0-.45), (x1+.65, y1+.45), (x0-.4, y1+.45)]; h = lambda x: 2.74+(x-x0)*.14; g.quads([[(*A[0], h(A[0][0])), (*A[1], h(A[1][0])), (*A[2], h(A[2][0])), (*A[3], h(A[3][0]))]], L.c('roofnavy')); g.quads([[(*A[3], h(A[3][0])-.10), (*A[2], h(A[2][0])-.10), (*A[1], h(A[1][0])-.10), (*A[0], h(A[0][0])-.10)]], L.b('plank_w', 6))
    for i in range(4): a, b = A[i], A[(i+1) % 4]; g.quads([[(*a, h(a[0])-.10), (*b, h(b[0])-.10), (*b, h(b[0])), (*a, h(a[0]))]], d)
    for y in np.arange(y0-.2, y1+.4, .62): g.bar((A[0][0], y, h(A[0][0])+.02), (A[1][0], y, h(A[1][0])+.02), .05, L.c('roofnavy'), h=.05, caps=True)
    w = Geo(up=1); w.box((-1.05, -.24, -.06), (1.05, .24, .05), o, bevel=.02, skip=''); picture(w, L.g('rest'), 0, 0, .055, 1.9, .40, b=.97); g.add(w, wall((x1+.68, (y0+y1)/2, h(x1)+.02), (1, 0)))
    g.box((x1-.32, y0+.5, h(x1)-.17), (x1-.2, y1-.5, h(x1)-.13), L.lamp, skip='Z'); col.box((x0-.1, y0-.1, 0), (x1+.15, y1+.1, z)); col.box((x0-.1, y0, 0), (x0+.12, y1, 3)); [col.box((x0, y-.08, 0), (x1, y+.08, 3)) for y in (y0+.1, y1-.1)]; col.box((x1-.18, (y0+y1)/2-.08, 0), (x1-.02, (y0+y1)/2+.08, 3))
    lay.lamp((x1-.4, y0+2.2, 2.7), '#FFF1D6', 6, 'indoor'); lay.lamp((x1-.4, y1-2.2, 2.7), '#FFF1D6', 6, 'indoor')
    for i, y in enumerate((25.45, 26.75, 28.05)): lay.prop('vending_a' if i % 2 == 0 else 'vending_b', x0+.55, y, 90, z)
    lay.prop('bins', x0+.42, 29.45, 90, z); lay.prop('bench_wood', x0+.52, 31.2, 90, z); lay.spot('vending', 'shop', '自动售货机', (x1-.55, 26.75, z), 270); lay.spot('rest_bench', 'sit', '休息角长椅', (x0+.55, 31.2, z+.45), 90); lay.stand((x1-.5, 25.5, z), 270, 'queue', 'student'); lay.stand((x1+1.3, 25.9), 285, 'queue', 'student'); lay.stand((x1+1.0, 30.6), 200, 'chat', 'student'); lay.stand((x1+1.7, 30.0), 20, 'chat', 'student')


def pump(g, col, L, x, y, lay):
    """打气点：绿色立柱、压力表、绕起来的软管。"""
    g.box((x-.34, y-.26, G0), (x+.34, y+.26, G0+.05), L.c('conc'), bevel=.015, skip='z'); g.box((x-.14, y-.11, G0+.05), (x+.14, y+.11, G0+1.04), L.c('term'), bevel=.03, skip='z'); g.box((x-.16, y-.13, G0+1.04), (x+.16, y+.13, G0+1.11), L.c('green_d'), bevel=.02)
    w = Geo(up=1); w.lathe([(.088, 0), (.088, .03), (.07, .038), (0, .038)], (0, .86, .105), 14, L.c('white'), axis=2); w.box((-.006, .855, .143), (.006, .915, .148), L.c('red'), skip='z'); picture(w, L.p('pump'), 0, .64, .114, .23, .088); g.add(w, wall((x, y, G0), (0, 1)))
    th = np.linspace(-math.pi/2, 1.5*math.pi, 15); g.tube([(x+.13, y, G0+.92), (x+.22, y, G0+.86)]+[(x+.185+.02*math.sin(t*2), y+.13*math.cos(t), G0+.56+.20*math.sin(t)) for t in th]+[(x+.20, y+.10, G0+.40), (x+.17, y+.12, G0+.20)], .014, 5, L.c('rubber')); g.cyl((x+.17, y+.12, G0+.10), .02, .11, 7, L.c('steel')); g.cbox((x+.17, y, G0+.70), (.07, .05, .04), L.c('steel_d'))
    col.prism(circle(x, y, .30, 6), 0, 1.3); lay.stand((x-.1, y+1.1), 180, 'work', 'student')


def bike_shed(g, col, L, rng, lay):
    """自行车棚：弧形半透明顶，靠南墙一字排开。"""
    y0, y1 = -70.4, -67.9; s = L.c('steel'); c = L.c('white')
    for x0, x1 in ((-57.0, -40.2), (-37.8, -21.0)):
        n = 7; xs = np.linspace(x0+.3, x1-.3, n); th = np.linspace(0, 1, 9); cr = [(y0+.05+(y1+.55-y0)*t, 2.18+.42*math.sin(math.pi*(t*.82+.10))+.10*t) for t in th]
        for x in xs: g.box((x-.05, y0+.18, G0), (x+.05, y0+.30, 2.35), s, skip='zZ'); g.cbox((x, y0+.24, G0+.03), (.26, .26, .06), L.c('conc_d'), bevel=.015); g.tube([(x, y, z-.05) for y, z in cr], .035, 5, s); g.bar((x, y0+.24, 1.5), (x, y0+1.15, cr[3][1]-.09), .05, s)
        for t in (0, 4, 8): y, z = cr[t]; g.bar((x0, y, z-.02), (x1, y, z-.02), .05, s, caps=True)
        P = [(x0-.15, y, z+.03) for y, z in cr]; Q = [(x1+.15, y, z+.03) for y, z in cr]; b = L.b('corr', 9); m = 6
        for i in range(m):
            f0, f1 = i/m, (i+1)/m
            for a, d, a1, d1 in zip(P, Q, P[1:], Q[1:]): w = lambda p, q, f: tuple(np.array(p)+(np.array(q)-np.array(p))*f); q = [w(a, d, f0), w(a, d, f1), w(a1, d1, f1), w(a1, d1, f0)]; g.quads([q], b); g.quads([[tuple(np.array(r)-[0, 0, .012]) for r in q[::-1]]], b)
        w = Geo(up=1); w.box((-.85, -.16, 0), (.85, .16, .04), c, bevel=.01, skip='z'); picture(w, L.p('plate_bike'), 0, 0, .044, 1.2, .30); g.add(w, wall(((x0+x1)/2, y1+.57, 2.34), (0, 1))); [col.box((x-.08, y0, 0), (x+.08, y0+.35, 2.6)) for x in xs]; g.box((x0, y1-.02, G0), (x1, y1+.06, G0+.006), L.c('yellow'), skip='z')
        k = int((x1-x0-1.0)/2.62)
        for i in range(k): lay.prop('bike_rack', x0+1.0+2.62*(i+.5)-.1, y0+1.05, 0)
        for i in range(k*4):
            if rng.random() < .70: lay.prop('bike_a' if rng.random() < .55 else 'bike_b', x0+1.0+2.62*k*(i+.5)/(k*4)-.1, y0+1.25, 180+rng.uniform(-5, 5))
        lay.lamp(((x0+x1)/2, -68.8, 2.3), '#E8F2FF', 9, 'indoor'); g.box(((x0+x1)/2-.7, -68.9, 2.545), ((x0+x1)/2+.7, -68.75, 2.612), L.lamp, bevel=.012, skip='')
    for cx in (-48.6, -29.4):                             # 地上刷的自行车标志和待停格线
        z = G0+.006
        for s_ in (-1, 1): g.tris([[(cx+s_*.52+r0*math.cos(a), -65.0+r0*math.sin(a), z), (cx+s_*.52+r1*math.cos(b), -65.0+r1*math.sin(b), z), (cx+s_*.52+r2*math.cos(d), -65.0+r2*math.sin(d), z)] for a0 in np.arange(14)*TAU/14 for a, b, d, r0, r1, r2 in ((a0, a0, a0+TAU/14, .27, .36, .36), (a0, a0+TAU/14, a0+TAU/14, .27, .36, .27))], c)
        for (ax, ay), (bx, by) in (((-.52, 0), (-.24, .44)), ((-.24, .44), (.36, .44)), ((-.24, .44), (.0, 0)), ((0, 0), (.36, .44)), ((-.52, 0), (0, 0)), ((.52, 0), (.30, .62)), ((-.24, .44), (-.32, .60)), ((-.44, .60), (-.20, .60)), ((.14, .64), (.32, .62))): d = np.array([bx-ax, by-ay]); n = np.array([-d[1], d[0]])/np.linalg.norm(d)*.04; g.quads([[(cx+ax-n[0], -65.0+ay-n[1], z+.002), (cx+bx-n[0], -65.0+by-n[1], z+.002), (cx+bx+n[0], -65.0+by+n[1], z+.002), (cx+ax+n[0], -65.0+ay+n[1], z+.002)]], c)
    for x0, x1 in ((-57.0, -52.2), (-47.0, -40.2), (-37.8, -21.0)): g.quads([[(x0, -63.4, G0+.005), (x1, -63.4, G0+.005), (x1, -63.3, G0+.005), (x0, -63.3, G0+.005)]], c)
    pump(g, col, L, -39.0, -69.4, lay)
    lay.spot('bike_shed', 'look', '自行车棚', (-38.8, -65.6), 200); lay.stand((-33.6, -66.4), 180, 'work', 'student'); lay.stand((-46.5, -66.0), 90, 'chat', 'student'); lay.stand((-45.4, -66.0), 270, 'chat', 'student'); lay.prop('road_mirror', -18.0, -57.0, 200); lay.prop('cone', -19.4, -68.6); lay.prop('bins', -59.0, -65.4, 90)


def greenhouse(g, col, L, rng, lay):
    x0, x1, y0, y1 = -60.4, -55.0, 20.4, 29.4; w = L.c('white'); h, r = 2.35, 3.75; xm = (x0+x1)/2; b = .55; G = L.glass; dw = .65
    def fr(a, c, t=.07): g.bar(a, c, t, w, caps=True)
    for a, c in (((x0, y1), (x0, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y0), (xm-dw-.1, y0)), ((xm+dw+.1, y0), (x1, y0))): g.sweep([(*a, 0), (*c, 0)], (0, 0, 1), [(.06, 0), (.06, G0+b)], L.b('brick', 10.5)); g.sweep([(*c, 0), (*a, 0)], (0, 0, 1), [(.06, 0), (.06, G0+b)], L.b('brick', 10.5)); g.sweep([(*a, 0), (*c, 0)], (0, 0, 1), [(.10, G0+b), (.10, G0+b+.06), (-.10, G0+b+.06), (-.10, G0+b)], L.t('plain', 3))
    z0, z1, zr = G0+b+.06, G0+h, G0+r; ys = np.linspace(y0, y1, 8)
    for y in ys:
        for x in (x0, x1): fr((x, y, z0), (x, y, z1)); fr((x, y, z1), (xm, y, zr))
    for z in (z1, (z0+z1)/2):
        for x in (x0, x1): fr((x, y0, z), (x, y1, z), .055)
    for x, z in ((xm, zr), ((x0+xm)/2, (z1+zr)/2), ((x1+xm)/2, (z1+zr)/2)): fr((x, y0-.08, z), (x, y1+.08, z), .08 if x == xm else .05)
    for y in (y0, y1):
        fr((x0, y, z1), (x1, y, z1), .06)
        for x in np.linspace(x0, x1, 7)[1:-1]:
            if y == y0 and abs(x-xm) < 1.0: continue
            fr((x, y, z0), (x, y, z1+(zr-z1)*(1-abs(x-xm)/(x1-xm))), .045)
    for s in (-1, 1): fr((xm+s*(dw+.06), y0, G0), (xm+s*(dw+.06), y0, z1), .09)
    d = .012
    for x, s in ((x0, -1), (x1, 1)):
        for a, c in zip(ys, ys[1:]): q = [(x, a, z0), (x, c, z0), (x, c, z1), (x, a, z1)]; g.quads([q[::s]], G); q = [(x, a, z1), (x, c, z1), (xm, c, zr), (xm, a, zr)]; g.quads([q[::s]], G)
    g.tris([[(x1, y1, z1), (x0, y1, z1), (xm, y1, zr)]], G); g.quads([[(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)]], G); g.tris([[(x0, y0, z1), (x1, y0, z1), (xm, y0, zr)]], G)
    for a, c in ((x0, xm-dw-.06), (xm+dw+.06, x1)): g.quads([[(a, y0, z0), (c, y0, z0), (c, y0, z1), (a, y0, z1)]], G)
    # 推到一边的门扇
    dx = xm+dw+.12; [fr((x, y0-.09, G0+.03), (x, y0-.09, z1-.1), .05) for x in (dx, dx+1.2)]; [fr((dx, y0-.09, z), (dx+1.2, y0-.09, z), .05) for z in (G0+.05, G0+1.0, z1-.12)]; g.quads([[(dx, y0-.1, G0+1.0), (dx+1.2, y0-.1, G0+1.0), (dx+1.2, y0-.1, z1-.1), (dx, y0-.1, z1-.1)]], G); g.box((dx, y0-.11, G0+.05), (dx+1.2, y0-.07, G0+1.0), w); g.cbox((dx+.12, y0-.14, G0+1.1), (.03, .05, .22), L.c('steel'), bevel=.008)
    f = Geo(up=1); f.box((-.52, -.2, 0), (.52, .2, .03), L.c('oak'), bevel=.01, skip=''); picture(f, L.p('plate_green'), 0, 0, .034, .92, .36); g.add(f, wall((xm-1.55, y0-.03, G0+1.9), (0, -1)))
    # 里面：两排花台、盆栽、吊兰
    for s in (-1, 1):
        x = xm+s*1.75; g.box((x-.55, y0+.5, G0+.72), (x+.55, y1-.4, G0+.78), L.c('wood'), bevel=.01)
        for y in np.linspace(y0+.7, y1-.6, 4): [g.box((x+q-.03, y-.03, G0), (x+q+.03, y+.03, G0+.72), L.c('oak_d'), skip='zZ') for q in (-.45, .45)]
        for i, y in enumerate(np.linspace(y0+.9, y1-.8, 9)): r_ = rng.uniform(.12, .17); g.lathe([(r_*.75, 0), (r_, .22), (r_*1.1, .22), (r_*1.1, .27), (r_*.85, .26)], (x+rng.uniform(-.2, .2), y, G0+.78), 8, L.c('terra' if i % 3 else 'cream')); bush(g, L, rng, x, y, G0+.98, rng.uniform(.24, .34), 1.0, 7, ('flora', 'leaf0', 'bush'))
        for y in (y0+2, y0+4.6, y0+7.2): xh = xm+s*(x1-xm)/2; zh = (z1+zr)/2; [g.tube([(xh, y, zh), (xh+q, y, zh-.62)], .006, 3, L.c('cream')) for q in (-.13, .13)]; g.lathe([(.08, 0), (.16, .15), (.13, .15), (0, .13)], (xh, y, zh-.76), 8, L.c('white')); bush(g, L, rng, xh, y, zh-.66, .22, .8, 7, ('ivy', 'leaf0')); lay.lamp((xm, y, 2.6), '#E9FFE6', 5, 'indoor') if s > 0 and y > y0+4 and y < y0+5 else None
        col.box((x-.55, y0+.5, 0), (x+.55, y1-.4, 1.1))
    for a, c in (((x0, y0), (x0, y1)), ((x1, y0), (x1, y1)), ((x0, y1), (x1, y1)), ((x0, y0), (xm-dw-.15, y0)), ((xm+dw+.15, y0), (x1, y0))): col.wall(a, c, 3.5, t=.16)
    lay.spot('greenhouse', 'look', '温室', (xm, y0+4.5), 0); lay.stand((xm-.1, y0+6.4), 90, 'work', 'student'); lay.prop('pots', x0-.2+.0, y0-.75, 180); lay.prop('crates', x1-.4, y0-.9, 160)
    # 西边三块菜畦
    for i, y in enumerate((18.0, 23.4, 28.8)):
        a, c = (-71.6, y), (-67.4, y+3.6); g.sweep([(a[0], a[1], 0), (c[0], a[1], 0), (c[0], c[1], 0), (a[0], c[1], 0)], (0, 0, 1), [(0, 0), (0, G0+.30), (-.09, G0+.30), (-.09, 0)], L.c('oak'), closed=True); g.quad((a[0]+.05, a[1]+.05, G0+.22), (c[0]-.05, a[1]+.05, G0+.22), (c[0]-.05, c[1]-.05, G0+.22), (a[0]+.05, c[1]-.05, G0+.22), L.c('soil')); gx, gy = np.meshgrid(np.linspace(a[0]+.5, c[0]-.5, 7), np.linspace(a[1]+.5, c[1]-.5, 5)); tufts(g, L, rng, np.stack([gx.ravel(), gy.ravel()], 1)+rng.uniform(-.08, .08, (35, 2)), ('flora', 'tuft', 'nemo')[i], .52, .35, G0+.23); col.box((a[0], a[1], 0), (c[0], c[1], .9)); g.box((c[0]-.3, a[1]-.03, G0), (c[0]-.26, a[1]+.01, G0+.75), L.c('wood')); f = Geo(up=1); f.box((-.23, -.105, 0), (.23, .105, .02), L.c('oak'), bevel=.005); picture(f, L.p(f'bed{i}'), 0, 0, .024, .42, .19); g.add(f, wall((c[0]-.28, a[1]-.04, G0+.76), (0, -1)))
    lay.spot('garden', 'talk', '园艺部菜畦', (-66.2, 25.0), 270); lay.stand((-66.4, 20.0), 270, 'work', 'student')


def incinerator(g, col, L, rng, lay):
    """后院角落：停用的砖砌焚化炉、旧课桌、一条长椅，没什么人来。"""
    x, y = -65.4, 66.6; br = L.b('brick', 5.6); tr = L.t('plain', 3); z = G0
    loft(g, [sq(x, y, 0, 1.15, 1.0), sq(x, y, .75, 1.15, 1.0), sq(x, y, 1.5, 1.15, 1.0), sq(x, y, 2.05, .62, .55)], [br, br, br]); g.box((x-1.3, y-1.15, 0), (x+1.3, y+1.15, z+.10), L.c('conc_d'), bevel=.03, skip='z'); g.box((x-1.2, y-1.05, 1.44), (x+1.2, y+1.05, 1.54), tr, bevel=.025)
    loft(g, [sq(x, y, 2.05, .62, .55), sq(x, y, 2.1, .42)]+[sq(x, y, 2.1+.775*k, .42-.015*k) for k in range(1, 5)], [tr]+[br]*4); g.box((x-.46, y-.46, 5.2), (x+.46, y+.46, 5.34), tr, bevel=.03); g.lathe([(.24, 5.34), (.22, 5.75), (.27, 5.78), (.27, 5.86), (.18, 5.86)], (x, y, 0), 10, L.c('terra')); g.lathe([(0, 6.045), (.36, 5.995), (.36, 6.01), (.0, 6.18)], (x, y, 0), 10, L.c('rust')); [g.bar((x+.2*math.cos(a), y+.2*math.sin(a), 5.8), (x+.2*math.cos(a), y+.2*math.sin(a), 6.10), .025, L.c('rust')) for a in (0, 2.1, 4.2)]
    w = Geo(up=1); w.poly([(-.46, .42), (.46, .42)]+arch(0, .46, .95, .22, 6), .03, L.c('dim')); w.sweep([(.46, .42, 0), *[(a, b, 0) for a, b in arch(0, .46, .95, .22, 6)], (-.46, .42, 0)], (0, 0, 1), [(.13, 0), (.13, .06), (0, .06)], tr); w.box((-.44, .44, .02), (.44, 1.02, .075), L.c('iron_l'), bevel=.02, skip='z'); [w.cbox((-.36, q, .09), (.16, .06, .03), L.c('rust')) for q in (.56, .9)]; w.tube([(.28, .62, .08), (.28, .62, .13), (.28, .80, .13), (.28, .80, .08)], .013, 5, L.c('steel')); picture(w, L.p('plate_stop'), 0, 1.30, .012, .46, .23, L.c('alu_d'), .015, .01); g.add(w, wall((x, y-1.0, z), (0, -1))); w = Geo(up=1); ivy(w, L, rng, -.9, .9, 1.5, 4, .28, .42); g.add(w, wall((x-1.15, y, z), (-1, 0))); w = Geo(up=1); ivy(w, L, rng, -.9, .4, 1.35, 3, .28, .40); g.add(w, wall((x+1.15, y, z), (1, 0)))
    col.box((x-1.3, y-1.15, 0), (x+1.3, y+1.15, 4))
    # 旧课桌椅堆
    for dx, dy, yaw, zz, up in ((0, 0, 8, 0, 1), (.75, .05, 355, 0, 1), (.3, .03, 182, .73, -1), (1.55, .1, 95, 0, 1)): desk(g, L, -69.0+dx, 60.0+dy, yaw, G0+zz, up)
    chair(g, L, -69.6, 60.75, 130); chair(g, L, -68.0, 60.9, 200); col.box((-69.9, 59.6, 0), (-67.0, 61.1, 1.9))
    lay.prop('bench_wood', -59.6, 69.2, 180); lay.spot('quiet_bench', 'sit', '后院的长椅', (-59.6, 69.2, G0+.45), 180); lay.spot('back_cat', 'cat', '花猫', (-62.4, 68.6), 200); lay.spot('incinerator', 'look', '停用的焚化炉', (x, y-2.1), 0); lay.prop('lamp_retro', -57.2, 69.4); lay.prop('crates', -68.6, 65.2, 20); lay.prop('boxes', -69.0, 66.6, 80); lay.stand((-60.4, 66.6), 60, 'phone', 'student')
    # 扫成一堆的花瓣、竹扫帚、簸箕
    px, py = -61.6, 63.6; r = np.random.default_rng(31); up = lambda q, a: np.array([.55*q*math.cos(a), .55*q*math.sin(a), 1.0]); hp = lambda q: .20*(1-q*q)**1.5
    g.grid((px-.62, py-.5, G0-.02), (px+.62, py-.5, G0-.02), (px+.62, py+.5, G0-.02), (px-.62, py+.5, G0-.02), 8, 7, L.c('pink_d'), fn=lambda P, U, V: P+np.stack([U*0, U*0, .19*np.maximum(0, 1-((U-.5)*2)**2-((V-.5)*2)**2)], 2))
    H = [(q, a) for q, m in ((.0, 1), (.42, 6), (.74, 10), (.98, 14)) for a in np.arange(m)*TAU/m+q*3+r.uniform(-.2, .2, m)]; N = np.array([up(q, a) for q, a in H]); N /= np.linalg.norm(N, axis=1, keepdims=True)
    for kind, off in (('sak0', 0), ('sak1', 1)): k = np.arange(len(H)) % 2 == off; cards(g, np.array([(px+.66*q*math.cos(a), py+.53*q*math.sin(a), G0+hp(q)+.035) for q, a in H])[k], N[k], .40, L.k(kind), r, 0, .22)
    petals(g, L, r, [(px+q*math.cos(a), py+.8*q*math.sin(a)) for q, a in zip(r.uniform(.5, 1.5, 9), r.uniform(0, TAU, 9))], G0, (.7, 1.2))
    bx, by = x+1.33, y-.72; a, c = np.array([bx, by, z+1.62]), np.array([bx+.34, by-.30, z+.50]); d = (c-a)/np.linalg.norm(c-a); g.tube([a, c], .016, 6, L.c('wood')); g.tube([c-d*.03, c+d*.10, c+d*.50], [.035, .05, .125], 8, L.c('oak')); g.tube([c+d*.06, c+d*.085], .056, 8, L.c('term'))
    g.push(rotz(.5, (px+1.15, py-.35, G0))); g.box((-.16, -.14, .0), (.16, .14, .02), L.c('sky_d'), bevel=.006); g.box((-.16, .12, .02), (.16, .14, .13), L.c('sky_d'), bevel=.006); [g.box((q-.008, -.14, .02), (q+.008, .12, .09), L.c('sky_d')) for q in (-.152, .152)]; g.tube([(0, .13, .11), (0, .20, .62)], .012, 5, L.c('steel')); g.pop()
    # 猫窝和食盆
    g.push(rotz(-.35, (-63.9, 69.7, G0))); w = Geo(up=1); cell(w, -.30, .30, 0, .38, L.c('wood'), (0, .13, .03, .18, .12, 5)); w.poly([(-.30, .38), (.30, .38), (0, .62)], 0, L.c('wood')); w.poly([(-.14, .02), (.14, .02), (.14, .33), (-.14, .33)], -.05, L.c('dim')); g.add(w, wall((0, -.28, .05), (0, -1))); g.box((-.30, -.28, .05), (.30, .30, .43), L.c('wood'), skip='yZz'); g.tris([[(.30, .30, .43), (-.30, .30, .43), (0, .30, .67)]], L.c('wood')); g.box((-.33, -.33, 0), (.33, .33, .05), L.c('oak_d'), bevel=.01, skip='z')
    for s in (-1, 1): g.push(np.array([[.7809*s, 0, .6247*s, 0], [0, 1, 0, 0], [-.6247, 0, .7809, .69], [0, 0, 0, 1.0]]) if s > 0 else np.array([[.7809, 0, -.6247, 0], [0, 1, 0, 0], [.6247, 0, .7809, .69], [0, 0, 0, 1.0]])); g.box((-.02 if s > 0 else -.45, -.36, -.012), (.45 if s > 0 else .02, .36, .018), L.c('redroof'), bevel=.006); g.pop()
    g.pop(); [g.lathe([(.075, 0), (.10, .05), (.085, .05), (.07, .02), (0, .02)], (q, 69.0, G0), 10, L.c(k)) for q, k in ((-63.45, 'white'), (-63.15, 'sky'))]
    # 换下来的旧钟面靠在焚化炉西侧的木架上
    m = wall((-68.75, 68.9, G0+.868), (math.cos(-.45), math.sin(-.45))); t = np.eye(4); t[1:3, 1:3] = [[math.cos(-.20), -math.sin(-.20)], [math.sin(-.20), math.cos(-.20)]]; f = Geo(up=1); f.lathe([(.86, -.05), (.88, .0), (.88, .07), (.80, .10), (.76, .05)], (0, 0, 0), 32, L.c('gold'), axis=2); f.poly(circle(0, 0, .80, 32), .045, L.c('cream')); f.poly(circle(0, 0, .88, 32), -.05, L.c('oak_d'), flip=True)
    for k in range(12): e = k*TAU/12; f.bar((.60*math.sin(e), .60*math.cos(e), .052), (.72*math.sin(e), .72*math.cos(e), .052), .055 if k % 3 == 0 else .03, L.c('navy'), h=.012)
    f.bar((0, 0, .062), (-.26, .34, .062), .05, L.c('navy'), h=.012); f.lathe([(.05, .05), (.05, .075), (0, .08)], (0, 0, 0), 10, L.c('gold'), axis=2); g.add(f, m @ t); [g.bar((-68.95+q*.5*math.sin(.45)+.10, 68.98+q*.5*math.cos(.45), G0), (-69.28+q*.5*math.sin(.45)+.10, 69.14+q*.5*math.cos(.45), G0+1.55), .05, L.c('oak_d'), caps=True) for q in (-1, 1)]; col.box((-69.4, 68.0, 0), (-68.35, 69.8, 1.8))
    Q = [(-69.0+2.05*i+r.uniform(-.1, .1), y0+r.uniform(-.05, .05)) for i in range(7) for y0 in (59.9, 62.5, 65.1, 67.7, 70.3) if r.random() < .62]; tufts(g, L, r, [q for q in Q if not (-67 < q[0] < -63.8 and 65 < q[1] < 68.2)], 'tuft', .26, .4, G0); lay.spot('old_clock', 'look', '换下来的旧钟面', (-67.3, 68.2), 290); lay.prop('pots', -58.0, 68.9, 200)
    for q in (-68.3, -66.2, -64.1): lay.prop('hedge', q, 58.1, 0, G0+.03)
    lay.prop('sakura_b', -62.3, 71.35, 40, G0+.03, .98); lay.prop('bush_round', -55.6, 71.3, 0, G0+.03, 1.1); lay.prop('bush_round', -53.4, 65.4, 0, G0+.03, 1.2); lay.prop('flowers_a', -53.6, 67.0, 0, G0+.03); lay.prop('flowers_b', -60.6, 71.2, 0, G0+.03)
    P = scatter(rng, 12, lambda: (rng.uniform(-69, -52), rng.uniform(62.5, 69.5)), 2.2); petals(g, L, rng, P, G0, (1.2, 2.0)); lay.sound('park', (-62, 66, 1), 14)


def east_side(g, col, L, rng, lay):
    """东边：紫藤架、午餐草地、洗手台、工具房。"""
    wisteria(g, L, rng, 58.4, 66.6, -15.4, -9.2, G0)
    for x in np.linspace(58.65, 66.35, 4):
        for y in (-15.2, -9.4): col.box((x-.17, y-.17, 0), (x+.17, y+.17, 3))
    for x, y, a in ((60.0, -14.2, 0), (65.0, -14.2, 0), (60.0, -10.4, 180), (65.0, -10.4, 180)): lay.prop('bench_stone', x, y, a)
    lay.spot('wisteria_seat', 'sit', '紫藤架下', (60.0, -14.2, G0+.45), 0); lay.spot('wisteria', 'photo', '紫藤架', (62.5, -18.6), 0); lay.stand((65.0, -10.4, G0+.45), 180, 'sit', 'student'); lay.stand((63.6, -12.6), 300, 'chat', 'student'); lay.stand((62.7, -12.0), 120, 'chat', 'student')
    # 午餐草地
    for x, y in ((63, 15.2), (70.6, 14.8), (63.4, 22.6), (71, 22.8)): lay.prop('parasol_set', x, y, rng.uniform(0, 90))
    from gate import planter
    for a, b in ((60.25, 64.9), (69.1, 73.75)):
        for c, d in ((12.2, 13.0), (25.0, 25.8)): planter(g, col, L, rng, a, b, c, d, .46, 0, None, True, .15)
    bread_cart(g, col, L, rng, 72.9, 18.9, lay)
    lay.spot('lunch', 'talk', '露天午餐角', (67, 17.4), 0); lay.prop('bins', 60.7, 18.9, 90); lay.stand((65.4, 16.6), 235, 'chat', 'student'); lay.stand((68.8, 21.4), 60, 'chat', 'student'); lay.stand((67.4, 24.6), 180, 'phone', 'staff')
    # 洗手台：白瓷砖水槽、一排水龙头、镜子
    x0, x1, y = 50.4, 55.2, 5.6; mo = L.b('mosaic', 6); tr = L.t('plain', 3); g.box((x0-.3, y-1.5, 0), (x1+.3, y+.6, G0+.05), L.c('conc'), bevel=.02, skip='z'); g.box((x0, y-.32, G0), (x1, y+.32, G0+.62), mo, skip='zZ'); g.box((x0-.05, y-.42, G0+.62), (x1+.05, y-.30, G0+.80), tr, bevel=.03); g.box((x0-.05, y-.30, G0+.62), (x0+.08, y+.32, G0+.80), tr, bevel=.02, skip='yY'); g.box((x1-.08, y-.30, G0+.62), (x1+.05, y+.32, G0+.80), tr, bevel=.02, skip='yY'); g.quad((x0, y-.31, G0+.65), (x1, y-.31, G0+.65), (x1, y+.32, G0+.65), (x0, y+.32, G0+.65), L.c('steel')); g.box((x0, y+.18, G0+.60), (x1, y+.36, G0+1.55), mo, skip='z', bevel=0); g.box((x0-.05, y+.13, G0+1.55), (x1+.05, y+.41, G0+1.63), tr, bevel=.02)
    for i in range(7): x = x0+.45+(x1-x0-.9)*i/6; g.tube([(x, y+.18, G0+1.02), (x, y+.05, G0+1.02), (x, y-.02, G0+.98), (x, y-.03, G0+.90)], .02, 6, L.c('alu')); g.lathe([(.035, 0), (.045, .02), (.0, .03)], (x, y+.10, G0+1.04), 6, L.c('sky_d')); g.ball((x+.22, y+.10, G0+.70), .045, L.c('yellow'), 6, 4, .7) if i in (1, 4) else None
    w = Geo(up=1); picture(w, L.w('frost'), -1.1, 1.32, .01, 1.6, .36, L.c('alu'), .02, .015); picture(w, L.w('frost'), 1.1, 1.32, .01, 1.6, .36, L.c('alu'), .02, .015); g.add(w, wall(((x0+x1)/2, y+.18, G0), (0, -1))); col.box((x0-.05, y-.42, 0), (x1+.05, y+.41, 2.0)); lay.spot('taps', 'look', '洗手台', (52.8, y-1.1), 0); lay.stand((51.6, y-.95), 0, 'work', 'student')
    shed(g, col, L, rng, 76.0, 63.0, lay)


def bread_cart(g, col, L, rng, x, y, lay):
    """购买部的午间面包推车，朝西对着草坪中间的路。"""
    g.push(rotz(-math.pi/2, (x, y, G0))); wd, ok, wh = L.b('plank_w', 4), L.c('oak'), L.c('white'); hw, hd = 1.05, .50; r = np.random.default_rng(9)
    g.box((-hw, -hd, .42), (hw, hd, .98), wd, skip='zZ'); [g.box((sx*hw-.04, sy*hd-.04, .36), (sx*hw+.04, sy*hd+.04, .99 if sy > 0 else 2.06), ok, bevel=.01) for sx in (-1, 1) for sy in (-1, 1)]; [g.box((sx*hw-.04, hd-.04, .99), (sx*hw+.04, hd+.04, 2.06), ok, bevel=.01, skip='z') for sx in (-1, 1)]; g.box((-hw-.09, -hd-.13, .98), (hw+.09, hd+.09, 1.035), ok, bevel=.015); g.box((-hw+.02, -hd+.02, .36), (hw-.02, hd-.02, .42), ok)
    for sy in (-1, 1):                                                          # 两个大木轮
        th = np.linspace(0, TAU, 21)[:-1]; c = np.array([.70, sy*(hd+.09), .37]); g.tube([c+[.33*math.cos(t), 0, .33*math.sin(t)] for t in th], .03, 6, L.c('oak_d'), closed=True); [g.bar(c+[.05*math.cos(t), 0, .05*math.sin(t)], c+[.31*math.cos(t), 0, .31*math.sin(t)], .028, ok) for t in np.arange(8)*TAU/8]; g.lathe([(.07, -.05), (.07, .05), (0, .06)] if sy > 0 else [(0, -.06), (.07, -.05), (.07, .05)], tuple(c), 10, L.c('gold'), axis=1)
    for sy in (-1, 1): g.box((-.80, sy*.36-.03, 0), (-.74, sy*.36+.03, .37), ok, bevel=.008, skip='z')
    # 条纹布棚，前后各一坡，前沿扇形边
    n = 8; zt, ze = 2.42, 2.08; e = hw+.16; yf, yb = -hd-.42, hd+.26
    for i in range(n):
        u0, u1 = -e+2*e*i/n, -e+2*e*(i+1)/n; s = L.c('pink') if i % 2 else wh
        for a, b, za, zb in ((yf, 0, ze, zt), (0, yb, zt, ze)): Q = [(u0, a, za), (u1, a, za), (u1, b, zb), (u0, b, zb)]; g.quads([Q], s); g.quads([[(p[0], p[1], p[2]-.012) for p in Q[::-1]]], L.c('cream'))
        for yy, dn in ((yf, -1), (yb, 1)): m = (u0+u1)/2; P = [(u0, ze), (u0, ze-.12), (m-.09, ze-.17), (m+.09, ze-.17), (u1, ze-.12), (u1, ze)]; q = [(p[0]*(-dn), p[1]) for p in P]; q = q if dn < 0 else q[::-1]; f = Geo(up=1); f.poly(q, 0, s); g.add(f, wall((0, yy, 0), (0, dn))); f = Geo(up=1); f.poly([(-p[0], p[1]) for p in q[::-1]], .004, L.c('cream')); g.add(f, wall((0, yy, 0), (0, -dn)))
    for sx in (-1, 1): X = sx*(e-.01); [g.tris([[(X-sx*k*.012, yf, ze), (X-sx*k*.012, yb, ze), (X-sx*k*.012, 0, zt)][::sx*(1-2*k)]], wh if k == 0 else L.c('cream')) for k in (0, 1)]; g.bar((sx*hw, -hd, 2.05), (sx*hw, hd, 2.05), .05, ok, caps=True); g.bar((sx*hw, 0, 2.05), (sx*hw, 0, zt-.02), .04, ok, caps=True)
    g.bar((-hw, 0, zt-.03), (hw, 0, zt-.03), .04, ok, caps=True); w = Geo(up=1); w.box((-.98, -.02, 0), (.34, .42, .04), L.c('oak_d'), bevel=.015, skip=''); picture(w, L.p('bread'), -.32, .20, .045, 1.22, .37); g.add(w, wall((0, -hd-.02, .50), (0, -1)))
    # 藤篮和面包：长棍、圆包、吐司
    for k, (bx, by, w_, d_) in enumerate(((-.70, -.26, .52, .46), (-.08, -.26, .52, .46), (.62, -.26, .62, .46))):
        z = 1.035; loft(g, [[(bx-w_/2+.03, by-d_/2+.03, z), (bx+w_/2-.03, by-d_/2+.03, z), (bx+w_/2-.03, by+d_/2-.03, z), (bx-w_/2+.03, by+d_/2-.03, z)], [(bx-w_/2, by-d_/2, z+.12), (bx+w_/2, by-d_/2, z+.12), (bx+w_/2, by+d_/2, z+.12), (bx-w_/2, by+d_/2, z+.12)]], [L.c('wood')]); g.sweep([(bx-w_/2, by-d_/2, z+.12), (bx+w_/2, by-d_/2, z+.12), (bx+w_/2, by+d_/2, z+.12), (bx-w_/2, by+d_/2, z+.12)], (0, 0, 1), [(.012, -.02), (.012, .015), (-.02, .015), (-.02, -.05)], L.c('oak_d'), closed=True); g.quad((bx-w_/2+.02, by-d_/2+.02, z+.09), (bx+w_/2-.02, by-d_/2+.02, z+.09), (bx+w_/2-.02, by+d_/2-.02, z+.09), (bx-w_/2+.02, by+d_/2-.02, z+.09), L.c('cream'))
        if k == 0: [g.ball((bx-.16+.16*i, by-.13+.13*j, z+.145), .080, L.c('wood' if (i+j) % 2 else 'orange'), 8, 5, .72) for i in range(3) for j in range(3)]
        elif k == 1: [g.box((bx-.19+.20*i, by-.17+.18*j, z+.08), (bx-.02+.20*i, by-.03+.18*j, z+.24), L.c('wood'), bevel=.03) for i in range(2) for j in range(2)]
        else: [g.tube([(bx-.24, by-.13+.09*j, z+.13), (bx-.12, by-.13+.09*j, z+.15), (bx+.14, by-.13+.09*j, z+.15), (bx+.25, by-.13+.09*j, z+.13)], [.015, .042, .042, .015], 7, L.c('orange' if j % 2 else 'wood')) for j in range(4)]
    g.lathe([(.05, 0), (.055, .16), (.045, .16)], (-.92, .28, 1.035), 8, L.c('sky')); [g.tube([(-.92+.02*q, .28, 1.05), (-.92+.05*q, .28+.01*q, 1.30)], .005, 4, L.c('steel')) for q in (-1, 0, 1)]; g.box((.45, .10, 1.035), (.80, .38, 1.20), L.c('steel_d'), bevel=.02, skip='z'); g.box((.49, .16, 1.20), (.76, .34, 1.215), L.c('lime'), skip='z'); bush(g, L, r, -.55, .25, 1.20, .13, 1.0, 7, ('flora',)); g.lathe([(.07, 0), (.09, .15), (.08, .15)], (-.55, .25, 1.035), 9, L.c('terra'))
    g.bar((-hw, -.3, 2.02), (hw, -.3, 2.02), .02, L.c('steel_d')); [g.lathe([(0, -.16), (.05, -.13), (.055, -.05), (.02, 0)], (q, -.3, 2.015), 8, L.lamp) for q in (-.6, 0, .6)]; g.pop(); col.box((x-.62, y-1.2, 0), (x+.62, y+1.2, 2.4)); lay.lamp((x-.3, y, 1.9), '#FFE2B0', 5, 'indoor'); lay.spot('bread', 'shop', '午间面包车', (x-1.55, y), 90); lay.stand((x+1.0, y-.1), 270, 'work', 'staff') if x+1.0 < 74 else None; lay.stand((x-1.5, y+1.1), 100, 'queue', 'student'); lay.stand((x-2.3, y+1.7), 110, 'queue', 'student')


def shed(g, col, L, rng, cx, cy, lay):
    """体育器材小仓库。"""
    hx, hy, h = 2.6, 1.7, 2.5; tr = L.t('plain', 3); g.box((cx-hx-.15, cy-hy-.15, 0), (cx+hx+.15, cy+hy+.15, G0+.12), tr, bevel=.03, skip='z'); z = G0+.12
    for n, hw in (((0, -1), hx), ((1, 0), hy), ((0, 1), hx), ((-1, 0), hy)):
        w = Geo(up=1); w.box((-hw, 0, -.05), (hw, h, 0), L.b('seam', 7), skip='zxX')
        if n[1] < 0:
            for s in (-1, 1): w.box((s*.66-.62, .03, 0), (s*.66+.62, 2.1, .05), L.c('sky'), bevel=.012, skip='z'); w.box((s*.66-.4, 1.2, .05), (s*.66+.4, 1.8, .06), L.c('sky_d'), skip='z'); w.cbox((s*.14, 1.0, .07), (.03, .22, .04), L.c('steel'), bevel=.008)
            w.box((-1.36, 2.1, 0), (1.36, 2.2, .08), L.c('alu')); picture(w, L.p('plate_no'), 1.98, 1.5, .012, .9, .21)
        elif n[0]: w.box((-.5, 1.4, 0), (.5, 2.0, .04), L.c('alu'), skip='z'); w.quad((-.45, 1.45, .045), (.45, 1.45, .045), (.45, 1.95, .045), (-.45, 1.95, .045), L.w('frost'), b=.1); downpipe(w, L, hw-.2, 0, h-.1, .07, 'steel')
        g.add(w, wall((cx+n[0]*hx, cy+n[1]*hy, z), n))
    for sx in (-1, 1): [g.box((cx+sx*hx-.05, cy+sy*hy-.05, z), (cx+sx*hx+.05, cy+sy*hy+.05, z+h), L.c('alu'), skip='zZ') for sy in (-1, 1)]
    e = .35; a = [(cx-hx-e, cy-hy-e, z+h+.02), (cx+hx+e, cy-hy-e, z+h+.02), (cx+hx+e, cy, z+h+.75), (cx-hx-e, cy, z+h+.75)]; c = [(cx+hx+e, cy+hy+e, z+h+.02), (cx-hx-e, cy+hy+e, z+h+.02), (cx-hx-e, cy, z+h+.75), (cx+hx+e, cy, z+h+.75)]
    for q in (a, c): g.quads([q], L.c('redroof')); g.quads([[(p[0], p[1], p[2]-.05) for p in q[::-1]]], L.c('conc')); g.bar(q[0], q[1], .08, L.c('red'), caps=True)
    for s in (-1, 1): X = cx+s*hx; g.tris([[(X, cy-hy, z+h), (X, cy+hy, z+h), (X, cy, z+h+.68)][::s]], L.c('steel'))
    for x in np.linspace(cx-hx-e, cx+hx+e, 11): g.bar((x, cy-hy-e, z+h+.04), (x, cy, z+h+.77), .035, L.c('redroof')); g.bar((x, cy+hy+e, z+h+.04), (x, cy, z+h+.77), .035, L.c('redroof'))
    g.tube([(cx-hx-e, cy, z+h+.77), (cx+hx+e, cy, z+h+.77)], .06, 6, L.c('red')); col.box((cx-hx-.15, cy-hy-.15, 0), (cx+hx+.15, cy+hy+.15, 4)); lay.prop('crates', cx-hx-.8, cy-.6, 90); lay.prop('cone', cx+hx+.6, cy-1.2)


def build(g, col, L, rng, A, lay):
    hall_base(g, col, L, rng, lay); fountain(g, col, L, rng, lay); bulletin(g, col, L, -7.9, -51.5, 90, 'board_a', lay, 'board_west', '社团公告栏'); bulletin(g, col, L, 7.9, -51.5, 270, 'board_b', lay, 'board_east', '学校公告栏'); flags(g, col, L, A, lay); signpost(g, col, L, 5.45, -42.75, lay)
    for k, x in enumerate((17.0, 21.4, 25.8, 30.2)): stall(g, col, L, rng, x, -25.5, k, lay)
    courtyard(g, col, L, rng, lay); walkway(g, col, L, lay); rest_corner(g, col, L, rng, lay); bike_shed(g, col, L, rng, lay); greenhouse(g, col, L, rng, lay); incinerator(g, col, L, rng, lay); east_side(g, col, L, rng, lay)
