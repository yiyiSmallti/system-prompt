"""静默书库：整座迷宫的摆放（一）——公共部分、走廊、门洞和闸门、前厅、穹顶阅览厅、中轴大台阶。

建模坐标：x 东、y 北、z 上（写 layout.json 时换成 Unity 的 [x, z, y]）。墙面局部坐标：x 右、y 上、z 朝走廊。
"""
import math, random
import numpy as np
import level as L
import kit as K
from kit import facing, Frame, UPV

H = 6.0
DIRS = {'N': (0, 1, 0.0), 'E': (1, 0, 90.0), 'S': (0, -1, 180.0), 'W': (-1, 0, 270.0)}
OPP = {'N': 'S', 'S': 'N', 'E': 'W', 'W': 'E'}
WARM, COOL, MOON = '#FFD9A0', '#FFE6BE', '#C4D6FF'
OBJ = {'shelf1': ['A_Shelf1'], 'shelf2': ['A_Shelf2'], 'shelf3': ['A_Shelf3'], 'gate1': ['A_Gate1_L', 'A_Gate1_R'], 'gate2': ['A_Gate2_L', 'A_Gate2_R'], 'gate3': ['A_Gate3_L', 'A_Gate3_R'],
       'short1': ['A_Short1_L', 'A_Short1_R'], 'short2': ['A_Short2_L', 'A_Short2_R'], 'short3': ['A_Short3_L', 'A_Short3_R']}
SOLID_TOP = {(8, 2): 15.0, (10, 2): 15.0, (11, 4): 17.0, (3, 9): 13.5}                 # 实心格砌成高书塔
CELL_TOP = {**{c: 12.0 for c in L.LOBBY}, **{c: 10.0 for c in L.DOMEC}, **{c: L.UP + 13.5 for c in L.TREEC}, (10, 4): 9.0, (15, 1): 9.0}

def R(*k): return random.Random('|'.join(map(str, k)))
def uni(p): return [round(float(p[0]), 3), round(float(p[2]), 3), round(float(p[1]), 3)]
def yaw_of(v): return round(math.degrees(math.atan2(v[0], v[1])) % 360, 1)
def zone(cell): return 3 if cell[1] >= 10 else 2 if cell[0] >= 12 or cell in ((11, 0), (11, 1)) else 1
STYLE = {1: 'warm', 2: 'cards', 3: 'night'}
KEEP_TREE = set()

