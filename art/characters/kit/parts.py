"""部件的统一格式。每个部件模块给一个 build(...) -> [Part]，组装、蒙皮、导出都认这个格式。"""
from dataclasses import dataclass, field

import numpy as np

import mesh


@dataclass
class Part:
    name: str
    v: np.ndarray                     # (n,3) 世界坐标，米，T 姿
    f: list                           # 面（四边形优先），法线朝外
    mat: str                          # 材质键，对应 mats() 里的键
    uv: np.ndarray = None             # (n,2)，和顶点一一对应；接缝处请拆顶点
    ink: float = 0.0011               # 描边粗细（米），0 不描
    ink_color: str = "#2A2230"
    bones: dict = None                # 直接指定权重 {骨名(不带前缀): (n,) 数组}；不给就从素体搬
    only: tuple = None                # 搬权重时只允许这些骨（按名字结尾匹配）
    rounds: int = 6                   # 权重抹匀几轮
    springs: list = field(default_factory=list)   # 飘动链：[{"name","parent","points":[(x,y,z)...],"w":{序号:(n,)}}]
    normals: np.ndarray = None        # (n,3) 自定义法线；不给就按形体算，UV 接缝两侧自动接上
    thin: np.ndarray = None           # (n,) 描边粗细的倍数，发梢、褶子边上收细用
    gloss: np.ndarray = None          # (n,) 高光强弱的倍数


def normals(v, f, weld=2e-5, keep=.25):
    """顶点法线。位置重合、朝向相近的顶点共用一个：拆开的 UV 接缝上明暗才不会断。"""
    from scipy.spatial import cKDTree
    v = np.asarray(v, float)
    acc, by = np.zeros_like(v), {}
    for q in f:
        by.setdefault(len(q), []).append(q)
    for Q in by.values():
        Q = np.array(Q)
        P = v[Q]
        a, b = np.roll(P, -1, 1) - P, np.roll(P, 1, 1) - P
        c = np.cross(a, b)
        n = c.sum(1)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-18)
        w = np.arctan2(np.linalg.norm(c, axis=2), (a * b).sum(2))
        np.add.at(acc, Q, n[:, None] * w[..., None])
    unit = lambda x: x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-12)
    n0, out = unit(acc), acc.copy()
    ij = cKDTree(v).query_pairs(weld, output_type="ndarray")
    if len(ij):
        ij = ij[(n0[ij[:, 0]] * n0[ij[:, 1]]).sum(1) > keep]
        np.add.at(out, ij[:, 0], acc[ij[:, 1]])
        np.add.at(out, ij[:, 1], acc[ij[:, 0]])
    return unit(out)


def to_object(p, mats):
    import look
    ob = mesh.make(p.name, p.v, p.f, mats[p.mat], uv=p.uv)
    ob.data.normals_split_custom_set_from_vertices(p.normals if p.normals is not None else normals(p.v, p.f))
    if p.ink:
        look.outline(ob, p.ink, p.ink_color)
    return ob


def merge(parts, name, mat=None):
    """同材质的几件并成一件。"""
    v, f = mesh.join([(p.v, p.f) for p in parts])
    uv = None if parts[0].uv is None else np.concatenate([p.uv for p in parts])
    q = parts[0]
    nm = None
    if any(p.normals is not None for p in parts):
        nm = np.concatenate([p.normals if p.normals is not None else normals(p.v, p.f) for p in parts])
    return Part(name, v, f, mat or q.mat, uv, q.ink, q.ink_color, None, q.only, q.rounds, normals=nm)


def tris(parts):
    return sum(len(q) - 2 for p in parts for q in p.f)


@dataclass
class Mat:
    """一种材质：平涂两色乘贴图。游戏里的 Toon 材质也从这里读。"""
    base: str = "#FFFFFF"
    shade: str = "#C9C2DA"            # 背光面颜色（乘在贴图上），偏冷偏紫，别用灰黑
    image: str = None                 # 贴图文件路径
    alpha: bool = False
    edge: float = 0.5                 # 明暗交界的位置，0.5 是 N·L=0
    soft: float = 0.015
    kind: str = "cloth"               # cloth / skin / hair / leather / metal / flat


def materials(specs):
    import bpy
    import look
    out = {}
    for k, m in specs.items():
        img = bpy.data.images.load(m.image, check_existing=False) if m.image else None
        out[k] = look.toon(k, m.base, m.base if m.kind == "flat" else m.shade, img, edge=m.edge, soft=m.soft, alpha=m.alpha)
        if m.alpha:
            out[k].surface_render_method = "BLENDED"
    return out
