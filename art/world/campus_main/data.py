"""碰撞体收集器和 layout.json 的记录器。这里都用 Blender 坐标（x 东、y 北、z 上），写出时再换成 Unity 的 (x, z, y)。"""
import json
import math
import numpy as np

G0 = 0.12               # 街区地面高度


class Col:
    """碰撞体：三角面列表。named 里的单独成 C_<同名>。"""
    def __init__(s): s.T = []; s.named = {}; s.dst = s.T

    def into(s, name): s.dst = s.named.setdefault(name, []) if name else s.T; return s

    def tris(s, T): s.dst.append(np.asarray(T, float).reshape(-1, 3, 3))
    def quad(s, a, b, c, d): s.tris([[a, b, c], [a, c, d]])

    def box(s, lo, hi, bottom=False, top=True):
        lo, hi = np.minimum(lo, hi).astype(float), np.maximum(lo, hi).astype(float); s.prism([(lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1])], lo[2], hi[2], bottom, top)

    def prism(s, pts, z0, z1, bottom=False, top=True):
        """平面多边形（逆时针）拉起来的柱体；凹多边形走 cdt。"""
        p = np.array([q[:2] for q in pts], float); a = np.roll(p, -1, 0); area = (p[:, 0]*a[:, 1]-a[:, 0]*p[:, 1]).sum()
        if area < 0: p = p[::-1]
        n = len(p); v = lambda i, z: (*p[i % n], z)
        for i in range(n): s.quad(v(i, z0), v(i+1, z0), v(i+1, z1), v(i, z1))
        if top or bottom:
            from kit import cdt
            V, F = cdt([tuple(q) for q in p]); H = lambda z: np.concatenate([V, np.full((len(V), 1), float(z))], 1)
            if top: s.tris(H(z1)[F])
            if bottom: s.tris(H(z0)[F][:, ::-1])

    def ramp(s, x0, x1, y0, y1, z0, z1, axis='y', base=0.0):
        """斜坡：沿 axis 从起点的 z0 升到终点的 z1，两侧和高端有立面。终点坐标可以比起点小，这时对调另一轴，面才不会朝里。"""
        if axis == 'y' and y1 < y0: x0, x1 = x1, x0
        if axis != 'y' and x1 < x0: y0, y1 = y1, y0
        if axis == 'y': lo = [(x0, y0, z0), (x1, y0, z0)]; hi = [(x1, y1, z1), (x0, y1, z1)]
        else: lo = [(x0, y1, z0), (x0, y0, z0)]; hi = [(x1, y0, z1), (x1, y1, z1)]
        a, b = lo; c, d = hi; f = lambda p: (p[0], p[1], base)
        s.quad(a, b, c, d); s.quad(f(b), f(c), c, b); s.quad(f(d), f(a), a, d); s.quad(f(c), f(d), d, c); s.quad(f(a), f(b), b, a) if max(z0, base)-base > 1e-6 else None

    def wall(s, a, b, h, z=0.0, t=.3):
        """两点之间的一堵碰撞墙，两头各多出半个厚度，拐角不留缝。"""
        a, b = np.asarray(a[:2], float), np.asarray(b[:2], float); d = (b-a)/np.linalg.norm(b-a); n = np.array([d[1], -d[0]])*t/2; a, b = a-d*t/2, b+d*t/2; s.prism([a+n, b+n, b-n, a-n], z, z+h)

    def count(s): return sum(len(t) for t in s.T)+sum(len(t) for q in s.named.values() for t in q)


class Lay:
    def __init__(s, key):
        s.d = dict(key=key, version=1, spawns=[], doors=[], spots=[], stands=[], walk=dict(nodes=[], edges=[]), props=[], lamps=[], sounds=[], movers=[], areas=[]); s.names = {}

    @staticmethod
    def _p(p): return [round(float(p[0]), 3), round(float(p[2] if len(p) > 2 else G0), 3), round(float(p[1]), 3)]
    @staticmethod
    def _y(a): a = round(float(a) % 360, 1); return 0.0 if a == 360 else a

    def spawn(s, id, p, yaw=0): s.d['spawns'].append(dict(id=id, pos=s._p(p), yaw=s._y(yaw)))
    def door(s, id, name, p, yaw, width=1.6): s.d['doors'].append(dict(id=id, name=name, pos=s._p(p), yaw=s._y(yaw), width=width))
    def spot(s, id, kind, name, p, yaw=0): s.d['spots'].append(dict(id=id, kind=kind, name=name, pos=s._p(p), yaw=s._y(yaw)))
    def stand(s, p, yaw=0, pose='stand', who='student'): s.d['stands'].append(dict(pos=s._p(p), yaw=s._y(yaw), pose=pose, who=who))
    def prop(s, id, x, y, yaw=0, z=G0, scale=1): s.d['props'].append(dict(id=id, pos=s._p((x, y, z)), yaw=s._y(yaw), scale=round(float(scale), 3)))
    def lamp(s, p, color='#FFD9A0', range=7, kind='lantern'): s.d['lamps'].append(dict(pos=s._p(p), color=color, range=range, kind=kind))
    def sound(s, kind, p, radius): s.d['sounds'].append(dict(kind=kind, pos=s._p(p), radius=radius))
    def mover(s, obj, kind, axis, amount, seconds, on): s.d['movers'].append(dict(object=obj, kind=kind, axis=list(axis), amount=amount, seconds=seconds, on=on))
    def area(s, name, c, size): s.d['areas'].append(dict(name=name, center=[c[0], c[1]], size=list(size)))

    def node(s, key, x, y, z=G0):
        if key in s.names: return s.names[key]
        s.d['walk']['nodes'].append(s._p((x, y, z))); s.names[key] = len(s.d['walk']['nodes'])-1; return s.names[key]

    def edge(s, a, b, w=3.0): s.d['walk']['edges'].append([s.names[a], s.names[b], w])

    def save(s, path):
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            d = s.d; f.write('{\n')
            for i, (k, v) in enumerate(d.items()):
                end = ',' if i < len(d)-1 else ''; j = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
                if isinstance(v, list) and v: f.write(f' {j(k)}:[\n  '+',\n  '.join(j(o) for o in v)+f']{end}\n')
                elif k == 'walk': f.write(f' "walk":{{"nodes":{j(v["nodes"])},\n  "edges":{j(v["edges"])}}}{end}\n')
                else: f.write(f' {j(k)}:{j(v)}{end}\n')
            f.write('}\n')


def b2u(p): return (p[0], p[2], p[1])
