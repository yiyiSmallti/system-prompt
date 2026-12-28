"""立绘：文件、五官在画里的像素、反推出来的取景。compare.py 用它把模型摆成和立绘一样的角度，art_<人物>.py 用它把画落到头上。

seen 是立绘（1024×1536）上量的几个点：两只虹膜的中心、鼻子下面那一点、嘴的中间和两个嘴角、下巴尖。
r、l 是人物自己的右、左，画面里相反。view 空着就按现在这张脸现算；脸定稿以后把算出来的六个数写死，贴图才不会跟着漂。
"""
import os
from dataclasses import dataclass, field

import numpy as np

import trace as TR

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../.."))
FOLDER = ROOT + "/game/Assets/SystemPrompt/Resources/Art/Portraits/"


@dataclass(frozen=True)
class Portrait:
    file: str
    seen: dict = field(default_factory=dict)
    head: tuple = (330, 0, 730, 400)              # 头的裁切框
    bust: tuple = (180, 0, 860, 700)              # 半身的裁切框
    view: tuple = None                            # 像素/厘米、转头、抬头、歪头、头坐标 (0, 0, 6) 落在哪个像素


ART = {
    "claude": Portrait("claude_neutral", dict(iris_r=(457.3, 244.8), iris_l=(551.2, 220.2), nose=(500.7, 274.2), mouth=(515, 302), mouth_r=(500.3, 301.3), mouth_l=(529, 294.7), chin=(521, 337.5)),
                       view=(13.47, -10.54, -3.56, -11.14, 521.89, 250.37)),
    "chatgpt": Portrait("chatgpt_neutral", dict(iris_r=(498.3, 360), iris_l=(610.5, 336.3), nose=(552, 389), mouth=(565, 419.5), mouth_r=(548, 418.3), mouth_l=(580.8, 411.8), chin=(571.8, 461.3)),
                        (300, 0, 800, 500), (150, 0, 950, 800), (14.47, -9.22, -.80, -9.93, 572.09, 369.92)),
    "deepseek": Portrait("deepseek_neutral", dict(iris_r=(449.5, 375), iris_l=(562, 353.8), nose=(501, 397.5), mouth=(512.3, 430), mouth_r=(505, 430.5), mouth_l=(519.5, 428.8), chin=(520.8, 474)),
                         (190, 0, 830, 640), (90, 0, 930, 840)),
    "deepseek_battle": Portrait("deepseek_battle", dict(iris_r=(424.4, 373), iris_l=(536, 341.3), nose=(475, 395.8), mouth=(489.3, 425), mouth_r=(481.3, 426), mouth_l=(497.5, 422.8), chin=(502.5, 466.5)),
                                (175, 0, 835, 660), (60, 0, 960, 900), (14.83, -15.83, 4.13, -11.87, 510.74, 384.11)),
    "player_female": Portrait("player_female", dict(iris_r=(456.3, 330), iris_l=(565.8, 289.3), nose=(510.8, 347), mouth=(527, 376.8), mouth_r=(519.5, 378.5), mouth_l=(534.5, 374), chin=(542, 420.3)),
                              (280, 0, 780, 500), (180, 0, 880, 700), (15.19, -13.01, 4.24, -16.42, 539.85, 334.1)),
    "player_male": Portrait("player_male", dict(iris_r=(461, 286.5), iris_l=(556.3, 255.5), nose=(513.8, 317), mouth=(528, 339.8), mouth_r=(515.5, 343.8), mouth_l=(541.5, 336.8), chin=(538, 383)),
                            (290, 0, 740, 450), (160, 0, 860, 700), view=(13.84, -6.64, -2.68, -16.07, 525.92, 296.09)),
}


def of(who):
    """这一身用哪张立绘：没有自己的就用同一个人的校服那张；配角没有立绘，返回 None。"""
    return ART.get(who) or ART.get("_".join(who.split("_")[:2])) or ART.get(who.split("_")[0])


def image(p, box, k=1.0, bg=(236, 238, 245)):
    from PIL import Image
    f = p.file if isinstance(p, Portrait) else p
    im = Image.open(FOLDER + f + ".png").convert("RGBA")
    b = Image.new("RGBA", im.size, (*bg, 255))
    b.alpha_composite(im)
    return b.convert("RGB").crop(box).resize((round((box[2] - box[0]) * k), round((box[3] - box[1]) * k)), Image.LANCZOS)


def marks(st):
    """这张脸上同样几处在头坐标里的位置（厘米）。"""
    import face as FC
    import head as H
    f = st.face
    S = H.build(f)["surface"]
    x, z = st.iris_at
    d = float(FC.eyeball(S, f)(np.array([x]), np.array([z]), .02)[0])
    at = lambda x, z: FC.skin_at(S, f, [x], [z])[0]
    c = at(f.mouth.half, f.mouth.z)
    q = dict(iris_l=(x, d, z), iris_r=(-x, d, z), nose=at(0.0, 5.30), mouth=at(0.0, f.mouth.z), mouth_l=c, mouth_r=c * [-1, 1, 1], chin=at(0.0, .15))
    return {k: np.array(v, float) for k, v in q.items()}


def fit(p, st):
    """反推立绘的取景。返回 (六个数, {五官: 模型比原画偏右、偏下多少厘米})：这几个差就是脸还要改的地方。"""
    M = marks(st)
    keys = [k for k in p.seen if k in M]
    v, e = TR.fit([M[k] for k in keys], [p.seen[k] for k in keys])
    return tuple(float(round(x, 2)) for x in v), {k: tuple(np.round(q, 2).tolist()) for k, q in zip(keys, e)}


def view(p, st):
    return TR.View(*(p.view or fit(p, st)[0]))
