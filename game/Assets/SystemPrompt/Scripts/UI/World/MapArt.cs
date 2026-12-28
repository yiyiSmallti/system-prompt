using System;
using System.Collections.Generic;
using SystemPrompt.World;
using UnityEngine;
using UnityEngine.Rendering;

namespace SystemPrompt.UI
{
    // 一个场所的俯视图，进场时照装好的模型现烘：楼、路、水、树各归一种颜色，勾墨线，投一块硬影子。两套颜色，
    // 夜色的给小地图，纸色的给全屏地图。街区后台装完正式模型时把那一块重烘（Renew），一次一小格，不会卡。
    public sealed class MapArt : IDisposable
    {
        enum Kind { Bare, Paving, Road, Grass, Water, Solid, Leaf, Blossom, Glass, Wall, Wood, Sand }

        const int Tile = 1024;          // 一格先画这么大，再缩一半：线才不毛
        // 一件模型：网格、摆在哪、材质。照抄一份，不拿着渲染件：进了屋子城市是藏起来的，照样要画。
        struct Part
        {
            public Mesh Mesh;
            public Matrix4x4 At;
            public Material[] Looks;
            public Rect Over;          // 俯视占的那块
        }

        static Material bake;

        public Rect Area { get; }
        public bool Busy => todo.Count > 0;

        readonly RenderTexture night, paper;
        readonly float perMetre;        // 成品一米几个像素
        readonly float cut;
        readonly float margin;          // 一格四周多画几米，影子和线在接缝处接得上
        readonly bool room;             // 剖开的屋子：影子短，矮家具也勾线
        readonly List<Part> parts = new List<Part>();
        readonly Dictionary<Material, Material> flat = new Dictionary<Material, Material>();
        readonly List<(Matrix4x4 At, bool Pink)> trees = new List<(Matrix4x4, bool)>();
        readonly List<Rect> todo = new List<Rect>();
        readonly Vector2Int tiles;
        Material pink, green;

        public Texture Picture(bool dark) => dark ? night : paper;

        // 图上什么都没有的地方是什么颜色：图放在同样颜色的底上就看不出边。
        public static Color Blank(bool dark) => (dark ? Night : Paper)[0].WithAlpha(1f);

        // area 是世界的 x、z；cut 以上剖掉（城市给一个很高的数）。
        public MapArt(Rect area, float perMetre, float cut)
        {
            Area = area;
            this.perMetre = perMetre;
            this.cut = cut;
            room = cut < 100f;
            margin = room ? 1.2f : 8f;
            var size = new Vector2Int(Mathf.CeilToInt(area.width * perMetre), Mathf.CeilToInt(area.height * perMetre));
            night = Target(size, "Map Night");
            paper = Target(size, "Map Paper");
            var step = Tile / 2f - margin * perMetre * 2f;
            tiles = new Vector2Int(Mathf.CeilToInt(size.x / step), Mathf.CeilToInt(size.y / step));
            RenderTexture before = RenderTexture.active;
            foreach (var (rt, color) in new[] { (night, Night[0]), (paper, Paper[0]) })
            {
                RenderTexture.active = rt;
                GL.Clear(false, true, color);
            }
            RenderTexture.active = before;
        }

        static RenderTexture Target(Vector2Int size, string name)
        {
            var rt = new RenderTexture(size.x, size.y, 0, RenderTextureFormat.ARGB32) { name = name, useMipMap = true, autoGenerateMips = false, filterMode = FilterMode.Trilinear, wrapMode = TextureWrapMode.Clamp, anisoLevel = 1 };
            rt.Create();
            return rt;
        }

