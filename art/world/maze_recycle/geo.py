"""几何底层：平面区域布尔（约束三角剖分）、墙线提取、低面数积木。坐标用 Blender：x 东、y 北、z 上。"""
import bpy, math, numpy as np
from collections import defaultdict
from mathutils.geometry import delaunay_2d_cdt, tessellate_polygon
from mathutils import Vector
import plan as P

# ═════════════════════════ 平面区域 ═════════════════════════
def offset_poly(poly, d):
    """凸多边形外扩 d。"""
    if abs(d) < 1e-9: return list(poly)
    n = len(poly); A = sum(poly[i][0]*poly[(i+1) % n][1]-poly[(i+1) % n][0]*poly[i][1] for i in range(n))
    if A < 0: poly = poly[::-1]
    out = []
    for i in range(n):
        a, b, c = poly[i-1], poly[i], poly[(i+1) % n]
        n1 = np.array([b[1]-a[1], a[0]-b[0]], float); n1 /= np.linalg.norm(n1)
        n2 = np.array([c[1]-b[1], b[0]-c[0]], float); n2 /= np.linalg.norm(n2)
        m = n1+n2; m /= np.dot(m, n1)
        out.append((b[0]+m[0]*d, b[1]+m[1]*d))
    return out

def zone_of(z):
    return 1 if z < 41.2 else 2 if z < 88 else 3

INSET = {1: 0.95, 2: 0.32, 3: 0.95, 4: 0.7}

def patches(ex=0.0):
    """ex='core' 时按区外扩成墙芯用的地面；数字则统一外扩。"""
    out = []
    def exz(zone): return INSET[zone] if ex == 'core' else ex
    def rect(a, b, h, s0=None, s1=None):
        L = math.hypot(b[0]-a[0], b[1]-a[1]); u = ((b[0]-a[0])/L, (b[1]-a[1])/L); v = (-u[1], u[0])
        s0 = 0 if s0 is None else s0; s1 = L if s1 is None else s1
        p = lambda s, t: (a[0]+u[0]*s+v[0]*t, a[1]+u[1]*s+v[1]*t)
        return [p(s0, -h), p(s1, -h), p(s1, h), p(s0, h)], u, L
    rad = defaultdict(float)
    for e in P.E:
        if e['kind'] == 'room': continue
        a, b = P.N[e['a']], P.N[e['b']]; zn = e['zone'] or zone_of((a[1]+b[1])/2); h = e['w']/2+exz(zn)
        if e['kind'] in ('gap', 'bridge'):
            r, u, L = rect(a, b, e['w']/2)
            out.append(dict(poly=r, kind='bridge', y=a[2], zone=2, id=e['gate'] or 'bridge', pr=2)); c = P.CANAL; k = exz(2); h = e['w']/2+k
            for z0, z1 in ((c['z0']-2.4, c['z0']+k), (c['z1']-k, c['z1']+2.4)): out.append(dict(poly=[(a[0]-h, z0), (a[0]+h, z0), (a[0]+h, z1), (a[0]-h, z1)], kind='flat', y=a[2], zone=2, id='mouth:'+e['a'], pr=1))     # 桥头补方，切角处不留三角洞
            continue
        for q in (e['a'], e['b']): rad[q] = max(rad[q], e['w']/2)
        if e['kind'] == 'stair' and e['gate'] == 'A_StairEast':      # 东梯是活动件：地面照平地铺，台阶另做
            r, u, L = rect(a, b, h, 0, e['s'][1]); out.append(dict(poly=r, kind='flat', y=a[2], zone=zn, id=e['a'], pr=0))
            r, u, L = rect(a, b, h, e['s'][1], L); out.append(dict(poly=r, kind='flat', y=b[2], zone=zn, id=e['b'], pr=1))
        elif e['kind'] == 'stair':
            r, u, L = rect(a, b, h, 0, e['s'][0]); out.append(dict(poly=r, kind='flat', y=a[2], zone=zn, id=e['a'], pr=1))
            r, u, L = rect(a, b, h, e['s'][1], L); out.append(dict(poly=r, kind='flat', y=b[2], zone=zn, id=e['b'], pr=1))
            r, u, L = rect(a, b, h, *e['s']); A = (a[0]+u[0]*e['s'][0], a[1]+u[1]*e['s'][0])
            out.append(dict(poly=r, kind='ramp', y=a[2], y1=b[2], A=A, u=u, run=e['s'][1]-e['s'][0], zone=zn, id=e['a']+'-'+e['b'], pr=0, w=e['w'], gate=e['gate']))
        else:
            assert abs(a[2]-b[2]) < 1e-6, (e['a'], e['b'])
            r, u, L = rect(a, b, h); out.append(dict(poly=r, kind='flat', y=a[2], zone=zn, id=e['a']+'-'+e['b'], pr=1))
    for k, r in rad.items():
        x, z, y = P.N[k]; zn = zone_of(z); R = (r+exz(zn))/math.cos(math.pi/8)
        out.append(dict(poly=P.ring(x, z, R, 8, math.pi/8), kind='flat', y=y, zone=zn, id=k, pr=1))
    for r in P.ROOMS:
        out.append(dict(poly=offset_poly(r['poly'], exz(r['zone'])), kind='flat', y=r['y'], zone=r['zone'], id='room:'+r['id'], pr=1))
    c = P.CANAL; d = 0.0 if ex != 'core' else 0.0
    out.append(dict(poly=[(c['x0']-d, c['z0']-d), (c['x1']+d, c['z0']-d), (c['x1']+d, c['z1']+d), (c['x0']-d, c['z1']+d)], kind='void', y=c['water'], zone=2, id='canal', pr=3))
    return out

