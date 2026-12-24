# -*- coding: utf-8 -*-
"""把各个部件拼起来，整理 layout。"""
import json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from world import *
import far as farmod
import parts_a
import parts_b
import parts_c
import parts_d
import parts_e


class Active:
    """会动的件：每件一个网格篮子，坐标相对转轴。"""

    def __init__(s): s.d = {}

    def new(s, name, origin):
        k = Kit(); s.d[name] = (k, tuple(origin)); return k


class W: pass


def build():
    w = W(); w.K, w.A, w.C, w.L, w.F, w.G = Kit(), Active(), Col(), Layout(), Kit(), Ground(); K, A_, C, L = w.K, w.A, w.C, w.L
    parts_a.ground(w.G); w.G.solve(); w.G.emit(K); parts_a.curbs(w.G, K, C); lawn_col(w.G, C)
    parts_a.boundary(K, C, L); parts_a.gym(K, C, L, A_); parts_a.canteen(K, C, L, A_)
    parts_b.club(K, C, L, A_); parts_b.plaza(K, C, L)
    parts_c.stands(K, C, L); parts_c.scoreboard(K, C, L, A_); parts_c.hut(K, C, L); parts_c.bibs(K, C, L); parts_c.field(K, C, L, A_)
    parts_d.pool(K, C, L, A_); parts_d.tennis(K, C, L); parts_d.basketball(K, C, L); parts_d.garden(K, C, L, A_); parts_d.forecourt(K, C, L); parts_d.bikeshed(K, C, L); parts_d.playground(K, C, L); parts_d.grove(K, C, L)
    parts_e.build(w); w.F.win = K.win; farmod.build(w.F, w.G)
    settle(w); w.layout = tidy(L)
    return w


def lawn_col(G, C):
    """草坪比路面高 5 厘米：碰撞体另铺一层简化过的草坪顶面，免得人陷进草里。"""
    H = simple(G, {'lawn'}, .05, 'pave')
    for t, n in zip(H.T, H.name):
        if n == 'lawn': C.face([(*H.P[k], GL) for k in t])


def settle(w):
    """没写高度的点落到碰撞体地面上。"""
    v = [p for g in w.C.G.values() for t in g for p in t]; w.bvh = BVHTree.FromPolygons(v, [(i, i + 1, i + 2) for i in range(0, len(v), 3)], all_triangles=True)
    for e, x, y, h in w.L.auto:
        z = w.bvh.ray_cast(Vector((x, y, h)), Vector((0, 0, -1)), 4)[0]; z = round(z.z if z else G0, 3)
        if isinstance(e, list): e[1] = z
        else: e['pos'][1] = z


def tidy(L):
    d = dict(key='campus_sports', version=1, spawns=L.d['spawns'], doors=L.d['doors'], spots=L.d['spots'], stands=L.d['stands'], walk=dict(nodes=L.nodes, edges=L.edges),
             props=L.d['props'], lamps=L.d['lamps'], sounds=L.d['sounds'], movers=L.d['movers'], areas=L.d['areas'])
    for k in ('spawns', 'doors', 'spots', 'stands'):
        for e in d[k]: e['yaw'] = round(e['yaw'] % 360, 1)
    for p in d['props']: p['yaw'] = round(p['yaw'] % 360, 1)
    return d


def reference(w):
    import look
    b = Kit(); look.backdrop(b); p = Kit(); q = Kit()
    for i, e in enumerate(w.layout['props']): x, z, y = e['pos']; look.prop(p, e['id'], x, y, z, e['yaw'], e['scale'], i)
    for i, e in enumerate(w.layout['stands']): x, z, y = e['pos']; look.person(q, x, y, z, e['yaw'], e['pose'], e['who'], i)
    n = 0
    for e in w.layout['spots']:
        x, z, y = e['pos']
        if e['kind'] == 'talk': look.person(q, x, y, z, e['yaw'], 'stand', 'student', 200 + n); n += 1
        if e['kind'] == 'sit' and int(e['id'].split('_')[-1]) % 2 if e['id'][-1].isdigit() else False: look.person(q, x, y, z, e['yaw'], 'sit', 'student', 300 + n); n += 1
        if e['kind'] == 'wifi': look.prop(p, 'wifi_beacon', x, y, z, e['yaw'], 1, 0)
    return dict(REF_backdrop=b, REF_props=p, REF_people=q)


def layout_text(d):
    """每个条目一行，方便人读和对比。"""
    j = lambda x: json.dumps(x, ensure_ascii=False, separators=(',', ':')); out = []
    for k, v in d.items():
        if isinstance(v, list): out.append('%s:[\n  %s\n ]' % (j(k), ',\n  '.join(j(e) for e in v)) if v else '%s:[]' % j(k))
        elif k == 'walk': out.append('"walk":{"nodes":%s,\n  "edges":%s}' % (j(v['nodes']), j(v['edges'])))
        else: out.append('%s:%s' % (j(k), j(v)))
    return '{' + ',\n '.join(out) + '\n}'
