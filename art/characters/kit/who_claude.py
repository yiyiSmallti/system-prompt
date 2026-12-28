"""Claude 的长相：FACE 给 face / stage / person 用，TONE 给 hands 用；build、mats 是露着膝盖的腿和及膝袜。

眼睑、睫毛、眉、嘴的位置都是把立绘（Resources/Art/Portraits/claude_neutral）那张脸按反推的朝向摊平以后量的，两只眼取平均：
眼皮半垂，睫毛又厚又密，压住虹膜的上沿；虹膜正圆，上半烟紫、下半琥珀；嘴比母版宽，嘴角带一点笑。
"""
import math
from dataclasses import dataclass

import numpy as np

import body as B
import eyes as EY
import face as FC
import hands as HD
import head as H
import legs as LG
import parts as PT

EYE = H.Eye(inner=(1.82, 7.70), outer=(5.38, 7.97),
            upper=((.035, 7.90), (.093, 8.03), (.177, 8.21), (.289, 8.34), (.43, 8.42), (.57, 8.44), (.71, 8.39), (.823, 8.28), (.907, 8.16)),
            lower=((.05, 7.35), (.149, 7.11), (.26, 6.96), (.43, 6.88), (.57, 6.86), (.68, 6.94), (.795, 7.16), (.88, 7.46), (.935, 7.72)),
            closed=((0, 7.55), (.22, 7.33), (.52, 7.22), (.80, 7.35), (1, 7.68)))

FACE = FC.Style(
    face=H.Face(eye=EYE, mouth=H.Mouth(half=1.08, curve=.16)), paint=EY.Paint(),
    iris_at=(3.63, 7.95), iris_r=(1.10, 1.10), sclera="#FDFBFC", sclera_shade="#C4BCD6",
    lash_w=(.24, .42, .50, .52, .56, .60), wing=(.78, .36), wing_shut=(.62, .36), spikes=(),
    crease=.22, crease_color="#CF7A68", brow=((1.55, 10.02), (2.30, 10.34), (3.30, 10.46), (4.40, 10.36), (5.40, 10.04), (6.35, 9.52)),
    skin="#FDEEE6", skin_shade="#EDB9AE", ink="#6E2F26", line="#8C3C33", blush=.26, blush_at=(4.0, 6.05, 1.55, .95), hatch=.14, lip="#E8988B",
    # 担心（立绘 claude_concerned）：眉头往里、往上翘一小截，中段压低一点，眉尾不动
    expr={"BrowSad": ({}, {}, (0, 0, -.40, -.27, 1.05))},
    # 耳朵比母版大、往后靠、往外张得开：立绘和设定图的正面、侧面取中
    ear=dict(at=(6.70, -1.8, 6.75), size=1.04, wide=1.18, flare=33), edge=.42)

# 脖子上只有下巴投下来的一块斜影：右边齐着下巴，往她右手边斜下去三厘米，下面都是亮的（量自设定图正面）
TONE = HD.Tone(skin=FACE.skin, shade=FACE.skin_shade, cast=1.0, edge=(4.85, .34, .63, .6), cords=0)
HANDS = dict(build=dict(neck=HD.Neck(drawn=True)), mats=dict(tone=TONE))    # 给 closet.outfit(hands=…)


@dataclass(frozen=True)
class Daisy:
    """左耳上方那朵花别在哪里。头发要照着它让位（cut_claude），花本身在 charms_claude。"""
    at: tuple = (8.8, -1.4, 15.35)          # 花心 (x, d, z)，立绘、设定图正面和侧面取中
    to: tuple = (48, 8)                    # 花朝哪边：离正前方多少度、抬头多少度。比头侧更朝前，正面侧面才都看得到整朵
    r: float = 4.1
    wide: float = 1.12                     # 横着放宽一点：正面、侧面都是斜着看它的

    def frame(self):
        """花心、朝向、画的右手边、上边，世界方向（y 朝后）的厘米。"""
        a, e = np.radians(self.to)
        n = np.array([math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e)])
        rt = np.cross([0, 0, 1.0], n)
        rt /= np.linalg.norm(rt)
        return np.array([self.at[0], -self.at[1], self.at[2]]), n, rt, np.cross(n, rt)

    @staticmethod
    def bloom(s):
        """外圈花瓣从花心到尖鼓起、再往后翻多少厘米，s 是半径的几成。"""
        return .55 * s - 1.0 * s ** 3


DAISY = Daisy()


# ---- 腿 -----------------------------------------------------------------------------------------------
def build(b=None, st=None):
    """腿和及膝袜，用法同 legs（closet.outfit(who_claude=dict(st=legs.Style(sock=…)))）。legs 自带的皮肤只有大腿那一截的分段，
    袜口落到膝盖底下时一弯腿就拉成一片膜，这里把露出来的膝盖按 legs.ROWS 分段。"""
    b, st = b or B.Body(), st or LG.Style()
    skin, sock = LG.build(b, st)
    L, th, s = LG.Leg(b, st), LG.angles(), st.sock
    zs = np.array([z for z in (st.top, .757, .741, .728) if z <= st.top] + [z for z in LG.ROWS if s + .03 < z < .72] + [s + .0215, s + .0145, s + .0085, s + .0035, s - .0035])
    R = np.array([L.at(th, np.full(len(th), z), LG.press(st, z) - (.0016 if z < s else .0085 * (z == st.top))) for z in zs])
    uv = np.stack([np.tile(np.linspace(0, 1, len(th)), len(zs)), np.repeat((zs - zs[-1]) / (zs[0] - zs[-1]), len(th))], -1)
    p = LG.pair(R.reshape(-1, 3), LG.grid_faces(len(zs), len(th)), uv * .992 + .004, "leg_skin", "leg_skin", ink=skin.ink, ink_color=st.skin_ink)
    n = PT.normals(p.v, p.f) * [1, 1, .25]
    p.normals = n / np.linalg.norm(n, axis=1, keepdims=True)
    return [p, sock]


def mats(texdir, st=None):
    return LG.mats(texdir, st or LG.Style())