# 实心体顶高：先匹配先得 (x0,z0,x1,z1,高)
TOPS = [
 (-3.6, 40.0, 3.6, 42.4, 5.0),
 (-62.6, 47.4, -9.8, 49.6, 1.0), (-13.8, 49.0, -9.8, 55.2, 1.0),
 (-62.4, 70.6, -59.6, 73.4, 3.4), (-62.6, 70.6, -8.8, 73.4, 1.0), (-13.4, 64.8, -8.8, 81.0, 1.0), (-54.6, 70.0, -51.0, 88.0, 1.0), (-62.6, 78.4, -53.0, 81.4, 1.0),
 (8.8, 64.8, 13.4, 79.0, 5.0), (9.8, 42.0, 13.4, 55.2, 5.0), (35.0, 48.8, 38.6, 55.2, 5.0),
 (-13.0, 38.2, 13.4, 42.8, 6.4),
 (13.4, 38.2, 70.0, 42.6, 9.0), (-70.0, 38.2, -13.0, 42.6, 5.4),
 (13.4, 41.0, 70.0, 89.8, 9.0), (3.0, 78.4, 13.4, 89.8, 5.4), (-70.0, 86.4, -2.8, 89.6, 5.4),
 (-70.0, 41.0, -67.0, 88.0, 5.4), (-46.0, 78.4, -13.0, 81.4, 5.0),
 (53.6, 94.4, 70.0, 97.6, 9.0), (59.4, 94.4, 62.6, 104.0, 9.0), (67.6, 88.0, 70.0, 104.0, 9.6),
 (-20.4, 97.2, 20.4, 137.5, 10.6),
 (-70.0, -2.5, 70.0, 0.6, 6.6), (67.6, 0.0, 70.0, 41.0, 6.6), (-70.0, 0.0, -67.6, 38.0, 6.6),
 (67.6, 104.0, 70.0, 137.5, 7.4), (-70.0, 88.0, -67.6, 137.5, 7.4), (-70.0, 135.6, 70.0, 137.5, 7.4),
]
def top_at(x, z):
    for x0, z0, x1, z1, h in TOPS:
        if x0 <= x <= x1 and z0 <= z <= z1: return h
    return 5.0 if z < 88 else 5.2

def height(p, x, z):
    if p['kind'] == 'ramp':
        s = ((x-p['A'][0])*p['u'][0]+(z-p['A'][1])*p['u'][1])/p['run']
        return p['y']+(p['y1']-p['y'])*min(1, max(0, s))
    return p['y']

