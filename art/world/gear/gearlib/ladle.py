"""DeepSeek：五把饭勺，当长柄武器拿。原点在握把缠绳正中，勺头朝 +Z，盛饭的凹面朝 -Y。"""
from scipy.interpolate import PchipInterpolator
from .mesh import *
from .paint import *

TEX = 'ladle.png'
SIZE = (2048, 1024)
W_, M, P_, N_, GL = 'M_Ladle_Wood', 'M_Ladle_Metal', 'M_Ladle_Bone', 'M_Ladle_Cloth', 'M_Ladle_Glow'
J = 'M_Ladle_Gem'
MATS = {
    W_: dict(kind='opaque', color='#FFFFFF', shade='#BF9AB4', tex=TEX, night=0),
    M: dict(kind='opaque', color='#FFFFFF', shade='#A29ED6', tex=TEX, night=0),
    P_: dict(kind='opaque', color='#FFFFFF', shade='#AFAEE2', tex=TEX, night=0),
    N_: dict(kind='opaque', color='#FFFFFF', shade='#9F92CE', tex=TEX, night=0),
    J: dict(kind='opaque', color='#FFFFFF', shade='#A9B4F0', tex=TEX, night=0.5),
    GL: dict(kind='lamp', color='#FFFFFF', shade='#9CC8EE', tex=TEX, night=2.0),
}
LOOK = {W_: dict(gloss=0.12), M: dict(gloss=0.85), P_: dict(gloss=0.30), N_: dict(gloss=0.0, rim=0.2), J: dict(gloss=1.0, rim=0.6), GL: dict(line=0.0)}

LAYOUT = {
    'wood_f': (300, 460), 'wood_b': (300, 460), 'wood_h': (90, 640),
    'steel_f': (280, 330), 'steel_b': (280, 330), 'steel_h': (72, 520), 'sleeve': (200, 220),
    'large_f': (430, 520), 'large_b': (430, 520), 'large_h': (90, 760), 'cloth': (256, 96),
    'thermo_f': (330, 380), 'thermo_b': (330, 380), 'thermo_h': (110, 560), 'dial': (150, 150), 'disp': (150, 96), 'lamp': (150, 150),
    'bone_f': (380, 560), 'bone_b': (380, 560), 'bone_h': (100, 640), 'fluke': (300, 150), 'leather': (256, 96), 'rope': (256, 48),
}

WHALE = [(-0.92, 0.02), (-0.88, -0.26), (-0.62, -0.46), (-0.22, -0.48), (0.14, -0.34), (0.40, -0.12), (0.58, -0.18), (0.66, -0.36), (0.50, -0.56), (0.46, -0.76), (0.70, -0.70), (0.84, -0.54),
         (0.98, -0.70), (1.22, -0.76), (1.16, -0.54), (0.96, -0.34), (0.88, -0.04), (0.66, 0.24), (0.30, 0.42), (-0.20, 0.48), (-0.66, 0.40), (-0.88, 0.22)]


def whale(cx, cy, s, flip=False):
    k = -1 if flip else 1
    return [(cx + k * x * s, cy + y * s) for x, y in smooth_poly(WHALE, 5)]


def brand_whale(c, cx, cy, s, col, bg, spout=True):
    """烙印风格的小鲸鱼：实心身子、留白眼睛和肚皮线、头顶喷一碗饭气。"""
    c.poly(whale(cx, cy, s), col)
    c.circle(cx - 0.56 * s, cy - 0.06 * s, 0.075 * s, bg)
    c.line([(cx - 0.88 * s, cy + 0.10 * s), (cx - 0.5 * s, cy + 0.20 * s), (cx - 0.1 * s, cy + 0.19 * s), (cx + 0.24 * s, cy + 0.10 * s)], bg, 0.055 * s)
    for i in range(3):
        c.line([(cx - (0.62 - i * 0.24) * s, cy + 0.26 * s), (cx - (0.50 - i * 0.24) * s, cy + 0.38 * s)], bg, 0.035 * s)
    if spout:
        for d in (-1, 1):
            c.line([(cx - 0.42 * s, cy - 0.56 * s), (cx - 0.42 * s + d * 0.07 * s, cy - 0.78 * s), (cx - 0.42 * s + d * 0.24 * s, cy - 0.86 * s), (cx - 0.42 * s + d * 0.33 * s, cy - 0.74 * s)], col, 0.075 * s)


def wood(w, h, base, dk, lt, seed, cath=True, grain=46):
    c = Cv(w, h, base)
    r = np.random.RandomState(seed)
    c.noise(dk, 0.34, 60, seed, (0.5, 4))
    c.noise(lt, 0.45, 50, seed + 1, (0.5, 4))
    for i in range(grain):
        x = r.uniform(-10, w + 10)
        a, ph, f = r.uniform(2, 9), r.uniform(0, 6), r.uniform(0.6, 1.5)
        pts = [(x + a * math.sin(ph + f * y / h * 6) + 3 * math.sin(ph * 2 + y / 47), y) for y in np.linspace(-6, h + 6, 28)]
        c.wash(dk if r.rand() < 0.7 else lt, lambda m: m.line(pts, r.uniform(0.9, 2.6)), 0.5, r.uniform(0.28, 0.62))
    if cath:
        cx = w * r.uniform(0.42, 0.58)
        for i in range(7):
            k = 8 + i * w * 0.062
            top = h * (0.10 + 0.035 * i)
            pts = [(cx + s * k * math.sqrt(max(0, (y - top) / (h * 0.9))) * 1.5, y) for s, ys in ((-1, np.linspace(h * 1.02, top, 22)), (1, np.linspace(top, h * 1.02, 22))) for y in ys]
            c.wash(dk, lambda m: m.line(pts, 1.5 + 0.9 * (i % 2)), 0.5, 0.5)
    return c


def chrome(w, h, tint='#C6D2E4', dish=True, seed=1):
    """手绘镜面：天光、地平线暗带、边缘亮钩。"""
    c = Cv(w, h, tint)
    c.grad('#FFFFFF', 0.85, 0.0, 'v', power=0.8)
    s = 1 if dish else -1

    def hor(m):
        pts = [(0, h * 0.52), (w * 0.22, h * (0.60 + 0.04 * s)), (w * 0.5, h * (0.50 + 0.05 * s)), (w * 0.78, h * (0.42 + 0.05 * s)), (w, h * 0.50)]
        top = smooth_poly(pts, 6, False)
        bot = [(x, y + h * (0.13 + 0.05 * math.sin(x / w * 5))) for x, y in top]
        m.poly(list(top) + bot[::-1])
    c.wash('#7C8BAE', hor, 2.0, 0.85)
    c.wash('#5D6B92', lambda m: m.line([(x, y + h * 0.02) for x, y in smooth_poly([(0, h * 0.52), (w * 0.22, h * (0.60 + 0.04 * s)), (w * 0.5, h * (0.50 + 0.05 * s)), (w * 0.78, h * (0.42 + 0.05 * s)), (w, h * 0.50)], 6, False)], h * 0.022), 1.0, 0.85)
    c.wash('#B9B4E4', lambda m: m.rect(0, h * 0.84, w, h), h * 0.05, 0.7)

    def hook(m):
        m.circle(w / 2, h / 2, w * 0.46, ry=h * 0.46)
        m.circle(w * 0.56, h * 0.56, w * 0.46, 0, ry=h * 0.46)
    c.wash('#FFFFFF', hook, 1.6, 0.95)
    c.wash('#FFFFFF', lambda m: m.taper(smooth_poly([(w * 0.80, h * 0.30), (w * 0.86, h * 0.48), (w * 0.82, h * 0.68)], 6, False), w * 0.035, w * 0.01), 1.2, 0.9)
    return c


