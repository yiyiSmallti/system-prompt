"""试衣台：把部件穿到素体上，摆姿势、渲染，并和设定图并排拼图。

    import stage
    stage.show(parts, specs, "/path/out.jpg", yaws=(0, 90, 180, 270), center=(0, 0, .82), size=1.72)       # 女主角
    stage.show(parts, specs, "/path/out.jpg", who="claude", style=脸的 Style, fingers=hands.JOINTS)          # 别的角色

部件一律按母版（1.62 米）做；who 换成别的角色时，这里和组装时一样按 WHO 里的体型变形，再和那个角色的设定图同比例并排。
图里第一排是模型，第二排是设定图同一取景，blend=True 再加一排两者叠影，对轮廓用。
"""
import os
from dataclasses import dataclass, field, replace

import numpy as np

import bpy
import body as B
import face as FC
import look
import parts as PT
import rig as R
import shape as SH

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../.."))
SHEETS = ROOT + "/assets/characters/turnarounds/"
CHIN = 1.409                                       # 母版下巴尖离地（米）
VIEW = {0: "front", 90: "left", 180: "back", 270: "right"}


@dataclass
class Who:
    """一个角色的设定图和体型。chin、foot 是下巴尖和鞋底在图里的行，体型定了比例尺就定了；
    axis 是左、右两张侧面图里身体中轴在哪一列（头发、尾巴把人挤偏了），正面背面都在图的正中。"""
    folder: str
    chin: float
    foot: float
    axis: tuple
    shape: SH.Shape = field(default_factory=SH.Shape)
    arms: tuple = None                                                               # 设定图里手臂的角度，见 rig.pose


# 体型和设定图里的站姿（肩、上臂、小臂各往里转几度，两腿往里并几度；最后一个不写是 2.4，负的是分开）。各管各的一段，改自己那个人的，别动别人的
# 女主角：手臂比母版长一点，胳膊往外张着（开衫的袖子宽），两腿分开站
GIRL, GIRL_ARMS = SH.Shape(arm=1.03), (7, 58, -1, -3.4)
GIRL_BATTLE_ARMS = (7, 53, -1, -.8)          # 战斗装那张手臂张得更开，两腿并得更拢

# 男主角
BOY, BOY_ARMS = replace(SH.SHAPES["boy"], shoulder=1.12, limb=(1.08, 1.04), arm=1.045, hand=.95, foot=1.05), (7, 65, -4, -2.4)
BOY_BATTLE_ARMS = (7, 57, -1, -4.2)                                      # 战斗服那张手张得更开，两脚也站得更开

# Claude
CLAUDE, CLAUDE_ARMS = SH.Shape("claude", 1.68, .95, 1.01, .88, (.90, .92), (.62, .66), (.99, .96), arm=1.045, limb=(.88, .96), neck=(.78, .90), hand=.92, high=1.0), (7, 67.5, -2)

# ChatGPT
CHATGPT, CHATGPT_ARMS = SH.Shape("chatgpt", 1.66, shoulder=.90, chest=(.86, .97), waist=(.80, .90), hips=(.95, .97), arm=.970, limb=(.95, .955), neck=(.82, .97), hand=.93, foot=.97, high=.6), (-3, 75, -11, 1.1)

# DeepSeek，校服
DEEPSEEK, DEEPSEEK_ARMS = SH.Shape("deepseek", 1.51, 1.04, .99, .96, limb=(.98, .98), neck=(.84, 1.0)), (4, 58, -5)

# DeepSeek，战斗服
DEEPSEEK_BATTLE, DEEPSEEK_BATTLE_ARMS = SH.Shape("deepseek_battle", 1.51, 1.04, .99, .835, (.88, .92), (.62, .74), (.91, .95), arm=.875, limb=(.67, .93), neck=(.80, 1.0), hand=.91, foot=.80, high=1.0), (7, 59.3, -10.8, 2.0)

WHO = {
    "player_female": Who("protagonist-female/1-uniform", 148.3, 838, (193, 193), GIRL, GIRL_ARMS),
    "player_male": Who("protagonist-male/1-uniform", 169, 979, (213, 202), BOY, BOY_ARMS),
    "claude": Who("claude/1-uniform", 152, 975, (195.5, 284), CLAUDE, CLAUDE_ARMS),
    "chatgpt": Who("chatgpt/1-uniform", 184, 987, (178.5, 266), CHATGPT, CHATGPT_ARMS),
    "deepseek": Who("deepseek/1-uniform", 189, 860, (208, 244), DEEPSEEK, DEEPSEEK_ARMS),
    "player_female_battle": Who("protagonist-female/5-battle", 148, 864, (190, 270), GIRL, GIRL_BATTLE_ARMS),
    "player_male_battle": Who("protagonist-male/5-battle", 142, 858, (184, 241), BOY, BOY_ARMS),
    "deepseek_battle": Who("deepseek/4-battle", 187, 924, (176.5, 269.5), DEEPSEEK_BATTLE, DEEPSEEK_BATTLE_ARMS),
}


