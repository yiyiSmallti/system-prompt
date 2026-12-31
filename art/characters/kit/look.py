"""三渲二预览：和游戏里的 Toon.shader 同一套思路（两段平涂 + 硬边 + 反壳描边），只在 Blender 里看效果用。

坐标约定：人物面朝 -Y，左手在 +X，脚底 z=0，单位米。
"""
import math
import os

import bpy


def srgb(hexcolor):
    """'#RRGGBB' -> Blender 线性颜色 (r, g, b, 1)。"""
    h = hexcolor.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (*out, 1.0)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _ink.clear(), _skin.clear()
    import splat
    splat.WORN.clear()
    s = bpy.context.scene
    s.render.engine = "BLENDER_EEVEE"
    s.view_settings.view_transform = "Standard"
    s.view_settings.look = "None"
    s.render.film_transparent = False
    s.render.image_settings.file_format = "PNG"
    s.eevee.taa_render_samples = 24
    w = bpy.data.worlds.new("World")
    s.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = srgb("#EDEFF4")
    w.node_tree.nodes["Background"].inputs[1].default_value = 1.0
    return s


def toon(name, base, shade, image=None, edge=0.5, soft=0.015, alpha=False, vcol=None, light_dir=None, cut=False, under=None, cloth=None):
    """两段平涂材质。base / shade 是 sRGB 十六进制；image 给了就用贴图乘。
    cut：镂空（发片），透明的地方整个不画，背过去的面法线也不翻；under：被别的头发压住的地方（顶点属性 sunk 0..1）再乘上这个颜色，一蓬头发的里面（顶点属性 inner 0..1）只有从背面看见时才乘。"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.name, dot.operation = "key", "DOT_PRODUCT"
    d = light_dir or (0.42, -0.62, 0.66)
    n = math.sqrt(sum(c * c for c in d))
    dot.inputs[1].default_value = tuple(c / n for c in d)
    nt.links.new(geo.outputs["Normal"], dot.inputs[0])
    ramp = nt.nodes.new("ShaderNodeMapRange")
    ramp.interpolation_type = "SMOOTHSTEP"
    ramp.inputs["From Min"].default_value = (edge - 0.5) * 2 - soft
    ramp.inputs["From Max"].default_value = (edge - 0.5) * 2 + soft
    nt.links.new(dot.outputs["Value"], ramp.inputs["Value"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = srgb(shade)
    mix.inputs["B"].default_value = srgb(base)
    nt.links.new(ramp.outputs["Result"], mix.inputs["Factor"])
    color = mix.outputs["Result"]
    if image is not None:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = image
        mul = nt.nodes.new("ShaderNodeMix")
        mul.data_type = "RGBA"
        mul.blend_type = "MULTIPLY"
        mul.inputs["Factor"].default_value = 1.0
        nt.links.new(color, mul.inputs["A"])
        nt.links.new(tex.outputs["Color"], mul.inputs["B"])
        color = mul.outputs["Result"]
        if cloth and (cloth.sheer or cloth.weave or cloth.sheen):
            color = _fabric(nt, cloth, tex, mul, geo, dot, ramp)
    if under:
        sunk, low = nt.nodes.new("ShaderNodeAttribute"), nt.nodes.new("ShaderNodeMix")
        sunk.attribute_name, low.data_type, low.blend_type = "sunk", "RGBA", "MULTIPLY"
        low.inputs["B"].default_value = srgb(under)
        inner, back, deep = nt.nodes.new("ShaderNodeAttribute"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
        inner.attribute_name, back.operation, deep.operation = "inner", "MULTIPLY", "MAXIMUM"
        nt.links.new(inner.outputs["Fac"], back.inputs[0])
        nt.links.new(geo.outputs["Backfacing"], back.inputs[1])
        nt.links.new(back.outputs[0], deep.inputs[0])
        nt.links.new(sunk.outputs["Fac"], deep.inputs[1])
        nt.links.new(deep.outputs[0], low.inputs["Factor"])
        nt.links.new(color, low.inputs["A"])
        color = low.outputs["Result"]
    nt.links.new(color, em.inputs["Color"])
    if cut and image is not None:
        side, un = nt.nodes.new("ShaderNodeMapRange"), nt.nodes.new("ShaderNodeVectorMath")
        un.name, un.operation = "unflip", "SCALE"
        side.inputs["To Min"].default_value, side.inputs["To Max"].default_value = 1, -1
        nt.links.new(geo.outputs["Backfacing"], side.inputs["Value"])
        nt.links.new(geo.outputs["Normal"], un.inputs[0])
        nt.links.new(side.outputs["Result"], un.inputs["Scale"])
        nt.links.new(un.outputs[0], dot.inputs[0])
        _clip(nt, tex, em, out)
        m["cut"] = image.name
        m.surface_render_method = "DITHERED"
    elif alpha and image is not None:
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        ms = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(tex.outputs["Alpha"], ms.inputs["Fac"])
        nt.links.new(tr.outputs[0], ms.inputs[1])
        nt.links.new(em.outputs[0], ms.inputs[2])
        nt.links.new(ms.outputs[0], out.inputs["Surface"])
    else:
        nt.links.new(em.outputs[0], out.inputs["Surface"])
    m["base"] = base
    m["shade"] = shade
    return m


def _fabric(nt, c, tex, mul, geo, dot, ramp):
    """料子：薄的按看过去的角度透出底下的颜色，织纹按实际尺寸铺，顺着纱的反光跟着镜头走。混色都在 sRGB 里做，和游戏一样。返回颜色的输出口。"""
    def node(kind, op, *a, out=0, **kw):
        n = nt.nodes.new("ShaderNode" + kind)
        if op:
            n.operation = op
        for k, x in kw.items():
            setattr(n, k, x)
        for i, x in enumerate(a):
            if hasattr(x, "links"):
                nt.links.new(x, n.inputs[i])
            elif x is not None:
                n.inputs[i].default_value = x
        return n.outputs[out]
    M = lambda op, *a, **kw: node("Math", op, *a, **kw)
    V = lambda op, *a, **kw: node("VectorMath", op, *a, **kw)
    gamma = lambda x, g: node("Gamma", None, x, g)
    raw = lambda h: tuple(int(h.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4))
    N, I = geo.outputs["Normal"], geo.outputs["Incoming"]
    if c.sheer:
        tex.image.alpha_mode = "CHANNEL_PACKED"
        face = M("ABSOLUTE", V("DOT_PRODUCT", N, I, out="Value"))
        through = M("POWER", tex.outputs["Alpha"], M("DIVIDE", 1.0, M("MAXIMUM", face, .12)))
        own = V("SCALE", gamma(tex.outputs["Color"], 1 / 2.2))
        nt.links.new(M("SUBTRACT", 1.0, through), own.node.inputs["Scale"])
        leg = V("SCALE", raw(c.sheer))
        nt.links.new(through, leg.node.inputs["Scale"])
        nt.links.new(gamma(V("ADD", own, leg), 2.2), mul.inputs["B"])
    color = gamma(mul.outputs["Result"], 1 / 2.2)
    if c.weave and c.grain:
        import weave
        uv = nt.nodes.new("ShaderNodeUVMap")
        uv.uv_map = "cloth"
        big = V("SCALE", uv.outputs[0])
        big.node.inputs["Scale"].default_value = 1 / (c.pitch * weave.THREADS)
        im = bpy.data.images.load(weave.tile(c.weave), check_existing=True)
        im.colorspace_settings.name = "Non-Color"
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = im
        nt.links.new(big, t.inputs[0])
        k = V("SCALE", color)
        nt.links.new(M("ADD", 1 - c.grain, M("MULTIPLY", t.outputs["Color"], 2 * c.grain)), k.node.inputs["Scale"])
        color = k
    if c.sheen:
        hue, k, narrow = c.sheen
        t = nt.nodes.new("ShaderNodeTangent")
        t.direction_type, t.uv_map = "UV_MAP", "cloth"
        t = t.outputs[0] if c.along == "x" else V("CROSS_PRODUCT", N, t.outputs[0])
        L = nt.nodes.new("ShaderNodeVectorMath")
        L.name, L.operation = "key2", "ADD"
        L.inputs[1].default_value = dot.inputs[1].default_value
        two = V("SCALE", I)
        two.node.inputs["Scale"].default_value = 2.0
        nt.links.new(two, L.inputs[0])
        h = V("NORMALIZE", L.outputs[0])
        s = V("DOT_PRODUCT", t, h, out="Value")
        line = M("POWER", M("MAXIMUM", M("SUBTRACT", 1.0, M("MULTIPLY", s, s)), 0.0), float(narrow))
        front = nt.nodes.new("ShaderNodeMapRange")
        front.interpolation_type = "SMOOTHSTEP"
        front.inputs["From Min"].default_value, front.inputs["From Max"].default_value = .35, .95
        nt.links.new(V("DOT_PRODUCT", N, h, out="Value"), front.inputs["Value"])
        at = nt.nodes.new("ShaderNodeAttribute")
        at.attribute_name = "gloss"
        amount = M("MULTIPLY", M("MULTIPLY", line, front.outputs["Result"]), M("MULTIPLY", at.outputs["Fac"], M("MULTIPLY_ADD", ramp.outputs["Result"], .6 * k, .4 * k)))
        add = V("SCALE", raw(hue))
        nt.links.new(amount, add.node.inputs["Scale"])
        color = V("ADD", color, add)
    return gamma(color, 2.2)


def _clip(nt, tex, em, out):
    """贴图透明过半的地方整个不画；正好侧着对镜头的面（四度以内）也不画，不然一片头发会缩成一根细丝。"""
    on, thin, both, tr, ms = (nt.nodes.new("ShaderNode" + k) for k in ("Math", "Math", "Math", "BsdfTransparent", "MixShader"))
    on.operation, thin.operation, both.operation = "GREATER_THAN", "GREATER_THAN", "MULTIPLY"
    on.inputs[1].default_value, thin.inputs[1].default_value = .5, .07
    geo, face, size = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeMath")
    face.operation, size.operation = "DOT_PRODUCT", "ABSOLUTE"
    nt.links.new(geo.outputs["True Normal"], face.inputs[0])
    nt.links.new(geo.outputs["Incoming"], face.inputs[1])
    nt.links.new(face.outputs["Value"], size.inputs[0])
    nt.links.new(size.outputs[0], thin.inputs[0])
    nt.links.new(tex.outputs["Alpha"], on.inputs[0])
    nt.links.new(on.outputs[0], both.inputs[0])
    nt.links.new(thin.outputs[0], both.inputs[1])
    nt.links.new(both.outputs[0], ms.inputs["Fac"])
    nt.links.new(tr.outputs[0], ms.inputs[1])
    nt.links.new(em.outputs[0], ms.inputs[2])
    nt.links.new(ms.outputs[0], out.inputs["Surface"])


def flat(name, color):
    return toon(name, color, color)


def clay(name="clay"):
    """白模材质，只看形体。"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = srgb("#C9C4BE")
    b.inputs["Roughness"].default_value = 0.75
    b.inputs["Specular IOR Level"].default_value = 0.2
    return m


