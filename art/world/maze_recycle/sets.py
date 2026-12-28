"""布景：墙芯地面、楼梯、运河、闸门、桥、地标和活动件。坐标用 Blender（x 东、y 北、z 上）。"""
from dress import *
from geo import patches, Region, runs, height, outline, INSET

BED = -5.9
WATER = PL.CANAL['water']
def rz(yaw): return 180-yaw
def at(p, x, y, z, yaw): return p.at(x, y, z, rz(yaw))
def outward(p):
    a, b, c = (p.v[p.f[:, i]] for i in range(3))
    if np.einsum('ij,ij->i', a-p.v.mean(0), np.cross(b-a, c-a)).sum() < 0: p.f = p.f[:, ::-1]; p.uv = p.uv[:, ::-1]
    return p

class Scene:
    def __init__(s): s.st = []; s.mv = {}; s.lamps = []; s.col = {}; s.block = []; s.sounds = []; s.deca = []
    def add(s, *ps): s.st += [p for p in ps if p is not None and len(p.f)]
    def mover(s, name, part, o, kind, axis, amount, sec, on, col=None, ao=0, **ex):
        """axis/amount 用 Blender 说法；静止姿势就是 FBX 姿势。col 是碰撞盒列表 (cx,cy,z0,sx,sy,sz,rz)。"""
        s.mv[name] = dict(part=part.solid(), o=np.array(o, float), kind=kind, axis=np.array(axis, float), amount=amount, sec=sec, on=on, ao=ao, ex=ex)
        if col is not None: s.col[name] = col
    def lamp(s, x, y, z, c='#FFB868', r=8, k='indoor'): s.lamps.append((x, y, z, c, r, k))
    def solid(s, x, y, r, h=7.0, z=0.0): s.block.append((x, y, r, z, h))

def inside(poly, x, y):
    n = len(poly); sg = None
    for i in range(n):
        a, b = poly[i], poly[(i+1) % n]; c = (b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0])
        if abs(c) < 1e-9: continue
        if sg is None: sg = c > 0
        elif (c > 0) != sg: return False
    return True
_PC = None
def solid_top(x, y, m=.0):
    """这一点是实心就返回顶高，否则 None。"""
    global _PC
    if _PC is None: _PC = patches('core')
    for dx, dy in ((0, 0), (m, 0), (-m, 0), (0, m), (0, -m)) if m else ((0, 0),):
        if any(inside(p['poly'], x+dx, y+dy) for p in _PC): return None
    return top_at(x, y)
from geo import top_at

# ═════════════════════════ 地面和墙芯 ═════════════════════════
def merge(seg):
    """首尾相接、同向、同高的竖面并成一段。"""
    key = lambda v: (round(float(v[0]), 3), round(float(v[1]), 3)); by = {}
    for s in seg: by.setdefault(key(s['p']), []).append(s)
    def fits(a, b):
        if a['kd'] != b['kd'] or a['zn'] != b['zn'] or np.dot(a['d'], b['d']) < .99999: return False
        return all(abs(a[k][1]-b[k][0]) < 1e-4 and abs((a[k][1]-a[k][0])/a['L']-(b[k][1]-b[k][0])/b['L']) < 1e-3 for k in 'lh')
    used, out = set(), []; ends = {}
    for s in seg: ends.setdefault(key(s['q']), []).append(s)
    for s in seg:
        if id(s) in used or any(fits(e, s) for e in ends.get(key(s['p']), []) if e is not s): continue
        c = dict(s); used.add(id(s)); cur = s
        while True:
            n = next((b for b in by.get(key(cur['q']), []) if id(b) not in used and fits(cur, b)), None)
            if n is None: break
            used.add(id(n)); cur = n; c['q'] = n['q']; c['L'] += n['L']; c['l'] = [c['l'][0], n['l'][1]]; c['h'] = [c['h'][0], n['h'][1]]
        out.append(c)
    return out+[s for s in seg if id(s) not in used]

