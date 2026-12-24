"""布局数据：出生点、门、互动点、路人站位、路网、声音、区域。

这里按 Blender 的 (x 东, y 北, z 高) 写，to_unity() 换成 Unity 的 (x, 高, 北)。z 写 None 的点会落到碰撞地面上。
yaw：0 朝北，90 朝东；互动点和站位的 yaw 是人站着（坐着）面朝的方向，门的 yaw 朝门外。
"""
import math
from kit import *
from terrain import Z0, Z1, Z2, Z3, ground
from town import LZ

A0, A1, A2, A3 = .27, .27 + 2.9, .27 + 5.8, .27 + 8.7      # 公寓一、二、三、四层楼面
SEAT = .44

SPAWNS = [
    ('home', 27.6, 9.4, None, 205), ('home_door', 22.75, 26.95, A2, 90), ('view', -38.6, -18., LZ, 110),
    ('park', 55., 7.4, None, 0), ('plaza', -47.6, 0., None, 90), ('gate_east', 70.4, 0., None, 270),
    ('gate_north', 0., 70.4, None, 180), ('gate_south', 0., -70.4, None, 0), ('gate_west', -71.4, 0., None, 90),
]

DOORS = [('player_home', '303 室 · 我的家', 21.6, 26.95, A2, 90, .95)]

SPOTS = [
    ('landlady', 'talk', '房东沈阿姨', 29.4, 13.2, None, 200),
    ('gardener', 'talk', '种菜的周爷爷', 36.6, -62.6, None, 200),
    ('vending_apt', 'shop', '公寓楼下的自动售货机', 15.1, 12., None, 0),
    ('laundry', 'shop', '泡泡自助洗衣', 42., -10.3, None, 180),
    ('flower', 'shop', '转角花店', 9.2, -4.5, None, 180),
    ('board', 'board', '汐见丘社区告示栏', 7.5, 2.5, None, 0),
    ('board_lobby', 'board', '公寓公告板', 15.2, 18.5, .27, 0),
    ('mailbox', 'look', '公寓信箱', 18.4, 18.5, .27, 0),
    ('clinic', 'look', '潮见诊所', 55.1, -5.4, None, 180),
    ('telescope', 'look', '投币望远镜', -36.5, -15.2, LZ, 90),
    ('panorama', 'look', '镜原全景图', -36.25, -18.6, LZ, 90),
    ('observatory', 'look', '旧汐见气象观测所', -51., -.2, None, 270),
    ('sundial', 'look', '广场日晷', -41.6, 0., None, 270),
    ('pump', 'look', '手压水泵', -36.6, 4.3, None, 0),
    ('arch', 'look', '旧水渠的拱口', -68.4, .4, None, 90),
    ('photo_view', 'photo', '坡顶观景台', -35.95, -20.5, LZ, 112),
    ('photo_steps', 'photo', '樱花大台阶', -13.2, 0., None, 270),
    ('photo_corridor', 'photo', '三楼外廊', 22.9, 32.2, A2, 90),
    ('sit_view', 'sit', '观景台长椅', -37., -16.6, LZ + SEAT, 90),
    ('sit_plaza', 'sit', '广场长椅', -40.4, 5.7, Z3 + SEAT, 180),
    ('sit_t2', 'sit', '小路边的长椅', -27.4, 18.6, Z2 + SEAT, 90),
    ('sit_fuji', 'sit', '紫藤架下', 45.6, 35.4, Z0 + SEAT, 180),
    ('sit_laundry', 'sit', '洗衣房的长椅', 36.3, -5.8, Z0 + .03 + SEAT, 90),
    ('cat_pipe', 'cat', '水泥管边的橘猫', 36.7, -27.3, None, 200),
    ('cat_house', 'cat', '猫屋前的三花', 40.7, -27.4, None, 240),
    ('cat_tyre', 'cat', '轮胎边的黑猫', 32.3, -31.4, None, 60),
    ('cat_steps', 'cat', '花坛边的白猫', -12.2, 1.75, None, 180),
    ('wifi', 'wifi', '公园的信标位', 56., 20.7, None, 180),
    ('item_pipe', 'item', '水泥管后面', 35.2, -22.4, None, 90),
    ('item_grove', 'item', '坡顶小树林', -62.4, 67.4, None, 200),
    ('item_garden', 'item', '工具棚旁边', 43.6, -60.9, None, 180),
    ('item_sand', 'item', '沙坑里', 46.6, 20.2, None, 0),
    ('phone', 'phone', '街角电话亭', 46.45, -26.3, None, 270),
]

