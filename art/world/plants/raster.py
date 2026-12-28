"""预览渲染器：用 bpy 自带的 gpu 模块离屏画，公式和规格一致。

亮 = color×贴图，暗 = shade×贴图，N·L 硬边分段，再乘顶点色 R，全程在 Gamma 空间算；叶子双面、法线不翻面、alpha 0.5 裁切。
太阳投影是一张正交深度图。贴图自己建 mip 链（逐级保住裁切覆盖率），远处的树不会变秃，和 Unity 开 Preserve Coverage 一致。
EEVEE 在没有显卡的机器上一张要十几秒到几分钟，这里不到一秒。
"""
import math
import numpy as np
import gpu
from gpu_extras.batch import batch_for_shader
from mathutils import Matrix, Vector
from pathlib import Path
from PIL import Image

LV = 6
_ready = False


def init():
    global _ready
    if not _ready:
        gpu.init()
        _ready = True


def hex3(s):
    return tuple(int(s[i:i + 2], 16) / 255 for i in (1, 3, 5))


def gtex(a, fmt='RGBA8'):
    init()
    a = np.ascontiguousarray(a, np.float32)
    h, w = a.shape[:2]
    t = gpu.types.GPUTexture((w, h), format=fmt, data=gpu.types.Buffer('FLOAT', a.size, a.reshape(-1)))
    t.filter_mode(True)
    t.extend_mode('REPEAT')
    return t


def mips(path_or_array, cutout):
    """mip 链。cutout 时逐级缩放 alpha，使过 0.5 的面积和原图一样。"""
    a = np.asarray(Image.open(path_or_array).convert('RGBA'), np.float32) / 255 if isinstance(path_or_array, (str, Path)) else path_or_array
    if a.shape[2] == 3:
        a = np.dstack([a, np.ones(a.shape[:2], np.float32)])
    a = a[::-1].astype(np.float32)
    out = [gtex(a)]
    B = 256 * a.shape[0] // 2048 if a.shape[0] >= 2048 else a.shape[0]
    def cover(x, n):
        k = x.shape[0] // n
        return (x.reshape(n, k, n, k) > .5).mean((1, 3))
    n = 8
    ref = cover(a[..., 3], n) if cutout else None
    for _ in range(LV - 1):
        h, w = a.shape[0] // 2, a.shape[1] // 2
        a = a.reshape(h, 2, w, 2, 4).mean((1, 3))
        b = a
        if cutout:       # 逐块二分求缩放
            k = h // n
            lo, hi = np.full((n, n), .2), np.full((n, n), 4.)
            for _ in range(12):
                m = (lo + hi) / 2
                c = cover(a[..., 3] * np.repeat(np.repeat(m, k, 0), k, 1), n)
                lo, hi = np.where(c < ref, m, lo), np.where(c < ref, hi, m)
            s = np.where((ref > .001) & (ref < .999), (lo + hi) / 2, 1.)
            b = a.copy(); b[..., 3] = np.clip(a[..., 3] * np.repeat(np.repeat(s, k, 0), k, 1), 0, 1)
        out.append(gtex(b))
    return out


