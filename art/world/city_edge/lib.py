"""city_edge 的几何库：三角形汤、基本形体、调色板和材质登记。

坐标一律用 Blender 的场景约定：X 东、Y 北（= Unity z）、Z 上（= Unity y），1 单位 = 1 米。
所有形体以三角形汤 G 表示（每个角带位置、UV、法线、顶点色），合并、变换、剔除都在 numpy 里做，
最后才焊接成 Blender 网格。
"""
import math
from collections import OrderedDict
import numpy as np

# ---------------------------------------------------------------- 材质登记
MATS = OrderedDict()          # 名字 -> materials.json 的一条
MID = {}                      # 名字 -> 序号


def material(name, kind='opaque', color='#FFFFFF', shade='#B5A6C6', tex=None, night=0, alpha=None):
    d = OrderedDict(kind=kind, color=color, shade=shade)
    if tex:
        d['tex'] = tex
    d['night'] = night
    if alpha is not None:
        d['alpha'] = alpha
    MATS[name] = d
    MID.setdefault(name, len(MID))
    return name


def hexrgb(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


def rgbhex(c):
    return '#%02X%02X%02X' % tuple(int(round(max(0, min(1, x)) * 255)) for x in c)


# ---------------------------------------------------------------- 空气透视
# 0 近处；1 60 米外；2 200 米外；3 450 米外；4 900 米外；5 1400 米外
HAZE = hexrgb('#9DC5F0')
HAZE_F = [0.0, .10, .24, .40, .55, .70]


def haze(c, h):
    c = hexrgb(c) if isinstance(c, str) else np.asarray(c, float)
    f = HAZE_F[h] if isinstance(h, int) else h
    return c * (1 - f) + HAZE * f


def shade_for(h, base='#BBADD1'):
    """背光色（乘在贴图上）：近处偏紫，越远越接近天蓝、反差越小。"""
    f = (HAZE_F[h] if isinstance(h, int) else h) / .70
    a, b = hexrgb(base), hexrgb('#C3D6F2')
    return rgbhex(a * (1 - f) + b * f)


# ---------------------------------------------------------------- 调色板（palette.png：128 色 x 8 列）
PAL = OrderedDict((
    ('cream', '#FFF3DF'), ('ivory', '#F8ECD8'), ('white', '#FDFBF7'), ('warmgrey', '#E7E0D8'), ('bluegrey', '#D3DDE9'),
    ('lightblue', '#C6DCF0'), ('mint', '#D3E9DC'), ('peach', '#FBDDCB'), ('pinkwall', '#F7D9DA'), ('sandwall', '#EEDCBC'),
    ('beige', '#E5CFB2'), ('brick', '#CB7C6B'), ('tan', '#CBA481'), ('wood', '#B07D55'), ('darkwood', '#7F5945'),
    ('conc', '#D2D0CF'), ('conc_d', '#B3B2B8'), ('conc_l', '#E8E6E3'), ('asphalt', '#8F929E'), ('stone', '#C2BCB3'),
    ('stone_d', '#9A9493'), ('navy', '#42597F'), ('navy2', '#5D749B'), ('brickred', '#CB6853'), ('terracotta', '#DF8963'),
    ('greygreen', '#82A08D'), ('slate', '#737E90'), ('charcoal', '#5A6172'), ('brownroof', '#916C5B'), ('skyroof', '#7FB0DA'),
    ('steel', '#C7D0DA'), ('steel_d', '#8F9AAA'), ('white_m', '#F4F7FA'), ('dark_m', '#4C5464'), ('sakura', '#F6C6D6'),
    ('sakura_d', '#EBA4BE'), ('sky', '#9CC8EE'), ('green', '#3FBF7F'), ('red', '#E4584E'), ('vermilion', '#EA5E3F'),
    ('yellow', '#FACC45'), ('orange', '#F59F4A'), ('blue', '#4384CF'), ('deepblue', '#3261A4'), ('teal', '#43AAAB'),
    ('purple', '#9D88CC'), ('lime', '#BBD963'), ('black', '#383B46'), ('rubber', '#454853'), ('soil', '#AE8F70'),
    ('beach', '#F0DFBB'), ('grass', '#A2CD78'), ('grass_d', '#74AA68'), ('trunk', '#836557'), ('trunk_d', '#634F4F'),
    ('rock', '#B1A9A4'), ('rock_d', '#8A858C'), ('moss', '#93B276'), ('glass', '#8FC0E8'), ('glass_d', '#6093C6'),
    ('glass_l', '#C8E4F8'), ('rust', '#B4735A'), ('rail', '#D5DDE6'), ('railside', '#9B7F74'), ('canopy', '#7DB07A'),
    ('ship_red', '#D0564F'), ('ship_navy', '#3E5687'), ('ship_teal', '#4B9AA5'), ('cont_a', '#E07C54'), ('cont_b', '#5B9BD3'),
    ('cont_c', '#E9C657'), ('cont_d', '#7FBF92'), ('cont_e', '#D95F6F'), ('cont_f', '#F0EEEA'), ('islet', '#8FBE74'),
    ('islet_d', '#5F9A6C'), ('lawn', '#B6DA85'), ('snow', '#F1F7FD'), ('amber', '#FFC55C'), ('lampwarm', '#FFE9BC'),
    ('lampred', '#FF6A5C'), ('foam', '#F3FAFF'), ('wet', '#7D9FC4'), ('pile', '#9A8E84'), ('duct', '#B9C0C9'),
    ('sakura_l', '#FBE1EA'), ('bamboo', '#A9C96B'), ('net', '#5BB08A'), ('curtain', '#F8F0E2'), ('awn_r', '#E86F63'),
    ('awn_b', '#5F9ED8'), ('awn_g', '#6FBF95'), ('laundry', '#FFFFFF'), ('skin', '#F4D3B8'), ('hair', '#6B5550'),
    ('gold', '#E9C67A'), ('plum', '#7D6A8E'), ('seawall', '#DAD8D4'), ('seawall_d', '#B9BCC4'), ('void', '#6C7893'),
))
PAL_COLS, PAL_ROWS = 16, 64
PAL_IX = {n: i for i, n in enumerate(PAL)}
assert len(PAL) <= 128


class Look:
    """材质 + UV 规则。rect：面的 (s,t) 铺满矩形；strip：U 按米数循环，V 占一条带。"""
    __slots__ = ('mat', 'r', 'per', 'flat', 'gap')

    def __init__(s, mat, r, per=None, flat=False, gap=None):
        s.mat, s.r, s.per, s.flat, s.gap = mat, r, per, flat, gap

    def map(s, st, size, off=0.0):
        u0, v0, u1, v1 = s.r
        o = np.empty(st.shape)
        if s.per is None:
            o[..., 0] = u0 + (u1 - u0) * st[..., 0]
        else:
            o[..., 0] = st[..., 0] * np.asarray(size)[..., None, 0] / s.per + off
        o[..., 1] = v0 + (v1 - v0) * st[..., 1]
        return o


def paint(name, h=0, mat=None):
    """调色板里的一个纯色格（带很轻的上亮下暗），h 是空气透视档。"""
    i = PAL_IX[name]
    c, r = (i // PAL_ROWS) * 8 + h, i % PAL_ROWS
    x0, y0 = c / PAL_COLS, 1 - (r + 1) / PAL_ROWS
    k = .42 if h >= 3 else .22
    w, t = 1 / PAL_COLS, 1 / PAL_ROWS
    return Look(mat or 'M_paint%d' % h, (x0 + w * k, y0 + t * k, x0 + w * (1 - k), y0 + t * (1 - k)))


# ---------------------------------------------------------------- 三角形汤
class G:
    __slots__ = ('P', 'UV', 'N', 'C', 'M')

    def __init__(s, P, UV, N, C, M):
        s.P, s.UV, s.N, s.C, s.M = P, UV, N, C, M

    def __len__(s):
        return len(s.P)

    def copy(s):
        return G(s.P.copy(), s.UV.copy(), s.N.copy(), s.C.copy(), s.M.copy())

    def xf(s, R=None, t=(0, 0, 0)):
        P, N, UV, C = s.P, s.N, s.UV, s.C
        if R is not None:
            R = np.asarray(R, float)
            P = P @ R.T
            Q = np.linalg.inv(R)
            N = N @ Q
            N = N / np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-12)
            if np.linalg.det(R) < 0:
                P, N, UV, C = P[:, ::-1], N[:, ::-1], UV[:, ::-1], C[:, ::-1]
        return G(P + np.asarray(t, float), UV.copy(), N.copy(), C.copy(), s.M.copy())

    def move(s, x=0, y=0, z=0):
        return G(s.P + np.array((x, y, z), float), s.UV, s.N, s.C, s.M)

    def scale(s, k):
        k = (k, k, k) if np.isscalar(k) else k
        return s.xf(np.diag(k))

    def rotz(s, deg):
        return s.xf(rz(deg))

    def place(s, x, y, z=0, yaw=180, k=1.0):
        """本地正面朝 -Y；yaw 是罗盘角（0 北、90 东、180 南）。"""
        R = rz(180 - yaw)
        if not np.isscalar(k) or k != 1.0:
            R = R @ np.diag((k, k, k) if np.isscalar(k) else k)
        return s.xf(R, (x, y, z))

    def ao(s, f):
        """f(P)->倍率，乘到 R。"""
        s.C = s.C.copy()
        s.C[..., 0] *= np.clip(f(s.P), 0, 1)
        return s

    def ao_z(s, z0, z1, a0, a1=1.0):
        return s.ao(lambda P: a0 + (a1 - a0) * np.clip((P[..., 2] - z0) / (z1 - z0), 0, 1))

    def sway(s, z0, z1, k=1.0):
        s.C = s.C.copy()
        s.C[..., 1] = np.clip((s.P[..., 2] - z0) / (z1 - z0), 0, 1) ** 1.5 * k
        return s

    def rand(s, r, per=2):
        """每 per 个三角形一个随机数写进 B。"""
        n = (len(s) + per - 1) // per
        s.C = s.C.copy()
        s.C[..., 2] = np.repeat(r.random(n), per)[:len(s), None]
        return s

    def flip(s):
        return G(s.P[:, ::-1].copy(), s.UV[:, ::-1].copy(), -s.N[:, ::-1], s.C[:, ::-1].copy(), s.M.copy())

    def two(s, gap=.004):
        """双面：背面单独一份，沿法线错开几毫米。"""
        b = s.flip()
        b.P = b.P + b.N.mean(1, keepdims=True) * gap
        return join([s, b])

    def sel(s, m):
        return G(s.P[m], s.UV[m], s.N[m], s.C[m], s.M[m])

    def bounds(s):
        q = s.P.reshape(-1, 3)
        return q.min(0), q.max(0)


def empty():
    return G(np.zeros((0, 3, 3)), np.zeros((0, 3, 2)), np.zeros((0, 3, 3)), np.zeros((0, 3, 4)), np.zeros(0, int))


def join(a):
    a = [g for g in a if g is not None and len(g)]
    if not a:
        return empty()
    return G(*(np.concatenate([getattr(g, k) for g in a]) for k in ('P', 'UV', 'N', 'C', 'M')))


def rz(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array(((c, -s, 0), (s, c, 0), (0, 0, 1.)))


def rx(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array(((1., 0, 0), (0, c, -s), (0, s, c)))


def ry(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array(((c, 0, s), (0, 1., 0), (-s, 0, c)))


ST = np.array(((0, 0), (1, 0), (1, 1), (0, 1)), float)


def quads(A, look, ao=1.0, N=None, st=None, off=0.0, B=0.0):
    """A：(K,4,3)，从外面看逆时针：左下、右下、右上、左上。ao 可为标量 / (下,上) / (K,4)。"""
    A = np.asarray(A, float).reshape(-1, 4, 3)
    K = len(A)
    if K == 0:
        return empty()
    st_ = np.broadcast_to(ST, (K, 4, 2)) if st is None else np.broadcast_to(np.asarray(st, float), (K, 4, 2))
    size = np.stack([np.linalg.norm(A[:, 1] - A[:, 0], axis=-1), np.linalg.norm(A[:, 3] - A[:, 0], axis=-1)], -1)
    uv = look.map(st_, size, off)
    if N is None:
        n = np.cross(A[:, 2] - A[:, 0], A[:, 3] - A[:, 1])
        n = n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)
        N = np.broadcast_to(n[:, None], (K, 4, 3))
    else:
        N = np.broadcast_to(np.asarray(N, float), (K, 4, 3))
    if np.isscalar(ao):
        R = np.full((K, 4), float(ao))
    else:
        ao = np.asarray(ao, float)
        R = np.broadcast_to(ao[[0, 0, 1, 1]], (K, 4)) if ao.shape == (2,) else np.broadcast_to(ao, (K, 4))
    C = np.zeros((K, 4, 4))
    C[..., 0] = R
    C[..., 2] = B if np.isscalar(B) else np.asarray(B, float).reshape(-1, 1)
    C[..., 3] = 1
    ix = np.array((0, 1, 2, 0, 2, 3))
    return G(A[:, ix].reshape(-1, 3, 3), uv[:, ix].reshape(-1, 3, 2), N[:, ix].reshape(-1, 3, 3).copy(),
             C[:, ix].reshape(-1, 3, 4), np.full(K * 2, MID[look.mat]))


def quad(a, b, c, d, look, ao=1.0, **k):
    return quads([[a, b, c, d]], look, ao, **k)


def tri(a, b, c, look, ao=1.0, st=((0, 0), (1, 0), (.5, 1)), N=None):
    P = np.array([[a, b, c]], float)
    n = np.cross(P[0, 1] - P[0, 0], P[0, 2] - P[0, 0])
    n = n / max(np.linalg.norm(n), 1e-12)
    size = np.array([[np.linalg.norm(P[0, 1] - P[0, 0]), 1.0]])
    uv = look.map(np.array([st], float), size)
    C = np.zeros((1, 3, 4))
    C[..., 0] = ao
    C[..., 3] = 1
    N_ = np.broadcast_to(n, (1, 3, 3)).copy() if N is None else np.asarray(N, float).reshape(1, 3, 3)
    return G(P, uv, N_, C, np.array([MID[look.mat]]))


FACES = {  # 每个面四角（按 0/1 取 min/max），从外看逆时针、左下起
    's': ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)),   # -Y
    'n': ((1, 1, 0), (0, 1, 0), (0, 1, 1), (1, 1, 1)),   # +Y
    'w': ((0, 1, 0), (0, 0, 0), (0, 0, 1), (0, 1, 1)),   # -X
    'e': ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)),   # +X
    't': ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)),   # +Z
    'b': ((0, 1, 0), (1, 1, 0), (1, 0, 0), (0, 0, 0)),   # -Z
}