STANDS = [
    (30.4, 14.6, None, 215, 'chat', 'elder'), (28.3, 14.4, None, 130, 'chat', 'adult'),
    (13.9, 11.4, None, 10, 'queue', 'student'), (35.3, 2.9, None, 0, 'stand', 'adult'),
    (22.9, 38.4, A1, 90, 'lean', 'adult'), (22.9, 20.6, A2, 90, 'phone', 'student'),
    (37.4, -10.2, None, 180, 'stand', 'student'), (36.3, -6.6, Z0 + .03 + SEAT, 90, 'sit', 'student'),
    (56.8, -5.2, None, 340, 'stand', 'staff'), (52.4, -4.7, None, 150, 'stand', 'elder'),
    (11.4, -3.7, None, 350, 'work', 'staff'), (7.2, -3.6, None, 170, 'stand', 'adult'),
    (52.6, 17.4, None, 330, 'stand', 'child'), (45.2, 17.3, None, 20, 'stand', 'child'), (58.2, 13.4, None, 200, 'stand', 'child'), (62.9, 14.2, None, 300, 'stand', 'child'),
    (47.9, 9.4, None, 70, 'chat', 'adult'), (49.2, 9.9, None, 250, 'chat', 'adult'),
    (48.6, 35.4, Z0 + SEAT, 180, 'sit', 'elder'), (63.4, 20.4, None, 60, 'lean', 'student'),
    (-15.4, 1.3, None, 180, 'phone', 'student'), (-27.4, 43., Z2 + SEAT, 90, 'sit', 'elder'),
    (-33.9, 6.1, Z2 + SEAT, 180, 'sit', 'adult'), (-45.6, 3.5, None, 75, 'chat', 'student'), (-44.3, 3.9, None, 255, 'chat', 'student'),
    (-46.6, -5.6, Z3 + SEAT, 0, 'sit', 'elder'), (-42.4, -22.4, LZ, 180, 'lean', 'student'), (-39.4, -13.75, LZ + SEAT, 180, 'sit', 'student'),
    (39.4, -28.7, None, 60, 'stand', 'student'), (31.8, -28.7, Z0 + SEAT, 84, 'sit', 'elder'),
    (49.4, -31.4, None, 80, 'phone', 'adult'), (40.4, -68.2, None, 280, 'work', 'elder'), (30.2, -60.2, None, 170, 'work', 'adult'),
    (22.4, 46.9, None, 95, 'chat', 'elder'), (23.7, 47.2, None, 265, 'chat', 'adult'), (16.6, -36.1, None, 95, 'phone', 'student'),
    (-2.7, -4.4, None, 60, 'stand', 'student'), (-67.2, -3.2, Z0 + SEAT, 270, 'sit', 'adult'), (-50.4, 30., None, 170, 'stand', 'elder'),
    (-51.2, 1.9, None, 262, 'stand', 'student'), (59.4, -66.2, Z0 + SEAT, 180, 'sit', 'student'), (-53.1, 63.4, Z3 + SEAT, 90, 'sit', 'student'),
    (-23., 24.2, None, 270, 'stand', 'child'), (1.6, 31., None, 200, 'stand', 'child'),
]