_ink = {}


def ink(color="#2A2230", image=None):
    """描边的墨。image 给镂空材质的贴图名：墨壳照着透明的地方一起剪掉。"""
    k = (color, image)
    if k not in _ink or _ink[k].name not in bpy.data.materials:
        m = flat("ink_" + color.lstrip("#"), color)
        if image:
            nt = m.node_tree
            tex = nt.nodes.new("ShaderNodeTexImage")
            tex.image = bpy.data.images[image]
            _clip(nt, tex, *(next(n for n in nt.nodes if n.type == t) for t in ("EMISSION", "OUTPUT_MATERIAL")))
            m.surface_render_method = "DITHERED"
        m.use_backface_culling = True
        _ink[k] = m
    return _ink[k]


def outline(ob, width=0.0011, color="#2A2230", vgroup=None):
    """反壳描边：Solidify 往外翻一层、法线朝里、背面剔除。厚度取正才是布面不动、墨壳往外；取负会把布面压进去，接缝处裂出细线。"""
    slots = list(ob.data.materials)
    for m in slots or [None]:
        ob.data.materials.append(ink(color, m.get("cut") if m else None))
    mod = ob.modifiers.new("ink", "SOLIDIFY")
    mod.thickness = width
    mod.offset = 1.0
    mod.use_flip_normals = True
    mod.use_rim = False
    mod.material_offset = max(len(slots), 1)
    if vgroup:
        mod.vertex_group = vgroup
    return mod


