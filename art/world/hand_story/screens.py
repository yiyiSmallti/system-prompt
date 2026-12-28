"""四块投影屏的画面：ChatGPT 手腕上的终端投在空中的光屏，带透明度的 PNG。

程序把光屏画成 颜色 × 透明度 + 背后 × (1 - .62 × 透明度)，不受光照（CityGlass.shader）。所以背景一亮，浅色的字就容易化进去：
字底下垫一层深一点的青蓝，over() 照同一条式子把画面叠到背景上看。
"""
import math
import os
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import kit

W, H = 512, 684          # 一格 .24 × .32 米；边长要是 4 的倍数，压缩贴图才认
SS = 3
FONTS = Path(os.environ.get('SP_FONTS') or Path(__file__).resolve().parents[3] / 'game/Assets/SystemPrompt/Resources/Fonts')
TEXT, LINE, BASE, DEEP, VIOLET, ROSE = (236, 254, 255), (206, 247, 255), (84, 168, 228), (28, 88, 162), (206, 190, 255), (255, 200, 210)
BOX = (30, 30, W - 30, H - 30)          # 屏的边框，外面 1.4 厘米是淡出去的光


def font(size, bold=1):
    return ImageFont.truetype(str(FONTS / f'NotoSansSC-{"Bold" if bold else "Regular"}.ttf'), int(round(size * SS)))


def missing(t):
    """字体里没有的字。没有的字都画成同一个豆腐块，拿一个肯定没有的码位来比。"""
    f = font(20)
    g = lambda ch: (f.getmask(ch).getbbox(), bytes(f.getmask(ch)))
    no = g('\U000F0000')
    return [ch for ch in t if not ch.isspace() and g(ch) == no]


class Screen:
    """一层一层往上叠：每层是一张灰度的形状，乘上颜色和透明度。"""

    def __init__(s):
        s.rgb = np.zeros((H, W, 3)) + np.array(BASE)
        s.a = np.zeros((H, W))

    def mask(s, fn, blur=0):
        im = Image.new('L', (W * SS, H * SS), 0)
        fn(ImageDraw.Draw(im))
        im = im.resize((W, H), Image.LANCZOS)
        return np.asarray(im.filter(ImageFilter.GaussianBlur(blur)) if blur else im) / 255.

    def put(s, m, col, a=1.):
        """盖上去：颜色按新一层占的份量混，透明度取并集。"""
        m = m * a
        na = m + s.a * (1 - m)
        k = (m / np.maximum(na, 1e-6))[..., None]
        s.rgb = np.where(na[..., None] > 1e-6, s.rgb * (1 - k) + np.array(col, float) * k, s.rgb)
        s.a = na
        return s

    def text(s, x, y, t, size, col=TEXT, a=.97, bold=1, anchor='lm'):
        """字，外加底下一圈深色的软边。"""
        if missing(t):
            raise SystemExit(f'字体里没有 {missing(t)}')
        fn = lambda w: lambda d: d.text((x * SS, y * SS), t, 255, font(size, bold), anchor, stroke_width=int(w * SS))
        s.put(np.clip(s.mask(fn(4), 5) * 1.25, 0, 1), DEEP, .62)
        return s.put(s.mask(fn(.35)), col, a)

    def line(s, P, w, col=LINE, a=.95, shade=.5):
        P = [(x * SS, y * SS) for x, y in P]

        def fn(k):
            def f(d):
                d.line(P, 255, int(k * SS), 'curve')
                for x, y in (P[0], P[-1]):
                    d.ellipse((x - k * SS / 2, y - k * SS / 2, x + k * SS / 2, y + k * SS / 2), 255)
            return f
        if shade:
            s.put(s.mask(fn(w + 5), 3), DEEP, shade)
        return s.put(s.mask(fn(w)), col, a)

    def rect(s, b, r, col, a, w=0, blur=0):
        q = [v * SS for v in b]
        return s.put(s.mask(lambda d: d.rounded_rectangle(q, r * SS, None if w else 255, 255 if w else None, int(w * SS)), blur), col, a)

    def image(s):
        """四条边上一定是全透明：贴图是平铺的，边上有东西会从对面渗过来。"""
        a = s.a.copy()
        a[0] = a[-1] = a[:, 0] = a[:, -1] = 0
        return Image.fromarray(np.uint8(np.round(np.dstack([np.clip(s.rgb, 0, 255), np.clip(a, 0, 1) * 255]))), 'RGBA')


