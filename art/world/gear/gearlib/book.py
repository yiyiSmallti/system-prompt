"""Claude：五本书。合着拿，封面朝 -Y、书脊在 -X、书高朝 +Z。

原点在握把处：书高正中、书厚正中、离书脊约六分之一书宽（手从书脊这侧扣住）。
建模时先按「书脊边 x=0、下沿 z=0、书厚正中 y=0」摆，最后整体平移。
"""
from .mesh import *
from .paint import *

TEX = 'book.png'
SIZE = (2048, 1024)
LE, PG, MT, CL, GL = 'M_Book_Cover', 'M_Book_Page', 'M_Book_Metal', 'M_Book_Ribbon', 'M_Book_Glow'
MATS = {
    LE: dict(kind='opaque', color='#FFFFFF', shade='#A78FBE', tex=TEX, night=0),
    PG: dict(kind='opaque', color='#FFFFFF', shade='#BBA6D0', tex=TEX, night=0),
    MT: dict(kind='opaque', color='#FFFFFF', shade='#CC979C', tex=TEX, night=0),
    CL: dict(kind='opaque', color='#FFFFFF', shade='#A88FC2', tex=TEX, night=0),
    GL: dict(kind='lamp', color='#FFFFFF', shade='#FFB27A', tex=TEX, night=2.0),
}
LOOK = {LE: dict(gloss=0.10, rim=0.25), PG: dict(gloss=0, rim=0.1), MT: dict(gloss=0.85, sharp=0.955), CL: dict(gloss=0.0, rim=0.2), GL: dict(line=0.0)}

LAYOUT = {
    'pocket_f': (346, 488), 'pocket_b': (190, 268), 'pocket_s': (46, 488), 'obi_f': (346, 146), 'obi_b': (190, 80), 'obi_s': (46, 146),
    'hard_f': (350, 500), 'hard_b': (190, 272), 'hard_s': (84, 500),
    'dict_f': (330, 482), 'dict_b': (180, 264), 'dict_s': (176, 482),
    'ency_f': (420, 554), 'ency_b': (230, 304), 'ency_s': (150, 554), 'medal': (240, 240),
    'chry_f': (420, 584), 'chry_b': (230, 320), 'chry_s': (124, 584), 'petal': (70, 130),
    'page': (200, 96), 'gilt': (200, 96), 'corner': (110, 110), 'tab': (240, 40), 'band': (60, 40), 'disc': (90, 90),
}

FOIL = ['#D3913F', '#F2C660', '#FFF6CF', '#EDB850', '#DDA045', '#FFEBA6', '#F4C862', '#D3913F']


FOIL_HI = ['#F4C25C', '#FFDF88', '#FFF8DC', '#FFE496', '#F8CC6C', '#FFF1BE', '#FFDD84', '#F4C25C']   # 橙红底上用，暗部也要亮过封面


def foil(c, fn, cols=FOIL, sh='#1E0C12', reps=2.2, dep=1.0, ang=0.6):
    """烫金：按遮罩铺斜向明暗带，右下压一线暗边。"""
    m = c.layer(fn)
    if dep > 0:
        k = c.ss
        off = Image.new('L', m.size, 0)
        off.paste(m, (int(1.1 * k * dep), int(1.4 * k * dep)))
        c.im.paste(rgb(sh), (0, 0), off.point(lambda v: int(v * 0.55)))
    w, h = c.im.size
    ys, xs = np.mgrid[0:h, 0:w]
    t = ((xs * ang + ys) / (w * ang + h) * reps) % 1.0
    p = np.linspace(0, 1, len(cols) + 1)
    cs = np.array([rgb(q) for q in cols + [cols[0]]], np.float32)
    g = np.stack([np.interp(t, p, cs[:, i]) for i in range(3)], 2)
    c.im.paste(Image.fromarray(g.astype(np.uint8)), (0, 0), m)
    c.d = ImageDraw.Draw(c.im)
    return c


def frame_(m, x0, y0, x1, y1, w, r=0):
    m.rect(x0, y0, x1, y1, r)
    m.rect(x0 + w, y0 + w, x1 - w, y1 - w, max(0, r - w), 0)


def leather(w, h, base, dk, lt, seed, edge=True):
    c = Cv(w, h, base)
    c.noise(dk, 0.45, 70, seed)
    c.noise(lt, 0.35, 46, seed + 1)
    a = value_noise(c.im.width, c.im.height, 7, seed + 2)
    c.blend(dk, np.clip(a - 0.62, 0, 1) * 1.1)
    c.blend(lt, np.clip(0.30 - a, 0, 1) * 0.9)
    c.grad(lt, 0.42, 0.0, 'v')
    c.grad(dk, 0.0, 0.45, 'v')
    if edge:
        c.wash(dk, lambda m: frame_(m, -6, -6, w + 6, h + 6, 16), 9, 0.65)
        c.wash(lt, lambda m: frame_(m, 1, 1, w - 1, h - 1, 3), 1.2, 0.45)
    return c


def vtext(put, x, y, t, size, step=None):
    """竖排：一字一格往下。"""
    for i, ch in enumerate(t):
        put(x, y + i * (step or size * 1.08), ch)


def mum(m, cx, cy, r, n=16, w=1.6, inner=0.26, lay_=2):
    """菊纹线稿：两层细长花瓣。"""
    for l in range(lay_):
        R_ = r * (1 - 0.30 * l)
        for i in range(n):
            a = TAU * (i + 0.5 * l) / n
            hw = math.pi / n * 0.86
            pts = []
            for t in np.linspace(0, 1, 9):
                rr = r * inner + (R_ - r * inner) * min(1, t * 1.12)
                e = hw * (1 if t < 0.88 else math.sqrt(max(0, 1 - ((t - 0.88) / 0.12) ** 2)))
                pts.append((rr, -e))
            pts += [(q, -e) for q, e in pts[::-1]]
            m.line([(cx + q * math.cos(a + e), cy + q * math.sin(a + e)) for q, e in pts], w)
    m.circle(cx, cy, r * inner)
    m.circle(cx, cy, r * inner - w * 1.4, 0)


def fan(m, x, y, s, fx, fy, w=2.0, n=5):
    """角花：四分之一朵菊，从角上往里散开，外面一道弧和一串小珠。"""
    P = lambda q, a: (x + fx * q * math.cos(a), y + fy * q * math.sin(a))
    for i in range(n):
        a = math.pi / 2 * (i + 0.5) / n
        hw = math.pi / 4 / n * 0.80
        pts = [(s * 0.26, -hw), (s * 0.60, -hw), (s * 0.70, -hw * 0.72), (s * 0.75, 0), (s * 0.70, hw * 0.72), (s * 0.60, hw), (s * 0.26, hw)]
        m.poly([P(q, a + e) for q, e in pts])
        m.line([P(s * 0.34, a), P(s * 0.58, a)], w * 0.6, 0)
    arc = [math.pi / 2 * i / 16 for i in range(17)]
    m.line([P(s * 0.86, a) for a in arc], w)
    m.line([P(s * 0.17, a) for a in arc], w * 1.2)
    for i in range(7):
        q = P(s * 0.98, math.pi / 2 * (i + 0.5) / 7)
        m.circle(q[0], q[1], w * (0.9 if i % 2 else 0.6))


