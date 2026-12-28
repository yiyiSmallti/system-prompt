"""花木：大樱花、紫藤、灌木、草丛、睡莲，以及只在预览里出现的树替身。卡片都用球面法线，明暗成团。"""
import math
import numpy as np
from kit import *


def unit(v): v = np.asarray(v, float); return v/max(np.linalg.norm(v), 1e-9)


def limb(g, pts, r, sides, surf, rng=None, rough=.0, zr=None, tip=0.0):
    """带粗细变化的枝干。surf 给一组树皮图时，截面一棱一沟交替、每面贴一段树皮；tip > 0 时末端再伸出去一截收成尖。"""
    if tip: q = np.asarray(pts, float); d = q[-1]-q[-2]; d /= max(np.linalg.norm(d), 1e-6); r = np.append(np.asarray(r, float), .006); pts = np.vstack([q, q[-1]+d*tip+[0, 0, tip*.18]])
    if not isinstance(surf, (list, tuple)): g.tube(pts, r, sides, surf, caps=False, zr=zr); return
    p = np.asarray(pts, float); n = len(p); r = np.asarray(r, float); d = np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); A = np.empty_like(p); x = np.cross(d[0], [1.0, 0, 0] if abs(d[0][0]) < .8 else [0, 1.0, 0]); A[0] = x/np.linalg.norm(x)
    for i in range(1, n): x = A[i-1]-d[i]*(A[i-1] @ d[i]); A[i] = x/np.linalg.norm(x)
    B = np.cross(d, A); sides += sides % 2; th = np.linspace(0, TAU, sides, endpoint=False)+rng.uniform(-.16, .16, sides)*TAU/sides; rib = 1+rough*np.where(np.arange(sides) % 2, 1, -1)*rng.uniform(.5, 1, sides)[None]+rough*.4*rng.uniform(-1, 1, (n, sides)); V = p[:, None]+(A[:, None]*np.cos(th)[None, :, None]+B[:, None]*np.sin(th)[None, :, None])*(r[:, None]*rib)[..., None]
    a, b = np.arange(sides), (np.arange(sides)+1) % sides; M = np.cross(V[:, b]-V[:, a-1], np.gradient(V, axis=0)); M /= np.maximum(np.linalg.norm(M, axis=2, keepdims=True), 1e-9); st = lambda X: np.stack([X[:-1, a], X[:-1, b], X[1:, b], X[1:, a]], 2).reshape(-1, 4, 3); Q, N = st(V), st(M); w = rng.integers(0, len(surf), len(Q)); fl = rng.random(len(Q)) < .5; odd = np.tile(a % 2 == 1, n-1)
    for k, s in enumerate(surf):
        m = w == k; u0, v0, u1, v1 = s.rect; e = (u1-u0)*.02; l = np.where(odd[m], u1-e, u0+e); h = np.where(odd[m], u0+e, u1-e); lo = np.where(fl[m], v1, v0); hi = np.where(fl[m], v0, v1); g.quads(Q[m], s, N=N[m], U=np.stack([np.stack([l, lo], 1), np.stack([h, lo], 1), np.stack([h, hi], 1), np.stack([l, hi], 1)], 1))


def curve(p0, p1, bend, n=6, rng=None, wob=0.0):
    """两点之间的二次曲线，bend 是中点的偏移。"""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float); m = (p0+p1)/2+np.asarray(bend, float); t = np.linspace(0, 1, n)[:, None]; c = (1-t)**2*p0+2*t*(1-t)*m+t*t*p1
    if wob: c[1:-1] += rng.normal(0, wob, (n-2, 3))
    return c


def bezier(p0, c0, c1, p1, n, rng=None, wob=0.0):
    p0, c0, c1, p1 = (np.asarray(q, float) for q in (p0, c0, c1, p1)); t = np.linspace(0, 1, n)[:, None]; c = (1-t)**3*p0+3*(1-t)**2*t*c0+3*(1-t)*t*t*c1+t**3*p1
    if wob: c[1:-1] += rng.normal(0, wob, (n-2, 3))
    return c