def chin_z(shape):
    """这个体型的下巴尖离地多高。"""
    b = B.Body()
    return SH.joints(shape, b.joints)["Head"][2] + (CHIN - b.joints["Head"][2]) * shape.head


def posed(st, expr):
    """表情名 -> (脸的参数, 眉毛偏移)。"""
    return FC.expression(st, expr)


def face_parts(st=None, expr=None):
    """头的全部部件（含两只耳朵），做成 Part。expr 给表情名就是做了那个表情的样子（顶点一一对应，导出时相减成形态键）。"""
    st = st or FC.Style()
    if not expr:
        return FC.build(st=st)
    f, brow = posed(st, expr)
    return FC.build(st=st, face=f, brow=brow)


def face_mats(tex, st=None):
    return FC.mats(tex, st)


def refs(yaw, center, size, w, h, who="player_female", shape=None):
    """设定图同一取景的裁切。"""
    from PIL import Image
    q = who if isinstance(who, Who) else WHO[who]
    im = Image.open(os.path.join(SHEETS, q.folder, VIEW[yaw % 360] + ".jpg")).convert("RGB")
    px = chin_z(shape or q.shape) / (q.foot - q.chin)                            # 一个像素多少米
    k = max(w, h) / size                                                        # 输出像素 / 米
    mid = {90: q.axis[0], 270: q.axis[1]}.get(yaw % 360, im.size[0] / 2)
    cx = mid + (center[0] if yaw % 180 == 0 else 0) / px * (1 if yaw % 360 == 0 else -1)
    cy = q.foot - center[2] / px
    hw, hh = w / k / px / 2, h / k / px / 2
    box = [int(round(v)) for v in (cx - hw, cy - hh, cx + hw, cy + hh)]
    pad = Image.new("RGB", (box[2] - box[0], box[3] - box[1]), "white")
    pad.paste(im, (-box[0], -box[1]))
    return pad.resize((w, h), Image.LANCZOS)


def show(parts, specs, out, pose="stand", yaws=(0, 90, 180, 270), center=(0, 0, .82), size=1.72, w=520, h=900, pitch=0.0,
         head=True, body=True, ref=True, samples=12, extra=None, fingers=None, who="player_female", shape=None, style=None, blend=False):
    """渲染一排视角，可选在下面放设定图同取景。yaw 90 是人物左侧。返回 {名字: 物体}。"""
    import person as PS
    look.reset()
    b, specs, parts = B.Body(), dict(specs), list(parts)
    q = who if isinstance(who, Who) else WHO[who]
    shape = shape or q.shape
    if head:
        parts = face_parts(style) + parts
        specs = {**face_mats(os.path.dirname(os.path.abspath(out)) + "/_face", style), **specs}
    if body:
        m = B.mannequin(b)
        V, F = np.array([v.co[:] for v in m.data.vertices]), [list(p.vertices) for p in m.data.polygons]
        bpy.data.objects.remove(m)
        parts.append(PT.Part("_body", V, F, "_body", ink=0, rounds=2))
        specs["_body"] = PT.Mat("#E9DDD8", "#CDBCC4", kind="skin")
    ch = PS.chains(parts)
    arm = R.armature(b, fingers, PS.chain_bones(ch))
    skin = R.Skin(arm, b)
    names = [x.name for x in arm.data.bones]
    W = [PS.weights(p, skin, names) for p in parts]
    if shape != SH.Shape():
        fit = SH.Fit(shape, b)
        own = {x: c["parent"] for c in ch.values() for x in c["bones"] + [c["name"] + "_end"]}
        for i, (p, w_) in enumerate(zip(parts, W)):
            v, n = fit.move(p, w_, names, own)
            parts[i] = replace(p, v=v, normals=n)
        for c in ch.values():
            c["points"] = fit.points(c["points"], c["parent"])
        bpy.data.objects.remove(arm)
        arm = R.armature(fit.body(), fit.fingers(fingers), PS.chain_bones(ch))
    mats = PT.materials(specs)
    obs = {}
    for p, w_ in zip(parts, W):
        ob = PT.to_object(p, mats)
        R.bind(ob, arm, w_, names)
        obs[p.name] = ob
    if extra:
        extra(arm, obs)
    R.pose(arm, pose, q.arms)
    base, paths = os.path.splitext(out)[0], []
    for y in yaws:
        c = look.camera("cam%d" % y, center, 6, y, pitch, ortho=size)
        paths.append(look.shoot(c, f"{base}_{y}.png", w, h, samples))
    if ref and pose == "stand" and all(y % 360 in VIEW for y in yaws) and not pitch:
        from PIL import Image
        row = []
        for y, mine in zip(yaws, paths[:]):
            im = refs(y, center, size, w, h, q, shape)
            im.save(f"{base}_{y}_ref.png")
            paths.append(f"{base}_{y}_ref.png")
            if blend:
                Image.blend(Image.open(mine).convert("RGB"), im, .5).save(f"{base}_{y}_mix.png")
                row.append(f"{base}_{y}_mix.png")
        paths += row
    look.sheet(paths, out, cols=len(yaws))
    for f in paths:
        os.remove(f)
    return obs
