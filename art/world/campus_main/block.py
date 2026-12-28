"""现代教学楼：混凝土框架加大窗，4 层，约 90×14 米；玄关、保健室侧门、背面逃生梯，屋顶是天台。"""
import math
from functools import lru_cache
import numpy as np
from kit import *
from parts import *
from trees import bush, tufts, petals, scatter
from data import G0

X, Y0, Y1, YF = 45.0, 42.0, 56.0, 40.6      # 两端、南面、北面、中央体正面
FL = (0.2, 4.0, 7.8, 11.6); R = 15.4; BAY = 4.5; CX = 6.75; GF = 0.27      # 各层地面、屋面、开间、中央体半宽、玄关地面
OUT = [(-X, Y0), (-CX, Y0), (-CX, YF), (CX, YF), (CX, Y0), (X, Y0), (X, Y1), (-X, Y1)]


@lru_cache(None)
def window(L, art, W=3.72, H=2.12, panes=4, transom=.46, deep=.2, rail=True, sill=True):
    """铝合金推拉窗：原点在窗洞下沿中点，墙面空间。"""
    w = Geo(up=1); al, hw = L.c('white'), W/2; r = [(-hw, 0), (hw, 0), (hw, H), (-hw, H)]; w.rim(r, -deep, 0, L.t('plain', 3), inward=True); w.poly(r, -deep, L.w(art), pic=(-hw, 0, hw, H)); z0, z1 = -deep+.004, -deep+.085; f = .055
    for a, b in (((-hw, 0), (hw, f)), ((-hw, H-f), (hw, H)), ((-hw, f), (-hw+f, H-f)), ((hw-f, f), (hw, H-f))): w.box((*a, z0), (*b, z1), al, skip='z'+('xX' if a[1] in (0, H-f) else 'yY'))
    yt = H-transom if transom else H-f
    if transom: w.box((-hw+f, yt-.022, z0), (hw-f, yt+.022, z1), al, skip='zxX')
    for i in range(1, panes): x = -hw+W*i/panes; w.box((x-.03, f, z0), (x+.03, yt, z1-(.03 if i % 2 else 0)), al, skip='zyY')
    if transom:
        for i in range(1, panes//2+1): x = -hw+W*i/(panes//2); (w.box((x-.02, yt, z0), (x+.02, H-f, z1-.02), al, skip='zyY') if i < panes//2 else None)
    if sill: w.box((-hw-.05, -.075, -.03), (hw+.05, 0, .11), L.t('plain', 3), bevel=.018, skip='z')
    if rail:
        s = L.c('alu'); w.bar((-hw, .40, .06), (hw, .40, .06), .035, s); w.bar((-hw, .20, .06), (hw, .20, .06), .022, s)
        for x in (-hw+.03, -hw/3, hw/3, hw-.03): w.box((x-.015, .0, .045), (x+.015, .40, .075), s, skip='y')
    return w


def curtain_out(g, L, m, W=.95, H=1.95):
    """从开着的窗里飘出来的窗帘。"""
    def fn(P, U, V): t = 1-V; P = P.copy(); P[..., 2] += .62*t**1.3+.10*np.sin(U*14+V*3)*(.3*t**.5+t)-.09; P[..., 0] += .30*t*np.sin(V*3+.4); P[..., 1] += .34*t*t; return P
    gg = lambda U, V: (1-V)*.95; a = Geo(up=1); c = L.c('curtain'); a.grid((0, 0, 0), (W, 0, 0), (W, H, 0), (0, H, 0), 12, 9, c, fn=fn, g=gg); a.grid((W, 0, -.01), (0, 0, -.01), (0, H, -.01), (W, H, -.01), 12, 9, c, fn=lambda P, U, V: fn(P, 1-U, V)-np.array([0, 0, .0]), g=gg); g.add(a, m)


def south(g, col, L, rng, lamps, lay):
    """南立面：两翼各 8 个开间，框架柱、层间挑板、蓝瓷砖窗下墙、空调外机。"""
    tr = L.t('plain', 3); mo = L.b('mosaic', 6.4); w = Geo(up=1); room = {}
    for s in (-1, 1):
        for k in range(8):
            a, b = CX+BAY*k, CX+BAY*(k+1); a, b = (a, b) if s > 0 else (-b, -a); c = (a+b)/2
            for f, z in enumerate(FL):
                h = (FL+(R,))[f+1]-z; rm = (s, k//2, f)
                if rm not in room: room[rm] = (float(rng.random()), int(rng.integers(5)))
                lit, v = room[rm]; art = f'class{(v+k % 2*2) % 5}'
                if s < 0 and f == 0 and k in (4, 5): art = 'nurse'; lit = .8
                if s > 0 and f == 1 and k == 7: art = 'class5'; lit = .9
                if s > 0 and f == 1 and k == 6: lit = .9
                if s < 0 and f == 0 and k == 5: infirmary(w, g, col, L, a, z, lamps, lay); continue
                cell(w, a, b, z+.98, z+h, L.conc, (c, 1.86, z+.98, z+3.10)); w.quads([[(a, z, 0), (b, z, 0), (b, z+.98, 0), (a, z+.98, 0)]], mo if f else L.conc, zr=(z, z+.98)); w.add(window(L, art), shift(c, z+.98), b=lit)
                if art == 'class5': w.box((c-1.02, z+.23, -.01), (c+1.02, z+.77, .05), L.c('white'), bevel=.015, skip='z'); picture(w, L.p('plate_2c'), c, z+.50, .054, 1.92, .46)      # 班牌
                if f and (k+f*3+(s > 0)) % 4 == 1: w.add(ac_unit(L), shift(c+.9, z+.12, .06), keep=None)
                elif f and (k*5+f*7+s) % 9 == 0:                      # 窗台上的花盆
                    for q in (-.5, -.1, .35): w.lathe([(.07, 0), (.095, .13), (.085, .13)], (c+q, z+.98, .04), 7, L.c('terra'), axis=1); u = Geo(); bush(u, L, rng, 0, 0, 0, .13, 1.0, 5, ('flora',)); m = np.eye(4); m[:3, :3] = [[1, 0, 0], [0, 0, 1], [0, -1, 0]]; m[:3, 3] = (c+q, z+1.13, .04); w.add(u, m)
        for k in range(9): x = s*(CX+BAY*k); w.box((x-.31, 0, -.02), (x+.31, R, .36), L.conc, bevel=.035, skip='zyY')
        x = s*(X-BAY/4+.0); a, b = sorted((s*(X-2.25), s*X)); w.quads([[(a, 0, 0), (b, 0, 0), (b, z1, 0), (a, z1, 0)] for z1 in (R,)], L.conc); downpipe(w, L, s*(X-1.75), .1, R-.5, .1, 'alu_d'); downpipe(w, L, s*(X-1.45), .1, R-.5, .1, 'alu_d')
        for f in (1, 2, 3): w.lathe([(.12, 0), (.12, .05), (.09, .07), (0, .06)], (s*(X-.75), FL[f]+2.7, 0), 10, L.c('alu'), axis=2)
        w.quads([[(sorted((s*CX, s*(X-2.25)))[0], 0, 0), (sorted((s*CX, s*(X-2.25)))[1], 0, 0), (sorted((s*CX, s*(X-2.25)))[1], FL[0], 0), (sorted((s*CX, s*(X-2.25)))[0], FL[0], 0)]], L.conc)
    g.add(w, wall((0, Y0, 0), (0, -1)))
    # 2 年 C 班开着的那扇窗
    c = CX+BAY*6.5; m = wall((c-1.80, Y0, FL[1]+1.03), (0, -1)); curtain_out(g, L, m)
    # 竖幅
    for i, (x, zt) in enumerate(((-CX-BAY*2, 15.0), (CX+BAY*1, 15.0), (CX+BAY*3, 15.0))):
        w = Geo(up=1); W, H = .64, 6.35; p = L.p(('vb0', 'vb1', 'vb2')[i]); fn = lambda P, U, V, k=i: P+np.stack([U*0, U*0, .07*np.sin(V*7+k*2)*(1-V)+.03*np.sin(U*5+V*4)], 2); gg = lambda U, V: (1-V)*.4
        w.grid((-W, -H, 0), (W, -H, 0), (W, 0, 0), (-W, 0, 0), 4, 14, p, fn=fn, g=gg); w.grid((W, -H, -.012), (-W, -H, -.012), (-W, 0, -.012), (W, 0, -.012), 4, 14, L.c('white'), fn=lambda P, U, V, k=i: fn(P, 1-U, V, k), g=gg)
        for y in (.02, -H-.02): w.tube([(-W-.08, y, 0), (W+.08, y, 0)], .032, 6, L.c('alu'))
        for q in (-W, W): w.tube([(q, .02, 0), (q*.9, .30, -.35), (q*.9, .32, -.88)], .01, 3, L.c('steel_d'))
        g.add(w, wall((x, Y0-.93, zt), (0, -1)))


def infirmary(w, g, col, L, a, z, lamps, lay):
    """保健室侧门：推拉门、发光门牌、小雨棚、坡道。"""
    tr = L.t('plain', 3); c = a+1.62; cell(w, a, a+3.0, z, z+3.8, L.conc, (c, .82, z+.0, z+2.25)); cell(w, a+3.0, a+4.5, z, z+3.8, L.conc, (a+3.62, .52, z+.98, z+2.25)); r = [(c-.82, z), (c+.82, z), (c+.82, z+2.25), (c-.82, z+2.25)]; w.rim(r, -.2, 0, tr, inward=True)
    w.box((c-.80, z+.03, -.2), (c-.015, z+2.2, -.13), L.c('white'), bevel=.012, skip='z'); w.box((c+.015, z+.03, -.2), (c+.80, z+2.2, -.155), L.c('white'), bevel=.012, skip='z')
    for x, zf in ((c-.41, -.128), (c+.41, -.153)): w.box((x-.24, z+1.0, zf-.01), (x+.24, z+1.95, zf+.006), L.c('sky'), skip='z'); w.quad((x-.21, z+1.03, zf+.010), (x+.21, z+1.03, zf+.010), (x+.21, z+1.92, zf+.010), (x-.21, z+1.92, zf+.010), L.w('frost'), b=.95)
    w.cbox((c-.11, z+1.0, -.11), (.035, .30, .05), L.c('steel'), bevel=.01); w.cbox((c+.70, z+1.0, -.135), (.035, .30, .05), L.c('steel'), bevel=.01); w.box((c-.9, z-.02, -.2), (c+.9, z+.03, .05), L.c('steel_d'), bevel=.008, skip='zy'); w.add(window(L, 'nurse', 1.04, 1.27, 2, 0, .2, False), shift(a+3.62, z+.98), b=.9)
    w.box((c-1.25, z+2.62, 0), (c+1.25, z+2.74, 1.35), L.c('white'), bevel=.03, skip='z'); w.box((c-1.2, z+2.60, .05), (c+1.2, z+2.62, 1.3), L.b('plank_w', 5), skip='z'); w.box((c-.3, z+2.575, .5), (c+.3, z+2.60, .7), L.lamp, skip='Y'); [w.bar((c+s*1.1, z+3.35, .02), (c+s*1.1, z+2.74, 1.2), .03, L.c('steel')) for s in (-1, 1)]
    w.box((c-.72, z+2.76, 1.24), (c+.72, z+3.14, 1.32), L.c('white'), bevel=.015, skip=''); picture(w, L.g('infirmary'), c, z+2.95, 1.325, 1.32, .33, b=.98); w.box((c+1.05, z+1.45, 0), (c+1.35, z+1.85, .03), L.c('alu'), skip='z'); picture(w, L.p('note3'), c+1.2, z+1.65, .034, .24, .34)
    yb = Y0-1.55; g.box((a+.45, yb, 0), (a+2.9, Y0, z), L.t('blocks', 3), bevel=.02, skip='zY'); g.quads([[(a+.45, yb-.95, G0+.004), (a+2.9, yb-.95, G0+.004), (a+2.9, yb+.01, z+.002), (a+.45, yb+.01, z+.002)]], L.c('conc_d')); railing(g, L, [(a+2.95, Y0-.1, z), (a+2.95, yb, z), (a+2.95, yb-.95, G0)], .85, 1.2, 'alu', bars=False)
    col.box((a+.45, yb, 0), (a+2.9, Y0, z)); col.ramp(a+.45, a+2.9, yb-.95, yb, G0, z); col.wall((a+2.95, Y0-.1), (a+2.95, yb-.9), 1.2, t=.1)
    lamps.append(dict(pos=(c, Y0-.6, z+2.45), color='#FFF6E2', range=5, kind='indoor')); lay.door('infirmary', '保健室', (c, Y0-.04, z), 180, 1.6); lay.prop('pots', a-.12, Y0-.75, 180); lay.prop('planter', a+3.7, Y0-.75, 180); lay.stand((c+2.6, Y0-1.7), 190, 'chat', 'staff')


def center(g, col, L, rng, lamps, lay):
    """中央体：大玻璃楼梯间、玄关、雨棚、校徽。"""
    tr = L.t('plain', 3); w = Geo(up=1); mo = L.b('mosaic', 6.4)
    # 二层以上：中间一条通高玻璃，两边各一列窗
    x0, x1, zb, zt = -2.05, 2.05, 4.75, 13.35; w.poly([(-CX, 3.8), (CX, 3.8), (CX, R), (-CX, R)], 0, L.conc, [[(x0, zb), (x1, zb), (x1, zt), (x0, zt)]]+[[(c-1.55, z+.98), (c+1.55, z+.98), (c+1.55, z+3.1), (c-1.55, z+3.1)] for c in (-4.55, 4.55) for z in FL[1:]], extra=[(q, z) for q in (-6.6, -2.4, 2.4, 6.6) for z in (6, 9, 12, 14.6)])
    r = [(x0, zb), (x1, zb), (x1, zt), (x0, zt)]; w.rim(r, -.30, 0, tr, inward=True); H = (zt-zb)/2
    for i in range(2): w.quad((x0, zb+H*i, -.30), (x1, zb+H*i, -.30), (x1, zb+H*(i+1), -.30), (x0, zb+H*(i+1), -.30), L.w('stair'), b=.92)
    for i in range(1, 4): x = x0+(x1-x0)*i/4; w.box((x-.03, zb, -.30), (x+.03, zt, -.16), L.c('white'), skip='zyY')
    for i in range(9): y = zb+(zt-zb)*i/8; w.box((x0, max(zb, y-.03), -.30), (x1, min(zt, y+.03), -.19), L.c('white'), skip='zxX')
    w.sweep([(p[0], p[1], 0) for p in r], (0, 0, 1), [(.12, 0), (.12, .10), (.0, .10), (0, -.02)], L.c('white'), closed=True)
    for c in (-4.55, 4.55):
        for f in (1, 2, 3): w.add(window(L, ('class1', 'class4', 'class2', 'class0')[(f+(c > 0)*2) % 4], 3.1, 2.12, 4), shift(c, FL[f]+.98), b=float(rng.random())); w.box((c-1.62, FL[f]+.10, 0), (c+1.62, FL[f]+.90, .03), mo, skip='z')
    # 校徽
    w.lathe([(.86, 0), (.86, .06), (.80, .10), (.76, .06)], (0, 14.33, 0), 32, L.c('gold'), axis=2); w.poly(circle(0, 14.33, .78, 32), .055, L.p('emblem'), pic=(-.79, 13.54, .79, 15.12))
    # 一层：玄关开口两侧的墙垛
    for s in (-1, 1): a, b = sorted((s*5.95, s*CX)); w.quads([[(a, 0, 0), (b, 0, 0), (b, 3.8, 0), (a, 3.8, 0)]], L.conc); w.box((s*(CX-.31)-.31, 0, 0), (s*(CX-.31)+.31, R, .22), L.conc, bevel=.035, skip='zyY')
    w.quads([[(-5.95, 3.35, 0), (5.95, 3.35, 0), (5.95, 3.8, 0), (-5.95, 3.8, 0)]], L.conc); g.add(w, wall((0, YF, 0), (0, -1)))
    for s in (-1, 1): h = Geo(up=1); h.quads([[(-.7, 0, 0), (.7, 0, 0), (.7, R, 0), (-.7, R, 0)]], L.conc); g.add(h, wall((s*CX, (YF+Y0)/2, 0), (s, 0)))
    genkan(g, col, L, rng, lamps, lay)


def shelf(g, L, x, y0, y1, z, h=1.78):
    """鞋柜：两面都是一扇扇凸出来的小柜门，门缝是真的缝。"""
    g.box((x-.24, y0, z), (x+.24, y1, z+h), L.c('alu'), bevel=.012, skip='zxX'); g.box((x-.27, y0-.03, z+h), (x+.27, y1+.03, z+h+.05), L.c('wood'), bevel=.012); l = y1-y0; nc, nr, lo, hi = round(l/.262), 5, .08, h-.02; cw, ch = l/nc, (hi-lo)/nr; r = np.random.default_rng(round(abs(x)*100)+(x > 0)); X, Y = (q.ravel() for q in np.meshgrid(np.arange(nc), np.arange(nr))); at = lambda a, b, c: np.stack([a, b, np.full(len(a), c)], 1)
    for s in (-1, 1):
        w = Geo(up=1); w.quads([[(-l/2, lo, 0), (l/2, lo, 0), (l/2, hi, 0), (-l/2, hi, 0)]], L.c('steel_d')); w.quads([[(-l/2, 0, 0), (l/2, 0, 0), (l/2, lo, 0), (-l/2, lo, 0)]], L.c('steel_d')); a, b = -l/2+cw*X+.006, lo+ch*Y+.006; c, e = a+cw-.012, b+ch-.012
        O = [at(a, b, 0), at(c, b, 0), at(c, e, 0), at(a, e, 0)]; I = [at(a+.009, b+.009, .018), at(c-.009, b+.009, .018), at(c-.009, e-.009, .018), at(a+.009, e-.009, .018)]; v = r.choice(4, len(X), p=(.70, .11, .10, .09))
        for k in range(4): n = (k+1) % 4; w.quads(np.stack([O[k], O[n], I[n], I[k]], 1), L.c('alu')); m = v == k; w.quads(np.stack([q[m] for q in I], 1), L.p(f'lk{k}'))
        g.add(w, wall((x+s*.24, (y0+y1)/2, z), (s, 0)))


def genkan(g, col, L, rng, lamps, lay):
    tr = L.t('plain', 3); hw, yb, z, zc = 5.95, 46.5, GF, 3.35; ex = [(x, y) for x in np.arange(-5.4, 5.5, 1.35) for y in (41.2, 42.6, 44, 45.4, 46.2)]
    g.poly(rect_(-hw, YF-.35, hw, yb), z, L.pave2, extra=ex); g.poly(rect_(-hw, YF, hw, yb), zc, L.c('white'), flip=True, extra=ex)
    g.box((-hw-.75, YF-.38, 0), (hw+.75, YF-.02, z+.004), L.t('blocks', 3), bevel=.02, skip='zY'); g.quads([[(3.9, YF-2.0, G0+.004), (5.7, YF-2.0, G0+.004), (5.7, YF-.36, z+.006), (3.9, YF-.36, z+.006)]], L.c('conc_d')); g.box((3.86, YF-2.0, G0), (3.90, YF-.36, z+.02), L.c('yellow')); g.box((5.70, YF-2.0, G0), (5.74, YF-.36, z+.02), L.c('yellow'))
    for s in (-1, 1):                                     # 侧墙：木墙裙、公告板、海报
        w = Geo(up=1); l = (yb-YF)/2; w.quads([[(-l, 0, 0), (l, 0, 0), (l, zc-z, 0), (-l, zc-z, 0)]], L.c('cream')); w.box((-l, 0, 0), (l, 1.0, .03), L.b('plank', 6), skip='zxXy'); w.box((-l, 1.0, 0), (l, 1.06, .055), L.c('oak'), skip='zxX', bevel=0); picture(w, L.p('board_a' if s < 0 else 'board_b'), 0, 1.86, .02, 2.8, 1.19, L.c('oak'), .05, .035); g.add(w, wall((s*hw, (YF+yb)/2, z), (-s, 0)))
    # 正门：双开玻璃门、门头、两侧玻璃隔断、鞋垫
    w = Geo(up=1); al = L.c('white'); w.poly([(-hw, 0), (hw, 0), (hw, zc-z), (-hw, zc-z)], 0, L.c('cream'), [[(-1.0, 0.0), (1.0, 0.0), (1.0, 2.75), (-1.0, 2.75)], [(-4.9, .5), (-1.55, .5), (-1.55, 2.75), (-4.9, 2.75)], [(1.55, .5), (4.9, .5), (4.9, 2.75), (1.55, 2.75)]])
    for a, b, lo, art in ((-1.0, 1.0, 0, 'genkan'), (-4.9, -1.55, .5, 'corr1'), (1.55, 4.9, .5, 'corr2')):
        r = [(a, lo), (b, lo), (b, 2.75), (a, 2.75)]; w.rim(r, -.14, 0, tr, inward=True); w.poly(r, -.14, L.w(art), pic=(a, lo, b, 2.75), b=.99); w.sweep([(p[0], p[1], 0) for p in r], (0, 0, 1), [(.05, 0), (.05, .03), (-.05, .03), (-.05, -.13)], al, closed=True)
    for s in (-1, 1): w.box((min(s*.02, s*.94), .04, -.14), (max(s*.02, s*.94), .10, -.08), al, skip='z'); w.box((min(s*.02, s*.94), 2.12, -.14), (max(s*.02, s*.94), 2.2, -.08), al, skip='z'); w.box((min(s*.02, s*.08), .04, -.14), (max(s*.02, s*.08), 2.2, -.08), al, skip='z'); w.box((min(s*.88, s*.94), .04, -.14), (max(s*.88, s*.94), 2.2, -.08), al, skip='z'); w.box((min(s*.13, s*.17), .75, -.075), (max(s*.13, s*.17), 1.35, -.035), L.c('steel'), bevel=.012); [w.box((min(s*.135, s*.165), q, -.145), (max(s*.135, s*.165), q+.03, -.06), L.c('steel'), skip='zZ') for q in (.82, 1.25)]; w.box((min(s*.08, s*.88), .10, -.135), (max(s*.08, s*.88), .55, -.10), L.c('wood'), skip='z')
    for x in (-3.8, -2.7, 2.7, 3.8): w.box((x-.025, .5, -.14), (x+.025, 2.75, -.06), al, skip='zyY')
    w.box((-1.08, -.03, -.16), (1.08, .03, .12), L.c('steel_d'), bevel=.01, skip='zy'); w.box((-.62, 2.30, -.142), (.62, 2.64, .06), L.c('navy'), bevel=.015, skip='z'); picture(w, L.g('entr'), 0, 2.47, .064, .72, .29, b=.99); w.box((5.12, 1.12, 0), (5.72, 1.92, .03), L.c('oak'), skip='z'); picture(w, L.p('roster'), 5.42, 1.52, .035, .54, .74); w.box((-5.72, 1.12, 0), (-5.12, 1.92, .03), L.c('oak'), skip='z'); picture(w, L.p('note0'), -5.42, 1.52, .035, .54, .74); w.lathe([(.18, 0), (.18, .04), (.155, .05), (.155, .032)], (1.275, 2.22, 0), 20, L.c('navy'), axis=2); w.lathe([(.156, .032), (0, .032)], (1.275, 2.22, 0), 20, L.c('white'), axis=2); w.bar((1.275, 2.22, .038), (1.275, 2.34, .038), .014, L.c('dark'), h=.006); w.bar((1.275, 2.22, .042), (1.345, 2.18, .042), .018, L.c('dark'), h=.006); [w.bar((1.275+.118*math.sin(t), 2.22+.118*math.cos(t), .035), (1.275+.142*math.sin(t), 2.22+.142*math.cos(t), .035), .012, L.c('navy'), h=.004) for t in np.arange(12)*TAU/12]; g.add(w, wall((0, yb, z), (0, -1)))
    g.box((-1.1, yb-1.25, z), (1.1, yb-.2, z+.018), L.c('green_d'), bevel=.008, skip='z')
    # 门厅前沿的玻璃隔断：门扇都推到了两头
    for x in (-5.9, -4.3, 4.3, 5.9): g.box((x-.045, YF+.32, z), (x+.045, YF+.42, zc), al, skip='zZ')
    g.box((-hw, YF+.30, 2.56), (hw, YF+.44, 2.66), al, skip='xX')
    for a, b, lo, hi in ((-5.9, -4.3, z, 2.56), (4.3, 5.9, z, 2.56)): w = Geo(up=1); w.quads([[(a, lo, 0), (b, lo, 0), (b, hi, 0), (a, hi, 0)]], L.glass); g.add(w, wall((0, YF+.37, 0), (0, -1))); g.box((a, YF+.35, z+.02), (b, YF+.39, z+.12), al); g.box((a, YF+.35, z+1.0), (b, YF+.39, z+1.05), al); col.box((a, YF+.3, 0), (b, YF+.44, 3.3))
    w = Geo(up=1); w.quads([[(a, 2.66, 0), (a+1.7, 2.66, 0), (a+1.7, zc, 0), (a, zc, 0)] for a in np.arange(-5.95, 5.0, 1.7)], L.glass); g.add(w, wall((0, YF+.37, 0), (0, -1)))
    for x in (-4.15, -1.95, 1.95, 4.15): shelf(g, L, x, 42.0, 45.15, z); col.box((x-.27, 41.97, 0), (x+.27, 45.18, 2.2))
    for x, y in ((-4.15, 42.5), (1.95, 44.6)): g.lathe([(.10, 0), (.14, .2), (.15, .22), (.12, .21)], (x, y, z+1.83), 9, L.c('white')); bush(g, L, rng, x, y, z+2.02, .22, 1.1, 8, ('leaf0', 'ivy'))
    for x in (-5.35, 5.35):                              # 伞架
        for a in (0, 1): g.box((x-.22, 45.6, z+.05+.42*a), (x+.22, 46.1, z+.09+.42*a), L.c('steel'))
        [g.bar((x+p*.2, 45.85+q*.23, z), (x+p*.2, 45.85+q*.23, z+.50), .025, L.c('steel')) for p in (-1, 1) for q in (-1, 1)]
        for i in range(4): u, v = x-.12+.08*i, 45.75+.08*(i % 3); g.tube([(u, v, z+.06), (u+.02, v, z+.72)], [.03, .018], 5, L.c(('red', 'sky', 'yellow', 'navy')[i])); g.tube([(u+.02, v, z+.72), (u+.02, v, z+.84), (u+.07, v, z+.88), (u+.10, v, z+.83)], .009, 4, L.c('oak'))
    for y in (42.0, 44.6):
        for x in (-3.05, 0, 3.05): g.box((x-.62, y-.09, zc-.05), (x+.62, y+.09, zc-.002), L.lamp, bevel=.012, skip='Z')
        lamps.append(dict(pos=(0, y, zc-.15), color='#FFF6E2', range=8, kind='indoor'))
    # 雨棚
    x1, ya, z0, z1 = 8.6, 36.9, 3.46, 3.86; g.box((-x1, ya, z0+.02), (x1, YF+.0, z1), L.conc, bevel=.04, skip='Y'); g.box((-x1+.04, ya+.04, z0-.02), (x1-.04, YF, z0+.02), L.b('plank', 7), skip='Y'); g.quads([[(x1-.2, ya+.2, z1+.002), (x1-.2, YF, z1+.002), (-x1+.2, YF, z1+.002), (-x1+.2, ya+.2, z1+.002)][::1]], L.deck)
    for x in (-7.7, -2.95, 2.95, 7.7): g.lathe([(.27, G0), (.27, G0+.10), (.21, G0+.14), (.21, z0-.18), (.26, z0-.12), (.26, z0-.02)], (x, 37.6, 0), 14, L.conc); col.prism(circle(x, 37.6, .24, 8), 0, z0)
    for x in (-5.3, 0, 5.3): g.lathe([(.22, .05), (.22, .02), (.17, 0), (0, 0)][::-1], (x, 38.7, z0-.066), 14, L.lamp); lamps.append(dict(pos=(x, 38.7, z0-.15), color='#FFF1D6', range=6, kind='indoor'))
    w = Geo(up=1); w.box((-1.75, .10, -.10), (1.75, .96, .06), L.c('white'), bevel=.03, skip=''); picture(w, L.g('teach'), 0, .53, .064, 3.1, .78, b=.99); [w.box((x-.04, 0, -.06), (x+.04, .12, .0), L.c('steel')) for x in (-1.3, 1.3)]; g.add(w, wall((0, ya+.15, z1), (0, -1)))
    col.box((-hw-.75, YF-.38, 0), (hw+.75, yb, z)); col.ramp(-hw-.75, hw+.75, YF-.80, YF-.38, G0, z); lay.door('corridor_2f', '教学楼', (0, yb-.04, z), 180, 1.9)
    lay.spot('genkan', 'look', '鞋柜玄关', (3.05, 44.0, z), 90); lay.spot('roster', 'board', '班级一览', (3.05, 45.9, z), 60); lay.stand((-3.05, 43.4, z), 270, 'work', 'student'); lay.stand((-3.0, 44.6, z), 90, 'phone', 'student'); lay.stand((1.4, 38.9), 340, 'chat', 'student'); lay.stand((.6, 39.6), 135, 'chat', 'student'); lay.prop('planter', -7.55, 41.0, 180); lay.prop('planter', 7.55, 41.0, 180); lay.prop('a_board', -1.9, 36.4, 180); lay.prop('fountain_drink', 8.7, 41.55, 180); lay.sound('school', (0, 44, 2), 30)


def rect_(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


SX0, SX1, SY = -13.5, -9.0, 57.1           # 北面楼梯间凸出体
EX0, EX1, EX2, EX3 = -43.7, -41.6, -38.3, -36.2; EY0, EYM, EY1 = 56.15, 58.25, 60.35          # 逃生梯


def north(g, col, L, rng, lamps, lay):
    tr = L.t('plain', 3); w = Geo(up=1); W = 20; e = np.linspace(-X, X, W+1); cor = {}
    for i in range(W):
        a, b = e[i], e[i+1]; xa, xb = -b, -a; c = (a+b)/2                     # 墙面空间 x = -世界 x
        if SX0-.01 <= a and b <= SX1+.01: continue
        for f, z in enumerate(FL):
            h = (FL+(R,))[f+1]-z; k = (i//3, f)
            if k not in cor: cor[k] = float(rng.random())
            door = i == 0 and f > 0 or (f == 0 and i in (3, 14)); xc = -c
            if door:
                o = -(-42.65) if i == 0 else xc; cell(w, xa, xb, z, z+h, L.conc, (o, .55, z, z+2.15)); r = [(o-.55, z), (o+.55, z), (o+.55, z+2.15), (o-.55, z+2.15)]; w.rim(r, -.15, 0, tr, inward=True); w.box((o-.53, z+.02, -.15), (o+.53, z+2.12, -.09), L.c('sky_d' if i else 'cream'), bevel=.012, skip='z'); w.box((o-.17, z+1.3, -.09), (o+.17, z+1.8, -.082), L.c('alu'), skip='z'); w.quad((o-.14, z+1.33, -.078), (o+.14, z+1.33, -.078), (o+.14, z+1.77, -.078), (o-.14, z+1.77, -.078), L.w('frost'), b=.9); w.cbox((o+.40, z+1.02, -.06), (.12, .03, .05), L.c('steel'), bevel=.008); w.box((o-.62, z-.02, -.15), (o+.62, z+.02, .14), L.c('steel_d'), skip='z')
                if i == 0: w.box((o-.42, z+2.28, 0), (o+.42, z+2.58, .10), L.c('green_d'), bevel=.012, skip='z'); picture(w, L.g('exit'), o, z+2.43, .105, .76, .25, b=.99)
                else: w.box((o-.9, z+2.45, 0), (o+.9, z+2.52, .8), L.c('alu'), bevel=.015, skip='z'); picture(w, L.p('plate_no'), o+1.30, z+1.6, .014, .86, .2, L.c('red'), .018, .008)
                continue
            if f == 0 and i % 4 == 1: cell(w, xa, xb, z, z+h, L.conc, (xc, 1.0, z+1.9, z+2.6)); w.add(window(L, 'frost', 2.0, .7, 2, 0, .16, False), shift(xc, z+1.9), b=cor[k]); continue
            cell(w, xa, xb, z, z+h, L.conc, (xc, 1.72, z+1.12, z+2.40)); w.add(window(L, f'corr{(i+f) % 3}', 3.44, 1.28, 4, 0, .18, False), shift(xc, z+1.12), b=cor[k])
        if i % 2 == 0 and i: w.box((-a-.16, 0, -.02), (-a+.16, R, .14), L.conc, bevel=.03, skip='zyY')
    w.quads([[(xa, 0, 0), (xb, 0, 0), (xb, FL[0], 0), (xa, FL[0], 0)] for xa, xb in ((-X, -SX1), (-SX0, X))], L.conc)
    for x in (-33.75, -18, 4.5, 22.5, 40.5): downpipe(w, L, -x+.35, .1, R-.4, .1, 'alu_d')
    for x, z in ((-29.2, 0.5), (-20.4, 0.5), (8.0, .5), (12.6, .5), (17.6, .5), (30.6, .5), (35.2, .5)): w.add(ac_unit(L), shift(-x, z, .02))
    for x, f in ((-24.8, 1), (6.9, 1), (15.8, 2), (28.8, 1), (24.8, 3), (37.4, 2)): w.add(ac_unit(L), shift(-x, FL[f]+.22, .02))
    for x in (1.2, 26.4): picture(w, L.p('meter'), -x, 1.55, .13, .4, .5); w.box((-x-.27, 1.2, 0), (-x+.27, 1.9, .125), L.c('alu_d'), bevel=.01, skip='z'); w.tube([(-x, 1.9, .06), (-x, 3.55, .06), (-x-1.6, 3.55, .06)], .025, 5, L.c('steel'))
    w.tube([(-20.0, 3.72, .16), (-3.0, 3.72, .16), (-3.0, 7.4, .16), (3.0, 7.4, .16)], .055, 6, L.c('cream')); w.tube([(-20.0, 3.55, .16), (-2.7, 3.55, .16), (-2.7, 11.2, .16)], .04, 6, L.c('alu_d'))
    g.add(w, wall((0, Y1, 0), (0, 1)))
    # 楼梯间凸出体：竖条大窗
    w = Geo(up=1); c = -(SX0+SX1)/2; hw = (SX1-SX0)/2; w.poly([(c-hw, 0), (c+hw, 0), (c+hw, R+3.0), (c-hw, R+3.0)], 0, L.conc, [[(c-1.3, z), (c+1.3, z), (c+1.3, z+2.6), (c-1.3, z+2.6)] for z in (2.3, 6.1, 9.9)], extra=[(c+q, z) for q in (-2, 2) for z in (4, 8, 12, 15)])
    for z in (2.3, 6.1, 9.9): w.add(window(L, 'stair', 2.6, 2.6, 2, .6, .2, False), shift(c, z), b=.9)
    g.add(w, wall((0, SY, 0), (0, 1)))
    for s, x in ((-1, SX0), (1, SX1)): h = Geo(up=1); d = (SY-Y1)/2; h.quads([[(-d, 0, 0), (d, 0, 0), (d, R+3.0, 0), (-d, R+3.0, 0)]], L.conc); g.add(h, wall((x, (SY+Y1)/2, 0), (s, 0)))
    col.box((SX0, Y1, 0), (SX1, SY, R))
    for x in (-27.0, 9.9): lamps.append(dict(pos=(x, Y1+.6, 2.6), color='#E8F2FF', range=7, kind='indoor'))
    # 后墙根：气瓶笼、灭火器箱、梯子
    x, y = 32.8, Y1+.75; g.box((x-1.1, Y1+.05, 0), (x+1.1, y+.45, G0+.08), L.c('conc_d'), bevel=.02, skip='z'); [g.cyl((x-.7+.47*i, y-.1, G0+.08), .17, 1.25, 12, L.c(('steel', 'sky_d', 'steel', 'red')[i]), bevel=.05) for i in range(4)]; [g.box((x+sx*1.05-.03, y+.38, G0+.08), (x+sx*1.05+.03, y+.44, 1.9), L.c('green_d')) for sx in (-1, 0, 1)]
    from ground import mesh_panel
    mesh_panel(g, L, (x-1.05, y+.41, G0+.1), (x+1.05, y+.41, G0+.1), 1.65); [mesh_panel(g, L, (x+s*1.05, Y1+.06, G0+.1), (x+s*1.05, y+.41, G0+.1), 1.65) for s in (-1, 1)]; col.box((x-1.15, Y1, 0), (x+1.15, y+.5, 2)); lay.prop('boxes', 22.5, Y1+.75, 0); lay.prop('crates', 23.9, Y1+.7, 12); lay.prop('bins', -5.6, Y1+.6, 0); lay.prop('bins', -4.2, Y1+.6, 0); lay.stand((-5.0, 58.4), 180, 'work', 'staff'); lay.stand((24.0, 59.2), 100, 'phone', 'student')
    # 天花坪的挑板收边在 bands 里；逃生梯
    escape(g, col, L, lay)


def escape(g, col, L, lay):
    """背面的钢逃生梯：每层两跑、净宽两米，一直通到天台。"""
    st, gr, sl = L.c('steel_d'), L.c('green'), L.c('steel'); n = 12
    for x in (EX0, EX1-.02, EX2+.02, EX3):
        for y in (EY0+.02, EYM, EY1): g.box((x-.07, y-.07, 0), (x+.07, y+.07, R+(1.1 if y > EYM or x in (EX0,) else .1)), st, skip='zZ'); (g.cbox((x, y, G0+.04), (.34, .34, .08), L.c('conc_d'), bevel=.02) if y > EY0+.1 else None)
    for f in range(4):
        za = G0 if f == 0 else FL[f]; zb = (FL+(R,))[f+1]; h = zb-za; zm = za+h/2; r = h/2/n; t = (EX2-EX1)/(n-1)
        for lane, (y0, y1, z0, d) in enumerate(((EYM+.06, EY1-.04, za, 1), (EY0+.04, EYM-.06, zm, -1))):
            xs = EX1 if d > 0 else EX2
            for i in range(n-1): a = xs+d*t*i; g.box((min(a, a+d*(t+.02)), y0, z0+r*(i+1)-.045), (max(a, a+d*(t+.02)), y1, z0+r*(i+1)), sl, skip='yY'); 
            p0, p1 = (xs-d*.02, z0+r*.4), (xs+d*(EX2-EX1), z0+r*(n-.6))
            for y in (y0-.02, y1+.02): g.bar((p0[0], y, p0[1]-.02), (p1[0], y, p1[1]-.02), .05, gr, h=.26, caps=True)
            q0, q1 = (xs, z0+r), (xs+d*(EX2-EX1), z0+r*n)
            for y in ((y0-.02, y1+.02) if lane == 0 else (y1+.02,)): railing(g, L, [(q0[0], y, q0[1]), (q1[0], y, q1[1])], 1.02, 1.65, 'green', .24, .02, .05)
            if d > 0: col.ramp(EX1, EX2, EYM-.02, EY1, z0, z0+h/2, axis='x', base=z0-.05 if f else 0)
            else: col.tris([[(EX2, EY0, zm), (EX2, EYM+.02, zm), (EX1, EYM+.02, zb)], [(EX2, EY0, zm), (EX1, EYM+.02, zb), (EX1, EY0, zb)], [(EX2, EY0, zm-.05), (EX1, EY0, zb-.05), (EX1, EYM+.02, zb-.05)], [(EX2, EY0, zm-.05), (EX1, EYM+.02, zb-.05), (EX2, EYM+.02, zm-.05)]])
            yy = (y0+y1)/2
        for x0, x1, z in ((EX2, EX3, zm), (EX0, EX1, zb)):
            g.box((x0, EY0, z-.05), (x1, EY1, z), sl, bevel=.01); [g.bar((x0, y, z-.16), (x1, y, z-.16), .06, gr, h=.22, caps=True) for y in (EY0+.05, EYM, EY1-.03)]; [g.bar((x, EY0, z-.16), (x, EY1, z-.16), .06, gr, h=.22, caps=True) for x in (x0+.03, x1-.03)]; col.box((x0-(.0 if x0 == EX0 else .02), EY0-(.2 if x0 == EX0 else 0), z-.06), (x1+(.02 if x0 == EX0 else 0), EY1, z), bottom=True)
            if x0 == EX2: rl = [(EX2+.045, EY1, z), (EX3, EY1, z), (EX3, EY0+.05, z), (EX2+.045, EY0+.05, z)]
            else: rl = [(EX1-.045, EY1, z), (EX0, EY1, z), (EX0, EY0+.05, z)]
            railing(g, L, rl, 1.05, 1.7, 'green', .24, .02, .05); [col.wall(a, b, 1.6, z=z-.05, t=.1) for a, b in zip(rl, rl[1:])]
        # 梯段两边的碰撞墙：外侧、中缝、内侧，斜着跟梯段走
        for y, z0, z1, xa, xb in ((EY1, za, zm, EX1, EX2), (EYM, za, zm, EX1, EX2), (EYM, zb, zm, EX1, EX2), (EY0, zb, zm, EX1, EX2)):
            for s in (-1, 1): q = [(xa, y+s*.05, z0-.1), (xb, y+s*.05, z1-.1), (xb, y+s*.05, z1+1.3), (xa, y+s*.05, z0+1.3)]; col.quad(*(q if s < 0 else q[::-1]))
            col.quad((xa, y-.05, z0+1.3), (xb, y-.05, z1+1.3), (xb, y+.05, z1+1.3), (xa, y+.05, z0+1.3))
    # 顶层还要一圈栏杆把下行的梯口围住
    rl = [(EX1, EYM, R), (EX1, EY1, R)]; railing(g, L, rl, 1.05, 1.7, 'green', .24, .02, .05); col.wall(*rl, 1.6, z=R, t=.1)
    w = Geo(up=1); w.box((-.55, -.2, 0), (.55, .2, .05), L.c('green_d'), bevel=.012, skip='z'); picture(w, L.g('exit'), 0, 0, .054, 1.0, .33, b=.99); g.add(w, wall(((EX0+EX1)/2, EY1-.002, FL[1]-.36), (0, 1))); lay.spot('escape', 'look', '逃生梯', (-45.4, 60.6), 120)


def ends(g, col, L, rng, lay):
    """东西山墙：东面一层是美术部的墙绘。"""
    tr = L.t('plain', 3); ym = (Y0+Y1)/2
    for s in (-1, 1):
        w = Geo(up=1); W = (Y1-Y0)/2; u = 1 if s > 0 else -1             # 墙面 x：东墙朝北为正，西墙朝南为正
        for f, z in enumerate(FL):
            z1 = (FL+(R,))[f+1]
            if f == 0: cell(w, -W, W, 0, z1, L.conc); continue
            for a, b, c in ((-W, 0, -3.9), (0, W, 3.9)):
                cell(w, a, b, z, z1, L.conc, (c, .8, z+.98, z+2.5)); w.add(window(L, ('corr0', 'class4', 'frost', 'class1')[(f+int(c > 0)) % 4], 1.6, 1.52, 2, .4, .2, False), shift(c, z+.98), b=float(rng.random()))
        for x in (-W+.31, W-.31): w.box((x-.31, 0, 0), (x+.31, R, .22), L.conc, bevel=.035, skip='zyY')
        if s > 0: w.box((-5.0, .52, 0), (5.0, 3.62, .05), L.c('white'), bevel=.015, skip='z'); picture(w, L.p('mural'), 0, 2.07, .054, 9.6, 2.9)
        else: ivy(w, L, rng, -6.4, -3.2, 3.5, 4, .38, .60); ivy(w, L, rng, 4.6, 6.2, 2.4, 2, .36, .54); w.add(ac_unit(L), shift(.4, .5, .02)); picture(w, L.p('meter'), 1.6, 1.6, .10, .4, .5); w.box((1.33, 1.25, 0), (1.87, 1.95, .095), L.c('alu_d'), bevel=.01, skip='z')
        for x in (-.35, .35) if s > 0 else (-.35,): downpipe(w, L, x*17, 3.9 if s > 0 else .1, R-.4, .1, 'alu_d')
        g.add(w, wall((s*X, ym, 0), (s, 0)))
    lay.spot('mural', 'photo', '共生墙绘', (X+4.6, ym-1.0), 270); lay.stand((X+4.0, ym+2.6), 250, 'chat', 'student'); lay.stand((X+3.6, ym+3.7), 200, 'chat', 'student'); lay.prop('bench_wood', X+6.4, ym+4.6, 270)


def bands(g, L):
    """整栋楼一圈的勒脚、层间挑板、屋檐。"""
    q = lambda z: [(x, y, z) for x, y in OUT]; tr = L.t('plain', 3); co = L.conc
    for p in ([(SX0, Y1), (-X, Y1), (-X, Y0), (-33.4, Y0)], [(-30.6, Y0), (-CX, Y0), (-CX, YF)], [(CX, YF), (CX, Y0), (X, Y0), (X, Y1), (SX1, Y1)]): g.sweep([(*k, 0) for k in p], (0, 0, 1), [(.07, 0), (.07, .38), (0, .44)], L.t('plinth', 3), caps=True)
    for z in FL[1:]: g.sweep(q(z), (0, 0, 1), [(0, -.16), (.70, -.13), (.74, -.10), (.74, .05), (.70, .085), (0, .10)], tr, closed=True); g.sweep(q(z), (0, 0, 1), [(.60, -.136), (.60, -.150), (.64, -.150), (.64, -.133)], tr, closed=True)
    g.sweep(q(R-.42), (0, 0, 1), [(0, 0), (.50, .10), (.86, .16), (.90, .20), (.90, .42), (.90, .62), (.86, .66), (-.03, .66)], co, closed=True); g.quad((-CX, YF, R+.238), (CX, YF, R+.238), (CX, Y0+.02, R+.238), (-CX, Y0+.02, R+.238), L.deck); g.sweep(q(R), (0, 0, 1), [(.90, .02), (.93, .02), (.93, .12), (.90, .12)], L.c('sky_d'), closed=True)


def build(g, col, L, rng, A, lay):
    lamps = lay.d['lamps']; ls = []
    south(g, col, L, rng, ls, lay); center(g, col, L, rng, ls, lay); north(g, col, L, rng, ls, lay); ends(g, col, L, rng, lay); bands(g, L)
    for l in ls: lay.lamp(l['pos'], l['color'], l['range'], l['kind'])
    # 碰撞：玄关凹进去的部分留空
    col.box((-X, Y0, 0), (-5.95, Y1, R)); col.box((5.95, Y0, 0), (X, Y1, R)); col.box((-5.95, 46.5, 0), (5.95, Y1, R)); col.box((-CX, YF, 0), (-5.95, Y0, R)); col.box((5.95, YF, 0), (CX, Y0, R)); col.box((-5.95, YF, 3.35), (5.95, 46.5, R), bottom=True); col.box((-8.6, 36.9, 3.4), (8.6, YF, 3.9), bottom=True)