def cards(g, C, N, S, surf, rng, sway=.5, tilt=.5, aspect=1.0, soft=None):
    """一批面片：C 中心、N 着色法线、S 边长；面片大致朝外，随机转角。"""
    C, N = np.asarray(C, float), np.asarray(N, float); n = len(C); S = np.broadcast_to(S, (n,)); f = N+rng.normal(0, tilt, (n, 3)); f /= np.linalg.norm(f, axis=1, keepdims=True); up = np.tile([0, 0, 1.0], (n, 1)); x = np.cross(up, f); l = np.linalg.norm(x, axis=1); x[l < .1] = (1, 0, 0); x /= np.linalg.norm(x, axis=1, keepdims=True); y = np.cross(f, x); a = rng.uniform(-.7, .7, n)[:, None]; X = x*np.cos(a)+y*np.sin(a); Y = y*np.cos(a)-x*np.sin(a); h = S[:, None]/2
    Q = np.stack([C-X*h-Y*h*aspect, C+X*h-Y*h*aspect, C+X*h+Y*h*aspect, C-X*h+Y*h*aspect], 1); M = np.repeat(N[:, None], 4, 1) if soft is None else soft(Q); g.quads(Q, surf, N=M, g=np.full((n, 4), float(sway)))


def puff(g, L, rng, c, r, sq, center, kinds, n, size, sway=.5, lift=.12, floor=-1.0, k=.74):
    """一团花叶：里面一个画满花叶的团撑住体积，外面一圈面片。"""
    c = np.asarray(c, float); b = Geo(); b.ball((0, 0, 0), r*k, L.k('fill_s' if kinds[0][:3] == 'sak' else 'fill_g'), 8, 5, sq); g.push(shift(*c)); i = len(g.G); g.add(b, rotz(rng.uniform(0, 6)))
    for j in range(i, len(g.G)): g.G[j][:] = sway*.8
    g.pop(); i = np.arange(n)+.5; z = 1-2*i/n; z = np.maximum(z, floor); ph = i*2.39996+rng.uniform(0, 6); q = np.sqrt(np.maximum(1-z*z, 0)); D = np.stack([q*np.cos(ph), q*np.sin(ph), z], 1); C = c+D*np.array([r, r, r*sq])*rng.uniform(.80, .98, (n, 1)); O = C-np.asarray(center, float); O /= np.maximum(np.linalg.norm(O, axis=1, keepdims=True), 1e-6); N = D*.66+O*.34+np.array([0, 0, lift]); N /= np.linalg.norm(N, axis=1, keepdims=True); w = rng.integers(0, len(kinds), n)
    ct = np.asarray(center, float); sc = np.array([1, 1, 1/sq])
    def soft(Q):
        # 每个角按自己在花团上的位置取球面法线，相邻的片明暗连得上，不会一片亮一片暗像揉皱的纸
        a = (Q-c)*sc; a /= np.maximum(np.linalg.norm(a, axis=2, keepdims=True), 1e-6); b = Q-ct; b /= np.maximum(np.linalg.norm(b, axis=2, keepdims=True), 1e-6); v = a*.60+b*.40+np.array([0, 0, lift]); return v/np.linalg.norm(v, axis=2, keepdims=True)
    for j, kd in enumerate(kinds):
        m = w == j
        if m.any(): cards(g, C[m], N[m], size*rng.uniform(.85, 1.2, m.sum()), L.k(kd), rng, sway, soft=soft)