def paint_atlas(A):
    # ---- 木 ----
    c = wood(300, 460, '#E9BE82', '#C28A54', '#F7DBA8', 11)
    c.wash('#A9713F', lambda m: m.rect(0, 0, 300, 16), 14, 0.55)
    c.wash('#B98252', lambda m: (m.circle(150, 190, 150, ry=205), m.circle(150, 215, 142, 0, ry=200)), 10, 0.55)
    c.wash('#FFF0CC', lambda m: (m.circle(150, 200, 146, ry=200), m.circle(150, 176, 146, 0, ry=200)), 7, 0.75)
    brand_whale(c, 146, 262, 62, '#8A5230', '#E9BE82')
    c.circle(150, 250, 92, None, '#8A5230', 5)
    c.circle(150, 250, 82, None, '#8A5230', 2)
    c.text(150, 366, '一碗入魂', 25, '#8A5230', 'serifb')
    A.put('wood_f', c)
    c = wood(300, 460, '#E4B679', '#BD8450', '#F3D29B', 12)
    c.wash('#FFF0CC', lambda m: m.circle(130, 170, 70, ry=130), 36, 0.6)
    A.put('wood_b', c)
    c = wood(90, 640, '#E4B679', '#BD8450', '#F6D8A4', 13, False, 22)
    c.wash('#FFF1D2', lambda m: m.rect(26, 0, 44, 640), 5, 0.65)
    A.put('wood_h', c)
    c = Cv(256, 48, '#D8C39A')
    for x in range(-48, 300, 12):
        c.line([(x, 52), (x + 26, -4)], '#A98E68', 3)
        c.line([(x + 5, 52), (x + 31, -4)], '#F3E6C6', 2.4)
    A.put('rope', c)
    # ---- 不锈钢 ----
    c = chrome(280, 330)
    for i, (t, y) in enumerate((('三碗', 82), ('两碗', 124), ('一碗', 264))):
        c.line([(84, y), (144, y)], '#3C4A78', 4)
        c.line([(84, y + 3.4), (144, y + 3.4)], '#FFFFFF', 1.8)
        c.text(178, y, t, 29, '#3C4A78', 'bold')
    A.put('steel_f', c)
    c = chrome(280, 330, '#B9C6DB', False)
    c.text(140, 255, '18-10 STAINLESS', 18, '#5D6B92', 'bold')
    A.put('steel_b', c)
    c = Cv(72, 520, '#B9C6DB')
    for x0, x1, col, a in ((0, 14, '#7C8BAE', 0.9), (14, 26, '#FFFFFF', 0.95), (40, 48, '#5D6B92', 0.8), (48, 58, '#FFFFFF', 0.6), (62, 72, '#7C8BAE', 0.8)):
        c.wash(col, lambda m: m.rect(x0, 0, x1, 520), 1.6, a)
    A.put('steel_h', c)
    c = Cv(200, 220, '#2F4E92')
    c.grad('#5C8AE0', 0.7, 0.0, 'v')
    c.wash('#9CC8EE', lambda m: m.rect(30, 0, 52, 220), 6, 0.55)
    c.wash('#1D2F66', lambda m: m.rect(110, 0, 160, 220), 12, 0.6)
    A.put('sleeve', c)
    # ---- 大号 ----
    c = wood(430, 520, '#C98D58', '#8E5836', '#E7B884', 21, True, 60)
    c.wash('#7A4730', lambda m: (m.circle(215, 235, 215, ry=250), m.circle(215, 262, 200, 0, ry=240)), 14, 0.6)
    c.wash('#FFE2B4', lambda m: (m.circle(215, 235, 205, ry=240), m.circle(215, 210, 205, 0, ry=240)), 9, 0.6)
    for rr, ww in ((112, 11), (95, 3)):
        c.circle(215, 262, rr, None, '#4E2B20', ww)
    c.text(215, 252, '大', 150, '#4E2B20', 'serifb')
    for x, y, n in ((70, 120, 60), (330, 380, 70)):
        c.wash('#5C3626', lambda m: m.taper([(x, y), (x + 12, y + n * 0.4), (x + 4, y + n * 0.7), (x + 18, y + n)], 3.2, 0.8), 0.4, 0.9)
    A.put('large_f', c)
    c = wood(430, 520, '#BF8250', '#86512F', '#DDAA74', 22, True, 60)
    brand_whale(c, 212, 285, 108, '#5A3323', '#C28A58')
    A.put('large_b', c)
    c = wood(90, 760, '#B87A4A', '#7E4B30', '#DCA670', 23, False, 24)
    c.wash('#F3CE9C', lambda m: m.rect(26, 0, 42, 760), 5, 0.6)
    A.put('large_h', c)

    def cloth(col, hi, lo, thread):
        c = Cv(256, 96, col)
        c.grad(hi, 0.65, 0.0, 'v')
        c.grad(lo, 0.0, 0.75, 'v')
        for x in range(-96, 300, 9):
            c.line([(x, 100), (x + 70, -4)], mix(col, lo, 0.35), 1.6)
        c.rect(0, 8, 256, 12, thread)
        c.rect(0, 83, 256, 87, thread)
        return c
    A.put('cloth', cloth('#3A5EAE', '#6E9BE6', '#223C7C', '#DCE9FF'))
    A.put('leather', cloth('#2A3F7E', '#4F70BE', '#18244F', '#F2C968'))
    # ---- 保温 ----
    c = Cv(330, 380, '#F2F4FA')
    c.grad('#FFFFFF', 0.9, 0.0, 'v')
    c.wash('#C3C9E6', lambda m: m.rect(0, 330, 330, 380), 26, 0.9)
    cx, cy, rx, rz = 165, 184, 129, 132.5
    c.circle(cx, cy, rx + 9, '#3F7FD0', ry=rz + 9)
    cop = c.im.copy()
    c.circle(cx, cy, rx, '#DE8F60', ry=rz)
    c.wash('#7C3A34', lambda m: (m.circle(cx, cy, rx, ry=rz), m.circle(cx, cy + 26, rx * 0.95, 0, ry=rz * 0.94)), 10, 0.75)
    c.wash('#FFE2C4', lambda m: (m.circle(cx, cy, rx * 0.97, ry=rz * 0.97), m.circle(cx, cy - 24, rx * 0.97, 0, ry=rz * 0.97)), 6, 0.95)
    for rr in (0.80, 0.62):
        c.circle(cx, cy + 4, rx * rr, None, '#B5633F', 3.5, ry=rz * rr)
        c.circle(cx, cy + 6.5, rx * rr, None, '#F9C6A0', 2, ry=rz * rr)
    c.wash('#FFB45C', lambda m: m.circle(cx, cy, 62), 22, 0.75)
    c.wash('#FFFFFF', lambda m: m.taper(smooth_poly([(74, 150), (92, 108), (128, 82)], 6, False), 13, 4), 1.6, 0.9)
    c.wash('#FFFFFF', lambda m: m.circle(143, 74, 5), 1.2, 0.9)
    A.put('thermo_f', c)
    c = Cv(330, 380, '#F0F2F8')
    c.grad('#FFFFFF', 0.9, 0.0, 'v')
    c.grad('#C3C9E2', 0.0, 0.8, 'v')
    c.line(smooth_poly([(18, 210), (90, 300), (165, 330), (240, 300), (312, 210)], 6, False), '#3F7FD0', 7)
    c.line(smooth_poly([(30, 190), (96, 278), (165, 306), (234, 278), (300, 190)], 6, False), '#9CC8EE', 3)
    c.text(165, 62, '恒温 65℃', 32, '#3A5EAE', 'bold')
    c.text(165, 96, 'KEEP WARM', 18, '#7F93C4', 'bold')
    A.put('thermo_b', c)
    c = Cv(110, 560, '#F0F2F8')
    c.wash('#B9C0DC', lambda m: m.rect(78, 0, 110, 560), 8, 0.9)
    c.wash('#FFFFFF', lambda m: m.rect(22, 0, 42, 560), 4, 1.0)
    for y in (70, 78, 470, 478):
        c.rect(0, y, 110, y + 4, '#3F7FD0')
    c.text(56, 275, '保温饭勺', 30, '#3A5EAE', 'bold', rot=90)
    A.put('thermo_h', c)
    c = Cv(150, 96, '#101C38')
    c.rect(3, 3, 147, 93, '#152648', 10, '#3F7FD0', 3)
    c.text(75, 42, '65℃', 47, '#FFD08A', 'bold')
    for i in range(5):
        c.rect(22 + i * 22, 74, 40 + i * 22, 82, '#FFB347' if i < 4 else '#5B4A4A', 2)
    A.put('disp', c)
    c = Cv(150, 150, '#FF9A3C')
    for i in range(18):
        t = i / 17
        c.circle(75, 75, 74 * (1 - t * 0.85), mix('#FF8A2E', '#FFF6DA', t ** 0.8))
    c.circle(75, 75, 60, None, '#FFE2A8', 4)
    for a in range(0, 360, 30):
        x, y = math.cos(math.radians(a)), math.sin(math.radians(a))
        c.line([(75 + 64 * x, 75 + 64 * y), (75 + 71 * x, 75 + 71 * y)], '#FFF3CF', 3)
    A.put('lamp', c)
    c = Cv(150, 150, '#2D3348')
    c.circle(75, 75, 72, '#414A66', '#8894B4', 4)
    for a in range(0, 360, 15):
        x, y = math.cos(math.radians(a)), math.sin(math.radians(a))
        c.line([(75 + 52 * x, 75 + 52 * y), (75 + 66 * x, 75 + 66 * y)], '#1B2032', 5)
    A.put('dial', c)
    # ---- 鲸骨 ----
    w, h = 380, 560
    c = Cv(w, h, '#EFEDE8')
    c.grad('#FFFFFF', 0.8, 0.0, 'v')
    c.noise('#CFCBE0', 0.40, 70, 31, (0.7, 2.2))
    c.wash('#A9B0D8', lambda m: (m.circle(190, 250, 190, ry=270), m.circle(190, 278, 180, 0, ry=262)), 14, 0.7)
    for i in range(-4, 5):                                 # 喉腹褶：深蓝沟，沟里再嵌荧光条
        x = 190 + i * 33
        q = abs(i) / 4
        y0, y1 = 96 + 60 * q * q, 470 - 90 * q
        c.wash('#6F8CD6', lambda m: m.taper(smooth_poly([(x + i * 2, y0), (x + i * 4, (y0 + y1) / 2), (190 + i * 22, y1)], 8, False), 15, 7), 2.4, 0.90)
        c.wash('#FFFFFF', lambda m: m.taper(smooth_poly([(x + i * 2 + 7, y0 + 8), (x + i * 4 + 7, (y0 + y1) / 2), (190 + i * 22 + 5, y1 - 8)], 8, False), 4, 1.5), 0.8, 0.9)
    A.put('bone_f', c)
    c = Cv(w, h, '#EDEBE8')
    c.grad('#FFFFFF', 0.8, 0.0, 'v')
    c.noise('#CFCBE0', 0.45, 70, 32, (0.7, 2.2))
    # 背面：深海星图（鲸鱼座）
    st = [(92, 210), (140, 160), (196, 188), (250, 150), (292, 214), (246, 276), (190, 300), (150, 372), (196, 430), (252, 396)]
    for a, b in zip(st, st[1:]):
        c.line([a, b], '#8C98CC', 4)
        c.line([(a[0] + 2, a[1] + 2), (b[0] + 2, b[1] + 2)], '#FFFFFF', 1.6)
    for i, (x, y) in enumerate(st):
        r = 11 if i % 3 == 0 else 7
        c.circle(x, y, r, '#6F80C4')
        c.circle(x, y, r * 0.55, '#BDF0FF')
    A.put('bone_b', c)
    c = Cv(100, 640, '#EAE7E4')
    c.noise('#C9C5DC', 0.5, 40, 33, (0.6, 2.5))
    c.wash('#FFFFFF', lambda m: m.rect(24, 0, 44, 640), 5, 0.95)
    c.wash('#B4B2D6', lambda m: m.rect(76, 0, 100, 640), 7, 0.8)
    A.put('bone_h', c)
    c = Cv(300, 150, '#F0EEEA')
    c.grad('#FFFFFF', 0.8, 0.0, 'v')
    c.grad('#8FB4EA', 0.0, 0.85, 'v', (0, 60, 300, 150))
    A.put('fluke', c)