class Region:
    """三角剖分后的平面：每个三角形归到一个地块或实心。"""
    def __init__(self, ps, grid=None, tops=True, bbox=P.FOOT, cuts=()):
        vs, es, fs = [], [], []
        def add(poly): fs.append(list(range(len(vs), len(vs)+len(poly)))); vs.extend(Vector(q) for q in poly)
        x0, z0, x1, z1 = bbox
        add([(x0, z0), (x1, z0), (x1, z1), (x0, z1)])
        for p in ps:
            q = p['poly']
            if sum(q[i][0]*q[(i+1) % len(q)][1]-q[(i+1) % len(q)][0]*q[i][1] for i in range(len(q))) < 0: q = q[::-1]
            add(q)
        def line(a, b): es.append((len(vs), len(vs)+1)); vs.extend((Vector(a), Vector(b)))
        for a, b in cuts: line(a, b)                         # 额外的剖分线：不改归属，只给顶点色多几个采样点
        if tops:
            for a0, b0, a1, b1, h in TOPS:
                a0, a1, b0, b1 = max(a0, x0), min(a1, x1), max(b0, z0), min(b1, z1)
                for a, b in (((a0, b0), (a1, b0)), ((a1, b0), (a1, b1)), ((a1, b1), (a0, b1)), ((a0, b1), (a0, b0))): line(a, b)
        if grid:
            for v in np.arange(math.ceil(x0/grid)*grid, x1, grid): line((v, z0), (v, z1))
            for v in np.arange(math.ceil(z0/grid)*grid, z1, grid): line((x0, v), (x1, v))
        V, _, F, _, _, OF = delaunay_2d_cdt(vs, es, fs, 1, 1e-4, True)
        self.V = np.array([(v.x, v.y) for v in V]); self.F = []; self.C = []; self.ps = ps
        for f, o in zip(F, OF):
            a, b, c = (self.V[i] for i in f); ar = (b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
            if abs(ar) < 1e-6 or not o: continue
            if ar < 0: f = f[::-1]
            cand = [i-1 for i in o if i > 0]
            self.F.append(tuple(f)); self.C.append(min(cand, key=lambda i: (ps[i]['pr'], ps[i]['y'])) if cand else -1)
        self.edge = defaultdict(list)
        for t, f in enumerate(self.F):
            for i in range(3): self.edge[(f[i], f[(i+1) % 3])].append(t)
        self.top = {}
        for t, f in enumerate(self.F):
            if self.C[t] < 0:
                c = self.V[list(f)].mean(0); self.top[t] = top_at(*c)
    def kind(self, t): return 'solid' if self.C[t] < 0 else self.ps[self.C[t]]['kind']
    def boundary(self, inner, outer):
        """返回有向边 (i,j,内三角形,外三角形)，内三角形在边左侧。"""
        out = []
        for (i, j), ts in self.edge.items():
            o = self.edge.get((j, i))
            if not o: continue
            a, b = ts[0], o[0]
            if self.kind(a) in inner and self.kind(b) in outer: out.append((i, j, a, b))
        return out

def outline(ex, outer=('solid', 'void', 'bridge')):
    """走道缩进 ex 以后的轮廓线段，拿来当地面的剖分线，墙脚的阴影才收得紧。"""
    R = Region(patches(ex), tops=False); return [(R.V[i], R.V[j]) for i, j, a, b in R.boundary(('flat',), outer)]

def runs(R, inner=('flat', 'ramp'), outer=('solid',)):
    """把墙边连成段。每段从人看墙的左端到右端：p0→p1，n 指向走道。"""
    seg = []
    for i, j, a, b in R.boundary(inner, outer):      # 走道在 i→j 左侧，所以人看墙是从 j 到 i
        pa = R.ps[R.C[a]]; p, q = R.V[j], R.V[i]
        hp, hq = height(pa, *p), height(pa, *q)
        seg.append(dict(i=j, j=i, y0=hp, y1=hq, top=R.top.get(b, 0.0), zone=pa['zone'], pid=pa['id'], ramp=pa['kind'] == 'ramp'))
    by = defaultdict(list)
    for k, s in enumerate(seg): by[s['i']].append(k)
    def d(s): v = R.V[s['j']]-R.V[s['i']]; return v/np.linalg.norm(v)
    nxt = {}
    for k, s in enumerate(seg):
        c = by.get(s['j'], [])
        if not c: continue
        dk = d(s)
        nxt[k] = min(c, key=lambda m: -np.dot(dk, d(seg[m])) if len(c) > 1 else 0)
    prev = defaultdict(list)
    for a, b in nxt.items(): prev[b].append(a)
    same = lambda a, b: np.dot(d(a), d(b)) > 0.9995 and a['ramp'] == b['ramp'] and abs(a['top']-b['top']) < 1e-6 and a['zone'] == b['zone'] and (a['ramp'] or abs(a['y0']-b['y0']) < 1e-6)
    start = [k for k in range(len(seg)) if not (prev[k] and same(seg[prev[k][0]], seg[k]))]
    out, used, last = [], set(), {}
    for k0 in start:
        ks = [k0]
        while ks[-1] in nxt and nxt[ks[-1]] not in ks and same(seg[ks[-1]], seg[nxt[ks[-1]]]): ks.append(nxt[ks[-1]])
        used.update(ks); a, b = seg[ks[0]], seg[ks[-1]]
        p0, p1 = R.V[a['i']].copy(), R.V[b['j']].copy(); L = float(np.linalg.norm(p1-p0)); u = (p1-p0)/L
        r = dict(p0=p0, p1=p1, L=L, d=u, n=np.array([u[1], -u[0]]), y0=a['y0'], y1=b['y1'], top=a['top'], zone=a['zone'], pid=a['pid'], ramp=a['ramp'], cl=0, cr=0)
        last[ks[-1]] = len(out); last[('s', ks[0])] = len(out); out.append(r)
    for k, m in nxt.items():
        if k in last and ('s', m) in last:
            a, b = out[last[k]], out[last[('s', m)]]
            c = a['d'][0]*b['d'][1]-a['d'][1]*b['d'][0]; ang = math.degrees(math.atan2(c, float(np.dot(a['d'], b['d']))))
            a['cr'] = ang; b['cl'] = ang                      # 正 = 墙角凸向走道
    return out

# ═════════════════════════ 网格积木 ═════════════════════════
MATS = ['M_Floor', 'M_Trim', 'M_Bale', 'M_Junk', 'M_Paint', 'M_Screen', 'M_Lamp', 'M_Glass', 'M_Bubble', 'M_Decal', 'M_Sludge']
MI = {m: i for i, m in enumerate(MATS)}

class Part:
    __slots__ = ('v', 'f', 'uv', 'm', 's', 'g', 'b')
    def __init__(self, v, f, uv, m, s, g=None, b=0.0):
        self.v = np.asarray(v, float).reshape(-1, 3); self.f = np.asarray(f, int).reshape(-1, 3); k = len(self.f)
        self.uv = np.asarray(uv, float).reshape(k, 3, 2)
        self.m = np.full(k, m, int) if np.isscalar(m) else np.asarray(m, int)
        self.s = np.full(k, s, bool) if np.isscalar(s) else np.asarray(s, bool)
        self.g = np.zeros(len(self.v)) if g is None else np.asarray(g, float)
        self.b = np.full(k, b, float) if np.isscalar(b) else np.asarray(b, float)
    def xf(self, M):
        M = np.asarray(M, float); v = self.v@M[:3, :3].T+M[:3, 3]; f, uv = self.f, self.uv
        if np.linalg.det(M[:3, :3]) < 0: f = f[:, ::-1]; uv = uv[:, ::-1]
        return Part(v, f, uv, self.m, self.s, self.g, self.b)
    def at(self, x=0, y=0, z=0, rz=0, rx=0, ry=0, s=1): return self.xf(mat(x, y, z, rz, rx, ry, s))
    def tag(self, b): self.b = np.where(self.b >= 9, b+10., float(b)); return self
    def solid(self): k = self.b < 9; return Part(self.v, self.f[k], self.uv[k], self.m[k], self.s[k], self.g, self.b[k])      # 去掉补的面
    def sway(self, g): self.g = np.full(len(self.v), g, float) if np.isscalar(g) else np.asarray(g, float); return self
    @property
    def tris(self): return len(self.f)

def join(ps):
    ps = [p for p in ps if p is not None and len(p.f)]
    if not ps: return Part(np.zeros((0, 3)), np.zeros((0, 3)), np.zeros((0, 3, 2)), 0, False)
    o = np.cumsum([0]+[len(p.v) for p in ps])
    r = Part(np.concatenate([p.v for p in ps]), np.concatenate([p.f+o[i] for i, p in enumerate(ps)]), np.concatenate([p.uv for p in ps]),
             np.concatenate([p.m for p in ps]), np.concatenate([p.s for p in ps]), np.concatenate([p.g for p in ps]), np.concatenate([p.b for p in ps]))
    return r

def mat(x=0, y=0, z=0, rz=0, rx=0, ry=0, s=1):
    """先绕 X、再绕 Y、再绕 Z（角度制），再平移。"""
    a, b, c = (math.radians(q) for q in (rx, ry, rz))
    X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    M = np.eye(4); M[:3, :3] = Z@Y@X@(np.diag(s) if np.ndim(s) else np.eye(3)*s); M[:3, 3] = (x, y, z); return M

def frame(o, right, fwd_in, up=(0, 0, 1)):
    M = np.eye(4); M[:3, 0] = right; M[:3, 1] = fwd_in; M[:3, 2] = up; M[:3, 3] = o; return M

# 皮肤：给一个面返回 (材质, 四角 uv)。a 是人看这个面时从左到右 0..1，c 是从下到上 0..1，w/h 是米。
class Skin:
    def __init__(self, mat, rect, mode='fit', ppm=None, flip=False, shift=0.0):
        self.m = MI[mat]; self.r = rect; self.mode = mode; self.ppm = ppm; self.flip = flip; self.shift = shift; self.rows = 0.0       # rows：带高（米），面比它高很多就分行
    def uv(self, a, c, w=1.0, h=1.0, s0=0.0, t0=0.0):
        u0, v0, u1, v1 = self.r
        if self.mode == 'band':                              # u 按米平铺，v 占满色带
            u = (s0+a*w)*self.ppm+self.shift; v = v0+(v1-v0)*c
        elif self.mode == 'metre':                           # 两向按米，色带内从下往上取
            u = (s0+a*w)*self.ppm+self.shift; v = v0+np.clip((t0+c*h)*self.ppm, 0, v1-v0)
        else:
            aa = 1-a if self.flip else a
            u = u0+(u1-u0)*aa; v = v0+(v1-v0)*c
        return np.stack(np.broadcast_arrays(u, v), -1)

def quad(p, skin, smooth=False, w=None, h=None, b=0.0, s0=0.0, t0=0.0):
    """p = 左下、右下、右上、左上（从外面看）。"""
    p = np.asarray(p, float)
    if w is None: w = np.linalg.norm(p[1]-p[0])
    if h is None: h = np.linalg.norm(p[3]-p[0])
    if skin.rows and h > 1.55*skin.rows:
        n = int(round(h/skin.rows)); k = Skin.__new__(Skin); k.__dict__.update(skin.__dict__, rows=0.0); g = lambda t: (p[0]+(p[3]-p[0])*t, p[1]+(p[2]-p[1])*t)
        return join([quad([g(i/n)[0], g(i/n)[1], g((i+1)/n)[1], g((i+1)/n)[0]], k, smooth, w, h/n, b, s0, t0) for i in range(n)])
    if skin.rows and h < .6*skin.rows: k = Skin.__new__(Skin); k.__dict__.update(skin.__dict__, rows=0.0, mode='metre'); skin = k          # 窄条只取色带下沿那一截，不压扁
    U = skin.uv(np.array([0, 1, 1, 0.]), np.array([0, 0, 1, 1.]), w, h, s0, t0)
    return Part(p, [[0, 1, 2], [0, 2, 3]], [U[[0, 1, 2]], U[[0, 2, 3]]], skin.m, smooth, b=b)

def gridquad(p, skin, nx, ny, smooth=False, bulge=0.0, w=None, h=None, b=0.0):
    p = np.asarray(p, float); a, c = np.meshgrid(np.linspace(0, 1, nx+1), np.linspace(0, 1, ny+1)); a = a.ravel(); c = c.ravel()
    v = (1-a)[:, None]*(1-c)[:, None]*p[0]+a[:, None]*(1-c)[:, None]*p[1]+a[:, None]*c[:, None]*p[2]+(1-a)[:, None]*c[:, None]*p[3]
    n = np.cross(p[1]-p[0], p[3]-p[0]); n /= np.linalg.norm(n)
    if bulge: v = v+n*(bulge*(1-(2*a-1)**2)*(1-(2*c-1)**2))[:, None]
    if w is None: w = np.linalg.norm(p[1]-p[0])
    if h is None: h = np.linalg.norm(p[3]-p[0])
    U = skin.uv(a, c, w, h); i = np.arange((nx+1)*(ny+1)).reshape(ny+1, nx+1)
    f = np.concatenate([np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 3)])
    return Part(v, f, U[f], skin.m, smooth, b=b)