def cherry(g, L, rng, h=9.6, R=6.0, limbs=6, n=36, size=1.35, r0=.62, big=True):
    """樱花树，原点在树根。big 时加根盘和更密的枝。"""
    sk = [L.p('bark0'), L.p('bark1')]; bd = L.c('bark_d'); fork = h*.24; lean = np.array([.05*R, -.03*R, 0]); t = np.array([0, .12, .30, .54, .78, 1.0, 1.16]) if big else np.array([0, .3, .65, 1.0]); T = np.stack([lean[0]*t**1.3+.012*R*np.sin(t*5), lean[1]*t**1.3-.010*R*np.sin(t*4), fork*t-.1*(t == 0)], 1); axis = lambda z: np.array([np.interp(z, T[:, 2], T[:, 0]), np.interp(z, T[:, 2], T[:, 1]), z])
    limb(g, T, np.array([1.60, 1.24, 1.04, .94, .91, .88, .50] if big else [1.5, 1.05, .9, .92])*r0, 14 if big else 8, sk, rng, .085)
    if big:
        for k in range(7): a = k*TAU/7+rng.uniform(-.25, .25); d = np.array([math.cos(a), math.sin(a), 0]); limb(g, [d*.26+[0, 0, .74], d*.60+[0, 0, .36], d*1.05+[0, 0, .11], d*rng.uniform(1.6, 2.0)+[0, 0, -.06]], [.10, .22, .15, .05], 6, sk, rng, .08)
    ends = []; zc = h*.62; cs = []
    # 先定花团：外沿一圈低垂、中间几层往上收；枝头再往花团里收，梢子不会戳到花外面
    for ring, (m, q, z, r) in enumerate(((11, .80, .555, .215), (9, .60, .70, .25), (6, .36, .82, .255), (1, 0, .885, .25))):
        for i in range(m): a = i*TAU/m+ring*.4+rng.uniform(-.14, .14); w = rng.uniform(.93, 1.08); cs.append((np.array([lean[0]+R*q*w*math.cos(a), lean[1]+R*q*w*math.sin(a), h*(z+rng.uniform(-.025, .025))]), R*r*rng.uniform(.9, 1.12)))
    if big: cs += [(np.array([lean[0]+R*.30*math.cos(a), lean[1]+R*.30*math.sin(a), h*.60]), R*.24) for a in (.4, 2.5, 4.5)]
    def snap(p): c, r = min(cs, key=lambda q: np.linalg.norm(q[0]-p)/q[1]); d = np.linalg.norm(p-c); return c+(p-c)*min(1, .45*r/max(d, 1e-6))
    up = np.array([0, 0, 1.0]); m = 9 if big else 7; tw = []
    for k in range(limbs):                    # 主枝从树干里长出来，先往上再往外，越往外越细，路上分三次叉
        a = k*TAU/limbs+rng.uniform(-.28, .28); d = np.array([math.cos(a), math.sin(a), 0]); q = R*rng.uniform(.56, .70); p0 = axis(fork*.62)+d*r0*.30; p1 = snap(np.array([lean[0], lean[1], 0])+d*q+up*h*rng.uniform(.60, .72)); P = bezier(p0, p0+d*q*.10+up*h*.12, p1-d*q*.40-up*h*.055, p1, m, rng, .05 if big else .02); rr = r0*(.06+.46*(1-np.linspace(0, 1, m))**2.1); rr[0] = r0*.34; tw.append(P); limb(g, P, rr, 10 if big else 6, sk, rng, .07, tip=r0*.4); ends.append(p1)
        for j, (i, s) in enumerate(((3, 1), (4, -1), (6, 1)) if big else ((4, 1),)):
            b = a+s*rng.uniform(.38, .72); e = snap(np.array([lean[0], lean[1], 0])+np.array([math.cos(b), math.sin(b), 0])*R*rng.uniform(.58, .84)+up*h*rng.uniform(.58, .78)); v = P[i+1]-P[i-1]; v /= np.linalg.norm(v); l = np.linalg.norm(e-P[i]); S = bezier(P[i], P[i]+v*l*.30, e-(e-P[i])*.35+up*l*.10, e, 6, rng, .03); tw.append(S); limb(g, S, rr[i]*np.array([.86, .66, .50, .36, .24, .14]), 6 if big else 4, sk, rng, .05, tip=r0*.3); ends.append(e)
    top = np.array([lean[0], lean[1], h*.84]); limb(g, bezier(axis(fork*.8), axis(fork)+up*h*.10+[.25, .2, 0], top-up*h*.2-[.2, .1, 0], top, 7, rng, .03), r0*np.array([.50, .40, .31, .23, .17, .12, .08]), 8, sk, rng, .06); ends.append(top); tw.append(bezier(axis(fork*.8), axis(fork)+up*h*.10+[.25, .2, 0], top-up*h*.2-[.2, .1, 0], top, 7)); ct = np.array([lean[0], lean[1], zc-.08*h])
    if big:                                   # 每个花团都有一根细枝接到最近的枝头
        for c, r in cs: e = min(ends, key=lambda q: np.linalg.norm(q-c)); limb(g, curve(e, c, (0, 0, .12), 4, rng, .02), np.linspace(r0*.10, .025, 4), 4, bd) if np.linalg.norm(e-c) > r*.38 else None
    # 枝条钻进花团的接口包一圈花，看不见一刀切断的口
    cc = np.array([c for c, _ in cs]); cr = np.array([r for _, r in cs])[:, None]*[.74, .74, .55]; C, N = [], []
    for P in tw:
        f = np.linspace(0, len(P)-1, 60); Q = np.stack([np.interp(f, np.arange(len(P)), P[:, b]) for b in range(3)], 1); hit = (np.linalg.norm((Q[:, None]-cc)/cr, axis=2) < 1).any(1); i = int(hit.argmax())
        if i == 0: continue
        d = unit(Q[i]-Q[i-1]); x = unit(np.cross(d, up if abs(d[2]) < .95 else [1.0, 0, 0])); y = np.cross(d, x)
        for b in np.arange(6)*TAU/6+rng.uniform(-.3, .3, 6): o = x*math.cos(b)+y*math.sin(b); C.append(Q[i]-d*size*rng.uniform(.0, .14)+o*size*rng.uniform(.11, .18)); N.append(unit(o*.75-d*.65))
    cards(g, np.array(C), np.array(N), size*rng.uniform(.46, .64, len(C)), L.k('sak2'), rng, .4, .22)
    for c, r in cs: puff(g, L, rng, c, r, .74, ct, ('sak0', 'sak1', 'sak2', 'sak3'), n, size, .45, floor=-.75)
    return ends


