"""建模工具箱：全部网格用 numpy 直接算顶点、法线和 UV，再交给 bpy 建对象、导出 FBX。
坐标用 Blender 的 (x 东, y 北, z 上)，写进 json 时换成 Unity 的 (x, z, y)。单件默认正面朝 -Y，原点在底面中心。"""
import json, math, datetime, os, tempfile
from pathlib import Path
import numpy as np
from pal import P

HERE = Path(__file__).resolve().parent
KEY = 'campus_halls'
OUT = Path(os.environ.get('CAMPUS_OUT') or HERE.parents[2] / 'game/Assets/SystemPrompt/Resources/World' / KEY)  # 验收重跑时用环境变量换到临时目录
TMP = Path(os.environ.get('CAMPUS_TMP') or Path(tempfile.gettempdir()) / KEY)  # UV 坐标表、预览等中间文件
SH = '#BFB3DE'
MATS = {
    'M_paint': dict(kind='opaque', color='#FFFFFF', shade='#DAD3EA', tex='paint.png', night=0),
    'M_trim': dict(kind='opaque', color='#FFFFFF', shade='#D8C8DA', tex='trim.png', night=0),
    'M_cloth': dict(kind='opaque', color='#FFFFFF', shade='#E9DFF2', tex='paint.png', night=0),
    'M_wall': dict(kind='opaque', color='#FFFFFF', shade='#F1ECF6', tex='paint.png', night=0),
    'M_ceilw': dict(kind='opaque', color='#FFFFFF', shade='#EDE2E6', tex='trim.png', night=0),
    'M_floor_tile': dict(kind='ground', color='#FFFFFF', shade='#C6BBDD', tex='floor_tile.png', night=0),
    'M_floor_oak': dict(kind='ground', color='#FFFFFF', shade='#C6B2CF', tex='floor_oak.png', night=0),
    'M_floor_gym': dict(kind='ground', color='#FFFFFF', shade='#C6B2CF', tex='floor_gym.png', night=0),
    'M_floor_music': dict(kind='ground', color='#FFFFFF', shade='#C6B2CF', tex='floor_music.png', night=0),
    'M_floor_ai': dict(kind='ground', color='#FFFFFF', shade='#C6BBDD', tex='floor_ai.png', night=0),
    'M_print_canteen': dict(kind='opaque', color='#FFFFFF', shade='#E8E2F4', tex='prt_canteen.png', night=0),
    'M_print_gym': dict(kind='opaque', color='#FFFFFF', shade='#E8E2F4', tex='prt_gym.png', night=0),
    'M_print_music': dict(kind='opaque', color='#FFFFFF', shade='#E8E2F4', tex='prt_music.png', night=0),
    'M_print_ai': dict(kind='opaque', color='#FFFFFF', shade='#E8E2F4', tex='prt_ai.png', night=0),
    'M_sign': dict(kind='sign', color='#FFFFFF', shade='#F4EEFA', tex='signs.png', night=1.6),
    'M_lamp': dict(kind='lamp', color='#FFFFFF', shade='#FFF6E6', tex='paint.png', night=2.4),
    'M_glass': dict(kind='glass', color='#F2FAFF', shade='#DDE6F6', tex='paint.png', night=0, alpha=.2),
    'M_haze': dict(kind='glass', color='#FFFFFF', shade='#F3F0FA', tex='paint.png', night=0, alpha=.34),
    'M_beam': dict(kind='glass', color='#FFF4D2', shade='#FFF4D2', tex='paint.png', night=-1, alpha=.06),  # night=-1：太阳光柱，外面有多少太阳就有多实
    'M_cut': dict(kind='cutout', color='#FFFFFF', shade='#BDB4DA', tex='cut.png', night=0),
    'M_back': dict(kind='opaque', color='#FFFFFF', shade='#FFFFFF', tex='back.png', night=0),
}
MID = {n: i for i, n in enumerate(MATS)}; MNAME = list(MATS)
NOAO = {MID[n] for n in ('M_sign', 'M_lamp', 'M_glass', 'M_haze', 'M_beam', 'M_back')}
SOFT = {MID[n]: v for n, v in dict(M_cloth=.4, M_wall=.66, M_ceilw=.55, M_print_canteen=.3, M_print_gym=.3, M_print_music=.3, M_print_ai=.3).items()}  # 大张的画和透光的布，遮蔽减弱
NOOCC = {MID[n] for n in ('M_glass', 'M_haze', 'M_beam', 'M_back', 'M_cut')}
FLOORS = {'tile': ('M_floor_tile', 4.8), 'oak': ('M_floor_oak', 3.6), 'gym': ('M_floor_gym', 4.0), 'music': ('M_floor_music', 3.6), 'ai': ('M_floor_ai', 4.0)}

LINT = False  # 体检时打开：补上平时省掉的底面和背面（b = -1），这样才能准确判断有没有悬空
UVS = {}; ROOM = 'canteen'; RNG = np.random.default_rng(1)
def setup(room, seed):
    """每间房开工前调一次：读图集区域，重置随机数。"""
    global ROOM, RNG
    ROOM = room.replace('club_', ''); RNG = np.random.default_rng(seed); _uc.clear()
    for f in TMP.joinpath('uv').glob('*.json'): UVS[f.stem] = json.loads(f.read_text())
def rnd(a=0., b=1.): return float(RNG.uniform(a, b))
def pick(seq): return seq[int(RNG.integers(len(seq)))]

class Src:
    """一种表面：mat 材质，kind = sw 色卡 | pr 整块图 | tr 横向连续的条带。"""
    __slots__ = ('mat', 'kind', 'r', 'fix', 'plain')
    def __init__(s, mat, kind, r, fix=False, plain=False): s.mat, s.kind, s.r, s.fix, s.plain = MID[mat], kind, r, fix, plain
_uc = {}
VERT = ('wains', 'slats', 'tile', 'perf', 'corr', 'hazard')
def U(m):
    if isinstance(m, Src): return m
    if m in _uc: return _uc[m]
    k, _, n = m.rpartition(':')
    if k == '': s = Src('M_paint', 'pr' if n in ('pane', 'mirror', 'burst') else 'sw', UVS['paint'][n], plain=n not in P)
    elif k in ('lamp', 'glass', 'haze', 'beam', 'wall', 'cloth'):
        s = Src('M_' + k, 'pr' if n == 'pane' else 'sw', UVS['paint'][n], plain=n not in P)
    elif k in ('tr', 'ceilw'): s = Src('M_trim' if k == 'tr' else 'M_ceilw', 'tr', UVS['trim'][n], fix=n in VERT)
    elif k == 'pr': s = Src('M_print_' + ROOM, 'pr', UVS['prt_' + ROOM][n])
    elif k == 'sg': s = Src('M_sign', 'pr', UVS['signs'][n])
    elif k == 'cut': s = Src('M_cut', 'pr', UVS['cut'][n])
    elif k == 'bk': s = Src('M_back', 'pr', UVS['back'][n])
    else: raise KeyError(m)
    _uc[m] = s; return s
def aspect(m): r = U(m).r; t = {'M_sign': (2048, 1024), 'M_cut': (1024, 512), 'M_back': (2048, 1024), 'M_paint': (1024, 1024)}.get(MNAME[U(m).mat], (2048, 1024)); return ((r[3] - r[1]) * t[1]) / ((r[2] - r[0]) * t[0])

def crop(m, w, h, at=(0., 0.)):
    """从整块图里取一段和 w×h 同样长宽比的区域，贴上去不变形。at 是起点在剩余部分里的位置（0–1）。"""
    s = U(m); u0, v0, u1, v1 = s.r; a = aspect(m); k = h / w; fu, fv = (1., k / a) if k <= a else (a / k, 1.); x, y = u0 + (u1 - u0) * (1 - fu) * at[0], v0 + (v1 - v0) * (1 - fv) * at[1]; return Src(MNAME[s.mat], 'pr', [x, y, x + (u1 - u0) * fu, y + (v1 - v0) * fv])
def walk(N, E, w):
    """路网写进 json，并自动接到门槛中点（宽 w）。0 号节点是进门第一个点。"""
    return dict(nodes=[upos(*n) for n in N] + [upos(0, 0)], edges=[list(e) for e in E] + [[0, len(N), w]])

def uvof(src, a, b, A, B, t, edge=False, off=None):
    """a,b 是面内坐标（米），A,B 是面的尺寸，t 是 0–1 的高度（取渐变色）。"""
    s = U(src); u0, v0, u1, v1 = s.r; a = np.asarray(a, float); n = a.shape
    if s.kind == 'sw':
        f = .5 if s.plain else (.845 if edge else .34); return np.stack([np.full(n, u0 + (u1 - u0) * f), v0 + (v1 - v0) * (.05 + .9 * np.clip(np.broadcast_to(t, n), 0, 1))], -1)
    if s.kind == 'pr': return np.stack([u0 + (u1 - u0) * np.clip(a / max(A, 1e-9), 0, 1), v0 + (v1 - v0) * np.clip(np.asarray(b, float) / max(B, 1e-9), 0, 1)], -1)
    Hm = (v1 - v0) * 2048 / 320; b = np.asarray(b, float); ou, ov = off if off else (0, 0)
    if not s.fix and B > A: a, b, A, B = b, a, B, A
    q = b / B if (B > Hm or s.fix) else (ov * (Hm - B) + b) / Hm
    return np.stack([(a / 6.4) + ou, v0 + (v1 - v0) * np.clip(q, 0, 1)], -1)

