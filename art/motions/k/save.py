"""交给游戏：每段动作一个 <名字>.bytes，加一张登记表 motions.json，放进 Resources/Models/Motions/People/ 直接读，不用再转。

.bytes（小端）："SPM1"，每秒几帧，循环吗，几帧（两个字节）；然后每帧 166 个字节，都是两字节的整数：
胯离 T 姿多远 3 个（0.1 毫米，按 1.62 米的身材）；22 根骨头（BONES 的次序）离 T 姿转了多少，各 3 个；手指 14 个（两千分之一）。
四元数里绝对值最大的那个数不写，翻成正的由游戏自己算回来；别的三个照 xyzw 的次序，把 ±0.7071 摊到十五位上。最大的是第几个，写在头两个数的最高位。
循环的末一帧和头一帧一样。读它的是 Scripts/World/FigureClips.cs 的 Motion，两边一起改。"""
import json, struct
from pathlib import Path
from .skel import *
from .clip import frames, MOVES, FPS
OUT = Path(__file__).resolve().parents[1] / "out"
FLAGS = dict(rest="", say="", talk="", seat=False, ground=False, lie=False, astride=False, free=False, beat=False, walks=False, arm="", wall=0, drop=0, counter=False, desk=False, upper=True, head=False, both=False, rate=1, hit=[], lent=[])
HANDS = ("R", "L", "chest", "hips", "desk")
SLIP = dict(R=(-.0006, .0028, -.0006), L=(.0006, .0028, -.0006))      # 预览里手上的东西挂在解算出来的手腕上；真骨头不是笔直的，手腕在那后面三毫米。导出时补上，游戏里才和预览一样贴手


def save(m, body, out=OUT):
    out.mkdir(parents=True, exist_ok=True); F = frames(m, body)
    (out / f"{m['name']}.bytes").write_bytes(pack(F["loop"], F["hips"], [[T[b] for b in BONES] for T in F["turns"]], F["fingers"])); print(m["name"], len(F["turns"]), "帧")


def pack(loop, hips, turns, fingers):
    q, n = np.array(turns, float), len(turns); q /= np.linalg.norm(q, axis=-1, keepdims=True)
    big = np.abs(q).argmax(-1); q *= np.where(np.take_along_axis(q, big[..., None], -1) < 0, -1, 1)
    three = np.rint((np.take_along_axis(q, np.array([[1, 2, 3], [0, 2, 3], [0, 1, 3], [0, 1, 2]])[big], -1) + .5 ** .5) / 2 ** .5 * 32767).astype(int)
    three[..., 0] |= (big >> 1) << 15; three[..., 1] |= (big & 1) << 15
    def small(v, unit):
        v = np.rint(np.array(v) / unit); assert np.abs(v).max() < 32768, "数太大，两个字节装不下"; return v.astype("<i2").view("<u2").reshape(n, -1)
    return struct.pack("<4sBBH", b"SPM1", FPS, loop, n) + np.concatenate([small(hips, 1e-4), three.reshape(n, -1).astype("<u2"), small(fingers, 5e-4)], 1).tobytes()


