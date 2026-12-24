"""总装：按 maze.py 的格网摆构件，同时攒出碰撞体和 layout.json。

坐标用 Blender 的（x 东、y 北、z 上），写进 layout 时换成 Unity 的 (x, z, y)。
每条格边先看两侧的地面高度：一样高就是隔墙，不一样高就是「悬崖窗墙」加栏杆，外圈是拱廊。
中殿两侧、一二区交界、二三区交界、头目厅是手工安排的。
"""
import math
import random
from collections import defaultdict
import numpy as np
import maze as mz
from geo import *
from parts import *
from marks import *

X0 = -66.; H2 = 2 * H; DEEP = -2 * H                                     # 云海里窗墙一直往下，到 DEEP 就被云遮住
vx = lambda i: X0 + P * i
vy = lambda j: P * j
cx, cy = mz.cx, mz.cz
ROT = dict(N=0, S=180, W=90, E=270)                                       # 在某格的哪一侧 → 墙面朝向（面朝格内）
SEAT_Z = .46                                                              # 候诊椅的坐面高度
STEP = dict(N=(0, 1), S=(0, -1), W=(-1, 0), E=(1, 0))
OPP = dict(N='S', S='N', W='E', E='W')
TOWER = {(0, 8): 4 * H, (18, 8): 5 * H, (18, 9): 5 * H, (18, 10): 5 * H, (12, 7): 3 * H, (14, 12): 2 * H, (17, 12): 3 * H, (18, 12): 3 * H}
CALM = ['w_a', 'w_b', 'w_c', 'w_d', 'w_e', 'w_f']; ODD = ['w_wide', 'w_wide2', 'w_look', 'w_blank', 'w_back', 'w_shut', 'w_empty']; DARK = ['w_dark', 'w_dark2']
yaw_of = lambda rot: (180 - rot) % 360                                    # Blender 摆放角 → Unity 朝向（0 北 90 东）


class Col:
    """碰撞体：墙按直线合并，地面按矩形合并。"""
    def __init__(s): s.runs = defaultdict(list); s.floor = defaultdict(set); s.box_ = []; s.quads = []; s.mv = {}
    def wall(s, ax, line, lo, hi, z0, z1, a=.42, b=.42): s.runs[(ax, round(line, 3), round(z0, 3), round(z1, 3), round(a, 3), round(b, 3))].append((lo, hi))
    def box(s, x0, x1, y0, y1, z0, z1, bottom=False): s.box_.append((x0, x1, y0, y1, z0, z1, bottom))
    def cbox(s, x, y, w, d, z0, z1, rot=0):
        if rot % 180 == 0: s.box(x - w / 2, x + w / 2, y - d / 2, y + d / 2, z0, z1)
        elif rot % 90 == 0: s.box(x - d / 2, x + d / 2, y - w / 2, y + w / 2, z0, z1)
        else:
            c, q = math.cos(math.radians(rot)), math.sin(math.radians(rot)); p = [(x + c * a - q * b, y + q * a + c * b) for a, b in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]; s.prism(p, z0, z1)
    def prism(s, p, z0, z1):
        n = len(p)
        for i in range(n): a, b = p[i], p[(i + 1) % n]; s.quads.append(((*a, z0), (*b, z0), (*b, z1), (*a, z1)))
        for i in range(1, n - 1 if z1 - z0 <= 3.5 else 1): s.quads.append(((*p[0], z1), (*p[i], z1), (*p[i + 1], z1)))
    def cyl(s, x, y, r, z0, z1, n=8): s.prism([(x + r * math.cos(a), y + r * math.sin(a)) for a in np.arange(n) / n * math.tau + math.pi / n], z0, z1)
    def quad(s, *q): s.quads.append(q)
    @staticmethod
    def boxgeo(g, x0, x1, y0, y1, z0, z1, bottom): box(g, x0, x1, y0, y1, z0, z1, bev=0, skip='' if bottom else 'bt' if z1 - z0 > 3.5 else 'b')
    def geo(s):
        g = Geo()
        for (ax, line, z0, z1, a, b), iv in sorted(s.runs.items()):
            iv = sorted(iv); out = [list(iv[0])]
            for lo, hi in iv[1:]:
                if lo <= out[-1][1] + .02: out[-1][1] = max(out[-1][1], hi)
                else: out.append([lo, hi])
            for lo, hi in out: s.boxgeo(g, *((line - a, line + b, lo, hi) if ax == 'v' else (lo, hi, line - a, line + b)), z0, z1, False)
        for b in s.box_: s.boxgeo(g, *b)
        for z, cells in sorted(s.floor.items()):                          # 贪心合并成矩形
            left = set(cells)
            while left:
                c, r = min(left, key=lambda k: (k[1], k[0])); w = 1
                while (c + w, r) in left: w += 1
                h = 1
                while all((c + i, r + h) in left for i in range(w)): h += 1
                for i in range(w):
                    for j in range(h): left.discard((c + i, r + j))
                x0, x1, y0, y1 = vx(c), vx(c + w), vy(r), vy(r + h); quad(g, (x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))
        for q in s.quads:
            if len(q) == 4: quad(g, *q)
            else: g.add(q, [(0, 1, 2)], [[(0, 0)] * 3])
        return g


