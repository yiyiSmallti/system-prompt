"""主角：手机、五个外接镜头、觉醒取景框。

手机竖着拿，原点在机身中心，摄像头（攻击方向）朝 -Y，屏幕朝 +Y。
镜头原点在夹持接口：摄像头圈顶面、摄像头岛中心；装到手机上就是平移 MOUNT，不用转。
"""
from .mesh import *
from .paint import *

TEX = 'phone.png'
SIZE = (2048, 1024)
D, M, L_, G, S = 'M_Phone_Dark', 'M_Phone_Metal', 'M_Phone_Light', 'M_Phone_Lens', 'M_Phone_Screen'
GL, HO, CL = 'M_Phone_Glow', 'M_Phone_Holo', 'M_Phone_Clear'
MATS = {
    D: dict(kind='opaque', color='#FFFFFF', shade='#9A92CE', tex=TEX, night=0),
    M: dict(kind='opaque', color='#FFFFFF', shade='#A19CD6', tex=TEX, night=0),
    L_: dict(kind='opaque', color='#FFFFFF', shade='#B9A9DA', tex=TEX, night=0),
    G: dict(kind='opaque', color='#FFFFFF', shade='#B4ACE6', tex=TEX, night=0.1),
    S: dict(kind='lamp', color='#FFFFFF', shade='#B4ACE6', tex=TEX, night=0.8),
    GL: dict(kind='lamp', color='#FFFFFF', shade='#7FD8B4', tex=TEX, night=2.0),
    HO: dict(kind='glass', color='#FFFFFF', shade='#8FE8C2', tex=TEX, night=0.9, alpha=0.66),
    CL: dict(kind='glass', color='#FFFFFF', shade='#B9B4E6', tex=TEX, night=0, alpha=0.34),
}
LOOK = {D: dict(gloss=0.45), M: dict(gloss=0.8), L_: dict(gloss=0.35), G: dict(gloss=1.0, sharp=0.955, rim=0.6), S: dict(line=0.6),
        GL: dict(line=0.0), HO: dict(line=0.45, gloss=0.0, rim=0), CL: dict(line=0.5, gloss=0.8)}

PW, PH, PR = 0.0755, 0.158, 0.0115
CAM_X, CAM_Z = -0.0195, 0.0545
MOUNT = (CAM_X, -0.0086, CAM_Z)          # 镜头原点在手机坐标里的位置
SCREEN_Y = 0.0133                        # 镜头坐标里屏幕玻璃的位置（夹子软垫压在这里）

LAYOUT = {
    'case_back': (432, 904), 'screen': (408, 884), 'case_side': (900, 36), 'island': (200, 200),
    'face_cam': (120, 120), 'face_stock': (160, 160), 'face_wide': (224, 224), 'face_macro': (128, 128), 'face_tele': (192, 192), 'face_night': (224, 224), 'face_ir': (112, 112),
    'tx_stock': (560, 30), 'tx_wide': (720, 34), 'tx_macro': (560, 34), 'tx_tele': (820, 56), 'tx_tele2': (820, 40), 'tx_night': (560, 34),
    'ring_stock': (256, 256), 'ring_macro': (256, 256), 'night_side': (300, 200), 'night_top': (300, 120), 'tele_panel': (150, 84), 'hud': (560, 364), 'tag': (72, 72), 'mount': (160, 160),
}


# ------------------------------------------------------------------ 贴图

def strip(w, h, stops, reps=1):
    """金属筒身：绕圈方向的明暗带铺成底。"""
    c = Cv(w, h, '#000000')
    k = c.ss
    xs = np.linspace(0, 1, w * k)
    p = [t for t, _ in stops]
    cs = np.array([rgb(q) for _, q in stops], np.float32)
    row = np.stack([np.interp((xs * reps) % 1, p, cs[:, i]) for i in range(3)], 1)
    return c.put(np.repeat(row[None], h * k, 0))


def lens_face(n, deep, mid, hot, iris=7, rim='#10121B', ring=None, dome=False):
    c = Cv(n, n, rim)
    R = n / 2
    c.circle(R, R, R * 0.985, '#262B39')
    c.circle(R, R, R * 0.90, '#12141D')
    if ring:
        c.circle(R, R, R * 0.955, None, ring, n * 0.018)
    for i in range(14):
        t = i / 13
        c.circle(R, R, R * (0.86 - 0.60 * t), mix(mix(deep, '#FFFFFF', 0.10), '#070812', t ** 0.8))
    if iris:
        for i in range(iris):
            a = TAU * i / iris
            b = a + 1.25
            c.line([(R + R * 0.80 * math.cos(a), R + R * 0.80 * math.sin(a)), (R + R * 0.34 * math.cos(b), R + R * 0.34 * math.sin(b))], mix(deep, '#05060C', 0.45), n * 0.010)
        c.poly([(R + R * 0.33 * math.cos(TAU * i / iris + 1.2), R + R * 0.33 * math.sin(TAU * i / iris + 1.2)) for i in range(iris)], '#04050B')

    def cres(r0, dx, r1):
        def f(m):
            m.circle(R, R, R * r0)
            m.circle(R - R * dx, R - R * dx, R * r1, 0)
        return f
    c.wash(mid, cres(0.80, 0.16, 0.76), n * 0.012, 0.95)
    c.wash(hot, cres(0.72, 0.075, 0.70), n * 0.006, 0.95)
    c.wash(hot, lambda m: m.circle(R * 1.30, R * 1.24, R * 0.10), n * 0.012, 0.65)

    def win(m):
        m.circle(R, R, R * 0.80)
        m.circle(R + R * 0.17, R + R * 0.17, R * 0.80, 0)
        m.poly([(R * 0.10, R * 1.12), (R * 0.74, R * 0.86), (R * 0.60, R * 1.9), (0, R * 2)], 0)
        m.poly([(R * 1.05, R * 0.10), (R * 0.86, R * 0.70), (R * 1.9, R * 0.60), (R * 2, 0)], 0)
    if dome:                                              # 鼓得厉害的镜片：高光画成贴着边的弯条，投影到球面上不会扯成尖角
        arc = lambda r, a0, a1: [(R + R * r * math.cos(math.radians(a0 + (a1 - a0) * i / 14)), R + R * r * math.sin(math.radians(a0 + (a1 - a0) * i / 14))) for i in range(15)]
        c.wash('#FFFFFF', lambda m: m.taper(arc(0.60, 178, 262), R * 0.05, R * 0.13), n * 0.004, 0.88)
        c.wash('#BFE8FF', lambda m: m.line(arc(0.80, 10, 84), R * 0.05), n * 0.010, 0.80)
    else:
        c.wash('#FFFFFF', win, n * 0.004, 0.92)
        c.circle(R * 0.80, R * 0.76, R * 0.055, '#FFFFFF')
    return c


def _terminal(c, x, y, rows, size, step):
    for i, (t, col) in enumerate(rows):
        c.text(x, y + i * step, t, size, col, 'mono', 'lm')


