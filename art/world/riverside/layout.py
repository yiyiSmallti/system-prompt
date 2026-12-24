"""出生点、互动点、站位、路网、公共道具、灯、声音、活动件、分区。平面坐标写 Blender 的 (东, 北)，高度从碰撞体上量，最后换成 Unity 坐标。"""
import math
import numpy as np

import ground as gr
import plan as pl
import river as rv
import story
from kit import A, PI, TAU, rad, simplify

PZ = pl.PLAT
F = lambda yaw: A([math.sin(rad(yaw)), math.cos(rad(yaw))])            # 朝向 → 前方
X_ = lambda yaw: A([-math.cos(rad(yaw)), math.sin(rad(yaw))])          # 朝向 → 自己的 +X
TX, TY, TA = pl.TRUCK; TC = A(pl.THEATRE['c'])
tk = lambda lx, ly: tuple(A([TX, TY]) + X_(TA) * lx - F(TA) * ly)       # 咖啡车局部坐标 → 平面

SPAWNS = [('gate_west', -67.0, 0, 90), ('gate_north', 0, 68.5, 180), ('gate_south', 0, -68.5, 0), ('lighthouse', 34.4, 2.4, 90), ('river', 74.2, 0, 270)]


def seat(a, r): return tuple(TC + r * A([math.cos(rad(a)), math.sin(rad(a))]))


# id, 种类, 名字, x, y, yaw[, 座面高度（绝对）]
SPOTS = [
    ('wifi_lighthouse', 'wifi', '灯塔下的信标', *pl.WIFI, 90),
    ('coffee_truck', 'stall', '缓存咖啡', *tk(-.17, -2.15), 90),
    ('brass_plate', 'look', '灯塔铜牌', 28.6 + 4.45 * math.cos(rad(-42)), 4.45 * math.sin(rad(-42)), 312),
    ('lighthouse_door', 'look', '灯塔的小门', 33.6, 0, 270),
    ('stamp_box', 'look', '灯塔打卡章', 34.05, 4.72, 295),
    ('telescope_n', 'look', '北边的望远镜', 45.2, 11.2, 90),
    ('telescope_s', 'look', '南边的望远镜', 45.2, -11.2, 90),
    ('sunset_board', 'look', '今日日落时刻', 37.6, 17.4, 270),
    ('pinwheels', 'look', '一排风车', 37.75, 22.2, 270),
    ('photo_lighthouse', 'photo', '灯塔剪影机位', 73.6, -2.4, 273),
    ('photo_river', 'photo', '看河机位', 45.4, 1.6, 90),
    ('mural_bench', 'sit', '鲸鱼壁画前的长凳', 19.70, .55, 270, .57),
    ('pavilion_seat', 'sit', '水亭的坐凳', pl.PAVILION[0] + 1.50, pl.PAVILION[1], 270, .64),
    ('wisteria_seat', 'sit', '紫藤下的长凳', -51.7, 11.60, 0, .54),
    ('theatre_seat', 'sit', '小剧场第三排', *seat(14, 7.62), 256, 1.505),
    ('stage_mic', 'look', '舞台中央的话筒', 8.75, -37.0, 90),
    ('theatre_bill', 'board', '今晚演出', 2.28, -33.72, 105),
    ('park_map', 'board', '公园导览图', -60.45, -3.98, 150),
    ('cat_notice', 'board', '寻猫启事', -7.04, -7.28, 200),
    ('play_rule', 'board', '游乐场须知', -36.2, -17.55, 0),
    ('swing', 'sit', '秋千', -43.65, -18.59, 180, .56),
    ('fishing_1', 'sit', '钓鱼位（船湾南）', 84.40, 12.5, 90, PZ + .42),
    ('fishing_2', 'sit', '钓鱼位（大伞下）', 84.40, 46.5, 90, PZ + .415),
    ('fishing_3', 'sit', '钓鱼位（芦苇塘口）', 84.40, -14.5, 90, PZ + .45),
    ('reed_bottle', 'item', '芦苇滩上的漂流瓶', *rv.ITEM, 60),
    ('pier_end', 'talk', '小码头尽头', 78.15, 26.6, 90),
    ('boat_seat', 'sit', '倒扣的旧船', *story.SEAT, 90, story.SEAT_Z),
    ('boat_side', 'talk', '旧船旁边', 70.95, 24.92, 180),
    ('old_boat', 'look', '旧船的船帮', *story.at(-1.36, story.MARK), 90),
    ('lighthouse_stone', 'item', '灯塔背风处的扁石头', *story.STONE, 90),
    ('levee_rail', 'talk', '堤顶护栏边', 42.32, 29.4, 90),
    ('bridge_closed', 'look', '人行桥维护通知', 48.05, 41.0, 90),
    ('pier_cat', 'cat', '等鱼的猫', 82.9, 14.2, 120),
    ('drinking_water', 'look', '直饮水台', -6.72, 6.72, 315),
    ('vending', 'shop', '自动贩卖机', -9.4, -58.1, 180),
    ('phone_booth', 'phone', '电话亭', -6.9, -57.6, 180),
    ('picnic', 'sit', '野餐毯', -10.95, 10.25, 40, None),
    ('ducks', 'look', '小鸭子一家', -41.35, 27.2, 320),
]

