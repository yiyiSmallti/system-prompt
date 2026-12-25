"""把现成的零件装成一整个学生：looks/<id>.py 里只写穿哪几件，尺寸、配色按 id 从各模块的 WEAR 里取。

    dress.person("crowd_girl_a", "cuts_girl hands shirt cardigan skirt footwear", arms=19, tuck=…, ride=…, tags=…, variants=…, skirt=dict(st=…))

模块后面写 =参数 的那一项整个替掉默认的。headwear（发夹、符纸）按真的发面对位，gear（书包、相机、耳机）贴着穿好的衣服量，都放在最后做。
"""
import colorsys
import hashlib
import importlib
import os
from dataclasses import replace

import numpy as np

import cast
import closet
import eyes as EY
import face as FC
import faces
import parts as PT
import person as PS
import stage
from person import Look

# 腰线：母版坐标里 (原来多高, 挪到多高)，厘米。衣服照女生母版做的，裤腰高、裆低；男生按三视图把裤腰放低 7 厘米、裆提高 3 厘米，衬衫、领带、外衣下摆跟着走
LOW = ((60, 60), (78, 81), (104, 97), (122, 121), (130, 130))
TEX = 1024                                          # 同屏会有很多个学生，脸皮也只用 1024
# 每件留几成面（按名字开头认，先写的先算）。零件是照主角的疏密做的，直接拼起来一个人六万面
KEEP = (("face_skin", .46), ("ear_", .50), ("face_sclera", .55), ("face_iris", .55), ("face_mouth", .55), ("face_", 1), ("hair", 1), ("nail", .42), ("hand", .46), ("neck", .45),
        ("cardigan", .37), ("jacket", .37), ("cape", .42), ("blanket", .42), ("knit", .62), ("shirt", .36), ("blouse_bow", .5), ("blouse_collar", .7), ("blouse_badge", .5), ("blouse", .5), ("tops", .45), ("collar", .7), ("bow", .5),
        ("badge", .5), ("tie", .9), ("skirt_shorts", .6), ("skirt", .60), ("trousers_sock", .4), ("trousers", .62), ("footwear", .50), ("leg", .42), ("", .5))


# ---- 脸 -----------------------------------------------------------------------------------------------
def _mul(c, *k):
    return "#%02X%02X%02X" % tuple(int(round(255 * min(max(v * q, 0), 1))) for v, q in zip(EY.rgb(c), k if len(k) == 3 else k * 3))


def _hsl(c, light, sat=1.0):
    h, l, s = colorsys.rgb_to_hls(*EY.rgb(c))
    return "#%02X%02X%02X" % tuple(int(round(255 * v)) for v in colorsys.hls_to_rgb(h, light, min(s * sat, 1)))


def painted(st, iris, brow, lash=None, grow=1.7):
    """眼睛换成手绘的睫毛、眉毛、虹膜（eyes.Paint）；眼形、嘴、脸型还是 faces.py 那张脸。iris 是虹膜主色，brow 是眉毛（发色），lash 是睫毛最深处。"""
    lash = lash or _mul(brow, .34)
    h, l, s = colorsys.rgb_to_hls(*EY.rgb(iris))
    t = lambda k, q=1.0: _hsl(iris, float(np.clip(k, 0, 1)), q)
    tones = ((-1, t(l + (1 - l) * .58, 1.2)), (-.74, t(l + (1 - l) * .66, 1.2)), (-.50, t(l + (1 - l) * .40, 1.2)), (-.30, t(l + (1 - l) * .16, 1.1)), (-.12, t(l * .92)), (.02, t(l * .72)),
             (.16, t(l * .60, .9)), (.46, t(l * .46, .9)), (1, t(l * .30, .8)))
    p = EY.Paint(lash=((0, _mul(st.skin_shade, .82, .62, .60)), (.10, _mul(lash, 1.6)), (.26, _mul(lash, 1.15)), (.55, lash), (.80, _mul(lash, .7)), (.92, lash), (1, _mul(lash, 1.9))), glint=_mul(lash, 2.3),
                 lash_grow=grow, shut_grow=grow, spike=.55, brow=(_mul(brow, .72), brow, _mul(brow, 1.12), _mul(brow, 1.35)), brow_grow=1.25, lower=(_mul(st.line, .95), _mul(st.line, 1.1), _mul(st.line, 1.25), _mul(st.line, 1.45)),
                 lip=(st.line, st.lip), tones=tones, iris_rim=t(l * .30, .8), pupil=t(l * .16, .7))
    return replace(st, paint=p, spikes=())


