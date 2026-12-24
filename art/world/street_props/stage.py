"""预览舞台。两段平涂：N·L 硬边分亮暗，亮 = color×贴图，暗 = shade×贴图，再乘顶点色 R；投影用 Raycast 节点现算（玻璃和叶片不挡光）。
全部在 Gamma 空间里算、Raw 直出，和游戏（Gamma 色彩空间）一致。Cycles CPU，没有任何 Blender 灯光。"""

import math
import bpy
from mathutils import Vector
import kit
from paint import rgb, dark  # noqa: F401

SUN = Vector((-0.46, -0.62, 0.74)).normalized()
MOON = Vector((0.40, -0.55, 0.80)).normalized()


def srgb(c):
    return tuple(v / 255 for v in rgb(c)) + (1.0,)


class N:
    """节点图小语法糖。"""

    def __init__(self, mat):
        mat.use_nodes = True
        self.t = mat.node_tree
        self.t.nodes.clear()

    def node(self, kind, **kw):
        n = self.t.nodes.new("ShaderNode" + kind)
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def link(self, a, b):
        self.t.links.new(a, b)

    def put(self, sock, v):
        if hasattr(v, "links") or hasattr(v, "is_output"):
            self.link(v, sock)
        else:
            sock.default_value = v

    def math(self, op, a, b=0.0, c=None, clamp=False):
        n = self.node("Math", operation=op, use_clamp=clamp)
        self.put(n.inputs[0], a)
        self.put(n.inputs[1], b)
        if c is not None:
            self.put(n.inputs[2], c)
        return n.outputs[0]

    def vec(self, op, a, b=(0, 0, 0), s=None):
        n = self.node("VectorMath", operation=op)
        self.put(n.inputs[0], a)
        self.put(n.inputs[1], b)
        if s is not None:
            self.put(n.inputs["Scale"], s)
        return n.outputs["Value" if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else "Vector"]

    def mix(self, t, a, b):
        return self.vec("ADD", self.vec("SCALE", a, s=self.math("SUBTRACT", 1.0, t)), self.vec("SCALE", b, s=t))


def shadow(n, geo, L, reach=30.0, canopy=False):
    """沿光线打四次：碰到标了 thru 的面就穿过去。返回 1=被挡住。thru 为负的是树荫实心体，只有花团自己（canopy）能穿过。"""
    pos = n.vec("ADD", geo.outputs["Position"], n.vec("SCALE", geo.outputs["Normal"], s=0.006))
    hit = 0.0
    alive = 1.0
    c = n.node("CombineXYZ")
    [setattr(c.inputs[i], "default_value", L[i]) for i in range(3)]  # Direction 不连线时节点会改用法线，必须接一个常量
    for i in range(4):
        r = n.node("Raycast")
        it = r.sample_attribute_items.new("FLOAT", "thru")
        n.link(c.outputs[0], r.inputs["Direction"])
        r.inputs["Length"].default_value = reach
        r.inputs["thru"].default_value = "thru"
        n.link(pos, r.inputs["Position"])
        step = n.math("ABSOLUTE", r.outputs["thru"]) if canopy else r.outputs["thru"]
        thru = n.math("GREATER_THAN", step, 0.3)
        solid = n.math("MULTIPLY", r.outputs["Is Hit"], n.math("SUBTRACT", 1.0, thru))
        hit = n.math("ADD", hit, n.math("MULTIPLY", solid, alive), clamp=True)
        alive = n.math("MULTIPLY", alive, n.math("MULTIPLY", r.outputs["Is Hit"], thru))
        pos = n.vec("ADD", r.outputs["Hit Position"], n.vec("SCALE", tuple(L), s=n.math("MULTIPLY", step, 0.015)))
    return n.math("ADD", hit, n.math("MULTIPLY", alive, n.math("GREATER_THAN", step, 4.0)), clamp=True)  # 四次都还在花团里，当作挡住