# 长椅：id, x, y, yaw
BENCH = [
    ('bench_wood', -52.4, 4.0, 180), ('bench_wood', -35.8, 4.0, 180), ('bench_wood', -52.6, -4.0, 0), ('bench_wood', -28.6, -4.0, 0),
    ('bench_stone', -4.7, 9.3, 153), ('bench_wood', 7.4, 13.0, 180), ('bench_wood', 11.4, 13.0, 180), ('bench_wood', 7.4, -13.0, 0), ('bench_wood', 11.4, -13.0, 0),
    ('bench_wood', -5.0, 41.6, 90), ('bench_wood', 3.2, -26.5, 270), ('bench_wood', 3.0, -46.8, 270), ('bench_wood', -4.4, 24.4, 90),
    ('bench_wood', -47.4, -36.9, 0), ('bench_wood', -33.4, -36.9, 0), ('bench_wood', -24.1, -27.0, 270), ('bench_wood', -54.1, -30.0, 90),
    ('bench_wood', 42.1, 18.2, 90), ('bench_wood', 42.1, 33.6, 90), ('bench_wood', 42.1, 50.4, 90), ('bench_wood', 42.1, -19.0, 90), ('bench_wood', 42.1, -30.6, 90), ('bench_wood', 42.1, -44.6, 90), ('bench_wood', 42.1, -56.0, 90),
    ('bench_wood', 44.9, 6.7, 90), ('bench_wood', 44.9, -6.7, 90),
    ('bench_wood', 80.35, 14.9, 90), ('bench_wood', 80.35, 40.4, 90), ('bench_wood', 80.35, 50.6, 90), ('bench_wood', 80.35, -11.4, 90), ('bench_wood', 80.35, -57.4, 90), ('bench_wood', 71.3, 20.4, 90), ('bench_wood', 71.3, 33.2, 90),
    ('bench_wood', 83.4, 68.6, 90), ('bench_wood', 83.4, -68.6, 90), ('bench_wood', -43.6, -52.6, 270), ('bench_stone', -6.5, -52.0, 270),
    ('bench_stone', 24.6, -33.4, 250), ('bench_stone', 24.6, -40.6, 290),
]
# 荷花池四周的长椅：绕池子的角度
POND_BENCH = [205, 262, 330, 28, 118, 158]

LAMPP = [
    # 林荫道
    (-59.6, 3.75, 180), (-45.4, 3.75, 180), (-29.2, 3.75, 180), (-15.2, 3.75, 180), (-57.8, -3.75, 0), (-44.6, -3.75, 0), (-33.4, -3.75, 0), (-20.4, -3.75, 0),
    # 中央广场和前庭
    (-9.9, 5.4, 120), (5.2, 13.05, 180), (13.2, 13.05, 180), (5.2, -13.05, 0), (13.2, -13.05, 0),
    # 南北路
    (2.35, 22.0, 270), (-5.0, 37.6, 90), (1.6, 45.0, 270), (-3.6, 59.6, 90), (3.4, -20.0, 270), (-2.2, -30.4, 90), (-3.4, -47.6, 90), (3.0, -61.0, 270),
    # 堤顶西侧
    (36.9, 15.2, 90), (36.9, 29.6, 90), (36.9, 36.8, 90), (36.9, 48.4, 90), (36.9, 58.4, 90), (36.9, 69.4, 90), (36.9, -15.0, 90), (36.9, -24.6, 90), (36.9, -40.6, 90), (36.9, -50.4, 90), (36.9, -60.0, 90), (36.9, -69.4, 90),
    # 堤顶广场
    (31.6, 12.4, 180), (31.6, -12.4, 0), (46.0, 9.0, 270), (46.0, -9.0, 270),
    # 上下堤的坡道
    (20.2, 38.7, 150), (48.7, -17.4, 250), (56.9, -36.0, 250), (62.6, -46.6, 250),
    # 亲水平台
    (66.9, 14.6, 90), (66.6, 38.8, 90), (66.2, -17.0, 90), (66.2, -31.0, 90), (66.2, -47.0, 90), (79.4, 38.9, 180), (79.3, 57.4, 90), (79.3, -50.8, 90), (83.6, 7.2, 270), (83.6, -7.2, 270), (71.3, 18.2, 90), (71.3, 35.4, 90),
    # 两端平台
    (72.6, 69.6, 180), (60.0, 69.0, 180), (72.6, -69.6, 0), (60.0, -69.0, 0),
    # 公厕、健身、游乐场、咖啡车
    (-6.4, -49.4, 270), (-43.7, -59.6, 270), (-23.6, -18.6, 250), (-55.6, -20.6, 90), (-12.6, -19.3, 340), (-20.9, -8.8, 120), (5.0, -31.0, 200), (5.0, -43.0, 340),
]