_skin = {}


def game_normals(obs, arm):
    """摆好姿势、出图之前调：照游戏的做法，用骨头矩阵直接转每个角的法线，给 toon() 的明暗用。
    Blender 变形之后，自定义法线会跟着网格的弯折重算，袖窿、下摆这些地方会冒出游戏里没有的硬边暗块。"""
    import numpy as np
    for m in bpy.data.materials:                             # 材质里取法线的地方，换成先看有没有 gn
        nt = m.node_tree if m.use_nodes else None
        for l in [l for l in nt.links if l.from_node.type == "NEW_GEOMETRY" and l.from_socket.name == "Normal"] if nt and "gn" not in nt.nodes else ():
            att, long, on, mix = [nt.nodes.new("ShaderNode" + k) for k in ("Attribute", "VectorMath", "Math", "Mix")]
            att.name, att.attribute_name = "gn", "gn"
            long.operation, on.operation, mix.data_type = "LENGTH", "GREATER_THAN", "VECTOR"
            on.inputs[1].default_value = .5
            old, to = l.from_socket, l.to_socket
            if l.to_node.name == "unflip":                                    # 发片背面不翻法线：gn 本来就不翻，接在翻回来之后
                old, to = l.to_node.outputs[0], l.to_node.outputs[0].links[0].to_socket
            nt.links.new(att.outputs["Vector"], long.inputs[0])
            nt.links.new(long.outputs["Value"], on.inputs[0])
            nt.links.new(on.outputs["Value"], mix.inputs["Factor"])
            v = [i for i in mix.inputs if i.type == "VECTOR" and i.name in "AB"]
            nt.links.new(old, v[0])
            nt.links.new(att.outputs["Vector"], v[1])
            nt.links.new([o for o in mix.outputs if o.type == "VECTOR"][0], to)
    for ob in obs:
        me = ob.data
        if ob.name not in _skin:
            n = np.empty(len(me.loops) * 3, "f4")
            me.corner_normals.foreach_get("vector", n)
            vi = np.empty(len(me.loops), "i4")
            me.loops.foreach_get("vertex_index", vi)
            w = np.zeros((len(me.vertices), len(ob.vertex_groups)), "f4")
            for v in me.vertices:
                for g in v.groups:
                    w[v.index, g.group] = g.weight
            _skin[ob.name] = n.reshape(-1, 3), (w / np.maximum(w.sum(1, keepdims=True), 1e-9))[vi], [g.name for g in ob.vertex_groups]
        n, w, names = _skin[ob.name]
        turn = np.stack([np.array((arm.pose.bones[k].matrix @ arm.data.bones[k].matrix_local.inverted()).to_3x3()) if k in arm.pose.bones else np.eye(3) for k in names])
        q = np.einsum("nb,bij,nj->ni", w, turn, n, optimize=True)
        q /= np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-9)
        at = me.attributes.get("gn") or me.attributes.new("gn", "FLOAT_VECTOR", "CORNER")
        at.data.foreach_set("vector", q.astype("f4").ravel())
        me.update()


