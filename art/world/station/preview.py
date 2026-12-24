# -*- coding: utf-8 -*-
"""预览渲染：两段平涂材质、手绘天空、同尺寸的道具替身。需要 pip install moderngl（用 Mesa 软件光栅，不要显卡）。

    python preview.py 目录 [--blend 文件] [--shots a,b:night] [--mode day|night|clay] [--size 1280x720] [--layout layout.json]
"""
import json
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bpy                                           # noqa: E402
import numpy as np                                   # noqa: E402
from mathutils import Vector                         # noqa: E402

from mats import MATS                                # noqa: E402

# 名字: (相机位置, 看向, 焦距毫米)   x 东 y 北 z 上
SHOTS = {
    'north':   ((-1.6, 70.5, 1.72), (.3, 0, 5.6), 26),
    'west':    ((-70.5, -2.2, 1.72), (0, 4, 4.4), 24),
    'ring':    ((3.9, 23.4, 1.72), (-1.2, -20, 6.0), 22),
    'front':   ((8.4, -22.5, 1.72), (-1.6, -47, 6.6), 20),
    'hall':    ((-5.6, -45.6, 1.72), (3.4, -60, 3.7), 17),
    'gate':    ((3.6, -47.2, 1.72), (-1.5, -62, 3.4), 20),
    'platform': ((-14.6, -64.3, 3.0), (9, -72.2, 2.7), 20),
    'store':   ((17.5, -9.5, 1.72), (49, 9, 9.6), 19),
    'store2':  ((41.5, -20.5, 1.72), (46.5, 6, 3.4), 20),
    'bus':     ((5.2, 61.2, 1.72), (16.5, 30, 2.6), 22),
    'bus2':    ((24.4, 19.2, 1.72), (14, 50, 3.0), 22),
    'office':  ((-22.5, 20, 1.72), (-48, 37, 9), 20),
    'diner':   ((-35.4, -10.6, 1.72), (-54.5, -19.6, 3.8), 21),
    'park':    ((47.6, 57.4, 1.72), (66, 54, 2.2), 20),
    'river':   ((49.4, -31.0, 1.72), (67, -39.5, 1.5), 22),
    'market':  ((-41, -3.5, 1.72), (-30, -13, 1.9), 21),
    'tracks':  ((22, -70.9, 3.0), (-40, -78, 3.4), 24),
    'top':     ((0, -4, 175), (0, -3.9, 0), 41),
}


def srgb(h): return [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]


FLAT = {}