# ------------------------------------------------------------------ 几何

class Blade:
    """沿 Z 的一串截面：半宽 a、半厚 b、中心 y0、凹陷 c、方圆指数 p。"""

    def __init__(s, st, dish=None):
        q = np.array(st, float)
        s.dish = dish                                      # fn(x, z)->额外往里挖多深，只作用在正面
        s.z0, s.z1 = q[0, 0], q[-1, 0]
        s.q = q
        s.f = [PchipInterpolator(q[:, 0], q[:, i]) for i in range(1, 6)]

    def at(s, z):
        return [float(f(z)) for f in s.f]

    def point(s, z, u, side=-1, off=0.0):
        a, b, y0, c, p = s.at(z)
        th = b * max(0.0, 1 - abs(u) ** p) ** (1 / p)
        e = s.dish(a * u, z) if s.dish and side < 0 else 0.0
        return np.array([a * u, y0 + side * (th + off) + c * (1 - u * u) + e, z])

    def normal(s, z, u, side=-1):
        e = 1e-4
        z = min(s.z1 - 2 * e, max(s.z0 + 2 * e, z))
        u = min(0.98, max(-0.98, u))
        n = unit(np.cross(s.point(z, u + 0.01, side) - s.point(z, u - 0.01, side), s.point(z + e, u, side) - s.point(z - e, u, side)))
        return n if n[1] * side > 0 else -n

    def mesh(s, n, sub, mat, uv, zr=None, name='blade', ang=60, caps=True, zs=None):
        if zs is None:
            zs = []
            q = s.q[:, 0]
            for a, b in zip(q, q[1:]):
                k = sub if isinstance(sub, int) else 1
                zs += [a + (b - a) * i / k for i in range(k)]
            zs.append(q[-1])
        if zr:
            zs = [z for z in zs if zr[0] - 1e-9 <= z <= zr[1] + 1e-9]
        rings = []
        for z in zs:
            r = [s.point(z, math.cos(math.pi * i / n), -1) for i in range(n)] + [s.point(z, -math.cos(math.pi * i / n), 1) for i in range(n)]
            rings.append(r)
        dummy = lambda a, b: (0, 0)
        p = loft(rings, mat, dummy, cap0=(mat, dummy) if caps else None, cap1=(mat, dummy) if caps else None, ang=ang, name=name)
        p.uv = [[uv(p.v[i], p.v[list(f)].mean(0), nn) for i in f] for f, nn in ((f, p.fnormal(f)) for f in p.f)]
        return p

    def strip(s, path, w, side, mat, rect, off=0.0006, name='strip'):
        """贴着曲面走的一条发光刻纹，两头收尖。path: [(z, u)]，w: 宽。"""
        pts = [s.point(z, u, side) for z, u in path]
        nn = [s.normal(z, u, side) for z, u in path]
        m = len(pts)
        g = []
        for i in range(m):
            t = unit(pts[min(m - 1, i + 1)] - pts[max(0, i - 1)])
            d = unit(np.cross(nn[i], t))
            k = w * 0.5 * (0.15 + 0.85 * math.sin(math.pi * (i + 0.35) / (m - 0.3)) ** 0.6)
            q = pts[i] + nn[i] * off
            g.append([q - d * k, q + d * k])
        r = lambda a, b: rect(a, b)
        p = grid(np.array(g), mat, r, name=name)
        c = p.v.mean(0)
        return p.facing(np.mean(nn, 0))


