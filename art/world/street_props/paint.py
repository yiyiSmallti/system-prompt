"""画布：所有图集都用它画。坐标按 1× 像素写，内部 2× 超采样后缩小，线条边缘就是干净的平涂。"""

import glob, math, os, random, subprocess, tarfile, zlib
from pathlib import Path
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont

SS = 2
TEXTS = {}  # 写进贴图的全部文字，交给 check.py 列表校对
_SANS = "/usr/share/fonts/opentype/noto/NotoSansCJK-%s.ttc"
_KAI = "/usr/share/fonts/truetype/lxgw-wenkai/LXGWWenKai-%s.ttf"


def _zcool():
    """站酷快乐体（OFL），没有就从 npm 取一次，放在用户缓存里，不进仓库。"""
    cache = Path(os.environ.get("SP_FONT_CACHE", Path.home() / ".cache" / "street_props"))
    f = cache / "package/files/zcool-kuaile-chinese-simplified-400-normal.woff2"
    if not f.exists():
        cache.mkdir(parents=True, exist_ok=True)
        subprocess.run(["npm", "pack", "@fontsource/zcool-kuaile@5.3.1", "--silent"], cwd=cache, check=True)
        with tarfile.open(glob.glob(str(cache / "fontsource-zcool-kuaile-*.tgz"))[0]) as t:
            t.extractall(cache, filter="data")
    return str(f)


_FILES = {
    "black": (_SANS % "Black", 2),
    "bold": (_SANS % "Bold", 2),
    "med": (_SANS % "Medium", 2),
    "kai": (_KAI % "Bold", 0),
    "kaim": (_KAI % "Regular", 0),
    "smiley": ("/usr/share/fonts/truetype/smiley-sans/SmileySans-Oblique.ttf", 0),
    "pop": (None, 0),
}
_cache = {}


def font(name, px):
    k = (name, int(round(px)))
    if k not in _cache:
        path, idx = _FILES[name]
        _cache[k] = ImageFont.truetype(path or _zcool(), k[1], index=idx)
    return _cache[k]


def rgb(c):
    if isinstance(c, str):
        c = c.lstrip("#")
        return tuple(int(c[i : i + 2], 16) for i in (0, 2, 4))
    return tuple(int(round(v)) for v in c[:3])


def mix(a, b, t):
    a, b = rgb(a), rgb(b)
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def lite(c, t=0.2):
    return mix(c, "#FFFFFF", t)


def dark(c, t=0.2):
    return mix(c, "#3A2F63", t)


def spline(pts, closed=True, n=8):
    """Catmull-Rom，画圆润的小图案用。"""
    out, m = [], len(pts)
    rng = range(m) if closed else range(m - 1)
    for i in rng:
        p = [pts[(i + k) % m] if closed else pts[max(0, min(m - 1, i + k))] for k in (-1, 0, 1, 2)]
        for j in range(n):
            t = j / n
            out.append(
                tuple(
                    0.5
                    * (
                        (2 * p[1][a])
                        + (-p[0][a] + p[2][a]) * t
                        + (2 * p[0][a] - 5 * p[1][a] + 4 * p[2][a] - p[3][a]) * t * t
                        + (-p[0][a] + 3 * p[1][a] - 3 * p[2][a] + p[3][a]) * t**3
                    )
                    for a in (0, 1)
                )
            )
    if not closed:
        out.append(tuple(pts[-1]))
    return out