def flat(name, c, sh=None, kind='opaque', night=0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    FLAT[name] = dict(kind=kind, color=c, shade=sh or '#A79CC8', tex='', night=night)
    return m


# ---------------------------------------------------------------- 道具替身（真件由别的会话做，这里只占位置和比例）
def standin_mesh(id):
    import bmesh
    from mathutils import Matrix
    bm = bmesh.new()
    mats, idx = [], {}

    def mi(c, sh=None, kind='opaque', night=0):
        key = 'P_%s_%s' % (c, kind)
        if key not in idx:
            idx[key] = len(mats)
            mats.append(flat(key, c, sh, kind, night))
        return idx[key]

    def paint(geom, i, smooth=False):
        fs = {f for v in geom for f in v.link_faces}
        for f in fs:
            f.material_index = i; f.smooth = smooth

    def box(x, y, z, w, d, h, c, **q):
        r = bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation((x, y, z + h / 2)) @ Matrix.Diagonal((w, d, h, 1)))
        paint(r['verts'], mi(c, **q))

    def cone(x, y, z, r0, r1, h, c, n=10, rot=None, **q):
        r = bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r0, radius2=r1, depth=h, matrix=Matrix.Translation((x, y, z + h / 2)) @ (rot or Matrix.Identity(4)))
        paint(r['verts'], mi(c, **q), True)

    def ball(x, y, z, r, c, sh, sq=.86):
        g = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1, matrix=Matrix.Translation((x, y, z)) @ Matrix.Diagonal((r, r, r * sq, 1)))
        paint(g['verts'], mi(c, sh), True)
    rng = random.Random(id)
    if id.startswith(('sakura', 'tree', 'ginkgo', 'pine')):
        young = id == 'sakura_young'
        H = dict(sakura_a=6.6, sakura_b=7.2, sakura_c=6.0, sakura_young=4., tree_green_a=7., tree_green_b=7., ginkgo=7., pine=8.).get(id, 7.)
        W = 1.4 if young else (3.3 if id.startswith('sakura') else 2.5)
        cs = [('#FBD3E0', '#D9A6CF'), ('#F8C4D6', '#CF9AC8'), ('#FFE4EC', '#E0B4D6')] if id.startswith('sakura') else \
            [('#F3D36B', '#C9A46F'), ('#E9C255', '#BD9460')] if id == 'ginkgo' else [('#8CCB74', '#5E9E8C'), ('#79BD68', '#528F85'), ('#A3D983', '#6FAE92')]
        cone(0, 0, 0, .20 if young else .30, .10, H * .52, '#8A6656', sh='#66507C')
        for i in range(3):
            a = i * 2.1 + rng.random()
            x, y = math.cos(a) * W * .3, math.sin(a) * W * .3
            cone(x / 2, y / 2, H * .36, .11, .06, H * .3, '#8A6656', 6, Matrix.Rotation(.5, 4, Vector((-y, x, 0))), sh='#66507C')
        for i in range(5 if young else 12):
            a, q = i * 2.4, (i / 12) ** .5
            r = W * rng.uniform(.38, .52)
            ball(math.cos(a) * q * W * .72, math.sin(a) * q * W * .72, H * .68 + (1 - q) * H * .17 + rng.uniform(-.3, .3), r, *cs[i % len(cs)])
    elif id == 'bush_round':
        for x, y, r in ((0, 0, .46), (.2, .16, .32), (-.22, -.1, .32)):
            ball(x, y, .38, r, '#7CC069', '#4F9484')
    elif id.startswith('flowers'):
        for i in range(9):
            ball(rng.uniform(-.4, .4), rng.uniform(-.4, .4), .18, .12, *(('#F6A7C0', '#CC82B4') if i % 2 else ('#FFFFFF', '#C8C0E0')))
    elif id == 'lamp_street':
        cone(0, 0, 0, .13, .06, 6.3, '#F3F5FA', 8); box(0, -.6, 6.25, .16, 1.5, .10, '#F3F5FA'); box(0, -1.05, 6.18, .22, .62, .07, '#FFF3D2', kind='lamp', night=2)
    elif id == 'lamp_retro':
        cone(0, 0, 0, .11, .05, 3.3, '#2E4372', 8); ball(0, 0, 3.55, .24, '#FFF6DE', '#E8DFF0', 1.)
    elif id == 'wifi_beacon':
        cone(0, 0, 0, .4, .3, .3, '#E8EEF8', 16); cone(0, 0, .3, .09, .07, 2.5, '#FFFFFF', 10); ball(0, 0, 3.0, .2, '#3FBF7F', '#2F8F86', 1.)
        for r in (.28, .4):
            cone(0, 0, 2.0 + r, r, r, .05, '#3FBF7F', 20)
    elif id == 'parasol_set':
        cone(0, 0, 0, .03, .03, 2.3, '#FFFFFF', 6); cone(0, 0, 1.95, 1.1, .05, .45, '#F6C6D6', 10, sh='#C99BC6'); cone(0, 0, .68, .5, .5, .05, '#FFFFFF', 16)
        for a in range(4):
            box(math.cos(a * 1.57) * .8, math.sin(a * 1.57) * .8, .0, .42, .42, .45, '#C99763')
    elif id in ('vending_a', 'vending_b'):
        c = '#5FA0E2' if id.endswith('a') else '#F2F4F8'
        box(0, 0, 0, 1.15, .75, 1.83, c); box(0, -.38, .85, 1.0, .02, .8, '#DDF1FB', kind='lamp', night=1.4)
        for i in range(12):
            box(-.40 + (i % 6) * .16, -.395, .95 + (i // 6) * .34, .09, .02, .2, ('#F08A76', '#F7C65A', '#3FBF7F', '#9CC8EE')[i % 4])
        box(0, -.385, .2, .6, .02, .24, '#2E4372')
    elif id == 'phone_booth':
        for x in (-.44, .44):
            for y in (-.44, .44):
                box(x, y, 0, .07, .07, 2.2, '#3FBF7F', sh='#2F8F86')
        box(0, 0, 2.14, .95, .95, .16, '#3FBF7F', sh='#2F8F86'); box(0, .3, .9, .4, .2, .6, '#F3F5FA')
    elif id.startswith('bike_') and id != 'bike_rack':
        c = '#5FA0E2' if id.endswith('a') else '#F08A76'
        r = Matrix.Rotation(math.pi / 2, 4, 'Y')
        for y in (-.55, .55):
            cone(0, y, .33 - .02, .33, .33, .04, '#3A4468', 16, r)
        box(0, 0, .55, .05, .9, .06, c); box(0, .3, .5, .05, .05, .4, c); box(0, .3, .88, .16, .26, .06, '#6B4B3E'); box(0, -.45, .5, .05, .05, .5, c); box(0, -.45, .98, .5, .05, .05, '#DDE3EE'); box(0, -.68, .7, .34, .26, .24, '#E9D8B8')
    elif id == 'bike_rack':
        for i in range(5):
            box(-1.0 + i * .5, 0, 0, .05, .8, .55, '#C3CBDC')
    elif id == 'mailbox':
        box(0, 0, 0, .3, .3, .5, '#B8413F'); box(0, 0, .45, .5, .45, .9, '#E05A50', sh='#A8508C')
    elif id == 'bench_wood':
        box(0, 0, .38, 1.6, .5, .06, '#C99763'); box(0, .27, .5, 1.6, .05, .3, '#C99763'); box(-.6, 0, 0, .06, .5, .4, '#4A5578'); box(.6, 0, 0, .06, .5, .4, '#4A5578')
    elif id == 'gacha':
        for x in (-.4, 0, .4):
            box(x, 0, 0, .38, .42, 1.3, ('#F6C6D6', '#9CC8EE', '#F7D36B')[int(x * 2.5 + 1)]); box(x, -.22, .75, .3, .02, .4, '#FFFFFF')
    else:
        S = dict(bench_stone=(1.8, .5, .45, '#DAD5DE'), bins=(1.2, .5, 1., '#6FB2A0'), planter=(1.2, .45, .6, '#C99763'), a_board=(.6, .5, .9, '#6B4B3E'), bollard=(.16, .16, .8, '#F3F5FA'), notice_board=(1.8, .2, 2., '#7B5A48'),
                 fountain_drink=(.4, .4, .95, '#DDE3EE'), pots=(.9, .5, .6, '#D98A66'), cone=(.36, .36, .7, '#F29A4A'), hedge=(2., .7, .9, '#79BD68'), crates=(.9, .6, .9, '#C99763'), boxes=(1., .8, .8, '#D9B48A'),
                 cafe_set=(1.4, 1.4, .72, '#C99763'), ac_unit=(.8, .35, .6, '#F3F5FA'), road_mirror=(.1, .1, 2.8, '#F29A4A'), flag=(.6, .04, 2.4, '#F6C6D6')).get(id, (1, 1, 1, '#FF00FF'))
        box(0, 0, 0, *S)
    me = bpy.data.meshes.new('P_' + id)
    bm.to_mesh(me); bm.free()
    for m in mats:
        me.materials.append(m)
    return me


def vehicle(kind):
    """车辆替身，用来核对泊位和站台尺寸。"""
    import bmesh
    from mathutils import Matrix
    bm = bmesh.new(); mats = []

    def box(x, y, z, w, d, h, c, sh=None, tw=1., td=1.):
        r = bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation((x, y, z + h / 2)) @ Matrix.Diagonal((w, d, h, 1)))
        for v in r['verts']:
            if v.co.z > z + h / 2:
                v.co.x = x + (v.co.x - x) * tw; v.co.y = y + (v.co.y - y) * td
        i = len(mats); mats.append(flat('V_' + c, c, sh))
        for f in {f for v in r['verts'] for f in v.link_faces}:
            f.material_index = i
        bmesh.ops.bevel(bm, geom=list({e for v in r['verts'] for e in v.link_edges}), offset=.08, segments=1, affect='EDGES', material=i)
    if kind == 'bus':
        box(0, 0, .35, 2.45, 10.2, 2.65, '#F4F7FC'); box(0, 0, .5, 2.47, 10.22, .75, '#3FBF7F', '#2F8F86'); box(0, 0, 1.5, 2.48, 9.6, 1.0, '#54709F', '#3F4F86'); box(0, -5.12, 1.4, 2.2, .04, 1.2, '#54709F', '#3F4F86')
        for y in (-3.1, 3.2):
            box(0, y, 0, 2.44, .95, .95, '#333B58')
    elif kind == 'taxi':
        box(0, 0, .28, 1.75, 4.3, .72, '#F7C65A', '#C99A7C'); box(0, .15, .98, 1.6, 2.3, .55, '#4F6696', '#3F4F86', .82, .74); box(0, .1, 1.52, 1.25, 1.6, .05, '#F7C65A'); box(0, .1, 1.56, .5, .22, .16, '#FFFDF2')
        for y in (-1.35, 1.35):
            box(0, y, 0, 1.76, .62, .62, '#333B58')
    else:                                            # 电车一节：长 20 米，沿 x
        box(0, 0, 1.15, 19.6, 2.8, 2.6, '#F4F7FC'); box(0, 0, 1.25, 19.62, 2.82, .45, '#3FBF7F', '#2F8F86'); box(0, 0, 2.25, 19.63, 2.83, .95, '#54709F', '#3F4F86')
        for i in range(4):
            box(-7.5 + i * 5, 0, 1.2, 1.3, 2.86, 2.1, '#DCE6F4')
        box(0, 0, 3.72, 18.8, 2.3, .16, '#C3CBDC'); box(0, 0, .5, 18, 2.2, .7, '#4A5578')
    me = bpy.data.meshes.new('P_' + kind)
    bm.to_mesh(me); bm.free()
    for m in mats:
        me.materials.append(m)
    return me


def surroundings(sc):
    """街区以外的路、海和远处楼影，只给预览用。"""
    # 街区外：路面、海、远处楼影
    import bmesh
    from mathutils import Matrix
    rng = random.Random(9)

    def blob(name, c, sh, items):
        bm = bmesh.new()
        for x, y, z, w, d, h in items:
            bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation((x, y, z + h / 2)) @ Matrix.Diagonal((w, d, h, 1)))
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(flat(name, c, sh))
        o = bpy.data.objects.new(name, me); o.visible_shadow = False; sc.collection.objects.link(o)
    blob('P_road', '#8D92A8', '#6E6C9A', [(0, 80, -.35, 420, 14, .33), (-80, 0, -.34, 14, 420, .33)])
    blob('P_side', '#E4DED8', '#ADA5CE', [(0, 74.5, -.2, 146, 3, .32), (0, 85.5, -.2, 420, 3, .32), (-74.5, 0, -.2, 3, 146, .32), (-85.5, 0, -.2, 3, 420, .32)])
    blob('P_sea', '#7DB8E8', '#6C9AD6', [(0, -405.2, -3.6, 1600, 640, .4), (385, 0, -3.6, 600, 1600, .4)])
    blob('P_bank', '#DAD9E2', '#A6A1CC', [(79.1, 0, -3.4, 12, 420, 3.4)])
    for t, (c, sh) in enumerate((('#EDE4DC', '#B3A8CE'), ('#D5DEEE', '#A1A4D0'), ('#F2DCD0', '#BBA2C8'))):
        it = []
        for i in range(34):
            if rng.random() < .5:
                x, y = rng.uniform(-330, 90), rng.uniform(98, 260)
            else:
                x, y = rng.uniform(-300, -98), rng.uniform(-60, 200)
            it.append((x, y, 0, rng.uniform(9, 18), rng.uniform(9, 18), rng.uniform(5, 20) + max(0, (y - 150) * .08)))
        blob('P_city%d' % t, c, sh, it)


