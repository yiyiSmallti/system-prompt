"""看片子：把动作放到导出的人身上，用 Blender 的 Workbench 出联系表和视频。只是给人看姿势和节奏用的，颜色线条不算数。
人从环境变量 SP_PEOPLE（冒号隔开的几个文件夹，里面是 <look>/<look>.fbx）里找，默认是游戏的 Resources/World/People；道具从 SP_SETS（场景组的 World 文件夹的上一级）里找。"""
import glob, json, math, os, subprocess, tempfile
from dataclasses import replace
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from PIL import Image, ImageDraw, ImageFont
from .skel import *
from .cloth import Cloth
from .props import find

HERE = Path(__file__).resolve().parents[1]
CACHE = Path(os.environ.get("SP_MOTION_CACHE", HERE / ".cache"))
PEOPLE = os.environ.get("SP_PEOPLE", str(HERE.parents[1] / "game/Assets/SystemPrompt/Resources/World/People")).split(":")
M = np.array(((-1, 0, 0), (0, 0, -1), (0, 1, 0)), float)      # Unity → Blender
def B(v): return Vector((-v[0], -v[2], v[1]))
def mat(q):
    x, y, z, w = q
    R = np.array(((1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)), (2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)), (2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y))))
    return M @ R @ M.T
PRE = "mixamorig:"
VIEWS = dict(q=(32, 8), w=(-32, 8), f=(0, 4), s=(90, 3), r=(-90, 3), b=(180, 4), t=(0, 80), k=(145, 10))
WORN = dict(chest="UpperChest", hips="Hips")          # 不拿在手里、挂在身上的：吉他、背包
PHONES = ("phone_case_a", "phone_case_b", "phone_case_c")
def phone_of(look): return "phone_player" if look.startswith("player_") else PHONES[sum(map(ord, look)) % 3]      # 同 FigureMotions.cs 的 PhoneOf
def quiet(f):
    """Blender 每渲一张都打一行字，挡掉。"""
    old, null = os.dup(1), os.open(os.devnull, os.O_WRONLY); os.dup2(null, 1)
    try: return f()
    finally: os.dup2(old, 1); os.close(old); os.close(null)


def folder(look):
    for p in PEOPLE:
        if (Path(p) / look / f"{look}.fbx").exists(): return Path(p) / look
    raise SystemExit(f"没有「{look}」这个人；有：{sorted({Path(f).parent.name for p in PEOPLE for f in glob.glob(p + '/*/*.fbx')})}")


def paint(m, tex, color, solid=False, clear=False):          # solid：引擎里不看贴图的透明度，这里也不看；clear：玻璃，画成没有
    m.use_nodes = True; c = [((int(color[i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5)]; m.diffuse_color = (*c, 1)
    t = m.node_tree; t.nodes.clear()
    if tex and Path(tex).exists():
        n = t.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(str(tex), check_existing=True); n.image.alpha_mode = "NONE" if solid else "STRAIGHT"; t.nodes.active = n; return
    # 没有贴图的给一张单色小图，Workbench 的贴图模式才有颜色
    k = "clear" if clear else "flat" + color; im = bpy.data.images.get(k) or bpy.data.images.new(k, 4, 4, alpha=True); im.generated_color = (*[int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)], 0 if clear else 1); n = t.nodes.new("ShaderNodeTexImage"); n.image = im; t.nodes.active = n


def prepare(look):
    """第一次用某个人：读 FBX，只留近处那几张网格，存成 .blend；顺便写出 T 姿的关节位置。"""
    src = folder(look); fbx = src / f"{look}.fbx"; blend = CACHE / f"{look}.blend"; bones = CACHE / f"{look}.json"; J = json.loads((src / f"{look}.json").read_text())
    if blend.exists() and bones.exists() and blend.stat().st_mtime > fbx.stat().st_mtime: return blend, bones, J
    CACHE.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=str(fbx), use_custom_normals=True)
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); arm.name = "who"; mats = {m["name"]: m for m in J["materials"]}
    for o in list(bpy.data.objects):
        if o.type != "MESH": continue
        if o.name.startswith(("Body_L1", "Body_L2")): bpy.data.objects.remove(o); continue
        for m in o.data.materials:
            q = mats.get(m.name.split(".")[0], {}); t = q.get("tex"); paint(m, src / "tex" / f"{t}.png" if t else None, q.get("base", "#CCCCCC"), q.get("blend") == "opaque")
    rest = {b: [round(float(v), 5) for v in (lambda p: (-p[0], p[2], -p[1]))(arm.matrix_world @ arm.data.bones[PRE + r].head_local)] for b, r in RIG.items()}
    back = {PRE + r: b for b, r in RIG.items()}
    balls = [dict(bone=back[c["bone"]], a=c["world"], b=c["to"] or c["world"], r=c["radius"]) for c in J.get("colliders", []) if c["bone"] in back]
    bones.write_text(json.dumps(dict(look=look, sex=J["sex"], height=J["height"], rest=rest, colliders=balls)))
    tmp = blend.with_suffix(f".{os.getpid()}.blend"); quiet(lambda: (bpy.ops.file.pack_all(), bpy.ops.wm.save_as_mainfile(filepath=str(tmp), compress=False))); os.replace(tmp, blend)
    return blend, bones, J


