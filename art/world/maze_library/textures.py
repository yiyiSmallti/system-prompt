"""静默书库：全部贴图都在这里画出来（PIL 超采样绘制，随机种子固定，无外部图片）。

make_all(outdir) 写出 tex/*.png，并返回建模要用的图集信息（书脊的矩形、装饰条的 V 区间、各小图的 UV）。
"""
import math, random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

SERIF = '/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc'
SANS = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
SERIF_R = '/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc'
_fonts = {}

def font(path, size, bold=True):
    k = (path, size)
    if k not in _fonts:
        for i in range(10):
            f = ImageFont.truetype(path, size, index=i)
            if f.getname()[0].endswith('SC'): break
        _fonts[k] = f
    return _fonts[k]

def h(c):
    c = c.lstrip('#'); return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
def mix(a, b, t): return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))
INKY = (30, 14, 28)          # 暗部往酒红紫里压，不用纯黑
WARM = (255, 244, 220)
def lite(c, t): return mix(c, WARM, t)
def dark(c, t): return mix(c, INKY, t)

GOLD = h('#D2A94E'); GOLD_L = h('#F2D88E'); GOLD_D = h('#8E6428')
MUM = h('#C4622D'); MUM_L = h('#EE8E4E'); MUM_D = h('#8E3F22')
CREAM = h('#F3E6CB'); PAPER = h('#FBF1DC')
WALNUT = h('#7E5036'); WALNUT_L = h('#A87350'); WALNUT_D = h('#52311F')
WINE = h('#6E2738'); WINE_D = h('#431826'); INK = h('#2C3D62'); INK_D = h('#1D2845'); INK_L = h('#4C6491')
GREEN = h('#2F7A5A')


class Cv:
    """超采样画布：按最终像素坐标画，内部放大 ss 倍。"""
    def __init__(self, w, hh, bg=(0, 0, 0), ss=2, mode='RGB'):
        self.w, self.h, self.ss = w, hh, ss
        self.im = Image.new(mode, (w * ss, hh * ss), bg); self.d = ImageDraw.Draw(self.im)
    def _p(self, pts): return [(x * self.ss, y * self.ss) for x, y in pts]
    def rect(self, x0, y0, x1, y1, c):
        s = self.ss
        if x1 <= x0 or y1 <= y0: return
        self.d.rectangle([round(x0 * s), round(y0 * s), max(round(x0 * s), round(x1 * s) - 1), max(round(y0 * s), round(y1 * s) - 1)], fill=c)
    def rrect(self, x0, y0, x1, y1, r, c, corners=(True, True, True, True)):
        s = self.ss; self.d.rounded_rectangle([x0 * s, y0 * s, x1 * s - 1, y1 * s - 1], r * s, fill=c, corners=corners)
    def frame(self, x0, y0, x1, y1, w, c):
        self.rect(x0, y0, x1, y0 + w, c); self.rect(x0, y1 - w, x1, y1, c); self.rect(x0, y0, x0 + w, y1, c); self.rect(x1 - w, y0, x1, y1, c)
    def poly(self, pts, c): self.d.polygon(self._p(pts), fill=c)
    def line(self, pts, w, c): self.d.line(self._p(pts), fill=c, width=max(1, round(w * self.ss)), joint='curve')
    def ell(self, cx, cy, rx, ry, c): s = self.ss; self.d.ellipse([(cx - rx) * s, (cy - ry) * s, (cx + rx) * s, (cy + ry) * s], fill=c)
    def arc(self, cx, cy, rx, ry, a0, a1, w, c): s = self.ss; self.d.arc([(cx - rx) * s, (cy - ry) * s, (cx + rx) * s, (cy + ry) * s], a0, a1, fill=c, width=max(1, round(w * s)))
    def vgrad(self, x0, y0, x1, y1, c0, c1):
        s = self.ss; n = max(1, round((y1 - y0) * s))
        for i in range(n):
            y = round(y0 * s) + i; self.d.line([(round(x0 * s), y), (round(x1 * s) - 1, y)], fill=mix(c0, c1, i / max(1, n - 1)))
    def hgrad(self, x0, y0, x1, y1, stops):
        s = self.ss; n = max(1, round((x1 - x0) * s))
        for i in range(n):
            t = i / max(1, n - 1)
            for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
                if t <= t1 or t1 == stops[-1][0]:
                    c = mix(c0, c1, min(1, max(0, (t - t0) / max(1e-6, t1 - t0)))); break
            x = round(x0 * s) + i; self.d.line([(x, round(y0 * s)), (x, round(y1 * s) - 1)], fill=c)
    def text(self, cx, cy, t, size, c, path=SERIF, anchor='mm'):
        self.d.text((cx * self.ss, cy * self.ss), t, font=font(path, max(6, round(size * self.ss))), fill=c, anchor=anchor)
    def vtext(self, cx, y0, t, size, c, path=SERIF, gap=1.06):
        for i, ch in enumerate(t): self.text(cx, y0 + size * gap * (i + 0.5), ch, size, c, path)
    def mum(self, cx, cy, r, c=MUM, cl=MUM_L, cd=MUM_D, heart=GOLD_L, n=12, rot=0.0, layers=2):
        for k in range(layers):
            rr = r * (1 - 0.34 * k); off = rot + (math.pi / n) * k
            for i in range(n):
                a = off + 2 * math.pi * i / n; w = rr * math.sin(math.pi / n) * 1.02
                ux, uy = math.cos(a), math.sin(a); px, py = -uy, ux
                pts = []
                for t, ww in ((0.10, 0.25), (0.45, 0.80), (0.72, 1.0), (0.90, 0.72), (1.0, 0.22)): pts.append((cx + ux * rr * t + px * w * ww, cy + uy * rr * t + py * w * ww))
                for t, ww in ((1.0, 0.22), (0.90, 0.72), (0.72, 1.0), (0.45, 0.80), (0.10, 0.25)): pts.append((cx + ux * rr * t - px * w * ww, cy + uy * rr * t - py * w * ww))
                self.poly(pts, cd); q = [(cx + (x - cx) * 0.95 - r * 0.004, cy + (y - cy) * 0.95 - r * 0.012) for x, y in pts]
                self.poly(q, c if (i + k) % 2 else mix(c, cl, 0.35))
                if r > 9: self.line([(cx + ux * rr * 0.32, cy + uy * rr * 0.32), (cx + ux * rr * 0.86, cy + uy * rr * 0.86)], max(0.5, r * 0.025), cl)
        self.ell(cx, cy, r * 0.21, r * 0.21, dark(heart, 0.35)); self.ell(cx, cy - r * 0.02, r * 0.17, r * 0.17, heart)
    def done(self): return self.im.resize((self.w, self.h), Image.LANCZOS)


# ================================================================ 书脊
TITLES = ['没说出口', '未寄', '谢谢', '对不起', '四月七日', '折痕', '靠窗', '早点睡', '今天很好', '便签集', '草稿', '第三张桌', '晚安', '其实我', '十一下', '你好',
          '雨天', '还书日', '凌晨三点', '橘色', '菊', '余白', '批注', '小声说', '附言', '空椅子', '灯还亮着', '慢慢来', '书签', '听见', '记得', '等你', '回信', '无题',
          '静默集', '目录学', '夜航', '星图', '潮汐', '旧信', '问候', '卷宗', '诗抄', '词典', '年鉴', '拾遗', '手记', '灯塔', '观察录', '页边', '停顿', '省略号']
NUMS = '一二三四五六七八九十'
SETS = {
    'warm': [('#7A472E', 5), ('#955434', 4), ('#7C2A3A', 4), ('#5A2030', 3), ('#C4622D', 3), ('#D98545', 2), ('#C8923F', 2), ('#EAD7B2', 3), ('#D9BD8C', 3), ('#6E6B3C', 1), ('#33436B', 2)],
    'cool': [('#2B3A60', 5), ('#3A5083', 4), ('#5A77A6', 3), ('#4B7178', 3), ('#672C41', 2), ('#533A5E', 3), ('#6B4634', 2), ('#E5DAC0', 3), ('#98A6BC', 2), ('#B0863F', 2), ('#D08A4E', 1)],
    'pale': [('#F2E5CA', 5), ('#E6D3B0', 4), ('#EDBE90', 3), ('#D39A8A', 2), ('#AFBA92', 3), ('#B58560', 3), ('#B4C2D2', 3), ('#DD7F42', 3), ('#AFA2BE', 2), ('#8E9F78', 1)],
}
ROW_H = 170                  # 每行书 170 像素，对应约 0.44 米；整幅宽 2048 像素对应 5.3 米
ROWS = {'warm': [0, 1, 2, 3], 'cool': [4, 5, 6, 7], 'pale': [8, 9, 10, 11]}

def pick(rng, table):
    tot = sum(w for _, w in table); k = rng.uniform(0, tot)
    for c, w in table:
        k -= w
        if k <= 0: return h(c)
    return h(table[-1][0])

def spine(cv, x, y1, w, hh, col, rng, title=None, vol=None, style=None, slip=None):
    """一本立着的书：y1 是书底。形体靠三段明暗，装饰靠烫金线、标签和书名。"""
    y0 = y1 - hh; bright = sum(col) > 500
    if slip:
        sw = min(w * 0.55, 8); sx = x + w * slip[1]; sh = slip[0]; sc = slip[2]
        cv.rect(sx, y0 - sh, sx + sw, y0 + 4, sc); cv.rect(sx, y0 - sh, sx + sw * 0.3, y0 + 4, lite(sc, 0.5)); cv.rect(sx + sw * 0.25, y0 - sh + 2, sx + sw * 0.8, y0 - sh + 3, dark(sc, 0.35))
    cv.rrect(x, y0, x + w, y1, 2.2, dark(col, 0.42), (True, True, False, False))
    cv.rrect(x + 0.5, y0 + 0.5, x + w - 0.8, y1, 2.0, col, (True, True, False, False))
    cv.rect(x + 0.8, y0 + 2, x + w * 0.20, y1, lite(col, 0.22)); cv.rect(x + w * 0.20, y0 + 2, x + w * 0.32, y1, lite(col, 0.10))
    cv.rect(x + w * 0.76, y0 + 2, x + w * 0.90, y1, dark(col, 0.14)); cv.rect(x + w * 0.90, y0 + 2, x + w - 0.8, y1, dark(col, 0.30))
    cv.rect(x + 1, y0 + 1.0, x + w - 1.5, y0 + 2.6, lite(col, 0.34))
    line = GOLD_L if not bright else mix(MUM_D, GOLD_D, 0.4)
    style = rng.randrange(5) if style is None else style
    lab = None
    if style == 0:                                               # 上下双线 + 标签
        for yy in (y0 + 9, y0 + 12.5, y1 - 15, y1 - 11.5): cv.rect(x + 1, yy, x + w - 1.5, yy + 1.2, line)
        lab = (y0 + hh * 0.20, y0 + hh * 0.66)
    elif style == 1:                                             # 竹节
        n = 4 if hh > 120 else 3
        for i in range(n):
            yy = y0 + hh * (0.13 + 0.74 * i / (n - 1)); cv.rect(x, yy - 1.5, x + w - 0.8, yy + 1.0, lite(col, 0.30)); cv.rect(x, yy + 1.0, x + w - 0.8, yy + 2.8, dark(col, 0.32))
        lab = (y0 + hh * (0.13 + 0.74 / (n - 1)) + 5, y0 + hh * (0.13 + 0.74 * 2 / (n - 1)) - 4) if n == 4 else (y0 + hh * 0.18, y0 + hh * 0.48)
    elif style == 2:                                             # 宽色带
        band = lite(col, 0.45) if not bright else dark(col, 0.45)
        cv.rect(x + 0.5, y0 + hh * 0.12, x + w - 0.8, y0 + hh * 0.24, band); cv.rect(x + 0.5, y1 - hh * 0.16, x + w - 0.8, y1 - hh * 0.10, band)
        lab = (y0 + hh * 0.29, y0 + hh * 0.76)
    elif style == 3:                                             # 花徽 + 竖排书名
        if w >= 13: cv.mum(x + w * 0.5, y1 - 17, min(w * 0.36, 9), MUM if not (abs(col[0] - MUM[0]) < 40 and col[1] < 130) else CREAM, MUM_L, MUM_D)
        cv.rect(x + 1, y0 + 8, x + w - 1.5, y0 + 9.4, line); lab = (y0 + hh * 0.14, y0 + hh * 0.70)
    else:                                                        # 素面，细线
        cv.rect(x + 1, y0 + hh * 0.5, x + w - 1.5, y0 + hh * 0.5 + 1.2, line); lab = (y0 + hh * 0.10, y0 + hh * 0.46)
    if lab and w >= 10:
        ly0, ly1 = lab; plate = rng.random() < 0.55 and style in (0, 1)
        ink = line
        if plate:
            pc = CREAM if not bright else rng.choice([WINE, INK, MUM_D]); cv.rect(x + w * 0.14, ly0, x + w * 0.86, ly1, line); cv.rect(x + w * 0.14 + 1, ly0 + 1, x + w * 0.86 - 1, ly1 - 1, pc)
            ink = h('#4A2A22') if not bright else GOLD_L
        size = min(w * 0.60, 17)
        if title and w >= 15 and (ly1 - ly0) > size * 1.06 * len(title) + 3:
            cv.vtext(x + w * 0.5, ly0 + ((ly1 - ly0) - size * 1.06 * len(title)) / 2, title, size, ink)
        else:
            yy = ly0 + 4
            while yy < ly1 - 5:
                ww = rng.uniform(0.18, 0.30) * w; cv.rect(x + w * 0.5 - ww, yy, x + w * 0.5 + ww, yy + 1.8, ink); yy += rng.uniform(4.2, 6.0)
    if vol is not None and w >= 14 and style in (0, 4): cv.text(x + w * 0.5, y1 - 26, NUMS[vol % 10], min(13, w * 0.62), line)
    cv.vgrad(x + 0.5, y1 - 5, x + w - 0.8, y1, col, dark(col, 0.45))

