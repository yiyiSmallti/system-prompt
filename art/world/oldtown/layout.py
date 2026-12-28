"""收集 layout.json 的内容；所有输入用建模时的局部坐标，写出时换成 Unity 坐标 (东, 上, 北)。"""
import math
import numpy as np

SIZE = dict(vending_a=(1.15, .75, 1.83), vending_b=(1.15, .75, 1.83), bench_wood=(1.6, .6, .8), bench_stone=(1.8, .5, .45), bins=(1.2, .5, 1), mailbox=(.5, .5, 1.35), phone_booth=(.95, .95, 2.3), bike_a=(.55, 1.7, 1.05), bike_b=(.55, 1.7, 1.05), bike_rack=(2.5, .8, .9),
            lamp_street=(.4, .4, 6.5), lamp_retro=(.4, .4, 3.8), utility_pole=(.34, .34, 9), road_mirror=(.5, .3, 2.8), guard_rail=(2, .15, .8), bollard=(.2, .2, .8), planter=(1.2, .45, .6), pots=(.9, .5, .6), a_board=(.6, .6, .9), flag=(.3, .3, 2.4), cone=(.35, .35, .7), ac_unit=(.8, .35, .6),
            notice_board=(1.8, .2, 2), fountain_drink=(.4, .4, .95), crates=(.9, .6, .9), boxes=(1, .8, .8), lantern_red=(.35, .35, .5), string_lights=(4, .1, .5), cafe_set=(1.6, 1.6, .75), parasol_set=(2.2, 2.2, 2.4), gacha=(1.2, .45, 1.3), claw_machine=(1, 1, 1.95), wifi_beacon=(.8, .8, 3.2),
            sakura_a=(6.4, 6.4, 6.6), sakura_b=(6.6, 6.6, 7.2), sakura_c=(6.2, 6.2, 6.2), sakura_young=(2.6, 2.6, 4), tree_green_a=(5, 5, 7), tree_green_b=(5, 5, 7), pine=(4, 4, 8), ginkgo=(4.4, 4.4, 7), bamboo=(1.6, 1.6, 6), bush_round=(1, 1, .8), hedge=(2, .7, .9), flowers_a=(1, 1, .3), flowers_b=(1, 1, .3), grass=(.6, .6, .3),
            car_kei=(1.48, 3.4, 1.7), car_van=(1.7, 4.4, 1.95), truck_small=(1.7, 4.7, 2.0), scooter=(.7, 1.8, 1.1))
WALKTHRU = {'lantern_red', 'string_lights', 'ac_unit', 'grass', 'flowers_a', 'flowers_b'}       # 不挡路
TRUNK = {'sakura_a': .45, 'sakura_b': .45, 'sakura_c': .45, 'sakura_young': .22, 'tree_green_a': .45, 'tree_green_b': .45, 'pine': .45, 'ginkgo': .4, 'bamboo': .7}


class Layout:
    def __init__(s): s.props, s.lamps, s.stands, s.spots, s.doors, s.spawns, s.sounds, s.movers, s.areas, s.nodes, s.edges, s.nn, s.solid = [], [], [], [], [], [], [], [], [], [], [], {}, []

    @staticmethod
    def w(g, p): return np.array(p, float) if g is None else g.world(p)
    @staticmethod
    def yaw(g, rz=0., yaw=None):
        """局部正面 -Y 转 rz 后在世界里的朝向；g 为空时直接用 yaw。"""
        if g is None: return float(yaw or 0) % 360
        d = g.M[:3, :3] @ np.array([math.sin(rz), -math.cos(rz), 0.]); return math.degrees(math.atan2(d[0], d[1])) % 360

    def prop(s, g, id, p, rz=0., scale=1., yaw=None, **kw): assert id in SIZE, id; s.props.append(dict(id=id, p=s.w(g, p), yaw=s.yaw(g, rz, yaw), scale=scale, **kw))
    def lamp(s, g, p, color='#FFCB8C', rng=6., kind='lantern'): s.lamps.append(dict(p=s.w(g, p), color=color, range=float(rng), kind=kind))
    def stand(s, g, p, rz=0., pose='stand', who='any', yaw=None): s.stands.append(dict(p=s.w(g, p), yaw=s.yaw(g, rz, yaw), pose=pose, who=who))
    def spot(s, g, id, kind, name, p, rz=0., yaw=None): s.spots.append(dict(id=id, kind=kind, name=name, p=s.w(g, p), yaw=s.yaw(g, rz, yaw)))
    def door(s, g, id, name, p, width, rz=0., yaw=None): s.doors.append(dict(id=id, name=name, p=s.w(g, p), yaw=s.yaw(g, rz, yaw), width=width))
    def sound(s, kind, p, r): s.sounds.append(dict(kind=kind, p=np.array(p, float), radius=r))
    def mover(s, obj, kind, axis, amount, seconds, on): s.movers.append(dict(object=obj, kind=kind, axis=axis, amount=amount, seconds=seconds, on=on))

    def turn(s, g, obj, d, amount, seconds, on='loop'):
        """绕轴转：d 为局部方向。轴朝着看的人时，正角度就是顺时针（Unity 左手系）。"""
        d = g.M[:3, :3] @ np.array(d, float); d = d / np.linalg.norm(d); s.mover(obj, 'turn', [round(float(d[0]), 4) + 0., round(float(d[2]), 4) + 0., round(float(d[1]), 4) + 0.], amount, seconds, on)

    def node(s, key, x, y, z): s.nn[key] = len(s.nodes); s.nodes.append(np.array([x, y, z], float)); return s.nn[key]
    def edge(s, a, b, w): s.edges.append((s.nn.get(a, a), s.nn.get(b, b), w))

    def json(s):
        r = lambda v, k=3: round(float(v) + 0., k); u = lambda p: [r(p[0]), r(p[2]), r(p[1])]; q = lambda y: r(y % 360, 1) % 360
        return dict(key='oldtown', version=1,
                    spawns=[dict(id=d['id'], pos=u(d['p']), yaw=q(d['yaw'])) for d in s.spawns],
                    doors=[dict(id=d['id'], name=d['name'], pos=u(d['p']), yaw=q(d['yaw']), width=r(d['width'], 2)) for d in s.doors],
                    spots=[dict(id=d['id'], kind=d['kind'], name=d['name'], pos=u(d['p']), yaw=q(d['yaw'])) for d in s.spots],
                    stands=[dict(pos=u(d['p']), yaw=q(d['yaw']), pose=d['pose'], who=d['who']) for d in s.stands],
                    walk=dict(nodes=[u(p) for p in s.nodes], edges=[[int(a), int(b), r(w, 2)] for a, b, w in s.edges]),
                    props=[{**dict(id=d['id'], pos=u(d['p']), yaw=q(d['yaw']), scale=r(d['scale'])), **({'to': u(d['to'])} if 'to' in d else {})} for d in s.props],
                    lamps=[dict(pos=u(d['p']), color=d['color'], range=r(d['range'], 2), kind=d['kind']) for d in s.lamps],
                    sounds=[dict(kind=d['kind'], pos=u(d['p']), radius=r(d['radius'], 1)) for d in s.sounds],
                    movers=s.movers, areas=s.areas)
