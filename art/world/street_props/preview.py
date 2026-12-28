"""预览：目录图和街角合影。拿导出的 FBX 重新导入再渲，看到的就是游戏里拿到的那一份。

    python preview.py prep                   画布景贴图、导入全部 FBX、摆好街角，存成临时 .blend
    python preview.py view corner,s1 [night|white]   渲几个机位
    python preview.py tile bus_stop,cone     目录小图
    python preview.py compose                拼目录图、把合影存成 jpg

中间文件都在系统临时目录（可用 SP_WORK 改），build.py 会按 STEPS 依次并行调用。
"""

import json, math, os, random, sys, tempfile, time
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build

WORK = Path(os.environ.get("SP_WORK") or Path(tempfile.gettempdir()) / "street_props_preview")
DST = build.ART / "preview"
UP = lambda q: (-q[0], -q[2], q[1])  # Unity → Blender

VIEWS = {  # 机位: (眼睛, 看向, 视角)。眼高都是 1.6 米
    "corner": ((2.9, -9.6, 1.6), (-0.85, 1.5, 2.25), 68),
    "machines": ((-2.2, -1.0, 1.6), (-3.9, 2.9, 1.15), 74),
    "beacon": ((1.3, -4.2, 1.6), (3.0, 2.2, 1.80), 66),
    "plaza": ((7.2, 1.0, 1.6), (4.0, 6.4, 1.25), 72),
    "curb": ((-1.7, 0.9, 1.6), (-5.9, -2.2, 0.85), 66),
    "bus": ((-6.2, 0.9, 1.6), (-10.2, -0.7, 1.25), 70),
    "alley": ((2.15, 3.3, 1.6), (3.06, 8.22, 0.95), 74),
    "back": ((4.6, 5.4, 1.6), (4.3, 9.5, 1.15), 82),
    "road": ((-3.0, -6.6, 1.6), (-5.9, -3.2, 0.6), 62),
    "door": ((1.5, -0.6, 1.6), (-0.7, 3.2, 1.35), 66),
}
CLOSE = {  # 贴脸的机位，只用来自查
    "c_vend": ((-4.15, 1.20, 1.6), (-4.6, 2.4, 1.15), 66),
    "c_gacha": ((-2.75, 1.35, 1.6), (-2.75, 2.8, 0.85), 70),
    "c_claw": ((-1.45, 1.05, 1.6), (-1.86, 2.4, 1.2), 62),
    "c_beacon": ((3.15, -0.75, 1.6), (2.75, 0.70, 1.55), 72),
    "c_board": ((-7.45, 1.30, 1.6), (-7.66, 2.8, 1.30), 70),
    "c_bus": ((-9.2, -2.75, 1.6), (-9.8, -0.9, 1.45), 80),
    "c_phone": ((4.10, 2.05, 1.6), (4.72, 3.6, 1.35), 66),
    "c_locker": ((3.2, 7.30, 1.6), (2.65, 9.0, 1.2), 74),
    "c_tv": ((3.25, 8.0, 1.6), (1.9, 8.35, 0.85), 70),
    "c_news": ((-10.7, 1.45, 1.6), (-11.0, 2.9, 0.9), 70),
    "c_bikes": ((-4.6, 0.55, 1.6), (-5.3, -1.3, 0.55), 66),
    "c_cafe": ((4.35, 3.95, 1.6), (3.65, 5.1, 0.55), 70),
    "c_mail": ((3.0, -3.0, 1.6), (3.45, -1.85, 0.95), 64),
    "c_bins": ((5.75, 1.75, 1.6), (7.0, 2.35, 0.75), 70),
    "c_letter": ((-9.35, 1.55, 1.6), (-9.5, 2.9, 1.15), 66),
    "c_fount": ((5.0, -2.45, 1.6), (5.35, -1.6, 0.75), 62),
}
TOP = ((-1.0, -11.5, 16.0), (-1.0, 2.0, 0.3), 62)
STORY = {  # 剧情道具合影：墙前的机器先收起来，摆上这六件和一张小桌
    "story": ((-5.12, -1.62, 1.50), (-5.12, 1.90, 0.84), 58),
    "story_table": ((-5.34, -0.66, 1.06), (-5.26, 0.34, 0.865), 46),
}
STORY_HIDE = ("notice_board", "vending_a", "vending_b", "gacha", "claw_machine", "umbrella_stand")
STORY_PLACE = [
    ("photo_easel", -4.12, 1.74, -16),
    ("paper_box", -6.62, 2.50, 16),
    ("slate_rice", -5.62, 3.184, 0, 1.05),
    ("phone_tripod", -5.54, 0.36, 18, 0.72),
    ("clock_cloth", -5.24, 0.27, 4, 0.72),
    ("clock_small", -4.99, 0.36, -10, 0.72),
]


