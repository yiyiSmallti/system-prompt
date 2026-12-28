"""拼姿势的小工具，几只现成的手。"""
from .skel import *
from .clip import Held
from .props import hold, bone

HUG = Grip(.20, .24, .28, .32, .20, .45, -.5)          # 搭在胳膊外面，四指顺着袖子弯
POCKET = Arm("hips", (.108, .022, .006), (.8, .1, -1), (-.04, -1, .16), (-1, 0, .10), Grip(.55, .60, .65, .70, .55, .9, -.35), 2)            # 男生插裤兜，整只手藏在裤子里，左右手都能用；登记时写 pocket="L"。穿开衫的主角插的是开衫兜，在 LEAD["heroM"]
TO_POCKET = Arm("hips", (.176, .085, .070), (.8, .1, -1), (-.42, -1, -.10), (-.85, .30, -.45), Grip(.22, .27, .32, .38, .30, .7, -.35), 3)      # 手到兜口，指尖朝里，正要往下滑：插进去、抽出来都从这里过


def Take(id, hand=None, **more):
    """照道具目录里试好的拿法拿：held=[Take("pen")]，手型用 b.grip("pen")。hand 写另一只手就照镜像拿（两根鼓棒）；写 "desk" 是摆在桌上，位置自己给 at。more 同 Held。"""
    h = hold(id) if hand != "desk" else {}; side = h.get("hand"); flip = hand in ("L", "R") and side in ("L", "R") and hand != side
    m = lambda v, n: tuple(-x if flip and i in n else x for i, x in enumerate(v))
    return Held(id, hand or side, **{**({"at": m(h["at"], (0,)), "turn": m(h["turn"], (1, 2)), "boy": m(h.get("at_boy", ()), (0,)), "bone": bone(id) and "at" not in more} if h else {}), **more})


def way(a, b, k, fingers, grip=LOOSE):
    """手从 a 到 b 的半路（两副的 on 要一样，不一样先 b.pin）：手腕走了 k，手还拖在后面，手指朝 fingers。直接从 a 插到 b，手会像被线拽过去。"""
    assert a.on == b.on, f"两副手一副从 {a.on} 量、一副从 {b.on} 量，先用 b.pin 换成一样的"
    return b.but(at=tuple(p + (q - p) * k for p, q in zip(a.at, b.at)), fingers=fingers, palm=a.palm, grip=grip)


def step(p, q, leg, k=.6, **more):
    """从 p 到 q 挪一只脚（leg 是 "l" 或 "r"）的半路：身子走了 k，那只脚离地。手照 p，另写的用 more。"""
    a, c = getattr(p, leg), getattr(q, leg); mid = lambda n: tuple(x + (y - x) * k for x, y in zip(getattr(p, n), getattr(q, n)))
    return p.but(**{**{n: mid(n) for n in ("hips", "pelvis", "spine", "head")}, leg: Leg((a.x + c.x) / 2, (a.z + c.z) / 2, (a.yaw + c.yaw) / 2, 5, (a.knee + c.knee) / 2, .030), **more})


def tip(x, y, z, fingers, palm, grip, elbow, reach=.18, shrug=0):
    """把指尖放到地面坐标的 x（朝外）y z，倒推手腕。reach 是手腕到指尖多远：伸直的食指 .18，捏着的 .13。按按钮、指着字、敲桌子用。"""
    n = math.sqrt(sum(v * v for v in fingers)); return Arm("root", tuple(t - v / n * reach for t, v in zip((x, y, z), fingers)), elbow, fingers, palm, grip, shrug)