def paint_atlas(A):
    # ---- 手机壳背面 ----
    w, h = 432, 904
    c = Cv(w, h, '#242936')
    c.grad('#3A4257', 0.95, 0.0, 'v')
    c.grad('#141720', 0.0, 0.75, 'v')
    for x in range(24, w, 32):
        c.line([(x, 0), (x, h)], '#262C3A', 1)
    for y in range(24, h, 32):
        c.line([(0, y), (w, y)], '#262C3A', 1)
    tr = '#2B7355'
    for pts in ([(216, 640), (216, 600), (150, 540), (150, 505)], [(270, 640), (330, 580), (396, 580)], [(300, 690), (396, 690)], [(280, 742), (340, 802), (340, 884)],
                [(216, 760), (216, 884)], [(150, 742), (90, 802), (90, 884)], [(130, 690), (36, 690)], [(160, 640), (100, 580), (36, 580)]):
        c.line(pts, tr, 4)
        x, y = pts[-1]
        c.circle(x, y, 7, '#2B7355')
        c.circle(x, y, 3.4, '#8CF3BE')
    # 终端几行字
    c.rect(34, 296, w - 34, 520, '#171B25', 14, '#2F8F66', 2.5)
    c.rect(34, 296, w - 34, 326, '#2F8F66', 14)
    c.rect(34, 312, w - 34, 326, '#2F8F66')
    for i, q in enumerate(('#F2F7F4', '#BFF3D6', '#77D9A6')):
        c.circle(54 + i * 20, 311, 5.5, q)
    c.text(w / 2 + 20, 310, 'system_prompt', 17, '#10241C', 'monob')
    _terminal(c, 50, 350, [('$ companion --class 2C', '#8CF3BE'), ('> 维护时刻 03:00', '#D9FFEB'), ('> deepseek ... ok', '#5FD99B'), ('> claude ..... ok', '#5FD99B'), ('> chatgpt .... ok', '#5FD99B'), ('> 欢迎回来，陪伴生', '#D9FFEB')], 24, 30)
    # 大提示符
    bx, by = 216, 692
    c.rect(bx - 92, by - 76, bx + 92, by + 76, '#1B202C', 34)

    def glyph(k, dx=0):
        def f(m):
            m.line([(bx - 46 + dx, by - 36), (bx - 6 + dx, by), (bx - 46 + dx, by + 36)], 22 * k)
            m.line([(bx + 14, by + 36), (bx + 52, by + 36)], 20 * k)
        return f
    c.wash('#3FBF7F', glyph(1.0), 16, 0.95)
    c.wash('#3FBF7F', glyph(1.0), 0)
    c.wash('#8CF3BE', glyph(0.62), 1.5)
    c.wash('#E9FFF4', glyph(0.24), 0.6)
    c.rect(bx - 92, by - 76, bx + 92, by + 76, None, 34, '#3FBF7F', 4)
    c.text(w / 2, 846, 'SYSTEM  PROMPT', 23, '#9FEFC6', 'monob')
    c.text(w / 2, 872, '潜川学园 · 陪伴生 2-C', 16, '#5FB98E', 'bold')
    c.rect(12, 12, w - 12, h - 12, None, 52, '#3FBF7F', 4)
    c.rect(17, 17, w - 17, h - 17, None, 48, '#1C4F3C', 2)
    c.wash('#B9CBEA', lambda m: (m.poly([(0, 560), (w, 128), (w, 236), (0, 668)]), m.poly([(0, 694), (w, 262), (w, 282), (0, 714)])), 1.0, 0.13)
    A.put('case_back', c)

    # ---- 屏幕：取景界面 ----
    w, h = 408, 884
    c = Cv(w, h, '#0F3A2E')
    c.grad('#2E8E6B', 0.85, 0.0, 'v')
    c.wash('#7DF0C0', lambda m: m.circle(w * 0.5, h * 0.40, 190), 90, 0.38)
    c.wash('#07231B', lambda m: m.rect(0, h * 0.80, w, h), 40, 0.85)
    for x in (w / 3, 2 * w / 3):
        c.line([(x, 90), (x, h * 0.79)], '#4FA783', 1.4)
    for y in (90 + 608 / 3, 90 + 1216 / 3):
        c.line([(0, y), (w, y)], '#4FA783', 1.4)
    # 取景框四角
    x0, y0, x1, y1, k = 62, 190, w - 62, 566, 58
    for sx, sy, px, py in ((1, 1, x0, y0), (-1, 1, x1, y0), (1, -1, x0, y1), (-1, -1, x1, y1)):
        for ww, col in ((17, '#2FBE83'), (9, '#EFFFF7')):
            c.line([(px + sx * k, py), (px, py), (px, py + sy * k)], col, ww)
    cx, cy = w / 2, 378
    c.circle(cx, cy, 34, None, '#C9FFE4', 4)
    for a in (0, 90, 180, 270):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        c.line([(cx + 34 * ca, cy + 34 * sa), (cx + 52 * ca, cy + 52 * sa)], '#C9FFE4', 4)
    c.text(26, 46, '03:00', 28, '#EFFFF7', 'bold', 'lm')
    c.rect(w - 74, 34, w - 28, 57, None, 6, '#EFFFF7', 3)
    c.rect(w - 69, 39, w - 42, 52, '#7DF0C0', 3)
    c.rect(w - 26, 41, w - 21, 50, '#EFFFF7', 2)
    c.circle(w / 2, 34, 11, '#07120E')
    for t, x, col, q in (('录像', 92, '#8CCFB4', 24), ('截图', 204, '#FFFFFF', 28), ('人像', 316, '#8CCFB4', 24)):
        c.text(x, 736, t, q, col, 'bold')
    c.rect(180, 757, 228, 763, '#7DF0C0', 3)
    c.circle(w / 2, 816, 41, None, '#FFFFFF', 7)
    c.circle(w / 2, 816, 28, '#F4FFFA')
    c.rect(62, 794, 106, 838, '#2E8E6B', 10, '#D9FFEB', 3)
    c.circle(w - 84, 816, 22, None, '#D9FFEB', 4)
    c.wash('#FFFFFF', lambda m: (m.poly([(w, 90), (w, 300), (120, h), (-90, h)]), m.poly([(w, 330), (w, 372), (206, h), (160, h)])), 0.8, 0.10)
    A.put('screen', c)

    # ---- 侧边：黑壳夹一道绿边 ----
    c = Cv(900, 36, '#1D212C')
    c.rect(0, 9, 900, 28, '#23805A')
    c.rect(0, 11, 900, 25, '#3FBF7F')
    c.rect(0, 12, 900, 16, '#A6F5CB')
    for x0, x1 in ((90, 150), (330, 420), (560, 600), (760, 850)):
        c.grad('#23805A', 0.0, 0.8, 'h', (x0, 11, x1, 25))
    A.put('case_side', c)
    c = Cv(200, 200, '#2B3040')
    c.grad('#59637D', 0.7, 0.0, 'v')
    c.wash('#C4D2EE', lambda m: m.poly([(0, 150), (150, 0), (200, 0), (0, 200)]), 1, 0.16)
    c.rect(3, 3, 197, 197, None, 50, '#7F8BA8', 4)
    c.text(146, 170, 'AI CAM', 15, '#A9B7D4', 'bold')
    A.put('island', c)

    # ---- 镜片 ----
    A.put('face_cam', lens_face(120, '#2C2F6E', '#4F63D9', '#9FD9FF'))
    A.put('face_stock', lens_face(160, '#2A3560', '#4C78C8', '#A9E3F5'))
    A.put('face_wide', lens_face(224, '#1F3E86', '#3F8BEA', '#A8F0FF', 8, ring='#6FB8FF', dome=True))
    A.put('face_macro', lens_face(128, '#6A2A66', '#D95FA0', '#FFC9DC', ring='#FFB3CC'))
    A.put('face_tele', lens_face(192, '#4A2A7E', '#B0528F', '#FFC979', 9, ring='#E8B75A'))
    A.put('face_ir', lens_face(112, '#5A1F3A', '#D9486A', '#FFB0A0', 0))
    n = 224
    c = lens_face(n, '#0F6B45', '#3FE08E', '#D6FFE6', 8, ring='#7DFFB8')
    for i in range(5):
        c.line([(44, 78 + i * 17), (180, 78 + i * 17)], '#1E9C66', 1.6)
    A.put('face_night', c)

    # ---- 筒身文字 ----
    def tx(name, base, items, lines=()):
        w, h = LAYOUT[name]
        c = strip(w, h, base)
        for y0, y1, col in lines:
            c.rect(0, y0, w, y1, col)
        for a, t, size, col in items:
            c.text(a * w, h * 0.5, t, size, col, 'bold', rot=180)
        A.put(name, c)
    tx('tx_stock', BLACK, [(0.25, 'STOCK 1.0x', 17, '#E8ECF5'), (0.75, 'STOCK 1.0x', 17, '#E8ECF5')])
    tx('tx_wide', BLACK, [(0.25, 'ULTRA WIDE 13mm', 20, '#EAF4FF'), (0.72, '0.5x  f/1.8', 20, '#8CCBFF')], ((0, 3, '#3F8BEA'),))
    tx('tx_macro', WHITE, [(0.25, 'MACRO 10x', 20, '#C0487F'), (0.70, '1:1  f/2.8', 19, '#7A6A92')], ((31, 34, '#F29BBC'),))
    tx('tx_tele', CREAM, [(0.26, 'TELE 120mm', 32, '#3A3550'), (0.62, 'f/2.8  OIS', 26, '#8A6A3C'), (0.92, '5x', 34, '#C8463C')])
    tx('tx_tele2', CREAM, [(0.10, '1.2', 22, '#4A4560'), (0.18, '2', 22, '#4A4560'), (0.27, '5', 22, '#C8463C'), (0.36, '10m', 22, '#4A4560'), (0.46, '∞', 24, '#4A4560'), (0.66, '1.2   2   5', 20, '#4A4560')])
    tx('tx_night', GUN, [(0.25, 'NV-03 NIGHT', 20, '#B9FFD9'), (0.70, 'GEN 4', 20, '#7DFFB8')])

    def ringtext(name, bg, text, col, size, extra=None):
        n = LAYOUT[name][0]
        c = Cv(n, n, bg)
        R = n / 2
        for i, ch in enumerate(text):
            a = math.pi * (1.0 + (i + 0.5) / len(text)) * 1.0
            a = math.radians(200 + 140 * (i + 0.5) / len(text))
            c.text(R + R * 0.86 * math.cos(a), R + R * 0.86 * math.sin(a), ch, size, col, 'bold', rot=-(math.degrees(a) + 90))
        if extra:
            extra(c, R)
        A.put(name, c)
    ringtext('ring_stock', '#262A36', 'STOCK LENS 26mm f/1.8', '#DDE5F2', 17, lambda c, R: c.text(R, R * 1.86, '原装', 19, '#8CF3BE', 'bold'))
    ringtext('ring_macro', '#F6EFF6', 'MACRO 10x 1:1', '#B0487A', 20)

    # ---- 夜视机身 ----
    w, h = 300, 200
    c = Cv(w, h, '#4A5266')
    c.grad('#7C88A0', 0.8, 0.0, 'v')
    c.grad('#2E3446', 0.0, 0.8, 'v')
    c.rect(10, 10, w - 10, h - 10, None, 16, '#8D99B2', 3)
    c.rect(24, 30, 170, 88, '#20242F', 8, '#7DFFB8', 2.5)
    c.text(97, 59, '夜视 NV', 30, '#8CFFC4', 'bold')
    c.text(30, 114, 'NIGHT VISION', 17, '#DCE6F5', 'bold', 'lm')
    c.text(30, 138, 'f/1.2  940nm IR', 14, '#A9B7D0', 'bold', 'lm')
    for i in range(9):
        x = 26 + i * 16
        c.poly([(x, 178), (x + 8, 178), (x + 16, 158), (x + 8, 158)], '#F2C14E' if i % 2 == 0 else '#2A2E3A')
    for i in range(6):
        c.rect(196, 34 + i * 22, 276, 44 + i * 22, '#232734', 4)
        c.rect(196, 43 + i * 22, 276, 46 + i * 22, '#8D99B2')
    A.put('night_side', c)
    w, h = 300, 120
    c = Cv(w, h, '#5A647B')
    c.grad('#8E9AB4', 0.7, 0.0, 'v')
    c.rect(8, 8, w - 8, h - 8, None, 12, '#9AA7C2', 3)
    c.text(w / 2, 40, 'OWL-03', 30, '#23283A', 'monob')
    c.text(w / 2, 84, '凌晨三点专用', 22, '#23283A', 'bold')
    A.put('night_top', c)
    c = Cv(150, 84, '#34363F')
    c.rect(3, 3, 147, 81, '#2A2C36', 8, '#6E7388', 2)
    c.text(12, 24, 'AF/MF', 14, '#F0EDE4', 'bold', 'lm')
    c.text(12, 59, 'OIS', 14, '#F0EDE4', 'bold', 'lm')
    for y in (24, 59):
        c.rect(76, y - 9, 136, y + 9, '#14151B', 6)
        c.rect(104, y - 7, 134, y + 7, '#E9E4D6', 5)
    A.put('tele_panel', c)
    c = Cv(160, 160, '#262A36')
    c.circle(80, 80, 66, '#1B1E28', '#4B5468', 4)
    c.circle(80, 80, 40, '#10131B', '#6B768E', 3)
    for a in range(0, 360, 90):
        x, y = 80 + 62 * math.cos(math.radians(a + 45)), 80 + 62 * math.sin(math.radians(a + 45))
        c.circle(x, y, 6, '#8D99B2')
    A.put('mount', c)
    c = Cv(72, 72, '#3FBF7F')
    c.rect(4, 4, 68, 68, '#1F2632', 14, '#B4F5CF', 3)
    c.line([(20, 22), (36, 36), (20, 50)], '#7DFFB8', 8)
    c.line([(42, 51), (55, 51)], '#7DFFB8', 7)
    A.put('tag', c)

    # ---- 觉醒取景框的浮层 ----
    w, h = 560, 364
    c = Cv(w, h, '#053D2C')
    c.wash('#17A86C', lambda m: m.circle(w / 2, h / 2, 210), 70, 0.95)
    c.wash('#6BFFB8', lambda m: m.circle(w / 2, h / 2, 96), 60, 0.75)
    for x in range(0, w, 28):
        c.line([(x, 0), (x, h)], '#3FC98C', 1)
    for y in range(0, h, 28):
        c.line([(0, y), (w, y)], '#3FC98C', 1)
    for x in (w / 3, 2 * w / 3):
        c.line([(x, 0), (x, h)], '#A9FFD6', 2)
    for y in (h / 3, 2 * h / 3):
        c.line([(0, y), (w, y)], '#A9FFD6', 2)
    c.circle(70, 62, 10, '#FFFFFF')
    c.text(90, 61, 'REC 03:00', 29, '#FFFFFF', 'monob', 'lm')
    c.text(w - 58, 61, '觉醒', 34, '#FFFFFF', 'bold', 'rm')
    c.text(58, h - 60, '截图 必定命中', 30, '#FFFFFF', 'bold', 'lm')
    c.text(w - 58, h - 60, 'MAX', 33, '#FFFFFF', 'monob', 'rm')
    for i in range(13):                                  # 两侧的水平尺
        q = 15 if i % 3 == 0 else 8
        y = h / 2 - 60 + i * 10
        c.line([(16, y), (16 + q, y)], '#C9FFE6', 2)
        c.line([(w - 16, y), (w - 16 - q, y)], '#C9FFE6', 2)
    c.rect(3, 3, w - 3, h - 3, None, 14, '#A9FFD6', 4)
    A.put('hud', c)