def _ids():
    return list(build.props())


# ---------------------------------------------------------------- 准备场景
def prep():
    import bpy, kit, street
    from mathutils import Matrix

    (WORK / "tex").mkdir(parents=True, exist_ok=True)
    street.paint(WORK / "tex")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    kit.materials()
    lib = {}
    hide = bpy.data.collections.new("lib")
    for i in _ids():
        old = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=str(build.OUT / f"{i}.fbx"), use_custom_normals=True)
        bpy.context.view_layer.update()
        lib[i] = []
        for o in [o for o in bpy.data.objects if o not in old]:
            if o.type == "MESH":
                me = o.data
                n = f"{i}:{len(lib[i])}"
                q = bpy.data.objects.new(n, me)
                q.matrix_world = o.matrix_world.copy()
                hide.objects.link(q)
                me.name = n
                lib[i].append(q)
                for j, m in enumerate(me.materials):
                    me.materials[j] = bpy.data.materials[m.name.split(".")[0]]
            bpy.data.objects.remove(o)
    s.collection.children.link(hide)
    for q in street.PLACE:
        i, x, y, a = q[:4]
        M = Matrix.Translation((x, y, q[4] if len(q) > 4 else 0)) @ Matrix.Rotation(math.radians(a), 4, "Z")
        for o in lib[i]:
            c = bpy.data.objects.new("at:" + o.name, o.data.copy())
            c.matrix_world = M @ o.matrix_world
            s.collection.objects.link(c)
    k = kit.Kit("street")
    S = street.Set(k)
    street.build(k, S)
    kit.to_objects(k, ao=True)
    S.build({m: bpy.data.materials.new("S_" + m) for m in S.d})
    for m in bpy.data.materials:
        m.use_fake_user = True
    bpy.ops.wm.save_as_mainfile(filepath=str(WORK / "scene.blend"), compress=False)


def lamps():
    """合影里所有的灯，换到 Blender 世界坐标，再加上店门和招牌。"""
    import street

    cat = json.loads((build.OUT / "catalog.json").read_text())
    out = []
    for q in street.PLACE:
        i, x, y, a = q[:4]
        z = q[4] if len(q) > 4 else 0
        t = math.radians(a)
        for l in cat[i]["lamps"]:
            p = UP(l["pos"])
            out.append(((x + p[0] * math.cos(t) - p[1] * math.sin(t), y + p[0] * math.sin(t) + p[1] * math.cos(t), z + p[2]), l["color"], l["range"]))
    return out + [((0.3, 2.0, 1.6), "#FFD79A", 4.2), ((-1.0, 2.5, 3.2), "#FFE3B0", 3.0)]