def box(sx, sy, sz, skin, edge=None, b=0.03, skip='d', base=True, front=None, top=None, back=None, left=None, right=None, bottom=None, rnd=0.0, s0=0.0):
    """倒角盒。局部：x 居中，y 从 0（正面，朝 -y）到 sy，z 从 0 起；base=False 时三向居中。skip 里的字母不生成：f 前 k 后 l 左 r 右 u 上 d 下；大写只去掉面、留住倒角。"""
    x0, x1, y0, y1, z0, z1 = -sx/2, sx/2, 0.0, sy, 0.0, sz
    if not base: y0, y1, z0, z1 = -sy/2, sy/2, -sz/2, sz/2
    b = min(b, sx*0.45, sy*0.45, sz*0.45); bd = 0.0 if 'd' in skip else b; bk = 0.0 if 'k' in skip else b
    edge = edge or skin; X = (x0, x1); Y = (y0, y1); Z = (z0, z1)
    # 八个角各三个点：分别属于 x、y、z 面
    def c(i, j, k, ax):
        dx = b*(1 if i == 0 else -1); dy = (b if j == 0 else -bk); dz = (bd if k == 0 else -b)
        q = [X[i], Y[j], Z[k]]
        if ax != 0: q[0] += dx
        if ax != 1: q[1] += dy
        if ax != 2: q[2] += dz
        return q
    F = {'f': ([c(0, 0, 0, 1), c(1, 0, 0, 1), c(1, 0, 1, 1), c(0, 0, 1, 1)], front), 'k': ([c(1, 1, 0, 1), c(0, 1, 0, 1), c(0, 1, 1, 1), c(1, 1, 1, 1)], back),
         'l': ([c(0, 1, 0, 0), c(0, 0, 0, 0), c(0, 0, 1, 0), c(0, 1, 1, 0)], left), 'r': ([c(1, 0, 0, 0), c(1, 1, 0, 0), c(1, 1, 1, 0), c(1, 0, 1, 0)], right),
         'u': ([c(0, 0, 1, 2), c(1, 0, 1, 2), c(1, 1, 1, 2), c(0, 1, 1, 2)], top), 'd': ([c(0, 1, 0, 2), c(1, 1, 0, 2), c(1, 0, 0, 2), c(0, 0, 0, 2)], bottom)}
    out = [quad(p, sk or skin, b=rnd, s0=s0) for k, (p, sk) in F.items() if k not in skip and k.upper() not in skip]
    if b > 0:
        for k in (0, 1):                                      # 水平棱
            u = 'd' if k == 0 else 'u'
            for j in (0, 1):
                p, q = c(0, j, k, 1), c(1, j, k, 1); r, s = c(1, j, k, 2), c(0, j, k, 2)
                w = [p, q, r, s] if (j == 0) == (k == 1) else [q, p, s, r]
                if not (('d' in skip and k == 0) or ('k' in skip and j == 1) or ('f' in skip and j == 0) or (u in skip)): out.append(quad(w, edge, b=rnd))
            for i in (0, 1):
                p, q = c(i, 0, k, 0), c(i, 1, k, 0); r, s = c(i, 1, k, 2), c(i, 0, k, 2)
                w = [p, q, r, s] if (i == 1) == (k == 1) else [q, p, s, r]
                if not (('d' in skip and k == 0) or (('l', 'r')[i] in skip) or (u in skip)): out.append(quad(w, edge, b=rnd))
        for i in (0, 1):                                      # 竖棱
            for j in (0, 1):
                p, q = c(i, j, 0, 0), c(i, j, 1, 0); r, s = c(i, j, 1, 1), c(i, j, 0, 1)
                w = [s, p, q, r] if (i == 1) == (j == 0) else [p, s, r, q]
                if not (('k' in skip and j == 1) or ('f' in skip and j == 0) or (('l', 'r')[i] in skip)): out.append(quad(w, edge, b=rnd))
        for i in (0, 1):
            for j in (0, 1):
                for k in (0, 1):
                    if ('d' in skip and k == 0) or ('k' in skip and j == 1) or ('u' in skip and k == 1) or ('f' in skip and j == 0) or (('l', 'r')[i] in skip): continue
                    a = [c(i, j, k, 0), c(i, j, k, 1), c(i, j, k, 2)]
                    if (i+j+k) % 2 == 0: a = a[::-1]
                    U = edge.uv(np.array([.4, .6, .5]), np.array([.4, .4, .6]), .1, .1)
                    out.append(Part(a, [[0, 1, 2]], [U], edge.m, False, b=rnd))
    # 省掉的面照样补一块平的（b 加 10 作记号）：看不看得见由 build 去量，看不见的统一剔。带 ! 的盒子自己收过口，不补
    if '!' not in skip:
        ij = lambda i, j, k: not ('k' in skip and j == 1 or 'f' in skip and j == 0 or 'lr'[i] in skip); ik = lambda i, j, k: not ('du'[k] in skip or 'lr'[i] in skip); jk = lambda i, j, k: not ('du'[k] in skip or 'k' in skip and j == 1 or 'f' in skip and j == 0)
        for s_, cs, cut in (('d', ((0, 1, 0), (1, 1, 0), (1, 0, 0), (0, 0, 0)), ij), ('u', ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)), ij), ('k', ((1, 1, 0), (0, 1, 0), (0, 1, 1), (1, 1, 1)), ik), ('l', ((0, 1, 0), (0, 0, 0), (0, 0, 1), (0, 1, 1)), jk), ('r', ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)), jk)):
            if s_ not in skip: continue
            q = [np.array((X[i], Y[j], Z[k])) for i, j, k in cs]; o = []
            for n_ in range(4):
                if b > .045 and cut(*cs[n_]): o += [q[n_]+(w-q[n_])*(b/np.linalg.norm(w-q[n_])) for w in (q[n_-1], q[(n_+1) % 4])]
                else: o.append(q[n_])
            o += o[-1:]*(len(o) % 2); out += [quad([o[0], o[t], o[t+1], o[t+2]], edge, b=rnd+10) for t in range(1, len(o)-2, 2)]
    r = join(out); return clean(r)