def table(path, styles, mixes=(), both=(), stiff=()):
    """登记表：items 是剧本里叫得到的姿势和动作，holds 是各人自己那一套里手上一直拿着东西的，moods 是带着表情的（哪一秒起换成什么）。"""
    for m in MOVES.values():
        for h in m["held"]: assert h.hand in HANDS, f"{m['name']} 的 {h.id}：hand 只能是 {HANDS}"
    def one(h):
        if isinstance(h, dict): return h
        fit = lambda v: [round(a + b, 4) for a, b in zip(v, (0, 0, 0) if h.bone else SLIP.get(h.hand, (0, 0, 0)))]
        return dict(id=h.id, hand=h.hand, at=fit(h.at), turn=list(h.turn), scale=h.scale, **(dict(boy=fit(h.boy)) if h.boy else {}), **(dict(since=h.when[0], until=h.when[1]) if h.when else {}))
    held = lambda m: [one(h) for h in m["held"]]
    def faces(m):
        f = m["more"].get("face") or "neutral"; f = ((0, f),) if isinstance(f, str) else f
        return [] if all(n == "neutral" for _, n in f) else [dict(at=t, name=n) for t, n in f]
    spare = {m["more"].get(k) for m in MOVES.values() for k in ("rest", "say")}      # 别的姿势歇着、说话时放的，东西跟着那个姿势走，不另外登记
    males = {m["base"]: m for m in MOVES.values() if m["sex"] == "m"}
    items, holds, moods, seen = [], [], [], {}
    for m in MOVES.values():
        c, F = m["base"], faces(m)
        if c in seen:                                                   # 男生那份：表情可以另写，别的都跟女生的走
            a, b = next(q for q in MOVES.values() if q["base"] == c), males[c]; same = lambda q: ({k: v for k, v in q["more"].items() if k not in ("face", "pocket")}, q["pose"], q["act"])
            assert same(a) == same(b), f"{c} 男女两份登记的东西不一样（时刻、参数），只有表情和手里的东西可以分开写"
            if held(a) != held(b):                                      # 手里的东西男女不一样：各写在各自那段上
                for d in items: d["held"] = [] if d["clip"] == c else d["held"]
                holds[:] = [h for h in holds if h["clip"] != c] + [dict(clip=q["name"], held=held(q)) for q in (a, b)]
            if F != seen[c]: moods.append(dict(clip=m["name"], faces=F or [dict(at=0, name="neutral")]))
            continue
        seen[c] = F
        if F: moods.append(dict(clip=c, faces=F))
        if not (m["pose"] or m["act"]):
            if m["held"] and c not in spare: holds.append(dict(clip=c, held=held(m)))
            continue
        more = {k: v for k, v in m["more"].items() if k not in ("face", "pocket")}; d = dict(clip=c, kind="act" if m["act"] else "pose", names=m["act"] or m["pose"]); d.update({k: more.pop(k, v) for k, v in FLAGS.items()}); d["in"], d["out"] = more.pop("in_", .18), more.pop("out_", .3)
        assert not more, f"{m['name']} 有不认识的参数 {list(more)}"
        d["held"] = held(m); d["both"] |= c in both; d["counter"] = "counter" in m["on"] and not d["seat"]; d["ground"] = d["seat"] and "mat" in m["on"]; items.append(d)
    clips = {m["base"] for m in MOVES.values()}
    mixes = [{**mix, "held": held(mix)} if "held" in mix else mix for mix in mixes]
    for mix in mixes:                                                   # 拿现成的动作另配一种用法：听人说话时抱着胳膊
        for k in ("clip", "rest", "say"): assert not mix.get(k) or mix[k] in clips or any(c.startswith(mix[k] + "_") for c in clips), f"{mix['names']}：没有「{mix[k]}」这段动作"
        items.append({"kind": "pose", **FLAGS, "in": .18, "out": .3, "held": next((held(m) for m in MOVES.values() if m["base"] == mix["clip"]), []), **mix})      # 只有各人自己那几套的（战斗站姿），手里的东西跟着各人的 clip 走（holds）
    assert not set(both) - clips, f"没有这些动作：{set(both) - clips}"
    names = [n for d in items for n in d["names"] if d["kind"] == "pose"], [n for d in items for n in d["names"] if d["kind"] == "act"]
    for x in names: assert len(x) == len(set(x)), f"叫法重了：{sorted({n for n in x if x.count(n) > 1})}"
    for d in items: assert not d["talk"] or d["talk"] in names[0], f"{d['clip']}：talk 写的「{d['talk']}」不是姿势"
    Path(path).write_text(json.dumps(dict(styles=[dict(look=k, style=v, **(dict(stiff=True) if v in stiff else {})) for k, v in styles.items()], items=items, holds=holds, moods=moods), ensure_ascii=False, indent=1) + "\n"); print(path, len(items), "条")