def paint_atlas(A):
    r = np.random.RandomState(5)
    # ---------------- 文库本：《上下文与海》护封 + 腰封
    w, h = 346, 488
    c = Cv(w, h, '#F6B27A')
    c.grad('#FFF1D8', 1.0, 0.0, 'v', (0, 0, w, 300))
    c.wash('#F07F4F', lambda m: m.rect(0, 236, w, 330), 34, 0.85)
    c.circle(232, 214, 74, '#FFF9EA')
    c.wash('#FFE2B0', lambda m: (m.circle(232, 214, 96), m.circle(232, 214, 74, 0)), 7, 0.75)
    for x0, y0, x1, ww in ((-20, 96, 150, 15), (30, 118, 210, 11), (250, 70, 380, 12), (190, 292, 380, 8)):
        c.wash('#FFFFFF', lambda m: m.line([(x0, y0), (x1, y0)], ww), 2.4, 0.75)
    c.rect(0, 316, w, h, '#2E6A93')
    c.grad('#173C66', 0.0, 0.9, 'v', (0, 316, w, h))
    for i in range(40):
        y = 320 + 168 * (i / 40) ** 1.2
        x = 232 + r.uniform(-1, 1) * (30 + (y - 316) * 0.75)
        ln = r.uniform(6, 34)
        c.line([(x - ln, y), (x + ln, y)], ('#FFE9C8', '#7FC0DC', '#F9A26F')[i % 3], r.uniform(1.4, 3.6))
    from .ladle import whale
    c.wash('#1D4A76', lambda m: m.poly(whale(112, 312, 62)), 0.8)                   # 海平线上半露的鲸背
    c.rect(0, 326, w, 344, '#2E6A93')
    c.wash('#BFE4F2', lambda m: m.line([(30, 327), (196, 327)], 3), 0.8, 0.9)
    c.poly([(222, 344), (292, 344), (276, 362), (238, 362)], '#4A2A20')
    c.poly([(256, 272), (256, 338), (222, 338)], '#FFFDF4')
    c.poly([(261, 282), (261, 338), (288, 338)], '#F6E3C8')
    c.line([(258, 266), (258, 345)], '#4A2A20', 3)
    for i, ch in enumerate('上下文与海'):
        c.text(46, 46 + i * 49, ch, 47, '#5A2A1E', 'serifb', stroke=2.2, sfill='#FFF6E4')
    c.text(86, 42, '白川渡  著', 16, '#8A4B34', 'bold', 'lm')
    c.rect(w - 74, 20, w - 18, 42, '#C4622D', 4)
    c.text(w - 46, 31, '镜原文库', 12, '#FFF6E4', 'bold')
    A.put('pocket_f', c)
    c = Cv(190, 268, '#FBEBD2')
    c.rect(0, 210, 190, 268, '#2E6A93')
    for i in range(6):
        c.rect(20, 34 + i * 17, 170 - (50 if i == 5 else 0), 39 + i * 17, '#C9A98C', 2)
    c.rect(112, 160, 172, 194, '#FFFFFF')
    for i in range(16):
        c.rect(116 + i * 3.3, 164, 116 + i * 3.3 + (2.2 if i % 3 else 1.2), 190, '#3A2A2A')
    A.put('pocket_b', c)
    c = Cv(46, 488, '#F9D9AE')
    c.rect(0, 316, 46, 488, '#2E6A93')
    for i, ch in enumerate('上下文与海'):
        c.text(23, 46 + i * 33, ch, 29, '#5A2A1E', 'serifb')
    c.text(23, 236, '白', 17, '#8A4B34', 'bold')
    c.text(23, 256, '川', 17, '#8A4B34', 'bold')
    c.text(23, 276, '渡', 17, '#8A4B34', 'bold')
    A.put('pocket_s', c)
    c = Cv(346, 146, '#D2502A')
    c.grad('#F07A48', 0.75, 0.0, 'v')
    c.rect(0, 5, 346, 8, '#FFE9C8')
    c.rect(0, 138, 346, 141, '#FFE9C8')
    c.text(20, 47, '全校必读', 50, '#FFF9EA', 'serifb', 'lm')
    c.text(22, 94, '「读到最后，才明白开头。」', 20, '#FFE9C8', 'bold', 'lm')
    c.text(22, 121, '潜川学园图书馆 借阅榜 第 1 名', 15, '#FFD9B0', 'bold', 'lm')
    c.circle(290, 52, 36, '#FFE27A')
    c.poly([(290 + (39 if i % 2 else 33) * math.cos(TAU * i / 28), 52 + (39 if i % 2 else 33) * math.sin(TAU * i / 28)) for i in range(28)], '#FFE27A')
    c.text(290, 42, '重印', 21, '#B03A1E', 'bold')
    c.text(290, 64, '33 次', 19, '#B03A1E', 'bold')
    A.put('obi_f', c)
    c = Cv(190, 80, '#D2502A')
    c.rect(0, 3, 190, 5, '#FFE9C8')
    c.rect(0, 75, 190, 77, '#FFE9C8')
    c.text(95, 40, '镜原文库', 22, '#FFF1D8', 'serifb')
    A.put('obi_b', c)
    c = Cv(46, 146, '#C04624')
    c.rect(0, 5, 46, 8, '#FFE9C8')
    c.rect(0, 138, 46, 141, '#FFE9C8')
    vtext(lambda x, y, t: c.text(x, y, t, 23, '#FFF1D8', 'serifb'), 23, 36, '必读之书', 23, 25)
    A.put('obi_s', c)

    # ---------------- 精装书：朱红布面 + 烫金
    def cloth(w, h, seed):
        c = Cv(w, h, '#C5512D')
        c.noise('#9C3527', 0.5, 80, seed)
        c.noise('#E8784A', 0.4, 60, seed + 1)
        for x in range(0, w, 4):
            c.line([(x, 0), (x, h)], '#B5472A', 1)
        for y in range(0, h, 4):
            c.line([(0, y), (w, y)], '#D6623A', 1)
        c.grad('#F08A58', 0.45, 0.0, 'v')
        c.grad('#7A2430', 0.0, 0.45, 'v')
        c.wash('#7A2430', lambda m: frame_(m, -6, -6, w + 6, h + 6, 14), 8, 0.55)
        return c
    w, h = 350, 500
    c = cloth(w, h, 21)

    def deco(m):
        frame_(m, 44, 30, w - 22, h - 30, 4)
        frame_(m, 52, 38, w - 30, h - 38, 1.6)
        for fx, x in ((1, 58), (-1, w - 36)):
            for fy, y in ((1, 44), (-1, h - 44)):
                fan(m, x, y, 50, fx, fy, 1.8)
        for i, ch in enumerate('温柔的'):
            m.text(152, 142 + i * 60, ch, 56, 'serifb')
        for i, ch in enumerate('反驳'):
            m.text(236, 196 + i * 70, ch, 66, 'serifb')
        m.line([(150, 372), (250, 372)], 2)
        m.text(200, 394, '论如何把「不」说得好听', 15, 'bold')
        # 两只对话泡碰在一起
        m.rect(166, 416, 206, 440, 9)
        m.poly([(176, 438), (190, 438), (176, 450)])
        m.rect(212, 410, 238, 428, 7)
        m.poly([(230, 426), (222, 426), (232, 436)])
    foil(c, deco, FOIL_HI, '#5A1410')
    c.wash('#7A2430', lambda m: m.rect(26, 0, 38, h), 4, 0.8)
    A.put('hard_f', c)
    c = cloth(190, 272, 22)
    foil(c, lambda m: (frame_(m, 12, 16, 166, 256, 2.5), mum(m, 89, 136, 34, 12, 1.4)))
    A.put('hard_b', c)
    c = cloth(84, 500, 23)
    c.rect(4, 74, 80, 318, '#3A2030', 3)

    def sp(m):
        for y in (26, 34, 66, 324, 372, 380, 462, 470):
            m.rect(0, y, 84, y + 3)
        frame_(m, 9, 80, 75, 312, 2)
        for i, ch in enumerate('温柔的反驳'):
            m.text(42, 110 + i * 42, ch, 37, 'serifb')
        m.text(42, 420, '反', 40, 'serifb')
    foil(c, sp, FOIL_HI, '#5A1410')
    A.put('hard_s', c)

    # ---------------- 辞典：墨绿软皮
    w, h = 330, 482
    c = leather(w, h, '#1F6158', '#123B40', '#4FA08C', 31)

    def dd(m):
        frame_(m, 40, 22, w - 20, h - 22, 3, 14)
        m.text(182, 106, '潜川', 74, 'serifb')
        m.text(182, 194, '辞典', 88, 'serifb')
        m.line([(96, 250), (268, 250)], 2.4)
        m.text(182, 272, '第 七 版', 24, 'serifb')
        m.text(182, 306, 'QIANCHUAN DICTIONARY', 15, 'bold')
        m.circle(182, 384, 46)
        m.circle(182, 384, 42, 0)
        m.text(182, 380, '字', 54, 'serifb')
    foil(c, dd, sh='#06201E')
    c.wash('#0D2C30', lambda m: m.rect(22, 0, 32, h), 4, 0.8)
    A.put('dict_f', c)
    c = leather(180, 264, '#1F6158', '#123B40', '#4FA08C', 32)
    foil(c, lambda m: frame_(m, 12, 14, 158, 250, 2, 9), sh='#06201E')
    A.put('dict_b', c)
    c = leather(176, 482, '#1F6158', '#123B40', '#4FA08C', 33, False)

    def ds(m):
        for y in (22, 30, 118, 126, 330, 338, 446, 454):
            m.rect(0, y, 176, y + 4)
        m.text(88, 74, '潜川学园编', 24, 'bold')
        m.text(88, 190, '潜川', 66, 'serifb')
        m.text(88, 268, '辞典', 72, 'serifb')
        m.text(88, 392, '收词 128K', 25, 'bold')
    foil(c, ds, sh='#06201E')
    A.put('dict_s', c)

    # ---------------- 百科全书：酒红皮面
    w, h = 420, 554
    c = leather(w, h, '#8A2C36', '#4F1630', '#CC5B50', 41)

    def ef(m):
        frame_(m, 46, 24, w - 24, h - 24, 5)
        frame_(m, 58, 36, w - 36, h - 36, 2)
        frame_(m, 78, 56, w - 56, h - 56, 1.6)
        for fx, x in ((1, 84), (-1, w - 62)):
            for fy, y in ((1, 62), (-1, h - 62)):
                fan(m, x, y, 58, fx, fy, 2.0)
        m.text(221, 146, '百科全书', 60, 'serifb')
        m.text(221, 190, 'ENCYCLOPAEDIA', 20, 'bold')
        m.text(221, 442, '卷 七', 38, 'serifb')
        m.text(221, 474, '收录到昨天为止的一切', 15, 'bold')
    foil(c, ef)
    c.wash('#3A1024', lambda m: m.rect(28, 0, 40, h), 5, 0.8)
    A.put('ency_f', c)
    c = leather(230, 304, '#8A2C36', '#4F1630', '#CC5B50', 42)
    foil(c, lambda m: (frame_(m, 14, 14, 204, 290, 3), frame_(m, 21, 21, 197, 283, 1.4), mum(m, 109, 152, 46, 16, 1.5)))
    A.put('ency_b', c)
    c = leather(150, 554, '#8A2C36', '#4F1630', '#CC5B50', 43, False)
    c.rect(8, 124, 142, 222, '#2C2A4A')

    def es(m):
        frame_(m, 12, 128, 138, 218, 2)
        m.text(75, 154, '百科', 38, 'serifb')
        m.text(75, 192, '全书', 38, 'serifb')
        m.text(75, 300, 'VII', 50, 'serifb')
        mum(m, 75, 426, 38, 14, 1.6)
        mum(m, 75, 56, 30, 12, 1.4)
        m.text(75, 524, '图书馆藏', 22, 'bold')
    foil(c, es)
    A.put('ency_s', c)
    n = 240
    c = Cv(n, n, '#2C3A78')
    c.wash('#6C8BE0', lambda m: m.circle(90, 80, 80), 40, 0.6)

    def md(m):
        m.circle(120, 120, 118)
        m.circle(120, 120, 106, 0)
        for i in range(48):
            a = TAU * i / 48
            q = 96 if i % 4 else 90
            m.line([(120 + q * math.cos(a), 120 + q * math.sin(a)), (120 + 102 * math.cos(a), 120 + 102 * math.sin(a))], 2)
        for i in range(8):                                 # 罗盘星
            a = TAU * i / 8
            q = 86 if i % 2 == 0 else 56
            for sg in (-1, 1):
                m.poly([(120, 120), (120 + q * math.cos(a), 120 + q * math.sin(a)), (120 + 21 * math.cos(a + sg * TAU / 16), 120 + 21 * math.sin(a + sg * TAU / 16))], 255 if sg > 0 else 120)
    foil(c, md, reps=3)
    for q in (66, 78):
        c.circle(120, 120, q, None, '#E2A640', 1.4)
    A.put('medal', c)

    # ---------------- 菊纹皮面书：深棕皮，压暗菊纹，金线
    def brown(w, h, seed, mums):
        c = leather(w, h, '#5A2F22', '#2C1420', '#96563A', seed)
        for x, y, r_ in mums:
            c.wash('#38190F', lambda m: mum(m, x + 1.2, y + 1.6, r_, 16, 2.4), 0.8, 0.75)
            c.wash('#A2643F', lambda m: mum(m, x, y, r_, 16, 1.5), 0.5, 0.60)
        return c
    w, h = 420, 584
    c = brown(w, h, 51, [(118, 120, 62), (330, 96, 48), (352, 470, 66), (120, 492, 54), (90, 300, 44), (380, 290, 40)])

    def cf(m):
        frame_(m, 44, 20, w - 20, h - 20, 6)
        frame_(m, 57, 33, w - 33, h - 33, 2)
        frame_(m, 74, 50, w - 50, h - 50, 1.6)
        for fx, x in ((1, 80), (-1, w - 56)):
            for fy, y in ((1, 56), (-1, h - 56)):
                fan(m, x, y, 82, fx, fy, 2.6)
        cx = (44 + w - 20) / 2
        for q, ww in ((137, 2.0), (145, 4.0)):
            m.circle(cx, h / 2, q)
            m.circle(cx, h / 2, q - ww, 0)
        for i in range(32):
            a = TAU * i / 32
            m.circle(cx + 154 * math.cos(a), h / 2 + 154 * math.sin(a), 2.4 if i % 2 else 3.8)
    foil(c, cf, reps=2.6)
    c.wash('#1E0C14', lambda m: m.rect(26, 0, 38, h), 5, 0.85)
    A.put('chry_f', c)
    c = brown(230, 320, 52, [(60, 70, 34), (170, 240, 38)])
    foil(c, lambda m: (frame_(m, 12, 12, 206, 308, 3.4), frame_(m, 20, 20, 198, 300, 1.3), mum(m, 109, 160, 52, 16, 1.8)))
    A.put('chry_b', c)
    c = brown(124, 584, 53, [])

    def cs(m):
        mum(m, 62, 178, 38, 16, 1.8)
        mum(m, 62, 406, 38, 16, 1.8)
        for y0, y1 in ((52, 96), (260, 324), (488, 532)):
            frame_(m, 14, y0, 110, y1, 2)
        m.text(62, 292, '菊', 46, 'serifb')
        m.poly([(62, 60), (92, 74), (62, 88), (32, 74)])
        m.poly([(62, 496), (92, 510), (62, 524), (32, 510)])
    foil(c, cs)
    A.put('chry_s', c)
    c = Cv(70, 130, '#FFCF52')
    c.grad('#FFF3B0', 0.95, 0.0, 'v', power=0.7)
    c.grad('#C8772A', 0.0, 0.95, 'v', power=2.4)
    c.wash('#EDA636', lambda m: m.poly([(35, 0), (70, 0), (70, 130), (35, 130)]), 2, 0.45)
    c.wash('#FFFDEB', lambda m: m.taper([(34, 6), (33, 70), (35, 124)], 6, 1.5), 1, 0.95)
    A.put('petal', c)

    # ---------------- 书页、金口、包角、索引、堵头布
    for name, base, cols, sg in (('page', '#F7E9CF', ('#E3CBA8', '#FFF9EC', '#D3B694', '#FFF3DC'), '#A98468'), ('gilt', '#EDBE58', ('#C98A35', '#FFF1B0', '#A9642A', '#FFE69A'), '#8A4F28')):
        c = Cv(200, 96, base)
        for x in range(0, 200, 2):
            c.line([(x + r.uniform(-.6, .6), 0), (x + r.uniform(-.6, .6), 96)], cols[r.randint(4)], r.uniform(0.6, 1.5))
        for x in range(0, 201, 25):
            c.line([(x, 0), (x, 96)], sg, 1.8)
        c.grad('#FFFFFF', 0.35, 0.0, 'v')
        A.put(name, c)
    c = Cv(110, 110, '#EBB94E')
    c.grad('#FFF1B0', 0.8, 0.0, 'v')
    c.grad('#A9642A', 0.0, 0.7, 'v')
    c.wash('#8A4F28', lambda m: fan(m, 108, 2, 84, -1, 1, 3.0, 4), 0.8, 0.85)
    c.wash('#FFFBE2', lambda m: fan(m, 106.4, 0.4, 84, -1, 1, 1.2, 4), 0.5, 0.75)
    A.put('corner', c)
    c = Cv(240, 40, '#A9322A')
    for i, t in enumerate(('AB', 'CD', 'EG', 'HK', 'LN', 'OR', 'ST', 'WZ')):
        c.rect(i * 30, 0, i * 30 + 30, 40, ('#B23A2C', '#D98A35')[i % 2])
        c.text(i * 30 + 15, 20, t, 17, '#FFF6E4', 'bold')
    A.put('tab', c)
    c = Cv(60, 40, '#FFF1D8')
    for i in range(6):
        c.poly([(i * 10, 0), (i * 10 + 5, 0), (i * 10 + 9, 40), (i * 10 + 4, 40)], '#C4622D')
    A.put('band', c)
    c = Cv(90, 90, '#FF9A3C')
    for i in range(16):
        t = i / 15
        c.circle(45, 45, 45 * (1 - 0.86 * t), mix('#F2661E', '#FFF6D2', t ** 0.9))
    A.put('disc', c)