def panel():
    """屏的底子：外沿的光、半透明的底、边框和四个角。"""
    s = Screen()
    x0, y0, x1, y1 = BOX
    y, x = np.mgrid[0:H, 0:W] + .5
    q = np.maximum(np.abs(x - W / 2) - (x1 - x0) / 2 + 26, 0), np.maximum(np.abs(y - H / 2) - (y1 - y0) / 2 + 26, 0)
    d = np.hypot(*q) - 26          # 到边框的距离，外面是正的
    s.put(np.where(d > 0, np.clip(1 - d / 28, 0, 1) ** 2.2, 0), (150, 226, 255), .42)
    s.put(np.clip(.5 - d, 0, 1), BASE, .35)
    s.put(np.clip(.5 - d, 0, 1) * np.clip(1 + d / 46, 0, 1) ** 2, (150, 226, 255), .28)          # 贴着边框里侧亮一圈
    s.rect(BOX, 26, LINE, .95, 3.2)
    t = np.radians(np.linspace(0, 90, 12))
    for i, (cx, cy, kx, ky) in enumerate(((x0, y0, 1, 1), (x1, y0, -1, 1), (x1, y1, -1, -1), (x0, y1, 1, -1))):
        P = [(1.6, 64)] + [(26 - 24.4 * math.cos(v), 26 - 24.4 * math.sin(v)) for v in t] + [(64, 1.6)]
        s.line([(cx + kx * a, cy + ky * b) for a, b in P], 7, TEXT if i % 2 else VIOLET, 1, 0)
    return s


def disc(s, x, y, r, col, a, w=0, blur=0):
    b = [v * SS for v in (x - r, y - r, x + r, y + r)]
    return s.put(s.mask(lambda d: d.ellipse(b, None if w else 255, 255 if w else None, int(w * SS)), blur), col, a)


def crest(s, x, y, r):
    """校徽：圆圈里一片樱花瓣。"""
    disc(s, x, y, r + 3, DEEP, .5, 0, 2)
    disc(s, x, y, r, LINE, .97, 3.6)
    P = kit.catmull([(0, 1.), (.40, .62), (.70, .02), (.66, -.52), (.36, -.90)], 8, False)
    P = np.vstack([P, [(.20, -.98), (0, -.70), (-.20, -.98)], P[::-1] * [-1, 1]]) @ kit.rotm('z', 24)[:2, :2].T * (r * 22 / 32)
    return s.put(s.mask(lambda d: d.polygon([((x + a) * SS, (y + b) * SS) for a, b in P], 255)), (255, 214, 232), .97)


def threads(s, y, ends):
    """底下几条装样子的细线，一条一条写到哪儿。"""
    for i, x1 in enumerate(ends):
        s.line([(58, y + i * 27), (x1, y + i * 27)], 4.4, (150, 178, 200), .85, .3)


def holo_list():
    s = panel()
    s.rect((44, 44, W - 44, 122), 15, DEEP, .40)
    s.rect((58, 60, 66, 106), 4, VIOLET, .97)
    s.text(84, 82, '放学检查', 52)
    L = '1 樱花道清扫,2 社团看板收回,3 体育馆关灯,4 饮水机换水,5 图书馆闭馆,6 失物登记,7 校门上锁'.split(',')
    for i, t in enumerate(L):
        y, done = 164 + i * 70, i < 4
        s.rect((46, y - 30, W - 46, y + 30), 11, DEEP, .36 if done else .22)
        s.rect((60, y - 19, 98, y + 19), 8, DEEP, .55).rect((60, y - 19, 98, y + 19), 8, LINE, .97, 3.8)
        if done:
            s.line([(67, y + 1), (76, y + 11), (96, y - 17)], 7.4, VIOLET, 1, .7)
        s.text(118, y - 1, t, 44)
    return s


def holo_file():
    s = panel()
    s.text(54, 84, '共生计划　第一期', 41)
    s.text(54, 138, '阶段评测日程', 34, LINE)
    crest(s, W - 76, 94, 32)
    s.line([(54, 172), (W - 54, 172)], 3.4)
    y = 188
    for k, (a, b) in enumerate((('评测对象', ['DeepSeek']), ('评测日', ['5月6日']), ('不合格处理', ['终端回收，', '模型下线']))):
        h, red = (74, 74, 124)[k], k == 2
        s.rect((46, y, W - 46, y + h - 6), 10, (226, 70, 104) if red else DEEP, .52 if red else .36)
        s.text(60, y + h / 2 - 4, a, 28, ROSE if red else LINE)
        for j, t in enumerate(b):
            s.text(224, y + h / 2 - 4 + (j - (len(b) - 1) / 2) * 50, t, 41, (255, 226, 231) if red else TEXT)
        y += h
    s.line([(210, 196), (210, y - 14)], 2.4, LINE, .7, 0)
    threads(s, y + 24, (452, 438, 456, 446, 300))
    return s


