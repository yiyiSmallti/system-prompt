"""花木：大樱花、紫藤、灌木、草丛、睡莲，以及只在预览里出现的树替身。卡片都用球面法线，明暗成团。"""
import math
import numpy as np
from kit import *


def unit(v): v = np.asarray(v, float); return v/max(np.linalg.norm(v), 1e-9)


def limb(g, pts, r, sides, surf, rng=None, rough=.0, zr=None, tip=0.0):
    """带粗细变化的枝干，rough 让树皮起棱；tip > 0 时末端再伸出去一截收成尖，不露平头断面。"""
    if tip: q = np.asarray(pts, float); d = q[-1]-q[-2]; d /= max(np.linalg.norm(d), 1e-6); r = np.append(np.asarray(r, float), .006); pts = np.vstack([q, q[-1]+d*tip+[0, 0, tip*.18]])
    if rough <= 0: g.tube(pts, r, sides, surf, caps=False, zr=zr); return
    p = np.asarray(pts, float); n = len(p); r = np.asarray(r, float); d = np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); A = np.empty_like(p); x = np.cross(d[0], [1.0, 0, 0] if abs(d[0][0]) < .8 else [0, 1.0, 0]); A[0] = x/np.linalg.norm(x)
    for i in range(1, n): x = A[i-1]-d[i]*(A[i-1] @ d[i]); A[i] = x/np.linalg.norm(x)
    B = np.cross(d, A); th = np.linspace(0, TAU, sides, endpoint=False); rib = 1+rough*rng.uniform(-1, 1, sides)[None]+rough*.45*rng.uniform(-1, 1, (n, sides)); V = p[:, None]+(A[:, None]*np.cos(th)[None, :, None]+B[:, None]*np.sin(th)[None, :, None])*(r[:, None]*rib)[..., None]
    a, b = np.arange(sides), (np.arange(sides)+1) % sides; g.quads(np.stack([V[:-1, a], V[:-1, b], V[1:, b], V[1:, a]], 2).reshape(-1, 4, 3), surf, zr=zr)


def curve(p0, p1, bend, n=6, rng=None, wob=0.0):
    """两点之间的二次曲线，bend 是中点的偏移。"""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float); m = (p0+p1)/2+np.asarray(bend, float); t = np.linspace(0, 1, n)[:, None]; c = (1-t)**2*p0+2*t*(1-t)*m+t*t*p1
    if wob: c[1:-1] += rng.normal(0, wob, (n-2, 3))
    return c


def cards(g, C, N, S, surf, rng, sway=.5, tilt=.5, aspect=1.0, soft=None):
    """一批面片：C 中心、N 着色法线、S 边长；面片大致朝外，随机转角。"""
    C, N = np.asarray(C, float), np.asarray(N, float); n = len(C); S = np.broadcast_to(S, (n,)); f = N+rng.normal(0, tilt, (n, 3)); f /= np.linalg.norm(f, axis=1, keepdims=True); up = np.tile([0, 0, 1.0], (n, 1)); x = np.cross(up, f); l = np.linalg.norm(x, axis=1); x[l < .1] = (1, 0, 0); x /= np.linalg.norm(x, axis=1, keepdims=True); y = np.cross(f, x); a = rng.uniform(-.7, .7, n)[:, None]; X = x*np.cos(a)+y*np.sin(a); Y = y*np.cos(a)-x*np.sin(a); h = S[:, None]/2
    Q = np.stack([C-X*h-Y*h*aspect, C+X*h-Y*h*aspect, C+X*h+Y*h*aspect, C-X*h+Y*h*aspect], 1); M = np.repeat(N[:, None], 4, 1) if soft is None else soft(Q); g.quads(Q, surf, N=M, g=np.full((n, 4), float(sway)))