def materials(night=False, white=False):
    import bpy, stage, street

    L = lamps() if night else []
    texs = {}
    spec = json.loads((build.OUT / "materials.json").read_text())
    for m in list(bpy.data.materials):
        if m.name in spec:
            sp = spec[m.name]
            stage.toon(
                m,
                dict(sp, color="#FFFFFF" if sp["kind"] != "glass" else sp["color"], plain=white),
                str(build.OUT / "tex" / sp["tex"]) if sp.get("tex") and (not white or sp["kind"] == "cutout") else None,
                night,
                L,
                texs=texs,
            )
            continue
        if not m.name.startswith("S_"):
            continue
        n = m.name[2:]
        near = n[:3] not in ("far", "pet")
        kind = "cutout" if n == "blossom" else "window" if n in street.GLOW and night else "opaque"
        if n in street.TEX:
            f = WORK / "tex" / (f"{n}_n.png" if night and f"{n}_n" in street.TEX else f"{n}.png")
            stage.toon(
                m,
                dict(
                    kind=kind,
                    noao=True,
                    plain=white,
                    canopy=n == "blossom",
                    color="#FFFFFF",
                    shade="#B9AEDA" if n != "blossom" or white else "#D9B4DC",
                    wrap="REPEAT",
                    night=street.GLOW.get(n, 0),
                ),
                str(f) if not white or n == "blossom" else None,
                night,
                L if near else (),
                texs=texs,
            )
        else:
            stage.toon(
                m,
                dict(
                    kind="opaque",
                    noao=True,
                    canopy=n == "core",
                    color=street.FLAT[n] if not white else "#FFFFFF",
                    shade="#%02X%02X%02X" % tuple(int(v) for v in stage.dark(street.FLAT[n] if not white else "#FFFFFF", 0.28)),
                ),
                None,
                night,
                L if near else (),
            )


