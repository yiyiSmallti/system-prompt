"""street_props 一键重建。

    python build.py                 图集 → 全部 FBX（近景 + 远景）→ catalog.json / materials.json → .blend → 预览图 → 验收
    python build.py --skip-preview  不渲图
    python build.py --only a,b      只重建几件（其余保持现状）
    python build.py --verify        在临时目录从零再跑一遍，逐个文件比哈希，结果写进 report.json

随机种子全部固定，FBX 时间戳固定，重跑逐字节一致；.blend 头部带保存信息，按内容比对。
"""

import argparse, hashlib, json, math, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
REPO = HERE.parents[2]
OUT = Path(os.environ.get("SP_OUT", REPO / "game/Assets/SystemPrompt/Resources/World/street_props"))  # 游戏侧产物
ART = Path(os.environ.get("SP_ART", HERE))  # .blend、预览、报告
MATERIALS = {
    "M_SP_Paint": dict(kind="opaque", color="#FFFFFF", shade="#B7ACD8", tex="street_surface.png", night=0),
    "M_SP_Print": dict(kind="opaque", color="#FFFFFF", shade="#B7ACD8", tex="street_print.png", night=0),
    "M_SP_Sign": dict(kind="sign", color="#FFFFFF", shade="#CFC8E8", tex="street_print.png", night=1.4),
    "M_SP_Lamp": dict(kind="lamp", color="#FFFFFF", shade="#FFFFFF", tex="street_surface.png", night=2.4),
    "M_SP_Glass": dict(kind="glass", color="#DDF1FB", shade="#B9C6E8", alpha=0.2, night=0),
    "M_SP_Leaf": dict(kind="cutout", color="#FFFFFF", shade="#A9A8D6", tex="street_leaf.png", night=0),
    "M_SP_Story": dict(kind="opaque", color="#FFFFFF", shade="#B7ACD8", tex="street_story.png", night=0),
    "M_SP_StorySign": dict(kind="sign", color="#FFFFFF", shade="#CFC8E8", tex="street_story.png", night=1.4),
    "M_SP_Feast": dict(kind="opaque", color="#FFFFFF", shade="#B7ACD8", tex="street_feast.png", night=0),
    "M_SP_Dish": dict(kind="opaque", color="#FFFFFF", shade="#B7ACD8", tex="street_dish.png", night=0),
    "M_SP_Treat": dict(kind="opaque", color="#FFFFFF", shade="#B7ACD8", tex="street_treat.png", night=0),
    "M_SP_Relay": dict(kind="opaque", color="#FFFFFF", shade="#B7ACD8", tex="street_relay.png", night=0),
    "M_SP_RelaySign": dict(kind="sign", color="#FFFFFF", shade="#CFC8E8", tex="street_relay.png", night=1.4),
    "M_SP_Ghost": dict(kind="opaque", color="#FFFFFF", shade="#B7ACD8", tex="street_ghost.png", night=0),
    "M_SP_GhostSign": dict(kind="sign", color="#FFFFFF", shade="#CFC8E8", tex="street_ghost.png", night=1.4),
    "M_SP_Loop": dict(kind="opaque", color="#FFFFFF", shade="#B7ACD8", tex="street_loop.png", night=0),
    "M_SP_LoopOutside": dict(kind="opaque", color="#FFFFFF", shade="#FFFFFF", tex="street_loop.png", night=0.25),
}


def props():
    import props_a, props_b, props_c, props_d, props_e, props_f, props_g, props_h, props_i, props_j, props_k, props_l, props_m, props_n  # noqa: F401  注册全部道具

    return props_a.PROPS


# ---------------------------------------------------------------- 单件
def make(id_, far=False, xf=None, ao=True, suffix=None):
    """按代码建一件。返回 (kit, root, objs, 缩放变换)。远景用近景的变换，两版严丝合缝。"""
    import kit

    p = props()[id_]
    k = kit.Kit(id_, far=far)
    k.ground, k.hang = not p.hang, p.hang
    p.fn(k)
    xf = k.apply(xf) if xf else k.fit(p.size, p.keep)
    root, objs = kit.to_objects(k, suffix if suffix is not None else "_far" if far else "", ao)
    return k, root, objs, xf


def drop(root, objs):
    import bpy

    for o in objs:
        me = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)
    bpy.data.objects.remove(root)


