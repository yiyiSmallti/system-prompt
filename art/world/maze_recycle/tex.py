"""程序绘制全部贴图。手绘感平涂 + 墨线，不用照片和噪点。产物：tex/*.png 和图集坐标表。"""
import math, json, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

FB = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'; FM = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
_f = {}
def font(sz, bold=True, mono=False):
    k = (int(sz), bold, mono)
    if k not in _f: _f[k] = ImageFont.truetype(FB if bold else FM, int(sz), index=7 if mono else 2)
    return _f[k]

PAL = dict(
 teal0='#14262E', teal1='#1F3A44', teal2='#2C515E', teal3='#3F6F7B', teal4='#5E929B', teal5='#8FBCBF', teal6='#CBE3DF', ink='#1A2A32',
 rust0='#6B2F1E', rust1='#9C4526', rust2='#D06A35', rust3='#EE9452', rust4='#FFC58C', orange='#FF9F40', amber='#FFB84D', red='#DC3D4B',
 grn0='#0F4434', grn1='#1F7A57', grn2='#3FBF7F', grn3='#85E6AE', grn4='#D2FBE0', lime='#B9E24C', mint='#6FE0C0', mintL='#B9F3E1',
 cream0='#8E8069', cream1='#BFB192', cream2='#E0D4B6', cream3='#F4ECD6', cream4='#FFFCF2', fold0='#C98B2B', fold1='#F0B740', fold2='#FFD772',
 slate0='#343C4E', slate1='#566178', slate2='#8492AA', slate3='#B9C5D5', slate4='#E6EDF3', white='#FFFFFF', steel='#9FB0BC', steelL='#D5E0E6',
 pink='#F78FB3', pinkL='#FFC2D6', coral='#F2665F', coralL='#FFA79F', yellow='#FFD24A', yellowL='#FFE99A', sky='#56B6F2', skyL='#A9DCFA',
 violet='#9C7EF0', violetL='#CDBDFB', blue='#3F6FEA', blueL='#8DAEF8', magenta='#E255B4', wine='#7C2F4C', navy='#24346B', black='#10161B',
 glowG='#7BFFB4', glowO='#FFB565', glowR='#FF6A5A', glowW='#F2FFF6', glowB='#8FD4FF', glowP='#FF9CC8', cable0='#22303A', cable1='#3B4C59', bone='#EFE6D0', moss='#5C8F6E', sludge='#3FBF7F')
def rgb(c):
    if isinstance(c, (tuple, list)): return tuple(int(v) for v in c[:3])
    c = PAL.get(c, c); return tuple(int(c[i:i+2], 16) for i in (1, 3, 5))
def mix(a, b, t): a, b = rgb(a), rgb(b); return tuple(int(round(x+(y-x)*t)) for x, y in zip(a, b))
def mul(a, k): return tuple(max(0, min(255, int(round(x*k)))) for x in rgb(a))
INK = rgb('ink')

class C:
    """超采样画布，坐标用成品像素。"""
    def __init__(s, w, h, bg=None, S=3):
        s.w, s.h, s.S = w, h, S; s.im = Image.new('RGBA', (int(round(w*S)), int(round(h*S))), (rgb(bg)+(255,)) if bg is not None else (0, 0, 0, 0)); s.d = ImageDraw.Draw(s.im)
    def _c(s, c, a=255): return None if c is None else (c if isinstance(c, tuple) and len(c) == 4 else rgb(c)+(a,))
    def rr(s, x0, y0, x1, y1, r=0, f=None, o=None, w=0, a=255):
        S = s.S; s.d.rounded_rectangle([x0*S, y0*S, max(x0*S, x1*S-1), max(y0*S, y1*S-1)], r*S, s._c(f, a), s._c(o), int(round(w*S)))
    def poly(s, p, f=None, o=None, w=0):
        q = [(x*s.S, y*s.S) for x, y in p]
        if f is not None: s.d.polygon(q, s._c(f))
        if o is not None and w: s.d.line(q+[q[0], q[1]], s._c(o), int(round(w*s.S)), joint='curve')
    def line(s, p, c, w, cap=True):
        q = [(x*s.S, y*s.S) for x, y in p]; W = w*s.S; s.d.line(q, s._c(c), max(1, int(round(W))), joint='curve')
        if cap:
            for x, y in (q[0], q[-1]): s.d.ellipse([x-W/2, y-W/2, x+W/2, y+W/2], s._c(c))
    def ell(s, x, y, rx, ry=None, f=None, o=None, w=0, a=255):
        ry = rx if ry is None else ry; S = s.S; s.d.ellipse([(x-rx)*S, (y-ry)*S, (x+rx)*S, (y+ry)*S], s._c(f, a), s._c(o), int(round(w*S)))
    def arc(s, x, y, r, a0, a1, c, w): S = s.S; s.d.arc([(x-r)*S, (y-r)*S, (x+r)*S, (y+r)*S], a0, a1, s._c(c), int(round(w*S)))
    def pie(s, x, y, r, a0, a1, c): S = s.S; s.d.pieslice([(x-r)*S, (y-r)*S, (x+r)*S, (y+r)*S], a0, a1, s._c(c))
    def text(s, x, y, t, sz, c, an='mm', bold=True, mono=False, sp=None):
        s.d.text((x*s.S, y*s.S), t, s._c(c), font(sz*s.S, bold, mono), an, spacing=(sp or sz*.3)*s.S, align='center' if an[0] == 'm' else 'left')
    def grad(s, x0, y0, x1, y1, c0, c1, r=0):
        S = s.S; W, H = int((x1-x0)*S), int((y1-y0)*S); t = np.linspace(0, 1, H)[:, None, None]; A = np.array(rgb(c0))*(1-t)+np.array(rgb(c1))*t
        g = Image.fromarray(np.broadcast_to(A, (H, W, 3)).round().astype(np.uint8)).convert('RGBA'); m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, W-1, H-1], r*S, 255)
        s.im.paste(g, (int(x0*S), int(y0*S)), m); s.d = ImageDraw.Draw(s.im)
    def over(s, fn):
        """半透明层：fn 在新画布上画，再叠上来。"""
        o = C(s.w, s.h, None, s.S); fn(o); s.im = Image.alpha_composite(s.im, o.im); s.d = ImageDraw.Draw(s.im)
    def scan(s, x0, y0, x1, y1, step=4, a=38):
        def f(o):
            y = y0
            while y < y1: o.d.rectangle([x0*s.S, y*s.S, x1*s.S, (y+step*.45)*s.S], (8, 20, 24, a)); y += step
        s.over(f)
    def paste(s, im, x, y, w=None, h=None, rot=0):
        w = w or im.width; h = h or im.height; q = im.resize((max(1, int(w*s.S)), max(1, int(h*s.S))), Image.LANCZOS)
        if rot: q = q.rotate(rot, Image.BICUBIC, expand=True)
        s.im.alpha_composite(q, (max(0, int(x*s.S-q.width/2)), max(0, int(y*s.S-q.height/2)))) if 0 <= x*s.S-q.width/2 and 0 <= y*s.S-q.height/2 else s._pc(q, x, y); s.d = ImageDraw.Draw(s.im)
    def _pc(s, q, x, y):
        o = Image.new('RGBA', s.im.size, (0, 0, 0, 0)); o.paste(q, (int(x*s.S-q.width/2), int(y*s.S-q.height/2))); s.im = Image.alpha_composite(s.im, o)
    def out(s): return s.im.resize((s.w, s.h), Image.LANCZOS)

# ───────────────────────── 图标 ─────────────────────────
def g_mail(c, k): c.rr(22, 32, 78, 70, 5, k); c.line([(25, 36), (50, 56), (75, 36)], c.bgc, 4.5)
def g_chat(c, k): c.rr(20, 26, 80, 64, 14, k); c.poly([(32, 60), (30, 78), (48, 62)], k); [c.ell(x, 45, 4.4, f=c.bgc) for x in (36, 50, 64)]
def g_music(c, k): c.line([(40, 70), (40, 30), (70, 24), (70, 62)], k, 6); c.ell(33, 70, 9, 7, k); c.ell(63, 63, 9, 7, k)
def g_cam(c, k): c.rr(18, 34, 82, 74, 8, k); c.poly([(38, 36), (43, 26), (57, 26), (62, 36)], k); c.ell(50, 54, 13, f=c.bgc); c.ell(50, 54, 7, f=k)
def g_photo(c, k): c.rr(20, 26, 80, 74, 6, k); c.poly([(25, 69), (42, 44), (54, 60), (62, 50), (75, 69)], c.bgc); c.ell(64, 38, 5, f=c.bgc)
def g_cal(c, k): c.rr(22, 26, 78, 78, 7, k); c.rr(22, 26, 78, 40, 7, 'coral'); c.text(50, 59, '30', 27, c.bgc)
def g_clock(c, k): c.ell(50, 50, 30, f=k); c.line([(50, 32), (50, 50), (63, 58)], c.bgc, 5.5)
def g_pin(c, k): c.ell(50, 41, 20, f=k); c.poly([(32, 49), (68, 49), (50, 82)], k); c.ell(50, 41, 8, f=c.bgc)
def g_heart(c, k): c.ell(37, 41, 15, f=k); c.ell(63, 41, 15, f=k); c.poly([(23.5, 47), (76.5, 47), (50, 78)], k)
def g_star(c, k): c.poly([(50+(31 if i % 2 == 0 else 14)*math.sin(i*math.pi/5), 52-(31 if i % 2 == 0 else 14)*math.cos(i*math.pi/5)) for i in range(10)], k)
def g_play(c, k): c.poly([(36, 26), (36, 74), (77, 50)], k)
def g_call(c, k): c.arc(66, 34, 40, 95, 178, k, 13); c.ell(31, 35, 9, f=k); c.ell(64, 69, 9, f=k)
def g_gear(c, k):
    [c.poly([(50+math.cos(a-w)*r, 50+math.sin(a-w)*r) if j < 2 else (50+math.cos(a+w)*r, 50+math.sin(a+w)*r) for j, (r, w) in enumerate(((22, .22), (32, .15), (32, .15), (22, .22)))], k) for a in [i*math.pi/4 for i in range(8)]]; c.ell(50, 50, 23, f=k); c.ell(50, 50, 9.5, f=c.bgc)
