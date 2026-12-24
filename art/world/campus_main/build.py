"""潜川学园教学区：一条命令从零重建全部产物。

    python build.py              贴图、网格、碰撞、简模、布局、.blend，再跑验收写 report.json
    python build.py --preview    另外渲染 preview/ 里的 12 张
    python build.py --twice      连跑两遍，核对产物逐字节一致

依赖：Python 3.13，bpy==5.2.3 numpy scipy pillow；中文字体只用仓库里的 Noto Sans SC。
"""
import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

if os.environ.get('PYTHONHASHSEED') != '0':          # FBX 里的编号来自 hash()，固定它才能逐字节重现
    os.environ['PYTHONHASHSEED'] = '0'; os.execv(sys.executable, [sys.executable, *sys.argv])
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
OUT = HERE.parents[2]/'game/Assets/SystemPrompt/Resources/World/campus_main'
KEY = 'campus_main'
LIMIT = 392000            # 上限 40 万，留一点余量


def materials(tex):
    """Blender 里看的材质：贴图乘 color 再乘顶点色 R。游戏按 materials.json 自己建。"""
    import bpy
    import textures
    out = {}
    for n, d in textures.MATERIALS.items():
        m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); o = t.nodes.new('ShaderNodeOutputMaterial'); s = t.nodes.new('ShaderNodeBsdfPrincipled'); i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(str(tex/d['tex']), check_existing=True); v = t.nodes.new('ShaderNodeVertexColor'); v.layer_name = 'Col'; r = t.nodes.new('ShaderNodeSeparateColor'); a, b = t.nodes.new('ShaderNodeMix'), t.nodes.new('ShaderNodeMix')
        for q in (a, b): q.data_type = 'RGBA'; q.blend_type = 'MULTIPLY'; q.inputs[0].default_value = 1
        h = d['color'].lstrip('#'); a.inputs[7].default_value = (*[(int(h[k:k+2], 16)/255)**2.2 for k in (0, 2, 4)], 1); l = t.links.new; l(i.outputs[0], a.inputs[6]); l(v.outputs[0], r.inputs[0]); l(a.outputs[2], b.inputs[6]); l(r.outputs[0], b.inputs[7]); l(b.outputs[2], s.inputs['Base Color']); s.inputs['Roughness'].default_value = .9; l(s.outputs[0], o.inputs[0]); m.diffuse_color = a.inputs[7].default_value
        if d['kind'] == 'glass': s.inputs['Alpha'].default_value = d['alpha']
        out[n] = m
    return out


def alpha(mats):
    """透明通道等 FBX 导出完再接：接着贴图导出的话，本机的绝对路径会写进 FBX。"""
    import textures
    for n, d in textures.MATERIALS.items():
        if d['kind'] == 'cutout': t = mats[n].node_tree; f = lambda k: next(q for q in t.nodes if q.type == k); t.links.new(f('TEX_IMAGE').outputs[1], f('BSDF_PRINCIPLED').inputs['Alpha'])


def summary(objs):
    import numpy as np
    e = dict(tris={}, nrm={}); lo, hi = np.full(3, 1e9), np.full(3, -1e9)
    for o in objs:
        me = o.data; e['tris'][o.name] = len(me.polygons); c = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', c); c = (c.reshape(-1, 3)+np.array(o.location))*[-1, -1, 1]; lo, hi = np.minimum(lo, c.min(0)), np.maximum(hi, c.max(0)); n = np.empty(len(me.loops)*3); me.corner_normals.foreach_get('vector', n); e['nrm'][o.name] = (n.reshape(-1, 3).sum(0)*[-1, -1, 1]).tolist()
    e['min'], e['max'] = lo.tolist(), hi.tolist(); return e