class Canvas:
    def __init__(self, w, h, bg=None, name=""):
        self.w, self.h, self.name = w, h, name
        self.im = Image.new("RGBA", (w * SS, h * SS), (rgb(bg) + (255,)) if bg else (0, 0, 0, 0))
        self.rng = random.Random(zlib.crc32(name.encode()))

    # -- 基本形 --
    def _draw(self, fn, a=1.0):
        if a >= 1:
            fn(ImageDraw.Draw(self.im))
        else:
            lay = Image.new("RGBA", self.im.size, (0, 0, 0, 0))
            fn(ImageDraw.Draw(lay))
            lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
            self.im.alpha_composite(lay)
        return self

    def rect(self, x0, y0, x1, y1, c, a=1.0):
        return self._draw(lambda d: d.rectangle((x0 * SS, y0 * SS, x1 * SS - 1, y1 * SS - 1), fill=rgb(c)), a)

    def rr(self, x0, y0, x1, y1, r, c, a=1.0, ol=None, w=0):
        return self._draw(
            lambda d: d.rounded_rectangle(
                (x0 * SS, y0 * SS, x1 * SS - 1, y1 * SS - 1), r * SS, fill=rgb(c) if c else None, outline=rgb(ol) if ol else None, width=int(w * SS)
            ),
            a,
        )

    def el(self, cx, cy, rx, ry=None, c="#000000", a=1.0, ol=None, w=0):
        ry = rx if ry is None else ry
        return self._draw(
            lambda d: d.ellipse(
                ((cx - rx) * SS, (cy - ry) * SS, (cx + rx) * SS, (cy + ry) * SS),
                fill=rgb(c) if c else None,
                outline=rgb(ol) if ol else None,
                width=int(w * SS),
            ),
            a,
        )

    def poly(self, pts, c, a=1.0):
        return self._draw(lambda d: d.polygon([(x * SS, y * SS) for x, y in pts], fill=rgb(c)), a)

    def blob(self, pts, c, a=1.0):
        return self.poly(spline(pts), c, a)

    def line(self, pts, c, w=2, a=1.0, round_=True):
        def f(d):
            p = [(x * SS, y * SS) for x, y in pts]
            d.line(p, fill=rgb(c), width=max(1, int(w * SS)), joint="curve")
            if round_:
                r = w * SS / 2
                for x, y in (p[0], p[-1]):
                    d.ellipse((x - r, y - r, x + r, y + r), fill=rgb(c))

        return self._draw(f, a)

    def arc(self, cx, cy, r, a0, a1, c, w=2, a=1.0, ry=None):
        ry = r if ry is None else ry
        n = max(6, int(abs(a1 - a0) / 6))
        return self.line(
            [
                (cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n)))
                for i in range(n + 1)
            ],
            c,
            w,
            a,
        )

    def grad(self, x0, y0, x1, y1, c0, c1, horiz=False, r=0):
        w, h = int((x1 - x0) * SS), int((y1 - y0) * SS)
        t = np.linspace(0, 1, w if horiz else h)
        ramp = np.array(rgb(c0))[None] * (1 - t[:, None]) + np.array(rgb(c1))[None] * t[:, None]
        arr = np.broadcast_to(ramp[None] if horiz else ramp[:, None], (h, w, 3)).round().astype(np.uint8)
        m = Image.new("L", (w, h), 255)
        if r:
            m = Image.new("L", (w, h), 0)
            ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), r * SS, fill=255)
        self.im.paste(Image.fromarray(arr), (int(x0 * SS), int(y0 * SS)), m)
        return self

    def wash(self, amt=0.05, cells=5, seed=0):
        """手绘感：很淡的大块明暗，不是噪点。"""
        r = np.random.default_rng(zlib.crc32(self.name.encode()) + seed)
        g = r.uniform(-1, 1, (max(2, int(cells * self.h / max(self.w, self.h)) + 1), max(2, int(cells * self.w / max(self.w, self.h)) + 1)))
        g = np.asarray(Image.fromarray(g.astype(np.float32), "F").resize(self.im.size, Image.BICUBIC))
        a = np.asarray(self.im).astype(np.float32)
        a[..., :3] = np.clip(a[..., :3] * (1 + amt * g[..., None]), 0, 255)
        self.im = Image.fromarray(a.round().astype(np.uint8), "RGBA")
        return self

    def put(self, other, x, y, rot=0, scale=1.0, anchor="c", a=1.0):
        im = other.im
        if scale != 1:
            im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.LANCZOS)
        if rot:
            im = im.rotate(rot, Image.BICUBIC, expand=True)
        if a < 1:
            im = im.copy()
            im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
        px, py = int(x * SS), int(y * SS)
        if anchor == "c":
            px -= im.width // 2
            py -= im.height // 2
        lay = Image.new("RGBA", self.im.size, (0, 0, 0, 0))
        lay.paste(im, (px, py))
        self.im.alpha_composite(lay)
        return self

    def clip(self, x0, y0, x1, y1, r, fn):
        """在圆角矩形里画。"""
        lay = Canvas(self.w, self.h, name=self.name + "c")
        fn(lay)
        m = Image.new("L", self.im.size, 0)
        ImageDraw.Draw(m).rounded_rectangle((x0 * SS, y0 * SS, x1 * SS - 1, y1 * SS - 1), r * SS, fill=255)
        lay.im.putalpha(ImageChops.multiply(lay.im.getchannel("A"), m))
        self.im.alpha_composite(lay.im)
        return self

    # -- 文字 --
    def text(self, x, y, s, px, c="#2B3150", f="black", an="mm", st=0, sc="#FFFFFF", rot=0, sp=0, a=1.0):
        TEXTS.setdefault(self.name, []).append(s)
        ft = font(f, px * SS)
        if rot or sp:
            wid = sum(ft.getlength(ch) for ch in s) + sp * SS * (len(s) - 1)
            pad = int(px * SS)
            t = Image.new("RGBA", (int(wid) + pad * 2, int(px * SS * 2)), (0, 0, 0, 0))
            d = ImageDraw.Draw(t)
            cx = pad
            for ch in s:
                d.text((cx, t.height / 2), ch, font=ft, fill=rgb(c), anchor="lm", stroke_width=int(st * SS), stroke_fill=rgb(sc))
                cx += ft.getlength(ch) + sp * SS
            if rot:
                t = t.rotate(rot, Image.BICUBIC, expand=True)
            ox = {"l": pad if not rot else 0, "m": t.width / 2, "r": t.width - (pad if not rot else 0)}[an[0]]
            lay = Image.new("RGBA", self.im.size, (0, 0, 0, 0))
            lay.paste(t, (int(x * SS - ox), int(y * SS - t.height / 2)))
            self.im.alpha_composite(lay)
            return self
        return self._draw(lambda d: d.text((x * SS, y * SS), s, font=ft, fill=rgb(c), anchor=an, stroke_width=int(st * SS), stroke_fill=rgb(sc)), a)

    def vtext(self, x, y, s, px, c="#2B3150", f="black", gap=1.06, st=0, sc="#FFFFFF"):
        """竖排，(x,y) 是第一个字的中心。"""
        TEXTS.setdefault(self.name, []).append(s)
        ft = font(f, px * SS)
        for i, ch in enumerate(s):
            self._draw(
                lambda d: d.text(
                    (x * SS, (y + i * px * gap) * SS), ch, font=ft, fill=rgb(c), anchor="mm", stroke_width=int(st * SS), stroke_fill=rgb(sc)
                )
            )
        return self

    def hand(self, x, y, s, px, c="#2B3150", f="pop", an="m", wob=3, st=0, sc="#FFFFFF"):
        """手写：每个字轻微错位、歪一点。"""
        TEXTS.setdefault(self.name, []).append(s)
        ft = font(f, px * SS)
        wid = sum(ft.getlength(ch) for ch in s) / SS
        cx = x - (wid / 2 if an == "m" else wid if an == "r" else 0)
        for ch in s:
            w = ft.getlength(ch) / SS
            if ch != " ":
                sz = int(px * SS * 2)
                t = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
                ImageDraw.Draw(t).text((sz / 2, sz / 2), ch, font=ft, fill=rgb(c), anchor="mm", stroke_width=int(st * SS), stroke_fill=rgb(sc))
                t = t.rotate(self.rng.uniform(-wob, wob), Image.BICUBIC)
                lay = Image.new("RGBA", self.im.size, (0, 0, 0, 0))
                lay.paste(t, (int((cx + w / 2) * SS - sz / 2), int((y + self.rng.uniform(-0.03, 0.03) * px) * SS - sz / 2)))
                self.im.alpha_composite(lay)
            cx += w
        return self

    def wline(self, pts, c, w=2, j=1.0, a=1.0):
        """手绘线：微微抖动。"""
        out = []
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            n = max(2, int(math.hypot(x1 - x0, y1 - y0) / 14))
            out += [(x0 + (x1 - x0) * i / n + self.rng.uniform(-j, j), y0 + (y1 - y0) * i / n + self.rng.uniform(-j, j)) for i in range(n)]
        out.append(pts[-1])
        return self.line(spline(out, False, 4), c, w, a)

    def wrect(self, x0, y0, x1, y1, c, w=2, j=1.0):
        return self.wline([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], c, w, j)

    def done(self):
        return self.im.resize((self.w, self.h), Image.LANCZOS)

    # -- 小图案 --
    def sakura(self, cx, cy, r, c="#F7B6CB", core="#E88FAE", rot=0, a=1.0):
        pet = [(0, 0.06), (0.20, 0.34), (0.36, 0.68), (0.22, 0.98), (0, 0.84), (-0.22, 0.98), (-0.36, 0.68), (-0.20, 0.34)]
        for k in range(5):
            t = math.radians(rot + 72 * k)
            s, o = math.sin(t), math.cos(t)
            self.poly(spline([(cx + r * (x * o + y * s), cy + r * (x * s - y * o)) for x, y in pet], n=5), c, a)
        if core and r > 5:
            for k in range(5):
                t = math.radians(rot + 72 * k)
                self.line([(cx, cy), (cx + r * 0.34 * math.sin(t), cy - r * 0.34 * math.cos(t))], core, max(0.6, r * 0.06), a)
                self.el(cx + r * 0.38 * math.sin(t), cy - r * 0.38 * math.cos(t), max(0.7, r * 0.055), c=core, a=a)
            self.el(cx, cy, r * 0.11, c=core, a=a)
        return self

    def petal(self, x, y, r, c="#F7B6CB", rot=0, a=1.0):
        t = math.radians(rot)
        s, o = math.sin(t), math.cos(t)
        return self.poly(
            spline(
                [
                    (x + r * (px * o + py * s), y + r * (px * s - py * o))
                    for px, py in [(0, -0.9), (0.45, -0.3), (0.42, 0.45), (0.14, 0.85), (0, 0.66), (-0.14, 0.85), (-0.42, 0.45), (-0.45, -0.3)]
                ],
                n=4,
            ),
            c,
            a,
        )

    def whale(self, cx, cy, s, c="#4C86D8", belly="#EAF3FF", flip=False, eye="#22304F", spout=True):
        k = -1 if flip else 1
        P = lambda pts: [(cx + k * x * s, cy + y * s) for x, y in pts]
        self.blob(
            P(
                [
                    (0.62, -0.02),
                    (0.80, -0.10),
                    (0.86, -0.34),
                    (0.70, -0.52),
                    (0.98, -0.44),
                    (1.06, -0.40),
                    (1.12, -0.50),
                    (1.38, -0.52),
                    (1.20, -0.30),
                    (1.02, -0.16),
                    (0.84, 0.18),
                    (0.6, 0.3),
                ]
            ),
            c,
        )
        self.blob(
            P(
                [
                    (-1, 0.02),
                    (-0.96, -0.26),
                    (-0.66, -0.52),
                    (-0.2, -0.58),
                    (0.28, -0.42),
                    (0.7, -0.12),
                    (0.82, 0.1),
                    (0.5, 0.36),
                    (0, 0.5),
                    (-0.55, 0.46),
                    (-0.9, 0.28),
                ]
            ),
            c,
        )
        self.blob(P([(-0.96, 0.14), (-0.6, 0.16), (-0.1, 0.2), (0.42, 0.2), (0.36, 0.36), (0, 0.47), (-0.52, 0.43), (-0.86, 0.28)]), belly)
        for i in range(3):
            self.line(P([(-0.62 + i * 0.22, 0.25 + 0.03 * i), (-0.4 + i * 0.22, 0.28 + 0.03 * i)]), mix(belly, c, 0.35), s * 0.035)
        self.blob(P([(-0.2, 0.2), (0.02, 0.22), (0.1, 0.5), (-0.06, 0.56), (-0.2, 0.4)]), dark(c, 0.12))
        self.el(cx - k * 0.62 * s, cy - 0.04 * s, 0.065 * s, c=eye)
        self.el(cx - k * 0.645 * s, cy - 0.065 * s, 0.022 * s, c="#FFFFFF")
        self.el(cx - k * 0.5 * s, cy + 0.09 * s, 0.06 * s, 0.035 * s, c="#F7A9BE", a=0.8)
        if spout:
            for sx, sy in ((-0.36, -0.84), (-0.06, -0.86)):
                self.line(
                    P(spline([(-0.2, -0.6), (-0.2 + (sx + 0.2) * 0.4, -0.8), (sx, sy), (sx + (-0.1 if sx < -0.2 else 0.1), sy + 0.12)], False)),
                    "#9AD4F5",
                    s * 0.06,
                )
        return self

    def cat(self, cx, cy, r, c="#3B3F55", eye="#FFD24A", inner="#F6A7B8", smile="#F6A7B8"):
        for k in (-1, 1):
            self.poly(spline([(cx + k * r * 0.92, cy - r * 0.1), (cx + k * r * 0.86, cy - r * 1.12), (cx + k * r * 0.2, cy - r * 0.74)], n=6), c)
            self.poly([(cx + k * r * 0.78, cy - r * 0.5), (cx + k * r * 0.76, cy - r * 0.9), (cx + k * r * 0.42, cy - r * 0.7)], inner)
        self.el(cx, cy, r, r * 0.86, c)
        for k in (-1, 1):
            self.el(cx + k * r * 0.42, cy - r * 0.06, r * 0.19, r * 0.22, eye)
            self.el(cx + k * r * 0.42, cy - r * 0.05, r * 0.08, r * 0.18, "#22263A")
            self.line([(cx + k * r * 0.55, cy + r * 0.28), (cx + k * r * 1.12, cy + r * 0.2)], lite(c, 0.45), r * 0.035)
            self.line([(cx + k * r * 0.55, cy + r * 0.38), (cx + k * r * 1.1, cy + r * 0.44)], lite(c, 0.45), r * 0.035)
        self.poly([(cx - r * 0.08, cy + r * 0.2), (cx + r * 0.08, cy + r * 0.2), (cx, cy + r * 0.3)], smile)
        self.arc(cx - r * 0.12, cy + r * 0.32, r * 0.12, 10, 170, lite(c, 0.6), r * 0.05)
        self.arc(cx + r * 0.12, cy + r * 0.32, r * 0.12, 10, 170, lite(c, 0.6), r * 0.05)
        return self

    def wifi(self, cx, cy, s, c="#3FBF7F", w=None):
        w = w or s * 0.16
        self.el(cx, cy, s * 0.12, c=c)
        for r in (0.36, 0.64, 0.92):
            self.arc(cx, cy, s * r, 228, 312, c, w)
        return self

    def star(self, cx, cy, r, c="#FFD24A", n=5, inner=0.45, rot=0):
        return self.poly(
            [
                (
                    cx + r * (1 if i % 2 == 0 else inner) * math.sin(math.radians(rot + 180 * i / n)),
                    cy - r * (1 if i % 2 == 0 else inner) * math.cos(math.radians(rot + 180 * i / n)),
                )
                for i in range(2 * n)
            ],
            c,
        )

    def cup(self, cx, cy, s, c="#FFFFFF", drink="#8A5A3C", steam=None):
        self.arc(cx + s * 0.62, cy + s * 0.05, s * 0.24, -90, 100, c, s * 0.12)
        self.poly(
            spline(
                [
                    (cx - s * 0.6, cy - s * 0.38),
                    (cx + s * 0.6, cy - s * 0.38),
                    (cx + s * 0.5, cy + s * 0.3),
                    (cx + s * 0.2, cy + s * 0.5),
                    (cx - s * 0.2, cy + s * 0.5),
                    (cx - s * 0.5, cy + s * 0.3),
                ],
                n=5,
            ),
            c,
        )
        self.el(cx, cy - s * 0.36, s * 0.54, s * 0.13, drink)
        if steam:
            for k in (-1, 0, 1):
                self.line(
                    spline(
                        [
                            (cx + k * s * 0.26, cy - s * 0.6),
                            (cx + k * s * 0.26 + s * 0.1, cy - s * 0.78),
                            (cx + k * s * 0.26 - s * 0.06, cy - s * 0.95),
                            (cx + k * s * 0.26 + s * 0.05, cy - s * 1.12),
                        ],
                        False,
                    ),
                    steam,
                    s * 0.06,
                )
        return self

    def bus(self, cx, cy, s, c="#FFFFFF", win="#3F7FD0"):
        self.rr(cx - s, cy - s * 0.62, cx + s, cy + s * 0.5, s * 0.18, c)
        for i in range(4):
            self.rr(cx - s * 0.86 + i * s * 0.44, cy - s * 0.44, cx - s * 0.5 + i * s * 0.44, cy - s * 0.04, s * 0.05, win)
        for k in (-0.52, 0.52):
            self.el(cx + k * s, cy + s * 0.5, s * 0.2, c=win)
            self.el(cx + k * s, cy + s * 0.5, s * 0.09, c=c)
        return self

    def bars(self, x, y, w, h, c="#2B3150"):
        """假条形码。"""
        cx = x
        while cx < x + w - 1:
            t = self.rng.choice((0.8, 0.8, 1.6, 2.4))
            self.rect(cx, y, min(cx + t, x + w), y + h, c)
            cx += t + self.rng.choice((0.9, 1.6))
        return self

    def qr(self, x, y, s, c="#2B3150", n=17):
        """装饰用的方块图案，不是能扫的码。"""
        q = s / n
        for i in range(n):
            for j in range(n):
                corner = (i < 6 and j < 6) or (i > n - 7 and j < 6) or (i < 6 and j > n - 7)
                if not corner and self.rng.random() < 0.48:
                    self.rect(x + i * q, y + j * q, x + (i + 1) * q, y + (j + 1) * q, c)
        for ox, oy in ((0, 0), (n - 5, 0), (0, n - 5)):
            self.rr(x + ox * q, y + oy * q, x + (ox + 5) * q, y + (oy + 5) * q, q * 0.6, None, ol=c, w=q)
            self.rect(x + (ox + 2) * q, y + (oy + 2) * q, x + (ox + 3) * q, y + (oy + 3) * q, c)
        return self

    def tape(self, x, y, w=26, h=10, rot=0, c="#F6E7A8", a=0.85):
        t = Canvas(int(w) + 4, int(h) + 4, name="tape")
        t.rect(2, 2, w, h, c)
        t.rect(2, 2, w, 3.4, lite(c, 0.5))
        return self.put(t, x, y, rot, a=a)