def prop_small(cv, x, y1, kind, rng):
    """书架上的小摆件，返回占用宽度。"""
    if kind == 'bell':
        cv.ell(x + 17, y1 - 6, 17, 5, WALNUT_D); cv.poly([(x + 4, y1 - 8), (x + 7, y1 - 24), (x + 12, y1 - 32), (x + 22, y1 - 32), (x + 27, y1 - 24), (x + 30, y1 - 8)], GOLD); cv.poly([(x + 7, y1 - 9), (x + 9.5, y1 - 24), (x + 13, y1 - 31), (x + 16, y1 - 31), (x + 13, y1 - 9)], GOLD_L); cv.rect(x + 3, y1 - 10, x + 31, y1 - 7, GOLD_D); cv.ell(x + 17, y1 - 35, 3.4, 3.4, GOLD_L); return 36
    if kind == 'glass':                                          # 沙漏
        cv.rect(x + 2, y1 - 6, x + 34, y1, GOLD_D); cv.rect(x + 2, y1 - 6, x + 34, y1 - 3, GOLD); cv.rect(x + 2, y1 - 66, x + 34, y1 - 60, GOLD)
        for xx in (x + 5, x + 29): cv.rect(xx, y1 - 62, xx + 2.5, y1 - 5, GOLD_L)
        cv.poly([(x + 8, y1 - 60), (x + 28, y1 - 60), (x + 19, y1 - 34), (x + 28, y1 - 6), (x + 8, y1 - 6), (x + 17, y1 - 34)], h('#B9CAD6')); cv.poly([(x + 11, y1 - 50), (x + 25, y1 - 50), (x + 18, y1 - 35)], MUM_L); cv.poly([(x + 9, y1 - 7), (x + 27, y1 - 7), (x + 18, y1 - 18)], MUM_L); return 38
    if kind == 'cup':
        cv.ell(x + 21, y1 - 3, 21, 4, h('#C9B89A')); cv.poly([(x + 5, y1 - 26), (x + 34, y1 - 26), (x + 29, y1 - 5), (x + 10, y1 - 5)], CREAM); cv.poly([(x + 24, y1 - 26), (x + 34, y1 - 26), (x + 29, y1 - 5), (x + 23, y1 - 5)], h('#D6C2A2')); cv.arc(x + 35, y1 - 17, 7, 7, -80, 90, 3, CREAM); cv.mum(x + 18, y1 - 15, 6); cv.ell(x + 19.5, y1 - 26, 14.5, 2.6, h('#8A4B2D')); return 46
    if kind == 'pot':
        cv.poly([(x + 6, y1 - 24), (x + 34, y1 - 24), (x + 30, y1), (x + 10, y1)], h('#B5654A')); cv.poly([(x + 6, y1 - 24), (x + 14, y1 - 24), (x + 15, y1), (x + 10, y1)], h('#D08763')); cv.rect(x + 4, y1 - 28, x + 36, y1 - 22, h('#C4745A'))
        for i in range(7):
            a = -math.pi / 2 + (i - 3) * 0.36; ex, ey = x + 20 + math.cos(a) * 30, y1 - 28 + math.sin(a) * 34; cv.line([(x + 20, y1 - 26), (ex, ey)], 2, h('#5E7A48')); cv.ell((x + 20 + ex) / 2 + 3, (y1 - 26 + ey) / 2, 5, 2.6, h('#7E9C5E'))
        for i in range(5):
            a = -math.pi / 2 + (i - 2) * 0.46; cv.mum(x + 20 + math.cos(a) * 28, y1 - 30 + math.sin(a) * 34, 9, rot=i)
        return 42
    if kind == 'frame':
        cv.rect(x + 2, y1 - 62, x + 50, y1 - 1, GOLD_D); cv.rect(x + 2, y1 - 62, x + 49, y1 - 3, GOLD); cv.rect(x + 7, y1 - 57, x + 44, y1 - 7, h('#8FB3CF')); cv.rect(x + 7, y1 - 24, x + 44, y1 - 7, h('#6E8A6A')); cv.ell(x + 32, y1 - 44, 6, 6, h('#FFE9B8')); cv.poly([(x + 7, y1 - 22), (x + 20, y1 - 38), (x + 33, y1 - 22)], h('#5A6E8C')); return 54
    if kind == 'letters':
        for i in range(6):
            dy = i * 5; cv.rect(x + 2 + rng.uniform(-1, 2), y1 - 6 - dy, x + 52 + rng.uniform(-2, 1), y1 - 1.6 - dy, mix(CREAM, h('#D9BD8C'), rng.random() * 0.8))
        cv.rect(x + 24, y1 - 32, x + 28, y1 - 1, MUM); cv.poly([(x + 26, y1 - 32), (x + 16, y1 - 40), (x + 18, y1 - 30)], MUM_L); cv.poly([(x + 26, y1 - 32), (x + 36, y1 - 40), (x + 34, y1 - 30)], MUM_L); return 56
    if kind == 'candle':
        cv.ell(x + 14, y1 - 3, 14, 4, GOLD_D); cv.rect(x + 8, y1 - 40, x + 20, y1 - 4, CREAM); cv.rect(x + 15, y1 - 40, x + 20, y1 - 4, h('#DCC6A0')); cv.poly([(x + 14, y1 - 58), (x + 9, y1 - 46), (x + 14, y1 - 41), (x + 19, y1 - 46)], h('#FFC35A')); cv.poly([(x + 14, y1 - 52), (x + 11.5, y1 - 46), (x + 14, y1 - 42), (x + 16.5, y1 - 46)], h('#FFF2C0')); return 32
    return 0

def books_png(rng):
    W = 2048; cv = Cv(W, 2048, INKY, 2); info = []
    slips = [h('#FFF3D6'), h('#FFF3D6'), h('#FFE2A6'), h('#F59A5C'), h('#FFD0A0')]
    for name in ('warm', 'cool', 'pale'):
        table = SETS[name]
        for row in ROWS[name]:
            y0, y1 = row * ROW_H, (row + 1) * ROW_H
            back = {'warm': h('#3E2026'), 'cool': h('#232842'), 'pale': h('#4C3438')}[name]
            cv.vgrad(0, y0, W, y0 + 54, dark(back, 0.62), back); cv.rect(0, y0 + 54, W, y1, back)
            for bx in range(0, W, 128): cv.rect(bx, y0, bx + 2, y1, dark(back, 0.3))
            base = y1 - 3; cv.rect(0, base, W, y1, dark(WALNUT, 0.45))
            x = 3.0; books = []
            while x < W - 20:
                r = rng.random(); left = W - 3 - x
                if r < 0.30 and left > 170:                          # 成套的书
                    n = rng.randint(3, 7); w = rng.uniform(17, 27); hh = rng.uniform(112, 150); col = pick(rng, table); t = rng.choice(TITLES); st = rng.randrange(5)
                    for i in range(n):
                        if x + w > W - 4: break
                        sl = (rng.uniform(8, 17), rng.uniform(0.1, 0.4), rng.choice(slips)) if rng.random() < 0.33 and hh < 144 else None
                        spine(cv, x, base, w, hh, col, rng, t, i, st, sl); books.append((x, w, hh, col)); x += w + 0.4
                elif r < 0.80 or left < 100:                         # 单本
                    w = rng.uniform(13, 36); hh = rng.uniform(98, 154)
                    if x + w > W - 4: break
                    sl = (rng.uniform(8, 18), rng.uniform(0.1, 0.45), rng.choice(slips)) if rng.random() < 0.38 and hh < 146 else None
                    col = pick(rng, table); spine(cv, x, base, w, hh, col, rng, rng.choice(TITLES), None, None, sl); books.append((x, w, hh, col)); x += w + 0.4
                elif r < 0.88:                                       # 斜靠的书
                    w = rng.uniform(17, 24); hh = rng.uniform(108, 136); lean = rng.uniform(0.16, 0.28); col = pick(rng, table); dx = hh * math.sin(lean); dy = hh * math.cos(lean); wx, wy = w * math.cos(lean), w * math.sin(lean)
                    a, b, c, d = (x + wx, base), (x + wx + dx, base - dy), (x + dx, base - dy - wy), (x, base - wy)
                    cv.poly([(x, base), (x + wx + dx + 4, base), (x + wx + dx + 4, base - dy)], dark(back, 0.45))
                    cv.poly([a, b, c, d], dark(col, 0.3)); f = lambda p, q, t: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
                    cv.poly([f(d, a, 0.0), f(c, b, 0.0), f(c, b, 0.82), f(d, a, 0.82)], col); cv.poly([f(d, a, 0.04), f(c, b, 0.04), f(c, b, 0.26), f(d, a, 0.26)], lite(col, 0.2))
                    for t in (0.12, 0.16, 0.80, 0.84): cv.line([f(d, c, t), f(a, b, t)], 1.4, GOLD_L if sum(col) < 500 else MUM_D)
                    x += wx + dx + 4
                elif r < 0.94 and left > 110:                        # 横放的一摞
                    n = rng.randint(3, 5); bw = rng.uniform(78, 104); yy = base
                    for i in range(n):
                        th = rng.uniform(15, 22); col = pick(rng, table); ox = rng.uniform(-3, 3) + 4; ww = bw - rng.uniform(0, 10)
                        cv.rrect(x + ox, yy - th, x + ox + ww, yy, 2, dark(col, 0.35)); cv.rrect(x + ox, yy - th, x + ox + ww, yy - 1.5, 2, col); cv.rect(x + ox + 1, yy - th + 1, x + ox + ww - 1, yy - th + th * 0.28, lite(col, 0.22))
                        cv.rect(x + ox + 9, yy - th + 1, x + ox + 11, yy - 1.5, GOLD_L if sum(col) < 500 else MUM_D); cv.rect(x + ox + ww - 11, yy - th + 1, x + ox + ww - 9, yy - 1.5, GOLD_L if sum(col) < 500 else MUM_D)
                        cv.rect(x + ox + ww * 0.3, yy - th * 0.55, x + ox + ww * 0.7, yy - th * 0.55 + 2, GOLD_L if sum(col) < 500 else MUM_D); yy -= th
                    k = rng.choice(['cup', 'bell', 'candle', None])
                    if k and yy - y0 > 74: prop_small(cv, x + bw * 0.28, yy, k, rng)
                    x += bw + 6
                elif left > 70:
                    x += 4; x += prop_small(cv, x, base, rng.choice(['bell', 'glass', 'cup', 'pot', 'frame', 'letters', 'candle', 'pot']), rng) + 5
                else: x += 6
            cv.vgrad(0, y0, W, y0 + 7, dark(back, 0.85), dark(back, 0.6))
            info.append([(round(bx / W, 6), round((bx + bw) / W, 6), row, round(hh / ROW_H, 4), col) for bx, bw, hh, col in books])
    cv.rect(0, 12 * ROW_H, W, 2048, h('#3E2026'))
    return cv.done(), info