PLASTER = ('cream', 'white', 'fog', 'ivory', 'plaster')  # 抹灰墙面走 M_wall
class S:
    """三角面汤：p 顶点，n 法线，uv，m 材质，g 摆动，b 每件一个随机数。"""
    __slots__ = ('p', 'n', 'uv', 'm', 'g', 'b')
    def __init__(s, p, n, uv, m, g=None, b=0.):
        s.p = np.asarray(p, float).reshape(-1, 3, 3); k = len(s.p); s.n = np.asarray(n, float).reshape(-1, 3, 3); s.uv = np.asarray(uv, float).reshape(-1, 3, 2)
        s.m = np.full(k, m, int) if np.isscalar(m) else np.asarray(m, int); s.g = np.zeros((k, 3)) if g is None else np.asarray(g, float).reshape(-1, 3); s.b = np.full(k, b, float) if np.isscalar(b) else np.asarray(b, float)
    def __len__(s): return len(s.p)
    def __add__(s, o): return cat([s, o])
    def at(s, x=0., y=0., z=0., rz=0., rx=0., ry=0., k=1.):
        p, n = s.p, s.n; m = s
        flip = False
        if not (np.isscalar(k) and k == 1):
            kk = np.broadcast_to(np.asarray(k, float), 3); p = p * kk; n = n / kk; n = n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12); flip = np.prod(kk) < 0
        for ang, (i, j) in ((rx, (1, 2)), (ry, (2, 0)), (rz, (0, 1))):
            if ang:
                c, q = math.cos(math.radians(ang)), math.sin(math.radians(ang)); p, n = p.copy(), n.copy()
                for v in (p, n): a, b = v[..., i].copy(), v[..., j].copy(); v[..., i] = c * a - q * b; v[..., j] = q * a + c * b
        p = p + np.array([x, y, z], float); r = S(p, n, s.uv, s.m, s.g, s.b)
        if flip: r.p, r.n, r.uv, r.g = r.p[:, ::-1], r.n[:, ::-1], r.uv[:, ::-1], r.g[:, ::-1]
        return r
    def back(s): return S(s.p[:, ::-1], -s.n[:, ::-1], s.uv[:, ::-1], s.m, s.g[:, ::-1], s.b)
    def two(s): return cat([s, s.back()])
    def sway(s, lo, hi, amt=1.):
        z = s.p[..., 2]; return S(s.p, s.n, s.uv, s.m, np.clip((z - lo) / (hi - lo), 0, 1) ** 1.5 * amt, s.b)
    def tag(s, b): return S(s.p, s.n, s.uv, s.m, s.g, np.where(s.b < 0, -1., b))
    def hung(s):
        """栏杆、横条这类细件：算大面遮蔽时跳过，免得在粗网格上留脏块。"""
        return S(s.p, s.n, s.uv, s.m, s.g, np.where(s.b >= 0, s.b % 10 + 20, s.b))
    def box(s): return s.p.reshape(-1, 3).min(0), s.p.reshape(-1, 3).max(0)
def cat(L):
    L = [x for x in L if x is not None and len(x)]
    if not L: return S(np.zeros((0, 3, 3)), np.zeros((0, 3, 3)), np.zeros((0, 3, 2)), np.zeros(0, int))
    return S(*(np.concatenate([getattr(x, k) for x in L]) for k in ('p', 'n', 'uv', 'm', 'g', 'b')))
def many(soup, places): return cat([soup.at(*pl) if isinstance(pl, tuple) else soup.at(**pl) for pl in places])

def _q(P4, N4, U4, m, b=0.):
    """四边形数组 (k,4,·) → 三角面。"""
    P4, N4, U4 = (np.asarray(v, float) for v in (P4, N4, U4)); i = [0, 1, 2, 0, 2, 3]; return S(P4[:, i], N4[:, i], U4[:, i], m, None, b)
def _orient(s):
    c = np.cross(s.p[:, 1] - s.p[:, 0], s.p[:, 2] - s.p[:, 0]); w = np.einsum('ij,ij->i', c, s.n.mean(1)) < 0
    for v in (s.p, s.n, s.uv, s.g): v[w] = v[w][:, ::-1]
    return s
def dedupe(s):
    """去掉完全重复的三角面（两件正好共用同一片时留一片）。"""
    k = np.round(s.p * 1e5).astype(np.int64); o = np.lexsort((k[..., 2], k[..., 1], k[..., 0]), axis=1)[:, 0]; k = np.stack([k[np.arange(len(k)), (o + i) % 3] for i in range(3)], 1).reshape(-1, 9); _, f = np.unique(k, axis=0, return_index=True); f.sort()
    return s if len(f) == len(k) else S(s.p[f], s.n[f], s.uv[f], s.m[f], s.g[f], s.b[f])
def clean(s):
    a = np.linalg.norm(np.cross(s.p[:, 1] - s.p[:, 0], s.p[:, 2] - s.p[:, 0]), axis=1) > 1e-10
    return s if a.all() else S(s.p[a], s.n[a], s.uv[a], s.m[a], s.g[a], s.b[a])

# ---------- 基本体 ----------
_SG = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)], float)
def box(w, d, h, m='cream', b=.012, bot=False, fm=None, hl=True):
    """倒角方盒，原点在底面中心。fm 可给单独一面换材质：f 前 k 后 l 左 r 右 t 顶 b 底。"""
    x, y = w / 2, d / 2; b = 0 if b < .0055 else min(b, .45 * min(w, d, h)); fm = fm or {};  # 半厘米以下的倒角看不见，省掉
    off = (rnd(), rnd()); z0 = b if bot and b > 0 else 0.; z1 = h - b; out = []
    def face(key, pts, nrm, a, bb, A, B, t):
        src = fm.get(key, m)
        if src is None:
            if LINT: out.append(_q([pts], [np.repeat([nrm], 4, 0)], np.zeros((1, 4, 2)), 0, -1.))
            return
        out.append(_q([pts], [np.repeat([nrm], 4, 0)], [uvof(src, a, bb, A, B, t, False, off)], U(src).mat))
    X, Y = x - b, y - b; zt = np.array([0, 0, 1, 1.])
    Z = [z0, z0, z1, z1]; Zr = np.array(Z)
    face('f', [(-X, -y, z0), (X, -y, z0), (X, -y, z1), (-X, -y, z1)], (0, -1, 0), [0, w, w, 0], [0, 0, h, h], w, h, Zr / h)
    face('k', [(X, y, z0), (-X, y, z0), (-X, y, z1), (X, y, z1)], (0, 1, 0), [0, w, w, 0], [0, 0, h, h], w, h, Zr / h)
    face('r', [(x, -Y, z0), (x, Y, z0), (x, Y, z1), (x, -Y, z1)], (1, 0, 0), [0, d, d, 0], [0, 0, h, h], d, h, Zr / h)
    face('l', [(-x, Y, z0), (-x, -Y, z0), (-x, -Y, z1), (-x, Y, z1)], (-1, 0, 0), [0, d, d, 0], [0, 0, h, h], d, h, Zr / h)
    face('t', [(-X, -Y, h), (X, -Y, h), (X, Y, h), (-X, Y, h)], (0, 0, 1), [0, w, w, 0], [0, 0, d, d], w, d, 1.)
    if not bot: fm = {**fm, 'b': None}
    if bot or LINT: face('b', [(-X, Y, 0), (X, Y, 0), (X, -Y, 0), (-X, -Y, 0)], (0, 0, -1), [0, w, w, 0], [0, 0, d, d], w, d, 0.)
    if b > 0 and m is not None:
        q, n, tt = [], [], []; NX, NY, NZ, ND = (1, 0, 0), (0, 1, 0), (0, 0, 1), (0, 0, -1)
        for sx, sy in _SG:  # 竖棱
            q.append([(sx * x, sy * Y, z0), (sx * X, sy * y, z0), (sx * X, sy * y, z1), (sx * x, sy * Y, z1)]); n.append([(sx, 0, 0), (0, sy, 0), (0, sy, 0), (sx, 0, 0)]); tt.append([z0 / h, z0 / h, z1 / h, z1 / h])
        for lev, zz, zc, nz in ([(1, z1, h, 1)] + ([(0, z0, 0, -1)] if bot else [])):
            for s in (-1, 1):
                q.append([(-X, s * y, zz), (X, s * y, zz), (X, s * Y, zc), (-X, s * Y, zc)]); n.append([(0, s, 0), (0, s, 0), (0, 0, nz), (0, 0, nz)]); tt.append([lev] * 4)
                q.append([(s * x, -Y, zz), (s * x, Y, zz), (s * X, Y, zc), (s * X, -Y, zc)]); n.append([(s, 0, 0), (s, 0, 0), (0, 0, nz), (0, 0, nz)]); tt.append([lev] * 4)
        q, n, tt = np.array(q, float), np.array(n, float), np.array(tt, float); u = uvof(m, q[..., 0] + q[..., 1], np.minimum(q[..., 2], h), w + d, h, tt, hl, off); out.append(_orient(_q(q, n, u, U(m).mat)))
        t, n, tt = [], [], []
        for sx, sy in _SG:
            for zz, zc, nz in ([(z1, h, 1)] + ([(z0, 0, -1)] if bot else [])): t.append([(sx * x, sy * Y, zz), (sx * X, sy * y, zz), (sx * X, sy * Y, zc)]); n.append([(sx, 0, 0), (0, sy, 0), (0, 0, nz)]); tt.append([1. if nz > 0 else 0.] * 3)
        t, n, tt = np.array(t, float), np.array(n, float), np.array(tt, float); out.append(_orient(S(t, n, uvof(m, t[..., 0], t[..., 2], w, h, tt, hl, off), U(m).mat)))
    return cat(out)
