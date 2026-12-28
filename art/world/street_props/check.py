"""验收：把每个 FBX 重新导进空场景，查坐标、尺寸、面数、材质名、UV、顶点色，再查悬空件、共面重叠、露反面、贴图拉伸，写 report.json。

python check.py            全部（4 个进程，约 1 分钟）
python check.py a,b        只查几件，结果打印出来，不写报告
"""

import json, math, sys, tempfile
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build
from build import ART, MATERIALS, OUT

FREE = {"A_ring", "A_icon"}  # 设计上就悬浮的件
TIER = dict(small=(200, 1500), mid=(700, 4000), big=(1500, 7000))


def load(path):
    """导入一个 FBX，返回根物体和世界坐标下的三角形。"""
    import bpy, numpy as np

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path), use_custom_normals=True)
    bpy.context.view_layer.update()
    roots = [o for o in bpy.data.objects if o.parent is None]
    parts = []
    for o in sorted((o for o in bpy.data.objects if o.type == "MESH"), key=lambda o: o.name):
        me, M = o.data, np.array(o.matrix_world)
        nv, nl, nf = len(me.vertices), len(me.loops), len(me.polygons)
        v = np.empty(nv * 3)
        me.vertices.foreach_get("co", v)
        v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        tot = np.empty(nf, int)
        me.polygons.foreach_get("loop_total", tot)
        li = np.empty(nl, int)
        me.loops.foreach_get("vertex_index", li)
        mi = np.empty(nf, int)
        me.polygons.foreach_get("material_index", mi)
        R = np.linalg.inv(M[:3, :3]).T
        cn = np.empty(nl * 3)
        me.corner_normals.foreach_get("vector", cn)
        cn = cn.reshape(-1, 3) @ R.T
        cn /= np.maximum(np.linalg.norm(cn, axis=1, keepdims=True), 1e-9)
        uv = np.empty(nl * 2)
        col = np.empty(nl * 4)
        ok = bool(me.uv_layers) and "Col" in me.color_attributes
        if ok:
            me.uv_layers[0].data.foreach_get("uv", uv)
            me.color_attributes["Col"].data.foreach_get("color_srgb", col)
        parts.append(
            dict(
                ob=o,
                name=o.name,
                tri=bool((tot == 3).all()),
                v=v,
                f=li.reshape(-1, 3) if (tot == 3).all() else None,
                m=[me.materials[i].name for i in range(len(me.materials))],
                mi=mi,
                n=cn.reshape(-1, 3, 3),
                uv=uv.reshape(-1, 3, 2),
                col=col.reshape(-1, 3, 4),
                ok=ok,
                uvs=[u.name for u in me.uv_layers],
                cols=[c.name for c in me.color_attributes],
                ctype=[c.data_type for c in me.color_attributes],
            )
        )
    return roots, parts