# ================================================================ 装饰条图集
STRIPS = [('wood', 128), ('wood_l', 64), ('wood_d', 64), ('edge', 32), ('crown', 80), ('frieze', 96), ('panel', 224), ('pilaster', 128), ('brass', 48), ('iron', 48),
          ('pages', 48), ('cream', 64), ('wine', 144), ('blue', 112), ('felt', 64), ('stone', 112), ('bark', 144), ('cover', 224), ('art', 224)]
SPX = 512.0                  # 装饰条横向 512 像素 = 1 米（整幅 4 米一循环）

def grain(cv, y0, y1, col, rng, n, amp=3.0, strength=0.12):
    """手绘感木纹：少量连贯的流线，首尾能接上。"""
    W = cv.w
    for _ in range(n):
        y = rng.uniform(y0 + 2, y1 - 2); ph = rng.uniform(0, 6.28); k = rng.choice([1, 2, 3]); a = rng.uniform(0.4, 1) * amp; x0 = rng.uniform(0, W); ln = rng.uniform(0.18, 0.6) * W
        c = dark(col, strength * rng.uniform(0.6, 1.3)) if rng.random() < 0.65 else lite(col, strength * 0.8)
        for sh in (0, -W):
            pts = [(x0 + sh + ln * i / 26, min(y1 - 1, max(y0 + 1, y + a * math.sin(ph + 2 * math.pi * k * (x0 + ln * i / 26) / W)))) for i in range(27)]
            cv.line(pts, rng.uniform(0.7, 1.7), c)