PROPS = [
    # 西门和停车
    ('bike_rack', -59.4, 5.55, 180), ('bike_a', -60.2, 4.9, 180), ('bike_b', -59.4, 4.95, 180), ('bike_a', -58.65, 4.85, 184), ('bins', -61.3, 6.0, 180), ('notice_board', -65.2, 5.7, 180),
    # 林荫道
    ('bins', -37.4, 4.0, 180), ('bins', -54.6, -4.0, 0), ('bins', -13.4, 4.2, 180),
    # 中央广场
    ('planter', 9.4, 13.1, 180), ('planter', 9.4, -13.1, 0), ('planter', -8.9, -4.9, 60), ('bins', 14.4, 12.9, 180), ('planter', 5.6, 9.6, 210), ('planter', 5.6, -9.6, 330),
    # 咖啡车
    ('parasol_set', -19.1, -10.9, 0), ('parasol_set', -18.4, -14.4, 0), ('bins', -13.0, -18.2, 345), ('pots', -9.6, -16.3, 270), ('cafe_set', -15.6, -7.3, 0),
    # 公厕小广场
    ('vending_a', -10.0, -59.65, 0), ('vending_b', -8.75, -59.65, 0), ('phone_booth', -6.9, -59.1, 0), ('bins', -11.4, -50.4, 180),
    # 南北路、游乐场、健身区
    ('bins', 2.9, 30.0, 270), ('bins', -30.8, -36.9, 0), ('bins', -43.6, -55.2, 270), ('planter', 2.6, 62.6, 270), ('planter', -2.6, 62.6, 90), ('planter', 2.6, -64.6, 270), ('planter', -2.6, -64.6, 90),
    # 小剧场
    ('a_board', 2.2, -39.7, 270), ('bins', 6.6, -31.2, 200),
    # 堤顶
    ('bins', 36.85, 13.2, 90), ('planter', 30.6, 6.9, 235), ('planter', 30.6, -6.9, 305), ('cafe_set', 33.6, 10.4, 0), ('bins', 42.2, -36.0, 90), ('bins', 42.2, 45.4, 90), ('bike_b', 36.6, -12.6, 180), ('bike_a', 35.8, -12.6, 176),
    ('cone', 48.3, 39.75, 0), ('cone', 48.35, 42.3, 0), ('cone', 47.9, 42.45, 0),
    # 亲水平台
    ('parasol_set', 71.0, 7.0, 0), ('parasol_set', 75.6, 7.4, 0), ('parasol_set', 71.4, -7.2, 0), ('parasol_set', 76.6, -7.0, 0), ('planter', 66.2, 11.9, 90), ('planter', 66.2, -11.9, 90), ('bins', 80.4, 9.6, 90), ('bins', 80.4, -8.8, 90), ('notice_board', 67.0, 17.2, 90),
    ('crates', 73.4, 37.7, 10), ('boxes', 72.0, 37.6, 200), ('bollard', 66.2, 2.6, 0), ('bollard', 66.2, -2.6, 0), ('bollard', 66.2, 4.2, 0), ('bollard', 66.2, -4.2, 0), ('bins', 71.2, -56.8, 90),
    # 两端平台
    ('planter', 78.4, 72.0, 180), ('planter', 74.8, 72.0, 180), ('planter', 78.4, -72.0, 0), ('planter', 74.8, -72.0, 0), ('bins', 65.4, 69.2, 180), ('bins', 65.4, -69.2, 0),
]