# ---------------------------------------------------------------- 天空和辉光（二维合成）
def sky(w, h, cam, night):
    """按像素的仰角上色，再画云、星星和远处的城市剪影。云的位置跟着方位角走，各机位对得上。"""
    import numpy as np
    from PIL import Image, ImageDraw
    from paint import rgb

    R = np.array(cam.matrix_world.to_3x3())
    f = w / 2 / math.tan(cam.data.angle / 2)
    X, Y = np.meshgrid(np.arange(w) + 0.5 - w / 2, h / 2 - np.arange(h) - 0.5)
    d = np.stack([X, Y, np.full_like(X, -f)], -1) @ R.T
    d /= np.linalg.norm(d, axis=2, keepdims=True)
    el = np.degrees(np.arcsin(d[..., 2]))
    stops = (
        [(-2, "#EAF6FD"), (5, "#D3ECFB"), (16, "#9FD3F6"), (34, "#66B1EE"), (60, "#4797E2")]
        if not night
        else [(-2, "#8A6BB0"), (4, "#6C5CA6"), (13, "#414488"), (28, "#262C62"), (60, "#161A42")]
    )
    img = Image.fromarray(
        np.stack([np.interp(el, [s[0] for s in stops], [rgb(s[1])[c] for s in stops]) for c in range(3)], -1).round().astype(np.uint8)
    )

    def at(az, e):  # 方位角从 +Y 往右数
        a, e = math.radians(az), math.radians(e)
        q = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)]) @ R
        return (w / 2 + q[0] / -q[2] * f, h / 2 - q[1] / -q[2] * f) if q[2] < -0.15 else None

    S = 2
    big = img.resize((w * S, h * S))
    D = ImageDraw.Draw(big)
    rnd = random.Random(12)
    deg = f * math.pi / 180 * S
    if night:
        for _ in range(420):
            p = at(rnd.uniform(-180, 180), rnd.uniform(6, 70))
            r = rnd.choice((0.7, 0.7, 1.0, 1.0, 1.5)) * h / 1080 * S
            if p:
                D.ellipse((p[0] * S - r, p[1] * S - r, p[0] * S + r, p[1] * S + r), fill=rnd.choice(("#FFFFFF", "#DCE6FF", "#FFE9C9")))
    c1, c2, c3 = ("#FFFFFF", "#E3EEFA", "#C7DAF2") if not night else ("#6A66AE", "#5A589E", "#4A4A8C")
    for az, e, s in (
        (-64, 13, 1.0),
        (-41, 17.5, 0.85),
        (-22, 9, 1.0),
        (4, 11.5, 1.15),
        (19, 7.5, 0.8),
        (38, 10, 1.1),
        (62, 14, 1.2),
        (95, 9, 1.1),
        (130, 13, 1.0),
        (170, 9, 1.2),
        (-100, 12, 1.2),
        (-140, 9, 1.0),
    ):
        p = at(az, e)
        if not p:
            continue
        x, y = p[0] * S, p[1] * S
        u = s * deg
        q = [(rnd.uniform(-7, 7), 0, rnd.uniform(1.2, 2.2)) for _ in range(9)] + [
            (rnd.uniform(-4, 4), rnd.uniform(1.2, 3.0), rnd.uniform(1.6, 2.7)) for _ in range(7)
        ]
        lay = Image.new("L", big.size, 0)
        m = ImageDraw.Draw(lay)
        for cx, cy, r in q:
            m.ellipse((x + (cx - r) * u, y - (cy + r) * u, x + (cx + r) * u, y - (cy - r) * u), fill=255)
        m.rectangle((x - 20 * u, y + 0.55 * u, x + 20 * u, y + 9 * u), fill=0)
        big.paste(rgb(c3), (0, 0), lay)
        for col, dx, dy, k in ((c2, -0.25, 0.45, 0.93), (c1, -0.55, 0.95, 0.80)):
            m2 = Image.new("L", big.size, 0)
            mm = ImageDraw.Draw(m2)
            [
                mm.ellipse((x + (cx + dx - r * k) * u, y - (cy + dy + r * k) * u, x + (cx + dx + r * k) * u, y - (cy + dy - r * k) * u), fill=255)
                for cx, cy, r in q
            ]
            from PIL import ImageChops

            big.paste(rgb(col), (0, 0), ImageChops.multiply(lay, m2))
    for n, (col, lo, hi, step) in enumerate(
        (("#BCD8F0", 3, 8.5, 5), ("#A5C6E6", 1.5, 5, 4)) if not night else (("#4B4A8E", 3, 8.5, 5), ("#39397A", 1.5, 5, 4))
    ):
        az = -180
        while az < 180:
            wd = rnd.uniform(0.5, 1.1) * step
            e = rnd.uniform(lo, hi)
            a, b = at(az, e), at(az + wd, 0)
            if a and b and 2 < b[0] - a[0] < w and a[1] < h * 1.2:
                x0, y0, x1, y1 = a[0] * S, a[1] * S, b[0] * S, max(b[1], a[1]) * S + 40
                D.rectangle((x0, y0, x1, y1), fill=col)
                u = (x1 - x0) / 7
                if rnd.random() < 0.4:
                    D.rectangle((x0 + 2.8 * u, y0 - 1.0 * deg, x0 + 3.2 * u, y0), fill=col)
                for i in range(3):
                    for j in range(int((y1 - y0) / (0.75 * deg))):
                        if rnd.random() < (0.75 if not night else 0.45):
                            D.rectangle(
                                (x0 + (1 + 2 * i) * u, y0 + (0.3 + 0.75 * j) * deg, x0 + (2.1 + 2 * i) * u, y0 + (0.6 + 0.75 * j) * deg),
                                fill=("#CFE5F6", "#B8D4EE")[n] if not night else "#FFD48A",
                            )
            az += wd * rnd.uniform(0.9, 1.5)
    return big.resize((w, h), Image.LANCZOS)


def finish(raw, dst, cam, night):
    import numpy as np
    from PIL import Image, ImageFilter

    a = Image.open(raw).convert("RGBA")
    bg = sky(*a.size, cam, night)
    im = bg.convert("RGBA")
    im.alpha_composite(a)
    im = im.convert("RGB")
    if night:
        v = np.asarray(im).astype(np.float32) / 255
        m = np.clip((v.max(2) - 0.86) / 0.14, 0, 1)
        src = Image.fromarray((v * m[..., None] * 255).astype(np.uint8))
        glow = sum(
            np.asarray(src.filter(ImageFilter.GaussianBlur(r * a.size[1] / 1080))).astype(np.float32) / 255 * g
            for r, g in ((4, 0.22), (16, 0.24), (52, 0.26))
        )
        v = 1 - (1 - v) * (1 - np.clip(glow, 0, 1))
        im = Image.fromarray((np.clip(v, 0, 1) * 255).round().astype(np.uint8))
    im.save(dst)


