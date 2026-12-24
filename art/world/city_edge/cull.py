"""可见性剔除：城里任何机位都看不到的三角形不交。需要一个 C 编译器（cc 或 gcc）。"""
import ctypes, math, os, subprocess, tempfile
import numpy as np
from PIL import Image
import lib

HERE = os.path.dirname(os.path.abspath(__file__))
X, Y, Z = (-233.0, 248.0), (-233.6, 233.0), (-3.0, 40.0)      # 玩家和镜头会到的范围（Blender 轴）
_dll = None


def dll():
    global _dll
    if _dll is None:
        d = tempfile.mkdtemp(prefix='city_edge_')
        so = os.path.join(d, 'cull.so')
        subprocess.run([os.environ.get('CC', 'cc'), '-O2', '-fopenmp', '-shared', '-fPIC', os.path.join(HERE, 'cull.c'), '-o', so, '-lm'], check=True)
        _dll = ctypes.CDLL(so)
    return _dll


def camera(eye, yaw, pitch):
    a, b = math.radians(yaw), math.radians(pitch)
    f = np.array((math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), math.sin(b)))
    r = np.array((math.cos(a), -math.sin(a), 0.0))
    u = np.cross(r, f)
    R = np.stack([r, u, f])
    return np.concatenate([R, -(R @ np.asarray(eye, float))[:, None]], 1)


def ring(step):
    """玩家范围的边界折线（东边在 |y|<=73 处外凸到 248），每个点带朝外的罗盘角。"""
    P = [(-233, -233.6), (233, -233.6), (233, -73), (248, -73), (248, 73), (233, 73), (233, 233), (-233, 233)]
    out = []
    for i in range(len(P)):
        a, b = np.array(P[i], float), np.array(P[(i + 1) % len(P)], float)
        L = np.linalg.norm(b - a)
        n = max(1, int(round(L / step)))
        yaw = math.degrees(math.atan2((b - a)[1], -(b - a)[0])) % 360    # 行进方向右侧朝外（逆时针走）
        for k in range(n):
            out.append((*(a + (b - a) * (k + .5) / n), yaw))
    return out


def viewpoints(step=16.0, heights=(1.6, 3.4, 7.0, 13.0, 22.0, 36.0)):
    V = []
    for i, (x, y, yaw) in enumerate(ring(step)):
        for j, z in enumerate(heights):
            for d in (-62, 0, 62):
                V.append((x, y, z, yaw + d, 0))
            V.append((x, y, z, yaw, -58 if j else 52))
    for x, y in ((-233, 0), (-233, 160), (-233, -160), (-233, 80), (-233, -80), (0, 233), (160, 233), (-160, 233), (233, 80), (233, -80), (233, 160), (233, -160), (-80, -233.4), (80, -233.4), (0, -233.4), (-160, -233.4)):
        yaw = 270 if x == -233 else 90 if x == 233 else 0 if y > 0 else 180
        for back in (1.5, 6, 16, 40):                            # 口子里往外看
            q = (x + (back if x == -233 else -back if x == 233 else 0), y + (-back if y == 233 else back if y < -233 else 0))
            for z in (1.2, 2.4, 4.2):
                for d in (-40, 0, 40):
                    V.append((*q, z, yaw + d, 6))
    for x in (-215, -120, 0, 120, 200):                          # 城中高处
        for y in (-150, 0, 150, 210):
            for z in (5.6, 17.0, 30.0):
                for yaw in range(0, 360, 80):
                    V.append((x, y, z, yaw, 0))
    return V


def wander(r, n):
    """随机机位：边界往里退 0–60 米，高 1.4–30 米，大致朝外看。用来补漏和核对。"""
    R = ring(7.3)
    V = []
    for i in r.integers(0, len(R), n):
        x, y, yaw = R[i]
        b, a = r.uniform(0, 60), math.radians(yaw)
        V.append((min(max(x - math.sin(a) * b, X[0]), X[1]), min(max(y - math.cos(a) * b, Y[0]), Y[1]), float(r.choice((1.4, 2.6, 5, 9, 16, 30))), yaw + r.uniform(-60, 60), r.uniform(-14, 16)))
    return V


def parts(g, tol=1e-3):
    """焊接后的连通件编号（每个三角形一个）和件数。"""
    q = np.round(g.P.reshape(-1, 3) / tol).astype(np.int64)
    _, ix = np.unique(q, axis=0, return_inverse=True)
    ix = np.ascontiguousarray(ix.reshape(-1).astype(np.int32))
    out = np.zeros(len(g), np.int32)
    n = dll().parts(len(g), int(ix.max()) + 1, _p(ix), _p(out))
    return out, n


def _args(g, V, masks, size, fov):
    """两个 C 函数共用的前半截参数。返回 (参数表, 需要留住引用的数组)。"""
    keys = sorted(masks)
    mk = np.full(len(lib.MATS), -1, np.int32)
    for i, k in enumerate(keys):
        mk[k] = i
    A = [np.ascontiguousarray(masks[k]) for k in keys]
    ptr = (ctypes.c_void_p * len(A))(*[a.ctypes.data for a in A])
    w = np.array([a.shape[1] for a in A], np.int32)
    h = np.array([a.shape[0] for a in A], np.int32)
    C = np.ascontiguousarray(np.stack([camera(v[:3], v[3], v[4]) for v in V]).reshape(-1, 12).astype(np.float32))
    E = np.ascontiguousarray(np.array([v[:3] for v in V], np.float32))
    P, UV, M = (np.ascontiguousarray(a) for a in (g.P.astype(np.float32), g.UV.astype(np.float32), mk[g.M]))
    f = ctypes.c_float(size / 2 / math.tan(math.radians(fov / 2)))
    return [len(g), _p(P), _p(UV), _p(M), _p(w), _p(h), ptr, len(V), _p(C), _p(E), f, size, size, ctypes.c_float(.12)], (A, w, h, C, E, P, UV, M)


def _p(a):
    return a.ctypes.data_as(ctypes.c_void_p)


def pixels(g, V, masks, grp, n, size=1024):
    """每个三角形、每个连通件在单个机位里最多露出多少像素（画幅 size，视角 92 度）。masks：材质序号 -> 灰度镂空图。"""
    a, hold = _args(g, V, masks, size, 92)
    tb, gb = np.zeros(len(g), np.int32), np.zeros(n, np.int32)
    grp = np.ascontiguousarray(grp)
    dll().see(*a, n, _p(grp), _p(tb), _p(gb))
    return tb, gb


def probe(g, V, masks, size=768, fov=92, e0=.0012, e1=2.4e-7):
    """质检。返回 (反面朝人的像素, 看得最清的机位, 贴得太近会闪的像素, 机位, 后一层的编号, 露出的像素总数, 每台相机地平线以下漏空的像素)。"""
    a, hold = _args(g, V, masks, size, fov)
    bk, bc, fz, fc, pz, vs = (np.zeros(len(g), np.int32) for _ in range(6))
    hole = np.zeros(len(V), np.int32)
    dll().probe(*a, ctypes.c_float(e0), ctypes.c_float(e1), _p(bk), _p(bc), _p(fz), _p(fc), _p(pz), _p(vs), _p(hole))
    return bk, bc, fz, fc, pz, vs, hole


def masks_for(texdir):
    out = {}
    for n, m in lib.MATS.items():
        if m['kind'] == 'cutout':
            out[lib.MID[n]] = np.asarray(Image.open(os.path.join(texdir, m['tex'])).convert('RGBA'))[..., 3].copy()
    return out
