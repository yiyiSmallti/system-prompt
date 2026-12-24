"""把地块变成房子：拆分过宽的地块、判断哪面墙露在外面、按编号取样式。"""
import math
import numpy as np
import plan as PL
from homes import *

Q0 = {'b2', 'b5', 'd6', 'd7', 'z1', 'z2', 'z3', 'a2', 'v1', 'u1', 'g9', 'f5'}     # 离主路线远的，少做一档


def units(L=None):
    """返回 [(id, 中心, 宽, 深, 朝向, 高)]，宽过 9 米的拆成两家。"""
    out = []
    for l in (L or PL.build_lots().L):
        if l['w'] > 9.0 and l['id'] != 'bath' and l['id'][0] in 'efgzbdxa':
            a = math.radians(l['yaw']); u = np.array([-math.cos(a), math.sin(a)]); r = np.random.default_rng(zlib.crc32(l['id'].encode())); k = float(r.uniform(.45, .55)); w1, w2 = l['w'] * k, l['w'] * (1 - k); c = np.array(l['c'])
            for s, w_, off in (('a', w1, -l['w'] / 2 + w1 / 2), ('b', w2, l['w'] / 2 - w2 / 2)): out.append((l['id'] + s, tuple(c + u * off), w_, l['d'] - (.0 if s == 'a' else float(r.uniform(.0, .8))), l['yaw'], l['h']))
        else: out.append((l['id'], l['c'], l['w'], l['d'], l['yaw'], l['h']))
    return out


def frees(U):
    """每家 (左, 右, 后) 露在外面的程度：0 贴着邻居，1 远处才看得到，2 行人走近能看到。"""
    P_ = [PL.rect(*c, w, d, y) for _, c, w, d, y, _ in U]; way = [(PL.MAIN, 2.8)] + [(p, p.w / 2) for p in PL.LANES.values()]; o = []
    outer = [np.array([(73, v) for v in range(-73, 74, 4)], float), np.array([(v, 73) for v in range(-73, 74, 4)], float)]; ring = np.vstack([p.p for p, _ in way] + [PL.PLAZA] + outer + [np.array([PL.bs(s, t) for s in np.arange(5.5, 20, 2) for t in np.arange(2.5, 17, 2.5)]), np.array([(14.5, 33.5), (18.5, 29), (11, 33), (22, 31.5), (8.5, 37), (16, 31), (22.3, 24.3), (4, -31), (8, -34), (6, -39)], float)])
    for i, (id, c, w, d, y, h) in enumerate(U):
        a = math.radians(y); n = np.array([math.sin(a), math.cos(a)]); u = np.array([-n[1], n[0]]); c = np.array(c); fl = []
        for p0, p1, nn in ((c - u * w / 2, c - u * w / 2 - n * d, -u), (c + u * w / 2, c + u * w / 2 - n * d, u), (c - u * w / 2 - n * d, c + u * w / 2 - n * d, -n)):
            m = np.array([p0 + (p1 - p0) * t for t in (.12, .38, .62, .88)]); q = m + nn * .42; hit = np.zeros(4, bool)
            for j, pj in enumerate(P_):
                if j != i and abs(U[j][5] - h) < .5 and np.linalg.norm(np.array(U[j][1]) - c) < 26: hit |= PL.inside(pj, q)
            if hit.sum() >= 3: fl.append(0); continue
            v = ring - m.mean(0); dist = np.linalg.norm(v, axis=1); front = (v @ nn) > .35 * dist; near = front & (dist < 11.5)      # 正前方 11.5 米内有路，且中间没有房子挡着
            see = False
            for k in np.where(near)[0][:60]:
                s_ = m.mean(0) + nn * .3 + (ring[k] - m.mean(0) - nn * .3) * np.linspace(0, 1, 9)[:, None]
                if not any(PL.inside(pj, s_).any() for j, pj in enumerate(P_) if j != i and np.linalg.norm(np.array(U[j][1]) - c) < 26): see = True; break
            fl.append(2 if see else 1)
        if id == 'p3': fl[2] = 0                              # 后墙归猫道自己布置
        o.append(tuple(fl))
    return o


def style(id, w, d, k):
    base = id[:-1] if id[-1] in 'ab' and id[:-1] and id[0] in 'efgzbdxa' and len(id) > 2 else id; r = np.random.default_rng(zlib.crc32(('st' + id).encode())); q = 0 if base in Q0 else 1
    if id == 'p3': return {**SHOPS[id], 'gap': (1.62, 2.66)}
    if id == 'c1': return {**SHOPS[id], 'mural': ('mural', -.9, 3.62, 4.7)}
    if id in SHOPS: return SHOPS[id]
    if id == 'ramen': return RAMEN
    if id == 'tea': return TEA
    if id[0] in 'efg': return auto_row(k, w, r, q)
    if base in ('z4', 'z5', 'x4', 'x5', 'y1'): return auto_row(99, w, r, q, plain=True)
    st = auto_home(id, w, d, r, q)
    if id == 't2': st.update(sign='long_h', blade=('noodle_v', -1, 3.6), lan=('ln_fu', 3), awn='pent')
    if id == 'q1': st.update(lan=('ln_white', 2))
    if id == 'o1': st.update(sign='seed_h', awn='tin_g')
    if base in ('a1', 'a2', 'a3', 'b1', 'b2', 'b3', 'b4', 'b5', 'd1', 'd2', 'd3', 'd4', 'd5', 'd6', 'd7'): st.update(f=2 if st['f'] > 2 else st['f'])
    if id == 'k1': st.update(f=1, f1=3.0, H=.2, roof='shed', tin='tin_r', awn=None, up=[[]], bays=[('win', 1.4, dict(st='lat')), ('door', .95, dict(k='green'))], rtop=())    # 猫道要踩它的铁皮顶
    return st


def build(g, L_, only=None, U=None):
    U = U or units(); fr = frees(U); info = []; ks = {}; r = np.random.default_rng(31)
    rows = [u[0] for u in U if u[0][0] in 'efg']; order = list(r.permutation(len(OUTS))); slot = {}
    for i, id in enumerate(rows): slot[id] = order[(i // 2 * 1) % len(OUTS)] if i % 2 == (i // 4) % 2 and i // 2 < len(OUTS) + 6 else 99
    used = set()
    for id in rows:                                         # 每块招牌只挂一次
        if slot[id] in used: slot[id] = 99
        used.add(slot[id])
    for (id, c, w, d, y, h), f in zip(U, fr):
        if only and id not in only: continue
        with g.yaw(c[0], c[1], h, y), g.tagged(id), seeded(g, id):
            n0 = g.tris()
            if id == 'bath': H, zr = bath(g, L_, w, d); st = dict(roof='gable', wall='white', rc='navy', trim='post')
            else: st = style(id, w, d, slot.get(id, 99)); H, zr = house(g, L_, id, w, d, st, f)
            info.append(dict(id=id, c=c, w=w, d=d, yaw=y, h=h, H=H, zr=zr, st=st, free=f, tris=g.tris() - n0, poly=PL.rect(*c, w, d, y)))
    return info
