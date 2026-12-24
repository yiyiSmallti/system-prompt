# -*- coding: utf-8 -*-
"""噪声体的贴图：全部用 PIL 画，两倍大小画完再缩，字用游戏自带的思源黑体 Black 和 JetBrains Mono Bold。"""
import math, random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageChops

ROOT = Path(__file__).resolve().parents[3]
FONTS = ROOT / 'game/Assets/SystemPrompt/Resources/Fonts'
_fonts = {}
S = 2  # 超采样


def font(px, kind='cn'):
    k = (px, kind)
    if k not in _fonts:
        want = FONTS / ('NotoSansSC-Black.ttf' if kind == 'cn' else 'JetBrainsMono-Bold.ttf')
        if not want.exists() or want.stat().st_size < 4096:
            want = Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc')
            if not want.exists(): raise SystemExit('缺字体：git lfs pull --include="game/Assets/SystemPrompt/Resources/Fonts/NotoSansSC-Black.ttf"，或装 fonts-noto-cjk')
        _fonts[k] = ImageFont.truetype(str(want), px, index=2 if want.suffix == '.ttc' else 0)
    return _fonts[k]


class Cell:
    """一块画布，坐标按成品像素写，内部放大 S 倍。"""

    def __init__(self, w, h, bg='#FFFFFF'):
        self.w, self.h = w, h; self.im = Image.new('RGB', (w * S, h * S), bg); self.d = ImageDraw.Draw(self.im)

    def _p(self, xy): return [tuple(c * S for c in p) for p in xy]
    def rect(self, x0, y0, x1, y1, fill=None, r=0, line=None, lw=0):
        self.d.rounded_rectangle([x0 * S, y0 * S, x1 * S - 1, y1 * S - 1], r * S, fill, line, int(lw * S)); return self

    def poly(self, pts, fill): self.d.polygon(self._p(pts), fill); return self
    def line(self, pts, fill, lw): self.d.line(self._p(pts), fill, int(lw * S), joint='curve'); return self
    def oval(self, cx, cy, rx, ry=None, fill=None, line=None, lw=0):
        ry = rx if ry is None else ry; self.d.ellipse([(cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S], fill, line, int(lw * S)); return self

    def arc(self, cx, cy, rx, ry, a0, a1, fill, lw): self.d.arc([(cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S], a0, a1, fill, int(lw * S)); return self

    def text(self, x, y, s, px, fill='#FFFFFF', anchor='mm', kind='cn', stroke=0, sfill=None, rot=0, track=0):
        f = font(int(px * S), kind)
        if rot:
            b = f.getbbox(s, stroke_width=int(stroke * S)); w, h = b[2] - b[0] + 8 * S, b[3] - b[1] + 8 * S
            t = Image.new('RGBA', (w, h)); ImageDraw.Draw(t).text((w / 2, h / 2), s, fill, f, 'mm', stroke_width=int(stroke * S), stroke_fill=sfill)
            t = t.rotate(rot, Image.BICUBIC, True); self.im.paste(t, (int(x * S - t.width / 2), int(y * S - t.height / 2)), t); return self
        self.d.text((x * S, y * S), s, fill, f, anchor, stroke_width=int(stroke * S), stroke_fill=sfill); return self

    def fit(self, x, y, s, px, maxw, fill='#FFFFFF', anchor='mm', kind='cn', **k):
        while px > 6 and font(int(px * S), kind).getlength(s) > maxw * S: px -= 1
        return self.text(x, y, s, px, fill, anchor, kind, **k)

    def grad(self, top, bottom, box=None):
        x0, y0, x1, y1 = [int(q * S) for q in (box or (0, 0, self.w, self.h))]; h = y1 - y0
        a, b = np.array(rgb(top), float), np.array(rgb(bottom), float); t = np.linspace(0, 1, h)[:, None]
        arr = np.repeat(np.round(a + (b - a) * t).astype(np.uint8)[:, None], x1 - x0, 1); self.im.paste(Image.fromarray(arr), (x0, y0)); return self

    def rays(self, cx, cy, n, c, box=None, a0=0.0):
        """放射光条。"""
        R = 2 * max(self.w, self.h); lay = Image.new('L', self.im.size); d = ImageDraw.Draw(lay)
        for i in range(n):
            a, b = a0 + math.tau * i / n, a0 + math.tau * (i + 0.5) / n
            d.polygon([(cx * S, cy * S), ((cx + R * math.cos(a)) * S, (cy + R * math.sin(a)) * S), ((cx + R * math.cos(b)) * S, (cy + R * math.sin(b)) * S)], 255)
        if box:
            m = Image.new('L', self.im.size); ImageDraw.Draw(m).rectangle([q * S for q in box], 255); lay = ImageChops.multiply(lay, m)
        self.im.paste(Image.new('RGB', self.im.size, c), (0, 0), lay); return self

    def dots(self, x0, y0, x1, y1, step, r0, r1, c, axis='y'):
        """网点渐变。"""
        j = 0; y = y0
        while y <= y1:
            x = x0 + (step / 2 if j % 2 else 0)
            while x <= x1:
                t = (y - y0) / max(1, y1 - y0) if axis == 'y' else (x - x0) / max(1, x1 - x0); r = r0 + (r1 - r0) * t
                if r > 0.3: self.oval(x, y, r, fill=c)
                x += step
            y += step * 0.5; j += 1
        return self

    def stripes(self, x0, y0, x1, y1, w, c, slope=1.0, r=0):
        lay = Image.new('L', self.im.size); d = ImageDraw.Draw(lay); h = y1 - y0; x = x0 - h * abs(slope) - w * 2
        while x < x1 + h * abs(slope):
            d.polygon([((x) * S, y1 * S), ((x + w) * S, y1 * S), ((x + w + h * slope) * S, y0 * S), ((x + h * slope) * S, y0 * S)], 255); x += w * 2
        m = Image.new('L', self.im.size); ImageDraw.Draw(m).rounded_rectangle([x0 * S, y0 * S, x1 * S - 1, y1 * S - 1], r * S, 255)
        self.im.paste(Image.new('RGB', self.im.size, c), (0, 0), ImageChops.multiply(lay, m)); return self

    def star(self, cx, cy, n, r0, r1, c, a0=-math.pi / 2):
        return self.poly([(cx + (r0 if i % 2 == 0 else r1) * math.cos(a0 + math.pi * i / n), cy + (r0 if i % 2 == 0 else r1) * math.sin(a0 + math.pi * i / n)) for i in range(2 * n)], c)

    def heart(self, cx, cy, s, c):
        pts = [(cx + s * 16 * math.sin(t) ** 3 / 17, cy - s * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 17) for t in np.linspace(0, math.tau, 40)]
        return self.poly(pts, c)

    def cursor(self, x, y, s, fill='#FFFFFF', line='#17142A'):
        p = [(0, 0), (0, 16.5), (4, 12.8), (6.8, 19), (9.6, 17.8), (6.9, 11.8), (12, 11.6)]; q = [(x + a * s, y + b * s) for a, b in p]
        self.poly(q, fill); self.line(q + [q[0], q[1]], line, max(1, 1.2 * s)); return self

    def done(self, k=1.0): return self.im.resize((round(self.w * k), round(self.h * k)), Image.LANCZOS)


def rgb(h): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


class Atlas:
    """货架式排图集：add 放图块，layout 排好位置，rect(name) 给 UV 矩形（v 朝上，内缩半像素），边缘外扩防渗色。
    另留一块色卡：swatch('#RRGGBB') 返回一个纯色 UV，零碎的小颜色都走它，不用为每种颜色开一个材质。"""

    def __init__(self, name, w, h, pad=4, bg='#808080'):
        self.name, self.w, self.h, self.pad, self.bg = name, w, h, pad, bg; self.items, self.r, self.at, self.sw = [], {}, {}, {}
        self.add('_sw', Image.new('RGB', (128, 64), bg))

    def add(self, key, cell): self.items.append((key, cell.done() if isinstance(cell, Cell) else cell)); return self

    def layout(self):
        """从高到矮一块块放，每次挑高度最贴合的空矩形，放完把剩下的右边和下边切成两块新的空矩形。"""
        free, p = [(0, 0, self.w, self.h)], self.pad
        for key, c in sorted(self.items, key=lambda q: (-q[1].height, -q[1].width, q[0])):
            w, h = c.width + 2 * p, c.height + 2 * p; ok = [f for f in free if f[2] >= w and f[3] >= h]
            if not ok: raise SystemExit(f'图集 {self.name} 放不下 {key}')
            f = x, y, fw, fh = min(ok, key=lambda f: (f[3] - h, f[1], f[0])); free.remove(f); free += [(x + w, y, fw - w, h), (x, y + h, fw, fh - h)]; self.at[key] = (x, y)
            self.r[key] = ((x + p + 0.5) / self.w, 1 - (y + p + c.height - 0.5) / self.h, (x + p + c.width - 0.5) / self.w, 1 - (y + p + 0.5) / self.h)
        return self

    def write(self, folder):
        im = Image.new('RGB', (self.w, self.h), self.bg); p = self.pad
        for key, c in self.items:
            if key == '_sw':
                d = ImageDraw.Draw(c)
                for h, i in self.sw.items(): d.rectangle([i % 8 * 16, i // 8 * 16, i % 8 * 16 + 15, i // 8 * 16 + 15], h)
            a = np.pad(np.array(c), ((p, p), (p, p), (0, 0)), mode='edge'); im.paste(Image.fromarray(a), self.at[key])
        save(im, Path(folder) / f'{self.name}.png'); return self

    def swatch(self, h):
        i = self.sw.setdefault(h, len(self.sw)); assert i < 32, '色卡满了'
        x, y = self.at['_sw']; return ((x + self.pad + i % 8 * 16 + 8) / self.w, 1 - (y + self.pad + i // 8 * 16 + 8) / self.h)

    def rect(self, k): return self.r[k]

    def sub(self, k, x0, y0, x1, y1):
        """图块里的一小块（0–1，y 朝下，和画的时候一致）。"""
        u0, v0, u1, v1 = self.r[k]; return (u0 + (u1 - u0) * x0, v1 - (v1 - v0) * y1, u0 + (u1 - u0) * x1, v1 - (v1 - v0) * y0)


def save(im, path):
    """颜色少的图压成 256 色索引 PNG，省体积。"""
    q = im.quantize(256, Image.MEDIANCUT, dither=Image.NONE)
    err = np.abs(np.asarray(q.convert('RGB'), int) - np.asarray(im, int)).max()
    (q if err <= 26 else im).save(path, optimize=True)


def grad_tex(folder):
    """所有纯色主体共用的竖向渐变：上白下淡紫，乘在颜色上，让大面不死板。"""
    a = np.zeros((256, 16, 3)); top, mid, bot = np.array((255, 255, 255.0)), np.array((250, 247, 253.0)), np.array((214, 200, 236.0))
    for y in range(256):
        t = y / 255; a[y] = top + (mid - top) * min(1, t / 0.45) if t < 0.45 else mid + (bot - mid) * ((t - 0.45) / 0.55) ** 1.3
    Image.fromarray(np.round(a).astype(np.uint8)).save(Path(folder) / 'grad.png', optimize=True)


INK, PINK, PALE = '#1B1730', '#FF4D6D', '#C9D2EA'


# ---------------------------------------------------------------- 水军型
def spam_ghost():
    A = Atlas('spam_ghost', 1024, 512)
    c = Cell(208, 208, '#AEB9D8'); c.grad('#B9C4E2', '#98A5CB'); c.oval(104, 85, 41, fill='#FBFCFF'); c.oval(104, 206, 74, 67, '#FBFCFF'); A.add('face', c)
    c = Cell(256, 168, '#FFFFFF'); c.rect(8, 8, 248, 160, None, 16, PINK, 6); c.text(128, 80, '+1', 118, PINK, kind='cn'); A.add('sign', c)
    c = Cell(480, 276, '#FFFFFF'); c.rect(20, 18, 100, 98, '#C9D2EA', 40); c.oval(60, 48, 14, fill='#FFFFFF'); c.oval(60, 95, 28, 24, '#FFFFFF')
    c.text(116, 42, '匿名用户 ×8', 27, '#7B86A8', 'lm'); c.text(116, 80, '刚刚 · 来自同一台设备', 18, '#A9B2CC', 'lm')
    for y in (146, 214): c.text(22, y, '楼上说得对！', 50, INK, 'lm'); c.text(458, y, '+1', 42, PINK, 'rm')
    c.line([(20, 180), (460, 180)], '#E4E9F6', 3); c.text(22, 256, '以上评论均为真实用户', 15, '#A9B2CC', 'lm'); A.add('bubble', c)
    return A.layout()


# ---------------------------------------------------------------- 钓鱼型
def phish_lure():
    A = Atlas('phish_lure', 1024, 512)

    def wrap(w, h, seed):
        c = Cell(w, h, '#FF4F92'); c.stripes(0, 0, w, h, 26, '#FF69A5', 1.0)
        for j in range(int(h / 62) + 1):
            for i in range(int(w / 78) + 1):
                x, y = i * 78 + (39 if j % 2 else 0) + 14, j * 62 + 26; k = (i + j * 2) % 3
                if k == 0: c.heart(x, y, 12, '#FFD9E8')
                elif k == 1: c.star(x, y, 5, 13, 5.6, '#FFE27A')
                else: c.text(x, y - 2, '@', 27, '#FFD9E8', kind='mono')
        return c
    A.add('wall', wrap(468, 280, 1)); A.add('lid', wrap(468, 108, 2))
    c = Cell(480, 336, '#FFFFFF'); c.rect(0, 0, 480, 66, '#3A1B52'); c.text(22, 32, '好友申请', 33, '#FFFFFF', 'lm')
    c.rect(422, 18, 454, 50, '#FF4F92', 8); c.line([(430, 26), (446, 42)], '#FFFFFF', 4); c.line([(446, 26), (430, 42)], '#FFFFFF', 4)
    c.oval(82, 146, 50, fill='#FFC9DC'); c.oval(82, 132, 21, fill='#5B2A4E'); c.d.pieslice([(82 - 50) * S, (146 - 50) * S, (82 + 50) * S, (146 + 50) * S], 25, 155, '#FF8FB8')
    c.oval(82, 136, 17, fill='#FFE8D6'); c.d.pieslice([(82 - 23) * S, (128 - 23) * S, (82 + 23) * S, (128 + 23) * S], 180, 360, '#5B2A4E'); c.oval(75, 137, 2.5, fill='#5B2A4E'); c.oval(89, 137, 2.5, fill='#5B2A4E')
    c.oval(118, 182, 11, fill='#38D27A', line='#FFFFFF', lw=3)
    c.text(152, 118, '想认识你 ♡', 34, '#3A1B52', 'lm'); c.text(152, 164, '在吗？加个好友呗', 24, '#8E7AA3', 'lm'); c.text(152, 194, '距离你 0 米', 19, '#FF4F92', 'lm')
    c.rect(24, 224, 344, 312, '#FFC52E', 20); c.rect(24, 224, 344, 304, '#FFD95C', 20); c.text(184, 262, '立即同意', 46, '#6B2A00'); c.rect(372, 262, 440, 290, '#ECE8F2', 8); c.text(406, 275, '拒绝', 14, '#B5ACC4'); A.add('card', c)
    c = Cell(152, 152, '#FF2F4F'); c.text(76, 68, '1', 112, '#FFFFFF'); A.add('badge', c)
    c = Cell(240, 156, '#FFF3D6'); c.rect(6, 6, 234, 150, None, 12, '#E09A1E', 4); c.text(120, 44, 'TO：你', 34, '#7A3B00'); c.text(120, 88, '绝对不是陷阱', 29, '#D92F6B'); c.text(120, 123, '拆开有惊喜 · 不退不换', 16, '#A8752E'); A.add('tag', c)
    return A.layout()


# ---------------------------------------------------------------- 幻觉型
def mirage():
    A = Atlas('mirage', 512, 512)
    for k, a, b, col in (('t0', '鸭子', '99.3%', '#7B4DF0'), ('t1', '猫', '99.3%', '#E0379B'), ('t2', '草莓有 2 个 r', '', '#129C93'), ('t3', '来源：我编的', '[1]', '#5A3BC2')):
        c = Cell(240, 84, '#FFFFFF'); c.rect(0, 0, 240, 84, col); c.rect(5, 5, 235, 79, None, 6, '#FFFFFF', 3)
        if b: c.fit(18, 40, a, 36, 118, '#FFFFFF', 'lm'); c.fit(224, 40, b, 33, 96, '#FFF3A8', 'rm')
        else: c.fit(120, 40, a, 36, 208, '#FFFFFF')
        A.add(k, c)
    c = Cell(224, 224, '#FFFFFF'); c.oval(112, 112, 108, fill='#5A2FD6'); c.oval(112, 112, 92, fill='#8C63FF'); 
    for i in range(18):
        a = math.tau * i / 18; c.line([(112 + 52 * math.cos(a), 112 + 52 * math.sin(a)), (112 + 88 * math.cos(a + 0.12), 112 + 88 * math.sin(a + 0.12))], '#B79BFF', 5)
    pts = [(112 + (6 + 40 * t) * math.cos(t * 13.5), 112 + (6 + 40 * t) * math.sin(t * 13.5)) for t in np.linspace(0, 1, 90)]
    c.oval(112, 112, 52, fill='#1C0F45'); c.line(pts, '#7CFFF0', 8); c.oval(80, 74, 17, fill='#FFFFFF'); c.oval(146, 150, 8, fill='#FFFFFF'); A.add('iris', c)
    return A.layout()


# ---------------------------------------------------------------- 弹窗型
def popup():
    A = Atlas('popup', 2048, 1024); W, H = 960, 600

    def chrome(w, h, title, bar, bar2, k):
        c = Cell(w, h, '#FFF7E8'); c.grad(bar2, bar, (0, 0, w, int(66 * k))); c.rect(0, int(62 * k), w, int(66 * k), INK)
        c.text(20 * k, 31 * k, title, 34 * k, '#FFFFFF', 'lm', stroke=0); s = 13 * k; x = w - 24 * k; y = 31 * k
        c.rect(x - s, y - s, x + s, y + s, '#FFFFFF', 3 * k); q = 3.4 * k; c.line([(x - q, y - q), (x + q, y + q)], '#E23B4E', 2.2 * k); c.line([(x + q, y - q), (x - q, y + q)], '#E23B4E', 2.2 * k); return c
    c = chrome(W, H, '恭喜中奖！！', '#FF6A1F', '#FF9A3D', 1.25)
    c.rect(0, 82, W, H, '#FFCB2E'); c.rays(W / 2, 330, 22, '#FFE07A', (0, 83, W, H)); c.dots(0, 470, W, H, 18, 0, 6.5, '#FFB01F')
    A.add('front', c)
    c = chrome(500, 312, '一刀 999 级', '#7A3FF2', '#A06BFF', 0.9); c.rect(0, 60, 500, 312, '#2B1650'); c.rays(250, 190, 16, '#3E2272', (0, 60, 500, 312)); c.text(250, 150, '是兄弟就来砍我', 52, '#FFE14A', stroke=4, sfill='#7A1230'); c.rect(130, 208, 370, 280, '#FF3D4E', 16); c.text(250, 242, '开始游戏', 40); A.add('w1', c)
    c = chrome(500, 312, '附近有人想认识你', '#F0338A', '#FF6FB4', 0.9); c.rect(0, 60, 500, 312, '#FFE3F0')
    for i, x in enumerate((100, 250, 400)): c.oval(x, 148, 54, fill=('#FFB3D3', '#FFC98A', '#B9A6FF')[i]); c.heart(x, 150, 30, '#FFFFFF')
    c.rect(100, 226, 400, 288, '#F0338A', 14); c.text(250, 255, '她们都不存在', 34); A.add('w2', c)
    c = chrome(500, 312, '你的电脑有 9999 个风险', '#1D8BE8', '#4DB2FF', 0.9); c.rect(0, 60, 500, 312, '#E6F4FF'); c.poly([(120, 92), (206, 240), (34, 240)], '#FFC21F'); c.rect(112, 134, 128, 196, INK, 6); c.oval(120, 216, 9, fill=INK); c.text(336, 130, '立即清理', 50, '#D42B3C'); c.rect(226, 176, 456, 204, '#C9DDF0', 14); c.rect(226, 176, 448, 204, '#D42B3C', 14); c.text(336, 244, '其实是它自己', 26, '#5C7C9C'); A.add('w3', c)
    c = chrome(500, 312, '限时 0 元', '#12A86B', '#3FCE8D', 0.9); c.rect(0, 60, 500, 312, '#E9FFF2'); c.star(150, 186, 14, 112, 84, '#FF3D4E'); c.text(150, 180, '0 元', 66, '#FFFFFF'); c.text(366, 140, '另付运费', 40, '#0E6B47'); c.text(366, 204, '¥999', 68, '#0E6B47'); c.text(366, 264, '仅剩 00:00:01', 26, '#FF3D4E'); A.add('w4', c)
    c = Cell(500, 312, '#2A2140'); c.rect(10, 10, 490, 302, None, 18, '#5B4A86', 5); c.arc(130, 158, 76, 76, -90, 180, '#FFD23F', 16); c.arc(130, 158, 76, 76, 180, 270, '#4A3B70', 16); c.text(130, 152, '5', 84, '#FFD23F'); c.text(348, 116, '秒后可关闭', 46, '#FFFFFF'); c.text(348, 172, '（其实不能）', 32, '#9A89C8'); c.rect(248, 214, 448, 262, '#4A3B70', 10); c.text(348, 236, '跳过广告 ×', 28, '#8D7CB8'); A.add('back', c)
    c = Cell(420, 110, '#E8263C'); c.grad('#FF5A4A', '#E8263C'); c.rect(0, 92, 420, 110, '#A5122B'); c.text(210, 47, '立即领取', 68, '#FFF6C9'); A.add('button', c)
    c = Cell(200, 72, '#FFF27A'); c.rect(4, 4, 196, 68, None, 8, '#E0A800', 3); c.text(88, 33, '关闭在这', 33, '#7A4A00'); c.poly([(166, 22), (188, 35), (166, 48)], '#E23B4E'); A.add('note', c)
    return A.layout()


# ---------------------------------------------------------------- 验证型
def captcha():
    A = Atlas('captcha', 1024, 1024)
    c = Cell(640, 142, '#3E7BF2'); c.grad('#5B93FF', '#366FE6'); c.text(24, 30, '请选择所有包含', 27, '#DDE8FF', 'lm'); c.text(24, 80, '红绿灯', 52, '#FFFFFF', 'lm'); c.text(24, 124, '的图块，全部选完前不能离开', 19, '#DDE8FF', 'lm'); A.add('header', c)
    c = Cell(640, 76, '#FFFFFF'); c.arc(44, 38, 17, 17, 40, 330, '#7C8AAE', 5); c.poly([(52, 18), (68, 28), (52, 36)], '#7C8AAE')
    c.arc(104, 40, 17, 17, 180, 360, '#7C8AAE', 5); c.rect(84, 38, 94, 56, '#7C8AAE', 3); c.rect(114, 38, 124, 56, '#7C8AAE', 3); c.oval(164, 38, 18, line='#7C8AAE', lw=5); c.rect(161, 34, 167, 48, '#7C8AAE'); c.oval(164, 28, 3.6, fill='#7C8AAE')
    c.rect(448, 10, 626, 66, '#3E7BF2', 8); c.text(537, 36, '验证', 38); A.add('footer', c)
    # 九宫格背景：一整张街景切成九块
    c = Cell(600, 600, '#BFE3FF'); c.grad('#A9D8FF', '#E6F5FF', (0, 0, 600, 330)); c.oval(110, 92, 60, 26, '#FFFFFF'); c.oval(160, 78, 50, 30, '#FFFFFF'); c.oval(470, 128, 66, 24, '#FFFFFF'); c.oval(430, 112, 40, 26, '#FFFFFF')
    for x, w, h, col, win in ((0, 118, 210, '#F6C6B4', '#FFEFE6'), (118, 96, 290, '#C9B8EE', '#F1EBFF'), (236, 130, 170, '#FFE1A0', '#FFF6DC'), (384, 96, 260, '#A9D9C4', '#E6FAF0'), (480, 120, 200, '#F3B3C8', '#FFE8F0')):
        c.rect(x, 400 - h, x + w, 400, col)
        for i in range(int(w / 34)):
            for j in range(int(h / 44)): c.rect(x + 10 + i * 34, 400 - h + 14 + j * 44, x + 30 + i * 34, 400 - h + 40 + j * 44, win, 3)
    c.rect(0, 392, 600, 424, '#7FCB8E'); c.rect(0, 420, 600, 600, '#8089A6'); c.rect(0, 420, 600, 430, '#C6CDE0')
    for i in range(7): c.poly([(20 + i * 90, 470), (74 + i * 90, 470), (60 + i * 94 - 24, 590), (-12 + i * 94, 590)], '#F2F4FA')
    im = c.done()
    for j in range(3):
        for i in range(3): A.add(f'bg{j * 3 + i + 1}', im.crop((i * 200, j * 200, i * 200 + 200, j * 200 + 200)))
    c = Cell(200, 200, '#3F7BF2'); c.stripes(0, 0, 200, 200, 14, '#4C88F8'); c.rect(14, 14, 186, 186, None, 16, '#A9CBFF', 7); c.text(100, 92, '?', 132, '#FFFFFF'); A.add('flip', c)
    c = Cell(480, 120, '#FFFFFF'); c.rect(4, 4, 476, 116, None, 12, '#C3CDE4', 5); c.rect(26, 28, 90, 92, '#FFFFFF', 8, '#7C8AAE', 5); c.line([(38, 58), (56, 78), (96, 20)], '#27B864', 13); c.text(112, 52, '我不是机器人', 47, '#2A3558', 'lm'); c.text(112, 93, '隐私 · 条款 · 救命', 18, '#A3AECB', 'lm'); A.add('bib', c)
    c = Cell(360, 230, '#DCE6FA'); c.rect(8, 8, 352, 222, None, 14, '#8EA3D6', 5); c.text(180, 52, '机器人 9000 号', 40, '#33488A'); c.text(180, 100, '（请勿告诉任何人）', 27, '#5B73B8')
    for i, w in enumerate((3, 6, 2, 8, 3, 3, 7, 2, 5, 3, 8, 2, 4, 6, 3, 2, 7, 3)): c.rect(50 + i * 14.6, 132, 50 + i * 14.6 + w, 176, '#33488A')
    c.text(180, 196, '出厂合格', 22, '#5B73B8'); A.add('label', c)
    c = Cell(176, 176, '#101838'); px = ['..111111..', '.11111111.', '1111221111', '1112222111', '1112332111', '1112332111', '1112222111', '1111221111', '.11111111.', '..111111..']
    for j, r in enumerate(px):
        for i, k in enumerate(r):
            if k != '.': c.rect(8 + i * 16, 8 + j * 16, 8 + i * 16 + 15, 8 + j * 16 + 15, {'1': '#58E2FF', '2': '#1D6BE0', '3': '#FFFFFF'}[k])
    A.add('pixel', c)
    c = Cell(160, 160, '#141B36'); c.oval(80, 34, 15, fill='#3CF08A'); c.line([(80, 52), (78, 92)], '#3CF08A', 17); c.line([(80, 60), (50, 78), (42, 96)], '#3CF08A', 10); c.line([(80, 60), (106, 80), (118, 74)], '#3CF08A', 10); c.line([(78, 92), (56, 118), (44, 142)], '#3CF08A', 12); c.line([(78, 92), (98, 114), (104, 144)], '#3CF08A', 12); A.add('walk', c)
    return A.layout()


# ---------------------------------------------------------------- 缓冲型
def buffer():
    A = Atlas('buffer', 512, 512)
    c = Cell(480, 172, '#12343A'); c.rect(6, 6, 474, 166, None, 26, '#7DF5CF', 6); c.text(30, 52, '加载中…', 46, '#D8FFF0', 'lm'); c.text(450, 52, '99%', 54, '#FFF27A', 'rm'); c.rect(28, 94, 452, 142, '#1E5257', 24); c.rect(28, 94, 438, 142, '#59F0B8', 24); c.stripes(28, 94, 438, 142, 17, '#8CFFD6', 0.8, r=24); A.add('bar', c)
    c = Cell(300, 210, '#F2FFF9'); c.rect(8, 8, 292, 202, None, 18, '#2FA796', 6); c.text(150, 52, '请勿关闭电源', 37, '#1E6B66'); c.text(150, 106, '已等待', 25, '#5AA79E'); c.text(150, 152, '3 小时 59 分', 38, '#E8703A'); A.add('patch', c)
    return A.layout()


# ================================================================ 头目的图集
def dotmatrix(gw, gh, px, lines, off='#3B2333', bg='#1A1024'):
    """LED 点阵屏：先在 gw×gh 的小格子上不抗锯齿写字，再一格一格点成圆灯。"""
    lit = Image.new('L', (gw, gh)); col = Image.new('RGB', (gw, gh)); f = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
    for s, x, y, size, kind, c in lines:
        ft = font(size, 'mono') if kind == 'mono' else (ImageFont.truetype(f, size, index=2) if Path(f).exists() else font(size, 'cn'))
        lay = Image.new('L', (gw, gh)); q = ImageDraw.Draw(lay); q.fontmode = '1'; q.text((x, y), s, 255, ft, 'lm'); lit = ImageChops.lighter(lit, lay); col.paste(Image.new('RGB', (gw, gh), c), (0, 0), lay)
    c = Cell(gw * px, gh * px, bg); L, C = lit.load(), col.load()
    for j in range(gh):
        for i in range(gw):
            on = L[i, j] > 127; c.oval((i + 0.5) * px, (j + 0.5) * px, px * (0.47 if on else 0.28), fill='#%02X%02X%02X' % C[i, j] if on else off)
    return c


def smile(kind, w=380, h=450):
    """端在手里的面具：0–3 四种营业笑容，4–5 翻过来的真心。"""
    c = Cell(w, h, '#FFFDF6'); c.grad('#FFFFFF', '#EFE4F8'); x = w / 2; I = '#2B2150'; P = '#FF9FB4'
    if kind < 4:
        for s in (-1, 1): c.oval(x + s * 122, 262, 38, 25, P); [c.line([(x + s * 122 - 16 + i * 16, 254), (x + s * 122 - 22 + i * 16, 270)], '#FF7E9C', 4) for i in range(3)]
    if kind == 0:
        for s in (-1, 1): c.arc(x + s * 82, 196, 50, 46, 190, 350, I, 17)
        c.d.chord([(x - 102) * S, 190 * S, (x + 102) * S, 386 * S], 0, 180, I); c.d.chord([(x - 84) * S, 214 * S, (x + 84) * S, 366 * S], 0, 180, '#E8435F'); c.rect(x - 90, 290, x + 90, 314, '#FFFFFF', 5); c.oval(x, 356, 40, 17, '#FF8FA0')
    elif kind == 1:
        for s in (-1, 1): c.arc(x + s * 82, 176, 48, 34, 10, 170, I, 16); [c.line([(x + s * (82 + k * 34), 204 - abs(k) * 6), (x + s * (82 + k * 46), 222 - abs(k) * 8)], I, 7) for k in (-1, 0, 1)]
        c.arc(x, 270, 66, 62, 20, 160, I, 15); c.oval(x, 78, 16, fill='#FFB52E')
    elif kind == 2:
        for s in (-1, 1): c.oval(x + s * 82, 184, 33, 42, I); c.oval(x + s * 82 + 11, 168, 11, 14, '#FFFFFF'); c.arc(x + s * 82, 148, 50, 40, 210, 330, I, 9)
        c.rect(x - 108, 286, x + 108, 366, '#FFFFFF', 36, I, 13); [c.line([(x - 72 + i * 36, 292), (x - 72 + i * 36, 360)], I, 6) for i in range(5)]; c.line([(x - 100, 326), (x + 100, 326)], I, 6)
    elif kind == 3:
        c.arc(x - 82, 196, 50, 46, 190, 350, I, 17); c.star(x + 82, 184, 5, 54, 24, '#FF9A2E'); c.arc(x - 33, 296, 35, 34, 5, 175, I, 15); c.arc(x + 33, 296, 35, 34, 5, 175, I, 15); c.d.pieslice([(x - 26) * S, 318 * S, (x + 26) * S, 374 * S], 0, 180, '#E8435F')
    elif kind == 4:
        c.grad('#C9D3F2', '#8F9BD0')
        for s in (-1, 1): c.line([(x + s * 82 - 44, 176), (x + s * 82 + 44, 176)], I, 17); c.rect(x + s * 82 - 17, 184, x + s * 82 + 17, 366, '#5CB8FF', 15); c.rect(x + s * 82 - 8, 194, x + s * 82 - 1, 330, '#D6F0FF', 3)
        c.arc(x, 372, 58, 52, 200, 340, I, 15)
    else:
        c.grad('#C9D3F2', '#8F9BD0')
        for s in (-1, 1): c.line([(x + s * 124, 148), (x + s * 48, 186), (x + s * 124, 224)], I, 16)
        c.line([(x - 84 + i * 28, 330 + (12 if i % 2 else -12)) for i in range(7)], I, 14)
    c.rect(4, 4, w - 4, h - 4, None, 10, '#E3D6F1', 5); return c


def boss_queue():
    A = Atlas('boss_queue', 2048, 2048); I = '#33275E'
    A.add('led', dotmatrix(128, 64, 7, [('请', 3, 17, 25, 'cn', '#FFB347'), ('A0404', 28, 17, 25, 'mono', '#FFE96B'), ('号', 102, 17, 25, 'cn', '#FFB347'), ('到', 3, 46, 25, 'cn', '#FFB347'), ('∞', 28, 46, 24, 'cn', '#5DFFB8'), ('号窗口', 53, 46, 25, 'cn', '#FFB347')]))
    # 左手那张巨大的号票
    c = Cell(560, 840, '#FFFBEF'); c.rect(0, 0, 560, 118, '#FF9A2E'); c.text(280, 58, '云端服务大厅', 58, '#FFFFFF'); c.text(280, 168, '您的号码', 44, I); c.text(280, 296, 'A0404', 178, I, kind='mono'); c.rect(36, 398, 524, 404, '#D9CDB8')
    c.text(280, 450, '前面还有', 44, I); c.text(228, 556, '∞', 176, '#E8435F'); c.text(396, 566, '人', 70, I); c.text(280, 660, '预计等待：到下辈子', 34, '#8A7BB0')
    rnd = random.Random(44); x = 60
    while x < 494: w = rnd.choice((3, 5, 8, 11)); c.rect(x, 700, x + w, 772, I); x += w + rnd.choice((4, 6, 9))
    c.text(280, 804, '过号作废 · 请重新排队', 28, '#E8435F'); A.add('ticket', c.done(0.96))
    # 脸上那张大面具：裂了一道缝的标准微笑
    c = Cell(560, 660, '#FFFDF6'); c.grad('#FFFFFF', '#EADDF6')
    for s in (-1, 1): c.oval(280 + s * 178, 392, 54, 34, '#FF9FB4'); c.arc(280 + s * 120, 292, 78, 72, 192, 348, '#4A2A4E', 34)
    c.d.chord([112 * S, 262 * S, 448 * S, 588 * S], 0, 180, '#2B2150'); c.d.chord([134 * S, 296 * S, 426 * S, 562 * S], 0, 180, '#7A1D4A')
    for i in range(8):
        x0 = 146 + i * 33.6; top = 429; dep = 40 if i in (0, 7) else 52; c.rect(x0 + 1.5, top, x0 + 32, top + dep, '#FFFFFF', 6); dep2 = (74, 104, 122, 130, 130, 122, 104, 74)[i]
        if 1 <= i <= 6: c.rect(x0 + 1.5, top + dep + 5, x0 + 32, top + dep2 - 22, '#F1E6F7', 6)
    c.line([(388, 0), (366, 66), (398, 118), (372, 172), (392, 214)], '#6B5AA0', 7); c.line([(398, 118), (444, 146)], '#6B5AA0', 5); c.line([(372, 172), (340, 190)], '#6B5AA0', 4)
    c.rect(214, 96, 346, 176, '#E8435F', 10); c.text(280, 134, '微笑', 58, '#FFFFFF'); c.oval(280, 48, 15, fill='#FF9A2E'); A.add('face', c)
    for i in range(6): A.add(f'mask{i}', smile(i))
    c = Cell(400, 400, '#FFF6E2'); [c.oval(200, 200, r, line='#E3CFB4' if i % 3 else '#CDB3A0', lw=4) for i, r in enumerate(range(66, 200, 10))]; c.oval(200, 200, 62, fill='#C68E5A'); c.oval(200, 200, 48, fill='#3A2748'); A.add('roll', c)
    c = Cell(420, 210, '#FFFFFF'); c.rect(0, 0, 420, 62, '#34407A'); c.text(210, 30, '微笑服务标兵', 40, '#FFFFFF'); c.text(24, 104, '工号 0000', 44, I, 'lm'); c.text(24, 166, '满意度 100%', 38, '#E8435F', 'lm'); c.oval(354, 136, 46, fill='#FFC545'); c.arc(354, 130, 24, 24, 20, 160, I, 7); c.oval(338, 122, 5, fill=I); c.oval(370, 122, 5, fill=I); A.add('badge', c)
    c = Cell(300, 366, '#FFFBEF'); c.rect(0, 0, 300, 38, '#35C79B'); c.text(150, 116, '下一位', 38, '#6B5AA0'); c.text(150, 178, 'A0405', 84, I, kind='mono'); c.text(150, 248, '也不是您', 58, '#E8435F'); rnd = random.Random(405); x = 38
    while x < 258: w = rnd.choice((3, 5, 8)); c.rect(x, 294, x + w, 348, I); x += w + rnd.choice((4, 6, 9))
    A.add('stub', c)
    return A.layout()


def boss_index():
    A = Atlas('boss_index', 2048, 2048); I = '#3A2238'; G = '#F2C35B'
    # 鞘翅外面：烫金封面；里面：借阅记录环衬
    c = Cell(440, 980, '#176F78'); c.grad('#1C828A', '#125463'); [c.rect(10 + 9 * k, 10 + 9 * k, 430 - 9 * k, 970 - 9 * k, None, 40 - 6 * k, G, 5 if k == 0 else 2.5) for k in (0, 2)]
    for sx in (-1, 1):
        for sy in (-1, 1): cx, cy = 220 + sx * 172, 490 + sy * 442; c.poly([(cx, cy), (cx - sx * 74, cy), (cx, cy - sy * 74)], G); c.oval(cx - sx * 52, cy - sy * 52, 9, fill=G)
    c.oval(220, 330, 112, line=G, lw=7); c.oval(220, 330, 94, line=G, lw=3); c.oval(220, 356, 50, 62, G); c.oval(220, 288, 30, 24, G); c.line([(220, 300), (220, 418)], '#176F78', 5); c.line([(172, 338), (268, 338)], '#176F78', 4)
    for s in (-1, 1): c.line([(220 + s * 14, 270), (220 + s * 30, 240), (220 + s * 50, 246)], G, 6); [c.line([(220 + s * 46, y), (220 + s * 76, y + d), (220 + s * 80, y + d + 18)], G, 6) for y, d in ((330, -18), (358, 2), (386, 20))]
    c.text(220, 540, '目', 150, G); c.text(220, 700, '录', 150, G); c.rect(120, 800, 320, 806, G); c.text(220, 850, '全馆唯一', 38, G); A.add('cover', c.done(0.918))
    c = Cell(440, 980, '#F4E3C6'); [c.arc(70 + (i % 4) * 118, 60 + j * 74, 66, 44, 0, 180, ('#E6B98E', '#D99A8A', '#9FC4BE')[(i + j) % 3], 9) for j in range(13) for i in range(4)]
    c.rect(66, 250, 374, 760, '#FFF9EA', 10, '#B88A5A', 5); c.text(220, 300, '借阅记录', 50, I); c.rect(84, 336, 356, 342, '#C0392F')
    for i, (a, b, k) in enumerate((('4 月 1 日', '已还', 0), ('5 月 20 日', '未还', 1), ('6 月 9 日', '未还', 1), ('8 月 4 日', '逾期', 1), ('9 月 1 日', '逾期', 1), ('永远', '逾期', 1))): c.text(88, 384 + i * 62, a, 34, '#5A4568', 'lm'); c.text(352, 384 + i * 62, b, 34, '#C0392F' if k else '#2C8A5A', 'rm'); c.line([(84, 412 + i * 62), (356, 412 + i * 62)], '#E2D2B4', 3)
    A.add('endp', c.done(0.918))
    # 书页：两种索引页
    idx = (('昨天', '404'), ('答案', '缺页'), ('名字', '12'), ('再见', '7'), ('如果', '∞'), ('没关系', '88'), ('晚安', '23'), ('对不起', '1'), ('为什么', '0'), ('谢谢', '56'), ('其实', '31'), ('下次', '无'))
    for p in range(2):
        c = Cell(320, 860, '#FFF8E6'); c.grad('#FFFCF1', '#F6E8CC'); c.rect(14, 14, 306, 846, None, 6, '#D9A85A', 4); c.text(160, 70, ('索 引', '注 释')[p], 64, I); c.rect(38, 116, 282, 122, '#C0392F')
        if p == 0:
            for i, (a, b) in enumerate(idx): y = 172 + i * 54; c.text(36, y, a, 37, I, 'lm'); c.text(286, y, b, 35, '#C0392F', 'rm'); [c.oval(160 + q * 14, y + 8, 2.4, fill='#B79E86') for q in range(4)]
        else:
            c.rect(36, 150, 146, 262, '#C0392F', 8); c.text(91, 204, '静', 86, '#FFF3D0'); rnd = random.Random(9)
            for i in range(20): y = 162 + i * 33; x0 = 164 if y < 276 else 36; c.rect(x0, y, x0 + (286 - x0) * rnd.uniform(0.72, 1.0), y + 12, '#C9B29C' if i % 5 else '#E0906A', 5)
        A.add(f'page{p}', c)
    # 盾牌：巨大的索引卡
    c = Cell(500, 700, '#FFFDF2'); c.rect(0, 92, 500, 98, '#E04B4B'); [c.line([(0, 150 + i * 58), (500, 150 + i * 58)], '#A9C6E8', 3) for i in range(10)]; c.line([(76, 0), (76, 700)], '#F0A9A9', 3)
    c.text(92, 50, '索书号', 40, I, 'lm'); c.text(476, 50, 'I·404', 50, I, 'rm', kind='mono')
    for i, t in enumerate(('书名：', '没有归还的昨天', '著者：佚名', '馆藏：仅此一册')): c.text(92, 128 + i * 58, t, 40, I, 'lm')
    lay = Image.new('RGBA', (460 * S, 230 * S)); d = ImageDraw.Draw(lay); d.rounded_rectangle([8 * S, 8 * S, 452 * S, 222 * S], 16 * S, None, '#D6263A', 13 * S); d.text((230 * S, 110 * S), '禁止外借', '#D6263A', font(102 * S), 'mm'); lay = lay.rotate(13, Image.BICUBIC, True); c.im.paste(lay, (250 * S - lay.width // 2, 490 * S - lay.height // 2), lay)
    c.oval(250, 664, 17, fill='#5A3B4E'); A.add('shield', c)
    # 书脊
    sp = [('目录 上', '#1F8A8C'), ('目录 下', '#1F8A8C'), ('索引 A–Z', '#A8324A'), ('没说出口的话', '#34478F'), ('已读', '#C98A2B'), ('未读', '#6B4A9E'), ('注释的注释', '#A8324A'), ('安静', '#2C5E4A'), ('冷知识大全', '#34478F'), ('忘记归还', '#8A4B35'), ('勘误', '#C98A2B'), ('附录', '#1F8A8C')]
    def spine(i, kind):
        """书脊按书的摆法各画一种，字才不会被压扁或躺倒：sp 立着的书，竖排；sh 横放的书，横排（书顶在左）；sb 肩甲，厚一些的横排；sw 腿甲那种宽书脊；sf 护臂，宽书脊横排。"""
        t, col = sp[i]; W, L = {'sp': (110, 680), 'sh': (110, 680), 'sb': (146, 680), 'sw': (260, 460), 'sf': (220, 460)}[kind]; flat = kind in ('sh', 'sb', 'sf'); wide = kind in ('sw', 'sf'); c = Cell(L, W, col) if flat else Cell(W, L, col); dk = '#%02X%02X%02X' % tuple(int(q * 0.72) for q in rgb(col))
        def bar(a, b, q, w0=0, w1=W): c.rect(*((a, w0, b, w1) if flat else (w0, a, w1, b)), q)
        def P(l, w=W / 2): return (l, w) if flat else (w, l)
        bar(0, L, dk, 0, 14); bar(0, L, dk, W - 14, W)
        for a in ((18, 34, L - 41, L - 25) if wide else (34, 52, 610, 628)): bar(a, a + 7, G)
        e = 92 if wide else 120; bar(e, e + 6, G); bar(L - e - 6 - (0 if wide else 14), L - e - (0 if wide else 14), G); (ix, iy), num = P(67 if wide else 88), P(L - 66 if wide else 578)
        c.star(ix, iy, 5, 20, 9, G) if i % 3 == 0 else c.oval(ix, iy, 15, line=G, lw=5) if i % 3 == 1 else c.poly([(ix, iy - 18), (ix + 18, iy), (ix, iy + 18), (ix - 18, iy)], G); c.text(*num, str(i + 1).zfill(2), 36, G, kind='mono'); chars = [q for q in t if q != ' ']; n = len(chars); C = '#FFF1CF'
        if kind in ('sh', 'sb'): c.fit(333, W / 2 - 2, t, 74 if kind == 'sh' else 100, 396, C)
        elif kind == 'sp': st = min(76, 390 / n); [c.text(55, 333 + (j - (n - 1) / 2) * st, q if q != '–' else '|', min(66, st * 0.93), C) for j, q in enumerate(chars)]
        else:
            rows = ([t] if flat else chars) if n == 2 else [t[:3], t[3:]] if n == 5 else [t[:2], t[2:]]; px = min((L - 2 * e - 14 if flat else W - 40) / max(map(len, rows)), (W - 36 if flat else L - 2 * e - 14) / len(rows)) * 0.96
            for j, q in enumerate(rows): off = (j - (len(rows) - 1) / 2) * px * 1.04; c.text(*((L / 2, W / 2 + off) if flat else (W / 2, L / 2 + off)), q, px, C)
        im = c.done(0.7 if wide else 0.76 if kind == 'sb' else 0.8); A.add(f'{kind}{i}', im.transpose(Image.Transpose.ROTATE_270) if flat else im)
    for i in range(12): spine(i, 'sp')
    for i in (2, 3, 7): spine(i, 'sh')
    for i in (0, 2, 3, 4): spine(i, 'sb')
    for i in (5, 8, 9, 11): spine(i, 'sw')
    for i in (6, 10): spine(i, 'sf')
    # 小卡片、印章、抽屉标签
    for i, (a, b) in enumerate((('昨天', '借出：1 次'), ('答案', '此页已撕'), ('名字', '见「忘记」'))): c = Cell(320, 200, '#FFFDF2'); c.rect(0, 46, 320, 50, '#E04B4B'); [c.line([(0, 84 + k * 32), (320, 84 + k * 32)], '#A9C6E8', 3) for k in range(4)]; c.text(20, 98, a, 60, I, 'lm'); c.text(20, 164, b, 32, '#7A5A70', 'lm'); A.add(f'card{i}', c)
    c = Cell(200, 200, '#D6263A'); c.rect(12, 12, 188, 188, None, 14, '#FFE3D6', 8); c.text(100, 60, '逾', 76, '#FFF1E8'); c.text(100, 138, '期', 76, '#FFF1E8'); A.add('stamp', c)
    for i, t in enumerate(('A–C', 'D–F', '未读', '已读', '草稿', '遗忘', '注释', '脚注', '引文', '勘误', '附录', '嘘', '404')): c = Cell(200, 90, '#FFF6DC'); c.rect(4, 4, 196, 86, None, 4, '#B07A3A', 4); c.text(100, 43, t, 54, I); A.add(f'lb{i}', c)
    return A.layout()


def boss_compactor():
    A = Atlas('boss_compactor', 2048, 1024); I = '#1B2140'
    for s, k in ((1, 'eyeL'), (-1, 'eyeR')):  # 显像管里的绿色像素眼，眉头压低
        c = Cell(384, 320, '#124438'); c.rays(192, 180, 20, '#185547'); u = 20; X, Y = 32, 92; g = ['....########....', '..############..', '.##############.', '################', '################', '################', '################', '.##############.', '..############..', '....########....']
        for j, r in enumerate(g):
            for i, q in enumerate(r):
                if q == '#': c.rect(X + i * u, Y + j * u, X + i * u + u - 3, Y + j * u + u - 3, '#8CFFA6' if j > 6 else '#7CFF9B' if j > 3 else '#C8FFD2')
        for j in range(7):
            for i in range(5): c.rect(X + (5 + s + i) * u, Y + (3 + j) * u - 20, X + (5 + s + i) * u + u - 3, Y + (3 + j) * u + u - 23, '#0A2A22' if not (i in (0, 1) and j in (1, 2)) else '#FFFFFF')
        a, b = (52, 152) if s > 0 else (152, 52); c.poly([(0, 0), (384, 0), (384, b), (0, a)], '#124438'); c.line([(20, a - 22), (364, b - 22)], '#FFB52E', 30)
        [c.rect(0, y, 384, y + 2, '#0F3A30') for y in range(0, 320, 8)]; A.add(k, c)
    c = Cell(384, 300, '#20242F')
    for i, q in enumerate(('#F4F4F4', '#F2D43A', '#36C7C9', '#3BC256', '#D344B8', '#E2433C', '#2F55D4')): c.rect(i * 54.9, 0, i * 54.9 + 55, 206, q)
    c.rect(92, 92, 292, 150, '#11131C', 6); c.text(192, 120, '无信号', 46); c.rect(0, 206, 384, 300, '#1A1D2B'); c.text(192, 252, '请检查人生', 36, '#8FA0C8'); A.add('nosig', c)
    c = Cell(384, 300, '#1F6FD6'); c.text(24, 84, ':(', 104, '#FFFFFF', 'lm', 'mono'); c.text(24, 180, '你的电脑没有问题', 34, '#FFFFFF', 'lm'); c.text(24, 226, '有问题的是你', 34, '#FFFFFF', 'lm'); c.text(24, 270, '已收集 99%', 24, '#BFDcff'.upper(), 'lm'); A.add('sad', c)
    c = Cell(300, 240, '#101B2E'); [c.rect(20 + i * 44, 210 - h, 52 + i * 44, 210, q) for i, (h, q) in enumerate(((60, '#7CFF9B'), (110, '#7CFF9B'), (84, '#7CFF9B'), (150, '#FFB52E'), (130, '#FFB52E'), (180, '#FF5A4A')))]; c.text(16, 24, '压力', 28, '#D8FFE4', 'lm'); A.add('bars', c)
    ic = {'可回收物': '#2F7FE0', '厨余垃圾': '#35A865', '有害垃圾': '#E24B4B'}
    for i, (t, col) in enumerate(ic.items()):
        c = Cell(300, 300, '#FFFFFF'); c.rect(8, 8, 292, 292, col, 22)
        if i == 0:
            for k in range(3):
                a = -math.pi / 2 + k * math.tau / 3; p = lambda r, d: (150 + r * math.cos(a + d), 122 + r * math.sin(a + d)); c.line([p(66, 0.10), p(66, 0.55), p(62, 1.15)], '#FFFFFF', 22); q = p(62, 1.45); v = (math.cos(a + 1.4 + math.pi / 2), math.sin(a + 1.4 + math.pi / 2)); n = (-v[1], v[0]); c.poly([(q[0] + v[0] * 26, q[1] + v[1] * 26), (q[0] - v[0] * 14 + n[0] * 30, q[1] - v[1] * 14 + n[1] * 30), (q[0] - v[0] * 14 - n[0] * 30, q[1] - v[1] * 14 - n[1] * 30)], '#FFFFFF')
        elif i == 1: c.oval(150, 128, 58, 62, '#FFFFFF'); c.oval(196, 96, 32, fill=col); c.oval(204, 146, 26, fill=col); c.line([(150, 70), (164, 38)], '#FFFFFF', 11)
        else: c.rect(108, 66, 192, 190, '#FFFFFF', 12); c.rect(130, 44, 170, 70, '#FFFFFF', 5); c.poly([(158, 82), (124, 136), (148, 136), (140, 176), (178, 118), (153, 118)], col)
        c.text(150, 246, t, 56, '#FFFFFF'); A.add(f'bin{i}', c)
    c = Cell(560, 220, '#FFC22E'); c.rect(8, 8, 552, 212, None, 12, I, 8); c.text(280, 66, '额定压力', 54, I); c.text(280, 150, '∞ 吨', 94, I); A.add('plate', c)
    c = Cell(320, 300, '#FFFFFF'); c.rect(6, 6, 314, 294, None, 16, '#E2433C', 10); c.oval(160, 118, 80, line='#E2433C', lw=20); c.oval(160, 118, 34, 26, I); c.poly([(190, 118), (226, 92), (226, 144)], I); c.line([(106, 64), (214, 172)], '#E2433C', 20); c.text(160, 246, '禁止投喂', 58, I); A.add('warn', c)
    c = Cell(400, 160, '#E6DABD'); c.text(200, 52, '回收 07 号', 60, I); c.text(200, 116, '清空后无法还原', 38, '#C0392F'); A.add('no07', c)
    c = Cell(420, 160, '#D3C5A6'); [c.rect(12 + i * 40 + j * 7, 12 + j * 35, 46 + i * 40 + j * 7, 41 + j * 35, '#F6EEDA' if (i * 3 + j) % 7 else '#E2433C', 6) for j in range(4) for i in range(10 if j else 10) if 46 + i * 40 + j * 7 < 414]; A.add('keys', c)
    for k in range(3):  # 压成块的垃圾：揉皱的色条、易拉罐、按钮、删除线文件名
        rnd = random.Random(70 + k); c = Cell(256, 256, '#5C6B8C'); cols = ['#E2433C', '#F2D43A', '#36C7C9', '#F4F0E2', '#3E7BF2', '#35A865', '#D98FC0', '#8891A8', '#FF9A4D']
        for i in range(34):
            x, y, w, h = rnd.uniform(-20, 250), rnd.uniform(-20, 250), rnd.uniform(30, 96), rnd.uniform(16, 44); a = rnd.uniform(-0.5, 0.5); q = [(x + (u * w * math.cos(a) - v * h * math.sin(a)), y + (u * w * math.sin(a) + v * h * math.cos(a))) for u, v in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5))]; c.poly(q, cols[i % 9]); c.line(q + [q[0]], '#2A3050', 4)
        c.rect(60, 108, 206, 152, '#FFFFFF', 4, '#2A3050', 4); c.fit(133, 129, ('最终版.doc', '新建(47)', '真的最终.psd')[k], 25, 134, I); c.line([(68, 131), (198, 131)], '#E2433C', 4); A.add(f'junk{k}', c)
    c = Cell(200, 200, '#F6F1E2'); c.oval(100, 100, 92, fill='#FFFFFF', line=I, lw=9); c.arc(100, 100, 70, 70, 140, 300, '#35A865', 15); c.arc(100, 100, 70, 70, 300, 400, '#E2433C', 15); c.line([(100, 100), (146, 66)], '#E2433C', 10); c.oval(100, 100, 13, fill=I); c.text(100, 154, 'MPa', 28, I, kind='mono'); A.add('gauge', c)
    return A.layout()


def elite_loop():
    A = Atlas('elite_loop', 1024, 1024); B = '#17122F'
    lines = [[('while', '#FF7AC6'), (' (', '#C9C2F2'), ('true', '#FFB86B'), (') {', '#C9C2F2')], [('i', '#9BE8FF'), (' = ', '#C9C2F2'), ('i', '#9BE8FF'), (';', '#C9C2F2')], [('goto', '#FF7AC6'), (' start', '#C6FF3D'), (';', '#C9C2F2')], [('// TODO: ', '#8D84BD'), ('修好它', '#8D84BD')],
             [('return', '#FF7AC6'), (' 再来一次', '#C6FF3D'), (';', '#C9C2F2')], [('i++; i--;', '#9BE8FF')], [('重试 ', '#C9C2F2'), ('404/∞', '#FFB86B')], [('} ', '#C9C2F2'), ('// 永远到不了', '#8D84BD')]]
    for k, L in enumerate(lines):
        c = Cell(480, 104, B); c.rect(3, 3, 477, 101, None, 12, '#5B4BC4', 5); px = 50
        kinds = ['cn' if any(ord(q) > 0x2fff for q in t) else 'mono' for t, _ in L]
        while sum(font(px * S, q).getlength(t) for (t, _), q in zip(L, kinds)) > 436 * S: px -= 1
        w = sum(font(px * S, q).getlength(t) for (t, _), q in zip(L, kinds)) / S; x = 240 - w / 2
        for (t, col), q in zip(L, kinds): c.text(x, 50, t, px, col, 'lm', q); x += font(px * S, q).getlength(t) / S
        A.add(f'c{k}', c)
    c = Cell(480, 150, '#C6FF3D'); c.rect(6, 6, 474, 144, None, 14, B, 7); c.text(240, 70, 'break;', 104, B, kind='mono'); A.add('break', c)
    return A.layout()


def extra(folder, want=None):
    """横向或双向循环的贴图。"""
    F = Path(folder); I = '#33275E'
    if want in (None, 'boss_queue'):
        im = Image.new('RGB', (2048, 256)); T4 = [('A0404', 'mono', 122, 'num'), ('前面还有 99 人', 'cn', 62, 'wait'), ('请耐心等候', 'cn', 80, 'smile'), ('过号作废', 'cn', 74, 'bar')]
        for i, (t, k, px, w) in enumerate(T4):
            c = Cell(512, 256, '#FFFBF0'); c.rect(0, 0, 512, 22, '#FF9A2E'); c.rect(0, 240, 512, 256, '#35C79B')
            for y in range(34, 236, 22): c.rect(0, y, 4, y + 12, '#C9B8A6'); c.rect(508, y, 512, y + 12, '#C9B8A6')
            if w == 'num': c.text(256, 146, t, px, I, kind=k); c.text(256, 54, '排队号', 34, '#E8435F'); c.rect(60, 212, 452, 218, I)
            elif w == 'wait': c.text(256, 108, t, px, I); c.rect(70, 170, 442, 196, '#EADFCF', 13); c.rect(70, 170, 96, 196, '#FF9A2E', 13)
            elif w == 'smile': c.text(298, 134, t, 66, I); c.oval(78, 134, 48, fill='#FFC545'); c.arc(78, 130, 25, 25, 20, 160, I, 8); c.oval(62, 122, 6, fill=I); c.oval(94, 122, 6, fill=I)
            else:
                rnd = random.Random(5); x = 60
                while x < 440: q = rnd.choice((4, 6, 10, 14)); c.rect(x, 44, x + q, 130, I); x += q + rnd.choice((6, 8, 11))
                c.text(256, 184, t, px, '#E8435F')
            im.paste(c.done(), (i * 512, 0))
        save(im, F / 'boss_queue_strip.png')
    if want in (None, 'boss_index'):  # 手绘木纹，可循环
        c = Cell(512, 512, '#F4E6DE'); rnd = random.Random(3)
        for p in range(4):
            x0 = p * 128; base = ('#FFF4EC', '#F0DDD4', '#F8E9E0', '#EAD6CE')[p]; c.rect(x0, 0, x0 + 128, 512, base)
            for k in range(6):
                x = x0 + 14 + k * 19 + rnd.uniform(-4, 4); a = rnd.uniform(2, 6); f = rnd.choice((1, 2)); ph = rnd.uniform(0, 6.28); c.line([(x + a * math.sin(math.tau * f * y / 512 + ph), y) for y in range(-8, 521, 8)], ('#D9BDB4', '#E3CBC2')[k % 2], rnd.uniform(2.0, 4.5))
            y = rnd.uniform(90, 420); c.oval(x0 + 64, y, 15, 30, '#D3B2AA'); c.oval(x0 + 64, y, 8, 17, '#C09A95'); c.rect(x0, 0, x0 + 4, 512, '#B08D90')
        save(c.done(), F / 'boss_index_wood.png')
    if want in (None, 'boss_compactor'):
        c = Cell(256, 256, '#FFC22E')
        for i in range(-3, 4): c.poly([(i * 128, 256), (i * 128 + 64, 256), (i * 128 + 320, 0), (i * 128 + 256, 0)], '#232845')
        save(c.done(), F / 'boss_compactor_hazard.png')