# 站位：x, y, yaw, 姿势, 谁
STANDS = [
    (*tk(-.10, -.10), 270, 'work', 'staff'), (*tk(-.17, -3.15), 90, 'queue', 'student'), (*tk(-.20, -4.0), 90, 'queue', 'adult'), (*tk(-.12, -4.9), 92, 'queue', 'student'),
    (-17.0, -11.4, 200, 'chat', 'student'), (-17.4, -12.4, 20, 'chat', 'student'), (-13.4, -8.2, 160, 'phone', 'adult'),
    (-63.4, 1.6, 80, 'chat', 'student'), (-62.3, 1.5, 270, 'chat', 'student'), (-66.4, -5.6, 200, 'work', 'staff'), (-43.0, -1.6, 270, 'stand', 'elder'), (-19.0, 1.5, 90, 'phone', 'student'),
    (-3.4, -4.2, 60, 'chat', 'adult'), (-2.4, -3.6, 240, 'chat', 'child'), (4.4, 4.6, 90, 'phone', 'student'), (16.6, -1.9, 90, 'stand', 'student'), (17.2, -2.7, 60, 'chat', 'student'),
    (-41.58, 24.6, 270, 'lean', 'student'), (-39.6, 45.0, 90, 'lean', 'adult'), (-39.2, 30.3, 30, 'stand', 'child'), (-47.5, 13.3, 90, 'phone', 'student'), (-55.8, 12.6, 80, 'stand', 'elder'),
    (-35.4, -22.0, 180, 'stand', 'child'), (-34.6, -26.4, 60, 'stand', 'child'), (-46.2, -31.2, 0, 'stand', 'child'), (-28.6, -29.6, 140, 'stand', 'child'), (-41.4, -21.0, 330, 'stand', 'adult'), (-50.2, -23.0, 100, 'chat', 'adult'),
    (-55.4, -56.6, 60, 'stand', 'elder'), (-50.0, -55.8, 200, 'stand', 'elder'), (-48.6, -51.6, 180, 'chat', 'elder'), (-11.2, -53.0, 90, 'phone', 'adult'),
    (10.6, -37.9, 92, 'stand', 'student'), (12.0, -33.6, 200, 'chat', 'student'),
    (42.36, 25.6, 90, 'lean', 'student'), (42.36, -23.6, 90, 'lean', 'student'), (42.36, -24.8, 60, 'lean', 'student'), (45.6, 3.4, 90, 'phone', 'adult'), (34.2, -3.9, 300, 'stand', 'student'), (38.0, 7.4, 90, 'chat', 'student'), (38.9, 7.6, 265, 'chat', 'student'), (40.8, 57.0, 0, 'stand', 'elder'), (41.2, -62.6, 180, 'stand', 'adult'), (47.6, 40.0, 80, 'stand', 'elder'),
    (82.0, 2.2, 90, 'stand', 'adult'), (82.9, 1.4, 90, 'stand', 'child'), (82.6, 47.9, 100, 'chat', 'elder'), (76.4, -6.0, 90, 'phone', 'student'), (73.3, 6.0, 260, 'chat', 'adult'), (73.9, 26.9, 90, 'stand', 'student'), (83.86, 26.9, 270, 'lean', 'student'), (81.6, -52.0, 90, 'stand', 'elder'), (69.2, -35.6, 100, 'stand', 'child'), (79.0, 66.4, 90, 'phone', 'student'), (79.4, -66.4, 90, 'stand', 'adult'),
]
# 坐着的人：长椅序号, 左右, 谁
SITTERS = [(0, .42, 'elder'), (1, -.4, 'student'), (1, .4, 'student'), (3, .4, 'adult'), (5, -.42, 'student'), (9, .4, 'elder'), (13, 0, 'adult'), (15, .4, 'adult'), (17, -.42, 'student'), (20, .4, 'student'), (20, -.4, 'student'), (24, .4, 'adult'), (27, 0, 'elder'), (33, .4, 'student')]
# 坐在石阶、剧场、长廊上的人：x, y, yaw, 座面高度, 谁
_t = lambda k: (float(pl.step_x(3 * k - 2)) - .30, PZ + k * 3 * pl.STEPS_E['rise'] + .045)
PERCH = [(_t(k)[0], y, 90, _t(k)[1], w) for k, y, w in ((3, 5.0, 'student'), (3, 5.9, 'student'), (7, -7.4, 'adult'), (8, 5.4, 'student'), (12, -5.6, 'student'), (12, -6.5, 'student'), (13, 7.5, 'elder'), (2, -5.4, 'child'))]
PERCH += [(*seat(a, r), 270 - a, .12 + .45 * k + .035, w) for a, r, k, w in ((-22, 8.62, 4, 'student'), (-28, 8.62, 4, 'student'), (30, 6.62, 2, 'elder'), (66, 9.62, 5, 'student'))] + [(-56.0, 14.80, 180, .54, 'elder'), (-36.9, 11.60, 0, .54, 'student'), (77.0, 10.52, 180, PZ + .45, 'student'), (77.9, 10.52, 180, PZ + .45, 'student'), (72.0, -10.52, 0, PZ + .45, 'elder')]