def dress(sc, lay, near=None):
    """把 layout 里的道具、车辆放进来。"""
    me = {}
    for q in lay['props'] + [dict(id='wifi_beacon', pos=q['pos'], yaw=q['yaw'], scale=1) for q in lay['spots'] if q['kind'] == 'wifi']:
        if q['id'] not in me:
            me[q['id']] = standin_mesh(q['id'])
        o = bpy.data.objects.new('prop_' + q['id'], me[q['id']])
        x, z, y = q['pos'][0], q['pos'][1], q['pos'][2]
        o.location = (x, y, z); o.rotation_euler[2] = math.pi - math.radians(q['yaw']); o.scale = (q['scale'],) * 3
        sc.collection.objects.link(o)
    def put(m, p, yaw):
        o = bpy.data.objects.new(m.name, m); o.location = (p[0], p[2], p[1]); o.rotation_euler[2] = math.pi - math.radians(yaw); sc.collection.objects.link(o)
    if lay.get('bus_bays'):
        b = vehicle('bus')
        for i in (1,):
            q = lay['bus_bays'][i]; put(b, q['pos'], q['yaw'])
        t = vehicle('taxi')
        for q in lay['taxi_bays'][:3]:
            put(t, q['pos'], q['yaw'])
    if lay.get('train_stops') and '--train' in sys.argv:
        c = vehicle('train')
        q = lay['train_stops'][0]
        for i in range(-1, 2):
            o = bpy.data.objects.new('train', c); o.location = (q['pos'][0] + i * 20, q['pos'][2], q['pos'][1] - .3); sc.collection.objects.link(o)