def wall_face(out, TR, left, right, l0, l1, h0, h1, kd, zone, s0):
    """一段竖面。藏在装修后面的部分用一块深色，露出来的按色带分层。"""
    L = float(np.linalg.norm(right-left)); ramp = kd == 'ramp'; base = min(l0, l1); top = max(h0, h1); s0 %= 16
    if kd == 'flat' and abs(left[0]-19) < .02 and abs(right[0]-19) < .02 and 80.5 < left[1] < 87.5: out.append(quad([[*left, l0], [*right, l1], [*right, h1], [*left, h0]], P('black'))); return
    z = base; first = True
    if kd == 'flat' and zone in (1, 3, 4):
        z1 = top if top-base < 5.7 else base+4.6; out.append(quad([[*left, l0], [*right, l1], [*right, min(h1, z1)], [*left, min(h0, z1)]], P('teal1'))); z = z1; first = False
    while z < top-1e-4:
        nm = 'conc' if first else ('metal' if int(round(z*2)) % 2 == 0 else 'corr'); r = TR[nm]; hh = (r[3]-r[1])*16; z1 = min(top, z+hh); zz = [z, z+.85, z1-.9, z1] if first and not ramp and kd != 'void' and z1-z > 2.6 else [z, z1]
        for y0, y1 in zip(zz, zz[1:]):
            a0, a1 = (max(l0, y0), max(l1, y0)) if first else (y0, y0); b0, b1 = max(a0, min(h0, y1)), max(a1, min(h1, y1))
            if b0 <= a0+1e-6 and b1 <= a1+1e-6: continue
            u = np.array([s0, s0+L, s0+L, s0])/16; v = r[1]+np.clip((np.array([a0, a1, b1, b0])-z)/16, .0004, r[3]-r[1]-.0004); p = np.array([[*left, a0], [*right, a1], [*right, b1], [*left, b0]]); U = np.stack([u, v], 1)
            fs = [i for i in ((0, 1, 2), (0, 2, 3)) if np.linalg.norm(np.cross(p[i[1]]-p[i[0]], p[i[2]]-p[i[0]])) > 1e-6]
            if fs: out.append(Part(p, fs, U[np.array(fs)], MI['M_Trim'], False))
        z = z1; first = False