def g_bell(c, k): c.pie(50, 48, 21, 180, 360, k); c.rr(29, 46, 71, 64, 2, k); c.rr(23, 62, 77, 69, 3, k); c.ell(50, 73, 6, f=k)
def g_bag(c, k): c.rr(25, 40, 75, 79, 6, k); c.arc(50, 41, 13, 180, 360, k, 5); c.arc(50, 48, 11, 20, 160, c.bgc, 4)
def g_cloud(c, k): c.ell(37, 56, 15, f=k); c.ell(54, 46, 19, f=k); c.ell(69, 58, 12.5, f=k); c.rr(36, 55, 70, 71, 6, k)
def g_bolt(c, k): c.poly([(56, 20), (30, 56), (48, 56), (42, 82), (71, 43), (52, 43)], k)
def g_pad(c, k): c.rr(17, 36, 83, 70, 17, k); c.rr(28, 49.5, 46, 55.5, 1, c.bgc); c.rr(34, 43.5, 40, 61.5, 1, c.bgc); c.ell(62, 56, 4.3, f=c.bgc); c.ell(71, 48, 4.3, f=c.bgc)
def g_book(c, k): c.rr(20, 28, 49, 74, 4, k); c.rr(51, 28, 80, 74, 4, k); [c.line([(26, y), (43, y)], c.bgc, 3) for y in (40, 50, 60)]; [c.line([(57, y), (74, y)], c.bgc, 3) for y in (40, 50, 60)]
def g_smile(c, k): c.ell(50, 50, 32, f='yellow'); c.ell(39, 43, 4.6, 6.5, INK); c.ell(61, 43, 4.6, 6.5, INK); c.arc(50, 50, 18, 20, 160, INK, 5)
def g_cry(c, k): c.ell(50, 50, 32, f='yellow'); c.line([(33, 42), (44, 46)], INK, 5); c.line([(67, 42), (56, 46)], INK, 5); c.arc(50, 71, 12, 205, 335, INK, 5); c.rr(31, 50, 39, 78, 4, 'sky'); c.rr(61, 50, 69, 78, 4, 'sky')
def g_shock(c, k): c.ell(50, 50, 32, f='yellow'); c.ell(39, 42, 6, 8, 'white', INK, 3); c.ell(61, 42, 6, 8, 'white', INK, 3); c.ell(50, 66, 7, 9, INK)
def g_trash(c, k): c.poly([(29, 38), (71, 38), (67, 80), (33, 80)], k); c.rr(24, 29, 76, 36, 3, k); c.rr(42, 22, 58, 30, 3, k); [c.line([(x, 46), (x+(50-x)*.06, 72)], c.bgc, 3.6) for x in (40, 50, 60)]
def g_folder(c, k): c.rr(19, 28, 48, 50, 5, k); c.rr(19, 35, 81, 74, 6, k); c.rr(19, 44, 81, 47, 0, c.bgc)
def g_doc(c, k): c.poly([(29, 20), (60, 20), (73, 34), (73, 80), (29, 80)], k); c.poly([(60, 20), (60, 34), (73, 34)], c.bgc); [c.line([(37, y), (64, y)], c.bgc, 3.6) for y in (46, 57, 68)]
def g_link(c, k):
    for s in (-1, 1):
        a = math.radians(-40); x, y = 50+s*17*math.cos(a), 50+s*17*math.sin(a); p = [(x+math.cos(a)*u*17-math.sin(a)*v*9.5, y+math.sin(a)*u*17+math.cos(a)*v*9.5) for u, v in ((-.9, -1), (.9, -1), (1.25, 0), (.9, 1), (-.9, 1), (-1.25, 0))]; c.poly(p, None, k, 6.5)
    c.line([(43, 30), (40, 21)], 'coral', 4); c.line([(57, 70), (60, 79)], 'coral', 4)
def g_lock(c, k): c.arc(50, 42, 14, 180, 360, k, 7); c.rr(36-3.4, 41, 36+3.4, 52, 0, k); c.rr(64-3.4, 41, 64+3.4, 52, 0, k); c.rr(27, 47, 73, 80, 6, k); c.ell(50, 62, 5.5, f=c.bgc)
def g_wifi(c, k): [c.arc(50, 70, r, 222, 318, k, 7) for r in (47, 33, 19)]; c.ell(50, 68, 5, f=k)
def g_batt(c, k): c.rr(17, 34, 77, 66, 6, None, k, 5.5); c.rr(79, 43, 85, 57, 2, k); c.rr(24, 41, 34, 59, 2, 'coral')
def g_cursor(c, k): c.poly([(33, 19), (33, 73), (46, 61), (55, 81), (65, 76), (56, 57), (73, 56)], k)
def g_ques(c, k): c.text(50, 50, '?', 58, k)
def g_brk(c, k): c.rr(21, 25, 79, 75, 5, k); c.poly([(26, 70), (42, 47), (53, 61), (62, 52), (74, 70)], 'grn2'); c.line([(52, 22), (44, 40), (56, 51), (46, 78)], c.bgc, 6, False)
def g_disk(c, k): c.rr(22, 22, 78, 78, 5, k); c.rr(34, 22, 66, 42, 1, c.bgc); c.rr(56, 25, 62, 39, 0, k); c.rr(31, 51, 69, 78, 2, 'cream3')
ICON = dict(mail=(g_mail, 'sky'), chat=(g_chat, 'grn2'), music=(g_music, 'coral'), cam=(g_cam, 'slate2'), photo=(g_photo, 'violet'), cal=(g_cal, 'slate1'), clock=(g_clock, 'orange'), pin=(g_pin, 'red'),
 heart=(g_heart, 'pink'), star=(g_star, 'yellow'), play=(g_play, 'red'), call=(g_call, 'lime'), gear=(g_gear, 'slate2'), bell=(g_bell, 'amber'), bag=(g_bag, 'magenta'), cloud=(g_cloud, 'blueL'),
 bolt=(g_bolt, 'violet'), pad=(g_pad, 'mint'), book=(g_book, 'rust3'), smile=(g_smile, 'skyL'), cry=(g_cry, 'pinkL'), shock=(g_shock, 'mintL'), trash=(g_trash, 'teal4'), folder=(g_folder, 'fold1'),
 doc=(g_doc, 'blue'), link=(g_link, 'navy'), lock=(g_lock, 'grn1'), wifi=(g_wifi, 'blue'), batt=(g_batt, 'wine'), cursor=(g_cursor, 'teal3'), ques=(g_ques, 'magenta'), brk=(g_brk, 'coral'))
def icon(name, px=192, S=3):
    fn, bg = ICON[name]; k = px/100; c = C(px, px, None, S); bgc = rgb(bg)
    c.rr(1.5*k, 1.5*k, 98.5*k, 98.5*k, 21*k, INK); c.grad(5*k, 5*k, 95*k, 95*k, mix(bgc, 'white', .22), mul(bgc, .86), 18*k)
    q = C(100, 100, None, S*px/100); q.bgc = mix(bgc, 'ink', .12); fn(q, rgb('white')); q.im = q.im.resize(c.im.size)
    sh = Image.new('RGBA', c.im.size, (0, 0, 0, 0)); sh.paste(Image.new('RGBA', c.im.size, mul(bgc, .58)+(255,)), (0, int(3.2*k*S)), q.im.split()[3]); c.im = Image.alpha_composite(Image.alpha_composite(c.im, sh), q.im); c.d = ImageDraw.Draw(c.im)
    c.over(lambda o: o.rr(10*k, 8*k, 90*k, 13*k, 2.5*k, 'white', a=95)); return c.out()

# ───────────────────────── 窗口、对话框 ─────────────────────────
def window(w, h, title, bar='blue', body='slate4', fs=None, glow=False, S=3, pad=3):
    c = C(w, h, None, S); fs = fs or max(13, h*.075); b = fs*1.75; c.rr(0, 0, w, h, 6, INK); c.rr(pad, pad, w-pad, h-pad, 4, body)
    c.grad(pad, pad, w-pad, pad+b, mix(bar, 'white', .25), bar, 4); c.rr(pad, pad+b, w-pad, pad+b+2, 0, INK); c.text(pad+fs*.7, pad+b*.5, title, fs, 'white', 'lm')
    for i, (q, k) in enumerate((('×', 'coral'), ('□', 'slate3'), ('—', 'slate3'))):
        x = w-pad-fs*.45-(i+1)*fs*1.28; c.rr(x, pad+b*.18, x+fs*1.12, pad+b*.82, 3, k, INK, 1.4); m = x+fs*.56; y = pad+b*.5; r = fs*.24
        if i == 0: c.line([(m-r, y-r), (m+r, y+r)], INK, 2); c.line([(m+r, y-r), (m-r, y+r)], INK, 2)
        elif i == 1: c.rr(m-r, y-r, m+r, y+r, 0, None, INK, 2)
        else: c.line([(m-r, y+r*.7), (m+r, y+r*.7)], INK, 2)
    c.b = pad+b+2; return c
def button(c, x, y, w, h, t, sel=False, fs=None):
    c.rr(x+2, y+3, x+w+2, y+h+3, 6, 'slate1'); c.rr(x, y, x+w, y+h, 6, 'grn2' if sel else 'white', INK, 2); c.text(x+w/2, y+h/2, t, fs or h*.52, 'white' if sel else INK)
def dialog(w, h, title, lines, btn, bar='blue', ic='ques', fs=20, body='slate4'):
    c = window(w, h, title, bar, body, fs=17); y = c.b+(h-c.b-44)/2; im = icon(ic, 96); c.paste(im, 50, y, 58, 58)
    for i, t in enumerate(lines): c.text(92, y+(i-(len(lines)-1)/2)*fs*1.5, t, fs, INK, 'lm')
    n = len(btn); bw = 92
    for i, t in enumerate(btn): button(c, w-14-(n-i)*(bw+10), h-42, bw, 28, t, i == 0)
    return c.out()