def planar(front, back, X, z0, z1):
    def uv(p, c, n):
        a, b = (p[0] + X) / (2 * X), (p[2] - z0) / (z1 - z0)
        a, b = min(1, max(0, a)), min(1, max(0, b))
        return front(a, b) if n[1] <= 0 else back(1 - a, b)
    return uv


def twozone(head, handle, zcut):
    """勺头和柄用两张图，按面中心高度分。"""
    return lambda p, c, n: (head if c[2] > zcut else handle)(p, c, n)


def wrap(bl, z0, z1, turns, bulge, mat, rect, seg=14, slant=0.5, name='wrap', cap=True):
    """缠绳/缠布：一圈一圈鼓起来，斜着绕。"""
    pitch = (z1 - z0) / turns
    rings, bs = [], []
    for i in range(turns * 2 + 1):
        z = z0 + pitch * i / 2
        k = bulge if i % 2 else bulge * 0.25
        a, b, y0, c, p = bl.at(z)
        ring = []
        for j in range(seg):
            t = TAU * j / seg
            dz = pitch * slant * math.cos(t) * (0 if i in (0, turns * 2) else 1)
            ring.append((math.cos(t) * (a + k), y0 + math.sin(t) * (b + k), z + dz))
        rings.append(ring)
    rows = [(mat, rect, (i % 2) * 0.5, (i % 2) * 0.5 + 0.5) for i in range(turns * 2)]
    p = loft(rings, mat, rect, rows=rows, cap0=(mat, rect.sub(0, 0, .1, .1)) if cap else None, cap1=(mat, rect.sub(0, 0, .1, .1)) if cap else None, ang=75, name=name)
    return p


def collar(bl, z, h, k, mat, rect, seg=20, name='collar', bev=0.0012, lite=False):
    """套在柄上的金属箍。lite: 只要三四圈点的省面版。"""
    rings = []
    for zz, e in ((z - h / 2, -0.0004), (z - h * 0.22, k), (z + h * 0.22, k), (z + h / 2, -0.0004)) if lite else ((z - h / 2, 0), (z - h / 2, k - bev), (z - h / 2 + bev, k), (z + h / 2 - bev, k), (z + h / 2, k - bev), (z + h / 2, 0)):
        a, b, y0, c, p = bl.at(min(bl.z1, max(bl.z0, z)))
        rings.append([(math.cos(TAU * j / seg) * (a + e), y0 + math.sin(TAU * j / seg) * (b + e), zz) for j in range(seg)])
    return loft(rings, mat, rect, ang=70 if lite else 40, name=name)


def outline(bl, z0, n, shrink=1.0, off=0.0, k0=0.0):
    """勺头外沿的路径：左颈 → 勺尖 → 右颈。"""
    zs = z0 + (bl.z1 - z0) * np.sin(np.linspace(0, math.pi / 2, n)) ** 1.0
    L, R = [], []
    for z in zs:
        a, b, y0, c, p = bl.at(z)
        L.append((-(a * shrink + off), y0, z))
        R.append(((a * shrink + off), y0, z))
    return np.array(L[:-1] + [(0, bl.at(bl.z1)[2], bl.z1 + off)] + R[:-1][::-1])


def rivet(p, n, r, h, mat, rect, seg=8):
    q = lathe([(mat, rect), (r, -0.0004), (r, h * 0.35), (r * 0.72, h * 0.85), (0, h)], seg, ang=60, name='rivet').tag(closed=False)
    n = unit(n)
    x = unit(np.cross((0, 0, 1.0), n))
    return q.frame(p, x, np.cross(n, x), n)


def fin(stations, mat, front, back, n=5, ang=70, name='fin'):
    """鳍：stations = [(前缘(x,y,z), 后缘(x,y,z), 半厚)]，截面是扁梭形。"""
    rings = []
    for le, te, th in stations:
        le, te = np.asarray(le, float), np.asarray(te, float)
        r = []
        for i in range(n + 1):
            t = i / n
            q = le + (te - le) * t
            r.append(q + np.array([0, -th * math.sin(math.pi * t ** 0.75) ** 0.8 if 0 < t < 1 else 0, 0]))
        for i in range(n - 1, 0, -1):
            t = i / n
            q = le + (te - le) * t
            r.append(q + np.array([0, th * math.sin(math.pi * t ** 0.75) ** 0.8, 0]))
        rings.append(r)
    p = loft(rings, mat, front, cap0=(mat, front), cap1=(mat, front), ang=ang, name=name)
    lo, hi = p.v.min(0), p.v.max(0)
    p.uv = [[(front if nn[1] <= 0 else back)((p.v[i][0] - lo[0]) / max(hi[0] - lo[0], 1e-9), (p.v[i][2] - lo[2]) / max(hi[2] - lo[2], 1e-9)) for i in f] for f, nn in ((f, p.fnormal(f)) for f in p.f)]
    return p


def loop_cord(p0, dirs, r, mat, rect, seg=6, name='cordloop'):
    return tube(smooth_poly([np.asarray(p0) + np.asarray(d) for d in dirs], 3, False), r, seg, mat, rect, name=name)