class World:
    def __init__(s, atlas):
        s.g = K.Geo(atlas); s.a = atlas; s.col = {}; s.corigin = {'C_static': (0, 0, 0)}; s.lamps = []; s.spots = []; s.movers = []; s.stats = L.stats()
        E, s.adj = L.build_graph(); s.E = {frozenset(e) for e in E}; s.rooms = set().union(*L.ROOMS.values())
        s.cells = sorted(c for c in s.adj if isinstance(c, tuple) and c not in s.rooms and c not in L.TOWER)
        s.solid = {(c, r) for c in range(19) for r in range(19)} - set(c for c in s.adj if isinstance(c, tuple)) - L.TOWER - s.rooms
        s.plain = set(); s.niche = {}; s.busy = set(); s.main = [n for n in s.stats['nodes']]; s.mainset = set(s.main); s.dev = {}; s.sounds = []; s.wallface = set()
    # ---- 关系
    def nb(s, cell, d): return (cell[0] + DIRS[d][0], cell[1] + DIRS[d][1])
    def wall(s, cell, d):
        if cell == (15, 10) and d == 'S': return False
        b = s.nb(cell, d)
        if (cell in L.HOLES or b in L.HOLES) and any(cell in q and b in q for q in L.ROOMS.values()): return False
        return frozenset((cell, b)) not in s.E
    def frame(s, cell, d, z=None):
        dx, dy, yaw = DIRS[d]; return facing(L.cx(cell[0]) + dx * 3.5, L.cy(cell[1]) + dy * 3.5, L.floor_z(cell) if z is None else z, yaw + 180)
    def top(s, cell, d):
        """这段墙的顶标高。"""
        b = s.nb(cell, d); z = L.floor_z(cell); base = z + H
        if not (0 <= b[0] <= 18 and 0 <= b[1] <= 18):
            if zone(cell) == 3: return L.UP + 13.5
            return (13.0 + 1.5 * R('sky', cell, d).randrange(5)) if zone(cell) == 1 else 12.6 + 1.5 * R('sky', cell, d).randrange(3)
        if cell[1] == 9 and b[1] == 10: return L.UP if b in L.COURT else L.UP + H
        return max(base, SOLID_TOP.get(b, 0), CELL_TOP.get(b, 0), CELL_TOP.get(cell, 0), SOLID_TOP.get(cell, 0))
    # ---- 碰撞体
    def cq(s, pts, name='C_static'):
        L_ = s.col.setdefault(name, []); P = [tuple(map(float, p)) for p in pts]
        for i in range(1, len(P) - 1): L_.append((P[0], P[i], P[i + 1]))
    def cbox(s, x0, x1, y0, y1, z0, z1, faces='nsewt', name='C_static'):
        q = {'s': [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], 'n': [(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)], 'e': [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], 'w': [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], 't': [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], 'd': [(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)]}
        for f in faces: s.cq(q[f], name)
    def fbox(s, F, x0, x1, y0, y1, z0, z1, faces='fblrt', name='C_static'):
        q = {'f': [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], 'b': [(x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)], 'r': [(x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)], 'l': [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], 't': [(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)], 'd': [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)]}
        for f in faces: s.cq([F.p(*p) for p in q[f]], name)
    def ccyl(s, x, y, r, z0, z1, n=8, top=True, name='C_static'):
        P = [(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
        for i in range(n): a, b = P[i], P[(i + 1) % n]; s.cq([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], name)
        if top: s.cq([(*p, z1) for p in P], name)
    # ---- 布局条目
    def lamp(s, p, r=7.0, color=WARM, kind='indoor'): s.lamps.append((float(p[0]), float(p[1]), float(p[2]), r, color, kind))
    def spot(s, id, kind, name, p, yaw): s.spots.append(dict(id=id, kind=kind, name=name, pos=uni(p), yaw=round(yaw % 360, 1)))
    def mover(s, obj, kind, axis, amount, seconds, on, **kw): s.movers.append(dict(object=obj, kind=kind, axis=axis, amount=amount, seconds=seconds, on=on, **kw))

# ==================================================================== 小工具
def wq(g, P, uv, mat, ao=1.0, N=None, sway=0.0, b=0.0):
    if len(uv) == 4 and not hasattr(uv[0], '__len__'): u0, v0, u1, v1 = uv; uv = ((u0, v0), (u1, v0), (u1, v1), (u0, v1))
    g.quads(np.array([P], float), uv, mat, ao, N, sway, b)
def vw(g, p, q, z0, z1, strip, rng, ao=1.0, mat='M_Trim', z0b=None, z1b=None, uv=None, **kw):
    """竖墙：从正面看左 p 右 q（二维点），底 z0/z0b、顶 z1/z1b。"""
    z0b = z0 if z0b is None else z0b; z1b = z1 if z1b is None else z1b; W = math.dist(p, q); wq(g, [(*p, z0), (*q, z0b), (*q, z1b), (*p, z1)], uv or g.suv(strip, W, max(.02, ((z1 - z0) + (z1b - z0b)) / 2), rng, **kw), mat, ao)
FSC = {'M_FloorWood': 2.8, 'M_FloorDeep': 3.5, 'M_FloorNight': 3.5}
def flat(g, P, z, mat, ao=1.0):
    """水平地面多边形（四点，从上看逆时针）；z 可以是逐点高度。UV 用世界坐标。"""
    zz = z if hasattr(z, '__len__') else [z] * 4; k = FSC[mat]; wq(g, [(p[0], p[1], h) for p, h in zip(P, zz)], [(p[0] / k, p[1] / k) for p in P], mat, ao)
def ground(g, x0, x1, y0, y1, z, mat, ao=None, nx=None, ny=None):
    """矩形地面，按 ao(x,y) 给顶点明暗。"""
    nx = nx or max(1, round((x1 - x0) / 2.4)); ny = ny or max(1, round((y1 - y0) / 2.4)); X = np.linspace(x0, x1, nx + 1); Y = np.linspace(y0, y1, ny + 1); A = ao or (lambda x, y: 1.0)
    for i in range(nx):
        for j in range(ny): P = [(X[i], Y[j]), (X[i + 1], Y[j]), (X[i + 1], Y[j + 1]), (X[i], Y[j + 1])]; flat(g, P, z, mat, [A(*p) for p in P])
def cell_floor(w, cell, mat):
    """一格地面 3×3，贴墙一圈压暗。"""
    x, y, z = L.cx(cell[0]), L.cy(cell[1]), L.floor_z(cell); W = {d: w.wall(cell, d) for d in 'NESW'}; t = (-3.5, -1.9, 1.9, 3.5)
    def ao(i, j):
        a = 1.0
        for d, hit in (('W', i == 0), ('E', i == 3), ('S', j == 0), ('N', j == 3)):
            if hit and W[d]: a = min(a, .46)
        return .80 if a == 1.0 and i in (0, 3) and j in (0, 3) else a
    for i in range(3):
        for j in range(3): flat(w.g, [(x + t[i], y + t[j]), (x + t[i + 1], y + t[j]), (x + t[i + 1], y + t[j + 1]), (x + t[i], y + t[j + 1])], z, mat, (ao(i, j), ao(i + 1, j), ao(i + 1, j + 1), ao(i, j + 1)))
def runner(g, p, q, z, kind='warm', w=2.4, zb=None, tassel=(1, 1)):
    """长毯：p→q 中心线，花纹沿长度循环，两头有流苏。"""
    p, q = np.array(p, float), np.array(q, float); LN = np.linalg.norm(q - p); d = (q - p) / LN; s = np.array([d[1], -d[0]]); u0, u1 = g.a['carpet'][kind]; zb = z if zb is None else zb; o = (p[0] * .37 + p[1] * .61) % 1
    a, b, c, e = p - s * w / 2, p + s * w / 2, q + s * w / 2, q - s * w / 2; wq(g, [(*a, z), (*b, z), (*c, zb), (*e, zb)], (u0 + .002, o, u1 - .002, o + LN / 6.4), 'M_Carpet')
    for (m, dd, zz), on in zip(((p, -d, z), (q, d, zb)), tassel):
        if not on: continue
        A, B = m - s * w / 2, m + s * w / 2; C, D = B + dd * .13, A + dd * .13; P = [(*A, zz), (*D, zz), (*C, zz), (*B, zz)] if dd is not d and np.dot(dd, d) < 0 else [(*B, zz), (*C, zz), (*D, zz), (*A, zz)]; wq(g, P if np.cross(np.subtract(P[1], P[0]), np.subtract(P[2], P[0]))[2] > 0 else P[::-1], g.suv('cream', w, .13), 'M_Trim', .95)
def medallion(g, x, y, z, r, n=16, k=2):
    """圆毯：花瓣图案沿圆周重复，每瓣切 2k 段，边才圆。"""
    u0, u1 = g.a['carpet']['medal']; u0 += .002; u1 -= .002
    for i in range(n):
        for j in range(k): t = [(j + q / 2) / k for q in range(3)]; A = [2 * math.pi * (i + q) / n for q in t]; wq(g, [(x, y, z)] + [(x + r * math.cos(a), y + r * math.sin(a), z) for a in A], [((u0 + u1) / 2, .002)] + [(u0 + (u1 - u0) * q, .998) for q in t], 'M_Carpet')
def drift(g, rng, c, r, z0, z1, n, s=(.30, .42), keep=lambda x, y: True):
    """飘着的发光纸页，散在圆柱范围里；keep 不许的地方（招牌前面）不放。"""
    for _ in range(n):
        while True:
            a = rng.uniform(0, 6.28); q = r * math.sqrt(rng.random())
            if keep(c[0] + q * math.cos(a), c[1] + q * math.sin(a)): break
        F = facing(c[0] + q * math.cos(a), c[1] + q * math.sin(a), rng.uniform(z0, z1), rng.uniform(0, 360)).at(pitch=rng.uniform(-60, 60), roll=rng.uniform(-40, 40)); w = rng.uniform(*s); g.page(F, w, w * 1.28, f'note{rng.randrange(8)}', rng.uniform(.06, .2), b=rng.random())
def page_ring(w, name, c, r0, r1, z0, z1, n, seconds, sgn=1, kind='page', s=(.32, .46)):
    """一群绕竖轴慢慢转的纸页（或信封），单独成 A_ 对象。"""
    g = w.g; rng = R(name)
    with g.on(name, (c[0], c[1], (z0 + z1) / 2)):
        for i in range(n):
            t = i / n; a = t * 6.283 * 2.6 + rng.uniform(-.3, .3); q = rng.uniform(r0, r1); F = facing(c[0] + q * math.cos(a), c[1] + q * math.sin(a), z0 + (z1 - z0) * t + rng.uniform(-.4, .4), math.degrees(-a) + rng.uniform(-50, 50)).at(pitch=rng.uniform(-55, 55), roll=rng.uniform(-30, 30)); W = rng.uniform(*s)
            if kind == 'page': g.page(F, W, W * 1.28, f'note{rng.randrange(8)}', rng.uniform(.05, .18), b=rng.random())
            else: g.page(F, W * 1.5, W, rng.choice(('letter', 'letter', 'letter2')), .0, b=rng.random())
    w.mover(name, 'turn', [0, 1, 0], 360 * sgn, seconds, 'loop')

def NAVY(g): v0, v1, _ = g.st['cover']; return ((2 * 128 + 20) / 2048, v0 + .72 * (v1 - v0), (2 * 128 + 20.5) / 2048, v0 + .73 * (v1 - v0))       # 图集里一小块素墨蓝
def star(g, p, n, r, rng):
    """四角星：两片细长的发光菱形交叉。"""
    up = np.array([0, 0, 1.0]) if abs(n[2]) < .9 else np.array([1.0, 0, 0]); x = np.cross(up, n); x /= np.linalg.norm(x); y = np.cross(n, x); u = g.uvr('glow', 'bulb')
    for a, b in ((x, y), (y, -x)):
        p = p + n * .004; wq(g, [p - a * r, p - b * r * .2, p + a * r, p + b * r * .2], (u[0], u[1], u[2], u[3]), 'M_Glow', 1, np.repeat(n[None], 4, 0)[None], b=rng.random())

# ==================================================================== 高处
def moon_upper(g, F, LN, y0, y1, rng, ivy=True, dim=1.0):
    """温室的高窗：两联尖拱，铁框，月光玻璃。"""
    W = LN / 2; g.box(F, -W, W, y0, y0 + .34, 0, .62, 'wood', 'ftlr', (.7, 1), rng); g.box(F, -W, W, y1 - .42, y1, 0, .60, 'bark', 'fdtlr', (.85, 1), rng); u = g.uvr('glow', 'moon')
    for x in (-W + .28, 0, W - .28): g.box(F, x - .20, x + .20, y0 + .34, y1 - .42, .05, .50, 'bark', 'flr', (.8, .9), rng)
    for x0, x1 in ((-W + .48, -.20), (.20, W - .48)):
        c = (x0 + x1) / 2; r = (x1 - x0) / 2; ys = y1 - .62 - r * 1.12; V = lambda y: u[1] + (u[3] - u[1]) * min(1, max(0, (y - y0) / (y1 - y0))); z = .16; g.quad(F, (x0, y0 + .34, z), (x1, y0 + .34, z), (x1, ys, z), (x0, ys, z), (u[0], V(y0 + .34), u[2], V(ys)), 'M_Glow', dim, 0, .3); n = 6
        A = [(c - r * math.cos(math.pi * i / n), ys + r * 1.12 * math.sin(math.pi * i / n)) for i in range(n + 1)]
        for i in range(0, n, 2): g.quad(F, (c, ys, z), (A[i + 2][0], A[i + 2][1], z), (A[i + 1][0], A[i + 1][1], z), (A[i][0], A[i][1], z), ((u[0], V(ys)), (u[2], V(A[i + 2][1])), (u[2], V(A[i + 1][1])), (u[0], V(A[i][1]))), 'M_Glow', dim, 0, .3)
        for i in range(n): a, b = A[i], A[i + 1]; g.quad(F, (a[0], a[1], .44), (b[0], b[1], .44), (b[0], y1 - .42, .44), (a[0], y1 - .42, .44), g.suv('wood', abs(b[0] - a[0]), .6, rng), ao=.86); g.quad(F, (b[0], b[1], z), (b[0], b[1], .44), (a[0], a[1], .44), (a[0], a[1], z), g.suv('wood_d', .5, .3, rng), ao=.7)
        for q in (1 / 3, 2 / 3): x = x0 + (x1 - x0) * q; yy = ys + r * 1.12 * math.sqrt(max(0, 1 - ((x - c) / r) ** 2)); g.box(F, x - .035, x + .035, y0 + .34, yy, z, .30, 'iron', 'flr', 1, rng)
        y = y0 + 1.9
        while y < ys + .3: g.box(F, x0, x1, y - .035, y + .035, z, .28, 'iron', 'fd', 1, rng); y += 1.75
    if ivy and rng.random() < .6: K.ivy(g, F.at(rng.choice((-W + .4, 0, W - .5)), y1 - .3, .55), .95, rng.uniform(2.6, 4.6), rng)

def upper(w, F, y0, y1, style, rng, LN=7.0, fade=(.96, .5), cap=True):
    """墙顶以上继续往上长的书架、卡片柜或月光高窗。"""
    g = w.g
    if y1 - y0 < .3: return
    if style == 'night' or style == 'moon':
        if y1 - y0 > 3: moon_upper(g, F, LN, y0, y1, rng)
        else: g.box(F, -LN / 2, LN / 2, y0, y1, 0, .55, 'wood', 'ft', (.8, 1), rng)
    elif style == 'cards': K.tall_cards(g, F, LN, y0, y1, rng, fade, tier=2.75, posts=3, pulls=.35)
    else: K.tall_rows(g, F, LN, y0, y1, rng, ('warm', 'warm', 'pale'), fade, posts=3)
    for sg in (-1, 1): x = sg * (LN / 2 - .006); q = [(x, y0, .5), (x, y0, 0), (x, y1, 0), (x, y1, .5)]; g.quad(F, *(q if sg > 0 else [q[1], q[0], q[3], q[2]]), g.suv('wood_d', .5, y1 - y0, rng), ao=.75 * fade[1] + .2)
    if cap: g.quad(F, (-LN / 2, y1 - .005, .5), (LN / 2, y1 - .005, .5), (LN / 2, y1 - .005, 0), (-LN / 2, y1 - .005, 0), g.suv('wood_d', LN, .5, rng), ao=fade[1])

# ==================================================================== 走廊
def corridors(w):
    g = w.g
    for cell in w.cells:
        if cell[0] == 9 and cell[1] >= 7 and cell[1] < 10: continue                      # 大台阶另做
        zn = zone(cell); st = STYLE[zn]; z = L.floor_z(cell); cell_floor(w, cell, {1: 'M_FloorWood', 2: 'M_FloorDeep', 3: 'M_FloorNight'}[zn])
        for d in 'NESW':
            if not w.wall(cell, d): continue
            wall_side(w, cell, d, st, z)
    caps(w)

def wall_side(w, cell, d, st, z, tag='face'):
    """一格一侧的墙面：标准书架（可带壁龛），墙顶高于 6 米时继续往上接。"""
    g = w.g; F = w.frame(cell, d, z); rng = R(tag, cell, d); ni = w.niche.get((cell, d)); tp = w.top(cell, d) - z; tall = tp > H + .3; w.wallface.add((cell, d))
    K.wall_face(g, F, 5.9, H, st, rng, void=(-1.5, 1.5, 5.38) if ni else None, rich=1.0 if zone(cell) != 3 else .8, top=not tall)
    if st == 'night':
        for sg in (-1, 1): x0, x1 = sorted((sg * 2.88, sg * 3.62)); g.quad(F, (x0, 0, .40), (x1, 0, .40), (x1, H, .40), (x0, H, .40), g.suv('bark', .74, H, rng), ao=(.42, .42, .55, .55))
    if ni:
        K.NICHES[ni](g, F, R('niche', cell, d))
        w.fbox(F, -1.5, 1.5, 0, 2.2, .6, {'window': .90, 'fire': 1.2, 'clock': .72, 'board': .97, 'globe': 1.62, 'banner': 1.55}[ni], 'flrt')
        if ni == 'fire': w.lamp(F.p(0, .9, 1.4), 6, '#FFB070')
        if ni == 'window': w.lamp(F.p(0, 2.6, 1.0), 6, MOON)
        if ni == 'banner': w.lamp(F.p(.75, 1.7, .9), 5.5)
        if ni == 'board': w.lamp(F.p(0, 3.9, .9), 5.5)
    if tall:
        if st == 'night' and tp < H + 3: upper(w, F, H, tp, 'night', rng)
        else: upper(w, F, H, tp, {'warm': 'warm', 'cards': 'cards', 'night': 'moon'}[st], rng, fade=(.92, .46 if tp > 11 else .7))

def caps(w):
    """实心格：一、二区砌成书塔的顶，三区长出树丛。"""
    g = w.g
    for cell in sorted(w.solid):
        x, y = L.cx(cell[0]), L.cy(cell[1]); rng = R('cap', cell); tp = SOLID_TOP.get(cell, L.floor_z(cell) + H); F = facing(x, y, tp, 180)
        if cell in SOLID_TOP:
            g.quad(F, (-3.6, 0, 3.6), (3.6, 0, 3.6), (3.6, 0, -3.6), (-3.6, 0, -3.6), g.suv('wood_d', 7.2, 7.2, rng), ao=.7)
            for a in (-3.5, 3.5):
                for b in (-3.5, 3.5): G = F.at(a, 0, b); zt = tp - L.floor_z(cell); g.box(G, -.62, .62, H - zt, .25, -.62, .62, 'pilaster', 'fblrt', (.85, .5), rng, over={'t': 'wood_d'}); K.post_lantern(g, G.at(0, .25, 0), rng, 1.5)
            for _ in range(5): K.book_stack(g, F.at(rng.uniform(-2.5, 2.5), 0, rng.uniform(-2.5, 2.5), yaw=rng.uniform(0, 90)), rng.randint(3, 8), rng, False, (.5, .8))
        else:
            g.quad(F, (-3.5, 0, 3.5), (3.5, 0, 3.5), (3.5, 0, -3.5), (-3.5, 0, -3.5), g.suv('bark', 7, 7, rng), ao=.6)

def piers(w):
    """墙的节点：一、二区是柱，三区是书架长成的树。"""
    g = w.g; k = 0; w.pierat = {}
    for i in range(20):
        for j in range(20):
            x, y = -66.5 + 7 * i, 7.0 * j; around = {'SW': (i - 1, j - 1), 'SE': (i, j - 1), 'NE': (i, j), 'NW': (i - 1, j)}
            for z0 in (0.0, 8.0):
                cs = {q: c for q, c in around.items() if (c in w.adj and c not in L.TOWER and c not in L.BOSSC and L.floor_z(c) == z0 and not (c[0] == 9 and 7 <= c[1] <= 9))}
                if not cs: continue
                seg = {}                                                                  # 四个方向各有没有墙
                for d, (a, b, da) in {'s': ('SW', 'SE', 'E'), 'n': ('NW', 'NE', 'E'), 'w': ('SW', 'NW', 'N'), 'e': ('SE', 'NE', 'N')}.items():
                    A, B = around[a], around[b]
                    if a in cs: seg[d] = w.wall(A, da)
                    elif b in cs: seg[d] = w.wall(B, OPP[da])
                if not any(seg.values()): continue
                if z0 == 8 and j == 10 and all(c in L.COURT for c in cs.values()): continue      # 露台边另做
                if z0 == 8 and j == 14 and 8 <= i <= 11: continue                                 # 头目厅门面另做
                rng = R('pier', i, j, z0); zs = {zone(c) for c in cs.values()}; F = facing(x, y, z0, 180); w.pierat[(i, j, z0)] = seg
                if z0 == 8:
                    dirs = [a for a, q in ((45, 'NE'), (135, 'SE'), (225, 'SW'), (315, 'NW')) if q in cs and not (j == 14 and cs[q] in L.COURT)]; rng.shuffle(dirs); straight = (seg.get('n') and seg.get('s') and not seg.get('e') and not seg.get('w')) or (seg.get('e') and seg.get('w') and not seg.get('n') and not seg.get('s'))
                    if straight and (i + j) % 2 and (i, j) not in KEEP_TREE: K.bark_post(g, F, H, rng, ''.join(q for q in ('rl' if seg.get('n') else 'fb') if not any(cs.get(c) in L.TREEC for c in {'r': ('NE', 'SE'), 'l': ('NW', 'SW'), 'f': ('SW', 'SE'), 'b': ('NW', 'NE')}[q])))
                    else: K.tree_pier(g, F, H, rng, dirs[:3 if len(dirs) > 2 else len(dirs)], collar=True); w.ccyl(x, y, .84, z0, z0 + H, 6, False)
                    continue
                hide = {'f': 's', 'b': 'n', 'r': 'e', 'l': 'w'}; sides = ''.join(q for q, d in hide.items() if not seg.get(d)); k += 1; K.pier(g, F, H, 'cards' if zs == {2} else 'warm', rng, sides, plate=([{'f': 0, 'r': 1, 'b': 2, 'l': 3}[q] for q in sides[:2]], k) if rng.random() < .75 else None)

def arches(w):
    """跨走廊的木拱和吊灯：隔一段一道，拱心离地 8 米多。"""
    g = w.g; seen = set()
    for cell in w.cells:
        for d in 'NE':
            b = w.nb(cell, d)
            if frozenset((cell, b)) not in w.E or b not in w.cells or zone(cell) == 3 or zone(b) == 3 or frozenset((cell, b)) in L.GATE_OF: continue
            if (cell[0] + cell[1]) % 2 or cell[0] == 9 and cell[1] >= 6: continue
            i, j = cell[0], cell[1]; V = ((i, j + 1), (i + 1, j + 1)) if d == 'N' else ((i + 1, j), (i + 1, j + 1))
            if not all((*v, 0.0) in w.pierat for v in V): continue
            A, B = [(-66.5 + 7 * v[0], 7.0 * v[1], H + .06) for v in V]; rng = R('arch', cell, d); c2 = zone(cell) == 2; Q = K.cross_arch(g, A, B, .30, 2.15, rng, 'blue' if c2 else 'wood', n=8)
            for P in (A, B): g.box(facing(*P, 180), -.26, .26, 0, .55, -.26, .26, 'blue' if c2 else 'wood', 'fblrt', (.8, 1), rng=rng)
            K.hang_lantern(g, Q, 1.15, 1.15, rng); w.lamp(Q.p(0, -.9, 0), 8.0, COOL if c2 else WARM, 'lantern'); seen.add(cell)
    return seen

def carpets(w):
    """长毯只铺在主路线上：跟着地毯走就不会迷路。"""
    use = set(); N = w.main
    for a, b in zip(N, N[1:]):
        if isinstance(a, tuple) and isinstance(b, tuple) and a in w.cells and b in w.cells and zone(a) != 3 and zone(b) != 3: use.add(frozenset((a, b)))
    w.rug = set(); w.turns = {}
    for axis in (0, 1):
        done = set()
        for e in sorted(use, key=lambda e: sorted(e)):
            a, b = sorted(e)
            if (b[0] - a[0], b[1] - a[1]) != ((1, 0) if axis == 0 else (0, 1)) or a in done: continue
            step = (1, 0) if axis == 0 else (0, 1); s = a
            while frozenset((s, (s[0] - step[0], s[1] - step[1]))) in use: s = (s[0] - step[0], s[1] - step[1])
            t = s
            while frozenset((t, (t[0] + step[0], t[1] + step[1]))) in use: done.add(t); t = (t[0] + step[0], t[1] + step[1])
            p = np.array([L.cx(s[0]), L.cy(s[1])]); q = np.array([L.cx(t[0]), L.cy(t[1])]); u = np.array(step, float); ext = []; tas = []
            for c, sg in ((s, -1), (t, 1)):
                n = (c[0] + step[0] * sg, c[1] + step[1] * sg); far = frozenset((c, n)) in w.E and n in w.rooms; o = (step[1], step[0]); turn = any(frozenset((c, (c[0] + o[0] * k, c[1] + o[1] * k))) in use for k in (-1, 1)); ext.append(3.9 if far else 0 if turn else 1.6); tas.append(far or not turn)
                if turn and not far: w.turns[c] = zone(c)
            runner(w.g, p - u * ext[0], q + u * ext[1], .014 if axis == 0 else .026, 'cool' if zone(s) == 2 else 'warm', tassel=tas); w.rug.add((s, t))

    for c in sorted(w.turns): medallion(w.g, L.cx(c[0]), L.cy(c[1]), L.floor_z(c) + .038, 1.72, 16)

# ==================================================================== 门洞和闸门
def portal(w, F, style='warm', sign=None, back=None, top=None, col=True, lights=True, rng=None, key=0, thick=1.0, plinth=True, cw=5.1, ch=7.2, W=6.0, HH=8.4, low=H - .1):
    """高 8.4 米的拱门洞，净宽 5.1、净高 7.2。F 在墙心地面，z 朝正面；top 是上方墙体的顶高（相对）。"""
    g = w.g; rng = rng or R('portal', key, style); body, rim, fz, cr = {'warm': ('wood', 'edge', 'frieze', 'crown'), 'cards': ('blue', 'brass', 'blue', 'crown'), 'night': ('bark', 'wood_l', 'wood', 'bark'), 'stone': ('stone', 'stone', 'frieze', 'crown')}[style]; q = thick / 2
    for k in (0, 1):
        G = F.at(yaw=180 * k); K.arch_frame(g, G, cw, ch, 0, q + .06, rim, 14, rng, t=.20); K.spandrel(g, G, cw, ch, W, HH - .55, q - .02, body, rng, 14, .20); K.cornice(g, G, -W / 2 - .12, W / 2 + .12, HH, rng, fz, cr, z=q + .02)
        for sg in (-1, 1):
            x = sg * W / 2; a = [(x, low, q - .02), (x, low, 0), (x, HH - .55, 0), (x, HH - .55, q - .02)]; g.quad(G, *(a if sg > 0 else [a[1], a[0], a[3], a[2]]), g.suv(body, q, HH - .55 - low, rng), ao=.85)
            x = sg * (W / 2 + .12); a = [(x, HH - .62, q + .2), (x, HH - .62, 0), (x, HH, 0), (x, HH, q + .2)]; g.quad(G, *(a if sg > 0 else [a[1], a[0], a[3], a[2]]), g.suv('wood', q, .6, rng), ao=.95)
            if plinth: g.cbox(G, *sorted((sg * (cw / 2 - .03), sg * (cw / 2 + .30))), 0, .95, 0, q + .12, .02, 'wood' if style != 'stone' else 'stone', ao=(.62, .95), rng=rng, edge='edge', back=False); style != 'stone' and K.inset(g, G, *sorted((sg * (cw / 2 + .03), sg * (cw / 2 + .24))), .15, .83, q + .12, .02, .04)
        g.cbox(G, -.22, .22, ch - .30, ch + .62, q - .05, q + .17, .03, 'frieze' if style != 'cards' else 'brass', bottom=True, rng=rng, edge='brass')                          # 拱心石
        G2 = G.at(0, ch + .16, q + .18); u = g.uvr('glow', 'mumglow'); g.quad(G2, (-.19, -.19, 0), (.19, -.19, 0), (.19, .19, 0), (-.19, .19, 0), u, 'M_Glow', 1, 0, .5)
        s_ = sign if k == 0 else back
        if s_: wh = {'lib': (4.2, 1.31), 'boss': (4.2, 1.31)}.get(s_, (3.3, .93 if s_ == 'short' else .72)); g.sign(G.at(0, HH + wh[1] / 2 + .10, q - .1), wh[0], wh[1], s_, t=.12, back=False); [g.box(G, sg * wh[0] * .36 - .05, sg * wh[0] * .36 + .05, HH, HH + .12, q - .22, q - .10, 'brass', 'flr', 1, rng) for sg in (-1, 1)]
        if lights:
            for sg in (-1, 1): K.sconce(g, G.at(sg * 3.5, 0, 0), 3.15, .57); w.lamp(G.p(sg * 3.3, 3.2, .9), 5.0, COOL if style == 'cards' else WARM)
    if top and top > HH + .3 and not (sign or back):
        for k in (0, 1): upper(w, F.at(yaw=180 * k), HH, top, 'warm' if style in ('warm', 'stone') else 'cards' if style == 'cards' else 'moon', rng, LN=7.0, fade=(.85, .5))
    if col:
        for sg in (-1, 1): w.fbox(F, *sorted((sg * cw / 2, sg * 3.5)), 0, HH, -.62, .62)

def leaves(w, key, F, h=5.0, back=True, cw=5.1, swing=100, rng=None):
    """一对花格闸门扇。back=True 向 -z 开。"""
    g = w.g; rng = rng or R('leaf', key); names = OBJ[key]
    for n, sg in zip(names, (-1, 1)):
        o = F.p(sg * cw / 2, 0, 0)
        with g.on(n, o): K.grille_leaf(g, F.at(sg * cw / 2, 0, 0), cw / 2 - .03, h, rng, -sg)
        cn = 'C_' + n[2:]; w.corigin[cn] = tuple(o); w.fbox(F, *sorted((sg * cw / 2, 0)), 0, h, -.10, .10, 'fblrt', cn); w.mover(n, 'turn', [0, 1, 0], (swing if back else -swing) * sg, 1.8, 'switch', collider=cn)

def sliding_shelf(w, key, F, dirx, dist=5.9, off=.66, style='warm', LN=5.7):
    """推拉书架：整面书架挂在地轨上，藏住后面的拱门。F 在门洞墙心，z 朝走廊；dirx=±1 是滑开的方向。"""
    g = w.g; rng = R('shelf', key); name = OBJ[key][0]; o = F.p(0, 0, off + .3); G = F.at(0, 0, off)
    with g.on(name, o):
        K.wall_face(g, G, LN, H, style, rng, top=True, zback=.06); W = LN / 2
        for sg in (-1, 1):
            for (y0, y1, z1) in ((.10, .92, .62), (.92, H - .62, .50), (H - .62, H, .60)): a = [(sg * W, y0, z1), (sg * W, y0, .06), (sg * W, y1, .06), (sg * W, y1, z1)]; g.quad(G, *(a if sg > 0 else [a[1], a[0], a[3], a[2]]), g.suv('wood', .6, y1 - y0, rng), ao=(.7, .7, 1, 1))
        B = G.at(0, 0, .06, yaw=180)                                                     # 背面：板壁和一朵菊花
        g.quad(B, (-W, .10, 0), (W, .10, 0), (W, H, 0), (-W, H, 0), g.suv('wood', LN, H, rng), ao=(.7, .7, .95, .95))
        for i in range(4):
            for (y0, y1) in ((.35, 1.45), (1.75, 4.05), (4.35, 5.6)): x = -W + .3 + i * (LN - .6) / 4; g.cbox(B, x + .08, x + (LN - .6) / 4 - .08, y0, y1, 0, .035, .015, 'wood_l', bottom=True, ao=(.85, 1), rng=rng, back=False, edge='edge')
        u = g.uvr('foliage', 'mum0'); r = .95; g.quad(B, (-r, 2.9 - r, .06), (r, 2.9 - r, .06), (r, 2.9 + r, .06), (-r, 2.9 + r, .06), u, 'M_Foliage')
        for x in (-W + .5, W - .5): g.lathe(Frame(G.p(x, .06, .34), G.y, G.x, G.z * -1), [(0, -.05), (.09, -.05), (.09, .05), (0, .05)], 8, 'brass')
    a, b = sorted((-dirx * LN / 2, dirx * (LN / 2 + dist))); g.box(F, a, b, .002, .028, off + .24, off + .44, 'brass', 'flrt', .95, rng); g.box(F, a, b, H + .10, H + .20, off + .22, off + .34, 'brass', 'fbtd', .95, rng)   # 地轨、吊轨
    for i in range(5): x = a + (b - a) * (i + .5) / 5; g.box(F, x - .05, x + .05, H + .04, H + .26, .3, off + .34, 'iron', 'flrtd', .9, rng)
    cn = 'C_' + name[2:]; w.corigin[cn] = tuple(o); w.fbox(G, -LN / 2, LN / 2, 0, H, .06, .62, 'fblrt', cn); v = F.d(dirx, 0, 0); w.mover(name, 'slide', [round(float(v[0]), 3), 0, round(float(v[1]), 3)], dist, 2.6, 'switch', collider=cn)

def lever(w, sid, F, sign='pull'):
    """放一座拉杆小书柜。F 在柜背中心地面，z 朝玩家。"""
    n = f'A_Book_{sid}'; K.lever_case(w.g, F, R('lever', sid), n, sign); w.fbox(F, -.68, .68, 0, 2.6, 0, .55); w.lamp(F.p(0, 2.9, .6), 5.5); v = F.d(0, 0, 1); w.mover(n, 'slide', [round(float(v[0]), 3), 0, round(float(v[1]), 3)], .12, .5, 'switch'); w.dev[sid] = (F.p(0, 0, 1.45), yaw_of(-v), n)
def term(w, sid, F):
    K.terminal(w.g, F, R('term', sid)); w.fbox(F, -.98, .98, 0, 1.5, -.44, .46); w.lamp(F.p(.68, 1.9, .3), 5.5, '#E6FFD9'); v = F.d(0, 0, 1); w.dev[sid] = (F.p(0, 0, 1.35), yaw_of(-v), None)

def note_stand(w, nid, F):
    """字条架：黄铜谱架托着一本摊开的书，便签立在书缝里发光。"""
    g = w.g; rng = R('note', nid); g.lathe(F, [(.22, 0), (.20, .035), (.05, .07), (.028, .12), (.028, .92), (.06, .98)], 8, 'brass'); G = F.at(0, 1.02, 0, pitch=-32); g.box(G, -.33, .33, -.012, .012, -.24, .24, 'wood', 'fblrtd', 1, rng); g.box(G, -.33, .33, .012, .05, .21, .24, 'brass', 'fbtlr', 1, rng); K.open_book(g, G.at(0, .014, 0), .56, .38, rng)
    k = int(nid[4:]); g.page(F.at(.02, 1.34, .02, pitch=-8), .20, .26, f'note{k % 8}', .08, b=.5); w.ccyl(*F.p(0, 0, 0)[:2], .30, F.o[2], F.o[2] + 1.2, 6); w.lamp(F.p(0, 1.5, .2), 4.5, '#FFE9C0'); v = F.d(0, 0, 1); w.dev[nid] = (F.p(0, 0, .95), yaw_of(-v), None)

def beacon(w, bid, x, y, z):
    K.beacon(w.g, facing(x, y, z, 180), R('beacon', bid)); w.ccyl(x, y, .80, z, z + 1.9, 8); w.lamp((x, y, z + 2.4), 12.0, '#FFE3A8', 'lantern'); w.dev[bid] = ((x, y, z), 0, None)

# ==================================================================== 靠墙的陈设
def dress(w):
    """走廊两侧的东西：一格最多一组，主路线上只放贴墙 0.65 米以内的，净宽留 5 米。"""
    g = w.g; order = 0
    for cell in w.cells:
        if cell[0] == 9 and 7 <= cell[1] <= 9 or cell in w.busy: continue
        rng = R('dress', cell); zn = zone(cell); faces = [d for d in 'NESW' if (cell, d) in w.wallface and (cell, d) not in w.niche and (cell, d) not in w.plain]
        if not faces: continue
        main = cell in w.mainset or cell in ((5, 1), (3, 4), (2, 13)); rng.shuffle(faces); d = faces[0]; F = w.frame(cell, d); sg = rng.choice((-1, 1)); z = L.floor_z(cell)
        if zn == 3: garden_edge(w, cell, faces, rng, main); continue
        if rng.random() < (.10 if len(faces) > 1 else .2): continue
        kinds = ['ladder', 'cart', 'desk', 'mums', 'stacks', 'ladder', 'stacks', 'stool'] + ([] if main else ['spill', 'arm', 'globe', 'spill']); k = kinds[(order * 5 + rng.randrange(3)) % len(kinds)]; order += 1; x = sg * rng.uniform(.9, 1.7)
        if k == 'ladder': K.rail(g, F, -2.75, 2.75, rng=rng); K.ladder(g, F.at(x, 0, 0), rng); w.fbox(F, x - .30, x + .30, 0, 2.2, .6, 1.33, 'flrt'); K.book_stack(g, F.at(x - sg * .75, 0, .98), 4, rng)
        elif k == 'cart': K.cart(g, F.at(x, 0, .98, yaw=rng.uniform(-4, 4)), rng); w.fbox(F, x - .58, x + .58, 0, 1.25, .6, 1.27, 'flrt')
        elif k == 'desk':
            K.table(g, F.at(x, 0, .98), 1.35, .58, rng=rng); K.banker(g, F.at(x + .38, .78, .90), rng, 1.1); K.open_book(g, F.at(x - .2, .784, 1.0, yaw=rng.uniform(-12, 12)), .42, .30, rng); K.stool(g, F.at(x - sg * 1.1, 0, 1.0), rng); w.fbox(F, x - .70, x + .70, 0, .95, .6, 1.28, 'flrt'); w.lamp(F.p(x + .38, 1.3, 1.1), 4.5, '#E9FFD8')
        elif k == 'mums':
            for q in (-.38, .38): K.pot_mums(g, F.at(x + q, 0, .92), rng, rng.uniform(.8, 1.0), rng.choice((0, .55, .72)))
            w.fbox(F, x - .65, x + .65, 0, 1.0, .6, 1.18, 'flrt')
        elif k == 'stacks':
            for q in range(3): K.book_stack(g, F.at(x + (q - 1) * .44, 0, .95 + rng.uniform(-.03, .06), yaw=rng.uniform(-15, 15)), rng.randint(3, 8), rng)
            w.fbox(F, x - .66, x + .66, 0, .7, .6, 1.2, 'flrt')
        elif k == 'stool': K.stool(g, F.at(x, 0, .94), rng); K.book_stack(g, F.at(x, .475, .94), 3, rng); K.book_stack(g, F.at(x + .5, 0, .95), 5, rng); w.fbox(F, x - .25, x + .72, 0, .7, .6, 1.17, 'flrt')
        elif k == 'spill': K.spill(g, F.at(x, 0, 1.18), .62, rng.randint(6, 12), rng, 6); w.fbox(F, x - .5, x + .5, 0, .6, .6, 1.6, 'flrt')
        elif k == 'arm': K.armchair(g, F.at(x, 0, 1.12, yaw=sg * -8), rng, rng.choice(('wine', 'blue'))); K.floor_lamp(g, F.at(x + sg * .75, 0, .95), rng); w.fbox(F, x - .56, x + .56, 0, 1.0, .6, 1.58, 'flrt'); w.lamp(F.p(x + sg * .75, 1.75, 1.0), 5.0); w.spot(f'sit_{cell[0]}_{cell[1]}', 'sit', '扶手椅', F.p(x, .52, 1.2), yaw_of(F.d(0, 0, 1)))
        elif k == 'globe': K.globe(g, F.at(x, 0, 1.12), .42, rng); w.ccyl(*F.p(x, 0, 1.12)[:2], .52, z, z + 1.4, 8)
        if len(faces) > 1 and rng.random() < .55:                                          # 对面墙上一对壁灯
            G = w.frame(cell, faces[1]); q = .62 if zn == 2 else .50
            for x in (-2.86, 2.86): K.sconce(g, G.at(x, 0, 0), 2.9, q)
            w.lamp(G.p(0, 3.0, 1.0), 6.0, COOL if zn == 2 else WARM)

def garden_edge(w, cell, faces, rng, main):
    """三区墙脚：菊花从地板缝里开出来，藤从书架顶上垂下来。"""
    g = w.g
    for d in faces:
        F = w.frame(cell, d); x = -2.6
        while x < 2.6:
            if rng.random() < .52: K.bush(g, F.at(x, 0, .78 + rng.uniform(0, .10)), rng.uniform(.8, 1.35), rng.uniform(.45, .85), rng, n=2)
            x += rng.uniform(.8, 1.5)
        if rng.random() < .55: K.ivy(g, F.at(rng.uniform(-2.2, 2.2), H - .1, .74), rng.uniform(.7, 1.0), rng.uniform(1.6, 3.8), rng)
    for _ in range(rng.randint(2, 4)):                                                      # 缝里的几朵
        x, y = L.cx(cell[0]) + rng.uniform(-2.6, 2.6), L.cy(cell[1]) + rng.uniform(-2.6, 2.6); F = facing(x, y, L.UP, rng.uniform(0, 360)); r = g.uvr('foliage', 'grass'); q = rng.uniform(.3, .5); [g.quad(F.at(yaw=t), (-q, 0, 0), (q, 0, 0), (q, q * .7, 0), (-q, q * .7, 0), r, 'M_Foliage', (.7, .7, 1, 1), (0, 0, .4, .4), 0, [(0, 1, 0)] * 4) for t in (0, 80)]; K.flower(g, F.at(0, rng.uniform(.14, .3), 0, pitch=rng.uniform(-25, 25)), rng.uniform(.12, .2), rng, rng.choice(('mum0', 'mum0', 'mum1')))
    if main and rng.random() < .8: x, y = L.cx(cell[0]) + rng.uniform(-1.8, 1.8), L.cy(cell[1]) + rng.uniform(-1.8, 1.8); K.sheet(g, facing(x, y, L.UP + .012, rng.uniform(0, 360)), .30, .38, rng)
    if rng.random() < .55: drift(g, rng, (L.cx(cell[0]), L.cy(cell[1])), 2.6, L.UP + 2.4, L.UP + 6.2, 3)
    if (cell[0] + cell[1]) % 2 == 0:                                                       # 枝头挂灯
        F = w.frame(cell, faces[0]); s = rng.choice((-1, 1)); q = rng.uniform(2.5, 3.3); P = [F.p(0, H - .25, .34), F.p(.10 * s, H + 1.0, .72), F.p(.45 * s, H + 1.95, q * .52), F.p(.95 * s, H + 2.45, q), F.p(1.35 * s, H + 2.60, q + .75)]; g.tube(P, [.27, .20, .15, .09, .035], 6, 'bark', ao=(.75, 1, 1)); K.leafball(g, P[4], rng.uniform(.75, 1.0), rng, 4); K.leafball(g, P[2] + [0, 0, .25], rng.uniform(.7, .95), rng, 3)
        K.hang_lantern(g, facing(*P[3], 0), H + 2.45 - 5.1, 1.0, rng); w.lamp(P[3] - [0, 0, H + 2.45 - 5.4], 8.0, WARM, 'lantern')

def pick_niches(w):
    """长视线尽头的墙做成端景。"""
    cand = []
    for cell in w.cells:
        for d in 'NESW':
            if not w.wall(cell, d) or (cell, d) in w.plain or cell[0] == 9 and 7 <= cell[1] <= 9: continue
            n = 0; c = cell
            while frozenset((c, w.nb(c, OPP[d]))) in w.E and n < 9: c = w.nb(c, OPP[d]); n += 1
            cand.append((-n - (.5 if cell in w.mainset else 0), cell, d, n))
    cyc = {1: ['window', 'clock', 'fire', 'banner', 'window', 'globe', 'board'], 2: ['window', 'globe', 'clock', 'window', 'board'], 3: ['window', 'window', 'banner', 'window']}; cnt = {1: 0, 2: 0, 3: 0}; cap = {1: 26, 2: 9, 3: 22}; used = []
    for s_, cell, d, n in sorted(cand, key=lambda t: (t[0], t[1], t[2])):
        zn = zone(cell)
        if n < 1 or cnt[zn] >= cap[zn] or any(c == cell for c, _ in used): continue
        k = cyc[zn][cnt[zn] % len(cyc[zn])]
        if k in ('globe', 'banner') and cell in w.mainset and n < 1: k = 'window'
        w.niche[(cell, d)] = k; used.append((cell, d)); cnt[zn] += 1

def wall_colliders(w):
    """隔墙合并成长条盒：同一直线、同一标高、同一高度的段连成一条。"""
    segs = {}
    for cell in list(w.cells) + sorted((L.LOBBY | L.DOMEC | L.TREEC | L.COURT)):
        if cell[0] == 9 and 7 <= cell[1] <= 9: continue
        for d in 'NESW':
            if not w.wall(cell, d): continue
            b = w.nb(cell, d); c, r = cell; z = L.floor_z(cell); t = max(z + H, L.UP + H if (d == 'N' and r == 9 and b not in L.COURT) else 0)
            if d == 'N' and r == 9 and b in L.COURT: t = L.UP
            if d == 'S' and r == 10 and cell in L.COURT: t = L.UP + 1.6                       # 露台南缘只有栏杆
            if d in 'NS': key = ('h', r + (d == 'N'), c)
            else: key = ('v', c + (d == 'E'), r)
            if w.top(cell, d) - z > 9 and not (r == 9 and d == 'N') and not (cell in L.COURT and d == 'S'): t = max(t, z + 11.0)     # 高墙的碰撞也高，相机钻不进去
            z0, z1 = segs.get(key, (z, t)); segs[key] = (min(z0, z), max(z1, t))
    for kind in 'hv':
        lines = {}
        for (k, a, b), zz in segs.items():
            if k == kind: lines.setdefault(a, []).append((b, zz))
        for a, items in sorted(lines.items()):
            items.sort(); i = 0
            while i < len(items):
                j = i
                while j + 1 < len(items) and items[j + 1][0] == items[j][0] + 1 and items[j + 1][1] == items[i][1]: j += 1
                p0 = 7.0 * items[i][0] - .62; p1 = 7.0 * (items[j][0] + 1) + .62; q = 7.0 * a; z0, z1 = items[i][1]
                if kind == 'h': w.cbox(-66.5 + p0, -66.5 + p1, q - .62, q + .62, z0, z1)
                else: w.cbox(-66.5 + q - .62, -66.5 + q + .62, p0, p1, z0, z1)
                i = j + 1

# ==================================================================== 前厅
def tall_wall(w, F, LN, y0, y1, rng, style='warm', fade=(.95, .45)): upper(w, F, y0, y1, style, rng, LN, fade)

def lobby(w):
    g = w.g; rng = R('lobby'); ao = lambda x, y: .5 + .5 * min(1, min(10.5 - abs(x), y, 14 - y) / 1.7); ground(g, -10.5, 10.5, 0, 14, 0, 'M_FloorWood', ao, 9, 6); medallion(g, 0, 7.2, .016, 3.4)
    runner(g, (0, .9), (0, 3.95), .012); runner(g, (-3.55, 3.6), (-10.0, 3.6), .006); runner(g, (0, 10.6), (0, 13.3), .012)
    # 南墙：大门、菊花大花窗
    for x in (-7.875, 7.875): F = facing(x, 0, 0, 0); K.wall_face(g, F, 5.25, H, 'warm', R('lob', x), top=False); tall_wall(w, F, 5.25, H, 19.5, R('lobu', x))
    F = facing(0, 0, 0, 0); g.quad(F, (-5.25, 0, .42), (5.25, 0, .42), (5.25, 19.5, .42), (-5.25, 19.5, .42), g.suv('wine', 10.5, 19.5, rng), ao=(.62, .62, .6, .6))
    for sg in (-1, 1): K.pilaster(g, F, sg * 4.72, .9, 0, 18.4, 'pilaster', .42, .86, (.8, .7), .05, rng); g.cbox(F, *sorted((sg * 4.2, sg * 5.25)), 0, 1.0, .42, .98, .03, 'wood', ao=(.6, .95), rng=rng, back=False, edge='edge')
    for sg in (-1, 1): w.fbox(F, *sorted((sg * 1.70, sg * 2.06)), 0, 5, .5, .96, 'flr'); w.fbox(F, *sorted((sg * 4.18, sg * 5.27)), 0, 8, .5, .98, 'flr')
    K.cornice(g, F, -5.3, 5.3, 19.5, rng, z=.9); K.arch_frame(g, F, 3.4, 5.0, .42, .95, 'edge', 10, rng, t=.34); g.quad(F, (-1.7, 0, .46), (1.7, 0, .46), (1.7, 5.0, .46), (-1.7, 5.0, .46), g.suv('wood_d', 3.4, 5, rng), ao=.6)
    for sg in (-1, 1):                                                                      # 双扇大门，门缝透光
        for y0, y1 in ((.35, 1.25), (1.45, 3.25)): g.cbox(F, *sorted((sg * .16, sg * 1.52)), y0, y1, .46, .56, .03, 'panel' if y0 < 1 else 'wood', bottom=True, ao=(.85, 1), rng=rng, back=False, edge='edge')
        g.lathe(Frame(F.p(sg * .10, 1.32, .52), F.x, F.z, F.y * -1), [(0, 0), (.07, .0), (.07, .05), (0, .08)], 8, 'brass')
    g.glow(F, (-.035, .05, .49), (.035, .05, .49), (.035, 4.4, .49), (-.035, 4.4, .49), 'bulb'); g.glow(F, (-1.6, .02, .47), (1.6, .02, .47), (1.6, .07, .47), (-1.6, .07, .47), 'bulb'); q = g.uvr('glow', 'warm'); n = 8
    for i in range(0, n, 2): P = [(1.55 * math.cos(math.pi * (i + k) / n), 3.42 + 1.42 * math.sin(math.pi * (i + k) / n), .50) for k in range(3)]; g.quad(F, (0, 3.42, .50), *P, (((q[0] + q[2]) / 2, q[1]), (q[2], q[3]), (q[2], q[3]), (q[0], q[3])), 'M_Glow')
    for i in range(1, 6): a = math.pi * i / 6; g.tube([F.p(0, 3.42, .52), F.p(1.55 * math.cos(a), 3.42 + 1.42 * math.sin(a), .52)], .025, 4, 'brass')
    C = F.at(0, 11.4, .50); r = 4.05; u = g.uvr('glow', 'rose'); mx, my, hx, hy = (u[0] + u[2]) / 2, (u[1] + u[3]) / 2, (u[2] - u[0]) / 2, (u[3] - u[1]) / 2; n = 24
    for i in range(0, n, 2): P = [2 * math.pi * (i + k) / n for k in range(3)]; g.quad(C, (0, 0, 0), *[(r * math.cos(t), r * math.sin(t), 0) for t in P], ((mx, my), *[(mx + hx * math.cos(t), my + hy * math.sin(t)) for t in P]), 'M_Glow', 1, 0, .5)
    D = Frame(C.o, C.x, C.z, C.y * -1); g.lathe(D, [(r - .06, 0), (r - .02, .24), (r + .22, .36), (r + .46, .28), (r + .50, .0)][::-1], 32, 'brass', ao=(.8, 1)); 
    for i in range(12): a = 2 * math.pi * i / 12; g.tube([C.p(.62 * math.cos(a), .62 * math.sin(a), .06), C.p(r * math.cos(a), r * math.sin(a), .06)], .045, 4, 'brass')
    g.lathe(D, [(.66, 0), (.66, .12), (.52, .12)], 16, 'brass'); g.sign(F.at(0, 6.35, .60), 4.0, 1.25, 'lib'); w.lamp((0, 1.6, 10.0), 14, '#FFD0A0'); w.lamp((0, 1.4, 3.6), 6)
    # 东西两侧、北墙
    for cell, d, ni in (((8, 1), 'W', 'board'), ((10, 0), 'E', None), ((10, 1), 'E', None), ((8, 1), 'N', 'clock'), ((10, 1), 'N', 'fire')):
        if ni: w.niche[(cell, d)] = ni
        wall_side(w, cell, d, 'warm', 0, 'lob')
    # 借还处：一字长台，菱形木板，绿罩灯
    F = facing(6.0, 6.6, 0, 270); g.cbox(F, -3.1, 3.1, 0, 1.04, -.36, .36, .03, 'panel', ao=(.62, 1), rng=rng, edge='edge', over={'l': 'wood', 'r': 'wood', 'b': 'wood'}); g.cbox(F, -3.25, 3.25, 1.04, 1.12, -.50, .52, .025, 'wood_l', bottom=True, rng=rng, edge='edge')
    for x in (-2.2, 2.2): K.banker(g, F.at(x, 1.12, 0), rng, 1.25); w.lamp(F.p(x, 1.7, .3), 5, '#E9FFD8')
    g.sign(F.at(0, .56, .37), 1.9, .59, 'desk'); K.book_stack(g, F.at(-1.2, 1.12, .05), 5, rng); K.open_book(g, F.at(.3, 1.12, .1), .56, .38, rng); K.book_stack(g, F.at(1.2, 1.12, -.1, yaw=30), 3, rng); g.lathe(F.at(-.5, 1.12, .2), [(.09, 0), (.09, .02), (.075, .05), (.03, .09), (.012, .10), (.018, .13), (0, .15)], 10, 'brass'); w.fbox(F, -3.25, 3.25, 0, 1.12, -.5, .52)
    K.chair(g, F.at(.4, 0, -1.1, yaw=-14), rng); K.cart(g, F.at(-2.2, 0, -1.7, yaw=80), rng); w.fbox(F, -2.55, -1.85, 0, 1.2, -2.3, -1.1); K.spill(g, F.at(2.0, 0, -2.0), .8, 9, rng); w.fbox(F, 1.6, 2.4, 0, .7, -2.4, -1.6)
    # 导览牌、阅读角
    G = facing(-8.4, 7.0, 0, 100); [g.cbox(G, x - .06, x + .06, 0, 2.5, -.06, .06, .015, 'wood', ao=(.6, 1), rng=rng) for x in (-1.0, 1.0)]; g.sign(G.at(0, 1.62, .06), 1.86, 1.05, 'guide', t=.12, back=False); g.quad(G, (.98, 1.05, -.07), (-.98, 1.05, -.07), (-.98, 2.2, -.07), (.98, 2.2, -.07), g.suv('wood', 2, 1.1, rng)); w.fbox(G, -1.08, 1.08, 0, 2.5, -.1, .12)
    for x, yw, cl in ((-1.15, 28, 'wine'), (1.15, -28, 'blue')): K.armchair(g, facing(-6.0 + x * .9, 12.0, 0, 180).at(yaw=yw * -1), rng, cl)
    K.side_table(g, facing(-6.0, 12.35, 0, 180), rng); K.banker(g, facing(-6.0, 12.35, .62, 180), rng, .9); w.cbox(-7.6, -4.4, 11.5, 12.6, 0, 1.0); w.lamp((-6, 12.0, 1.4), 5, '#E9FFD8'); w.spot('sit_lobby_a', 'sit', '前厅扶手椅', (-7.03, 11.95, .52), 180); w.spot('sit_lobby_b', 'sit', '前厅扶手椅', (-4.97, 11.95, .52), 180)
    # 两道横跨的大木拱，正中吊着枝形灯
    for y in (4.67, 9.33):
        for x, yw in ((-10.5, 90), (10.5, 270)): G = facing(x, y, 0, yw); g.cbox(G, -.34, .34, H, 9.1, .4, 1.05, .04, 'pilaster', bottom=True, ao=(.8, 1), rng=rng); g.cbox(G, -.44, .44, 9.1, 9.5, .3, 1.2, .04, 'frieze', bottom=True, rng=rng, edge='brass')
        Q = K.cross_arch(g, (-9.6, y, 0), (9.6, y, 0), 9.4, 12.4, rng, 'wood', n=14, w=.6, t=.6)
    for x in (-4.2, 0, 4.2): z = 9.4 + 3.0 * (1 - abs(x / 9.6) ** 2.2); g.box(facing(x, 7.0, z + .15, 90), -2.33, 2.33, 0, .32, -.16, .16, 'wood', 'fbtd', .9, rng)
    c = facing(0, 7.0, 8.1, 0); g.tube([(0, 7, 12.5), (0, 7, 9.6)], .03, 5, 'brass'); K.candle_ring(g, c, 1.7, 12, rng); K.candle_ring(g, c.at(0, .75, 0), 1.0, 8, rng); w.lamp((0, 7, 8.4), 12); drift(g, rng, (0, 7), 7, 3.5, 8.5, 12, keep=lambda x, y: abs(x) > 2.4)

# ==================================================================== 穹顶阅览厅
def dome_hall(w):
    g = w.g; rng = R('dome'); cx, cy = L.DOME; ao = lambda x, y: .46 + .54 * min(1, min(10.5 - abs(x - cx), 10.5 - abs(y - cy)) / 1.8); ground(g, cx - 10.5, cx + 10.5, cy - 10.5, cy + 10.5, 0, 'M_FloorWood', ao, 9, 9); medallion(g, cx, cy, .016, 6.2, 24)
    for (c, r) in sorted(L.DOMEC):
        for d in 'NESW':
            b = w.nb((c, r), d)
            if b in L.DOMEC or not w.wall((c, r), d): continue
            if (c, r, d) == (3, 4, 'S'): w.niche[((c, r), d)] = 'fire'
            wall_side(w, (c, r), d, 'warm', 0, 'dome')
            F = w.frame((c, r), d)
            if (c, r, d) in ((2, 4, 'W'), (4, 6, 'E'), (4, 4, 'E'), (2, 6, 'W')): x = rng.uniform(-1.5, 1.5); K.rail(g, F, -2.75, 2.75, rng=rng); K.ladder(g, F.at(x, 0, 0), rng); w.fbox(F, x - .3, x + .3, 0, 2.2, .6, 1.33, 'flrt')
    # 八根柱、柱头圈、穹顶
    n = 32; Rr = 8.8; Z0, Z1, ZT, Rt = 8.5, 9.6, 13.2, 5.6; ctr = facing(cx, cy, 0, 180)
    for k in range(8):
        a = math.radians(22.5 + 45 * k); x, y = cx + Rr * math.cos(a), cy + Rr * math.sin(a); F = facing(x, y, 0, math.degrees(math.atan2(-math.cos(a), -math.sin(a)))); g.cbox(F, -.52, .52, 0, .55, -.52, .52, .04, 'stone', ao=(.6, 1), rng=rng); g.lathe(F, [(.46, .55), (.50, .66), (.36, .95), (.34, Z0 - 1.0)], 12, 'pilaster', ao=(.8, 1, 1, .95), vert=True); g.lathe(F, [(.34, Z0 - 1.0), (.42, Z0 - .92), (.38, Z0 - .75), (.58, Z0 - .15)], 12, 'edge', ao=(.95, .85)); g.cbox(F, -.62, .62, Z0 - .15, Z0 + .02, -.62, .62, .03, 'wood_l', bottom=True, rng=rng, edge='brass'); g.lathe(F, [(.41, 2.6), (.43, 2.68), (.41, 2.76)], 12, 'brass')
        K.sconce(g, F.at(0, 0, -.18), 3.3, .55); w.lamp(F.p(0, 3.3, .9), 6); w.ccyl(x, y, .56, 0, 8.5, 8, False)
    g.lathe(ctr, [(Rr - .5, Z1), (Rr - .5, Z0)], n, 'frieze', turns=1.0); g.lathe(ctr, [(Rr - .5, Z0), (Rr + .5, Z0)], n, 'wood_d', ao=(.8, .7)); g.lathe(ctr, [(Rr + .5, Z0), (Rr + .5, Z1)], n, 'frieze', turns=1.0, ao=(.8, .7)); g.lathe(ctr, [(Rr - .32, Z1 + .16), (Rr - .62, Z1 + .02), (Rr - .5, Z1)], n, 'brass')
    prof = [(Rt, ZT)] + [(Rt + (Rr - .4 - Rt) * math.sin(t * math.pi / 2), Z1 + .1 + (ZT - Z1 - .1) * math.cos(t * math.pi / 2)) for t in (.18, .34, .49, .63, .76, .88, 1.0)]
    for i in range(16):
        a0, a1 = 360 / 16 * i, 360 / 16 * (i + 1); m = math.radians(a0); g.lathe(ctr, prof, 2, a0=a0, a1=a1, ao=(.74, .86, .97, 1), uv=NAVY(g)); P = [ctr.p(r * .985 * math.cos(m), y - .03, r * .985 * math.sin(m)) for r, y in prof]; g.tube(P, .10, 5, 'brass')
    for i in range(64):                                                                      # 穹顶上的星
        t = rng.uniform(.10, .97); r = Rt + (Rr - .4 - Rt) * math.sin(t * math.pi / 2); y = Z1 + .1 + (ZT - Z1 - .1) * math.cos(t * math.pi / 2); a = rng.uniform(0, 6.283); p = np.array(ctr.p(r * .985 * math.cos(a), y - .03, r * .985 * math.sin(a))); n_ = np.array([cx, cy, Z1 - 1.5]) - p; n_ /= np.linalg.norm(n_); star(g, p, n_, rng.choice((.07, .10, .10, .16, .24)), rng)
    g.disc(ctr, Rt, ZT, 32, strip='wine', up=False, r0=2.2, ao=(.9, .8)); g.disc(ctr, 2.2, ZT - .01, 16, strip='wood_l', up=False, ao=(.95, .9)); g.band(ctr.at(0, ZT - .05, 0), Rt + .05, .2, .22, 32); g.band(ctr.at(0, ZT - .05, 0), 2.3, .16, .2, 24)
    for k in range(4):                                                                      # 方厅四角的平顶
        for i in range(8):
            t0, t1 = math.radians(k * 90 + i * 11.25), math.radians(k * 90 + (i + 1) * 11.25); q = lambda t: ((cx + 10.5 * (math.cos(t) / max(abs(math.cos(t)), abs(math.sin(t))))), cy + 10.5 * (math.sin(t) / max(abs(math.cos(t)), abs(math.sin(t))))); p = lambda t: (cx + (Rr + .3) * math.cos(t), cy + (Rr + .3) * math.sin(t)); a, b, c, d = p(t0), q(t0), q(t1), p(t1); wq(g, [(*d, Z1), (*c, Z1), (*b, Z1), (*a, Z1)], g.suv('wood_d', 1.7, 1.7, rng), 'M_Trim', .62); wq(g, [(*a, 10.05), (*b, 10.05), (*c, 10.05), (*d, 10.05)], g.suv('wood', 1.7, 1.7, rng), 'M_Trim', .85)
    out = [(Rr + .55, 10.05), (Rr + .55, 11.0), (Rr + .75, 11.1), (Rr + .75, 11.35)] + [((Rr + .3) * math.cos(t * math.pi / 2), 11.35 + 5.0 * math.sin(t * math.pi / 2)) for t in (0, .25, .48, .7, .88)] + [(.9, 16.5)]; g.lathe(ctr, out, n, 'wine', ao=(.8, 1), turns=6)      # 外壳
    for k in range(16): m = math.radians(22.5 * k); g.tube([ctr.p(r * 1.012 * math.cos(m), y + .02, r * 1.012 * math.sin(m)) for r, y in out[4:]], .12, 4, 'brass')
    top = ctr.at(0, 16.45, 0); g.lathe(top, [(1.1, 0), (1.0, .2), (.8, .3), (.8, 1.6), (1.1, 1.7), (1.0, 1.9), (.5, 2.6), (.12, 3.0), (.18, 3.3), (0, 3.6)], 12, 'brass'); g.lathe(top, [(.83, .4), (.83, 1.5)], 12, mat='M_Glow', uv=g.uvr('glow', 'lantern'), b=.6)
    # 倒挂在穹顶上的整张阅览桌
    G = Frame((cx, cy, ZT - .02), (0, 1, 0), (0, 0, -1), (-1, 0, 0)).at(scale=1.42); reading_table(w, G, rng, True)
    G = Frame((cx, cy, 0.02), (0, 1, 0), (0, 0, 1), (1, 0, 0)); reading_table(w, G, rng, False); w.cbox(cx - 1.45, cx + 1.45, cy - 3.6, cy + 3.6, 0, .95)
    term(w, 'term1', facing(cx - 2.35, cy, 0, 270)); w.lamp((cx, cy, 10.6), 14, '#F4FFD8'); w.lamp((cx, cy, 2.2), 6)
    page_ring(w, 'A_Pages_Dome', (cx, cy), 2.4, 6.6, 2.6, 10.4, 26, 90); w.spot('look_dome', 'look', '倒挂的阅览桌', (cx - 6.2, cy - 2.2, 0), 70)
    for x, y, yw in ((cx - 8.3, cy + 8.3, 135), (cx + 8.3, cy + 8.3, 225), (cx + 8.3, cy - 8.3, 315)): F = facing(x, y, 0, yw); K.armchair(g, F, rng, rng.choice(('wine', 'blue'))); K.floor_lamp(g, F.at(.8, 0, .0), rng); K.side_table(g, F.at(-.8, 0, .1), rng); K.book_stack(g, F.at(-.8, .62, .1), 3, rng); w.ccyl(x, y, .95, 0, 1.0, 8); w.lamp(F.p(.8, 1.8, .2), 5.5)
    K.globe(g, facing(cx - 8.2, cy - 8.2, 0, 45), .75, rng); w.ccyl(cx - 8.2, cy - 8.2, .95, 0, 1.8, 8)

def reading_table(w, F, rng, lit):
    """长阅览桌一整套：桌、椅、灯、书、摊开的页。倒挂的那张用同一套，放大并点亮。"""
    g = w.g; K.table(g, F, 7.0, 1.7, .78, rng, legs=6)
    for i in range(3):
        G = F.at(-2.3 + 2.3 * i, .784, 0); K.banker(g, G, rng, 1.3)
        if not lit: continue
    for i in range(4):
        for sg in (-1, 1):
            if not lit and i == 1 and sg < 0: continue
            K.chair(g, F.at(-2.75 + 1.85 * i + rng.uniform(-.1, .1), 0, sg * (1.18 + rng.uniform(0, .12)), yaw=(180 if sg > 0 else 0) + rng.uniform(-9, 9)), rng)
    for x, z, k in ((-2.9, .35, 'o'), (-1.3, -.4, 'o'), (-.6, .45, 's'), (.7, -.38, 'o'), (1.3, .42, 's'), (2.9, -.3, 's'), (3.0, .4, 'o')):
        G = F.at(x, .784, z, yaw=rng.uniform(-20, 20)); K.open_book(g, G, .5, .34, rng) if k == 'o' else K.book_stack(g, G, rng.randint(2, 5), rng)
    for _ in range(6): K.sheet(g, F.at(rng.uniform(-3.2, 3.2), .787, rng.uniform(-.6, .6), yaw=rng.uniform(0, 360)), .2, .26, rng)

# ==================================================================== 中轴大台阶和露台
def stair_steps(w, x0, x1, y0, y1, z0, z1, n, rng, axis='y', carpet=None, strip='wood_l', riser='panel'):
    """直跑楼梯：从 (y0,z0) 走到 (y1,z1)，n 级；踏步前沿有亮边，中间可铺毯。"""
    g = w.g; dy = (y1 - y0) / n; dz = (z1 - z0) / n; up = dz * dy > 0; xs = [x0, x1] if not carpet else [x0, (x0 + x1) / 2 - 1.2, (x0 + x1) / 2 + 1.2, x1]; u0, u1 = w.a['carpet'][carpet or 'warm']; s = 0.0; ln = abs(dy) + abs(dz)
    if dz < 0: y0, y1, z0, z1, dy, dz = y1, y0, z1, z0, -dy, -dz                                # 一律从低往高做
    for i in range(n):
        ya, yb = y0 + dy * i, y0 + dy * (i + 1); za, zb = z0 + dz * i, z0 + dz * (i + 1)
        for k in range(len(xs) - 1):
            a, b = xs[k], xs[k + 1]; cp = carpet and k == 1; R_ = [(a, ya, za), (b, ya, za), (b, ya, zb), (a, ya, zb)]; T_ = [(a, ya, zb), (b, ya, zb), (b, yb, zb), (a, yb, zb)]
            if dy < 0: R_ = [R_[1], R_[0], R_[3], R_[2]]; T_ = T_[::-1]
            if cp: va, vb, vc = s / 6.4, (s + abs(dz)) / 6.4, (s + ln) / 6.4; f = lambda P, vv: [((u0 if (p[0] == a) == (dy > 0) else u1), v) for p, v in zip(P, vv)]; wq(g, R_, f(R_, (va, va, vb, vb)), 'M_Carpet', (.72, .72, .95, .95)); wq(g, T_, f(T_, (vb, vb, vc, vc) if dy > 0 else (vc, vc, vb, vb)), 'M_Carpet', 1.0)
            else: wq(g, R_, g.suv(riser, abs(b - a), dz, rng) if riser != 'panel' else g.suv('wood', abs(b - a), dz, rng), 'M_Trim', (.7, .7, .9, .9)); wq(g, T_, g.suv(strip, abs(b - a), abs(dy), rng), 'M_Trim', (1, 1, .82, .82) if dy > 0 else (.82, .82, 1, 1))
        s += ln
        if carpet: g.box(facing((x0 + x1) / 2, ya + (.02 if dy > 0 else -.02), za, 180 if dy > 0 else 0), -1.28, 1.28, .02, .05, -.01, .032, 'brass', 'ftlr', 1, rng)

def grand_stairs(w):
    g = w.g; rng = R('stairs'); x = 2.92
    ground(g, -3.5, 3.5, 49, 51, 0, 'M_FloorWood', lambda a, b: .55 if abs(a) > 3 else 1, 3, 1); stair_steps(w, -x, x, 51.0, 58.5, 0, 4, 25, rng, carpet='warm'); stair_steps(w, -x, x, 61.5, 69.0, 4, 8, 25, rng, carpet='warm'); ground(g, -3.5, 3.5, 58.5, 61.5, 4, 'M_FloorWood', lambda a, b: .6 if abs(a) > 3 else 1, 3, 1); runner(g, (0, 58.5), (0, 61.5), 4.012, tassel=(0, 0)); ground(g, -3.5, 3.5, 69.0, 70.6, 7.994, 'M_FloorWood', None, 3, 1); runner(g, (0, 49.0), (0, 51.0), .02, tassel=(1, 0))
    for sg in (-1, 1):
        for r in (7, 8):                                                                     # 台阶两侧还是书架
            F = facing(sg * 3.5, L.cy(r), 0, 270 if sg > 0 else 90); K.wall_face(g, F, 5.9, H, 'warm', R('stw', sg, r), top=True, rich=.6)
            Q = facing(sg * 3.5, 7 * r, 0, 270 if sg > 0 else 90); K.pier(g, Q, H, 'warm', rng, 'f')
        pts = [(49.0, 0.0), (51.0, 0.0), (58.5, 4.0), (61.5, 4.0), (69.0, 8.0), (70.0, 8.0)]; q = sg * 2.86                                                                       # 斜的踢脚梁，盖住台阶和书架的交线
        for (ya, za), (yb, zb) in zip(pts, pts[1:]):
            P, Q_ = ((q, ya), (q, yb)) if sg < 0 else ((q, yb), (q, ya)); a, b = (za, zb) if sg < 0 else (zb, za)
            vw(g, P, Q_, a - .05, a + .42, 'wood', rng, (.7, .7, 1, 1), z0b=b - .05, z1b=b + .42); T_ = [(P[0], P[1], a + .42), (Q_[0], Q_[1], b + .42), (sg * 3.05, Q_[1], b + .42), (sg * 3.05, P[1], a + .42)]; wq(g, T_, g.suv('edge', math.dist(P, Q_), .2, rng), 'M_Trim', 1)
        rl = [np.array([sg * 2.78, y, L.stair_z(y) + 1.0]) for y in (50.6, 51.0, 58.5, 61.5, 69.0, 69.6)]; g.tube(rl, .04, 6, 'brass')
        for y in np.arange(51.5, 69.6, 1.75): zz = L.stair_z(y); g.tube([(sg * 2.78, y, zz + 1.0), (sg * 2.86, y, zz + .4)], .022, 4, 'brass')
        # 第三段：外墙随台阶升到露台，墙顶是斜压顶
        for (ya, yb, z1a, z1b) in ((63.0, 66.5, 6.35, 7.95), (66.5, 70.0, 7.95, 9.2)):
            for side in (-1, 1):                                                             # 朝台阶一面、朝走廊一面
                xx = sg * 3.5 + side * .5; P, Q_ = ((xx, ya), (xx, yb)) if side > 0 else ((xx, yb), (xx, ya)); P, Q_ = (Q_, P) if side > 0 else (Q_, P)
                lo = (lambda y: max(H - .02, 0) if side == sg else L.stair_z(y) - .2); A, B = (P[1], Q_[1]); zt = {ya: z1a, yb: z1b}
                if (np.cross([Q_[0] - P[0], Q_[1] - P[1], 0], [0, 0, 1])[0] > 0) != (side > 0): P, Q_ = Q_, P; A, B = B, A
                vw(g, P, Q_, lo(A), zt[A], 'panel' if side != sg else 'wood', rng, (.8, .8, 1, 1), z0b=lo(B), z1b=zt[B])
            t = [(sg * 3.5 - .62, ya, z1a), (sg * 3.5 + .62, ya, z1a), (sg * 3.5 + .62, yb, z1b), (sg * 3.5 - .62, yb, z1b)]; wq(g, t, g.suv('edge', 1.24, 3.8, rng), 'M_Trim', 1); 
            for side in (-1, 1): xx = sg * 3.5 + side * .62; a, b = ((xx, ya), (xx, yb)); za, zb = z1a, z1b; (a, b, za, zb) = (a, b, za, zb) if side > 0 else (b, a, zb, za); vw(g, a, b, za - .16, za, 'crown', rng, .95, z0b=zb - .16, z1b=zb)
        F = facing(sg * 3.5, 63.0, 0, 180); g.box(F, -.6, .6, H, 6.55, -.55, .55, 'wood', 'fblrt', (.9, 1), rng); K.post_lantern(g, F.at(0, 6.55, 0), rng, 1.4); w.lamp((sg * 3.5, 63, 7.4), 7, kind='lantern')
        wl = [(sg * 3.5 - sg * .62, y) for y in (49.0, 63.0, 70.0)]; w.cbox(*sorted((sg * 2.88, sg * 4.12)), 49 - .62, 63, 0, 9.0); w.cbox(*sorted((sg * 2.88, sg * 4.12)), 63, 70.3, 0, 10.6)
    w.cq([(-3, 51, 0), (3, 51, 0), (3, 58.5, 4), (-3, 58.5, 4)]); w.cq([(-3, 58.5, 4), (3, 58.5, 4), (3, 61.5, 4), (-3, 61.5, 4)]); w.cq([(-3, 61.5, 4), (3, 61.5, 4), (3, 69, 8), (-3, 69, 8)]); w.cq([(-3, 69, 8), (3, 69, 8), (3, 70.1, 8), (-3, 70.1, 8)]); w.lamp((0, 60, 7.0), 9)
    for r in (7, 8):                                                                          # 台阶上空两道拱
        A, B = (-3.5, 7.0 * r, 6.06), (3.5, 7.0 * r, 6.06); Q = K.cross_arch(g, A, B, .3, 2.3 if r == 7 else 4.4, rng, 'wood', n=8); K.hang_lantern(g, Q, 1.1, 1.15, rng); w.lamp(Q.p(0, -.9, 0), 8, kind='lantern')
        for P in (A, B): g.cbox(facing(*P, 180), -.28, .28, 0, .57, -.28, .28, .03, 'wood', ao=(.8, 1), rng=rng, edge='brass')
