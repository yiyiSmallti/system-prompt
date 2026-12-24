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


def toon(name, base, shade, image=None, edge=0.5, soft=0.015, alpha=False, vcol=None, light_dir=None):
    """两段平涂材质。base / shade 是 sRGB 十六进制；image 给了就用贴图乘。"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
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
    nt.links.new(color, em.inputs["Color"])
    if alpha and image is not None:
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


def ink(color="#2A2230"):
    if color not in _ink or _ink[color].name not in bpy.data.materials:
        m = flat("ink_" + color.lstrip("#"), color)
        m.use_backface_culling = True
        _ink[color] = m
    return _ink[color]


def outline(ob, width=0.0011, color="#2A2230", vgroup=None):
    """反壳描边：Solidify 往外翻一层、法线朝里、背面剔除。厚度取正才是布面不动、墨壳往外；取负会把布面压进去，接缝处裂出细线。"""
    ob.data.materials.append(ink(color))
    mod = ob.modifiers.new("ink", "SOLIDIFY")
    mod.thickness = width
    mod.offset = 1.0
    mod.use_flip_normals = True
    mod.use_rim = False
    mod.material_offset = len(ob.data.materials) - 1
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


def shoot(cam, path, w=900, h=900, samples=None):
    s = bpy.context.scene
    s.camera = cam
    s.render.resolution_x, s.render.resolution_y = w, h
    s.render.resolution_percentage = 100
    if samples:
        s.eevee.taa_render_samples = samples
    s.render.filepath = path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.render.render(write_still=True)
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
