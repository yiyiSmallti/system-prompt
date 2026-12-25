"""ChatGPT，春秋校服：白衬衫配一对分体长袖和黑袖章、水蓝领结、高腰藏灰百褶裙、过膝袜、乐福鞋；白紫长卷发，龙角、尖耳、半收的小翼和拖地长尾。"""
from dataclasses import replace

import blouse
import closet
import dragon
import face
import legs
import numpy as np
import person
import shoes
import skirt
import stage
import who_chatgpt
from person import Look


def _whole(trim):
    """person.trim 剪掉藏着的面时漏了 drawn、inner 这两样逐点的数据，脖子被领子盖住一截就对不上数；照留下的点补上。"""
    def cut(p, w, keep):
        q, w = trim(p, w, keep)
        ids = np.unique(np.concatenate([f for f, k in zip(p.f, keep) if k]))
        for k in ("drawn", "inner"):
            if getattr(p, k, None) is not None and len(getattr(q, k)) != len(q.v):
                setattr(q, k, np.asarray(getattr(p, k))[ids])
        return q, w
    return cut


person.trim = _whole(person.trim)


def _firm(build):
    """脸的描边加粗：公共的 0.7 毫米到立绘取景里只剩一层淡影，下颌线发虚。只认她这一张脸，别人的照旧。"""
    def make(b=None, st=None, *a, **k):
        out = build(b, st, *a, **k)
        for p in out:
            if p.name == "face_skin" and st == who_chatgpt.FACE:
                p.ink = .0012
        return out
    return make


face.build = _firm(face.build)

SLIM = who_chatgpt.slim()                # 腰比母版细的素体，衬衫和裙子都照它裁

# 裙腰跟着衬衫抬高 7.5 厘米；后摆要给尾巴根留出地方，再窄会被顶穿
SKIRT = skirt.Style(pleats=18, waist=(1.095, 1.129), hem=.774, shorts_hem=.795, hem_r=(.232, .194), hem_y=.010, flare=(.42, 2.2), thigh_z=(.945, .782),
                    lines=((.0330, .0415),), line="#8FC2F0", main="#4D4F62", light="#595B70", dark="#3B3C4E", deep="#282937", edge="#737690")
SHIRT = replace(blouse.WEAR["chatgpt"], lift=7.5)
SOCKS = legs.Style(shape=who_chatgpt.leg_shape(), top=.812, sock=.727, hem_shadow=.759, main="#5B5056", dark="#463C44", deep="#352D36", sheer="#8A7375", glint="#A8979A", skin=who_chatgpt.FACE.skin, skin_shade=who_chatgpt.FACE.skin_shade)

LOAFERS = shoes.dye(shoes.Leather(), base="#735256", sole="#5A4144")


def make():
    w = closet.outfit(cut_chatgpt={}, dragon=dict(build=dict(face=who_chatgpt.FACE)), charms_chatgpt={}, hands=who_chatgpt.HANDS,
                      blouse=dict(st=SHIRT, build=dict(b=SLIM), mats=dict(b=SLIM)), skirt=dict(st=SKIRT, build=dict(b=SLIM)), legs=dict(st=SOCKS), shoes=dict(mats=dict(colors={"loafer": LOAFERS})))
    return Look("chatgpt", w.parts, w.mats, fingers=w.joints, arms=24, sex="f", style=who_chatgpt.FACE, shape=stage.WHO["chatgpt"].shape)


def seated(arm):
    """坐姿静帧用：尾巴拖到身后的地上；裙子一节一节往外折，搁在大腿上。游戏里这些由飘动链和碰撞来做。"""
    import bpy
    from mathutils import Matrix, Vector
    import rig as R
    dragon.pose_tail(arm)
    bones = arm.pose.bones
    J = lambda n: np.array(bones[R.bone(n)].head)
    legs = [q for s in ("Left", "Right") for q in ((J(s + "UpLeg"), J(s + "Leg"), .088), (J(s + "Leg"), J(s + "Foot"), .062))]

    def gap(p):
        """离最近的腿面还有多远。"""
        out = []
        for a, b, r in legs:
            t = np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
            out.append(np.linalg.norm(p - a - (b - a) * t) - r)
        return min(out)
    n, k = skirt.CHAINS, 3
    top = np.array([bones[f"skirt{j:02d}_0"].head for j in range(n)])
    for j in range(n):
        o = (top[j] - top.mean(0)) * [1, 1, 0]
        o /= np.linalg.norm(o)
        axis, turn, limit = Vector(np.cross([0, 0, -1.0], o)), 0.0, 3.0
        for i in range(k):
            b = bones[f"skirt{j:02d}_{i}"]
            h, d, m = b.head.copy(), b.tail - b.head, b.matrix.copy()                 # 已经跟着上一节转过 turn 度
            for a in np.arange(-limit if turn > limit else 0.0, 92 - turn, 1.0):
                q = Matrix.Rotation(np.radians(a), 3, axis) @ d
                if min(gap(np.array(h + q * t)) for t in (.5, .8, 1.0)) > 0:
                    break
            b.matrix = Matrix.Translation(h) @ Matrix.Rotation(np.radians(a), 4, axis) @ Matrix.Translation(-h) @ m
            turn += a
            bpy.context.view_layer.update()