def ladle_wood(A):
    bl = Blade([(-0.170, .0090, .0065, 0, 0, 2.2), (-0.166, .0150, .0100, 0, 0, 2.2), (-0.152, .0188, .0120, 0, 0, 2.2), (-0.110, .0160, .0116, 0, 0, 2.2), (0.0, .0146, .0114, 0, 0, 2.2), (0.150, .0132, .0104, 0, 0, 2.2),
                (0.235, .0130, .0095, 0, 0, 2.2), (0.270, .0175, .0088, 0, .0006, 2.3), (0.300, .0330, .0082, 0, .0030, 2.5), (0.340, .0560, .0076, 0, .0066, 2.6), (0.385, .0725, .0070, 0, .0096, 2.6), (0.425, .0775, .0064, 0, .0105, 2.6),
                (0.460, .0740, .0058, 0, .0094, 2.6), (0.486, .0610, .0052, 0, .0064, 2.5), (0.502, .0410, .0045, 0, .0030, 2.4), (0.510, .0170, .0035, 0, .0006, 2.2)])
    H = planar(A['wood_f'], A['wood_b'], 0.080, 0.262, 0.512)
    K = planar(A['wood_h'], A['wood_h'], 0.0195, -0.172, 0.262)
    P = [bl.mesh(10, 2, W_, twozone(H, K, 0.262))]
    rp = A['rope']
    P.append(wrap(bl, -0.062, 0.062, 13, 0.0030, N_, rp))
    # 收绳的结和两根绳头
    P.append(ellipsoid(0.0062, 0.0050, 0.0050, 10, 5, N_, rp, name='knot').move(0.004, -0.0165, 0.055))
    for s, d in ((1, 0.016), (-1, 0.010)):
        P.append(tube(smooth_poly([(0.004, -0.0165, 0.055), (0.004 + 0.007 * s, -0.0215, 0.050), (0.004 + d * s, -0.0205, 0.036), (0.004 + (d + 0.001) * s, -0.0185, 0.022)], 3, False), 0.0026, 5, N_, rp, name='tail'))
    # 尾孔和挂绳
    for y, f in ((-0.0121, -1), (0.0121, 1)):
        P.append(disc(0.0062, 12, y, W_, A.sw('#7A4A30'), face=f, name='hole').move(0, 0, -0.150))
    P.append(loop_cord((0, 0, -0.150), [(0, -0.0125, 0.0), (0.004, -0.0165, -0.008), (0.012, -0.0120, -0.034), (0.013, -0.002, -0.062), (0.004, 0.003, -0.080), (-0.008, 0.004, -0.074), (-0.012, 0.0095, -0.044), (-0.004, 0.0165, -0.010), (0, 0.0125, 0.0)], 0.0032, N_, rp))
    P.append(ellipsoid(0.0085, 0.0080, 0.0072, 10, 6, N_, A.vgrad('#2F56AE', '#7FB2F2'), name='bead').move(0.0060, 0.0010, -0.228))
    # 粘在勺上的几粒米
    for z, u, a in ((0.462, 0.34, 30), (0.452, 0.50, -28), (0.443, 0.36, 82), (0.436, -0.60, 65)):
        p, n = bl.point(z, u, -1), bl.normal(z, u, -1)
        g = ellipsoid(0.0032, 0.0026, 0.0058, 6, 4, W_, A.sw('#FFFFFF'), name='rice').rot('y', a)
        P.append(g.move(*(p + n * 0.0012)))
    return P