class _Ear(tuple):
    """faces.py 的 ear 是 (大小, 往下挪)，ear.py 要的是一份能 ** 展开的字典：两边都认。"""
    def keys(self):
        return ()


# ---- 减面 ---------------------------------------------------------------------------------------------
def _corners(P, T, v, f, n):
    """减面后的每个面角落在原来哪个三角形上：(原顶点 (m,3)，权重 (m,3))。往面心里缩一点再找，接缝两侧各认各的；背靠背的两层布按朝向分开。"""
    from scipy.spatial import cKDTree
    tri = np.array([[q[0], q[i], q[i + 1]] for q in f for i in range(1, len(q) - 1)])
    A, B, C = (v[tri[:, i]] for i in range(3))
    m = np.cross(B - A, C - A)
    area = np.linalg.norm(m, axis=1)
    ok = area > 1e-12
    tri, A, B, C, m = tri[ok], A[ok], B[ok], C[ok], m[ok] / area[ok, None]
    mid = P[T].mean(1)
    fn = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    fn = np.repeat(fn / np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-15), 3, 0)
    X = P[T].reshape(-1, 3)
    q = X + (np.repeat(mid, 3, 0) - X) * .12
    k = min(24, len(tri))
    near = cKDTree(np.concatenate([(A + B + C) / 3, m * .006], 1)).query(np.concatenate([q, fn * .006], 1), k=k)[1].reshape(len(q), k)
    a, e0, e1 = A[near], (B - A)[near], (C - A)[near]

    def bary(x):
        w = x[:, None] - a
        d00, d01, d11, d20, d21 = (e0 * e0).sum(-1), (e0 * e1).sum(-1), (e1 * e1).sum(-1), (w * e0).sum(-1), (w * e1).sum(-1)
        D = np.maximum(d00 * d11 - d01 ** 2, 1e-20)
        s, t = (d11 * d20 - d01 * d21) / D, (d00 * d21 - d01 * d20) / D
        return np.stack([1 - s - t, s, t], -1)
    w = bary(q)
    c = np.clip(w, 0, None)
    c /= c.sum(-1, keepdims=True)
    foot = a * c[..., :1] + (a + e0) * c[..., 1:2] + (a + e1) * c[..., 2:]
    far = np.linalg.norm(foot - q[:, None], axis=-1) + .02 * np.clip(.4 - (m[near] * fn[:, None]).sum(-1), 0, None)
    b = far.argmin(1)
    r = np.arange(len(q))
    w = np.clip(bary(X)[r, b], -.6, 1.6)
    return tri[near[r, b]], w / w.sum(1, keepdims=True)