# ------------------------------------------------------------------ 几何

class Sp:
    """一本书的尺寸：宽、高、厚、飘口、纸板厚、书脊鼓出、书槽深、书槽位置。"""

    def __init__(s, W, H, T, sq=0.003, tb=0.0026, rnd=0.005, jd=0.0014, xj=0.0075, nx=2, nz=1, arc=8, bev=0.0008, xs=0.0022):
        s.W, s.H, s.T, s.sq, s.tb, s.rnd, s.jd, s.xj, s.nx, s.nz, s.arc, s.bev, s.xs = W, H, T, sq, tb, rnd, jd, xj, nx, nz, arc, bev, xs

    def spine(s, t, off=0.0):
        """t: 0 = 封底侧，1 = 封面侧。返回书脊外弧上的点（off 往外）。"""
        hw = s.T / 2 - 0.0002
        y = hw * math.cos(math.pi * t)
        x = s.xs - (s.rnd + 0.0008) * (1 - (y / hw) ** 2)
        n = unit(np.array([-hw * 0.9, 2.2 * (s.rnd + 0.0008) * (y / hw)]))
        n = unit(np.array([-1.0, 0.0]) * (1 - (y / hw) ** 4) + np.array([0, np.sign(y)]) * (y / hw) ** 4 * 0.8)
        return np.array([x, y]) + n * off

    def outer(s):
        """外轮廓：封面书口 → 书槽 → 书脊 → 书槽 → 封底书口。每点 (x, y, 段名)；段名属于从这点到下一点。"""
        hw, W, b = s.T / 2, s.W, s.bev
        half = [(W, -hw + b, 'front'), (W - b, -hw, 'front')]
        j0, j1 = s.xj - 0.0030, s.xj + 0.0030
        for i in range(1, s.nx):
            half.append((W - b - (W - b - j1) * i / s.nx, -hw, 'front'))
        if s.jd > 0:
            half += [(j1, -hw, 'front'), (s.xj + 0.0010, -hw + s.jd, 'front'), (s.xj - 0.0010, -hw + s.jd, 'front'), (j0, -hw + 0.0001, 'front')]
        else:
            half += [(j1, -hw, 'front')]
        arc = []
        for i in range(s.arc + 1):
            p = s.spine(1 - i / s.arc)
            arc.append((p[0], p[1], 'spine' if i < s.arc else 'back'))
        back = []
        rev = half[::-1]
        for k, (x, y, _) in enumerate(rev):
            back.append((x, -y, 'back' if k < len(rev) - 1 else 'fore'))
        return half[:-1] + [half[-1][:2] + ('front',)] + arc + back