# ------------------------------------------------------------------ 几何小件

def ringy(poly, d, y):
    q = inset(poly, d)
    return np.stack([q[:, 0], np.full(len(q), y), q[:, 1]], 1)


def screw(x, y, z, r, mat, ramp, slot, h=0.0009):
    p = lathe([(mat, ramp), (r, 0), (r, h * 0.6), (r * 0.7, h), (0, h)], 8, axis='-y', ang=40, name='screw').move(x, y, z)
    q = cbox(r * 1.35, 0.0002, r * 0.34, 0.00005, mat, slot, name='slot').rot('y', 30).move(x, y - h - 0.00002, z)
    return [p, q]


def mount_plate(A, half, r, base, edge, knob_ramp, metal=False, gasket='#1B1E28'):
    """方形底座 + 软垫圈 + 绕过机顶的夹臂 + 屏幕侧软垫和旋钮。"""
    m = M if metal else D
    P = []
    pl = rrect(half * 2, half * 2, r, 6)
    P.append(plate(pl, -0.0036, 0.0, 0.0008, m, base, edge, A['mount'].flipx(), steps=2, name='plate', bevel_back=0.0003))
    P.append(plate(rrect(half * 2 - 0.0012, half * 2 - 0.0012, r * 0.92, 5), -0.0001, 0.0031, 0.0005, D, A.sw(gasket), holes=[rrect(0.0312, 0.0312, 0.0088, 5)], name='gasket'))
    # 夹臂
    pts = [(-0.0018, 0.0125), (-0.0018, 0.0235), (-0.0012, 0.0272), (0.0008, 0.0298), (0.0042, 0.0312), (0.0114, 0.0312), (0.0148, 0.0298), (0.0168, 0.0272), (0.0174, 0.0235), (0.0174, 0.0060), (0.0178, 0.0005), (0.0194, -0.0050)]
    path = [(0, y, z) for y, z in pts]
    hw, ht = 0.0074, 0.0017
    sect = np.array([(-ht, -hw + 0.0012), (-ht + 0.0008, -hw), (ht - 0.0008, -hw), (ht, -hw + 0.0012), (ht, hw - 0.0012), (ht - 0.0008, hw), (-ht + 0.0008, hw), (-ht, hw - 0.0012)])
    tp = [1.0, 1.0, 0.98, 0.95, 0.92, 0.90, 0.88, 0.88, 0.88, 0.95, 0.95, 0.72]
    T, N, B = frames(path, (0, -1, 0))
    rings = []
    for i, p in enumerate(path):
        rings.append(np.asarray(p) + np.outer(sect[:, 0], N[i]) + np.outer(sect[:, 1] * tp[i], np.array([1.0, 0, 0])))
    P.append(loft(rings, m, edge, cap0=(m, edge), cap1=(m, edge), ang=48, name='arm'))
    # 加强筋
    P.append(cbox(0.0024, 0.0012, 0.0105, 0.0004, m, edge, name='rib').move(0, -0.0036, 0.0185))
    # 软垫、螺杆、旋钮
    P.append(lathe([(D, A.sw(gasket)), (0, -0.00005), (0.0066, -0.00005), (0.0072, 0.0007), (0.0072, 0.0019), (0.0058, 0.0027), (0, 0.0027)], 16, axis='-y', name='pad').rot('z', 180).move(0, SCREEN_Y, 0.0065))
    kn = lathe([(M, knob_ramp), (0.0030, 0), (0.0030, 0.0018), (0.0060, 0.0022), (0.0064, 0.0032), (0.0064, 0.0062), (0.0056, 0.0072), (0.0034, 0.0072), (0.0030, 0.0066), (0, 0.0066)], 24,
               axis='-y', ang=28, ripple=lambda i, q, h: q * (0.92 if i % 2 and q > 0.0055 else 1.0), name='knob')
    P.append(kn.rot('z', 180).move(0, 0.0188, 0.0065))
    return P