# 路网：名字 → 坐标；边：两头、宽
N = dict(west=(-73, 0), w1=(-62, 0), w2=(-52, 0), w3=(-40, 0), w4=(-24, 0), w5=(-12, 0), c=(-4.6, 0), cn=(-.4, 6.0), cs=(0, -6.0), ce=(5.6, 0), n1=(-.6, 16), n2=(-1.8, 27), n3=(-2.0, 33), n4=(-1.3, 45), n5=(-1.2, 52), n6=(0, 63), north=(0, 73),
         s1=(.4, -20), s2=(.8, -37), s3=(-.2, -45), s4=(-1.4, -55), s5=(0, -65), south=(0, -73), t1=(-9.6, -9.0), t2=(-13.4, -12.0), t3=(-20.0, -19.0), t4=(-15.6, -15.4), pg1=(-26.0, -20.6), pgA=(-35.2, -19.1), pgB=(-28.6, -18.9), wc=(-9.6, -55),
         ln1=(-64.5, 13.2), ls5=(-39, -49.45),
         pw=(-58.8, 13.2), pm=(-41, 13.2), pe=(-33.2, 13.2), pf=(-28.4, 12.9), ps=(-41, 7), b0=(-41, 20.0), b1=(-41, 28.6), b2=(-34.8, 32.9), bm=(-34.8, 34.6), pv=(-32.3, 34.6), b3=(-34.8, 37.0), b4=(-39.4, 41.6), b5=(-39.4, 51.8),
         g1=(-39, -8), g2=(-39.4, -17.4), g3=(-40.0, -23.0), g4=(-41.8, -29.0), g5=(-40, -36.6), g6=(-39.2, -43),
         a1=(3.4, -37), a2=(4.55, -33.0), a3=(8.8, -32.9), a4=(13.6, -36.6), a5=(15.2, -37), a6=(21.6, -37), a7=(30, -37), a8=(38, -37), a9=(4.5, -41.0), a10=(8.8, -41.1),
         k0=(40.9, -73), k1=(40.9, -66), k2=(40.9, -50), k3=(40.9, -37), k4=(40.9, -22), k5=(40.6, -11), k6=(40.6, 0), k7=(40.6, 11), k8=(40.9, 26), k9=(40.9, 41), k10=(40.9, 46.6), k11=(40.9, 60), k12=(40.9, 71), k13=(40.9, 73), kb=(47.4, 41),
         sn0=(14.9, 11.2), sn1=(16.9, 10.8), sn2=(29.3, 10.8), sn3=(33.6, 8.4), ss0=(14.9, -11.2), ss1=(16.9, -10.8), ss2=(29.3, -10.8), ss3=(35.2, -5.6), fe=(13.4, 0),
         r0=(44.6, -12.6), 
         e0=(46.9, 0), e7=(66.0, 0), e8=(68.8, 3.4), e9=(68.4, -3.4), east=(73, 0), v0=(82.4, 0), v1=(82.4, 11.5), v1b=(84.42, 17.4), v2=(84.42, 20.6), v3=(84.42, 32.8), v4=(83.5, 41), v5=(82.4, 53), v6=(68.7, 53), v7=(68.6, 40), v8=(68.6, 26.6), v9=(68.6, 14), j1=(77.6, 26.6), v10=(82.4, -12), v11=(83.9, -21), v12=(83.9, -51.5), v13=(82.4, -55), v14=(68.2, -54.8), v15=(68, -46), v16=(68, -36.5), v17=(68, -16), i1=(78.0, -36.6),
         h1=(68.8, 55.8), h2=(68.8, 61.4), h3=(68.8, 66.4), h4=(78, 66.8), h5=(60, 70.9), h6=(47.5, 71.0), l1=(68.8, -55.8), l2=(68.8, -61.4), l3=(68.8, -66.4), l4=(78, -66.8), l5=(60, -70.9), l6=(47.5, -71.0),
         ln7=(-23.4, 9), ln8=(-20.2, 18.0), ln9=(-6.5, 32.0))