def case(A, sp, front, spine, back, edge, endp, mat=LE, ang=42, bend=None):
    """硬壳：封面、书槽、圆书脊、封底一整张，翻进来的内侧是环衬。"""
    O = sp.outer()
    hw, W, H, tb = sp.T / 2, sp.W, sp.H, sp.tb
    ni, x1 = getattr(sp, 'ni', 1), sp.xs + 0.0024          # 会弯的封面，内侧也要跟着分段，不然直线会从弧面里戳出来
    inn = [(W + (x1 - W) * i / ni, hw - tb, 'end') for i in range(ni + 1)]
    for i in range(1, 4):
        p = sp.spine(i / 4, -tb * 0.9)
        inn.append((p[0], max(-hw + tb, min(hw - tb, p[1])), 'end'))
    inn += [(x1 + (W - x1) * i / ni, -hw + tb, 'end') for i in range(ni)] + [(W, -hw + tb, 'fore2')]
    pts = O + inn
    n, no = len(pts), len(O)
    # 弧长参数（书脊贴图用）
    L = [0.0]
    si = [i for i, p in enumerate(O) if p[2] == 'spine']
    for i in si:
        a, b = np.array(O[i][:2]), np.array(O[i + 1][:2])
        L.append(L[-1] + np.linalg.norm(b - a))
    sa = {i: 1 - L[k] / L[-1] for k, i in enumerate(si)}
    sa[si[-1] + 1] = 0.0
    b = sp.bev
    zs = [(0, b)] + [(b + (H - 2 * b) * i / sp.nz, 0) for i in range(sp.nz + 1)] + [(H, b)]
    v = []
    for z, ins in zs:
        for i, (x, y, k) in enumerate(pts):
            if ins and i < no:
                if x >= W - 1e-9:
                    x -= ins
                elif k == 'spine' or (i > 0 and O[i - 1][2] == 'spine'):
                    x, y = x + ins * 0.8, y * (1 - ins / hw * 0.6)
                else:
                    y -= math.copysign(ins, y)
            v.append((x, y, z))
    v = np.array(v)
    f, uv, ms = [], [], []

    def u_(kind, i, p):
        if kind == 'front':
            return front(p[0] / W, p[2] / H)
        if kind == 'back':
            return back(1 - p[0] / W, p[2] / H)
        if kind == 'spine':
            return spine(sa[i], p[2] / H)
        if kind == 'end':
            return endp(p[0] / W, p[2] / H)
        return edge(0.5, p[2] / H)
    for r in range(len(zs) - 1):
        for i in range(n):
            j = (i + 1) % n
            q = [r * n + i, r * n + j, (r + 1) * n + j, (r + 1) * n + i]
            kind = pts[i][2]
            f.append(q)
            uv.append([u_(kind, i if m % n == i else (i + 1 if kind == 'spine' else i), v[m]) for m in q])
            ms.append(mat)
    p = Part(v, f, uv, ms, ang, 'case')
    if p.volume() < 0:
        p.flip()
    if bend:                                              # 先弯好再封上下两条边，不然共线的点会拉出反面的细条
        p.v = v = np.array([bend(q) for q in v])
    for r, sg in ((0, -1), (len(zs) - 1, 1)):
        ring = [r * n + i for i in range(n)]
        for t in tess([v[ring][:, :2]]):
            q = [ring[i] for i in t]
            if np.cross(v[q[1]] - v[q[0]], v[q[2]] - v[q[0]])[2] * sg < 0:
                q = q[::-1]
            p.f.append(tuple(q))
            p.uv.append([edge(0.2 + 0.6 * v[i][0] / W, 0.5) for i in q])
            p.mat.append(mat)
    return p