def slim(p, keep):
    """一件零件留 keep 成的面。接缝先缝上再减，减完从原来的面上把贴图坐标、法线、权重抄回来，接缝重新拆开：明暗和贴图都和减面前一样。
    返回 (新部件, 原顶点, 权重)，后两个给表情位移用。"""
    import bpy
    import mesh
    if keep >= 1 or len(p.f) < 24:
        return p, None, None
    n = p.normals if p.normals is not None else PT.normals(p.v, p.f)
    key = hashlib.md5(b"4" + repr((p.name, keep)).encode() + np.asarray(p.v, float).tobytes() + np.concatenate([np.asarray(q) for q in p.f]).astype("i4").tobytes()
                      + (np.asarray(p.uv, float).tobytes() if p.uv is not None else b"")).hexdigest()[:16]
    path = f"{closet.CACHE}/slim_{key}.npz"
    if not os.path.exists(path):
        k = PS.twins(p.v)
        k = np.arange(len(p.v)) if k is None else k
        P = PS.even(np.asarray(p.v, float), k)
        P = P[np.unique(k, return_index=True)[1]]
        F = [[a for i, a in enumerate(q) if a != q[i - 1]] for q in ([int(k[i]) for i in q] for q in p.f)]
        F = [q for q in F if len(set(q)) == len(q) > 2]
        even = mirrored(P)
        ob = mesh.make("slim", P * 100, F)
        d = ob.modifiers.new("d", "DECIMATE")
        d.ratio, d.use_collapse_triangulate = keep, True
        d.use_symmetry, d.symmetry_axis = even, "X"
        if p.name.startswith("footwear"):                                         # 鞋是几块拼的，拼缝那一圈不减，不然露缝
            rim = {i for e, c in _edges(F).items() if c == 1 for i in e}
            g = ob.vertex_groups.new(name="keep")
            g.add([i for i in range(len(P)) if i not in rim], 1.0, "REPLACE")
            d.vertex_group = "keep"
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        P = np.array([q.co for q in me.vertices]) / 100
        T = np.array([q.vertices for q in me.polygons])
        bpy.data.objects.remove(ob), bpy.data.meshes.remove(me)
        src, w = _corners(P, T, np.asarray(p.v, float), p.f, n)
        uv = np.clip((p.uv[src] * w[..., None]).sum(1), p.uv.min(0), p.uv.max(0)) if p.uv is not None else np.zeros((len(src), 2))
        nn = (n[src] * w[..., None]).sum(1)
        nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9)
        # 同一个点上贴图坐标、法线差不多的角并成一个顶点
        size = np.ptp(p.uv, 0).max() if p.uv is not None else 1
        feat = np.concatenate([uv / max(size * .012, 1e-6), nn * 2.2], 1)
        order, ids, first = np.argsort(T.ravel(), kind="stable"), np.empty(T.size, int), []
        seen = {}
        for c in order:
            a = int(T.ravel()[c])
            for j in seen.setdefault(a, []):
                if np.abs(feat[first[j]] - feat[c]).max() < 1:
                    ids[c] = j
                    break
            else:
                ids[c] = len(first)
                seen[a].append(len(first)), first.append(c)
        first = np.array(first)
        np.savez(path, v=P[T.ravel()[first]], f=ids.reshape(-1, 3), src=src[first], w=w[first])
    z = np.load(path)
    src, w = z["src"], z["w"]
    get = lambda a: None if a is None else (np.asarray(a, float)[src] * (w if np.ndim(a) == 1 else w[..., None])).sum(1)
    pos = lambda a: None if a is None else np.clip(get(a), np.min(a, 0), np.max(a, 0))
    nn = get(n)
    q = replace(p, v=z["v"], f=z["f"].tolist(), uv=pos(p.uv), normals=nn / np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9), bones=p.bones and {a: pos(b) for a, b in p.bones.items()},
                springs=[dict(c, w={i: pos(b) for i, b in c["w"].items()}) for c in p.springs], **{a: pos(getattr(p, a)) for a in ("thin", "gloss", "dim", "inner", "drawn")})
    return q, src, w


def _edges(F):
    out = {}
    for q in F:
        for i in range(len(q)):
            e = (min(q[i - 1], q[i]), max(q[i - 1], q[i]))
            out[e] = out.get(e, 0) + 1
    return out


def mirrored(P):
    """左右对称的零件减完也要对称。"""
    from scipy.spatial import cKDTree
    return bool((cKDTree(P).query(P * [-1, 1, 1])[0] < 2e-4).mean() > .995)


def keep_of(name, give=None):
    return next(k for a, k in (*(give or {}).items(), *KEEP) if name.startswith(a))


