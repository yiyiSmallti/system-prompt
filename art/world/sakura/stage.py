"""预览用的布景：两段平涂材质、太阳、天空、公共道具的同尺寸替身、北口外的校门剪影和街区外的浅色远景。
这里的东西只出现在 preview 图里，不进任何产物。替身的宽深高照规格里的尺寸，樱花树按冠径 6–7 米、高 6–7.5 米做。"""
import bpy, math, random, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from kit import *
import trees
from furnish import hedge_row

SUN_AZ, SUN_EL = 158., 47.              # 上午的太阳，在东南偏南：大道中间留一条亮带，朝东朝南的门面都受光


def lin(h, k=1.):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple((x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) * k for x in c) + (1.,)


# ------------------------------------------------------------------ 材质
class NT:
    def __init__(s, m):
        m.use_nodes = True
        m.cycles.emission_sampling = 'NONE'                    # 自发光只管自己亮，不当光源抽样，否则满屏噪点
        s.t = m.node_tree
        s.t.nodes.clear()

    def n(s, kind, **k):
        q = s.t.nodes.new('ShaderNode' + kind)
        for a, b in k.items():
            setattr(q, a, b)
        return q

    def l(s, a, b): s.t.links.new(a, b)

    def math(s, op, a, b=None, clamp=False):
        q = s.n('Math', operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                q.inputs[i].default_value = v
            else:
                s.l(v, q.inputs[i])
        return q.outputs[0]

    def mix(s, f, a, b, mode='MIX'):
        q = s.n('Mix', data_type='RGBA', blend_type=mode)
        for i, v in ((0, f), (6, a), (7, b)):
            if isinstance(v, (int, float, tuple)):
                q.inputs[i].default_value = v
            else:
                s.l(v, q.inputs[i])
        return q.outputs[2]


SUN_L = (math.sin(math.radians(SUN_AZ)) * math.cos(math.radians(SUN_EL)), math.cos(math.radians(SUN_AZ)) * math.cos(math.radians(SUN_EL)), math.sin(math.radians(SUN_EL)))
EDGE = .16                                                     # N·L 过了这条线算亮面


def toon(m, lit, dark, kind='opaque', alpha=None, gl_alpha=.25, glow=None, base=None, night=False, double=False, shadow=True):
    """两段平涂，Cycles 零次反弹：自发光给暗面色，漫反射给（亮 - 暗）/ N·L，乘上太阳的 N·L 正好补回亮面色，影子边是硬的。
    夜里另走一条路：分别渲底色、法线、位置、自发光四张图，灯光在图上算（见 night_mix）。"""
    q = m
    geo = q.n('NewGeometry')
    path = q.n('LightPath')
    if night:
        mode = q.n('Value')
        mode.name = 'MODE'
        P_ = q.n('VectorMath', operation='MULTIPLY_ADD')
        q.l(geo.outputs['Position'], P_.inputs[0])
        P_.inputs[1].default_value, P_.inputs[2].default_value = (1 / 800,) * 3, (.5,) * 3
        N_ = q.n('VectorMath', operation='MULTIPLY_ADD')
        nn = geo.outputs['Normal']
        if double:
            f = q.n('VectorMath', operation='SCALE')
            q.l(nn, f.inputs[0])
            q.l(q.math('SUBTRACT', 1., q.math('MULTIPLY', geo.outputs['Backfacing'], 2.)), f.inputs[3])
            nn = f.outputs[0]
        q.l(nn, N_.inputs[0])
        N_.inputs[1].default_value, N_.inputs[2].default_value = (.5,) * 3, (.5,) * 3
        acc = None
        for i, c in enumerate((base, N_.outputs[0], P_.outputs[0], glow)):
            if c is None:
                continue
            sc = q.n('VectorMath', operation='SCALE')
            if isinstance(c, tuple):
                sc.inputs[0].default_value = c[:3]
            else:
                q.l(c, sc.inputs[0])
            q.l(q.math('COMPARE', mode.outputs[0], float(i)), sc.inputs[3])
            sc.inputs[3].links[0].from_node.inputs[2].default_value = .1
            if acc is None:
                acc = sc.outputs[0]
            else:
                ad = q.n('VectorMath', operation='ADD')
                q.l(acc, ad.inputs[0])
                q.l(sc.outputs[0], ad.inputs[1])
                acc = ad.outputs[0]
        em = q.n('Emission')
        q.l(acc, em.inputs[0])
        surf = em.outputs[0]
    else:
        d = q.n('VectorMath', operation='DOT_PRODUCT')
        q.l(geo.outputs['Normal'], d.inputs[0])
        d.inputs[1].default_value = SUN_L
        sF = d.outputs['Value']
        s_ = q.math('MULTIPLY', sF, q.math('SUBTRACT', 1., q.math('MULTIPLY', geo.outputs['Backfacing'], 2.))) if double else sF
        on = q.math('GREATER_THAN', s_, EDGE)
        k = q.math('DIVIDE', on, q.math('MAXIMUM', q.math('ABSOLUTE', sF), .02))
        if kind == 'glass':                                    # 按比例叠加，不随机取舍，画面没有麻点
            em, tr, ad = q.n('Emission'), q.n('BsdfTransparent'), q.n('AddShader')
            q.l(q.mix(on, dark, lit), em.inputs[0])
            cam = path.outputs['Is Camera Ray']
            q.l(q.math('MULTIPLY', cam, gl_alpha), em.inputs[1])
            q.l(q.math('SUBTRACT', 1., q.math('MULTIPLY', cam, gl_alpha)), tr.inputs[0])
            q.l(em.outputs[0], ad.inputs[0])
            q.l(tr.outputs[0], ad.inputs[1])
            q.l(ad.outputs[0], q.n('OutputMaterial').inputs[0])
            return
        if shadow:
            sub_ = q.n('VectorMath', operation='SUBTRACT')
            for i, c in enumerate((lit, dark)):
                if isinstance(c, tuple):
                    sub_.inputs[i].default_value = c[:3]
                else:
                    q.l(c, sub_.inputs[i])
            sc = q.n('VectorMath', operation='SCALE')
            q.l(sub_.outputs[0], sc.inputs[0])
            q.l(k, sc.inputs[3])
            dif = q.n('BsdfDiffuse')
            q.l(sc.outputs[0], dif.inputs[0])
            sh = dif.outputs[0]
            if double:
                tr = q.n('BsdfTranslucent')
                q.l(sc.outputs[0], tr.inputs[0])
                mx = q.n('MixShader')
                q.l(q.math('GREATER_THAN', sF, 0.), mx.inputs[0])
                q.l(tr.outputs[0], mx.inputs[1])
                q.l(sh, mx.inputs[2])
                sh = mx.outputs[0]
        else:                                                  # 树冠只看 N·L，不接投影，免得花里全是碎黑斑
            dark, sh = q.mix(on, dark, lit), None
        em = q.n('Emission')
        if isinstance(dark, tuple):
            em.inputs[0].default_value = dark
        else:
            q.l(dark, em.inputs[0])
        q.l(path.outputs['Is Camera Ray'], em.inputs[1])       # 自发光只给相机看；否则漫反射光线打到别的面会收进来，满屏颗粒
        surf = em.outputs[0]
        if sh:
            ad = q.n('AddShader')
            q.l(em.outputs[0], ad.inputs[0])
            q.l(sh, ad.inputs[1])
            surf = ad.outputs[0]
    out = q.n('OutputMaterial')
    if kind == 'cutout':
        hole = q.math('LESS_THAN', alpha, .5)
    elif kind == 'glass':                                      # 影子光线全过
        hole = q.math('MAXIMUM', 1. - gl_alpha * (.0 if night else 1.), path.outputs['Is Shadow Ray'])
    elif not double:                                           # 背面剔除：跟游戏一致，漏面会露馅
        hole = q.math('MULTIPLY', geo.outputs['Backfacing'], path.outputs['Is Camera Ray'])
    else:
        hole = None
    if hole is None:
        q.l(surf, out.inputs[0])
    else:
        mx, tr = q.n('MixShader'), q.n('BsdfTransparent')
        q.l(hole, mx.inputs[0])
        q.l(surf, mx.inputs[1])
        q.l(tr.outputs[0], mx.inputs[2])
        q.l(mx.outputs[0], out.inputs[0])


def material(name, spec, texdir, night=False, clay=False, shadow=True):
    m = bpy.data.materials.new(name)
    q = NT(m)
    kind = spec['kind']
    ao = q.n('Attribute', attribute_name='ao').outputs['Factor']
    rnd_ = q.n('Attribute', attribute_name='rnd').outputs['Factor']
    tex = alpha = None
    if spec.get('tex'):
        t = q.n('TexImage', interpolation='Linear')
        t.image = bpy.data.images.load(os.path.join(texdir, spec['tex']), check_existing=True)
        tex, alpha = t.outputs[0], t.outputs[1]
    if clay:
        tex, spec = None, dict(spec, color='#ECE9EE', shade='#A3A0BC')
    k = q.n('CombineColor')
    for i in range(3):
        q.l(ao, k.inputs[i])

    def tint(c):
        c = q.mix(1., tex, c, 'MULTIPLY') if tex else c
        return q.mix(1., c, k.outputs[0], 'MULTIPLY')
    lit, dark = tint(lin(spec['color'])), tint(lin(spec['shade']))
    glow = None
    if kind in ('sign', 'window', 'lamp') and not clay:        # 招牌和灯白天也略亮
        dark = q.mix(.35 if kind == 'sign' else .15, dark, lit)
    if night and spec.get('night'):
        full = q.mix(1., tex, lin(spec['color']), 'MULTIPLY') if tex else lin(spec['color'])
        if kind == 'window':                                   # B 按显示值取阈值，亮灯的窗染成暖黄
            on = q.math('GREATER_THAN', rnd_, .42)
            glow = q.mix(q.math('MULTIPLY', on, .92), (0., 0., 0., 1.), q.mix(1., full, lin('#FFDFA8'), 'MULTIPLY'))
        else:
            glow = q.mix(min(1., spec['night'] * (.62 if kind == 'sign' else .55)), (0., 0., 0., 1.), full)
    toon(q, lit, dark, kind, alpha, spec.get('alpha', .25), glow, lit, night, double=kind == 'cutout', shadow=shadow)
    m.surface_render_method = 'BLENDED' if kind == 'glass' else 'DITHERED'
    return m


def floats(me):
    """Cycles 读字节顶点色会带颗粒，预览里改用浮点属性：ao = R（转成线性），rnd = B"""
    a = me.color_attributes.get('Col')
    if a is None or 'ao' in me.attributes:
        return me
    c = np.empty(len(a.data) * 4, np.float32)
    a.data.foreach_get('color_srgb', c)
    c = c.reshape(-1, 4)
    r = c[:, 0]
    r = np.where(r <= .04045, r / 12.92, ((r + .055) / 1.055) ** 2.4).astype(np.float32)
    for n, v in (('ao', r), ('rnd', c[:, 2].copy())):
        me.attributes.new(n, 'FLOAT', 'CORNER').data.foreach_set('value', v)
    return me


def flat(name, col, dark=None, night=False, emit=False):
    """替身和剪影用的纯色两段平涂"""
    m = bpy.data.materials.new(name)
    q = NT(m)
    a, b = lin(col), lin(dark or col, 1. if dark else .55)
    if emit:
        em, out = q.n('Emission'), q.n('OutputMaterial')
        em.inputs[0].default_value = a
        if night:                                              # 夜里远景只进底色一张
            mode = q.n('Value')
            mode.name = 'MODE'
            k = q.math('COMPARE', mode.outputs[0], 3.)
            k.node.inputs[2].default_value = .1
            q.l(k, em.inputs[1])
        else:
            q.l(q.n('LightPath').outputs['Is Camera Ray'], em.inputs[1])
        q.l(em.outputs[0], out.inputs[0])
    else:
        toon(q, a, b, base=a, night=night)
    return m


# ------------------------------------------------------------------ 天空
def sky_png(path, night=False):
    """经纬展开的半球天空：横向 360 度，纵向 0–90 度仰角"""
    W, H = 2400, 640
    y = np.linspace(1, 0, H)[:, None]                          # 1 天顶 0 地平
    f = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)
    stops = [(0., '#E4F4FB'), (.10, '#CDE9FA'), (.28, '#A2D3F6'), (.55, '#74B7EE'), (1., '#4E97DE')] if not night else \
        [(0., '#4B5C9C'), (.12, '#35467F'), (.4, '#1E2B5C'), (1., '#121B40')]
    xs = [s[0] for s in stops]
    cs = np.array([f(s[1]) for s in stops])
    img = np.stack([np.interp(y[:, 0], xs, cs[:, i]) for i in range(3)], 1)[:, None, :].repeat(W, 1)
    im = Image.fromarray(img.astype(np.uint8))
    rnd = random.Random(20)
    if night:
        d = ImageDraw.Draw(im)
        for _ in range(420):
            a, b, r = rnd.uniform(0, W), rnd.uniform(0, H * .82), rnd.choice([.8, 1, 1.4])
            d.ellipse([a - r, b - r, a + r, b + r], fill=(200, 212, 245))
    lit, mid, low = ('#FFFFFF', '#E6F0FB', '#C9DDF3') if not night else ('#5A6BA8', '#4A5A96', '#3C4A82')
    k = 2
    lay = Image.new('L', (W * k, H * k), 0)

    def cloud(cx, cy, w, h, n):
        """一朵积云：底平、顶鼓，先画影再画亮"""
        nonlocal im
        pts = []
        for _ in range(n):
            t = rnd.uniform(-1, 1)
            top = (1 - abs(t) ** 1.7)
            pts.append((cx + t * w / 2, cy - rnd.uniform(0, 1) ** .8 * h * top, (.18 + .22 * top) * h * rnd.uniform(.7, 1.2)))
        for off, col, sh in ((0, low, 1.0), (.10, mid, .93), (.22, lit, .80)):
            m = Image.new('L', (W, H), 0)
            d = ImageDraw.Draw(m)
            for a, b, r in pts:
                for wrap in (-W, 0, W):
                    d.ellipse([a - r * sh * 1.25 + wrap, b - r * sh - off * r, a + r * sh * 1.25 + wrap, b + r * sh - off * r], fill=255)
            d.rectangle([0, cy + h * .10 - off * h * .55, W, H], fill=0)
            m = m.filter(ImageFilter.GaussianBlur(1.1 if off else 1.6))
            im.paste(Image.new('RGB', (W, H), col), (0, 0), m)
    hz = H * .985
    for i in range(15):                                        # 地平线上一溜
        cloud(W * (i + rnd.uniform(-.3, .3)) / 15, hz - H * rnd.uniform(.02, .07), W * rnd.uniform(.05, .10), H * rnd.uniform(.05, .12), 26)
    for i in range(8):                                         # 中空的大朵
        cloud(W * (i + .35 + rnd.uniform(-.25, .25)) / 8, H * rnd.uniform(.55, .80), W * rnd.uniform(.06, .12), H * rnd.uniform(.09, .20), 34)
    im.save(path)