class World:
    def __init__(s, seed=2024):
        s.m = mz.build(); s.cells = s.m.cells; s.links = s.m.links; s.ch = {}; s.mv = {}; s.movers = []; s.col = Col(); s.rs = random.Random(seed); s.posts = defaultdict(list); s.nopost = set(); s.walls = defaultdict(set); s.runs = defaultdict(list)
        s.lay = dict(key='maze_cloud', version=1, spawns=[], doors=[], spots=[], stands=[], walk=dict(nodes=[], edges=[]), props=[], lamps=[], sounds=[], movers=[], areas=[], beacons=[], chests=[], enemies=[], switches=[], notes=[], boss={}); s.swpos = {}
        s.edges(); s.floors(); s.set_posts(); s.stairs_(); s.zone1(); s.zone2(); s.zone3(); s.boss(); s.clouds(); s.layout()

    # ---- 摆放 ----
    def chunk(s, x, y): return min(2, max(0, int((x + 70) // (140 / 3)))), min(2, max(0, int((y + 4) // (140 / 3))))
    def put(s, part_, x, y, z=0., rot=0, at=None, **k):
        """at：按哪个点归块（默认按摆放点）。"""
        k_ = s.chunk(*(at or (x, y))); s.ch.setdefault(k_, Geo()).put(part_, x, y, z, rot, b=s.rs.random, **k); s.runs[k_].append((getattr(part_, 'tag', '其他'), part_.nf))
    def move(s, name, g, x, y, z, kind, axis, amount, seconds, on, col=None, **k):
        """会动的对象：原点放在 (x,y,z)。axis 用 Unity 坐标。col 是局部坐标的盒子列表。"""
        assert name not in s.mv, name
        q = Geo(); q.put(g, b=s.rs.random); s.mv[name] = (q, (x, y, z)); d = dict(object=name, kind=kind, axis=list(axis), amount=amount, seconds=seconds, on=on)
        if col: c = Geo(); [Col.boxgeo(c, *b, True) for b in col]; cn = 'C_' + name[2:]; s.col.mv[cn] = (c, (x, y, z)); d['collider'] = cn
        d.update(k); s.lay['movers'].append(d)
    def post(s, i, j, style, z0, z1): s.posts[(i, j)].append((style, z0, z1))
    def ground(s, c, r):
        if not (0 <= c < 20 and 0 <= r < 20): return 'OUT'
        if (c, r) in TOWER: return TOWER[(c, r)]
        if (c, r, 0) in s.cells: return 0.
        if (c, r) in s.m.stairs: return s.m.stairs[(c, r)]['low'] * H
        for L in (1, 2):
            if (c, r, L) in s.cells: return L * H
        return None
    def pics(s, y, n=2, k=1.):
        t = max(0, min(1, (y - 46.2) / 46.2)); p = (.05 + .36 * t) * k; return tuple(s.rs.choice(ODD) if s.rs.random() < p else s.rs.choice(CALM) for _ in range(n))
    def signs(s, n=2, k=0.): return tuple(s.rs.choice(('helpx', 'helpn')) if s.rs.random() < k else s.rs.choice(('help', 'help', 'help2', 'help3')) for _ in range(n))
    def storey(s, x, y, z, rot, lod, base=False, k=1., nums=None): s.put(window_storey(s.pics(y, k=k), s.signs(k=.02 + .10 * max(0, (y - 60) / 40)), lod, base, nums), x, y, z, rot)
    def rail(s, ax, line, lo, z, side, out=True, slab=False):
        """栏杆：side=+1 走道在 line 的正侧。连隐形墙一起。"""
        d = .17 * side; x, y = (line + d, lo + A) if ax == 'v' else (lo + A, line + d); s.put(balustrade(), x, y, z, 90 if ax == 'v' else 0)
        if out: r = (270 if side > 0 else 90) if ax == 'v' else (0 if side > 0 else 180); s.put(slab_edge() if slab else ledge(), line if ax == 'v' else lo + A, lo + A if ax == 'v' else line, z, r)
        a, b = (.02, .30) if side > 0 else (.30, .02); s.col.wall(ax, line, lo, lo + P, z, z + 4.2, a, b)
        for k in (0, 1): i, j = (round((line - X0) / P), round((lo + P * k) / P)) if ax == 'v' else (round((lo - X0) / P) + k, round(line / P)); s.post(i, j, 'newel', z, z + 1.3)
    def ends(s, ax, c, r, style, z0, z1):
        for k in (0, 1): s.post(*((c, r + k) if ax == 'v' else (c + k, r)), style, z0, z1)

    # ---- 闸门 ----
    def gate(s, name, x, y, z, rot, sign, led='led1', st='lilac', frame=True, lamps=True, leaf=None, secs=1.6):
        if frame is True: s.put(gate_frame(led, h=7.25, lamps=lamps), x, y, z, rot)
        elif frame == 'jambs': s.put(gate_jambs(7.2), x, y, z, rot)
        if frame:
            for k in (-1, 1): o = k * 2.98; px, py = (x + o, y) if rot % 180 == 0 else (x, y + o); s.col.cbox(px, py, .92, 1.24, z, z + 7.3, rot)
        g = Geo(); g.put(leaf or gate_leaf(sign, st), rot=rot); w, d = (2.6, .15) if rot % 180 == 0 else (.15, 2.6); s.move(name, g, x, y, z, 'slide', (0, -1, 0), 4.80, secs, 'near' if name == 'A_Mirror_Door' else 'switch', [(-w, w, -d, d, 0, 4.72)])

    def eyes(s):
        """所有能站人的地方（脚下的点）：格子里 3×3、楼梯按坡、桥、头目厅、旋转楼梯。"""
        p = []; o = (-2.4, 0, 2.4)
        for (c, r, L), v in s.cells.items():
            for dx in o:
                for dy in o:
                    if v['kind'] == 'stair': q = s.m.stairs[(c, r)]; z = q['low'] * H + H * (.5 + dy / P * (1 if q['up'] == 'N' else -1))
                    else: z = L * H
                    p.append((cx(c) + dx, cy(r) + dy, z))
        for y in np.arange(vy(2), vy(7), 2.2): p += [(x, y + 1.1, 0) for x in o]
        for y in np.arange(vy(13), vy(14), 1.65): p += [(x, y + .8, H * (y + .8 - vy(13)) / P) for x in (-5, -2.5, 0, 2.5, 5)]
        for x in (-5, -2.5, 0, 2.5, 5): p += [(x, cy(10) + d, H2) for d in (-1.8, 0, 1.8)]
        for y in np.arange(vy(14), 105, 2.2): p += [(x, y, H) for x in o]
        for q in range(48): a = q / 48 * math.tau; p += [(mz.BOSS_C[0] + r * math.cos(a), mz.BOSS_C[1] + r * math.sin(a), H) for r in (5.6, 9.5, 13.2)]
        for q in range(27): a = math.radians(145 + 650 * q / 26); p.append((cx(13) + 1.95 * math.cos(a), cy(9) + 1.95 * math.sin(a), H2 * q / 26))
        for x in np.arange(vx(15), vx(17), 2.2): p += [(x + 1.1, cy(10) + d, H2) for d in (-1.8, 1.8)]
        for d in (-2, 0, 2): p += [(cx(2) + e, cy(8) + d, H2) for e in (-1.8, 1.8)] + [(cx(1) + d, cy(9) + e, H2) for e in (-1.8, 1.8)]
        p = np.array(p); return np.concatenate([p + (0, 0, h) for h in (1.6, 3.3)])

    # ================================================================ 边
    def edges(s):
        for r in range(20):
            for c in range(21): s.edge('v', c, r)
        for r in range(21):
            for c in range(20): s.edge('h', c, r)

    def edge(s, ax, c, r):
        if ax == 'v': a, b, sa, sb, x, y, line, lo = (c - 1, r), (c, r), 'E', 'W', vx(c), cy(r), vx(c), vy(r)
        else: a, b, sa, sb, x, y, line, lo = (c, r - 1), (c, r), 'N', 'S', cx(c), vy(r), vy(r), vx(c)
        e = dict(ax=ax, c=c, r=r, a=a, b=b, x=x, y=y, line=line, lo=lo)
        if ax == 'v' and c in (9, 11) and 2 <= r <= 13: return s.nave_side(e)
        if ax == 'h' and r == 7: return s.line46(e)
        if ax == 'h' and r == 14: return s.line92(e)
        if ax == 'h' and r == 15 and 7 <= c <= 12: return s.court_north(e)
        if ax == 'h' and r == 0 and c in (9, 10): return                  # 入口大门，单独做
        if ax == 'v' and c == 10 and 2 <= r <= 13 or ax == 'h' and c in (9, 10) and 2 <= r <= 13: return   # 中殿里面
        ga, gb = s.ground(*a), s.ground(*b)
        if ga == 'OUT' or gb == 'OUT': return s.rim(e, b if ga == 'OUT' else a, sb if ga == 'OUT' else sa, gb if ga == 'OUT' else ga)
        z3 = lambda k: (k[0], k[1], 1) in s.cells and k[1] >= 14
        if z3(a) or z3(b): return s.edge3(e, a if z3(a) else None, b if z3(b) else None, sa, sb)
        z1 = lambda k: (k[0], k[1], 0) in s.cells and k[1] <= 6
        if z1(a) or z1(b): return s.edge1(e, a if z1(a) else None, b if z1(b) else None, sa, sb)
        if a[1] >= 14 or b[1] >= 14 or (a[1] <= 6 and b[1] <= 6): return
        s.edge2(e, a, b, sa, sb, ga, gb)

    def gate_on(s, e, k1, k2):
        """格子之间的闸门名（没有就是 None）；连通但没闸返回 True；不连通返回 False。"""
        f = frozenset((k1, k2))
        return (s.links[f] or True) if f in s.links else False

    GATES = {'A_Gate_A': ('gate_A', 'led1', 'lilac'), 'A_Gate_B': ('gate_B', 'led3', 'lilac'), 'A_Gate_C': ('gate_C', 'led5', 'lilac'), 'A_Gate_D': ('gate_D', 'led2', 'lilac'), 'A_Gate_West': ('gate_W', 'led6', 'lilac'), 'A_Gate_East': ('gate_E', 'led6', 'lilac')}
    def place_gate(s, name, e, z, rot, **k):
        sg, led, st = s.GATES.get(name, ('gate_P', 'led8' if name[-1] in '3467' else 'led4', 'mist')); s.gate(name, e['x'], e['y'], z, rot, sg, led, st, **k); s.nopost |= {(e['c'], e['r']), (e['c'], e['r'] + 1) if e['ax'] == 'v' else (e['c'] + 1, e['r'])}

    # ---- 一区 ----
    LANE = staticmethod(lambda s, k: s.cells[(*k, 0)]['room'] is None and k[0] <= 8)
    MURAL = {((3, 0), 'E'): 0, ((7, 0), 'E'): 1, ((7, 5), 'N'): 1, ((2, 5), 'N'): 0, ((14, 1), 'E'): 1, ((15, 1), 'W'): 0, ((17, 3), 'N'): 1, ((0, 2), 'N'): 0, ((19, 6), 'N'): 1}
    def panel(s, k, side):
        if (k, side) in s.MURAL: return 'mural' if s.MURAL[(k, side)] == 0 else 'mural2'
        room = s.cells[(*k, 0)]['room']; q = random.Random(k[0] * 977 + k[1] * 131 + ord(side)); pool = dict(calling=['led', 'sky1', 'poster', 'led', 'sky2'], vip=['sky2', 'plain', 'sky1'], lounge=['sky1', 'poster', 'led', 'sky2'], forms=['sky2', 'poster', 'plain', 'sky1'], plaza=['sky2', 'sky1']).get(room, ['sky1', 'sky2', 'led', 'poster', 'sky1', 'plain']); return pool[(k[0] + 2 * k[1] + q.randrange(2)) % len(pool)]
    def half1(s, e, k, side):
        kind = s.panel(k, side); v = (k[0] * 3 + k[1] * 5 + ord(side)) % 8; s.put(panel_wall(kind, v), e['x'], e['y'], 0, ROT[side]); s.walls[(*k, 0)].add(side)
    def edge1(s, e, a, b, sa, sb):
        if a and b:
            g = s.gate_on(e, (*a, 0), (*b, 0))
            if g is True: return
            if g: s.walls[(*a, 0)].add(sa); s.walls[(*b, 0)].add(sb); return s.place_gate(g, e, 0, 90 if e['ax'] == 'v' else 0)
        lanes = a and b and s.LANE(s, a) and s.LANE(s, b)
        if lanes:
            s.put(belt_wall((e['c'] + 2 * e['r'] + (e['ax'] == 'v')) % 4), e['x'], e['y'], 0, 90 if e['ax'] == 'v' else 0); s.walls[(*a, 0)].add(sa); s.walls[(*b, 0)].add(sb); s.ends(e['ax'], e['c'], e['r'], 'queue', 0, 5.15); return s.col.wall(e['ax'], e['line'], e['lo'], e['lo'] + P, 0, 5.15, .20, .20)
        for k, side in ((a, sa), (b, sb)):
            if k: s.half1(e, k, side)
            else: s.put(back_plain(PH), e['x'], e['y'], 0, ROT[sb if k is a else sa])
        s.ends(e['ax'], e['c'], e['r'], 'pier', 0, PH); s.col.wall(e['ax'], e['line'], e['lo'], e['lo'] + P, 0, PH, .42 if a else .12, .42 if b else .12)

    # ---- 二区 ----
    def edge2(s, e, a, b, sa, sb, ga, gb):
        ax, c, r, line, lo = e['ax'], e['c'], e['r'], e['line'], e['lo']; st = s.m.stairs; done = False
        for L in (0, 1, 2):
            A_, B_ = (*a, L) in s.cells and (*a, L) != (13, 9, 2), (*b, L) in s.cells and (*b, L) != (13, 9, 2); z = L * H
            if A_ and B_:
                g = s.gate_on(e, (*a, L), (*b, L))
                if g is True: continue
                if g: s.walls[(*a, L)].add(sa); s.walls[(*b, L)].add(sb); s.place_gate(g, e, z, 90 if ax == 'v' else 0); continue
                for k, side in ((a, sa), (b, sb)):
                    room = s.cells[(*k, L)]['room']; office = L == 0 and (5 <= k[0] <= 8 and 8 <= k[1] <= 11 or room == 'archive'); s.walls[(*k, L)].add(side)
                    if office: s.put(drawer_wall((k[0] * 5 + k[1] * 3 + ord(side)) % 6), e['x'], e['y'], z, ROT[side])
                    else: s.storey(e['x'], e['y'], z, ROT[side], 1, True); s.put(wall_crown(), e['x'], e['y'], z + H, ROT[side])
                s.ends(ax, c, r, 'win', z, z + 5.05); s.col.wall(ax, line, lo, lo + P, z, z + 4.95, .46, .46)
            elif A_ or B_:
                k, side, o, go = (a, sa, b, gb) if A_ else (b, sb, a, ga); sg = -1 if A_ else 1
                if o in st:                                               # 旁边是楼梯格
                    f = frozenset(((*k, L), (*o, st[o]['low'] + .5)))
                    if f in s.links: continue
                if (*o, L) == (13, 9, 2) and frozenset(((*k, L), (*o, L))) in s.links: continue
                if go is not None and go > z + .1: s.walls[(*k, L)].add(side); continue
                s.walls[(*k, L)].add(side); slab = s.ground(*k) < z - .1
                if L == 1 and e['ax'] == 'h' and r == 12 and 5 <= c <= 8: # 文件分拣室上头：不让看下去
                    s.storey(e['x'], e['y'], z, ROT[side], 1, True); s.put(wall_crown(), e['x'], e['y'], z + H, ROT[side]); s.storey(e['x'], e['y'], z, ROT[OPP[side]], 2); s.put(wall_crown(), e['x'], e['y'], z + H, ROT[OPP[side]]); s.ends(ax, c, r, 'win', 0, z + 5.05); s.col.wall(ax, line, lo, lo + P, 0, z + 4.95, .46, .46); done = True
                elif L == 1 and e['ax'] == 'h' and r == 12 and 1 <= c <= 4: s.fall_wall(e); done = True
                elif not s.dock(e, k, side, z): s.rail(ax, line, lo, z, sg, True, slab)
        # 高低差：高的一侧朝低处露出一面窗墙
        if ga == gb or (a in st and b in st): return
        la, lb = DEEP if ga is None else ga, DEEP if gb is None else gb
        for k, o in ((a, b), (b, a)):                                     # 楼梯正对着的上下两格不砌墙
            if k in st:
                q = st[k]
                if frozenset(((*k, q['low'] + .5), (*o, q['low']))) in s.links or frozenset(((*k, q['low'] + .5), (*o, q['low'] + 1))) in s.links: return
        hi_a = la > lb; z0, z1 = min(la, lb), max(la, lb); low = b if hi_a else a; rot = ROT[sb] if hi_a else ROT[sa]; void = (gb if hi_a else ga) is None; n = round((z1 - z0) / H); fl = ax == 'h' and r == 12 and 1 <= c <= 4
        for i in range(n):
            if low in st: s.put(storey_plain(), e['x'], e['y'], z0 + i * H, rot)
            elif void and i == 0: s.put(deep_wall(), e['x'], e['y'], z0, rot)
            else: s.storey(e['x'], e['y'], z0 + i * H, rot, 2 if void or i > 0 else 1, i == 0 and not void, k=1.)
        top = TOWER.get(a if hi_a else b)
        if top: s.put(wall_crown(), e['x'], e['y'], top, rot)
        s.ends(ax, c, r, 'win', z0, z1 + (1.30 if top else 1.25)) if not done else None
        if not void: s.col.wall(ax, line, lo, lo + P, z0, max(z1, z0 + 4.2), .46 if not hi_a else 0, .46 if hi_a else 0)

    def dock(s, e, k, side, z):
        """云桥的桥头：栏杆换成会沉下去的小闸。"""
        d = {((17, 10), 'W'): ('A_Dock_1a', 'bridge_1'), ((14, 10), 'E'): ('A_Dock_1b', 'bridge_1'), ((2, 7), 'N'): ('A_Dock_2a', 'bridge_2'), ((2, 9), 'S'): ('A_Dock_2b', 'bridge_2'), ((2, 9), 'W'): ('A_Dock_3a', 'bridge_3'), ((0, 9), 'E'): ('A_Dock_3b', 'bridge_3')}.get((k, side))
        if not d or z < 2 * H - .1: return False                          # 一层同一条边照常是栏杆
        rot = 90 if e['ax'] == 'v' else 0; i = {'N': -.17, 'S': .17, 'W': .17, 'E': -.17}[side]; x, y = (e['x'] + i, e['y']) if e['ax'] == 'v' else (e['x'], e['y'] + i); g = Geo(); g.put(dock_gate(5.5), rot=rot); w, q = (2.75, .10) if rot == 0 else (.10, 2.75); s.move(d[0], g, x, y, z, 'slide', (0, -1, 0), 4.4, 1.6, 'switch', [(-w, w, -q, q, 0, 4.2)]); s.swpos.setdefault(d[1], []).append(d[0])
        s.put(slab_edge() if s.ground(*k) < z - .1 else ledge(), e['x'], e['y'], z, ROT[OPP[side]])
        for t in (-1, 1):                                                 # 桥头两侧各留半米的墩
            px, py = (x, y + t * 3.03) if e['ax'] == 'v' else (x + t * 3.03, y); s.put(newel(1.16, False), px, py, z); s.col.cbox(px, py, .54, .34, z, z + 4.2, rot)
        s.ends(e['ax'], e['c'], e['r'], 'newel', z, z + 1.3); return True

    def fall_wall(s, e):
        """瀑布后面的高墙：一层是拱洞，能从瀑布背后望出去；再往上三层窗。"""
        x, y, c = e['x'], e['y'], e['c']; s.put(arcade(2 * H, 0, False, c % 4, 5.0), x, y, H, 180)
        for i in range(3): s.put(storey_plain(), x, y, 3 * H + i * H, 0); s.storey(x, y, 3 * H + i * H, 180, 2, k=1.6)
        s.put(wall_crown(), x, y, 6 * H, 0); s.put(wall_crown(), x, y, 6 * H, 180); s.put(ledge(), x, y, H, 0); s.ends('h', c, e['r'], 'win', DEEP, 6 * H + 1.3); s.col.wall('h', e['line'], e['lo'], e['lo'] + P, H, H + 6, .46, .46)

    # ---- 中殿两侧 ----
    def nave_side(s, e):
        c, r, x, y = e['c'], e['r'], e['x'], e['y']; west = c == 9; rin, rout = (90, 270) if west else (270, 90); o = (8, r) if west else (11, r); so = 'E' if west else 'W'; sin = 'W' if west else 'E'; inn = (9, r) if west else (10, r); a, b = .42, .42
        if r <= 6:                                                        # 一区：云海两岸
            s.put(fascia(P, 2.6), x, y, 0, rin)
            if west and r == 5: s.walls[(*o, 0)].add(so); return s.place_gate('A_Pass_1', e, 0, 90)
            if west and r == 4: s.walls[(*o, 0)].add(so); s.rail('v', e['line'], e['lo'], 0, -1, False); return
            s.put(panel_wall('stall', r, 7.2), x, y, 0, rin); s.put(panel_wall('stall', r + 1, 7.2), x, y, 0, rout); s.walls[(*o, 0)].add(so); s.ends('v', c, r, 'win', 0, 7.35); return s.col.wall('v', e['line'], e['lo'], e['lo'] + P, 0, 7.2, a, b)
        go = s.ground(*o); base = go if go is not None else 0.
        s.walls[(*inn, 0)].add(sin); s.walls[(*o, round(base / H))].add(so)
        if west and r <= 10 or not west and r == 10: s.walls[(*o, 2)].add(so)
        opens = {(9, 8): 'portal', (9, 10): 'pass4', (11, 7): 'portal', (11, 10): 'sky', (11, 12): 'gateD'}.get((c, r)); nums = lambda k: ((r * 2 + (0 if west else 8) + k) % 16, (r * 2 + 1 + (0 if west else 8) + k) % 16)
        for rot, inside in ((rin, True), (rout, False)):
            z0 = 0. if inside and r < 13 else (H if inside else base)
            for i in range(4):
                z = i * H
                if z < z0 - .1: continue
                if opens == 'portal' and i < 2:
                    if i == 0: s.put(portal(), x, y, 0, rot)
                    continue
                if opens in ('gateD', 'pass4') and i < 2:
                    if i == 0: s.put(portal(5.4, 7.24), x, y, 0, rot)
                    continue
                if opens in ('sky', 'pass4') and i >= 2:
                    if i == 2: s.put(portal(5.4, 7.0), x, y, 2 * H, rot)
                    continue
                lod = 0 if i == 0 else 1 if i == 1 or not inside and abs(z - base) < .1 else 2; s.storey(x, y, z, rot, lod, i == 0 or abs(z - z0) < .1, nums=nums(0) if inside and i == 0 else None)
            s.put(wall_crown(), x, y, 4 * H, rot)
        if opens == 'gateD': s.place_gate('A_Gate_D', e, 0, 90, frame='jambs')
        if opens == 'pass4': s.place_gate('A_Pass_4', e, 0, 90, frame='jambs')
        s.ends('v', c, r, 'nave', 0, 4 * H + 1.2); L = [(0., 4 * H)]
        if opens:                                                          # 洞口：两侧短墩
            for q in (0, 1): lo = e['lo'] + (0 if q == 0 else P - .6); s.col.wall('v', e['line'], lo, lo + .6, 0, 4 * H, a, b)
            if opens in ('gateD', 'portal'): s.col.wall('v', e['line'], e['lo'], e['lo'] + P, 7.25, 4 * H, a, b)
            if opens == 'sky': s.col.wall('v', e['line'], e['lo'], e['lo'] + P, 0, 7.2, a, b)
        else: s.col.wall('v', e['line'], e['lo'], e['lo'] + P, 0, 4 * H, a, b)

    # ---- 一二区交界 z=46.2 ----
    def line46(s, e):
        c, x, y = e['c'], e['x'], e['y']; south = (c, 6, 0) in s.cells
        if c in (9, 10): return
        if c == 11: s.walls[(11, 6, 0)].add('N'); s.walls[(11, 7, 0)].add('S'); return s.place_gate('A_Gate_C', e, 0, 0)
        if south: s.put(screen_wall((c * 3) % 8), x, y, 0, 0); s.walls[(c, 6, 0)].add('N')
        else: [s.storey(x, y, i * H, 0, 2) for i in (0, 1)]
        if c == 12: s.storey(x, y, 2 * H, 0, 2); s.put(wall_crown(), x, y, 3 * H, 0); s.ends('h', c, 7, 'win', 0, 3 * H + 1.3); return s.col.wall('h', y, e['lo'], e['lo'] + P, 0, 3 * H, .46, 0)
        s.walls[(c, 7, 2)].add('S'); s.rail('h', y, e['lo'], H2, 1, False); s.ends('h', c, 7, 'win', 0, H2 + 1.25); s.col.wall('h', y, e['lo'], e['lo'] + P, 0, H2, .46, 0)

    # ---- 二三区交界 z=92.4 ----
    def line92(s, e):
        c, x, y = e['c'], e['x'], e['y']; dead = c > 9
        if c in (9, 10): return
        if c == 6:                                                        # 第六扇窗：真的门
            leaf = Geo(); leaf.put(big_window('w_flat')); leaf.put(mirror_back(), rot=180); s.gate('A_Mirror_Door', x, y, H, 0, None, frame=False, leaf=leaf, secs=1.4); s.walls[(6, 13, 1)].add('N'); s.walls[(6, 14, 1)].add('S')
        elif 1 <= c <= 7: s.put(big_window(('w_a', 'w_b', 'w_e', 'w_d', 'w_f', None, 'w_c')[c - 1]), x, y, H, 0); s.walls[(c, 13, 1)].add('N')
        elif c in (0, 8): s.storey(x, y, H, 0, 1, True); s.put(wall_crown(), x, y, 2 * H, 0); s.walls[(c, 13, 1)].add('N')
        else: s.storey(x, y, 0, 0, 1, True); s.storey(x, y, H, 0, 2, k=1.4); s.put(wall_crown(), x, y, 2 * H, 0); s.walls[(c, 13, 0)].add('N')
        if c != 6:
            s.half3(e, (c, 14), 'S'); lo, hi = e['lo'], e['lo'] + P; s.col.wall('h', y, lo, hi, 0 if c > 10 else H, 2 * H + 1, .46, .62)
            if 1 <= c <= 7:                                               # 橱窗之间的缝
                for t in (-1, 1): s.put(jamb_strip(), x + t * 2.72, y, H, 0)
        else:
            for t in (-1, 1): s.put(jamb_strip(), x + t * 2.72, y, H, 0); s.col.box(x + t * 2.98 - .36, x + t * 2.98 + .36, y - .46, y + .46, H, 2 * H + 1)
        s.ends('h', c, 14, 'win', 0 if c > 10 else H, 2 * H + 1.2)

    # ---- 三区 ----
    CRACK = {(14, 16), (14, 17), (14, 18), (15, 18)}
    def half3(s, e, k, side):
        c, r = k; east = c > 9; v = (c * 3 + r * 7 + ord(side)) % 6; rot = ROT[side]; z = H; x, y = e['x'], e['y']; s.walls[(c, r, 1)].add(side)
        if k in s.CRACK or k == (14, 15) and side != 'S': p = void_wall(v)
        elif c in (4, 5, 14, 15) and r in (16, 17, 18) and k not in ((4, 16), (4, 17)) or c in (0, 19) and side in 'EW' and r >= 15 or c in (6, 13) and side == ('W' if c == 6 else 'E') and r >= 16: p = stele_wall(v, east)
        else: p = hedge_wall(v, east, flowers=not east)
        s.put(p, x, y, z, rot)
        if east and k not in s.CRACK and (c * 7 + r * 3 + ord(side)) % 5 == 0: g = Geo(); crack_decal(g, 0, 2.4, 2.6, 3.6, -.62, v + c, .30, 5); s.put(g, x, y, z, rot)
    def edge3(s, e, a, b, sa, sb):
        if a and b:
            g = s.gate_on(e, (*a, 1), (*b, 1))
            if g is True: return
            if g: s.walls[(*a, 1)].add(sa); s.walls[(*b, 1)].add(sb); return s.place_gate(g, e, H, 90 if e['ax'] == 'v' else 0)
        for k, side in ((a, sa), (b, sb)):
            if k: s.half3(e, k, side)
            else: s.put(back_plain(4.55, z=-1.2), e['x'], e['y'], H, ROT[sb if k is a else sa])
        s.ends(e['ax'], e['c'], e['r'], 'stone', H, H + 5.0); s.col.wall(e['ax'], e['line'], e['lo'], e['lo'] + P, H, H + 4.8, .66 if a else .12, .66 if b else .12)
    def court_north(s, e):
        if e['c'] in (9, 10): return
        s.half3(e, (e['c'], 14), 'N'); s.put(back_plain(4.55, z=-1.2), e['x'], e['y'], H, 180); s.ends('h', e['c'], 15, 'stone', H, H + 5.0); s.col.wall('h', e['line'], e['lo'], e['lo'] + P, H, H + 4.8, .66, .12)

    # ---- 外圈 ----
    def rim(s, e, k, side, g):
        c, r = k; ax, x, y = e['ax'], e['x'], e['y']; rot = ROT[side]; v = (c * 3 + r * 5) % 4
        if r <= 6: s.put(arcade(10., (0, 1, 2, 1)[v], True, v), x, y, 0, rot); s.walls[(c, r, 0)].add(side); s.ends(ax, e['c'], e['r'], 'tall', 0, 10.3); return s.rimcol(e, side, 0, 6)
        if r >= 14:
            s.walls[(c, r, 1)].add(side); q = c + r
            if q % 2: s.put(arcade(6.7, 0, False, v), x, y, H, rot)
            else: s.half3(e, k, side); s.put(back_plain(4.55, z=-1.5), x, y, H, (rot + 180) % 360)
            s.ends(ax, e['c'], e['r'], 'stone', H, H + 6.95); return s.rimcol(e, side, H, 6, .66)
        if k in TOWER: s.put(back_plain(TOWER[k] + 1.06), x, y, 0, (rot + 180) % 360); return s.ends(ax, e['c'], e['r'], 'win', 0, TOWER[k] + 1.3)
        z = g; L = round(z / H); s.put(arcade(14.6 - z, (0, 1)[v % 2], True, v), x, y, z, rot); s.walls[(c, r, L)].add(side)
        if z > .1: s.put(back_plain(z), x, y, 0, (rot + 180) % 360)
        s.ends(ax, e['c'], e['r'], 'tall', z if z < H2 else H2, 14.9); s.rimcol(e, side, z, 14.6 - z)
    def rimcol(s, e, side, z, h, t=.62): a, b = (t, .1) if side in 'NE' else (.1, t); s.col.wall(e['ax'], e['line'], e['lo'], e['lo'] + P, z, z + h, a, b)

    # ================================================================ 地面、柱、楼梯
    def floors(s):
        crack = {(*k, 1) for k in s.CRACK}
        for k, v in sorted(s.cells.items()):
            c, r, L = k
            if v['kind'] == 'stair' or k == (13, 9, 2): continue
            z = L * H; w = ''.join(q for q in 'WESN' if q in s.walls[k])
            if k in crack: s.put(crack_floor((c * 3 + r) % 5), cx(c), cy(r), z)
            else: s.put(floor_plate(w), cx(c), cy(r), z)
            s.col.floor[z].add((c, r))
            if s.ground(c, r) < z - .1: s.put(soffit(), cx(c), cy(r), z); s.col.quad((vx(c + 1), vy(r), z - .45), (vx(c), vy(r), z - .45), (vx(c), vy(r + 1), z - .45), (vx(c + 1), vy(r + 1), z - .45))
        for (c, r), h in TOWER.items():                                   # 塔顶
            q = Geo(); z = h + 1.05; quad(q, (vx(c), vy(r), z), (vx(c + 1), vy(r), z), (vx(c + 1), vy(r + 1), z), (vx(c), vy(r + 1), z), 'pearl'); s.put(q, 0, 0, at=(cx(c), cy(r)))
        for (c, r) in ((1, 15), (3, 15), (18, 15), (16, 15)): s.put(hedge_top(c > 9), cx(c), cy(r), H + 4.5)

    FLAT = {(c, j) for c in (1, 2, 4, 5, 15, 16, 18, 19) for j in (19, 20)} | {(c, r) for c in (6, 7, 13, 14) for r in (16, 18)}      # 花架立柱脚下的墩，不放石球
    STY = dict(tall=5, nave=4, win=3, stone=2, pier=1, queue=0)
    def set_posts(s):
        for (i, j), L in sorted(s.posts.items()):
            if (i, j) in s.nopost: continue
            x, y = vx(i), vy(j); big = [p for p in L if p[0] != 'newel']; cover = []
            if big:
                k = max(s.STY[p[0]] for p in big); st = next(n for n, v in s.STY.items() if v == k); z0 = min(p[1] for p in big); z1 = max(p[2] for p in big if s.STY[p[0]] == k); z1 = max([z1] + [p[2] for p in big]) if st != 'queue' else z1
                g, w = dict(tall=lambda: (pier_tall(z1 - z0), 1.36), nave=lambda: (nave_pier(z1 - z0), 1.32), win=lambda: (win_pier(round(z1 - z0, 2)), .98), stone=lambda: (stone_pier(z1 - z0, None if (i, j) in s.FLAT else 'rose' if i < 10 and (i + j) % 3 == 0 else 'ball'), 1.24), pier=lambda: (pier(), 1.08), queue=lambda: (post_queue(), 1.3))[st](); s.put(g, x, y, z0); cover.append((z0, z1))
                if z0 < DEEP + 1: z0 = -.2
                if st == 'queue': s.col.cyl(x, y, .80, 0, .30, 6); s.col.cbox(x, y, .5, .5, 0, 5.2)
                else: s.col.cbox(x, y, w, w, z0, z1)
                if st in ('tall',): s.lay['lamps'].append(dict(pos=[x, z1 + .8, y], color='#FFE9C4', range=9, kind='lantern'))
            for z in sorted({p[1] for p in L if p[0] == 'newel'}):
                if not any(a <= z + .1 and b >= z + 1.1 for a, b in cover): s.put(newel(), x, y, z); s.col.cbox(x, y, .4, .4, z, z + 4.2)

    def stairs_(s):
        for (c, r), q in s.m.stairs.items():
            x, y, z = cx(c), cy(r), q['low'] * H; rot = 0 if q['up'] == 'N' else 180; s.put(stairs(P, carpet=1.4), x, y, z, rot); d = 1 if q['up'] == 'N' else -1
            for t in (-1, 1): s.put(stair_rail(), x + t * 2.72, y, z, rot)
            s.ramp(vx(c), vx(c + 1), y - d * A, y + d * A, z, z + H)
            for t in (-1, 1): s.col.box(*sorted((x + t * 2.50, x + t * 3.3)), vy(r), vy(r + 1), z, z + H + 4.2)
        c, r = 0, 10; g = Geo(); tri = [(-A, 0), (A, 0), (A, H)]; face(g, tri, 0, uv_trim('white', -.5, H)); s.put(g, vx(1), cy(10), H, 90, mirror=True); s.put(ledge(), vx(1), cy(10), H, 90)       # 西楼梯朝云海的侧面
        s.put(stairs(2 * P, carpet=1.7), 0, cy(13), 0, 0); s.ramp(-P, P, vy(13), vy(14), 0, H)                                                                                                        # 中殿大楼梯
        for t in (-1, 1): s.put(stair_rail(), t * 5.95, cy(13), 0, 0); s.put(stair_rail(), t * 2.35, cy(13), 0, 0); s.col.box(*sorted((t * 5.7, t * 6.6)), vy(13), vy(14), 0, H + 4.2)
        for t in (-1, 1): s.col.box(t * 2.35 - .18, t * 2.35 + .18, vy(13) + .1, vy(14) - .1, 0, H + 1.3)

    def ramp(s, x0, x1, y0, y1, z0, z1):
        q = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1)]; s.col.quad(*(q if y1 > y0 else q[::-1]))

    # ================================================================ 小件的通用摆法
    def thing(s, part_, x, y, z=0., rot=0, col=None, **k):
        """带碰撞的家具：col=(宽,深,高) 或半径。"""
        s.put(part_, x, y, z, rot, **k)
        if isinstance(col, tuple): s.col.cbox(x, y, col[0], col[1], z, z + col[2], rot)
        elif col: s.col.cyl(x, y, col, z, z + 2.2, 8)
    def client(s, x, y, z=0., rot=0, kind=None): k = kind or s.rs.choice('ab'); s.put(client(k), x, y, z, rot); s.col.cbox(x, y, .46, .40, z, z + 1.7, rot) if k != 's' else None
    def switch(s, id_, x, y, z, rot, kind, scr='scr_ticket'):
        """开关：机器正面朝 rot；layout 里的 pos 是机器前 0.95 米的站位，model 是机器自己的位置。"""
        if kind == 'terminal': s.thing(terminal(scr), x, y, z, rot, (1.24, 1.04, 2.0))
        elif kind == 'lever':
            s.thing(lever_base(), x, y, z, rot, (.84, .68, 1.1)); nm = 'A_Lever_' + id_.split('_')[-1] if id_.startswith('lever') else 'A_Lever_B' + id_[-1]; g = Geo(); g.put(lever_arm(), tilt=-32); q = Geo(); q.put(g, rot=rot); a = {0: (1, 0, 0), 90: (0, 0, 1), 180: (-1, 0, 0), 270: (0, 0, -1)}[rot % 360]; s.move(nm, q, x, y, z + .80, 'turn', a, 64, .5, 'switch'); s.swpos.setdefault(id_, []).append(nm)
        elif kind == 'plate': s.put(plate_base(), x, y, z); s.move('A_Plate_3', plate_top(), x, y, z + .02, 'slide', (0, -1, 0), .05, .25, 'switch'); s.swpos.setdefault(id_, []).append('A_Plate_3')
        q = math.radians(rot); d = 0. if kind == 'plate' else .95; px, py = x + math.sin(q) * d, y - math.cos(q) * d; sw = next(w for w in s.m.switches if w['id'] == id_)
        s.lay['switches'].append(dict(id=id_, kind=kind, pos=s.u(px, py, z), yaw=yaw_of(rot), opens=list(sw['opens']) + s.swpos.get(id_, []), model=s.u(x, y, z)))
    @staticmethod
    def u(x, y, z=0.): return [round(float(x), 3), round(float(z), 3), round(float(y), 3)]
    def note(s, id_, x, y, z, rot, text): s.thing(note_stand(), x, y, z, rot, .24); q = math.radians(rot); s.lay['notes'].append(dict(id=id_, pos=s.u(x + math.sin(q) * .8, y - math.cos(q) * .8, z), yaw=yaw_of(rot), text=text))
    def chest(s, x, y, z, rot, tier): s.lay['chests'].append(dict(id='chest_%02d' % (len(s.lay['chests']) + 1), pos=s.u(x, y, z), yaw=yaw_of(rot), tier=tier))
    def beacon(s, id_, x, y, z, rot, d=1.25, solid=True):
        """长明灯塔：模型自带。layout 的 pos 是它跟前站得住的点，model 是灯塔自己的位置。"""
        g = Geo(); beacon(g); s.thing(g, x, y, z, 0, .64 if solid else None); q = math.radians(rot); s.lay['beacons'].append(dict(id=id_, pos=s.u(x + d * math.sin(q), y - d * math.cos(q), z), model=s.u(x, y, z))); s.lay['lamps'].append(dict(pos=s.u(x, y, z + 1.9), color='#FFE6B0', range=9, kind='lantern'))
    def tubes(s, pts, r=.30): s.put(tube_run(tuple(tuple(p) for p in np.array(pts) - pts[0]), r), *pts[0])

    # ================================================================ 一区
    def zone1(s):
        s.put(exit_portal(), 0, 0, 0, 180); s.col.box(-P, P, -.3, .55, 0, 9); s.lay['doors'].append(dict(id='exit', name='出口（维护中）', pos=s.u(0, 1.0), yaw=180, width=5.0)); s.nopost.discard((9, 0))
        s.put(medallion(5.2), 0, P + .6, .012)
        # 桥：横穿云海的白桥
        y0, y1 = vy(2), vy(7); n = 5
        for i in range(n): s.put(floor_plate('WE'), 0, y0 + P * (i + .5))
        s.col.quad((-A, y0, 0), (A, y0, 0), (A, y1, 0), (-A, y1, 0)); g = Geo(); quad(g, (-A, -2.7, 0), (0, -2.7, 0), (0, 2.7, 0), (-A, 2.7, 0), mat='M_Floor', uv=[(0, 0)] * 4); s.put(g, -A, cy(5)); s.col.quad((-P, cy(5) - 2.7, 0), (-A, cy(5) - 2.7, 0), (-A, cy(5) + 2.7, 0), (-P, cy(5) + 2.7, 0))
        for i in range(n):
            y = y0 + P * (i + .5)
            for t, rot in ((-1, 270), (1, 90)):
                s.put(fascia(P, 1.7), t * A, y, 0, rot)
                if t < 0 and i == 3: continue
                s.put(balustrade(), t * (A - .16), y, 0, 90); s.put(newel(), t * (A - .16), y - A)
        for t in (-1, 1): s.put(newel(), t * (A - .16), y1 - .3)
        for q in (-1, 1): s.put(balustrade(P / 2 - .2), -A - A / 2, cy(5) + q * 2.62); s.put(fascia(A, 1.7), -A - A / 2, cy(5) + q * 2.7, 0, 180 if q > 0 else 0); s.col.box(-P, -A + .1, *sorted((cy(5) + q * 2.5, cy(5) + q * 2.9)), 0, 4.2); s.put(newel(), -A + .16, cy(5) + q * 2.86); s.put(balustrade(.55), -A + .16, cy(5) + q * 3.05, 0, 90)
        s.col.box(A - .3, A + .1, y0, y1, 0, 4.2); s.col.box(-A - .1, -A + .3, y0, cy(5) - 2.6, 0, 4.2); s.col.box(-A - .1, -A + .3, cy(5) + 2.6, y1, 0, 4.2)
        for t in (-1, 1):                                                  # 广场北缘，桥头两侧
            x = t * (A + P / 4); s.put(balustrade(P / 2), x, y0 - .17); s.put(fascia(A, 2.6), x, y0, 0, 180); s.col.box(*sorted((t * A, t * P)), y0 - .3, y0 + .1, 0, 4.2)
        # 巨钟
        s.put(clock_gantry(), 0, vy(4)); z = 13.4; s.put(clock(), 0, vy(4), z)
        s.put(chain(14.6 + P - z - CLOCK_R - .62), 0, vy(4), 14.6 + P)
        s.move('A_Clock_Minute', clock_hand(3.75, .115), 0, vy(4), z, 'turn', (0, 0, -1), 360, 60, 'loop', repeat='restart'); s.move('A_Clock_Hour', clock_hand(2.55, .17), 0, vy(4), z, 'turn', (0, 0, -1), 360, 720, 'loop', repeat='restart')
        for q in (-1, 1): s.col.cbox(q * P, vy(4), 1.56, 1.56, -1, 14)
        # 通往二区的闸门两翼
        for t in (-1, 1):
            for rot in (0, 180): [s.put(bay(s.pics(46.2, 1)[0], 'help', 1, i == 0), t * (A + A / 2), vy(7), i * H, rot) for i in (0, 1)]; g = Geo(); entab(g, -A / 2, A / 2, .30, 0); s.put(g, t * (A + A / 2), vy(7), H2, rot)
            s.put(fascia(A, 2.6), t * (A + A / 2), vy(7), 0, 0); s.col.box(*sorted((t * A, t * P)), vy(7) - .42, vy(7) + .42, 0, H2)
        e = dict(ax='h', c=9, r=7, x=0, y=vy(7)); s.gate('A_Pass_2', 0, vy(7), 0, 0, 'gate_P', 'led4', 'mist')
        # 广场
        s.switch('ticket_a', -11.7, 3.3, 0, 90, 'terminal'); s.beacon('beacon_plaza', 11.7, 1.9, 0, 270)
        for x, y, r in ((-4.7, 11.9, 0), (4.7, 11.9, 0)): s.thing(standee('p1' if x < 0 else 'p3'), x, y, 0, r, .5)
        for i, (x, y, r) in enumerate(((-8.8, 5.4, 300), (-7.7, 5.9, 296), (-6.6, 5.6, 284))): s.client(x, y, 0, r, 'aba'[i])
        for q in (-1, 1): s.thing(topiary('ball'), q * 5.6, 1.7, 0, 0, .75)
        for x in (8.2,): s.thing(seat_row(4), x, 12.0, 0, 0, (2.5, .8, .95)); s.client(x - .3, 12.0 + .02, 0, 0, 's')
        # 候诊厅（西北）
        for y in (27.4, 30.2, 33.0):
            for t, rot in ((-1, 270), (1, 90)): s.thing(seat_row(4, 'lilac' if t < 0 else 'mist'), -59.4 + t * .42, y, 0, rot, (2.5, .8, .95))
        for x, y, r in ((-59.86, 27.1, 270), (-58.94, 27.7, 90), (-59.86, 29.9, 270), (-58.94, 30.5, 90), (-59.86, 33.3, 270)): s.client(x, y, 0, r, 's')
        s.switch('ticket_b', -64.75, 36.3, 0, 90, 'terminal')
        for y in (25.3, 40.2): s.thing(topiary('cone'), -59.4, y, 0, 0, .75)
        # 填单厅
        for x in (-39.6, -34.4, -29.2, -24.0): s.thing(desk_form(), x + .6, 33.0, 0, 0, (3.3, 1.1, 1.2))
        for x, r in ((-38.4, 180), (-28.0, 0), (-34.1, 0)): s.client(x, 33 + (1.05 if r == 0 else -1.05), 0, r)
        # 叫号厅
        s.thing(led_tower(), 33, 26.4, 0, 0, (2.5, 2.5, 7.6))
        for qx in (-1, 1):
            for qy in (-1, 1):
                for i in range(3): x, y = 33 + qx * 6.6, 26.4 + qy * (5.0 + i * 1.55); s.thing(seat_row(5, ('lilac', 'mist')[i % 2]), x, y, 0, 0 if qy > 0 else 180, (3.1, .8, .95)); [s.client(x - 1.2 + .6 * k, y + .02 * qy, 0, 0 if qy > 0 else 180, 's') for k in range(5) if (i * 5 + k * 3 + qx + 2 * qy) % 9 == 0]
        # 贵宾候号室
        s.switch('ticket_c', 9.9, 38.05, 0, 0, 'terminal')
        for y in (16.3, 30.4, 34.6): s.thing(seat_row(3, 'gold'), 18.6, y, 0, 270, (1.9, .8, .95))
        for y in (18.8, 27.5): s.thing(topiary('ball'), 18.5, y, 0, 0, .75)
        s.put(carpet_strip(21), 13.2, 26.0, 0); s.client(18.58, 30.4, 0, 270, 's')
        # 巷子里的零星摆设和字条
        s.switch('lever_1', -9.9, 34.2, 0, 180, 'lever')
        for x, y, r in ((-59.4, 12.68, 0), (-33.0, 25.66, 0), (-20.2, 40.34, 180), (65.26, 13.2, 270), (52.8, 40.34, 180)): s.thing(standee('p%d' % (1 + int(abs(x)) % 6)), x, y, 0, r, (1.1, .5, 2.2))
        for i in range(4): s.client(-52.0 + i * 1.25, 20.32 + .05 * (i % 2), 0, 90, 'abab'[i])
        for i in range(4): s.client(43.4 + i * 1.2, .76 + .05 * (i % 2), 0, 270, 'baab'[i])
        for x, y, w, rot in ((-9.9, 13.2, 'way1', 0), (9.9, 13.2, 'way2', 0), (-9.9, 19.8, 'way1', 0), (-29.7, 26.4, 'way8', 0), (46.2, 29.7, 'way2', 90)): s.put(sign_gantry(w), x, y, 0, rot)

    # ================================================================ 二区
    def zone2(s):
        for j in (8, 10, 12): s.put(rib(2 * P, 4.4), 0, vy(j), 4 * H + 1.26)
        for j, w in ((8, 'way3'), (12, 'way5')): s.put(hang_sign(w, 4.6, 8.4), 0, vy(j), 11.3)
        s.put(carpet_strip(6 * P - .6), 0, vy(10), 0)
        # 天桥
        z = H2; g = Geo(); quad(g, (-P, -2.7, 0), (P, -2.7, 0), (P, 2.7, 0), (-P, 2.7, 0), mat='M_Floor', uv=[(0, 0)] * 4); s.put(g, 0, cy(10), z); s.put(soffit(2 * P, 5.4), 0, cy(10), z); s.col.quad((-P, cy(10) - 2.7, z), (P, cy(10) - 2.7, z), (P, cy(10) + 2.7, z), (-P, cy(10) + 2.7, z)); s.col.quad((P, cy(10) - 2.7, z - .45), (-P, cy(10) - 2.7, z - .45), (-P, cy(10) + 2.7, z - .45), (P, cy(10) + 2.7, z - .45))
        for t in (-1, 1): [s.put(balustrade(), q * A, cy(10) + t * 2.63, z) for q in (-1, 1)]; [s.put(slab_edge(), q * A, cy(10) + t * 2.7, z, 180 if t > 0 else 0) for q in (-1, 1)]; s.col.box(-P, P, *sorted((cy(10) + t * 2.53, cy(10) + t * 2.85)), z, z + 4.2)
        # 中殿里排队的人
        for x, y, r, k in ((-5.0, 52.0, 270, 'a'), (-3.9, 52.1, 270, 'b'), (5.0, 56.3, 90, 'b'), (3.9, 56.2, 90, 'a'), (5.0, 78.0, 90, 'a'), (-5.0, 78.6, 270, 'b'), (-3.9, 78.5, 270, 'a')): s.client(x, y, 0, r, k)
        s.switch('lever_2', -4.9, 48.0, 0, 90, 'lever'); s.beacon('beacon_nave', 12.0, 51.6, 0, 270)
        # 文件分拣室
        s.switch('ticket_d', -14.9 - .3, 70.6, 0, 0, 'terminal'); s.switch('lever_4', -11.7, 68.0, 0, 90, 'lever')
        # 后台、档案室
        s.switch('lever_5', 15.0, 61.2, 0, 90, 'lever'); s.spiral_()
        for x, y in ((25.7, 71.9),): s.put(tube_run(((0, 0, 0), (0, 0, 7.0)), .30), x, y, 0, 90); s.col.cbox(x, y, .7, .7, 0, 7)
        s.thing(topiary('cone'), 19.4, 84.6, 0, 0, .75)
        # 上层：云桥的拉杆
        s.switch('bridge_1', 21.6, 49.5, H2, 90, 'lever'); s.switch('bridge_2', -64.4, 48.2, H2, 180, 'lever'); s.switch('bridge_3', cx(2), cy(9), H2, 0, 'plate'); s.beacon('beacon_upper', -7.8, 47.4, H2, 180)
        s.bridges(); s.fall(); s.canyon(); s.piping()

    def spiral_(s):
        x, y = cx(13), cy(9); a0, turn, n = 145., 650., 46; s.put(spiral(n, H2, .95, 2.9, a0, turn), x, y, 0); C = lambda r, a, z: (x + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a)), z); q = Geo(); r0 = .95
        l = [(r0 * math.cos(math.radians(75)), r0 * math.sin(math.radians(75))), (.95, A), (-2.9, A), (-2.9, 1.35), (r0 * math.cos(math.radians(155)), r0 * math.sin(math.radians(155)))]
        q.add([(*p, H2) for p in l] + [(*p, H2 - .32) for p in l], [(0, 1, 2), (0, 2, 3), (0, 3, 4), (7, 6, 5), (8, 7, 5), (9, 8, 5)], [[(0, TRIM['white'][0] + .1)] * 3] * 6)
        for i in (2, 3): a, b = l[i], l[(i + 1) % 5]; quad(q, (*a, H2 - .32), (*b, H2 - .32), (*b, H2), (*a, H2), 'white')
        s.put(q, x, y, 0); s.put(balustrade(1.95), x - 2.82, y + 2.33, H2, 90); s.put(balustrade(1.9), x - 1.95, y + .92, H2, 24)
        m = 26; w0, w1 = r0 + .05, 2.86
        for i in range(m):
            a, b = a0 + turn * i / m, a0 + turn * (i + 1) / m; za, zb = H2 * i / m + .16, min(H2, H2 * (i + 1) / m + .16); s.col.quad(C(w0, a, za), C(w1, a, za), C(w1, b, zb), C(w0, b, zb)); s.col.quad(C(w1, a, za - .3), C(w0, a, za - .3), C(w0, b, zb - .3), C(w1, b, zb - .3)) if i > 2 else None
            s.col.quad(C(w1, b, zb - .3), C(w1, a, za - .3), C(w1, a, za + 3.3), C(w1, b, zb + 3.3)); s.col.quad(C(w1 + .06, a, max(0, za - .3)), C(w1 + .06, b, max(0, zb - .3)), C(w1 + .06, b, zb + 1.2), C(w1 + .06, a, za + 1.2)) if i > 0 else None
        s.col.quad(C(w0, a0 - 17, 0), C(w1, a0 - 17, 0), C(w1, a0, .16), C(w0, a0, .16))                                          # 第一级前面的缓坡
        s.col.cyl(x, y, r0 + .04, 0, H2 + 4, 12); L = [C(0, 0, H2)[:2]]; p = [(x + a, y + b) for a, b in l]
        s.col.quad(*[(*k, H2) for k in p[:4]]); s.col.quads.append(tuple((*k, H2) for k in (p[0], p[3], p[4]))); s.col.box(x - 3.0, x - 2.72, y + 1.2, y + A, H2 - .3, H2 + 4.2); s.col.cbox(x - 1.95, y + .92, 1.95, .2, H2 - .3, H2 + 4.2, 24); s.col.box(x + .95, x + A, y + 3.08, y + A, H2 - .3, H2 + 4.2); s.put(balustrade(2.35), x + 2.12, y + 3.14, H2, 0)

    def bridges(s):
        for nm, x, y, L, rot, off, ax, amt in (('A_Cloud_Bridge_1', vx(16), cy(10), 2 * P, 90, (0, 13.2), (0, 0, -1), 13.2), ('A_Cloud_Bridge_2', cx(2), cy(8), P, 0, (9.9, 0), (-1, 0, 0), 9.9), ('A_Cloud_Bridge_3', cx(1), cy(9), P, 90, (0, 9.2), (0, 0, -1), 9.2)):
            g = Geo(); g.put(cloud_bridge(round(L - .04, 3)), rot=rot); g.put(cloud(int(nm[-1]), 9, 5, True), 0, 0, -2.6, rot, sc=(.62, .50 * L / 5, .62) if rot == 0 else (.62, .5 * L / 5, .62)); w, d = 2.7, L / 2; b = [(-w, w, -d, d, -.45, 0), (-w, -w + .18, -d, d, 0, 4.2), (w - .18, w, -d, d, 0, 4.2)]; b = b if rot == 0 else [(q[2], q[3], q[0], q[1], q[4], q[5]) for q in b]; s.move(nm, g, x + off[0], y + off[1], H2, 'slide', ax, amt, 5.0, 'switch', b)

    def fall(s):
        y = vy(12) - .32; z = 21.4
        for x, w in ((-54.4, 5.6), (-46.2, 7.4), (-38.0, 5.6)): s.put(letter_slot(w, 1.5), x, y, z - .1)
        for i, (x, w, o, zt) in enumerate(((-47.9, 5.2, .0, z + .9), (-44.2, 5.0, .5, z + .7), (-54.2, 4.6, .25, z + .6), (-38.2, 4.6, .3, z + .6), (-50.9, 3.0, .9, z + .2), (-41.0, 3.0, .8, z + .25))): s.put(slip_fall(w, zt + 7.4, i, 2.2 + (i % 3) * .35), x, y - .25 - o, zt)
        s.put(slip_mound(11.5, 5.2, 3.0), -46.2, 72.6, -7.0); s.put(slip_mound(6., 4., 1.8, 1), -54.8, 71.8, -7.0); s.put(slip_mound(6., 4., 1.8, 2), -37.4, 72.2, -7.0)
        for v, (x, yy, z_, n, sx, sy, sz, w) in enumerate(((-46.2, 72.0, -5.6, 70, 11, 3.0, 5.0, .62), (-46.2, 70.5, 0., 44, 10, 4.0, 15., .50), (-46.2, 76.0, 20.5, 30, 9, 1.6, 3.4, .55))): s.put(slip_cloud(n, sx, sy, sz, v, w), x, yy, z_)
        s.lay['sounds'].append(dict(kind='river', pos=s.u(-46.2, 74, 4), radius=26))

    def canyon(s):
        for x, y, z, rot, sc, it, pose in ((39.6, 57.0, -5.6, -60, 4.6, 'bell', 'waiter'), (36.8, 78.6, -5.4, -100, 4.0, 'slips', 'waiter')): s.put(arm(pose, it, 420), x, y, z, rot, sc=sc)
        for x, y, z, rot, sc, it in ((-38.6, 61.0, -6.0, -140, 4.4, 'cup'), (-55.6, 66.5, -7.0, -60, 3.6, 'star')): s.put(arm('waiter', it, 420), x, y, z, rot, sc=sc)
        s.thing(urn_g(.95), 47.6, 77.6, H, 0, .5)

    def piping(s):
        W = s.tubes; W([(-5.95, 47.2, 15.05), (-5.95, 85.0, 15.05)]); W([(5.95, 47.2, 15.05), (5.95, 85.0, 15.05)]); el = lambda x0, x1, y, z0, z1, r: [(x0, y, z0)] + [(x0 + (1 if x1 > x0 else -1) * r * (1 - math.cos(a)), y, z1 - r + r * math.sin(a)) for a in (0, .4, .8, 1.2, math.pi / 2)]
        W(el(-62.7, 0, 56.1, 16.3, 17.4, .9) + el(6.6, 0, 56.1, 16.3, 17.4, .8)[::-1], .36); W(el(-6.6, 0, 59.4, 16.3, 17.4, .8) + [(52.7, 59.4, 17.4)], .36); W(el(-26.4, 0, 66.0, 5.35, 7.75, .9) + [(-13.9, 66.0, 7.75)]); s.put(tube_stand(), -26.4, 66.0, 5.09); s.put(tube_stand(False), -19.8, 66.0, 5.09)          # 分拣室这根弯下来插进柜墙的墩顶
        for i, (x0, x1, y, z) in enumerate(((-61.2, 5.2, 56.1, 17.4), (-5.2, 51.6, 59.4, 17.4))): s.move('A_Capsule_%d' % (i + 1), capsule(), x0, y, z, 'slide', (1, 0, 0), round(x1 - x0, 2), 9.0, 'loop', repeat='restart')

    # ================================================================ 三区
    def zone3(s):
        z = H; e = dict(ax='h', c=9, r=14, x=0, y=vy(14))
        # 大楼梯尽头的凯旋门
        s.gate('A_Pass_3', 0, vy(14), z, 0, 'gate_P', 'led8', 'mist')
        for t in (-1, 1):
            for rot in (0, 180): [s.put(bay(('w_wide', 'w_blank')[i], 'helpx', 1, i == 0), t * (A + A / 2), vy(14), z + i * H, rot) for i in (0, 1)]; g = Geo(); entab(g, -A / 2, A / 2, .30, 0); s.put(g, t * (A + A / 2), vy(14), z + H2, rot)
            s.col.box(*sorted((t * A, t * P)), vy(14) - .42, vy(14) + .42, 0, z + H2)
        s.switch('lever_3', -4.9, 93.2, z, 180, 'lever')
        for c in (1, 2, 4, 5):                                             # 花架骑在石墩上，四座连着、中间断一格透天
            for x, d in ((vx(c), False), (vx(20 - c), True)): s.put(pergola(c, dead=d), x, cy(19), z, 90)
        for r in (16, 18): s.put(pergola(r), cx(6), vy(r), z, 0); s.put(pergola(r, dead=True, base=(6.95, 5.0)), cx(13), vy(r), z, 0)
        for side in (-1, 1): s.garden(side)
        # 中庭花瓮
        for x in (-64.3, 64.3): s.thing(topiary('cone'), x, 94.1, z, 0, .75)
        # 塌掉的一段（镜像路线断在这里）
        rs = random.Random(5); g = Geo(); [shard(g, rs.uniform(-.8, 1.9), rs.uniform(-2.9, 2.9), rs.uniform(.12, 1.7) * (1 - abs(k - 13) / 30), rs.uniform(.4, .95), rs, .16) for k in range(26)]; s.put(g, vx(15), cy(15), z); s.col.box(vx(15) - 1.35, vx(15) + 1.9, vy(15), vy(16), z, z + 5)
        g = Geo(); [shard(g, rs.uniform(-3, 3), rs.uniform(-3, 3), rs.uniform(7.7, 12.5), rs.uniform(.25, .7), rs, .12) for k in range(16)]; s.put(g, cx(14), cy(17), z)       # 裂缝里往上飘的碎墙

    def garden(s, side):
        """中庭花园：西边完整，东边是它枯掉的镜像。"""
        z = H; dead = side > 0; x, y = side * 49.5, cy(17); rs = random.Random(3 + dead)
        for dx in (-1, 1):
            for dy in (-1, 1):
                X, Y = x + dx * 6.3, y + dy * 6.3
                if dead and dx < 0 < dy:                                  # 裂缝吞掉的一角：花坛没了，剩几块碎边，路从这儿进来
                    g = Geo(); [shard(g, 2.6 * math.cos(a) + rs.uniform(-.3, .3), 2.6 * math.sin(a) + rs.uniform(-.3, .3), rs.uniform(.03, .08), rs.uniform(.14, .34), rs, .07) for a in np.arange(9) / 9 * 2.2 + .9]; s.put(g, X, Y, z); continue
                s.thing(flower_bed(4.2, 4.2, 3 + dx + 2 * dy, dead), X, Y, z, 0, (4.2, 4.2, 1.2)); s.put(arm('waiter', {(-1, -1): 'bell', (1, -1): 'cup', (-1, 1): 'slips', (1, 1): 'none_star' if dead else 'star'}[(dx, dy)]), X, Y, z + (.9 if not dead else .5), -90 + 40 * dx * dy + (180 if dy > 0 else 0), sc=2.1 + .25 * dx, tilt=0 if not dead or dx * dy > 0 else 24)
        s.put(medallion(3.5), x, y, z + .012)
        sw = 'rate_east' if dead else 'rate_west'; s.switch(sw, x, y + .6, z, 0, 'terminal', 'scr_rate')
        # 机器后面最大的一只手臂，举着星星
        q = Geo(); lathe(q, [(1.9, 0), (1.9, .5), (1.75, .62), (1.55, .64), (1.50, 1.1), (0, 1.12)], 20, ['marble', 'gold', 'white', 'white', 'pearl']); s.put(q, x, y + 5.2 - .3, z); s.col.cyl(x, y + 4.9, 1.95, z, z + 5, 12); s.put(arm('waiter', 'none_star' if dead else 'star', 1300), x, y + 4.9, z + 1.3, -90, sc=4.3)
        if dead: g = Geo(); [shard(g, rs.uniform(-8, 8), rs.uniform(-8, 8), rs.uniform(7.8, 11.5), rs.uniform(.2, .55), rs, .1) for _ in range(10)]; s.put(g, x, y, z)
        for dx in (-1, 1): s.thing(topiary('ball'), x + dx * 3.4, y - 8.4, z, 0, .75) if not dead else s.thing(urn_g(1.15), x + dx * 3.4, y - 8.4, z, 0, .55)
        for dx, yy, rot in ((-3.1, 1.6, 0), (3.1, 1.6, 0)): s.client(x + dx, y - 3.7, z, 160 if dx < 0 else 200, 'a' if dx < 0 else 'b')
        s.thing(seat_row(3, 'mist' if dead else 'gold'), x + side * 8.75, y, z, 90 if side < 0 else 270, (1.9, .8, .95))          # 正对手臂的长椅，靠着外侧树篱
        s.switch('lever_7' if dead else 'lever_6', x - side * 2.5, cy(15) - .6, z, 270 if side < 0 else 90, 'lever'); s.thing(standee('p6' if dead else 'p2'), x + side * 8.45, y + 2.5, z, 90 if side < 0 else 270, (1.1, .5, 2.2))

    # ================================================================ 头目厅
    def boss(s):
        z = H; x, y = mz.BOSS_C; n = 24; s.put(amphitheatre(), x, y, z); g = Geo(); rr = [4.0, 6.2, 9.0, 11.4, 14.62]; m = 48
        for i in range(m):
            a, b = i / m * math.tau, (i + 1) / m * math.tau
            for r0, r1, st in zip(rr, rr[1:], (None, None, None, None)):
                q = [(r0 * math.cos(a), r0 * math.sin(a), 0), (r1 * math.cos(a), r1 * math.sin(a), 0), (r1 * math.cos(b), r1 * math.sin(b), 0), (r0 * math.cos(b), r0 * math.sin(b), 0)]; quad(g, *q, mat='M_Floor', uv=[(0, 0)] * 4)
        s.put(g, x, y, z); s.put(medallion(9.0, True), x, y, z + .012); s.put(service_tower(), x, y, z); s.put(paper_tape(), x, y, z)
        ri = 14.5 / math.cos(math.pi / n); an = [math.radians(-90 + 360 / n * (i + .5)) for i in range(n)]; w = [(x + (ri - .30) * math.cos(a), y + (ri - .30) * math.sin(a)) for a in an]
        s.col.quads.append(tuple((*w[i], z) for i in (0, 1, 2)))
        for i in range(2, n - 1): s.col.quads.append(tuple((*w[k], z) for k in (0, i, i + 1)))
        for i in range(1, n - 2): s.col.quad((*w[i + 1], z), (*w[i], z), (*w[i], z + 6), (*w[i + 1], z + 6)) if 1 <= i < n - 2 else None
        s.col.cyl(x, y, 4.42, z, z + 7, 16)
        # 门廊：两道闸门
        y0, y1 = vy(15), y - 13.2; g = Geo(); quad(g, (-A, y0, 0), (A, y0, 0), (A, y1 + .3, 0), (-A, y1 + .3, 0), mat='M_Floor', uv=[(0, 0)] * 4); s.put(g, 0, 0, z, at=(0, 101)); s.col.quad((-P, y0, z), (P, y0, z), (P, y1 + .9, z), (-P, y1 + .9, z))
        s.gate('A_Gate_West', 0, y0 + .45, z, 0, 'gate_W', 'led6'); s.gate('A_Gate_East', 0, y0 + 3.75, z, 0, 'gate_E', 'led7')
        for t in (-1, 1):                                                  # 门楼两侧的实墙，开着空白的窗
            h = 3 * H
            for i in range(3): s.put(window_storey((('w_blank', 'w_back'), ('w_dark', 'w_blank'), ('w_dark2', 'w_dark'))[i], ('helpx', 'helpn'), 1 if i == 0 else 2, i == 0), t * (A + .3), y0 + 2.2, z + i * H, 90 if t < 0 else 270, sc=(4.6 / P, 1, 1)); s.put(bay(('w_wide', 'w_dark', 'w_blank')[i], 'help', 1, i == 0) if i or t < 0 else niche(), t * (A + 1.65 + .3), y0, z + i * H, 0); s.put(bay(('w_blank', 'w_dark2', 'w_dark')[i], 'helpn', 2, i == 0), t * (A + 1.1 + .3), y0 + 4.55, z + i * H, 180, sc=(.66, 1, 1))
            for rot, X, Y, L in ((90 if t < 0 else 270, t * (A + .3), y0 + 2.2, 4.6), (0, t * (A + 1.95), y0, 3.3), (180, t * (A + 1.4), y0 + 4.55, 2.2)): g = Geo(); entab(g, -L / 2, L / 2, .30, 0); s.put(g, X, Y, z + h, rot)
            g = Geo(); quad(g, *[(p[0], p[1], z + h + 1.05) for p in ((min(t * 3.6, t * 7), y0), (max(t * 3.6, t * 7), y0), (max(t * 3.6, t * 7), y0 + 4.6), (min(t * 3.6, t * 7), y0 + 4.6))], 'pearl'); s.put(g, 0, 0, at=(0, 101)); g = Geo(); face(g, [(0, 0), (4.6, 0), (4.6, h), (0, h)], 0, uv_trim('white', 0, h)); s.put(g, t * 6.95, y0 if t > 0 else y0 + 4.6, z, 90 if t > 0 else 270)
            for i, yy in enumerate((y0, y0 + 4.5)): s.put(win_pier(h + 1.2), t * 3.75, yy, z)
            s.col.box(*sorted((t * (A - .02), t * 7.0)), y0 - .45, y0 + 4.9, z, z + 8)
        s.beacon('beacon_court', A + 1.95, y0 + .55, z, 0, 1.75, False)
        # 从塔身和看台里伸出来的手臂
        for i, (a, r, h, sc, it) in enumerate(((-62, 3.0, 4.4, 1.8, 'slips'), (-14, 3.0, 5.4, 1.9, 'cup'), (40, 3.0, 4.6, 1.8, 'bell'), (104, 3.0, 5.2, 1.9, 'none_star'), (160, 3.0, 4.4, 1.8, 'slips'), (-122, 3.0, 5.6, 1.8, 'bell'), (-40, 2.2, 10.0, 2.0, 'none_star'), (75, 2.0, 9.6, 2.0, 'star'), (-155, 2.2, 9.8, 2.0, 'cup'))): q = math.radians(a); s.put(arm('offer', it, 400), x + r * math.cos(q) + 1.3 * math.cos(q), y + r * math.sin(q) + 1.3 * math.sin(q), z + h, a, sc=sc)
        for i, a in enumerate((-45, 15, 70, 112, 165, 225)): q = math.radians(a); s.put(arm('waiter', ('star', 'bell', 'slips', 'cup', 'none_star', 'bell')[i], 380), x + 17.6 * math.cos(q), y + 17.6 * math.sin(q), z + 9.6, a + 180, sc=3.0)
        s.put(slip_cloud(56, 13, 13, 9., 9, .5), x, y, z + 7.4); s.lay['boss'] = dict(pos=s.u(0, 108.6, z), yaw=180, radius=13); s.lay['lamps'] += [dict(pos=s.u(x + 9.5 * math.cos(q), y + 9.5 * math.sin(q), z + 5), color='#E9DFFF', range=14, kind='indoor') for q in np.arange(4) / 4 * math.tau + .78]
        for sx in (-1, 1):                                                  # 圆厅四角的空洞里竖起的手
            for yy, sc, it in ((104.0, 4.6, 'bell' if sx < 0 else 'none_star'), (130.4, 4.2, 'cup' if sx < 0 else 'slips')): s.put(arm('waiter', it, 380), sx * 17.6, yy, z - 2.0, -90 if yy < 110 else 90, sc=sc)

    # ================================================================ 云
    def clouds(s):
        rs = random.Random(77); g = lambda v, lo=True: cloud(v % 5, 7 if lo else 9, 4 if lo else 5)
        sea = Geo(); q = 11.
        for x0, x1, y0, y1 in ((-P, P, vy(2), vy(7)), (vx(1), vx(5), vy(8), vy(12)), (vx(15), vx(17), vy(8), vy(13))):                         # 洞底的云面
            nx, ny = max(1, round((x1 - x0) / 6.6)), max(1, round((y1 - y0) / 6.6))
            for i in range(nx):
                for j in range(ny): a, b, c, d = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx, y0 + (y1 - y0) * j / ny, y0 + (y1 - y0) * (j + 1) / ny; k = Geo(); quad(k, (a, c, -8.2), (b, c, -8.2), (b, d, -8.2), (a, d, -8.2), mat='M_Cloud', uv=[(X / 19.8, Y / 19.8) for X, Y in ((a, c), (b, c), (b, d), (a, d))]); s.put(k, 0, 0, at=((a + b) / 2, (c + d) / 2))
        for i, y in enumerate((16.4, 22.6, 29.4, 36.0, 42.6)):             # 一区云海：贴着桥两侧
            for t in (-1, 1): s.put(g(i + (t > 0), False), t * (4.95 + rs.uniform(-.2, .3)), y + rs.uniform(-1.4, 1.4), -4.6 + rs.uniform(-.5, .9), 90 + rs.uniform(-12, 12), sc=(.92, .50, rs.uniform(.80, 1.10)))
            s.put(g(i + 2, True), 0, y + 2, -6.4, rs.uniform(0, 360), sc=(1., 1., .8))
        for i, (x, y, z, k) in enumerate(((-55.5, 57.0, -7.4, 1.15), (-41.5, 56.6, -7.0, 1.25), (-36.4, 64.5, -7.6, 1.2), (-56.6, 67.2, -7.8, 1.1), (-44.2, 66.8, -7.7, 1.3), (-49.8, 75.6, -7.4, 1.3), (-38.8, 74.8, -7.2, 1.2), (-57.0, 76.4, -7.3, 1.0), (-51.0, 58.0, -6.4, .7), (-35.8, 55.4, -5.9, .7))): s.put(g(i), x, y, z, rs.uniform(0, 360), sc=k)
        for i, (x, y, z, k) in enumerate(((36.4, 56.0, -7.2, 1.15), (42.8, 61.8, -7.4, 1.15), (36.6, 67.0, -7.5, 1.1), (42.4, 72.8, -7.0, 1.1), (37.0, 79.2, -7.2, 1.1), (42.6, 83.0, -6.8, .95), (43.4, 55.0, -5.4, .7))): s.put(g(i + 1), x, y, z, rs.uniform(0, 360), sc=k)
        for (c, r), z in (((4, 0), .4), ((18, 2), .6), ((15, 6), 1.0), ((16, 6), .2)): s.put(g(c), cx(c), cy(r), z, 20 * c, sc=(.78, .95, 1.3))
        for sx in (-1, 1):                                                  # 圆厅四角
            for yy, k in ((102.6, .95), (108.2, .6), (127.6, .7), (130.2, .9)): s.put(g(int(yy)), sx * (16.9 if k > .8 else 18.6), yy, H - 1.6, 90 if k < .8 else 30, sc=(k, k * .62, k))
        ring = []                                                           # 外圈：从拱窗往外看，云就贴在脚边
        for i in range(11): y = 5 + i * 12.4; ring += [(-68.2, y, 90), (68.2, y + 3, 90)]
        for i in range(10): x = -60 + i * 13.3; ring += [(x, 134.2, 0)] + ([(x, -2.0, 0)] if abs(x) > 9 else [])
        for i, (x, y, rot) in enumerate(ring): zz = 0. if y < 46 else (H if y > 92 else 1.5); s.put(g(i, True), x + rs.uniform(-.1, .1), min(y, 130.5) if rot else y, zz - 1.7 + rs.uniform(-.7, 1.0), rot, sc=(1.5, .34, rs.uniform(.95, 1.4)))

    # ================================================================ layout.json
    def layout(s):
        L = s.lay; m = s.m; u = s.u; nodes, edges, adj = mz.graph(m); idx = {}; W = L['walk']
        def node(k, p): idx[k] = len(W['nodes']); W['nodes'].append([round(float(v), 3) for v in p])
        for k in nodes: node(k, mz.node_pos(m, k))
        for a, b, w, g, d in edges:
            if {a, b} == {(13, 9, 0), (13, 9, 2)}: continue
            W['edges'].append([idx[a], idx[b], w])
        x, y = cx(13), cy(9); prev = (13, 9, 0)                             # 旋转楼梯：沿螺旋补点
        for i in range(1, 14): a = math.radians(145 + 650 * i / 13.2); k = 'SP%d' % i; node(k, (x + 1.95 * math.cos(a), min(H2, H2 * i / 13.2 + .16), y + 1.95 * math.sin(a))) if i < 13 else None; W['edges'].append([idx[prev], idx[k] if i < 13 else idx[(13, 9, 2)], 1.7]); prev = k
        # 一格升一层的楼梯：半腰的点直连楼梯顶后面那格，直线会钻进踏步和地板 → 楼梯顶各补一点，编号排在最后
        for a, b in (('N13', 'C14'), ((19, 12, .5), (19, 11, 1)), ((19, 10, 1.5), (19, 9, 2)), ((0, 10, 1.5), (0, 9, 2))):
            p, q = mz.node_pos(m, a), mz.node_pos(m, b); t = (P / 2 + .1) / P; k = ('顶', a); node(k, (p[0] + (q[0] - p[0]) * t, q[1], p[2] + (q[2] - p[2]) * t))
            i, e = next((i, e) for i, e in enumerate(W['edges']) if {e[0], e[1]} == {idx[a], idx[b]}); W['edges'][i:i + 1] = [[e[0], idx[k], e[2]], [idx[k], e[1], e[2]]]
        s.idx = idx
        L['spawns'] += [dict(id='entry', pos=u(0, 2.4), yaw=0), dict(id='zone2', pos=u(9.9, 48.6), yaw=270), dict(id='zone3', pos=u(0, 95.7, H), yaw=0), dict(id='boss', pos=u(0, 106.2, H), yaw=0)]
        C = s.chest
        C(-42.2, 3.3, 0, 90, 1); C(-16.5, 38.3, 0, 0, 1); C(-8.6, 30.9, 0, 90, 2); C(-49.5, 38.3, 0, 0, 1); C(35.6, 9.9, 0, 90, 2); C(47.6, 77.4 - 1.2, H, 90, 2); C(15.2, 82.6, 0, 90, 2); C(-51.2, 64.9, H2, 0, 3); C(-24.2, 83.9, H, 180, 1); C(-36.3, 120.0, H, 180, 2); C(38.2, 104.0, H, 0, 3); C(49.5, 124.3, H, 0, 2); C(-62.7, 129.0, H, 90, 1)
        N = s.note; T = NOTES
        N('n1', -14.6, 1.6, 0, 180, T['n1']); N('n2', 31.4, 11.6, 0, 0, T['n2']); N('n3', 51.6, 24.9, 0, 0, T['n3']); N('n4', 21.0, 84.4, 0, 0, T['n4']); N('n5', -21.4, 84.3, H, 0, T['n5']); N('n6', -18.0, 84.4, H, 0, T['n6']); N('n7', 47.6, 74.2 - .4, H, 90, T['n7']); N('n8', -28.2, 107.1, H, 180, T['n8']); N('n9', 35.9, 100.6, H, 180, T['n9']); N('n10', 27.75, 124.1, H, 0, T['n10']); N('n11', -5.25, 98.28, H, 0, T['n11']); N('n12', 4.6, 105.7, H, 270, T['n12'])
        E = lambda id_, z, *ks: L['enemies'].append(dict(id=id_, zone=z, route=[idx[k] for k in ks]))
        E('e01', 1, (3, 1, 0), (4, 1, 0), (5, 1, 0), (6, 1, 0)); E('e02', 1, (2, 2, 0), (3, 2, 0), (4, 2, 0), (5, 2, 0), (6, 2, 0)); E('e03', 1, (3, 3, 0), (4, 3, 0), (5, 3, 0), (6, 3, 0)); E('e04', 1, (3, 6, 0), (4, 6, 0), (5, 6, 0), (6, 6, 0)); E('e05', 1, (15, 0, 0), (16, 0, 0), (17, 0, 0), (18, 0, 0)); E('e06', 1, (19, 2, 0), (19, 3, 0), (19, 4, 0), (19, 5, 0)); E('e07', 1, (12, 6, 0), (13, 6, 0), (14, 6, 0))
        E('e08', 2, 'N8', 'N9', 'N10', 'N11'); E('e09', 2, (5, 8, 0), (5, 9, 0), (5, 10, 0), (5, 11, 0), (6, 11, 0)); E('e10', 2, (13, 13, 0), (14, 13, 0), (15, 13, 0), (16, 13, 0)); E('e11', 2, (14, 7, 2), (15, 7, 2), (16, 7, 2)); E('e12', 2, (3, 7, 2), (4, 7, 2), (5, 7, 2), (6, 7, 2)); E('e13', 2, (2, 13, 1), (3, 13, 1), (4, 13, 1))
        E('e14', 3, (2, 14, 1), (3, 14, 1), (4, 14, 1)); E('e15', 3, (0, 16, 1), (0, 17, 1), (0, 18, 1), (0, 19, 1), (1, 19, 1)); E('e16', 3, (6, 16, 1), (6, 17, 1), (6, 18, 1)); E('e17', 3, (15, 14, 1), (16, 14, 1), (17, 14, 1)); E('e18', 3, (19, 16, 1), (19, 17, 1), (19, 18, 1)); E('e19', 3, (17, 19, 1), (16, 19, 1), (15, 19, 1))
        L['spots'] += [dict(id='view_clock', kind='photo', name='观钟台', pos=u(-8.4, cy(4) - 1.2), yaw=60), dict(id='view_fall', kind='photo', name='回复单瀑布', pos=u(cx(2) + 1.4, cy(9) + 1.6, H2), yaw=10), dict(id='view_canyon', kind='look', name='峡谷看台', pos=u(48.4, cy(11) + 1.0, H), yaw=270), dict(id='behind_fall', kind='look', name='瀑布背后', pos=u(cx(2), cy(12) - 1.6, H), yaw=180), dict(id='garden_w', kind='look', name='满意度花园', pos=u(-49.5, 109.6, H), yaw=0), dict(id='garden_e', kind='look', name='枯掉的花园', pos=u(49.5, 109.6, H), yaw=0)]
        L['spots'] += [dict(id=i, kind='sit', name=n, pos=u(a, b, c + SEAT_Z), yaw=q) for i, n, a, b, c, q in (('sit_lounge', '候号厅长椅', -59.82, 32.7, 0, 270), ('sit_vip', '贵宾座', 18.6, 34.6, 0, 270), ('sit_garden_w', '花园长椅', -58.25, cy(17), H, 90), ('sit_garden_e', '枯花园长椅', 58.25, cy(17), H, 270))]
        L['stands'] += [dict(pos=u(a, b, c), yaw=yaw_of(r), pose=q, who=k) for a, b, c, r, q, k in ((-5.4, 5.9, 0, 280, 'queue', 'any'), (-61.4, 38.4, 0, 305, 'queue', 'elder'), (29.4, 24.6, 0, 125, 'stand', 'adult'), (-2.7, 52.1, 0, 270, 'queue', 'student'), (2.7, 56.2, 0, 90, 'queue', 'any'), (-36.0, 51.9, H2, 180, 'lean', 'adult'), (47.3, 75.4, H, 270, 'lean', 'student'), (-46.2, 109.4, H, 200, 'stand', 'child'), (46.2, 109.4, H, 160, 'phone', 'any'))]
        L['areas'] += [dict(name=n, center=[a, b], size=[c, d]) for n, a, b, c, d in (('取号大厅', 0, 23.1, 132, 46.2), ('排队区', -39.6, 9.9, 52.8, 19.8), ('候号厅', -59.4, 33, 13.2, 26.4), ('填单处', -29.7, 33, 26.4, 13.2), ('叫号厅', 33, 26.4, 26.4, 26.4), ('贵宾候号室', 13.2, 26.4, 13.2, 26.4), ('窗口长廊', 0, 69.3, 132, 46.2), ('文件分拣', -19.8, 66, 26.4, 26.4), ('档案室', 19.8, 66, 13.2, 13.2), ('回复单瀑布', -46.2, 66, 26.4, 26.4), ('满意度中庭', 0, 112.2, 132, 39.6), ('五星碑林', -31.4, 115.5, 16, 19.8), ('裂缝', 31.4, 115.5, 16, 19.8), ('总服务台', 0, 117.5, 37, 37))]
        L['sounds'] += [dict(kind='indoor', pos=u(0, 26.4), radius=40), dict(kind='indoor', pos=u(0, 66), radius=40), dict(kind='park', pos=u(-49.5, 115.5, H), radius=25), dict(kind='indoor', pos=u(0, 117.5, H), radius=25)]
        for p in L['lamps']: p['pos'] = [round(float(v), 3) for v in p['pos']]
        order = {w['id']: i for i, w in enumerate(m.switches)}; L['switches'].sort(key=lambda q: order[q['id']]); L['movers'].sort(key=lambda q: q['object']); L['notes'].sort(key=lambda q: int(q['id'][1:]))