_sx = [float(pl.step_x(j)) for j in (1, 15, 16, 30, 31, 42)]
for i, x in enumerate(_sx): N[f'e{6 - i}'] = (x + (.25 if i % 2 == 0 else -.25), 0)
CH = [('west w1 w2 w3 w4 w5 c', 5.), ('c cn ce cs c', 5.), ('cn n1 n2 n3 n4 n5 n6 north', 3.6), ('cs s1 s2 s3 s4 s5 south', 3.6), ('ce fe', 6.), ('ln1 pw pm pe pf ln7', 2.2), ('w3 ps pm b0', 2.2), ('b0 b1 b2 bm b3 b4 b5', 1.9), ('bm pv', 1.6),
      ('w3 g1 g2 g3 g4 g5 g6 ls5', 2.6), ('g2 pgA pgB pg1 t3', 2.2), ('c t1 t2', 2.6), ('t2 t4 t3', 2.0), ('s4 wc', 3.), ('s2 a1 a2 a3 a4 a5 a6 a7 a8 k3', 2.), ('a1 a9 a10 a4', 1.8), ('k0 k1 k2 k3 k4 k5 k6 k7 k8 k9 k10 k11 k12 k13', 2.6), ('k9 kb', 3.), ('fe sn0 sn1 sn2 sn3 k7', 1.7), ('fe ss0 ss1 ss2 ss3 k6', 1.7), ('k5 r0', 2.2),
      ('k6 e0 e1 e2 e3 e4 e5 e6 e7 east v0', 4.), ('e7 e8 v9 v8 v7 v6 h1 h2 h3 h4', 2.2), ('e7 e9 v17 v16 v15 v14 l1 l2 l3 l4', 2.2), ('h3 h5 h6 k12', 2.4), ('l3 l5 l6 k1', 2.4), ('v0 v1 v1b v2 v3 v4 v5 v6', 2.), ('v8 j1', 1.5), ('v0 v10 v11 v12 v13 v14', 2.), ('v16 i1', 1.2), ('w4 ln7 ln8', 2.2), ('n3 ln9', 2.2)]

def _curve(name, P, a, b, w, via=()):
    """把样条小路化成折线接进路网：a、b 是两头已有的节点，via 是中途要经过的节点。"""
    Q = simplify(A(P), .22); stops = [(int(np.argmin(np.hypot(*(Q - A(N[v])).T))), v) for v in via]; seq = [a]
    for i, q in enumerate(Q):
        v = [n for k, n in stops if k == i]
        if v: seq.append(v[0]); continue
        if any(math.hypot(q[0] - N[n][0], q[1] - N[n][1]) < 2.6 for n in (a, b, *via)): continue
        N[f'{name}{i}'] = (round(float(q[0]), 2), round(float(q[1]), 2)); seq.append(f'{name}{i}')
    CH.append((' '.join(seq + [b]), w))


_curve('ln_', pl.LOOP_N, 'w1', 'n5', 2.2, ('ln1',)); _curve('ls_', pl.LOOP_S, 'w1', 's3', 2.2, ('ls5',)); _curve('r_', pl.RAMPS, 'r0', 'v14', 2.2); _curve('q_', pl.PATHN, 'n2', 'k10', 2.2)

SOUNDS = [('river', 84, 0, 42), ('river', 84, 48, 34), ('river', 84, -48, 34), ('park', -44, 2, 40), ('park', -36, 40, 30), ('park', 0, 0, 34), ('park', -38, -30, 28), ('park', 14, -37, 22), ('park', 40, 40, 32), ('park', 40, -40, 32), ('street', -72, 0, 20), ('street', 0, 72, 20), ('street', 0, -72, 20)]
AREAS = [('西门林荫道', -41, 0, 62, 12), ('荷花池', -37, 36, 46, 32), ('紫藤长廊', -46, 13.2, 27, 6), ('中央广场', 0, 0, 24, 24), ('咖啡车小广场', -15, -12.5, 14, 13), ('儿童游乐场', -39, -26.5, 33, 24), ('健身区', -52, -55.5, 18, 12), ('野餐草坪', -12, 13, 18, 16), ('露天小剧场', 14, -37, 26, 30), ('灯塔堤顶', 38, 0, 20, 28), ('堤顶步道北段', 40, 44, 8, 58), ('堤顶步道南段', 40, -44, 8, 58), ('人行桥头', 47, 41, 7, 7), ('临河台阶', 56.4, 0, 18, 20), ('亲水平台', 75.5, 0, 20, 26), ('小码头', 77.5, 26.8, 17, 22), ('芦苇滩', 77, -36.5, 14, 32)]