        // 要画哪些：模型和布局里的树。换一批就重来。
        public void Take(IEnumerable<MeshRenderer> models, IEnumerable<Layout> layouts)
        {
            parts.Clear();
            foreach (var r in models)
            {
                var mesh = r.GetComponent<MeshFilter>()?.sharedMesh;
                if (mesh == null) continue;
                var at = r.transform.localToWorldMatrix;
                Vector3 c = at.MultiplyPoint3x4(mesh.bounds.center), e = mesh.bounds.extents;
                var x = Mathf.Abs(at.m00) * e.x + Mathf.Abs(at.m01) * e.y + Mathf.Abs(at.m02) * e.z;
                var z = Mathf.Abs(at.m20) * e.x + Mathf.Abs(at.m21) * e.y + Mathf.Abs(at.m22) * e.z;
                parts.Add(new Part { Mesh = mesh, At = at, Looks = r.sharedMaterials, Over = new Rect(c.x - x, c.z - z, x * 2f, z * 2f) });
            }
            trees.Clear();
            foreach (var l in layouts)
                foreach (var p in l.Props)
                {
                    var width = Crown(p.Id, out var blossom);
                    if (width <= 0f) continue;
                    trees.Add((Matrix4x4.TRS(p.Pos + Vector3.up * width * 0.7f, Quaternion.Euler(0f, p.Yaw, 0f), Vector3.one * width * p.Scale), blossom));
                }
        }

        // 树冠多宽，不是树的返回 0。矮的草花不画，画了只是一片麻点。
        static float Crown(string id, out bool blossom)
        {
            blossom = id.StartsWith("sakura", StringComparison.Ordinal);
            if (blossom) return id == "sakura_young" ? 3.4f : 6.4f;
            if (id.StartsWith("tree_", StringComparison.Ordinal) || id == "ginkgo") return 5f;
            if (id == "pine") return 4f;
            if (id == "bamboo") return 2.6f;
            return id == "bush_round" ? 1.1f : 0f;
        }

        // 整张，或者只有这一块（世界 x、z）要重画。真正画在 Step 里。
        public void Renew(Rect? part = null)
        {
            var step = new Vector2(Area.width / tiles.x, Area.height / tiles.y);
            for (var y = 0; y < tiles.y; y++)
            for (var x = 0; x < tiles.x; x++)
            {
                var r = new Rect(Area.x + x * step.x, Area.y + y * step.y, step.x, step.y);
                if (part.HasValue && !part.Value.Overlaps(r)) continue;
                if (!todo.Contains(r)) todo.Add(r);
            }
        }

        // 每帧调一次，画一格；near 附近的先画。
        public void Step(Vector2 near)
        {
            if (todo.Count == 0) return;
            var best = 0;
            for (var i = 1; i < todo.Count; i++)
                if ((todo[i].center - near).sqrMagnitude < (todo[best].center - near).sqrMagnitude) best = i;
            var tile = todo[best];
            todo.RemoveAt(best);
            Bake(tile);
            if (todo.Count > 0) return;
            night.GenerateMips();
            paper.GenerateMips();
        }

        public void Finish()
        {
            while (todo.Count > 0) Step(todo[0].center);
        }