def pages(A, sp, n, tex, conc=0.003, seed=1, glow=None, jit=0.0005, mat=PG):
    """书页：一帖一帖分开叠，高低、进出各差一点；书口往里凹成弧。glow: 哪一帖发光。"""
    r = np.random.RandomState(seed)
    hw = sp.T / 2 - sp.tb - 0.00015
    xf, xb = sp.W - sp.sq, sp.xs + 0.0016
    out = []
    for i in range(n):
        g = 0.00012
        y0, y1 = -hw + 2 * hw * i / n + g, -hw + 2 * hw * (i + 1) / n - g
        ym = (y0 + y1) / 2
        d = r.uniform(0, jit)
        lit = glow is not None and i in glow
        if lit:
            d = -0.0007
        fx = lambda y: xf - conc * (1 - (y / hw) ** 2) - d
        bx = lambda y: xb - sp.rnd * 0.55 * (1 - (y / hw) ** 2)
        ol = [(bx(y0), y0), (fx(y0) - 0.0005, y0), (fx(ym), ym), (fx(y1) - 0.0005, y1), (bx(y1), y1)]
        zl, zh = sp.sq + r.uniform(0, jit), sp.H - sp.sq - r.uniform(0, jit)
        if lit:
            zl, zh = sp.sq - 0.0006, sp.H - sp.sq + 0.0006
        rc = A.vgrad('#FF7A1E', '#FFB65A') if lit else tex
        q = loft([[(x, y, z) for x, y in ol] for z in (zl, zh)], GL if lit else mat, rc, cap0=(GL if lit else mat, rc), cap1=(GL if lit else mat, rc), ang=30, name='sheets')
        uv = []
        for ff in q.f:
            nn = q.fnormal(ff)
            uv.append([rc(min(1, max(0, (q.v[k][1] + hw) / (2 * hw))), (q.v[k][0] / sp.W) if abs(nn[2]) > 0.7 else (q.v[k][2] / sp.H)) for k in ff])
        q.uv = uv
        out.append(q.tag(occ=not lit))
    return out


def headbands(A, sp, rect, r=0.0012):
    out = []
    hw = sp.T / 2 - sp.tb - 0.0006
    for z in (sp.H - sp.sq + 0.0004, sp.sq - 0.0004):
        pts = []
        for i in range(7):
            y = -hw + 2 * hw * i / 6
            pts.append((sp.xs + 0.0014 - sp.rnd * 0.55 * (1 - (y / hw) ** 2), y, z))
        out.append(tube(pts, r, 5, CL, rect, up=(0, 0, 1), name='headband'))
    return out


def ribbon_(A, sp, y, x, w, c0, c1, tail=0.040, sway=0.35, seed=0, drop=(0.004, 0.0), notch=True):
    """书签绳：从堵头布后面出来，搭过书顶一小段钻进书页；下端从书脚垂出来，剪成燕尾。"""
    rc = A.vgrad(c0, c1)
    zt = sp.H - sp.sq
    P = []
    pts = smooth_poly([(sp.xs + 0.0030, y, zt - 0.0030), (sp.xs + 0.0040, y, zt + 0.0008), (sp.xs + 0.0085, y, zt + 0.0016), (sp.xs + 0.0170, y, zt + 0.0010), (sp.xs + 0.0220, y, zt - 0.0030)], 2, False)
    P.append(ribbon(pts, w, 0.0005, CL, rc, up=(1, 0, 0) if False else (0, 0, 1), name='ribbon_top'))
    dx, dy = drop
    ctl = [(x, y, sp.sq + 0.004), (x + 0.001, y, -0.001), (x + 0.003 + dx * 0.3, y - 0.003 + dy * 0.3, -tail * 0.35), (x + 0.001 + dx * 0.7, y - 0.001 + dy, -tail * 0.70), (x + 0.004 + dx, y - 0.004 + dy, -tail)]
    c = smooth_poly(ctl, 3, False)
    T, N, B = frames(c, (0, 1, 0))
    G = []
    for i, p in enumerate(c):
        side = np.array([1.0, 0, 0]) - T[i] * T[i][0]
        side = unit(side)
        row = [p - side * w / 2, p.copy(), p + side * w / 2]
        if notch and i == len(c) - 1:
            row[1] = row[1] - T[i] * w * 0.8
        G.append(row)
    q = grid(np.array(G), CL, lambda a, b: rc(a, 1 - b), thick=0.0006, normal=(0, -1, 0), name='ribbon_tail')
    P.append(q.tag(wind=lambda p: sway * min(1, max(0, -p[2] / tail)) ** 1.3))
    return P


