"""看不见的碰撞体（先占位）。"""
import math
import numpy as np


def _uv(g, x, y):
    a, b, f = g.bridge
    d = b - a
    L = np.linalg.norm(d)
    t = d / L
    r = np.array([x, y]) - a
    return float(r @ t), float(r @ np.array([-t[1], t[0]])), L


def on_bridge(g, x, y):
    u, v, L = _uv(g, x, y)
    return -.05 < u < L + .05 and abs(v) < 1.0


def bridge_z(g, x, y):
    import ground as G
    u, v, L = _uv(g, x, y)
    return G.ZP + float(g.bridge[2](np.clip(u / L, 0, 1)))


def build(g, col):
    return []
