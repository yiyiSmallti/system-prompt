"""二维绘图工具：固定版本的开源字体、超采样画布、图集打包。只依赖 numpy / pillow / fonttools。

字体只用来把字画进贴图，不进仓库：npm 上的字体包按版本和 sha512 取一次放进缓存；
Noto CJK、霞鹜文楷、Unifont 用系统包（fonts-noto-cjk fonts-noto-cjk-extra fonts-lxgw-wenkai fonts-unifont）。
"""
import base64, hashlib, io, json, math, os, random, tarfile, urllib.request
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

CACHE = Path(os.environ.get('SP_CACHE', Path.home() / '.cache' / 'sp_shopping'))
NPM = {  # 字体名: (包, 版本, 文件名里要有的字样, sha512)
    'kuaile': ('@fontsource/zcool-kuaile', '5.3.1', '-400-', 'bu6Lk4hQE42fC/Ub0i02kHRqFe48jvW3KSwkmGJC73ieFXqCtcr0tI2TFDLJK/atDVgo78rE/wb4lcKYvjQZ7Q=='),
    'huangyou': ('@fontsource/zcool-qingke-huangyou', '5.3.1', '-400-', 'PLS/PzS2KR8VlkugJmUWe/zNahpOxYTqAJvSnuT2dePZiNVXIXeMOlAjt3sI3+cxFRLA/FpeoXW82wvVe6wxNQ=='),
    'xiaowei': ('@fontsource/zcool-xiaowei', '5.3.1', '-400-', 'CMeScckBLTo45L5pB+8w9/uXw+5qrd12GwI4mHzf7uA/8myJA4ttlJTnMEcjywjQJFURig+voJnIFxngV8JrMg=='),
    'mashan': ('@fontsource/ma-shan-zheng', '5.3.2', '-400-', '/x334MDLjSHKFl3RJXESY7wEC/TrhDvoKoURbY5O30a4WWUZf1C92vmTetkOT+lPr4zOe/dDTdur28jUghxMIw=='),
    'longcang': ('@fontsource/long-cang', '5.3.1', '-400-', 'b25H6IY3DH9fG8LDHQ8jxRqyXKOk3EoN4x8/86JbtqjMpWtlUHwPxDDn3sMRI8sTUBBmi8li1gfC17lmVCRHVw=='),
    'zhimang': ('@fontsource/zhi-mang-xing', '5.3.1', '-400-', 'AA3GAngMQH3wKgmgqfEd2HARgyN0Ga6nBhLUHoLZB0xt6Lbn9zXIpXbXelmj8pzuIr7jFQmNAeRAgUCFtrgGlA=='),
    'press': ('@fontsource/press-start-2p', '5.3.1', '-400-', 'dyMnUtvCuQsIDrPk77UkTeqzw2YO+7wsmOJcxaGlf3s1WQ6WDXqVO3SBpkBfZZLvUtegLAKkbRoMyUZK7g+OSA=='),
    'monoton': ('@fontsource/monoton', '5.3.1', '-400-', '45Ftor3KVy3uoOrcKZpdPBMT0dWOqVfDCrVpLJPCqN12NzPXQbWpEGwkV7ZjvwE0jS4I4a++g0DL9AMBg5vGig=='),
    'pacifico': ('@fontsource/pacifico', '5.3.1', '-400-', 't6Eh849ji8bdklgZONk3s2ycykL5cBwzFInPBtAgoEOBZDwzRxj44xw93nP8FfORqc5k3GNIJe/8N1rMNVKPuQ=='),
    'bungee': ('@fontsource/bungee', '5.3.1', '-400-', 'F7CyyMN6ubuoWDWUMfwJlVYU1fDuCBzXGXAJ9f5G0mwNZX/J/sIbgKkQOvTIGoOIg7urE5mr2QUyu9gvVhXTvQ=='),
    'lobster': ('@fontsource/lobster', '5.3.1', '-400-', 'y4FQ0t0JMO/F8ay9NzqGhHDS506x66YAV8LdDaMR39xwPIcDlZ24ZOx2ql/XsIViYNKUv8XaAxewlPGC8Yk7PQ=='),
    'righteous': ('@fontsource/righteous', '5.3.1', '-400-', 'fVbPFYEW2YjmaV2x87wdT42JaC1247ok3FAEi6SiXpJJh32N5gAMIbLQp1ML5wk/4ocmMCychUr9Ht4bFTKSOA=='),
    'fredoka': ('@fontsource/fredoka', '5.3.1', '-700-', 'SlxQ/5ycMIup/ydXYrXJylo2b1Mw9h4efFKtbJQc2HsKtJDz0229qr5wY7McOiwIxpY5xJKBk6y+sLyOAf1E+g=='),
    'dyh': ('@chinese-fonts/dyh', '3.0.0', '', '7Q2U5TrP63mqju4iFZ/1r3gcYYvi1Ixmil0BV6DahnxRjesZQjbYNccYgfKrqAKEcskl3mzCQCs81EZv/sjZdw=='),
}
SYS = {  # 字体名: (文件, 字体集序号)；序号 2 是简体中文
    'hei': ('/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc', 2),
    'heib': ('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', 2),
    'heim': ('/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc', 2),
    'song': ('/usr/share/fonts/opentype/noto/NotoSerifCJK-Black.ttc', 2),
    'songm': ('/usr/share/fonts/opentype/noto/NotoSerifCJK-SemiBold.ttc', 2),
    'kai': ('/usr/share/fonts/truetype/lxgw-wenkai/LXGWWenKai-Bold.ttf', 0),
    'uni': ('/usr/share/fonts/opentype/unifont/unifont.otf', 0),
}