def puff(g, L, rng, c, r, sq, center, kinds, n, size, core, sway=.5, lift=.12, floor=-1.0):
    """一团花叶：里面一个色块团撑住体积，外面一圈面片。"""
    c = np.asarray(c, float); k = .74; b = Geo(); b.ball((0, 0, 0), r*k, core, 8, 5, sq); g.push(shift(*c)); i = len(g.G); g.add(b, rotz(rng.uniform(0, 6)))
    for j in range(i, len(g.G)): g.G[j][:] = sway*.8
    g.pop(); i = np.arange(n)+.5; z = 1-2*i/n; z = np.maximum(z, floor); ph = i*2.39996+rng.uniform(0, 6); q = np.sqrt(np.maximum(1-z*z, 0)); D = np.stack([q*np.cos(ph), q*np.sin(ph), z], 1); C = c+D*np.array([r, r, r*sq])*rng.uniform(.80, .98, (n, 1)); O = C-np.asarray(center, float); O /= np.maximum(np.linalg.norm(O, axis=1, keepdims=True), 1e-6); N = D*.66+O*.34+np.array([0, 0, lift]); N /= np.linalg.norm(N, axis=1, keepdims=True); w = rng.integers(0, len(kinds), n)
    ct = np.asarray(center, float); sc = np.array([1, 1, 1/sq])
    def soft(Q):
        # 每个角按自己在花团上的位置取球面法线，相邻的片明暗连得上，不会一片亮一片暗像揉皱的纸
        a = (Q-c)*sc; a /= np.maximum(np.linalg.norm(a, axis=2, keepdims=True), 1e-6); b = Q-ct; b /= np.maximum(np.linalg.norm(b, axis=2, keepdims=True), 1e-6); v = a*.60+b*.40+np.array([0, 0, lift]); return v/np.linalg.norm(v, axis=2, keepdims=True)
    for j, kd in enumerate(kinds):
        m = w == j
        if m.any(): cards(g, C[m], N[m], size*rng.uniform(.85, 1.2, m.sum()), L.k(kd), rng, sway, soft=soft)