# ───────────────────────── 图集打包 ─────────────────────────
def pack(items, W, H, pad=4, bg=None):
    """货架式打包，顺序固定。返回图和 {名: (u0,v0,u1,v1)}（v 从下往上）。"""
    im = Image.new('RGBA', (W, H), (rgb(bg)+(255,)) if bg else (0, 0, 0, 0)); R = {}; x = y = sh = 0
    for n, q in sorted(items.items(), key=lambda t: (-t[1].height, -t[1].width, t[0])):
        w, h = q.width+2*pad, q.height+2*pad
        if x+w > W: x = 0; y += sh; sh = 0
        assert y+h <= H, ('图集放不下', n, y, h, H)
        if bg:                                               # 不透明图集：边缘外扩防渗色
            e = Image.new('RGBA', (w, h)); a = q.convert('RGBA'); e.paste(a.resize((w, h), Image.NEAREST)); e.alpha_composite(a, (pad, pad)); im.paste(e, (x, y))
            im.alpha_composite(a, (x+pad, y+pad))
        else: im.paste(q, (x+pad, y+pad))
        R[n] = ((x+pad+.5)/W, 1-(y+pad+q.height-.5)/H, (x+pad+q.width-.5)/W, 1-(y+pad+.5)/H); x += w; sh = max(sh, h)
    return im, R, (y+sh)/H