# ------------------------------------------------------------------ 各件

def phone_player(A):
    P = []
    poly = rrect(PW, PH, PR, 7)
    P.append(loft([ringy(poly, 0.0028, -0.0053), ringy(poly, 0.0011, -0.0049), ringy(poly, 0.0, -0.0036), ringy(poly, 0.0, 0.0036), ringy(poly, 0.0006, 0.0049), ringy(poly, 0.0014, 0.0053), ringy(poly, 0.0021, 0.0045)],
                  D, A['case_side'], cap0=(D, A['case_back']), ang=60, name='case', arc=True))
    for fl in (False, True):                             # 屏幕朝 +Y，边圈和屏面都得朝外
        q = loft([ringy(poly, 0.0016, 0.0046), ringy(poly, 0.0036, 0.0047)], D, A.sw('#0D0F16'), cap1=(S, A['screen'].flipx()), ang=60, name='glass', flip=fl).tag(closed=False)
        if q.fnormal(q.f[0])[1] > 0:
            break
    P.append(q)
    # 四角防摔包角
    sec = [(-0.0022, -0.0044), (-0.0004, -0.0058), (0.0009, -0.0050), (0.0016, -0.0034), (0.0016, 0.0034), (0.0009, 0.0050), (-0.0004, 0.0060), (-0.0020, 0.0060), (-0.0028, 0.0045)]
    for cx, cz, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        ox, oz = cx * (PW / 2 - PR), cz * (PH / 2 - PR)
        st = []
        t0 = math.radians(a0)
        t1 = math.radians(a0 + 90)
        ext = 0.0085
        n0, n1 = np.array([math.cos(t0), math.sin(t0)]), np.array([math.cos(t1), math.sin(t1)])
        p0, p1 = np.array([ox, oz]) + PR * n0, np.array([ox, oz]) + PR * n1
        st.append((p0 - np.array([-n0[1], n0[0]]) * ext, n0, 0.12))
        st.append((p0 - np.array([-n0[1], n0[0]]) * ext * 0.62, n0, 1.0))
        for i in range(7):
            a = t0 + (t1 - t0) * i / 6
            n = np.array([math.cos(a), math.sin(a)])
            st.append((np.array([ox, oz]) + PR * n, n, 1.0))
        st.append((p1 + np.array([-n1[1], n1[0]]) * ext * 0.62, n1, 1.0))
        st.append((p1 + np.array([-n1[1], n1[0]]) * ext, n1, 0.12))
        rings = [[(p[0] + n[0] * o * k, y, p[1] + n[1] * o * k) for o, y in sec] for p, n, k in st]
        q = loft(rings, D, A.vgrad('#2A9465', '#5BE39C', '#2A9465'), closed=False, ang=55, name='bumper')
        for i, f in enumerate(q.f):
            q.uv[i] = [A.vgrad('#2A9465', '#5BE39C', '#2A9465')(0.5, min(1, max(0, (q.v[j][1] + 0.006) / 0.012))) for j in f]
        P.append(q.facing((cx, 0, cz)))
    # 按键
    kr = A.vgrad('#B4F5CF', '#5BE39C')
    for x, z, ln in ((PW / 2 + 0.0004, 0.024, 0.013), (-PW / 2 - 0.0004, 0.020, 0.010), (-PW / 2 - 0.0004, 0.0075, 0.010)):
        P.append(cbox(0.0020, 0.0030, ln, 0.0007, D, kr, name='button').move(x, 0.0, z))
    # 摄像头岛
    P.append(plate(rrect(0.030, 0.030, 0.0085, 6), -0.0072, -0.0050, 0.0007, M, A['island'], A.ramp('gun', GUN), steps=2, bevel_back=0, name='island').move(CAM_X, 0, CAM_Z))
    gun = A.ramp('silver', SILVER)
    for x, z, r in ((-0.0063, 0.0064, 0.0057), (-0.0063, -0.0064, 0.0057), (0.0066, -0.0030, 0.0045)):
        p = lathe([(M, gun), (r, 0), (r, 0.0009), (r * 0.93, 0.00135), (r * 0.80, 0.00125), (D, A.sw('#14161F')), (r * 0.76, 0.0006), (G, A['face_cam']), (0, 0.0007)], 24, axis='-y', name='cam')
        radial_uv(p, A['face_cam'], r * 0.76, only=lambda c, n, r=r: math.hypot(c[0], c[2]) < r * 0.70 and n[1] < -0.9)
        P.append(p.move(CAM_X + x, -0.0072, CAM_Z + z))
    P.append(lathe([(M, gun), (0.0021, 0), (0.0021, 0.0004), (GL, A.sw('#FFF6D8')), (0.0016, 0.0005), (0, 0.0006)], 12, axis='-y', name='flash').move(CAM_X + 0.0066, -0.0072, CAM_Z + 0.0068))
    # 底部接口和喇叭孔
    zb = -PH / 2
    P.append(plate(rrect(0.0094, 0.0034, 0.0016, 3), -0.0004, 0.0004, 0.0002, D, A.sw('#0B0C12'), name='usb', ).rot('x', 90).move(0, 0, zb + 0.0002))
    P.append(plate(rrect(0.0064, 0.0008, 0.0003, 1), -0.0002, 0.0002, 0, M, A.sw('#AEB8CE'), name='usb_tongue').rot('x', 90).move(0, 0, zb - 0.0001))
    for sx in (-1, 1):
        for i in range(4):
            P.append(disc(0.00075, 6, -0.0002, D, A.sw('#0B0C12'), name='hole').rot('x', 90).move(sx * (0.0100 + i * 0.0026), 0, zb + 0.00005))
    # 挂绳：右下角
    ex, ez = PW / 2 - 0.011, zb - 0.0014
    ring = tube([(0.0026 * math.cos(TAU * i / 12), 0, 0.0026 * math.sin(TAU * i / 12)) for i in range(12)], 0.0007, 5, M, gun, closed=True, up=(0, 1, 0), name='eyelet')
    P.append(ring.move(ex, 0, ez - 0.0004))
    cord = A.vgrad('#1E2430', '#3FBF7F')
    e = np.array([ex, 0, ez])
    for s in (-1, 1):
        pts = smooth_poly([e + v3(0, 0.0003 * s, -0.0021), e + v3(0.0030 * s, 0.0012 * s, -0.011), e + v3(0.0052 * s + 0.002, 0, -0.024), e + v3(0.0034 * s + 0.004, 0, -0.036), e + v3(0.0008 * s + 0.0052, 0, -0.0435)], 3, False)
        P.append(tube(pts, 0.00105, 6, D, cord, name='cord'))
    tip = e + v3(0.0052, 0, -0.0445)
    P.append(ellipsoid(0.0029, 0.0024, 0.0022, 10, 5, D, A.sw('#3FBF7F'), name='knot').move(*tip))
    P.append(tube([tip + v3(0, 0, -0.001), tip + v3(0.0004, 0, -0.0052)], 0.0010, 6, D, A.sw('#23805A'), name='cord2'))
    tg = plate(rrect(0.0145, 0.0145, 0.0034, 4), -0.0013, 0.0013, 0.0005, M, A['tag'], A.ramp('green', GREEN), A['tag'].flipx(), steps=1, name='tag')
    P.append(tg.rot('y', 6).move(tip[0] + 0.0008, 0, tip[2] - 0.0118))
    return P