def clean(p):
    a, b, c = p.v[p.f[:, 0]], p.v[p.f[:, 1]], p.v[p.f[:, 2]]; ar = np.linalg.norm(np.cross(b-a, c-a), axis=1); k = ar > 1e-7
    if k.all(): return p
    return Part(p.v, p.f[k], p.uv[k], p.m[k], p.s[k], p.g, p.b[k])

def tube(path, r, seg, skin, cap=False, closed=False, s0=0.0, phase=0.0, smooth=True, capskin=None, g=None, up=None):
    """沿折线扫圆管。r 可逐点。皮肤 band：u 沿长度，v 绕圈。"""
    p = np.asarray(path, float); n = len(p); r = np.full(n, r, float) if np.isscalar(r) else np.asarray(r, float)
    if closed: t = np.roll(p, -1, 0)-np.roll(p, 1, 0)
    else: t = np.gradient(p, axis=0)
    for i in range(1, n):                                    # 重复点没有方向，沿用前一段的
        if np.linalg.norm(t[i]) < 1e-9: t[i] = t[i-1]
    t /= np.linalg.norm(t, axis=1)[:, None]+1e-12
    ref = np.array(up if up is not None else ((0, 0, 1.) if abs(t[0][2]) < 0.9 else (1., 0, 0)), float); N = np.zeros_like(p); B = np.zeros_like(p)
    x = ref-t[0]*np.dot(ref, t[0]); x /= np.linalg.norm(x)
    for i in range(n):
        x = x-t[i]*np.dot(x, t[i]); x /= np.linalg.norm(x)+1e-12; N[i] = x; B[i] = np.cross(t[i], x)
    if closed:                                               # 把扭转摊平
        x = N[-1]-t[0]*np.dot(N[-1], t[0]); x /= np.linalg.norm(x)
        a = math.atan2(np.dot(np.cross(N[0], x), t[0]), np.dot(N[0], x))
        for i in range(n):
            q = -a*i/n; N[i], B[i] = N[i]*math.cos(q)+B[i]*math.sin(q), -N[i]*math.sin(q)+B[i]*math.cos(q)
    a = np.linspace(0, 2*math.pi, seg+1)+phase; ca, sa = np.cos(a), np.sin(a)
    m = n+1 if closed else n; idx = np.arange(m) % n
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p[idx], axis=0), axis=1))])+s0
    V = (p[idx][:, None]+r[idx][:, None, None]*(N[idx][:, None]*ca[None, :seg, None]+B[idx][:, None]*sa[None, :seg, None]))[:n].reshape(-1, 3)
    i, j = np.meshgrid(np.arange(m-1), np.arange(seg), indexing='ij'); i = i.ravel(); j = j.ravel(); q = lambda a_, b_: (a_ % n)*seg+b_ % seg
    f = np.stack([np.stack([q(i, j), q(i, j+1), q(i+1, j+1)], -1), np.stack([q(i, j), q(i+1, j+1), q(i+1, j)], -1)], 1).reshape(-1, 3)
    L = d[-1] if d[-1] > 0 else 1
    def U(a_, b_):
        if skin.mode == 'fit': return skin.uv(d[a_]/L, b_/seg)
        return skin.uv(d[a_], b_/seg)
    uv = np.stack([np.stack([U(i, j), U(i, j+1), U(i+1, j+1)], 1), np.stack([U(i, j), U(i+1, j+1), U(i+1, j)], 1)], 1).reshape(-1, 3, 2)
    gg = None if g is None else np.repeat(np.asarray(g, float), seg)
    parts = [Part(V, f, uv, skin.m, smooth, g=gg)]
    if cap and not closed:
        cs = capskin or skin
        for e, sg in ((0, -1), (n-1, 1)):
            ring_ = V[e*seg:(e+1)*seg]; k = np.arange(1, seg-1); fc = np.stack([np.zeros_like(k), k, k+1], -1)
            if sg < 0: fc = fc[:, ::-1]
            c2 = np.stack([.5+.45*ca[:seg], .5+.45*sa[:seg]], -1); uu = cs.uv(c2[:, 0], c2[:, 1]) if cs.mode == 'fit' else cs.uv(c2[:, 0]*.2, c2[:, 1])
            parts.append(Part(ring_, fc, uu[fc], cs.m, False, g=None if g is None else np.full(seg, g[e])))
    return join(parts)

