"""裙子和外套下摆：照游戏 FigureSprings.cs 里 Sway 的算法算到停稳，预览里看到的就是站定、坐定时游戏里的样子。
头发、尾巴、飘带不在这里，see.py 摆个大概。那边改了算法、常数，这里跟着改。"""
from .skel import *

HANG, FOLLOW, LOOSEN, LAP, SEAT, KNEE, FLOP, STEP = .85, .35, 9, .005, .008, .68, 8, 1 / 60      # FigureSprings.cs：Hang Follow Loose LapGap SeatGap Knee Flop Step60
MEETS = dict(skirt=("Hips", "LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg"), coat=("Hips", "Spine", "Chest", "LeftUpperLeg", "RightUpperLeg"))


def between(a, b):
    a, b = unit(a), unit(b); q = np.array((*cross(a, b), 1 + float(np.dot(a, b)))); n = np.linalg.norm(q); return q / n if n > 1e-6 else ONE
def nearest(a, b, p):
    d = b - a; s = float(np.dot(d, d)); return a + d * min(1, max(0, float(np.dot(p - a, d)) / s)) if s > 1e-8 else a
def leaning(way, aim, out, least, most):
    """布只在自己那个竖直面里动：往外是正，往身体里是负，夹在两头之间。"""
    side = unit(out - aim * float(np.dot(out, aim))); a = math.radians(min(most, max(least, math.degrees(math.atan2(float(np.dot(way, side)), float(np.dot(way, aim)))))))
    return aim * math.cos(a) + side * math.sin(a)


class Cloth:
    def __init__(self, arm, J, body, pre="mixamorig:"):
        """arm 是 Blender 里的骨架，J 是人物的 json。"""
        U = lambda p: np.array((-p[0], p[2], -p[1]), float); bones, back = arm.data.bones, {pre + r: b for b, r in RIG.items()}; self.body, self.chains = body, []
        shapes = [(back[c["bone"]], np.array(c["world"], float), np.array(c["to"] or c["world"], float), c["radius"]) for c in J.get("colliders", []) if c["bone"] in back]
        for s in J.get("springs", []):
            if not s.get("hinge") or s["parent"] not in back or not all(n in bones for n in s["bones"]): continue
            end = s["name"] + "_end"; pts = [U(arm.matrix_world @ bones[n].head_local) for n in s["bones"]] + [U(arm.matrix_world @ (bones[end].head_local if end in bones else bones[s["bones"][-1]].tail_local))]
            near = [q for q in shapes if q[0] in MEETS[s["kind"]]]; out = [unit((q - p) * (1, 0, 1)) for p, q in zip(pts, pts[1:])]; beat = (1.3 + 3.9 * s["stiff"]) * math.pi * 2
            self.chains.append(dict(bones=s["bones"], parent=back[s["parent"]], pts=pts, out=out, near=near, pull=beat * beat, damp=2 * (.12 + .83 * s["drag"]) * beat, grav=9.8 * s["gravity"] * 2, limit=s["limit"] or 60, inner=s.get("inner") or 90,
                                    lap=s["kind"] == "skirt" and any(o[2] > .8 for o in out), reach=[[min(q[3] + s["radius"], float(np.linalg.norm(p - nearest(q[1], q[2], p))) - .002) for q in near] for p in pts[1:]]))

    def settle(self, T, at, seat=None, steps=40, lying=False):
        """T、at 是解出来的骨头；seat 是坐面、床面多高（米），站着不写；lying 人躺着。返回 {布的骨头: 比 T 姿转了多少}。"""
        out = {}; rest = self.body.rest; placed = {}
        for c in self.chains:
            for q in c["near"]:
                if id(q) in placed: continue
                b, a_, b_, r = q; A, B = (at[b] + turn(T[b], v - rest[b]) for v in (a_, b_)); raised, top = 0, Y
                if b.endswith("UpperLeg"):
                    leg = unit(B - A); u = min(1, max(0, (.75 + leg[1]) / .40)); raised = u * u * (3 - 2 * u); top = unit(cross(X, leg)); top = top if top[1] >= 0 else -top
                placed[id(q)] = (A, B, r, raised, top, -1 if b == "LeftUpperLeg" else 1 if b == "RightUpperLeg" else 0)
        for c in self.chains:
            n = len(c["bones"]); tips = [None] * n; pace = [np.zeros(3)] * n; hold0 = T[c["parent"]]; cloth = slerp(hold0, ONE, HANG * (.15 if lying else 1)); drop = (-Y * FLOP if lying else -Y - turn(hold0, -Y)) * c["grav"]; root = at[c["parent"]] + turn(hold0, c["pts"][0] - rest[c["parent"]]); near = [placed[id(q)] for q in c["near"]]
            outs = [turn(cloth, o) for o in c["out"]]; axles = [unit(cross(turn(cloth, Y), o)) for o in outs]; spans = [q - p for p, q in zip(c["pts"], c["pts"][1:])]
            for _ in range(steps):
                hold, head, turns = hold0, root, []
                for i in range(n):
                    R = cloth if i == 0 else slerp(cloth, hold, FOLLOW); L = float(np.linalg.norm(spans[i])); aim = turn(R, spans[i] / L); goal = head + aim * L; outward, axle = outs[i], axles[i]
                    def swing(p):                                        # 拉回自己那个面里、那么长
                        w = p - head; w = w - axle * float(np.dot(w, axle)); return head + w * (L / max(float(np.linalg.norm(w)), 1e-5))
                    if tips[i] is None: tips[i] = goal
                    pace[i] = pace[i] + ((goal - tips[i]) * c["pull"] - pace[i] * c["damp"] + drop) * STEP
                    way = tips[i] + pace[i] * STEP - head; way = leaning(way - axle * float(np.dot(way, axle)), aim, outward, -c["inner"], LOOSEN); p = head + way * L
                    for _ in range(4):
                        hit = False
                        for (A, B, r_, raised, top, side), r in zip(near, c["reach"][i]):
                            at_ = nearest(A, B, p); off = p - at_
                            if c["lap"] and raised > 0:                    # 腿抬平了：搭在大腿上面那个平面上，越到膝盖越低
                                lie = r_ * (1 + (KNEE - 1) * float(np.linalg.norm(at_ - A) / np.linalg.norm(B - A))) + LAP; up = float(np.dot(off, top))
                                if c["out"][i][0] * side > -.1 and up < lie * raised: hit = True; p = swing(p + top * (lie * raised - up)); off = p - nearest(A, B, p)
                                r = r + (min(r, lie) - r) * raised
                            d = float(np.dot(off, off))
                            if r <= 0 or d >= r * r or d < 1e-10: continue
                            hit = True; p = swing(p - off + off * (r / math.sqrt(d)))
                        if not hit: break
                    way = leaning((p - head) / L, aim, outward, -c["inner"], c["limit"])
                    if seat is not None and head[1] + way[1] * L < seat + SEAT:      # 压在身子底下的往里折，前面的铺在坐面上；躺着的顺着原来的方向摊开
                        fall = max(-1, min(1, (seat + SEAT - head[1]) / L)); way = unit((way if lying else outward * (1 if c["out"][i][2] > .3 else -1)) * (1, 0, 1)) * math.sqrt(1 - fall * fall) + Y * fall
                    p = head + way * L; pace[i] = (p - tips[i]) / STEP; tips[i] = p; hold = mul(between(aim, way), R); turns.append(hold); head = p
            out.update(zip(c["bones"], turns))
        return out