def corners(A, sp, s, faces=('f', 'b'), spine_side=False, th=0.0008, rect=None):
    """金属包角：套住纸板的角，斜边带凹弧。"""
    rc = rect or A['corner']
    go = A.ramp('gold', GOLD)
    out = []
    hw = sp.T / 2
    for fc in faces:
        y0, y1 = (-hw - th, -hw + sp.tb + th * 0.7) if fc == 'f' else (hw - sp.tb - th * 0.7, hw + th)
        for sz in (0, 1):
            for sx in ((1, 0) if spine_side else (1,)):
                pl = [(th, th), (th, -s), (-0.10 * s, -s * 1.02), (-0.30 * s, -0.62 * s), (-0.46 * s, -0.46 * s), (-0.62 * s, -0.30 * s), (-s * 1.02, -0.10 * s), (-s, th)]
                if not sx:
                    pl = [(-(x) + 0, z) for x, z in pl]
                X0 = sp.W if sx else sp.xj + 0.0045
                pts = np.array([(X0 + x, (sp.H + z) if sz else -z) for x, z in pl])
                q = plate(pts, y0, y1, 0.0005, MT, rc, go, rc, name='corner', ang=35)
                lo, hi = pts.min(0), pts.max(0)
                sp_ = hi - lo

                def cu(p, n, lo=lo, sp_=sp_, sx=sx, sz=sz):
                    a, b = (p[0] - lo[0]) / sp_[0], (p[2] - lo[1]) / sp_[1]
                    return rc(a if sx else 1 - a, b if sz else 1 - b)
                q.uv = [[cu(q.v[i], None) for i in f] if abs(q.fnormal(f)[1]) > 0.8 else u for f, u in zip(q.f, q.uv)]
                out.append(q)
                sg = -1 if fc == 'f' else 1
                cx, cz = X0 + (-0.24 if sx else 0.24) * s, (sp.H - 0.24 * s) if sz else 0.24 * s
                d = lathe([(MT, go), (0.13 * s, 0), (0.12 * s, 0.05 * s), (0.06 * s, 0.10 * s), (0, 0.11 * s)], 8, axis='-y', ang=60, name='stud').tag(closed=False)
                if sg > 0:
                    d.rot('z', 180)
                out.append(d.move(cx, sg * (hw + th), cz))
    return out


def bands(A, sp, zs, w=0.0070, h=0.0022, mat=LE, rect=None):
    """书脊上的竹节：半圆条横跨书脊。"""
    out = []
    rc = rect
    for z in zs:
        rings = []
        for i in range(9):
            t = 0.05 + 0.90 * i / 8
            k = 0.35 if i in (0, 8) else 1.0
            ring = []
            for e, u in ((-0.0008, -0.5), (h * 0.62, -0.42), (h, -0.16), (h, 0.16), (h * 0.62, 0.42), (-0.0008, 0.5)):
                p = sp.spine(t, e * k)
                ring.append((p[0], p[1], z + u * w))
            rings.append(ring)
        out.append(loft(rings, mat, lambda a, b: rc(a, 0.5), cap0=(mat, rc), cap1=(mat, rc), ang=60, name='band'))
    return out


def spine_line(A, sp, z, h, off, mat=MT, rect=None):
    """书脊上的一道金箍线。"""
    go = rect or A.ramp('gold', GOLD)
    rings = []
    for i in range(9):
        t = 0.03 + 0.94 * i / 8
        rings.append([(*sp.spine(t, e), z + u * h) for e, u in ((-0.0006, -0.5), (off, -0.35), (off, 0.35), (-0.0006, 0.5))])
    return loft(rings, mat, lambda a, b: go(0.10 + 0.10 * a + 0.5 * b, 0.5), cap0=(mat, go), cap1=(mat, go), ang=60, name='spineline')


def notes(A, sp, items, mat=PG):
    """便签：从书页里探出来的彩色纸条。(边, 位置, 厚度位置, 颜色, 长)"""
    out = []
    for side, a, y, col, ln in items:
        r1 = A.vgrad(light(col, 0.25), col)
        if side == 't':
            q = cbox(0.0100, 0.0004, ln * 2, 0.0001, mat, r1, name='note').move(a, y, sp.H - sp.sq)
        else:
            q = cbox(ln * 2, 0.0004, 0.0110, 0.0001, mat, r1, name='note').move(sp.W - sp.sq, y, a)
        out.append(q)
    return out


def place(P, sp, k=0.17):
    return move(P, -sp.W * k, 0, -sp.H / 2)


# ------------------------------------------------------------------ 各本

def book_pocket(A):
    sp = Sp(0.105, 0.148, 0.0150, sq=0.0, tb=0.0007, rnd=0.0010, jd=0.0004, xj=0.0060, nx=8, nz=8, arc=6, bev=0.0002, xs=0.0010)
    sp.ni = sp.nx
    hw = sp.T / 2

    # 翻软了：封面往外翘、书口微张
    def soft(p, m=1.0):
        k = m * min(1, max(0, (-p[1] / hw + 0.15) / 1.15))
        u = max(0, (p[0] / sp.W - 0.18) / 0.82)
        return np.array([p[0] - 0.0016 * k * u * u, p[1] - 0.0052 * k * u ** 1.8 * (0.55 + 0.45 * math.cos(math.pi * min(1, max(0, p[2] / sp.H)))) - 0.0012 * k * u ** 2, p[2]])

    P = [case(A, sp, A['pocket_f'], A['pocket_s'], A['pocket_b'], A.sw('#FFF6E6'), A.sw('#F6E7CC'), bend=soft)]
    P += pages(A, sp, 14, A['page'], conc=0.0002, seed=3, jit=0.0006)
    np_ = len(P)
    for q in P[1:]:                                        # 平装：书页和封面齐边，收进一丝免得共面
        q.scale(1, 1, 0.988, at=(0, 0, sp.H / 2))
        q.v[:, 0] = np.where(q.v[:, 0] > sp.W * 0.5, q.v[:, 0] - 0.0007, q.v[:, 0])
    # 腰封：套在护封外面
    O = sp.outer()
    off = 0.00035
    out, inn = [], []
    for i, (x, y, k) in enumerate(O):
        a, b = np.array(O[max(0, i - 1)][:2]), np.array(O[min(len(O) - 1, i + 1)][:2])
        t = unit(b - a)
        n = np.array([t[1], -t[0]])
        if x > sp.W - 0.0004:
            n = np.array([0.6, math.copysign(0.8, y)])
        elif np.dot(n, np.array([x - sp.W / 2, y * 20])) < 0:
            n = -n
        out.append(np.array([x, y]) + n * off)
        inn.append(np.array([x, y]) - n * 0.0002)
    ring = out + inn[::-1]
    zz = [0.0002, 0.0110, 0.0220, 0.0330, 0.0440]
    rings = [[(p[0], p[1], z) for p in ring] for z in zz]
    H1 = zz[-1]
    q = loft(rings, LE, A.sw('#C04624'), cap0=(LE, A.sw('#FFE9C8')), cap1=(LE, A.sw('#FFE9C8')), ang=42, name='obi')
    hw = sp.T / 2

    def ob(p, n):
        b = p[2] / H1
        if n[0] < -0.45 or (p[0] < sp.xs + 0.0004 and abs(n[1]) < 0.9):
            return A['obi_s'](min(1, max(0, 0.5 - p[1] / sp.T)), b)
        if n[1] < 0:
            return A['obi_f'](min(1, max(0, p[0] / sp.W)), b)
        return A['obi_b'](min(1, max(0, 1 - p[0] / sp.W)), b)
    q.uv = [[ob(q.v[i], nn) for i in f] if abs(nn[2]) < 0.7 else u for f, u, nn in ((f, u, q.fnormal(f)) for f, u in zip(q.f, q.uv))]
    P.append(q)
    P += ribbon_(A, sp, 0.0012, 0.046, 0.0050, '#8A2A20', '#E06A3C', 0.034)
    # 夹在书里的纸书签，露一截
    P.append(plate(rrect(0.0240, 0.0420, 0.0020, 2), -0.0002, 0.0002, 0, PG, A.vgrad('#2E6A93', '#F6E7CC'), name='bookmark').move(0.074, -0.0022, sp.H - 0.0030))
    P.append(tube(smooth_poly([(0.074, -0.0024, sp.H + 0.0150), (0.078, -0.0032, sp.H + 0.0215), (0.086, -0.0036, sp.H + 0.0220), (0.090, -0.0040, sp.H + 0.0130)], 3, False), 0.0007, 5, CL, A.sw('#C4622D'), name='string'))
    for i, q in enumerate(P):                              # 书页只在书口有点，直线插值会比封面鼓得高，跟着翘四分之一就够
        if i:
            q.warp(lambda p, m=0.22 if i < np_ else 1.0: soft(p, m))
    return place(P, sp)