def lathe(prof, seg, skins, a0=0.0, a1=360.0, smooth=True, us=1.0):
    """旋转体。prof=[(半径,z)] 从下往上（外壁）。skins 单个或逐段。"""
    prof = np.asarray(prof, float); full = abs(a1-a0-360) < 1e-6; a = np.radians(np.linspace(a0, a1, seg+1)); k = seg if full else seg+1
    out = []
    for s in range(len(prof)-1):
        sk = skins[s] if isinstance(skins, (list, tuple)) else skins
        if sk is None: continue
        (r0, z0), (r1, z1) = prof[s], prof[s+1]
        if abs(r0-r1)+abs(z0-z1) < 1e-9: continue
        V = np.concatenate([np.stack([r0*np.cos(a[:k]), r0*np.sin(a[:k]), np.full(k, z0)], -1), np.stack([r1*np.cos(a[:k]), r1*np.sin(a[:k]), np.full(k, z1)], -1)])
        j = np.arange(seg); j1 = (j+1) % k; f = np.concatenate([np.stack([j, j1, k+j1], -1), np.stack([j, k+j1, k+j], -1)])
        R = max(r0, r1); W_ = R*math.radians(a1-a0)
        if sk.mode == 'fit': u0, u1 = (j/seg*us) % 1.0, (j/seg*us) % 1.0+us/seg
        else: u0, u1 = j/seg*W_, (j+1)/seg*W_
        U = lambda u, c: sk.uv(u, np.full(seg, float(c)))
        uv = np.concatenate([np.stack([U(u0, 0), U(u1, 0), U(u1, 1)], 1), np.stack([U(u0, 0), U(u1, 1), U(u0, 1)], 1)])
        out.append(clean(Part(V, f, uv, sk.m, smooth)))
    return join(out)