# 路网：名字 -> 位置；LINKS 是一串串连起来的名字和净宽
NODES = {
    'E0': (73., 0.), 'E1': (64., 0.), 'E2': (55., 0.), 'E3': (39.2, 0.), 'E4': (33.1, 0.), 'E5': (17., 0.), 'E6': (7.4, 0.), 'C': (0., 0.),
    'N1': (0., 20.), 'N2': (0., 47.6), 'N3': (0., 68.4), 'N4': (0., 73.), 'S1': (0., -20.), 'S2': (0., -37.), 'S3': (0., -54.), 'S4': (0., -69.1), 'S5': (0., -73.),
    'A1': (12., 47.6), 'A2': (28.5, 47.6), 'A3': (39.2, 47.6), 'A4': (55.3, 47.6), 'A5': (72., 47.6),
    'B1': (10., -37.), 'B2': (33.1, -37.), 'B3': (42.6, -37.), 'B4': (51., -44.), 'B5': (62., -44.), 'B6': (72.4, -44.),
    'P1': (33.1, -6.), 'P2': (33.1, -20.6), 'P3': (33.7, -28.), 'P4': (33.1, -33.6), 'P5': (34.2, -46.), 'P6': (34.2, -55.4), 'P7': (35.6, -61.),
    'Q1': (39.2, 14.), 'Q2': (39.2, 29.6), 'Q3': (39.2, 40.), 'Y1': (30.6, 5.), 'Y2': (27.4, 13.), 'Y3': (28.4, 28.8), 'Y4': (28.4, 44.), 'Y5': (36.4, 29.6),
    'K1': (55., 4.6), 'K2': (54.4, 14.), 'K3': (54.8, 28.), 'K4': (55.3, 44.), 'K5': (43., 29.4),
    'M1': (50.4, -28.), 'M2': (59., -31.),
    'D1': (-3.4, 0.), 'D2': (-9.6, 0.), 'D3': (-16., 0.), 'D4': (-23.5, 0.), 'F1': (-23.5, 18.), 'F2': (-23.5, 40.), 'F3': (-23.5, 60.), 'F4': (-23.5, 68.2),
    'G1': (-22., 68.4), 'G2': (-3.4, 68.4), 'H1': (-23.5, -18.), 'H2': (-23.5, -40.), 'H3': (-23.5, -58.), 'H4': (-23.5, -69.1), 'I1': (-9.6, -69.1), 'I2': (-3.4, -69.1),
    'J1': (-25.4, 0.), 'J2': (-32.3, 0.), 'J3': (-33.2, 0.), 'J4': (-39.4, 0.), 'R1': (-27.7, -3.4), 'R2': (-27.7, -22.8), 'R3': (-32.1, -22.8), 'R4': (-32.1, -3.4), 'R5': (-39.6, -3.4), 'R0': (-24.4, -3.4),
    'T1': (-28.4, 4.8), 'T2': (-28.4, 24.), 'T3': (-28.4, 46.), 'T4': (-28.4, 63.), 'T5': (-32.4, 64.4), 'T6': (-32.4, 67.9), 'T7': (-25.2, 67.9),
    'U1': (-30., -26.), 'U2': (-30., -42.), 'U3': (-30., -56.8),
    'V1': (-41., 0.), 'V2': (-43.5, 2.9), 'V3': (-46.4, 0.), 'V4': (-43.5, -2.9), 'V5': (-50.2, 2.6), 'V6': (-50.2, 8.), 'V7': (-50.2, 24.), 'V8': (-50.2, 46.), 'V9': (-50.2, 66.),
    'W1': (-60., 24.), 'W2': (-69.7, 24.), 'W3': (-69.7, 21.9), 'W4': (-69.7, 13.6), 'W5': (-69.7, 5.), 'W6': (-69.7, 0.), 'W7': (-73., 0.),
    'X1': (-50.2, -8.), 'X2': (-50.2, -24.), 'X3': (-50.2, -41.6), 'O1': (-43.7, -8.6), 'O2': (-43.7, -11.8), 'O3': (-43.7, -17.6, LZ), 'O4': (-40.6, -18.4, LZ),
    # 公寓外楼梯和二、三楼外廊：跟着主角回家的同伴要能走到 303 门口。游戏按编号用，只往后加，不要插队
    'L1': (22.9, 12.8, A0), 'L2': (20.6, 12.8, A0), 'L3': (20.6, 8.9, A0 + 1.45), 'L4': (22.6, 8.9, A0 + 1.45), 'L5': (22.6, 13., A1),
    'L6': (20.6, 13., A1), 'L7': (20.6, 8.9, A1 + 1.45), 'L8': (22.6, 8.9, A1 + 1.45), 'L9': (22.6, 13., A2),
    'L21': (22.9, 20.6, A1), 'L22': (22.9, 30., A1), 'L23': (22.9, 38.4, A1), 'L31': (22.9, 20.6, A2), 'L32': (22.9, 26.9, A2), 'L33': (22.9, 32.2, A2), 'L34': (22.9, 38.4, A2),
}
LINKS = [
    ('E0 E1 E2 E3 E4 E5 E6 C', 5.), ('C N1 N2 N3 N4', 4.6), ('C S1 S2 S3 S4 S5', 4.6), ('N2 A1 A2 A3 A4 A5', 3.), ('S2 B1 B2 B3 B4 B5 B6', 3.),
    ('E4 P1 P2 P3 P4 B2', 2.), ('B2 P5 P6 P7', 2.), ('E3 Q1 Q2 Q3 A3', 2.), ('E4 Y1 Y2 Y3 Y4 A2', 2.4), ('Y3 Y5 Q2', 2.), ('E2 K1 K2 K3 K4 A4', 2.6), ('Q2 K5 K3', 2.), ('B4 M1 M2', 4.),
    ('C D1 D2 D3 D4', 3.6), ('D4 F1 F2 F3 F4 G1 G2 N3', 2.8), ('D4 H1 H2 H3 H4 I1 I2 S4', 2.8), ('D4 J1 J2 J3 J4 V1', 3.6), ('D4 R0 R1 R2 R3 R4 R5 J4', 2.2),
    ('J2 T1 T2 T3 T4 T5 T6 T7 F4', 2.4), ('R3 U1 U2 U3', 2.6), ('V1 V2 V3 V4 V1', 2.4), ('V3 V5 V6 V7 V8 V9', 2.4), ('V7 W1 W2 W3 W4 W5 W6 W7', 2.6), ('V3 X1 X2 X3', 2.4), ('V4 O1 O2 O3 O4', 2.),
    ('Y2 L1', 1.6), ('L1 L2 L3 L4 L5 L6 L7 L8 L9', 1.4), ('L5 L21 L22 L23', 1.2), ('L9 L31 L32 L33 L34', 1.2),
]