def _attach():
    """组装时脸是 person.py 自己加的：给它套一层，学生的脸（ear 是 _Ear 的）连表情位移一起减面。别人的脸原样。"""
    if getattr(PS, "_with_dress", False):
        return
    make = PS.face_with_shapes

    def face_with_shapes(st):
        base, shapes = make(st)
        if not isinstance(st.ear, _Ear):
            return base, shapes
        got = [slim(p, keep_of(p.name)) for p in base]
        out = {}
        for k, ds in shapes.items():
            out[k] = []
            for d, (q, src, w) in zip(ds, got):
                e = d if src is None else (d[src] * w[..., None]).sum(1)
                g = PS.twins(q.v, 1e-7) if src is not None else None
                out[k].append(e if g is None else PS.even(e, g))
        return [q for q, _, _ in got], out
    dye = stage.face_mats
    stage.face_mats = lambda tex, st=None: shade_of(st) if isinstance(getattr(st, "ear", None), _Ear) else dye(tex, st)
    thin = PS.lods

    def lods(res, *a, **k):
        """导出前坐标取整到 0.03 毫米：FBX 里存的是双精度，零头去掉才压得动。"""
        out = thin(res, *a, **k)
        if isinstance(getattr(res["look"].style, "ear", None), _Ear):
            for o in res["obs"].values():
                for d in [o.data.vertices] + ([b.data for b in o.data.shape_keys.key_blocks] if o.data.shape_keys else []):
                    x = np.empty(len(d) * 3, "f4")
                    d.foreach_get("co", x)
                    d.foreach_set("co", np.round(x * 32768) / 32768)
                o.data.update()
        return out
    PS.face_with_shapes, PS.lods, PS._with_dress = face_with_shapes, lods, True


STAY = ("hair", "headwear", "hand", "nail", "neck", "leg", "footwear", "gear", "glasses", "jewel", "blanket", "cape")      # 腰线挪动时不跟着走的


# ---- 改尺寸 -------------------------------------------------------------------------------------------
def shifted(p, line):
    """衣服的一件照 line 上下挪，法线、飘动链一起变。胳膊在 T 姿里比 1.3 米还高，碰不着。"""
    from scipy.interpolate import PchipInterpolator
    a, b = np.array(line, float).T / 100
    a, b = np.concatenate([[a[0] - 1], a, [a[-1] + 1]]), np.concatenate([[b[0] - 1], b, [b[-1] + 1]])
    f = PchipInterpolator(a, b)
    v = np.array(p.v, float)
    n = np.array(p.normals if p.normals is not None else PT.normals(p.v, p.f), float)
    n[:, 2] /= np.maximum(f.derivative()(v[:, 2]), .2)
    v[:, 2] = f(v[:, 2])
    return replace(p, v=v, normals=n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9), springs=[dict(c, points=[(x, y, float(f(z))) for x, y, z in c["points"]]) for c in p.springs])


def straight(p, top=12.9, low=15.3):
    """裤腰挪低以后落在胯上，皮带勒进去、胯鼓出来：两边改成从胯到腰一条直线。"""
    v = np.array(p.v, float)
    z = v[:, 2] * 100
    at = np.arange(76, 101, 1.0)
    w = np.array([np.abs(v[np.abs(z - a) < 1.6, 0]).max(initial=0) * 100 for a in at])
    w = np.convolve(np.pad(w, 2, "edge"), np.ones(5) / 5, "valid")
    k = np.clip(np.interp(at, [80, 98], [low, top]) / np.maximum(w, 1), .84, 1.16)
    v[:, 0] *= np.interp(z, np.concatenate([[72], at[3:]]), np.concatenate([[1], k[3:]]))
    return replace(p, v=v, normals=None)


def armless(p, x):
    """剪掉离中线 x 厘米以外的袖子：整只藏在外衣袖子里的，留着只会顶出来。"""
    f = [q for q in p.f if np.abs(np.mean([p.v[i][0] for i in q])) < x / 100]
    ids = np.unique(np.concatenate([np.asarray(q) for q in f]))
    at = np.full(len(p.v), -1)
    at[ids] = np.arange(len(ids))
    get = lambda a: None if a is None else np.asarray(a)[ids]
    return replace(p, v=get(p.v), f=[[int(at[i]) for i in q] for q in f], uv=get(p.uv), normals=get(p.normals), bones=p.bones and {k: get(w) for k, w in p.bones.items()},
                   springs=[dict(c, w={i: get(w) for i, w in c["w"].items()}) for c in p.springs], **{k: get(getattr(p, k)) for k in ("thin", "gloss", "dim", "inner", "drawn")})


