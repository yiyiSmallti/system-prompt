"""对着原画比。所有命令都从仓库根目录跑：~/people-env/bin/python art/characters/compare.py <命令> …

  full  <look> out.jpg 0,90,180,270 [head|bust|all|x,z,画幅米,宽,高] [选项]    整个人穿好，和设定图同比例上下并排（原画在上）
  port  <look> out.jpg [head|bust] [ref=立绘名] [body=转,仰,歪] [hang=1] [选项]    摆成立绘的角度和取景，左原画右模型
  grid  <look> out.jpg front|left|back|right a0,a1,z0,z1 [k=每厘米像素] [mid=列] [roll=度] [选项]    设定图和模型放进同一张头坐标网格（厘米）
  width <look> front|left|back|right [step=4] [选项]    每个高度上轮廓的左右边：设定图多少、模型多少、差多少（厘米），不用看图就能对大形
  color <look> front|left|back|right x0,z0,x1,z1 …      同一小块在设定图和模型里的颜色（中间值、最暗一成、最亮一成）；米，z 从地面起，x 往画面右
  fit   <look>                                        按立绘上的五官反推取景，报每处差多少厘米
  face  <look> px,py px,py …                          立绘上的像素落在脸面的哪里 (x, z)
  ruler 图 out.jpg [x0,y0,x1,y1] [k=放大] [step=50]     给任意图画上像素刻度，量坐标、描切线用
  show  out.jpg 标题1,标题2,… in.jpg 每格宽 [two] [trim=.1]   交付用的对照图：把 full（或 port，加 two）的结果按方向排开、标上「原画 / 模型」

选项：no=名字前缀,…（不画这些部件） pose=stand hand=relax face=smile（表情名或形态键） up=俯视角度 sun=0（光不跟着镜头转） splat=0（不长细丝） ref=0（不要原画） blend（加叠影）
一条命令一般 10–60 秒，部件改过要重算才慢。贴图写在系统临时目录的 people/ 里。
"""
import importlib
import os
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE + "/kit", HERE + "/looks"]
TMP = os.environ.get("SP_KIT_TMP", os.path.join(tempfile.gettempdir(), "people"))
FRAME = {"head": (0, .10, .46, 640, 760), "bust": (0, -.10, .74, 700, 860), "all": (0, None, None, 760, 1040)}      # 左右、离下巴多高、画幅；all 按身高定
YAW = dict(front=0, left=90, back=180, right=270)
T0 = time.time()


def options(args):
    return [a for a in args if "=" not in a], {a.split("=", 1)[0]: a.split("=", 1)[1] for a in args if "=" in a}


def made(who):
    """looks/<who>.py 里的那个人；没写体型、没写脸的就是母版。"""
    import face as FC
    import shape as SH
    L = importlib.import_module(who).make()
    L.shape, L.style = L.shape or SH.Shape(), L.style or FC.Style()
    return L