# ---------------------------------------------------------------- 渲染：OpenGL 软件光栅，一张一两秒
VS = """#version 330
uniform mat4 VP; in vec3 p; in vec3 n; in vec2 uv; in vec4 col;
out vec3 wp; out vec3 wn; out vec2 t; out vec4 c;
void main(){ wp = p; wn = n; t = uv; c = col; gl_Position = VP * vec4(p, 1.); }"""
FS = """#version 330
uniform vec3 color, shade, sun, eye; uniform sampler2D tex; uniform sampler2DShadow sm; uniform mat4 SVP;
uniform int kind, mode, hasTex, check; uniform float alpha, night;
uniform int nl; uniform vec4 lp[64]; uniform vec3 lc[64];
in vec3 wp; in vec3 wn; in vec2 t; in vec4 c; out vec4 o;
float shadow(vec3 n){
  vec3 q = (SVP * vec4(wp + n * .035 + sun * .02, 1.)).xyz * .5 + .5; float s = 0.;
  for(int i = -1; i <= 1; i++) for(int j = -1; j <= 1; j++) s += texture(sm, q + vec3(i, j, 0) * .00009);
  return s / 9.; }
void main(){
  vec4 x = hasTex == 1 ? texture(tex, t) : vec4(1.);
  if(kind == 3 && x.a < .5) discard;
  if(check == 1){ if(!gl_FrontFacing && kind != 3 && kind != 4) o = vec4(1., 0., 0., 1.); else o = vec4(vec3(.25), 1.); return; }
  vec3 n = normalize(wn), k = color, h = shade;
  if(mode == 2){ x.rgb = vec3(1.); k = vec3(.93, .92, .95); h = vec3(.60, .60, .72); if(kind == 4 || kind == 5){ k = vec3(.80, .88, .96); h = vec3(.58, .64, .80); } }
  vec3 r; float a = kind == 4 ? alpha : 1.;
  if(mode == 1){
    r = h * x.rgb * vec3(.40, .47, .86) * (.62 + .13 * n.z);
    vec3 l = vec3(0.);
    for(int i = 0; i < nl; i++){ vec3 d = lp[i].xyz - wp; float q = length(d); if(q > lp[i].w) continue;
      float w = 1. - q / lp[i].w; l += lc[i] * w * w * (.35 + .65 * smoothstep(-.1, .35, dot(n, d / q))) * 1.25; }
    r += k * x.rgb * min(l, vec3(.92)); r *= c.r;
    if(kind == 6){ if(c.b > .42) r = max(r, x.rgb * vec3(1.08, .98, .78)); }
    else if(night > 0.) r = max(r, k * x.rgb * min(1., night / 1.3));
    if(kind == 4) a *= .75;
  } else {
    float f = smoothstep(.05, .10, dot(n, sun)) * smoothstep(.35, .65, shadow(n));
    r = mix(h, k, f) * x.rgb * c.r;
    if(kind == 7 && mode == 0) r = vec3(1., .97, .88);
  }
  o = vec4(r, a); }"""