# ---- 一整个人 ------------------------------------------------------------------------------------------
def _shrunk(path, out):
    """贴图缩到 1024 以内，存成 256 色的 PNG：体积只剩三四成，平涂的画看不出差别。"""
    from PIL import Image
    im = Image.open(path)
    im = im.convert("RGBA" if im.mode in ("RGBA", "LA", "P") else "RGB")
    if max(im.size) > TEX:
        im = im.resize([max(int(q * TEX / max(im.size)), 1) for q in im.size], Image.LANCZOS)
    if im.width * im.height > 128 * 128:
        im = _few(im)
    im.save(out, optimize=True)
    return out


def _few(im, n=256):
    """挑 n 种颜色代替整张图：八叉树先取一版，再聚几轮类。半透明的按透明度折算，看不见的地方不占名额。"""
    from PIL import Image
    from scipy.cluster.vq import kmeans2
    from scipy.spatial import cKDTree
    m, d = im.mode, len(im.mode)
    flat = lambda a: np.concatenate([a[:, :3] * a[:, 3:] / 255, a[:, 3:]], 1) if d == 4 else a
    q = flat(np.asarray(im, np.float32).reshape(-1, d))
    some = q[np.random.default_rng(0).choice(len(q), min(len(q), 120000), replace=False)]
    pal = np.unique(some.round(), axis=0)
    if len(pal) > n:
        w = im.quantize(n, Image.Quantize.FASTOCTREE)
        pal = np.unique(flat(np.array(w.getpalette(m), np.float32).reshape(-1, d)[:n]), axis=0)
        pal = np.unique(np.concatenate([pal, some[:n - len(pal)]]), axis=0)
        pal = kmeans2(some, pal, iter=8, minit="matrix", missing="warn")[0]
    ids = cKDTree(pal).query(q, workers=2)[1].astype("u1")
    out = Image.fromarray(ids.reshape(im.height, im.width), "P")
    c = pal[:, :3] / np.maximum(pal[:, 3:] / 255, 1e-3) if d == 4 else pal
    out.putpalette(np.clip(c.round(), 0, 255).astype("u1").tobytes())
    if d == 4:
        out.info["transparency"] = np.clip(pal[:, 3].round(), 0, 255).astype("u1").tobytes()
    return out


def _filed(key, make):
    """缓存里的一个文件夹：没有就在旁边做好再挪过去，几个进程同时做也不会读到半张图。"""
    import shutil
    folder = f"{closet.CACHE}/{key}"
    if not os.path.exists(folder):
        tmp = f"{folder}.{os.getpid()}"
        os.makedirs(tmp, exist_ok=True)
        make(tmp)
        try:
            os.rename(tmp, folder)
        except OSError:
            shutil.rmtree(tmp)
    return folder


def shade_of(st):
    """这个人的脸的贴图，1024，做一次存起来。"""
    import pickle
    key = hashlib.md5((repr(st) + str(TEX) + "3" + "".join(open(f"{closet.KIT}/{m}.py", encoding="utf-8").read() for m in ("face", "faces", "eyes", "head"))).encode()).hexdigest()[:14]

    def make(tmp):
        out = FC.mats(tmp, st)
        for m in out.values():
            if m.image:
                m.image = os.path.basename(_shrunk(m.image, m.image))
        with open(tmp + "/mats.pkl", "wb") as f:
            pickle.dump(out, f)
    folder = _filed("dressface_" + key, make)
    with open(folder + "/mats.pkl", "rb") as f:
        out = pickle.load(f)
    return {k: replace(m, image=m.image and f"{folder}/{m.image}") for k, m in out.items()}


def small(m):
    """衣服、头发的贴图也这么存。"""
    if not m.image:
        return m
    with open(m.image, "rb") as f:
        key = hashlib.md5(b"3" + f.read()).hexdigest()[:14]
    folder = _filed("dresstex_" + key, lambda tmp: _shrunk(m.image, tmp + "/" + os.path.basename(m.image)))
    return replace(m, image=folder + "/" + os.path.basename(m.image))