def scene(who, val):
    """穿好、里外两层收好、按体型调好、摆好姿势的整个人。返回 (Look, 骨架)。和 person.assemble 的区别：不剔除、不减面，出图快。"""
    from dataclasses import replace

    import bpy
    import body as B
    import hands as HD
    import look
    import parts as PT
    import person as PS
    import rig as R
    import shape as SH
    import stage
    L = made(who)
    no = [q for q in val.get("no", "").split(",") if q]
    parts = [p for p in L.parts if not any(p.name.startswith(q) for q in no)]
    if getattr(L, "face", True):
        face = stage.face_parts(L.style)
        if val.get("face"):                                                          # 和游戏里一样：几个形态键按比例叠
            face, sh = PS.face_with_shapes(L.style)
            mix = PS.FACES.get(val["face"], {val["face"]: 1})
            face = [replace(p, v=p.v + sum(w * sh[k][i] for k, w in mix.items())) for i, p in enumerate(face)]
        parts = face + parts
    furs = {}
    if L.strands and val.get("splat") != "0":                                        # 毛线会把针脚印进贴图，要在做材质之前
        import splat
        t = time.time()
        furs = splat.grow(L.parts, L.mats, L.strands)
        print("细丝", sum(map(len, furs.values())), "节", round(time.time() - t, 1), "秒")
    specs = {**stage.face_mats(f"{TMP}/{who}", L.style), **L.mats}
    print("部件", round(time.time() - T0, 1), "秒", sum(PT.tris([p]) for p in parts), "面")
    look.reset()
    b, ch = B.Body(), PS.chains(parts)
    arm = R.armature(b, L.fingers, PS.chain_bones(ch))
    skin, names = R.Skin(arm, b), [x.name for x in arm.data.bones]
    W = [PS.weights(p, skin, names) for p in parts]
    parts = [p if p.normals is not None else replace(p, normals=PT.normals(p.v, p.f)) for p in parts]
    have = {p.name for p in parts}
    for q in L.ride:
        if have >= {q[0], q[1]}:
            PS.ride(arm, parts, W, names, *q)
    for inner, outer, *low in L.tuck:
        if have >= {inner, outer}:
            PS.share(arm, parts, W, names, inner, outer)
            PS.settle(arm, parts, W, names, inner, outer, *low)
    if L.shape != SH.Shape():
        fit = SH.Fit(L.shape, b)
        own = {x: c["parent"] for c in ch.values() for x in c["bones"] + [c["name"] + "_end"]}
        for i, (p, w) in enumerate(zip(parts, W)):
            v, n = fit.move(p, w, names, own)
            parts[i] = replace(p, v=v, normals=n)
        for c in ch.values():
            c["points"] = fit.points(c["points"], c["parent"])
        bpy.data.objects.remove(arm)
        arm = R.armature(fit.body(), fit.fingers(L.fingers), PS.chain_bones(ch))
    mats = PT.materials(specs)
    for p, w in zip(parts, W):
        p, w = PT.sift(p, w, specs)
        R.bind(PT.to_object(p, mats), arm, w, names)
    q = stage.WHO.get(who)
    R.pose(arm, val.get("pose", "sheet"), q.arms if q else None)
    HD.pose(arm, val.get("hand", "relax"))                                           # rig.pose 把手指归零，手指后摆
    if furs:
        splat.WORN.update({p.name: furs[p.name] for p in parts if p.name in furs})
    return L, arm


def framed(name, L):
    """取景框的名字或五个数 -> 左右、中心高、画幅、宽、高。"""
    import stage
    if name in FRAME:
        x, up, size, w, h = FRAME[name]
        c = stage.chin_z(L.shape)
        return (x, c + up, size, w, h) if up is not None else (x, (c + .22) / 2 + .01, (c + .22) * 1.06, w, h)
    x, z, size, w, h = [float(q) for q in name.split(",")]
    return x, z, size, int(w), int(h)


def shot(L, arm, yaw, fr, tmp, val):
    from PIL import Image
    import look
    x, z, size, w, h = fr
    c = look.camera("cam%g" % yaw, (x, 0, z), 6, yaw, float(val.get("up", 0)), ortho=size)
    if val.get("sun") != "0":
        look.aim(yaw)
    look.shoot(c, tmp, w, h, 12)
    im = Image.open(tmp).convert("RGB")
    os.remove(tmp)
    return im