def box(x0, x1, y0, y1, z0, z1, look, faces='snwet', ao=1.0, top=None, bot=None, atop=None):
    """直角盒。look 用于侧面，top/bot 可换材质。ao=(下,上) 时只作用在侧面。"""
    lo, hi = np.array((x0, y0, z0), float), np.array((x1, y1, z1), float)
    out = []
    side = [f for f in faces if f in 'snwe']
    if side:
        A = np.array([[np.where(np.array(c) == 1, hi, lo) for c in FACES[f]] for f in side])
        out.append(quads(A, look, ao))
    hi_ao = ao if np.isscalar(ao) else ao[1]
    lo_ao = ao if np.isscalar(ao) else ao[0]
    if 't' in faces:
        out.append(quads([[np.where(np.array(c) == 1, hi, lo) for c in FACES['t']]], top or look, hi_ao if atop is None else atop))
    if 'b' in faces:
        out.append(quads([[np.where(np.array(c) == 1, hi, lo) for c in FACES['b']]], bot or look, min(lo_ao, .7)))
    return join(out)


def cbox(cx, cy, z0, w, d, h, c, look, ao=1.0, top=None, faces='snwet', bottom=False):
    """倒角盒：中心 (cx,cy)、底 z0、宽 w(X) 深 d(Y) 高 h，竖棱和顶棱倒角 c。30 面。"""
    x0, x1, y0, y1, z1 = cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2, z0 + h
    a0, a1 = (ao, ao) if np.isscalar(ao) else ao
    # 三圈轮廓：底圈八点、上圈八点（低 c）、顶圈四点收进 c
    ring = np.array(((x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)))
    zt = z1 - c
    A, R = [], []
    for i in range(8):
        p, q = ring[i], ring[(i + 1) % 8]
        A.append(((*p, z0), (*q, z0), (*q, zt), (*p, zt)))
    g = [quads(A, look, (a0, a1))]
    t = np.array(((x0 + c, y0 + c), (x1 - c, y0 + c), (x1 - c, y1 - c), (x0 + c, y1 - c)))
    tl = top or look
    B = []
    for k in range(4):
        p, q = ring[2 * k], ring[2 * k + 1]
        B.append(((*p, zt), (*q, zt), (*t[(k + 1) % 4], z1), (*t[k], z1)))
    g.append(quads(B, look, a1))
    for k in range(4):
        p, q = ring[2 * k + 1], ring[(2 * k + 2) % 8]
        g.append(tri((*p, zt), (*q, zt), (*t[(k + 1) % 4], z1), look, a1))
    g.append(quads([[(*t[0], z1), (*t[1], z1), (*t[2], z1), (*t[3], z1)]], tl, a1))
    if bottom:
        g.append(polycap([(*p, z0) for p in ring], look, a0 * .8, up=False))
    return join(g)