def green_tree(g, L, rng, h=7.0, R=2.6, n=26, size=1.3, kinds=('leaf0', 'leaf1')):
    bark = [L.p('bark0'), L.p('bark1')]; limb(g, [[0, 0, -.05], [.05, 0, h*.22], [.02, .04, h*.42]], [.26, .17, .15], 6, bark, rng, .1); ct = np.array([0, 0, h*.55])
    for k in range(4): a = k*TAU/4+.4; limb(g, curve([.02, .04, h*.36], [R*.5*math.cos(a), R*.5*math.sin(a), h*.60], (0, 0, .2), 4), np.linspace(.11, .04, 4), 4, bark, rng, .05)
    for m, q, z, r in ((6, .60, .52, .46), (5, .46, .72, .46), (1, 0, .86, .50)):
        for i in range(m): a = i*TAU/m+z*5; puff(g, L, rng, (R*q*math.cos(a), R*q*math.sin(a), h*(z+rng.uniform(-.02, .02))), R*r*rng.uniform(.92, 1.1), .86, ct, kinds, n, size, .4, floor=-.8)


def conifer(g, L, rng, h=8.0, R=1.7):
    limb(g, [[0, 0, -.05], [0, 0, h*.9]], [.17, .04], 6, L.c('bark_d')); lf = L.c('leaf_d')
    for k in range(7):
        t = k/7; z = h*(.14+.78*t); r = R*(1-t)**.8*rng.uniform(.95, 1.05)+.12; g.push(rotz(rng.uniform(0, 3), (0, 0, z))); g.lathe([(r*.86, -.03), (r, .06), (r*.62, h*.075), (r*.20, h*.17)], (0, 0, 0), 11, lf, prof_smooth=60); g.pop()
        m = 9; a = np.arange(m)*TAU/m+rng.uniform(0, 1); C = np.stack([r*.93*np.cos(a), r*.93*np.sin(a), np.full(m, z+.02)], 1); N = np.stack([np.cos(a), np.sin(a), np.full(m, .5)], 1); N /= np.linalg.norm(N, axis=1, keepdims=True); cards(g, C, N, .8*(1-t*.55), L.k('leaf1'), rng, .25, .3)