def geometry(P, NN, mats, owner, hang, label=None):
    """悬空件、共面重叠、露反面。P (n,3,3) 三角形，NN 角法线，mats / owner 每面的材质名和物体名；label(i) 给一个面起名（诊断时换成源码行）。"""
    import numpy as np
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    mats, owner = np.array(mats), np.array(owner)
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    ar = np.linalg.norm(n, axis=1) / 2
    n /= np.maximum(2 * ar[:, None], 1e-12)
    out = {}
    label = label or (lambda i: f"{mats[i][5:]}@{','.join(f'{q:.2f}' for q in P[i].mean(0))}")
    out["degenerate"] = int((ar < 1e-10).sum())
    wrong = np.where(((NN * n[:, None]).sum(2) < -0.05).any(1) & (mats != "M_SP_Leaf"))[0]
    out["bad_normals"] = len(wrong)
    out["bad_normals_at"] = Counter(label(i) for i in wrong).most_common(4)
    V = [Vector(q) for q in P.reshape(-1, 3)]
    F = [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(P))]
    bvh = BVHTree.FromPolygons(V, F)
    rng = np.random.default_rng(5)
    # 共面同向重叠（会闪烁）：在每个三角形里取点，找 0.3 毫米内法线同向、又不是自己或邻居的面
    zf = Counter()
    hits = Counter()
    big = np.where(ar > 2e-6)[0]
    bary = rng.dirichlet((1, 1, 1), (len(big), 4))
    for j, i in enumerate(big):
        for b in bary[j]:
            for loc, nn, k, d in bvh.find_nearest_range(Vector(b @ P[i]), 0.0003):
                if k != i and nn.dot(Vector(n[i])) > 0.9995:
                    e = P[k]
                    w = np.linalg.lstsq(np.vstack([e.T, np.ones(3)]), np.append(np.array(loc), 1), rcond=None)[0]
                    if w.min() > 0.02:
                        hits[i] += 1
                        zf[tuple(sorted((label(i), label(k))))] += 1
    out["coplanar"] = sum(1 for c in hits.values() if c > 1)
    out["coplanar_at"] = [" × ".join(k) for k, c in zf.most_common(6) if c > 1]
    # 连通块：焊点后按共享顶点分组，再看块与块之间是否碰到（间隙 3 毫米以内算碰到）
    key = np.unique(np.round(P.reshape(-1, 3), 4), axis=0, return_inverse=True)[1].reshape(-1, 3)
    par = list(range(key.max() + 1))

    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a

    for a, b, c in key:
        par[find(a)] = find(b)
        par[find(b)] = find(c)
    comp = np.array([find(a) for a in key[:, 0]])
    ids = np.unique(comp)
    T = {c: np.where(comp == c)[0] for c in ids}
    pts = {c: np.unique(np.round(P[T[c]].reshape(-1, 3), 5), axis=0) for c in ids}
    tr = {
        c: BVHTree.FromPolygons([Vector(q) for q in P[T[c]].reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(T[c]))]) for c in ids
    }
    L_ = np.array([pts[c].min(0) for c in ids])
    H_ = np.array([pts[c].max(0) for c in ids])
    G_ = 0.003
    free = {c for c in ids if owner[T[c][0]] in FREE}
    ground = [c for j, c in enumerate(ids) if (L_[j][2] < 0.003 if not hang else H_[j][2] > -0.012)]

    def gap(a, b, r):
        if tr[a].overlap(tr[b]):
            return 0.0
        best = r
        for x, y in ((a, b), (b, a)):
            for q in pts[x][:: max(1, len(pts[x]) // 300)]:
                h = tr[y].find_nearest(Vector(q), best)
                if h[0] is not None:
                    best = min(best, h[3])
        return best

    def flood(seed):
        seen, st = set(seed), list(seed)
        while st:
            c = st.pop()
            i = int(np.searchsorted(ids, c))
            for j in np.where(((L_ <= H_[i] + G_) & (H_ >= L_[i] - G_)).all(1))[0]:
                if ids[j] not in seen and gap(c, ids[j], G_) < G_:
                    seen.add(ids[j])
                    st.append(ids[j])
        return seen

    seen = flood(ground)
    left = [c for c in ids if c not in seen and c not in free]
    out["islands"] = len(ids)
    out["floating"] = len(left)
    at = []
    rest = set(left)
    while rest and len(at) < 12:  # 悬着的块按彼此相连归堆，报离得最近的缝
        g = flood([min(rest)]) & rest
        rest -= g
        best = (0.05, None, None)
        for c in sorted(g)[:60]:
            i = int(np.searchsorted(ids, c))
            for j in np.where(((L_ <= H_[i] + best[0]) & (H_ >= L_[i] - best[0])).all(1))[0]:
                if ids[j] in seen:
                    d = gap(c, ids[j], best[0])
                    best = (d, c, ids[j]) if d < best[0] else best
        at.append(
            f"{len(g)} 块，缝 {best[0] * 1000:.1f}mm {label(T[best[1]][0])} → {label(T[best[2]][0])}"
            if best[1] is not None
            else f"{len(g)} 块，离得远 {label(T[min(g)][0])}"
        )
    out["floating_at"] = at
    # 露反面：从人能看到的角度打光线，先碰到反面就算
    keep = mats != "M_SP_Glass"
    idx = np.where(keep)[0]
    bv = BVHTree.FromPolygons(V, [f for f, k in zip(F, keep) if k])
    A, B = P.reshape(-1, 3).min(0), P.reshape(-1, 3).max(0)
    C_ = (A + B) / 2
    R = np.linalg.norm(B - A) / 2
    bad, tot, at = 0, 0, Counter()
    g = 30
    for az in range(0, 360, 30):
        for el in (-24, 6, 30, 62):
            a, e = math.radians(az + el), math.radians(el)
            d = np.array([math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e)])
            u = np.cross([0, 0, 1], d)
            u /= np.linalg.norm(u)
            w = np.cross(d, u)
            v = Vector(-d)
            for i in range(g):
                for j in range(g):
                    h = bv.ray_cast(Vector(C_ + d * R * 2 + u * R * (2 * (i + 0.5) / g - 1) + w * R * (2 * (j + 0.5) / g - 1)), v)
                    if h[0] is None or (el < 0 and h[0].z < 1.5 and not hang):
                        continue
                    tot += 1
                    if h[1].dot(v) > 0.02 and not any(m.dot(h[1]) < -0.8 for _, m, _, _ in bv.find_nearest_range(h[0], 0.007)):
                        bad += 1
                        at[label(idx[h[2]])] += 1  # 薄片（布、叶子、纸）两层之间的缝不算
    out["backface"], out["backface_hits"] = round(bad / max(tot, 1), 5), bad
    out["backface_at"] = [f"{k}（{c}）" for k, c in at.most_common(5)]
    return out


def stretch(parts):
    """印刷面：贴图在两个方向上的密度比，1 是不拉伸，超过 2 算拉坏（纯色渐变不算）。"""
    import numpy as np, atlas

    size = {"M_SP_Paint": "A", "M_SP_Print": "B", "M_SP_Sign": "B", "M_SP_Leaf": "C", "M_SP_Story": "E", "M_SP_StorySign": "E", "M_SP_Feast": "F", "M_SP_Dish": "G", "M_SP_Treat": "H", "M_SP_Relay": "I", "M_SP_RelaySign": "I", "M_SP_Ghost": "J", "M_SP_GhostSign": "J", "M_SP_Loop": "K", "M_SP_LoopOutside": "K"}
    R = {}
    worst = Counter()
    n = bad = 0
    for nm, (at, x, y, w, h) in atlas.RECT.items():
        if not nm.startswith("c_") and nm not in ("sw", "v_glow") and not atlas.REG[nm].meta.get("m"):
            R.setdefault(at, []).append((nm, *atlas.uv_rect(nm)))
    for p in parts:
        P, U = p["v"][p["f"]], p["uv"]
        for i in range(len(P)):
            at = size.get(p["m"][p["mi"][i]])
            if not at:
                continue
            c = U[i].mean(0)
            hit = next((r for r in R[at] if r[1] <= c[0] <= r[3] and r[2] <= c[1] <= r[4]), None)
            if not hit:
                continue
            W, H = atlas.SIZE[at]
            e1, e2 = P[i][1] - P[i][0], P[i][2] - P[i][0]
            x = np.linalg.norm(e1)
            if x < 1e-6:
                continue
            ex = e1 / x
            q = e2 @ ex
            y = np.linalg.norm(e2 - ex * q)
            if x * y < 4e-5:
                continue
            D = np.array([[x, q], [0, y]])
            T = np.array([(U[i][1] - U[i][0]) * (W, H), (U[i][2] - U[i][0]) * (W, H)]).T
            s = np.linalg.svd(T @ np.linalg.inv(D), compute_uv=False)
            n += 1
            r = s[0] / max(s[1], 1e-6)
            if r > 2:
                bad += 1
                worst[hit[0]] = max(worst[hit[0]], round(float(r), 2))
    return dict(faces=n, over=bad, worst=dict(worst.most_common(5)))


def audit(id_):
    import numpy as np

    p = build.props()[id_]
    cat = json.loads((OUT / "catalog.json").read_text())[id_]
    res = {}
    for ver in ("near", "far") if p.far else ("near",):
        f = OUT / f"{id_}{'_far' if ver == 'far' else ''}.fbx"
        roots, parts = load(f)
        e = []
        root = roots[0] if roots else None
        V = np.concatenate([q["v"] for q in parts])
        lo, hi = V.min(0), V.max(0)
        tris = sum(len(q["mi"]) for q in parts)
        mats = sorted({m for q in parts for m in q["m"]})
        used = {q["m"][i] for q in parts for i in q["mi"]}
        if len(roots) != 1 or root.type != "EMPTY" or root.name.split(".")[0] != f.stem:
            e.append(f"根物体 {[r.name for r in roots]}")
        if root.matrix_world.translation.length > 1e-5 or any(abs(s - 1) > 1e-4 for s in root.matrix_world.to_scale()):
            e.append("根物体不在原点或有缩放")
        if any(q["ob"].parent != root for q in parts):
            e.append("网格没有直接挂在根下")
        if not all(q["tri"] for q in parts):
            e.append("有非三角面")
        if not all(q["ok"] and q["uvs"] == ["UV0"] and q["cols"] == ["Col"] and q["ctype"] == ["BYTE_COLOR"] for q in parts):
            e.append("UV0 或 Col 不对")
        if set(mats) - set(MATERIALS):
            e.append(f"材质不在 materials.json：{set(mats) - set(MATERIALS)}")
        if set(mats) != used:
            e.append("有空材质槽")
        if len(mats) > 4:
            e.append(f"材质槽 {len(mats)} 个")
        lim = (1, 300) if ver == "far" else TIER[p.tier]
        if not lim[0] <= tris <= lim[1]:
            e.append(f"面数 {tris} 不在 {lim}")
        dims = hi - lo
        spec = [p.size[i] for i in range(3)]
        if ver == "near":
            for i in range(3):
                if spec[i] and abs(dims[i] - spec[i]) > 0.004:
                    e.append(f"{'宽深高'[i]} {dims[i]:.3f}，清单 {spec[i]}")
            if max(abs(a - b) for a, b in zip((dims[0], dims[2], dims[1]), cat["size"])) > 0.002:
                e.append("catalog 尺寸和模型不符")
        base = hi[2] if p.hang and "z" not in p.keep else lo[2]
        if "z" not in p.keep and abs(base) > (0.002 if ver == "near" else 0.03):
            e.append(f"没贴地 {base:.3f}")
        if "x" not in p.keep and max(abs(lo[0] + hi[0]), abs(lo[1] + hi[1])) / 2 > (0.002 if ver == "near" else 0.06):
            e.append("底面中心不在原点")
        U = np.concatenate([q["uv"].reshape(-1, 2) for q in parts])
        Q = np.concatenate([q["col"].reshape(-1, 4) for q in parts])
        if U.min() < 0 or U.max() > 1:
            e.append("UV 越界")
        if Q[:, 0].min() < 0.54 or Q[:, 3].min() < 0.99:
            e.append(f"顶点色 R 最小 {Q[:, 0].min():.2f}")
        r = dict(
            tris=int(tris),
            size=[round(float(q), 3) for q in (dims[0], dims[2], dims[1])],
            materials=mats,
            objects=[q["name"] for q in parts],
            ao=[round(float(Q[:, 0].min()), 2), round(float(Q[:, 0].mean()), 2)],
            wind=round(float(Q[:, 1].max()), 2),
            bytes=f.stat().st_size,
        )
        if ver == "near":
            g = geometry(
                np.concatenate([q["v"][q["f"]] for q in parts]),
                np.concatenate([q["n"] for q in parts]),
                [q["m"][i] for q in parts for i in q["mi"]],
                [q["name"].split(".")[0] for q in parts for _ in q["mi"]],
                p.hang,
            )
            st = stretch(parts)
            r.update(geometry=g, stretch=st)
            if g["degenerate"]:
                e.append(f"零面积三角形 {g['degenerate']}")
            if g["bad_normals"]:
                e.append(f"法线反向 {g['bad_normals']}：{g['bad_normals_at']}")
            if g["floating"]:
                e.append(f"悬空件 {g['floating']}：{g['floating_at']}")
            if g["coplanar"]:
                e.append(f"共面重叠 {g['coplanar']}：{g['coplanar_at']}")
            if g["backface"] > 0.0004 and g["backface_hits"] > 9:
                e.append(f"露反面 {g['backface']}：{g['backface_at']}")
            if st["over"] > 0.02 * max(st["faces"], 1):
                e.append(f"贴图拉伸 {st}")
        r["errors"] = e
        res[ver] = r
    return res


def textures():
    from PIL import Image

    out, tot = {}, 0
    for f in sorted((OUT / "tex").glob("*.png")):
        im = Image.open(f)
        tot += f.stat().st_size
        out[f.name] = dict(size=list(im.size), mode=im.mode, bytes=f.stat().st_size, ok=all(s <= 2048 and s & (s - 1) == 0 for s in im.size))
    need = {m["tex"] for m in MATERIALS.values() if m.get("tex")}
    return dict(
        files=out,
        total_mb=round(tot / 1048576, 2),
        ok=tot <= 12 * 1048576
        and all(v["ok"] for v in out.values())
        and need == set(out)
        and json.loads((OUT / "materials.json").read_text()) == MATERIALS,
    )


def patch_report(path, **kw):
    path = Path(path)
    r = json.loads(path.read_text()) if path.exists() else {}
    r.update(kw)
    path.write_text(json.dumps(r, ensure_ascii=False, indent=1) + "\n", "utf-8")


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "--job":
        return Path(sys.argv[3]).write_text(json.dumps({i: audit(i) for i in sys.argv[2].split(",")}))
    ids = sys.argv[1].split(",") if len(sys.argv) > 1 else list(build.props())
    tmp = Path(tempfile.mkdtemp(prefix="street_props_check_"))
    build.run([("check.py", "--job", ",".join(g), tmp / f"{n}.json") for n, g in enumerate(build.spread(ids))], "验收")
    got = {}
    for f in tmp.glob("*.json"):
        got.update(json.loads(f.read_text()))
        f.unlink()
    tmp.rmdir()
    bad = {f"{i}{'' if v == 'near' else '_far'}": r["errors"] for i in ids for v, r in got[i].items() if r["errors"]}
    for i, e in bad.items():
        print(" ✗", i, "；".join(e))
    print(f"{len(ids)} 件，{sum(len(r) for r in got.values())} 个 FBX，有问题的 {len(bad)} 个")
    if len(sys.argv) > 1:
        return
    import atlas, paint

    for nm in atlas.REG:
        atlas.draw(nm)
    tex = textures()
    cat = json.loads((OUT / "catalog.json").read_text())
    mis = [i for i in ids if set(cat[i]) < {"size", "collider", "sits", "lamps"}]
    patch_report(
        ART / "report.json",
        key="street_props",
        passed=not bad and tex["ok"] and not mis and list(cat) == ids,
        items_count=len(ids),
        errors=bad,
        textures=tex,
        catalog_ok=not mis and list(cat) == ids,
        items={i: got[i] for i in ids},
        texts={k: v for k, v in sorted(paint.TEXTS.items())},
    )


if __name__ == "__main__":
    main()