        void Bake(Rect tile)
        {
            if (bake == null)
            {
                var shader = Resources.Load<Shader>("Shaders/MapBake");
                if (shader == null)
                {
                    Debug.LogError("找不到着色器 Resources/Shaders/MapBake，地图没有底图");
                    todo.Clear();
                    return;
                }
                bake = new Material(shader) { hideFlags = HideFlags.DontUnloadUnusedAsset };
            }
            var view = new Rect(tile.x - margin, tile.y - margin, tile.width + margin * 2f, tile.height + margin * 2f);
            var size = new Vector2Int(Mathf.RoundToInt(view.width * perMetre * 2f), Mathf.RoundToInt(view.height * perMetre * 2f));
            var color = RenderTexture.GetTemporary(size.x, size.y, 24, RenderTextureFormat.ARGB32);
            var info = RenderTexture.GetTemporary(size.x, size.y, 0, RenderTextureFormat.ARGBHalf);
            color.filterMode = info.filterMode = FilterMode.Point;
            var done = RenderTexture.GetTemporary(size.x, size.y, 0, RenderTextureFormat.ARGB32);
            done.filterMode = FilterMode.Bilinear;

            var cmd = new CommandBuffer { name = "Map Bake" };
            cmd.SetRenderTarget(new RenderTargetIdentifier[] { color, info }, color.depthBuffer);
            cmd.ClearRenderTarget(true, true, Color.clear);
            // 从上往下看：画面的上是北（+z）。
            const float top = 400f;
            var look = Matrix4x4.TRS(new Vector3(view.center.x, top, view.center.y), Quaternion.Euler(90f, 0f, 0f), new Vector3(1f, 1f, -1f)).inverse;
            cmd.SetViewProjectionMatrices(look, Matrix4x4.Ortho(-view.width / 2f, view.width / 2f, -view.height / 2f, view.height / 2f, 0.1f, top * 2f));
            cmd.SetGlobalFloat("_MapCut", cut);
            foreach (var p in parts)
            {
                if (p.Mesh == null || !p.Over.Overlaps(view)) continue;
                for (var i = 0; i < p.Looks.Length && i < p.Mesh.subMeshCount; i++)
                    if (p.Looks[i] != null) cmd.DrawMesh(p.Mesh, p.At, Flat(p.Looks[i]), i, 0);
            }
            foreach (var (at, blossom) in trees)
            {
                var c = at.GetColumn(3);
                if (view.Contains(new Vector2(c.x, c.z))) cmd.DrawMesh(Tuft, at, blossom ? pink ??= Leafage(Kind.Blossom) : green ??= Leafage(Kind.Leaf), 0, 0);
            }
            Graphics.ExecuteCommandBuffer(cmd);
            cmd.Release();

            bake.SetTexture("_MapInfo", info);
            bake.SetFloat("_MapStep", 0.5f / perMetre);
            bake.SetVector("_MapRelief", room ? new Vector4(0.06f, 0.05f, 0.10f, 0.22f) : new Vector4(0.5f, 0.35f, 0.9f, 1.7f));
            foreach (var (rt, tones) in new[] { (night, Night), (paper, Paper) })
            {
                bake.SetVectorArray("_MapTone", Tones(tones));
                bake.SetColor("_MapBare", tones[0]);
                bake.SetColor("_MapInk", rt == night ? new Color(0.03f, 0.035f, 0.05f, 1f) : new Color(0.047f, 0.047f, 0.063f, 0.92f));
                bake.SetColor("_MapShadow", rt == night ? new Color(0.52f, 0.54f, 0.62f) : new Color(0.72f, 0.74f, 0.84f));
                Graphics.Blit(color, done, bake, 1);
                // 中间那块（去掉多画的一圈）缩一半贴进成品。
                var before = RenderTexture.active;
                RenderTexture.active = rt;
                GL.PushMatrix();
                GL.LoadPixelMatrix(0f, rt.width, 0f, rt.height);
                var to = new Rect((tile.x - Area.x) * perMetre, (tile.y - Area.y) * perMetre, tile.width * perMetre, tile.height * perMetre);
                var from = new Rect(margin / view.width, margin / view.height, tile.width / view.width, tile.height / view.height);
                Graphics.DrawTexture(new Rect(to.x, to.yMax, to.width, -to.height), done, from, 0, 0, 0, 0);
                GL.PopMatrix();
                RenderTexture.active = before;
            }
            RenderTexture.ReleaseTemporary(color);
            RenderTexture.ReleaseTemporary(info);
            RenderTexture.ReleaseTemporary(done);
        }

        static Vector4[] Tones(Color[] table)
        {
            var v = new Vector4[12];
            for (var i = 0; i < v.Length; i++) v[i] = table[i];
            return v;
        }

        Material Leafage(Kind kind)
        {
            var m = new Material(bake) { mainTexture = Texture2D.whiteTexture };
            m.SetFloat("_Class", (float)kind);
            return m;
        }

        // 场景里的材质换成只剩贴图、颜色和种类的一份。
        Material Flat(Material from)
        {
            if (flat.TryGetValue(from, out var m)) return m;
            m = new Material(bake);
            if (from.HasProperty("_MainTex") && from.mainTexture != null)
            {
                m.mainTexture = from.mainTexture;
                m.mainTextureScale = from.mainTextureScale;
                m.mainTextureOffset = from.mainTextureOffset;
            }
            var color = from.HasProperty("_Color") ? from.color : Color.white;
            m.color = color;
            var kind = Sort(from, color);
            m.SetFloat("_Class", (float)kind);
            m.SetFloat("_Holes", from.HasProperty("_Kind") && Mathf.Approximately(from.GetFloat("_Kind"), 5f) ? 1f : 0f);
            flat[from] = m;
            return m;
        }

