"""量毛病：跳变、滑脚、穿地、穿身子、穿桌子、手腕拧过头、肘膝绷直、接不上头。数只是提醒，最后看片子。"""
from .skel import *
from .clip import frames, FPS


def _near(p, a, b):
    d = b - a; n = float(np.dot(d, d)); t = 0 if n < 1e-9 else max(0, min(1, float(np.dot(p - a, d)) / n)); return float(np.linalg.norm(p - a - d * t))


def check(m, body):
    F = frames(m, body); T, At, N = F["turns"], F["at"], len(F["turns"]); bad = []; name = m["base"].split("_")[0]; shifts = name in ("SitDown", "StandUp")      # 坐下、站起时人在游戏里往前后挪，脚在这里看是滑的
    say = lambda s: bad.append(s); sec = lambda k: f"{F['times'][k]:.2f}s"; gait = F["length"] < 1.7 and F["loop"] and name in ("Walk", "Run", "Sprint")
    lie = m["more"].get("lie") or "mat" in m["on"] or m["more"].get("free"); down = lambda k: float(turn(T[k]["Spine"], Y)[1]) < .5      # 人躺下了、趴下了
    if F["loop"]:
        g = max(apart(T[0][b], T[-1][b]) for b in BONES)
        if g > .5: say(f"首尾接不上：差 {g:.1f} 度")
    # 一帧里转多少、快慢变得多急。打斗快，放宽
    fast, hard = (55, 16) if m["group"].startswith(("battle", "throws")) else (34, 10); fade = (m["more"].get("in_", .18), F["length"] - m["more"].get("out_", .3)); inside = [k for k in range(1, N - 1) if F["loop"] or fade[0] <= F["times"][k] <= fade[1]]      # 一头一尾有淡入淡出盖着
    for b in BONES:
        v = [apart(T[k][b], T[k + 1][b]) for k in range(N - 1)]; jolt = [abs(v[k] - v[k - 1]) for k in range(1, N - 1)]
        if v and max(v) > fast: say(f"{b} 在 {sec(int(np.argmax(v)))} 太快：一帧 {max(v):.0f} 度")
        k = max(inside, key=lambda k: jolt[k - 1], default=0)
        if k and jolt[k - 1] > hard and max(v) <= fast and not gait: say(f"{b} 在 {sec(k)} 忽然{'弹开' if v[k] > v[k - 1] else '刹住'}：一帧 {v[k - 1]:.0f} 度变成 {v[k]:.0f} 度")
        if F["loop"]:
            seam = abs(v[0] - v[-1])
            if seam > 2.5 and seam > 1.3 * max(jolt): say(f"接头处快慢不一样：{b} 差 {seam:.1f} 度/帧，别处最多差 {max(jolt):.1f}")
    if not gait and not lie and not shifts:
        for s in ("Left", "Right"):
            slid = 0
            for k in range(N - 1):
                a, b = At[k][s + "Toes"], At[k + 1][s + "Toes"]; low = body.rest[s + "Toes"][1] + .008
                if a[1] < low and b[1] < low and not down(k): slid += float(np.hypot(*(b - a)[[0, 2]]))
            if slid > .05: say(f"{s} 脚贴着地滑了 {slid * 100:.0f} 厘米（要挪脚就抬起来再放下）")
    if shifts:
        y = [At[k]["Hips"][1] for k in range(N)]; way = 1 if name == "StandUp" else -1; back = max((max(0, way * (y[k] - y[k + 1])), k) for k in range(N - 1))
        if back[0] > .004: say(f"胯在 {sec(back[1])} 往回走，坐下、站起要一路往一个方向")
    # 一次性动作：收尾回到开头那副姿势；一只手要么真动要么别动，程序拿 16 度分「这只手有没有事」
    if not F["loop"] and m["act"]:
        g = max((apart(T[0][b], T[-1][b]), b) for b in BONES)
        if g[0] > 3 and m["more"].get("out_") != 0: say(f"收尾没回到开头：{g[1]} 差 {g[0]:.0f} 度（停在最后一帧的写 out_=0）")
        for s in ("Left", "Right"):
            local = lambda k, b: mul(inv(T[k][UP[b]]), T[k][b]); most = max(apart(local(0, s + b), local((N - 1) * i // 6, s + b)) for b in ("Shoulder", "UpperArm", "LowerArm") for i in range(1, 6))      # 同 FigureClips.cs 的 Uses
            if 10 < most < 25: say(f"{s} 胳膊最多转了 {most:.0f} 度：程序拿 16 度分这只手有没有事，要么动大些，要么收到 10 度以内")
    # 站相：站着的从头到尾都要立直，手脚不一样，脸看得见。一次性动作只看开头和收尾
    ks = [k for k in (range(0, N, 3) if F["loop"] else (0, N - 1)) if not down(k)]
    if ks and not gait and not lie and not shifts and not m["more"].get("seat") and not any(k in m["on"] for k in ("chair", "stool", "bed", "wall")):
        off, tip = [], []
        for k in ks:
            f = (At[k]["LeftFoot"] + At[k]["RightFoot"]) / 2; h = At[k]["Head"] + turn(T[k]["Head"], Y) * .10 * body.size; off.append((h[0] - f[0]) * 100); tip.append(math.degrees(math.atan2(h[0] - f[0], h[1])))
        w = int(np.argmax(np.abs(tip)))
        if np.mean(np.abs(tip)) > 1.3 or abs(tip[w]) > 2.6: say(f"歪着站：中线平均歪 {np.mean(np.abs(tip)):.1f} 度，最歪 {abs(tip[w]):.1f} 度（{sec(ks[w])}，头偏出两脚中点 {abs(off[w]):.0f} 厘米）")
        a, b = At[0]["LeftToes"], At[0]["RightToes"]
        if abs(a[2] - b[2]) < .008 * body.size and abs(apart(T[0]["LeftFoot"], ONE) - apart(T[0]["RightFoot"], ONE)) < 1.5: say("两只脚摆得一模一样")
        if F["loop"] and not m["held"]:
            nod = np.mean([math.degrees(math.asin(max(-1, min(1, -turn(T[k]["Head"], Z)[1])))) for k in ks])
            if nod > 12: say(f"一直低着头（平均 {nod:.0f} 度），看不见眼睛")
    if not gait and name not in ("Clap", "Pray"):
        o = lambda s: turn(inv(T[0]["UpperChest"]), At[0][s + "Hand"] - At[0]["UpperChest"]) / body.size; l, r = o("Left"), o("Right"); fl, fr = turn(T[0]["LeftHand"], -X), turn(T[0]["RightHand"], X)
        if np.linalg.norm(l * (-1, 1, 1) - r) < .012 and float(np.dot(fl * (-1, 1, 1), fr)) > .995: say("左右手镜像，一模一样")
    if not (m["more"].get("lie") or "bed" in m["on"] or "mat" in m["on"]):
        low = min(((At[k][b][1], b, k) for k in range(N) if not down(k) for b in BONES if "Toes" not in b), default=(1, "", 0))
        if low[0] < .02: say(f"{low[1]} 在 {sec(low[2])} 低到地面 {low[0] * 100:.0f} 厘米")
        d = min(((At[k][s + "Toes"][1] - body.rest[s + "Toes"][1], k) for k in range(N) if not down(k) for s in ("Left", "Right")), default=(0, 0))
        if d[0] < -.012: say(f"脚趾在 {sec(d[1])} 陷进地里 {-d[0] * 100:.0f} 厘米")
    if body.sex != "m" and not lie:
        up = max(((At[k][s + "LowerLeg"][1] - At[k][s + "UpperLeg"][1], k) for k in range(N) if not down(k) for s in ("Left", "Right")), default=(0, 0))
        if up[0] > .02 * body.size: say(f"膝盖在 {sec(up[1])} 抬过胯 {up[0] * 100:.0f} 厘米，裙子会掀")
    tucked = {"L": ("Left",), "R": ("Right",), "LR": ("Left", "Right")}.get(m["more"].get("pocket"), ())      # 插兜的手本来就在衣服里
    deep, desk, wrist, twist, taut = {}, (0, 0), (0, 0, ""), (0, 0, ""), {}
    for k in range(N):
        for s in ("Left", "Right"):
            out = -X if s == "Left" else X; h, e, u = At[k][s + "Hand"], At[k][s + "LowerArm"], At[k][s + "UpperArm"]; f = turn(T[k][s + "Hand"], out)
            pts = [(h, .026, "手腕"), (h + f * .07 * body.size, .022, "手掌"), (h + f * .15 * body.size, .008, "指尖"), ((h + e) / 2, .034, "小臂")]
            for c in body.balls if s not in tucked else ():
                if c["bone"].startswith(s) and "Arm" in c["bone"]: continue
                o = lambda p: At[k][c["bone"]] + turn(T[k][c["bone"]], np.array(p) - body.rest[c["bone"]]); a, b = o(c["a"]), o(c["b"])
                for p, r, n in pts:
                    into = c["r"] + r - _near(p, a, b); key = (("左" if s == "Left" else "右") + n, c["bone"])
                    if into > .032 and into > deep.get(key, (0,))[0]: deep[key] = (into, k)
            if "desk" in m["on"]:
                for p, r, n in pts + [(e, .035, "肘")]:
                    q = p / body.size
                    if abs(q[0]) < .33 and .25 < q[2] < .7 and .5 < q[1] - r * .6 < .71: desk = max(desk, (.71 * body.size - p[1] + r * .6, k))
            fore = unit(h - e); q = math.degrees(math.acos(max(-1, min(1, float(np.dot(fore, f)))))); wrist = max(wrist, (q, k, s))
            rel = mul(inv(T[k][s + "LowerArm"]), T[k][s + "Hand"]); tw = math.degrees(2 * math.atan2(abs(rel[0]), abs(rel[3]))); twist = max(twist, (tw, k, s))
            L = np.linalg.norm(body.rest[s + "LowerArm"] - body.rest[s + "UpperArm"]) + np.linalg.norm(body.rest[s + "Hand"] - body.rest[s + "LowerArm"])
            if np.linalg.norm(h - u) > L * .995: taut[s + "臂"] = taut.get(s + "臂", 0) + 1
            hip, foot = At[k][s + "UpperLeg"], At[k][s + "Foot"]; L = np.linalg.norm(body.rest[s + "LowerLeg"] - body.rest[s + "UpperLeg"]) + np.linalg.norm(body.rest[s + "Foot"] - body.rest[s + "LowerLeg"])
            if np.linalg.norm(foot - hip) > L * .9984: taut[s + "腿够不着"] = taut.get(s + "腿够不着", 0) + 1
    for (a, b), (d, k) in sorted(deep.items(), key=lambda x: -x[1][0])[:4]: say(f"{a}进了 {b} {d * 100:.0f} 厘米（{sec(k)}）")
    if desk[0] > .012: say(f"手穿进桌面 {desk[0] * 100:.0f} 厘米（{sec(desk[1])}）")
    if wrist[0] > 72: say(f"{wrist[2]} 手腕折了 {wrist[0]:.0f} 度（{sec(wrist[1])}）")
    if twist[0] > 95: say(f"{twist[2]} 小臂拧了 {twist[0]:.0f} 度（{sec(twist[1])}）")
    for n, c in taut.items():
        if c > (3 if "臂" in n else 6) and not gait: say(f"{n} 绷直 {c} 帧")
    if not F["loop"] and F["length"] > .5:
        still = run = 0
        for k in range(N - 1):
            run = run + 1 if max(apart(T[k][b], T[k + 1][b]) for b in BONES) < .06 else 0; still = max(still, run)
        if still > .4 * FPS: say(f"中间僵住 {still / FPS:.1f} 秒（停住的姿势也要有呼吸、慢慢沉一点）")
    peak = max((apart(T[k][b], T[k + 1][b]) * FPS, b) for k in range(N - 1) for b in ("LeftHand", "RightHand", "Head"))
    print(f"{m['name']}: {F['length']:.2f} 秒{'，循环' if F['loop'] else ''}，最快 {peak[1]} {peak[0]:.0f} 度/秒" + ("" if bad else "，没量出毛病"))
    for b in bad: print("   ! " + b)
    return bad