def polycap(pts, look, ao=1.0, up=True, scale=None):
    """平面多边形（逆时针给点），扇形三角化后写面；凹多边形用耳切。"""
    P = np.asarray(pts, float)
    ix = earcut(P[:, :2])
    lo, hi = P[:, :2].min(0), P[:, :2].max(0)
    st = (P[:, :2] - lo) / np.maximum(hi - lo, 1e-9)
    size = np.array([hi - lo])
    uv = look.map(st[None], size)[0]
    T = np.array(ix)
    if not up:
        T = T[:, ::-1]
    n = np.zeros((len(T), 3, 3))
    n[..., 2] = 1 if up else -1
    C = np.zeros((len(T), 3, 4))
    R = np.full(len(P), float(ao)) if np.isscalar(ao) else np.asarray(ao, float)
    C[..., 0] = R[T]
    C[..., 3] = 1
    return G(P[T], uv[T], n, C, np.full(len(T), MID[look.mat]))


def earcut(p):
    """简单多边形耳切，返回逆时针三角形索引。"""
    n = len(p)
    ix = list(range(n))
    area = sum(p[i][0] * p[(i + 1) % n][1] - p[(i + 1) % n][0] * p[i][1] for i in range(n))
    if area < 0:
        ix.reverse()

    def cr(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
    out = []
    guard = 0
    while len(ix) > 3 and guard < 20000:
        guard += 1
        best = None
        for k in range(len(ix)):
            a, b, c = ix[k - 1], ix[k], ix[(k + 1) % len(ix)]
            w = cr(p[a], p[b], p[c])
            if w <= 1e-12:
                if abs(w) <= 1e-12:
                    best = (k, None)
                    break
                continue
            if any(cr(p[a], p[b], p[j]) >= -1e-12 and cr(p[b], p[c], p[j]) >= -1e-12 and cr(p[c], p[a], p[j]) >= -1e-12
                   for j in ix if j not in (a, b, c)):
                continue
            q = w / (np.linalg.norm(p[a] - p[c]) ** 2 + 1e-9)
            if best is None or q > best[1]:
                best = (k, q)
        if best is None:
            break
        k = best[0]
        if best[1] is not None:
            out.append((ix[k - 1], ix[k], ix[(k + 1) % len(ix)]))
        ix.pop(k)
    if len(ix) == 3:
        out.append(tuple(ix))
    return out


def extrude(poly, z0, z1, look, top=None, ao=1.0, cap=True, bottom=False, smooth=False):
    """竖直挤出：poly 逆时针 (K,2)。U 沿周长。"""
    p = np.asarray(poly, float)
    if sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p))) < 0:
        p = p[::-1]
    K = len(p)
    A = np.array([[(*p[i], z0), (*p[(i + 1) % K], z0), (*p[(i + 1) % K], z1), (*p[i], z1)] for i in range(K)])
    if look.per is None:
        L = np.linalg.norm(np.roll(p, -1, 0) - p, axis=1)
        s = np.concatenate([[0], np.cumsum(L)]) / L.sum()
        st = np.array([[(s[i], 0), (s[i + 1], 0), (s[i + 1], 1), (s[i], 1)] for i in range(K)])
        g = quads(A, look, ao, st=st)
    else:
        g = quads(A, look, ao)
    if smooth:
        e = np.roll(p, -1, 0) - p
        nn = np.stack([e[:, 1], -e[:, 0], np.zeros(K)], 1)
        nn /= np.linalg.norm(nn, axis=1, keepdims=True)
        vn = nn + np.roll(nn, 1, 0)
        vn /= np.linalg.norm(vn, axis=1, keepdims=True)
        N = np.array([[vn[i], vn[(i + 1) % K], vn[(i + 1) % K], vn[i]] for i in range(K)])
        g.N = N[:, (0, 1, 2, 0, 2, 3)].reshape(-1, 3, 3)
    out = [g]
    a1 = ao if np.isscalar(ao) else ao[1]
    if cap:
        out.append(polycap([(*q, z1) for q in p], top or look, a1))
    if bottom:
        out.append(polycap([(*q, z0) for q in p], look, .7 * a1, up=False))
    return join(out)