# ───────────────────────── 1 调色板 ─────────────────────────
def paint():
    names = [k for k in PAL][:81]; n = 9; cs = 56; im = Image.new('RGB', (512, 512)); R = {}; rng = np.random.default_rng(3)
    for i, k in enumerate(names):
        x, y = (i % n)*cs, (i//n)*cs; col = np.array(rgb(k), float); t = np.linspace(0, 1, cs)[:, None, None]
        lo, hi = col*np.array([.84, .87, .92]), np.minimum(col*1.05+4, 255)
        if k.startswith('glow') or k in ('white', 'black'): lo = col*.94
        A = hi*(1-t)+lo*t; A = np.broadcast_to(A, (cs, cs, 3)).copy(); xx, yy = np.meshgrid(np.arange(cs), np.arange(cs)); f = rng.uniform(.10, .16); ph = rng.uniform(0, 6)
        A *= (1+.018*np.sign(np.sin((xx+yy*.45)*f*2+ph)))[..., None]; im.paste(Image.fromarray(np.clip(A, 0, 255).astype(np.uint8)), (x, y))
        R[k] = ((x+5)/512, 1-(y+cs-5)/512, (x+cs-5)/512, 1-(y+5)/512)
    return im, R

# ───────────────────────── 2 修边条 ─────────────────────────
def trim():
    W = 2048; bands = [('conc', 640), ('metal', 320), ('corr', 256), ('belt', 192), ('hazard', 96), ('pipeR', 128), ('pipeT', 128), ('pipeC', 96), ('rack', 128), ('edge', 64)]
    im = Image.new('RGB', (W, 2048)); y = 0; R = {}; rng = random.Random(11)
    def strip(h, fn, bg): c = C(W, h, bg, 2); fn(c); return c.out().convert('RGB')
    def conc(c):
        c.grad(0, 0, W, 640, '#6E99A0', '#48747F'); c.rr(0, 0, W, 46, 0, '#86AEB2'); c.rr(0, 42, W, 48, 0, '#3E6772')
        for i in range(4):
            x = i*512; c.rr(x+10, 66, x+502, 388, 14, mix('#5F8C95', '#6E9AA1', rng.random()), '#456F7B', 4); c.rr(x+16, 72, x+496, 80, 4, '#83ADB3')
            c.rr(x+10, 404, x+502, 618, 14, mix('#527F89', '#5B8891', rng.random()), '#3D6570', 4); c.rr(x+16, 410, x+496, 417, 4, '#749FA6')
            for u, v in ((44, 104), (468, 104), (44, 350), (468, 350), (44, 440), (468, 440)): c.ell(x+u, v, 9, f='#3D6570'); c.ell(x+u, v+2.5, 6, f='#84ADB3')
            for _ in range(5):                                # 淌下来的水痕
                u = x+rng.uniform(40, 470); L = rng.uniform(60, 190); w = rng.uniform(7, 17); c.rr(u, 48, u+w, 48+L, w/2, '#4C7883')
            for _ in range(3):
                u = x+rng.uniform(40, 420); v = rng.uniform(130, 330)
                for k in range(rng.randint(2, 4)): c.line([(u+k*12, v), (u+k*12+14, v-20)], '#4F7B85', 3)
        pts = [(x, 578-14*math.sin(x/W*2*math.pi*5)-9*math.sin(x/W*2*math.pi*13+1)) for x in range(0, W+1, 16)]; c.poly(pts+[(W, 640), (0, 640)], '#3B7466'); c.poly([(x, y_+24) for x, y_ in pts]+[(W, 640), (0, 640)], '#2C5C55')
        c.rr(0, 474, W, 486, 0, '#D9793F'); c.rr(0, 486, W, 490, 0, '#A9552C')
    def metal(c):
        c.grad(0, 0, W, 320, '#5C8E9B', '#437280')
        for i in range(8):
            x = i*256; c.rr(x+6, 10, x+250, 206, 10, mix('#52848F', '#5F949F', rng.random()), '#2C505D', 4); c.rr(x+12, 16, x+244, 23, 3, '#7FAEB4'); c.rr(x+6, 218, x+250, 310, 10, '#497887', '#2C505D', 4)
            for u in (24, 232):
                for v in (36, 186, 236, 292): c.ell(x+u, v, 6, f='#1C3540'); c.ell(x+u, v-1.5, 4, f='#7EA7AE')
            if i % 3 == 1: [c.rr(x+60, 60+k*22, x+196, 70+k*22, 5, '#1C3540') for k in range(5)]
            if i % 4 == 2: c.rr(x+70, 60, x+186, 150, 6, '#D9793F', '#1C3540', 4); c.text(x+128, 104, str(rng.randint(10, 99)), 58, '#1C3540')
    def corr(c):
        for i in range(64):
            x = i*32; c.rr(x, 0, x+32, 256, 0, '#4E7C88'); c.rr(x, 0, x+9, 256, 0, '#6D9BA4'); c.rr(x+20, 0, x+32, 256, 0, '#3A6370')
        c.rr(0, 0, W, 14, 0, '#8DB6BA'); c.rr(0, 14, W, 18, 0, '#24434F'); c.rr(0, 236, W, 256, 0, '#2B4D5A'); c.rr(0, 120, W, 136, 0, '#335968'); c.rr(0, 120, W, 124, 0, '#7FABB2')
    def belt(c):
        c.rr(0, 0, W, 192, 0, '#2A3B45'); c.rr(0, 0, W, 14, 0, '#17242B'); c.rr(0, 178, W, 192, 0, '#17242B')
        for i in range(16):
            x = i*128; c.poly([(x+20, 28), (x+62, 28), (x+104, 96), (x+62, 164), (x+20, 164), (x+62, 96)], '#3FA873' if i % 4 else '#E8894A'); c.rr(x, 14, x+4, 178, 0, '#1C2B33')
    def hazard(c):
        c.rr(0, 0, W, 96, 0, '#F2A23C')
        for i in range(-2, 34): x = i*64; c.poly([(x, 96), (x+32, 96), (x+96, 0), (x+64, 0)], '#22343D')
        c.rr(0, 0, W, 5, 0, '#FFC777'); c.rr(0, 91, W, 96, 0, '#9A5E22')
    def pipe(b, hi, lo, mark):
        def f(c):
            h = c.h; c.rr(0, 0, W, h, 0, b); c.rr(0, h*.12, W, h*.30, 0, hi); c.rr(0, h*.17, W, h*.21, 0, mix(hi, 'white', .45)); c.rr(0, h*.60, W, h*.92, 0, lo)
            for i in range(8):
                x = i*256; c.rr(x, 0, x+5, h, 0, mul(lo, .7)); c.rr(x+5, 0, x+9, h, 0, hi)
                if mark and i % 2 == 0: c.rr(x+90, 0, x+150, h, 0, mark)
                if i % 3 == 0: [c.line([(x+170+k*13, h*.38), (x+180+k*13, h*.54)], lo, 3) for k in range(3)]
        return f
    def rack(c):
        c.rr(0, 0, W, 128, 0, '#24404C')
        for i in range(16):
            x = i*128; c.rr(x+4, 6, x+124, 60, 5, '#3D6472', '#182D37', 3); c.rr(x+4, 68, x+124, 122, 5, '#355866', '#182D37', 3); [c.rr(x+14, 16+k*11, x+76, 22+k*11, 2, '#14252D') for k in range(4)]; [c.rr(x+14+k*9, 78, x+19+k*9, 112, 2, '#14252D') for k in range(9)]
            for k in range(3): c.ell(x+92+k*11, 24, 3.6, f=rng.choice(['grn2', 'grn3', 'amber', 'coral'])); c.ell(x+104+k*7, 95, 2.6, f=rng.choice(['grn2', 'amber', '#3A5A66']))
    def edge(c): c.rr(0, 0, W, 64, 0, '#7FA6AD'); c.rr(0, 0, W, 12, 0, '#B5D2D2'); c.rr(0, 50, W, 64, 0, '#52808B'); [c.ell(i*64+32, 32, 5, f='#47737F') for i in range(32)]
    fns = dict(conc=conc, metal=metal, corr=corr, belt=belt, hazard=hazard, pipeR=pipe('#D06A35', '#F09A5C', '#98452A', '#F4ECD6'), pipeT=pipe('#4B7F8B', '#86B8BC', '#2D5663', '#D06A35'), pipeC=pipe('#E0D4B6', '#FFF8E4', '#AFA083', '#3FBF7F'), rack=rack, edge=edge)
    for n, h in bands: im.paste(strip(h, fns[n], '#000000'), (0, y)); R[n] = (0.0, 1-(y+h-3)/2048, 1.0, 1-(y+3)/2048); y += h
    assert y == 2048, y
    return im, R

# ───────────────────────── 3 地面 ─────────────────────────
def floor():
    T = 512; im = Image.new('RGB', (2048, 2048)); R = {}; rng = random.Random(5)
    def plate(c, x0, y0, x1, y1, col, r=10, bolts=True, dark=None):
        d = dark or mul(col, .72); c.rr(x0+3, y0+3, x1-3, y1-3, r, col, d, 3); c.line([(x0+r+4, y0+8), (x1-r-4, y0+8)], mix(col, 'white', .32), 4); c.line([(x0+r+4, y1-8), (x1-r-4, y1-8)], mul(col, .86), 4)
        if bolts: [(c.ell(a, b, 5, f=d), c.ell(a, b-1.2, 3.2, f=mix(col, 'white', .35))) for a in (x0+18, x1-18) for b in (y0+20, y1-20)]
    def z1(v):
        c = C(T, T, '#3E5E68'); b = '#7A9CA2'; m = lambda: mix(b, rng.choice(['#8DB0B3', '#6A8C94', '#86A29C']), rng.random()*.7)
        cuts = [[(0, 0, 256, 256), (256, 0, 512, 256), (0, 256, 512, 512)], [(0, 0, 512, 170), (0, 170, 256, 512), (256, 170, 512, 512)], [(0, 0, 340, 512), (340, 0, 512, 256), (340, 256, 512, 512)], [(0, 0, 256, 512), (256, 0, 512, 512)]][v]
        for q in cuts: plate(c, *q, m())
        x0, y0, x1, y1 = cuts[-1]
        for i in range(int((x1-x0-70)//34)):                  # 防滑纹
            for j in range(int((y1-y0-70)//34)):
                a, b_ = x0+44+i*34, y0+46+j*34; s = 1 if (i+j) % 2 else -1; c.line([(a-7, b_-7*s), (a+7, b_+7*s)], '#5F828A', 5)
        if v == 1: x0, y0, x1, y1 = cuts[0]; c.poly([(x0+60, 40), (x0+110, 85), (x0+60, 130), (x0+30, 130), (x0+80, 85), (x0+30, 40)], '#E8894A'); c.poly([(x0+130, 40), (x0+180, 85), (x0+130, 130), (x0+100, 130), (x0+150, 85), (x0+100, 40)], '#E8894A')
        if v == 2: [c.rr(366, 40+k*26, 486, 52+k*26, 6, '#35545F') for k in range(7)]
        return c.out()
    def z2(v):
        c = C(T, T, '#446A6C'); b = '#86A9A3'
        m = lambda: mix(b, rng.choice(['#96B8AF', '#769A98', '#8FA99A']), rng.random()*.8)
        for q in [[(0, 0, 512, 256), (0, 256, 512, 512)], [(0, 0, 256, 512), (256, 0, 512, 256), (256, 256, 512, 512)], [(0, 0, 512, 512)], [(0, 0, 256, 256), (256, 0, 512, 256), (0, 256, 256, 512), (256, 256, 512, 512)]][v]: plate(c, *q, m(), 6, False)
        for _ in range(3):                                    # 水洼
            x, y, r = rng.uniform(90, 420), rng.uniform(90, 420), rng.uniform(30, 58); c.ell(x, y, r*1.5, r*.72, '#5E8E88'); c.ell(x+r*.7, y+r*.35, r*.8, r*.42, '#5E8E88'); c.ell(x-r*.3, y-r*.12, r*.8, r*.30, '#8FC7B4')
        for _ in range(3): x, y = rng.uniform(40, 420), rng.uniform(60, 460); c.line([(x, y), (x+24, y-8), (x+40, y+10), (x+66, y+4)], '#5E8583', 3)
        if v == 2: c.rr(120, 176, 392, 336, 12, '#35555A', '#29454B', 4); [c.rr(140+k*30, 192, 156+k*30, 320, 6, '#1E363D') for k in range(8)]
        return c.out()
    def z3(v):
        c = C(T, T, '#6B7E7B'); b = ['#B9BBA6', '#A9B3A6', '#C4C0A6', '#B0B7A8'][v]
        for i in range(2):
            for j in range(2):
                x, y = i*256, j*256; col = mix(b, rng.choice(['#CFC9AD', '#9EADA4', '#BFBDA8']), rng.random()*.8); plate(c, x, y, x+256, y+256, col, 8, True)
                if rng.random() < .3: [c.ell(x+62+a*22, y+62+b_*22, 4.4, f=mul(col, .68)) for a in range(7) for b_ in range(7)]
                elif rng.random() < .22: c.rr(x+56, y+100, x+200, y+156, 8, mul(col, .8), mul(col, .6), 3); [c.rr(x+68+k*18, y+110, x+78+k*18, y+146, 4, mul(col, .55)) for k in range(7)]
        return c.out()
    def zp(v):
        c = C(T, T, '#3B5560'); b = '#8FB2B2' if v < 2 else '#58777F'
        if v < 2:
            for i in range(4):
                for j in range(4): col = mix(b, '#A9C8C3' if (i+j+v) % 2 else '#789C9F', .6); plate(c, i*128, j*128, i*128+128, j*128+128, col, 8, False)
        else:
            plate(c, 0, 0, 512, 512, b, 6, True, '#2F4751')
            for k in range(4): c.rr(36, 64+k*112, 476, 100+k*112, 18, '#3F5B65'); c.rr(36, 64+k*112, 476, 72+k*112, 6, '#30484F')
            if v == 3: c.poly([(256, 90), (420, 256), (256, 422), (92, 256)], '#D9793F', '#2F4751', 6); c.poly([(256, 150), (362, 256), (256, 362), (150, 256)], '#58777F')
        return c.out()
    for r, fn in enumerate((z1, z2, z3, zp)):
        for v in range(4): im.paste(fn(v).convert('RGB'), (v*T, r*T)); R[f'{("z1","z2","z3","zp")[r]}{v}'] = (v/4+1.5/2048, 1-(r+1)/4+1.5/2048, (v+1)/4-1.5/2048, 1-r/4-1.5/2048)
    return im, R

# ───────────────────────── 4 压缩方块、文件夹 ─────────────────────────
TABS = ['新建文件夹', '新建文件夹 (2)', '新建文件夹 (37)', '最终版', '最终版2', '最终版_打死不改', '毕业论文_v12', '以后整理', '别删', '学习资料', '暑假计划', '备份的备份', '照片 2019', '没发出去的', '临时', '一定会看的书',
        '旧手机里的', '副本 - 副本', '减肥食谱', '她的歌单', '待办（勿动）', '日记（空）', '截图 4096 张', '重要！！！']
def bale(icons):
    im = Image.new('RGB', (2048, 2048), rgb('teal1')); R = {}; rng = random.Random(21)
    hue = [('sky', ['mail', 'cloud', 'wifi', 'doc', 'link', 'smile'], 'navy'), ('fold1', ['folder', 'bell', 'star', 'book', 'clock', 'smile'], 'rust1'), ('pink', ['heart', 'bag', 'cry', 'ques', 'music', 'photo'], 'wine'), ('grn2', ['chat', 'call', 'lock', 'pad', 'shock', 'trash'], 'grn0'),
           ('cream2', ['cal', 'cam', 'gear', 'doc', 'brk', 'cursor'], 'cream0'), ('rust2', ['book', 'clock', 'brk', 'play', 'pin', 'folder'], 'rust0'), ('violet', ['bolt', 'photo', 'wifi', 'music', 'cry', 'link'], 'navy'), ('teal4', ['trash', 'cursor', 'gear', 'cam', 'batt', 'mail'], 'teal0')]
    win = [window(200, 140, t, b, 'slate4', 17, S=2) for t, b in (('错误', 'coral'), ('无标题', 'blue'), ('提示', 'grn1'), ('下载', 'violet'))]
    for w in win: [w.rr(16, w.b+14+k*20, 16+rng.randint(70, 165), w.b+23+k*20, 4, 'slate3') for k in range(4)]
    win = [w.out() for w in win]
    for i, (col, ics, dk) in enumerate(hue):
        c = C(512, 512, mul(dk, .7), 2); base = rgb(col); order = [(x, y) for y in range(5) for x in range(5)]; rng.shuffle(order)
        for k, (gx, gy) in enumerate(order):
            src = win[rng.randrange(4)] if k % 6 == 0 else icons[ics[k % len(ics)]] if k % 5 else icons[rng.choice(list(ICON))]
            a = np.asarray(src.convert('RGBA')).astype(float); lum = a[..., :3].mean(-1, keepdims=True)/255; a[..., :3] = a[..., :3]*.62+np.array(base)*(0.35+.75*lum)*.38; src = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
            s = rng.uniform(.80, 1.18)*(150 if src.width != 200 else 190); c.paste(src, 52+gx*102+rng.uniform(-20, 20), 48+gy*104+rng.uniform(-16, 16), s, s*src.height/src.width*rng.uniform(.62, .92), rng.uniform(-24, 24))
        for k in range(4):                                    # 压出来的褶
            y = 70+k*118+rng.uniform(-24, 24); a = rng.uniform(6, 14); ph = rng.uniform(0, 6); p = [(x, y+a*math.sin(x/70+ph)+a*.5*math.sin(x/23+ph)) for x in range(-8, 521, 8)]; c.line(p, mul(dk, .55), 7, False); c.line([(x, q+6) for x, q in p], mix(base, 'white', .45), 3, False)
        def vig(o):
            for q in range(14): o.rr(q*2, q*2, 512-q*2, 512-q*2, 26, None, mul(dk, .45)+(int(150*(1-q/14)),), 2.6)
        c.over(vig); im.paste(c.out().convert('RGB'), ((i % 4)*512, (i//4)*512)); R[f'b{i}'] = ((i % 4)/4+.004, 1-(i//4+1)/4+.004, (i % 4+1)/4-.004, 1-(i//4)/4-.004)
    c = C(2048, 128, '#F1E8D2', 2)                             # 纸边：一张张摞起来，偶尔夹一张彩纸
    for k in range(17):
        y = 4+k*7.4; wav = lambda x: y+1.3*math.sin(x/2048*2*math.pi*(2+k % 3)+k); c.line([(x, wav(x)) for x in range(0, 2049, 32)], ['#DCCDAA', '#FFFDF5', '#CFC0A0'][k % 3], 2.4, False)
        if k % 5 == 2: a = rng.randrange(0, 1500); c.line([(x, wav(x)) for x in range(a, a+rng.randrange(260, 520), 16)], ['#8CC4E8', '#F2A0B4', '#8FD6B0', '#F2C66B'][k//5 % 4], 5, False)
    for k in range(9): x = rng.uniform(40, 1990); y = rng.uniform(20, 96); c.poly([(x, y), (x+rng.uniform(26, 60), y-3), (x+rng.uniform(20, 40), y+9)], '#FFFDF5')
    im.paste(c.out().convert('RGB'), (0, 1024)); R['paper'] = (0, 1-(1152-4)/2048, 1, 1-(1024+4)/2048)
    cols = ['fold1', 'cream3', 'skyL', 'mintL', 'coralL', 'fold2']
    for i, t in enumerate(TABS):
        c = C(256, 72, INK, 3); k = cols[i % len(cols)]; c.grad(0, 0, 256, 72, mix(k, 'white', .25), k); c.rr(14, 12, 242, 60, 7, 'cream4', mul(k, .55), 2.5); z = min(30, 212/max(1, sum(1 if ord(q) > 255 else .56 for q in t))); c.text(128, 36, t, z, INK)
        x, y = (i % 8)*256, 1152+(i//8)*72; im.paste(c.out().convert('RGB'), (x, y)); R[f'tab{i}'] = ((x+1.5)/2048, 1-(y+70.5)/2048, (x+254.5)/2048, 1-(y+1.5)/2048)
    for i, (k, t) in enumerate((('fold1', '以后整理'), ('sky', '没发出去的'), ('grn2', '别删'), ('coral', '重要！！！'))):   # 大文件夹正面
        c = C(512, 400, mul(k, .55), 2); c.rr(0, 0, 230, 90, 18, mul(k, .84), INK, 6); c.grad(4, 44, 508, 396, mix(k, 'white', .24), mul(k, .92), 20); c.rr(4, 44, 508, 396, 20, None, INK, 7); c.rr(28, 62, 484, 72, 5, mix(k, 'white', .55)); c.rr(150, 270, 470, 344, 8, 'cream4', mul(k, .5), 4); c.text(310, 306, t, 44, INK); c.paste(icons['folder'], 84, 306, 92, 92)
        x, y = i*512, 1408; im.paste(c.out().convert('RGB'), (x, y)); R[f'fold{i}'] = ((x+2)/2048, 1-(y+398)/2048, (x+510)/2048, 1-(y+2)/2048)
    for i in range(6):                                        # 纸页
        c = C(176, 232, 'cream3', 3); c.rr(1, 1, 175, 231, 3, 'cream4', 'cream0', 2.5); c.rr(18, 18, rng.randint(80, 140), 30, 4, ['blue', 'coral', 'grn2', 'violet', 'rust2', 'slate1'][i])
        for k in range(9): c.rr(18, 46+k*18, rng.randint(90, 158), 53+k*18, 3, 'slate3')
        if i % 2 == 0: c.over(lambda o: (o.rr(60, 130, 160, 172, 6, None, 'red', 4), o.text(110, 150, '已删除', 26, 'red')))
        x, y = i*180, 1812; im.paste(c.out().convert('RGB'), (x, y)); R[f'page{i}'] = ((x+1)/2048, 1-(y+231)/2048, (x+175)/2048, 1-(y+1)/2048)
    c = C(960, 232, 'teal2', 2); c.grad(0, 0, 960, 232, '#35606C', '#1F3C48')                       # 压缩块暗侧面
    for k in range(60): x, y = rng.uniform(0, 930), rng.uniform(0, 210); w = rng.uniform(26, 90); c.rr(x, y, x+w, y+w*.55, 7, mix(rng.choice(['teal3', 'teal2', 'slate1', 'rust1', 'grn1']), 'teal1', .45), '#14262E', 2.5)
    im.paste(c.out().convert('RGB'), (1084, 1812)); R['side'] = (1088/2048, 1-(1812+228)/2048, 2040/2048, 1-(1812+4)/2048)
    return im, R

# ───────────────────────── 5 旧物 ─────────────────────────
def junk(icons):
    I = {'ic_'+k: v.convert('RGBA').resize((120, 120), Image.LANCZOS) for k, v in icons.items()}; rng = random.Random(8)
    for k in list(I): b = Image.new('RGBA', (120, 120), INK+(255,)); b.alpha_composite(I[k]); I[k] = b
    def floppy(col, lab, t):
        c = C(256, 256, INK); c.grad(3, 3, 253, 253, mix(col, 'white', .16), mul(col, .88), 8); c.rr(3, 3, 253, 253, 8, None, INK, 4); c.rr(66, 4, 196, 92, 3, 'steelL', INK, 4); c.rr(146, 14, 178, 82, 3, mul(col, .7), INK, 3)
        c.rr(34, 122, 222, 250, 6, 'cream4', INK, 4); c.rr(34, 122, 222, 146, 4, lab); c.text(128, 176, t, 29, INK); [c.line([(50, y), (206, y)], 'slate3', 2.5) for y in (204, 220, 236)]; c.rr(12, 226, 26, 242, 2, INK); return c.out()
    for i, (a, b, t) in enumerate((('slate0', 'coral', '第1张/共30张'), ('blue', 'yellow', '毕业照'), ('rust2', 'mint', '不要格式化'), ('grn1', 'pink', '重要'), ('violet', 'lime', '游戏存档'), ('cream1', 'sky', '空的'))): I[f'flop{i}'] = floppy(a, b, t)
    def tape(col, st, t):
        c = C(368, 240, INK); c.grad(3, 3, 365, 237, mix(col, 'white', .2), mul(col, .86), 12); c.rr(3, 3, 365, 237, 12, None, INK, 4); c.rr(26, 22, 342, 164, 9, 'cream4', INK, 4); c.rr(26, 92, 342, 108, 0, st); c.rr(26, 112, 342, 124, 0, mix(st, 'white', .4)); c.text(184, 54, t, 32, INK)
        c.rr(92, 76, 276, 144, 30, mul(col, .5), INK, 4)
        for x in (128, 240):
            c.ell(x, 110, 24, f='cream3', o=INK, w=4); c.ell(x, 110, 10, f=INK)
            for q in range(6): c.line([(x+12*math.cos(q*1.047), 110+12*math.sin(q*1.047)), (x+18*math.cos(q*1.047), 110+18*math.sin(q*1.047))], INK, 4)
        c.poly([(84, 236), (102, 184), (266, 184), (284, 236)], mul(col, .72), INK, 4); [c.ell(x, 214, 7, f=INK) for x in (130, 184, 238)]; return c.out()
    for i, (a, b, t) in enumerate((('coral', 'yellow', '夏天 A 面'), ('sky', 'coral', '她的歌单'), ('slate0', 'grn2', '空白带'), ('cream1', 'rust2', '英语听力'), ('mint', 'violet', '别抹掉'))): I[f'tape{i}'] = tape(a, b, t)
    def mf_reel(col):
        c = C(320, 448, INK); c.grad(3, 3, 317, 445, mix(col, 'white', .16), mul(col, .9), 8); c.rr(3, 3, 317, 445, 8, None, INK, 4); c.rr(18, 18, 302, 256, 12, '#20343D', INK, 4)
        for x in (90, 230): c.ell(x, 112, 58, f='#2F4C57', o='#0F1C22', w=4); c.ell(x, 112, 40, f='#6F8E96'); c.ell(x, 112, 14, f=INK)
        c.line([(90, 172), (120, 226), (200, 226), (230, 172)], '#8C6A4A', 5); c.rr(140, 206, 180, 246, 5, 'steelL', INK, 3)
        c.rr(18, 270, 302, 330, 6, mul(col, .72), INK, 3); [c.rr(30+k*27, 282, 50+k*27, 300, 3, rng.choice(['grn3', 'grn2', 'amber', 'coral', '#33505B', '#33505B']), INK, 2) for k in range(10)]; [c.rr(30+k*27, 306, 50+k*27, 322, 3, rng.choice(['cream4', 'slate3']), INK, 2) for k in range(10)]
        [c.rr(30, 348+k*15, 290, 356+k*15, 4, mul(col, .62)) for k in range(6)]; return c.out()
    def mf_panel(col):
        c = C(320, 448, INK); c.grad(3, 3, 317, 445, mix(col, 'white', .16), mul(col, .9), 8); c.rr(3, 3, 317, 445, 8, None, INK, 4); c.rr(18, 20, 302, 92, 6, '#20343D', INK, 4); c.text(160, 56, 'MODEL-1970', 30, 'grn3', mono=True)
        for j in range(5):
            for k in range(8): c.rr(24+k*35, 108+j*30, 50+k*35, 130+j*30, 4, rng.choice(['grn2', 'grn3', 'amber', 'coral', 'cream4', '#3B5864', '#3B5864', '#3B5864']), INK, 2.5)
        for k in range(4): c.ell(56+k*70, 298, 24, f='cream3', o=INK, w=4); a = rng.uniform(-2.5, -.6); c.line([(56+k*70, 298), (56+k*70+17*math.cos(a), 298+17*math.sin(a))], 'rust2', 5)
        c.rr(24, 344, 296, 424, 6, mul(col, .7), INK, 3); [c.rr(40+k*31, 356, 60+k*31, 412, 4, 'steelL', INK, 3) for k in range(8)]; [c.rr(40+k*31, 356+rng.choice([0, 28]), 60+k*31, 384+rng.choice([0, 0]), 4, 'slate1') for k in range(0)]; return c.out()
    def mf_disk(col):
        c = C(320, 448, INK); c.grad(3, 3, 317, 445, mix(col, 'white', .16), mul(col, .9), 8); c.rr(3, 3, 317, 445, 8, None, INK, 4)
        for j in range(4): y = 18+j*104; c.rr(18, y, 302, y+92, 8, mul(col, .78), INK, 4); c.rr(32, y+14, 210, y+36, 4, '#20343D', INK, 3); c.rr(228, y+16, 286, y+34, 4, rng.choice(['grn2', 'amber', 'grn3']), INK, 3); c.rr(40, y+54, 280, y+74, 9, 'cream3', INK, 3)
        return c.out()
    for n, col in (('t', '#4F8792'), ('c', '#E0D4B6'), ('o', '#E08A4C')): I['mfr_'+n] = mf_reel(col); I['mfp_'+n] = mf_panel(col); I['mfd_'+n] = mf_disk(col)
    def tower(col):
        c = C(176, 368, INK); c.grad(3, 3, 173, 365, mix(col, 'white', .2), mul(col, .88), 6); c.rr(3, 3, 173, 365, 6, None, INK, 4)
        for k in range(2): c.rr(16, 18+k*46, 160, 56+k*46, 4, mul(col, .84), INK, 3); c.rr(122, 38+k*46, 150, 48+k*46, 3, 'cream4', INK, 2)
        c.rr(36, 118, 140, 146, 4, mul(col, .84), INK, 3); c.rr(46, 128, 130, 134, 2, INK); c.ell(88, 190, 17, f='cream4', o=INK, w=4); c.ell(88, 190, 8, f=rng.choice(['grn2', 'amber'])); c.rr(56, 220, 68, 228, 2, 'grn3'); c.rr(108, 220, 120, 228, 2, 'coral'); [c.rr(24, 250+k*17, 152, 259+k*17, 4, mul(col, .6)) for k in range(6)]; return c.out()
    for i, col in enumerate(('#E0D4B6', '#C6BFA8', '#7C98A2')): I[f'pc{i}'] = tower(col)
    def keyb(col, k2):
        c = C(480, 168, INK); c.grad(3, 3, 477, 165, mix(col, 'white', .2), mul(col, .86), 8); c.rr(3, 3, 477, 165, 8, None, INK, 4)
        for j in range(5):
            x = 16+j*5
            while x < 440: w = 25 if rng.random() < .86 else 44; w = min(w, 464-x); c.rr(x, 14+j*29, x+w, 38+j*29, 4, k2 if rng.random() < .9 else rng.choice(['coral', 'grn2', 'sky']), INK, 2.4); x += w+3
        c.rr(110, 130, 340, 154, 4, k2, INK, 2.4); return c.out()
    I['kb0'] = keyb('#CFC5A8', 'cream4'); I['kb1'] = keyb('#3C4C58', '#6B7F8C')
    def pad_(col):
        c = C(168, 248, INK); c.grad(3, 3, 165, 245, mix(col, 'white', .18), mul(col, .88), 14); c.rr(3, 3, 165, 245, 14, None, INK, 4); c.ell(84, 44, 30, 24, mix(col, 'white', .5), INK, 3.5); c.ell(84, 44, 12, 10, 'cream4', INK, 2.5); c.rr(14, 22, 44, 38, 6, 'grn2', INK, 3); c.rr(124, 22, 154, 38, 6, 'coral', INK, 3)
        for j in range(4):
            for k in range(3): c.rr(15+k*48, 84+j*38, 57+k*48, 114+j*38, 9, 'cream4', INK, 3); c.text(36+k*48, 98.5+j*38, '123456789*0#'[j*3+k], 20, INK)
        return c.out()
    for i, col in enumerate(('pink', 'sky', 'slate2', 'coral', 'mint', 'violet')): I[f'key{i}'] = pad_(col)
    for i, (t, b, ls) in enumerate((('无标题 - 画图', 'blue', 0), ('下载管理', 'grn1', 1), ('错误', 'coral', 2), ('聊天记录', 'violet', 3))):   # 不发光的旧窗口
        c = window(400, 288, t, b, 'slate4', 20)
        if i == 0: c.rr(14, 46, 386, 274, 2, 'white', 'slate2', 2); c.line([(60, 200), (110, 110), (160, 180), (230, 90), (320, 210)], 'coral', 9); c.ell(300, 100, 26, f='yellow'); c.text(200, 246, '妈妈生日快乐', 24, 'blue')
        if i == 1: [(c.text(24, 74+k*50, s, 18, INK, 'lm'), c.rr(24, 88+k*50, 376, 104+k*50, 7, 'white', INK, 2), c.rr(26, 90+k*50, 26+346*q, 102+k*50, 6, 'grn2')) for k, (s, q) in enumerate((('童年.rar', .99), ('夏天.mp4', .62), ('答案.txt', .08), ('明天.zip', .0)))]
        if i == 2: c.paste(icons['brk'], 80, 160, 96, 96); c.text(150, 130, '找不到「昨天」。', 25, INK, 'lm'); c.text(150, 172, '它可能已经被移动、', 19, INK, 'lm'); c.text(150, 200, '改名，或者长大了。', 19, INK, 'lm'); button(c, 280, 234, 100, 36, '好吧')
        if i == 3: [(c.rr(18 if q else 382-w, 52+k*44, 18+w if q else 382, 86+k*44, 12, 'white' if q else 'grn3', INK, 2.4), c.text((18+w/2) if q else 382-w/2, 69+k*44, s, 18, INK)) for k, (s, w, q) in enumerate((('在吗', 74, 1), ('在的', 74, 0), ('没事，发错了', 152, 1), ('哦', 54, 0), ('（对方已注销）', 170, 1)))]
        I[f'win{i}'] = c.out()
    b = C(256, 256, INK); b.grad(3, 3, 253, 253, '#F4ECD6', '#D9CCAC', 8); b.rr(3, 3, 253, 253, 8, None, INK, 4); [b.rr(26, 60+k*26, 230, 72+k*26, 5, '#A89878') for k in range(6)]; b.rr(160, 22, 230, 44, 4, '#A89878'); I['crtback'] = b.out()
    r = C(256, 256, INK); r.ell(128, 128, 126, f='#C9D6DB', o=INK, w=5); r.ell(128, 128, 100, f='#7B5B42', o=INK, w=4); r.ell(128, 128, 62, f='#93704F')                                                    # 磁带盘
    for q in range(3): a = q*2.094; r.poly([(128+math.cos(a+s)*rr, 128+math.sin(a+s)*rr) for s, rr in ((-.38, 52), (-.42, 112), (.42, 112), (.38, 52))], '#22343D', INK, 3)
    r.ell(128, 128, 34, f='#E8EFF1', o=INK, w=5); r.ell(128, 128, 12, f=INK); I['reel'] = r.out()
    for k in list(I):                                         # 收一收尺寸，刚好装满一张
        if k[:3] in ('mfr', 'mfp', 'mfd'): I[k] = I[k].resize((272, 380), Image.LANCZOS)
        if k[:4] == 'tape': I[k] = I[k].resize((336, 220), Image.LANCZOS)
    return pack(I, 2048, 2048, 4, 'teal1')

# ───────────────────────── 6 屏幕与招牌（自发光） ─────────────────────────
DRAFTS = ['到家了吗', '生日快乐', '对不起', '在吗', '晚安', '算了', '我也是', '下次一定', '你睡了吗', '没事了', '好想你', '明天见', '新年好', '别等我了', '谢谢你', '……']
def screen(icons):
    I = {}; rng = random.Random(77)
    def crt(bg, fn, w=256, h=192, a=46): c = C(w, h, bg); fn(c); c.scan(0, 0, w, h, 6, a); return c.out()
    I['crt_nosig'] = crt('#1B3FBF', lambda c: (c.text(128, 84, '无信号', 48, 'white'), c.text(128, 136, 'NO SIGNAL', 20, 'skyL', mono=True)))
    I['crt_off'] = crt('#0E1012', lambda c: (c.text(128, 74, '现在可以安全地', 29, 'orange'), c.text(128, 114, '关闭计算机了。', 29, 'orange')))
    I['crt_disk'] = crt('#10231C', lambda c: (c.text(20, 58, '请插入第 2 张软盘，', 21, 'grn3', 'lm'), c.text(20, 92, '然后按任意键继续', 21, 'grn3', 'lm'), c.rr(20, 122, 34, 142, 0, 'grn3')))
    I['crt_three'] = crt('#0F2A2E', lambda c: (c.text(128, 90, '03:00', 74, 'grn3', mono=True), c.text(128, 152, '系统维护中', 21, 'grn2')))
    I['crt_smile'] = crt('#2C8F63', lambda c: (c.ell(84, 78, 11, 17, 'grn4'), c.ell(172, 78, 11, 17, 'grn4'), c.arc(128, 98, 48, 25, 155, 'grn4', 10)))
    I['crt_load'] = crt('#1D2C52', lambda c: (c.text(128, 64, '正在加载…', 30, 'white'), c.rr(30, 98, 226, 124, 6, None, 'white', 3), c.rr(35, 103, 215, 119, 3, 'sky'), c.text(128, 152, '99%', 28, 'skyL')))
    I['crt_term'] = crt('#0D1F19', lambda c: [c.text(16, 34+k*31, s, 20, q, 'lm') for k, (s, q) in enumerate((('> 查找 昨天', 'grn3'), ('没有这个文件', 'grn2'), ('> 查找 昨天', 'grn3'), ('没有这个文件', 'grn2'), ('> _', 'grn4')))])
    I['crt_blue'] = crt('#2A63D6', lambda c: (c.text(24, 50, ':(', 58, 'white', 'lm'), c.text(24, 108, '你的回忆遇到问题，', 21, 'white', 'lm'), c.text(24, 138, '需要重新启动。', 21, 'white', 'lm')))
    I['crt_bars'] = crt('#000000', lambda c: [c.rr(i*256/7, 0, (i+1)*256/7+1, 150, 0, k) for i, k in enumerate(('#E8E8E0', '#EBD94A', '#58CFE0', '#58C468', '#D864C4', '#E0564C', '#3C5AD8'))]+[c.rr(i*256/7, 150, (i+1)*256/7+1, 192, 0, k) for i, k in enumerate(('#3C5AD8', '#15181A', '#D864C4', '#15181A', '#58CFE0', '#15181A', '#E8E8E0'))])
    def snow(c):
        for y in range(0, 192, 8):
            x = 0
            while x < 256: w = rng.randint(4, 30); k = rng.choice([44, 78, 118, 168, 208, 232]); c.rr(x, y, x+w, y+8, 0, (k, min(255, k+8), min(255, k+12))); x += w
    I['crt_snow'] = crt('#666666', snow); I['crt_snow2'] = crt('#666666', snow)
    I['crt_test'] = crt('#8E9CA0', lambda c: ([c.line([(x, 0), (x, 192)], '#D8E0E0', 2) for x in range(16, 256, 32)], [c.line([(0, y), (256, y)], '#D8E0E0', 2) for y in range(0, 192, 32)], c.ell(128, 96, 82, f='#26343C'), c.rr(54, 78, 202, 114, 0, 'cream4'), c.text(128, 96, '晚安', 30, INK), [c.pie(128, 96, 80, a, a+30, k) for a, k in ((200, 'coral'), (230, 'yellow'), (260, 'grn2'), (290, 'sky'), (320, 'violet'))], c.rr(54, 78, 202, 114, 0, 'cream4'), c.text(128, 95, '节目已结束', 24, INK)))
    I['crt_pong'] = crt('#101820', lambda c: ([c.rr(125, y, 131, y+12, 0, '#5C7480') for y in range(6, 192, 24)], c.rr(22, 60, 32, 108, 0, 'white'), c.rr(224, 96, 234, 144, 0, 'white'), c.rr(150, 84, 160, 94, 0, 'white'), c.text(84, 32, '3', 38, 'white', mono=True), c.text(172, 32, '0', 38, 'white', mono=True)))
    I['crt_fish'] = crt('#16406E', lambda c: [(c.ell(x, y, 22*s, 13*s, k), c.poly([(x-18*s, y), (x-36*s, y-13*s), (x-36*s, y+13*s)], k), c.ell(x+10*s, y-3*s, 3*s, f=INK)) for x, y, s, k in ((70, 54, 1, 'orange'), (180, 90, 1.3, 'pink'), (90, 140, .9, 'yellow'), (210, 160, .7, 'mint'))]+[c.ell(x, y, r, None, None, 'skyL', 2.5) for x, y, r in ((130, 40, 7), (144, 24, 4), (30, 100, 6))])
    I['crt_wave'] = crt('#12241F', lambda c: [c.rr(18+i*14, 160-h, 27+i*14, 160, 1, 'grn2' if h < 80 else 'amber' if h < 105 else 'coral') for i, h in enumerate([30, 52, 88, 110, 96, 60, 40, 74, 118, 90, 58, 34, 66, 100, 72, 44])])
    I['crt_mail'] = crt('#24506A', lambda c: (c.paste(icons['mail'], 128, 70, 92, 92), c.text(128, 142, '收件箱（0）', 26, 'white')))
    for i, t in enumerate(DRAFTS):                             # 翻盖机屏幕：没发出去的草稿
        k = ['#CDEFD6', '#CFE6FA', '#FBE3D0', '#E6DDFB'][i % 4]; c = C(136, 176, k); c.rr(0, 0, 136, 26, 0, mul(k, .62)); c.text(68, 12.5, f'草稿 {i*2+3}/37', 15, 'white'); c.rr(8, 38, 128, 128, 10, 'white', mul(k, .55), 2.5); c.text(68, 82, t, 27 if len(t) < 4 else 25 if len(t) == 4 else 24, INK); c.text(68, 152, '未发送', 19, 'red'); c.scan(0, 0, 136, 176, 5, 18); I[f'ph{i}'] = c.out()
    def bar(w, h, fn, bg): c = C(w, h, bg); fn(c); return c.out()
    def title(c):
        w = c.w; c.grad(0, 0, w, 144, '#6FB4F4', '#2F62DA'); c.rr(0, 0, w, 10, 0, '#A9D8FC'); c.rr(0, 134, w, 144, 0, '#1E3F96'); c.paste(icons['trash'], 76, 72, 100, 100); c.text(150, 70, '回收站', 78, 'white', 'lm')
        for i, k in enumerate(('coral', 'slate4', 'slate4')):
            x = w-104-i*104; c.rr(x, 28, x+88, 116, 14, k, '#1E3F96', 6); m = x+44; r = 20
            if i == 0: c.line([(m-r, 72-r), (m+r, 72+r)], 'white', 10); c.line([(m+r, 72-r), (m-r, 72+r)], 'white', 10)
            elif i == 1: c.rr(m-r, 72-r, m+r, 72+r, 2, None, '#1E3F96', 9)
            else: c.line([(m-r, 90), (m+r, 90)], '#1E3F96', 10)
    I['title'] = bar(1280, 144, title, 'blue')
    I['status'] = bar(1280, 88, lambda c: (c.grad(0, 0, 1280, 88, '#E9F1F4', '#C2D2DA'), c.rr(0, 0, 1280, 6, 0, 'white'), c.text(28, 43, '30 天后永久删除', 42, 'red', 'lm'), c.text(1252, 43, '共 9,847,201 个项目', 36, INK, 'rm'), c.rr(384, 18, 390, 70, 0, '#9DB2BD')), 'slate4')
    def zone(n, name, d, k):
        def f(c): c.grad(0, 0, 640, 200, mix(k, 'white', .12), mul(k, .82)); c.rr(8, 8, 632, 192, 14, None, 'white', 5); c.rr(26, 28, 148, 172, 12, 'white'); c.text(87, 74, n, 62, mul(k, .7)); c.text(87, 140, 'ZONE', 24, mul(k, .7), mono=True); c.text(172, 76, name, 78, 'white', 'lm'); c.text(174, 152, d, 36, 'yellowL', 'lm')
        return f
    I['zone1'] = bar(640, 200, zone('一', '删除滑道', '剩余 30 天', 'rust2'), 'rust2'); I['zone2'] = bar(640, 200, zone('二', '断链管线', '剩余 20 天', 'blue'), 'blue'); I['zone3'] = bar(640, 200, zone('三', '旧机坟场', '剩余 10 天', 'grn1'), 'grn1'); I['zone4'] = bar(640, 200, zone('〇', '压缩仓', '剩余 0 天  不可恢复', 'red'), 'red')
    D = dict(dlg_del=('删除文件', ['确定要永久删除', '这 1 个项目吗？'], ['是', '否'], 'blue', 'trash'), dlg_404=('页面错误', ['您访问的页面不存在。', '（它存在过。）'], ['返回上一页'], 'coral', 'brk'), dlg_disk=('磁盘空间不足', ['请删除一些回忆，', '或者购买更大的心。'], ['清理', '再想想'], 'rust2', 'disk0'),
             dlg_hang=('无响应', ['「青春.exe」没有响应。', '要继续等待吗？'], ['等待', '结束'], 'violet', 'clock'), dlg_link=('链接已断开', ['对方删除了这个链接，', '也删除了你。'], ['知道了'], 'navy', 'link'), dlg_undo=('还原', ['找到可以还原的项目：', '桥 ×1，梯子 ×1'], ['还原'], 'grn1', 'doc'))
    for k, (t, l, b, bar_, ic) in D.items(): I[k] = dialog(420, 250, t, l, b, bar_, ic if ic in icons else 'gear', 25, 'white')
    def prog(c, t, q, k): c.rr(0, 0, 512, 104, 0, '#142630'); c.rr(4, 4, 508, 100, 8, None, k, 4); c.text(22, 32, t, 27, 'white', 'lm'); c.rr(20, 58, 492, 86, 6, '#0B171D', 'white', 3); n = int(20*q); [c.rr(26+i*23, 63, 45+i*23, 81, 3, k) for i in range(n)]
    I['prog0'] = bar(512, 104, lambda c: prog(c, '正在删除…  剩余 3 秒', .95, 'grn2'), 'teal0'); I['prog1'] = bar(512, 104, lambda c: prog(c, '正在清空回收站  剩余 30 天', .4, 'rust3'), 'teal0'); I['prog2'] = bar(512, 104, lambda c: prog(c, '正在忘记…  剩余时间未知', .15, 'pink'), 'teal0')
    def sign(t, k, sub=None, w=448, h=128, fs=44, fg='white'):
        def f(c): c.grad(0, 0, w, h, mix(k, 'white', .1), mul(k, .85)); c.rr(6, 6, w-6, h-6, 10, None, fg, 4); c.text(w/2, h/2-(14 if sub else 1), t, fs, fg); sub and c.text(w/2, h-30, sub, 21, fg)
        return bar(w, h, f, k)
    I['s_other'] = sign('此门只能从另一侧打开', 'red', None, 448, 112, 38); I['s_feed'] = sign('请勿投喂垃圾桶', 'grn1', '它会当真', 448, 128, 46); I['s_press'] = sign('禁止站在压板下方', 'rust1', '压缩之前请先告别', 448, 128, 44); I['s_redir'] = sign('重定向次数过多，请走楼梯', 'blue', None, 512, 104, 38)
    I['s_care'] = sign('小心轻放', 'rust2', '（已经晚了）', 384, 128, 50); I['s_back'] = sign('← 返回上一页', 'navy', None, 384, 96, 42); I['s_next'] = sign('下一页 →', 'grn1', None, 384, 96, 44); I['s_divert'] = sign('分拣道岔', 'rust2', 'DIVERT', 320, 128, 50); I['s_power'] = sign('主机总闸', 'red', 'MAIN POWER', 320, 128, 50); I['s_short'] = sign('快捷方式', 'blue', '仅限出去的人', 320, 128, 50); I['s_open'] = sign('开闸', 'grn1', 'OPEN', 320, 128, 54)
    for i, (t, k) in enumerate((('可回收', 'grn2'), ('不可回收', 'slate1'), ('舍不得', 'pink'))): I[f'sort{i}'] = bar(384, 160, (lambda t, k, ic: lambda c: (c.grad(0, 0, 384, 160, mix(k, 'white', .15), mul(k, .86)), c.rr(6, 6, 378, 154, 14, None, 'white', 5), c.paste(icons[ic], 76, 80, 104, 104), c.text(248, 78, t, 54 if len(t) < 4 else 47, 'white')))(t, k, ('smile', 'trash', 'cry')[i]), k)
    for i, t in enumerate(('http://bbs.invalid/青春/第1页', 'http://photo.invalid/毕业旅行', 'http://blog.invalid/最后一篇')): I[f'url{i}'] = bar(640, 72, (lambda t: lambda c: (c.rr(0, 0, 640, 72, 0, 'white'), c.rr(0, 0, 640, 72, 0, None, 'blueL', 4), c.text(20, 34, t, 34, 'blue', 'lm'), c.rr(20, 56, 20+34*sum(1 if ord(q) > 255 else .56 for q in t), 60, 0, 'blue')))(t), 'white')
    def termui(l, k): return crt('#0E2A20', lambda c: (c.rr(8, 8, 248, 184, 8, None, k, 4), c.text(128, 40, '还原终端', 32, k), c.rr(24, 62, 232, 65, 0, k), c.text(128, 92, l, 22, 'grn4'), c.rr(62, 120, 194, 164, 8, k), c.text(128, 141, '还 原', 28, '#0E2A20')), a=26)
    I['term0'] = termui('找到：桥 ×1', 'grn2'); I['term1'] = termui('找到：桥 ×1 梯子 ×1', 'grn2'); I['term2'] = termui('找到：出口 ×1', 'amber')
    for i in range(1, 31): I[f'd{i:02d}'] = bar(80, 80, (lambda i: lambda c: (c.rr(0, 0, 80, 80, 0, '#1B0F12'), c.rr(3, 3, 77, 77, 8, mix('red', 'amber', i/30), 'cream4', 2.5), c.text(40, 39, str(i), 44, 'white')))(i), 'black')
    for k, t, col in (('arrow', '', 'grn2'), ('arrowO', '', 'orange')): I[k] = bar(128, 128, (lambda col: lambda c: (c.rr(0, 0, 128, 128, 0, '#10242B'), c.poly([(18, 48), (66, 48), (66, 22), (112, 64), (66, 106), (66, 80), (18, 80)], col)))(col), 'teal0')
    I['led'] = bar(128, 32, lambda c: (c.rr(0, 0, 128, 32, 0, '#13252C'), [c.ell(12+k*15, 16, 5, f=rng.choice(['glowG', 'glowG', 'amber', '#2E4A54'])) for k in range(8)]), 'teal0'); I['white'] = bar(32, 32, lambda c: None, 'white'); I['label'] = bar(384, 112, lambda c: (c.rr(0, 0, 384, 112, 0, '#2F6FE4'), c.rr(5, 5, 379, 107, 0, None, '#A9CCFF', 3), c.text(192, 54, '回收站', 76, 'white')), 'blue')
    base = {k: .8 if k in ('title', 'status') or k[:4] == 'zone' or (k[0] == 'd' and k[1:].isdigit()) else .85 if k[:4] == 'sort' else .94 if k[:2] in ('cr', 'ph', 'te') else 1 for k in I}
    for t in (1, .97, .94, .91, .88):                         # 收到刚好装满一张 2048
        try: return pack({k: v.resize((round(v.width*base[k]*t), round(v.height*base[k]*t)), Image.LANCZOS) for k, v in I.items()}, 2048, 2048, 3, 'teal0')
        except AssertionError: pass
    raise SystemExit('屏幕图集放不下')

# ───────────────────────── 7 镂空贴花 ─────────────────────────
def decal():
    I = {}
    def big(t, sub, k): c = C(512, 320, None); c.text(256, 130, t, 230, k); c.rr(60, 262, 452, 268, 0, k); c.text(256, 293, sub, 38, k); return c.out()
    for t, s in (('30', '天后永久删除'), ('20', '天后永久删除'), ('10', '天后永久删除'), ('0', '天  请抬头')): I['day'+t] = big(t, s, 'cream3')
    c = C(256, 256, None); c.poly([(40, 150), (128, 40), (216, 150), (164, 150), (164, 226), (92, 226), (92, 150)], 'orange'); I['arrow'] = c.out()
    c = C(256, 256, None); c.poly([(56, 16), (56, 200), (100, 160), (132, 232), (168, 216), (136, 146), (194, 140)], 'white', INK, 14); I['cursor'] = c.out()
    c = C(384, 256, None); [c.rr(x, 6, x+28, 20, 0, 'white') for x in range(6, 372, 46)]; [c.rr(x, 236, x+28, 250, 0, 'white') for x in range(6, 372, 46)]; [c.rr(6, y, 20, y+28, 0, 'white') for y in range(6, 244, 42)]; [c.rr(364, y, 378, y+28, 0, 'white') for y in range(6, 244, 42)]; I['dash'] = c.out()
    c = C(512, 96, None); [c.poly([(x, 90), (x+34, 90), (x+80, 6), (x+46, 6)], 'orange') for x in range(-40, 512, 70)]; I['stripe'] = c.out()
    c = C(256, 256, None); [c.ell(128+a, 128+b, r, r*.8, '#3F6A6E') for a, b, r in ((0, 0, 70), (56, 24, 46), (-58, 20, 40), (20, -46, 42), (-90, 58, 13), (100, -34, 11), (72, 82, 14))]; I['stain'] = c.out()
    c = C(256, 256, None); [(c.line([(x, 0), (x+256, 256)], 'steel', 9, False), c.line([(x+256, 0), (x, 256)], 'steel', 9, False)) for x in range(-256, 257, 64)]; I['mesh'] = c.out()
    c = C(256, 256, None); [c.rr(0, y, 256, y+15, 0, 'steel') for y in range(4, 256, 32)]; [c.rr(x, 0, x+15, 256, 0, 'slate2') for x in range(4, 256, 32)]; I['grate'] = c.out()
    c = C(512, 128, None); [c.rr(rx, 4+k*12, rx+w, 9+k*12, 0, 'grn3') for k, (rx, w) in enumerate(((0, 512), (30, 440), (0, 380), (80, 432), (0, 512), (150, 300), (0, 470), (40, 380), (0, 512), (210, 302)))]; I['scan'] = c.out()
    c = C(320, 128, None); c.text(160, 60, '已删除', 86, 'red'); c.rr(6, 6, 314, 122, 14, None, 'red', 8); I['stamp'] = c.out()
    c = C(256, 256, None); [c.arc(128, 128, 100, 90+a*120+14, 90+a*120+92, 'grn1', 34) for a in range(3)]
    for a in range(3): t = math.radians(90+a*120+98); x, y = 128+100*math.cos(t), 128+100*math.sin(t); d = t+math.pi/2; c.poly([(x+36*math.cos(d), y+36*math.sin(d)), (x+34*math.cos(t), y+34*math.sin(t)), (x-34*math.cos(t), y-34*math.sin(t))], 'grn1')
    I['cycle'] = c.out()
    c = C(256, 128, None); c.text(128, 60, '返回', 92, 'cream3'); I['back'] = c.out()
    c = C(256, 192, None); [c.line([(20+k*34, 176), (50+k*34, 20)], '#F4ECD6', 9) for k in range(5)]; I['tally'] = c.out()
    im, R, q = pack(I, 2048, 1024, 4); a = np.asarray(im).copy(); m = a[..., 3] < 8                       # 透明处填相近底色，防止镂空边发黑
    a[m, :3] = (200, 190, 170); return Image.fromarray(a), R, q

def sludge():
    """数据泥：8 米一格可平铺。沿 u 拉长的流线分四层色，边缘是 0.125 米的像素台阶，里面漂着没删干净的 0 和 1。沿 u 滚动就能流。"""
    n = 64; c = C(512, 512, '#7CCDB4', 2); rng = random.Random(77); T = 2*math.pi/n
    f = lambda i, j: math.sin(T*5*j+1.25*math.sin(T*i+.6)+.5*math.sin(T*(2*i+j)))*.8+.42*math.sin(T*(2*j-i)+1.0*math.sin(T*2*i))+.22*math.sin(T*(9*j+i))
    for j in range(n):
        k = lambda i_: (lambda v: 0 if v < -.98 else 1 if v < -.52 else 3 if v > .86 else 2)(f(i_ % n, j)); i = 0
        while i < n:
            a = i; t = k(i)
            while i < n and k(i) == t: i += 1
            if t != 2: c.rr(a*8, j*8, i*8, j*8+8, 0, ['#3E8F80', '#5FB09B', None, '#A3E2CC'][t])
    for _ in range(15):                                      # 高光：细长的亮条，两头断成像素
        x, y, w = rng.randrange(n), rng.randrange(n), rng.randint(5, 13)
        for a, b in ((x, x+w), (x-2, x-1), (x+w+1, x+w+2)):
            for d in (0, n): c.rr((a-d)*8, y*8, (b-d)*8, y*8+8, 0, '#EFFFF6')
    for _ in range(10): c.text(rng.uniform(40, 470), rng.uniform(40, 470), rng.choice('01'), 34, '#327C6E', mono=True)
    return c.out().convert('RGB').quantize(32)

def build(out):
    out.mkdir(parents=True, exist_ok=True); icons = {k: icon(k) for k in ICON}; R = {}
    def save(n, im): im.save(out/n, optimize=True)
    im, R['paint'] = paint(); save('paint.png', im); im, R['trim'] = trim(); save('trim.png', im); im, R['floor'] = floor(); save('floor.png', im); im, R['bale'] = bale(icons); save('bale.png', im)
    im, R['junk'], a = junk(icons); save('junk.png', im.convert('RGB')); im, R['screen'], b = screen(icons); save('screen.png', im.convert('RGB')); im, R['decal'], c = decal(); save('decal.png', im); save('sludge.png', sludge())
    return R, dict(junk=a, screen=b, decal=c)

if __name__ == '__main__':
    import sys, pathlib, time
    t = time.time(); d = pathlib.Path(sys.argv[1]); R, u = build(d); print(u, round(time.time()-t, 1)); (d/'atlas.json').write_text(json.dumps(R)); print({f.name: f.stat().st_size//1024 for f in d.glob('*.png')})