SKYV = """#version 330
in vec2 q; out vec2 s; void main(){ s = q; gl_Position = vec4(q, 1., 1.); }"""
SKYF = """#version 330
uniform mat4 IV; uniform vec3 eye; uniform sampler2D tex; uniform int mode; in vec2 s; out vec4 o;
float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
void main(){ vec4 w = IV * vec4(s, 1., 1.); vec3 d = normalize(w.xyz / w.w - eye); float e = asin(clamp(d.z, -1., 1.)) / 1.5708, a = atan(d.y, d.x) / 6.28319;
  if(mode == 2){ o = vec4(.80, .85, .93, 1.); return; }
  if(mode == 1){ vec3 c = mix(vec3(.30, .34, .62), vec3(.07, .09, .26), smoothstep(-.02, .55, e)); vec2 g = floor(vec2(a * 900., e * 230.)); if(e > .03 && h(g) > .9965) c += .5 * h(g + 3.); o = vec4(c, 1.); return; }
  o = vec4(textureLod(tex, vec2(a * 2., .485 + .505 * clamp(e * 2.05, 0., .99)), 0.).rgb, 1.); }"""
KIND = dict(opaque=0, ground=0, cutout=3, glass=4, water=5, window=6, sign=8, lamp=7)
SUN = (318, 47)                                      # 太阳方位、高度：从西北偏北照来，站房和百货的正面都受光