def grid(P, look, ao=1.0, smooth=True, closeu=False, st=None, flipn=False, per=None):
    """P：(nu,nv,3) 网格。u 方向向右、v 方向向上时朝外。ao 可为 (nu,nv)。"""
    P = np.asarray(P, float)
    nu, nv = P.shape[:2]
    if st is None:
        s = np.linspace(0, 1, nu)[:, None] * np.ones(nv)
        t = np.ones(nu)[:, None] * np.linspace(0, 1, nv)
        st = np.stack([s, t], -1)
    if look.per is None and per is None:
        uv = look.map(st, np.ones((nu, 2)))
    else:                                               # U 按中线弧长
        mid = P[:, nv // 2]
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(mid, axis=0), axis=1))])
        uv = np.empty((nu, nv, 2))
        uv[..., 0] = (L / (per or look.per))[:, None]
        uv[..., 1] = look.r[1] + (look.r[3] - look.r[1]) * st[..., 1]
    if smooth:
        du = np.gradient(P, axis=0) if nu > 1 else np.zeros_like(P)
        if closeu:
            du[0] = du[-1] = P[1] - P[-2]
        dv = np.gradient(P, axis=1)
        N = np.cross(du, dv)
        ln = np.linalg.norm(N, axis=-1, keepdims=True)
        bad = ln[..., 0] < 1e-9
        N = N / np.maximum(ln, 1e-12)
        if bad.any():                                   # 极点：取相邻一圈的平均
            for j in np.unique(np.where(bad)[1]):
                k = j - 1 if j > 0 else j + 1
                m = N[:, k].mean(0)
                N[:, j] = m / max(np.linalg.norm(m), 1e-9)
    R = np.full((nu, nv), float(ao)) if np.isscalar(ao) else np.broadcast_to(np.asarray(ao, float), (nu, nv))
    i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1), indexing='ij')
    i, j = i.ravel(), j.ravel()
    I = np.stack([i, i + 1, i + 1, i, i + 1, i], 1)      # 01: (i,j)(i+1,j)(i+1,j+1) / (i,j)(i+1,j+1)(i,j+1)
    J = np.stack([j, j, j + 1, j, j + 1, j + 1], 1)
    PP = P[I, J].reshape(-1, 3, 3)
    fn = np.cross(PP[:, 1] - PP[:, 0], PP[:, 2] - PP[:, 0])
    ar = np.linalg.norm(fn, axis=1)
    keep = ar > 1e-7
    if smooth:
        NN = N[I, J].reshape(-1, 3, 3)
    else:
        NN = np.repeat((fn / np.maximum(ar, 1e-12)[:, None])[:, None], 3, 1)
    C = np.zeros((len(PP), 3, 4))
    C[..., 0] = R[I, J].reshape(-1, 3)
    C[..., 3] = 1
    g = G(PP, uv[I, J].reshape(-1, 3, 2), NN, C, np.full(len(PP), MID[look.mat])).sel(keep)
    return g.flip() if flipn else g


