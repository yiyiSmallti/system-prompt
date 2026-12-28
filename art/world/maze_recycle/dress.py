"""墙面装修：每段墙从人看过去的左端铺到右端。模块局部坐标 x 沿墙 0..L，y 进墙 0..1，z 从地面向上。"""
import math, random, zlib
import numpy as np
from geo import *
from kit import *
import plan as PL

def rg(*k): return random.Random(zlib.crc32(repr(k).encode()))
def spans(r, L, lo, hi):
    n = max(1, int(round(L/((lo+hi)/2)))); w = [r.uniform(lo, hi) for _ in range(n)]; k = L/sum(w); s = 0; out = []
    for q in w: out.append((s, q*k)); s += q*k
    return out

# ───────────────────────── 一区 ─────────────────────────
ALT = {0: [6, 7], 1: [5, 4], 2: [6, 1], 3: [7, 1], 4: [0, 2], 5: [1, 4], 6: [2, 0], 7: [0, 3]}
def hue_at(x, y):
    """分拣场按颜色分堆，走到哪条巷子一眼能认。"""
    if x > -13: return 4 if y < 14 else 1
    if y < 8.6: return 5 if x < -36 else 0
    if x < -61: return 6
    if y < 16.4: return 0 if x > -37 else 5
    if x < -43: return 6 if y > 24 else 3
    if y < 24.5: return 3
    if x > -29: return 1 if y < 32 else 2
    return 2

def bale_wall(r, L, H, hue, rich=1.0):
    rows = max(2, int(round(H/2.35))); hs = [r.uniform(.88, 1.12) for _ in range(rows)]; k = H/sum(hs); z = 0; q = []
    for i, h in enumerate(hs):
        h *= k
        for s, w in spans(r, L, 1.9, 2.9):
            hu = hue if r.random() < .8 else r.choice(ALT[hue]); dy = .02+.13*i+r.uniform(0, .11); top = i == rows-1; hh = h-.02+(r.uniform(-.22, .3) if top else 0)
            q.append(bale(r, w-.05, .97-dy, hh, hu, prot=(.85, .55, .3)[min(i, 2)]*rich, strap=.5, lo=i > 1, back=i > 1, bot=i > 1).at(s+w/2, dy, z, r.uniform(-1.5, 1.5)))
            if top and r.random() < .3: q.append(heap(r, r.randint(2, 4), w*.62, .2, .35, (.5, .8)).at(s+w/2, dy+.44, z+hh))
        z += h
    return join(q)

def metal_bay(r, w, H, sg=None, lamp=True):
    h1 = 2.45; sh = r.random(); q = [box(w, .72, h1, T('metal', sh), P('teal5'), b=.05, skip='dk').at(w/2, .22), box(w-.12, .6, H-h1-.3, T('corr', sh), P('teal5'), b=.04, skip='dk').at(w/2, .36, h1)]
    q += [box(w, .92, .32, P('teal2'), P('teal5'), b=.05, skip='k').at(w/2, .02, H-.32), box(w, .8, .26, T('hazard', sh), P('amber'), b=.04, skip='dk').at(w/2, .12)]
    if sg:
        sw = min(w-.7, 2.7); q.append(sign(sg, sw, r.random()).at(w/2, .16, 2.35))
    elif r.random() < .6:
        for x in (w*.3, w*.3+.32): q.append(pipe(elbow([(x, .12, H-.3), (x, .12, 1.2), (x, .5, .9)], .25, 3), .1, r.choice(['pipeR', 'pipeT', 'pipeC']), 7, 0, False))
        q.append(box(.7, .22, .95, P('rust2'), P('rust3'), b=.04, skip='k').at(w*.72, .06, 1.0)); q.append(box(.36, .03, .1, G('glowG'), b=0, skip='k').at(w*.72, .04, 1.65))
    if lamp: q.append(lamp_cage('glowO').at(w*.5, .0, H-.86))
    return join(q)