def full(args, val):
    from PIL import Image
    import stage
    who, out, yaws = args[0], args[1], [float(y) for y in args[2].split(",")]
    L, arm = scene(who, val)
    fr = framed(next((a for a in args[3:] if a in FRAME or a.count(",") == 4), "all"), L)
    x, z, size, w, h = fr
    top, low, mix = [], [], []
    for y in yaws:
        top.append(shot(L, arm, y, fr, out + ".png", val))
        if val.get("ref") != "0" and y % 90 == 0 and "up" not in val and who in stage.WHO:
            low.append(stage.refs(int(y), (x, 0, z), size, w, h, who, L.shape))
            if "blend" in args:
                mix.append(Image.blend(top[-1], low[-1], .5))
    rows = [r for r in (low, top, mix) if r]
    im = Image.new("RGB", (w * len(top), h * len(rows)), "white")
    for j, r in enumerate(rows):
        for i, q in enumerate(r):
            im.paste(q, (i * w, j * h))
    im.save(out, quality=90)
    print("用时", round(time.time() - T0, 1), im.size, "每格宽", w)


def port(args, val):
    import bpy
    from mathutils import Matrix, Quaternion, Vector
    from PIL import Image
    import look
    import portraits as PO
    import rig as R
    import stage
    import trace as TR
    who, out = args[0], args[1]
    what = "bust" if "bust" in args else "head"
    P = PO.of(who)
    if P is None:
        raise SystemExit(who + " 没有立绘")
    L, arm = scene(who, val)
    view = P.view or PO.fit(P, L.style)[0]
    s, yaw, pitch, roll, cx, cy = view
    chin, hd = stage.chin_z(L.shape), L.shape.head

    def frame(*a):                                                                   # 画面右、画面上、朝镜头，Blender 世界里的方向（人面朝 -y）
        r, u = [Vector((q[0], -q[1], q[2])).normalized() for q in TR.turn(*a)]
        return Matrix((r, u, r.cross(u)))
    body = frame(*[float(q) for q in val.get("body", f"{yaw * .6:.1f},-2,{roll * -.4:.1f}").split(",")])
    turn = body.transposed() @ frame(yaw, pitch, roll)                               # 镜头按身子摆，头转这么多，画面上头就和画里一样
    bpy.context.view_layer.update()
    for name, part in (("Neck", .45), ("Head", 1.0)):
        b = arm.pose.bones[R.bone(name)]
        q = Quaternion().slerp(turn.to_quaternion(), part).to_matrix().to_4x4()
        b.matrix = Matrix.Translation(b.matrix.translation.copy()) @ q @ b.bone.matrix_local.to_3x3().to_4x4()
        bpy.context.view_layer.update()
    head = arm.pose.bones[R.bone("Head")]
    for b in head.children:                                                          # 长发、流苏、丝带自己垂下来，不跟着头歪
        part = float(val.get("hang", 1.0)) if not b.name.startswith("ahoge") else 0
        q = Quaternion().slerp(turn.to_quaternion(), 1 - part).to_matrix().to_4x4()
        b.matrix = Matrix.Translation(b.matrix.translation.copy()) @ q @ b.bone.matrix_local.to_3x3().to_4x4()
    bpy.context.view_layer.update()
    eye = head.matrix @ head.bone.matrix_local.inverted() @ Vector((0, 0, chin + .06 * hd))
    x0, y0, x1, y1 = getattr(P, what)
    r, u, f = body
    c = eye + r * (((x0 + x1) / 2 - cx) / s / 100 * hd) + u * ((cy - (y0 + y1) / 2) / s / 100 * hd)
    cam = bpy.data.cameras.new("cam")
    ob = bpy.data.objects.new("cam", cam)
    bpy.context.scene.collection.objects.link(ob)
    ob.matrix_world = Matrix.Translation(c + f * 6) @ Matrix((r, u, f)).transposed().to_4x4()
    cam.clip_start, cam.type, cam.ortho_scale = .01, "ORTHO", max(x1 - x0, y1 - y0) / s / 100 * hd
    k = float(val.get("k", 900 / max(x1 - x0, y1 - y0)))
    a = PO.image(val.get("ref") or P, (x0, y0, x1, y1), k)
    look.shoot(ob, out + ".png", *a.size, 16)
    m = Image.open(out + ".png").convert("RGB")
    os.remove(out + ".png")
    row = [a, m] + ([Image.blend(a, m, .5)] if "blend" in args else [])
    S = Image.new("RGB", (a.width * len(row), a.height))
    for i, q in enumerate(row):
        S.paste(q, (i * a.width, 0))
    S.save(out, quality=92)
    print("取景", view, "用时", round(time.time() - T0, 1), S.size)