def circ(r, n=16, r2=None, a0=0.): a = np.arange(n) * math.tau / n + math.radians(a0); return np.stack([r * np.cos(a), (r2 or r) * np.sin(a)], 1)
def rrect(w, d, r, n=3):
    out = []
    for cx, cy, a in ((w/2 - r, d/2 - r, 0), (-w/2 + r, d/2 - r, 90), (-w/2 + r, -d/2 + r, 180), (w/2 - r, -d/2 + r, 270)):
        for i in range(n + 1): q = math.radians(a + 90 * i / n); out.append((cx + r * math.cos(q), cy + r * math.sin(q)))
    return np.array(out)
def _polynorm(poly, ang):
    k = len(poly); e = np.roll(poly, -1, 0) - poly; e /= np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1e-12); en = np.stack([e[:, 1], -e[:, 0]], 1); prev = np.roll(en, 1, 0); dot = np.clip((en * prev).sum(1), -1, 1)
    mit = (en + prev) / np.maximum(1 + dot, .15)[:, None]; sm = en + prev; sm /= np.maximum(np.linalg.norm(sm, axis=1, keepdims=True), 1e-9); smooth = dot > math.cos(math.radians(ang))
    return mit, np.where(smooth[:, None], sm, en), np.roll(np.where(smooth[:, None], sm, prev), -1, 0)  # 斜接偏移、每条边起点法线、终点法线
def tess(poly):
    from mathutils.geometry import tessellate_polygon
    from mathutils import Vector
    t = np.array(tessellate_polygon([[Vector((x, y, 0)) for x, y in poly]]), int); a = poly[t]; ar = np.cross(np.c_[a[:, 1] - a[:, 0], np.zeros(len(a))], np.c_[a[:, 2] - a[:, 0], np.zeros(len(a))])[:, 2]; t[ar < 0] = t[ar < 0][:, ::-1]; return t
def prism(poly, h, m='cream', b=.008, bot=False, cap=None, ang=50, top=True, capuv='planar'):
    """任意轮廓拉伸，顶边（和底边）倒角。"""
    poly = np.asarray(poly, float); k = len(poly); mit, n0, n1 = _polynorm(poly, ang); nx = np.roll(np.arange(k), -1); z0 = b if bot and b else 0.; z1 = h - b if top else h; out = []; off = (rnd(), rnd())
    per = np.r_[0, np.cumsum(np.linalg.norm(poly[nx] - poly, axis=1))]; A = per[-1]; sm = U(m).mat
    def ring(p0, za, p1, zb, na, nb, edge, ta, tb):
        q = np.stack([np.c_[p0, np.full(k, za)], np.c_[p0[nx], np.full(k, za)], np.c_[p1[nx], np.full(k, zb)], np.c_[p1, np.full(k, zb)]], 1); a = np.stack([per[:-1], per[1:], per[1:], per[:-1]], 1); zz = np.broadcast_to([za, za, zb, zb], (k, 4)); tt = np.broadcast_to([ta, ta, tb, tb], (k, 4))
        out.append(_q(q, np.stack([na[0], na[1], nb[1], nb[0]], 1), uvof(m, a, zz, A, h, tt, edge, off), sm))
    N0, N1 = np.c_[n0, np.zeros(k)], np.c_[n1, np.zeros(k)]; up = np.tile([0, 0, 1.], (k, 1)); ins = poly - mit * b
    ring(poly, z0, poly, z1, (N0, N1), (N0, N1), False, z0 / h, z1 / h)
    tri = tess(ins if b else poly) if (top or bot or LINT) else None; lo, hi = poly.min(0), poly.max(0); W, D = hi - lo
    def lid(z, sgn, src):
        p = ins if b else poly; a = p[tri]; q = np.concatenate([a, np.full(a.shape[:2] + (1,), z)], -1); uv = uvof(src, a[..., 0] - lo[0], a[..., 1] - lo[1], W, D, 1. if sgn > 0 else 0., False, off); s = S(q, np.broadcast_to([0, 0, sgn], q.shape), uv, U(src).mat); out.append(s if sgn > 0 else S(s.p[:, ::-1], s.n[:, ::-1], s.uv[:, ::-1], s.m))
    if top:
        if b: ring(poly, z1, ins, h, (N0, N1), (up, up), True, 1, 1)
        lid(h, 1, cap or m)
    if bot:
        if b: ring(ins, 0, poly, z0, (-up, -up), (N0, N1), True, 0, 0)
        lid(0, -1, m)
    elif LINT: q = poly[tri]; out.append(S(np.concatenate([q, np.zeros(q.shape[:2] + (1,))], -1)[:, ::-1], np.broadcast_to([0, 0, -1.], (len(q), 3, 3)), np.zeros((len(q), 3, 2)), 0, None, -1.))
    return cat(out)
def cyl(r, h, m='cream', n=16, b=.006, bot=False, cap=None, top=True): return prism(circ(r, n), h, m, b, bot, cap, 60, top)
def lathe(prof, n=16, m='cream', ang=42, vm='h', a0=0, a1=360):
    """绕 Z 旋转；轮廓从底部外侧往上走，内壁接着往下走。vm='n' 按法线取色，金属和漆面用。"""
    pr = np.array(prof, float); e = np.diff(pr, axis=0); L = np.linalg.norm(e, axis=1); keep = L > 1e-9; pr = np.r_[pr[:1], pr[1:][keep]]; e = np.diff(pr, axis=0); L = np.linalg.norm(e, axis=1); k = len(e)
    en = np.stack([e[:, 1], -e[:, 0]], 1) / L[:, None]; ns, ne = en.copy(), en.copy(); c = math.cos(math.radians(ang))
    for i in range(1, k):
        if en[i] @ en[i - 1] > c: v = en[i] + en[i - 1]; v /= np.linalg.norm(v); ns[i] = v; ne[i - 1] = v
    full = abs(a1 - a0) >= 359.9; th = np.radians(np.linspace(a0, a1, n + 1)); C0, S0 = np.cos(th), np.sin(th); s = np.r_[0, np.cumsum(L)]; T = s[-1]; z0, z1 = pr[:, 1].min(), pr[:, 1].max(); H = max(z1 - z0, 1e-6); src = U(m); q, nn, uv = [], [], []
    for i in range(k):
        r0, r1 = pr[i, 0], pr[i + 1, 0]; za, zb = pr[i, 1], pr[i + 1, 1]
        def V(r, z, j): return np.stack([r * C0[j], r * S0[j], np.full(n, z)], 1)
        def N(v, j): return np.stack([v[0] * C0[j], v[0] * S0[j], np.full(n, v[1])], 1)
        j0, j1 = np.arange(n), np.arange(1, n + 1); q.append(np.stack([V(r0, za, j0), V(r0, za, j1), V(r1, zb, j1), V(r1, zb, j0)], 1)); Nq = np.stack([N(ns[i], j0), N(ns[i], j1), N(ne[i], j1), N(ne[i], j0)], 1); nn.append(Nq)
        if vm == 'n': t = .5 + .5 * Nq[..., 2]
        else: t = np.broadcast_to([(za - z0) / H] * 2 + [(zb - z0) / H] * 2, (n, 4))
        a = np.stack([j0, j1, j1, j0], 1) / n * (math.tau * max(pr[:, 0])); bb = np.broadcast_to([s[i], s[i], s[i + 1], s[i + 1]], (n, 4)); uv.append(uvof(src, a, bb, math.tau * max(pr[:, 0]), T, t))
    o = _q(np.concatenate(q), np.concatenate(nn), np.concatenate(uv), src.mat)
    if LINT and pr[0, 0] > 1e-4: r, z = pr[0]; t3 = np.array([[(0, 0, z), (r * C0[j + 1], r * S0[j + 1], z), (r * C0[j], r * S0[j], z)] for j in range(n)]); o = o + S(t3, np.broadcast_to([0, 0, -1.], t3.shape), np.zeros((n, 3, 2)), 0, None, -1.)
    return clean(o)
def tube(pts, r=.02, n=6, m='steel', closed=False, caps=False, hv=True):
    """沿折线扫一根圆管，法线往上的一侧取亮色。"""
    p = np.asarray(pts, float); k = len(p)
    if closed: d = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    else: d = np.gradient(p, axis=0) if k > 2 else np.repeat(p[1:] - p[:1], 2, 0)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-12); u = np.cross(d[0], (0, 0, 1.)); 
    if np.linalg.norm(u) < .1: u = np.cross(d[0], (1., 0, 0))
    u /= np.linalg.norm(u); F = []
    for i in range(k):
        u = u - d[i] * (u @ d[i]); u /= np.linalg.norm(u); F.append((u, np.cross(d[i], u)))
    a = np.arange(n) * math.tau / n; R = np.broadcast_to(np.asarray(r, float), (k,)); N = np.array([[f[0] * math.cos(q) + f[1] * math.sin(q) for q in a] for f in F]); V = p[:, None] + N * R[:, None, None]
    i0 = np.arange(k if closed else k - 1); i1 = (i0 + 1) % k; j0 = np.arange(n); j1 = (j0 + 1) % n; I0, J0 = np.meshgrid(i0, j0, indexing='ij'); I1, J1 = np.meshgrid(i1, j1, indexing='ij'); idx = [(I0, J0), (I0, J1), (I1, J1), (I1, J0)]
    P4 = np.stack([V[a_, b_] for a_, b_ in idx], 2).reshape(-1, 4, 3); N4 = np.stack([N[a_, b_] for a_, b_ in idx], 2).reshape(-1, 4, 3); src = U(m); t = .5 + .5 * N4[..., 2]
    if src.kind == 'tr': s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; uv = uvof(src, np.stack([s[I0], s[I0], s[I1], s[I1]], 2).reshape(-1, 4), np.stack([J0, J0 + 1, J0 + 1, J0], 2).reshape(-1, 4) / n * .15, 9, .15, 0)
    else: uv = uvof(src, t, t, 1, 1, t)
    s = _orient(_q(P4, N4, uv, src.mat)); out = [s]
    if caps and not closed:
        for i, sg in ((0, -1), (k - 1, 1)): tri = np.array([[V[i, 0], V[i, j], V[i, j + 1]] for j in range(1, n - 1)]); nn = np.broadcast_to(d[i] * sg, tri.shape).copy(); tt = np.full(tri.shape[:2], .7); out.append(_orient(S(tri, nn, uvof(src, tt, tt, 1, 1, tt), src.mat)))
    return cat(out)