def entry(k, p, tris):
    """catalog.json 的一条，全部换成 Unity 坐标：(x, y, z) = (-bx, bz, -by)。"""
    n = lambda v: round(v, 3) + 0.0
    U = lambda q: [n(-q[0]), n(q[2]), n(-q[1])]
    yaw = lambda d: n(math.degrees(math.atan2(-d[0], -d[1])) % 360)
    lo, hi = k.bounds()
    e = dict(
        name=p.name,
        size=[n(hi[0] - lo[0]), n(hi[2] - lo[2]), n(hi[1] - lo[1])],
        collider=p.collider,
        sits=[dict(pos=U(q), yaw=yaw(d)) for q, d in k.sits],
        lamps=[dict(pos=U(q), color=c, range=r) for q, c, r in k.lamps],
        far=p.far,
        tris=tris,
    )
    if p.keep:
        e["center"] = U([(a + b) / 2 for a, b in zip(lo, hi)])
    mv = [dict(object=b.name, pivot=U(b.origin), **b.mover) for b in k.bufs.values() if b.mover]
    if mv:
        e["movers"] = mv
    if k.hooks:
        e["hooks"] = [U(q) for q in k.hooks]
    if k.solids:
        e["boxes"] = [dict(center=U(q), size=[s[0], n(s[2]), s[1]], yaw=n(-a % 360)) for q, s, a in k.solids]
    return e


def job_props(ids, dst):
    import bpy, kit

    bpy.ops.wm.read_factory_settings(use_empty=True)
    out = {}
    for i in ids:
        p = props()[i]
        k, root, objs, xf = make(i)
        tris = [sum(len(o.data.polygons) for o in objs)]
        kit.export_fbx(OUT / f"{i}.fbx", root, objs)
        drop(root, objs)
        if p.far:
            _, root, objs, _ = make(i, True, xf)
            tris.append(sum(len(o.data.polygons) for o in objs))
            kit.export_fbx(OUT / f"{i}_far.fbx", root, objs)
            drop(root, objs)
        out[i] = entry(k, p, tris)
    Path(dst).write_text(json.dumps(out))