def arrays(ob, table):
    """物体 → 每种材质一份 (pos, nrm, uv, col)。"""
    me = ob.data
    me.calc_loop_triangles()
    n = len(me.loop_triangles)
    if not n:
        return
    lt = np.empty(n * 3, np.int32); me.loop_triangles.foreach_get('loops', lt)
    mi = np.empty(n, np.int32); me.loop_triangles.foreach_get('material_index', mi)
    vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', vi)
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co)
    nr = np.empty(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get('vector', nr)
    M = np.array(ob.matrix_world)
    P = (co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])[vi[lt]]
    N = (nr.reshape(-1, 3) @ np.linalg.inv(M[:3, :3]))[lt]
    U = np.zeros((n * 3, 2), np.float32)
    if me.uv_layers:
        u = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', u); U = u.reshape(-1, 2)[lt]
    C = np.ones((n * 3, 4), np.float32)
    if 'Col' in me.color_attributes:
        q = np.empty(len(me.loops) * 4, np.float32); me.color_attributes['Col'].data.foreach_get('color_srgb', q); C = q.reshape(-1, 4)[lt]
    A = np.concatenate([P, N, U, C], 1).astype(np.float32).reshape(n, 36)
    for i in np.unique(mi):
        table.setdefault(me.materials[i].name.split('.')[0], []).append(A[mi == i])


def look(p, q):
    f = np.array(q, float) - p; f /= np.linalg.norm(f)
    u = np.array((0., 1., 0.) if abs(f[2]) > .999 else (0., 0., 1.))
    r = np.cross(f, u); r /= np.linalg.norm(r); u = np.cross(r, f)
    V = np.eye(4); V[0, :3], V[1, :3], V[2, :3] = r, u, -f
    V[:3, 3] = -V[:3, :3] @ np.array(p, float)
    return V


def persp(lens, asp, n=.08, f=1600.):
    x = lens / 18.
    return np.array([[x, 0, 0, 0], [0, x * asp, 0, 0], [0, 0, (f + n) / (n - f), 2 * f * n / (n - f)], [0, 0, -1, 0]])


def ortho(w, h, n, f):
    return np.array([[2 / w, 0, 0, 0], [0, 2 / h, 0, 0], [0, 0, -2 / (f - n), -(f + n) / (f - n)], [0, 0, 0, 1.]])