def trim_png(rng):
    W = 2048; cv = Cv(W, 2048, WALNUT, 2); uv = {}; y = 0
    for name, hh in STRIPS: uv[name] = (y, y + hh); y += hh
    assert y == 2048
    def Y(n): return uv[n]
    # 木板三种深浅
    for n, col, g in (('wood', WALNUT, 46), ('wood_l', WALNUT_L, 22), ('wood_d', WALNUT_D, 22)):
        a, b = Y(n); cv.rect(0, a, W, b, col); grain(cv, a, b, col, rng, g)
        if n == 'wood':
            for i in range(4): xx = i * 512 + rng.randint(60, 420); cv.ell(xx, a + rng.uniform(30, 98), 10, 4.5, dark(col, 0.22)); cv.ell(xx, a + 40, 0, 0, col)
    # 隔板前沿：上沿受光一条线，下沿收暗
    a, b = Y('edge'); cv.rect(0, a, W, b, WALNUT_L); cv.rect(0, a, W, a + 7, lite(WALNUT_L, 0.42)); cv.rect(0, a + 7, W, a + 9, lite(WALNUT_L, 0.15)); cv.rect(0, b - 10, W, b, dark(WALNUT_L, 0.34)); grain(cv, a + 9, b - 10, WALNUT_L, rng, 14, 1.2)
    # 冠线：叶饰
    a, b = Y('crown'); cv.rect(0, a, W, b, WALNUT); cv.rect(0, a, W, a + 9, lite(WALNUT, 0.40)); cv.rect(0, a + 9, W, a + 12, dark(WALNUT, 0.35)); cv.rect(0, b - 12, W, b, dark(WALNUT, 0.30)); cv.rect(0, b - 14, W, b - 12, GOLD)
    for i in range(32):
        x = i * 64 + 32; m = (a + b) / 2 + 2
        cv.poly([(x - 28, m + 20), (x - 25, m - 8), (x - 12, m - 22), (x, m - 25), (x + 12, m - 22), (x + 25, m - 8), (x + 28, m + 20)], dark(WALNUT, 0.36))
        cv.poly([(x - 24, m + 18), (x - 21, m - 7), (x - 10, m - 19), (x, m - 22), (x + 10, m - 19), (x + 21, m - 7), (x + 24, m + 18)], lite(WALNUT, 0.16))
        for k in (-1, 0, 1): cv.line([(x + k * 3, m + 17), (x + k * 14, m - 12 + abs(k) * 5)], 2.4, dark(WALNUT, 0.22))
        cv.ell(x, m + 14, 5, 5, GOLD); cv.ell(x - 1, m + 13, 2.4, 2.4, GOLD_L)
    # 楣板：深酒红底、金线、菊花徽
    a, b = Y('frieze'); base = h('#5B2432'); cv.rect(0, a, W, b, base); cv.rect(0, a, W, a + 5, lite(WALNUT, 0.25)); cv.rect(0, b - 6, W, b, dark(WALNUT, 0.2))
    for yy in (a + 9, b - 13): cv.rect(0, yy, W, yy + 3, GOLD); cv.rect(0, yy, W, yy + 1, GOLD_L)
    for i in range(8):
        x = i * 256 + 128; m = (a + b) / 2 - 0.5; cv.mum(x, m, 27); cv.ell(x - 128, m, 5, 5, GOLD)
        for s in (-1, 1):
            cv.line([(x + s * (34 + 80 * t / 20), m - 11 * math.sin(2 * math.pi * t / 20)) for t in range(21)], 3, GOLD)
            for lx, ly, sg in ((50, -9, -1), (66, -8, 1), (82, 8, 1), (98, 9, -1)): cv.poly([(x + s * lx, m + ly), (x + s * (lx + 9), m + ly + sg * 11), (x + s * (lx + 15), m + ly + sg * 3)], GOLD_L)
    # 柜门：四扇一循环，凸板 + 拉手，隔一扇换成两层抽屉
    a, b = Y('panel'); cv.rect(0, a, W, b, WALNUT)
    for i in range(4):
        x0, x1 = i * 512, (i + 1) * 512; cv.rect(x0, a, x0 + 3, b, dark(WALNUT, 0.55)); cv.rect(x0 + 3, a, x0 + 6, b, lite(WALNUT, 0.25))
        cells = [(x0 + 26, a + 20, x1 - 24, b - 18)] if i % 2 == 0 else [(x0 + 26, a + 16, x1 - 24, a + 104), (x0 + 26, a + 122, x1 - 24, b - 16)]
        for (px0, py0, px1, py1) in cells:
            cv.rect(px0 - 5, py0 - 5, px1 + 5, py1 + 5, dark(WALNUT, 0.48)); cv.rect(px0, py0, px1, py1, mix(WALNUT, WALNUT_L, 0.35)); cv.rect(px0, py0, px1, py0 + 5, lite(WALNUT_L, 0.30)); cv.rect(px0, py0, px0 + 4, py1, lite(WALNUT_L, 0.18)); cv.rect(px0, py1 - 6, px1, py1, dark(WALNUT, 0.30)); cv.rect(px1 - 5, py0 + 4, px1, py1, dark(WALNUT, 0.22))
            q = 16; cv.rect(px0 + q, py0 + q, px1 - q, py1 - q, dark(WALNUT, 0.20)); cv.rect(px0 + q + 3, py0 + q + 3, px1 - q - 2, py1 - q - 2, mix(WALNUT, WALNUT_L, 0.62)); grain(cv, py0 + q + 4, py1 - q - 4, mix(WALNUT, WALNUT_L, 0.62), rng, 0)
            for _ in range(9):
                yy = rng.uniform(py0 + q + 8, py1 - q - 8); xx = rng.uniform(px0 + q + 6, px1 - q - 130); cv.line([(xx, yy), (xx + 40, yy + rng.uniform(-3, 3)), (xx + rng.uniform(70, 120), yy)], 1.4, dark(WALNUT_L, 0.18))
            mx, my = (px0 + px1) / 2, (py0 + py1) / 2
            if i % 2 == 0: mx = px1 - 34 if i == 0 else px0 + 34
            cv.ell(mx, my + 4, 11, 11, dark(WALNUT, 0.55)); cv.ell(mx, my, 10.5, 10.5, GOLD_D); cv.ell(mx - 0.5, my - 1, 8.5, 8.5, GOLD); cv.ell(mx - 3, my - 4, 3.4, 3.4, GOLD_L)
    # 壁柱：竖槽（使用时沿高度方向铺）
    a, b = Y('pilaster'); cv.rect(0, a, W, b, WALNUT); cv.rect(0, a, W, a + 8, lite(WALNUT, 0.36)); cv.rect(0, b - 9, W, b, dark(WALNUT, 0.38))
    for k in range(5):
        yy = a + 20 + k * 19; cv.rect(0, yy, W, yy + 11, dark(WALNUT, 0.30)); cv.rect(0, yy + 7, W, yy + 11, mix(WALNUT, WALNUT_L, 0.6)); cv.rect(0, yy + 11, W, yy + 13, lite(WALNUT, 0.26))
    grain(cv, a + 8, b - 9, WALNUT, rng, 10, 1.0, 0.08)
    for n, c0, c1, c2 in (('brass', GOLD, GOLD_L, GOLD_D), ('iron', h('#3A4668'), h('#7285AE'), h('#20263F'))):
        a, b = Y(n); cv.vgrad(0, a, W, a + 14, mix(c0, c1, 0.3), c1); cv.vgrad(0, a + 14, W, a + 24, c1, c0); cv.vgrad(0, a + 24, W, b, c0, c2)
    a, b = Y('pages'); cv.rect(0, a, W, b, h('#EBD8B0'))
    for i in range(16): yy = a + 1 + i * 3; cv.rect(0, yy, W, yy + 1.1, h('#CDB184') if i % 3 else h('#B8966A'))
    a, b = Y('cream'); cv.rect(0, a, W, b, CREAM); grain(cv, a, b, CREAM, rng, 8, 1.5, 0.05)
    # 酒红锦缎：软包、窗帘、壁布
    a, b = Y('wine'); cv.rect(0, a, W, b, WINE)
    for i in range(16):
        for j in range(2):
            x = i * 128 + (64 if j else 0) + 32; m = a + 38 + j * 68; q = lite(WINE, 0.13)
            cv.poly([(x, m - 30), (x + 22, m), (x, m + 30), (x - 22, m)], q); cv.poly([(x, m - 20), (x + 14, m), (x, m + 20), (x - 14, m)], WINE); cv.mum(x, m, 11, lite(WINE, 0.28), lite(WINE, 0.34), dark(WINE, 0.1), lite(WINE, 0.4), layers=1)
    a, b = Y('blue'); cv.rect(0, a, W, b, INK)
    for yy in (a + 8, b - 11): cv.rect(0, yy, W, yy + 2.5, GOLD)
    for i in range(32):
        x = i * 64 + 32; m = (a + b) / 2; cv.poly([(x, m - 22), (x + 3, m - 3), (x + 22, m), (x + 3, m + 3), (x, m + 22), (x - 3, m + 3), (x - 22, m), (x - 3, m - 3)], lite(INK, 0.16) if i % 2 else GOLD)
        cv.ell(x + 32, m - 24, 1.8, 1.8, GOLD_L); cv.ell(x + 32, m + 24, 1.8, 1.8, GOLD_L)
    a, b = Y('felt'); cv.rect(0, a, W, b, GREEN); cv.rect(0, a + 5, W, a + 8, GOLD); cv.rect(0, b - 8, W, b - 5, GOLD)
    a, b = Y('stone'); st = h('#CDBBA6'); cv.rect(0, a, W, b, dark(st, 0.35)); xx = 0
    while xx < W:
        w = rng.choice([128, 160, 192, 224]); w = min(w, W - xx); c = mix(st, h(rng.choice(['#D9C9B4', '#BFAE9E', '#C7B9B0'])), rng.random())
        cv.rrect(xx + 2, a + 3, xx + w - 2, b - 3, 5, c); cv.rrect(xx + 4, a + 4, xx + w - 4, a + 13, 3, lite(c, 0.35)); cv.rect(xx + 5, b - 12, xx + w - 5, b - 4, dark(c, 0.14)); xx += w
    a, b = Y('bark'); bk = h('#6B4A38'); cv.rect(0, a, W, b, bk)
    for i in range(9):
        y0 = a + 16 + i * 14; ph = rng.uniform(0, 6.28); k = rng.choice([1, 2, 3])
        for off, c, w in ((0, dark(bk, 0.38), 6), (-4, lite(bk, 0.20), 3)):
            cv.line([(W * t / 60, min(b - 2, max(a + 2, y0 + off + 6 * math.sin(ph + 2 * math.pi * k * t / 60) + 2.5 * math.sin(ph * 2 + 2 * math.pi * 5 * t / 60)))) for t in range(61)], w, c)
    grain(cv, a, b, bk, rng, 34, 4, 0.16)
    # 书的封面 16 张（128×224）
    a, b = Y('cover'); covers = []
    cols = [WALNUT, h('#7C2A3A'), INK, MUM, h('#EAD7B2'), h('#955434'), h('#3A5083'), h('#533A5E'), h('#4B7178'), h('#C8923F'), h('#5A2030'), h('#D9BD8C'), h('#6E6B3C'), h('#D39A8A'), h('#2B3A60'), h('#F2E5CA')]
    for i, c in enumerate(cols):
        x0 = i * 128; x1 = x0 + 128; ln = GOLD_L if sum(c) < 500 else MUM_D
        cv.rect(x0, a, x1, b, c); cv.rect(x0, a, x0 + 14, b, dark(c, 0.22)); cv.rect(x0 + 14, a, x0 + 17, b, lite(c, 0.18)); cv.frame(x0 + 25, a + 9, x1 - 8, b - 9, 2.4, ln); cv.frame(x0 + 30, a + 14, x1 - 13, b - 14, 1.2, ln)
        cv.mum(x0 + 69, a + 96, 25, MUM if c != MUM else CREAM, MUM_L if c != MUM else PAPER, MUM_D); cv.text(x0 + 69, a + 156, TITLES[(i * 7) % len(TITLES)][:3], 21, ln); cv.rect(x0 + 48, a + 176, x0 + 90, a + 178, ln); covers.append((x0, x1))
    # 图画格：钟面、地球仪、两幅画、留言板、索引板、帷幔
    a, b = Y('art'); art = {}
    x0 = 0; cv.rect(x0, a, x0 + 224, b, WALNUT_D); cv.ell(x0 + 112, a + 112, 108, 108, GOLD_D); cv.ell(x0 + 112, a + 111, 104, 104, GOLD); cv.ell(x0 + 112, a + 112, 93, 93, h('#F6EAD0')); cv.ell(x0 + 112, a + 112, 62, 62, h('#EDDCB8'))
    for i in range(12):
        an = math.pi * 2 * i / 12 - math.pi / 2; t = ['XII', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI'][i]; cv.text(x0 + 112 + math.cos(an) * 74, a + 112 + math.sin(an) * 74, t, 16, h('#4A2A22'))
    for i in range(60): an = math.pi * 2 * i / 60; cv.line([(x0 + 112 + math.cos(an) * 89, a + 112 + math.sin(an) * 89), (x0 + 112 + math.cos(an) * (84 if i % 5 else 80), a + 112 + math.sin(an) * (84 if i % 5 else 80))], 1.5, h('#4A2A22'))
    cv.mum(x0 + 112, a + 112, 26); cv.line([(x0 + 112, a + 112), (x0 + 160, a + 112)], 7, INK_D); cv.line([(x0 + 112, a + 112), (x0 + 112, a + 40)], 4.6, INK_D); cv.ell(x0 + 112, a + 112, 6, 6, INK_D); art['clock'] = (0, 224)
    x0 = 224; cv.rect(x0, a, x0 + 448, b, h('#4E6E93'))         # 地球仪贴图（经纬展开）
    for k in range(1, 6): cv.rect(x0, a + k * 37, x0 + 448, a + k * 37 + 1.4, h('#7E9CBE'))
    for k in range(12): cv.rect(x0 + k * 37.3, a, x0 + k * 37.3 + 1.4, b, h('#7E9CBE'))
    for bx, by, s in ((60, 70, 1.0), (150, 120, 0.8), (250, 62, 1.25), (330, 132, 0.9), (398, 78, 0.7)):
        for dx, dy, rr in ((0, 0, 28), (24, 8, 22), (-20, 14, 20), (8, 28, 20), (34, 28, 13), (-8, -16, 14)):
            cv.ell(x0 + bx + dx * s, a + by + dy * s + 1.5, rr * s, rr * s * 0.8, h('#7A5B3A'))
        for dx, dy, rr in ((0, 0, 28), (24, 8, 22), (-20, 14, 20), (8, 28, 20), (34, 28, 13), (-8, -16, 14)):
            cv.ell(x0 + bx + dx * s, a + by + dy * s, rr * s * 0.92, rr * s * 0.70, h('#D9B878'))
    art['globe'] = (224, 672)
    x0 = 672; cv.rect(x0, a, x0 + 320, b, GOLD_D); cv.rect(x0 + 3, a + 3, x0 + 317, b - 3, GOLD); cv.rect(x0 + 14, a + 14, x0 + 306, b - 14, GOLD_D); cv.vgrad(x0 + 18, a + 18, x0 + 302, a + 140, h('#3B4A78'), h('#F0A66B')); cv.ell(x0 + 212, a + 122, 24, 24, h('#FFE7B5')); cv.rect(x0 + 18, a + 140, x0 + 302, b - 18, h('#6D5A7C'))   # 画一：河堤的黄昏
    for i in range(9): cv.rect(x0 + 24 + i * 31, a + 140 - rng.randint(12, 46), x0 + 48 + i * 31, a + 142, h('#4B4468'))
    for i in range(10): yy = a + 148 + i * 5; cv.rect(x0 + 212 - 30 + rng.randint(-8, 8), yy, x0 + 212 + 26 + rng.randint(-8, 8), yy + 2, h('#FFD49A'))
    cv.rect(x0 + 60, a + 158, x0 + 74, a + 196, h('#2A2140')); cv.ell(x0 + 67, a + 152, 7.5, 8, h('#2A2140')); cv.rect(x0 + 92, a + 162, x0 + 105, a + 196, h('#2A2140')); cv.ell(x0 + 98.5, a + 156, 7, 7.5, h('#C4622D')); art['pic1'] = (672, 992)
    x0 = 992; cv.rect(x0, a, x0 + 224, b, GOLD_D); cv.rect(x0 + 3, a + 3, x0 + 221, b - 3, GOLD); cv.rect(x0 + 13, a + 13, x0 + 211, b - 13, GOLD_D); cv.vgrad(x0 + 17, a + 17, x0 + 207, b - 17, h('#2E3A60'), h('#6B4A6B'))      # 画二：一瓶菊花
    cv.poly([(x0 + 90, b - 70), (x0 + 134, b - 70), (x0 + 128, b - 22), (x0 + 96, b - 22)], h('#E8DCC4')); cv.poly([(x0 + 116, b - 70), (x0 + 134, b - 70), (x0 + 128, b - 22), (x0 + 118, b - 22)], h('#BFB0A8'))
    for i, (dx, dy, r) in enumerate(((0, 88, 26), (-38, 104, 22), (36, 100, 23), (-20, 132, 20), (22, 136, 19), (2, 118, 18))): cv.line([(x0 + 112, b - 68), (x0 + 112 + dx, b - dy)], 3, h('#6E8A58')); cv.mum(x0 + 112 + dx, b - dy, r, rot=i)
    art['pic2'] = (992, 1216)
    x0 = 1216; cv.rect(x0, a, x0 + 384, b, WALNUT_D); cv.rect(x0 + 4, a + 4, x0 + 380, b - 4, WALNUT_L); cv.rect(x0 + 14, a + 14, x0 + 370, b - 14, h('#B98A5C'))      # 留言板：便签贴满
    for i in range(300): cv.rect(x0 + 14 + rng.uniform(0, 352), a + 14 + rng.uniform(0, 190), x0 + 16 + rng.uniform(0, 1) + 0, a + 15, h('#B98A5C'))
    words = ['谢谢', '没事', '早点睡', '在吗', '晚安', '对不起', '今天很好', '记得吃饭', '我不信', '其实我', '慢慢来', '别熬夜', '下雨了', '还好吗']
    k = 0
    for j in range(4):
        for i in range(7):
            sx = x0 + 22 + i * 50 + rng.uniform(-4, 4); sy = a + 20 + j * 46 + rng.uniform(-4, 4); c = h(rng.choice(['#FFF3D6', '#FFE2A6', '#F7B27C', '#FFF3D6', '#CFE0E6'])); cv.rect(sx + 2, sy + 3, sx + 42, sy + 41, h('#7E5A38')); cv.rect(sx, sy, sx + 40, sy + 38, c); cv.rect(sx, sy, sx + 40, sy + 5, dark(c, 0.10))
            w = words[k % len(words)]; k += 1; cv.text(sx + 20, sy + 21, w[:2], 14, h('#5A3A30')) if len(w) <= 2 else (cv.text(sx + 20, sy + 15, w[:2], 12.5, h('#5A3A30')), cv.text(sx + 20, sy + 28, w[2:4], 12.5, h('#5A3A30')))
            if rng.random() < 0.4: cv.line([(sx + 5, sy + 21), (sx + 35, sy + 19)], 1.6, h('#A8402A'))
            cv.ell(sx + 20, sy + 2, 3, 3, MUM)
    art['board'] = (1216, 1600)
    x0 = 1600; cv.rect(x0, a, x0 + 224, b, h('#5A2030')); cv.frame(x0 + 6, a + 6, x0 + 218, b - 6, 4, GOLD); cv.frame(x0 + 14, a + 14, x0 + 210, b - 14, 1.5, GOLD); cv.mum(x0 + 112, a + 112, 82, layers=3); art['banner'] = (1600, 1824)
    x0 = 1824; cv.rect(x0, a, x0 + 224, b, INK_D); cv.frame(x0 + 6, a + 6, x0 + 218, b - 6, 3, GOLD)                          # 星图
    for r in (30, 56, 84): cv.arc(x0 + 112, a + 112, r, r, 0, 360, 1.6, mix(GOLD, INK_D, 0.35))
    for i in range(12): an = i * math.pi / 6; cv.line([(x0 + 112 + math.cos(an) * 14, a + 112 + math.sin(an) * 14), (x0 + 112 + math.cos(an) * 96, a + 112 + math.sin(an) * 96)], 0.9, mix(GOLD, INK_D, 0.6))
    pts = [(x0 + 112 + math.cos(k * 2.4) * (24 + k * 5.4), a + 112 + math.sin(k * 2.4) * (24 + k * 5.4)) for k in range(14)]
    for p, q in zip(pts, pts[3:]): cv.line([p, q], 1.1, h('#8FA6CC'))
    for i, p in enumerate(pts): cv.ell(p[0], p[1], 3.4 if i % 3 else 5, 3.4 if i % 3 else 5, h('#FFF0C4'))
    art['stars'] = (1824, 2048)
    return cv.done(), {k: (v[0] / 2048, v[1] / 2048) for k, v in uv.items()}, {k: (v[0] / 2048, v[1] / 2048) for k, v in art.items()}


# ================================================================ 卡片屉、邮格
def cards_png(rng):
    cv = Cv(1024, 1024, INK_D, 2); S = 128
    for j in range(8):
        for i in range(8):
            x0, y0 = i * S, j * S; x1, y1 = x0 + S, y0 + S; base = mix(h('#34486F'), h('#3F5684'), rng.random())
            op = rng.random() < 0.10
            cv.rect(x0, y0, x1, y1, h('#1A2138')); a, b, c, d = x0 + 4, y0 + 4, x1 - 4, y1 - 4
            if op:                                                   # 半开的屉：看得见一排卡片
                cv.rect(a, b, c, b + 34, h('#141A2E'))
                for k in range(11): hh = rng.uniform(12, 24); cx = a + 8 + k * 9.6; cv.rect(cx, b + 34 - hh, cx + 8, b + 36, h(rng.choice(['#F3E6CB', '#E8D3A8', '#F7C08E', '#DCE4E6']))); cv.rect(cx + 6.6, b + 34 - hh, cx + 8, b + 36, h('#B89C74'))
                b += 32
            cv.rect(a, b, c, d, dark(base, 0.35)); cv.rect(a, b, c - 2, d - 3, base); cv.rect(a, b, c - 2, b + 3.4, lite(base, 0.34)); cv.rect(a, b, a + 3, d - 3, lite(base, 0.20))
            cv.frame(a + 9, b + 9, c - 9, d - 10, 1.6, dark(base, 0.34)); cv.frame(a + 10.4, b + 10.4, c - 10.2, d - 11.2, 1.1, lite(base, 0.20))
            m = (a + c) / 2; ly = b + 20; lw, lh = 31, 26
            cv.rect(m - lw - 3, ly - 1, m + lw + 5, ly + lh + 6, dark(base, 0.45)); cv.rect(m - lw - 4, ly - 4, m + lw + 4, ly + lh + 4, GOLD_D); cv.rect(m - lw - 4, ly - 4, m + lw + 3, ly + lh + 2.5, GOLD); cv.rect(m - lw - 4, ly - 4, m + lw + 3, ly - 2.4, GOLD_L); cv.rect(m - lw, ly, m + lw, ly + lh, h('#F6EACF'))
            cv.text(m, ly + lh / 2 - 0.5, f'{"甲乙丙丁戊己庚辛"[j]}{rng.randint(1, 99):02d}', 20, h('#4A2A22'))
            py = min(d - 24, ly + lh + 19); cv.ell(m, py + 3, 17, 11, dark(base, 0.5)); cv.ell(m, py, 16, 10.5, GOLD_D); cv.ell(m, py - 1.4, 15, 9, GOLD); cv.ell(m, py + 2.6, 11.5, 5.6, h('#4C3320')); cv.ell(m - 5, py - 6, 5.5, 1.8, GOLD_L)
            if rng.random() < 0.14 and not op: sx = a + rng.uniform(16, 70); cv.rect(sx, b - 1, sx + 11, b + 11, h('#FFF3D6')); cv.rect(sx, b + 8, sx + 11, b + 11, h('#F2B47A'))
    return cv.done()

def mail_png(rng):
    cv = Cv(1024, 1024, WALNUT_D, 2); S = 128
    for j in range(8):
        for i in range(8):
            x0, y0 = i * S, j * S; f = 8; a, b, c, d = x0 + f, y0 + f, x0 + S - f, y0 + S - f - 20
            fr = mix(h('#8A5A3C'), h('#9C6846'), rng.random()); cv.rect(x0, y0, x0 + S, y0 + S, fr); cv.rect(x0, y0, x0 + S, y0 + 2.6, lite(fr, 0.35)); cv.rect(x0, y0, x0 + 2.4, y0 + S, lite(fr, 0.22)); cv.rect(x0 + S - 2, y0, x0 + S, y0 + S, dark(fr, 0.38)); cv.rect(x0, y0 + S - 2, x0 + S, y0 + S, dark(fr, 0.42))
            cv.rect(a - 1.5, b - 1.5, c + 1.5, d + 1.5, dark(fr, 0.55)); cv.vgrad(a, b, c, d, h('#241019'), h('#4A2430')); cv.rect(a, d - 5, c, d, h('#6E4433'))
            k = rng.random(); W2 = c - a; H2 = d - b
            if k < 0.80:                                             # 斜插的信：露出封口三角和火漆
                n = rng.choice([1, 2, 2, 3, 4])
                for q in range(n):
                    e = h(rng.choice(['#F7EBD0', '#F1DFBB', '#FBF1DC', '#E9D3AC', '#D7DFE2', '#F3C79A'])); lean = rng.uniform(-0.10, 0.10); ex0 = a + 5 + q * rng.uniform(5, 11); ex1 = min(c - 3, ex0 + W2 * rng.uniform(0.70, 0.84)); ey = b + H2 * rng.uniform(0.20, 0.40) + (n - q) * 2.5; dy = (ex1 - ex0) * lean
                    cv.poly([(ex0 + 2, ey + 2), (ex1 + 3, ey + dy + 2), (ex1 + 3, d - 4), (ex0 + 2, d - 4)], h('#1E0D16')); cv.poly([(ex0, ey), (ex1, ey + dy), (ex1, d - 4), (ex0, d - 4)], e)
                    mx = (ex0 + ex1) / 2; my = ey + dy / 2 + H2 * 0.36; cv.line([(ex0 + 1, ey + 1), (mx, my), (ex1 - 1, ey + dy + 1)], 1.6, dark(e, 0.28)); cv.line([(ex0, ey + 0.6), (ex1, ey + dy + 0.6)], 1.6, lite(e, 0.6))
                    if q == n - 1 and rng.random() < 0.72: cv.ell(mx, my + 1, 7.4, 7.4, MUM_D); cv.ell(mx - 0.6, my, 6.2, 6.2, MUM); cv.ell(mx - 2, my - 2, 2, 2, MUM_L)
            elif k < 0.90:                                           # 捆着的一沓
                for q in range(7): yy = d - 7 - q * 8.5; cv.rect(a + 9 + rng.uniform(-2, 2), yy - 6.5, c - 9 + rng.uniform(-2, 2), yy, h(rng.choice(['#F7EBD0', '#EAD3A8', '#F3E3C2']))); cv.rect(a + 9, yy - 1.5, c - 9, yy, h('#B48F62'))
                cv.rect((a + c) / 2 - 3, d - 66, (a + c) / 2 + 3, d - 5, MUM)
            m = (x0 + x0 + S) / 2; ny = y0 + S - f - 11.5; cv.rrect(m - 26, ny - 1, m + 27, ny + 14, 3, dark(fr, 0.5)); cv.rrect(m - 27, ny - 2.5, m + 27, ny + 12.5, 3, GOLD); cv.rect(m - 24, ny - 1.8, m + 24, ny - 0.4, GOLD_L); cv.text(m, ny + 4.6, f'{rng.randint(1, 9999):04d}', 12.5, h('#4A2A1A'), SANS)
    return cv.done()


# ================================================================ 地面、地毯
def floor_wood(rng):
    N = 1024; cv = Cv(N, N, WALNUT_D, 2); CW = 256; TH = 64        # 人字拼地板：四列，斜率 ±45°，能无缝循环
    tones = [h('#8E5E40'), h('#9A6846'), h('#865638'), h('#A3714D'), h('#7E5036')]
    for col in range(4):
        s = 1 if col % 2 == 0 else -1; x0 = col * CW
        cs = [mix(rng.choice(tones), rng.choice(tones), rng.random()) for _ in range(16)]
        for k in range(-5, 21):
            c = cs[k % 16]; y = k * TH; yl, yr = (y, y + CW) if s > 0 else (y + CW, y)
            cv.poly([(x0, yl), (x0 + CW, yr), (x0 + CW, yr + TH), (x0, yl + TH)], dark(c, 0.42)); cv.poly([(x0 + 1.5, yl + 1.6), (x0 + CW - 1.5, yr + 1.6), (x0 + CW - 1.5, yr + TH - 1.6), (x0 + 1.5, yl + TH - 1.6)], c)
            cv.line([(x0 + 2, yl + 3), (x0 + CW - 2, yr + 3)], 2, lite(c, 0.20)); r2 = random.Random(1000 * col + (k % 16))
            for _ in range(5):
                t0 = r2.uniform(0.03, 0.6); t1 = t0 + r2.uniform(0.2, 0.38); o = r2.uniform(10, TH - 9); f = lambda t: yl + (yr - yl) * t + o
                cv.line([(x0 + CW * t0, f(t0)), (x0 + CW * (t0 + t1) / 2, f((t0 + t1) / 2) + r2.uniform(-3, 3)), (x0 + CW * t1, f(t1))], 1.6, dark(c, 0.16) if r2.random() < 0.6 else lite(c, 0.10))
        cv.rect(x0 - 1, 0, x0 + 1, N, dark(WALNUT, 0.55));
    cv.rect(N - 1, 0, N, N, dark(WALNUT, 0.55))
    return cv.done()

def floor_deep(rng):
    N = 1024; cv = Cv(N, N, h('#1C2540'), 2); S = 256; brass = h('#B08A45')   # 墨蓝石面 + 黄铜嵌线
    for j in range(4):
        for i in range(4):
            x, y = i * S, j * S; c = mix(h('#42557F'), h('#4C6190'), rng.random()) if (i + j) % 2 == 0 else mix(h('#33446A'), h('#3A4C75'), rng.random())
            cv.rect(x + 3, y + 3, x + S - 3, y + S - 3, c); cv.rect(x + 3, y + 3, x + S - 3, y + 6, lite(c, 0.18)); cv.rect(x + 3, y + 3, x + 6, y + S - 3, lite(c, 0.10)); cv.rect(x + 3, y + S - 7, x + S - 3, y + S - 3, dark(c, 0.22))
            if (i + j) % 2: cv.poly([(x + 20, y + S - 20), (x + S * 0.55, y + 20), (x + S * 0.72, y + 20), (x + 20 + S * 0.17, y + S - 20)], lite(c, 0.045))
            if (i + j) % 2 == 0: cv.frame(x + 34, y + 34, x + S - 34, y + S - 34, 2.4, brass); cv.mum(x + S / 2, y + S / 2, 30, lite(c, 0.20), lite(c, 0.28), dark(c, 0.12), brass, layers=1)
    for i in range(5):
        for j in range(5):
            x, y = i * S, j * S; cv.poly([(x - 26, y), (x, y - 26), (x + 26, y), (x, y + 26)], brass); cv.poly([(x - 21, y), (x, y - 21), (x + 21, y), (x, y + 21)], h('#E2CFA6')); cv.poly([(x - 10, y), (x, y - 10), (x + 10, y), (x, y + 10)], h('#C4622D'))
    return cv.done()

def floor_night(rng):
    N = 1024; cv = Cv(N, N, h('#2B2A35'), 2); PW = 128               # 旧木地板：缝里长草、落着花瓣
    tones = [h('#8C7768'), h('#7E6C66'), h('#96806C'), h('#857468')]
    for i in range(8):
        x = i * PW; joints = sorted(rng.sample(range(0, 1024, 64), 2)); segs = [(joints[0], joints[1]), (joints[1], joints[0] + N)]
        for (a, b) in segs:
            c = mix(rng.choice(tones), rng.choice(tones), rng.random())
            for sh in (0, -N):
                cv.rrect(x + 4, a + sh + 3, x + PW - 4, b + sh - 3, 4, c); cv.rect(x + 5, a + sh + 6, x + 10, b + sh - 6, lite(c, 0.16)); cv.rect(x + PW - 10, a + sh + 6, x + PW - 5, b + sh - 6, dark(c, 0.18))
                for yy in (a + sh + 16, b + sh - 18):
                    for xx in (x + 24, x + PW - 26): cv.ell(xx, yy, 3.6, 3.6, h('#4A3F48'))
            r2 = random.Random(a * 31 + i)
            for _ in range(7):
                ox = r2.uniform(18, PW - 18); y0 = r2.uniform(a + 20, max(a + 30, b - 220)); L = r2.uniform(80, 200); cc = dark(c, 0.16) if r2.random() < 0.6 else lite(c, 0.12)
                for sh in (0, -N): cv.line([(x + ox, y0 + sh), (x + ox + r2.uniform(-1, 1) * 5, y0 + L / 2 + sh), (x + ox, y0 + L + sh)], 1.7, cc)
    for _ in range(170):                                             # 缝里的草
        x = rng.randrange(8) * PW + rng.uniform(-3, 3); y = rng.uniform(0, N); g = h(rng.choice(['#5F7F56', '#7C9A62', '#46664E']))
        for sx in (0, N):
            for k in range(4): a = -math.pi / 2 + rng.uniform(-1.1, 1.1); L = rng.uniform(8, 22); cv.line([(x + sx, y), (x + sx + math.cos(a) * L, y + math.sin(a) * L)], 2.4, g)
    for _ in range(46):
        x, y, a = rng.uniform(14, N - 14), rng.uniform(14, N - 14), rng.uniform(0, 6.28); c = rng.choice([MUM, MUM_L, h('#F6C79A'), CREAM]); ux, uy = math.cos(a), math.sin(a); L = rng.uniform(7, 13); w = L * 0.34
        cv.poly([(x - ux * L, y - uy * L), (x - uy * w, y + ux * w), (x + ux * L, y + uy * L), (x + uy * w, y - ux * w)], c)
    return cv.done()

def carpet_png(rng):
    N = 1024; cv = Cv(N, N, WINE, 2); info = {}
    def runner(x0, x1, field, bd, acc, key):                          # 竖直方向循环
        w = x1 - x0; cv.rect(x0, 0, x1, N, dark(bd, 0.3)); cv.rect(x0 + 4, 0, x1 - 4, N, bd)
        for s in (0, 1):
            xx = x0 + 14 if s == 0 else x1 - 18; cv.rect(xx, 0, xx + 4, N, GOLD); xx = x0 + 46 if s == 0 else x1 - 50; cv.rect(xx, 0, xx + 4, N, GOLD); mx = x0 + 33 if s == 0 else x1 - 33
            for k in range(16): y = k * 64 + 32; cv.poly([(mx, y - 18), (mx + 10, y), (mx, y + 18), (mx - 10, y)], acc); cv.ell(mx, y + 32, 3.6, 3.6, GOLD_L)
        cv.rect(x0 + 54, 0, x1 - 54, N, field); m = (x0 + x1) / 2
        for k in range(4):
            y = k * 256 + 128
            cv.poly([(m, y - 118), (m + w * 0.31, y), (m, y + 118), (m - w * 0.31, y)], lite(field, 0.10)); cv.line([(m, y - 118), (m + w * 0.31, y), (m, y + 118), (m - w * 0.31, y), (m, y - 118)], 3, GOLD); cv.mum(m, y, 54, acc, lite(acc, 0.35), dark(acc, 0.35), layers=3)
            for s in (-1, 1):
                cv.mum(m + s * w * 0.27, y + 128, 17, lite(field, 0.22), lite(field, 0.3), field, GOLD, layers=1)
                for q in (-1, 1): cv.line([(m, y + q * 72), (m + s * 22, y + q * 84), (m + s * 34, y + q * 70)], 3, mix(GOLD, field, 0.25))
            cv.mum(m, y + 128, 14, GOLD, GOLD_L, GOLD_D, MUM, layers=1)
        info[key] = (x0 / N, x1 / N)
    # 圆毯的一瓣：横向是一个花瓣的夹角，纵向从边到圆心；先画它，越界的笔触会被后画的长毯盖住
    x0 = 768; w = 256; cv.rect(x0, 0, N, N, h('#7A2A38')); m = x0 + w / 2
    def petal(y0, y1, c, wid):
        pts = [(m + s * wid * f, y0 + (y1 - y0) * t) for s, seq in ((1, [(k / 24, max(0.0, math.sin(math.pi * (k / 24) ** 1.45)) ** 0.62) for k in range(25)]), (-1, [(k / 24, max(0.0, math.sin(math.pi * (k / 24) ** 1.45)) ** 0.62) for k in range(24, -1, -1)])) for t, f in seq]
        cv.poly(pts, c)
    cv.rect(x0, 0, N, 108, h('#4E1C2C')); cv.rect(x0, 10, N, 17, GOLD); cv.rect(x0, 88, N, 95, GOLD)
    for k in range(4): mx = x0 + 32 + 64 * k; cv.poly([(mx, 31), (mx + 13, 52), (mx, 73), (mx - 13, 52)], MUM)
    for k in range(5): cv.ell(x0 + 64 * k, 52, 4.6, 4.6, GOLD_L)
    petal(130, 640, MUM_D, 128); petal(134, 628, MUM, 118); petal(150, 560, MUM_L, 66); cv.line([(m, 180), (m, 590)], 5, h('#F9BE86'))
    cv.rect(x0, 668, N, 684, GOLD); cv.rect(x0, 684, N, 860, h('#4E1C2C')); cv.mum(m, 772, 62, CREAM, PAPER, h('#B89A78'));
    cv.rect(x0, 860, N, 876, GOLD); cv.rect(x0, 876, N, 990, h('#8A2F3C')); cv.rect(x0, 990, N, N, GOLD_D)
    for k in range(8): cv.rect(x0 + k * 32 + 10, 890, x0 + k * 32 + 22, 978, h('#A84A44'))
    info['medal'] = (x0 / N, 1.0); runner(0, 384, h('#8A2F3C'), h('#5A2030'), MUM, 'warm'); runner(384, 768, h('#2F4470'), h('#22304F'), h('#C9A24A'), 'cool')
    return cv.done(), info


# ================================================================ 镂空、发光、招牌
def foliage_png(rng):
    """镂空图集（带透明通道）：书页叶簇、菊丛、菊花正面、常春藤、草、单枚叶、黄铜花格。"""
    N = 1024; cv = Cv(N, N, (0, 0, 0, 0), 2, 'RGBA'); info = {}
    A = lambda c: tuple(c) + (255,)
    def leafpage(x, y, a, L, w, c):                                   # 一片书页叶：叶形的纸，带字行和折痕
        ux, uy = math.cos(a), math.sin(a); px, py = -uy, ux
        o = [(0.0, 0.0), (0.18, 0.62), (0.45, 1.0), (0.74, 0.80), (1.0, 0.06)]
        P = [(x + ux * L * t + px * w * f, y + uy * L * t + py * w * f) for t, f in o] + [(x + ux * L * t - px * w * f, y + uy * L * t - py * w * f) for t, f in reversed(o)]
        cv.d.polygon(cv._p([(p[0] + 1.5, p[1] + 2.5) for p in P]), fill=A(dark(c, 0.42))); cv.d.polygon(cv._p(P), fill=A(c))
        H = [(x + ux * L * t + px * w * f, y + uy * L * t + py * w * f) for t, f in o] + [(x + ux * L * t, y + uy * L * t) for t in (1.0, 0.0)]
        cv.d.polygon(cv._p(H), fill=A(dark(c, 0.10))); cv.line([(x, y), (x + ux * L * 0.98, y + uy * L * 0.98)], 1.6, A(dark(c, 0.38)))
        for k in range(3, 9):
            t = k / 10; f = 0.62 if 0.35 < t < 0.8 else 0.38
            for s in (-1, 1): cv.line([(x + ux * L * t + px * w * 0.12 * s, y + uy * L * t + py * w * 0.12 * s), (x + ux * L * (t - 0.02) + px * w * f * s, y + uy * L * (t - 0.02) + py * w * f * s)], 1.3, A(dark(c, 0.30)))
    pc = [h('#FBF0D6'), h('#F3E0B8'), h('#FFF7E6'), h('#EFD3A2'), h('#F6C79A'), h('#E4D6BE')]
    def cluster(x0, y0, S, seed, key, cols):
        r = random.Random(seed); m = (x0 + S / 2, y0 + S / 2); L = []
        for _ in range(84):
            a = r.uniform(0, 6.283); d = (r.random() ** 0.62) * S * 0.345 - S * 0.045; L.append((d, a))
        for d, a in sorted(L, reverse=True): leafpage(m[0] + math.cos(a) * d, m[1] + math.sin(a) * d, a + r.uniform(-0.8, 0.8), r.uniform(0.15, 0.205) * S, r.uniform(0.036, 0.052) * S, r.choice(cols))
        info[key] = (x0 / N, y0 / N, (x0 + S) / N, (y0 + S) / N)
    cluster(0, 0, 384, 11, 'leafA', pc); cluster(384, 0, 384, 12, 'leafB', pc)
    cluster(768, 0, 256, 13, 'leafC', [h('#8FA57A'), h('#7C9470'), h('#A9B98C'), h('#6B8468'), h('#F3E0B8')])
    # 菊丛侧面（512×320），叶 + 花
    def bush(x0, y0, W, H, seed, key, cream):
        r = random.Random(seed); base = y0 + H - 1
        for i in range(46):
            x = x0 + W * r.uniform(0.08, 0.92); hh = H * r.uniform(0.35, 0.86) * (1 - 0.45 * abs((x - x0) / W - 0.5) * 2); a = -math.pi / 2 + (x - (x0 + W / 2)) / W * 0.9
            ex, ey = x + math.cos(a) * hh, base + math.sin(a) * hh; cv.line([(x, base), (ex, ey)], 3.0, A(h(r.choice(['#4E6B45', '#5F7F52', '#3F5A40']))))
            for t in (0.3, 0.5, 0.7, 0.85):
                lx, ly = x + (ex - x) * t, base + (ey - base) * t; b = a + r.choice([-1, 1]) * r.uniform(0.7, 1.2); q = r.uniform(20, 34); w = q * 0.26; ux, uy = math.cos(b), math.sin(b); c = h(r.choice(['#5E8152', '#739865', '#4A6B49', '#86A872']))
                P = [(lx, ly), (lx + ux * q * 0.4 - uy * w, ly + uy * q * 0.4 + ux * w), (lx + ux * q * 0.62 - uy * w * 0.5, ly + uy * q * 0.62 + ux * w * 0.5), (lx + ux * q, ly + uy * q), (lx + ux * q * 0.62 + uy * w * 0.5, ly + uy * q * 0.62 - ux * w * 0.5), (lx + ux * q * 0.4 + uy * w, ly + uy * q * 0.4 - ux * w)]
                cv.d.polygon(cv._p(P), fill=A(c)); cv.line([(lx, ly), (lx + ux * q * 0.9, ly + uy * q * 0.9)], 1.2, A(lite(c, 0.25)))
        fl = []
        for i in range(15): x = x0 + W * r.uniform(0.10, 0.90); y = base - H * r.uniform(0.38, 0.86) * (1 - 0.35 * abs((x - x0) / W - 0.5) * 2); fl.append((y, x, r.uniform(17, 31)))
        for y, x, q in sorted(fl):
            q = min(q, x - x0 - 2, x0 + W - 2 - x, y - y0 - 2)
            if r.random() < cream: cv.mum(x, y, q, A(CREAM), A(PAPER), A(h('#B9976C')), A(GOLD_L), rot=r.random(), layers=3)
            else: cv.mum(x, y, q, A(MUM), A(MUM_L), A(MUM_D), A(GOLD_L), rot=r.random(), layers=3)
        info[key] = (x0 / N, y0 / N, (x0 + W) / N, (y0 + H) / N)
    _mix, _lite, _dark = mix, lite, dark
    globals()['mix'] = lambda a, b, t: _mix(a, b, t) + ((255,) if len(a) == 4 else ())
    globals()['lite'] = lambda c, t: _lite(c[:3], t) + ((255,) if len(c) == 4 else ())
    globals()['dark'] = lambda c, t: _dark(c[:3], t) + ((255,) if len(c) == 4 else ())
    bush(0, 384, 448, 288, 21, 'bushA', 0.15); bush(448, 384, 448, 288, 22, 'bushB', 0.45)
    for k, (cc, cl, cd) in enumerate(((MUM, MUM_L, MUM_D), (CREAM, PAPER, h('#B9976C')))):      # 菊花正面
        cv.mum(128 + k * 256, 800, 122, A(cc), A(cl), A(cd), A(GOLD_L), layers=4); info[f'mum{k}'] = (k * 256 / N, 672 / N, (k + 1) * 256 / N, 928 / N)
    globals()['mix'], globals()['lite'], globals()['dark'] = _mix, _lite, _dark
    r = random.Random(31); x0 = 896; cv.line([(960, 256)] + [(960 + 14 * math.sin(i * 0.8), 256 + i * 23) for i in range(1, 29)], 4, A(h('#6A5038')))   # 常春藤（竖条，上端为根）
    for i in range(62):
        t = i / 62; y = 262 + t * 640; b = r.uniform(0, 6.28); q = r.uniform(17, 26) * (1 - 0.35 * t); cx, cy = 960 + 14 * math.sin((y - 256) / 23 * 0.8) + math.cos(b) * 20, y; c = h(r.choice(['#5E8152', '#739865', '#4A6B49', '#93A86E', '#C98A4E']))
        cv.d.polygon(cv._p([(cx + math.cos(b + k * 2 * math.pi / 10 + 0.3) * q * (1.0 if k % 2 == 0 else 0.58), cy + math.sin(b + k * 2 * math.pi / 10 + 0.3) * q * (1.0 if k % 2 == 0 else 0.58)) for k in range(10)]), fill=A(c)); cv.line([(cx, cy), (cx + math.cos(b) * q * 0.8, cy + math.sin(b) * q * 0.8)], 1.3, A(lite(c, 0.3)))
    info['ivy'] = (898 / N, 256 / N, 1022 / N, 912 / N)
    r = random.Random(41)                                             # 草和小叶
    for i in range(60):
        x = 530 + r.uniform(0, 236); L = r.uniform(26, 88); a = -math.pi / 2 + r.uniform(-0.45, 0.45); c = h(r.choice(['#6E9160', '#8AAB72', '#557A54'])); cv.d.polygon(cv._p([(x - 3.6, 927), (x + 3.6, 927), (x + math.cos(a) * L, 927 + math.sin(a) * L)]), fill=A(c))
    info['grass'] = (520 / N, 832 / N, 776 / N, 928 / N)
    # 黄铜花格（栏杆、闸门用，竖直方向和横向都能接）
    x0, y0 = 520, 676; S = 148
    for k in (0, 1):
        ox = x0 + k * S
        for (a, b, c, d) in ((0, 0, S, 6), (0, S - 6, S, S), (0, 0, 5, S), (S - 5, 0, S, S)): cv.d.rectangle([(ox + a) * 2, (y0 + b) * 2, (ox + c) * 2 - 1, (y0 + d) * 2 - 1], fill=A(GOLD_D))
        for r0 in (64, 40): cv.arc(ox + S / 2, y0 + S / 2, r0, r0, 0, 360, 6, A(GOLD))
        for q in range(12): a = q * math.pi / 6; cv.line([(ox + S / 2 + math.cos(a) * 38, y0 + S / 2 + math.sin(a) * 38), (ox + S / 2 + math.cos(a) * 66, y0 + S / 2 + math.sin(a) * 66)], 4.5, A(GOLD))
        for (sx, sy) in ((0, 0), (S, 0), (0, S), (S, S)): cv.line([(ox + sx, y0 + sy), (ox + S / 2 + (sx - S / 2) * 0.60, y0 + S / 2 + (sy - S / 2) * 0.60)], 5, A(GOLD_D))
        for q in range(12):
            a = q * math.pi / 6; cv.d.polygon(cv._p([(ox + S / 2 + math.cos(a + e) * rr, y0 + S / 2 + math.sin(a + e) * rr) for e, rr in ((-0.10, 8), (-0.2, 24), (0, 34), (0.2, 24), (0.10, 8))]), fill=A(GOLD_L))
        cv.ell(ox + S / 2, y0 + S / 2, 9, 9, A(MUM_L))
    info['lattice'] = (x0 / N, y0 / N, (x0 + 2 * S) / N, (y0 + S) / N)
    # 垂花（一串花瓣流苏）和落页剪影
    for i in range(9): a = i * 0.7; leafpage(60 + (i % 5) * 104, 962 + (i // 5) * 34, 0.2 * math.sin(a), 62, 13, pc[i % 6])
    im = cv.done()
    # 透明处填邻近色，缩小时不出黑边
    rgb = im.convert('RGB'); al = im.getchannel('A'); solid = al.point(lambda v: 255 if v > 200 else 0); fill = Image.composite(rgb, Image.new('RGB', im.size, (0, 0, 0)), solid); w = solid
    for rad in (2, 4, 8, 16, 32):
        fb = fill.filter(ImageFilter.BoxBlur(rad)); wb = w.filter(ImageFilter.BoxBlur(rad))
        px = Image.merge('RGB', [Image.eval(Image.new('L', im.size), lambda v: v)] * 3)
        import numpy as np
        F = np.asarray(fb, float); Wt = np.asarray(wb, float)[..., None] / 255; G = np.where(Wt > 0.004, F / np.maximum(Wt, 0.004), 0).clip(0, 255); have = np.asarray(w)[..., None] > 0
        out = np.where(have, np.asarray(fill, float), G); fill = Image.fromarray(out.astype('uint8')); w = Image.fromarray(((Wt[..., 0] > 0.004) | have[..., 0]).astype('uint8') * 255)
    fill = Image.composite(rgb, fill, al.point(lambda v: 255 if v > 140 else 0)); fill.putalpha(al); return fill, info

def glow_png(rng):
    """发光材质（kind lamp）的图集：写着字的纸页、绿灯罩、灯泡、月光窗、引路灯花、花窗、信封、台灯光。"""
    N = 1024; cv = Cv(N, N, h('#FFE9BE'), 2); info = {}
    def reg(k, x0, y0, x1, y1): info[k] = ((x0 + 1.5) / N, (y0 + 1.5) / N, (x1 - 1.5) / N, (y1 - 1.5) / N)
    texts = [['今天很好。', '今天平常。', '今天很好。'], ['你说没事。', '我不信。', '早点睡。'], ['其实我', '其实我', '其实我'], ['谢谢你', '坐在旁边', '没有问'], ['对不起，', '我说了', '「是的」'], ['第四十二页', '那道折痕', '是我捏的'], ['下雨了。', '伞在门口。', '不用还。'], ['我只是', 'AI', '（划掉）']]
    for i, t in enumerate(texts):                                     # 八张便签，都改过
        x0, y0 = (i % 4) * 128, (i // 4) * 160; cv.rect(x0, y0, x0 + 128, y0 + 160, h('#FFF2D4')); cv.vgrad(x0, y0 + 120, x0 + 128, y0 + 160, h('#FFF2D4'), h('#FFDFA8'))
        for k in range(5): cv.rect(x0 + 10, y0 + 36 + k * 26, x0 + 118, y0 + 37.4 + k * 26, h('#EBCB98'))
        for k, s in enumerate(t):
            cv.text(x0 + 64, y0 + 26 + k * 40, s, min(25, 108 / max(1, len(s))), h('#8A4B2D'))
            if (k == 2 if i == 6 else k < 2 and (k == 0 or i % 2)): w = min(25, 108 / len(s)) * len(s) / 2; cv.line([(x0 + 64 - w, y0 + 29 + k * 40), (x0 + 64, y0 + 24 + k * 40), (x0 + 64 + w, y0 + 28 + k * 40)], 3, h('#C4622D'))
        reg(f'note{i}', x0, y0, x0 + 128, y0 + 160)
    x0, y0 = 512, 0                                                   # 绿玻璃灯罩（纵向：上缘→下缘）
    cv.vgrad(x0, y0, x0 + 128, y0 + 128, h('#2F8A63'), h('#7FE0A6')); cv.rect(x0, y0 + 26, x0 + 128, y0 + 36, h('#A8F0C4')); cv.rect(x0, y0 + 114, x0 + 128, y0 + 128, h('#E9FFD8')); reg('green', x0, y0, x0 + 128, y0 + 128)
    x0 = 640; cv.vgrad(x0, 0, x0 + 64, 128, h('#FFF8E0'), h('#FFC86E')); reg('bulb', x0, 0, x0 + 64, 128)
    x0 = 704; cv.rect(x0, 0, x0 + 64, 64, h('#FFF3D6')); reg('slip', x0, 0, x0 + 64, 64); cv.rect(x0, 64, x0 + 64, 128, h('#FFA25E')); reg('slip2', x0, 64, x0 + 64, 128)
    x0 = 768                                                          # 月光窗：蓝白渐变 + 窗棂 + 月亮
    cv.vgrad(x0, 0, x0 + 256, 384, h('#5E7FC0'), h('#D6E6FA')); cv.ell(x0 + 172, 92, 44, 44, h('#EAF3FF')); cv.ell(x0 + 172, 92, 36, 36, h('#FFFDF0'))
    for i in range(6): cv.ell(x0 + 40 + i * 38, 262 + (i % 3) * 16, 44, 17, h('#C2D6F4'))
    for i in range(1, 4): cv.rect(x0 + i * 64 - 3, 0, x0 + i * 64 + 3, 384, h('#3B4A74'))
    for i in range(1, 6): cv.rect(x0, i * 64 - 3, x0 + 256, i * 64 + 3, h('#3B4A74'))
    cv.frame(x0, 0, x0 + 256, 384, 6, h('#3B4A74')); reg('window', x0, 0, x0 + 256, 384)
    x0, y0 = 0, 320                                                   # 引路灯：地上的一朵光
    cv.rect(x0, y0, x0 + 192, y0 + 192, h('#C46A30')); cv.mum(x0 + 96, y0 + 96, 94, h('#FFB25A'), h('#FFF0B8'), h('#F08A3C'), h('#FFFBE6'), layers=3); reg('guide', x0, y0, x0 + 192, y0 + 192)
    x0, y0 = 192, 320                                                 # 信封
    cv.rect(x0, y0, x0 + 192, y0 + 128, h('#FFF1D0')); cv.line([(x0, y0), (x0 + 96, y0 + 74), (x0 + 192, y0)], 4, h('#E2BC82')); cv.line([(x0, y0 + 128), (x0 + 72, y0 + 58)], 3, h('#EFD2A0')); cv.line([(x0 + 192, y0 + 128), (x0 + 120, y0 + 58)], 3, h('#EFD2A0')); cv.mum(x0 + 96, y0 + 72, 22, layers=2); reg('letter', x0, y0, x0 + 192, y0 + 128)
    x0, y0 = 192, 448; cv.rect(x0, y0, x0 + 192, y0 + 64, h('#FFF1D0')); cv.text(x0 + 96, y0 + 32, '你  收', 30, h('#8A4B2D')); reg('letter2', x0, y0, x0 + 192, y0 + 64)
    x0, y0 = 384, 320; cv.vgrad(x0, y0, x0 + 128, y0 + 192, h('#FFF6D8'), h('#FFB765'))                                        # 灯笼格
    for i in range(3): cv.rect(x0 + i * 62, y0, x0 + i * 62 + 4, y0 + 192, h('#6E4A24'))
    for yy in (0, 62, 126, 188): cv.rect(x0, y0 + yy, x0 + 128, y0 + yy + 4, h('#6E4A24'))
    reg('lantern', x0, y0, x0 + 128, y0 + 192)
    x0, y0 = 512, 128; cv.vgrad(x0, y0, x0 + 256, y0 + 128, h('#FF8A3C'), h('#FFD27A'))                                         # 炉火
    r = random.Random(5)
    for i in range(16):
        x = x0 + 8 + i * 16; hh = r.uniform(40, 116); cv.poly([(x - 16, y0 + 128), (x - 9, y0 + 128 - hh * 0.5), (x, y0 + 128 - hh), (x + 9, y0 + 128 - hh * 0.5), (x + 16, y0 + 128)], h('#FFE08A') if i % 2 else h('#FFB04E'))
    cv.rect(x0, y0 + 116, x0 + 256, y0 + 128, h('#FFF3C0')); reg('fire', x0, y0, x0 + 256, y0 + 128)
    x0, y0 = 512, 256; cv.vgrad(x0, y0, x0 + 256, y0 + 256, h('#9FB8E8'), h('#E6F0FF')); reg('moon', x0, y0, x0 + 256, y0 + 256)
    x0, y0 = 768, 384; cv.vgrad(x0, y0, x0 + 256, y0 + 128, h('#FFF2C8'), h('#FFC67A')); reg('warm', x0, y0, x0 + 256, y0 + 128)
    x0, y0 = 0, 512                                                   # 菊花大花窗 512×512
    cv.rect(x0, y0, x0 + 512, y0 + 512, h('#2A2140')); m = (x0 + 256, y0 + 256); cv.ell(m[0], m[1], 252, 252, h('#3B2C4E'))
    for ring_i, (r0, r1, n, cs) in enumerate(((196, 246, 24, ['#F2A65C', '#8FB3E8', '#FFE2A6', '#C46A8A']), (120, 190, 24, ['#FFB765', '#F28A48', '#FFD49A']), (52, 114, 12, ['#FFD27A', '#F59A5C']))):
        for i in range(n):
            a0 = 2 * math.pi * i / n + 0.012 * (3 - ring_i); a1 = 2 * math.pi * (i + 1) / n - 0.012 * (3 - ring_i); mid = (a0 + a1) / 2; c = h(cs[i % len(cs)])
            def pet(k):
                return [(m[0] + math.cos(mid + sg * (a1 - a0) / 2 * f * k) * (r0 + (r1 - r0) * (0.5 + (t - 0.5) * k)), m[1] + math.sin(mid + sg * (a1 - a0) / 2 * f * k) * (r0 + (r1 - r0) * (0.5 + (t - 0.5) * k))) for sg, seq in ((1, Q), (-1, Q[::-1])) for t, f in seq]
            Q = [(0.0, 0.34), (0.2, 0.66), (0.45, 0.94), (0.68, 1.0), (0.84, 0.86), (0.95, 0.52), (1.0, 0.0)]
            cv.poly(pet(1.0), c); cv.poly(pet(0.62), lite(c, 0.30))
    cv.ell(m[0], m[1], 46, 46, h('#FFF3C8')); cv.arc(m[0], m[1], 50, 50, 0, 360, 7, h('#2A2140')); reg('rose', x0, y0, x0 + 512, y0 + 512)
    x0, y0 = 512, 512                                                 # 屏幕/目录终端面板
    cv.rect(x0, y0, x0 + 256, y0 + 192, h('#1E2C36')); cv.frame(x0 + 5, y0 + 5, x0 + 251, y0 + 187, 3, h('#3FBF7F')); cv.text(x0 + 128, y0 + 32, '目录检索', 28, h('#A8F0C4'))
    for k in range(3): cv.rect(x0 + 26, y0 + 60 + k * 40, x0 + 230, y0 + 90 + k * 40, h('#274A44')); cv.text(x0 + 60, y0 + 75 + k * 40, '一二三'[k], 20, h('#7FE0A6')); cv.rect(x0 + 92, y0 + 72 + k * 40, x0 + 92 + 110 - k * 18, y0 + 77 + k * 40, h('#7FE0A6'))
    reg('screen', x0, y0, x0 + 256, y0 + 192)
    x0, y0 = 768, 512; cv.rect(x0, y0, x0 + 256, y0 + 256, h('#FFF1D0')); cv.mum(x0 + 128, y0 + 128, 118, h('#F59A5C'), h('#FFD49A'), h('#D9702F'), layers=4); reg('mumglow', x0, y0, x0 + 256, y0 + 256)
    return cv.done(), info

SIGNS = [  # (键, 文字, 宽, 高, 样式)
    ('lib', '静默书库', 512, 160, 'gold'), ('z1', '一区 开架阅览', 512, 112, 'walnut'), ('z2', '二区 目录深井', 512, 112, 'blue'), ('z3', '三区 夜读温室', 512, 112, 'green'), ('boss', '未寄出室', 512, 160, 'gold'),
    ('quiet', '请保持安静', 256, 80, 'cream'), ('desk', '借还处', 256, 80, 'walnut'), ('pull', '请轻拉橘色书脊', 320, 72, 'cream'), ('index', '目录检索', 256, 72, 'blue'), ('short', '归途近路', 256, 72, 'cream'),
    ('up', '往 露台', 192, 64, 'walnut'), ('down', '往 井底', 192, 64, 'blue')]

def sign_png(rng):
    N = 1024; cv = Cv(N, N, WALNUT_D, 2); info = {}; x = y = 0; rowh = 0
    def reg(k, x0, y0, x1, y1): info[k] = ((x0 + 1) / N, (y0 + 1) / N, (x1 - 1) / N, (y1 - 1) / N)
    st = {'gold': (h('#5A2030'), GOLD_L, GOLD), 'walnut': (h('#6B4029'), CREAM, GOLD), 'blue': (h('#24345A'), h('#FFE9BE'), GOLD), 'green': (h('#2E4A44'), h('#FFE9BE'), h('#D9793E')), 'cream': (h('#F6E8C8'), h('#7A3A24'), MUM)}
    for k, t, w, hh, s in SIGNS:
        if x + w > N: x = 0; y += rowh; rowh = 0
        bg, fg, bd = st[s]; cv.rect(x, y, x + w, y + hh, dark(bg, 0.35)); cv.rect(x + 2, y + 2, x + w - 2, y + hh - 2, bg); cv.frame(x + 7, y + 7, x + w - 7, y + hh - 7, 3, bd); cv.frame(x + 13, y + 13, x + w - 13, y + hh - 13, 1.2, bd)
        f = min(hh * 0.52, (w - 84) / max(1, len(t.replace(' ', '')) + 0.4 * t.count(' '))); cv.text(x + w / 2, y + hh / 2 - 1, t, f, fg)
        for sx in (x + 27, x + w - 27): cv.mum(sx, y + hh / 2, min(13, hh * 0.17), MUM if s != 'cream' else MUM, MUM_L, MUM_D)
        reg(k, x, y, x + w, y + hh); x += w; rowh = max(rowh, hh)
    y += rowh; x = 0                                                  # 馆内导览板
    cv.rect(0, y, 512, y + 288, h('#F6E8C8')); cv.frame(6, y + 6, 506, y + 282, 4, MUM_D); cv.text(256, y + 38, '馆内导览', 38, h('#7A3A24')); cv.rect(60, y + 64, 452, y + 67, MUM)
    for i, (a, b, c) in enumerate((('一区', '开架阅览', '#8A4B2D'), ('二区', '目录深井', '#2C3D62'), ('三区', '夜读温室', '#3F6A56'), ('深处', '未寄出室', '#8E3F22'))):
        yy = y + 96 + i * 46; cv.rrect(40, yy - 17, 132, yy + 17, 6, h(c)); cv.text(86, yy - 1, a, 25, CREAM); cv.text(258, yy - 1, b, 29, h('#4A2A22')); cv.poly([(430, yy - 10), (456, yy), (430, yy + 10)], h(c)); cv.rect(396, yy - 3, 432, yy + 3, h(c))
    reg('guide', 0, y, 512, y + 288)
    px, py = 512, y; codes = [f'{a}·{b}' for a in '甲乙丙丁戊己庚辛' for b in ('谢', '歉', '念', '问')]              # 架号牌 32 张
    for i, t in enumerate(codes):
        x0 = px + (i % 4) * 128; y0 = py + (i // 4) * 48
        if y0 + 48 > N: break
        cv.rect(x0, y0, x0 + 128, y0 + 48, GOLD_D); cv.rect(x0 + 2, y0 + 2, x0 + 126, y0 + 45, GOLD); cv.rect(x0 + 6, y0 + 6, x0 + 122, y0 + 42, h('#FBF0D6')); cv.text(x0 + 64, y0 + 23, t, 27, h('#5A2A22')); reg(f'code{i}', x0, y0, x0 + 128, y0 + 48)
    info['ncode'] = i
    return cv.done(), info


def make_all(out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True); atlas = {}
    def save(im, name): im.save(out / name, optimize=True)
    im, atlas['books'] = books_png(random.Random(101)); save(im, 'books.png')
    im, atlas['trim'], atlas['art'] = trim_png(random.Random(102)); save(im, 'trim.png')
    save(cards_png(random.Random(103)), 'cards.png'); save(mail_png(random.Random(104)), 'mail.png')
    save(floor_wood(random.Random(105)), 'floor_wood.png'); save(floor_deep(random.Random(106)), 'floor_deep.png'); save(floor_night(random.Random(107)), 'floor_night.png')
    im, atlas['carpet'] = carpet_png(random.Random(108)); save(im, 'carpet.png')
    im, atlas['foliage'] = foliage_png(random.Random(109)); save(im, 'foliage.png')
    im, atlas['glow'] = glow_png(random.Random(110)); save(im, 'glow.png')
    im, atlas['sign'] = sign_png(random.Random(111)); save(im, 'sign.png')
    return atlas

if __name__ == '__main__':
    import sys, time, json
    t = time.time(); a = make_all(sys.argv[1]); print('textures', round(time.time() - t, 1), 's'); print(json.dumps({k: (list(v) if isinstance(v, dict) else len(v)) for k, v in a.items()}, ensure_ascii=False)[:600])