def camera(name, target, dist, yaw=0.0, pitch=0.0, height=None, ortho=None, lens=85):
    """yaw 0 是正面；正 yaw 往人物左侧（+X）绕。ortho 给正交宽高（米）。"""
    cam = bpy.data.cameras.new(name)
    ob = bpy.data.objects.new(name, cam)
    bpy.context.scene.collection.objects.link(ob)
    y, p = math.radians(yaw), math.radians(pitch)
    d = (math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p))
    ob.location = tuple(t + dist * c for t, c in zip(target, d))
    from mathutils import Vector
    ob.rotation_euler = (Vector(target) - ob.location).to_track_quat("-Z", "Y").to_euler()
    cam.clip_start = 0.01
    if ortho:
        cam.type = "ORTHO"
        cam.ortho_scale = ortho
    else:
        cam.lens = lens
    return ob


def aim(yaw):
    """主光跟着镜头绕到 yaw 那一侧：和设定图并排比的时候用。设定图的光总在脸朝着的那一侧：正面、右面从镜头右上来，左面从镜头左上来。"""
    a = math.radians(yaw)
    flip = -1 if 0 < yaw % 360 < 180 else 1
    for m in bpy.data.materials:
        k = m.node_tree.nodes.get("key") if m.use_nodes else None
        if k:
            x, y, z = m["key"] = tuple(m.get("key", k.inputs[1].default_value))
            x *= flip
            k.inputs[1].default_value = (x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), z)
            if "key2" in m.node_tree.nodes:
                m.node_tree.nodes["key2"].inputs[1].default_value = k.inputs[1].default_value


