"""layout.json：出生点、门、互动点、站位、路网、声音、分区。这里的坐标按平面写（x 东、y 北），高度从碰撞体上取，输出时换成 Unity 的 x,y,z。"""
from plan import *
from park import PARK_PATHS, LAWN_PATHS, FIELD_PATHS, WIFI
from green import GAZEBO, TRAIL, TREE

SEAT = .45                                                     # 公共长椅的坐面高


def build(K, top):
    """top(x, y) 返回该处能站的地面高度"""
    u3 = lambda x, y, z=None: [round(x, 3), round(top(x, y) if z is None else z, 3), round(y, 3)]
    cp_ = lambda y, o=5.8: cp(y, o)

    spawns = [dict(id=i, pos=u3(x, y), yaw=w) for i, x, y, w in (
        ('main', 0, -69.4, 0), ('gate_north', 0, 68.6, 180), ('gate_west', -68.5, 0, 90), ('gate_east', 68.5, 0, 270),
        ('plaza', 0, -12.4, 0), ('cafe', -10.9, -69.3, 135), ('bakery', -8.9, 62.6, 90))]
    doors = [dict(id='cafe', name='三点咖啡 3AM COFFEE', pos=u3(-12.1, -68.1), yaw=135, width=1.79),
             dict(id='bakery', name='麦田面包房', pos=u3(-10.6, 62.6), yaw=90, width=1.71)]

    S = []

    def spot(id, kind, name, x, y, yaw, z=None):
        S.append(dict(id=id, kind=kind, name=name, pos=u3(x, y, z), yaw=yaw))
    spot('wifi_sakura', 'wifi', '口袋花园的信标位', *WIFI, 0)
    spot('photo_arch', 'photo', '花拱正中', 0, -64.8, 0)
    spot('photo_bridge_mid', 'photo', '中桥看水渠', 13.7, 2.2, 0)
    spot('photo_bridge_north', 'photo', '北桥看花筏', 9.3, 40.6, 180)
    spot('photo_hill', 'photo', '望花坡', 46.3, -58.4, 3)
    spot('look_clock', 'look', '旧钟柱', 0, -3.8, 0)
    spot('look_petals', 'look', '花筏', 12.45, -28.0, 270)
    spot('look_wisteria', 'look', '紫藤架', 26.2, 41.25, 90)
    spot('look_scarecrow', 'look', '麦田里的稻草人', -33.8, 50.2, 0)
    spot('look_greenhouse', 'look', '玻璃花房', -37.0, -33.3, 180)
    spot('board_pocket', 'board', '街区布告栏', -19.6, -16.1, 180)
    spot('phone_pocket', 'phone', '公用电话', -21.5, -5.2, 270)
    spot('shop_florist', 'shop', '四月花铺', -16.8, 5.6, 0)
    spot('shop_photo', 'shop', '晴日照相馆', 27.3, 5.6, 0)
    spot('shop_station', 'shop', '蓝格子文具', 26.3, -5.6, 180)
    spot('shop_vending', 'shop', '自动贩卖机', -21.6, -13.9, 270)
    spot('shop_gacha', 'shop', '扭蛋机', 20.2, -10.2, 90)
    spot('stall_flower', 'stall', '小花车', -10.95, 12.1, 270)
    spot('sit_plaza', 'sit', '广场环椅', -6.35, -6.35, 45, G + SEAT)
    spot('sit_water', 'sit', '亲水台阶', 7.95, 33.75, 90)
    spot('sit_picnic', 'sit', '野餐垫', 43.4, -50.6, 15)
    spot('talk_terrace', 'talk', '露天座', -14.4, -52.3, 270)
    spot('talk_baker', 'talk', '面包窑边', -15.9, 53.9, 270)
    spot('talk_plaza', 'talk', '钟柱下', 4.4, -4.6, 315)
    spot('item_tree', 'item', '大樱花树下', 48.6, -48.4, 310)
    spot('sit_tree', 'sit', '大樱花的环椅', TREE[0] - .72, TREE[1] - .72, 225)
    spot('sit_gazebo', 'sit', '凉亭', GAZEBO[0], GAZEBO[1] - 1.92, 0, G + SEAT)
    spot('look_wheat', 'look', '麦田', -48.6, 58.0, 270)
    spot('item_sandbox', 'item', '沙坑边', 39.1, 36.4, 90)
    spot('cat_oven', 'cat', '烤火的橘猫', -16.5, 55.0, 240)
    spot('cat_studio', 'cat', '照相馆墙根', 20.3, 14.9, 90)

    T = []

    def st(x, y, yaw, pose, who='any', z=None):
        T.append(dict(pos=u3(x, y, z), yaw=yaw % 360, pose=pose, who=who))
    for x, y, w, who in ((-5.55, -52.9, 90, 'student'), (-5.55, -52.1, 90, 'student'), (-5.55, -30.0, 90, 'elder'), (-5.55, 29.6, 90, 'adult'), (-5.55, 52.5, 90, 'any'), (5.55, -56.6, 270, 'student'),
                         (5.55, -33.4, 270, 'any'), (5.55, 18.4, 270, 'adult'), (5.55, 56.25, 270, 'elder')):
        st(x, y, w, 'sit', who, G + SEAT)
    for a, who in ((222, 'elder'), (314, 'student'), (318.6, 'student'), (46, 'child'), (134, 'any')):    # 广场环椅，面朝钟柱
        x, y = 9.02 * math.cos(math.radians(a)), 9.02 * math.sin(math.radians(a))
        st(x, y, round((270 - a) % 360, 1), 'sit', who, G + SEAT)
    st(-1.7, -59.2, 20, 'phone', 'student')                    # 大道上拍花、聊天
    st(2.3, -50.6, 200, 'chat', 'student')
    st(2.9, -51.7, 330, 'chat', 'student')
    st(-3.2, -36.0, 40, 'stand', 'adult')
    st(-2.6, 23.4, 150, 'chat', 'student')
    st(-1.8, 22.3, 320, 'chat', 'student')
    st(2.4, 36.2, 0, 'phone', 'student')
    st(3.4, 63.4, 180, 'stand', 'elder')
    for i in range(4):                                         # 面包房门口排队
        st(-9.0 + .06 * (i % 2), 61.3 - .85 * i, 0, 'queue', ('student', 'adult', 'student', 'elder')[i])
    st(-8.8, -65.4, 250, 'phone', 'student')                   # 咖啡店外
    st(-14.0, -49.0, 200, 'work', 'staff')
    st(-18.6, -52.6, 110, 'chat', 'adult')
    st(-17.8, -53.4, 320, 'chat', 'adult')
    st(-18.4, 6.0 - 1.9, 20, 'stand', 'adult')                 # 花铺
    st(-12.0, 13.2, 130, 'work', 'staff')
    st(24.2, 4.7, 10, 'stand', 'student')                      # 照相馆橱窗
    st(22.9, -5.0, 185, 'chat', 'student')                     # 文具店
    st(23.8, -4.6, 260, 'chat', 'student')
    st(12.4, 2.4, 0, 'lean', 'any')                            # 桥栏边
    st(15.0, -2.4, 180, 'lean', 'student')
    st(9.0, 40.5, 180, 'lean', 'student')
    st(9.9, -40.5, 0, 'lean', 'any')
    st(7.75, 34.6, 90, 'sit', 'student')                       # 水边台阶
    st(12.5, -26.4, 270, 'stand', 'child')
    st(44.9, 45.9, 0, 'stand', 'adult')                        # 公园
    st(50.4, 41.4, 40, 'stand', 'adult')
    st(39.5, 38.4, 130, 'stand', 'child')
    st(24.4, 41.9, 200, 'chat', 'elder')
    st(25.3, 40.9, 20, 'chat', 'elder')
    st(36.5, 39.4, 235, 'stand', 'child')
    st(54.4, 37.2, 300, 'stand', 'child')
    st(43.1, -51.0, 40, 'sit', 'student')                      # 野餐
    st(43.9, -50.2, 200, 'sit', 'student')
    st(51.4, -50.0, 330, 'sit', 'adult')
    st(52.6, -40.9, 230, 'sit', 'any')
    st(47.6, -52.4, 350, 'phone', 'student')
    st(TREE[0] + .72, TREE[1] - .72, 135, 'sit', 'student')
    st(TREE[0] + 1.0, TREE[1] + .2, 80, 'sit', 'student')
    st(GAZEBO[0] - .75, GAZEBO[1] + 1.92, 180, 'sit', 'elder', G + SEAT)
    st(GAZEBO[0] + .5, GAZEBO[1] + 1.92, 180, 'sit', 'adult', G + SEAT)
    st(-48.2, 60.6, 280, 'stand', 'child')
    st(-49.0, 55.4, 270, 'work', 'adult')
    st(-20.2, -13.9, 270, 'stand', 'student')                  # 口袋花园
    st(-18.9, -15.5, 190, 'stand', 'adult')
    st(-42.0, 31.0, 90, 'work', 'elder')                       # 菜地、花田
    st(-35.8, -32.6, 180, 'work', 'adult')
    st(-45.6, -50.6, 180, 'phone', 'any')
    st(-32.6, 3.0, 180, 'chat', 'adult')
    st(-31.6, 2.4, 300, 'chat', 'elder')
    st(41.4, -2.7, 20, 'stand', 'child')

    # ---------- 路网
    N, E = [], []

    def node(x, y, tol=.45):
        for i, (a, b) in enumerate(N):
            if math.hypot(a - x, b - y) < tol:
                return i
        N.append((x, y))
        return len(N) - 1

    def path(pts, w):
        q = [node(*p) for p in pts]
        for a, b in zip(q[:-1], q[1:]):
            if a != b and not any({a, b} == {c, d} for c, d, _ in E):
                E.append([a, b, w])
    ring = lambda a, r=5.6: (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
    for s in (-1, 1):                                          # 大道
        path([(0, s * 73.), (0, s * 69.6), (0, s * 57.), (0, s * 45.), (0, s * 41.25), (0, s * 29.), (0, s * 15.), (0, s * 11.), ring(s * 90)], 7.)
        path([(0, s * 45.), (-8.4, s * 45.)], 2.4)             # 过种植带
        path([(0, s * 15.), (-8.4, s * 15.)], 2.4)
        path([(0, s * 69.6), (-8.4, s * 69.)], 2.4)
        path([(-8.4, s * 69.), (-8.4, s * 57.), (-8.4, s * 45.), (-8.4, s * 36.), (-8.4, s * 25.), (-8.4, s * 15.), (-9.6, s * 8.6), (-12.4, s * 2.6), (-12.4, 0)], 2.6)
        path([(0, s * 41.25), (4.4, s * 41.25), (6.9, s * 41.25), (9.3, s * 41.25), (11.7, s * 41.25), cp_(s * 41.25)], 2.2)
        path([(0, s * 69.6), (6.15, s * 69.55), (6.7, s * 71.3), (15.1, s * 71.3)], 1.4)
        path([(15.1, s * 71.3), cp_(s * 60.), cp_(s * 50.), cp_(s * 41.25), cp_(s * 30.), cp_(s * 22.), cp_(s * 15.), cp_(s * 9.), (20.2, s * 4.4), (20.2, 0)], 2.4)
    for a in range(0, 360, 45):
        path([ring(a), ring(a + 45)], 2.2)
    path([(-73., 0), (-58., 0), (-42.6, 0), (-26., 0), (-12.4, 0), ring(180)], 5.)
    path([ring(0), (9.6, 0), (13.7, 0), (17.6, 0), (20.2, 0), (34., 0), (50.4, 0), (62., 0), (73., 0)], 5.)
    path([(0, 29.), (4.4, 33.75), (6.0, 33.75), (7.7, 33.75)], 1.6)             # 亲水台阶
    path([cp_(-30.), (13.4, -28.), (12.4, -28.)], 1.6)
    path([(-8.4, -69.), (-10.9, -69.3), (-12.1, -68.1)], 1.6)  # 店门
    path([(-8.4, 62.6), (-10.6, 62.6)], 1.6)
    N_ = node(-8.4, 62.6)
    path([(-8.4, 69.), (-8.4, 62.6), (-8.4, 57.)], 2.6)
    E[:] = [e for e in E if {e[0], e[1]} != {node(-8.4, 69.), node(-8.4, 57.)}]
    path([(-8.4, -57.), (-9.2, -52.), (-10.9, -52.), (-14.2, -52.)], 1.4)  # 露天座
    path([(-8.4, 45.), (-10.4, 52.1), (-15.2, 52.1)], 1.4)     # 面包房小院
    path([(-26., 0), (-16.8, 5.2), (-12.4, 2.6)], 2.)          # 花铺、口袋花园
    path([(-12.4, -2.6), (-16.9, -5.4)], 1.8)
    path([(-12.4, -2.6), (-13.3, -9.0), (-12.9, -14.4), (-18.9, -14.4), (-19.6, -15.7)], 1.6)
    path([(-16.9, -5.4), (-21.2, -5.4)], 1.6)
    path([(20.2, 0), (27.3, 5.2), (34., 0)], 2.)               # 照相馆、文具店
    path([(20.2, 0), (26.3, -5.2), (34., 0)], 2.)
    thin = lambda p: [p[0]] + p[2:-1:2] + [p[-1]]
    P0, P1, P2, P3_, P4 = [q for q, _ in PARK_PATHS]           # 公园
    path([cp_(41.25), (18.4, 41.25), (26.2, 41.25), (32.5, 41.25), (36.5, 41.6), (41.2, 41.0), (45.4, 39.4), (48.0, 30.4)], 2.2)
    path(thin(P1)[::-1] + [(46.6, 18.0)], 2.)
    path([cp_(60.)] + thin(P2)[1:] + [(45.4, 51.6), (46.6, 45.4), (45.4, 39.4)], 1.8)
    path([(46.6, 45.4), (50.4, 41.0), (45.4, 39.4)], 1.8)
    path([(50.4, 41.0), (53.4, 41.2), (55.8, 43.4), (59.0, 46.6)] + thin(P3_)[1:], 1.8)
    path([(36.5, 41.6)] + thin(P4)[1:], 1.8)
    L0, L1, L2 = [q for q, _ in LAWN_PATHS]                    # 草坡
    path([cp_(-22.)] + thin(L0)[1:-1] + [(50.4, -3.4), (50.4, 0)], 2.2)
    path([cp_(-60.)] + thin(L1)[1:], 1.8)
    path([thin(L1)[1]] + thin(L2)[1:], 1.8)
    path([(47.4, -70.0)] + TRAIL[::6] + [TRAIL[-1]], 1.4)
    path([(-42.2, 45), (-42.2, 31.), (-42.2, 18.4), (-42.2, 3.4), (-42.6, 0), (-43., -3.4), (-43., -18.6), (-43., -32.), (-43., -45)], 1.8)   # 西边
    path([(-42.2, 45), (-42.2, 58.), (-42.2, 70.6)], 1.8)
    path([(-43., -45), (-45.6, -46.), (-45.6, -50.2)], 1.8)
    path([(-43., -32.), (-48.6, -31.7), (-54.4, -30.6), GAZEBO], 1.6)
    for s in (-1, 1):
        x = -42.2 if s > 0 else -43.
        path([(-8.4, s * 45.), (-11.4, s * 45.), (-26., s * 45.), (x, s * 45.), (-58., s * 45.), (-70.6, s * 45.)], 2.4)
    walk = dict(nodes=[u3(x, y) for x, y in N], edges=E)

    sounds = [dict(kind=k, pos=u3(x, y), radius=r) for k, x, y, r in (
        ('street', 0, -48, 34), ('street', 0, 48, 34), ('street', 0, -5, 26), ('street', -45, 0, 26), ('street', 50, 0, 26), ('river', 12.2, -28, 13), ('river', 9.3, -41.25, 12), ('river', 7.8, 33.75, 13), ('river', 9.3, 41.25, 12),
        ('river', 13.7, 0, 10), ('park', 47, 42, 26), ('park', 46, -48, 28), ('park', -52, 46, 26), ('park', -48, -50, 26))]
    areas = [dict(name=n, center=[x, y], size=[w, d]) for n, x, y, w, d in (
        ('樱花大道', 0, 0, 13, 146), ('旧钟广场', 0, 0, 22, 22), ('花筏渠', 9.8, 0, 9, 146), ('三点咖啡', -17, -59, 14, 24), ('麦田面包房', -15.8, 58.4, 12, 21), ('四月花铺', -18.2, 10.2, 12, 13),
        ('晴日照相馆', 26.2, 10.2, 11, 13), ('蓝格子文具', 26.2, -10.4, 11, 13), ('口袋花园', -17, -11, 13, 15), ('樱见公园', 44.8, 45.5, 54, 54), ('望花坡', 44.8, -45.5, 54, 54), ('麦田与菜畦', -49, 45, 48, 54), ('郁金香田', -49, -45, 48, 54),
        ('横街西段', -42, 0, 62, 8), ('横街东段', 45, 0, 56, 8))]
    return dict(key='sakura', version=1, spawns=spawns, doors=doors, spots=S, stands=T, walk=walk, props=K.props, lamps=K.lamps, sounds=sounds, movers=K.movers, areas=areas)