        // 这份材质在地图上算哪一种：看着色器、materials.json 的 kind（_Kind）和名字。
        static Kind Sort(Material m, Color color)
        {
            var name = m.name.ToLowerInvariant();
            bool Has(params string[] words)
            {
                foreach (var w in words)
                    if (name.Contains(w)) return true;
                return false;
            }
            Color.RGBToHSV(color, out var hue, out var sat, out _);
            var greenish = sat > 0.12f && hue > 0.18f && hue < 0.46f;
            var pinkish = sat > 0.06f && (hue > 0.86f || hue < 0.03f);
            if (m.shader.name.EndsWith("Water", StringComparison.Ordinal) || Has("water", "river", "pond")) return Kind.Water;
            if (m.shader.name.EndsWith("Glass", StringComparison.Ordinal)) return Kind.Glass;
            var kind = m.HasProperty("_Kind") ? Mathf.RoundToInt(m.GetFloat("_Kind")) : 0;
            if (Has("sakura", "blossom", "petal")) return Kind.Blossom;
            if (kind == 5) return Has("fence", "net", "rail", "wire") ? Kind.Solid : pinkish ? Kind.Blossom : Kind.Leaf;
            if (Has("grass", "lawn", "turf", "moss", "field", "hill", "leaf", "hedge")) return Kind.Grass;
            if (Has("asphalt", "road", "track")) return Kind.Road;
            if (Has("sand", "soil", "dirt", "gravel", "earth")) return Kind.Sand;
            if (Has("deck", "wood", "plank", "bridge")) return kind == 1 ? Kind.Wood : Kind.Solid;
            if (kind == 1) return greenish ? Kind.Grass : Kind.Paving;
            return Kind.Solid;
        }

        // 顺序同 Kind；a 是留几分自己的颜色。
        static readonly Color[] Night =
        {
            Tone("#15171E", 0f), Tone("#474D5E", 0.05f), Tone("#5D6579", 0.03f), Tone("#26392F", 0.05f), Tone("#24568F", 0.05f), Tone("#7A8296", 0.10f),
            Tone("#35604B", 0f), Tone("#97627A", 0f), Tone("#5A7698", 0.05f), Tone("#A3ABBE", 0f), Tone("#6A5C50", 0.10f), Tone("#57524A", 0.08f),
        };

        static readonly Color[] Paper =
        {
            Tone("#DCDDD6", 0f), Tone("#ECECE4", 0.10f), Tone("#FFFFFC", 0.03f), Tone("#C9DFC6", 0.10f), Tone("#A6C9EE", 0.08f), Tone("#8B90A0", 0.30f),
            Tone("#9CC8A6", 0f), Tone("#F2BFD0", 0f), Tone("#BFD6EA", 0.10f), Tone("#2A2A33", 0f), Tone("#D8C3A5", 0.18f), Tone("#E4D8BF", 0.12f),
        };

        static Color Tone(string hex, float own) => Palette.Hex(hex).WithAlpha(own);

        // 从上面看的一团树冠，直径 1。
        static Mesh tuft;
        static Mesh Tuft
        {
            get
            {
                if (tuft != null) return tuft;
                const int Points = 22;
                var v = new Vector3[Points + 1];
                var n = new Vector3[Points + 1];
                var t = new int[Points * 3];
                v[0] = new Vector3(0f, 0.22f, 0f);
                n[0] = Vector3.up;
                for (var i = 0; i < Points; i++)
                {
                    var a = i * Mathf.PI * 2f / Points;
                    var r = 0.5f * (i % 2 == 0 ? 1f : 0.88f) * (0.94f + 0.06f * Mathf.Sin(i * 2.4f));
                    v[i + 1] = new Vector3(Mathf.Cos(a) * r, 0f, Mathf.Sin(a) * r);
                    n[i + 1] = Vector3.up;
                    t[i * 3] = 0;
                    t[i * 3 + 1] = (i + 1) % Points + 1;
                    t[i * 3 + 2] = i + 1;
                }
                tuft = new Mesh { name = "Map Tuft", vertices = v, normals = n, triangles = t, hideFlags = HideFlags.DontUnloadUnusedAsset };
                return tuft;
            }
        }

        public void Dispose()
        {
            foreach (var m in flat.Values) UnityEngine.Object.Destroy(m);
            flat.Clear();
            if (pink != null) UnityEngine.Object.Destroy(pink);
            if (green != null) UnityEngine.Object.Destroy(green);
            night.Release();
            paper.Release();
            UnityEngine.Object.Destroy(night);
            UnityEngine.Object.Destroy(paper);
        }
    }
}