def dome(path, r=330., night=False):
    me = bpy.data.meshes.new('sky')
    nu, nv = 72, 14
    V, F, UV = [], [], []
    for j in range(nv + 1):
        e = -.06 + (math.pi / 2 + .06) * (j / nv)
        for i in range(nu + 1):
            a = math.tau * i / nu
            V.append((r * math.cos(e) * math.sin(a), r * math.cos(e) * math.cos(a), r * math.sin(e) - 2))
            UV.append((i / nu, max(.002, min(.998, e / (math.pi / 2)))))
    for j in range(nv):
        for i in range(nu):
            a = j * (nu + 1) + i
            F.append((a, a + 1, a + nu + 2, a + nu + 1))
    me.from_pydata(V, [], F)
    uv = me.uv_layers.new(name='UVMap')
    for l in me.loops:
        uv.data[l.index].uv = UV[l.vertex_index]
    m = bpy.data.materials.new('sky')
    q = NT(m)
    t, e, o = q.n('TexImage', interpolation='Linear'), q.n('Emission'), q.n('OutputMaterial')
    t.image = bpy.data.images.load(path, check_existing=True)
    if night:
        mode = q.n('Value')
        mode.name = 'MODE'
        k = q.math('COMPARE', mode.outputs[0], 3.)
        k.node.inputs[2].default_value = .1
        q.l(k, e.inputs[1])
    q.l(t.outputs[0], e.inputs[0])
    q.l(e.outputs[0], o.inputs[0])
    me.materials.append(m)
    ob = bpy.data.objects.new('sky', me)
    ob.visible_shadow = ob.visible_diffuse = False
    bpy.context.scene.collection.objects.link(ob)
    return ob