def toon(mat, spec, tex, night=False, lamps=(), bias=0.06, texs={}):
    """spec: materials.json 里的一条。tex: 贴图路径或 None。lamps: [(世界坐标, 颜色, 半径)] 夜里的点光。"""
    n = N(mat)
    geo = n.node("NewGeometry")
    L = MOON if night else SUN
    kind = spec["kind"]
    at = n.node("Attribute")
    at.attribute_name = "Col"
    sp = n.node("SeparateColor")
    n.link(at.outputs["Color"], sp.inputs[0])
    ao = n.math("POWER", sp.outputs[0], 1 / 2.2) if not spec.get("noao") else 1.0
    alpha = 1.0
    if tex:
        im = n.node("TexImage")
        key = str(tex)
        im.image = texs.get(key) or texs.setdefault(key, bpy.data.images.load(key))
        im.image.colorspace_settings.name = "Non-Color"
        im.interpolation = "Linear"
        im.extension = spec.get("wrap", "EXTEND")
        base = im.outputs["Color"] if not spec.get("plain") else (1.0, 1.0, 1.0)
        alpha = im.outputs["Alpha"]
    else:
        base = (1.0, 1.0, 1.0)
    nl = n.vec("DOT_PRODUCT", geo.outputs["Normal"], tuple(L))
    lit = n.math("GREATER_THAN", nl, bias)
    if kind != "glass":
        lit = n.math("MULTIPLY", lit, n.math("SUBTRACT", 1.0, shadow(n, geo, L, canopy=spec.get("canopy"))))
    c, s = srgb(spec["color"])[:3], srgb(spec["shade"])[:3]
    tone = n.mix(lit, s, c)
    if kind == "lamp":
        tone = c if not night else c
        col = n.vec("MULTIPLY", base, c)
    else:
        col = n.vec("SCALE", n.vec("MULTIPLY", base, tone), s=ao)
    if night:
        alb = n.vec("SCALE", base, s=ao)
        amb = n.mix(lit, (0.23, 0.25, 0.50), (0.34, 0.39, 0.66))
        sf, sc = 0.0, (0.0, 0.0, 0.0)
        for p, lc, rng in lamps:  # 每盏灯：朝灯的面受光，随距离衰减
            d = n.vec("SUBTRACT", tuple(p), geo.outputs["Position"])
            dist = n.vec("LENGTH", d)
            near = n.math("POWER", n.math("MULTIPLY_ADD", dist, -1.0 / rng, 1.0, clamp=True), 1.25)
            f = n.math("MULTIPLY", n.math("GREATER_THAN", n.vec("DOT_PRODUCT", geo.outputs["Normal"], d), -0.02), near)
            sf = n.math("ADD", sf, f)
            sc = n.vec("ADD", sc, n.vec("SCALE", srgb(lc)[:3], s=f))
        if lamps:  # 多盏灯叠在一起会饱和，不会过曝；灯越亮，环境里的蓝越淡
            k = n.math("SUBTRACT", 1.0, n.math("EXPONENT", n.math("MULTIPLY", sf, -1.15)))
            amb = n.vec(
                "ADD",
                n.vec("SCALE", amb, s=n.math("MULTIPLY_ADD", k, -0.62, 1.0)),
                n.vec("SCALE", sc, s=n.math("DIVIDE", n.math("MULTIPLY", k, 0.72), n.math("MAXIMUM", sf, 0.001))),
            )
        col = n.vec("MULTIPLY", alb, amb)
        if spec.get("night") and kind in ("sign", "lamp", "window"):
            col = n.vec("SCALE", base, s=min(1.08, 0.66 + 0.20 * spec["night"]))
    em = n.node("Emission")
    n.put(em.inputs["Color"], col)
    out = n.node("OutputMaterial")
    sh = em.outputs[0]
    if kind == "glass":  # 加法混合：不靠随机采样，玻璃上没有噪点
        a = spec.get("alpha", 0.3)
        n.put(em.inputs["Color"], n.vec("SCALE", col, s=a))
        tr = n.node("BsdfTransparent")
        tr.inputs[0].default_value = (1 - a,) * 3 + (1.0,)
        ad = n.node("AddShader")
        n.link(tr.outputs[0], ad.inputs[0])
        n.link(sh, ad.inputs[1])
        sh = ad.outputs[0]
    elif kind == "cutout":
        tr = n.node("BsdfTransparent")
        mx = n.node("MixShader")
        n.put(mx.inputs[0], n.math("GREATER_THAN", alpha, 0.5))
        n.link(tr.outputs[0], mx.inputs[1])
        n.link(sh, mx.inputs[2])
        sh = mx.outputs[0]
    n.link(sh, out.inputs[0])
    return mat


def flat(name, color, shade=None, night=False, lamps=(), grad=None):
    """舞台自己的纯色材质。"""
    m = bpy.data.materials.new(name)
    return toon(
        m,
        dict(
            kind="opaque", noao=True, color=color, shade=shade or "#%02X%02X%02X" % tuple(int(a * b) for a, b in zip(rgb(color), (0.74, 0.70, 0.90)))
        ),
        None,
        night,
        lamps,
    )