DLG = ['dlg_del', 'dlg_disk', 'dlg_hang', 'dlg_undo', 'dlg_link', 'dlg_404']
def window_bay(r, w, H, names=None):
    """叠在一起关不掉的弹窗。"""
    q = [quad([(0, .85, 0), (w, .85, 0), (w, .85, H), (0, .85, H)], P('teal1')), box(w, .9, .3, P('teal2'), P('teal5'), b=.05, skip='k').at(w/2, .04, H-.3), box(w, .75, .34, P('slate2'), P('slate4'), b=.05, skip='dk').at(w/2, .1)]
    n = max(4, int(w*1.5)); lay = [.62, .46, .30, .12]
    for i in range(n):
        y = lay[min(3, i*4//n)]; big = r.uniform(1.5, 2.1) if i < n*.5 else r.uniform(1.7, 2.3); big = min(big, w-.3); h = big*.594 if names or r.random() < .55 else big*.72
        sk = S(r.choice(names or DLG)) if abs(h-big*.594) < 1e-6 else J(f'win{r.randrange(4)}'); x = big/2+(w-big)*((i*.618+r.random()*.2) % 1); z = .5+(H-1.6-h)*((i*.38+.12+r.random()*.15) % 1)
        q += [panel(sk, big, h, .11, 'slate2', .025, False, r.random()).at(x, y, z, r.uniform(-3, 3), 0, r.uniform(-7, 7)), box(.14, .86-y-.02, .14, P('teal0'), b=0, skip='fk').at(x, y+.02, z+h*.5)]
    return join(q)

def desktop_bay(r, w, H):
    """没人用的电脑桌面：一格一格的旧图标。"""
    bg, e = r.choice([('sky', 'skyL'), ('violet', 'violetL'), ('grn1', 'grn3'), ('pink', 'pinkL')]); q = [box(w, .5, H-.5, P(bg), P(e), b=.05, skip='dk').at(w/2, .45, .3), box(w, .95, .32, P('slate1'), P('slate3'), b=.05, skip='dk'), box(w, .9, .26, P('slate1'), P('slate3'), b=.05, skip='k').at(w/2, .04, H-.26)]
    q[1] = q[1].at(w/2); nx = max(2, int((w-.3)/1.15)); nz = int((H-.8)/1.15); nm = list(tex.ICON); r.shuffle(nm)
    for i in range(nx):
        for j in range(nz):
            if r.random() < .12: continue
            s = r.uniform(.72, .84); q.append(icon3(nm[(i*nz+j) % len(nm)], s, .24, back=False).at(w*(i+.5)/nx, .45, .75+(H-1.1)*(j+.42)/nz, 0, 0, r.uniform(-9, 9) if r.random() < .3 else 0))
    return join(q)

def strata(r, L, H, seed=0, tabs=.42):
    """文件夹山：一层层压出来的地层。"""
    q = []; z = 0; i = 0; kk = [0, 0, 1, 2, 0, 3, 0, 4, 1, 0, 5, 2, 6, 7]; ph = r.uniform(0, 6); fd = lambda s: .20+.15*math.sin(s*.55+ph+i*1.3)
    while z < H-.35:
        t = r.choice([.55, .68, .8, .95, 1.1]) if z < 3.4 else r.choice([.85, 1.0, 1.15, 1.3]); t = min(t, H-z); t = t if H-z-t > .3 else H-z; base = r.choice(kk)
        q.append(quad([(0, .62, z), (L, .62, z), (L, .62, z+t), (0, .62, z+t)], P('cream0')))     # 垛缝后面垫一层旧纸色
        sp = spans(r, L, 2.7, 4.6); ds = [fd(s+w/2)+r.uniform(-.05, .08) for s, w in sp]
        for n_, (s, w) in enumerate(sp):
            dy = ds[n_]; sd = ''.join(c for c, m_ in (('l', n_-1), ('r', n_+1)) if m_ < 0 or m_ >= len(sp) or ds[m_] > dy+.02); k = base if r.random() < .72 else r.choice(kk)
            q.append(folder(r, w-.03, 1.0-dy, t-.015, r.randrange(24) if r.random() < tabs and t > .55 else None, k, True, sd, z > 0, ('l' if z < 1.6 else '')+('u' if z+t > 1.5 else '')).at(s+w/2, dy, z, r.uniform(-1.6, 1.6)))
            if r.random() < .10: q.append(box(.62, .5, .02, B(f'page{r.randrange(6)}'), P('cream4'), b=0, skip='').at(s+w*r.uniform(.2, .8), dy-.24, z+t*.5, r.uniform(-15, 15), r.uniform(4, 14)))
        z += t; i += 1
    return join(q)

def crest(r, L, H):
    """文件夹山顶上立着、斜着的大文件夹，打破天际线。"""
    q = []; s = r.uniform(.3, 2.0)
    while s < L-1.6:
        k = r.random(); w = r.uniform(1.5, 2.4)
        if k < .45: q.append(big_folder(r.choice([0, 0, 1, 2, 3]), w, .22).at(s+w/2, .74, H-.10, r.uniform(-12, 12), r.uniform(-14, -4), r.uniform(-6, 6)))
        elif k < .8: q += [folder(r, w, .8, .42, r.randrange(24), None).at(s+w/2, .15, H+.42*j, r.uniform(-9, 9)) for j in range(r.randint(1, 2))]
        s += w+r.uniform(1.6, 4.6)
    return join(q)

# ───────────────────────── 二区 ─────────────────────────
def culvert(r, R=.95, flow=True, h=1.5):
    n = 16                                                    # 要是 4 的倍数，圆环和筒身的分段才对得齐
    q = [tube([(0, .34, 0), (0, -.10, 0)], R*1.2, n, P('teal4'), smooth=False), tube([(0, .30, 0), (0, -.10, 0)], R*.96, n, P('teal2'), smooth=False)]; q[1].f = q[1].f[:, ::-1]; q[1].uv = q[1].uv[:, ::-1]
    q += [disc(R*1.2, 0, n, P('teal5'), r0=R*.96).at(rx=90).at(0, -.10), disc(R*.97, 0, n, P('black')).at(rx=90).at(0, .28)]+[box(.16, .10, .16, P('rust2'), b=0, base=False, skip='k').at(0, -.12, R*1.08).at(ry=a) for a in range(22, 382, 45)]
    q += [box(.09, .09, 2*math.sqrt(max(.01, (R*.95)**2-x*x)), P('steel'), P('steelL'), b=0, base=False, skip='ud').at(x, .06, 0) for x in np.linspace(-R*.62, R*.62, 4)]; q = [join(q).at(0, 0, h)]
    if flow:
        p = [(-R*.42, -.02, h-R*.82), (R*.42, -.02, h-R*.82)]; y = [-.02, -.16, -.2, -.24]; z = [h-R*.80, h-R*1.0, (h-R)*.45, .02]; w = [R*.42, R*.40, R*.46, R*.62]
        for i in range(3): q.append(quad([(-w[i+1], y[i+1], z[i+1]), (w[i+1], y[i+1], z[i+1]), (w[i], y[i], z[i]), (-w[i], y[i], z[i])], P('grn2' if i else 'grn3'), smooth=True))
        q.append(disc(R*.95, 0, 10, P('grn2')).at(0, -.45, .02, s=(1, .6, 1)))
    return join(q)

def ladder(H, w=.6): return join([box(.07, .07, H, P('rust1'), P('rust3'), b=0, skip='d').at(x, 0) for x in (-w/2, w/2)]+[box(w, .05, .05, P('rust2'), b=0, skip='lrd').at(0, .01, z) for z in np.arange(.35, H-.1, .36)])

def fan(r, R=.92):
    """墙上的大排风扇，早就不转了。圆心在原点。"""
    n = 16; q = [tube([(0, .34, 0), (0, -.06, 0)], R*1.18, n, P('teal3'), smooth=False), tube([(0, .34, 0), (0, -.06, 0)], R, n, P('teal1'), smooth=False), disc(R*1.18, 0, n, P('teal5'), r0=R).at(rx=90).at(0, -.06), disc(R*1.01, 0, n, P('black')).at(rx=90).at(0, .29), tube([(0, .30, 0), (0, .02, 0)], .2, 8, P('rust2'), cap=True, capskin=P('rust3'))]
    q[1].f = q[1].f[:, ::-1]; q[1].uv = q[1].uv[:, ::-1]; ph = r.uniform(0, 72)
    q += [quad([(-.13, .10, .14), (.17, .24, .14), (.34, .26, R*.93), (-.20, .08, R*.93)], P('steel' if k else 'steelL')).at(ry=ph+72*k) for k in range(5)]
    q += [box(2*R+.1, .04, .055, P('teal5'), b=0, base=False, skip='klr').at(0, -.05, 0).at(ry=a) for a in (20, 80, 140)]; return join(q)

def gauges(r):
    """仪表箱：三只表盘各指各的。"""
    q = [box(1.7, .22, 1.02, P('cream2'), P('cream4'), b=.05, skip='k'), box(1.86, .3, .12, P('rust2'), P('rust3'), b=.03, skip='k').at(0, -.04, 1.02)]
    for k in range(3):
        x = (k-1)*.52; a = r.uniform(-120, 120); q += [disc(.225, 0, 10, P('slate0')).at(rx=90).at(x, -.012, .64), disc(.19, 0, 10, P('white')).at(rx=90).at(x, -.02, .64), box(.035, .012, .17, P('coral'), b=0, skip='kd').at(ry=a).at(x, -.036, .64), box(.10, .03, .10, G(r.choice(['glowG', 'glowO', 'glowR'])), b=0, skip='k').at(x, -.03, .16)]
    return join(q+[pipe([(-.55, .12, -.95), (-.55, .12, 0)], .07, 'pipeC', 6, 0, False), pipe([(.5, .12, -.95), (.5, .12, 0)], .07, 'pipeR', 6, 0, False)])

def short_chain(r, n, L=.42, broken=True):
    """从原点往下挂的一小截链子。"""
    return chain((0, 0, 0), (r.uniform(-.05, .05), 0, -n*(L-.09)-.02), 0, L, .26, .045, P('steel'), 4, broken, 2)

def hung_sign(r, name, w):
    """断了一根链子的灯箱：一头还挂着，一头垂下来。原点在横梁中点。"""
    s = r.choice([-1, 1]); t = r.uniform(6, 12)*s; R_ = A['screen'][name]; h = w*(R_[3]-R_[1])/(R_[2]-R_[0])+.16; q = [box(w+.7, .2, .14, P('teal2'), P('teal5'), b=.03, skip='k').at(0, -.02)]
    x0 = -s*(w/2-.15); L = 2*.33-.03; q += [short_chain(r, 2, broken=False).at(x0, .02, 0), sign(name, w, r.random(), .1, light=False).at(-x0, 0, -h).at(ry=t).at(x0, .02, -L)]
    q.append(short_chain(r, 3).at(-x0, .02, 0)); return join(q)

def drip(r, x, z, len_=.5):
    w = r.uniform(.06, .11); return join([quad([(x-w*.35, -.44, z-len_), (x+w*.35, -.44, z-len_), (x+w, -.42, z), (x-w, -.42, z)], P('grn2')), disc(r.uniform(.22, .38), 0, 8, P('grn2')).at(x, -.42, .015, r.uniform(0, 90), s=(1.3, .8, 1))])

def z2_mini(r, av, H):
    """窄开间的小件：立管、配电盒、爬梯、告示。原点在开间中线、墙脚。"""
    k = r.choice(['riser', 'box', 'riser', 'note', 'ladder' if av > 1.0 else 'box', 'riser']); q = []
    if k == 'riser':
        n = 2 if av < 1.25 else 3; c = r.randrange(3)
        q += [pipe([(((i-(n-1)/2)*.36), .15, .40), ((i-(n-1)/2)*.36, .15, H-.15)], (.12, .085, .14)[i], ('pipeR', 'pipeC', 'pipeT')[(i+c) % 3], 7, 0, False) for i in range(n)]+[box(n*.36+.16, .16, .11, P('teal5'), P('teal6'), b=.02, skip='k').at(0, -.03, z) for z in np.arange(1.1, H-.6, 1.7)]
        if r.random() < .6: q.append(wheel(.24).at((c % n-(n-1)/2)*.36, -.17, 1.55))
    elif k == 'box': q += [box(.72, .24, .95, P('cream2'), P('cream4'), b=.05, skip='k').at(0, .10, 1.15), quad([(-.26, .095, 1.62), (.26, .095, 1.62), (.26, .095, 1.98), (-.26, .095, 1.98)], D('tally')), box(.12, .03, .12, G(r.choice(['glowG', 'glowR', 'glowO'])), b=0, skip='k').at(-.18, .08, 1.32), box(.12, .03, .12, G('glowG'), b=0, skip='k').at(.06, .08, 1.32), pipe([(-.18, .22, 2.08), (-.18, .22, H-.15)], .06, 'pipeC', 6, 0, False), pipe([(.16, .22, .42), (.16, .22, 1.16)], .06, 'pipeR', 6, 0, False)]
    elif k == 'ladder': q += [ladder(H-.1, min(.6, av-.3)).at(0, .14)]
    else: q += [sign(r.choice(['dlg_link', 'dlg_404', 'dlg_disk', 'dlg_undo']), min(av, 1.7), r.random(), light=False).at(0, .22, 1.35, 0, 0, r.uniform(-6, 6)), lamp_cage('glowG').at(0, .18, 2.75)]
    return join(q)

Z2 = ['culvert', 'hung', 'valve', 'fan', 'dlg', 'gauge', 'hung', 'vent', 'valve', 'culvert', 'dlg', 'ladder', 'fan', 'hung', 'vent']
def z2_wall(r, L, H, feats=True, big=None, e=0.0):
    """混凝土墙：脚线、壁柱、压顶、管排。墙面本身是墙芯。"""
    q = [box(L, .36, .44, P('teal2'), P('teal4'), b=.07, skip='dk').at(L/2, -.02), box(L+.04, .66, .30, P('teal3'), P('teal6'), b=.06, skip='k').at(L/2, -.12, H-.18)]
    n = max(1, int(round(L/5.4))); bay = L/n; big = (r.random() < .62) if big is None else big; tone = r.choice(['pipeR', 'pipeR', 'pipeT', 'pipeC']); deck_ = r.randrange(len(Z2))
    xs = [min(L-.34-e, max(.34+e, i*bay)) for i in range(n+1)] if L > 1.6 else [L/2]
    q += [box(.62, .36, H-.55, P('teal3'), P('teal5'), b=.06, skip='dku').at(x, -.02, .4) for x in xs]
    if L > 3.2 and H > 3.8:
        if big:
            q += [pipe([(0, -.30, 3.62), (L, -.30, 3.62)], .33, tone, 9, 5.4, False), pipe([(0, .12, 4.18), (L, .12, 4.18)], .15, 'pipeC' if tone != 'pipeC' else 'pipeT', 6, 0, False)]
            q += [box(.24, .7, .16, P('teal1'), P('teal4'), b=.03, skip='k').at(x, -.62, 3.14) for x in xs]
            for _ in range(int(L/7+r.random())): q.append(drip(r, r.uniform(.6, L-.6), 3.36, r.uniform(.3, .8)))
        else: q += [pipe([(0, .14, z), (L, .14, z)], rr, t, 7, 0, False) for z, rr, t in ((3.5, .16, tone), (3.92, .12, 'pipeT'), (3.2, .10, 'pipeC'))]
        q += [lamp_cage(r.choice(['glowO', 'glowG', 'glowO'])).at(x, -.22, 2.45) for k, x in enumerate(xs) if (k+deck_) % 2 == 0]
    if feats and L > 3.4 and H > 3.6:
        for i in range(n):
            x = (i+.5)*bay; k = Z2[(deck_+i) % len(Z2)]; av = bay-.9
            if av < 1.9:
                if av > .7: q.append(z2_mini(r, av, H))
                continue
            if k == 'culvert': q.append(culvert(r, .82, r.random() < .8, 1.35).at(x, .02, 0))
            elif k == 'hung': q.append(hung_sign(r, r.choice(['url0', 'url1', 'url2', 'dlg_link', 'dlg_404', 'dlg_link']), min(av-.7, 2.5)).at(x, .10, 3.0)); q.append(quad([(x-.62, .30, .62), (x+.62, .30, .62), (x+.62, .30, 1.12), (x-.62, .30, 1.12)], D('stamp')))
            elif k == 'dlg': q.append(sign(r.choice(['dlg_link', 'dlg_404', 'dlg_disk', 'dlg_hang']), min(av, 2.3), r.random(), light=False).at(x, .20, 1.25, 0, 0, r.uniform(-5, 5)))
            elif k == 'fan': q.append(fan(r).at(x, .0, 1.72))
            elif k == 'gauge': q.append(gauges(r).at(x-.2, .12, 1.3)); q.append(quad([(x+.95, .30, 1.1), (x+1.75, .30, 1.1), (x+1.75, .30, 1.8), (x+.95, .30, 1.8)], D('tally'))) if av > 3.6 else None
            elif k == 'valve':
                q += [pipe(elbow([(x-.5, .10, 3.4), (x-.5, .10, .95), (x-.5, .4, .7)], .2, 3), .15, 'pipeT', 8, 0, False), pipe(elbow([(x+.25, .10, 3.4), (x+.25, .10, 1.7), (x-.5, .10, 1.7)], .25, 3), .11, 'pipeC', 7, 0, False), wheel(.34).at(x-.5, -.16, 2.3), box(.5, .16, .66, P('cream2'), P('cream4'), b=.04, skip='k').at(x+.75, .16, 1.0), box(.34, .03, .12, G('glowG'), b=0, skip='k').at(x+.75, .14, 1.42)]
            elif k == 'ladder': q.append(ladder(H-.1).at(x, .12)); q.append(lamp_cage('glowG').at(x+.9, .16, 2.35))
            else: q.append(box(1.7, .12, 1.2, P('teal2'), P('teal5'), b=.04, skip='k').at(x, .22, 1.2)); q += [box(1.5, .05, .07, P('teal0'), b=0, skip='kud').at(x, .19, 1.34+.16*j) for j in range(6)]; q.append(lamp_cage('glowG').at(x, .14, 2.3))
            if r.random() < .34 and k != 'culvert': q.append(heap(r, r.randint(2, 4), 1.1, .16, .3, (.42, .72), ['link', 'photo', 'doc', 'mail', 'cry', 'brk', 'ques', 'cloud', 'heart', 'chat']).at(x+r.choice([-1, 1])*bay*.27, .04, .02))
    elif feats and L > 1.0 and H > 3.0: q.append(z2_mini(r, L-.7 if L > 1.6 else L-.2, H).at(L/2 if L <= 1.6 or n > 1 else L*.5, .02 if L > 1.6 else -.34)) if L > 1.7 else None
    return join(q)

# ───────────────────────── 三区 ─────────────────────────
def mainframe_row(r, L, H, tone='t', mix=.16):
    q = []; h1 = 2.55; h2 = H-h1-.12
    for t, (z, h) in enumerate(((0, h1), (h1+.02, h2))):
        for s, w in spans(r, L, 1.62, 2.05):
            c = tone if r.random() > mix else r.choice('tco'); dy = .05+.12*t+r.uniform(0, .05); k = r.choice('rrpdd' if t else 'rrppd'); q.append(mainframe(k, c, w-.05, h-.02-(r.uniform(0, .25) if t else 0), .9-dy, fine=r.random() < (.12 if t else .42)).at(s+w/2, dy, z))
    q.append(box(L, .9, .12, P('teal1'), b=0, skip='dklru').at(L/2, .0)); return join(q)

def rack_bay(r, w, H, col='glowG'):
    n = max(1, int(round(w/1.15))); q = [quad([(0, .5, 0), (w, .5, 0), (w, .5, H-.3), (0, .5, H-.3)], P('teal0')), box(w, .95, .3, P('teal2'), P('teal5'), b=.05, skip='k').at(w/2, .02, H-.3), box(w, .9, .2, P('teal1'), P('teal4'), b=.04, skip='dk').at(w/2, .06)]; m = int(round((H-.55)/1.0)); hh = (H-.52)/m; ww = w/n
    for i in range(n):
        for j in range(m): q.append(quad([(i*ww+.07, .20, .2+j*hh), ((i+1)*ww-.07, .20, .2+j*hh), ((i+1)*ww-.07, .20, .2+(j+1)*hh), (i*ww+.07, .20, .2+(j+1)*hh)], T('rack', r.random())))
    q += [box(.14, .5, H-.45, P('teal2'), P('teal5'), b=.03, skip='dku').at(min(w-.07, max(.07, i*ww)), .10, .16) for i in range(n+1)]
    q += [box(.05, .04, H-1.2, G(col), b=0, skip='dku').at(min(w-.07, max(.07, i*ww)), .07, .5) for i in range(n+1) if r.random() < .6]; return join(q)

def crt_wall(r, L, H, tone=None, w0=1.25, w1=1.75):
    q = [quad([(0, .93, 0), (L, .93, 0), (L, .93, H-.2), (0, .93, H-.2)], P('teal0'))]; z = 0
    while z < H-.7:
        w = r.uniform(w0, w1); w = min(w, (H-z)/.80) if H-z < 1.9 else w; h = .82*w
        if z: q.append(box(L, .84, .07, P('slate0'), P('slate3'), b=0, skip='klr').at(L/2, .12, z-.06))              # 每层一块搁板
        for s, ww in spans(r, L, w*.98, w*1.12):
            v = w*r.uniform(.92, 1.0); q.append(crt(min(v, ww-.02), r.choice(CRTS), tone if tone is not None and r.random() < .5 else r.randrange(8), r.random(), ant=(z+h*1.4 > H-.7 and r.random() < .5), deep=False, side=r.random() < .5, on=r.random() > .08, lo=True).at(s+ww/2, .08+r.uniform(0, .1), z, r.uniform(-7, 7)))
        z += h*.985
    return join(q)

def cable_fall(r, H, n=6, w=1.4):
    q = []
    for i in range(n):
        x = w*(i+.5)/n-w/2; c = r.choice(['cable0', 'cable1', 'grn1', 'rust1', 'teal2', 'coral', 'grn2']); q.append(cable([(x, .45, H-.05), (x+r.uniform(-.1, .1), .02, H-.35), (x+r.uniform(-.25, .25), .10, H*.55), (x+r.uniform(-.2, .2), .02, .8), (x+r.uniform(-.4, .4), -.08, .06)], r.uniform(.055, .095), c, 4, 6))
    return join(q+[box(w+.2, .16, .14, P('teal1'), P('teal4'), b=.03, skip='k').at(0, .02, H*.62)])

def tape_shelf(r, w, H):
    """磁带架：一格格侧放的磁带和软盘。"""
    q = [quad([(0, .8, 0), (w, .8, 0), (w, .8, H), (0, .8, H)], P('teal0'))]+[box(.14, .92, H, P('rust1'), P('rust3'), b=.03, skip='dk').at(x, .03) for x in (.07, w-.07)]; z = .1
    while z < H-.75:
        q.append(box(w-.2, .85, .1, P('rust2'), P('rust4'), b=.02, skip='k').at(w/2, .08, z)); x = .2
        while x < w-.78:
            if r.random() < .3: q.append(box(.62, .16, .62, P('slate1'), b=0, skip='dk', front=J(f'flop{r.randrange(6)}')).at(x+.31, .22, z+.1, 0, 0)); x += .68
            elif x < w-1.1 and r.random() < .8: q.append(box(.94, .2, .62, P('slate1'), b=0, skip='dk', front=J(f'tape{r.randrange(5)}')).at(x+.47, .2, z+.1)); x += 1.0
            else: x += .4
        z += .93
    q.append(box(w, .95, .2, P('rust1'), P('rust3'), b=.04, skip='k').at(w/2, .02, H-.2)); return join(q)

def phone_wall(r, L, H, w=1.24):
    n = int(L/(w*1.13)); st = L/n; h = 2*w*1.44+.14; rows = max(1, int((H-.3)/h)); q = [quad([(0, .8, 0), (L, .8, 0), (L, .8, H), (0, .8, H)], P('teal1')), box(L, .9, .25, P('pink'), P('pinkL'), b=.05, skip='dk').at(L/2, .06)]
    for j in range(rows):
        for i in range(n):
            if r.random() < .05:                             # 空格子：机主连手机一起删了
                x, z_ = (i+.5)*st, .25+j*(h+.12); a, b = x-w*.42, x+w*.42; q += [quad([(a, .78, z_+u), (b, .78, z_+u), (b, .78, z_+u+.07), (a, .78, z_+u+.07)], P('pinkL')) for u in (.12, h-.2)]+[quad([(e, .78, z_+.12), (e+.07, .78, z_+.12), (e+.07, .78, z_+h-.13), (e, .78, z_+h-.13)], P('pinkL')) for e in (a, b-.07)]
                q.append(quad([(-w*.4, 0, -w*.145), (w*.4, 0, -w*.145), (w*.4, 0, w*.145), (-w*.4, 0, w*.145)], D('stamp')).at(0, 0, 0, 0, 0, 14).at(x, .77, z_+h*.52)); continue
            q.append(flip_phone(r.randrange(6), (i*7+j*5) % 16, w, r.random(), r.uniform(2, 9)).at((i+.5)*st, .32+r.uniform(-.05, .05), .25+j*(h+.12), r.uniform(-4, 4), 0, r.uniform(-2.5, 2.5)))
        q.append(box(L, .5, .1, P('teal3'), P('teal5'), b=.02, skip='k').at(L/2, .3, .2+(j+1)*(h+.12)-.1))
    z = .25+rows*(h+.12); r2 = rg('phones2', round(L, 1)); hc = w*1.44      # 上面两层架子：合着的，和平躺着摞起来的
    if H-.3-z > 2.2:
        for i in range(n):
            if r2.random() < .07: continue
            c, e = PHC[(i*5+2) % 6]; p = [box(w, .26, hc, P(c), P(e), b=.06, skip='dk'), quad([(-w*.27, -.012, hc*.60), (w*.27, -.012, hc*.60), (w*.27, -.012, hc*.84), (-w*.27, -.012, hc*.84)], P('ink')), quad([(-w*.20, -.016, hc*.66), (w*.20, -.016, hc*.66), (w*.20, -.016, hc*.79), (-w*.20, -.016, hc*.79)], G('glowG' if r2.random() < .6 else 'glowB')), quad([(-w*.17, -.012, hc*.18), (w*.17, -.012, hc*.18), (w*.17, -.012, hc*.18+w*.34), (-w*.17, -.012, hc*.18+w*.34)], J('ic_'+r2.choice(['heart', 'star', 'smile', 'music', 'mail', 'call', 'bell', 'cry'])))]
            q.append(join(p).at((i+.5)*st, .36+r2.uniform(-.03, .05), z, r2.uniform(-5, 5), 0, r2.uniform(-3, 3)))
        z += hc+.12; q.append(box(L, .5, .1, P('teal3'), P('teal5'), b=.02, skip='k').at(L/2, .3, z-.1)); m = int(L/(hc*1.12)); sm = L/m
        for i in range(m):
            for j in range(r2.randint(2, 3)):
                if (j+1)*.27 > H-.3-z: break
                c, e = PHC[r2.randrange(6)]; q.append(box(hc, .6, .26, P(c), P(e), b=.06, skip='k').at((i+.5)*sm+r2.uniform(-.08, .08), .40+r2.uniform(-.05, .05), z+j*.265, r2.uniform(-6, 6)))
    q.append(box(L, .95, .3, P('pink'), P('pinkL'), b=.06, skip='k').at(L/2, .02, H-.3)); return join(q)

def upper(r, L, z0, H):
    """压缩仓外墙高出机柜的半截：立肋、横管、压顶，中间换着放进度条、百叶、舷窗、爬梯。y=0 是墙面。"""
    q = [box(L+.3, .72, .42, P('rust2'), P('rust3'), b=.07, skip='k').at(L/2, -.46, H-.38), box(L, .34, .34, T('hazard', r.random()), P('amber'), b=0, base=False, skip='kud').at(L/2, -.34, H-.53), box(L, .40, .24, P('teal2'), P('teal5'), b=.05, skip='k').at(L/2, -.38, z0+.1)]
    n = max(1, int(round(L/4.7))); bay = L/n; lay = r.randrange(6); xs = [min(L-.24, max(.24, i*bay)) for i in range(n+1)] if L > 1.4 else [L/2]
    q += [box(.46, .5, H-z0-.5, P('teal3'), P('teal6'), b=.06, skip='dku').at(x, -.30, z0+.2) for x in xs]
    if L > 3:
        q += [pipe([(0, -.66, z0+1.15), (L, -.66, z0+1.15)], .28, 'pipeR', 10, 6.5, False), pipe([(0, -.44, z0+.62), (L, -.44, z0+.62)], .11, 'pipeC', 6, 0, False)]+[box(.2, .8, .16, P('teal1'), P('teal4'), b=.03, skip='k').at(x, -.96, z0+.72) for x in xs]
    for i in range(n):
        x = (i+.5)*bay; av = bay-.9; k = ('prog', 'port', 'vent', 'port', 'warn', 'ladder')[(i+lay) % 6]; zc = z0+1.7
        if av < 1.6: continue
        if k == 'prog': q.append(sign(f'prog{r.randrange(3)}', min(av, 3.5), r.random()).at(x, -.14, zc+.9))
        elif k == 'warn': q.append(sign('s_press', min(av, 3.0), r.random()).at(x, -.14, zc+.7))
        elif k == 'port':
            for e in ((-.95, .95) if av > 3 else (0,)): q += [tube([(0, .02, 0), (0, -.18, 0)], .72, 12, P('rust1'), smooth=False).at(x+e, 0, zc+1.3), disc(.72, 0, 12, P('rust3'), r0=.5).at(rx=90).at(x+e, -.18, zc+1.3), disc(.62, 0, 12, G('glowO')).at(rx=90).at(x+e, -.12, zc+1.3), box(1.02, .05, .07, P('rust1'), b=0, skip='klr').at(x+e, -.17, zc+1.27)]
        elif k == 'vent': q.append(box(av*.82, .2, 2.0, P('teal2'), P('teal6'), b=.05, skip='k').at(x, -.18, zc+.3)); q += [box(av*.82-.24, .08, .10, P('teal0'), P('teal4'), b=0, skip='klr').at(x, -.24, zc+.5+.24*j) for j in range(7)]
        else: q += [ladder(H-z0-1.2, .7).at(x, -.22, z0+.9), lamp_cage('glowG').at(x+1.0, -.10, zc+1.0)]
    return join(q)

# ───────────────────────── 逐段铺 ─────────────────────────
def low_wall(r, L, H, zone):
    if zone == 2: return join([box(L, .7, .22, P('teal3'), P('teal6'), b=.05, skip='').at(L/2, -.06, H-.14), box(L, .36, .3, P('teal2'), P('teal4'), b=.06, skip='dk').at(L/2, -.02), rail(L, .52, 'rust').at(0, 0, H-.42)])
    return join([box(L, .95, H, T('metal', r.random()), P('teal5'), b=.06, skip='d', top=P('teal3')).at(L/2, .02), box(L, 1.0, .16, T('hazard'), P('amber'), b=.04, skip='').at(L/2, -.02, H)])

def z1w(r, L, H, hue, out):
    """分拣场：打包垛为主，隔一段换成卷帘门、投递口、弹窗或铁皮。"""
    q = []; s = 0; last = 'bale' if r.random() < .5 else ''
    while s < L-.05:
        rem = L-s
        if last == 'bale' and rem > 3.0:
            k = r.choice(['shut', 'chute', 'metal', 'win', 'desk', 'metal']); w = min(rem, {'shut': 3.6, 'chute': 3.5, 'metal': r.uniform(2.8, 3.8), 'win': r.uniform(3.4, 4.6), 'desk': r.uniform(3.0, 4.2)}[k]); w = rem if rem-w < 1.5 and rem < 5 else w
            if k == 'shut': p = shutter(w, H, r, r.choice(['s_care', 'prog0', None])).at(w/2)
            elif k == 'chute' and H > 4.4: p = join([chute(r).at(w/2), box(w, .5, H-4.5, T('corr'), P('teal5'), b=.04, skip='dk').at(w/2, .3, 4.5) if H > 4.8 else None, *[box((w-3.4)/2+.02, .7, 4.5, T('metal', .3), P('teal5'), b=.04, skip='dk').at(x, .25) for x in ((w-3.4)/4, w-(w-3.4)/4) if w > 3.6]])
            elif k == 'win': p = window_bay(r, w, H)
            elif k == 'desk': p = desktop_bay(r, w, H)
            else: p = metal_bay(r, w, H, r.choice(['prog0', 'prog1', 'prog2', None, 'dlg_disk', 'dlg_hang']))
            last = k
        else: w = min(rem, r.uniform(4.2, 7.6)); w = rem if rem-w < 2.6 else w; p = bale_wall(r, w, H, hue); last = 'bale'
        q.append(p.at(s)); s += w
        if s < L-.6: q.append(post(H+r.uniform(.1, .5), .30, wall=True).at(s, .20))
    return join(q)

def z3(r, L, H, style, x, y):
    q = []; s = 0; i = r.randrange(3)
    while s < L-.05:
        rem = L-s; k = style[i % len(style)]; i += 1; w = min(rem, {'m': r.uniform(5.2, 7.6), 'r': r.uniform(2.6, 3.8), 'c': r.uniform(3.0, 4.4), 's': 3.3, 't': r.uniform(2.6, 3.6), 'f': 1.6, 'w': r.uniform(3.2, 4.2)}[k[0]]); w = rem if rem-w < 1.7 else w
        if k[0] == 'm': p = mainframe_row(r, w, H, k[1])
        elif k[0] == 'r': p = rack_bay(r, w, H, 'glowG' if len(k) < 2 else 'glowO')
        elif k[0] == 'c': p = crt_wall(r, w, H)
        elif k[0] == 's': p = join([shelf(r, w-.04, H, .92).at(w/2, .02)])
        elif k[0] == 't': p = tape_shelf(r, w, H)
        elif k[0] == 'w': p = window_bay(r, w, H, ['dlg_disk', 'dlg_hang', 'dlg_undo'])
        else: p = join([box(w, .7, 2.5, T('metal', r.random()), P('teal5'), b=.05, skip='dk').at(w/2, .25), box(w-.1, .62, H-2.5, T('corr', r.random()), P('teal5'), b=.04, skip='dk').at(w/2, .31, 2.5), cable_fall(r, H, 5, w-.5).at(w/2, .22)])
        q.append(p.at(s)); s += w
    return join(q)

AISLE = {'E1': ['mt', 'r', 'mc', 'f'], 'E2': ['mo', 's', 'r', 'mo'], 'E3': ['mc', 'f', 'mc', 'r'], 'E4': ['mt', 'c', 'r', 'mo'], 'T': ['c', 'mc', 'r'], 'L3': ['mc', 'r', 'mt'], 'Z': ['s', 'mt', 'r', 'w'], 'A': ['r', 'mt', 'r', 'mc'],
         'W1': ['mt', 'r', 'f', 'mo'], 'W2': ['s', 'mc', 'r', 't'], 'W3': ['t', 'mo', 't', 'r'], 'W4': ['r', 'mt', 's', 'f'], 'TR': ['r', 'f', 'mt', 'r', 'f'], 'P': ['t', 's']}
def aisle(x, y):
    if x > 61: return 'E1'
    if x > 53: return 'E2'
    if x > 45: return 'E3'
    if x > 37.2: return 'E4'
    if x > 20 and y > 125: return 'L3'
    if x > 20 and y > 97: return 'T'
    if x > 10.4: return 'Z'
    if x > -11: return 'A'
    if x > -29.4: return 'W1'
    if y > 129.4: return 'W2'
    if x < -61: return 'W3'
    if x < -53.6 and 104 < y < 114: return 'P'
    if y < 96 : return 'W4'
    return 'TR'

SKIP = [(-7.7, 10.6, -5.5, 13.2), (5.5, 10.6, 7.7, 13.2), (-3.7, -2.0, 3.7, .3),   # 窗框、返回门
        (-5.2, 39.4, -2.9, 43.1), (2.9, 39.4, 5.2, 43.1),                       # 二区门
        (-63.6, 135.2, -24.4, 137.5),                                          # 翻盖手机墙
        (-3.9, 86.6, -2.6, 89.6), (2.6, 86.6, 3.9, 89.6),                       # 近路三
        (-52.3, 23.3, -51.0, 25.0), (-46.0, 23.3, -44.8, 25.0), (12.3, 16.6, 14.1, 17.6), (12.3, 22.4, 14.1, 23.4),   # 院门、谷门
        (-28.9, 112.0, -27.1, 112.9), (-28.9, 118.1, -27.1, 119.0),             # 树门
        (-8.6, 97.2, 8.6, 104.0),                                              # 压缩仓门脸
        (20.6, 127.4, 22.6, 134.6)]                                            # 主机总闸
def free_spans(run, a, b):
    """把特别设计过的位置从墙线里抠掉。"""
    n = max(2, int((b-a)/.1)); s = np.linspace(a, b, n+1); ok = []
    for v in s:
        p = run['p0']+run['d']*v; ok.append(not any(x0 <= p[0] <= x1 and y0 <= p[1] <= y1 for x0, y0, x1, y1 in SKIP))
    out = []; i = 0
    while i <= n:
        if ok[i]:
            j = i
            while j < n and ok[j+1]: j += 1
            if s[j]-s[i] > .25: out.append((s[i], s[j]))
            i = j+1
        else: i += 1
    return out

def stagger(rs, step=.0035):
    """挨着的墙段（转角、薄墙两面、同向接头）各自错开几毫米，压顶和脚线才不会共面打架。返回每段的错开量。"""
    lv = []
    def box_(q): a, b = np.minimum(q['p0'], q['p1'])-.7, np.maximum(q['p0'], q['p1'])+.7; return (*a, *b)
    B_ = [box_(q) for q in rs]
    for i, a in enumerate(B_):
        used = {lv[j] for j in range(i) if a[0] < B_[j][2] and B_[j][0] < a[2] and a[1] < B_[j][3] and B_[j][1] < a[3]}; lv.append(next(k for k in range(40) if k not in used))
    return [k*step for k in lv]

class Locate:
    """平面定位：某点是走道、空处还是实心，实心顶多高。"""
    def __init__(self, R): self.R = R; self.T = R.V[np.array(R.F)]; self.lo, self.hi = self.T.min(1), self.T.max(1)
    def __call__(self, p):
        for t in np.nonzero(((self.lo <= p+1e-6) & (self.hi >= p-1e-6)).all(1))[0]:
            a, b, c = self.T[t]; d = (b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1]); u = ((p[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(p[1]-a[1]))/d; v = ((b[0]-a[0])*(p[1]-a[1])-(p[0]-a[0])*(b[1]-a[1]))/d
            if u >= -1e-6 and v >= -1e-6 and u+v <= 1+1e-6: k = self.R.kind(t); return k, (self.R.top[t] if k == 'solid' else height(self.R.ps[self.R.C[t]], *p))
        return 'out', 99.0

def thin_walls(run, loc, step=.1):
    """这段墙哪几截薄到装不下墙芯。返回 [(起, 止, 厚, 背后是不是空的)]。"""
    n = max(1, int(round(run['L']/step))); s = (np.arange(n)+.5)*run['L']/n; row = []
    for v in s:
        p = run['p0']+run['d']*v; t = .03
        while t < .7:
            k, y = loc(p-run['n']*t)
            if k != 'solid' or y < run['top']-.5: break
            t += .05
        if t < .7:                                           # 退回去一厘米一厘米找准边
            t -= .05
            while True:
                k, y = loc(p-run['n']*t)
                if k != 'solid' or y < run['top']-.5: break
                t += .01
        k, y = loc(p-run['n']*(t+.03)); row.append((round(t, 2), k in ('void', 'bridge', 'solid')) if t < .66 else None)
    out = []; i = 0
    while i < n:
        j = i
        while j+1 < n and row[j+1] is not None and row[i] is not None and row[j+1][1] == row[i][1]: j += 1
        if row[i] is not None and j-i >= 1: out.append((i*run['L']/n, (j+1)*run['L']/n, min(r[0] for r in row[i:j+1]), row[i][1]))
        i = j+1
    return out

def thin_plate(sc, run, s0, s1, t, open_):
    """薄墙的墙面：朝走道一面；背后是运河或矮屋顶时，再做朝外的一面、压顶和端头。"""
    from sets import wall_face
    pt = lambda s, y: run['p0']+run['d']*s-run['n']*y; y0, H = run['y0'], run['top']; f = .30 if open_ else t/2-.02; q = []
    wall_face(q, A['trim'], pt(s0, f), pt(s1, f), y0, y0, H, H, 'flat', 2, s0)
    if open_:
        k = .46; b = y0-.5; wall_face(q, A['trim'], pt(s1, k), pt(s0, k), b, b, H, H, 'flat', 2, s0); D3 = (*run['d'], 0); I3 = (-run['n'][0], -run['n'][1], 0); L = s1-s0; xs = [x for x in np.arange(.4, L-.2, 2.6)]
        q.append(join([quad([(0, k, b-H), (0, f, b-H), (0, f, 0), (0, k, 0)], P('teal3')), quad([(L, f, b-H), (L, k, b-H), (L, k, 0), (L, f, 0)], P('teal3')), quad([(0, k, b-H), (L, k, b-H), (L, f, b-H), (0, f, b-H)], P('teal1')), box(L+.1, .30, .34, P('teal3'), P('teal6'), b=.06, skip='f').at(L/2, .40, -.20), *[box(.5, .16, H-b-.3, P('teal3'), P('teal5'), b=.05, skip='fdu').at(x, .44, b-H+.1) for x in xs]]).xf(frame((*pt(s0, 0), H), D3, I3)))
    sc.add(*q)

GATES = [(-3.9, 86.6, -2.6, 89.6), (2.6, 86.6, 3.9, 89.6), (-5.2, 39.4, -2.9, 43.1), (2.9, 39.4, 5.2, 43.1), (-52.3, 23.3, -51.0, 25.0), (-46.0, 23.3, -44.8, 25.0), (12.3, 16.6, 14.1, 17.6), (12.3, 22.4, 14.1, 23.4), (-28.9, 112.0, -27.1, 112.9), (-28.9, 118.1, -27.1, 119.0)]
def gate_cheeks(sc, loc):
    """门架两旁抠出来的墙角：填一截铁皮墩子，免得看着空、走着却撞墙。"""
    for i, (x0, y0, x1, y1) in enumerate(GATES):
        g = [(x, y) for x in np.arange(x0+.05, x1, .1) for y in np.arange(y0+.05, y1, .1) if loc(np.array((x, y)))[0] == 'solid']
        if not g: continue
        a, b = np.array(g).min(0)-.05, np.array(g).max(0)+.05; w, d = b-a-.05; c = (a+b)/2; f = loc(c)[1]; h = min(5.0, f)
        if min(w, d) < .25: continue
        sc.add(join([box(w, d, 2.45, T('metal', .13*i), P('teal5'), b=.05, skip='d').at(0, -d/2), box(w-.1, d-.1, h-2.45-.3, T('corr', .21*i), P('teal5'), b=.04, skip='du').at(0, -d/2+.05, 2.45), box(w+.02, d+.02, .3, P('teal2'), P('teal5'), b=.05, skip='').at(0, -d/2-.01, h-.31)]).at(c[0], c[1], 0))

# ───────────────────────── 墙根的小东西 ─────────────────────────
def litter(r, k):
    """掉在墙根的一小撮东西。局部：y=0 是墙根，人在 -y 侧，进深不超过半米，不挡路。"""
    q = []; u = r.uniform; at_ = [0.0]
    def put(p, gap=.06): lo, hi = p.v[:, 0].min(), p.v[:, 0].max(); q.append(p.at(at_[0]-lo)); at_[0] += hi-lo+gap
    if k == 'tower':
        for i in range(r.randint(2, 3)):
            t = pctower(r.randrange(3), u(.52, .68)); put(rest(t.at(0, -u(.38, .44)).at(ry=90), 0, .01) if i and r.random() < .4 else t.at(0, -u(.34, .42), 0, u(-9, 9)))
    elif k == 'crt':
        put(crt(u(.56, .72), r.choice(CRTS), r.randrange(8), r.random(), deep=True, side=r.random() < .5, on=r.random() < .7, lo=True).at(0, -.42, 0, u(-22, 22)), .1); put(rest(keyboard(r.randrange(2), .8).at(rx=66), 0, .01).at(0, -.20, 0, u(-5, 5)))
    elif k == 'kbd':
        put(rest(keyboard(r.randrange(2), .9).at(rx=64), 0, .01).at(0, -.22, 0, u(-6, 6)), -.25); q.append(cable([(.45, -.20, .04), (.80, -.42, .02), (1.15, -.26, .02), (1.4, .04, .05)], .016, r.choice(['cream3', 'slate2']), 3, 7)); put(rest(keyboard(r.randrange(2), .86).at(0, -.40), 0, .0).at(0, 0, 0, u(-10, 10)))
    elif k == 'flop':
        for n in (r.randint(4, 7), r.randint(2, 3)): put(join([box(.36, .36, .05, P(r.choice(['slate1', 'sky', 'coral', 'mint', 'slate3', 'violet'])), b=0, skip='d', top=J(f'flop{r.randrange(6)}')).at(u(-.03, .03), -.41+u(-.03, .03), j*.05, u(-14, 14)) for j in range(n)]), .05)
        put(rest(box(.42, .42, .05, P('slate1'), b=0, skip='', top=J(f'flop{r.randrange(6)}')).at(rx=72), 0, .01).at(0, -.18, 0, u(-8, 8)))
    elif k == 'tape':
        put(join([box(.62, .40, .12, P('slate1'), P('slate3'), b=.012, skip='d', top=J(f'tape{r.randrange(5)}')).at(u(-.04, .04), -.42, j*.12, u(-9, 9)) for j in range(r.randint(1, 3))])); put(rest(box(.62, .40, .12, P('slate1'), P('slate3'), b=.012, skip='', top=J(f'tape{r.randrange(5)}')).at(rx=70), 0, .01).at(0, -.22, 0, u(-7, 7)))
    elif k == 'paper':
        for i in range(r.randint(2, 4)): put(rest(lathe([(0, 0), (.11, .06), (.09, .15), (0, .19)], 5, P(r.choice(['cream4', 'cream3', 'white'])), smooth=False).at(0, 0, 0, u(0, 360), u(-40, 40), u(-40, 40), u(.8, 1.2)), 0, .01).at(0, -u(.14, .40)), u(.0, .14))
        put(box(.32, .43, u(.05, .14), PAPER(r.random()), P('cream4'), b=0, skip='d', top=B(f'page{r.randrange(6)}')).at(0, -.45, 0, u(-14, 14)))
    elif k == 'carton':
        c, e = P('fold1'), P('fold2'); w, d, h = u(.60, .74), .40, u(.32, .42); p = [box(w, d, h, c, e, b=.015, skip='u!'), quad([(-w/2+.02, .02, h*.7), (w/2-.02, .02, h*.7), (w/2-.02, d-.02, h*.7), (-w/2+.02, d-.02, h*.7)], P('teal0')), quad([(-.15, -.006, h*.25), (.15, -.006, h*.25), (.15, -.006, h*.25+.19), (-.15, -.006, h*.25+.19)], D('stamp'))]
        p += [box(w-.03, .016, .17, c, b=0, skip='').at(0, -.004, h-.01, 0, u(30, 70)), box(d-.03, .016, .15, c, b=0, skip='').at(0, 0, 0, 0, u(20, 60)).at(rz=-90).at(-w/2, d/2, h-.01), box(d-.03, .016, .15, c, b=0, skip='').at(0, 0, 0, 0, u(20, 60)).at(rz=90).at(w/2, d/2, h-.01)]
        p += [icon3(r.choice(['heart', 'photo', 'mail', 'music', 'cry', 'star']), u(.28, .36), .08).at(x, .20, h-.04, u(-20, 20), u(-20, 8), u(-24, 24)) for x in (-w*.22, w*.2)]; put(join(p).at(0, -.44, 0, u(-8, 8)))
    elif k == 'links':
        for i in range(r.randint(3, 4)): put(rest(link(.62, .38, .055, P('steelL' if i % 2 else 'steel'), 2, 4, broken=i == 1).at(rx=90+u(-12, 12)).at(rz=u(50, 130)), 0, .015).at(0, -.24+u(-.08, .06)), -.09)
    elif k == 'drum':
        c, e = r.choice([('rust2', 'rust4'), ('teal3', 'teal6'), ('grn1', 'grn3')]); b = [P(c), P(e), P(e), P(c), P(e), P(e), P(c), P(e), P('teal1')]
        for i in range(r.randint(1, 2)):
            t = join([lathe([(.27, 0), (.27, .27), (.295, .29), (.27, .31), (.27, .56), (.295, .58), (.27, .60), (.27, .85), (.24, .87), (.23, .83)], 8, b, 22.5, 382.5), disc(.235, .83, 8, P(c), a0=22.5), quad([(-.095, -.254, .34), (.095, -.254, .34), (.095, -.254, .53), (-.095, -.254, .53)], J('ic_'+r.choice(['link', 'brk', 'ques', 'trash'])))]); put(rest(t.at(ry=90), 0, .015).at(0, -.20, 0, u(-9, 9)) if i and r.random() < .7 else t.at(0, -.18, 0, u(-20, 20)))
    elif k == 'wheel': R_ = u(.28, .36); c = P(r.choice(['coral', 'rust3', 'grn2'])); put(rest(join([tube([(R_*math.cos(t*math.pi/4), 0, R_*math.sin(t*math.pi/4)) for t in range(8)], .045, 4, c, closed=True), tube([(0, .05, 0), (0, -.07, 0)], .07, 6, P('steel'), cap=True)]+[box(.045, .03, R_*1.9, c, b=0, base=False, skip='ud!').at(ry=q_) for q_ in (0, 60, 120)]).at(rx=-18), 0, .01).at(0, -.24, 0, u(-10, 10))); put(rest(link(.62, .38, .055, P('steelL'), 2, 4, broken=True).at(rx=90).at(rz=u(20, 70)), 0, .015).at(0, -.26))
    elif k == 'pipe':
        for i in range(r.randint(1, 2)): x = u(.8, 1.3); put(rest(pipe([(0, 0, 0), (x, 0, 0)], u(.12, .16), r.choice(['pipeR', 'pipeT', 'pipeC']), 8, x), 0, .015).at(0, -.24, 0, u(-7, 7)), .1)
    p = join(q); return p.at(-(p.v[:, 0].min()+p.v[:, 0].max())/2)

def crossing(r, W):
    """横穿走道的压线槽：高 5 厘米，两头各拖着几根线钻进机柜。"""
    h = .052; q = [quad([(.15, -W, h), (.15, 0, h), (-.15, 0, h), (-.15, -W, h)], T('hazard', r.random())), quad([(.33, -W, 0), (.33, 0, 0), (.15, 0, h), (.15, -W, h)], P('slate1')), quad([(-.33, 0, 0), (-.33, -W, 0), (-.15, -W, h), (-.15, 0, h)], P('slate2'))]
    for i in range(1, int(W/1.1)+1): y = -i*W/(int(W/1.1)+1); q += [quad([(s*.33, y-.012, .002), (s*.33, y+.012, .002), (s*.15, y+.012, h+.002), (s*.15, y-.012, h+.002)][::s], P('ink')) for s in (-1, 1)]
    for e, sg in ((-.30, 1), (-W+.30, -1)):
        for s, x in ((-1, r.uniform(.8, 1.0)), (1, r.uniform(.8, 1.1))): q.append(cable([(s*.26, e, .035), (s*x*.55, e+sg*r.uniform(-.12, .06), .035), (s*x*.85, e+sg*.12, .035), (s*x, e+sg*.42, .10)], .034, r.choice(['cable0', 'grn2', 'coral', 'sky', 'rust2']), 4, 7))
    return join(q)

def clutter(sc):
    """二区、三区的走道地面：墙根隔几米一撮小东西，长巷子再加绕着它们走的线缆和压线槽。
    最后才摆：先看地上有没有别的零件，压到了就往旁边挪，挪不开就不放。让开宝箱、开关、字条和道具。"""
    import layout as LY
    R = Region(patches(0)); loc = Locate(R); busy = [(*n['at'], n['y'], 1.3) for n in LY.NOTES]+[(x, y, z, 1.7) for _, x, y, z, _ in LY.PROPS]+[(*c[2], PL.N[c[1]][2], 1.7) for c in PL.CHESTS]+[(*s['at'], PL.N[s['node']][2], 1.9) for s in PL.SWITCH]+[(*b[2], PL.N[b[1]][2], 2.3) for b in PL.BEACONS]
    P = np.concatenate([q.v[q.f] for q in (p.solid() for p in sc.st)]+[m['part'].v[m['part'].f]+o for m in sc.mv.values() for o in ((0, 0, 0), m['axis']*m['amount'] if m['kind'] == 'slide' else (0, 0, 0))]); lo, hi = P.min(1), P.max(1)
    def ok(p, y): return loc(p)[0] == 'flat' and abs(loc(p)[1]-y) < .1 and not any(abs(y-c) < 2 and math.hypot(p[0]-a, p[1]-b) < d for a, b, c, d in busy) and not any(x0-.5 <= p[0] <= x1+.5 and y0-.5 <= p[1] <= y1+.5 for x0, y0, x1, y1 in SKIP)
    def free(M, x0, x1, y0, y1, z0, z1):
        """局部方块里是不是空的。"""
        c = np.array([[x, y, z, 1] for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)])@M.T; a, b = c[:, :3].min(0), c[:, :3].max(0); k = np.nonzero(((lo < b) & (hi > a)).all(1))[0]
        if not len(k): return True
        q = (P[k]-M[:3, 3])@M[:3, :3]; return not ((q.min(1) < (x1, y1, z1)) & (q.max(1) > (x0, y0, z0))).all(1).any()
    Z3K = ['tower', 'flop', 'crt', 'paper', 'carton', 'tape', 'kbd']; Z2K = ['links', 'drum', 'pipe', 'wheel', 'carton', 'links']; lots = []; bars = []; wire = ['cable0', 'cable1', 'grn1', 'coral', 'sky', 'rust2']
    for run in runs(R):
        z, L, H = run['zone'], run['L'], run['top']-run['y0']
        if z not in (2, 3) or run['ramp'] or L < 4 or H < 1.7: continue
        r = rg('litter', *(round(float(v)) for v in (*run['p0'], *(run['n']*2)))); F = lambda s: frame((*(run['p0']+run['d']*s), run['y0']), (*run['d'], 0), (-run['n'][0], -run['n'][1], 0)); at_ = lambda s, y=.3: run['p0']+run['d']*s+run['n']*y; y0 = run['y0']; put = []
        if z == 2:
            ss = []
            for s0, s1 in free_spans(run, 0, L): n = max(1, int(round((s1-s0)/5.4))); ss += [s0+i*(s1-s0)/n for i in range(1, n) if r.random() < .8]
        else:
            ss = []; s = r.uniform(1.6, 3.2)
            while s < L-1.4: ss.append(s); s += r.uniform(4.4, 6.8)
        i = r.randrange(9); K_ = Z3K if z == 3 else Z2K
        for s in ss:
            p = litter(r, K_[i % len(K_)]); i += r.choice([1, 1, 2]); w, d = float(p.v[:, 0].max()), float(-p.v[:, 1].min())
            for e in (0, .5, -.5, 1.0, -1.0, 1.5, -1.5):
                if .3+w < s+e < L-.3-w and all(ok(at_(s+e+t), y0) for t in (-w, 0, w)) and ok(at_(s+e, 4.4), y0) and free(F(s+e), -w, w, -d, -.2, .06, .8): sc.add(p.xf(F(s+e))); put.append((s+e, w, d)); lots.append(at_(s+e)); break
        if z == 3 and L > 7 and H > 4:                       # 贴着机柜走的线缆：从机柜底下钻出来，绕过地上的东西再钻回去
            def step(s):
                for c, w, _ in put:
                    if abs(s-c) < w+.34: return c+w+.36
                return s
            for _ in range(1+(L > 22)):
                a = step(r.uniform(.5, max(.6, L-6))); b = step(min(a+r.uniform(4.5, 8), L-.9)); h = r.uniform(.032, .046); pts = []; x = a+.6; cs = r.sample(wire, 2)
                for c, w, d in sorted(q for q in put if a < q[0] < b)+[(b, .3, 0)]:
                    while c-w-.3-x > 1.7: x += r.uniform(.8, 1.2); pts.append((x, -r.uniform(.14, .38)))
                    if d: pts += [(c-w-.26, -.24), (c-w+.04, -d-.07), (c+w-.04, -d-.07), (c+w+.26, -.24)]; x = c+w+.26
                if b-a < 3 or b > L-.4 or not all(ok(at_(a+(b-a)*t), y0) for t in (0, .2, .4, .6, .8, 1)): continue
                pts = [(a+.4, -.10), *pts, (b-.4, -.10)]
                if not all(free(F(0), min(p[0], q[0]), max(p[0], q[0]), min(p[1], q[1])-.13, max(p[1], q[1])+.03, .03, .2) for p, q in zip(pts, pts[1:])): continue
                for j in range(r.randint(1, 2)): sc.add(cable([(a+.16*j, .12, .13), *((x+(.1*j if n == 0 else -.1*j if n == len(pts)-1 else 0), y-.085*j, h*.8) for n, (x, y) in enumerate(pts)), (b-.16*j, .12, .13)], h, cs[j], 4, 2*len(pts)+5).xf(F(0)))
        if z == 3 and L > 13 and H > 4 and run['n'][0]+run['n'][1] > .5:
            W = next((t for t in np.arange(.5, 9, .05) if loc(at_(L/2, t))[0] != 'flat'), 9)
            if 5 <= W <= 7: bars.append((run, W, r, F, at_))
    for run, W, r, F, at_ in bars:                           # 压线槽横穿走道，两头不能压着地上的小东西
        for e in (0, 1.2, -1.2, 2.4, -2.4):
            s = run['L']/2+e
            if all(ok(at_(s+t, W*u), run['y0']) for t in (-.7, 0, .7) for u in (.1, .5, .9)) and free(F(s), -.4, .4, -W+.3, -.3, .02, 1.5) and not any(np.linalg.norm(at_(s, y)-q) < 1.4 for q in lots for y in (.3, W-.3)): sc.add(crossing(r, W).xf(F(s))); break

def dress_all(sc, R):
    """返回各段墙的统计，零件直接加进场景。"""
    rs = runs(R); off = stagger(rs); loc = Locate(R); gate_cheeks(sc, loc)
    for q in rs:                                             # 机柜排到坡道口就断了：拐角那块空当用铁皮柱填实，不露柜子背面
        if q['zone'] != 3 or q['ramp'] or q['top']-q['y0'] < 1.7: continue
        for e, k, sg, x in ((q['p1'], 'p0', -1, q['L']-.50), (q['p0'], 'p1', 1, .50)):
            if any((w['ramp'] or w['L'] < 1 and any(v['ramp'] and np.linalg.norm(v[k]-w[{'p0': 'p1', 'p1': 'p0'}[k]]) < .06 for v in rs)) and np.linalg.norm(w[k]-e) < .06 and sg*w['d'].dot(q['n']) > .7 for w in rs): h = q['top']-q['y0']; sc.add(join([box(.94, .90, 2.5, T('metal', .37+.21*x), P('teal5'), b=.05, skip='d'), box(.86, .84, h-2.5, T('corr', .3), P('teal5'), b=.04, skip='d').at(0, .03, 2.5), box(1.0, .96, .4, T('hazard'), P('amber'), b=.04, skip='d')]).at(x, .10).xf(frame((*q['p0'], q['y0']), (*q['d'], 0), (-q['n'][0], -q['n'][1], 0))))
    for idx, run in enumerate(rs):
        if run['zone'] == 4 or run['ramp']: continue
        if run['zone'] == 2 and run['L'] > .3 and run['top']-run['y0'] > 1.7:
            for s0, s1, t, open_ in thin_walls(run, loc): thin_plate(sc, run, s0, s1, t, open_)
        r = rg('run', *(round(float(v)) for v in (*run['p0'], *(run['n']*2)))); L = run['L']; H = run['top']-run['y0']; z = run['zone']; d3 = (*run['d'], 0); i3 = (-run['n'][0], -run['n'][1], 0); m = run['p0']+run['d']*L/2
        F = lambda s: frame((*(run['p0']+run['d']*s-run['n']*off[idx]), run['y0']-off[idx]), d3, i3)
        a = .46 if run['cl'] > 60 else -.36 if run['cl'] < -20 else 0; b = L-.46 if run['cr'] > 60 else L+.36 if run['cr'] < -20 else L
        if z == 2: a, b = (0 if run['cl'] > 60 else -.12 if run['cl'] < -20 else 0), (L if run['cr'] > 60 else L+.12 if run['cr'] < -20 else L)
        if run['cr'] > 60 and L > .3 and H > 1.7:
            c = run['p0']+run['d']*(L-.25)
            if not any(x0 <= c[0] <= x1 and y0 <= c[1] <= y1 for x0, y0, x1, y1 in SKIP):
                hp = min(H, 6.0)
                if z == 2: sc.add(box(.68, .68, hp-.1, P('teal3'), P('teal6'), b=.08, skip='d').at(L-.28+.004+off[idx], -.06).xf(F(0)), box(.82, .82, .5, P('teal2'), P('teal4'), b=.08, skip='d').at(L-.28+.004+off[idx], -.13).xf(F(0)))
                else: sc.add(post(hp+.35, .46).at(L-.25, .25).xf(F(0)))
        for s0, s1 in free_spans(run, a, b):
            w = s1-s0
            if w < .3: continue
            if H < 1.7: p = low_wall(r, w, H, z)
            elif z == 2: p = z2_wall(r, w, H, True, e=off[idx]*3)
            elif z == 1 and m[0] > 12.8:                      # 文件夹山谷
                h = min(H, 8.3 if H > 7 else 6.4 if H > 5.5 else 5.0)+r.uniform(-.35, .25); p = strata(r, w, h)
                if w > 3 and (run['n'][1]+.6*run['n'][0] > .1 or H > 5.5): p = join([p, crest(r, w, h)])
            elif z == 1 and m[1] < 9 and -15 < m[0] < 13 or (z == 1 and m[1] < 16.2 and abs(m[0]) < 9.2):   # 入口厅
                p = z1w(r, w, min(H, 5.0), 4, None) if w < 5 else join([metal_bay(r, w/2-.1, min(H, 5.0), 'prog1'), window_bay(r, w/2-.1, min(H, 5.0)).at(w/2+.1), post(5.3, .3, wall=True).at(w/2, .2)])
            elif z == 1: p = z1w(r, w, min(H, 5.0)+r.uniform(-.1, .15), hue_at(*m), None)
            else:
                h = min(H, 5.2); p = z3(r, w, h, AISLE[aisle(*m)], *m)
            sc.add(p.xf(F(s0)))
    rs = runs(Region(patches('core'))); off = stagger(rs)
    for idx, run in enumerate(rs):      # 压缩仓外墙：机柜以上还有五米多
        if run['zone'] != 3 or run['ramp'] or run['top']-run['y0'] < 8: continue
        r = rg('upper', *(round(float(v)) for v in run['p0'])); d3 = (*run['d'], 0); i3 = (-run['n'][0], -run['n'][1], 0)
        for s0, s1 in free_spans(run, 0, run['L']):
            if s1-s0 > .8: sc.add(upper(r, s1-s0, run['y0']+5.2, run['top']).xf(frame((*(run['p0']+run['d']*s0-run['n']*off[idx]), -off[idx]), d3, i3)))
