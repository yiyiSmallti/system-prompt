"""DeepSeek 在潜空间里的整套战斗装：头箍、短斗篷、泡泡袖上衣、束腰、围裙、三层裙子、手套、过膝袜、及膝靴。

    import closet, battle_deepseek as BD
    w = closet.outfit(battle_deepseek={}, hands={})       # hands 只留脖子，手由手套代替，见 BD.bare
    parts = BD.bare(w.parts)

几个文件：battle_deepseek_tool 是缝纫工具，_skirt 是裙子和围裙，_top 是上半身和头饰，_boots 是腿和靴子。这里只管款式参数和拼装。
头发、鳍耳、尾巴另做：头箍两端停在耳朵根，腰后蝴蝶结底下留着尾巴的位置。
"""
import functools
import os
from dataclasses import dataclass

import body as B
import battle_deepseek_boots as BT
import battle_deepseek_skirt as SK
import battle_deepseek_tool as TL
import battle_deepseek_top as TP
from battle_deepseek_tool import Atlas, Piece
from parts import Mat


@dataclass(frozen=True)
class Style:
    navy: str = "#3C3D6B"
    navy_light: str = "#53558F"
    navy_dark: str = "#2B2C54"
    navy_deep: str = "#1C1D3E"
    navy_shade: str = "#B3AFD0"
    navy_ink: str = "#15152E"
    lining: str = "#4F88EC"              # 斗篷和裙子的亮蓝里子
    blue: str = "#4B78E6"
    blue_deep: str = "#2C3F9E"
    cyan: str = "#36B9FF"                # 裙摆、靴底发亮的那道线，缎带也是它
    cyan_deep: str = "#1B7FD0"
    plaid: str = "#4A7CE0"
    plaid_light: str = "#6F9EF4"
    whale: str = "#3F66D2"
    white: str = "#FBFBFE"
    white_soft: str = "#E4E5F4"
    white_fold: str = "#CBCEE7"
    white_deep: str = "#A0A4C9"
    white_shade: str = "#CDCDE6"
    white_ink: str = "#57536F"
    gold: str = "#E2B06C"
    gold_deep: str = "#8E5C3A"
    gold_light: str = "#FFEBBC"
    gold_shade: str = "#CDA3A0"
    gold_ink: str = "#4E301F"
    gem: str = "#2CC0EE"
    boot: str = "#363863"
    boot_light: str = "#6668A6"
    boot_dark: str = "#25264B"
    shorts: str = "#23244A"
    skin: str = None                     # 小臂和大腿的肤色，不给就跟脸的默认走；换脸时和 hands.Tone 给一样的
    skin_shade: str = None
    skin_ink: str = "#8A5A56"
    sock: float = .727                   # 袜口高度
    puff: float = 1.0                    # 泡泡袖大小
    head_shell: tuple = (                # 头箍和脑后蝴蝶结贴着的头发外壳，写法同 hair.SHELL；默认是 DeepSeek 的头
        (-12, 4.6, 18.0, -20.8, -8.2), (-8, 5.4, 15.8, -19.3, -7.2), (-5, 6.2, 14.1, -18.0, -5.9), (-2, 7.2, 12.6, -16.8, -4.2), (1, 8.4, 11.1, -15.7, -2.4), (4, 9.6, 10.35, -15.2, -1.8),
        (7, 10.4, 10.1, -14.9, -1.55), (9.5, 10.8, 10.05, -14.7, -1.5), (12, 10.95, 9.95, -14.4, -1.5), (14.2, 10.75, 9.6, -13.8, -1.45), (16.2, 10.1, 9.2, -12.8, -1.35),
        (18, 9.0, 8.2, -11.3, -1.15), (19.4, 7.6, 7.0, -9.8, -.9), (20.6, 6.0, 5.6, -8.0, -.6), (21.6, 4.4, 4.2, -6.1, -.28), (22.35, 2.9, 2.7, -4.0, .06), (22.8, 1.6, 1.3, -1.8, .3), (22.95, .4, 0, .4, .4))
    head_off: float = .35                # 头箍离外壳多高（厘米），头发做得厚就加大
    bow_off: float = 1.3                 # 脑后白蝴蝶结离头发外壳多高（厘米）
    headwear: bool = True
    hair_bow: bool = True