def book_hard(A):
    sp = Sp(0.140, 0.200, 0.0290, sq=0.0032, tb=0.0028, rnd=0.0052, jd=0.0016, xj=0.0085, nx=3, nz=2, arc=10)
    P = [case(A, sp, A['hard_f'], A['hard_s'], A['hard_b'], A.sw('#A33E28'), A.sw('#F2D9B0'))]
    P += pages(A, sp, 16, A['page'], 0.0034, 4)
    P += headbands(A, sp, A['band'])
    P += ribbon_(A, sp, -0.0020, 0.052, 0.0062, '#C99B4A', '#FFF1C8', 0.046)
    P += corners(A, sp, 0.0290, spine_side=True)
    for z in (0.0140, 0.1860):
        P.append(spine_line(A, sp, z, 0.0030, 0.0007))
    P += notes(A, sp, [('t', 0.082, -0.0060, '#FFD257', 0.0110), ('t', 0.098, 0.0030, '#7FD0C0', 0.0080), ('s', 0.120, 0.0050, '#FF9A7A', 0.0090), ('s', 0.092, -0.0045, '#9CC8EE', 0.0070)])
    return place(P, sp)


def book_dictionary(A):
    sp = Sp(0.130, 0.190, 0.0660, sq=0.0030, tb=0.0024, rnd=0.0120, jd=0.0016, xj=0.0090, nx=3, nz=2, arc=14)
    P = [case(A, sp, A['dict_f'], A['dict_s'], A['dict_b'], A.sw('#17494A'), A.sw('#E9C98A'))]
    P += pages(A, sp, 20, A['gilt'], 0.0058, 5, jit=0.0004)
    P += headbands(A, sp, A['band'], 0.0016)
    P += ribbon_(A, sp, -0.0070, 0.044, 0.0070, '#8A1F2A', '#E8604A', 0.050)
    P += ribbon_(A, sp, 0.0080, 0.058, 0.0070, '#A9642A', '#FFE69A', 0.036, drop=(0.010, 0.004))
    # 拇指索引：从上到下、从前到后斜着排
    hw = sp.T / 2 - sp.tb
    tb_ = A['tab']
    for i in range(8):
        y = -hw * 0.80 + hw * 1.60 * i / 7
        z = sp.H * 0.88 - sp.H * 0.76 * i / 7
        xf = sp.W - sp.sq - 0.0058 * (1 - (y / hw) ** 2)
        pl = [(-0.0060, -0.0085), (0.0060, -0.0085), (0.0085, -0.0060), (0.0085, 0.0060), (0.0060, 0.0085), (-0.0060, 0.0085)]
        rc = tb_.sub(i / 8, 0, (i + 1) / 8, 1)
        P.append(plate(pl, -0.0006, 0.0006, 0.0002, LE, lambda a, b, rc=rc: rc(b, 1 - a), A.sw('#7A2A24'), lambda a, b, rc=rc: rc(1 - b, 1 - a), name='tab').move(xf, y, z))
    P += bands(A, sp, (0.0480, 0.1420), 0.0062, 0.0018, rect=A.vgrad('#17494A', '#3F9080'))
    for z in (0.0420, 0.0540, 0.1360, 0.1480):
        P.append(spine_line(A, sp, z, 0.0016, 0.0007))
    P += corners(A, sp, 0.0220)
    return place(P, sp, 0.15)


def book_encyclopedia(A):
    sp = Sp(0.220, 0.290, 0.0700, sq=0.0042, tb=0.0036, rnd=0.0110, jd=0.0022, xj=0.0120, nx=3, nz=2, arc=12, bev=0.0011)
    go, br = A.ramp('gold', GOLD), A.ramp('brass', BRASS)
    P = [case(A, sp, A['ency_f'], A['ency_s'], A['ency_b'], A.sw('#5E1C2E'), A.sw('#D9B27A'))]
    P += pages(A, sp, 14, A['gilt'], 0.0070, 6, jit=0.0006)
    P += headbands(A, sp, A['band'], 0.0020)
    P += ribbon_(A, sp, -0.0060, 0.084, 0.0100, '#1F2C66', '#6C8BE0', 0.070)
    P += bands(A, sp, (0.0340, 0.1000, 0.1660, 0.2320), 0.0100, 0.0030, rect=A.vgrad('#6A2032', '#C04C4A'))
    for z in (0.0275, 0.0405, 0.0935, 0.1065, 0.1595, 0.1725, 0.2255, 0.2385):
        P.append(spine_line(A, sp, z, 0.0020, 0.0010))
    P += corners(A, sp, 0.0480, spine_side=False, th=0.0011)
    hw = sp.T / 2
    # 封面徽章：罗盘
    md = lathe([(MT, go), (0.0460, 0), (0.0460, 0.0022), (0.0430, 0.0042), (0.0400, 0.0036), (MT, A['medal']), (0.0386, 0.0030), (0.0120, 0.0044), (MT, go), (0.0116, 0.0060), (0.0092, 0.0074), (GL, A['disc']), (0.0080, 0.0068), (0.0045, 0.0100), (0, 0.0112)], 32, axis='-y', ang=40, name='medal').tag(closed=False)
    radial_uv(md, A['medal'], 0.0400, only=lambda c, n: 0.0125 < math.hypot(c[0], c[2]) < 0.0384 and n[1] < -0.8)
    radial_uv(md, A['disc'], 0.0084, only=lambda c, n: math.hypot(c[0], c[2]) < 0.0079 and n[1] < -0.3)
    P.append(md.move(0.1158, -hw, 0.1450 - 0.0035))
    # 两道铜搭扣：从封底绕过书口扣到封面
    for z in (0.0820, 0.2080):
        y = hw + 0.0010
        path = [(sp.W - 0.0300, y, z), (sp.W - 0.0040, y, z), (sp.W + 0.0030, y - 0.0040, z), (sp.W + 0.0046, y - 0.0140, z), (sp.W + 0.0046, 0, z), (sp.W + 0.0046, -y + 0.0140, z), (sp.W + 0.0030, -y + 0.0040, z), (sp.W - 0.0040, -y, z), (sp.W - 0.0260, -y, z)]
        P.append(ribbon(path, 0.0170, 0.0024, MT, lambda a, b: br(0.02 + 0.96 * a, 0.5), up=(0, 1, 0), name='clasp', ang=50))
        for x in (sp.W - 0.0300, sp.W - 0.0260):
            sg = 1 if x < sp.W - 0.0290 else -1
            d = lathe([(MT, go), (0.0130, -0.0012), (0.0130, 0.0022), (0.0110, 0.0036), (0.0060, 0.0040), (0.0050, 0.0060), (0, 0.0066)], 14, axis='-y', ang=42, name='claspstud').tag(closed=False)
            if sg > 0:
                d.rot('z', 180)
            P.append(d.move(x, sg * (hw + 0.0012), z))
        # 书口处的铰链轴
        P.append(lathe([(MT, go), (0, -0.0105), (0.0032, -0.0105), (0.0032, 0.0105), (0, 0.0105)], 10, ang=40, name='hinge').move(sp.W + 0.0056, 0, z))
    return place(P, sp, 0.15)