class Family:
    """一套字体。网页字体按字切成很多小文件，这里按字找到对应的那一份。"""

    def __init__(self, name):
        self.name, self.cache = name, {}
        if name in SYS:
            path, self.index = SYS[name]
            if not os.path.exists(path):
                raise SystemExit(f'缺字体 {path}：先 apt-get install -y fonts-noto-cjk fonts-noto-cjk-extra fonts-lxgw-wenkai fonts-unifont')
            self.data, self.where = [Path(path).read_bytes()], None
            return
        self.index = 0
        folder = CACHE / 'fonts' / name
        table = folder / 'chars.json'
        if not table.exists():
            self._fetch(name, folder, table)
        self.where = {int(k): v for k, v in json.loads(table.read_text()).items()}
        self.data = [(folder / f'{i}.ttf').read_bytes() for i in range(max(self.where.values()) + 1)]

    @staticmethod
    def _fetch(name, folder, table):
        from fontTools.ttLib import TTFont
        package, version, needle, digest = NPM[name]
        url = f'https://registry.npmjs.org/{package}/-/{package.split("/")[-1]}-{version}.tgz'
        blob = urllib.request.urlopen(url, timeout=120).read()
        if base64.b64encode(hashlib.sha512(blob).digest()).decode() != digest:
            raise SystemExit(f'{url} 校验不符')
        folder.mkdir(parents=True, exist_ok=True)
        where, count = {}, 0
        with tarfile.open(fileobj=io.BytesIO(blob)) as tar:  # 只在内存里读，不解包到磁盘
            for member in sorted((m for m in tar.getmembers() if m.name.endswith('.woff2') and needle in m.name), key=lambda m: m.name):
                font = TTFont(io.BytesIO(tar.extractfile(member).read()))
                fresh = [c for c in font.getBestCmap() if c not in where]
                if not fresh:
                    continue
                font.flavor = None
                font.save(folder / f'{count}.ttf')
                where.update({c: count for c in fresh})
                count += 1
        table.write_text(json.dumps(where, sort_keys=True))

    def font(self, ch, size):
        part = 0 if self.where is None else self.where.get(ord(ch))
        if part is None:  # 花体字库常缺间隔号、破折号，用黑体补；补了哪些字记在 MISSING 里，构建时打印
            MISSING.add((self.name, ch))
            return family('heib').font(ch, size)
        if (part, size) not in self.cache:
            self.cache[part, size] = ImageFont.truetype(io.BytesIO(self.data[part]), size, index=self.index)
        return self.cache[part, size]


_families = {}
MISSING = set()


def family(name):
    if name not in _families:
        _families[name] = Family(name)
    return _families[name]


def rgb(c):
    if isinstance(c, str):
        c = c.lstrip('#')
        return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    return tuple(int(round(v)) for v in c[:3])


def mix(a, b, t):
    a, b = rgb(a), rgb(b)
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