def bush(g, L, rng, x, y, z, r=.6, sq=.8, n=13, kinds=('bush',)):
    """花坛里的灌木。"""
    c = np.array([x, y, z+r*sq*.45]); puff(g, L, rng, c, r, sq, c-[0, 0, r*.6], kinds, n, r*1.25, .16, .2, floor=-.25)


def tufts(g, L, rng, P, kind='tuft', size=.42, sway=.5, z=.14):
    """十字交叉的草丛、花丛，P (n,2)。"""
    P = np.asarray(P, float).reshape(-1, 2); n = len(P)
    if not n: return
    a = rng.uniform(0, math.pi, n); s = size*rng.uniform(.75, 1.25, n); zz = np.broadcast_to(z, (n,))
    for k in (0, 1):
        dx, dy = np.cos(a+k*math.pi/2)*s/2, np.sin(a+k*math.pi/2)*s/2; Q = np.stack([np.stack([P[:, 0]-dx, P[:, 1]-dy, zz-.02], 1), np.stack([P[:, 0]+dx, P[:, 1]+dy, zz-.02], 1), np.stack([P[:, 0]+dx, P[:, 1]+dy, zz-.02+s*.92], 1), np.stack([P[:, 0]-dx, P[:, 1]-dy, zz-.02+s*.92], 1)], 1)
        N = np.tile(np.array([0, -.25, .97]), (n, 4, 1)); G = np.tile([0, 0, sway, sway], (n, 1)).astype(float); g.quads(Q, L.k(kind), N=N, g=G)


def petals(g, L, rng, P, z, size=(1.3, 2.4), kinds=('petals0', 'petals1')):
    """贴地的落花，P (n,2)；高度错开一毫米，互相不打架。"""
    for i, (x, y) in enumerate(P):
        s = rng.uniform(*size)/2; a = rng.uniform(0, TAU); c, q = math.cos(a)*s, math.sin(a)*s; h = z+.012+.0012*(i % 9); g.quad((x-c+q, y-q-c, h), (x+c+q, y+q-c, h), (x+c-q, y+q+c, h), (x-c-q, y-q+c, h), L.k(kinds[int(rng.integers(len(kinds)))]), N=np.tile([0, 0, 1.0], (1, 4, 1)))


def scatter(rng, n, fn, dmin, tries=40):
    """泊松式散点：fn() 出候选点（或 None），互相至少隔 dmin。"""
    out = []
    for _ in range(n*tries):
        if len(out) >= n: break
        p = fn()
        if p is None: continue
        if all((p[0]-q[0])**2+(p[1]-q[1])**2 > dmin*dmin for q in out): out.append(p)
    return np.array(out).reshape(-1, 2)


def lily(g, L, rng, x, y, z, r, flower=False):
    """睡莲叶：缺一角的圆片，偶尔一朵花。"""
    a0 = rng.uniform(0, TAU); th = np.linspace(a0+.2, a0+TAU-.2, 12); P = [(x, y, z)]+[(x+r*math.cos(t), y+r*math.sin(t), z+.012) for t in th]; g.tris([[P[0], P[i], P[i+1]] for i in range(1, len(P)-1)], L.c('lily'))
    if flower:
        for ring, (m, q, h) in enumerate(((8, .17, .07), (6, .11, .13))):
            for k in range(m): a = k*TAU/m+ring*.3; c, s = math.cos(a), math.sin(a); t = np.array([x+c*q, y+s*q, z+h]); b = np.array([x, y, z+.02]); w = np.array([-s, c, 0])*.045; m_ = (t+b)/2+np.array([c, s, 0])*.03; g.tris([[b, m_-w, t], [b, t, m_+w], [b, t, m_-w], [b, m_+w, t]], L.c('pink' if ring == 0 else 'white'))
        g.ball((x, y, z+.06), .04, L.c('yellow'), 6, 4)


