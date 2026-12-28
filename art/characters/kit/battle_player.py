"""男女主角在潜空间里的整套战斗装。黑色长风衣、双排扣马甲、衬衫领带、荧光徽章、半指手套、系带靴；女款百褶裙和大腿环，男款束脚长裤和腿包。

    import closet, battle_player as BP
    w = closet.outfit(**BP.wear("f"))                       # 或 "m"；头发、耳朵另加
    look = Look("player_female_battle", w.parts, w.mats, fingers=w.joints, **BP.LOOK["f"])

几件衣服分在 battle_player_coat / inner / legs 里，这里只管凑齐。
"""
from dataclasses import dataclass

import battle_player_coat as coat
import battle_player_inner as inner
import battle_player_legs as low
import hands
from parts import Mat, Part


@dataclass(frozen=True)
class Style:
    """sex 选男女款；要换颜色、换长短就给某一件的 Style。"""
    sex: str = "f"
    coat: object = None
    inner: object = None
    low: object = None
    with_coat: bool = True

    def of(self, m):
        k = {coat: self.coat, inner: self.inner, low: self.low}[m]
        return k or (m.MALE if self.sex == "m" else m.FEMALE)


def build(b=None, st=None):
    st = st or Style()
    return [p for m in ((coat,) if st.with_coat else ()) + (inner, low) for p in m.build(st.of(m))]


def mats(texdir, st=None):
    st = st or Style()
    c = st.of(coat)
    out = {"bp_neon": Mat(c.neon, c.neon, kind="flat"), "bp_metal": Mat(c.metal, c.metal_shade, kind="metal")}
    for m in ((coat,) if st.with_coat else ()) + (inner, low):
        out.update(m.mats(texdir, st.of(m)))
    return out


def wear(sex="f", **kw):
    """衣柜的单子：这一身要用到的全部模块和参数（脸、头发、耳朵除外）。"""
    st = Style(sex, **kw)
    hand = dict(hand=hands.Hand(**dict(st.of(inner).hand)))                       # 手和手套同一只
    out = dict(battle_player=dict(st=st), hands=dict(build=hand, joints=hand))
    if sex == "f":
        out["legs"] = dict(st=low.LEGS)
    return out


LOOK = dict(f=dict(sex="f", arms=31), m=dict(sex="m", arms=27))     # 手臂要张开些，手才不碰衣摆
