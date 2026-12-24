# -*- coding: utf-8 -*-
"""预览图和图标。

python render.py <id>...          渲一只：英姿、三视图、图标，外加拼总图用的素材
python render.py --sheets         把素材拼成身高对比、白模、夜景、图标总览
"""
import json, math, os, random, sys, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]; OUT = ROOT / 'game/Assets/SystemPrompt/Resources/World/noise_bodies'; PRE = HERE / 'preview'
WORK = Path(os.environ.get('NB_WORK', Path(tempfile.gettempdir()) / 'noise_bodies_work'))
IDS = ['spam_ghost', 'phish_lure', 'mirage', 'popup', 'captcha', 'buffer', 'elite_loop', 'boss_index', 'boss_queue', 'boss_compactor']; SMALL = IDS[:6]
INK, PAPER = '#1B1533', '#EEF1FA'
# 英姿背景：上色、下色、圆盘、缎带、缎带字色、缎带上的字、一句话
THEME = {
    'spam_ghost': ('#FF9FB6', '#FFE9E4', '#FFD3DB', '#F0486C', '#FF7F9A', '+1　+1　+1　+1　', '复制，粘贴，人多势众'),
    'phish_lure': ('#2E6FB4', '#9BDDEB', '#5FA9DB', '#1F4E92', '#3F7FC4', '恭喜中奖　点我领取　', '盒子里没有礼物，只有钩子'),
    'mirage': ('#1D1846', '#5A4AAE', '#2E2768', '#3A2F86', '#6B5BC8', '也许　可能　据说　', '每一层都说得像真的'),
    'popup': ('#5350C0', '#B9A9F4', '#7A72DB', '#3F3AA4', '#6C66D4', '限时一秒　立即同意　', '叉号在哪？你找找看'),
    'captcha': ('#FF9A6B', '#FFE3B8', '#FFC48F', '#F0703F', '#FF9A6B', '请选出所有红绿灯　', '请证明你不是怪物'),
    'buffer': ('#6A58CC', '#CDBEF8', '#8F7FE2', '#5140AE', '#8272DC', '正在缓冲　99%　', '马上就好，马上就好'),
    'boss_queue': ('#3F86D8', '#CBE9FA', '#7DB9EC', '#2B62AE', '#5590D6', '前面还有 99 人　', '云端回廊 · 头目'),
    'boss_index': ('#1F2C5C', '#7383C6', '#33437F', '#18224A', '#3F5194', '禁止外借　逾期未还　', '静默书库 · 头目'),
    'boss_compactor': ('#5E2F73', '#EE9C92', '#93487F', '#48225E', '#86467F', '清空　不可恢复　', '回收站 · 头目'),
    'elite_loop': ('#0C2740', '#2C97A0', '#124560', '#0A1D33', '#1E5A74', 'while (true) { }　', '全城稀有精英'),
}


def rgb(h): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
def mixc(a, b, t): return tuple(int(round(x + (y - x) * t)) for x, y in zip(rgb(a), rgb(b)))


def font(px, kind='cn'):
    import tex
    return tex.font(int(px), kind)


def label(d, xy, s, px, fill, anchor='la', **k):
    """中英混排：全是 ASCII 用等宽体，否则用黑体。"""
    d.text(xy, s, fill, font(px, 'mono' if all(ord(c) < 128 for c in s) else 'cn'), anchor, **k)


def vgrad(w, h, a, b):
    t = np.linspace(0, 1, h)[:, None, None]; arr = np.array(rgb(a), float) * (1 - t) + np.array(rgb(b), float) * t
    return Image.fromarray(np.repeat(np.round(arr).astype(np.uint8), w, 1))


def blur(im, r): return im.filter(ImageFilter.GaussianBlur(r))


def bloom(im, glow, k=1.0):
    """把发光层按三档半径糊开，用滤色叠回去。"""
    g = Image.new('RGB', glow.size); g.paste(glow.convert('RGB'), (0, 0), glow.getchannel('A')); s = glow.width / 1600; out = np.asarray(im.convert('RGB'), float) / 255
    for r, a in ((5, 0.55), (18, 0.45), (56, 0.40)): out = 1 - (1 - out) * (1 - np.asarray(blur(g, r * s), float) / 255 * a * k)
    return Image.fromarray(np.round(np.clip(out, 0, 1) * 255).astype(np.uint8))