SOUNDS = [('street', 36., 0., 1.5, 26), ('street', 0., 30., 1.5, 26), ('street', 0., -42., 1.5, 26), ('park', 55., 22., 1.5, 28), ('park', -44., 0., 9.6, 30), ('park', -28., 40., 6.8, 26),
          ('park', 37., -28., 1.5, 14), ('indoor', 39.9, -8., 1.5, 7), ('indoor', 17.5, 16.5, 1.6, 6)]

AREAS = [('汐见公寓', 20.8, 24.6, 34.4, 41.6), ('汐见小公园', 56.4, 24.6, 32.2, 41.4), ('转角花店', 10.3, -12.2, 13.4, 16.4), ('泡泡自助洗衣', 39.9, -12.2, 10.6, 16.4), ('潮见诊所', 59.8, -12.2, 25.4, 16.4),
         ('猫的集会', 36.6, -27.6, 16., 14.3), ('汐见月租停车场', 58.5, -31.1, 28., 21.), ('汐见菜园', 34.2, -65.4, 31.2, 14.), ('樱花大台阶', -14., 0., 20., 8.), ('折返坡道', -29.8, -13.4, 7.6, 17.6),
         ('坡顶广场', -44.4, 0., 14.4, 13.), ('汐见丘观景台', -39.9, -18., 10., 10.), ('旧汐见气象观测所', -59.4, 0., 13.6, 16.4), ('旧水渠口', -69.7, .2, 6.6, 9.6)]


def to_unity(p):
    return [round(float(p[0]), 3), round(float(p[2]), 3), round(float(p[1]), 3)]


def layout(k, floor):
    """floor(x, y, z提示) 返回碰撞地面的高度。"""
    def P(x, y, z=None):
        return to_unity((x, y, floor(x, y, ground(x, y)) if z is None else z))
    names = list(NODES)
    ix = {n: i for i, n in enumerate(names)}
    edges, seen = [], set()
    for s, w in LINKS:
        s = s.split()
        for a, b in zip(s, s[1:]):
            e = tuple(sorted((ix[a], ix[b])))
            assert e not in seen, (a, b)
            seen.add(e)
            edges.append([ix[a], ix[b], w])

    def axis(m):
        x, y, z = m['axis']
        s = -1. if m['kind'] == 'turn' else 1.               # 换成左手系，转向要反过来
        return [round(s * c + 0., 4) for c in (x, z, y)]
    return dict(
        key='residential', version=1,
        spawns=[dict(id=i, pos=P(x, y, z), yaw=w) for i, x, y, z, w in SPAWNS],
        doors=[dict(id=i, name=n, pos=P(x, y, z), yaw=w, width=d) for i, n, x, y, z, w, d in DOORS],
        spots=[dict(id=i, kind=c, name=n, pos=P(x, y, z), yaw=w) for i, c, n, x, y, z, w in SPOTS],
        stands=[dict(pos=P(x, y, z), yaw=w, pose=p, who=h) for x, y, z, w, p, h in STANDS],
        walk=dict(nodes=[P(*NODES[n]) for n in names], edges=edges),
        props=[dict(id=p['id'], pos=to_unity(p['pos']), yaw=round(p['yaw'], 1) % 360, scale=round(p['scale'], 3)) for p in k.props],
        lamps=[dict(pos=to_unity(l['pos']), color=l['color'], range=l['range'], kind=l['kind']) for l in k.lamps],
        sounds=[dict(kind=c, pos=to_unity((x, y, z)), radius=r) for c, x, y, z, r in SOUNDS],
        movers=[dict(object=m['object'], kind=m['kind'], axis=axis(m), amount=m['amount'], seconds=round(m['seconds'], 2), on=m['on']) for m in k.movers],
        areas=[dict(name=n, center=[x, y], size=[w, d]) for n, x, y, w, d in AREAS])