def lights():
    """只列模型自带的灯；公共路灯的光由道具自己带。"""
    W, C = '#FFD9A0', '#FFE7C2'; L = [((28.6, 0, 15.5), '#FFE3B4', 24, 'street'), ((33.4, 0, 6.9), W, 7, 'street')]
    for s in (-1, 1):
        L += [((-70.4, s * 4.95, 3.56), W, 8, 'street'), ((14.2, s * 13.83, 1.3), W, 5, 'street'), ((16.6, s * 9.52, 1.5), W, 5, 'street'), ((65.1, s * 9.41, -1.1), W, 7, 'street'), ((47.7, s * 9.41, 5.3), W, 7, 'street'), ((56.4, s * 6.2, 1.1), W, 6, 'street'), ((68.8, s * 61.7, 1.3), W, 6, 'street')]
        L += [((x, s * 71.2, 1.85), W, 5, 'street') for x in (-4.4, 4.4)]; L.append(((6.7, -37 + s * 1.8, 3.9), C, 7, 'street')); d, n = gr.wing(s); p = TC + d * 5.2 + n * .225; L.append(((p[0], p[1], 1.45), W, 6, 'street'))
    L += [((29 + 8.98 * math.cos(rad(a)), 8.98 * math.sin(rad(a)), 5.1), W, 7, 'street') for a in (105, 150, 210, 255)] + [((x, 41, float(rv.deck_z(x)) + 1.3), W, 7, 'street') for x in (54.4, 66.4, 78.4)] + [((84.42, y, -1.2), W, 5, 'street') for y in (21.7, 31.7)]
    L += [((x, 13.2, 2.2), W, 6, 'lantern') for x in pl.PERG_LAMP] + [((*pl.PAVILION, 2.3), W, 7, 'lantern'), ((-41, 20.65, 1.3), W, 4, 'lantern'), ((-39.4, 51.15, 1.3), W, 4, 'lantern'), ((-46.4, -25.2, 4.2), W, 7, 'lantern')]
    L += [((74.8, s * 8.5, PZ + 2.9), W, 9, 'lantern') for s in (-1, 1)] + [((x, y, PZ + .85), W, 5, 'lantern') for x, y in ((73.6, 25.67), (78.6, 27.53))] + [(story.LAMP, '#FFC98A', 6, 'lantern')]
    a, b = tk(-.17, 0), tk(-.17, -1.6); return L + [((*a, 2.0), C, 4, 'indoor'), ((*b, 2.7), '#FFC6B0', 6, 'neon'), ((-11.0, -55, 2.6), '#CFE4FF', 7, 'neon'), ((49.0, 41, float(rv.deck_z(49)) + 1.8), '#FFB25A', 4, 'neon'), ((6.9, -37, 3.6), '#F6C6D6', 6, 'neon')]


def pond_ring(ang, off):
    """荷花池外 off 米处、方位角 ang（数学角度）的点和朝池心的 yaw。"""
    d = A([math.cos(rad(ang)), math.sin(rad(ang))]); c = A([-37., 34.]); t = np.linspace(4, 30, 600); q = c + d * t[:, None]; f = pl.pond(q[:, 0], q[:, 1]); i = int(np.argmax(f > off)); e = .1; p = q[i]; g = A([pl.pond(A([p[0] + e]), A([p[1]]))[0] - f[i], pl.pond(A([p[0]]), A([p[1] + e]))[0] - f[i]]); return p, math.degrees(math.atan2(-g[0], -g[1])) % 360