def ruled(im, cx, cy, s, box, k, sgn=1, roll=0.0):
    """头坐标 (0, 0) 在图上 cx, cy 像素处、每厘米 s 像素的图，取 box=(a0, a1, z0, z1) 这一块，画上厘米格。"""
    import numpy as np
    from PIL import Image, ImageDraw
    a0, a1, z0, z1 = box
    W, H, c, n = int((a1 - a0) * k), int((z1 - z0) * k), np.cos(roll), np.sin(roll)
    g = im.transform((W, H), Image.AFFINE, (s / k * c, s / k * n, cx + s * (a0 * c - z1 * n), -s / k * n, s / k * c, cy - s * (z1 * c + a0 * n)), Image.BICUBIC, fillcolor="white")
    d = ImageDraw.Draw(g)
    for x in range(int(np.ceil(a0)), int(a1) + 1):
        d.line([((x - a0) * k, 0), ((x - a0) * k, H)], fill=(0, 0, 0) if x % 5 == 0 else (120, 150, 220))
        d.text(((x - a0) * k + 2, 2), str(x * sgn), fill="black")
    for z in range(int(np.ceil(z0)), int(z1) + 1):
        d.line([(0, (z1 - z) * k), (W, (z1 - z) * k)], fill=(0, 0, 0) if z % 5 == 0 else (120, 150, 220))
        d.text((2, (z1 - z) * k), str(z), fill="black")
    return g


def grid(args, val):
    """横轴正背面是 x、侧面是 d（脸前为正），竖轴 z 从下巴尖往上，都是头坐标的厘米。侧面以鼻尖对齐：设定图身子往前倾，头会整个往前挪。"""
    import numpy as np
    from PIL import Image
    import stage
    who, out, v = args[0], args[1], args[2]
    box = tuple(float(q) for q in args[3].split(","))
    k = float(val.get("k", 28))
    sgn = dict(front=1, back=-1, left=-1, right=1)[v]                                # 画面往右，坐标往哪边长
    q = stage.WHO[who]
    im = Image.open(os.path.join(stage.SHEETS, q.folder, v + ".jpg")).convert("RGB")
    chin, hd = stage.chin_z(q.shape), q.shape.head
    px = chin / (q.foot - q.chin)                                                    # 一个像素多少米
    s = .01 * hd / px                                                                # 一厘米（头坐标）多少像素
    row = lambda z: q.chin - z * s
    if "mid" in val:
        mid = float(val["mid"])
    elif v in ("front", "back"):
        mid = im.width / 2
    else:                                                                            # 鼻尖：嘴以上、眼以下最靠前的肤色
        B = np.asarray(im, float)[int(row(6.0)):int(row(4.6))]
        skin = (B[..., 0] > 225) & (B[..., 2] > 165) & (B[..., 0] - B[..., 2] > 12) & (B[..., 0] - B[..., 2] < 75)
        c = np.nonzero(skin.any(0))[0]
        mid = (c.min() if v == "left" else c.max()) - sgn * 8.9 * s
    print("中线在第 %.1f 列（mid= 可以改），一厘米 %.2f 像素" % (mid, s))
    g = [ruled(im, mid, q.chin, s, box, k, sgn, np.radians(float(val.get("roll", 0))))]
    if val.get("model") != "0":
        L, arm = scene(who, val)
        a0, a1, z0, z1 = box
        size = max(a1 - a0, z1 - z0) * .01 * hd
        W, H = int((a1 - a0) * k), int((z1 - z0) * k)
        x = (a0 + a1) / 2 * .01 * hd
        cz = chin + (z0 + z1) / 2 * .01 * hd
        r = shot(L, arm, YAW[v], (0, cz, max(size, 2 * max(abs(a0), abs(a1)) * .01 * hd), 1400, 1400), out + ".png", val)
        S = 1400 / max(size, 2 * max(abs(a0), abs(a1)) * .01 * hd) * .01 * hd
        g.append(ruled(r, 700, 700 + (cz - chin) / (.01 * hd) * S, S, box, k, sgn))
    o = Image.new("RGB", (sum(i.width for i in g) + 6 * (len(g) - 1), g[0].height), "white")
    x = 0
    for i in g:
        o.paste(i, (x, 0))
        x += i.width + 6
    o.save(out, quality=92)
    print("用时", round(time.time() - T0, 1), o.size)