# ------------------------------------------------------------------ 其它替身
def prop_shapes(K, id, r):
    """在原点按规格尺寸搭一个简化形体，正面朝 +Y（北）。返回 True 表示画了"""
    f = up(0, 0, 0)
    B = lambda x0, x1, y0, y1, z0, z1, c, bev=.02, skip='': K.box(f, x0, x1, y0, y1, z0, z1, P(c), bev, skip)
    if id == 'bench_wood':
        for i in range(4):
            B(-.8, .8, -.24 + i * .13, -.13 + i * .13, .41, .45, 'oak', .01)
        for i in range(3):
            y = -.27 - i * .02
            B(-.8, .8, y - .03, y, .52 + i * .10, .60 + i * .10, 'oak', .01)
        for x in (-.62, .62):
            K.tube([(x, .26, 0), (x, .22, .40), (x, -.25, .40)], .025, 6, P('iron'))
            K.tube([(x, -.30, 0), (x, -.25, .40), (x, -.33, .80)], .025, 6, P('iron'))
            K.tube([(x, -.27, .62), (x, .16, .62), (x, .24, .41)], .02, 6, P('iron'))
    elif id == 'bench_stone':
        B(-.9, .9, -.25, .25, .33, .45, 'stone', .03)
        for x in (-.6, .6):
            B(x - .12, x + .12, -.2, .2, 0, .33, 'stone_d', .02)
    elif id == 'lamp_retro':
        K.lathe(f, [(.18, 0), (.18, .12), (.11, .2), (.09, .6), (.055, .72), (.045, 2.9), (.06, 3.0), (.045, 3.05)], 10, P('iron'))
        K.tube([(-.42, 0, 3.12), (-.3, 0, 3.02), (0, 0, 3.0), (.3, 0, 3.02), (.42, 0, 3.12)], .022, 6, P('iron'))
        for x in (-.42, .42):
            g = up(x, 0, 3.12)
            K.lathe(g, [(.05, 0), (.10, .06), (.12, .34), (.09, .40)], 8, lampic('glass'), uvw=(lampic('glass'), 1))
            K.lathe(g, [(.15, .39), (.05, .52), (0, .55)], 8, P('iron'))
        K.lathe(up(0, 0, 3.05), [(.03, 0), (.05, .2), (.0, .75)], 8, P('iron'))
    elif id == 'lamp_street':
        K.lathe(f, [(.14, 0), (.09, .4), (.06, 6.2)], 8, P('steel'))
        K.bar((0, 0, 6.3), (0, 1.3, 6.45), .08, .08, P('steel'))
        B(-.12, .12, .8, 1.5, 6.36, 6.44, 'white', .02)
    elif id in ('vending_a', 'vending_b'):
        c = 'red' if id.endswith('a') else 'sky_d'
        B(-.575, .575, -.375, .375, .05, 1.83, c, .03)
        B(-.50, .50, .37, .385, .82, 1.72, 'paper', 0)
        for j in range(3):
            for i in range(7):
                B(-.46 + i * .135, -.36 + i * .135, .385, .40, .88 + j * .28, 1.06 + j * .28, r.choice(['sky', 'red', 'mint', 'wheat', 'white', 'coral', 'navy']), 0)
        B(-.45, .1, .37, .395, .25, .45, 'ink', 0)
    elif id == 'bins':
        for i, c in enumerate(('sky_d', 'leaf', 'coral')):
            B(-.58 + i * .4, -.22 + i * .4, -.22, .22, 0, .86, c, .03)
            B(-.59 + i * .4, -.21 + i * .4, -.24, .24, .86, .96, 'ink', .02)
    elif id == 'mailbox':
        B(-.2, .2, -.18, .18, .25, 1.2, 'red', .05)
        K.lathe(f, [(.10, 0), (.10, .25)], 8, P('red'))
        B(-.14, .14, .18, .20, .95, 1.0, 'ink', 0)
    elif id == 'phone_booth':
        for x in (-.44, .44):
            for y in (-.44, .44):
                B(x - .035, x + .035, y - .035, y + .035, 0, 2.15, 'red', .01)
        B(-.475, .475, -.475, .475, 2.1, 2.3, 'red', .03)
        B(-.44, .44, -.44, .44, 0, .08, 'red', .0)
        B(-.25, .25, -.40, -.2, .9, 1.5, 'mint', .02)
    elif id in ('bike_a', 'bike_b'):
        c = 'sky_d' if id.endswith('a') else 'coral'
        for y in (-.55, .55):
            for k in range(16):
                a, b = math.tau * k / 16, math.tau * (k + 1) / 16
                K.bar((0, y + .31 * math.cos(a), .32 + .31 * math.sin(a)), (0, y + .31 * math.cos(b), .32 + .31 * math.sin(b)), .03, .03, P('tire'))
        for a, b in (((0, -.55, .32), (0, -.12, .30)), ((0, -.12, .30), (0, -.25, .80)), ((0, -.12, .30), (0, .40, .78)), ((0, -.25, .68), (0, .40, .78)), ((0, .55, .32), (0, .38, .98))):
            K.tube([a, b], .018, 5, P(c))
        K.tube([(-.26, .28, 1.02), (0, .38, 1.0), (.26, .28, 1.02)], .014, 5, P('steel'))
        B(-.07, .07, -.40, -.14, .80, .86, 'walnut', .02)
        B(-.17, .17, .50, .78, .66, .90, 'cork', .01)
    elif id == 'bike_rack':
        for i in range(6):
            x = -1.1 + i * .44
            K.tube([(x, -.3, 0), (x, -.3, .7), (x, .1, .7), (x, .1, 0)], .02, 6, P('steel'))
        B(-1.25, 1.25, -.4, .4, 0, .04, 'steel', 0)
    elif id == 'pots':
        for i, (x, y, k) in enumerate(((-.28, 0, 1.), (.06, .1, .8), (.3, -.06, 1.15))):
            K.lathe(up(x, y, 0), [(.09 * k, 0), (.14 * k, .24 * k), (.15 * k, .24 * k), (.15 * k, .28 * k), (.12 * k, .28 * k)], 8, P(['coral', 'cream', 'sky'][i]), smooth=False)
            K.tuft(x, y, .26 * k, .42, .34, leaf(['fl_pink', 'fern', 'daisy'][i]), 20 * i, 3, g=(0, 0))
    elif id == 'planter':
        B(-.6, .6, -.22, .22, 0, .38, 'wood', .02)
        for y in (-.1, .1):
            K.card((0, y, .36), (.58, 0, 0), .32, leaf('fl_mix'), g=(0, 0))
    elif id == 'a_board':
        for s in (-1, 1):
            K.dface([(-.27 * s, .27 * s, 0), (.27 * s, .27 * s, 0), (.27 * s, .02 * s, .9), (-.27 * s, .02 * s, .9)][::1 if s > 0 else 1], P('wood'), .02)
    elif id == 'cafe_set' or id == 'parasol_set':
        K.lathe(f, [(.24, 0), (.24, .03), (.03, .06), (.03, .70), (.38, .72), (.38, .75), (0, .75)], 16, P('paper'), sharp=20)
        for i in range(2 if id == 'cafe_set' else 4):
            a = math.pi * i if id == 'cafe_set' else math.pi / 2 * i + .4
            g = up(math.cos(a) * .62, math.sin(a) * .62, 0, math.degrees(a))
            K.box(g, -.19, .19, -.19, .19, .42, .46, P('cafe_l'), .015)
            K.box(g, .15, .19, -.18, .18, .52, .78, P('cafe_l'), .01)
            for x in (-.16, .16):
                for y in (-.16, .16):
                    K.bar(g.p(x, y, 0), g.p(x, y, .44), .025, .025, P('cafe_l'))
        if id == 'parasol_set':
            K.lathe(f, [(.025, .7), (.025, 2.35)], 6, P('wood_l'))
            for i in range(8):
                a0, a1 = math.tau * i / 8, math.tau * (i + 1) / 8
                q = [(1.1 * math.cos(a0), 1.1 * math.sin(a0), 1.98), (1.1 * math.cos(a1), 1.1 * math.sin(a1), 1.98), (0, 0, 2.4)]
                K.dface(q, P('cafe_l' if i % 2 else 'cream'), .02)
    elif id == 'string_lights':
        q = [(0, y, -.35 * math.sin(math.pi * y / 4)) for y in np.linspace(0, 4, 9)]
        K.tube(q, .008, 4, P('ink'), caps=False)
        for p in q[1:-1]:
            K.lathe(up(p[0], p[1], p[2] - .13), [(0, 0), (.045, .04), (.03, .11), (0, .13)], 6, lampic('bulb'))
    elif id == 'gacha':
        for x in (-.3, .3):
            B(x - .27, x + .27, -.2, .2, 0, .62, 'coral' if x < 0 else 'sky_d', .02)
            B(x - .25, x + .25, -.18, .18, .62, 1.22, 'sky_l', .02)
            B(x - .27, x + .27, -.2, .2, 1.22, 1.3, 'white', .02)
    elif id == 'fountain_drink':
        B(-.17, .17, -.17, .17, 0, .82, 'stone', .03)
        K.lathe(up(0, 0, .82), [(.10, 0), (.20, .10), (.20, .13), (.15, .13), (.02, .07)], 12, P('steel'))
        K.tube([(0, -.14, .9), (0, -.12, 1.02), (0, 0, 1.0)], .015, 6, P('brass'))
    elif id == 'ac_unit':
        B(-.4, .4, -.175, .175, 0, .6, 'ivory', .02)
        K.disc(Frame((-.1, .18, .30), (-1, 0, 0), (0, 0, 1), (0, 1, 0)), .22, 16, P('mgray'))
        for k in range(4):
            B(-.32, .12, .182, .19, .14 + k * .1, .155 + k * .1, 'ivory', 0)
    elif id == 'notice_board':
        for x in (-.82, .82):
            B(x - .05, x + .05, -.05, .05, 0, 2.0, 'wood_d', .01)
        B(-.88, .88, -.06, .06, .8, 1.8, 'wood_d', .02)
        B(-.80, .80, .06, .07, .87, 1.73, 'cork', 0)
        for i in range(5):
            B(-.72 + i * .3, -.50 + i * .3, .07, .08, 1.0 + (i % 2) * .15, 1.45 + (i % 2) * .15, ['paper', 'sky_l', 'butter', 'pink', 'mint'][i], 0)
    elif id == 'flag':
        K.lathe(f, [(.14, 0), (.14, .06), (.015, .08), (.015, 2.4)], 6, P('white'))
        K.dface([(.02, 0, .7), (.52, 0, .7), (.52, 0, 2.3), (.02, 0, 2.3)], P('sakura'), .01)
    elif id in ('crates', 'boxes'):
        c = 'oak' if id == 'crates' else 'card'
        B(-.44, .0, -.28, .28, 0, .42, c, .015)
        B(.02, .44, -.26, .2, 0, .36, c, .015)
        B(-.4, .1, -.22, .24, .42, .84, c, .015)
    elif id == 'bush_round':
        trees.bush(K)
    elif id == 'hedge':
        hedge_row(K, (-1, 0), (1, 0), .7, .9, 0, False)
    elif id in ('flowers_a', 'flowers_b'):
        for i in range(9):
            a, q = i * 2.4, .12 + .035 * i
            K.tuft(math.cos(a) * q, math.sin(a) * q, -.01, .34, .32, leaf((['tu_pink', 'tu_yel', 'tu_red', 'tu_wht'] if id.endswith('a') else ['clover', 'daisy', 'violet', 'grass_a'])[i % 4]), i * 50, 2, g=(0, 0))
    elif id == 'grass':
        K.tuft(0, 0, 0, .6, .30, leaf('grass_a'), 10, 3, g=(0, 0))
    elif id == 'bollard':
        K.lathe(f, [(.09, 0), (.07, .7), (.09, .74), (.0, .8)], 10, P('iron'))
    elif id == 'cone':
        K.lathe(f, [(.17, 0), (.17, .04), (.12, .05), (.03, .68), (0, .7)], 10, P('orange'))
    elif id == 'lantern_red':
        K.lathe(up(0, 0, -.5), [(.07, .03), (.17, .13), (.17, .35), (.07, .45)], 12, lampic('paper'), uvw=(lampic('paper'), 2))
    else:
        return False
    return True