def story_set():
    """剧情道具合影的临时布景，只在这个机位出现。"""
    import bpy, kit
    from mathutils import Matrix

    s = bpy.context.scene
    for o in list(s.collection.objects):
        if o.name.startswith("at:") and o.name[3:].split(":")[0] in STORY_HIDE:
            bpy.data.objects.remove(o)
    for i, x, y, a, *z in STORY_PLACE:
        M = Matrix.Translation((x, y, z[0] if z else 0)) @ Matrix.Rotation(math.radians(a), 4, "Z")
        for o in [o for o in s.collection.children["lib"].objects if o.name.split(":")[0] == i]:
            c = bpy.data.objects.new("at:" + o.name, o.data.copy())
            c.matrix_world = M @ o.matrix_world
            s.collection.objects.link(c)
    k = kit.Kit("story_table")
    with k.at(-5.27, 0.38, 0):
        k.rbox(0, 0, 0.692, 0.96, 0.50, 0.028, kit.T("t_wood_l"), 0.05, 4, 0.006)
        k.box(0, 0, 0.632, 0.84, 0.38, 0.060, kit.T("t_wood"), 0.006, "t")
        [k.box(a * 0.40, b * 0.17, 0, 0.045, 0.045, 0.640, kit.T("t_wood"), 0.006) for a in (-1, 1) for b in (-1, 1)]
    kit.to_objects(k)


def view(names, mode="", w=1920, h=1080, spp=16):
    import bpy, stage

    bpy.ops.wm.open_mainfile(filepath=str(WORK / "scene.blend"))
    if STORY.keys() & set(names):
        story_set()
    bpy.context.scene.collection.children["lib"].hide_render = True
    night = mode == "night"
    materials(night, mode == "white")
    stage.setup(w, h, spp)
    s = bpy.context.scene
    [stage.mark_thru(o, stage.MOON if night else stage.SUN) for o in s.collection.objects if o.type == "MESH" and not o.name.startswith("set_")]
    stage.mark_thru(s.objects["set_blossom"], every=24)
    stage.mark_thru(s.objects["set_shade"], every=-1)
    s.objects["set_shade"].visible_camera = False
    s.render.film_transparent = True
    s.render.image_settings.color_mode = "RGBA"
    for n in names:
        e, t, fov = {**VIEWS, **CLOSE, "top": TOP, **STORY}[n]
        c = stage.camera(e, t, fov)
        bpy.context.view_layer.update()
        raw = WORK / f"raw_{n}{mode}.png"
        stage.render(raw)
        finish(raw, WORK / f"{n}{'_' + mode if mode else ''}.png", c, night)


# ---------------------------------------------------------------- 目录
def tile(ids, px=440, spp=12):
    import bpy, stage
    from mathutils import Vector

    bpy.ops.wm.open_mainfile(filepath=str(WORK / "scene.blend"))
    s = bpy.context.scene
    hide = s.collection.children["lib"]
    lib = {}
    for o in list(s.collection.objects):
        bpy.data.objects.remove(o)
    for o in list(hide.objects):
        lib.setdefault(o.name.split(":")[0], []).append(o)
        hide.objects.unlink(o)
    materials()
    stage.setup(px, px, spp)
    stage.sky("#E8EDF6", "#E8EDF6")
    bpy.ops.mesh.primitive_plane_add(size=900)
    g = bpy.context.object
    g.data.materials.append(stage.flat("floor", "#E8EDF6", "#C4C5E0"))
    for i in ids:
        for o in lib[i]:
            s.collection.objects.link(o)
        bpy.context.view_layer.update()
        [stage.mark_thru(o) for o in lib[i]]
        P = [o.matrix_world @ Vector(c) for o in lib[i] for c in o.bound_box]
        lo, hi = [min(p[a] for p in P) for a in range(3)], [max(p[a] for p in P) for a in range(3)]
        g.location.z = -0.002 if hi[2] > 0.05 else lo[2] - 0.3
        yaw = dict(string_lights=14, flag=12, lamp_street=40, utility_pole=34, ac_unit=26, photo_easel=20, slate_rice=-14, clock_cloth=-20).get(i, 28)
        pitch = dict(clock_small=13, clock_cloth=16, paper_box=26, slate_rice=6).get(i, 11 if hi[2] > 0.3 or hi[2] < 0.05 else 32)
        stage.frame(lo, hi, yaw, pitch, 26, 0.90)
        stage.render(WORK / f"tile_{i}.png")
        [s.collection.objects.unlink(o) for o in lib[i]]