def cherry(g, L, rng, h=9.6, R=6.0, limbs=6, n=36, size=1.35, r0=.62, big=True, puffs=None):
    """樱花树，原点在树根。big 时加支柱、根盘和更密的枝。"""
    bark, bd = L.c('bark'), L.c('bark_d'); fork = h*.24; lean = np.array([.05*R, -.03*R, 0]); T = np.array([[0, 0, -.1], [.02*R, 0, fork*.3], [.055*R, -.01*R, fork*.68], [*lean[:2], fork]])
    limb(g, T, np.array([1.5, 1.05, .9, .92])*r0, 10 if big else 6, bark, rng, .13)
    if big:
        for k in range(7): a = k*TAU/7+rng.uniform(-.25, .25); d = np.array([math.cos(a), math.sin(a), 0]); limb(g, [d*.45+[0, 0, .5], d*.95+[0, 0, .16], d*rng.uniform(1.5, 1.95)+[0, 0, -.06]], [.24, .17, .05], 5, bark, rng, .1)
    ends = []; zc = h*.62; cs = []
    # 先定花团：外沿一圈低垂、中间几层往上收；枝头再往花团里收，梢子不会戳到花外面
    for ring, (m, q, z, r) in enumerate(((11, .80, .555, .215), (9, .60, .70, .25), (6, .36, .82, .255), (1, 0, .885, .25))):
        for i in range(m): a = i*TAU/m+ring*.4+rng.uniform(-.14, .14); w = rng.uniform(.93, 1.08); cs.append((np.array([lean[0]+R*q*w*math.cos(a), lean[1]+R*q*w*math.sin(a), h*(z+rng.uniform(-.025, .025))]), R*r*rng.uniform(.9, 1.12)))
    if big: cs += [(np.array([lean[0]+R*.30*math.cos(a), lean[1]+R*.30*math.sin(a), h*.60]), R*.24) for a in (.4, 2.5, 4.5)]
    def snap(p): c, r = min(cs, key=lambda q: np.linalg.norm(q[0]-p)/q[1]); d = np.linalg.norm(p-c); return c+(p-c)*min(1, .45*r/max(d, 1e-6))
    for k in range(limbs):
        a = k*TAU/limbs+rng.uniform(-.28, .28); q = R*rng.uniform(.56, .70); z = h*rng.uniform(.60, .72); p0 = np.array([*lean[:2], fork-.05])+np.array([math.cos(a), math.sin(a), 0])*r0*.35; p1 = snap(np.array([lean[0]+q*math.cos(a), lean[1]+q*math.sin(a), z])); P = curve(p0, p1, (-.10*q*math.cos(a), -.10*q*math.sin(a), h*.055), 7, rng, .045 if big else 0); rr = np.linspace(r0*.60, r0*.13, 7); limb(g, P, rr, 7 if big else 5, bark, rng, .1, tip=r0*.4); ends.append(p1)
        for j in range(3 if big else 1):
            t = P[3+j if big else 4]; b = a+(j-1)*.75+rng.uniform(-.2, .2); e = snap(np.array([lean[0]+R*rng.uniform(.62, .82)*math.cos(b), lean[1]+R*rng.uniform(.62, .82)*math.sin(b), h*rng.uniform(.60, .80)])); limb(g, curve(t, e, (0, 0, .35), 5, rng, .03), np.linspace(r0*.27, r0*.07, 5), 5 if big else 4, bd, tip=r0*.3); ends.append(e)
    top = np.array([lean[0], lean[1], h*.84]); limb(g, curve([*lean[:2], fork], top, (.3, .2, 0), 6), np.linspace(r0*.55, r0*.12, 6), 6, bark); ends.append(top); ct = np.array([lean[0], lean[1], zc-.08*h])
    if big:                                   # 每个花团都有一根细枝接到最近的枝头
        for c, r in cs: e = min(ends, key=lambda q: np.linalg.norm(q-c)); limb(g, curve(e, c, (0, 0, .12), 4, rng, .02), np.linspace(r0*.10, .025, 4), 4, bd) if np.linalg.norm(e-c) > r*.38 else None
    for i, (c, r) in enumerate(cs[:puffs] if puffs else cs): puff(g, L, rng, c, r, .74, ct, ('sak0', 'sak1', 'sak2', 'sak3'), n, size, L.c('pink' if i % 3 else 'pink_d'), .45, floor=-.75)
    return ends


def green_tree(g, L, rng, h=7.0, R=2.6, n=26, size=1.3, kinds=('leaf0', 'leaf1'), core='leaf_d'):
    bark = L.c('bark'); limb(g, [[0, 0, -.05], [.05, 0, h*.22], [.02, .04, h*.42]], [.26, .17, .15], 6, bark, rng, .1); ct = np.array([0, 0, h*.55])
    for k in range(4): a = k*TAU/4+.4; limb(g, curve([.02, .04, h*.36], [R*.5*math.cos(a), R*.5*math.sin(a), h*.60], (0, 0, .2), 4), np.linspace(.11, .04, 4), 4, bark)
    for m, q, z, r in ((6, .60, .52, .46), (5, .46, .72, .46), (1, 0, .86, .50)):
        for i in range(m): a = i*TAU/m+z*5; puff(g, L, rng, (R*q*math.cos(a), R*q*math.sin(a), h*(z+rng.uniform(-.02, .02))), R*r*rng.uniform(.92, 1.1), .86, ct, kinds, n, size, L.c(core), .4, floor=-.8)


def conifer(g, L, rng, h=8.0, R=1.7):
    limb(g, [[0, 0, -.05], [0, 0, h*.9]], [.17, .04], 6, L.c('bark_d')); lf = L.c('leaf_d')
    for k in range(7):
        t = k/7; z = h*(.14+.78*t); r = R*(1-t)**.8*rng.uniform(.95, 1.05)+.12; g.push(rotz(rng.uniform(0, 3), (0, 0, z))); g.lathe([(r*.86, -.03), (r, .06), (r*.62, h*.075), (r*.20, h*.17)], (0, 0, 0), 11, lf, prof_smooth=60); g.pop()
        m = 9; a = np.arange(m)*TAU/m+rng.uniform(0, 1); C = np.stack([r*.93*np.cos(a), r*.93*np.sin(a), np.full(m, z+.02)], 1); N = np.stack([np.cos(a), np.sin(a), np.full(m, .5)], 1); N /= np.linalg.norm(N, axis=1, keepdims=True); cards(g, C, N, .8*(1-t*.55), L.k('leaf1'), rng, .25, .3)


