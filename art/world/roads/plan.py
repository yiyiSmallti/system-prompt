"""布置：信号杆、标志、街道家具、公共道具、断头、车道、人行路网、点位。

道路坐标 (u, w)：u 沿路，w 是离路中线的距离，side 决定在哪一侧。
设施带 w 4.18–5.18，盲道 5.18–5.58，其余留给行人。所有东西先登记占位，撞上就跳过并记下来。
"""
import math

import numpy as np

import ends
import street
from ground import END, JUNC, ROADS, ROAD_NAME, SIDE, T_JUNC, YS
from kit import Fr

# 公共道具尺寸：宽、深、高（规格里给的）
SIZE = {
    'vending_a': (1.15, .75, 1.83), 'vending_b': (1.15, .75, 1.83), 'bench_wood': (1.6, .6, .8), 'bench_stone': (1.8, .5, .45), 'bins': (1.2, .5, 1.0),
    'mailbox': (.5, .5, 1.35), 'phone_booth': (.95, .95, 2.3), 'bike_a': (.55, 1.7, 1.05), 'bike_b': (.55, 1.7, 1.05), 'bike_rack': (2.5, .8, .9),
    'bus_stop': (3.6, 1.4, 2.6), 'lamp_street': (.35, .35, 6.5), 'lamp_retro': (.35, .35, 3.8), 'utility_pole': (.4, .4, 9.0), 'road_mirror': (.3, .3, 2.8),
    'guard_rail': (2.0, .15, .8), 'bollard': (.2, .2, .8), 'planter': (1.2, .45, .6), 'pots': (.9, .5, .6), 'a_board': (.6, .6, .9), 'flag': (.3, .3, 2.4),
    'cone': (.36, .36, .7), 'notice_board': (1.8, .2, 2.0), 'fountain_drink': (.4, .4, .95), 'crates': (.9, .6, .9), 'boxes': (1.0, .8, .8),
    'bush_round': (1.0, 1.0, .8), 'hedge': (2.0, .7, .9), 'flowers_a': (1.0, 1.0, .3), 'flowers_b': (1.0, 1.0, .3), 'grass': (.6, .6, .3),
    'scooter': (.7, 1.75, 1.1), 'sakura_a': (6.6, 6.6, 7.0), 'sakura_b': (6.9, 6.9, 7.4), 'sakura_c': (6.2, 6.2, 6.3), 'sakura_young': (3.2, 3.2, 4.0),
    'tree_green_a': (5.4, 5.4, 7.0), 'tree_green_b': (5.0, 5.0, 7.0), 'ginkgo': (4.6, 4.6, 7.0),
}
TREE_W = 4.73
MIDS = {'xy': (-160, 0, 160), 'jm': (-160, 0, 160), 'jg': (-160, 0), 'qc': (-160, 0)}
UTURN = {'w': 216.0, 'e': 219.0, 's': 221.0}


def r3(v):
    return [round(float(x), 3) + 0.0 for x in v]