def beam(p0, p1, w, h=None, m='steel', up=(0, 0, 1), caps=False):
    """两点之间的方管，只有四个侧面，桁架和栏杆用。"""
    h = h or w; p0, p1 = np.asarray(p0, float), np.asarray(p1, float); d = p1 - p0; L = np.linalg.norm(d); d /= L; r = np.cross(d, up); 
    if np.linalg.norm(r) < 1e-3: r = np.cross(d, (1, 0, 0))
    r /= np.linalg.norm(r); u = np.cross(r, d); c = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; q, n, uv = [], [], []; src = U(m); off = (rnd(), rnd())
    for i in range(4):
        a, b = c[i], c[(i + 1) % 4]; pa, pb = r * a[0] * w / 2 + u * a[1] * h / 2, r * b[0] * w / 2 + u * b[1] * h / 2; nn = (pa + pb); nn /= np.linalg.norm(nn); q.append([p0 + pa, p0 + pb, p1 + pb, p1 + pa]); n.append([nn] * 4); W = w if i % 2 == 0 else h; t = .5 + .45 * nn[2]; uv.append(uvof(src, [0, 0, L, L], [0, W, W, 0], L, W, t, False, off))
    out = [_orient(_q(q, n, uv, src.mat))]
    if caps or LINT:
        for pc, sg in ((p0, -1), (p1, 1)): out.append(_orient(_q([[pc + r * a[0] * w / 2 + u * a[1] * h / 2 for a in c]], [[d * sg] * 4], [uvof(src, [0, w, w, 0], [0, 0, h, h], w, h, .6)], src.mat, 0. if caps else -1.)))
    return cat(out)
def surf(P3, m='cream', t=None, g=None, flip=False, two=False, uvr=None):
    """参数曲面网格 (nu,nv,3)，光滑法线；t 控制色卡明暗，uvr=True 时整块贴图铺满。"""
    P3 = np.asarray(P3, float); nu, nv = P3.shape[:2]; du, dv = np.gradient(P3, axis=0), np.gradient(P3, axis=1); closed = nu > 3 and np.allclose(P3[0], P3[-1])
    if closed: du[0] = du[-1] = (P3[1] - P3[-2]) / 2  # 首尾相接的面，接缝两边共用一条法线
    N = np.cross(du, dv); ln = np.linalg.norm(N, axis=-1, keepdims=True); N /= np.maximum(ln, 1e-12)
    for _ in range(3):  # 收尖的地方叉积为零，借用旁边一点的法线
        z = np.linalg.norm(N, axis=-1) < .5
        if not z.any(): break
        for ax in (1, 0):
            for sh in (1, -1): r = np.roll(N, sh, ax); q = z & (np.linalg.norm(r, axis=-1) > .5); N[q] = r[q]; z = z & ~q
    if flip: N = -N
    UU, VV = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing='ij'); src = U(m); T = VV if t is None else np.broadcast_to(t, (nu, nv)); w = np.linalg.norm(P3[-1, 0] - P3[0, 0]) or 1.; h = np.linalg.norm(P3[0, -1] - P3[0, 0]) or 1.
    uv = uvof(src, UU * w, VV * h, w, h, T); G = np.zeros((nu, nv)) if g is None else np.broadcast_to(g, (nu, nv)); i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1), indexing='ij'); ix = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
    def g4(A): return np.stack([A[a, b] for a, b in ix], 2).reshape((-1, 4) + A.shape[2:])
    s = _q(g4(P3), g4(N), g4(uv), src.mat); gg = g4(G); s.g = gg[:, [0, 1, 2, 0, 2, 3]].reshape(-1, 3); s = clean(_orient(s)); return s.two() if two else s
def puff(w, d, h, m='cream', n=3, p=3., flat=0.):
    """鼓鼓的软垫：超椭球。flat>0 时底面压平，并且不建底面（总是搁在别的东西上）。"""
    g = np.linspace(-1, 1, n + 1); g = np.sign(g) * np.abs(g) ** .85; out = []; hw = np.array([w, d, h]) / 2; low = -hw[2] * (1 - flat); low = max(low, -hw[2] * min((3 ** (-1 / p)) if n == 1 else 1, 1.)) if n == 1 else low
    for ax in range(3):
        for sg in (-1, 1):
            if flat and ax == 2 and sg < 0 and not LINT: continue
            A, B = np.meshgrid(g, g, indexing='ij'); c = np.zeros((n + 1, n + 1, 3)); c[..., ax] = sg; c[..., (ax + 1) % 3] = A; c[..., (ax + 2) % 3] = B; q = c / (np.abs(c) ** p).sum(-1, keepdims=True) ** (1 / p); N = np.sign(q) * np.abs(q) ** (p - 1) / hw; N /= np.linalg.norm(N, axis=-1, keepdims=True); V = q * hw
            if flat: V[..., 2] = np.maximum(V[..., 2], -hw[2] * (1 - flat))
            V[..., 2] -= low; H = hw[2] - low; uv = uvof(m, (V[..., 0] + hw[0]), (V[..., 1] + hw[1]), w, d, V[..., 2] / H); i, j = np.meshgrid(np.arange(n), np.arange(n), indexing='ij'); ix = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            def g4(M): return np.stack([M[a, b] for a, b in ix], 2).reshape((-1, 4) + M.shape[2:])
            out.append(_orient(_q(g4(V), g4(N), g4(uv), U(m).mat, -1. if flat and ax == 2 and sg < 0 else 0.)))
    return clean(cat(out))
def ball(r, m='cream', n=12, k=8, sz=1.): 
    a = np.linspace(-math.pi / 2, math.pi / 2, k + 1); s = lathe([(max(r * math.cos(q), 0 if i in (0, k) else 0), r * math.sin(q) * sz) for i, q in enumerate(a)], n, m, 180); return s
def quad(w, h, m, t0=0., t1=1.):
    """竖直的一片，正面朝 -Y，原点在底边中心。"""
    x = w / 2; return _q([[(-x, 0, 0), (x, 0, 0), (x, 0, h), (-x, 0, h)]], [[(0, -1, 0)] * 4], [uvof(m, [0, w, w, 0], [0, 0, h, h], w, h, [t0, t0, t1, t1])], U(m).mat)
def flat(w, d, m, t=1.): x, y = w / 2, d / 2; return _q([[(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0)]], [[(0, 0, 1)] * 4], [uvof(m, [0, w, w, 0], [0, 0, d, d], w, d, t)], U(m).mat)
def quad4(p, m, two=False, t=(.2, .2, .9, .9)):
    """任意四点一片，从正面看逆时针。"""
    p = np.asarray(p, float); n = np.cross(p[1] - p[0], p[3] - p[0]); n /= np.linalg.norm(n); w, h = np.linalg.norm(p[1] - p[0]), np.linalg.norm(p[3] - p[0]); a, b = [0, w, w, 0], [0, 0, h, h]
    if U(m).kind == 'tr': e = (p[1] - p[0]) / w; a, b = (p - p[0]) @ e, (p - p[0]) @ np.cross(n, e); h = b.max()  # 条纹按平面坐标铺，梯形面上也是直的
    s = _q([p], [[n] * 4], [uvof(m, a, b, w, h, t)], U(m).mat); return s.two() if two else s
def card(m, w, h=None, th=.005, edge='white'):
    """贴在墙上的纸或薄板：正面一张图，四边有厚度，背面贴墙不建。原点在底边中心、墙面上。"""
    h = h or w * aspect(m); s = box(w, th, h, edge, 0, True, fm={'f': m, 'k': None}); return s.at(0, -th / 2, 0)
def framed(m, w, h=None, fr='honey', bw=.03, th=.028):
    """带木框的画、公告和白板。"""
    h = h or w * aspect(m); p = [box(w + 2 * bw, th, bw, fr, .005, True).at(0, -th / 2, -bw), box(w + 2 * bw, th, bw, fr, .005, True).at(0, -th / 2, h)]; p += [box(bw, th, h, fr, .005, True).at(s * (w + bw) / 2, -th / 2, 0) for s in (-1, 1)]; return cat(p + [quad(w, h, m).at(0, -th * .35, 0)])