def lathe(profile, n, look, ao=1.0, cx=0, cy=0, sharp=(), a0=0.0, a1=360.0, st_v=None):
    """绕 Z 旋转。profile 从下到上 [(r,z)...]；sharp 里的下标处断开法线。"""
    prof = np.asarray(profile, float)
    ang = np.radians(np.linspace(a0, a1, n + 1))
    cuts = [0] + sorted(sharp) + [len(prof) - 1]
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))])
    L = L / max(L[-1], 1e-9) if st_v is None else np.asarray(st_v, float)
    aa = np.full(len(prof), float(ao)) if np.isscalar(ao) else np.interp(np.linspace(0, 1, len(prof)), np.linspace(0, 1, len(ao)), ao)
    out = []
    for a, b in zip(cuts[:-1], cuts[1:]):
        if b <= a:
            continue
        q = prof[a:b + 1]
        P = np.stack([cx + np.cos(ang)[:, None] * q[:, 0], cy + np.sin(ang)[:, None] * q[:, 0], np.broadcast_to(q[:, 1], (n + 1, len(q)))], -1)
        st = np.stack([np.broadcast_to(np.linspace(0, 1, n + 1)[:, None], (n + 1, len(q))), np.broadcast_to(L[a:b + 1], (n + 1, len(q)))], -1)
        out.append(grid(P, look, np.broadcast_to(aa[a:b + 1], (n + 1, len(q))), closeu=abs(a1 - a0 - 360) < 1e-6, st=st))
    return join(out)