def spline(points, closed=True, steps=10):
    """Catmull-Rom 曲线，画鲸鱼、猫、云这类圆润的形状。"""
    n, out = len(points), []
    for i in range(n if closed else n - 1):
        p = [points[(i + k) % n] if closed else points[min(max(i + k, 0), n - 1)] for k in (-1, 0, 1, 2)]
        for s in range(steps):
            t = s / steps
            out.append(tuple(.5 * (2 * p[1][a] + (p[2][a] - p[0][a]) * t + (2 * p[0][a] - 5 * p[1][a] + 4 * p[2][a] - p[3][a]) * t * t
                                   + (3 * p[1][a] - p[0][a] - 3 * p[2][a] + p[3][a]) * t ** 3) for a in (0, 1)))
    return out if closed else out + [tuple(points[-1])]


class C:
    """一块画布，坐标用成品像素，内部放大 ss 倍再缩回来。cut=True 时带透明通道（镂空贴图）。"""

    def __init__(self, w, h, bg='#FFFFFF', ss=3, cut=False):
        self.w, self.h, self.k = w, h, ss
        self.im = Image.new('RGB', (w * ss, h * ss), rgb(bg))
        self.al = Image.new('L', self.im.size, 0) if cut else None

    # —— 底层：一切都走蒙版，才能支持半透明和渐变 ——
    def _box(self, x0, y0, x1, y1, pad=0):
        k = self.k
        return (max(0, math.floor(x0 * k - pad)), max(0, math.floor(y0 * k - pad)),
                min(self.im.width, math.ceil(x1 * k + pad)), min(self.im.height, math.ceil(y1 * k + pad)))

    def _put(self, mask, box, c, a=1.):
        if box[2] <= box[0] or box[3] <= box[1]:
            return
        if a < 1:
            mask = mask.point(lambda v: int(v * a))
        if isinstance(c, Image.Image):
            self.im.paste(c, box[:2], mask)
        else:
            self.im.paste(rgb(c), box, mask)
        if self.al is not None:
            self.al.paste(255, box, mask)

    def _shape(self, x0, y0, x1, y1, c, a, draw, blur=0, pad=2):
        box = self._box(x0, y0, x1, y1, pad + blur * self.k * 3)
        if box[2] <= box[0] or box[3] <= box[1]:
            return
        mask = Image.new('L', (box[2] - box[0], box[3] - box[1]), 0)
        draw(ImageDraw.Draw(mask), lambda x, y: (x * self.k - box[0], y * self.k - box[1]))
        if blur:
            mask = mask.filter(ImageFilter.GaussianBlur(blur * self.k))
        self._put(mask, box, c, a)

    # —— 图形 ——
    def rect(self, x0, y0, x1, y1, c, r=0, a=1., blur=0):
        def draw(d, t):
            if r:
                d.rounded_rectangle([t(x0, y0), t(x1, y1)], r * self.k, fill=255)
            else:
                (p, q), (s, u) = t(x0, y0), t(x1, y1)
                d.rectangle([p, q, s - 1, u - 1], fill=255)
        self._shape(x0, y0, x1, y1, c, a, draw, blur)
        return self

    def ring(self, x0, y0, x1, y1, c, w=2, r=0, a=1., blur=0):
        self._shape(x0, y0, x1, y1, c, a, lambda d, t: d.rounded_rectangle([t(x0, y0), t(x1, y1)], r * self.k, outline=255, width=max(1, round(w * self.k))), blur)
        return self

    def ell(self, x, y, rx, c, ry=None, a=1., blur=0, w=0):
        ry = rx if ry is None else ry

        def draw(d, t):
            b = [t(x - rx, y - ry), t(x + rx, y + ry)]
            d.ellipse(b, outline=255, width=round(w * self.k)) if w else d.ellipse(b, fill=255)
        self._shape(x - rx, y - ry, x + rx, y + ry, c, a, draw, blur)
        return self

    def poly(self, pts, c, a=1., blur=0, smooth=False):
        pts = spline(pts) if smooth else pts
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        self._shape(min(xs), min(ys), max(xs), max(ys), c, a, lambda d, t: d.polygon([t(*p) for p in pts], fill=255), blur)
        return self

    def line(self, pts, c, w=2, a=1., blur=0, smooth=False, cap=True):
        pts = spline(pts, False) if smooth else pts
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]

        def draw(d, t):
            q = [t(*p) for p in pts]
            d.line(q, fill=255, width=max(1, round(w * self.k)), joint='curve')
            if cap:
                for x, y in (q[0], q[-1]):
                    h = w * self.k / 2
                    d.ellipse([x - h, y - h, x + h, y + h], fill=255)
        self._shape(min(xs) - w, min(ys) - w, max(xs) + w, max(ys) + w, c, a, draw, blur)
        return self

    def arc(self, x, y, r, a0, a1, c, w=2, a=1., blur=0):
        n = max(6, int(abs(a1 - a0) / 6))
        return self.line([(x + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), y + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)], c, w, a, blur)

    def star(self, x, y, r, c, n=4, inner=.32, rot=-90, a=1., blur=0):
        return self.poly([(x + (r if i % 2 == 0 else r * inner) * math.cos(math.radians(rot + 180 * i / n)),
                           y + (r if i % 2 == 0 else r * inner) * math.sin(math.radians(rot + 180 * i / n))) for i in range(2 * n)], c, a, blur)

    def grad(self, x0, y0, x1, y1, c0, c1, r=0, a=1., horizontal=False):
        box = self._box(x0, y0, x1, y1)
        w, h = box[2] - box[0], box[3] - box[1]
        t = np.linspace(0, 1, w if horizontal else h)[:, None]
        ramp = np.uint8(np.round(np.array(rgb(c0)) * (1 - t) + np.array(rgb(c1)) * t))
        ramp = np.broadcast_to(ramp[None] if horizontal else ramp[:, None], (h, w, 3))
        mask = Image.new('L', (w, h), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], r * self.k, fill=255)
        self._put(mask, box, Image.fromarray(np.ascontiguousarray(ramp)), a)
        return self

    def stripes(self, x0, y0, x1, y1, c, step, w=None, slant=0, a=1.):
        w = step / 2 if w is None else w
        x = x0 - abs(slant)
        k, box = self.k, self._box(x0, y0, x1, y1)
        mask = Image.new('L', (box[2] - box[0], box[3] - box[1]), 0)
        d = ImageDraw.Draw(mask)
        while x < x1 + abs(slant):
            d.polygon([((x + dx) * k - box[0], y * k - box[1]) for dx, y in ((0, y0), (w, y0), (w + slant, y1), (slant, y1))], fill=255)
            x += step
        self._put(mask, box, c, a)
        return self

    # —— 文字 ——
    def text(self, s, x, y, size, fam, c, anchor='mm', sp=0, ow=0, oc='#FFFFFF', vert=False, skew=0, sx=1., fit=None,
             c2=None, sh=None, shc='#000000', sha=1., a=1., glow=None, glowa=.8, blur=6, hollow=0, rot=0):
        """按墨迹外框对齐。fit 超过这个宽（竖排时是高）就缩小；ow/oc 描边；c2 给上下渐变；sh 投影偏移；glow 霓虹光晕；hollow 只画边线。"""
        fam, k = family(fam), self.k
        while True:
            px = max(4, round(size * k))
            pad = round(ow * k + px * .6) + 6
            fonts = [fam.font(ch, px) if ch != ' ' else None for ch in s]
            adv = [(f.getlength(ch) if f else px * .34) for f, ch in zip(fonts, s)]
            if vert:
                span = sum((px if (f and not ch.isascii()) else px * (.92 if f else .4)) + sp * k for f, ch in zip(fonts, s))
            else:
                span = (sum(adv) + sp * k * (len(s) - 1)) * sx
            if fit and span > fit * k and size > 4:
                size *= max(.5, min(.985, fit * k / span))
                continue
            break
        W, H = (round(px * 1.4) + 2 * pad, round(span) + 2 * pad) if vert else (round(sum(adv) + sp * k * len(s)) + 2 * pad, round(px * 1.5) + 2 * pad)

        def render(stroke):
            m = Image.new('L', (W, H), 0)
            d = ImageDraw.Draw(m)
            px_x, px_y = pad, pad
            for ch, f, w in zip(s, fonts, adv):
                if vert:
                    step = (px if (f and not ch.isascii()) else px * (.92 if f else .4)) + sp * k
                    if f:
                        d.text((W / 2 - w / 2, px_y + px * .88), ch, font=f, fill=255, anchor='ls', stroke_width=stroke)
                    px_y += step
                else:
                    if f:
                        d.text((px_x, pad + px * 1.08), ch, font=f, fill=255, anchor='ls', stroke_width=stroke)
                    px_x += w + sp * k
            return m
        core = render(0)
        layers = [core]
        if ow:
            layers.append(render(max(1, round(ow * k))))
        if hollow:
            inner = core.filter(ImageFilter.MinFilter(max(3, round(hollow * k) // 2 * 2 + 1)))
            layers[0] = Image.fromarray(np.uint8(np.clip(np.asarray(core, np.int16) - np.asarray(inner, np.int16), 0, 255)))
        if sx != 1:
            layers = [m.resize((max(1, round(W * sx)), H), Image.LANCZOS) for m in layers]
        if skew:
            shift = abs(skew) * H
            layers = [m.transform((round(m.width + shift), H), Image.AFFINE, (1, skew, -skew * H if skew > 0 else 0, 0, 1, 0), Image.BICUBIC) for m in layers]
        if rot:
            layers = [m.rotate(rot, Image.BICUBIC, expand=True) for m in layers]
        box = layers[-1].getbbox()
        if box is None:
            return self
        layers = [m.crop(box) for m in layers]
        w, h = layers[0].size
        left = round(x * k - {'l': 0, 'm': w / 2, 'r': w}[anchor[0]])
        top = round(y * k - {'t': 0, 'm': h / 2, 'b': h}[anchor[1]])

        def stamp(mask, dx, dy, colour, alpha=1.):
            bx = (max(0, left + dx), max(0, top + dy), min(self.im.width, left + dx + mask.width), min(self.im.height, top + dy + mask.height))
            if bx[2] <= bx[0] or bx[3] <= bx[1]:
                return
            sub = (bx[0] - left - dx, bx[1] - top - dy, bx[2] - left - dx, bx[3] - top - dy)
            self._put(mask.crop(sub), bx, colour.crop(sub) if isinstance(colour, Image.Image) else colour, alpha)
        if glow:
            grow = round(blur * k * 3)
            big = Image.new('L', (w + 2 * grow, h + 2 * grow), 0)
            big.paste(layers[-1], (grow, grow))
            for r, s_ in ((blur, glowa), (blur * .45, glowa)):
                stamp(big.filter(ImageFilter.GaussianBlur(r * k)), -grow, -grow, glow, s_)
        if sh:
            stamp(layers[-1], round(sh[0] * k), round(sh[1] * k), shc, sha)
        if ow:
            stamp(layers[1], 0, 0, oc, a)
        fill = c
        if c2:
            t = np.linspace(0, 1, h)[:, None]
            fill = Image.fromarray(np.uint8(np.round(np.broadcast_to((np.array(rgb(c)) * (1 - t) + np.array(rgb(c2)) * t)[:, None], (h, w, 3)))))
        stamp(layers[0], 0, 0, fill, a)
        return self

    def pixels(self, s, x, y, cell, c, gap=.12, c2=None, size=16, fam='uni', vert=False, back=None):
        """点阵字：Unifont 16×16，一个点画一个小方块。(x,y) 是左上角，返回占用的宽高。"""
        n = len(s)
        w, h = (size, size * n) if vert else (round(sum(family(fam).font(ch, size).getlength(ch) for ch in s)), size)
        m = Image.new('L', (w, h), 0)
        d = ImageDraw.Draw(m)
        d.fontmode = '1'
        cx = 0
        for i, ch in enumerate(s):
            f = family(fam).font(ch, size)
            d.text((0 if vert else cx, (i * size if vert else 0)), ch, font=f, fill=255)
            cx += round(f.getlength(ch))
        bits = np.asarray(m) > 127
        for j in range(h):
            for i in range(w):
                if bits[j, i]:
                    self.rect(x + (i + gap / 2) * cell, y + (j + gap / 2) * cell, x + (i + 1 - gap / 2) * cell, y + (j + 1 - gap / 2) * cell, mix(c, c2, j / h) if c2 else c)
                elif back:
                    self.rect(x + (i + gap / 2) * cell, y + (j + gap / 2) * cell, x + (i + 1 - gap / 2) * cell, y + (j + 1 - gap / 2) * cell, back)
        return w * cell, h * cell

    def wash(self, rng, amount=.03, cells=6):
        """水彩似的大块明暗起伏，去掉塑料感；不是噪点。"""
        g = rng.uniform(-1, 1, (cells, max(2, round(cells * self.w / self.h))))
        field = np.asarray(Image.fromarray(np.float32(g)).resize(self.im.size, Image.BICUBIC))
        self.im = Image.fromarray(np.uint8(np.clip(np.asarray(self.im, np.float32) * (1 + amount * field[..., None]), 0, 255)))
        return self

    def done(self, s=1.):
        size = (round(self.w * s), round(self.h * s))
        out = self.im.resize(size, Image.LANCZOS)
        if self.al is None:
            return out
        alpha = self.al.resize(size, Image.LANCZOS)
        # 透明处填上邻近的颜色，免得缩小后边缘发白
        solid = np.asarray(self.al) > 127
        if solid.any():
            from scipy import ndimage
            small = np.asarray(out).copy()
            keep = np.asarray(alpha) > 200
            if keep.any():
                idx = ndimage.distance_transform_edt(~keep, return_distances=False, return_indices=True)
                small = small[idx[0], idx[1]]
            out = Image.fromarray(small)
        out = out.convert('RGBA')
        out.putalpha(alpha)
        return out


class Atlas:
    """把大小不一的图排进一张方图。块与块之间把边缘像素往外延 pad 圈，缩小后不串色。"""

    def __init__(self, size, pad=4, mode='RGB'):
        self.size, self.pad, self.mode, self.items = size, pad, mode, {}

    def add(self, key, image):
        assert key not in self.items, key
        self.items[key] = image

    def _place(self, order, W, H, fit=0):
        """MaxRects：维护空闲矩形表。fit：0 挑剩边最短的一处，1 挑剩面积最小的，2 从角上往外排。"""
        p, free, where = self.pad, [(0, 0, W, H)], {}
        for key in order:
            im = self.items[key]
            w, h = im.width + 2 * p, im.height + 2 * p
            fits = [((min(fw - w, fh - h), max(fw - w, fh - h)) if fit == 0 else (fw * fh - w * h, min(fw - w, fh - h)) if fit == 1 else (y + h, x), y, x) for x, y, fw, fh in free if fw >= w and fh >= h]
            if not fits:
                return None
            _, y, x = min(fits)
            where[key] = (x, y)
            split = []
            for fx, fy, fw, fh in free:
                if x >= fx + fw or x + w <= fx or y >= fy + fh or y + h <= fy:
                    split.append((fx, fy, fw, fh))
                    continue
                if x > fx:
                    split.append((fx, fy, x - fx, fh))
                if x + w < fx + fw:
                    split.append((x + w, fy, fx + fw - x - w, fh))
                if y > fy:
                    split.append((fx, fy, fw, y - fy))
                if y + h < fy + fh:
                    split.append((fx, y + h, fw, fy + fh - y - h))
            split = sorted(set(split))
            free = [a for a in split if not any(a != b and a[0] >= b[0] and a[1] >= b[1] and a[0] + a[2] <= b[0] + b[2] and a[1] + a[3] <= b[1] + b[3] for b in split)]
        return where

    def pack(self):
        W, H = self.size if isinstance(self.size, tuple) else (self.size, self.size)
        p, items = self.pad, self.items
        used = sum((im.width + 2 * p) * (im.height + 2 * p) for im in items.values())
        rules = (lambda k: -items[k].width * items[k].height, lambda k: -max(items[k].size), lambda k: -items[k].height, lambda k: -items[k].width, lambda k: -sum(items[k].size))
        where = None
        for n in range(400):                               # 先按几种顺序排，排不下就在顺序上轻轻抖一抖再试；随机数固定，结果可重复
            rule, r = rules[n % 5], random.Random(n)
            shake = 0 if n < 15 else .04 + .3 * (n % 7) / 7
            order = sorted(items, key=lambda k: (rule(k) * (1 + shake * r.random()), k))
            where = self._place(order, W, H, n // 5 % 3)
            if where:
                break
        else:
            raise SystemExit(f'图集放不下，内容占 {used / W / H:.0%}')
        sheet = np.zeros((H, W, 4 if self.mode == 'RGBA' else 3), np.uint8)
        rects, e = {}, .5  # 往里收半个像素
        for key, (x, y) in where.items():
            im = items[key].convert(self.mode)
            w, h = im.width + 2 * p, im.height + 2 * p
            sheet[y:y + h, x:x + w] = np.pad(np.asarray(im), ((p, p), (p, p), (0, 0)), 'edge')
            rects[key] = ((x + p + e) / W, 1 - (y + p + im.height - e) / H, (x + p + im.width - e) / W, 1 - (y + p + e) / H)
        return Image.fromarray(sheet), rects, used / W / H