# ================================================================ 渲一只
class Stage:
    def __init__(self, id):
        import kit, mats, scene, small, big, tex
        self.sc, self.id, self.texdir = scene, id, WORK / 'tex' / id; self.texdir.mkdir(parents=True, exist_ok=True); A = getattr(tex, id)(); self.cr = cr = (getattr(small, id, None) or getattr(big, id))(A)
        for p in cr.parts: kit.resolve(p.geo, f'M_{id}_Print', A)
        tex.grad_tex(self.texdir); tex.extra(self.texdir); A.write(self.texdir); cr.recenter(); scene.reset()
        if cr.far: kit.resolve(cr.far, f'M_{id}_Print', A)
        self.objs, _, self.far, _ = scene.build(cr, mats.MATS, self.texdir, rays=26); self.ink = scene.add_ink(cr, self.objs, mats.MATS, cr.ink); self.tmp = WORK / f'_{id}.png'; self.k = 3 if any(mats.MATS[m]['kind'] == 'glass' for p in cr.parts for m in p.geo.m) else 1  # 玻璃要多采几次样

    def pose(self, pose): self.sc.apply_pose(self.cr, self.objs, self.cr.poses.get(pose) if isinstance(pose, str) else pose)

    def persp(self, pose, view, w, h, lens=46.0, n=16, glow=False, light=(-0.55, 0.55, 0.62), **k):
        e, l = self.sc.frame(self.cr, pose, view, lens, w / h, **k); self.pose(pose); self.sc.look(e, l, lens=lens, light=light); self.sc.set_globals(); im = self.sc.shoot(w, h, n * self.k, self.tmp); self.eye, self.at, self.lens = e, l, lens
        if not glow: return im
        self.sc.set_globals(glow=1.0); g = self.sc.shoot(w, h, 8, self.tmp); self.sc.set_globals(); return im, g

    def ortho(self, pose, view, ppm=None, fit=None, n=12, pad=0.05, night=0.0, clay=0.0, glow=0.0, only=None):
        """正交小图。返回 (图, 左边缘米, 下边缘米, 每米像素)。fit = (宽, 高) 时自动选比例。"""
        P = self.cr.points(pose, only); f = -np.array(view, float); f /= np.linalg.norm(f); r = np.cross(f, (0, 0, 1)); r /= np.linalg.norm(r); u = np.cross(r, f); a, b = P @ r, P @ u; q = pad * max(np.ptp(a), np.ptp(b)); x0, x1, y0, y1 = a.min() - q, a.max() + q, b.min() - q, b.max() + q
        if fit: ppm = min(fit[0] / (x1 - x0), fit[1] / (y1 - y0))
        w, h = math.ceil((x1 - x0) * ppm), math.ceil((y1 - y0) * ppm); c = r * (x0 + w / ppm / 2) + u * (y0 + h / ppm / 2); self.pose(pose)
        self.sc.look(tuple(c - f * 40), tuple(c), ortho=w / ppm); self.sc.set_globals(night=night, clay=clay, glow=glow)
        out = {n for n in self.objs if only and not any(n.startswith(o) for o in only)}
        for k in self.ink: k.hide_render = clay > 0.5 or k.parent.name in out
        for n_ in out: self.objs[n_].hide_render = True
        im = self.sc.shoot(w, h, n * self.k, self.tmp); self.sc.set_globals()
        for k in self.ink + list(self.objs.values()): k.hide_render = False
        return im, x0, y0, ppm

    def shadow(self, pose, w, h, light=(0.42, 0.30, -1.0), k=0.5):
        """把摆好姿势的三角形沿光线压到地面上，再投到画面里。"""
        cr = self.cr; M = cr.matrices(cr.poses.get(pose) if isinstance(pose, str) else pose); z = cr.floor; e = np.array(self.eye); f = np.array(self.at) - e; f /= np.linalg.norm(f); r = np.cross(f, (0, 0, 1)); r /= np.linalg.norm(r); u = np.cross(r, f); im = Image.new('L', (w // 2, h // 2)); d = ImageDraw.Draw(im); L = np.array(light, float)
        for p in cr.parts:
            m = np.array(M[p.name] @ self.sc.T(*(-np.array(p.pivot)))); V = np.array(p.geo.v) @ m[:3, :3].T + m[:3, 3]; V = V + L * ((V[:, 2] - z) / -L[2])[:, None] - e; c = V @ f; q = self.lens / 18 / np.maximum(c, 0.1); X = (V @ r * q * 0.5 + 0.5) * w / 2; Y = (0.5 - V @ u * q * 0.5 * w / h) * h / 2
            for t in p.geo.f:
                if c[list(t)].min() > 0.2: d.polygon([(X[j], Y[j]) for j in t], 255)
        return blur(im.resize((w, h), Image.BICUBIC), h / 160).point(lambda v: int(v * k))


def backdrop(id, w, h):
    """英姿的背景：渐变、放射线、圆盘、网点、写着口头禅的缎带。"""
    c0, c1, cd, cb, ct, words, _ = THEME[id]; S = 2; W, H = w * S, h * S; im = vgrad(W, H, c0, c1); rnd = random.Random(id); cx, cy = W * 0.54, H * 0.48; R = H * 0.44
    lay = Image.new('L', (W, H)); d = ImageDraw.Draw(lay); a = 0.0
    while a < math.tau:
        t = rnd.uniform(0.02, 0.07); d.polygon([(cx, cy)] + [(cx + 2 * W * math.cos(q), cy + 2 * W * math.sin(q)) for q in (a, a + t)], 34); a += t + rnd.uniform(0.05, 0.16)
    im.paste(Image.new('RGB', (W, H), '#FFFFFF'), (0, 0), lay)
    lay = Image.new('L', (W, H)); d = ImageDraw.Draw(lay); d.ellipse([cx - R, cy - R, cx + R, cy + R], 205); im.paste(Image.new('RGB', (W, H), cd), (0, 0), lay); d = ImageDraw.Draw(im)
    d.ellipse([cx - R * 1.06, cy - R * 1.06, cx + R * 1.06, cy + R * 1.06], None, mixc(cd, '#FFFFFF', 0.35), 5 * S)
    for k in range(72):
        q = math.tau * k / 72; r0, r1 = R * 1.10, R * (1.17 if k % 6 == 0 else 1.13); d.line([(cx + r0 * math.cos(q), cy + r0 * math.sin(q)), (cx + r1 * math.cos(q), cy + r1 * math.sin(q))], mixc(cd, '#FFFFFF', 0.35), 3 * S)
    st = 26 * S
    for ox, oy, sx, sy, col in ((W, 0, -1, 1, mixc(c0, '#FFFFFF', 0.30)), (0, H, 1, -1, mixc(c1, '#FFFFFF', 0.55))):
        for j in range(17):
            for i in range(24):
                x, y = (i + (j % 2) * 0.5) * st, j * st * 0.55; r = st * 0.40 * (1 - math.hypot(x / (W * 0.30), y / (H * 0.42)))
                if r > S * 0.8: d.ellipse([ox + sx * x - r, oy + sy * y - r, ox + sx * x + r, oy + sy * y + r], col)
    bw, bh = int(W * 1.2), 118 * S; band = Image.new('RGBA', (bw, bh), rgb(cb) + (255,)); bd = ImageDraw.Draw(band); mono = all(ord(c) < 128 or c == '　' for c in words); ft = font(78 * S, 'mono' if mono else 'cn'); words = words.replace('　', '  ' if mono else '　'); x = -40 * S; tw = max(1, ft.getlength(words))
    while x < bw: bd.text((x, bh / 2 - 5 * S), words, rgb(ct), ft, 'lm'); x += tw
    for y in (5 * S, bh - 9 * S): bd.rectangle([0, y, bw, y + 4 * S], rgb(ct))
    band = band.rotate(7, Image.BICUBIC, True); im.paste(band, (int(cx - band.width / 2), int(H * 0.60 - band.height / 2)), band)
    return im.resize((w, h), Image.LANCZOS)


def caption(im, cr, id, no):
    """左下角的名牌。"""
    w, h = im.size; S = 2; lay = Image.new('RGBA', (w * S, 230 * S)); d = ImageDraw.Draw(lay); ac = cr.palette[0]; f = font(66 * S); tw = f.getlength(cr.title); x, y = 44 * S, 60 * S
    d.polygon([(x - 14 * S, y + 92 * S), (x + 8 * S, y), (x + tw + 60 * S, y), (x + tw + 38 * S, y + 92 * S)], rgb(INK) + (255,)); d.polygon([(x - 34 * S, y + 92 * S), (x - 12 * S, y), (x, y), (x - 22 * S, y + 92 * S)], rgb(ac) + (255,)); d.text((x + 20 * S, y + 43 * S), cr.title, '#FFFFFF', f, 'lm')
    g = font(25 * S, 'mono'); iw = g.getlength(id); x2 = x + tw + 58 * S; d.polygon([(x2 - 2 * S, y + 92 * S), (x2 + 9 * S, y + 46 * S), (x2 + iw + 47 * S, y + 46 * S), (x2 + iw + 36 * S, y + 92 * S)], rgb(ac) + (255,)); d.text((x2 + 22 * S, y + 68 * S), id, INK, g, 'lm')
    t = THEME[id][6]; g = font(28 * S); d.text((x - 6 * S, y + 122 * S), t, '#FFFFFF', g, 'lm', stroke_width=5 * S, stroke_fill=INK); lay = lay.resize((w, 230), Image.LANCZOS); im.paste(lay, (0, h - 230), lay); return im


def hero(st, no, w=1600, h=900):
    cr = st.cr; q = cr.hero; v = np.array(q['eye'], float) - np.array(q['look']) if 'eye' in q else np.array(q['view'], float)
    im, g = st.persp('attack', v, w, h, q.get('lens', 46), 16, True, margin=q.get('margin', 0.055), shift=q.get('shift', (0.0, 0.0))); bg = backdrop(st.id, w, h); sh = st.shadow('attack', w, h); bg.paste(Image.new('RGB', (w, h), INK), (0, 0), sh)
    al = im.getchannel('A'); halo = blur(al.filter(ImageFilter.MaxFilter(9)), 14).point(lambda v: int(v * 0.55)); bg.paste(Image.new('RGB', (w, h), mixc(THEME[st.id][2], '#FFFFFF', 0.6)), (0, 0), halo); bg = bg.convert('RGBA'); bg.alpha_composite(im); out = bloom(bg, g, 0.8); return caption(out, cr, st.id, no)


VIEWS = ((None, (0, -1, 0), '正面'), (None, (1, 0, 0), '侧面'), (None, (0, 1, 0), '背面'))


def views(st, info):
    """三视图：同一比例、同一条地面线，左边是标尺，右边一列是配色和数据。phish_lure 另给张开的样子。"""
    cr = st.cr; W, H = 2200, 1040; items = [(p, v, t, []) for p, v, t in VIEWS]
    if 'open' in cr.poses: items.insert(1, ('open', (0, -1, 0), '张开', []))
    side = 300; aw, top, bot = W - side - 150, 118, 92; ext = []
    for p, v, t, box in items: P = cr.points(p); r = np.cross(-np.array(v, float), (0, 0, 1)); box += [float((P @ r).min()), float((P @ r).max()), float(P[:, 2].max())]; ext.append(box[1] - box[0])
    tall = max(b[3][2] for b in items) - cr.floor; gap = 0.10 * max(ext); ppm = min((H - top - bot - 26) / tall, aw / (sum(ext) + gap * (len(items) - 1) + 0.02)); H = min(H, max(176 + 80 * len(info) + 164 + 48 * math.ceil(len({m for p in cr.parts for m in p.geo.m}) / 5), round(top + 40 + tall * ppm + bot))); im = Image.new('RGB', (W, H), PAPER); d = ImageDraw.Draw(im); gy = H - bot; big = tall > 2.5; step = 1.0 if big else 0.25
    d.rectangle([0, gy, W, H], '#DDE2F1'); z = 0.0
    while gy - z * ppm > top - 12: y = round(gy - z * ppm); d.line([(96, y), (W - side, y)], '#CBD2E6' if z else '#9AA3C4', 2 if z else 3); label(d, (84, y), f'{z:g}', 22, '#6B7399', 'rm'); z += step
    label(d, (84, top - 44), 'm', 22, '#6B7399', 'rm'); used = sum(ext) * ppm + gap * ppm * (len(items) - 1); x = 118 + (aw - used) / 2
    for (p, v, t, b), e in zip(items, ext):
        im2, x0, y0, _ = st.ortho(p, v, ppm, n=14); sx = x + (x0 - b[0]) * ppm; sy = gy - (y0 - cr.floor) * ppm - im2.height; sh = Image.new('L', (W, H)); cx = x + e * ppm / 2; ImageDraw.Draw(sh).ellipse([cx - e * ppm * 0.46, gy - 9, cx + e * ppm * 0.46, gy + 13], 120); im.paste(Image.new('RGB', (W, H), '#8089B3'), (0, 0), blur(sh, 6)); im.paste(im2, (round(sx), round(sy)), im2); label(d, (cx, gy + 48), t, 30, '#3A3F63', 'mm'); x += e * ppm + gap * ppm
    d.rectangle([W - side, 0, W, H], INK); x = W - side + 34; label(d, (x, 60), cr.title, 50, '#FFFFFF', 'lm'); label(d, (x, 112), st.id, 23, cr.palette[0], 'lm'); y = 176
    for a, b in info:
        label(d, (x, y), a, 21, '#9C95C9'); px = 27
        while font(px).getlength(b) > side - 56: px -= 1
        label(d, (x, y + 28), b, px, '#FFFFFF'); y += 80
    label(d, (x, y), '主色 / 辅色', 21, '#9C95C9'); y += 34
    for k, c in enumerate(cr.palette): d.rounded_rectangle([x + 118 * k, y, x + 118 * k + 104, y + 46], 9, c); label(d, (x + 118 * k + 52, y + 23), c, 18, INK, 'mm')
    y += 72; label(d, (x, y), '材质', 21, '#9C95C9'); y += 34; import mats; names = sorted({m for p in cr.parts for m in p.geo.m})
    for k, n in enumerate(names): X, Y = x + (k % 5) * 48, y + (k // 5) * 48; m = mats.MATS[n]; d.rounded_rectangle([X, Y, X + 40, Y + 40], 7, m['color']); d.polygon([(X + 40, Y + 6), (X + 40, Y + 40), (X + 6, Y + 40)], m['shade']) if m['kind'] != 'lamp' else None
    label(d, (118, 46), '三视图', 34, '#3A3F63', 'lm'); return im


def icon(st, n=512):
    """图标：三分之二侧面，白色贴纸边加一圈细深色。"""
    from scipy.ndimage import distance_transform_edt as edt
    q = st.cr.icon; v = np.array(q['eye'], float) - np.array(q['look']) if 'eye' in q else np.array(q['view'], float); S = 2; m = n * S; edge = 18 * S; im, *_ = st.ortho(q.get('pose'), v, fit=(m - 2 * edge, m - 2 * edge), n=16, pad=0.002, only=q.get('only'))
    c = Image.new('RGBA', (m, m)); c.paste(im, ((m - im.width) // 2, (m - im.height) // 2)); a = np.asarray(c.getchannel('A'), float) / 255; dist = edt(a < 0.5); w1 = np.clip(9.5 * S - dist + 0.5, 0, 1); w2 = np.clip(12.5 * S - dist + 0.5, 0, 1); base = np.zeros((m, m, 4)); base[..., :3] = np.array(rgb('#2A2050')) * (1 - w1[..., None]) + 255 * w1[..., None]; base[..., 3] = w2 * 255
    b = Image.fromarray(np.round(base).astype(np.uint8), 'RGBA'); b.alpha_composite(c); return b.resize((n, n), Image.LANCZOS)


MOVES = {  # 招牌动作：部件名（或去掉编号、左右的前缀）→ 沿清单里那根轴推多少，见 scene.drive；字符串是现成姿势；第三项是视线方向
    'spam_ghost': ('整齐划一地往上蹦', {'A_Ghost': 0.22, 'A_Sign': 24}), 'phish_lure': ('盒盖一掀就是嘴', 'open'), 'mirage': ('转 90 度，猫变鸭子', {'A_ShellA': 90, 'A_ShellB': 90}, (0, -1, 0.06)),
    'popup': ('弹窗歪开，按钮吐舌头', {'A_Win1': -15, 'A_Win2': 15, 'A_Win3': -32, 'A_Win4': 32, 'A_Button': -48}), 'captcha': ('请点出所有红绿灯', {**{f'A_Tile{k}': (0, 0, 180) for k in (1, 3, 4, 5, 7, 8)}, **{f'A_Tile{k}': 0.13 for k in (2, 6, 9)}}),
    'buffer': ('加载着加载着，睡着了', {'A_Lid': 36, 'A_Bubble': 1.6, 'A_Ring1': 140, 'A_Ring3': 90}), 'boss_queue': ('笑脸全翻过去，面具后面是空的', {'A_FaceMask': -70, 'A_Mask': 180, 'A_Screen': 10}),
    'boss_index': ('抽屉齐射，翅膀展开', {'A_Drawer': 0.5, 'A_ElytraL': 14, 'A_ElytraR': -14, **{f'A_PageL{k}': 12 + k for k in range(1, 6)}, **{f'A_PageR{k}': -12 - k for k in range(1, 6)}}, (-0.30, -1, 0.14)), 'boss_compactor': ('缩回核心，压板砸到底', {'A_Throat': 1.3, 'A_PressTop': 1.15, 'A_Jaw': -11}),
    'elite_loop': ('整条蛇绕着核心转', {'A_Seg01': {'orbit': 110}, 'A_Track': -40, 'A_CoreRing': 45}),
}


def one(id, want=('hero', 'views', 'icon', 'bits', 'move')):
    st = Stage(id); cr = st.cr; PRE.mkdir(parents=True, exist_ok=True); lo, hi = cr.bounds(); s = hi - lo
    if 'hero' in want: hero(st, IDS.index(id) + 1).save(PRE / f'hero_{id}.jpg', quality=90, subsampling=0)
    if 'views' in want:
        info = [('宽 × 深 × 高', f'{s[0]:.2f} × {s[1]:.2f} × {s[2]:.2f} 米'), ('三角面', f'{cr.tris()}'), ('可动部件', f'{len(cr.parts) - 1} 个')] + ([('离地悬空', f'{cr.hover:.2f} 米')] if cr.hover else []); views(st, info).save(PRE / f'views_{id}.jpg', quality=90, subsampling=0)
    if 'icon' in want: (OUT / 'icons').mkdir(parents=True, exist_ok=True); icon(st).save(OUT / 'icons' / f'{id}.png', optimize=True)
    if 'bits' in want:  # 身高对比、白模、夜景要用的小图
        v = (-0.34, -0.94, 0.0); im, x0, y0, ppm = st.ortho(None, v, 460 if id in SMALL else 190, n=12); im.save(WORK / f'line_{id}.png'); meta = dict(x0=x0, y0=y0 - cr.floor, ppm=ppm, title=cr.title, h=float(s[2]), hover=cr.hover, pal=cr.palette, tris=cr.tris()); (WORK / f'{id}.json').write_text(json.dumps(meta, ensure_ascii=False))
        v = (-0.55, -1, 0.28); st.ortho(None, v, fit=(460, 440), n=10, clay=1.0)[0].save(WORK / f'clay_{id}.png'); st.ortho('attack', v, fit=(460, 440), n=12, night=1.0)[0].save(WORK / f'night_{id}.png'); st.ortho('attack', v, fit=(460, 440), n=8, glow=1.0)[0].save(WORK / f'glow_{id}.png')
        if st.far:
            v = (-0.5, -1, 0.12); f = (290, 400); im, *_, ppm = st.ortho(None, v, fit=f, n=12); im.save(WORK / f'near_{id}.png'); hide = st.ink + list(st.objs.values())
            for k in hide: k.hide_render = True
            st.far.hide_render = False; f, r = -np.array(v) / np.linalg.norm(v), None; r = np.cross(f, (0, 0, 1)); r /= np.linalg.norm(r); u = np.cross(r, f); P = cr.points(); a, b = P @ r, P @ u; c = r * (a.min() + a.max()) / 2 + u * (b.min() + b.max()) / 2; st.sc.look(tuple(c - f * 40), tuple(c), ortho=im.width / ppm); st.sc.set_globals(); st.sc.shoot(im.width, im.height, 12, st.tmp).save(WORK / f'far_{id}.png')
            for k in hide: k.hide_render = False
            st.far.hide_render = True
    if 'move' in want: from scene import drive; _, q, *v = MOVES[id]; st.persp(q if isinstance(q, str) else drive(cr, q), v[0] if v else (-0.42, -1, 0.20), 560, 460, 46, 14, margin=0.04).save(WORK / f'move_{id}.png')
    print(id, 'ok')


# ================================================================ 拼总图
def human(h):
    """1.62 米的站姿人形剪影，高 h 像素。"""
    S = 4; u = h * S; im = Image.new('L', (int(u * 0.42), int(u) + 4)); d = ImageDraw.Draw(im); cx = im.width / 2; P = lambda pts: d.polygon([(cx + x * u, (1 - y) * u) for x, y in pts], 255)
    d.ellipse([cx - 0.058 * u, 0.0 * u, cx + 0.058 * u, 0.135 * u], 255); P([(-0.075, 0.93), (-0.082, 0.84), (0.082, 0.84), (0.075, 0.93)]); d.pieslice([cx - 0.078 * u, -0.004 * u, cx + 0.078 * u, 0.15 * u], 180, 360, 255); P([(-0.022, 0.88), (-0.022, 0.80), (0.022, 0.80), (0.022, 0.88)])
    P([(-0.105, 0.815), (-0.03, 0.835), (0.03, 0.835), (0.105, 0.815), (0.085, 0.62), (0.075, 0.60), (0.115, 0.42), (-0.115, 0.42), (-0.075, 0.60), (-0.085, 0.62)])
    for s in (-1, 1): P([(s * 0.105, 0.815), (s * 0.128, 0.78), (s * 0.142, 0.60), (s * 0.138, 0.44), (s * 0.112, 0.44), (s * 0.108, 0.60), (s * 0.085, 0.74)]); P([(s * 0.018, 0.44), (s * 0.092, 0.44), (s * 0.070, 0.22), (s * 0.062, 0.03), (s * 0.030, 0.03), (s * 0.026, 0.22)]); P([(s * 0.020, 0.035), (s * 0.066, 0.035), (s * 0.088, 0.0), (s * 0.018, 0.0)])
    return im.resize((im.width // S, im.height // S), Image.LANCZOS)


def lineup():
    meta = {i: json.loads((WORK / f'{i}.json').read_text()) for i in IDS}; W, H, ppm = 3200, 1040, 96.0; im = vgrad(W, H, '#DCE6FA', '#F7F4FB'); d = ImageDraw.Draw(im); gy = H - 118; d.rectangle([0, gy, W, H], '#C9D1E8')
    for z in range(0, 8): y = round(gy - z * ppm); d.line([(70, y), (W, y)], '#B9C4E2' if z else '#8C97C0', 2 if z else 4); label(d, (60, y), str(z), 24, '#6B7399', 'rm')
    label(d, (62, 46), '米', 24, '#6B7399', 'rm'); label(d, (104, 50), '噪声体身高对比', 46, INK, 'lm'); label(d, (104, 98), '同一比例，一格一米；灰影是 1.62 米的人', 24, '#6B7399', 'lm')

    def put(img, x, y): im.paste(img, (round(x), round(y)), img)

    def draw(i, x, gy, ppm, name=26):
        m = meta[i]; s = Image.open(WORK / f'line_{i}.png'); k = ppm / m['ppm']; s = s.resize((round(s.width * k), round(s.height * k)), Image.LANCZOS); sh = Image.new('L', im.size); ImageDraw.Draw(sh).ellipse([x + s.width * 0.10, gy - 0.06 * ppm, x + s.width * 0.90, gy + 0.09 * ppm], 130); im.paste(Image.new('RGB', im.size, '#7A84B0'), (0, 0), blur(sh, 0.05 * ppm)); put(s, x, gy - m['y0'] * ppm - s.height); cx = x + s.width / 2; label(d, (cx, gy + 30), m['title'], name, INK, 'mt'); label(d, (cx, gy + 34 + name * 1.12), f"{m['h']:.2f} m", name * 0.82, '#6B7399', 'mt'); return s.width

    def person(x, gy, ppm, name=26):
        s = human(round(1.62 * ppm)); im.paste(Image.new('RGB', s.size, '#59618C'), (round(x), round(gy - s.height)), s); label(d, (x + s.width / 2, gy + 30), '人', name, INK, 'mt'); label(d, (x + s.width / 2, gy + 34 + name * 1.12), '1.62 m', name * 0.82, '#6B7399', 'mt'); return s.width
    # 左下：真实比例；左上：小型放大看
    x = 96; x += person(x, gy, ppm, 20) + 6
    for i in SMALL: x += draw(i, x, gy, ppm, 20) - 2
    big0 = x; zx0, zy0, zx1, zy1 = 96, 142, big0 - 22, gy - 1.62 * ppm - 34; panel = Image.new('L', im.size); ImageDraw.Draw(panel).rounded_rectangle([zx0, zy0, zx1, zy1], 22, 235); im.paste(Image.new('RGB', im.size, '#FFFFFF'), (0, 0), panel)
    wide = {i: Image.open(WORK / f'line_{i}.png').width / meta[i]['ppm'] for i in SMALL}; rows = [SMALL[:3], SMALL[3:]]; rh = (zy1 - zy0 - 40) / 2; kk = min(min((zx1 - zx0 - 70) / sum(wide[i] for i in r) for r in rows), (rh - 88) / 1.24)
    label(d, (zx0 + 22, zy0 + 28), f'小型，放大 {kk / ppm:.1f} 倍', 24, '#4A4F78', 'lm')
    for j, r in enumerate(rows):
        g2 = zy0 + 34 + rh * (j + 1) - 80; gap = (zx1 - zx0 - 40 - sum(wide[i] for i in r) * kk) / 4; xx = zx0 + 20 + gap; d.line([(zx0 + 16, g2), (zx1 - 16, g2)], '#AEB8DA', 3)
        for i in r: xx += draw(i, xx, g2, kk, 20) + gap
    rest = IDS[6:]; free = W - 30 - big0 - sum(Image.open(WORK / f'line_{i}.png').width * ppm / meta[i]['ppm'] for i in rest); x = big0 + free / 5
    for i in rest: x += draw(i, x, gy, ppm, 28) + free / 5
    im.save(PRE / 'lineup.jpg', quality=91, subsampling=0)


def grid(kind, title, bg0, bg1, fg):
    cw, ch, top = 480, 500, 96; im = vgrad(cw * 5, ch * 2 + top + 20, bg0, bg1); d = ImageDraw.Draw(im); label(d, (34, 52), title, 42, fg, 'lm')
    for k, i in enumerate(IDS):
        s = Image.open(WORK / f'{kind}_{i}.png'); m = json.loads((WORK / f'{i}.json').read_text()); x, y = k % 5 * cw, top + k // 5 * ch; X, Y = x + (cw - s.width) // 2, y + (446 - s.height); im.paste(s, (X, Y), s)
        if kind == 'night':
            g = Image.open(WORK / f'glow_{i}.png'); L = Image.new('RGBA', im.size); L.paste(g, (X, Y)); box = (max(0, x - 60), max(0, y - 60), min(im.width, x + cw + 60), min(im.height, y + ch + 60)); im.paste(bloom(im.crop(box), L.crop(box), 1.15), box[:2])
        label(ImageDraw.Draw(im), (x + cw / 2, y + 470), m['title'], 26, fg, 'mm')
    im.save(PRE / f'{kind}.jpg', quality=90, subsampling=0)


def icons():
    """图标总览：深浅两种底、四种尺寸。"""
    im = Image.new('RGB', (2400, 860), '#F4F2FB'); d = ImageDraw.Draw(im); d.rectangle([0, 430, 2400, 860], '#241C46')
    for k, i in enumerate(IDS):
        c = Image.open(OUT / 'icons' / f'{i}.png')
        for y0 in (0, 430):
            x = k * 240
            for n, X, Y in ((224, 8, 14), (96, 14, 262), (64, 118, 278), (32, 190, 294)): q = c.resize((n, n), Image.LANCZOS); im.paste(q, (x + X, y0 + Y), q)
            label(d, (x + 120, y0 + 392), json.loads((WORK / f'{i}.json').read_text())['title'], 24, '#4A4070' if not y0 else '#CFC6F2', 'mm')
    im.save(PRE / 'icons.jpg', quality=91, subsampling=0)


def fars():
    """头目的远看简模和原模并排：上面放大看，下面是它真正出场时的大小。"""
    big = IDS[6:]; im = vgrad(2400, 860, '#CFE0F6', '#EEF1FA'); d = ImageDraw.Draw(im); label(d, (34, 50), '远看简模（每组左边原模，右边不超过 300 面）', 36, INK, 'lm')
    for k, i in enumerate(big):
        a, b = Image.open(WORK / f'near_{i}.png'), Image.open(WORK / f'far_{i}.png'); x = k * 600
        for j, q in enumerate((a, b)): im.paste(q, (x + j * 300 + (300 - q.width) // 2, 520 - q.height), q); t = q.resize((round(q.width * 0.42), round(q.height * 0.42)), Image.LANCZOS); im.paste(t, (x + j * 300 + (300 - t.width) // 2, 740 - t.height), t)
        label(d, (x + 300, 800), json.loads((WORK / f'{i}.json').read_text())['title'], 28, INK, 'mm')
    im.save(PRE / 'far.jpg', quality=90, subsampling=0)


def moves():
    """招牌动作：只靠推部件摆出来的样子。"""
    im = Image.new('RGB', (2800, 1080)); d = ImageDraw.Draw(im)
    for k, i in enumerate(IDS):
        x, y = k % 5 * 560, k // 5 * 540; c = THEME[i]; im.paste(vgrad(560, 540, c[0], c[1]), (x, y)); q = Image.open(WORK / f'move_{i}.png'); al = q.getchannel('A'); im.paste(Image.new('RGB', q.size, '#FFFFFF'), (x, y + 8), blur(al.filter(ImageFilter.MaxFilter(9)), 10).point(lambda v: int(v * 0.45))); im.paste(q, (x, y + 8), q)
        d.rectangle([x, y + 476, x + 560, y + 540], INK); label(d, (x + 22, y + 508), json.loads((WORK / f'{i}.json').read_text())['title'], 27, json.loads((WORK / f'{i}.json').read_text())['pal'][0], 'lm'); label(d, (x + 538, y + 508), MOVES[i][0], 23, '#FFFFFF', 'rm')
    im.save(PRE / 'moves.jpg', quality=90, subsampling=0)


def sheets(): lineup(); fars(); moves(); grid('clay', '白模（红色 = 反面朝外，应当一处都没有）', '#7C84A6', '#B9C0D6', '#FFFFFF'); grid('night', '夜里', '#0D0B24', '#231C4C', '#CFC6F2'); icons()


if __name__ == '__main__':
    a = sys.argv[1:]; want = [q[7:].split(',') for q in a if q.startswith('--only=')]; WORK.mkdir(parents=True, exist_ok=True)
    for i in [q for q in a if not q.startswith('-')]: one(i, *want)
    if '--sheets' in a: sheets()