def disc(cx, cy, z, r, n, look, up=True, ao=1.0):
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    return polycap(np.stack([cx + r * np.cos(a), cy + r * np.sin(a), np.full(n, z)], 1), look, ao, up=up)


def tube(path, r, n, look, ao=1.0, cap=False, up=(0, 0, 1), a0=0.0, flat=False):
    """沿折线的 n 边管。r 可为标量或逐点。"""
    p = np.asarray(path, float)
    m = len(p)
    rr = np.full(m, float(r)) if np.isscalar(r) else np.asarray(r, float)
    t = np.gradient(p, axis=0)
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    up = np.asarray(up, float)
    d = np.abs(t @ up)
    if (d <= .98).all():
        ref = up
    elif (d > .98).all():
        ref = np.array((1., 0, 0))
    else:                                                    # 弯的竖管：整条用同一个参考方向，截面不拧
        ref = min((np.array(v, float) for v in ((1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 0), (1, -1, 0))), key=lambda v: np.abs(t @ v).max() / np.linalg.norm(v))
    s = np.cross(t, ref)
    s /= np.linalg.norm(s, axis=1, keepdims=True)
    q = np.cross(s, t)
    ang = np.linspace(0, 2 * math.pi, n + 1) + math.radians(a0)
    P = p[None] + rr[None, :, None] * (np.cos(ang)[:, None, None] * s[None] + np.sin(ang)[:, None, None] * q[None])
    # u = 角度，v = 沿路径
    g = grid(P, look, ao, smooth=not flat, closeu=True, flipn=True)
    out = [g]
    if cap:
        for e, sgn in ((0, -1), (-1, 1)):
            ring = P[:-1, e]
            c = ring.mean(0)
            k = len(ring)
            for i in range(k):
                a, b = ring[i], ring[(i + 1) % k]
                out.append(tri(c, a, b, look, ao) if sgn * np.dot(np.cross(a - c, b - c), t[e]) > 0 else tri(c, b, a, look, ao))
    return join(out)