# ------------------------------------------------------------------ 着色器
def _shaders():
    I = gpu.types.GPUShaderCreateInfo
    vin = lambda i: (i.vertex_in(0, 'VEC3', 'pos'), i.vertex_in(1, 'VEC3', 'nrm'), i.vertex_in(2, 'VEC2', 'uv'), i.vertex_in(3, 'VEC3', 'col'))
    lib = 'vec4 smp(vec2 u){ vec2 a=dFdx(u)*texel, b=dFdy(u)*texel; float l=clamp(0.5*log2(max(max(dot(a,a),dot(b,b)),1e-12))+lodb,0.0,4.999);' \
          ' int i=int(l); float f=fract(l); vec4 p,q;' + \
          ''.join(f'if(i=={k}){{p=texture(t{k},u);q=texture(t{k + 1},u);}}' for k in range(LV - 1)) + ' return mix(p,q,f);}\n'
    def common(i):
        i.push_constant('MAT4', 'VP'); i.push_constant('FLOAT', 'texel'); i.push_constant('FLOAT', 'lodb'); i.push_constant('INT', 'useTex'); i.push_constant('INT', 'cut')
        for k in range(LV):
            i.sampler(k, 'FLOAT_2D', f't{k}')
    s = I(); common(s); vin(s)
    f = gpu.types.GPUStageInterfaceInfo('sif'); f.smooth('VEC2', 'vUV'); f.smooth('FLOAT', 'vZ'); f.smooth('FLOAT', 'vK'); s.vertex_out(f)
    s.fragment_out(0, 'VEC4', 'o')
    s.vertex_source('void main(){ gl_Position=VP*vec4(pos,1.0); vUV=uv; vZ=gl_Position.z*0.5+0.5; vK=nrm.x+col.x; }')
    s.fragment_source(lib + 'void main(){ if(useTex==1 && cut==1 && smp(vUV).a<0.5) discard; o=vec4(vZ,0.0,0.0,1.0); }')
    m = I(); common(m); vin(m)
    f = gpu.types.GPUStageInterfaceInfo('mif'); f.smooth('VEC3', 'vN'); f.smooth('VEC3', 'vW'); f.smooth('VEC2', 'vUV'); f.smooth('VEC3', 'vC'); m.vertex_out(f)
    for t, n in (('MAT4', 'LVP'), ('VEC4', 'color'), ('VEC4', 'shade'), ('VEC4', 'sun'), ('VEC4', 'eye'), ('VEC4', 'haze'), ('VEC4', 'hazep'), ('VEC4', 'night'), ('FLOAT', 'wuv'), ('FLOAT', 'recv'), ('FLOAT', 'glow'), ('INT', 'nl')):
        m.push_constant(t, n)
    m.push_constant('VEC4', 'lp', 14); m.push_constant('VEC4', 'lc', 14)
    m.sampler(LV, 'FLOAT_2D', 'smap')
    m.fragment_out(0, 'VEC4', 'o')
    m.vertex_source('void main(){ gl_Position=VP*vec4(pos,1.0); vN=nrm; vW=pos; vUV=wuv>0.0?pos.xy*wuv:uv; vC=col; }')
    m.fragment_source(lib + '''
float shadow(vec3 w){
  vec4 q=LVP*vec4(w,1.0); vec3 p=q.xyz*0.5+0.5;
  if(p.x<0.0||p.x>1.0||p.y<0.0||p.y>1.0) return 1.0;
  float s=0.0; vec2 px=vec2(0.7/4096.0);
  for(int i=0;i<4;i++){ vec2 d=vec2(i%2==0?-1.0:1.0, i<2?-1.0:1.0)*px; s+=texture(smap,p.xy+d).r<p.z-sun.w?0.0:0.25; }
  return smoothstep(0.35,0.65,s);
}
void main(){
  vec4 t=vec4(1.0);
  if(useTex==1){ t=smp(vUV); if(cut==1 && t.a<0.5) discard; }
  vec3 N=normalize(vN);
  float lit=smoothstep(-0.015,0.015,dot(N,sun.xyz));
  if(recv>0.0) lit*=mix(1.0,shadow(vW+N*0.02),recv);
  vec3 c=mix(shade.rgb,color.rgb,lit)*t.rgb*vC.r;
  vec3 add=vec3(0.0);
  for(int i=0;i<nl;i++){ vec3 d=lp[i].xyz-vW; float r=length(d); float a=clamp(1.0-r/lp[i].w,0.0,1.0); a*=a;
    float k=clamp(dot(N,d/max(r,1e-3))*0.6+0.4,0.0,1.0); k=smoothstep(0.30,0.36,k)*0.55+smoothstep(0.66,0.72,k)*0.45; add+=lc[i].rgb*a*k; }
  c=c*night.rgb+t.rgb*color.rgb*vC.r*min(add,vec3(1.15));
  c=mix(c,color.rgb*t.rgb,glow);
  float z=length(eye.xyz-vW); float h=(1.0-exp(-max(z-hazep.x,0.0)/hazep.y))*hazep.z;
  o=vec4(mix(c,haze.rgb,h),1.0);
}''')
    k = I(); k.push_constant('MAT4', 'IVP'); k.push_constant('VEC4', 'eye'); k.push_constant('FLOAT', 'yaw'); k.sampler(0, 'FLOAT_2D', 'sky'); k.vertex_in(0, 'VEC3', 'pos')
    f = gpu.types.GPUStageInterfaceInfo('kif'); f.smooth('VEC2', 'vP'); k.vertex_out(f); k.fragment_out(0, 'VEC4', 'o')
    k.vertex_source('void main(){ gl_Position=vec4(pos.xy,0.9999,1.0); vP=pos.xy; }')
    k.fragment_source('void main(){ vec4 w=IVP*vec4(vP,1.0,1.0); vec3 d=normalize(w.xyz/w.w-eye.xyz); float a=atan(d.y,d.x)/6.2831853+yaw; float e=asin(clamp(d.z,-1.0,1.0))/3.14159265+0.5; o=vec4(textureLod(sky,vec2(fract(a),e),0.0).rgb,1.0); }')
    c = gpu.shader.create_from_info
    return c(s), c(m), c(k)