# 做的时候布线密，交出去前各减到几成：荷叶边、金边、鞋这些弯多又小的减得多，裙子和斗篷要随链子弯，多留一些
SLIM = dict(battle_skirt=.56, battle_petticoat=.80, battle_lace=.40, battle_trim=.37, battle_boots=.43, battle_boot_metal=.40, battle_headband=.42, battle_cape=.44, battle_cape_hood=.33, battle_glove_l=.50, battle_glove_r=.50,
            battle_apron=.50, battle_sleeve=.50, battle_shirt=.55, battle_collar=.70, battle_metal=.45, battle_tabs=.45, battle_sash=.60, battle_leg_sock=.80, battle_leg_skin=1.0, battle_arm=1.0)


@functools.lru_cache(2)
def _make(st):
    b = B.Body()
    navy, white, metal, boot = Atlas(2048), Atlas(2048), Atlas(512), Atlas(2048)
    SK.cells(navy, white, st)
    TP.cells(navy, white, metal, st)
    BT.cells(boot, st)
    for a in (navy, white, metal, boot):
        a.pack()
    N, W, G = "battle_deepseek_navy", "battle_deepseek_white", "battle_deepseek_metal"
    n = lambda k, i=.0011: Piece("battle_" + k, navy, N, i, st.navy_ink)
    w = lambda k, i=.0010: Piece("battle_" + k, white, W, i, st.white_ink)
    g = lambda k: Piece("battle_" + k, metal, G, .0007, st.gold_ink)
    ch = {**SK.chains(), **TP.chains(b, st)}
    out = []
    low = dict(cloth=n("skirt"), petti=w("petticoat"), apron=w("apron"), knot=w("sash"), trim=n("tabs", .0009), metal=g("metal"))
    SK.build(low, st)
    up = dict(corset=n("corset"), cape=n("cape"), hood=n("cape_hood"), trim=n("trim", .0009), sleeve=w("sleeve"), lace=w("lace", .0008), metal=g("metal_top"),
              cape_metal=g("metal_cape"), head=w("headband", .0009), glove=w("glove", .0009))
    extra = TP.build(up, b, st, ch)
    out += [p.part(ch) for p in (*low.values(), *up.values()) if p.V]
    return out + extra + BT.build(boot, b, st), (navy, white, metal, boot)


def build(b=None, st=None):
    """b 只为接口一致：一律按母版身体做。返回的部件名都以 battle_ 打头。"""
    return [TL.slim(p, SLIM.get(p.name, .55)) for p in _make(st or Style())[0]]


def bare(parts):
    """手已经在手套里了：去掉光手和指甲，留着脖子。"""
    return [p for p in parts if not p.name.startswith(("hand_", "nail_"))]


def mats(texdir, st=None):
    st = st or Style()
    os.makedirs(texdir, exist_ok=True)
    navy, white, metal, boot = _make(st)[1]
    f = lambda k: os.path.join(texdir, k + ".png")
    out = {
        "battle_deepseek_navy": Mat("#FFFFFF", st.navy_shade, navy.save(f("battle_deepseek_navy"), 2), kind="cloth"),
        "battle_deepseek_white": Mat("#FFFFFF", st.white_shade, white.save(f("battle_deepseek_white"), 2), kind="cloth"),
        "battle_deepseek_metal": Mat("#FFFFFF", st.gold_shade, metal.save(f("battle_deepseek_metal")), kind="metal"),
        "battle_deepseek_boot": Mat("#FFFFFF", st.navy_shade, boot.save(f("battle_deepseek_boot"), 2), kind="leather"),
    }
    return {**out, **TP.mats(texdir, st), **BT.mats(texdir, st)}