class Renderer:
    def __init__(s, texdir, lay):
        import moderngl as gl
        from PIL import Image
        s.gl, s.lay = gl, lay
        s.lamps = list(lay['lamps'])                 # 路灯道具自带的光，替身也得亮
        for q in lay['props']:
            if q['id'] in ('lamp_street', 'lamp_retro'):
                r, h, R = (1.05, 5.6, 10) if q['id'] == 'lamp_street' else (0., 3.4, 6)
                t = math.radians(q['yaw'])
                s.lamps.append(dict(pos=[q['pos'][0] + r * math.sin(t), q['pos'][1] + h, q['pos'][2] + r * math.cos(t)], color='#FFE3B4', range=R))
        s.x = gl.create_context(standalone=True, backend='egl')
        s.prog = s.x.program(vertex_shader=VS, fragment_shader=FS)
        s.sky = s.x.program(vertex_shader=SKYV, fragment_shader=SKYF)
        s.dep = s.x.program(vertex_shader='#version 330\nuniform mat4 VP; in vec3 p; in vec2 uv; out vec2 t; void main(){ t = uv; gl_Position = VP * vec4(p, 1.); }',
                            fragment_shader='#version 330\nuniform sampler2D tex; uniform int cut; in vec2 t; void main(){ if(cut == 1 && texture(tex, t).a < .5) discard; }')
        s.tex = {}
        def load(im):
            t = s.x.texture(im.size, 4, im.transpose(Image.FLIP_TOP_BOTTOM).convert('RGBA').tobytes()); t.build_mipmaps(); t.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR); t.anisotropy = 8.; return t
        for q in MATS.values():
            if q['tex'] and q['tex'] not in s.tex:
                s.tex[q['tex']] = load(Image.open(Path(texdir) / q['tex']))
        import tex
        s.tex['sky'] = load(tex.panorama(2048, 1024).out())
        s.batch = {}
        s.quad = s.x.vertex_array(s.sky, [(s.x.buffer(np.array([-1, -1, 3, -1, -1, 3], np.float32).tobytes()), '2f', 'q')])

    def load(s, objs):
        t = {}
        for o in objs:
            if o.type == 'MESH':
                arrays(o, t)
        for n, a in t.items():
            a = np.concatenate(a)
            q = MATS.get(n) or FLAT[n]
            b = s.x.buffer(a.tobytes())
            s.batch[n] = dict(q=q, a=a, n=len(a), vao=s.x.vertex_array(s.prog, [(b, '3f 3f 2f 4f', 'p', 'n', 'uv', 'col')]), dep=s.x.vertex_array(s.dep, [(b, '3f 12x 2f 16x', 'p', 'uv')]) if q['kind'] != 'glass' else None)
        s.tris = sum(b['n'] for b in s.batch.values())
        s.shadow = None

    def shadows(s, n=8192):
        az, el = math.radians(SUN[0]), math.radians(SUN[1])
        d = np.array((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
        s.sun = d
        V = look(d * 300 + np.array((0, -6., 0)), (0, -6., 0))
        s.SVP = ortho(214, 214, 100, 500) @ V
        s.shadow = s.x.depth_texture((n, n)); s.shadow.compare_func = '<='; s.shadow.filter = (s.gl.LINEAR, s.gl.LINEAR); s.shadow.repeat_x = s.shadow.repeat_y = False
        f = s.x.framebuffer(depth_attachment=s.shadow); f.use(); f.clear(depth=1.)
        s.x.enable_only(s.gl.DEPTH_TEST)
        s.dep['VP'].write(s.SVP.T.astype(np.float32).tobytes())
        for n_, b in s.batch.items():
            if b['dep'] is None or n_ in ('P_sea', 'P_road', 'P_side', 'P_bank') or n_.startswith('P_city'):
                continue
            cut = b['q']['kind'] == 'cutout'
            s.dep['cut'].value = int(cut)
            if cut: s.tex[b['q']['tex']].use(0); s.dep['tex'].value = 0
            b['dep'].render()

    def shot(s, p, q, lens, W, H, mode='day', ss=2, orth=None, check=False):
        gl, x, g = s.gl, s.x, s.prog
        if s.shadow is None: s.shadows()
        w, h = W * ss, H * ss
        fb = x.framebuffer(x.renderbuffer((w, h), 4, samples=4), x.depth_renderbuffer((w, h), samples=4)); fb.use(); fb.clear(0, 0, 0, 1)
        P = ortho(orth, orth * H / W, 1, 900) if orth else persp(lens, W / H)
        VP = P @ look(p, q)
        m = dict(day=0, night=1, clay=2)[mode]
        x.enable_only(gl.NOTHING)
        if not orth and not check:
            s.tex['sky'].use(0); s.sky['tex'].value = 0; s.sky['mode'].value = m
            s.sky['IV'].write(np.linalg.inv(VP).T.astype(np.float32).tobytes()); s.sky['eye'].value = tuple(float(v) for v in p); s.quad.render()
        def put(k, v):
            if k in g: g[k].value = v
        g['VP'].write(VP.T.astype(np.float32).tobytes()); g['SVP'].write(s.SVP.T.astype(np.float32).tobytes())
        put('sun', tuple(float(v) for v in s.sun)); put('mode', m); put('sm', 1); put('tex', 0); put('check', int(check)); s.shadow.use(1)
        L = sorted(s.lamps, key=lambda l: math.dist((l['pos'][0], l['pos'][2]), q[:2]) + .4 * math.dist((l['pos'][0], l['pos'][2]), p[:2]))[:64] if m == 1 else []
        put('nl', len(L))
        if L:
            a = np.zeros((64, 4), np.float32); c = np.zeros((64, 3), np.float32)
            for i, l in enumerate(L):
                a[i] = (l['pos'][0], l['pos'][2], l['pos'][1], l['range'] * 1.25); c[i] = srgb(l['color'])
            g['lp'].write(a.tobytes()); g['lc'].write(c.tobytes())
        def draw(b, vao, n=-1):
            k = b['q']
            put('color', tuple(srgb(k['color']))); put('shade', tuple(srgb(k['shade']))); put('kind', KIND[k['kind']]); put('alpha', k.get('alpha', 1.)); put('night', float(k.get('night', 0))); put('hasTex', int(bool(k['tex'])))
            if k['tex']: s.tex[k['tex']].use(0)
            vao.render()
        x.enable_only(gl.DEPTH_TEST)
        for b in s.batch.values():
            if b['q']['kind'] != 'glass':
                if check or b['q']['kind'] == 'cutout': x.disable(gl.CULL_FACE)
                else: x.enable(gl.CULL_FACE)
                draw(b, b['vao'])
        x.enable(gl.CULL_FACE); x.enable(gl.BLEND); x.blend_func = gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA; fb.depth_mask = False
        for b in s.batch.values():
            if b['q']['kind'] == 'glass' and not check:
                a = b['a']; c = a.reshape(-1, 3, 12)[:, :, :3].mean(1) - np.array(p, np.float32)
                o = np.argsort(-(c * c).sum(1), kind='stable')
                v = x.vertex_array(g, [(x.buffer(a[o].tobytes()), '3f 3f 2f 4f', 'p', 'n', 'uv', 'col')]); draw(b, v)
        r = x.framebuffer(x.texture((w, h), 4)); x.copy_framebuffer(r, fb)
        from PIL import Image
        im = Image.frombytes('RGB', (w, h), r.read(components=3)).transpose(Image.FLIP_TOP_BOTTOM)
        for f in (fb, r): f.release()
        return im.resize((W, H), Image.LANCZOS) if ss > 1 else im


def open_scene(blend, layp, bare=False, far=False):
    """打开 blend，摆好道具，返回 (Renderer, layout)。"""
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    sc = bpy.context.scene
    lay = json.loads(Path(layp).read_text(encoding='utf-8'))
    objs = [o for o in bpy.data.objects if o.type == 'MESH' and (o.name == 'V_far' if far else o.name.startswith(('V_', 'A_')) and o.name != 'V_far')]
    h = bpy.data.objects.get('A_ClockHour')
    if h:                                            # 建模时指向 12 点，预览摆成 10:08
        h.rotation_euler[1] = -math.radians(10 * 30 + 4); bpy.data.objects['A_ClockMinute'].rotation_euler[1] = -math.radians(48)
    keep = set(bpy.data.objects)
    if not bare:
        surroundings(sc); dress(sc, lay)
    bpy.context.view_layer.update()
    return lay, objs + [o for o in bpy.data.objects if o not in keep]


def main():
    A = sys.argv[1:]
    opt = lambda n, d: A[A.index(n) + 1] if n in A else d
    out = Path(A[0]); out.mkdir(parents=True, exist_ok=True)
    mode = opt('--mode', 'day')
    blend = Path(opt('--blend', HERE / 'station.blend')).resolve()
    game = HERE.parents[2] / 'game/Assets/SystemPrompt/Resources/World/station'
    layp = Path(opt('--layout', blend.parent / 'layout.json' if (blend.parent / 'layout.json').exists() else game / 'layout.json'))
    W, H = (int(v) for v in opt('--size', '1280x720').split('x'))
    lay, objs = open_scene(blend, layp, '--bare' in A, '--far' in A)
    r = Renderer(opt('--tex', layp.parent / 'tex'), lay)
    r.load(objs)
    import time
    t = time.time()
    for q in opt('--shots', 'north,west,ring,front,hall,platform,store,bus').split(','):
        name, _, md = q.partition(':')
        md = md or mode
        p, a, f = SHOTS[name] if name in SHOTS else (lambda v: (v[:3], v[3:6], v[6]))([float(x) for x in name.split('/')[1:]])
        name = name.split('/')[0]
        im = r.shot(p, a, f, *((H, H) if name == 'top' else (W, H)), md, int(opt('--ss', 2)), orth=172 if name == 'top' else None, check='--check' in A)
        im.save(out / ('%s%s.jpg' % (name, '' if md == 'day' else '_' + md)), quality=92)
    print('%d 三角面，渲染 %.1f 秒' % (r.tris, time.time() - t))


if __name__ == '__main__':
    main()