def build(out=OUT, blend=True, rays=28, say=print):
    import bpy
    import numpy as np
    import bake
    import campus
    import far
    import textures
    from kit import flatten
    from preview import with_ao
    t0 = time.time(); tick = lambda s: say(f'[{time.time()-t0:6.1f}s] {s}'); bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0; tex = out/'tex'; L = textures.Look(tex); tick('贴图')
    g, A, col, lay, count = campus.assemble(L); F = flatten(g); tick(f'建模 {len(F["P"])} 面 {count}'); bv = (bake.tree(F), bake.tree(F, 1.3)); F = bake.refine(F, bv[1], LIMIT-sum(w.tri_count() for w, _ in A.values()), 2.3); tick(f'大面加密到 {len(F["P"])} 面'); F = with_ao(F, bake.ao(F, bv, rays)); tick('顶点 AO'); mats = materials(tex); vis = []
    for n, k in bake.chunks(F).items(): vis.append(bake.mesh(n, F, mats, k)) if k.any() else None
    anim = {}
    for n in sorted(A): w, p = A[n]; f = with_ao(flatten(w)); f['C'][..., 0] = .97; o = bake.mesh(n, f, mats); o.location = (-p[0], -p[1], p[2]); vis.append(o); anim[n] = (f, p)
    tick(f'网格 {sum(len(o.data.polygons) for o in vis)} 面'); cm = {k: mats[k] for k in ('M_Concrete',)}; cf = lambda T: dict(P=np.concatenate(T), N=np.zeros((sum(map(len, T)), 3, 3)), U=np.zeros((sum(map(len, T)), 3, 2)), M=np.full(sum(map(len, T)), 'M_Concrete', dtype=object)); cs = [bake.mesh('C_static', cf(col.T), cm, uv=False, color=False)]+[bake.mesh(n, cf(T), cm, uv=False, color=False) for n, T in sorted(col.named.items())]
    ff = flatten(far.build(L)); ff = with_ao(ff, bake.ao(ff, None, 16, 5.0)); fo = [bake.mesh('F_campus_main', ff, mats)]; exp = {'': summary(vis), '_col': summary(cs), '_far': summary(fo)}; tick('碰撞和简模')
    for s, o in (('', vis), ('_col', cs), ('_far', fo)): root = bake.export(out/f'{KEY}{s}.fbx', KEY+s, o); root.hide_viewport = s != ''; [setattr(q, 'hide_viewport', s != '') for q in o]
    alpha(mats); tick('FBX'); lay.save(out/'layout.json'); (out/'materials.json').write_text('{\n'+',\n'.join(f' {json.dumps(k)}: {json.dumps(v)}' for k, v in textures.MATERIALS.items())+'\n}\n', encoding='utf-8')
    if blend: bpy.ops.wm.save_as_mainfile(filepath=str(HERE/f'{KEY}.blend'), compress=True, relative_remap=True); tick(f'.blend {(HERE/f"{KEY}.blend").stat().st_size/1e6:.1f} MB')
    return dict(L=L, F=F, anim=anim, lay=lay, expect=exp, count=count, far=ff, tex=tex, col=col)


def digest(out): return {str(p.relative_to(out)): hashlib.sha256(p.read_bytes()).hexdigest()[:16] for p in sorted(out.rglob('*')) if p.is_file() and p.suffix != '.meta'}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--preview', action='store_true'); ap.add_argument('--twice', action='store_true'); a = ap.parse_args(); t = time.time(); b = build()
    if a.preview: import shots; shots.final(b)
    import verify
    r = verify.run(b['expect']); r['triangles_by_part'] = b['count']; h = digest(OUT); r['sha256_16'] = h
    if a.twice: import tempfile; tmp = Path(tempfile.mkdtemp()); build(tmp, blend=False, say=lambda s: None); d = digest(tmp); diff = sorted(k for k in h if h[k] != d.get(k)); r['rebuild_identical'] = not diff; r['errors'] += [f'重跑不一致 {k}' for k in diff]; r['passed'] = not r['errors']
    (HERE/'report.json').write_text(json.dumps(r, ensure_ascii=False, indent=1)+'\n', encoding='utf-8'); print(f'用时 {time.time()-t:.0f} 秒，', '通过' if r['passed'] else '有问题：'); [print(' -', e) for e in r['errors'][:80]]


if __name__ == '__main__': main()