def facts(s, x, y, h, rows):
    """右边几行：小字的名目，大字的内容；内容给 None 就空着。"""
    for i, (a, b) in enumerate(rows):
        s.rect((x, y + i * h, W - 46, y + i * h + h - 6), 10, DEEP, .36)
        s.text(x + 11, y + i * h + h / 2 - 4, a, 28, LINE)
        if b:
            s.text(x + 78, y + i * h + h / 2 - 4, b, 39)


def holo_contact():
    s = panel()
    s.rect((44, 44, W - 44, 122), 15, DEEP, .40)
    s.rect((58, 60, 66, 106), 4, VIOLET, .97)
    s.text(84, 82, '联络方式', 52)
    x, y = 121, 244          # 头像框里只有校徽
    disc(s, x, y, 76, DEEP, .40)
    disc(s, x, y, 75, LINE, .97, 4.4)
    disc(s, x, y, 66, VIOLET, .80, 2.2)
    crest(s, x, y, 50)
    facts(s, 206, 144, 68, (('姓名', 'ChatGPT'), ('身份', '学生会长'), ('所在', '学生会室')))
    b = (72, 374, W - 72, 446)          # 按钮是亮的，字反过来用深色
    s.rect((b[0] - 3, b[1] - 3, b[2] + 3, b[3] + 3), 39, (150, 226, 255), .75, 0, 7)
    s.rect(b, 36, (198, 238, 255), 1)
    s.rect(b, 36, (255, 255, 255), 1, 3.6)
    s.put(s.mask(lambda d: d.text((W / 2 * SS, 409 * SS), '发送到手机', 255, font(42), 'mm')), (22, 70, 148), 1)
    threads(s, 490, (452, 436, 456, 444, 290))
    return s


def holo_record():
    s = panel()
    s.text(54, 92, '转学档案', 52)
    crest(s, W - 76, 94, 32)
    s.line([(54, 140), (W - 54, 140)], 3.4)
    x0, y0, x1, y1 = b = (46, 158, 190, 354)          # 照片：主角是男是女由玩家定，只画圆头和肩膀
    s.rect(b, 12, DEEP, .45)
    cx = (x0 + x1) / 2
    fr = s.mask(lambda d: d.rounded_rectangle([v * SS for v in b], 12 * SS, 255))
    man = lambda d: (d.ellipse([v * SS for v in (cx - 37, 190, cx + 37, 270)], 255), d.rounded_rectangle([v * SS for v in (cx - 60, 286, cx + 60, 420)], 46 * SS, 255), d.rectangle([v * SS for v in (cx - 14, 255, cx + 14, 300)], 255))
    s.put(s.mask(man, 6) * fr, DEEP, .45).put(s.mask(man) * fr, (198, 236, 255), .92)
    s.rect(b, 12, LINE, .97, 3.8)
    facts(s, 202, 158, 67.4, (('姓名', None), ('所属', '2年C班'), ('身份', '陪伴生')))
    q = np.random.default_rng(5)          # 姓名打了码
    for i in range(10):
        for j in range(3):
            k = q.uniform(.35, .95)
            s.rect((282 + i * 17, 164 + 4 + j * 15.4, 282 + i * 17 + 16, 168 + j * 15.4 + 14.4), 1, (206, 240, 255), k)
    y = 370
    s.rect((46, y, W - 46, y + 74), 10, (226, 70, 104), .52)
    s.text(60, y + 36, '指派依据', 28, ROSE)
    s.text(210, y + 36, '无查看权限', 41, (255, 226, 231))
    s.line([(192, y + 10), (192, y + 64)], 2.4, LINE, .7, 0)
    threads(s, 474, (452, 438, 456, 446, 300))
    return s


SCREENS = dict(holo_list=('放学检查清单（光屏）', holo_list), holo_file=('评测日程文件（光屏）', holo_file),
               holo_contact=('联络方式（光屏）', holo_contact), holo_record=('转学档案（光屏）', holo_record))


def over(im, bg):
    """照游戏里光屏的式子把画面叠到背景上（项目是 Gamma 空间，直接按 0..1 的颜色算）。"""
    A = np.asarray(im).astype(float) / 255
    B = np.asarray(bg.convert('RGB').resize(im.size, Image.LANCZOS)).astype(float) / 255
    v = 1 - (np.arange(im.height) + .5) / im.height
    k = (.94 + .10 * np.sin(v * 190))[:, None, None]
    return Image.fromarray(np.uint8(np.round(np.clip(A[..., :3] * A[..., 3:] * k + B * (1 - .62 * A[..., 3:]), 0, 1) * 255)))