def place_props(props, mats, night=False, pic=None):
    """按 layout 的 props 摆替身。同一种只建一次网格"""
    cache, rnd = {}, random.Random(4)
    col = bpy.data.collections.new('standins')
    bpy.context.scene.collection.children.link(col)
    missing = set()
    order = [mats[n] for n in MAT_NAMES]
    for q in props:
        id = q['id']
        var = None
        if id not in cache:
            if id in trees.SPEC:
                K = trees.tree(id, 11 + sorted(trees.SPEC).index(id))
                P3, N3, T3, C4, mi, oi, _ = arrays(K, bake_ao(K, 10, 1.2, workers=1))
                me = to_mesh(id, P3, N3, T3, C4, mi, [mats.get(n + '_tree', mats[n]) for n in MAT_NAMES])
            else:
                K = Sink()
                if not prop_shapes(K, id, rnd):
                    missing.add(id)
                    K.box(up(0, 0, 0), -.5, .5, -.3, .3, 0, 1, P('mgray'), .02)
                P3, N3, T3, C4, mi, oi, _ = arrays(K, bake_ao(K, 10, 1.0, workers=1))
                me = floats(to_mesh(id, P3, N3, T3, C4, mi, order))
            cache[id] = floats(me)
        ob = bpy.data.objects.new(id, cache[id])
        x, z, y = q['pos']
        ob.location = (x, y, z)
        ob.rotation_euler = (0, 0, -math.radians(q['yaw']))
        ob.scale = (q['scale'],) * 3
        col.objects.link(ob)
    return missing