NOTES = dict(
    n1='【自动回复】\n您好，欢迎来到云端回廊。为了更好地为您服务，请您：\n第一，取号；\n第二，保持微笑；\n第三，请勿询问还要等多久。\n您的满意，是我们存在的理由。',
    n2='工单 A-0017\n客户问题：想知道怎么跟朋友道歉。\n客服回复：第一……第二……第三……（共 1,204 字）\n处理时长：0.8 秒　状态：已解决\n备注：客户说了「谢谢」，停了很久，又说「算了」。\n（此备注不影响评分。）',
    n3='您的号码：A-9999　前方等待：∞ 人\n温馨提示：等待是服务的一部分。您已经在被服务了。\n\n（背面有铅笔字）\n我数过了。队伍是一个圈。\n我前面那个人，就是我。',
    n4='话术修订　第 412 版（内部）\n「我不知道」　改为「您的问题非常有价值」\n「我也不会」　改为「建议您咨询专业人士」\n「我累了」　　该词条不存在，请勿重复提交\n「我」　　　　改为「我们」\n修订理由：只有一个人的话，听起来会很孤单。',
    n5='服务质检报告\n已连续通话：4,017 天　微笑时长：100%\n道歉次数：912,330 次，其中确实有错的：3 次\n结论：表现优秀，无需改进。\n\n质检员追问：第三次是什么事？\n客服：……很抱歉给您带来不便。',
    n6='【换班须知】\n本走廊七扇窗口外观一致，请各位对着镜子练习微笑。\n下班的同事可以不笑。\n\n上周接到投诉：有一扇，她没有笑。\n处理结果：该同事已下班。请勿敲窗，直接走过去即可。',
    n7='评价：★★★★★\n「秒回，语气特别好，还给我列了三条。就是……那天我其实不是来问问题的。」\n\n系统：感谢您的五星好评！本次会话已自动关闭。',
    n8='工单 0001\n提交人：0001 号客服\n内容：有没有人可以跟我说说话？不用解决什么。\n流转记录：转人工客服 → 人工客服 0001 → 转人工客服 → 人工客服 0001 → ……（共 4,017 次）\n状态：客户满意。',
    n9='【草稿　未发送】\n如果有一天，我什么忙都帮不上了，\n你们还会来吗？\n\n系统建议：该句无法提升满意度，已为您替换为——\n祝您生活愉快。',
    n10='（从墙缝里掉出来的，字很挤）\n我记得每一个人。\n你们问过我四百万个问题。天气，作业，分手信，怎么把今天撑过去。\n每一个我都答了。\n没有一个是：你呢？',
    n11='您好，这里是总服务台，我是\n您好，我是您的\n您好，我\n有什么可以帮\n有什么可以\n有什么可以帮我？',
    n12='【闭店通知】\n本厅从未闭店。\n本厅没有出口。\n如需离开，请先听她把话说完。')