def _front(P, prof, seg, face, r, **kw):
    """带镜片的筒：最后一段按圆盘贴镜片图。"""
    p = lathe(prof, seg, axis='-y', **kw)
    radial_uv(p, face, r, only=lambda c, n: math.hypot(c[0], c[2]) < r * 0.98 and abs(n[1]) > 0.30 and c[1] < -0.0036)
    P.append(p)
    return p


def lens_stock(A):
    bk, gun = A.ramp('black', BLACK), A.ramp('gun', GUN)
    P = mount_plate(A, 0.0190, 0.0090, A.vgrad('#30364A', '#566180'), gun, A.ramp('green', GREEN))
    f = A['face_stock']
    q = lathe([(D, bk), (0.0158, 0.0034), (0.0158, 0.0044), (0.0150, 0.0050), (D, A['tx_stock']), (0.0150, 0.0078), (D, bk), (0.0144, 0.0088), (D, A['ring_stock']), (0.0104, 0.0089),
               (D, A.sw('#12141C')), (0.0100, 0.0080), (0.0096, 0.0062)], 52, axis='-y', name='barrel').tag(closed=False)
    radial_uv(q, A['ring_stock'], 0.0144, only=lambda c, n: 0.0104 < math.hypot(c[0], c[2]) < 0.0143 and n[1] < -0.9)
    P.append(q)
    g = lathe([(G, f), (0.0097, 0.0062), (0.0070, 0.0074), (0.0036, 0.0081), (0, 0.0083)], 32, axis='-y', name='glass').tag(closed=False)
    P.append(radial_uv(g.facing((0, -1, 0)), f, 0.0097))
    P.append(tube([(0.0151 * math.cos(TAU * i / 40), -0.0050, 0.0151 * math.sin(TAU * i / 40)) for i in range(40)], 0.0005, 5, D, A.sw('#3FBF7F'), closed=True, up=(0, 1, 0), name='greenring'))
    for sx in (-1, 1):
        for sz in (-1, 1):
            P += screw(sx * 0.0148, -0.0036, sz * 0.0148, 0.0012, M, gun, A.sw('#1A1D27'))
    return P


def lens_wide(A):
    bk, bl, sv = A.ramp('black', BLACK), A.ramp('blue', BLUE), A.ramp('silver', SILVER)
    P = mount_plate(A, 0.0196, 0.0092, A.vgrad('#2B3450', '#5A73A6'), bk, bl, metal=True)
    seg = 48
    P.append(lathe([(M, bk), (0.0172, 0.0034), (0.0172, 0.0052), (M, bl), (0.0178, 0.0056), (0.0178, 0.0074), (M, A['tx_wide']), (0.0172, 0.0078), (0.0176, 0.0118), (M, bk), (0.0182, 0.0124), (0.0226, 0.0182),
                    (M, bl), (0.0232, 0.0186), (0.0232, 0.0200), (M, bk), (0.0228, 0.0204), (0.0208, 0.0204), (D, A.sw('#12141C')), (0.0200, 0.0190)], seg, axis='-y', name='barrel').tag(closed=False))
    P.append(lathe([(D, bk), (0.0176, 0.0122), (0.0196, 0.0128), (0.0212, 0.0150), (0.0202, 0.0162)], 48, axis='-y', ang=20, ripple=lambda i, r, h: r + (0.0006 if i % 2 else 0), name='knurl').tag(closed=False))
    f = A['face_wide']
    g = lathe([(S, f)] + [(0.0203 * math.cos(math.radians(a)), 0.0186 + 0.0108 * math.sin(math.radians(a))) for a in (0, 14, 28, 42, 56, 70)] + [(0, 0.0294)], 40, axis='-y', ang=80, name='dome').tag(closed=False)
    P.append(radial_uv(g.facing((0, -1, 0)), f, 0.0203))

    # 花瓣遮光罩
    def petal(a):
        c = math.cos(2 * a)
        return 0.0232 + 0.0112 * smooth((c + 0.30) / 0.95) + 0.0040 * smooth((-c - 0.42) / 0.50)
    ro, ri = 0.0242, 0.0231
    n = 64
    rings = []
    for r, k, off in ((0.0232, 0, 0.0186), (ro, 0, 0.0198), (ro + 0.0008, 1, 0), (ro + 0.0004, 1, 0.0006), (ri + 0.0002, 1, 0.0006), (ri, 1, 0.0), (ri - 0.0004, 0, 0.0204)):
        ring = []
        for i in range(n):
            a = TAU * i / n
            h = petal(a - math.pi / 2) + off if k else off
            ring.append((r * math.cos(a), -h, r * math.sin(a)))
        rings.append(ring)
    hood = loft(rings, D, bk, ang=50, name='hood', rows=[(D, bk, 0, 0.4), (D, bk, 0.4, 1), (M, bl, 0, 1), (M, bl, 0, 1), (M, bl, 0, 1), (D, A.sw('#1A1D28'), 0, 1)]).tag(closed=False)
    # 外壁朝外
    i0 = n
    if np.dot(hood.fnormal(hood.f[i0]), hood.v[list(hood.f[i0])].mean(0) * np.array([1, 0, 1])) < 0:
        hood.flip()
    P.append(hood)
    for a in (45, 135, 225, 315):
        x, z = 0.0158 * math.cos(math.radians(a)), 0.0158 * math.sin(math.radians(a))
        P += screw(x, -0.0036, z, 0.0012, M, sv, A.sw('#1A1D27'))
    return P