def leaf(L, W, bend=.4, m='leaf', k=3, up=60, fold=.18, two=True):
    """一片叶子：从原点往 +X 长，先抬头再下垂。"""
    c = np.linspace(0, 1, k + 1); ang = np.radians(up) - c * bend * 2.2; dx = np.r_[0, np.cumsum(np.cos((ang[1:] + ang[:-1]) / 2)) / k] * L; dz = np.r_[0, np.cumsum(np.sin((ang[1:] + ang[:-1]) / 2)) / k] * L; w = W * np.sin(np.clip(c * 1.02 + .02, 0, 1) * math.pi) ** .75 / 2; w[-1] = 0; P3 = np.stack([np.stack([dx, s * w, dz + abs(s) * w * fold * 2], 1) for s in (-1, 0, 1)], 0)
    s = surf(P3, m, t=np.array([.35, .95, .35])[:, None]); return s.two() if two else s
def text3d(txt, size, depth, m, font='/usr/share/fonts/truetype/smiley-sans/SmileySans-Oblique.ttf', res=2, sp=1.):
    """立体字：正面朝 -Y，底边在 z=0，左右居中。"""
    import bpy
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = txt; cu.font = bpy.data.fonts.load(font, check_existing=True); cu.size = size; cu.extrude = depth / 2; cu.bevel_depth = 0; cu.resolution_u = res; cu.align_x = 'CENTER'; cu.space_character = sp
    o = bpy.data.objects.new('t', cu); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); me = o.to_mesh(); me.calc_loop_triangles(); V = np.array([v.co for v in me.vertices]); T = np.array([t.vertices[:] for t in me.loop_triangles]); o.to_mesh_clear(); bpy.data.objects.remove(o); bpy.data.curves.remove(cu)
    p = V[T]; n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); k = np.linalg.norm(n, axis=1) > 1e-12; p, n = p[k], n[k]; n /= np.linalg.norm(n, axis=1, keepdims=True); p = np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1); n = np.stack([n[:, 0], -n[:, 2], n[:, 1]], 1); p[..., 2] -= p[..., 2].min(); H = p[..., 2].max(); keep = n[:, 1] < .9  # 背面贴墙，不要
    p, n = p[keep], n[keep]; e = np.abs(n[:, 1]) < .5; t = p[..., 2] / H; uv = np.where(e[:, None, None], uvof(m, t, t, 1, 1, t * .5, True), uvof(m, t, t, 1, 1, t)); return S(p, np.repeat(n[:, None], 3, 1), uv, U(m).mat)

def loft(rings, m='cream', lid0=False, lid1=False, cap=None):
    """同样点数的几圈轮廓依次连起来，每个四边形平着算法线：托盘、梯形箱、桶盖。"""
    R3 = [np.asarray(r, float) for r in rings]; k = len(R3[0]); j = (np.arange(k) + 1) % k; out = []; zs = np.concatenate([r[:, 2] for r in R3]); z0, H = zs.min(), max(np.ptp(zs), 1e-6); src = U(m); off = (rnd(), rnd())
    for a, b in zip(R3, R3[1:]):
        q = np.stack([a, a[j], b[j], b], 1); n = np.cross(q[:, 1] - q[:, 0] + q[:, 2] - q[:, 3], q[:, 3] - q[:, 0] + q[:, 2] - q[:, 1]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12); u = np.cumsum(np.r_[0, np.linalg.norm(a[j] - a, axis=1)]); aa = np.stack([u[:-1], u[1:], u[1:], u[:-1]], 1); out.append(_q(q, np.repeat(n[:, None], 4, 1), uvof(m, aa, q[..., 2] - z0, u[-1], H, (q[..., 2] - z0) / H, False, off), src.mat))
    if LINT and not lid0: t = tess(R3[0][:, :2]); p = R3[0][t][:, ::-1]; out.append(S(p, np.broadcast_to([0, 0, -1.], p.shape), np.zeros((len(p), 3, 2)), 0, None, -1.))
    for r, on, sg in ((R3[0], lid0, -1), (R3[-1], lid1, 1)):
        if on:
            c = cap if (cap and sg > 0) else m; t = tess(r[:, :2]); lo, hi = r.min(0), r.max(0); p = r[t]; uv = uvof(c, p[..., 0] - lo[0], p[..., 1] - lo[1], hi[0] - lo[0], hi[1] - lo[1], 1. if sg > 0 else 0., False, off); s = S(p, np.broadcast_to([0, 0, 1.], p.shape), uv, U(c).mat); out.append(s if sg > 0 else S(s.p[:, ::-1], -s.n, s.uv[:, ::-1], s.m))
    return clean(cat(out))
def ring3(poly, z): poly = np.asarray(poly, float); return np.c_[poly, np.full(len(poly), z)]