def disc(r, z, seg, skin, r0=0.0, up=True, a0=0.0):
    a = np.linspace(0, 2*math.pi, seg, endpoint=False)+a0; o = np.stack([r*np.cos(a), r*np.sin(a), np.full(seg, z)], -1)
    U = skin.uv(.5+.5*np.cos(a), .5+.5*np.sin(a), 1, 1) if skin.mode == 'fit' else skin.uv(.05*np.cos(a), .5+.4*np.sin(a))
    if r0 <= 0:
        k = np.arange(1, seg-1); f = np.stack([np.zeros_like(k), k, k+1], -1); v = o; uv = U[f]
    else:
        i_ = np.stack([r0*np.cos(a), r0*np.sin(a), np.full(seg, z)], -1); v = np.concatenate([o, i_]); j = np.arange(seg); j1 = (j+1) % seg
        f = np.concatenate([np.stack([j, j1, seg+j1], -1), np.stack([j, seg+j1, seg+j], -1)]); q = r0/r
        U2 = skin.uv(.5+.5*q*np.cos(a), .5+.5*q*np.sin(a), 1, 1) if skin.mode == 'fit' else skin.uv(.05*np.cos(a), .5+.4*q*np.sin(a)); uv = np.concatenate([U, U2])[f]
    if not up: f = f[:, ::-1]; uv = uv[:, ::-1]
    return Part(v, f, uv, skin.m, False)