def pair(who, v, val, w=900):
    """整个人在同一取景里的 (设定图, 模型, 一个像素多少厘米, 画面中心高, 头顶以上留了多少)。"""
    import numpy as np
    import stage
    L, arm = scene(who, val)
    x, z, size, W, H = framed("all", L)
    W, H = w, int(w * H / W)
    m = shot(L, arm, YAW[v], (0, z, size, W, H), f"{TMP}/_pair.png", {**val, "sun": val.get("sun", "1")})
    r = stage.refs(YAW[v], (0, 0, z), size, W, H, who, L.shape)
    return np.asarray(r, float), np.asarray(m, float), size / max(W, H) * 100, z


def width(args, val):
    import numpy as np
    who, v = args[0], args[1]
    r, m, cm, z = pair(who, v, val)

    def ends(a):
        on = np.abs(a - np.median(a[:, :6].reshape(-1, 3), 0)).max(-1) > 26
        return on
    A, B = ends(r), ends(m)
    H, W = A.shape
    print("高度(cm)   设定图 左 … 右      模型 左 … 右        模型比设定图 左边 / 右边（正的是更宽）")
    for zc in np.arange(np.floor((z * 100 + H / 2 * cm) / 5) * 5, 1, -float(val.get("step", 4))):
        i = int(round(H / 2 - (zc - z * 100) / cm))
        if not 2 <= i < H - 2:
            continue
        q = [np.nonzero(a[i - 2:i + 3].sum(0) > 2)[0] for a in (A, B)]
        e = [((c[0] - W / 2) * cm, (c[-1] - W / 2) * cm) if len(c) else None for c in q]
        if e[0] and e[1]:
            print("%6.0f   %6.1f … %5.1f    %6.1f … %5.1f      %+5.1f / %+5.1f" % (zc, *e[0], *e[1], e[0][0] - e[1][0], e[1][1] - e[0][1]))


def color(args, val):
    import numpy as np
    who, v = args[0], args[1]
    r, m, cm, z = pair(who, v, val)
    H, W = r.shape[:2]
    for b in args[2:]:
        x0, z0, x1, z1 = [float(q) * 100 for q in b.split(",")]
        i0, i1 = sorted(int(H / 2 - (q - z * 100) / cm) for q in (z0, z1))
        j0, j1 = int(W / 2 + x0 / cm), int(W / 2 + x1 / cm)
        for n, a in (("设定图", r), ("模型  ", m)):
            c = a[i0:i1 + 1, j0:j1 + 1].reshape(-1, 3)
            print(b, n, *["#%02X%02X%02X" % tuple(int(t) for t in np.percentile(c, p, axis=0)) for p in (50, 10, 90)])


def fit(args, val):
    import portraits as PO
    v, e = PO.fit(PO.of(args[0]), made(args[0]).style)
    print("取景 view =", v)
    for k, (x, y) in e.items():
        print("  %-8s 模型比原画 偏右 %+.2f 偏下 %+.2f 厘米" % (k, x, y))