# ---------- 房间 ----------
def upos(x, y, z=0.): return [round(float(x), 3), round(float(z), 3), round(float(y), 3)]
class Room:
    def __init__(s, rid, name, x0, x1, y0, y1, h, seed):
        setup(rid, seed); s.id, s.name, s.x0, s.x1, s.y0, s.y1, s.h = rid, name, x0, x1, y0, y1, h; s.parts = {'V_0_0': [], 'Ceiling': []}; s.anim = {}; s.cols = {'C_static': []}; s.feet = []; s.soft = []; s.J = dict(key=rid, version=1, **{k: [] for k in ('spawns', 'doors', 'spots', 'stands')}, walk=dict(nodes=[], edges=[]), **{k: [] for k in ('props', 'lamps', 'sounds', 'movers', 'areas')}); s.notes = {}
    def add(s, soup, *a, to='V_0_0', **k): s.parts.setdefault(to, []).append(soup.at(*a, **k) if (a or k) else soup)
    def wall_at(s, side, a, z=0., off=0.):
        return {'N': dict(x=a, y=s.y1 - off, z=z, rz=0), 'S': dict(x=a, y=s.y0 + off, z=z, rz=180), 'E': dict(x=s.x1 - off, y=a, z=z, rz=-90), 'W': dict(x=s.x0 + off, y=a, z=z, rz=90)}[side]
    def hang(s, soup, side, a, z=0., off=0., to='V_0_0'):
        """贴墙挂东西。b 加 20 作记号：算墙面遮蔽时跳过这些小件，免得在墙的粗网格上留脏块。"""
        s.add(S(soup.p, soup.n, soup.uv, soup.m, soup.g, np.where(soup.b >= 0, soup.b % 10 + 20, soup.b)), to=to, **s.wall_at(side, a, z, off))
    def mover(s, name, soup, pivot, kind, axis, amount, seconds, on, rz=0.):
        """活动件：几何以转轴为原点存，再放到 pivot。axis 用 Unity 坐标写。"""
        s.parts['A_' + name] = [soup.at(rz=rz) if rz else soup]; s.anim['A_' + name] = tuple(pivot); s.J['movers'].append(dict(object='A_' + name, kind=kind, axis=list(axis), amount=amount, seconds=seconds, on=on))
    def foot(s, x0, y0, x1, y1): s.feet.append((min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)))
    def col(s, x0, y0, z0, x1, y1, z1, to='C_static'): s.cols.setdefault(to, []).append(np.array([[x, y, z] for z in (min(z0, z1), max(z0, z1)) for x, y in ((min(x0, x1), min(y0, y1)), (max(x0, x1), min(y0, y1)), (max(x0, x1), max(y0, y1)), (min(x0, x1), max(y0, y1)))], float))
    def colr(s, x, y, w, d, h, rz=0., z=0., to='C_static'):
        c, q = math.cos(math.radians(rz)), math.sin(math.radians(rz)); s.cols.setdefault(to, []).append(np.array([[x + c * a - q * b, y + q * a + c * b, zz] for zz in (z, z + h) for a, b in ((-w/2, -d/2), (w/2, -d/2), (w/2, d/2), (-w/2, d/2))], float))
    def ramp(s, x0, y0, x1, y1, z0, z1, axis='y'):
        """斜坡碰撞体：沿 axis 正方向从 z0 升到 z1，底面在 z0-0.3 以下封死。"""
        x0, x1 = min(x0, x1), max(x0, x1); lo = min(z0, z1) - .3; top = {(0, 0): z0, (1, 0): z0 if axis == 'y' else z1, (1, 1): z1, (0, 1): z1 if axis == 'y' else z0}; X, Y = (x0, x1), (y0, y1); s.cols['C_static'].append(np.array([[X[i], Y[j], lo] for i, j in top] + [[X[i], Y[j], z] for (i, j), z in top.items()], float))
    def put(s, soup, x, y, rz=0., z=0., col=None, foot=True, h=None, to='V_0_0'):
        """放一件落地家具，按需要加碰撞盒和脚下的接触阴影采样。col=(宽,深,高)。"""
        r = soup.at(x, y, z, rz); s.add(r, to=to)
        if col: s.colr(x, y, col[0], col[1], col[2], rz, z)
        if foot and z == 0: lo, hi = r.box(); s.foot(lo[0], lo[1], hi[0], hi[1])
        return r
    # --- json ---
    def spot(s, kind, sid, name, x, y, yaw, z=0., text=''): s.J['spots'].append(dict(id=sid, kind=kind, name=name, pos=upos(x, y, z), yaw=yaw)); s.notes[sid] = text
    def stand(s, x, y, yaw, pose='stand', who='student', z=0.): s.J['stands'].append(dict(pos=upos(x, y, z), yaw=yaw, pose=pose, who=who))
    def lamp(s, x, y, z, color='#FFE3B0', rng=6, kind='indoor'): s.J['lamps'].append(dict(pos=upos(x, y, z), color=color, range=rng, kind=kind))
    # --- 地面、墙 ---
    def floor(s, zones, rot=False, z=0., grid=1.6, ring=.24, to='V_0_0', feet=None, seg=None, cls=3):
        """把地面按区域剖分成三角面：区域边界和家具脚印都是顶点，没有叠放的贴片。zones 后面的盖住前面的。"""
        from mathutils.geometry import delaunay_2d_cdt
        from mathutils import Vector
        V, F = [], []
        for poly, _ in zones: F.append(list(range(len(V), len(V) + len(poly)))); V += [tuple(map(float, q)) for q in poly]
        base = np.array(zones[0][0]); lo, hi = base.min(0), base.max(0); ex = []
        nx, ny = max(1, round((hi[0] - lo[0]) / grid)), max(1, round((hi[1] - lo[1]) / grid)); ex += [(lo[0] + (hi[0] - lo[0]) * i / nx, lo[1] + (hi[1] - lo[1]) * j / ny) for i in range(nx + 1) for j in range(ny + 1)]
        for d in (.12, .45): n = max(2, round((hi[0] - lo[0]) / 1.1)); m = max(2, round((hi[1] - lo[1]) / 1.1)); ex += [(lo[0] + d + (hi[0] - lo[0] - 2 * d) * i / n, yy) for i in range(n + 1) for yy in (lo[1] + d, hi[1] - d)] + [(xx, lo[1] + d + (hi[1] - lo[1] - 2 * d) * j / m) for j in range(m + 1) for xx in (lo[0] + d, hi[0] - d)]
        for a0, b0, a1, b1 in (s.feet if feet is None else feet):
            for o in (-.03, ring):
                X0, Y0, X1, Y1 = a0 - o, b0 - o, a1 + o, b1 + o
                if X1 - X0 < .02 or Y1 - Y0 < .02: continue
                kx, ky = max(1, round((X1 - X0) / .9)), max(1, round((Y1 - Y0) / .9)); ex += [(X0 + (X1 - X0) * i / kx, q) for i in range(kx + 1) for q in (Y0, Y1)] + [(q, Y0 + (Y1 - Y0) * j / ky) for j in range(1, ky) for q in (X0, X1)]
            if a1 - a0 > .5 and b1 - b0 > .5: ex.append(((a0 + a1) / 2, (b0 + b1) / 2))
        seen = [np.array(v) for v in V]; cell = {}
        def near(q):
            i, j = int(q[0] // .11), int(q[1] // .11); return any((q[0] - w[0]) ** 2 + (q[1] - w[1]) ** 2 < .11 ** 2 for a in (-1, 0, 1) for b in (-1, 0, 1) for w in cell.get((i + a, j + b), ()))
        for v in V: cell.setdefault((int(v[0] // .11), int(v[1] // .11)), []).append(v)
        E = [(np.array(p[i], float), np.array(p[(i + 1) % len(p)], float)) for p, _ in zones for i in range(len(p))]; A = np.array([e[0] for e in E]); B = np.array([e[1] for e in E]); D = B - A; L2 = np.maximum((D ** 2).sum(1), 1e-9)
        for q in ex:
            if not (lo[0] <= q[0] <= hi[0] and lo[1] <= q[1] <= hi[1]) or near(q): continue
            t = np.clip(((np.array(q) - A) * D).sum(1) / L2, 0, 1); dd = np.hypot(*(A + D * t[:, None] - q).T)
            if .0005 < dd.min() < .05: continue  # 离区域边界太近会出细长三角形
            cell.setdefault((int(q[0] // .11), int(q[1] // .11)), []).append(q); V.append(q)
        ov, _, of, _, _, src = delaunay_2d_cdt([Vector(v) for v in V], [], F, 1, 1e-5, True); ov = np.array([tuple(v) for v in ov]); by = {}
        for f, o in zip(of, src): 
            if o: by.setdefault(max(o), []).append(f)
        for zi, tr in sorted(by.items()):
            m = zones[zi][1]; tr = np.array(tr); a = ov[tr]; c = (a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 1, 1] - a[:, 0, 1]) * (a[:, 2, 0] - a[:, 0, 0]); tr[c < 0] = tr[c < 0][:, ::-1]; a = ov[tr][np.abs(c) > 1e-9]; p = np.concatenate([a, np.full(a.shape[:2] + (1,), z)], -1); n = np.broadcast_to([0, 0, 1.], p.shape)
            if m in FLOORS:
                mat, size = FLOORS[m]; q = a[..., ::-1] if (rot if np.isscalar(rot) else m in rot) else a; s.add(S(p, n, q / size, MID[mat], b=cls * 10.), to=to)
            else: A, B = np.ptp(np.array(zones[zi][0]), 0); l0 = np.array(zones[zi][0]).min(0); s.add(S(p, n, uvof(m, a[..., 0] - l0[0], a[..., 1] - l0[1], A, B, .72), U(m).mat, b=cls * 10.), to=to)
    def wall(s, side, a0, a1, z0, z1, m, holes=(), zspan=None, off=0., dep=.22, rev=None, fine=1.3, to='V_0_0', cutz=(), fit=False):
        """一面墙：按门窗洞和转角加密网格，洞口自带内缩的侧壁。off 往室内偏移。"""
        raw = [h for h in holes if h[1] > a0 and h[0] < a1 and h[3] > z0 and h[2] < z1]; holes = [(max(h[0], a0), min(h[1], a1), max(h[2], z0), min(h[3], z1)) for h in raw]
        m, rev = ('wall:' + v if v in PLASTER else v for v in (m, rev)); src = U(m); zs = {z0, z1, *cutz}; as_ = {a0, a1}
        for q in (.1, .4): (zs.add(z0 + q), zs.add(z1 - q)) if z1 - z0 > 1.2 else None; (as_.add(a0 + q), as_.add(a1 - q)) if a1 - a0 > 1.2 else None
        for h in holes: as_ |= {h[0], h[1]}; zs |= {h[2], h[3]}
        if src.kind == 'tr' and src.fix and not fit:
            Hm = (src.r[3] - src.r[1]) * 2048 / 320; i = 1
            while z0 + i * Hm < z1 - 1e-4 and (z1 - z0) > Hm * 1.35: zs.add(z0 + i * Hm); i += 1
        def fill(v, st):
            v = sorted(v); o = [v[0]]
            for q in v[1:]:
                if q - o[-1] < .012: continue
                k = max(1, math.ceil((q - o[-1]) / st - .001)); b = o[-1]; o += [b + (q - b) * i / k for i in range(1, k + 1)]
            return o
        A, Z = fill(as_, fine), fill(zs, fine); q, uv = [], []; zb, zt = zspan or (z0, z1); sg = {'N': 1, 'S': -1, 'E': -1, 'W': 1}[side]
        for i in range(len(A) - 1):
            for j in range(len(Z) - 1):
                ca, cz = (A[i] + A[i + 1]) / 2, (Z[j] + Z[j + 1]) / 2
                if any(h[0] < ca < h[1] and h[2] < cz < h[3] for h in holes): continue
                aa = np.array([A[i], A[i + 1], A[i + 1], A[i]]); zz = np.array([Z[j], Z[j], Z[j + 1], Z[j + 1]]); q.append(np.stack([aa, zz], 1))
                if src.kind == 'tr' and src.fix:
                    Hm = (src.r[3] - src.r[1]) * 2048 / 320; one = fit or (z1 - z0) <= Hm * 1.35; bb = (zz - z0) / (z1 - z0) if one else np.clip((zz - z0) / Hm - math.floor((cz - z0) / Hm + 1e-6), 0, 1); uv.append(np.stack([aa / 6.4 * sg, src.r[1] + (src.r[3] - src.r[1]) * bb], 1))
                else: uv.append(uvof(m, (aa - a0) if sg > 0 else (a1 - aa), zz - zb, a1 - a0, zt - zb, (zz - zb) / (zt - zb)))
        q = np.array(q); pos = {'N': lambda a, z: (a, np.full_like(a, s.y1 - off), z), 'S': lambda a, z: (a, np.full_like(a, s.y0 + off), z), 'E': lambda a, z: (np.full_like(a, s.x1 - off), a, z), 'W': lambda a, z: (np.full_like(a, s.x0 + off), a, z)}[side]; nr = {'N': (0, -1, 0), 'S': (0, 1, 0), 'E': (-1, 0, 0), 'W': (1, 0, 0)}[side]; p = np.stack(pos(q[..., 0], q[..., 1]), -1); s.add(_orient(_q(p, np.broadcast_to(nr, p.shape), np.array(uv), src.mat, 10.)), to=to)
        out = -np.array(nr, float)
        for h, h0 in zip(holes, raw):
            r = rev or m
            for (aa, zz, nn) in (((h[0], h[0]), (h[2], h[3]), 1), ((h[1], h[1]), (h[2], h[3]), -1), ((h[0], h[1]), (h[3], h[3]), 'd'), ((h[0], h[1]), (h[2], h[2]), 'u')):
                if (nn == 'u' and (h[2] <= z0 + 1e-6)) or (nn == 'd' and h0[3] > z1 - 1e-6) or (nn == 1 and h0[0] < a0) or (nn == -1 and h0[1] > a1): continue
                b = np.array([pos(np.array([aa[0]]), np.array([zz[0]])), pos(np.array([aa[1]]), np.array([zz[1]]))], float).reshape(2, 3); al = np.array(pos(np.array([1.]), np.array([0.])), float).reshape(3) - np.array(pos(np.array([0.]), np.array([0.])), float).reshape(3); N = al * nn if nn in (1, -1) else np.array([0, 0, -1. if nn == 'd' else 1.]); L = np.linalg.norm(b[1] - b[0]); s.add(_orient(_q([[b[0], b[1], b[1] + out * dep, b[0] + out * dep]], [[N] * 4], [uvof(r, [0, L, L, 0], [0, 0, dep, dep], L, dep, [.55, .7, .7, .55])], U(r).mat)), to=to)
    def strip(s, side, a0, a1, z, prof, m, off=0., to='V_0_0', gaps=()):
        """沿墙走的线脚：踢脚线、腰线、挂镜线。prof=(凸出, 高)。"""
        segs = [(a0, a1)]
        for g0, g1 in gaps: segs = [q for u, v in segs for q in ((u, min(v, g0)), (max(u, g1), v)) if q[1] - q[0] > .03]
        if side in 'EW': segs = [(u + prof[0] - .002 if u == a0 else u, v - prof[0] + .002 if v == a1 else v) for u, v in segs]
        for u, v in segs: L = v - u; b = box(L, prof[0], prof[1], m, min(.008, prof[0] * .4), True, fm={'k': None}).at(0, -prof[0] / 2, 0).hung(); s.add(b, to=to, **s.wall_at(side, (u + v) / 2, z, off))
    # --- 收尾 ---
    def shell(s, dw, dh, dx=0., th=.24, wall_h=None):
        """碰撞外壳：地面、四面墙、门廊围挡。门洞留空由门的碰撞体封。"""
        H = wall_h or s.h; t = .5; s.col(s.x0 - t, s.y0 - t, -.5, s.x1 + t, s.y1 + t, 0); s.col(s.x0 - t, s.y1, 0, s.x1 + t, s.y1 + t, H); s.col(s.x0 - t, s.y0 - th, 0, s.x0, s.y1 + t, H); s.col(s.x1, s.y0 - th, 0, s.x1 + t, s.y1 + t, H)
        s.col(s.x0 - t, s.y0 - th, 0, dx - dw / 2, s.y0, H); s.col(dx + dw / 2, s.y0 - th, 0, s.x1 + t, s.y0, H); s.col(dx - dw / 2, s.y0 - th, dh, dx + dw / 2, s.y0, H); w = max(dw / 2 + .5, 1.4); y1 = s.y0 - th; s.col(dx - w, y1 - 1.5, -.5, dx + w, y1, 0); s.col(dx - w - .3, y1 - 1.8, 0, dx + w + .3, y1 - 1.5, 3); s.col(dx - w - .3, y1 - 1.5, 0, dx - w, y1, 3); s.col(dx + w, y1 - 1.5, 0, dx + w + .3, y1, 3)
    def light(s, D=1.6, rays=56, k=.9, low=.62):
        """顶点色 R：固定方向集合打光线算环境光遮蔽，不带随机噪点。"""
        from mathutils.bvhtree import BVHTree
        objs = {}
        for n, L in s.parts.items(): objs[n] = dedupe(clean(cat(L))); s.parts[n] = [objs[n]]
        W = {n: (o.at(*s.anim[n]) if n in s.anim else o) for n, o in objs.items()}; solid = {n: ~np.isin(o.m, list(NOOCC)) for n, o in W.items()}; cls = {n: (np.maximum(o.b, 0) // 10).astype(int) for n, o in W.items()}
        if (cls.get('Ceiling', np.zeros(1)) == 1).any(): cls['Ceiling'] = np.where(cls['Ceiling'] == 1, 1, 2)  # 平顶不吃横条和木梁的遮蔽
        def tree(L): T = np.concatenate(L); return BVHTree.FromPolygons(T.reshape(-1, 3).tolist(), np.arange(len(T) * 3).reshape(-1, 3).tolist(), all_triangles=True)
        casts = [tree([o.p[solid[n]] for n, o in W.items()]).ray_cast, tree([o.p[solid[n] & (cls[n] != 2)] for n, o in W.items() if n[:2] != 'A_']).ray_cast, tree([o.p[solid[n] & ((cls[n] == 1) | (cls[n] == 3))] for n, o in W.items()]).ray_cast]  # 全部｜不含挂件和活动件｜只有墙地顶
        for o in objs.values(): o.b = np.where(o.b >= 0, o.b % 10, o.b)
        def buried(q, ds): return sum(h[3] is not None and h[1][0] * d[0] + h[1][1] * d[1] + h[1][2] * d[2] > 0 for d, h in ((d, casts[0](q, d, D)) for d in ds)) > .3 * rays  # 三成以上的光线先打到反面
        i = np.arange(rays) + .5; ph = math.pi * (1 + 5 ** .5) * i; rr = np.sqrt(i / rays); dirs = np.stack([rr * np.cos(ph), rr * np.sin(ph), np.sqrt(1 - rr ** 2)], 1); s.ao = {}; tot = 0
        for n, o in W.items():
            use = ~np.isin(o.m, list(NOAO)); R = np.ones(o.p.shape[:2]); 
            if use.any():
                p = o.p[use]; nn = o.n[use]; ce = p.mean(1, keepdims=True) - p; ln = np.linalg.norm(ce, axis=-1, keepdims=True); q = p + ce / np.maximum(ln, 1e-9) * np.minimum(ln * .3, .02) + nn * .008; wl = np.repeat(np.where(cls[n][use] == 3, 2, cls[n][use] == 1), 3); key = np.c_[np.round(np.concatenate([p, nn * 2], -1).reshape(-1, 6) * 200).astype(np.int64), wl]; _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1); cnt = np.bincount(inv); Q = np.stack([np.bincount(inv, q.reshape(-1, 3)[:, a]) / cnt for a in range(3)], 1); N = nn.reshape(-1, 3)[first]; P1 = p.reshape(-1, 3)[first]; E = np.stack([np.bincount(inv, np.broadcast_to(ce, p.shape).reshape(-1, 3)[:, a]) / cnt for a in range(3)], 1); C = [(((casts[0], 1.),), ((casts[2], .6), (casts[1], .4)), ((casts[1], 1.),))[int(v)] for v in wl[first]]; val = np.empty(len(Q)); tot += len(Q); cache = {}
                for a in range(len(Q)):
                    nv = N[a]; kk = (round(nv[0], 2), round(nv[1], 2), round(nv[2], 2)); ds = cache.get(kk)
                    if ds is None: up_ = np.array([0, 0, 1.]) if abs(nv[2]) < .9 else np.array([1., 0, 0]); t = np.cross(up_, nv); t /= np.linalg.norm(t); bt = np.cross(nv, t); ds = cache[kk] = [tuple(v) for v in (dirs[:, :1] * t + dirs[:, 1:2] * bt + dirs[:, 2:] * nv).tolist()]
                    o3 = tuple(Q[a].tolist()); val[a] = 0.
                    for cast, wt in C[a]:  # 大面的网格粗：主要按墙地顶算，家具只占四成，不留脏块
                        acc = 0.
                        for d in ds:
                            h = cast(o3, d, D)[3]
                            if h is not None: acc += 1 - h / D
                        val[a] += acc * wt
                    if C[a][0][0] is casts[0] and val[a] > .3 * rays and buried(o3, ds):  # 顶点埋在别的东西里（柱脚、柱顶）：往面中间挪，在露出来的地方取样
                        for f in (.3, .6):
                            o4 = tuple((P1[a] + E[a] * f + nv * .008).tolist())
                            if not buried(o4, ds): val[a] = min(val[a], sum(1 - h / D for h in (casts[0](o4, d, D)[3] for d in ds) if h is not None)); break
                R[use] = np.clip(1 - k * val / rays, low, 1)[inv].reshape(-1, 3)
            for mm, k_ in SOFT.items(): q = o.m == mm; R[q] = 1 - (1 - R[q]) * k_
            for lo_, hi_, k_ in s.soft: c_ = o.p.mean(1); q = ((c_ > lo_) & (c_ < hi_)).all(1); R[q] = 1 - (1 - R[q]) * k_  # 露天的花木遮蔽减弱，免得发灰
            s.ao[n] = flip_quads(objs[n], R)
        s.nao = tot
    def tris(s): return {n: sum(map(len, L)) for n, L in s.parts.items()}

def flip_quads(o, R):
    """平的四边形有两种对角线切法。选明暗差小的那条，遮蔽过渡就不会露出三角形。"""
    p = o.p; a, b = p[:-1], p[1:]; eq = lambda u, v: np.abs(u - v).max(-1) < 1e-7
    f = eq(a[:, 0], b[:, 0]) & eq(a[:, 2], b[:, 1]); r = eq(a[:, 2], b[:, 2]) & eq(a[:, 0], b[:, 1]); same = (o.m[:-1] == o.m[1:]) & (f | r); i = np.flatnonzero(same); keep = []; last = -2
    for q in i.tolist():
        if q > last + 1: keep.append(q); last = q
    i = np.array(keep, int)
    if not len(i): return R
    F = f[i]; pick_ = lambda A: np.where(F.reshape((-1,) + (1,) * (A.ndim - 1)), np.stack([A[i, 0], A[i, 1], A[i, 2], A[i + 1, 2]], 1), np.stack([A[i, 2], A[i, 1], A[i, 0], A[i + 1, 0]], 1))
    P = pick_(p); e1, e2, e3 = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0], P[:, 3] - P[:, 0]; c = np.cross(e1, e2); L = np.linalg.norm(c, axis=1); vol = np.abs((c * e3).sum(1)) / np.maximum(L, 1e-12); w1, w2 = np.cross(P[:, 2] - P[:, 1], P[:, 3] - P[:, 1]), np.cross(P[:, 3] - P[:, 1], e1 * -1)
    v = pick_(R[..., None])[..., 0]; go = (vol < 1e-5) & ((w1 * c).sum(1) > 1e-10) & ((w2 * c).sum(1) > 1e-10) & (np.abs(v[:, 0] - v[:, 2]) > np.abs(v[:, 1] - v[:, 3]) + .01); i, F = i[go], F[go]; R = R.copy()
    for A in (o.p, o.n, o.uv, o.g, R):
        q = pick_(A) if A.ndim == 3 else pick_(A[..., None])[..., 0]; fwd = F.reshape((-1,) + (1,) * (A.ndim - 2)); t1 = np.stack([q[:, 1], q[:, 2], q[:, 3]], 1); t2 = np.stack([q[:, 1], q[:, 3], q[:, 0]], 1); ff = F.reshape((-1,) + (1,) * (A.ndim - 1)); A[i] = np.where(ff, t1, t1[:, ::-1]); A[i + 1] = np.where(ff, t2, t2[:, ::-1])
    return R
def ceiling(R, z, m='wall:white', nx=4, ny=4, box_=None, holes=()):
    x0, x1, y0, y1 = box_ or (R.x0, R.x1, R.y0, R.y1); X, Y = np.linspace(x0, x1, nx + 1), np.linspace(y0, y1, ny + 1)
    for h in holes: X, Y = np.unique(np.r_[X, h[0], h[1]]), np.unique(np.r_[Y, h[2], h[3]])
    for a, b in zip(X, X[1:]):
        for c, d in zip(Y, Y[1:]):
            if b - a < 1e-6 or d - c < 1e-6 or any(h[0] < (a + b) / 2 < h[1] and h[2] < (c + d) / 2 < h[3] for h in holes): continue
            R.add(quad4([(a, d, z), (b, d, z), (b, c, z), (a, c, z)], m, t=.8).tag(10), to='Ceiling')
def shafts(R, pts, d, m='beam:white', to='V_0_1', z=.015):
    """一束斜射进来的光：pts 是窗口四角，d 是光走的方向。只建四个侧面，正面朝外。放在 V_0_1 里；M_beam 的 night=-1，浓淡由引擎按太阳定。"""
    d = np.array(d, float); a = [np.array(v, float) for v in pts]; e = [v + d * ((v[2] - z) / -d[2]) for v in a]; c0 = np.mean(a + e, 0)
    for i in range(4): q = quad4([a[i], a[(i + 1) % 4], e[(i + 1) % 4], e[i]], m, t=.8); R.add(q if ((q.n[0, 0] * (q.p[0].mean(0) - c0)).sum() > 0) else q.back(), to=to)
def rects(x0, y0, x1, y1, w):
    """矩形线框拆成四条，给地面分区用。"""
    R4 = [(x0, y0, x1, y0 + w), (x0, y1 - w, x1, y1), (x0, y0 + w, x0 + w, y1 - w), (x1 - w, y0 + w, x1, y1 - w)]; return [[(a, b), (c, b), (c, d), (a, d)] for a, b, c, d in R4]
def rect(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
def vista(R, side, a0, a1, dist, z0, H=13., gz=None, off=.3, r=None, W=26.):
    """窗外的布景：背景板三面围住、转角抹圆，再加一块草地和一顶天空，从屋里哪个角度看出去都有东西。a0–a1 是沿墙的范围，dist 是离墙多远。"""
    r = r or min(dist * .75, (a1 - a0) / 3); T = np.linspace(0, math.pi / 2, 5); L = [(a0, off)] + [(a0 + r - r * math.cos(t), dist - r + r * math.sin(t)) for t in T] + [(a1 - r + r * math.sin(t), dist - r + r * math.cos(t)) for t in T] + [(a1, off)]
    f = {'N': lambda a, d: (a, R.y1 + d), 'S': lambda a, d: (a, R.y0 - d), 'W': lambda a, d: (R.x0 - d, a), 'E': lambda a, d: (R.x1 + d, a)}[side]; P = [f(*q) for q in L]; P = P[::-1] if side in 'SE' else P  # 站在屋里看，从左到右
    u0, v0, u1, v1 = U('bk:all').r; m = MID['M_back']; p, uv, s = [], [], 0.; z1 = z0 + H; mid = f((a0 + a1) / 2, off)
    for (xa, ya), (xb, yb) in zip(P, P[1:]):
        l = math.hypot(xb - xa, yb - ya); c = [0.] + [q for q in (k * W - s for k in range(1, 9)) if 1e-3 < q < l - 1e-3] + [l]
        for i, j in zip(c, c[1:]):
            A, B = [(xa + (xb - xa) * q / l, ya + (yb - ya) * q / l) for q in (i, j)]; k = math.floor((s + (i + j) / 2) / W); ua, ub = [u0 + (u1 - u0) * min(max((s + q) / W - k, 0), 1) for q in (i, j)]
            p += [[(*A, z0), (*B, z0), (*B, z1)], [(*A, z0), (*B, z1), (*A, z1)]]; uv += [[(ua, v0), (ub, v0), (ub, v1)], [(ua, v0), (ub, v1), (ua, v1)]]
        s += l
    for z, v, up_ in ((z0 if gz is None else gz, v0 + .003, True), (z1, v1 - .003, False)):
        for q, w in zip(P, P[1:]): t = [(*mid, z), (*w, z), (*q, z)]; p.append(t if up_ else t[::-1]); uv.append([(.5, v)] * 3)
    p = np.array(p); n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True); R.add(S(p, np.repeat(n[:, None], 3, 1), uv, m))

# ---------- bpy 输出 ----------
def mesh_object(name, o, R, mats):
    import bpy
    p, n, uv = o.p.reshape(-1, 3), o.n.reshape(-1, 3), o.uv.reshape(-1, 2); ln = np.linalg.norm(n, axis=1, keepdims=True); n = n / np.maximum(ln, 1e-12); key = np.round(np.concatenate([p * 1e5, n * 1e3], 1)).astype(np.int64); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1)
    order = np.argsort(first); rank = np.empty_like(order); rank[order] = np.arange(len(order)); idx = rank[inv]; V = p[first[order]]; used = sorted(set(o.m.tolist())); slot = {m: i for i, m in enumerate(used)}; T = len(o.m)
    me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(T * 3); me.loops.foreach_set('vertex_index', idx.astype(np.int32)); me.polygons.add(T); me.polygons.foreach_set('loop_start', np.arange(0, T * 3, 3, dtype=np.int32)); me.polygons.foreach_set('material_index', np.array([slot[m] for m in o.m], np.int32)); me.polygons.foreach_set('use_smooth', np.ones(T, bool))
    for m in used: me.materials.append(mats[MNAME[m]])
    me.update(calc_edges=True); l = me.uv_layers.new(name='UVMap'); l.uv.foreach_set('vector', uv.astype(np.float32).ravel()); c = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER'); col = np.ones((T * 3, 4), np.float32); col[:, 0] = R.ravel(); col[:, 1] = np.clip(o.g, 0, 1).ravel(); col[:, 2] = np.repeat(np.clip(o.b, 0, 1), 3); col = np.round(col * 255) / 255; c.data.foreach_set('color_srgb', col.astype(np.float32).ravel()); me.normals_split_custom_set(n.astype(np.float32).tolist()); assert not me.validate(verbose=True), name
    return bpy.data.objects.new(name, me)
def col_object(name, hulls, mat):
    import bpy
    V, F = [], []
    for h in hulls:
        c = h.mean(0); assert np.dot(np.cross(h[1] - h[0], h[2] - h[0]), h[4] - h[0]) > 0 and np.dot(np.cross(h[1] - h[0], h[3] - h[0]), h[6] - h[0]) > 0, f'碰撞块里外反了：{c}'; b = len(V); V += h.tolist(); F += [(b, b+2, b+1), (b, b+3, b+2), (b+4, b+5, b+6), (b+4, b+6, b+7)] + [t for i in range(4) for j in [(i + 1) % 4] for t in ((b+i, b+j, b+4+j), (b+i, b+4+j, b+4+i))]
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.materials.append(mat); me.update(); return bpy.data.objects.new(name, me)

def frozen_exporter():
    """导出器会写入当前时间；换成固定时间，重跑出来的 FBX 才逐字节相同。"""
    import addon_utils
    addon_utils.enable('io_scene_fbx'); from io_scene_fbx import export_fbx_bin as e
    class DT(datetime.datetime):
        @classmethod
        def now(cls, tz=None): return cls(2026, 4, 7, 8, 0, 0)
    import types; e.datetime = types.SimpleNamespace(datetime=DT, timedelta=datetime.timedelta, timezone=datetime.timezone)
def export(path, root, objs):
    """场景件：导出前每个网格的世界矩阵左乘绕 Z 转 180°，设置照抄 cache_sea_deep/export_fbx.py。"""
    import bpy
    from mathutils import Matrix
    SET = dict(axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_UNITS', bake_space_transform=True, mesh_smooth_type='FACE', object_types={'MESH', 'EMPTY'}, use_selection=True, add_leaf_bones=False, bake_anim=False, use_mesh_modifiers=True, path_mode='STRIP', use_custom_props=True)
    rot = Matrix.Rotation(math.pi, 4, 'Z'); old = {o: o.matrix_world.copy() for o in objs}
    for o in objs: o.parent = root; o.matrix_world = rot @ old[o]
    bpy.context.view_layer.update(); bpy.ops.object.select_all(action='DESELECT')
    for o in [root] + objs: o.select_set(True)
    bpy.context.view_layer.objects.active = root; bpy.ops.export_scene.fbx(filepath=str(path), **SET)
    for o in objs: o.matrix_world = old[o]
    bpy.context.view_layer.update()