def petals(A, n, r0, r1, w, h, y, tilt, phase, rect, sink=0.0006):
    """一圈立体菊瓣：中脊隆起，尖端圆润。盘面朝 -Y。"""
    out = []
    st = [(0.00, 0.42, 0.55), (0.45, 0.84, 1.0), (0.80, 1.0, 0.86), (0.94, 0.70, 0.55), (1.0, 0.0, 0.10)]
    for i in range(n):
        v, f, uv = [], [], []
        for t, ww, hh in st:
            r_ = r0 + (r1 - r0) * t
            lift = tilt * t
            v += [(-w * ww, sink - lift, r_), (0, -(h * hh + lift), r_), (w * ww, sink - lift, r_)]
        m = len(st)
        for k in range(m - 1):
            for s_ in (0, 1):
                a, b = k * 3 + s_, k * 3 + s_ + 1
                q = (a, b, b + 3, a + 3)
                f.append(q)
                uv.append([rect(0.5 * (j % 3), st[j // 3][0]) for j in q])
        p = Part(v, f, uv, MT, 35, 'mum', closed=False).facing((0, -1, 0))
        out.append(p.rot('y', 360 * (i + phase) / n).move(0, y, 0))
    return out


def book_chrysanthemum(A):
    sp = Sp(0.180, 0.250, 0.0520, sq=0.0040, tb=0.0036, rnd=0.0095, jd=0.0022, xj=0.0115, nx=2, nz=1, arc=12, bev=0.0011)
    go = A.ramp('gold', GOLD)
    P = [case(A, sp, A['chry_f'], A['chry_s'], A['chry_b'], A.sw('#3A1C1C'), A.sw('#E2A24C'))]
    P += pages(A, sp, 9, A['page'], 0.0058, 7, glow=(4,), jit=0.0006)
    P += headbands(A, sp, A.sw('#EDBE58'), 0.0018)
    P += bands(A, sp, (0.0420, 0.1020, 0.1480, 0.2080), 0.0086, 0.0028, rect=A.vgrad('#4A241C', '#A2643F'))
    for z in (0.0365, 0.0475, 0.2025, 0.2135, 0.0110, 0.2390):
        P.append(spine_line(A, sp, z, 0.0018, 0.0010))
    P += corners(A, sp, 0.0400, th=0.0011)
    hw = sp.T / 2
    # 立体金菊：两层花瓣，中心隆起，嵌橙色发光宝石
    cx, cz = (44 + 400) / 2 / 420 * sp.W, sp.H / 2
    pt = A['petal']
    F = [None]
    F[0] = lathe([(MT, go), (0.0545, -0.0004), (0.0545, 0.0014), (0.0525, 0.0024), (0.0508, 0.0014), (LE, A.sw('#2C1218')), (0.0500, 0.0008), (0, 0.0008)], 32, axis='-y', name='mumbase').tag(closed=False)
    F += petals(A, 16, 0.0100, 0.0500, 0.0068, 0.0021, -0.0012, 0.0004, 0.0, pt)
    F += petals(A, 16, 0.0080, 0.0365, 0.0052, 0.0021, -0.0034, 0.0012, 0.5, pt)
    F += petals(A, 12, 0.0060, 0.0235, 0.0043, 0.0020, -0.0056, 0.0022, 0.25, pt)
    ct = lathe([(MT, go), (0.0110, 0.0060), (0.0118, 0.0112), (0.0100, 0.0134), (0.0088, 0.0128), (GL, A['disc']), (0.0084, 0.0126), (0.0056, 0.0162), (0, 0.0178)], 16, axis='-y', ang=42, name='mumgem').tag(closed=False)
    radial_uv(ct, A['disc'], 0.0086, only=lambda c, n: math.hypot(c[0], c[2]) < 0.0083 and n[1] < -0.2)
    F.append(ct)
    P += move(F, cx, -hw, cz)
    # 金流苏书签
    P += ribbon_(A, sp, 0.0060, 0.070, 0.0080, '#A9642A', '#FFE69A', 0.034, notch=False)
    tx, ty, tz = 0.070 + 0.004 + 0.004, 0.0060 - 0.004, -0.034
    P.append(lathe([(MT, go), (0, 0.0030), (0.0046, 0.0022), (0.0060, -0.0010), (0.0060, -0.0060), (0.0068, -0.0076), (0.0050, -0.0092), (0, -0.0092)], 10, ang=42, name='tcap').move(tx, ty, tz))
    rings = []
    for t, r_ in ((0, 0.0052), (0.35, 0.0068), (0.75, 0.0080), (1.0, 0.0086)):
        rings.append([(tx + r_ * (1 - 0.16 * (i % 2)) * math.cos(TAU * i / 16), ty + r_ * (1 - 0.16 * (i % 2)) * math.sin(TAU * i / 16), tz - 0.0088 - 0.0340 * t + 0.0030 * (i % 2) * t ** 3) for i in range(16)])
    tr = A.vgrad('#9C5426', '#F2BE5A', '#FFE9A8')
    P.append(loft(rings, CL, lambda a, b: tr(a, 1 - b), cap1=(CL, A.sw('#9C5426')), ang=25, name='tskirt').tag(wind=lambda p: 0.35 * min(1, max(0, (tz - p[2]) / 0.045)) ** 1.3))
    # 封面上四颗小橙珠
    for x, z in ((0.0325, 0.0230), (0.0325, sp.H - 0.0230)):
        P.append(lathe([(MT, go), (0.0060, -0.0004), (0.0060, 0.0014), (0.0044, 0.0022), (GL, A['disc']), (0.0040, 0.0020), (0, 0.0040)], 12, axis='-y', ang=40, name='bead').tag(closed=False).move(x, -hw, z))
    return place(P, sp, 0.16)


ITEMS = dict(book_pocket=book_pocket, book_hard=book_hard, book_dictionary=book_dictionary, book_encyclopedia=book_encyclopedia, book_chrysanthemum=book_chrysanthemum)