def compose():
    from PIL import Image, ImageDraw
    from paint import font

    cat = json.loads((build.OUT / "catalog.json").read_text())
    ids = _ids()
    C, T, H, M, G = 8, 400, 62, 44, 14
    head = 150
    rows = -(-len(ids) // C)
    W = M * 2 + C * T + (C - 1) * G
    sh = Image.new("RGB", (W, head + rows * (T + H + G) + M), "#F6F8FC")
    d = ImageDraw.Draw(sh)
    d.text((M, 38), "镜原市 · 公共街道道具", font=font("smiley", 62), fill="#2B3150")
    d.text(
        (M + 700, 66),
        f"key = street_props    {len(ids)} 件（清单 34 件 + 氛围小件 12 件 + 追加 {len(ids) - 46} 件）    近景共 {sum(e['tris'][0] for e in cat.values()):,} 三角面    {len(build.MATERIALS)} 个材质 · 4 张图集",
        font=font("bold", 27),
        fill="#66708F",
    )
    for n, i in enumerate(ids):
        x, y = M + (n % C) * (T + G), head + (n // C) * (T + H + G)
        e = cat[i]
        d.rounded_rectangle((x, y, x + T, y + T + H), 16, fill="#FFFFFF")
        im = Image.open(WORK / f"tile_{i}.png").convert("RGB").resize((T, T), Image.LANCZOS)
        m = Image.new("L", (T, T), 0)
        q = ImageDraw.Draw(m)
        q.rounded_rectangle((0, 0, T, T + 40), 16, fill=255)
        sh.paste(im, (x, y), m)
        d.text((x + 14, y + T + 10), e["name"], font=font("black", 21), fill="#2B3150")
        d.text((x + 14, y + T + 38), i, font=font("bold", 15), fill="#3B9C6C" if n < 34 else "#D0628A" if n < 46 else "#3F7FC8")
        d.text(
            (x + T - 12, y + T + 38),
            f"{e['size'][0]:g}×{e['size'][2]:g}×{e['size'][1]:g} m   {e['tris'][0]} 面",
            font=font("bold", 15),
            fill="#7A84A3",
            anchor="ra",
        )
    DST.mkdir(parents=True, exist_ok=True)
    sh.save(DST / "catalog.jpg", quality=88, subsampling=0)
    for f in sorted(WORK.glob("*.png")):
        n = f.stem
        if n.split("_")[0] in {*VIEWS, "top", "story"}:
            Image.open(f).convert("RGB").save(DST / f"{n}.jpg", quality=88, subsampling=0)


def _deal(q, n):
    return [q[i::n] for i in range(n)]


STEPS = [
    ("布景", [("prep",)]),
    (
        "合影",
        [("view", ",".join(g)) for g in _deal([n for n in VIEWS] + ["top"], 4)]
        + [("view", "corner,beacon", "night"), ("view", "corner", "white"), ("view", "story,story_table")],
    ),
    ("目录小图", [("tile", ",".join(g)) for g in _deal(_ids(), 4)]),
    ("拼图", [("compose",)]),
]


if __name__ == "__main__":
    t0 = time.time()
    a = sys.argv[1:]
    if a[0] == "prep":
        prep()
    elif a[0] == "view":
        kw = {q.split("=")[0]: int(q.split("=")[1]) for q in a[1:] if "=" in q}
        p = [q for q in a[1:] if "=" not in q]
        view(p[0].split(","), p[1] if len(p) > 1 else "", **kw)
    elif a[0] == "tile":
        tile(a[1].split(","))
    else:
        compose()
    print(a[0], f"{time.time() - t0:.1f}s", file=sys.stderr)