def bush(g, L, rng, x, y, z, r=.6, sq=.8, n=13, kinds=('bush',), core='leaf_d'):
    """花坛里的灌木。"""
    c = np.array([x, y, z+r*sq*.45]); puff(g, L, rng, c, r, sq, c-[0, 0, r*.6], kinds, n, r*1.25, L.c(core), .16, .2, floor=-.25)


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
    """紫藤架：木柱、纵横木梁、顶上一层叶、垂下来的花穗。"""
    w, wd = L.c('oak'), L.c('oak_d'); xs = np.linspace(x0+.25, x1-.25, max(2, round((x1-x0)/2.7)+1))
    for x in xs:
        for y in (y0+.2, y1-.2): g.box((x-.1, y-.1, z), (x+.1, y+.1, z+h), w, bevel=.015, skip='zZ'); g.box((x-.17, y-.17, z), (x+.17, y+.17, z+.22), L.t('plain', 3), bevel=.03, skip='z')
        g.box((x-.07, y0-.35, z+h), (x+.07, y1+.35, z+h+.2), wd, bevel=.015, skip='')
        for y, s in ((y0+.2, 1), (y1-.2, -1)): g.bar((x, y, z+h-.55), (x, y+s*.5, z+h+.02), .09, wd)
    for y in (y0+.2, y1-.2): g.box((x0-.3, y-.06, z+h-.18), (x1+.3, y+.06, z+h-.002), w, bevel=.015, skip='')
    for y in np.arange(y0-.25, y1+.3, .42): g.box((x0-.5, y-.035, z+h+.195), (x1+.5, y+.035, z+h+.3), w, bevel=.01, skip='')
    limb(g, curve([x0+.55, y0+.5, z-.02], [x0+.5, y0+.35, z+h+.2], (.25, .15, 0), 7, rng, .04), np.linspace(.16, .08, 7), 7, L.c('bark'), rng, .15); limb(g, curve([x1-.55, y1-.5, z-.02], [x1-.5, y1-.35, z+h+.2], (-.25, -.1, 0), 7, rng, .04), np.linspace(.14, .07, 7), 7, L.c('bark'), rng, .15)
    m = int((x1-x0)*(y1-y0)*3.0); C = np.stack([rng.uniform(x0-.3, x1+.3, m), rng.uniform(y0-.4, y1+.4, m), z+h+.36+rng.uniform(-.06, .22, m)], 1); N = np.stack([rng.normal(0, .25, m), rng.normal(0, .25, m), np.ones(m)], 1); N /= np.linalg.norm(N, axis=1, keepdims=True); cards(g, C, N, rng.uniform(.8, 1.15, m), L.k('leaf0'), rng, .25, .22)
    m = int((x1-x0)*(y1-y0)*2.7); px, py = rng.uniform(x0, x1, m), rng.uniform(y0-.1, y1+.1, m); l = rng.uniform(.55, 1.05, m)
    for k in (0, 1):
        a = rng.uniform(0, math.pi, m) if k == 0 else a+math.pi/2; dx, dy = np.cos(a)*l*.225, np.sin(a)*l*.225; t = np.full(m, z+h+.24); Q = np.stack([np.stack([px-dx, py-dy, t-l], 1), np.stack([px+dx, py+dy, t-l], 1), np.stack([px+dx, py+dy, t], 1), np.stack([px-dx, py-dy, t], 1)], 1); n = np.tile(np.array([0, -.5, .86]), (m, 4, 1)); g.quads(Q, L.k('wist'), N=n, g=np.tile([.6, .6, .05, .05], (m, 1)))