def job_blend():
    """工程文件：近景按清单排成格子（集合「近景」），远景排在后面（集合「远景」），材质是预览用的两段平涂。"""
    import bpy, kit, stage

    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.unit_settings.system = "METRIC"
    texs = {}
    near, far = [bpy.data.collections.new(n) for n in ("近景", "远景")]
    [s.collection.children.link(c) for c in (near, far)]
    kit.materials()
    for m, sp in MATERIALS.items():
        stage.toon(bpy.data.materials[m], sp, str(OUT / "tex" / sp["tex"]) if sp.get("tex") else None, texs=texs)
    for n, i in enumerate(props()):
        x, y = (n % 8) * 4.4, (n // 8) * 4.4
        _, root, objs, xf = make(i)
        packs = [(near, root, objs, y)]
        if props()[i].far:
            _, r2, o2, _ = make(i, True, xf)
            packs.append((far, r2, o2, y + 32))
        for col, r, os_, yy in packs:
            r.location = (x, yy, 0 if not props()[i].hang else 2.6)
            for o in [r] + os_:
                s.collection.objects.unlink(o)
                col.objects.link(o)
    stage.sky("#BBD7F4", "#F3F7FC")
    stage.setup(1280, 720, 12)
    bpy.context.view_layer.update()
    stage.camera((15.4, -26, 14), (15.4, 9, 0), 44)
    path = ART / "street_props.blend"
    path.unlink(missing_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
    [setattr(im, "filepath", bpy.path.relpath(im.filepath)) for im in bpy.data.images if im.filepath]
    bpy.ops.wm.save_mainfile(compress=True)


# ---------------------------------------------------------------- 并行
def run(jobs, note):
    """一批互不依赖的子进程，最多同时跑 CPU 核数那么多。"""
    t0, n, live, todo = time.time(), max(1, min(4, os.cpu_count() or 1)), [], list(jobs)
    while todo or live:
        while todo and len(live) < n:
            live.append(
                subprocess.Popen(
                    [sys.executable, *map(str, todo.pop(0))],
                    cwd=HERE,
                    env=dict(os.environ, PYTHONHASHSEED="0"),  # FBX 导出器用字符串哈希当对象 ID，不固定就每次都不同
                    stdout=subprocess.DEVNULL if not os.environ.get("SP_LOG") else None,
                )
            )
        for q in list(live):
            if q.poll() is None:
                continue
            live.remove(q)
            if q.returncode:
                [x.kill() for x in live]
                raise SystemExit(f"{note} 失败：{q.args}")
        time.sleep(0.05)
    print(f"{note}  {time.time() - t0:.1f}s", flush=True)


def spread(ids, n=4):
    """按上一次的面数均分，没有就轮流分。"""
    try:
        w = {i: e["tris"][0] for i, e in json.loads((OUT / "catalog.json").read_text()).items()}
    except (OSError, ValueError, KeyError):
        w = {}
    g = [[0, []] for _ in range(n)]
    for i in sorted(ids, key=lambda i: (-w.get(i, 2000), i)):
        m = min(g, key=lambda q: q[0])
        m[0] += w.get(i, 2000) + 400
        m[1].append(i)
    return [q[1] for q in g if q[1]]


def dump_catalog(cat):
    line = lambda v: json.dumps(v, ensure_ascii=False, separators=(", ", ": "))
    (OUT / "catalog.json").write_text("{\n" + ",\n".join(f"  {json.dumps(i)}: {line(e)}" for i, e in cat.items()) + "\n}\n", "utf-8")
    (OUT / "materials.json").write_text("{\n" + ",\n".join(f"  {json.dumps(m)}: {line(s)}" for m, s in MATERIALS.items()) + "\n}\n", "utf-8")


def products(root):
    return {
        str(f.relative_to(root)): hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(root.rglob("*")) if f.is_file() and f.suffix != ".meta"
    }


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--job")
    a.add_argument("--ids")
    a.add_argument("--dst")
    a.add_argument("--only")
    a.add_argument("--skip-preview", action="store_true")
    a.add_argument("--skip-check", action="store_true")
    a.add_argument("--skip-blend", action="store_true")
    a.add_argument("--verify", action="store_true")
    o = a.parse_args()
    if o.job == "atlas":
        import atlas

        atlas.paint(o.ids, OUT / "tex" / atlas.FILES[o.ids])
        return
    if o.job == "props":
        return job_props(o.ids.split(","), o.dst)
    if o.job == "blend":
        return job_blend()
    me = Path(__file__).name
    ids = list(props())
    some = o.only.split(",") if o.only else ids
    (OUT / "tex").mkdir(parents=True, exist_ok=True)
    (ART / "preview").mkdir(parents=True, exist_ok=True)
    if o.verify:  # 从零再来一遍，和现有产物逐个比
        import check

        tmp = Path(tempfile.mkdtemp(prefix="street_props_"))
        try:
            env = dict(os.environ, SP_OUT=str(tmp / "game"), SP_ART=str(tmp / "art"))
            subprocess.run([sys.executable, me, "--skip-preview", "--skip-check", "--skip-blend"], cwd=HERE, env=env, check=True)
            x, y = products(OUT), products(tmp / "game")
        finally:
            shutil.rmtree(tmp)
        diff = sorted(f for f in {*x, *y} if x.get(f) != y.get(f))
        check.patch_report(ART / "report.json", rebuild=dict(files=len(x), identical=not diff, diff=diff))
        print("重建一致" if not diff else f"不一致：{diff}")
        return sys.exit(1 if diff else 0)
    if not o.only:
        for f in [*OUT.glob("*.fbx"), *OUT.glob("tex/*.png")]:
            f.unlink()  # 只清自己生成的
        run([(me, "--job", "atlas", "--ids", q) for q in "ABCEFGHI"], "图集")
    tmp = Path(tempfile.mkdtemp(prefix="street_props_"))
    try:
        groups = spread(some)
        run([(me, "--job", "props", "--ids", ",".join(g), "--dst", tmp / f"{n}.json") for n, g in enumerate(groups)], f"模型 {len(some)} 件")
        got = {i: e for f in tmp.glob("*.json") for i, e in json.loads(f.read_text()).items()}
    finally:
        shutil.rmtree(tmp)
    old = json.loads((OUT / "catalog.json").read_text()) if o.only and (OUT / "catalog.json").exists() else {}
    dump_catalog({i: got.get(i) or old[i] for i in ids if i in got or i in old})
    if not o.skip_blend:
        run([(me, "--job", "blend")], "工程文件")
    if not o.skip_preview:
        import preview

        for note, jobs in preview.STEPS:
            run([("preview.py", *q) for q in jobs], note)
    if not o.skip_check:
        subprocess.run([sys.executable, "check.py"], cwd=HERE, check=True)


if __name__ == "__main__":
    main()