def face(args, val):
    import numpy as np
    import face as FC
    import head as H
    import portraits as PO
    st = made(args[0]).style
    V, S = PO.view(PO.of(args[0]), st), H.build(st.face)["surface"]
    q = np.array([[float(x) for x in a.split(",")] for a in args[1:]])
    d = np.full(len(q), 7.5)
    for _ in range(25):
        p = V.at(q, d)
        d = .5 * d + .5 * FC.depth(S, st.face, np.clip(np.abs(p[:, 0]), .02, None), p[:, 2])
    for a, p in zip(args[1:], V.at(q, d)):
        print(a, "-> x %.2f  z %.2f" % (p[0], p[2]))


def ruler(args, val):
    from PIL import Image, ImageDraw
    im = Image.open(args[0]).convert("RGB")
    x0, y0, x1, y1 = [int(q) for q in args[2].split(",")] if len(args) > 2 else (0, 0, *im.size)
    k, st = float(val.get("k", 1200 / max(x1 - x0, y1 - y0))), int(val.get("step", 50))
    c = im.crop((x0, y0, x1, y1)).resize((int((x1 - x0) * k), int((y1 - y0) * k)), Image.LANCZOS)
    d = ImageDraw.Draw(c, "RGBA")
    for x in range(-(-x0 // st) * st, x1, st):
        d.line([((x - x0) * k, 0), ((x - x0) * k, c.height)], fill=(0, 0, 0, 90))
        d.text(((x - x0) * k + 1, 1), str(x), fill="red")
    for y in range(-(-y0 // st) * st, y1, st):
        d.line([(0, (y - y0) * k), (c.width, (y - y0) * k)], fill=(0, 0, 0, 90))
        d.text((1, (y - y0) * k), str(y), fill="red")
    c.save(args[1], quality=90)
    print(c.size)


def show(args, val):
    from PIL import Image, ImageDraw, ImageFont
    out, names, src, w = args[0], args[1].split(","), args[2], int(args[3])
    fonts = ("/System/Library/Fonts/Hiragino Sans GB.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
    F = ImageFont.truetype(next(f for f in fonts if os.path.exists(f)), 44)
    a = Image.open(src).convert("RGB")
    two = "two" in args
    h = a.height if two else a.height // 2
    cells = []
    for i in range(len(names)):
        o, m = (a.crop((0, 0, a.width // 2, h)), a.crop((a.width // 2, 0, a.width, h))) if two else (a.crop((i * w, 0, i * w + w, h)), a.crop((i * w, h, i * w + w, 2 * h)))
        t = int(o.width * float(val.get("trim", 0)))
        cells.append([c.crop((t, 0, c.width - t, h)) for c in (o, m)])
    cw, gap, top = cells[0][0].width, 24, 100
    im = Image.new("RGB", (len(cells) * (2 * cw + gap) + gap, h + top + gap), "white")
    d, x = ImageDraw.Draw(im), gap
    for n, (o, m) in zip(names, cells):
        im.paste(o, (x, top))
        im.paste(m, (x + cw, top))
        d.text((x + cw / 2, top / 2), n + " 原画", font=F, fill=(60, 60, 70), anchor="mm")
        d.text((x + cw * 1.5, top / 2), "模型", font=F, fill=(210, 90, 40), anchor="mm")
        d.line([(x + cw, top), (x + cw, top + h)], fill=(200, 203, 212), width=2)
        x += 2 * cw + gap
    k = min(1, 3200 / im.width)
    im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS).save(out, quality=88)


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("full", "port", "grid", "width", "color", "fit", "face", "ruler", "show"):
        raise SystemExit(__doc__)
    cmd, (rest, given) = sys.argv[1], options(sys.argv[2:])
    at = dict(full=1, port=1, grid=1, ruler=1, show=0).get(cmd)
    if at is not None:
        rest[at] = os.path.abspath(rest[at])
    globals()[cmd](rest, given)