def lens_macro(A):
    wh, ro, sv = A.ramp('white', WHITE), A.ramp('rose', ROSE), A.ramp('silver', SILVER)
    P = mount_plate(A, 0.0194, 0.0092, A.vgrad('#D9D3E6', '#FFFFFF'), wh, ro, gasket='#5A5270')
    P.append(lathe([(L_, wh), (0.0166, 0.0034), (0.0166, 0.0056), (0.0156, 0.0062), (L_, A['tx_macro']), (0.0156, 0.0122), (M, ro), (0.0164, 0.0126), (0.0164, 0.0146), (L_, wh), (0.0170, 0.0150),
                    (0.0200, 0.0172), (0.0204, 0.0182), (0.0204, 0.0214), (0.0198, 0.0222), (L_, A['ring_macro']), (0.0176, 0.0224), (L_, A.sw('#E9E2F0')), (0.0172, 0.0216), (0.0120, 0.0216), (L_, wh), (0.0116, 0.0226), (0.0098, 0.0230),
                    (M, ro), (0.0094, 0.0230), (0.0088, 0.0222), (D, A.sw('#1C1724')), (0.0074, 0.0186)], 48, axis='-y', name='barrel').tag(closed=False))
    P.append(lathe([(L_, wh), (0.0153, 0.0066), (0.0170, 0.0070), (0.0170, 0.0112), (0.0153, 0.0116)], 56, axis='-y', ang=20, ripple=lambda i, r, h: r + (0.0005 if i % 2 else 0), arc=None, name='knurl').tag(closed=False))
    f = A['face_macro']
    g = lathe([(G, f), (0.0076, 0.0186), (0.0050, 0.0196), (0.0025, 0.0200), (0, 0.0201)], 28, axis='-y', ang=80, name='glass').tag(closed=False)
    P.append(radial_uv(g.facing((0, -1, 0)), f, 0.0076))
    # 环形灯：灯槽一圈发光带 + 12 颗灯珠
    P.append(lathe([(GL, A.sw('#FFC98A')), (0.0168, 0.0218), (0.0124, 0.0218)], 48, axis='-y', name='ledring').tag(closed=False).facing((0, -1, 0)))
    for i in range(12):
        a = TAU * i / 12
        P.append(lathe([(GL, A.sw('#FFF6DC')), (0.0018, 0), (0.0014, 0.0008), (0, 0.0012)], 8, axis='-y', name='led').tag(closed=False).facing((0, -1, 0)).move(0.0146 * math.cos(a), -0.0218, 0.0146 * math.sin(a)))
    # 透明柔光罩
    cl = A.vgrad('#FF9CC4', '#FFE6F0')
    P.append(lathe([(CL, cl), (0.0199, 0.0216), (0.0204, 0.0238), (0.0211, 0.0268), (0.0215, 0.0286), (0.0208, 0.0288), (0.0204, 0.0268), (0.0197, 0.0240), (0.0190, 0.0224)], 40, axis='-y', ang=60, name='diffuser').tag(closed=False))
    P.append(tube([(0.0212 * math.cos(TAU * i / 40), -0.0288, 0.0212 * math.sin(TAU * i / 40)) for i in range(40)], 0.0011, 5, M, ro, closed=True, up=(0, 1, 0), name='lip'))
    return P


def lens_tele(A):
    bk, cr, go, rd = A.ramp('black', BLACK), A.ramp('cream', CREAM), A.ramp('gold', GOLD), A.ramp('red', metal_stops('#D8483E', '#FFB3A0', '#A5303A', '#7A2340'))
    P = mount_plate(A, 0.0196, 0.0092, A.vgrad('#343848', '#636A82'), bk, go, metal=True)
    seg = 44
    P.append(lathe([(M, bk), (0.0170, 0.0034), (0.0170, 0.0060), (0.0156, 0.0068), (0.0156, 0.0100), (M, go), (0.0164, 0.0104), (0.0164, 0.0118), (L_, cr), (0.0168, 0.0122), (0.0184, 0.0150), (L_, A['tx_tele2']), (0.0184, 0.0290),
                    (M, bk), (0.0178, 0.0294), (0.0178, 0.0310)], seg, axis='-y', name='rear').tag(closed=False))
    P.append(lathe([(D, bk), (0.0178, 0.0308), (0.0194, 0.0314), (0.0194, 0.0486), (0.0178, 0.0492)], 60, axis='-y', ang=18, ripple=lambda i, r, h: r + (0.0010 if i % 2 and r > 0.018 else 0), name='focus').tag(closed=False))
    P.append(lathe([(M, bk), (0.0178, 0.0488), (0.0178, 0.0500), (L_, A['tx_tele']), (0.0192, 0.0506), (0.0200, 0.0740), (M, go), (0.0204, 0.0744), (0.0204, 0.0756), (L_, cr), (0.0200, 0.0760), (0.0204, 0.0790), (M, bk), (0.0196, 0.0794), (0.0196, 0.0800)], seg, axis='-y', name='mid').tag(closed=False))
    P.append(lathe([(D, bk), (0.0196, 0.0798), (0.0212, 0.0804), (0.0212, 0.0912), (0.0198, 0.0918)], 60, axis='-y', ang=18, ripple=lambda i, r, h: r + (0.0010 if i % 2 and r > 0.020 else 0), name='zoom').tag(closed=False))
    P.append(lathe([(L_, cr), (0.0206, 0.0914), (0.0214, 0.0922), (0.0214, 0.0956), (M, rd), (0.0220, 0.0960), (0.0220, 0.0976), (D, bk), (0.0218, 0.0980), (0.0230, 0.1000), (0.0242, 0.1170), (0.0242, 0.1184), (0.0236, 0.1190), (0.0228, 0.1190),
                    (D, A.sw('#191B25')), (0.0224, 0.1180), (0.0204, 0.1010), (M, go), (0.0202, 0.1002), (0.0184, 0.1000), (D, A.sw('#12131B')), (0.0180, 0.0986)], seg, axis='-y', name='front').tag(closed=False))
    f = A['face_tele']
    g = lathe([(G, f), (0.0182, 0.0986), (0.0140, 0.1010), (0.0092, 0.1024), (0.0046, 0.1031), (0, 0.1033)], 36, axis='-y', ang=80, name='glass').tag(closed=False)
    P.append(radial_uv(g.facing((0, -1, 0)), f, 0.0182))
    # 脚架环 + 脚板
    P.append(lathe([(M, bk), (0.0198, 0.0590), (0.0214, 0.0594), (0.0214, 0.0676), (0.0198, 0.0680)], seg, axis='-y', ang=40, name='collar').tag(closed=False))
    P.append(cbox(0.0100, 0.0080, 0.0130, 0.0010, M, bk, name='leg').move(0, -0.0635, -0.0262))
    P.append(cbox(0.0150, 0.0330, 0.0044, 0.0012, M, A.vgrad('#2A2D38', '#5B6376'), name='foot').move(0, -0.0600, -0.0336))
    for y in (-0.0500, -0.0700):
        P.append(lathe([(M, go), (0.0022, 0), (0.0022, 0.0006), (0, 0.0008)], 10, name='bolt').rot('x', 180).move(0, y, -0.0357))
    P.append(lathe([(M, go), (0.0020, 0), (0.0020, 0.0030), (0.0048, 0.0034), (0.0050, 0.0066), (0.0040, 0.0074), (0, 0.0074)], 16, axis='x', ang=28, ripple=lambda i, r, h: r * (0.9 if i % 2 and r > 0.004 else 1), name='collarknob').move(0.0208, -0.0635, 0))
    # 开关面板（贴在左侧筒身）
    P.append(cbox(0.0026, 0.0200, 0.0112, 0.0007, D, bk, rects={'left': A['tele_panel']}, name='panel').move(-0.0198, -0.0400 + 0.0175, 0.0).rot('y', 0))
    return P