def body(look): return Body.load(prepare(look)[1])


class Stage:
    def __init__(self, look, size=(230, 380), on=(), held=(), face="", lie=False):
        blend, bones, self.J = prepare(look); bpy.ops.wm.open_mainfile(filepath=str(blend)); self.body = Body.load(bones); self.arm = bpy.data.objects["who"]; self.W, self.H = size
        for pb in self.arm.pose.bones: pb.rotation_mode = "QUATERNION"
        self.restm = {b.name: np.array(b.matrix_local.to_3x3()) for b in self.arm.data.bones}; self.order = [b.name for b in self.arm.data.bones]; self.up = {b.name: b.parent.name if b.parent else None for b in self.arm.data.bones}
        self.chains = self._chains(); sc = bpy.context.scene; r = sc.render; r.engine = "BLENDER_WORKBENCH"; r.resolution_x, r.resolution_y, r.resolution_percentage = *size, 100; r.image_settings.file_format = "PNG"
        sh = sc.display.shading; sh.light = "STUDIO"; sh.studio_light = "paint.sl"; sh.color_type = "TEXTURE"; sh.show_object_outline = True; sh.object_outline_color = (.15, .13, .2); sh.show_cavity = True; sh.cavity_type = "SCREEN"; sc.display.render_aa = "5"; sc.view_settings.exposure = .35
        sc.view_settings.view_transform = "Standard"; w = bpy.data.worlds.new("w"); w.color = (.86, .88, .93); sc.world = w
        cam = bpy.data.cameras.new("c"); self.cam = bpy.data.objects.new("c", cam); sc.collection.objects.link(self.cam); sc.camera = self.cam; self.tall = self.body.height
        self.top = .71 if "desk" in on else .90 if "counter" in on else None; self.lie = lie; self.seat = 0 if lie else .43 * self.body.size if any(k in on for k in ("chair", "stool", "step")) else None; self.cloth = Cloth(self.arm, self.J, self.body)
        palm = [np.array(self.arm.matrix_world @ self.arm.data.bones[PRE + n].head_local) for n in ("RightHand", "RightHandMiddle1")]; self.grasp = (float(np.linalg.norm(palm[1] - palm[0])) - .0745) / .0139      # 手有多大，同 PersonModel.cs 的 Grasp
        self._furniture(on); self.things = [(self._thing(h), h) for h in held]; self.express(face)

    def express(self, name):
        f = next((f for f in self.J.get("faces", []) if f["name"] == name), None); o = bpy.data.objects.get("Face")
        if name and f is None: raise SystemExit(f"没有表情「{name}」；有：{' '.join(f['name'] for f in self.J.get('faces', []))}")
        if o is None or o.data.shape_keys is None: return
        for k in o.data.shape_keys.key_blocks: k.value = 0
        for k, w in zip(f["keys"], f["weights"]) if f else ():
            b = o.data.shape_keys.key_blocks.get(k)
            if b: b.value = w / 100 if w > 1.5 else w

    def _chains(self):
        """头发、尾巴、飘带这些链子的根。引擎里有弹簧管着，这里只摆个大概，保持竖直往下；裙子、外套下摆由 cloth.py 算。"""
        base = {PRE + r for r in RIG.values()}
        return {n for n in self.order if n not in base and self.up[n] in base and not n.startswith(PRE)}

    def _box(self, *box, color=None):
        k = self.body.size; x0, x1, y0, y1, z0, z1 = (v * k for v in box[:6]); color = color or box[6]; bpy.ops.mesh.primitive_cube_add(size=1, location=B(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))); o = bpy.context.object; o.scale = (x1 - x0, z1 - z0, y1 - y0); m = bpy.data.materials.new("box"); paint(m, None, color); o.data.materials.append(m); return o

    def _furniture(self, on):
        lie = "bed" in on; self.screens = []
        top = -.60 if lie else 0; k = self.body.size; wide = lie or any(n in on for n in ("mat", "step", "wall", "board"))      # 地是个圆台子：方板的边从斜前方看是斜的，人像站在坡上
        r = (1.6 if wide else .50) * k; bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=r, depth=.02 * k, location=B((0, (top - .01) * k, 0))); m = bpy.data.materials.new("floor"); paint(m, None, "#C9CEDC"); self.floor = bpy.context.object; self.floor["wide"] = r; self.floor.data.materials.append(m)
        if "mat" in on: self._box(-.8, .8, 0, .004, -1.2, 1.2, "#B9D3B4")
        if "bed" in on: self._box(-.5, .5, -.6, 0, -1.05, 1.05, "#DDE3F2")
        if "chair" in on:
            self._box(-.2, .2, .40, .43, -.2, .2, "#C89A6A"); self._box(-.19, .19, .62, .84, -.24, -.21, "#C89A6A")
            for x in (-.18, .16):
                for z in (-.19, .17): self._box(x, x + .02, 0, .40, z, z + .02, "#8A93A8")
        if "stool" in on: self._box(-.17, .17, .40, .43, -.17, .17, "#C89A6A")
        if "step" in on: self._box(-.6, .6, 0, .43, -.35, .22, "#BFC4D2")
        if "desk" in on:
            self._box(-.33, .33, .68, .71, .25, .70, "#C89A6A")
            for x in (-.31, .29): self._box(x, x + .02, 0, .68, .66, .68, "#8A93A8")
        if "counter" in on: self._box(-.7, .7, .0, .90, .30, .75, "#C7B299")
        if "wheel" in on:                                     # 车里的方向盘：座位上方 0.385、身前 0.40，直径 0.38，往后仰 27 度
            bpy.ops.mesh.primitive_torus_add(major_radius=.178 * k, minor_radius=.014 * k, location=B((0, .815 * k, .40 * k)), rotation=B((0, math.sin(math.radians(27)), -math.cos(math.radians(27)))).to_track_quat("Z", "Y").to_euler()); m = bpy.data.materials.new("wheel"); paint(m, None, "#4A5068"); bpy.context.object.data.materials.append(m)
        if "rail" in on: self._box(-.9, .9, 1.02, 1.06, .30, .34, "#8A93A8")
        if "sill" in on: self._box(-.9, .9, .745, .777, .385, .62, "#D8D2C6")      # 学生会的窗台
        if "wall" in on: self._box(-1.2, 1.2, 0, 2.2, -.24, -.20, "#D8D2C6")
        if "board" in on: self._box(-1.2, 1.2, .95, 2.05, .46, .50, "#3E7A66"); self.screens.append(bpy.context.object)      # 从正面看会挡住人，那几个角度不画

    def _thing(self, h):
        if h.hand == "desk" and self.top is None: raise SystemExit(f"{h.id} 要摆在桌上，on 里没有 desk 也没有 counter")
        name = phone_of(self.body.look) if h.id == "phone" else h.id; d = find(name)[0]; spec = json.loads((d / "materials.json").read_text()); old = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=str(d / f"{name}.fbx"), use_custom_normals=True); new = [o for o in bpy.data.objects if o not in old]
        top = bpy.data.objects.new("held_" + h.id, None); bpy.context.scene.collection.objects.link(top)
        for o in new:
            if o.type == "MESH":
                for m in o.data.materials: q = spec.get(m.name.split(".")[0], {}); paint(m, d / "tex" / q["tex"] if q.get("tex") else None, q.get("color", "#CCCCCC"), clear=q.get("kind") == "glass")
            if o.parent is None:
                w = o.matrix_world.copy(); o.parent = top; o.matrix_world = w
        return top

    def put(self, T, hips, fingers, at, t=0, cloth=True):
        """第 t 秒的一帧摆上去。cloth=False 不算裙子，量东西在哪的时候省时间。"""
        full, pb = {}, self.arm.pose.bones; back = {PRE + r: b for b, r in RIG.items()}
        curl = {}
        for s, g in (("Left", fingers[:7]), ("Right", fingers[7:])):
            k = 1 if s == "Left" else -1
            for i, f in enumerate(("Index", "Middle", "Ring", "Pinky")):
                c = g[i]; sp = g[6] * (12, 3, -5, -14)[i] * k
                for j, a in ((1, 85), (2, 100), (3, 62)): curl[PRE + f"{s}Hand{f}{j}"] = mul(about(sp if j == 1 else 0, Y), about(k * c * a, Z))
            for j, a in ((1, 0), (2, 38), (3, 48)): curl[PRE + f"{s}HandThumb{j}"] = mul(about(k * (-28 * (1 - g[5]) if j == 1 else 0), Z), mul(about(-k * ((18 * g[5]) if j == 1 else a * g[4]), Y), about(k * (24 * g[5] if j == 1 else 0), Z)))
        sway = self.cloth.settle(T, at, self.seat, lying=self.lie) if cloth else {}
        for n in self.order:
            p = self.up[n]; P = full[p] if p else ONE
            if n in back: Q = T[back[n]]
            elif n in curl: Q = mul(P, curl[n])
            elif n in sway: Q = sway[n]
            elif n in self.chains:
                f = turn(P, Z); u = turn(P, Y); f = f if abs(f[1]) < .8 else -u if f[1] > 0 else u; Q = slerp(P, about(math.degrees(math.atan2(f[0], f[2])), Y), .85)
            else: Q = P
            full[n] = Q; R = self.restm[n]; L = R.T @ mat(mul(inv(P), Q)) @ R; pb[n].rotation_quaternion = Matrix(L.tolist()).to_quaternion()
            if n == PRE + "Hips": d = B(hips - self.body.rest["Hips"]); pb[n].location = Vector((R.T @ np.array(d)).tolist())
        self._armpits(T, at)
        for top, h in self.things:
            place = np.array(h.spot(self.body.sex, self.grasp if h.hand in ("L", "R") else None), float); big = h.scale
            if h.hand in WORN: axes = T[WORN[h.hand]]; o = at[WORN[h.hand]]; place = place * self.body.size; big *= self.body.size
            elif h.hand == "desk": axes, o, place = ONE, V(0, self.top, 0) * self.body.size, place * self.body.size
            else: s = "Left" if h.hand == "L" else "Right"; q = T[s + "Hand"]; f0 = -X if s == "Left" else X; axes = mul(q, look(-Y, f0)); o = at[s + "Hand"] + turn(q, f0 * .085 - Y * .012)
            hide = bool(h.when) and not h.when[0] <= t < h.when[1]
            for o_ in top.children_recursive: o_.hide_render = hide
            w = mul(axes, euler(*h.turn)); top.matrix_world = Matrix.Translation(B(o + turn(axes, place))) @ Matrix(mat(w).tolist()).to_4x4() @ Matrix.Scale(big, 4)
        bpy.context.view_layer.update()

    def _armpits(self, T, at):
        """腋下骨：抬手时把袖窿往肩窝里收。式子同 art/characters/kit/gusset.py 和 FigureMotor.cs。"""
        def place(torso, shoulder, along, g):
            o, d0, d = np.array(g["hem"]), np.array(g["along"]), torso.T @ along; d = d / np.linalg.norm(d); r = np.linalg.norm(o)
            far = lambda v: min(r, g["tight"] / max(math.sin(math.acos(max(-1, min(1, -v[2]))) / 2), .05)); s = min(1, 1 + (far(d) - far(d0)) / r * g["most"])
            q = Vector(d0).rotation_difference(Vector(d)); q = Quaternion().slerp(q, .5); R = torso @ np.array(q.to_matrix()); M4 = np.eye(4); M4[:3, :3] = R; M4[:3, 3] = shoulder + R @ (o * (s - 1)) - R @ np.array(g["shoulder"]); return M4
        gs = self.J.get("gussets") or []
        if not gs: return
        bpy.context.view_layer.update(); pb = self.arm.pose.bones
        for g in gs:
            s = "Left" if g["bone"].endswith("l") else "Right"; j = lambda n, get: np.array(get(PRE + s + n)); head = lambda n: self.arm.data.bones[n].head_local; now = lambda n: pb[n].matrix.to_translation()
            chest = mat(T["UpperChest"]); A, B_, A0, B0 = j("Arm", now), j("ForeArm", now), j("Arm", head), j("ForeArm", head)
            pb[g["bone"]].matrix = Matrix((place(chest, A, B_ - A, g) @ np.linalg.inv(place(np.eye(3), A0, B0 - A0, g))).tolist()) @ self.arm.data.bones[g["bone"]].matrix_local
        bpy.context.view_layer.update()

    def _way(self, az, el): a, e = math.radians(az), math.radians(el); return np.array((-math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)))

    def fit(self, F, views, focus=None, tall=None):
        """整段动作里人和手里的东西都要在画面里：装得下就用原来的取景，装不下才挪、才拉远。"""
        pts = []; step = max(1, len(F["at"]) // 24)
        for k in range(0, len(F["at"]), step):
            if F["at"][k] is None: continue
            at, T = F["at"][k], F["turns"][k]; pts += [at[b] for b in BONES] + [at["Head"] + turn(T["Head"], Y) * .24, at["LeftHand"] - turn(T["LeftHand"], X) * .18, at["RightHand"] + turn(T["RightHand"], X) * .18]
            if self.things and k % (step * 3) == 0:
                self.put(T, at["Hips"], F["fingers"][k], at, F["times"][k], cloth=False)
                for top, h in self.things:
                    if h.when and not h.when[0] <= F["times"][k] < h.when[1]: continue
                    for o in top.children_recursive:
                        if o.type == "MESH": pts += [np.array((-p.x, p.z, -p.y)) for p in (o.matrix_world @ Vector(c) for c in o.bound_box)]
        P = np.array(pts); out = float(np.hypot(P[:, 0], P[:, 2]).max()) + .15; self.floor.scale = (max(1, out / self.floor["wide"]),) * 2 + (1,)      # 走出圆台子的，把台子放大
        tall = tall or self.tall * 1.16; focus = np.array(focus if focus is not None else (0, self.tall * .5, 0), float); wide = self.W / self.H; mid = (P.min(0) + P.max(0)) / 2; need = 0; off = False
        for v in views:
            d = self._way(*VIEWS[v]); r = unit(np.cross(d, Y if abs(d[1]) < .99 else Z)); u = np.cross(r, d)
            for c, keep in ((focus, True), (mid, False)):
                q = P - c; e = max(2 * np.abs(q @ u).max() + .16, (2 * np.abs(q @ r).max() + .16) / wide)
                if keep: off |= e > tall * 1.02
                else: need = max(need, e)
        return (mid, need) if off else (focus, tall)

    def shoot(self, view="q", focus=None, tall=None):
        """view：q 斜前、w 另一边斜前、f 正面、s 从她左边看、r 从右边看、b 背后、t 从上面。focus 看哪（Unity 坐标），tall 画面高多少米。"""
        az, el = VIEWS[view]; tall = tall or self.tall * 1.16; c = np.array(focus if focus is not None else (0, self.tall * .5, 0), float)
        for o in self.screens: o.hide_render = view in "fqw"
        d = self._way(az, el); e_ = B(c + d * 6); t = B(c)
        self.cam.location = e_; self.cam.rotation_euler = (t - e_).to_track_quat("-Z", "Y").to_euler(); self.cam.data.type = "ORTHO"; self.cam.data.ortho_scale = tall * max(1, self.W / self.H); self.cam.data.clip_end = 50
        g = tempfile.mktemp(".png"); bpy.context.scene.render.filepath = g; quiet(lambda: bpy.ops.render.render(write_still=True)); im = Image.open(g).convert("RGB"); os.remove(g); return im


def _font(n):
    for f in ("/System/Library/Fonts/Hiragino Sans GB.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"):
        if os.path.exists(f): return ImageFont.truetype(f, n)
    return ImageFont.load_default()


def layered(m, F, under, body):
    """一次性动作在游戏里是叠在当时的姿势上放的：照 FigureMotor.cs 的 Act 叠一遍。under 是底下那段循环的动作。改 F，返回手里、身上露着哪些东西 [(Held, 从, 到)]。"""
    from .clip import frames
    P = frames(under, body); arms = ("Shoulder", "UpperArm", "LowerArm", "Hand"); side = lambda b: -1 if not b.endswith(arms) else 0 if b.startswith("Left") else 1
    local = lambda T: {b: T[b] if b == "Hips" else mul(inv(T[UP[b]]), T[b]) for b in BONES}; N = len(F["turns"]); L = F["length"]; first = local(next(T for T in F["turns"] if T)); same = all(bool(m["more"].get(k)) == bool(under["more"].get(k)) for k in ("seat", "lie"))
    full = frames(m, body, lambda n, *_: [(n - 1) * i // 6 for i in range(1, 6)]); uses = [any(apart(first[s + a], local(T)[s + a]) > 16 for T in full["turns"] if T for a in arms[:3]) for s in ("Left", "Right")]
    grips = [any(h.hand == s for h in m["held"]) for s in "LR"]; holds = [[h for h in under["held"] if h.hand == s] for s in "LR"]; phone = [any(h.id.startswith("phone") for h in x) for x in holds]
    from .styles import BOTH
    both = m["more"].get("both") or m["base"] in BOTH; keeps = [bool(holds[s]) and not both and not grips[s] and (not uses[s] or uses[1 - s] and not holds[1 - s] and not phone[s]) for s in (0, 1)]; takes = [not keeps[s] and (uses[s] or grips[s]) for s in (0, 1)]
    head, whole = m["more"].get("head"), not m["more"].get("upper", True) and same; part = lambda b: 1 if side(b) >= 0 or b in ("UpperChest", "Neck", "Head") else {"Spine": .4, "Chest": .7}.get(b, 0)
    for k in range(N):
        if F["turns"][k] is None: continue
        t = F["times"][k]; w = max(0, min(1, t / max(.02, m["more"].get("in_", .18)), (L - t) / max(.02, m["more"].get("out_", .3)))); w *= w * (3 - 2 * w); j = round(t * 30) % max(1, len(P["turns"]) - 1); lo, up = local(P["turns"][j]), local(F["turns"][k]); T, At = {}, {}
        for b in BONES:
            s = side(b); on = (whole or part(b) > 0) and (s < 0 or (not keeps[s] if whole else takes[s])); x = w * (1 if whole else part(b)) if on else 0
            if head: x, up[b] = (w if part(b) > 0 and s < 0 else 0), mul(mul(lo[b], inv(first[b])), up[b])
            q = slerp(lo[b], up[b], x) if x else lo[b]
            if b == "Hips": T[b] = q; At[b] = P["at"][j][b] + (F["at"][k][b] - P["at"][j][b]) * x; continue
            T[b] = mul(T[UP[b]], q); At[b] = At[UP[b]] + turn(T[UP[b]], body.rest[b] - body.rest[UP[b]])
        g = P["fingers"][j].copy()
        for s in (0, 1):
            if not head and (not keeps[s] if whole else takes[s]): g[s * 7:s * 7 + 7] += (F["fingers"][k][s * 7:s * 7 + 7] - g[s * 7:s * 7 + 7]) * w
        F["turns"][k], F["at"][k], F["fingers"][k] = T, At, g
    print(m["name"], "叠在", under["name"], "上：" + "，".join(f"{n}手{'照旧拿着东西' if keeps[s] else '归动作' if (not head and (whole or takes[s])) else '照旧'}" for s, n in enumerate("左右")) + ("，全身" if whole else ""))
    laid = any(h.hand == "desk" for h in m["held"])      # 动作自己带着桌上的东西，桌上原来的就让开
    busy = lambda h: laid if h.hand == "desk" else h.hand in ("L", "R") and not head and (not keeps["LR".index(h.hand)] if whole else takes["LR".index(h.hand)])
    return [(h, 0, .18) for h in under["held"] if busy(h)] + [(h, L - .15, 1e9) for h in under["held"] if busy(h)] + [(h, 0, 1e9) for h in under["held"] if not busy(h)] + [(h, *(h.when or (0, 1e9))) for h in m["held"]]


def sheet(m, out, n=10, views="qs", times=None, who=None, size=(230, 380), zoom=None, over=None):
    """联系表：一行一个角度，一列一个时刻。zoom："bust" 上半身、"hands" 跟着两只手、"feet" 脚。over：一次性动作叠在这段循环上看，和游戏里一样。"""
    from .clip import frames, face_at
    if size == (230, 380) and m["more"].get("lie"): size = (320, 300)
    when = lambda L, loop: times or [L * i / (n if loop else n - 1) for i in range(n)]; which = lambda t, L, N: min(N - 1, round(t / L * (N - 1)))
    want = lambda N, L, loop: [0, *range(0, N, max(1, N // 24)), *(which(t, L, N) for t in when(L, loop))]      # 只算取景和要画的那几帧
    if over: B = body(who or over["who"]); F = frames(m, B, want); shown = layered(m, F, over, B); st = Stage(who or over["who"], size, over["on"], [replace(h, when=(a, z)) for h, a, z in shown], lie=bool(over["more"].get("lie")))
    else: st = Stage(who or m["who"], size, m["on"], m["held"], lie=bool(m["more"].get("lie"))); F = frames(m, st.body, want)
    N = len(F["turns"]); L = F["length"]
    ts = when(L, F["loop"]); im = Image.new("RGB", (size[0] * len(ts), 22 + size[1] * len(views)), "white"); d = ImageDraw.Draw(im)
    lie = (over or m)["more"].get("lie"); seat = any(k in (over or m)["on"] for k in ("chair", "stool", "step")); whole = st.fit(F, views, *(((0, .2, 0), 2.1) if lie else ((0, .66, .15), 1.5) if seat else ()))
    for i, t in enumerate(ts):
        k = which(t, L, N); at = F["at"][k]; st.express(face_at(m, t)); st.put(F["turns"][k], at["Hips"], F["fingers"][k], at, t); focus, tall = whole
        if zoom == "bust": focus, tall = at["UpperChest"] + V(0, .10, .05), .85
        if zoom == "hands": focus, tall = (at["LeftHand"] + at["RightHand"]) / 2, .62
        if zoom == "feet": focus, tall = (at["LeftToes"] + at["RightToes"]) / 2 + V(0, .12, -.05), .6
        for j, v in enumerate(views): im.paste(st.shoot(v, focus, tall), (size[0] * i, 22 + size[1] * j))
        d.text((size[0] * i + 6, 2), f"{t:.2f}s", fill="#333", font=_font(15))
    im.save(out, quality=88); print(out, im.size)


def video(m, out, who=None, view="q", size=(420, 700), laps=None, fps=30):
    from .clip import frames, face_at
    st = Stage(who or m["who"], size, m["on"], m["held"], lie=bool(m["more"].get("lie"))); F = frames(m, st.body); N = len(F["turns"]); lie = m["more"].get("lie"); seat = any(k in m["on"] for k in ("chair", "stool", "step"))
    focus, tall = st.fit(F, view, *(((0, .2, 0), 2.1) if lie else ((0, .66, .15), 1.5) if seat else ()))
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{size[0]}x{size[1]}", "-r", str(fps), "-i", "-", "-pix_fmt", "yuv420p", "-crf", "20", str(out)], stdin=subprocess.PIPE)
    shots = []
    for k in range(N - (1 if F["loop"] else 0)):
        at = F["at"][k]; st.express(face_at(m, F["times"][k])); st.put(F["turns"][k], at["Hips"], F["fingers"][k], at, F["times"][k]); shots.append(st.shoot(view, focus, tall).tobytes())
    laps = laps or (max(1, round(5 / max(F["length"], .1))) if F["loop"] else 2); hold = [] if F["loop"] else [shots[-1]] * 12
    for _ in range(laps):
        for s in shots + hold: p.stdin.write(s)
    p.stdin.close(); p.wait(); print(out, N, "帧")