_sh = None


def shaders():
    global _sh
    if _sh is None:
        init(); _sh = _shaders()
    return _sh


# ------------------------------------------------------------------ 场景
class Scene:
    """收集几何（numpy），同材质合成一个批次。"""

    def __init__(s, sun, sky=None, sky_yaw=0., haze=None, night=None):
        shaders()
        s.sun, s.sky, s.sky_yaw, s.haze, s.night, s.lamps = Vector(sun).normalized(), sky, sky_yaw, haze, night, []
        s.mat, s.geo, s.batch = {}, {}, None
        s.white = [gtex(np.ones((4, 4, 4), np.float32))] * LV

    def material(s, name, color='#FFFFFF', shade='#B0A6CE', tex=None, cut=False, recv=1., wuv=0., cast=True, glow=0., size=2048, mode='main'):
        s.mat[name] = dict(color=hex3(color), shade=hex3(shade), tex=tex, cut=cut, recv=recv, wuv=wuv, cast=cast, glow=glow, size=size)
        s.geo.setdefault(name, [])
        return name

    def add(s, a, loc=(0, 0, 0), yaw=0., scale=1., remap=None):
        """a: grow.Mesh.arrays() 那样的字典。"""
        r = math.radians(yaw)
        R = np.array([[math.cos(r), -math.sin(r), 0], [math.sin(r), math.cos(r), 0], [0, 0, 1]])
        P = a['P'] @ R.T * scale + np.asarray(loc, float)
        N = a['N'] @ R.T
        M = np.asarray(a['M'])
        for n in dict.fromkeys(a['M']):
            t = a['T'][M == n].ravel()
            s.geo[remap or n].append((P[t], N[t], a['UV'][t], a['C'][t]))
        s.batch = None

    def prim(s, P, N, T, mat, UV=None, ao=1.):
        P, N, T = np.asarray(P, float), np.asarray(N, float), np.asarray(T, int).ravel()
        C = np.zeros((len(P), 3)); C[:, 0] = ao
        UV = np.zeros((len(P), 2)) if UV is None else np.asarray(UV, float)
        s.geo[mat].append((P[T], N[T], UV[T], C[T])); s.batch = None

    def plane(s, x0, x1, y0, y1, z, mat):
        s.prim([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(0, 0, 1)] * 4, [(0, 1, 2), (0, 2, 3)], mat)

    def quad(s, p, mat):
        p = np.asarray(p, float); n = np.cross(p[1] - p[0], p[2] - p[0]); n = n / np.linalg.norm(n)
        s.prim(p, np.repeat(n[None], len(p), 0), [(0, i, i + 1) for i in range(1, len(p) - 1)], mat)

    def box(s, size, loc, mat, yaw=0., bevel=0.):
        """长方体，loc 为底面中心；bevel>0 时上沿四边倒角。"""
        x, y, z = size[0] / 2, size[1] / 2, size[2]
        r = math.radians(yaw); c, d = math.cos(r), math.sin(r)
        def q(*pts): s.quad([(loc[0] + a * c - b * d, loc[1] + a * d + b * c, loc[2] + h) for a, b, h in pts], mat)
        b = bevel; h = z - b; X, Y = x - b, y - b
        q((-x, -y, 0), (x, -y, 0), (x, -y, h), (-x, -y, h)); q((x, y, 0), (-x, y, 0), (-x, y, h), (x, y, h))
        q((x, -y, 0), (x, y, 0), (x, y, h), (x, -y, h)); q((-x, y, 0), (-x, -y, 0), (-x, -y, h), (-x, y, h))
        q((-X, -Y, z), (X, -Y, z), (X, Y, z), (-X, Y, z))
        if b:
            q((-x, -y, h), (x, -y, h), (X, -Y, z), (-X, -Y, z)); q((x, y, h), (-x, y, h), (-X, Y, z), (X, Y, z))
            q((x, -y, h), (x, y, h), (X, Y, z), (X, -Y, z)); q((-x, y, h), (-x, -y, h), (-X, -Y, z), (-X, Y, z))

    def cyl(s, a, b, r0, r1, mat, sides=14, cap=True):
        a, b = np.asarray(a, float), np.asarray(b, float)
        t = (b - a) / np.linalg.norm(b - a)
        e = np.cross(t, [.3, 1, .1]); e /= np.linalg.norm(e); f = np.cross(t, e)
        an = 2 * np.pi * np.arange(sides) / sides
        n = np.cos(an)[:, None] * e + np.sin(an)[:, None] * f
        P = np.vstack([a + n * r0, b + n * r1]); k = sides
        s.prim(P, np.vstack([n, n]), [q for i in range(k) for q in ((i, (i + 1) % k, k + (i + 1) % k), (i, k + (i + 1) % k, k + i))], mat)
        if cap:
            s.prim(np.vstack([b[None], b + n * r1]), np.repeat(t[None], k + 1, 0), [(0, 1 + i, 1 + (i + 1) % k) for i in range(k)], mat)

    def ball(s, c, r, mat, seg=14, rng=9):
        c, r = np.asarray(c, float), np.broadcast_to(np.asarray(r, float), (3,))
        th, ph = np.linspace(0, np.pi, rng), 2 * np.pi * np.arange(seg) / seg
        d = np.stack([np.sin(th)[:, None] * np.cos(ph), np.sin(th)[:, None] * np.sin(ph), np.repeat(np.cos(th)[:, None], seg, 1)], -1).reshape(-1, 3)
        N = d / r; N /= np.linalg.norm(N, axis=1, keepdims=True)
        t = [q for i in range(rng - 1) for j in range(seg) for q in ((i * seg + j, (i + 1) * seg + j, (i + 1) * seg + (j + 1) % seg), (i * seg + j, (i + 1) * seg + (j + 1) % seg, i * seg + (j + 1) % seg))]
        s.prim(c + d * r, N, t, mat)

    def person(s, loc, mat, h=1.62, yaw=0.):
        """比例参照：1.62 米的简化人形。"""
        x, y, z = loc
        r = math.radians(yaw); c, d = math.cos(r), math.sin(r)
        def at(a, b, e): return (x + a * c - b * d, y + a * d + b * c, z + e * h)
        s.ball(at(0, 0, .925), (.105, .115, .125), mat)
        s.cyl(at(0, 0, .50), at(0, 0, .80), .15, .175, mat); s.ball(at(0, 0, .80), (.175, .12, .07), mat)
        for k in (-1, 1):
            s.cyl(at(k * .075, 0, 0), at(k * .075, 0, .52), .055, .080, mat)
            s.cyl(at(k * .20, 0, .80), at(k * .24, -.03, .46), .045, .036, mat)

    def bake(s):
        sh, mn, sk = shaders()
        s.batch = {}
        lo, hi = np.full(3, 1e9), np.full(3, -1e9)
        for n, g in s.geo.items():
            if not g:
                continue
            P, N, UV, C = (np.concatenate([x[i] for x in g]).astype(np.float32) for i in range(4))
            s.batch[n] = (batch_for_shader(mn, 'TRIS', dict(pos=P, nrm=N, uv=UV, col=C)), batch_for_shader(sh, 'TRIS', dict(pos=P, nrm=N, uv=UV, col=C)), len(P) // 3)
        s.quad_b = batch_for_shader(sk, 'TRIS', dict(pos=[(-1, -1, 0), (3, -1, 0), (-1, 3, 0)]))
        s.smap = None

    def _tex(s, sh, m, lodb):
        t = m['tex'] or s.white
        for k in range(LV):
            sh.uniform_sampler(f't{k}', t[k])
        sh.uniform_float('texel', float(m['size'])); sh.uniform_float('lodb', lodb)
        sh.uniform_int('useTex', int(m['tex'] is not None)); sh.uniform_int('cut', int(m['cut']))

    def shadow_map(s, center, half, depth=60., size=4096):
        """正交深度图，覆盖 center 周围 half 米。"""
        if s.batch is None:
            s.bake()
        sh = shaders()[0]
        q = Vector((0, 0, 1)).rotation_difference(s.sun)
        V = (Matrix.Translation(Vector(center)) @ q.to_matrix().to_4x4()).inverted()
        O = Matrix(((1 / half, 0, 0, 0), (0, 1 / half, 0, 0), (0, 0, -1 / depth, 0), (0, 0, 0, 1)))
        s.LVP = O @ V
        s.texel_w = 2 * half / size
        col = gpu.types.GPUTexture((size, size), format='R32F'); dep = gpu.types.GPUTexture((size, size), format='DEPTH_COMPONENT32F')
        fb = gpu.types.GPUFrameBuffer(depth_slot=dep, color_slots=[col])
        with fb.bind():
            fb.clear(color=(1, 1, 1, 1), depth=1.)
            gpu.state.depth_test_set('LESS_EQUAL'); gpu.state.depth_mask_set(True); gpu.state.face_culling_set('NONE'); gpu.state.blend_set('NONE')
            for n, (_, b, _) in s.batch.items():
                m = s.mat[n]
                if not m['cast']:
                    continue
                sh.bind(); sh.uniform_float('VP', s.LVP); s._tex(sh, m, -1.)
                b.draw(sh)
        s.smap, s._keep, s.bias = col, (dep, fb), .06 / depth
        col.filter_mode(False)

    def shot(s, path, pos, target, lens=35, w=1280, h=720, ss=3, roll=0., clay=False, quality=93):
        if s.batch is None:
            s.bake()
        if s.smap is None:
            s.shadow_map(target, 30)
        _, mn, sk = shaders()
        W, H = w * ss, h * ss
        pos, target = Vector(pos), Vector(target)
        R = (target - pos).to_track_quat('-Z', 'Y').to_matrix().to_4x4()
        if roll:
            R = R @ Matrix.Rotation(math.radians(roll), 4, 'Z')
        V = (Matrix.Translation(pos) @ R).inverted()
        f = lens / 18. ; n, fr = .08, 900.
        Pm = Matrix(((f, 0, 0, 0), (0, f * w / h, 0, 0), (0, 0, -(fr + n) / (fr - n), -2 * fr * n / (fr - n)), (0, 0, -1, 0)))
        VP = Pm @ V
        off = gpu.types.GPUOffScreen(W, H, format='RGBA8')
        with off.bind():
            fb = gpu.state.active_framebuffer_get()
            fb.clear(color=(.62, .80, .95, 1), depth=1.)
            gpu.state.face_culling_set('NONE'); gpu.state.blend_set('NONE')
            if s.sky is not None:
                gpu.state.depth_test_set('NONE'); gpu.state.depth_mask_set(False)
                sk.bind(); sk.uniform_float('IVP', VP.inverted()); sk.uniform_float('eye', (*pos, 0)); sk.uniform_float('yaw', s.sky_yaw / 360); sk.uniform_sampler('sky', s.sky)
                s.quad_b.draw(sk)
            gpu.state.depth_test_set('LESS_EQUAL'); gpu.state.depth_mask_set(True)
            mn.bind()
            hz = s.haze or ('#FFFFFF', 1e6, 1., 0.)
            for nme, (b, _, _) in s.batch.items():
                m = s.mat[nme]
                mn.bind()
                mn.uniform_float('VP', VP); mn.uniform_float('LVP', s.LVP)
                cl = (.94, .93, .96) if clay else m['color']; sd = (.66, .64, .78) if clay else m['shade']
                mn.uniform_float('color', (*cl, 1)); mn.uniform_float('shade', (*sd, 1))
                mn.uniform_float('sun', (*s.sun, s.bias)); mn.uniform_float('eye', (*pos, 1))
                mn.uniform_float('haze', (*hex3(hz[0]), 1)); mn.uniform_float('hazep', (hz[1], hz[2], hz[3], 0))
                mn.uniform_float('night', (*(s.night or (1, 1, 1)), 1))
                mn.uniform_float('wuv', m['wuv']); mn.uniform_float('recv', m['recv'] if s.night is None else 0.); mn.uniform_float('glow', m['glow'] if s.night else 0.)
                L = sorted(s.lamps, key=lambda l: (Vector(l[0]) - pos).length)[:14]
                mn.uniform_int('nl', len(L))
                pad = L + [((0, 0, 0), 1., (0, 0, 0))] * (14 - len(L))
                for u, v in (('lp', [(*l[0], l[1]) for l in pad]), ('lc', [(*l[2], 0) for l in pad])):
                    mn.uniform_vector_float(mn.uniform_from_name(u), np.array(v, np.float32).tobytes(), 4, 14)
                mm = dict(m)
                if clay:      # 白模：贴图只留 alpha
                    mm['tex'] = [s.clay_of(t) for t in m['tex']] if m['cut'] else None
                s._tex(mn, mm, math.log2(ss) - .35)
                mn.uniform_sampler('smap', s.smap)
                b.draw(mn)
            buf = fb.read_color(0, 0, W, H, 4, 0, 'UBYTE')
        a = np.asarray(buf).reshape(H, W, 4)[::-1, :, :3].astype(np.float32)
        a = a.reshape(h, ss, w, ss, 3).mean((1, 3))
        off.free()
        im = Image.fromarray((a + .5).astype(np.uint8))
        if path:
            Path(path).parent.mkdir(parents=True, exist_ok=True)
            im.save(path, quality=quality, subsampling=0)
        return im

    _clay = {}

    def clay_of(s, t):
        if id(t) not in s._clay:
            d = np.asarray(t.read()).astype(np.float32).reshape(t.height, t.width, 4)
            d = d / 255 if d.max() > 1.5 else d.copy()
            d[..., :3] = 1
            s._clay[id(t)] = (gtex(d), t)
        return s._clay[id(t)][0]


# ------------------------------------------------------------------ 天空和地面贴图（只用于预览）
def sky_texture(night=False, seed=5, w=4096, h=2048):
    """赛璐璐天空：竖向渐变加一朵朵积云。云顶鼓、云底平，迎光面白，背光面淡蓝，越近地平线越小越淡。"""
    rng = np.random.default_rng(seed)
    el = np.linspace(-90, 90, h, dtype=np.float32)[:, None]
    t = np.clip(el / 70, 0, 1) ** .62
    top, mid, hor = (np.array(hex3(c), np.float32) for c in (('#3F8FE6', '#86C5F6', '#E3F4FD') if not night else ('#0F173D', '#252E6E', '#6A64A4')))
    c = np.where(t[..., None] < .5, hor + (mid - hor) * (t[..., None] * 2), mid + (top - mid) * (t[..., None] * 2 - 1))
    img = np.broadcast_to(c, (h, w, 3)).astype(np.float32).copy()
    tones = [np.array(hex3(c), np.float32) for c in (('#FFFFFF', '#E4EFFC', '#C4D9F4') if not night else ('#4C549C', '#3B4486', '#2E3674'))]
    px = w / 360.
    clouds = [(rng.uniform(0, 360), e, rng.uniform(*q)) for e, n, q in ((4.5, 26, (2.2, 4.5)), (9, 18, (3., 6.)), (16, 12, (4.5, 8.5)), (27, 8, (6., 11.)), (40, 5, (7., 12.))) for _ in range(n)]
    for cx, e, L in clouds:
        e = e * rng.uniform(.85, 1.2)
        L, cx, cy = L * px, cx * px, (e + 90) / 180 * h
        x0, y0, y1 = int(cx - L * 1.5), int(cy - 4), int(min(h, cy + L * 1.1))
        yy, xx = np.mgrid[y0:y1, x0:int(cx + L * 1.5)].astype(np.float32)
        d, d2, d3 = (np.full(yy.shape, -1e3, np.float32) for _ in range(3))
        hump = rng.uniform(-.35, .35)
        U = np.r_[rng.uniform(-1, 1, 11), rng.uniform(-.9, .9, 16)]
        for i, u in enumerate(U):
            env = max(.10, 1 - abs((u - hump) / (1.05 + hump * np.sign(u - hump))) ** 1.5)
            r = L * (.30 if i < 11 else .15) * env * rng.uniform(.75, 1.15) + L * .03
            qx, qy = cx + u * L, cy + (r * rng.uniform(.0, .5) if i < 11 else L * .36 * env * rng.uniform(.55, 1.15))
            D = np.hypot(xx - qx, yy - qy); d = np.maximum(d, r - D)
            d2 = np.maximum(d2, r * .98 - np.hypot(xx - qx + r * .16, yy - qy - r * .30)); d3 = np.maximum(d3, r * 1.02 - np.hypot(xx - qx + r * .05, yy - qy - r * .10))
        d = np.minimum(d, yy - cy - 1.5 * np.sin((xx - cx) / L * 9))
        a = np.clip(d / 1.5 + .5, 0, 1) * np.interp(e, [3, 14], [.62, .97])
        col = tones[2] + (tones[1] - tones[2]) * np.clip((d3 - L * .02) / 2. + .5, 0, 1)[..., None]
        col = col + (tones[0] - col) * np.clip(d2 / 2. + .5, 0, 1)[..., None]
        ix = np.arange(x0, x0 + yy.shape[1]) % w
        img[y0:y1, ix] = img[y0:y1, ix] * (1 - a[..., None]) + col * a[..., None]
    if night:
        for _ in range(520):
            x, y = rng.integers(w - 4), int((rng.uniform(14, 86) + 90) / 180 * h)
            r = rng.uniform(1.1, 2.6)
            yy, xx = np.mgrid[-3:4, -3:4]
            k = (np.clip(r - np.hypot(xx, yy) + .5, 0, 1) * rng.uniform(.5, 1.))[..., None]
            if x > 3:
                q = img[y - 3:y + 4, x - 3:x + 4]; q += (np.array([1., .98, .92], np.float32) - q) * k[:, :q.shape[1]]
    return gtex(np.dstack([img, np.ones((h, w), np.float32)]))