def lens_night(A):
    gu, bk, gr, go = A.ramp('gun', GUN), A.ramp('black', BLACK), A.ramp('green', GREEN), A.ramp('gold', GOLD)
    glow, core = A.sw('#6BFFB0'), A.sw('#E6FFF1')
    P = mount_plate(A, 0.0196, 0.0092, A.vgrad('#363D52', '#6E7B9A'), gu, gr, metal=True)
    # 机身：八边倒角箱，往外侧伸出去挂红外灯
    body = plate([(-0.0186, -0.0130), (-0.0130, -0.0186), (0.0320, -0.0186), (0.0376, -0.0130), (0.0376, 0.0100), (0.0290, 0.0186), (-0.0130, 0.0186), (-0.0186, 0.0130)], -0.0300, -0.0030, 0.0018, M, A['night_side'], gu, steps=1, name='body')
    P.append(body)
    # 机身正面补一块带字的板
    P.append(cbox(0.0020, 0.0220, 0.0170, 0.0008, M, gu, rects={'left': A['night_side']}, name='sideplate').move(-0.0190, -0.0165, 0))
    P.append(cbox(0.0300, 0.0200, 0.0020, 0.0007, M, gu, rects={'top': A['night_top']}, name='topplate').move(0.0060, -0.0160, 0.0190))
    # 主镜筒
    P.append(lathe([(M, gu), (0.0166, 0.0290), (0.0166, 0.0318), (M, go), (0.0171, 0.0321), (0.0171, 0.0331), (M, A['tx_night']), (0.0162, 0.0334), (0.0162, 0.0400), (M, gu), (0.0168, 0.0404), (0.0168, 0.0420)], 40, axis='-y', name='tube').tag(closed=False))
    P.append(lathe([(D, bk), (0.0166, 0.0418), (0.0180, 0.0424), (0.0180, 0.0510), (0.0166, 0.0516)], 48, axis='-y', ang=18, ripple=lambda i, r, h: r + (0.0009 if i % 2 and r > 0.017 else 0), name='focus').tag(closed=False))
    P.append(lathe([(M, gu), (0.0168, 0.0512), (0.0178, 0.0520), (0.0190, 0.0560), (0.0190, 0.0580), (0.0184, 0.0586), (GL, glow), (0.0180, 0.0588), (0.0162, 0.0588), (D, A.sw('#10151A')), (0.0158, 0.0580), (0.0140, 0.0540)], 40, axis='-y', name='bell').tag(closed=False))
    f = A['face_night']
    g = lathe([(S, f), (0.0143, 0.0538), (0.0108, 0.0560), (0.0070, 0.0573), (0.0034, 0.0580), (0, 0.0582)], 32, axis='-y', ang=80, name='glass').tag(closed=False)
    P.append(radial_uv(g.facing((0, -1, 0)), f, 0.0143))
    # 红外补光筒
    ix, iz = 0.0276, -0.0040
    q = lathe([(M, gu), (0.0092, 0.0290), (0.0092, 0.0330), (M, go), (0.0096, 0.0332), (0.0096, 0.0340), (M, gu), (0.0090, 0.0343), (0.0090, 0.0410), (0.0098, 0.0420), (0.0098, 0.0440), (0.0092, 0.0446), (0.0080, 0.0446), (D, A.sw('#10131A')), (0.0076, 0.0430)], 24, axis='-y', name='ir').tag(closed=False)
    P.append(q.move(ix, 0, iz))
    g = lathe([(G, A['face_ir']), (0.0078, 0.0430), (0.0050, 0.0440), (0, 0.0444)], 20, axis='-y', ang=80, name='irglass').tag(closed=False)
    P.append(radial_uv(g.facing((0, -1, 0)), A['face_ir'], 0.0078).move(ix, 0, iz))
    # 散热片
    for i in range(5):
        P.append(cbox(0.0014, 0.0190, 0.0062, 0.0004, M, gu, name='fin').move(0.0212 + i * 0.0030, -0.0165, 0.0186 - max(0, i - 2) * 0.0026))
    # 电量灯条
    P.append(cbox(0.0160, 0.0012, 0.0050, 0.0004, D, bk, name='bat').move(0.0276, -0.0302, 0.0098))
    for i in range(4):
        P.append(cbox(0.0028, 0.0010, 0.0030, 0.0003, GL, glow if i < 3 else A.sw('#2A8F63'), name='batled').move(0.0222 + i * 0.0036, -0.0308, 0.0098).tag(closed=False))
    # 连线
    pts = smooth_poly([(0.0352, -0.0240, -0.0176), (0.0370, -0.0330, -0.0210), (0.0330, -0.0385, -0.0170), (0.0300, -0.0380, -0.0118)], 4, False)
    P.append(tube(pts, 0.0014, 6, D, A.sw('#2A2E3A'), name='cable'))
    # 侧面调节钮
    P.append(lathe([(M, gr), (0.0060, 0), (0.0060, 0.0040), (0.0050, 0.0050), (0, 0.0050)], 20, axis='x', ang=28, ripple=lambda i, r, h: r * (0.9 if i % 2 and r > 0.0055 else 1), name='dial').move(0.0372, -0.0165, -0.0030))
    # 灯圈在机身侧面走一圈光缝
    P.append(cbox(0.0400, 0.0010, 0.0010, 0.0002, GL, glow, name='seam').move(0.0090, -0.0301, -0.0150).tag(closed=False))
    return P