def build(W, nav):
    """返回 layout 字典（Unity 坐标）。"""
    r3 = lambda v: round(float(v), 3); U = lambda x, y, z: [r3(x), r3(z), r3(y)]; w = lambda a: round(float(a) % 360, 1)

    def Z(x, y, top=30.):
        z = nav.floor(x, y, top)
        if z is None: print('  量不到地面', round(float(x), 2), round(float(y), 2)); z = gr.H(x, y)
        return z
    bench = list(BENCH)
    for a in POND_BENCH: p, yaw = pond_ring(a, 4.55); bench.append(('bench_wood', round(p[0], 2), round(p[1], 2), round(yaw)))
    P = []; add = lambda i, x, y, yaw, s=1., z=None: P.append(dict(id=i, pos=U(x, y, Z(x, y) if z is None else z), yaw=w(yaw), scale=s))
    for i, x, y, a, s in pl.trees(): add(i, x, y, a, s)
    for b in bench: add(*b)
    for x, y, a in LAMPP: add('lamp_retro', x, y, a)
    for a in (182, 296, 5, 75, 140): p, yaw = pond_ring(a, 4.5); add('lamp_retro', p[0], p[1], yaw)
    for q in PROPS: add(*q)
    # 灌木和花丛：路边、长椅旁、墙脚
    g = np.random.default_rng(303); SZ = dict(bush_round=.55, flowers_a=.55, flowers_b=.55, hedge=1.05, parasol_set=1.15, cafe_set=.85, bike_rack=1.3, vending_a=.7, vending_b=.7, notice_board=.95)

    C = np.stack([g.uniform(-71, 66, 5000), g.uniform(-71, 71, 5000)], 1); X, Y = C.T; pf = pl.paths(X, Y); f = np.minimum(np.minimum(pf, pl.play(X, Y)), pl.fitness(X, Y)); d, a = pl.theatre_polar(X, Y); u = g.random(5000)
    ok = (f > .67) & (pf < 1.9) & (pl.pond(X, Y) > 1) & ((X < 60) | (pl.lagoon(X, Y) > 1)) & ~((np.abs(a) < 1.45) & (d < 13.6)) & ~gr.holes(X, Y) & ~((X > 14) & (X < 33) & (u < .5)) & ~((X > 47) & (u < .6)); n = 0
    for x, y in C[ok]:
        if n >= 96: break
        if any(math.hypot(q['pos'][0] - x, q['pos'][2] - y) < .55 + (.55 if q['id'][:4] in ('saku', 'tree', 'will') else SZ.get(q['id'], .6)) for q in P): continue
        z = Z(x, y)
        if nav.gap(x, y, z, (.62, 1.0), 2.) > .58: add(('bush_round', 'flowers_a', 'flowers_b')[n % 3], x, y, g.integers(0, 24) * 15, round(float(g.uniform(.9, 1.15)), 2)); n += 1
    for x0, y0, dx, dy, m, yaw in ((-71.55, 10.4, 0, 2.05, 4, 90), (-71.55, -10.4, 0, -2.05, 4, 90), (-7.0, 71.5, -2.05, 0, 4, 180), (7.0, 71.5, 2.05, 0, 4, 180), (-7.0, -71.5, -2.05, 0, 4, 0), (7.0, -71.5, 2.05, 0, 4, 0), (-17.6, -58.1, 0, 2.05, 4, 270)):
        for i in range(m):
            x, y = x0 + dx * i, y0 + dy * i
            if not any(math.hypot(q['pos'][0] - x, q['pos'][2] - y) < 1.15 for q in P): add('hedge', x, y, yaw)
    sp = []
    for i, k, nm, x, y, yaw, *z in SPOTS: z = z[0] if z and z[0] is not None else Z(x, y, 2.4 if i == 'swing' else 30.) + (.04 if i == 'picnic' else 0); sp.append(dict(id=i, kind=k, name=nm, pos=U(x, y, z), yaw=w(yaw)))
    st = [dict(pos=U(x, y, Z(x, y, 1.9 if p == 'work' and w_ == 'staff' and x > -20 else 30.)), yaw=w(yaw), pose=p, who=w_) for x, y, yaw, p, w_ in STANDS]
    for i, s, who in SITTERS: _, x, y, yaw = bench[i]; q = A([x, y]) + X_(yaw) * s; st.append(dict(pos=U(q[0], q[1], Z(q[0], q[1]) + .45), yaw=w(yaw), pose='sit', who=who))
    st += [dict(pos=U(x, y, z), yaw=w(yaw), pose='sit', who=who) for x, y, yaw, z, who in PERCH]
    names = list(N); ix = {k: i for i, k in enumerate(names)}; E, seen = [], set()
    for s, wd in CH:
        s = s.split()
        for a, b in zip(s[:-1], s[1:]):
            k = tuple(sorted((ix[a], ix[b])))
            if k not in seen: seen.add(k); E.append([ix[a], ix[b], wd])
    mv = []
    for n_ in sorted(W.mov):
        if n_ == 'A_lighthouse_lamp': m = ('turn', [0, 1, 0], 360, 8.)
        elif n_ == 'A_ducks': m = ('turn', [0, 1, 0], 360, 90.)
        elif n_.startswith('A_pinwheel'): m = ('turn', [1, 0, 0], 360, round(1.8 + .27 * (int(n_[-1]) * 3 % 5), 2))
        else: m = ('slide', [0, 1, 0], .05, 2.6 if n_[-1] == '1' else 3.1)
        mv.append(dict(object=n_, kind=m[0], axis=m[1], amount=m[2], seconds=m[3], on='loop'))
    return dict(key='riverside', version=1, spawns=[dict(id=i, pos=U(x, y, Z(x, y)), yaw=w(a)) for i, x, y, a in SPAWNS], doors=[], spots=sp, stands=st, walk=dict(nodes=[U(*N[k], Z(*np.clip(N[k], -72.97, 90)[:2] if abs(N[k][1]) < 72.98 else (N[k][0], math.copysign(72.97, N[k][1])))) for k in names], edges=E), props=P,
                lamps=[dict(pos=U(*p), color=c, range=r, kind=k) for p, c, r, k in lights()], sounds=[dict(kind=k, pos=U(x, y, (Z(x, y) or 0) + 1.), radius=r) for k, x, y, r in SOUNDS], movers=mv, areas=[dict(name=a, center=[x, z], size=[sx, sz]) for a, x, z, sx, sz in AREAS]), names