def ahead(cam):
    """材质的 near：这些部件顺着视线朝镜头挪近一点，画面上的位置大小不变，只是盖住了别的东西。返回 (临时物体, 先藏起来的原件)。"""
    import numpy as np
    deps, made, hid = bpy.context.evaluated_depsgraph_get(), [], []
    at, back = np.array(cam.matrix_world.translation), np.array(cam.matrix_world.to_3x3().col[2])
    for ob in [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.hide_render]:
        near = max([m.get("near", 0) for m in ob.data.materials if m], default=0)
        if not near:
            continue
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(deps), depsgraph=deps)
        v, n = np.empty(len(me.vertices) * 3, "f4"), np.empty(len(me.loops) * 3, "f4")
        me.vertices.foreach_get("co", v), me.corner_normals.foreach_get("vector", n)
        M = np.array(ob.matrix_world)
        v = np.c_[v.reshape(-1, 3), np.ones(len(v) // 3)] @ M.T[:, :3]
        to = np.broadcast_to(back, v.shape) if cam.data.type == "ORTHO" else (at - v) / np.linalg.norm(at - v, axis=1, keepdims=True)
        push = np.zeros(len(v))                                                 # 只挪这种材质的面，同一个物体里的衣服不跟着挪
        for f in me.polygons:
            m = ob.data.materials[f.material_index]
            push[list(f.vertices)] = np.maximum(push[list(f.vertices)], m.get("near", 0) if m else 0)
        me.vertices.foreach_set("co", (v + to * push[:, None]).astype("f4").ravel())
        me.normals_split_custom_set((n.reshape(-1, 3) @ M[:3, :3].T).tolist())
        q = bpy.data.objects.new("ahead", me)
        bpy.context.scene.collection.objects.link(q)
        ob.hide_render = True
        made.append(q), hid.append(ob)
    return made, hid


def peek(cam, near=.055):
    """眉毛、睫毛被头发挡住的地方照游戏里那样淡淡透出来：把它们朝镜头挪五厘米半再画一遍，材质的 through 是透出几成；脸转开就淡掉。返回临时物体，出完图删。"""
    import bmesh
    import numpy as np
    deps, made = bpy.context.evaluated_depsgraph_get(), []
    at, back = np.array(cam.matrix_world.translation), np.array(cam.matrix_world.to_3x3().col[2])
    for ob in [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.hide_render]:
        slot = [i for i, m in enumerate(ob.data.materials) if m and m.get("through", 0) > 0]
        if not slot:
            continue
        arm, face = ob.find_armature(), np.array([0, -1.0, 0])
        head = next((b for b in arm.pose.bones if b.name.endswith("Head")), None) if arm else None
        if head:
            face = np.array((arm.matrix_world @ head.matrix @ head.bone.matrix_local.inverted()).to_3x3()) @ face
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(deps), depsgraph=deps)
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index not in slot], context="FACES")
        bm.to_mesh(me), bm.free()
        v = np.empty(len(me.vertices) * 3, "f4")
        me.vertices.foreach_get("co", v)
        v = np.c_[v.reshape(-1, 3), np.ones(len(v) // 3)] @ np.array(ob.matrix_world).T[:, :3]
        to = np.broadcast_to(back, v.shape) if cam.data.type == "ORTHO" else (at - v) / np.linalg.norm(at - v, axis=1, keepdims=True)
        t = np.clip((float((to @ face).mean()) - .35) / .30, 0, 1)
        me.vertices.foreach_set("co", (v + to * near).astype("f4").ravel())
        for i in slot:
            m = ob.data.materials[i].copy()
            nt = m.node_tree
            out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
            tr, ms, was = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader"), out.inputs["Surface"].links[0].from_socket
            ms.inputs["Fac"].default_value = m["through"] * t * t * (3 - 2 * t)
            nt.links.new(tr.outputs[0], ms.inputs[1]), nt.links.new(was, ms.inputs[2]), nt.links.new(ms.outputs[0], out.inputs["Surface"])
            m.surface_render_method, me.materials[i] = "BLENDED", m
        q = bpy.data.objects.new("peek", me)
        bpy.context.scene.collection.objects.link(q)
        made.append(q)
    return made


def shoot(cam, path, w=900, h=900, samples=None):
    import splat
    s = bpy.context.scene
    bpy.context.view_layer.update()
    s.camera = cam
    s.render.resolution_x, s.render.resolution_y = w, h
    s.render.resolution_percentage = 100
    over = splat.draw(cam)
    more, hid = ahead(cam)
    over += more + peek(cam)
    if samples:
        s.eevee.taa_render_samples = samples
    s.render.filepath = path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.render.render(write_still=True)
    for ob in hid:
        ob.hide_render = False
    for q in over:
        me = q.data
        mats = [m for m in me.materials if m and m.users == 1]
        bpy.data.objects.remove(q), bpy.data.meshes.remove(me)
        for m in mats:
            bpy.data.materials.remove(m)
    return path


def sheet(paths, out, cols=None, bg="white", scale=1.0):
    from PIL import Image
    ims = [Image.open(p).convert("RGB") for p in paths]
    if scale != 1.0:
        ims = [i.resize((int(i.width * scale), int(i.height * scale)), Image.LANCZOS) for i in ims]
    cols = cols or len(ims)
    rows = -(-len(ims) // cols)
    w, h = max(i.width for i in ims), max(i.height for i in ims)
    s = Image.new("RGB", (w * cols, h * rows), bg)
    for n, i in enumerate(ims):
        s.paste(i, ((n % cols) * w, (n // cols) * h))
    s.save(out, quality=92)
    return out


def sun(strength=2.5, rot=(math.radians(50), 0, math.radians(30))):
    l = bpy.data.lights.new("sun", "SUN")
    l.energy = strength
    ob = bpy.data.objects.new("sun", l)
    ob.rotation_euler = rot
    bpy.context.scene.collection.objects.link(ob)
    return ob