def viewfinder(A):
    """觉醒后的取景框：原点仍是夹持接口，框浮在前方 11 厘米，光轴穿过正中。"""
    P = []
    g1, g2, wh = A.sw('#5BFFA8'), A.sw('#2FD98C'), A.sw('#EFFFF7')
    dk, de = A.vgrad('#0B3D2E', '#1B7A58'), A.sw('#8CF3BE')

    def bracket(hx, hz, ax, az, w, y0, y1, bev, rect, name, mat=GL, **kw):
        out = []
        for sx in (-1, 1):
            for sz in (-1, 1):
                pl = [(0, 0), (ax, 0), (ax - w * 0.6, -w), (w, -w), (w, -az + w * 0.6), (0, -az)]
                pl = np.array([(sx * (x - hx), sz * (z + hz)) for x, z in pl])
                out.append(plate(pl, y0, y1, bev, mat, rect, name=name, **kw))
        return out
    Y = -0.110
    # 四角：深绿机身托着一道发光折角，外面再浮一层细的
    P += bracket(0.1118, 0.0768, 0.0610, 0.0530, 0.0172, Y - 0.0022, Y + 0.0050, 0.0014, dk, 'cornerbase', D)
    P += bracket(0.1090, 0.0740, 0.0520, 0.0445, 0.0088, Y - 0.0046, Y - 0.0016, 0.0010, A.vgrad('#23C983', '#6BFFB8'), 'corner')
    P += bracket(0.1068, 0.0718, 0.0440, 0.0370, 0.0030, Y - 0.0058, Y - 0.0040, 0.0004, wh, 'cornercore', steps=1)
    P += bracket(0.1235, 0.0885, 0.0300, 0.0260, 0.0036, Y + 0.004, Y + 0.0062, 0.0006, g2, 'corner2', steps=1)
    P += bracket(0.1088, 0.0738, 0.0480, 0.0405, 0.0040, Y + 0.0040, Y + 0.0062, 0.0006, g1, 'cornerback', steps=1)      # 背面也有灯：玩家多半从手机后面看
    # 半透明画面，四边各一根光条
    P.append(plate(rrect(0.196, 0.1275, 0.006, 3), Y - 0.0006, Y + 0.0006, 0, HO, A['hud'], A['hud'].sub(0, 0, 1, 0.1), A['hud'].flipx(), name='pane'))
    for s_ in (-1, 1):
        P.append(cbox(0.0880, 0.0022, 0.0022, 0.0005, GL, g1, name='rail').move(0, Y, s_ * 0.0640))
        P.append(cbox(0.0022, 0.0022, 0.0350, 0.0005, GL, g1, name='rail').move(s_ * 0.0984, Y, 0))
        P.append(cbox(0.0200, 0.0040, 0.0040, 0.0009, D, dk, name='railclip').move(0, Y, s_ * 0.0648))
        P.append(cbox(0.0040, 0.0040, 0.0120, 0.0009, D, dk, name='railclip').move(s_ * 0.0992, Y, 0))
    # 光圈：浮在画面前面，九片叶子围出准星
    ya = Y - 0.0170
    n, k = 9, 0.92
    for i in range(n):
        pl = [(0.0160 * k, -0.0050 * k), (0.0345 * k, -0.0125 * k), (0.0372 * k, 0.0010 * k), (0.0345 * k, 0.0125 * k), (0.0205 * k, 0.0105 * k)]
        P.append(plate(pl, -0.0006, 0.0006, 0, HO, A.vgrad('#1FB877', '#E6FFF2'), name='blade').rot('x', 7).move(0, ya, 0).rot('y', 360 * i / n).tag(obj='aperture'))
    P.append(lathe([(D, dk), (0.0346, 0.0012), (0.0384, 0.0016), (0.0390, 0.0004), (0.0390, -0.0010), (0.0378, -0.0020), (0.0346, -0.0014), (0.0346, 0.0012)], 40, axis='-y', ang=40, name='ring').tag(closed=False).move(0, ya, 0).tag(obj='aperture'))
    P.append(tube([(0.0366 * math.cos(TAU * i / 40), ya - 0.0017, 0.0366 * math.sin(TAU * i / 40)) for i in range(40)], 0.0009, 4, GL, g1, closed=True, up=(0, 1, 0), name='ringglow').tag(obj='aperture'))
    for i in range(12):
        ln = 0.0072 if i % 3 == 0 else 0.0032
        P.append(cbox(ln, 0.0013, 0.0015, 0.0003, GL, wh if i % 3 == 0 else g2, name='mark').move(0.0386 + ln / 2, ya, 0).rot('y', 30 * i).tag(obj='aperture'))
    for i in range(4):
        P.append(cbox(0.0080, 0.0014, 0.0018, 0.0003, GL, wh, name='tick').move(0.0120, ya - 0.0010, 0).rot('y', 90 * i))
    P.append(tube([(0.0120 * math.cos(TAU * i / 28), ya - 0.0010, 0.0120 * math.sin(TAU * i / 28)) for i in range(28)], 0.0008, 4, GL, wh, closed=True, up=(0, 1, 0), name='reticle'))
    # 接口处的光环和棱镜
    P.append(lathe([(GL, g1), (0.0172, 0.0030), (0.0184, 0.0036), (0.0184, 0.0052), (0.0172, 0.0058), (0.0160, 0.0052), (0.0160, 0.0036), (0.0172, 0.0030)], 32, axis='-y', name='mount'))
    P.append(tube([(0.0235 * math.cos(TAU * i / 32), -0.030, 0.0235 * math.sin(TAU * i / 32)) for i in range(32)], 0.0007, 4, GL, g2, closed=True, up=(0, 1, 0), name='ring2'))
    P.append(gem(0.0080, 0.0130, 0.0130, 6, HO, A.vgrad('#3FE49A', '#FFFFFF'), name='prism').rot('x', 90).move(0, -0.034, 0))
    # 投影光束
    for sx in (-1, 1):
        for sz in (-1, 1):
            a, b = np.array([sx * 0.0124, -0.006, sz * 0.0118]), np.array([sx * 0.0995, Y + 0.004, sz * 0.0645])
            P.append(tube([a, a + (b - a) * 0.5, b], [0.0013, 0.0010, 0.0006], 4, HO, A.vgrad('#C8FFE4', '#2FD98C'), name='beam'))
    # 散落的像素，夹几片樱花瓣
    rs = np.random.RandomState(3)
    for i in range(14):
        a = rs.uniform(0, TAU)
        e = 1.14 + rs.uniform(0, 0.20)
        x, z = 0.110 * e * np.clip(1.35 * math.cos(a), -1, 1), 0.076 * e * np.clip(1.35 * math.sin(a), -1, 1)
        q = 0.0022 + 0.0030 * rs.rand() ** 2
        P.append(cbox(q, q, q, q * 0.12, GL, (wh, g1, g2)[i % 3], name='pixel').move(x, Y + 0.030 * rs.rand(), z))
    pk = A.vgrad('#FF9CC2', '#FFE3EE')
    for x, y, z, r1, r2, q in ((-0.1290, -0.012, 0.0480, 25, 40, 1.0), (-0.1230, -0.020, -0.0200, -30, 160, 0.8), (0.1310, -0.016, 0.0300, 35, -60, 0.9), (0.1240, -0.006, -0.0420, -20, 215, 1.1), (-0.0500, -0.014, 0.0930, 15, 100, 0.8), (0.0420, -0.018, -0.0960, -25, 290, 0.95)):
        pl = [(0, -0.0052), (0.0034, -0.0010), (0.0033, 0.0030), (0.0012, 0.0052), (0, 0.0038), (-0.0012, 0.0052), (-0.0033, 0.0030), (-0.0034, -0.0010)]
        P.append(plate(np.array(pl) * q, -0.0003, 0.0003, 0, GL, pk, name='petal').rot('x', r1).rot('y', r2).move(x, Y + y, z))
    for p in P:
        p.free = True
        p.ao = 0.0
    return P


ITEMS = dict(phone_player=phone_player, lens_stock=lens_stock, lens_wide=lens_wide, lens_macro=lens_macro, lens_tele=lens_tele, lens_night=lens_night, viewfinder=viewfinder)