def bar(a, b, r, n, look, ao=1.0, cap=False):
    return tube([a, b], r, n, look, ao, cap=cap)


def beam(a, b, w, h, look, ao=1.0, ends=False, up=(0, 0, 1)):
    """两点之间的矩形梁（宽 w、高 h，沿 up 方向为高）。8 面，带端面 12 面。"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    t = b - a
    L = np.linalg.norm(t)
    t = t / L
    u = np.asarray(up, float)
    if abs(t @ u) > .99:
        u = np.array((0., 1, 0))
    s = np.cross(t, u)
    s /= np.linalg.norm(s)
    q = np.cross(s, t)
    c = [a + s * x * w / 2 + q * y * h / 2 for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    d = [p + t * L for p in c]
    A = [(c[i], c[(i + 1) % 4], d[(i + 1) % 4], d[i]) for i in range(4)]
    # 朝外检查
    f = []
    for q4 in A:
        n = np.cross(np.subtract(q4[2], q4[0]), np.subtract(q4[3], q4[1]))
        m = np.mean(q4, 0) - (a + b) / 2
        f.append(q4 if n @ (m - t * (m @ t)) > 0 else (q4[1], q4[0], q4[3], q4[2]))
    g = [quads(f, look, ao)]
    if ends:
        e1 = (c[0], c[3], c[2], c[1])
        n = np.cross(np.subtract(e1[2], e1[0]), np.subtract(e1[3], e1[1]))
        if n @ t > 0:
            e1 = e1[::-1]
        e2 = tuple(p + t * L for p in e1[::-1])
        g.append(quads([e1, e2], look, ao))
    return join(g)


def ribbon(path, w, look, ao=1.0, up=(0, 0, 1), off=0.0):
    """沿折线的平带（法线朝 up），宽 w。"""
    p = np.asarray(path, float)
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    s = np.cross(t, np.asarray(up, float))
    s /= np.linalg.norm(s, axis=1, keepdims=True)
    ww = np.full(len(p), float(w)) if np.isscalar(w) else np.asarray(w, float)
    P = np.stack([p + s * ww[:, None] / 2, p - s * ww[:, None] / 2], 1)
    return grid(P, look, ao)


def sweep(section, path, look, ao=None, closed=False, smooth=False):
    """把竖直截面 [(侧向, 高度)...] 沿水平折线扫过去；侧向为正 = 行进方向的右边。"""
    s = np.asarray(section, float)
    p = np.asarray(path, float)
    t = np.gradient(p[:, :2], axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    r = np.stack([t[:, 1], -t[:, 0]], 1)
    P = np.empty((len(p), len(s), 3))
    P[..., :2] = p[:, None, :2] + r[:, None] * s[None, :, :1]
    P[..., 2] = p[:, None, 2] + s[None, :, 1]
    return P


def weld_normals(g, angle=60):
    """按角度阈值把硬法线变平滑。"""
    P = np.round(g.P.reshape(-1, 3), 4)
    _, inv = np.unique(P, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    fn = np.cross(g.P[:, 1] - g.P[:, 0], g.P[:, 2] - g.P[:, 0])
    un = fn / np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
    F = np.repeat(np.arange(len(g)), 3)
    order = np.argsort(inv, kind='stable')
    N = np.empty((len(P), 3))
    cs = math.cos(math.radians(angle))
    b = np.concatenate([[0], np.where(np.diff(inv[order]))[0] + 1, [len(P)]])
    for i in range(len(b) - 1):
        c = order[b[i]:b[i + 1]]
        f = F[c]
        d = un[f] @ un[f].T
        w = (d > cs).astype(float)
        m = w @ fn[f]
        N[c] = m / np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-12)
    g.N = N.reshape(-1, 3, 3)
    return g


# ---------------------------------------------------------------- 噪声
class Noise:
    """可复现的二维梯度噪声。"""

    def __init__(s, seed):
        r = np.random.default_rng(seed)
        s.p = np.concatenate([r.permutation(256)] * 3)
        a = r.random(256) * 2 * math.pi
        s.g = np.stack([np.cos(a), np.sin(a)], 1)

    def __call__(s, x, y):
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
        xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
        xf, yf = x - xi, y - yi
        xi, yi = xi & 255, yi & 255
        u, v = xf ** 3 * (xf * (xf * 6 - 15) + 10), yf ** 3 * (yf * (yf * 6 - 15) + 10)

        def g(ix, iy, dx, dy):
            h = s.g[s.p[s.p[ix & 255] + (iy & 255)]]
            return h[..., 0] * dx + h[..., 1] * dy
        a = g(xi, yi, xf, yf) * (1 - u) + g(xi + 1, yi, xf - 1, yf) * u
        b = g(xi, yi + 1, xf, yf - 1) * (1 - u) + g(xi + 1, yi + 1, xf - 1, yf - 1) * u
        return (a * (1 - v) + b * v) * 1.4

    def fbm(s, x, y, o=4, gain=.5, lac=2.03):
        t, a = 0, 1
        for k in range(o):
            t = t + a * s(x, y)
            x, y, a = np.asarray(x) * lac + 7.3, np.asarray(y) * lac - 3.1, a * gain
        return t

    def ridged(s, x, y, o=4, gain=.5, lac=2.1):
        t, a, n = 0, 1, 0
        for k in range(o):
            t = t + a * (1 - np.abs(s(x, y)) * 1.6)
            n += a
            x, y, a = np.asarray(x) * lac + 5.7, np.asarray(y) * lac + 1.9, a * gain
        return t / n


def smooth01(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- 剔除：整城范围内任何一点都看不到正面的三角形
def hull_cull(g, x=(-262, 262), y=(-262, 262), z=(0, 90)):
    n = np.cross(g.P[:, 1] - g.P[:, 0], g.P[:, 2] - g.P[:, 0])
    c = np.array([(a, b, d) for a in x for b in y for d in z], float)
    d = (n @ c.T) - np.einsum('ij,ij->i', n, g.P[:, 0])[:, None]
    return g.sel((d > 1e-9).any(1))


def clean(g, eps=1e-6):
    """去掉退化三角形。"""
    a = np.linalg.norm(np.cross(g.P[:, 1] - g.P[:, 0], g.P[:, 2] - g.P[:, 0]), axis=1)
    return g.sel(a > eps)