def prism(poly, z0, z1, side, top=None, bottom=None, holes=()):
    """水平多边形挤出。poly 逆时针 (x,y)。top/bottom 皮肤按包围盒贴。"""
    loops = [np.asarray(poly, float)]+[np.asarray(h, float) for h in holes]; out = []
    ar = lambda q: sum(q[i][0]*q[(i+1) % len(q)][1]-q[(i+1) % len(q)][0]*q[i][1] for i in range(len(q)))
    loops = [q if (ar(q) > 0) == (k == 0) else q[::-1] for k, q in enumerate(loops)]
    if side is not None:
        for q in loops:
            for i in range(len(q)):
                a, b = q[i], q[(i+1) % len(q)]; out.append(quad([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], side))
    al = np.concatenate(loops); lo, hi = al.min(0), al.max(0); t = tessellate_polygon([[Vector((x, y, 0)) for x, y in q] for q in loops])
    for sk, z, up in ((top, z1, True), (bottom, z0, False)):
        if sk is None: continue
        ab = (al-lo)/(hi-lo); U = sk.uv(ab[:, 0], ab[:, 1], *(hi-lo)); f = []
        for a, b, c in t:
            s = (al[b][0]-al[a][0])*(al[c][1]-al[a][1])-(al[c][0]-al[a][0])*(al[b][1]-al[a][1])
            if abs(s) < 1e-9: continue
            f.append((a, b, c) if (s > 0) == up else (a, c, b))
        f = np.array(f); out.append(Part(np.concatenate([al, np.full((len(al), 1), z)], 1), f, U[f], sk.m, False))
    return join(out)

def upright(p, depth0=0.0):
    """把水平放的 prism 立起来：x 不变，原来的 y 变成高，原来的 z（厚度）变成朝 -y 的正面。"""
    M = np.eye(4); M[:3, :3] = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]); M[1, 3] = depth0; return p.xf(M)

def spline(pts, n):
    """过点的 Catmull-Rom 曲线，返回 n 个点（近似等弧长）。"""
    p = np.asarray(pts, float); q = np.concatenate([[2*p[0]-p[1]], p, [2*p[-1]-p[-2]]]); out = []
    for i in range(1, len(q)-2):
        t = np.linspace(0, 1, 12, endpoint=False)[:, None]; a, b, c, d = q[i-1], q[i], q[i+1], q[i+2]
        out.append(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t**2+(-a+3*b-3*c+d)*t**3))
    s = np.concatenate(out+[p[-1:]]); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(s, axis=0), axis=1))]); u = np.linspace(0, L[-1], n)
    return np.stack([np.interp(u, L, s[:, k]) for k in range(p.shape[1])], -1)

def elbow(pts, r, k=5):
    """折线圆角：每个内点换成半径 r 的弧（k 段）。"""
    p = [np.asarray(q, float) for q in pts]; out = [p[0]]
    for a, b, c in zip(p, p[1:], p[2:]):
        u, v = a-b, c-b; lu, lv = np.linalg.norm(u), np.linalg.norm(v); u /= lu; v /= lv; ang = math.acos(np.clip(np.dot(u, v), -1, 1))
        if math.pi-ang < 0.05: out.append(b); continue
        t = min(r/math.tan(ang/2), lu*.49, lv*.49); rr = t*math.tan(ang/2); o = b+(u+v)/np.linalg.norm(u+v)*(rr/math.sin(ang/2)); s, e = b+u*t-o, b+v*t-o
        w = math.acos(np.clip(np.dot(s, e)/rr**2, -1, 1))
        for i in range(k+1):
            q = i/k; out.append(o+(s*math.sin((1-q)*w)+e*math.sin(q*w))/math.sin(w))
    out.append(p[-1]); return np.array(out)

def sag(a, b, drop, n=8):
    a, b = np.asarray(a, float), np.asarray(b, float); t = np.linspace(0, 1, n)[:, None]; q = a+(b-a)*t; q[:, 2] -= (4*drop*t*(1-t))[:, 0]; return q