def sky(top, bottom, night=False):
    w = bpy.context.scene.world or bpy.data.worlds.new("w")
    bpy.context.scene.world = w
    n = N(w)
    tc = n.node("TexCoord")
    sp = n.node("SeparateXYZ")
    n.link(tc.outputs["Generated"], sp.inputs[0])
    t = n.math("MULTIPLY", n.math("ADD", sp.outputs[2], 0.02), 1.9, clamp=True)
    bg = n.node("Background")
    n.put(bg.inputs["Color"], n.mix(t, srgb(bottom)[:3], srgb(top)[:3]))
    o = n.node("OutputWorld")
    n.link(bg.outputs[0], o.inputs[0])


def setup(w, h, spp=12):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = spp
    s.cycles.use_denoising = False
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = 0.03
    s.cycles.adaptive_min_samples = 4  # 平涂画面只有边缘需要多采样
    s.cycles.max_bounces = 2
    s.cycles.transparent_max_bounces = 96
    s.cycles.min_transparent_bounces = 96
    s.cycles.pixel_filter_type = "GAUSSIAN"
    s.cycles.filter_width = 1.3
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100
    s.view_settings.view_transform = "Raw"
    s.view_settings.look = "None"
    s.render.image_settings.file_format = "PNG"
    s.render.dither_intensity = 0
    s.render.use_persistent_data = False
    return s


def mark_thru(ob, L=SUN, every=0):
    """给每个面标上投影射线能不能穿过：玻璃和叶片能穿；背着射线的面也能穿，这样圆柱明暗交界处不会被自己的折面挡出碎块。"""
    import numpy as np

    me = ob.data
    n = np.empty(len(me.polygons) * 3, np.float32)
    me.polygons.foreach_get("normal", n)
    mi = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("material_index", mi)
    soft = np.array([m.name.split(".")[0] in (kit.GLASS, kit.LEAF) for m in me.materials])
    R = np.array(ob.matrix_world.to_3x3().normalized())
    v = soft[mi] | ((n.reshape(-1, 3) @ R.T) @ np.array(L) > 0.002)
    if every:
        v = np.full(len(v), every)  # 数值越大，穿过之后往前跳得越远（花团里贴片太密，一片片穿不完）
    a = me.attributes.get("thru") or me.attributes.new("thru", "FLOAT", "FACE")
    a.data.foreach_set("value", v.astype(np.float32))


def camera(loc, target, fov=35, shift=(0, 0)):
    s = bpy.context.scene
    c = s.camera
    if not c:
        c = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        s.collection.objects.link(c)
        s.camera = c
    c.data.sensor_fit = "HORIZONTAL" if s.render.resolution_x >= s.render.resolution_y else "VERTICAL"
    c.data.angle = math.radians(fov)
    c.data.clip_start = 0.02
    c.data.shift_x, c.data.shift_y = shift
    c.location = loc
    c.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return c


def frame(lo, hi, yaw, pitch, fov=26, fill=0.86):
    """把包围盒放进画面。yaw=0 正对 -Y 面，正值从右侧看。"""
    s = bpy.context.scene
    c = Vector([(a + b) / 2 for a, b in zip(lo, hi)])
    d = Vector(
        (
            math.sin(math.radians(yaw)) * math.cos(math.radians(pitch)),
            -math.cos(math.radians(yaw)) * math.cos(math.radians(pitch)),
            math.sin(math.radians(pitch)),
        )
    )
    R = Vector((0, 0, 1)).cross(d).normalized()
    U = d.cross(R)
    t = math.tan(math.radians(fov / 2)) * fill
    asp = s.render.resolution_x / s.render.resolution_y
    tx, ty = (t, t / asp) if asp >= 1 else (t * asp, t)
    P = [Vector((x, y, z)) - c for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    for _ in range(3):  # 居中
        D = max(max(abs(p.dot(R)) / tx, abs(p.dot(U)) / ty) + p.dot(d) for p in P)
        xs = [p.dot(R) / (D - p.dot(d)) for p in P]
        ys = [p.dot(U) / (D - p.dot(d)) for p in P]
        o = R * ((max(xs) + min(xs)) / 2 * D) + U * ((max(ys) + min(ys)) / 2 * D)
        c += o
        P = [p - o for p in P]
    D = max(max(abs(p.dot(R)) / tx, abs(p.dot(U)) / ty) + p.dot(d) for p in P)
    camera(c + d * D, c, fov)
    return c, D


def render(path):
    bpy.context.scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