def core(sc):
    c = PL.CANAL; ps = patches('core'); R2 = Region(ps, grid=4, cuts=outline(-.75)+[((c['x0'], y), (c['x1'], y)) for y in (c['z0']+1.1, c['z1']-1.1)])
    def cell_uv(pts, name, k):
        r = A['floor'][name]; c = np.floor(pts.mean(0)/4); a = (pts-c*4)/4; a = np.clip(a, .002, .998)
        for _ in range(k): a = np.stack([a[:, 1], 1-a[:, 0]], 1)
        return np.stack([r[0]+(r[2]-r[0])*a[:, 0], r[1]+(r[3]-r[1])*a[:, 1]], 1)
    def pick(p, c):
        r = rg('fl', int(c[0]), int(c[1])); i = p['id']; z = p['zone']
        if i in ('room:plaza', 'room:ante'): return ('zp0' if (int(c[0])+int(c[1])) % 2 else 'zp1'), 0
        if i == 'room:boss' or i == 'room:door': return ('zp3' if (int(c[0])+int(c[1])) % 3 == 0 else 'zp2'), 0
        if i in ('room:yard', 'room:s1'): return 'zp2', r.randrange(2)
        return r.choices([f'z{z}0', f'z{z}1', f'z{z}2', f'z{z}3'], [3, 3, 3, 2])[0], (r.randrange(4) if z != 1 else r.choice([0, 2]))
    vv, uv = [], []
    for t, f in enumerate(R2.F):
        k = R2.kind(t); q = R2.V[list(f)]
        if k in ('solid', 'void', 'bridge'): continue
        p = R2.ps[R2.C[t]]
        if k == 'ramp': continue
        nm, rot = pick(p, np.floor(q.mean(0)/4)); vv.append(np.column_stack([q, np.full(3, p['y'])])); uv.append(cell_uv(q, nm, rot))
    n = len(vv); sc.add(Part(np.concatenate(vv), np.arange(n*3).reshape(-1, 3), np.array(uv), MI['M_Floor'], False))
    R = R2; vv, uv, wv, wu = [], [], [], []
    for t, f in enumerate(R.F):
        k = R.kind(t); q = R.V[list(f)]
        if k == 'solid': vv.append(np.column_stack([q, np.full(3, R.top[t])])); uv.append(cell_uv(q, 'zp2', int(q[0][0]//4) % 2))
        elif k in ('void', 'bridge'): wv.append(np.column_stack([q, np.full(3, WATER)])); wu.append(q/8)
    n = len(vv); sc.add(Part(np.concatenate(vv), np.arange(n*3).reshape(-1, 3), np.array(uv), MI['M_Floor'], False))
    n = len(wv); sc.add(Part(np.concatenate(wv), np.arange(n*3).reshape(-1, 3), np.array(wu), MI['M_Sludge'], False))
    R = Region(ps)                                             # 竖面：高的一侧朝低的一侧
    def hs(t, pts):
        k = R.kind(t)
        if k == 'solid': return np.full(len(pts), R.top[t])
        if k in ('void', 'bridge'): return np.full(len(pts), BED)
        p = R.ps[R.C[t]]; return np.array([height(p, *q) for q in pts])
    TR = A['trim']; out = []; seg = []
    for (i, j), ts in R.edge.items():
        o = R.edge.get((j, i))
        if not o or i > j: continue
        t, u_ = ts[0], o[0]; pts = [R.V[i], R.V[j]]; a, b = hs(t, pts), hs(u_, pts)
        # 高侧三角形在边 i→j 左边；人在低侧看，左右反过来
        for hi, lo, p, q, tl, th in ((a, b, R.V[i], R.V[j], u_, t), (b[::-1], a[::-1], R.V[j], R.V[i], t, u_)):
            if max(hi-lo) < 1e-3: continue
            pl = R.ps[R.C[tl]] if R.C[tl] >= 0 else None; kd = pl['kind'] if pl else 'solid'; L = float(np.linalg.norm(q-p)); zn = pl['zone'] if pl else 0
            seg.append(dict(p=p, q=q, L=L, d=(q-p)/L, l=[lo[0], lo[1]], h=[hi[0], hi[1]], kd='void' if kd == 'bridge' else kd, zn=zn))
    seg = merge(seg)
    for g in seg:
        m = max(1, int(math.ceil(g['L']/6.5)))
        for k in range(m):
            f0, f1 = k/m, (k+1)/m; lp = lambda v, f: v[0]+(v[1]-v[0])*f; wall_face(out, TR, g['p']+g['d']*g['L']*f0, g['p']+g['d']*g['L']*f1, lp(g['l'], f0), lp(g['l'], f1), lp(g['h'], f0), lp(g['h'], f1), g['kd'], g['zn'], float(np.dot(g['p'], g['d']))+g['L']*f0)
    sc.add(join(out))
    x0, z0, x1, z1 = PL.FOOT                                   # 外圈裙板，从外面看不穿帮
    for a, b, h in (((x1, z0), (x0, z0), 6.6), ((x0, z0), (x0, z1), 5.0), ((x0, z1), (x1, z1), 7.4), ((x1, z1), (x1, z0), 6.6)):
        L = math.dist(a, b); n = int(L/20); d = ((b[0]-a[0])/L, (b[1]-a[1])/L)
        for k in range(n):
            p, q = (a[0]+d[0]*L*k/n, a[1]+d[1]*L*k/n), (a[0]+d[0]*L*(k+1)/n, a[1]+d[1]*L*(k+1)/n); sc.add(quad([(*p, -6.4), (*q, -6.4), (*q, h), (*p, h)], T('corr')))
    return R

# ═════════════════════════ 楼梯 ═════════════════════════
def steps(W_, run, rise, nose='teal5', tread='teal4', riser='teal2', n=25):
    """每级高 0.16。从上往下看只见得到踏步前沿，所以前沿用浅色，只有头尾两级刷警示色。"""
    t, h = run/n, rise/n; q = []; a = W_/2; mid = nose
    for i in range(n):
        nose = 'amber' if i in (0, n-1) else mid; y, z = i*t, i*h; q += [quad([(-a, y, z), (a, y, z), (a, y, z+h), (-a, y, z+h)], P(riser)), quad([(-a, y, z+h), (a, y, z+h), (a, y+.06, z+h), (-a, y+.06, z+h)], P(nose)), quad([(-a, y+.06, z+h), (a, y+.06, z+h), (a, y+t, z+h), (-a, y+t, z+h)], P(tread))]
    return join(q)

def slab_yz(poly, x0, x1, side, cap=None):
    """(y,z) 平面里的凸多边形沿 x 拉出。"""
    n = len(poly); q = []
    for i in range(n):
        a, b = poly[i], poly[(i+1) % n]; q.append(quad([(x0, *a), (x1, *a), (x1, *b), (x0, *b)], side[i] if isinstance(side, (list, tuple)) else side))
    v0 = np.array([(x0, *p) for p in poly]); v1 = np.array([(x1, *p) for p in poly]); k = np.arange(1, n-1); f = np.stack([np.zeros_like(k), k, k+1], -1); cs = cap or (side[0] if isinstance(side, (list, tuple)) else side); u = np.tile(cs.uv(np.array([.2, .8, .5]), np.array([.2, .2, .8]), .5, .5), (len(f), 1, 1))
    ar = sum(poly[i][0]*poly[(i+1) % n][1]-poly[(i+1) % n][0]*poly[i][1] for i in range(n)); L, H = Part(v0, f, u, cs.m, False), Part(v1, f, u, cs.m, False)
    # (y,z) 逆时针时，+x 端面朝外的顺序就是原顺序
    if ar > 0: L.f = L.f[:, ::-1]
    else: H.f = H.f[:, ::-1]
    s = join(q)
    if ar > 0: s.f = s.f[:, ::-1]; s.uv = s.uv[:, ::-1]
    return join([s, L, H])

def slope_rail(run, rise, x, col='rust2', hi='rust4', tube_c='rust3', z=.5):
    q = []; n = max(2, int(round(run/1.9))); ln = rise/run
    for k in range(n+1): y = min(run-.07, max(.07, run*k/n)); q.append(box(.12, .12, .72, P(col), P(hi), b=.02, skip='d').at(x, y-.06, y*ln+z-.05))
    q += [tube([(x, 0, z+.66), (x, run, rise+z+.66)], .055, 6, P(tube_c), cap=True), tube([(x, 0, z+.32), (x, run, rise+z+.32)], .03, 5, P(col))]; return join(q)

def stairs(sc):
    for p in patches('core'):
        if p['kind'] != 'ramp': continue
        up = p['y1'] > p['y']; u = np.array(p['u']); A0 = np.array(p['A']); lo = A0 if up else A0+u*p['run']; d = u if up else -u; rise = abs(p['y1']-p['y']); z0 = min(p['y'], p['y1']); W_ = p['w']; k = INSET[p['zone']]
        nose, tr, rs = {1: ('teal5', 'teal4', 'teal2'), 2: ('teal5', 'teal4', 'teal3'), 3: ('cream3', 'cream1', 'teal2')}[p['zone']]; q = [steps(W_, p['run'], rise, nose, tr, rs)]
        c = {1: ('rust2', 'rust3'), 2: ('teal3', 'teal6'), 3: ('cream2', 'cream4')}[p['zone']]; r = p['run']; h = .46
        for s in (-1, 1):
            a, b = sorted((s*W_/2, s*(W_/2+k+.02))); q.append(slab_yz([(0, 0), (r, rise), (r, rise+h), (0, h)], a, b, [P(c[0]), P(c[0]), P(c[1]), P(c[0])], P(c[0]))); q.append(slope_rail(r, rise, s*(W_/2+min(.2, k*.5)), *(('rust2', 'rust4', 'rust3') if p['zone'] != 1 else ('teal2', 'teal5', 'teal4'))))
            q.append(slab_yz([(0, 0), (r, rise), (r, rise+.12), (0, .12)], *sorted((s*(W_/2-.02), s*(W_/2-.10))), P(c[1])))
        sc.add(join(q).xf(frame((*lo, z0), (d[1], -d[0], 0), (*d, 0))))

# ═════════════════════════ 小件 ═════════════════════════
def ground(sc, name, x, y, z, w, h, yaw=0, lift=None):
    """贴地图案，图案上方朝 yaw。压在一起的几张逐张垫高 4 毫米。"""
    if lift is None: r = math.hypot(w, h)/2; used = {k for x1, y1, z1, r1, k in sc.deca if z1 == z and math.hypot(x-x1, y-y1) < r+r1}; k = next(k for k in range(20) if k not in used); sc.deca.append((x, y, z, r, k)); lift = .014+.004*k
    a = math.radians(yaw); u = np.array([math.cos(a), -math.sin(a)]); v = np.array([math.sin(a), math.cos(a)]); c = np.array([x, y]); p = [c-u*w/2-v*h/2, c+u*w/2-v*h/2, c+u*w/2+v*h/2, c-u*w/2+v*h/2]; sc.add(quad([(*q, z+lift) for q in p], D(name)))

def cursor3d(s=1.0, t=.22):
    b = [(0, 1.0), (0, .06), (.225, .27), (.375, -.08), (.545, -.005), (.395, .335), (.71, .335)]; c = np.mean(b, 0); o = [((x-c[0])*1.0, (z-c[1])*1.0) for x, z in b]
    big = offset_simple(o, .075); return join([plate(big, t*.7, P('ink'), P('ink'), P('ink')).at(0, .03), plate(o, t, P('white'), P('slate4'), P('white'))]).at(s=s)
def offset_simple(poly, d):
    """任意简单多边形外扩（尖角截断）。"""
    n = len(poly); p = np.array(poly, float); A_ = sum(p[i][0]*p[(i+1) % n][1]-p[(i+1) % n][0]*p[i][1] for i in range(n)); p = p if A_ > 0 else p[::-1]; out = []
    for i in range(n):
        a, b, c = p[i-1], p[i], p[(i+1) % n]; n1 = np.array([b[1]-a[1], a[0]-b[0]]); n1 /= np.linalg.norm(n1); n2 = np.array([c[1]-b[1], b[0]-c[0]]); n2 /= np.linalg.norm(n2); m = n1+n2; k = np.linalg.norm(m)
        m = m/k; out.append(tuple(b+m*min(d*2.2, d/max(.2, np.dot(m, n1)))))
    return out

def way_sign(sc, x, y, z, yaw, name='arrow', h=2.3, extra=None):
    """路口的小指示牌：箭头朝读牌人的右边。"""
    q = [box(.12, .12, h+.5, P('teal2'), P('teal5'), b=.02, skip='d').at(0, .06), box(.4, .4, .12, P('teal1'), P('teal4'), b=.03, skip='d').at(0, -.1), sign(name, 1.0, .1, light=False).at(0, -.06, h-.3)]
    if extra: q.append(sign(extra, 1.9, .3, light=False).at(0, -.06, h-1.1))
    sc.add(at(join(q), x, y, z, yaw))

def overhead(sc, x, y, z, yaw, w, name, sw, clear=7.05, z0=3.6, tone=('teal2', 'teal5')):
    """跨在路上的龙门牌，立柱藏进两侧墙里。"""
    r = A['screen'][name]; sh = sw*(r[3]-r[1])/(r[2]-r[0])+.16; q = []
    for s in (-1, 1): q += [box(.36, .36, clear+sh+.7-z0, P(tone[0]), P(tone[1]), b=.05, skip='d').at(s*(w/2+.42), -.18, z0), box(.5, .5, .3, P('rust2'), P('rust3'), b=.05, skip='').at(s*(w/2+.42), -.25, clear+sh+.6)]
    q += [tube([(-w/2-.42, 0, zz), (w/2+.42, 0, zz)], .09, 6, P(tone[1])) for zz in (clear+sh+.35, clear+.25)]; q.append(sign(name, sw, .2).at(0, -.24, clear)); q.append(box(sw+.1, .06, sh-.1, P(tone[0]), b=0, skip='f').at(0, -.10, clear+.05))
    sc.add(at(join(q), x, y, z, yaw))

def portal(sc, x, y, z, yaw, w, sg=None, back=None, clear=7.1, col=('teal2', 'teal5'), sw=None, trim='rust2'):
    """门架：两根方柱加横梁，净高 7 米以上。"""
    q = []
    for s in (-1, 1):
        q += [box(.82, 1.05, clear+.1, P(col[0]), P(col[1]), b=.07, skip='du').at(s*(w/2+.45), -.52), box(1.0, 1.25, .62, T('hazard'), P('amber'), b=.05, skip='d').at(s*(w/2+.45), -.62), box(.94, 1.17, .3, P(trim), P('rust3'), b=.05, skip='').at(s*(w/2+.45), -.58, clear*.52), box(.94, 1.17, .3, P(trim), P('rust3'), b=.05, skip='').at(s*(w/2+.45), -.58, clear-.35)]
        q += [box(.08, .05, 2.2, G('glowO'), b=0, skip='kud').at(s*(w/2+.45), -.56, 1.0), box(.08, .05, 2.2, G('glowO'), b=0, skip='fud').at(s*(w/2+.45), .52, 1.0)]
    q += [box(w+1.9, 1.15, .75, T('metal', .2), P(col[1]), b=.07, skip='').at(0, -.57, clear), box(w+1.5, .8, .22, P(trim), P('rust3'), b=.05, skip='d').at(0, -.4, clear+.75)]
    for nm, k in ((sg, 0), (back, 180)):
        if nm: v = sw or min(w*.8, 4.4); r = A['screen'][nm]; q.append(sign(nm, v, .2).at(0, -.70, clear+.42).at(rz=k))
    sc.add(at(join(q), x, y, z, yaw)); sc.lamp(x, y, z+clear-.8, '#FFB868', 9)

def popup(w, dlg, rnd=.3):
    """断头路口的拦杆，中间弹出一个关不掉的对话框。"""
    q = [box(.34, .34, 1.35, P('teal2'), P('teal5'), b=.05, skip='').at(s*(w/2-.17), -.17) for s in (-1, 1)]+[box(w-.6, .16, .24, T('hazard'), P('amber'), b=.03, skip='').at(0, -.08, .95), box(w-.6, .10, .12, P('cream3'), P('cream4'), b=.02, skip='').at(0, -.05, .45)]
    q += [box(.46, .46, .12, P('rust2'), P('rust3'), b=.03, skip='').at(s*(w/2-.17), -.23, 1.35) for s in (-1, 1)]+[lathe([(.12, 0), (.12, .12), (.02, .2)], 7, G('glowR')).at(s*(w/2-.17), 0, 1.47) for s in (-1, 1)]
    q += [sign(dlg, 2.0, rnd, .1, light=False).at(0, -.2, .42).at(rz=k) for k in (0, 180)]; return join(q)

def gate(sc, name, x, y, z, yaw, w, h, part, sec=1.6):
    sc.mover(name, at(part, x, y, z, yaw), (x, y, z), 'slide', (0, 0, -1), h+.2, sec, 'switch', col=[(x, y, z-.05, w+.24, .55, h+.05, rz(yaw))])

# ═════════════════════════ 运河 ═════════════════════════
def canal(sc):
    R = Region(patches(0), tops=False); r = rg('canal')
    for run in runs(R, inner=('flat',), outer=('void',)):
        L = run['L']
        if L < .5: continue
        F = frame((*run['p0'], run['y0']), (*run['d'], 0), (-run['n'][0], -run['n'][1], 0)); sc.add(rail(L-.1, .14, 'rust').at(.05).xf(F), box(L, .16, .22, P('teal3'), P('teal6'), b=.04, skip='d').at(L/2, .16, 0).xf(F))
    # 排污口：流进运河的废数据
    for x, y, z, yaw, R_ in ((-7.0, 55.1, -5.0, 0, 1.15), (7.0, 55.1, -5.0, 0, 1.15), (-6.6, 64.9, -5.0, 180, 1.15), (6.6, 64.9, -5.0, 180, 1.15), (24, 55.1, -4.6, 0, 1.5), (52, 55.1, -4.6, 0, 1.5), (22, 64.9, -4.6, 180, 1.5), (55, 64.9, -4.6, 180, 1.5), (62, 55.1, -.6, 0, 1.0), (17, 64.9, -.4, 180, 1.0)):
        sc.add(at(culvert(r, R_, True, R_*1.55).at(0, -.36), x, y, z, yaw))
        if z > -2: sc.add(at(box(R_*.9, .06, z-WATER+.1, P('grn2'), P('grn3'), b=0, skip='kud').at(0, -.60, WATER-z-.05), x, y, z, yaw))
    # 贴岸的像素泡沫：一眼能看出这是液体
    for y0, s in ((55.0, 1), (65.0, -1)):
        x = -69.5; ph = r.uniform(0, 6)
        while x < 69.5:
            w = .125*max(1, round(2.6+1.7*math.sin(x*.9+ph)+1.1*math.sin(x*2.3+ph*2)+r.uniform(-.7, .7))); d_ = r.choice([.5, .5, .75, 1.0]); a, b = sorted((y0, y0+s*w)); sc.add(quad([(x, a, 0), (x+d_, a, 0), (x+d_, b, 0), (x, b, 0)], P('mintL' if w < .5 else 'mint')).at(0, 0, WATER+.02))
            if r.random() < .16: c = y0+s*(w+r.uniform(.3, .9)); sc.add(quad([(x, c, 0), (x+.5, c, 0), (x+.5, c+.125, 0), (x, c+.125, 0)], P('mintL')).at(0, 0, WATER+.02))
            x += d_
    # 漂着的东西
    for i in range(26):
        x = -64+128*(i+r.random())/26; y = r.uniform(56.6, 63.4)
        if min(abs(x+57), abs(x), abs(x-32.6), abs(x-41)) < 3.6: continue
        k = r.random(); a = r.uniform(0, 360)
        if k < .4: p = bale(r, 1.6, 1.5, 1.4, r.randrange(8), back=True, prot=.4).at(0, -.7, -.75, 0, r.uniform(-16, 16), r.uniform(-16, 16))
        elif k < .7: p = icon3(r.choice(list(tex.ICON)), r.uniform(1.0, 1.7), .3).at(0, 0, .25, 0, r.uniform(-70, -30), r.uniform(-25, 25))
        elif k < .85: p = crt(1.4, r.choice(CRTS), r.randrange(8), r.random()).at(0, -.4, -.45, 0, r.uniform(-25, -8), r.uniform(-12, 12))
        else: p = folder(r, 2.4, 1.7, .5, r.randrange(24)).at(0, -.8, -.18, 0, r.uniform(-9, 9), r.uniform(-9, 9))
        sc.add(p.at(x, y, WATER, a)); sc.add(disc(1.35, 0, 10, P('grn3'), r0=1.15).at(x, y, WATER+.03, a, s=(1, .85, 1)))
