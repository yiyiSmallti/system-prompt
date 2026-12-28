"""整块街区的装配：房子、地形、地标、摊位、猫道、陈设，按固定顺序生成。"""
import numpy as np
import mat, town, terrain, marks, market, catpath
from geo import Geo
from layout import Layout


def make(cache, seed=5, dressed=True):
    """返回 (几何, 布局, 信息)。"""
    mat.load(cache); g = Geo(mat.NAMES, seed); L_ = Layout(); U = town.units(); rep = {}
    def tick(k, v=None): rep[k] = (g.tris() - tick.n, v); tick.n = g.tris()
    tick.n = 0
    info = town.build(g, L_, U=U); tick('town')
    r, flood, ax = terrain.build(g, L_, U, market.foots()); tick('terrain', r)
    r, top = marks.build(g, L_); tick('marks', r)
    tick('market', market.build(g, L_)); tick('catpath', catpath.build(g, L_))
    I = dict(info=info, U=U, flood=flood, ax=ax, top=top, rep=rep)
    if dressed:
        import dress; r = dress.build(g, L_, I); tick('dress', r)
    return g, L_, I