def wisteria(g, L, rng, x0, x1, y0, y1, z, h=2.75):
    """紫藤架：木柱、纵横木梁、顶上连片的藤叶、垂下来的花穗。"""
    w, wd = L.c('oak'), L.c('oak_d'); xs = np.linspace(x0+.25, x1-.25, max(2, round((x1-x0)/2.7)+1))
    for x in xs:
        for y in (y0+.2, y1-.2): g.box((x-.1, y-.1, z), (x+.1, y+.1, z+h), w, bevel=.015, skip='zZ'); g.box((x-.17, y-.17, z), (x+.17, y+.17, z+.22), L.t('plain', 3), bevel=.03, skip='z')
        g.box((x-.07, y0-.35, z+h), (x+.07, y1+.35, z+h+.2), wd, bevel=.015, skip='')
        for y, s in ((y0+.2, 1), (y1-.2, -1)): g.bar((x, y, z+h-.55), (x, y+s*.5, z+h+.02), .09, wd)
    for y in (y0+.2, y1-.2): g.box((x0-.3, y-.06, z+h-.18), (x1+.3, y+.06, z+h-.002), w, bevel=.015, skip='')
    for y in np.arange(y0-.25, y1+.3, .42): g.box((x0-.5, y-.035, z+h+.195), (x1+.5, y+.035, z+h+.3), w, bevel=.01, skip='')
    limb(g, curve([x0+.55, y0+.5, z-.02], [x0+.5, y0+.35, z+h+.2], (.25, .15, 0), 7, rng, .04), np.linspace(.17, .08, 7), 8, [L.p('bark0'), L.p('bark1')], rng, .12); limb(g, curve([x1-.55, y1-.5, z-.02], [x1-.5, y1-.35, z+h+.2], (-.25, -.1, 0), 7, rng, .04), np.linspace(.15, .07, 7), 8, [L.p('bark0'), L.p('bark1')], rng, .12)
    # 顶上连成一片的叶：低矮的叶团错开铺满，中间留几个透光的口
    nx, ny = max(3, round((x1-x0+.7)/1.15)), max(3, round((y1-y0+.7)/1.15)); ct = ((x0+x1)/2, (y0+y1)/2, z+h-2.4)
    for i in range(nx):
        for j in range(ny):
            mid = 0 < i < nx-1 and 0 < j < ny-1; u, v = rng.uniform(-.16, .16, 2)
            if mid and rng.random() < .14: continue
            puff(g, L, rng, (x0-.1+(x1-x0+.2)*i/(nx-1)+u+(.28 if j % 2 else -.28)*mid, y0-.2+(y1-y0+.4)*j/(ny-1)+v, z+h+.36+rng.uniform(-.04, .10)+.10*mid), rng.uniform(.74, .96), .46, ct, ('vine0', 'vine1'), 13, .98, .22, floor=-.9, k=.60)
    m = int((x1-x0)*(y1-y0)*2.7); px, py = rng.uniform(x0, x1, m), rng.uniform(y0-.1, y1+.1, m); l = rng.uniform(.55, 1.05, m)
    for k in (0, 1):
        a = rng.uniform(0, math.pi, m) if k == 0 else a+math.pi/2; dx, dy = np.cos(a)*l*.225, np.sin(a)*l*.225; t = np.full(m, z+h+.24); Q = np.stack([np.stack([px-dx, py-dy, t-l], 1), np.stack([px+dx, py+dy, t-l], 1), np.stack([px+dx, py+dy, t], 1), np.stack([px-dx, py-dy, t], 1)], 1); n = np.tile(np.array([0, -.5, .86]), (m, 4, 1)); g.quads(Q, L.k('wist'), N=n, g=np.tile([.6, .6, .05, .05], (m, 1)))