class Plan:
    def __init__(self, w, crossings, seed=11):
        self.w, self.k = w, w.k
        self.rng = np.random.default_rng(seed)
        self.occ = {}
        self.skipped = []
        self.props = []
        self.raw_cross = crossings
        self.L = dict(key='roads', version=1, spawns=[], doors=[], spots=[], stands=[], walk=dict(nodes=[], edges=[]), props=self.props,
                      lamps=[], sounds=[], movers=[], areas=[], lanes=[], crossings=[], signals=[], bus_stops=[])

    # ------------------------------------------------------------ 坐标
    @staticmethod
    def pos(road, side, u, w, y=YS):
        x, z, _ = ROADS[road].p(u, SIDE[(road, side)] * w)
        return r3((x, y, z))

    @staticmethod
    def vec(side_sign, face):
        return {'in': (0, side_sign), 'out': (0, -side_sign), '+u': (1, 0), '-u': (-1, 0)}[face]

    def yaw(self, road, side, face, off=0.0):
        return round((ROADS[road].yaw(*self.vec(SIDE[(road, side)], face)) + off) % 360, 2)

    def rot(self, road, side, face, off=0.0):
        du, dv = self.vec(SIDE[(road, side)], face)
        return math.degrees(math.atan2(du, -dv)) + off

    # ------------------------------------------------------------ 占位
    def take(self, road, side, u, w, lu, lw, name, gap=.10):
        a = (u - lu / 2, u + lu / 2, w - lw / 2, w + lw / 2)
        for b in self.occ.setdefault((road, side), []):
            if a[0] - gap < b[1] and b[0] < a[1] + gap and a[2] < b[3] - .005 and b[2] < a[3] - .005:
                self.skipped.append((name, road, side, round(u, 2), b[4]))
                return False
        self.occ[(road, side)].append(a + (name,))
        return True

    def keep_clear(self):
        for (road, side) in SIDE:
            o = self.occ.setdefault((road, side), [])
            for m in MIDS[road]:
                h = 6.2 if (road == 'xy' and m == 0) else 4.5
                o.append((m - h, m + h, 4.28, 7.0, '口子'))
            for j in (-80, 80):
                if road == 'xy' and side == 'N':
                    for d in (-6.8, 6.8):
                        o.append((j + d - 3.0, j + d + 3.0, 4.0, 7.0, '路口缓坡'))
                else:
                    o.append((j - 10.0, j + 10.0, 4.0, 7.0, '路口'))

    def size_at(self, sz, face):
        return (sz[0], sz[1]) if face in ('in', 'out') else (sz[1], sz[0])

    def prop(self, pid, road, side, u, w=None, face='in', off=0.0, scale=1.0, y=YS, foot=None):
        """放一件公共道具。foot 是占位尺寸（树只算树池）。"""
        sz = SIZE[pid]
        lu, lw = foot or self.size_at(sz, face)
        if w is None:
            w = max(4.36 + lw / 2, 4.55)
        if not self.take(road, side, u, w, lu, lw, pid, -.02 if pid == 'guard_rail' else .10):
            return None
        p = self.pos(road, side, u, w, y)
        self.props.append(dict(id=pid, pos=p, yaw=self.yaw(road, side, face, off), scale=round(scale, 3)))
        return self.props[-1]

    def prop_at(self, pid, x, z, yaw, y=YS, scale=1.0):
        """不沿路边放的道具（路口、断头），直接给世界坐标。"""
        self.props.append(dict(id=pid, pos=r3((x, y, z)), yaw=round(yaw % 360, 2), scale=round(scale, 3)))

    def own(self, name, road, side, u, w, face, size, fn, off=0.0, y=YS):
        """放一件自己的模型。size 是 (宽, 深)。"""
        lu, lw = self.size_at(size, face)
        if not self.take(road, side, u, w, lu, lw, name):
            return False
        with self.w.frame(ROADS[road]):
            with self.w.item(u, SIDE[(road, side)] * w, y, self.rot(road, side, face, off), name=name):
                fn(self.w)
        return True

    # ------------------------------------------------------------ 树与道具的节奏
    def trees(self, road, side, c, offs, kinds, pit='tg_iron', scale=(.92, 1.06)):
        for i, o in enumerate(offs):
            u = c + o
            if not self.take(road, side, u, TREE_W, .92, .92, 'tree'):
                continue
            kind = kinds[int(self.rng.integers(len(kinds)))]
            p = self.pos(road, side, u, TREE_W, YS + .015)
            self.props.append(dict(id=kind, pos=p, yaw=round(float(self.rng.uniform(0, 360)), 1), scale=round(float(self.rng.uniform(*scale)), 3)))
            with self.w.frame(ROADS[road]):
                with self.w.item(u, SIDE[(road, side)] * TREE_W, YS, 0, flat=True, name='tree_pit'):
                    street.tree_pit(self.w, pit, tufts=int(self.rng.integers(0, 3)))

    def rails(self, road, side, u0, n, d=1):
        for i in range(n):
            self.prop('guard_rail', road, side, u0 + d * (1.0 + 2.0 * i), 4.195, 'out')

    def cluster(self, kind, road, side, u):
        """几件一组，中间留出喘气的空当。"""
        P = lambda pid, du, face='in', w=None, off=0.0: self.prop(pid, road, side, u + du, w, face, off)
        if kind == 'lamp':
            P('lamp_street', 0, 'out', 4.62)
        elif kind == 'retro':
            P('lamp_retro', 0, 'out', 4.66)
        elif kind == 'rest':
            P('lamp_retro', 0, 'out', 4.66)
            P('bench_wood', -1.35)
            P('planter', 1.15)
        elif kind == 'rest2':
            P('bench_wood', -1.0)
            P('bench_wood', 1.0)
        elif kind == 'bench':
            P('bench_wood', -.4)
            P('bins', 1.35)
        elif kind == 'stone':
            P('bench_stone', 0)
        elif kind == 'vend':
            P('vending_a', -1.0)
            P('vending_b', .28)
            P('bins', 1.68)
        elif kind == 'vend1':
            P('vending_b', -.4)
            P('bins', 1.0)
        elif kind == 'post':
            P('mailbox', -.4)
            P('planter', .75)
        elif kind == 'phone':
            P('phone_booth', -.2)
            P('planter', 1.2)
        elif kind == 'bike':
            P('bike_rack', -.4)
            P('bike_a', 1.95, '+u', 4.68, 6)
        elif kind == 'bikes':
            P('bike_b', -1.3, '+u', 4.68, -5)
            P('bike_a', .9, '-u', 4.72, 4)
        elif kind == 'scoot':
            P('scooter', -1.2, '+u', 4.76, 3)
            P('scooter', .95, '+u', 4.76, -4)
        elif kind == 'hedge':
            P('hedge', -1.08)
            P('hedge', 1.08)
        elif kind == 'green':
            P('flowers_a', -1.1, 'in', 4.72)
            P('bush_round', 0, 'in', 4.72)
            P('flowers_b', 1.1, 'in', 4.72)
        elif kind == 'plant':
            P('planter', -.95)
            P('planter', .95)
        elif kind == 'pots':
            P('pots', -.6)
            P('pots', .55, 'in', None, 180)
        elif kind == 'notice':
            P('notice_board', 0, 'in', 4.60)
        elif kind == 'water':
            P('fountain_drink', -.5)
            P('bench_stone', 1.0)
        elif kind == 'boxes':
            P('crates', -.6)
            P('boxes', .6)
        else:
            raise KeyError(kind)

    # ------------------------------------------------------------ 自己的小件
    def sign(self, road, side, u, plates, face, w=4.42, h=2.75, off=0.0, name='sign'):
        return self.own(name, road, side, u, w, face, (.22, .22), lambda q: street.sign_post(q, h, plates), off)

    def banner(self, road, side, u, a, b):
        self.own('banner', road, side, u, 4.68, '+u', (.24, .24), lambda q: street.banner_pole(q, a, b))

    # ------------------------------------------------------------ 路口
    def junctions(self):
        w = self.w
        HN = {'J_sw': 'rn_jm', 'J_se': 'rn_jm', 'J_nw': 'rn_xy', 'J_ne': 'rn_xy'}
        VN = {'J_sw': 'rn_jg', 'J_nw': 'rn_jg', 'J_se': 'rn_qc', 'J_ne': 'rn_qc'}
        for j, (jx, jy) in JUNC.items():
            T = j in T_JUNC
            tags = {g: (f'A_signal_{j}_{g}', .25 if g == 'ns' else .75) for g in ('ns', 'ew')}
            ptag = {g: (f'A_ped_{j}_{g}', .25 if g == 'ns' else .75) for g in ('ns', 'ew')}
            with w.frame(Fr(jx, jy, 0)):
                for rot, cx, cy in ((0, 1, 1), (90, -1, 1), (180, -1, -1), (270, 1, -1)):
                    x, y, reach = 6.65 * cx, 6.65 * cy, 4.65
                    if T and cy > 0:          # 丁字路口靠校园一侧：杆立在斑马线口里侧，不挡过街的人
                        x, y = 4.40 * cx, 4.74
                        reach = 2.74 if rot == 90 else 2.40
                    ns = rot in (0, 180)
                    car = tags['ns' if ns else 'ew']
                    ped_y, ped_x = ptag['ns' if ns else 'ew'], ptag['ew' if ns else 'ns']
                    if T:
                        if rot == 180:
                            car = None
                        if rot == 0:
                            ped_x = None
                        if rot == 90:
                            ped_y = None
                    bx, by = (HN[j], VN[j]) if ns else (VN[j], HN[j])
                    z = YS
                    with w.item(x, y, z, rot, name='corner_pole'):
                        street.corner_pole(w, bx, by, car, ped_y, ped_x, reach)
                    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
                    self.L['lamps'].append(dict(pos=r3((jx + x - .863 * (c - s), 6.85, jy + y - .863 * (s + c))), color='#FFE2B0', range=14, kind='street'))
                    # 转角防撞柱
                    if not (T and cy > 0):
                        for a in (17, 45, 73):
                            q = 2.72
                            px, py = 7 - q * math.cos(math.radians(a)), 7 - q * math.sin(math.radians(a))
                            self.prop_at('bollard', jx + cx * px, jy + cy * py, 0, y=.034)
            ob = {g: [n for n in (f'A_signal_{j}_{g}', f'A_ped_{j}_{g}')] for g in ('ns', 'ew')}
            self.L['signals'].append(dict(id=j, pos=r3((jx, 0, jy)), groups=ob, green=14, yellow=3, red_all=1))
        for road, side in (('xy', 'N'),):
            for j, d in ((-80, 1), (80, -1)):
                for i in range(3):          # 丁字路口正对面的护栏
                    self.prop('guard_rail', road, side, j - 2.0 + 2 * i, 4.195, 'out')
                self.prop('road_mirror', road, side, j + d * 3.0, 4.60, 'out')

    # ------------------------------------------------------------ 街道
    def furnish(self):
        SK = ('sakura_a', 'sakura_b', 'sakura_c')
        GK = ('ginkgo',)
        GR = ('tree_green_a', 'tree_green_b')
        w = self.w
        S = street
        # 公交停靠站先占位
        for road, side, uc in (('xy', 'N', -31), ('xy', 'S', 31), ('jm', 'N', -31), ('jm', 'S', 31)):
            d = 1 if side == 'S' else -1        # 停靠方向的行车方向
            self.prop('bus_stop', road, side, uc, 6.22, 'out')
            self.sign(road, side, uc + d * 4.4, [('square', .60, 'ts_bus', 2.30, 0)], '-u' if d > 0 else '+u', name='bus_sign')
            self.occ[(road, side)].append((uc - 3.6, uc + 3.6, 4.2, 5.5, '候车区'))
            self.prop('bins', road, side, uc - d * 4.6)
        # 指路牌
        for road, side, u, rc in (('jg', 'E', 44, 'db_jg_n'), ('qc', 'E', 44, 'db_qc_n'), ('xy', 'S', -114, 'db_xy_e'), ('xy', 'N', 114, 'db_xy_w'),
                                  ('jm', 'S', -114, 'db_jm_e'), ('jm', 'N', 114, 'db_jm_w'), ('jm', 'S', 47.5, 'db_jm_m')):
            face = '-u' if SIDE[(road, side)] < 0 else '+u'
            self.own('direction_board', road, side, u, 4.68, face, (.62, .62), lambda q, rc=rc: S.direction_board(q, rc))
        # 校门前：路灯、牌子、护栏
        for sd in 'NS':
            for d in (-1, 1):
                self.prop('lamp_retro', 'xy', sd, d * 7.1, 4.72, 'out')
        self.own('map_board', 'xy', 'S', -10.0, 4.70, 'in', (2.1, .42), S.map_board)
        self.own('map_board', 'jm', 'S', 9.0, 4.70, 'in', (2.1, .42), S.map_board)
        self.own('map_board', 'jm', 'S', 151.0, 4.70, 'in', (2.1, .42), S.map_board)
        self.own('totem', 'xy', 'S', -36.0, 4.72, '-u', (.88, .42), S.totem)
        self.own('totem', 'xy', 'N', 32.0, 4.72, '+u', (.88, .42), S.totem)
        # 变电箱与控制箱
        for road, side, u, art in (('xy', 'N', -48, 'art_whale'), ('jm', 'S', 52, 'art_train'), ('jm', 'N', -148, 'art_term'), ('jg', 'W', -31, 'art_term'),
                                   ('qc', 'E', 30, 'art_whale'), ('qc', 'W', -132, 'art_train'), ('xy', 'S', 148, 'art_whale'), ('jg', 'E', -128, 'art_train')):
            self.own('transformer', road, side, u, 4.70, 'in', (1.86, .70), lambda q, a=art: S.transformer(q, a))
        for road, side, u, kind in (('jm', 'N', -68.6, 'cab_door'), ('jm', 'S', 91.2, 'cab_door'), ('xy', 'S', -68.4, 'cab_door'), ('xy', 'S', 91.6, 'cab_door'),
                                    ('jm', 'S', -13.2, 'tel_door'), ('qc', 'E', -37.4, 'tel_door'), ('jg', 'E', -49.8, 'tel_door'), ('xy', 'N', 139.6, 'tel_door')):
            self.own('cabinet', road, side, u, 4.62, 'in', (.72, .46), lambda q, k=kind: S.cabinet(q, k, (.62, .36, 1.28) if k == 'cab_door' else (.56, .34, 1.02)))
        for road, side, u in (('xy', 'S', 65.8), ('xy', 'S', -93.4), ('jm', 'S', -67.0), ('jm', 'N', 92.8), ('jg', 'E', 66.5), ('jg', 'W', -93.0), ('qc', 'W', -66.4),
                              ('qc', 'E', -94.0), ('xy', 'N', 151.4), ('jm', 'S', -192.8)):
            self.own('hydrant', road, side, u, 4.58, 'in', (.40, .40), S.hydrant)

        # —— 学园路：两侧樱花 ——
        t = self.trees
        t('xy', 'N', 0, (-60, -52, -44, -20, -12, 12, 20, 28, 36, 44, 52, 60), SK)
        t('xy', 'S', 0, (-56, -48, -40, -32, -24, -16, 16, 24, 40, 48, 56), SK)
        t('xy', 'N', -160, (-44, -36, -28, -20, -12, 12, 20, 28, 36, 44, 52, 60), SK)
        t('xy', 'S', -160, (-48, -40, -32, -24, -16, 16, 24, 32, 56), SK)
        t('xy', 'N', 160, (-60, -34, -26, -18, 12, 28, 36, 44, 52), SK)
        t('xy', 'S', 160, (-56, -48, -40, -32, -24, 16, 24, 32, 40, 48), SK)
        # —— 镜面路：两侧银杏；西段南侧让给电线杆 ——
        t('jm', 'N', 0, (-60, -52, -44, -20, -12, 12, 20, 28, 36, 44, 52, 60), GK, 'tg_stone', (.90, 1.04))
        t('jm', 'S', 0, (-56, -48, -40, -32, -24, 16, 24, 40, 58), GK, 'tg_stone', (.90, 1.04))
        t('jm', 'N', -160, (-44, -36, -28, -20, 20, 28, 36, 44, 52, 60), GK, 'tg_stone', (.90, 1.04))
        t('jm', 'N', 160, (-60, -34, -26, -18, -10, 12, 20, 28, 36, 44, 52), GK, 'tg_stone', (.90, 1.04))
        t('jm', 'S', 160, (-56, -48, -40, -32, -24, -16, 16, 24, 32, 40, 48), GK, 'tg_stone', (.90, 1.04))
        # —— 旧港路东侧、潜川路两侧：绿树 ——
        t('jg', 'E', 0, (-60, -44, -36, -20, -12, 12, 20, 28, 54), GR)
        t('jg', 'E', -160, (-52, -36, -28, -12, 12, 20, 40, 48, 60), GR)
        t('qc', 'W', 0, (-52, -44, -28, -20, -12, 12, 28, 36, 52, 60), GR)
        t('qc', 'E', 0, (-56, -48, -32, -24, -16, 16, 24, 56), GR)
        t('qc', 'W', -160, (-56, -40, -32, -16, 16, 40, 48, 64), GR)
        t('qc', 'E', -160, (-52, -44, -20, -12, 12, 28, 36, 52), GR)

        # —— 电线杆与电线 ——
        jgp = [-222, -196, -170, -146, -120, -96, -64, -38, -12, 14, 40, 66]
        for i, u in enumerate(jgp):
            self.prop('utility_pole', 'jg', 'W', u, 4.70, '+u' if i % 2 else '-u')
        S.pole_line(w, [ROADS['jg'].p(u, 4.70)[:2] for u in jgp], [ROADS['jg'].d(0, 1)] * len(jgp), tight={5: .19})
        jmp = [-95, -123, -151, -177, -205, -222]
        for i, u in enumerate(jmp):
            self.prop('utility_pole', 'jm', 'S', u, 4.70, '+u' if i % 2 else '-u')
        S.pole_line(w, [ROADS['jm'].p(u, -4.70)[:2] for u in jmp], [ROADS['jm'].d(0, 1)] * len(jmp))

        # —— 护栏：校门两边、路口两边 ——
        for sd in 'NS':
            self.rails('xy', sd, 6.4, 8)
            self.rails('xy', sd, -6.4, 8, -1)
        for road, sides, js in (('jm', 'NS', (-80, 80)), ('xy', 'S', (-80, 80)), ('jg', 'WE', (-80, 80)), ('qc', 'WE', (-80, 80))):
            for sd in sides:
                for j in js:
                    for d in (-1, 1):
                        if road in ('jg', 'qc') and j == 80 and d == 1:
                            continue
                        self.rails(road, sd, j + d * 10.3, 3 if road in ('jg', 'qc') else 4, d)
        for j, d in ((-86.8, -1), (86.8, 1), (-73.2, 1), (73.2, -1)):
            self.rails('xy', 'N', j + d * 3.4, 3, d)
        for road in ROADS:                       # 中段斑马线两侧
            for side in ('NS' if road in ('xy', 'jm') else 'WE'):
                for m in MIDS[road]:
                    if road == 'xy' and m == 0:
                        for du in (-3.0, -1.0, 1.0, 3.0):
                            self.bol(road, side, m + du)
                        continue
                    for du in (-1.15, 1.15):
                        self.bol(road, side, m + du)
                    if road in ('xy', 'jm'):
                        self.rails(road, side, m + 3.2, 2)
                        self.rails(road, side, m - 3.2, 2, -1)

        # —— 道旗 ——
        for side, u, a, b in (('N', 24, 'bn_plan', 'bn_sakura'), ('N', -16, 'bn_sakura', 'bn_plan'), ('N', 40, 'bn_sakura', 'bn_plan'), ('S', 20, 'bn_plan', 'bn_sakura'),
                              ('S', -20, 'bn_sakura', 'bn_plan'), ('S', -44, 'bn_plan', 'bn_sakura'), ('S', 52, 'bn_sakura', 'bn_plan')):
            self.banner('xy', side, u, a, b)
        for side, u in (('S', -20), ('N', 16), ('N', -16), ('S', -44), ('N', 40)):
            self.banner('jm', side, u, 'bn_shop', 'bn_sakura' if u > 0 else 'bn_shop')
        for u in (140, 180):
            self.banner('jm', 'S', u, 'bn_shop', 'bn_plan')

        # —— 标志 ——
        for road in ROADS:
            for m in MIDS[road]:
                for d in (1, -1):              # d 是行车方向，标志在右手边
                    side = {('xy', 1): 'S', ('xy', -1): 'N', ('jm', 1): 'S', ('jm', -1): 'N', ('jg', 1): 'E', ('jg', -1): 'W', ('qc', 1): 'E', ('qc', -1): 'W'}[(road, d)]
                    face = '-u' if d > 0 else '+u'
                    if road == 'xy' and m == 0:
                        continue
                    self.sign(road, side, m - d * 4.75, [('square', .62, 'ts_cross', 2.36, 0)], face, 4.44)
        self.sign('xy', 'S', -8.05, [('square', .70, 'ts_cross', 2.46, 0)], '-u', 4.44, 2.95)
        self.sign('xy', 'N', 8.05, [('square', .70, 'ts_cross', 2.46, 0)], '+u', 4.44, 2.95)
        for side, u, face in (('S', -52.6, '-u'), ('N', 56.6, '+u')):
            self.sign('xy', side, u, [('circle', .66, 'ts_30', 2.92, 0), (((.62, .72)), 0, 'ts_school', 2.16, 0)], face, 4.46, 3.35)
        for side, u, face in (('S', -60.6, '-u'), ('N', 64.6, '+u')):
            self.sign('xy', side, u, [('tri', .84, 'ts_child', 2.40, 0)], face, 4.46, 2.80)
        self.sign('xy', 'N', -23.0, [('circle', .60, 'ts_nopark', 2.30, 0)], '+u', 4.44)
        self.sign('jm', 'S', 38.0, [('circle', .60, 'ts_nopark', 2.30, 0)], '-u', 4.44)
        # 前方断头的预告
        self.sign('xy', 'N', -194.0, [('tri', .84, 'ts_work', 2.62, 0), ('circle', .60, 'ts_uturn', 1.92, 0)], '+u', 4.46, 3.05)
        self.sign('jm', 'N', -192.0, [('tri', .84, 'ts_work', 2.62, 0), ('circle', .60, 'ts_uturn', 1.92, 0)], '+u', 4.46, 3.05)
        self.sign('xy', 'S', 199.0, [('tri', .84, 'ts_slow', 2.62, 0), ('circle', .60, 'ts_10t', 1.92, 0)], '-u', 4.46, 3.05)
        self.sign('jm', 'S', 212.6, [('tri', .84, 'ts_slow', 2.62, 0), ('circle', .60, 'ts_10t', 1.92, 0)], '-u', 4.46, 3.05)
        self.sign('jg', 'W', -208.4, [('tri', .84, 'ts_rail', 2.62, 0), ('circle', .60, 'ts_uturn', 1.92, 0)], '+u', 4.46, 3.05)
        self.sign('qc', 'W', -206.0, [('tri', .84, 'ts_rail', 2.62, 0), ('circle', .60, 'ts_uturn', 1.92, 0)], '+u', 4.46, 3.05)
        self.sign('jg', 'W', -224.6, [('oct', .66, 'ts_stop', 2.30, 0)], '+u', 4.44)
        self.sign('qc', 'W', -224.6, [('oct', .66, 'ts_stop', 2.30, 0)], '+u', 4.44)

        # —— 其余家具：一组一组隔开 ——
        X = [
            ('xy', 'N', 0, {-56: 'rest', -40: 'retro', -24.6: 'retro', -16: 'plant', 16: 'rest', 24: 'plant', 40: 'plant', 48: 'vend', 64: 'retro', -64: 'lamp'}),
            ('xy', 'S', 0, {-44: 'plant', -28: 'rest', -20: 'plant', 11: 'post', 20: 'plant', 44: 'rest', 52: 'plant', 61: 'phone', -64: 'lamp'}),
            ('xy', 'N', -160, {-56: 'lamp', -40: 'retro', -32: 'stone', -24: 'rest', -16: 'green', 16: 'retro', 24: 'rest2', 32: 'vend1', 40: 'rest', 48: 'green', 56: 'retro'}),
            ('xy', 'S', -160, {-44: 'plant', -36: 'rest', -28: 'post', -20: 'retro', 12: 'pots', 20: 'rest', 28: 'bikes', 38: 'retro', 50: 'green', 64: 'retro'}),
            ('xy', 'N', 160, {-64: 'retro', -52: 'green', -40: 'rest', -30: 'notice', -22: 'retro', -12: 'bike', 16: 'rest', 24: 'vend', 32: 'stone', 40: 'retro', 48: 'bench'}),
            ('xy', 'S', 160, {-52: 'retro', -44: 'water', -36: 'rest', -28: 'green', -18: 'bikes', 12: 'plant', 20: 'rest', 28: 'stone', 36: 'retro', 44: 'bench', 57: 'lamp'}),
            ('jm', 'N', 0, {-56: 'lamp', -48: 'bench', -40.6: 'plant', -24.4: 'lamp', -16: 'plant', 16: 'plant', 24: 'lamp', 32: 'rest2', 40: 'plant', 48: 'lamp', 56: 'bike'}),
            ('jm', 'S', 0, {-60: 'lamp', -52: 'scoot', -44: 'plant', -36: 'bike', -28: 'lamp', -20: 'plant', -9.2: 'phone', 12: 'lamp', 20: 'vend', 44: 'bench', 62: 'lamp'}),
            ('jm', 'N', -160, {-40: 'lamp', -24: 'bench', -16: 'lamp', 14.6: 'lamp', 24: 'post', 32: 'bikes', 40: 'lamp', 48: 'plant', 56: 'vend1', 64: 'lamp'}),
            ('jm', 'S', -160, {-52: 'lamp', -38: 'green', -31: 'bench', -24.5: 'hedge', 17: 'boxes', 26: 'lamp', 31: 'scoot', 42: 'pots', 54: 'hedge', 59: 'lamp'}),
            ('jm', 'N', 160, {-64: 'lamp', -52: 'green', -40: 'lamp', -30: 'rest2', -22: 'plant', 16: 'lamp', 24: 'stone', 32: 'green', 40: 'lamp', 48: 'bench'}),
            ('jm', 'S', 160, {-52: 'lamp', -44: 'bike', -36: 'bench', -28: 'lamp', -20: 'plant', -12: 'lamp', 12: 'vend', 20: 'plant', 28: 'lamp', 36: 'bike', 44: 'bench', 52: 'lamp'}),
            ('jg', 'W', 0, {-55: 'pots', -47: 'bench', -21: 'bikes', 6.6: 'post', 22: 'vend', 29: 'green', 48: 'hedge', 56: 'bench'}),
            ('jg', 'E', 0, {-52: 'lamp', -40: 'plant', -28: 'lamp', -24: 'bench', -16: 'green', 8: 'lamp', 16: 'bench', 24: 'plant', 36: 'lamp', 60: 'lamp'}),
            ('jg', 'W', -160, {-54: 'green', -44: 'bench', -28: 'boxes', -17: 'pots', 22: 'vend1', 29: 'post', 34: 'hedge', 47: 'bikes', 53: 'plant'}),
            ('jg', 'E', -160, {-58: 'lamp', -44: 'lamp', -32: 'plant', -20: 'lamp', 8: 'phone', 16: 'lamp', 26: 'scoot', 44: 'lamp', 54: 'bench'}),
            ('qc', 'W', 0, {-60: 'lamp', -48: 'bike', -36: 'lamp', -24: 'bench', -16: 'plant', 8: 'lamp', 20: 'rest2', 32: 'lamp', 42: 'vend', 56: 'lamp'}),
            ('qc', 'E', 0, {-60: 'hedge', -52: 'lamp', -40.8: 'stone', -28: 'lamp', -20: 'water', 9: 'post', 20: 'lamp', 36: 'hedge', 50: 'hedge', 61: 'lamp'}),
            ('qc', 'W', -160, {-48: 'lamp', -36: 'bench', -24: 'lamp', 10: 'plant', 22: 'lamp', 34: 'bikes', 44: 'lamp', 56: 'green'}),
            ('qc', 'E', -160, {-48: 'plant', -32: 'lamp', -16: 'bike', 8: 'lamp', 20: 'vend1', 32: 'lamp', 44: 'bench', 58: 'lamp'}),
        ]
        for road, side, c, items in X:
            for o, kind in items.items():
                self.cluster(kind, road, side, c + o)

    def bol(self, road, side, u):
        self.props.append(dict(id='bollard', pos=self.pos(road, side, u, 4.30, .034), yaw=0, scale=1))

    # ------------------------------------------------------------ 断头
    def closures(self):
        w = self.w
        ends.west_end(w, Fr(-END, 80, 180), 'road')
        ends.west_end(w, Fr(-END, -80, 180), 'pipe')
        ends.east_end(w, Fr(END, 80, 0), 'plq_n')
        ends.east_end(w, Fr(END, -80, 0), 'plq_s')
        ends.south_end(w, Fr(-80, -END, 270), 'rx_jg')
        ends.south_end(w, Fr(80, -END, 270), 'rx_qc')
        # 路障前的锥桶（出城方向坐标）
        for fr, B, ps in ((Fr(-END, 80, 180), -8.6, ((-2.2, .2), (-2.05, 1.25), (-1.95, 2.3), (-2.1, 3.35))),
                          (Fr(-END, -80, 180), -8.6, ((-2.1, .1), (-1.95, 1.2), (-2.05, 2.25), (-1.9, 3.3))),
                          (Fr(END, 80, 0), -5.4, ((-1.5, .3), (-1.35, 1.4), (-1.45, 2.5), (-1.3, 3.4))),
                          (Fr(END, -80, 0), -5.4, ((-1.45, .2), (-1.55, 1.3), (-1.35, 2.35), (-1.5, 3.35)))):
            for u, v in ps:
                x, z, _ = fr.p(B + u, v)
                self.prop_at('cone', x, z, float(self.rng.uniform(0, 90)), y=0)

    # ------------------------------------------------------------ 地面小件
    def ground_bits(self):
        w = self.w
        S = street
        rng = self.rng
        kinds = ('mh_sakura', 'mh_rain', 'mh_sewage', 'mh_power')
        bad = lambda road, u, h: any(abs(u - m) < h + (3.0 if road == 'xy' and m == 0 else 0) for m in MIDS[road]) or any(abs(u - j) < 10.8 for j in (-80, 80))
        for road, fr in ROADS.items():
            hi = END if road in ('xy', 'jm') else 73
            with w.frame(fr):
                n = 0
                u = -END + 17
                while u < hi - 10:
                    v = (-1.15, 1.2, -2.9, 1.05, 2.75)[n % 5]
                    text = road == 'xy' and 10 < abs(u) < 46
                    bus = road in ('xy', 'jm') and 22 < abs(u) < 40
                    if not bad(road, u, 6) and not text and not bus:
                        with w.item(u, v, 0, float(rng.uniform(0, 360)), flat=True, name='manhole'):
                            S.manhole(w, kinds[int(rng.integers(4))])
                    n += 1
                    u += 14.5 + 3 * (n % 3)
                for s in (1, -1):
                    side = {('xy', 1): 'N', ('xy', -1): 'S', ('jm', 1): 'N', ('jm', -1): 'S', ('jg', 1): 'W', ('jg', -1): 'E', ('qc', 1): 'W', ('qc', -1): 'E'}[(road, s)]
                    for u in np.arange(-216, hi - 12, 18.0):
                        u = float(u) + (4 if s > 0 else 0)
                        if not bad(road, u, 4.2):
                            with w.item(u, s * 3.79, 0, 0, flat=True, name='drain'):
                                S.drain(w)
                    for i, u in enumerate(np.arange(-210, hi - 14, 23.0)):
                        u = float(u) + (9 if s > 0 else 0)
                        if bad(road, u, 6) or (road in ('xy', 'jm') and abs(abs(u) - 31) < 4):
                            continue
                        with w.item(u, s * (6.28 + .18 * (i % 3)), YS, 90 * (i % 4), flat=True, name='cover'):
                            S.cover(w, ('cv_tel', 'cv_elec', 'cv_water', 'cv_fire')[i % 4])
                    # 贴着路缘石的花瓣、草叶
                    if road in ('xy', 'jm'):
                        for u in np.arange(-222, 224, 6.5 if road == 'xy' else 15.0):
                            u = float(u + rng.uniform(-2, 2))
                            if any(abs(u - j) < 11 for j in (-80, 80)) or rng.random() < .22:
                                continue
                            kind = ('petal_a', 'petal_b', 'petal_c')[int(rng.integers(3))] if road == 'xy' else 'leaf_a'
                            L = float(rng.uniform(1.6, 3.0)) if road == 'xy' else 1.3
                            with w.item(u, s * 3.72, .0145, 0 if rng.random() < .5 else 180, flat=True):
                                S.petals(w, kind, L, .52, 0)
                    if road == 'xy':
                        for u in np.arange(-216, 218, 9.0):
                            u = float(u + rng.uniform(-2.5, 2.5))
                            if any(abs(abs(u) - q) < 5 for q in (73, 80, 87)) or any(abs(u - m) < 3 for m in (-160, 160)):
                                continue
                            ww = float(rng.uniform(5.9, 6.35))
                            with w.item(u, s * ww, YS + .013, float(rng.integers(4)) * 90, flat=True):
                                S.petals(w, ('petal_b', 'petal_c')[int(rng.integers(2))], 1.2, 1.2, 0)
                    # 墙根草
                    for u in np.arange(-214, hi - 16, 11.0):
                        u = float(u + rng.uniform(-4, 4))
                        if bad(road, u, 5.5):
                            continue
                        with w.item(u, s * 4.205, YS, float(rng.uniform(0, 180)), flat=True):
                            S.tuft(w, ('tuft_a', 'tuft_b', 'tuft_c')[int(rng.integers(3))], float(rng.uniform(.14, .22)))

    # ------------------------------------------------------------ 车道
    def lanes(self):
        SEG = [('xy', 'w', None, 'J_nw'), ('xy', 'm', 'J_nw', 'J_ne'), ('xy', 'e', 'J_ne', None), ('jm', 'w', None, 'J_sw'), ('jm', 'm', 'J_sw', 'J_se'), ('jm', 'e', 'J_se', None),
               ('jg', 's', None, 'J_sw'), ('jg', 'm', 'J_sw', 'J_nw'), ('qc', 's', None, 'J_se'), ('qc', 'm', 'J_se', 'J_ne')]
        HEAD = {('xy', 1): 'E', ('xy', -1): 'W', ('jm', 1): 'E', ('jm', -1): 'W', ('jg', 1): 'N', ('jg', -1): 'S', ('qc', 1): 'N', ('qc', -1): 'S'}
        F = {'E': (1, 0), 'W': (-1, 0), 'N': (0, 1), 'S': (0, -1)}
        right = {'N': 'E', 'E': 'S', 'S': 'W', 'W': 'N'}
        left = {v: k for k, v in right.items()}
        opp = {'N': 'S', 'S': 'N', 'E': 'W', 'W': 'E'}
        ST = 10.35
        out, into, lanes = {}, {}, {}
        cross = self.L['crossings']

        def ju(road, j):
            return JUNC[j][0] if road in ('xy', 'jm') else JUNC[j][1]

        def line(road, d, u0, u1):
            fr = ROADS[road]
            n = max(1, int(round(abs(u1 - u0) / 18)))
            return [fr.p(u0 + (u1 - u0) * i / n, -2.0 * d)[:2] for i in range(n + 1)]
        for road, seg, j0, j1 in SEG:
            for d in (1, -1):
                a, b = (j0, j1) if d > 0 else (j1, j0)
                h = HEAD[(road, d)]
                dead = {'E': 'e', 'W': 'w', 'S': 's', 'N': 'n'}
                ua = ju(road, a) + d * ST if a else -d * (UTURN[dead[opp[h]]] - 8)
                ub = ju(road, b) - d * ST if b else d * (UTURN[dead[h]] - 8)
                lid = f'{road}_{seg}_{h.lower()}'
                stops = []
                for i, c in enumerate(cross):
                    if c['road'] == road and not c['light'] and min(ua, ub) < c['u'] < max(ua, ub):
                        q = c['u'] - d * (c['width'] / 2 + (1.55 if c['width'] < 6 else 5.75))
                        stops.append(dict(crossing=i, at=r3(ROADS[road].p(q, -2.0 * d)[:2])))
                stops.sort(key=lambda s: d * (s['at'][0] if road in ('xy', 'jm') else s['at'][1]))
                lanes[lid] = dict(id=lid, points=[r3(p) for p in line(road, d, ua, ub)], next=[], kind='road', light=b or '', phase=('ns' if h in 'NS' else 'ew') if b else '', speed=8, stops=stops)
                if a:
                    out[(a, h)] = lid
                if b:
                    into[(b, h)] = lid
                else:
                    into[('end', road, h)] = lid
                if not a:
                    out[('end', road, h)] = lid
        # 路口连接
        for (j, h), lid in [(k, v) for k, v in into.items() if len(k) == 2]:
            jx, jy = JUNC[j]
            f, r = F[h], F[right[h]]
            P = lambda a, b: (jx + a * f[0] + b * r[0], jy + a * f[1] + b * r[1])
            for name, h2 in (('straight', h), ('right', right[h]), ('left', left[h])):
                if (j, h2) not in out:
                    continue
                if name == 'straight':
                    pts = [P(-ST, 2), P(0, 2), P(ST, 2)]
                elif name == 'right':
                    pts = [P(-ST, 2)] + [P(-7 + 5 * math.sin(math.radians(q)), 7 - 5 * math.cos(math.radians(q))) for q in range(0, 91, 15)] + [P(-2, ST)]
                else:
                    pts = [P(-ST, 2)] + [P(-7 + 9 * math.sin(math.radians(q)), -7 + 9 * math.cos(math.radians(q))) for q in range(0, 91, 15)] + [P(2, -ST)]
                cid = f'{j}_{h.lower()}_{name}'
                lanes[cid] = dict(id=cid, points=[r3(p) for p in pts], next=[out[(j, h2)]], kind=name, light=j, phase='ns' if h in 'NS' else 'ew', speed={'straight': 8, 'right': 4, 'left': 5}[name], stops=[])
                lanes[lid]['next'].append(cid)
        # 断头掉头
        for k_, lid in [(k, v) for k, v in into.items() if len(k) == 3]:
            _, road, h = k_
            uc = UTURN[{'E': 'e', 'W': 'w', 'S': 's'}[h]]
            f, l_ = F[h], F[left[h]]
            cx, cy = (0, ROADS[road].oy) if road in ('xy', 'jm') else (ROADS[road].ox, 0)
            P = lambda a, b: (cx + (uc + a) * f[0] + b * l_[0], cy + (uc + a) * f[1] + b * l_[1])
            pts = []
            for i in range(5):
                t = i / 4
                pts.append(P(-8 + 8 * t, -2 - (3 * t * t - 2 * t ** 3)))
            pts += [P(3 * math.cos(math.radians(a)), 3 * math.sin(math.radians(a))) for a in range(-75, 76, 15)]
            for i in range(5):
                t = 1 - i / 4
                pts.append(P(-8 + 8 * t, 2 + (3 * t * t - 2 * t ** 3)))
            uid = f'{lid}_uturn'
            lanes[uid] = dict(id=uid, points=[r3(p) for p in pts], next=[out[('end', road, opp[h])]], kind='uturn', light='', phase='', speed=3, stops=[])
            lanes[lid]['next'].append(uid)
        self.L['lanes'] = list(lanes.values())
        for road, side, uc, name in (('xy', 'N', -31, '潜川学园'), ('xy', 'S', 31, '潜川学园'), ('jm', 'N', -31, '站前商店街'), ('jm', 'S', 31, '站前商店街')):
            d = 1 if side == 'S' else -1
            self.L['bus_stops'].append(dict(id=f'bus_{road}_{side.lower()}', name=name, road=ROAD_NAME[road], pos=self.pos(road, side, uc, 6.22), yaw=self.yaw(road, side, 'out'),
                                            lane=f'{road}_m_{"e" if d > 0 else "w"}', stop=r3(ROADS[road].p(uc, -2.0 * d)[:2])))

    # ------------------------------------------------------------ 斑马线
    def crossing_list(self):
        for road, u, width, jid in self.raw_cross:
            x, z, _ = ROADS[road].p(u, 0)
            self.L['crossings'].append(dict(pos=r3((x, 0, z)), yaw=0 if road in ('xy', 'jm') else 90, width=width, light=jid, phase=('ns' if road in ('xy', 'jm') else 'ew') if jid else '', road=road, u=round(u, 3)))

    # ------------------------------------------------------------ 人行路网
    def walk(self):
        nodes, edges, idx = [], [], {}

        def node(p):
            key = (round(p[0], 2), round(p[2], 2))
            if key not in idx:
                idx[key] = len(nodes)
                nodes.append(r3(p))
            return idx[key]

        def edge(a, b, w):
            if a != b and [a, b, w] not in edges and [b, a, w] not in edges:
                edges.append([a, b, w])
        lim = {'w': 220.6, 'e': 224.6, 's': 226.0}
        cw = {}
        for road, side, a, b in [('xy', 'N', -END, END)] + [('xy', 'S', *q) for q in ((-END, -87), (-73, 73), (87, END))] + [('jm', s, *q) for s in 'NS' for q in ((-END, -87), (-73, 73), (87, END))] \
                + [(r, s, *q) for r in ('jg', 'qc') for s in 'WE' for q in ((-END, -87), (-73, 73))]:
            H = road in ('xy', 'jm')
            us = {}
            lo = -lim['w' if H else 's'] if a == -END else a - .2
            hi = lim['e'] if b == END else b + .2
            us[lo] = 5.9 if a == -END else 5.5
            us[hi] = 5.9 if b == END else 5.5
            if a == -END and not H:
                us[lo] = 6.35
            for m in MIDS[road]:
                if a < m < b:
                    us[float(m)] = 5.5
                    for d in (-6, 6):
                        us[m + d] = 5.95
            if road == 'xy' and side == 'N':
                for j in (-80, 80):
                    for d in (-6.8, 6.8):
                        us[j + d] = 5.5
                us[-82.2] = us[-77.8] = 6.38          # 信标位外侧绕行
                us[-80.0] = 6.42
                us[80.0] = 5.95
            bus = {('xy', 'N'): -31, ('xy', 'S'): 31, ('jm', 'N'): -31, ('jm', 'S'): 31}.get((road, side))
            if bus is not None and a < bus < b:
                for d, ww in ((-4.6, 5.95), (-2.5, 4.82), (0, 4.82), (2.5, 4.82), (4.6, 5.95)):
                    us[bus + d] = ww
            if not H and a == -END:                  # 道口：绕开警报机
                us[-222.0] = 6.1
            ks = sorted(us)
            full = [ks[0]]
            for q in ks[1:]:
                gap = q - full[-1]
                n = int(gap // 15)
                for i in range(1, n + 1):
                    if gap > 17:
                        full.append(ks[ks.index(q) - 1] + (q - ks[ks.index(q) - 1]) * i / (n + 1))
                full.append(q)
            prev = None
            for u in full:
                ww = us.get(u, 5.95)
                i = node(self.pos(road, side, u, ww))
                if prev is not None:
                    edge(prev, i, 1.8 if ww > 5.2 else 1.2)
                prev = i
                cw[(road, side, round(u, 2))] = i
                if u in [float(m) for m in MIDS[road]] and a < u < b:
                    j = node(self.pos(road, side, u, 7.0))
                    edge(i, j, 5.0)
        # 斑马线
        for c in self.raw_cross:
            road, u, width, _ = c
            A, B = ('N', 'S') if road in ('xy', 'jm') else ('W', 'E')
            i, j = cw.get((road, A, round(u, 2))), cw.get((road, B, round(u, 2)))
            assert i is not None and j is not None, c
            edge(i, j, width - .4)
        # 路口转角
        for j, (jx, jy) in JUNC.items():
            for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
                if j in T_JUNC and sy > 0:
                    continue
                p, q = node((jx + 6.8 * sx, YS, jy + 5.5 * sy)), node((jx + 5.5 * sx, YS, jy + 6.8 * sy))
                edge(p, q, 1.4)
        self.L['walk'] = dict(nodes=nodes, edges=edges)

    # ------------------------------------------------------------ 点位
    def points(self):
        L = self.L
        P, Y = self.pos, self.yaw
        for sid, road, side, u, w, face in (('school_gate', 'xy', 'S', 0, 6.3, 'out'), ('shopping_street', 'jm', 'N', 0, 6.3, 'out'), ('west_works', 'xy', 'N', -210, 6.0, '-u'),
                                            ('bridge', 'xy', 'S', 216, 6.0, '+u'), ('rail_crossing', 'jg', 'E', -218, 6.0, '-u'), ('station_side', 'qc', 'E', -150, 6.0, '+u')):
            L['spawns'].append(dict(id=sid, pos=P(road, side, u, w), yaw=Y(road, side, face)))

        def spot(sid, kind, name, road, side, u, w, face, y=YS, off=0.0):
            L['spots'].append(dict(id=sid, kind=kind, name=name, pos=P(road, side, u, w, y), yaw=Y(road, side, face, off)))
        spot('wifi_t_junction', 'wifi', '旧港路尽头的信标', 'xy', 'N', -80, 5.30, 'out')
        spot('photo_school', 'photo', '樱花树下的校门', 'xy', 'S', 3.2, 6.2, 'out')
        spot('photo_petals', 'photo', '学园路花道', 'xy', 'S', -58, 6.2, '+u')
        spot('photo_ginkgo', 'photo', '镜面路银杏', 'jm', 'N', 63, 6.2, '-u')
        spot('photo_wires', 'photo', '旧港路的电线', 'jg', 'E', -60, 6.2, '+u', off=-14)
        spot('map_school', 'board', '导览图', 'xy', 'S', -10.0, 5.95, 'out')
        spot('map_shopping', 'board', '导览图', 'jm', 'S', 9.0, 5.95, 'out')
        spot('map_station', 'board', '导览图', 'jm', 'S', 151.0, 5.95, 'out')
        spot('notice_west', 'board', '施工公告', 'xy', 'S', -222.4, 5.4, '-u')
        spot('notice_pipe', 'board', '施工公告', 'jm', 'S', -222.4, 5.4, '-u')
        spot('notice_bridge_n', 'board', '检修公告', 'xy', 'N', 225.95, 5.1, '+u')
        spot('notice_bridge_s', 'board', '检修公告', 'jm', 'N', 225.95, 5.1, '+u')
        spot('look_roller', 'look', '停着的压路机', 'xy', 'N', -222.4, 4.7, '-u', off=-24)
        spot('look_excavator', 'look', '举着铲斗的挖掘机', 'jm', 'N', -222.4, 4.7, '-u', off=-24)
        spot('look_river', 'look', '过河大桥', 'jm', 'S', 224.8, 5.2, '+u')
        spot('look_train', 'look', '道口外的海', 'jg', 'W', -225.6, 6.1, '-u')
        spot('look_crossing', 'look', '等不来的列车', 'qc', 'W', -225.6, 6.1, '-u')
        spot('talk_keeper', 'talk', '道口值班员', 'jg', 'E', -225.0, 5.95, '-u')
        spot('talk_guard', 'talk', '护学岗', 'xy', 'N', 5.3, 5.3, 'out')
        spot('cat_box', 'cat', '电箱旁晒太阳的猫', 'xy', 'N', -46.4, 5.85, 'out')
        spot('cat_wall', 'cat', '花盆边的猫', 'jm', 'S', -115.5, 5.9, 'out')
        spot('item_hut', 'item', '值班室墙根', 'qc', 'E', -225.4, 6.55, '-u')
        spot('item_pallet', 'item', '围挡脚下', 'xy', 'N', -223.0, 6.3, '-u')
        n = 0
        for p in self.props:                      # 自动售货机、电话亭、长椅
            x, _, z = p['pos']
            a = math.radians(p['yaw'])
            fx, fz = math.sin(a), math.cos(a)
            if p['id'] in ('vending_a',):
                n += 1
                L['spots'].append(dict(id=f'vending_{n}', kind='shop', name='自动售货机', pos=r3((x + fx * 1.0, YS, z + fz * 1.0)), yaw=round((p['yaw'] + 180) % 360, 2)))
            if p['id'] == 'phone_booth':
                n += 1
                L['spots'].append(dict(id=f'phone_{n}', kind='phone', name='电话亭', pos=r3((x + fx * 1.05, YS, z + fz * 1.05)), yaw=round((p['yaw'] + 180) % 360, 2)))
        benches = [p for p in self.props if p['id'] in ('bench_wood', 'bench_stone')]
        for i, p in enumerate(benches):
            if i % 3 == 0:
                L['spots'].append(dict(id=f'sit_{i // 3 + 1}', kind='sit', name='长椅', pos=r3((p['pos'][0], YS + .45, p['pos'][2])), yaw=p['yaw']))

        def st(road, side, u, w, face, pose, who, off=0.0, y=YS):
            L['stands'].append(dict(pos=P(road, side, u, w, y), yaw=Y(road, side, face, off), pose=pose, who=who))
        # 校门前
        st('xy', 'N', 5.4, 5.0, 'out', 'work', 'staff', 20)
        st('xy', 'S', -5.2, 5.0, 'out', 'work', 'staff', -20)
        st('xy', 'S', 1.2, 5.3, 'out', 'stand', 'student')
        st('xy', 'S', -.6, 5.5, 'out', 'phone', 'student')
        st('xy', 'S', 2.6, 6.4, '-u', 'chat', 'student', 10)
        st('xy', 'S', 1.7, 6.5, '+u', 'chat', 'student', -10)
        st('xy', 'N', -8.6, 6.3, '+u', 'chat', 'student')
        st('xy', 'N', -7.7, 6.3, '-u', 'chat', 'student')
        # 公交站
        for road, side, uc, s in (('xy', 'N', -31, -1), ('xy', 'S', 31, 1), ('jm', 'N', -31, -1), ('jm', 'S', 31, 1)):
            st(road, side, uc + s * 1.3, 5.25, 'out', 'queue', 'student' if road == 'xy' else 'adult', 8)
            st(road, side, uc + s * .5, 5.30, 'out', 'phone', 'adult', -6)
            st(road, side, uc - s * .4, 5.25, 'out', 'queue', 'elder' if side == 'S' else 'any', 4)
        # 路口等灯
        for road, side, u, face, who in (('jm', 'N', -72.6, '-u', 'adult'), ('jm', 'S', -72.4, 'out', 'elder'), ('jm', 'S', 72.6, 'out', 'adult'), ('jm', 'N', 87.4, 'out', 'child'),
                                         ('xy', 'S', -72.7, 'out', 'student'), ('xy', 'S', 72.5, 'out', 'student'), ('xy', 'S', 87.4, 'out', 'adult'), ('jm', 'N', -87.5, 'out', 'any')):
            st(road, side, u, 5.05, face, 'stand', who, float(self.rng.uniform(-8, 8)))
        # 街上闲着的人
        for road, side, u, w, face, pose, who in (('xy', 'N', 49.0, 6.05, 'out', 'phone', 'student'), ('xy', 'S', -46.0, 6.2, 'out', 'stand', 'adult'), ('xy', 'S', -11.0, 6.2, 'out', 'stand', 'any'),
                                                  ('xy', 'N', -47.5, 6.3, 'out', 'phone', 'child'), ('xy', 'N', -134.0, 6.3, '+u', 'chat', 'elder'), ('xy', 'N', -133.0, 6.3, '-u', 'chat', 'elder'),
                                                  ('xy', 'S', 180.0, 6.3, 'out', 'stand', 'adult'), ('jm', 'S', -17.0, 6.3, 'out', 'phone', 'adult'), ('jm', 'S', 19.6, 6.1, 'out', 'stand', 'student'),
                                                  ('jm', 'N', 32.0, 6.3, '+u', 'chat', 'adult'), ('jm', 'N', 33.0, 6.3, '-u', 'chat', 'adult'), ('jm', 'S', 152.2, 6.1, 'out', 'stand', 'any'),
                                                  ('jm', 'S', 170.0, 6.3, 'out', 'phone', 'adult'), ('jg', 'W', 22.0, 6.2, 'out', 'stand', 'student'), ('jg', 'E', -22.0, 6.3, 'out', 'phone', 'any'),
                                                  ('jg', 'E', -150.6, 6.2, 'out', 'stand', 'elder'), ('qc', 'E', -18.0, 6.3, 'in', 'stand', 'adult'), ('qc', 'W', 41.0, 6.2, 'out', 'phone', 'student'),
                                                  ('qc', 'W', -36.0, 6.4, '+u', 'chat', 'elder'), ('qc', 'W', -35.0, 6.4, '-u', 'chat', 'elder')):
            st(road, side, u, w, face, pose, who)
        # 断头
        st('xy', 'S', -219.4, 5.6, '-u', 'stand', 'child')
        st('xy', 'N', -218.8, 5.1, '+u', 'work', 'staff', 15)
        st('jm', 'N', -218.6, 5.0, '+u', 'work', 'staff', 12)
        st('xy', 'N', 221.5, 5.2, '-u', 'work', 'staff', -12)
        st('jm', 'S', 223.6, 6.1, '+u', 'lean', 'adult')
        st('jg', 'E', -223.8, 6.2, '+u', 'work', 'staff')
        st('jg', 'W', -224.0, 5.4, '-u', 'stand', 'student')
        st('qc', 'W', -223.6, 5.5, '-u', 'phone', 'adult')

        for name, pos in ((n[0], (n[1], n[3], n[2])) for n in self.w.notes):
            add = lambda dy, col, rng, kind: L['lamps'].append(dict(pos=r3((pos[0], pos[1] + dy, pos[2])), color=col, range=rng, kind=kind))
            if name == 'bridge_pillar':
                add(3.16, '#FFD9A0', 7, 'lantern')
            elif name == 'work_light':
                add(1.85, '#FFE9C4', 8, 'street')
            elif name == 'hut':
                add(1.9, '#FFE9C4', 5, 'indoor')
            elif name == 'board':
                add(2.45, '#FFB547', 3, 'street')
            elif name == 'alarm':
                add(2.8, '#FF6A55', 4, 'neon')
            elif name == 'totem':
                add(2.8, '#FFB547', 3, 'street')
        for kind, x, z, r in (('school', 0, 84, 30), ('street', -80, -80, 28), ('street', 80, -80, 28), ('street', -80, 80, 28), ('street', 80, 80, 28), ('street', 0, -80, 30), ('street', -80, 0, 25),
                              ('street', 80, 0, 25), ('river', 226, 80, 25), ('river', 226, -80, 25), ('station', -80, -226, 22), ('station', 80, -226, 25), ('park', 160, 80, 25), ('shrine', -160, 86, 20)):
            L['sounds'].append(dict(kind=kind, pos=[x, 1.5, z], radius=r))
        for name, c, s in (('学园路', (0, 80), (466, 14)), ('镜面路', (0, -80), (466, 14)), ('旧港路', (-80, -73), (14, 320)), ('潜川路', (80, -73), (14, 320)), ('校门前', (0, 80), (60, 14)),
                           ('学园路西延工地', (-226, 80), (14, 14)), ('镜面路埋管工地', (-226, -80), (14, 14)), ('潜川大桥桥头', (227, 80), (12, 14)), ('镜面大桥桥头', (227, -80), (12, 14)),
                           ('旧港路道口', (-80, -227), (14, 12)), ('潜川路道口', (80, -227), (14, 12))):
            L['areas'].append(dict(name=name, center=list(c), size=list(s)))

    def run(self):
        self.keep_clear()
        self.junctions()
        self.furnish()
        self.closures()
        self.ground_bits()
        self.crossing_list()
        self.lanes()
        self.walk()
        self.points()
        return self.L