# ------------------------------------------------------------------ 街区外的示意
def outside(night=False):
    """北口外的校门剪影（灰色示意）、四周的路和浅色远景"""
    g = lambda c, d=None: flat('o' + c + (d or ''), c, d, night)
    K = {'gate': [], 'school': [], 'road': [], 'far': [], 'pave': [], 'line': []}

    def box(k, x0, x1, y0, y1, z0, z1):
        K[k].append((x0, x1, y0, y1, z0, z1))
    for s in (-1, 1):
        box('gate', s * 5.0 - .75, s * 5.0 + .75, 87.2, 88.8, 0, 5.2)          # 门洞和大道一样宽
        box('gate', s * 5.0 - 1., s * 5.0 + 1., 87, 89, 5.2, 5.7)
        box('gate', s * 23 - 17.4, s * 23 + 17.4, 87.7, 88.3, 0, 2.6)
        box('school', s * 17 - 9, s * 17 + 9, 126, 140, 0, 15)
    box('gate', -4.3, 4.3, 87.75, 88.25, 4.1, 5.0)
    box('school', -9, 9, 122, 138, 0, 19)
    box('school', -3.2, 3.2, 121, 127, 19, 27)
    box('school', -4, 4, 120.4, 127.6, 27, 27.8)
    box('school', -.3, .3, 123.6, 124.2, 27.8, 33)
    for q in ((-330, 330, 73, 330), (-330, 330, -330, -73), (-330, -73, -73, 73), (73, 330, -73, 73)):   # 只铺街区外面，别盖住水渠
        box('road', *q, -.6, -.02)
    for s in (-1, 1):
        for i in range(9):
            box('line', -3.6 + i * .9 - .22, -3.6 + i * .9 + .22, s * 80 - 2.6, s * 80 + 2.6, -.02, .004)
            box('line', s * 80 - 2.6, s * 80 + 2.6, -3.6 + i * .9 - .22, -3.6 + i * .9 + .22, -.02, .004)
        box('pave', -73, 73, s * 74.5 - 1.5, s * 74.5 + 1.5, 0, .115)
        box('pave', -73, 73, s * 85.5 - 1.5, s * 85.5 + 1.5, 0, .115)
        box('pave', s * 74.5 - 1.5, s * 74.5 + 1.5, -73, 73, 0, .115)
        box('pave', s * 85.5 - 1.5, s * 85.5 + 1.5, -87, 87, 0, .115)
    r = random.Random(77)
    for a in range(150):
        side = a % 4
        t = r.uniform(-165, 165)
        d = r.uniform(94, 190)
        if side == 0 and abs(t) < 60:
            continue
        x, y = {0: (t, d), 1: (d, t), 2: (t, -d), 3: (-d, t)}[side]
        if (side in (1, 3) and abs(y) < 9 and d < 150) or (side == 2 and abs(x) < 12 and d < 150):
            continue
        w, dd, h = r.uniform(6, 13), r.uniform(6, 13), r.uniform(5, 11) if d < 150 else r.uniform(7, 18)
        box('far', x - w / 2, x + w / 2, y - dd / 2, y + dd / 2, 0, h)
    cols = {'gate': ('#9AA3BE', '#7F88A8'), 'school': ('#D3D9E6', '#B7BED4'), 'road': ('#C9C8D4', '#A5A4C0'), 'far': ('#DCE6F2', '#BECDE4'), 'pave': ('#DEDAD8', '#B4AFCB'), 'line': ('#F6F4F2', '#C4C0DA')}
    for k, L in K.items():
        V, F = [], []
        for x0, x1, y0, y1, z0, z1 in L:
            b = len(V)
            if k == 'far':                                     # 远景房子给个坡顶
                m, e = (y0 + y1) / 2, .4
                V += [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), (x0, m, z1 + (y1 - y0) * .3), (x1, m, z1 + (y1 - y0) * .3)]
                F += [(b, b + 1, b + 5, b + 4), (b + 1, b + 2, b + 6, b + 9, b + 5), (b + 2, b + 3, b + 7, b + 6), (b + 3, b, b + 4, b + 8, b + 7), (b + 4, b + 5, b + 9, b + 8), (b + 6, b + 7, b + 8, b + 9)]
            else:
                V += [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
                F += [(b, b + 1, b + 5, b + 4), (b + 1, b + 2, b + 6, b + 5), (b + 2, b + 3, b + 7, b + 6), (b + 3, b, b + 4, b + 7), (b + 4, b + 5, b + 6, b + 7)]
        me = bpy.data.meshes.new(k)
        me.from_pydata(V, [], F)
        me.materials.append(g(*cols[k]))
        bpy.context.scene.collection.objects.link(bpy.data.objects.new('out_' + k, me))


# ------------------------------------------------------------------ 场景


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return setup()


def setup(threads=0):
    """渲染设置：Cycles 处理器渲染、零次反弹、黑世界、标准色彩"""
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    c = sc.cycles
    c.device = 'CPU'
    c.max_bounces = c.diffuse_bounces = c.glossy_bounces = c.transmission_bounces = 0
    c.transparent_max_bounces = 24
    c.use_adaptive_sampling = c.use_denoising = False
    c.sample_clamp_direct = 0.
    c.blur_glossy = 0.
    c.seed = 7
    c.pixel_filter_type = 'BLACKMAN_HARRIS'
    c.filter_width = 1.4
    if threads:
        sc.render.threads_mode, sc.render.threads = 'FIXED', threads
    sc.render.use_persistent_data = True
    sc.world = None                                            # 没有世界光，太阳是唯一光源，一次采样就干净
    sc.view_settings.view_transform = 'Standard'
    sc.render.image_settings.file_format = 'JPEG'
    sc.render.image_settings.quality = 93
    return sc


def sun(night=False):
    if night:
        return None
    l = bpy.data.lights.new('sun', 'SUN')
    l.energy, l.angle = math.pi, 0.
    ob = bpy.data.objects.new('sun', l)
    ob.rotation_euler = Vector(SUN_L).to_track_quat('Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(ob)
    return ob


def lights(lamps, props):
    """夜里的灯：本件灯具 + 路灯、贩卖机替身 → [(位置, 线性色, 范围, 强度)]"""
    L = [((q['pos'][0], q['pos'][2], q['pos'][1]), lin(q['color'])[:3], q['range'], .8 if q['kind'] == 'indoor' else 1.) for q in lamps]
    for q in props:
        x, z, y = q['pos']
        a = math.radians(q['yaw'])
        if q['id'] == 'lamp_retro':
            L.append(((x, y, z + 3.3 * q['scale']), lin('#FFD9A0')[:3], 9, 1.25))
        elif q['id'] in ('vending_a', 'vending_b'):
            L.append(((x + math.sin(a) * .8, y + math.cos(a) * .8, z + 1.3), lin('#E8F2FF')[:3], 4, .9))
    return L


def night_mix(base, nrm, pos, glow, L, eye):
    """在图上算灯光：每盏灯按距离衰减、按 N·L 明暗，总亮度压成三档，再加冷色底光和自发光"""
    N = nrm * 2 - 1
    P_ = (pos - .5) * 800
    H, W = base.shape[:2]
    acc = np.zeros((H, W, 3), np.float32)
    hit = pos.sum(-1) > 1e-4
    for p, c, rng, k in L:
        R = rng * 1.55
        if np.linalg.norm(np.array(p) - np.array(eye)) > 150:
            continue
        m = hit & (np.abs(P_[..., 0] - p[0]) < R) & (np.abs(P_[..., 1] - p[1]) < R)
        if not m.any():
            continue
        v = np.array(p, np.float32) - P_[m]
        d = np.linalg.norm(v, axis=1)
        nl = (N[m] * v).sum(1) / (d + 1e-6)
        f = np.clip(1 - d / R, 0, 1) ** 1.7 * np.clip(nl * .8 + .2, 0, 1) * k
        acc[m] += f[:, None] * np.array(c, np.float32)
    Y = acc.max(-1)
    st = lambda a, w: np.clip((Y - a) / w + .5, 0, 1)
    amt = .20 * st(.05, .035) + .34 * st(.20, .05) + .46 * st(.46, .08)
    hue = acc / (Y[..., None] + 1e-6)
    far = np.linalg.norm(P_ - np.array(eye, np.float32), axis=-1)
    amb = np.array([.052, .070, .175], np.float32)
    moon = np.array([.060, .085, .190], np.float32) * (np.clip(N @ np.array([-.45, -.35, .82], np.float32), 0, 1) > .35)[..., None]
    out = base * (amb + moon + hue * amt[..., None] * 1.25)
    haze = np.clip((far - 25) / 170, 0, .55)[..., None] * hit[..., None]
    out = out * (1 - haze) + np.array([.060, .085, .24], np.float32) * haze
    return out + glow


def _pass(path, mode):
    sc = bpy.context.scene
    for m in bpy.data.materials:
        if m.use_nodes and 'MODE' in m.node_tree.nodes:
            m.node_tree.nodes['MODE'].outputs[0].default_value = mode
    im = sc.render.image_settings
    im.file_format, im.color_depth, im.color_mode = 'OPEN_EXR', '32', 'RGB'
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    im.file_format = 'JPEG'
    b = bpy.data.images.load(path, check_existing=False)
    b.colorspace_settings.name = 'Non-Color'
    W, H = b.size
    a = np.empty(W * H * b.channels, np.float32)
    b.pixels.foreach_get(a)
    a = a.reshape(H, W, b.channels)[::-1, :, :3].copy()
    bpy.data.images.remove(b)
    os.remove(path)
    return a


def camera(eye, at, fov=62., ortho=None):
    sc = bpy.context.scene
    c = bpy.data.cameras.new('cam')
    c.clip_start, c.clip_end = .05, 900
    if ortho:
        c.type, c.ortho_scale = 'ORTHO', ortho
    else:
        c.angle = math.radians(fov)
    ob = bpy.data.objects.new('cam', c)
    ob.location = eye
    d = Vector(at) - Vector(eye)
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler() if not ortho else (0, 0, 0)
    sc.collection.objects.link(ob)
    sc.camera = ob
    return ob


NIGHT = []                                                      # 夜景的灯，scene() 里填


def shoot(path, eye, at, fov=62., samples=8, ortho=None, size=(1280, 720), night=False):
    sc = bpy.context.scene
    camera(eye, at, fov, ortho)
    if not night:
        sc.cycles.samples = samples
        sc.render.resolution_x, sc.render.resolution_y = size
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        return
    sc.cycles.samples = 1                                      # 两倍大小、每点一采样，合成后再缩小，边缘才干净
    sc.render.resolution_x, sc.render.resolution_y = size[0] * 2, size[1] * 2
    keep = sc.cycles.pixel_filter_type
    sc.cycles.pixel_filter_type = 'BOX'
    sc.cycles.filter_width = .01
    ps = [_pass(f'{path}.{i}.exr', float(i)) for i in range(4)]
    sc.cycles.pixel_filter_type, sc.cycles.filter_width = keep, 1.4
    a = night_mix(*ps, NIGHT, eye)
    a = a.reshape(size[1], 2, size[0], 2, 3).mean((1, 3))
    a = np.where(a <= .0031308, a * 12.92, 1.055 * np.clip(a, 1e-6, 1) ** (1 / 2.4) - .055)
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(path, quality=93)


def sheet(files, out, cols=2, w=960, labels=True):
    """拼联系表"""
    ims = [Image.open(f).convert('RGB') for f in files]
    h = int(w * ims[0].height / ims[0].width)
    rows = (len(ims) + cols - 1) // cols
    S = Image.new('RGB', (cols * w, rows * h), (30, 30, 40))
    d = ImageDraw.Draw(S)
    for i, im in enumerate(ims):
        x, y = (i % cols) * w, (i // cols) * h
        S.paste(im.resize((w, h), Image.LANCZOS), (x, y))
        if labels:
            t = os.path.splitext(os.path.basename(files[i]))[0]
            d.rectangle([x, y, x + 10 + 7 * len(t), y + 16], fill=(20, 20, 30))
            d.text((x + 5, y + 2), t, fill=(255, 255, 255))
    S.save(out, quality=88)