def ladle_steel(A):
    bl = Blade([(-0.215, .0080, .0022, 0, 0, 2.6), (-0.211, .0130, .0030, 0, 0, 2.6), (-0.200, .0165, .0034, 0, 0, 2.6), (-0.160, .0125, .0040, 0, 0, 2.6), (-0.090, .0112, .0044, 0, 0, 2.6), (0.090, .0106, .0044, 0, 0, 2.6), (0.200, .0092, .0044, 0, 0, 2.6),
                (0.262, .0098, .0042, 0, 0, 2.6), (0.288, .0148, .0037, 0, .0008, 2.6), (0.306, .0252, .0033, 0, .0034, 2.7), (0.326, .0420, .0030, 0, .0078, 2.8), (0.354, .0615, .0027, 0, .0142, 2.8), (0.392, .0745, .0025, 0, .0205, 2.8), (0.432, .0765, .0025, 0, .0215, 2.8),
                (0.468, .0680, .0025, 0, .0168, 2.8), (0.496, .0500, .0025, 0, .0096, 2.8), (0.514, .0270, .0024, 0, .0030, 2.6), (0.521, .0090, .0022, 0, .0003, 2.4)])
    H = planar(A['steel_f'], A['steel_b'], 0.078, 0.282, 0.523)
    K = planar(A['steel_h'], A['steel_h'], 0.0170, -0.216, 0.282)
    P = [bl.mesh(10, 2, M, twozone(H, K, 0.282))]
    st, nv = A.ramp('steel', STEEL), A['sleeve']
    pr = outline(bl, 0.262, 23, 1.0, 0.0006)
    m = len(pr) - 1
    P.append(tube(pr, [0.0012 + 0.0017 * smooth(min(i, m - i) / 4) for i in range(m + 1)], 6, M, st, up=(0, 1, 0), ang=80, name='rim'))
    # 柄中线压筋
    for s, y in ((-1, -0.0046), (1, 0.0046)):
        P.append(cbox(0.0050, 0.0022, 0.150, 0.0008, M, A['steel_h'], name='ridge').move(0, y, 0.176))
    # 防滑套
    sl = Blade([(-0.095, .0130, .0070, 0, 0, 2.2), (-0.092, .0172, .0116, 0, 0, 2.2), (0.0, .0166, .0122, 0, 0, 2.2), (0.092, .0160, .0112, 0, 0, 2.2), (0.095, .0125, .0070, 0, 0, 2.2)])
    rings = []
    zs = [-0.095, -0.093]
    for i in range(9):
        z = -0.078 + i * 0.0195
        zs += [z - 0.0050, z - 0.0030, z + 0.0030, z + 0.0050]
    zs += [0.093, 0.095]
    for j, z in enumerate(zs):
        a, b, y0, c, p = sl.at(z)
        e = 0.0 if j in (0, 1, len(zs) - 1, len(zs) - 2) else (0.0014 if (j - 2) % 4 in (1, 2) else -0.0002)
        rings.append([(math.cos(TAU * k / 18) * (a + e), math.sin(TAU * k / 18) * (b + e), z) for k in range(18)])
    rb, dk_ = A.vgrad('#2F56AE', '#7FB2F2', '#2F56AE'), A.vgrad('#1B2C62', '#24407F')
    q = loft(rings, N_, nv, cap0=(N_, dk_), cap1=(N_, dk_), ang=50, name='sleeve', rows=[(N_, rb if (j - 2) % 4 in (0, 1, 2) and 1 < j < len(zs) - 2 else dk_, 0, 1) for j in range(len(zs) - 1)])
    for i, f in enumerate(q.f):                            # 每道凸棱：正面偏亮，两侧收暗
        if len(f) == 4 and 1 < (i // 18) < len(zs) - 2 and (i // 18 - 2) % 4 in (0, 1, 2):
            q.uv[i] = [rb(0.5, 0.5 + 0.48 * math.sin(math.atan2(q.v[j][0], -q.v[j][1]) - 0.35)) for j in f]
    P.append(q)
    P.append(collar(sl, -0.094, 0.0080, 0.0030, M, st))
    P.append(collar(sl, 0.094, 0.0080, 0.0030, M, st))
    # 鲸鱼小徽标
    pl = np.array([(x * 0.0125, -y * 0.0125) for x, y in smooth_poly(WHALE, 2)])
    P.append(cbox(0.0300, 0.0060, 0.0290, 0.0022, M, st, rects={'front': A.sw('#EAF0FA')}, name='badgeplate').move(0, -0.0126, 0.0))
    P.append(plate(pl, -0.0172, -0.0150, 0.0004, N_, A.sw('#2F56AE'), name='badge').move(-0.0016, 0, -0.0008))
    # 尾孔
    for y, f in ((-0.0036, -1), (0.0036, 1)):
        P.append(disc(0.0062, 14, y, M, A.sw('#2C3558'), face=f, name='hole').move(0, 0, -0.199))
        P.append(tube([(0.0066 * math.cos(TAU * i / 16), y, -0.199 + 0.0066 * math.sin(TAU * i / 16)) for i in range(16)], 0.0011, 5, M, st, closed=True, up=(0, 1, 0), name='eye'))
    # 颈部铆钉
    for z in (0.268, 0.252):
        P.append(rivet((0, -0.0040, z), (0, -1, 0), 0.0034, 0.0022, M, st))
    return P


def ladle_large(A):
    bl = Blade([(-0.330, .0150, .0130, 0, 0, 2.1), (-0.324, .0196, .0172, 0, 0, 2.1), (-0.300, .0200, .0176, 0, 0, 2.1), (-0.200, .0182, .0162, 0, 0, 2.1), (0.0, .0176, .0160, 0, 0, 2.1), (0.220, .0172, .0156, 0, 0, 2.1), (0.330, .0180, .0150, 0, 0, 2.1),
                (0.362, .0260, .0142, 0, .0008, 2.3), (0.392, .0560, .0132, 0, .0044, 2.6), (0.430, .0980, .0122, 0, .0096, 2.8), (0.485, .1310, .0112, 0, .0142, 2.9), (0.548, .1420, .0104, 0, .0158, 2.9), (0.606, .1385, .0098, 0, .0146, 2.9),
                (0.656, .1180, .0092, 0, .0108, 2.8), (0.692, .0850, .0086, 0, .0060, 2.7), (0.712, .0500, .0078, 0, .0024, 2.6), (0.720, .0190, .0066, 0, .0004, 2.4)])
    H = planar(A['large_f'], A['large_b'], 0.146, 0.350, 0.722)
    K = planar(A['large_h'], A['large_h'], 0.0205, -0.332, 0.350)
    P = [bl.mesh(10, 2, W_, twozone(H, K, 0.350))]
    st, go = A.ramp('steel', STEEL), A.ramp('gun', GUN)
    # 包边：U 形钢箍
    path = outline(bl, 0.404, 17, 1.0, 0.0)
    T, N, B = frames(path, (0, 1, 0))
    rings = []
    for i, p in enumerate(path):
        t = 0.0128 - 0.0045 * abs(1 - 2 * i / (len(path) - 1)) * 0 - 0.0030 * (p[2] - 0.404) / 0.32
        o = unit(np.cross(T[i], np.array([0, 1.0, 0])))
        c = np.array([0, 0, 0.55])
        if np.dot(o, p - c) < 0:
            o = -o
        rings.append([p + o * a + np.array([0, b * t, 0]) for a, b in ((-0.0125, -0.62), (-0.0125, -1.0), (0.0020, -1.0), (0.0056, -0.55), (0.0056, 0.55), (0.0020, 1.0), (-0.0125, 1.0), (-0.0125, 0.62))])
    P.append(loft(rings, M, st, cap0=(M, st), cap1=(M, st), ang=45, name='band'))
    for i in range(2, len(path) - 2, 3):
        p = path[i]
        c = np.array([0, 0, 0.55])
        o = unit(np.array([p[0], 0, p[2] - 0.55]))
        t = 0.0128 - 0.0030 * (p[2] - 0.404) / 0.32
        for s in (-1, 1):
            P.append(rivet(p - o * 0.0056 + np.array([0, s * t, 0]), (0, s, 0), 0.0038, 0.0026, M, go, 7))
    # 颈部护板：前后两块三叉钢板
    tri = [(-0.022, 0.300), (0.022, 0.300), (0.024, 0.350), (0.060, 0.408), (0.046, 0.424), (0.016, 0.400), (0.010, 0.452), (0.0, 0.470), (-0.010, 0.452), (-0.016, 0.400), (-0.046, 0.424), (-0.060, 0.408), (-0.024, 0.350)]
    for s in (-1, 1):
        q = plate(tri, -0.0036, 0.0, 0.0010, M, st, name='brace') if s < 0 else plate(tri, 0.0, 0.0036, 0.0010, M, st, name='brace')

        def bend(p, s=s):
            z = min(0.71, max(-0.32, p[2]))
            a, b, y0, c, pp = bl.at(z)
            u = min(0.96, max(-0.96, p[0] / a))
            th = b * max(0.0, 1 - abs(u) ** pp) ** (1 / pp)
            return np.array([p[0], y0 + s * max(th, 0.0125 if p[2] < 0.36 else 0) + c * (1 - u * u) + p[1], p[2]])
        P.append(q.warp(bend))
        for x, z in ((0, 0.318), (0, 0.444), (-0.045, 0.408), (0.045, 0.408)):
            pt = bend(np.array([x, s * 0.0036, z]))
            P.append(rivet(pt - np.array([0, s * 0.0002, 0]), (0, s, 0), 0.0050, 0.0032, M, go))
    P.append(collar(bl, 0.312, 0.030, 0.0056, M, go, 18))
    P.append(wrap(bl, -0.118, 0.118, 10, 0.0042, N_, A['cloth'], 14))
    P.append(collar(bl, -0.122, 0.010, 0.0060, M, st, 18))
    P.append(collar(bl, 0.122, 0.010, 0.0060, M, st, 18))
    # 配重尾锤和铁环
    P.append(lathe([(M, go), (0.0215, -0.300), (0.0250, -0.304), (0.0250, -0.322), (0.0290, -0.328), (0.0290, -0.352), (0.0220, -0.362), (0.0100, -0.366), (0, -0.366)], 16, ang=38, name='pommel'))
    P.append(tube([(0.0135 * math.cos(TAU * i / 16), 0, -0.3770 + 0.0135 * math.sin(TAU * i / 16)) for i in range(16)], 0.0036, 6, M, st, closed=True, up=(0, 1, 0), name='ring'))
    # 颈上的布条
    cl = A['cloth'].turn()
    P.append(collar(bl, 0.286, 0.022, 0.0068, N_, A['cloth'], 16, 'tie', 0.004))
    P.append(ellipsoid(0.0095, 0.0080, 0.0085, 10, 5, N_, A['cloth'], name='knot').move(0.022, -0.010, 0.286))
    for k, ctl in enumerate(([(0.022, -0.012, 0.284), (0.046, -0.022, 0.272), (0.066, -0.026, 0.236), (0.060, -0.016, 0.194), (0.072, -0.010, 0.152), (0.098, -0.018, 0.118)],
                             [(0.022, -0.010, 0.288), (0.050, -0.008, 0.290), (0.082, -0.002, 0.268), (0.100, 0.006, 0.232), (0.126, 0.002, 0.206)])):
        pts = smooth_poly(ctl, 3, False)
        m = len(pts)
        P.append(ribbon(pts, 0.032, 0.0018, N_, cl, up=(0.25, 1, 0.35), name='streamer', taper=[0.35 + 0.65 * smooth(i / 5) - (0.80 if i == m - 1 else 0) for i in range(m)]).tag(wind=lambda p, z=0.284: min(0.45, max(0, (z - p[2]) * 2.6))))
    return scale(P, 0.975)                                # 全长收在 110 厘米以内


def ladle_thermo(A):
    bl = Blade([(-0.250, .0140, .0140, 0, 0, 2), (-0.246, .0180, .0180, 0, 0, 2), (-0.150, .0172, .0172, 0, 0, 2), (0.0, .0160, .0160, 0, 0, 2), (0.140, .0154, .0154, 0, 0, 2), (0.262, .0150, .0150, 0, 0, 2), (0.300, .0190, .0150, 0.001, 0, 2.2),
                (0.330, .0390, .0150, 0.003, .0010, 2.5), (0.365, .0670, .0150, 0.005, .0040, 2.8), (0.410, .0860, .0148, 0.006, .0075, 3.0), (0.455, .0910, .0142, 0.006, .0090, 3.0), (0.500, .0870, .0134, 0.005, .0076, 3.0), (0.540, .0720, .0124, 0.004, .0046, 2.8),
                (0.566, .0500, .0112, 0.002, .0020, 2.6), (0.580, .0260, .0096, 0.001, .0004, 2.4), (0.585, .0090, .0070, 0, 0, 2.2)],
               dish=lambda x, z: 0.0135 * max(0.0, 1 - (x / 0.0735) ** 2 - ((z - 0.448) / 0.1000) ** 2) ** 0.55)
    H = planar(A['thermo_f'], A['thermo_b'], 0.094, 0.300, 0.587)
    K = planar(A['thermo_h'], A['thermo_h'], 0.0185, -0.252, 0.300)
    pl = A.sw('#EDEFF7')
    P = [bl.mesh(12, 2, P_, twozone(H, K, 0.300))]
    st, bu, cu, go = A.ramp('steel', STEEL), A.ramp('blue', BLUE), A.ramp('copper', COPPER), A.ramp('gold', GOLD)
    # 碗口：蓝色包边一圈，里面一圈发热丝
    zc, rx, rz, n = 0.448, 0.0735, 0.1000, 30

    def rimpt(k, off):
        out = []
        for i in range(n):
            t = TAU * i / n
            x, z = rx * k * math.cos(t), zc + rz * k * math.sin(t)
            a = bl.at(z)[0]
            out.append(bl.point(z, x / a, -1, off))
        return out
    P.append(tube(rimpt(1.0, 0.0002), 0.0034, 6, M, bu, closed=True, up=(0, 1, 0), ang=80, name='dishrim'))
    glow = A.sw('#FFC269')
    P.append(tube(rimpt(0.80, 0.0010), 0.0016, 5, GL, glow, closed=True, up=(0, 1, 0), name='heatring').tag(occ=False))
    # 勺底恒温灯：正面盘心一颗，背面一整只灯座
    yc = float(bl.point(zc, 0.0, -1)[1]) + 0.0006
    f = lathe([(M, bu), (0.0250, -0.0004), (0.0250, 0.0022), (0.0222, 0.0034), (0.0212, 0.0028), (GL, A['lamp']), (0.0208, 0.0026), (0.0120, 0.0044), (0, 0.0050)], 24, axis='-y', name='lampf').tag(closed=False)
    radial_uv(f, A['lamp'], 0.0210, only=lambda c, n: math.hypot(c[0], c[2]) < 0.0209 and n[1] < -0.5)
    P.append(f.move(0, yc, zc))
    a, b, y0, c, p = bl.at(zc)
    yb = y0 + b + c
    f = lathe([(M, st), (0.0400, -0.0030), (0.0400, 0.0040), (0.0370, 0.0062), (0.0300, 0.0070), (M, A['dial']), (0.0290, 0.0060), (M, bu), (0.0226, 0.0066), (0.0220, 0.0100), (0.0196, 0.0110), (GL, A['lamp']), (0.0190, 0.0104), (0.0110, 0.0134), (0, 0.0142)], 28, axis='-y', name='lampb').tag(closed=False)
    radial_uv(f, A['lamp'], 0.0192, only=lambda c, n: math.hypot(c[0], c[2]) < 0.0191 and n[1] < -0.5)
    P.append(f.rot('z', 180).move(0, yb, zc))
    # 颈部显示屏
    P.append(rbox(0.050, 0.030, 0.058, 0.0080, P_, pl, seg=1, name='box').move(0, -0.0060, 0.268))
    P.append(cbox(0.0410, 0.0040, 0.0300, 0.0012, M, bu, name='bezel').move(0, -0.0212, 0.2745))
    P.append(cbox(0.0370, 0.0030, 0.0236, 0.0006, GL, A['disp'], rects={'front': A['disp']}, name='disp').move(0, -0.0222, 0.2745))
    for i, col in enumerate(('#FFB347', '#5BC0F0', '#E9ECF5')):
        P.append(lathe([(P_, A.sw(col)), (0.0036, 0), (0.0036, 0.0014), (0.0028, 0.0022), (0, 0.0024)], 12, axis='-y', name='btn').move(-0.0125 + i * 0.0125, -0.0208, 0.2505))
    # 握把：蓝色软胶套 + 电量灯
    sl = A['sleeve']
    zs = [-0.108, -0.104] + [z for i in range(8) for z in (-0.092 + i * 0.024 - 0.0070, -0.092 + i * 0.024 - 0.0050, -0.092 + i * 0.024 + 0.0050, -0.092 + i * 0.024 + 0.0070)] + [0.104, 0.108]
    rings = []
    for j, z in enumerate(zs):
        a, b, *_ = bl.at(z)
        e = 0.0010 if j in (0, len(zs) - 1) else 0.0040 if j in (1, len(zs) - 2) else (0.0054 if (j - 2) % 4 in (1, 2) else 0.0036)
        rings.append([(math.cos(TAU * k / 20) * (a + e), math.sin(TAU * k / 20) * (b + e), z) for k in range(20)])
    P.append(loft(rings, N_, sl, cap0=(N_, sl), cap1=(N_, sl), ang=50, name='grip'))
    for z in (-0.112, 0.112):
        P.append(collar(bl, z, 0.0080, 0.0052, M, go, 20))
    P.append(cbox(0.0110, 0.0040, 0.0560, 0.0010, P_, A.sw('#2D3A66'), name='gauge').move(0, -0.0165, 0.168))
    for i in range(4):
        P.append(cbox(0.0070, 0.0020, 0.0090, 0.0006, GL, glow if i < 3 else A.sw('#FFE9C0'), name='gaugeled').move(0, -0.0186, 0.1495 + i * 0.0122))
    # 尾部充电座
    P.append(lathe([(M, bu), (0.0186, -0.222), (0.0204, -0.226), (0.0204, -0.240), (M, st), (0.0214, -0.243), (0.0214, -0.262), (0.0180, -0.268), (M, go), (0.0110, -0.2685), (0.0110, -0.2740), (0.0060, -0.2760), (0, -0.2760)], 20, ang=38, name='cap'))
    P.append(tube([(0.0216 * math.cos(TAU * i / 24), 0.0216 * math.sin(TAU * i / 24), -0.2525) for i in range(24)], 0.0014, 5, GL, glow, closed=True, up=(0, 0, 1), name='capring'))
    return P


def ladle_whalebone(A):
    """整把勺子就是一头鲸：勺头是鲸头和喉腹褶，肩上两片胸鳍，柄是脊骨，柄尾是尾鳍。"""
    bl = Blade([(-0.300, .0060, .0050, 0, 0, 2), (-0.292, .0120, .0092, 0, 0, 2), (-0.262, .0160, .0132, 0, 0, 2), (-0.200, .0158, .0140, 0, 0, 2), (0.0, .0150, .0140, 0, 0, 2), (0.180, .0156, .0142, 0, 0, 2), (0.268, .0190, .0150, 0, 0, 2.1),
                (0.312, .0300, .0150, 0, .0006, 2.3), (0.352, .0560, .0144, 0.002, .0040, 2.6), (0.400, .0850, .0136, 0.004, .0092, 2.8), (0.460, .1030, .0126, 0.005, .0130, 2.9), (0.525, .1085, .0116, 0.004, .0140, 2.9), (0.585, .1030, .0108, 0.002, .0122, 2.8),
                (0.636, .0860, .0100, -0.002, .0086, 2.7), (0.672, .0620, .0092, -0.005, .0046, 2.5), (0.692, .0360, .0080, -0.007, .0016, 2.4), (0.700, .0130, .0062, -0.008, .0002, 2.2)])
    H = planar(A['bone_f'], A['bone_b'], 0.112, 0.300, 0.702)
    K = planar(A['bone_h'], A['bone_h'], 0.0200, -0.302, 0.300)
    P = [bl.mesh(12, 2, P_, twozone(H, K, 0.300))]
    go, sv = A.ramp('gold', GOLD), A.ramp('silver', SILVER)
    g1, g2 = A.sw('#4FD0F6'), A.sw('#9BEBFF')
    # 喉腹褶里的荧光
    for i in range(-3, 4):
        q = abs(i) / 4
        z0, z1 = 0.372 + 0.050 * q, 0.640 - 0.052 * q
        P.append(bl.strip([(z0 + (z1 - z0) * t, i * 0.205 * (0.72 + 0.30 * t)) for t in np.linspace(0, 1, 11)], 0.0060 - 0.0009 * abs(i), -1, GL, g1 if i % 2 else g2, name='pleat').tag(closed=False, occ=False))
    # 背面星图的主星
    for x, y in ((92, 210), (196, 188), (292, 214), (190, 300), (196, 430)):
        u, z = -(x / 380 - 0.5) * 2 * 0.112, 0.702 - y / 560 * 0.402
        a = bl.at(z)[0]
        p, n = bl.point(z, u / a, 1), bl.normal(z, u / a, 1)
        P.append(rivet(p, n, 0.0062, 0.0026, GL, g2, 8).tag(occ=False))
    # 鲸眼：两侧蓝宝石
    for s in (-1, 1):
        p, n = bl.point(0.470, s * 0.90, -1), np.array([s * 0.55, -0.83, 0.0])
        q = lathe([(M, go), (0.0145, -0.0030), (0.0145, 0.0020), (0.0118, 0.0040), (J, A.vgrad('#2C5FD6', '#A8E6FF')), (0.0106, 0.0034), (0.0070, 0.0064), (0, 0.0076)], 14, ang=40, name='eye').tag(closed=False)
        n = unit(n)
        x = unit(np.cross((0, 0, 1.0), n))
        P.append(q.frame(p, x, np.cross(n, x), n))
    # 胸鳍：前缘后掠，尖端收成一点
    fl = A['fluke']
    tip = np.linspace(0, 1, 9) ** 0.85

    def pect(t):
        return 0.050 + 0.128 * t, 0.374 - 0.044 * t - 0.100 * t * t, 0.074 * (1 - t) ** 0.88 * (1 + 1.5 * t) + 0.0006, 0.0094 * (1 - t ** 1.6) ** 0.7 + 0.0008, 0.006 + 0.024 * t * t

    def fluke(t):
        return 0.140 * t, -0.300 - 0.040 * t + 0.078 * t ** 2.0 - 0.020 * math.sin(math.pi * t), 0.058 * (1 - t) ** 0.88 * (1 + 1.7 * t) + 0.0006, 0.0092 * (1 - t ** 1.6) ** 0.7 + 0.0008, 0.0
    for s in (-1, 1):
        for fn, le, sweep, name in ((pect, 0.50, -0.016, 'pectoral'), (fluke, 0.42, 0.012, 'tailfin')):
            sts = []
            for t in tip:
                x, z, ch, th, y = fn(t)
                sts.append(((s * x, y, z + ch * le), (s * (x + sweep * t), y, z - ch * (1 - le)), th))
            P.append(fin(sts, P_, fl, fl, 5, name=name))
            for k in (0.28, 0.50, 0.72):                   # 鳍上的荧光刻纹，两面都有
                for side in (-1, 1):
                    g = []
                    for t in np.linspace(0.14, 0.90 - 0.12 * abs(k - 0.5) * 2, 8):
                        x, z, ch, th, y = fn(t)
                        yy = y + side * (th * math.sin(math.pi * k ** 0.75) ** 0.8 + 0.0010)
                        zz = z + ch * le - ch * k
                        w = 0.0021 * math.sin(math.pi * (t - 0.08) / 0.84) ** 0.6
                        g.append([(s * (x + sweep * t * k), yy, zz - w), (s * (x + sweep * t * k), yy, zz + w)])
                    P.append(grid(np.array(g), GL, g1 if k != 0.5 else g2, name='finline', normal=(0, side, 0)).tag(occ=False))
    # 柄上的脊骨节
    for i, z in enumerate((0.146, 0.176, 0.206, 0.236)):
        P.append(collar(bl, z, 0.0125, 0.0046 + 0.0006 * i, P_, A['bone_h'].turn(), 14, 'vertebra', 0.0040, True))
    for i, z in enumerate((-0.178, -0.208, -0.238)):
        P.append(collar(bl, z, 0.0125, 0.0046 - 0.0006 * i, P_, A['bone_h'].turn(), 14, 'vertebra', 0.0040, True))
    for z in (0.161, 0.191, 0.221, -0.193, -0.223):
        P.append(collar(bl, z, 0.0044, 0.0018, GL, g1, 12, 'glowring', 0.0004, True).tag(occ=False))
    # 握把
    P.append(wrap(bl, -0.128, 0.112, 11, 0.0036, N_, A['leather'], 14))
    P.append(collar(bl, -0.138, 0.018, 0.0062, M, go, 20))
    P.append(collar(bl, 0.121, 0.018, 0.0062, M, go, 20))
    # 颈前蓝宝石
    q = lathe([(M, go), (0.0165, -0.0060), (0.0165, 0.0010), (0.0140, 0.0032), (0.0128, 0.0026), (J, A.vgrad('#1F4FC8', '#B9F0FF')), (0.0122, 0.0026), (0.0098, 0.0060), (0.0050, 0.0086), (0, 0.0092)], 18, axis='-y', ang=40, name='gem').tag(closed=False)
    P.append(q.scale(1, 1, 1.25).move(0, -0.0155, 0.294))
    for s in (-1, 1):
        P.append(tube(smooth_poly([(s * 0.012, -0.0170, 0.286), (s * 0.027, -0.0150, 0.300), (s * 0.044, -0.0125, 0.330), (s * 0.052, -0.0100, 0.352), (s * 0.047, -0.0110, 0.370), (s * 0.036, -0.0120, 0.364), (s * 0.035, -0.0125, 0.352)], 3, False), [0.0036 - 0.0016 * i / 18 for i in range(19)], 6, M, go, name='scroll'))
    return P


ITEMS = dict(ladle_wood=ladle_wood, ladle_steel=ladle_steel, ladle_large=ladle_large, ladle_thermo=ladle_thermo, ladle_whalebone=ladle_whalebone)