def _spec(who, mod, long, m):
    """一件零件默认怎么做。"""
    if mod == "hands":
        return dict(mats=dict(tone=faces.TONES[who]))
    if mod == "footwear":
        return m.wear(who, legs=not long)
    if mod == "shirt":
        import knit
        import shirt
        return dict(st=knit.SHIRT.get(who) or shirt.Style())
    wear = getattr(m, "WEAR", {})
    return dict(st=wear[who]) if who in wear else {}


def face_of(who):
    """faces.py 给这个人定的脸，眼睛、眉毛换成手绘的。"""
    st = faces.bearded(who)
    c = faces._CAST[who][1]
    return painted(st, c["iris"], c["hair"])


def recolored(hair, *more):
    """换色：hair 是 cuts_girl.recolor(id)，more 是每套另外换的材质 {材质名: 乘上的颜色}，和发色一一对应。
    写成 [{"name": 名字, "set": [{"name": 材质名, "base": 色, "shade": 色}, …]}, …]，第一套就是本来的样子。"""
    out = []
    for i, (n, (a, b)) in enumerate(hair.items()):
        out.append(dict(name=n, set=[dict(name="hair_drawn", base=a, shade=b)] + [dict(name=k, base=c, shade=_by(c, "#C9C2DA")) for k, c in (more[i] if i < len(more) else {}).items()]))
    return out


def _by(a, b):
    return "#%02X%02X%02X" % tuple(int(round(255 * x * y)) for x, y in zip(EY.rgb(a), EY.rgb(b)))


def person(who, mods, tuck=(), ride=(), arms=0, tags=("student",), variants=(), face=None, shape=None, drop=(), keep=None, tint=None, line=None, cut=None, **give):
    """tint 是 {材质名: 颜色}：贴图画成浅色，乘上这个才是本来的颜色，换色就能往亮处换。line 是腰线怎么挪，写法同 LOW，男生不写就用 LOW；cut 是 {部件名: 袖子留到离中线几厘米}。"""
    import footwear
    import gear
    import headwear
    names = mods.split()
    late = [k for k in names if k in ("gear", "headwear")]
    spec = {k: give.get(k) or _spec(who, k, "trousers" in names, footwear if k == "footwear" else importlib.import_module(k)) for k in names if k not in late}
    w = closet.outfit(**spec)
    w.parts = [p for p in w.parts if p.name not in drop]
    if "headwear" in late:
        st = give.get("headwear") or headwear.WEAR[who]
        hat = closet.outfit(headwear=dict(st=st))
        hair = [p for p in w.parts if "hair" in p.name]
        a, b = headwear.wear(hat.parts, hair, st)
        w.parts = [p for p in w.parts if "hair" not in p.name] + b + a
        w.mats.update(hat.mats)
    if "gear" in late:
        gear.wear(w, give.get("gear") or who)
    line = line or (LOW if cast.sex(who) == "m" else None)
    if line:
        w.parts = [p if p.name.startswith(STAY) else straight(shifted(p, line)) if p.name == "trousers" else shifted(p, line) for p in w.parts]
    w.parts = [armless(p, cut[p.name]) if p.name in (cut or {}) else p for p in w.parts]
    st = face or face_of(who)
    st = replace(st, ear=_Ear(st.ear))
    w.parts = [slim(p, keep_of(p.name, keep))[0] for p in w.parts]
    w.mats = {k: small(m) for k, m in w.mats.items()}
    for k, c in (tint or {}).items():
        w.mats[k] = replace(w.mats[k], base=_by(w.mats[k].base, c), shade=_by(w.mats[k].shade, c))
    return Look(who, w.parts, w.mats, fingers=w.joints, sex=cast.sex(who), style=st, shape=shape or cast.SHAPE[who], arms=arms, tuck=tuple(tuck), ride=tuple(ride), tags=tuple(tags), variants=list(variants))


_attach()
