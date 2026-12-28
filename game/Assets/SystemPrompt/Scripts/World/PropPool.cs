using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

namespace SystemPrompt.World
{
    // catalog.json 的一项：道具、花木、车、任务道具、装备、噪声体……
    public sealed class PropDef
    {
        public string Id, Folder;                // Resources/World/<Folder>/<Id>.fbx
        public Vector3 Size;                     // 宽、高、深
        public string Collider;                  // box cylinder boxes none
        public (Vector3 At, Vector3 Size, float Yaw)[] Boxes;              // Collider 是 boxes 的：一间有门洞的屋子、一块盒子包不住的东西
        public float Trunk;                      // 树干半径，没写是 0
        public (Vector3 Pos, float Yaw)[] Sits;  // 相对道具：坐面高度，坐着面朝的方向
        public Lamp[] Lamps;                     // 相对道具
        public Color[] Paints;                   // 车漆可换的颜色（材质 M_paint）
        public (string Name, string[] Looks)[] Variants;   // 动物的毛色：每一套的材质名都按同一个次序，头一套是模型自带的
        public (Vector3 At, Vector3 Boy, Quaternion Turn)? Palm;           // 平放在摊开的右手上：相对掌心挂点，手大的另有一个位置
        public Json Raw;                         // 这一项的原文，别的字段（pace…）自己取
    }

    // 全部 catalog.json，第一次用到时读。
    public static class Catalog
    {
        static readonly string[] Folders = { "street_props", "plants", "vehicles", "quest_items", "shop_goods", "gear", "noise_bodies", "animals", "hand_study", "hand_play", "hand_work", "hand_story", "campus_rooms" };

        static Dictionary<string, PropDef> all;

        internal static bool Has(string folder) => Array.IndexOf(Folders, folder) >= 0;

        // 没有是 null。
        public static PropDef Find(string id)
        {
            Read();
            return id != null && all.TryGetValue(id, out var def) ? def : null;
        }

        public static IEnumerable<PropDef> In(string folder)
        {
            Read();
            foreach (var def in all.Values) if (def.Folder == folder) yield return def;
        }

        static void Read()
        {
            if (all != null) return;
            all = new Dictionary<string, PropDef>();
            foreach (var folder in Folders)
            {
                var path = LayoutReader.Root + folder + "/catalog";
                var file = Resources.Load<TextAsset>(path);
                if (file == null)
                {
                    Debug.LogError($"找不到道具目录 Resources/{path}.json");
                    continue;
                }
                try
                {
                    foreach (var j in Json.Parse(file.text, path + ".json"))
                        if (all.TryGetValue(j.Key, out var other)) Debug.LogError($"道具 {j.Key} 在 {other.Folder} 和 {folder} 的 catalog.json 里都有，用前一个");
                        else all[j.Key] = Read(folder, j);
                }
                catch (FormatException e) { Debug.LogError("道具目录读不懂：" + e.Message); }
            }
        }

        static PropDef Read(string folder, Json j)
        {
            var def = new PropDef
            {
                Id = j.Key, Folder = folder, Raw = j, Size = Vector(j["size"], Vector3.one), Collider = j["collider"].String("none"), Trunk = j["trunk"].Float(),
                Sits = new (Vector3, float)[j["sits"].Count], Lamps = new Lamp[j["lamps"].Count], Paints = new Color[j["paints"].Count], Variants = new (string, string[])[j["variants"].Count],
            };
            if (def.Collider == "boxes")
            {
                var n = 0;
                def.Boxes = new (Vector3, Vector3, float)[j["boxes"].Count];
                foreach (var b in j["boxes"]) def.Boxes[n++] = (Vector(b["center"], Vector3.zero), Vector(b["size"], Vector3.one), b["yaw"].Float());
            }
            else if (def.Collider != "box" && def.Collider != "cylinder" && def.Collider != "none")
            {
                Debug.LogError($"道具目录数据错误 {j["collider"].Where}：没有「{def.Collider}」这种碰撞体，当成 none");
                def.Collider = "none";
            }
            if (j["palm"] is { Exists: true } palm)
            {
                var at = Vector(palm["at"], Vector3.zero);
                def.Palm = (at, palm["at_boy"].Exists ? Vector(palm["at_boy"], at) : at, Quaternion.Euler(Vector(palm["turn"], Vector3.zero)));
            }
            var i = 0;
            foreach (var s in j["sits"]) def.Sits[i++] = (Vector(s["pos"], Vector3.zero), s["yaw"].Float());
            i = 0;
            foreach (var l in j["lamps"]) def.Lamps[i++] = new Lamp { Pos = Vector(l["pos"], Vector3.zero), Color = LayoutReader.Colour(l["color"], new Color(1f, 0.85f, 0.63f)), Range = l["range"].Float(7f), Kind = l["kind"].String("street") };
            i = 0;
            foreach (var c in j["paints"]) def.Paints[i++] = LayoutReader.Colour(c, Color.white);
            i = 0;
            foreach (var v in j["variants"])
            {
                var looks = new string[v.Count];
                for (var k = 0; k < looks.Length; k++) looks[k] = v[k].String();
                def.Variants[i++] = (v.Key, looks);
                if (looks.Length != def.Variants[0].Looks.Length) Debug.LogError($"道具目录数据错误 {v.Where}：有 {looks.Length} 种材质，头一套是 {def.Variants[0].Looks.Length} 种");
            }
            return def;
        }

        static Vector3 Vector(Json j, Vector3 fallback)
        {
            if (j.Count == 3) return new Vector3(j[0].Float(), j[1].Float(), j[2].Float());
            Debug.LogError($"道具目录数据错误 {j.Where}：该是三个数");
            return fallback;
        }
    }

    // 单独一件能动能换的实物：掉落物、宝箱、信标、车、动物。成片重复的摆设走布局的 props，由 PropPool 画。
    public sealed class PropObject : IDisposable
    {
        public PropDef Def { get; }
        public Transform Root { get; }
        public IReadOnlyDictionary<string, Transform> Parts => parts;            // A_lid、A_wheel_fl……
        readonly Dictionary<string, Transform> parts = new Dictionary<string, Transform>();
        readonly List<(Renderer Look, string[] Slots)> looks = new List<(Renderer, string[])>();
        readonly LookBook book;
        bool disposed;

        PropObject(PropDef def, GameObject made, LookBook book, float scale, bool collide)
        {
            Def = def;
            this.book = book;
            Root = made.transform;
            made.name = def.Id;
            foreach (var t in made.GetComponentsInChildren<Transform>(true))
                if (t.name.StartsWith("A_", StringComparison.Ordinal)) parts[t.name] = t;
            foreach (var r in made.GetComponentsInChildren<Renderer>(true))
            {
                looks.Add((r, Array.ConvertAll(r.sharedMaterials, m => m == null ? "" : m.name)));
                book.Dress(r);
            }
            if (collide || def.Collider == "boxes") PropPool.Harden(made, def, 1f);     // boxes 是照着踩得上去的面一块块摆的，剧本临时摆出来的也算数
            Root.localScale = Vector3.one * scale;
        }

        // 这一件的材质，只读：同种的共用。身上没有的从同一套模型的材质表里取（车的远景简模有自己的内饰材质），表里也没有是 null。
        public Material Look(string material)
        {
            foreach (var (r, slots) in looks)
                if (r != null && Array.IndexOf(slots, material) is >= 0 and var i) return r.sharedMaterials[i];
            return book.Has(material) ? book.Of(material) : null;
        }

        // 只给这一件换颜色（车漆 M_paint 配 Def.Paints）。同样颜色的几件共用一份材质，照样能合批。
        public void Paint(string material, Color color) => Change(material, () => book.Of(material, color));

        // 只给这一件换毛色，name 是 Def.Variants 里的一套。
        public void Variant(string name)
        {
            var at = Array.FindIndex(Def.Variants, v => v.Name == name);
            if (at < 0)
            {
                Debug.LogError($"{Def.Id} 没有「{name}」这种毛色");
                return;
            }
            string[] own = Def.Variants[0].Looks, picked = Def.Variants[at].Looks;
            for (var i = 0; i < own.Length && i < picked.Length; i++)
            {
                var look = picked[i];
                Change(own[i], () => book.Of(look));
            }
        }

        void Change(string material, Func<Material> to)
        {
            Material look = null;
            foreach (var (r, slots) in looks)
            {
                if (r == null || Array.IndexOf(slots, material) < 0) continue;
                var now = r.sharedMaterials;
                for (var i = 0; i < slots.Length; i++)
                    if (slots[i] == material) now[i] = look ??= to();
                r.sharedMaterials = now;
            }
        }

        public void Dispose()
        {
            if (disposed) return;
            disposed = true;
            book.Drop();
            if (Root != null) Object.Destroy(Root.gameObject);
        }

        // 造一件，正面（+z）朝 yaw。collide：按 catalog 加碰撞体。找不到 id 报错并返回 null。
        // Make 用到的模型第一次要读盘，会停一下；MakeAsync 不停。
        public static PropObject Make(string id, Transform parent, Vector3 local, float yaw, float scale = 1f, bool collide = false)
        {
            var def = Known(id);
            if (def == null) return null;
            var prefab = Resources.Load<GameObject>(PathOf(def));
            if (prefab == null) return Lost(def);
            return new PropObject(def, Put(Object.Instantiate(prefab, parent), local, yaw), LookBook.TakeNow(def.Folder), scale, collide);
        }

        public static async Awaitable<PropObject> MakeAsync(string id, Transform parent, Vector3 local, float yaw, float scale = 1f, bool collide = false)
        {
            var def = Known(id);
            if (def == null) return null;
            var load = Resources.LoadAsync<GameObject>(PathOf(def));
            var book = await LookBook.Take(def.Folder);
            await Awaitable.FromAsyncOperation(load);
            // 等的时候放它的地方可能已经没了。
            if (load.asset is not GameObject prefab || parent == null)
            {
                book.Drop();
                return parent == null ? null : Lost(def);
            }
            return new PropObject(def, Put(Object.Instantiate(prefab, parent), local, yaw), book, scale, collide);
        }

        static GameObject Put(GameObject made, Vector3 local, float yaw)
        {
            made.transform.SetLocalPositionAndRotation(local, Quaternion.Euler(0f, yaw, 0f));
            return made;
        }

        static string PathOf(PropDef def) => LayoutReader.Root + def.Folder + "/" + def.Id;

        static PropDef Known(string id)
        {
            var def = Catalog.Find(id);
            if (def == null) Debug.LogError($"没有道具「{id}」：不在任何一份 catalog.json 里");
            return def;
        }

        static PropObject Lost(PropDef def)
        {
            Debug.LogError($"找不到道具模型 Resources/{PathOf(def)}.fbx");
            return null;
        }
    }

    // 布局里成片的道具：每种一套网格，GPU instancing 一次画一批，按 48 米格子剔除，近处原模型、远处 _far，碰撞体照 catalog。
    // 由 PlaceAssets 建、每帧画；别的模块一般用不到。
    public sealed class PropPool : IDisposable
    {
        const int WorldLayer = 8;
        const float Cell = 48f;
        const float ShadowReach = 90f;           // 和 WorldSky 的阴影距离一样：再远的不投影
        const int Batch = 1000;                  // 一次最多交多少份

        // 画一种道具的一个子网格。
        struct Piece
        {
            public Mesh Mesh;
            public int Sub;
            public Material Look;
            public Matrix4x4 At;                 // 在道具里的位置，多半就是原点
            public bool Moved, Casts;
        }

        // 一批：同一种道具里该画成一样的几份，每帧重填。
        sealed class Heap
        {
            public Matrix4x4[] At = new Matrix4x4[32];
            public int Count;
            public Bounds Box;

            public void Add(Patch p)
            {
                Grow(p.At.Length, p.Box);
                Array.Copy(p.At, 0, At, Count, p.At.Length);
                Count += p.At.Length;
            }

            public void Add(Patch p, int i)
            {
                Grow(1, p.Box);
                At[Count++] = p.At[i];
            }

            void Grow(int by, Bounds box)
            {
                if (Count == 0) Box = box;
                else Box.Encapsulate(box);
                if (Count + by > At.Length) Array.Resize(ref At, Mathf.Max(At.Length * 2, Count + by));
            }
        }

        enum Use { Near, NearHidden, Far, FarHidden, Distant }      // Hidden：不在画面里，影子可能在；Distant：远到没有影子

        sealed class Kind
        {
            public PropDef Def;
            public Piece[] Near, Far;
            public Bounds Box;
            public float Swap, Gone;             // 多远换 _far、多远不画了
            public readonly Heap[] Heaps = { new Heap(), new Heap(), new Heap(), new Heap(), new Heap() };
        }

        // 一种道具在一个格子里的那几份。
        sealed class Patch
        {
            public Kind Kind;
            public Matrix4x4[] At;
            public Vector3[] Pos;
            public Bounds Box;
            public float Radius;
        }

        readonly Dictionary<string, Kind> kinds = new Dictionary<string, Kind>();
        readonly List<Patch> patches = new List<Patch>();
        readonly Dictionary<string, LookBook> books = new Dictionary<string, LookBook>();
        readonly Plane[] frustum = new Plane[6];
        Matrix4x4[] scratch = new Matrix4x4[64];

        public int Count { get; private set; }   // 一共摆了多少件
        public int Drawn { get; private set; }   // 上一帧画了多少件、交了几批，看性能用
        public int Batches { get; private set; }

        // ---------------------------------------------------------------- 建

        internal static async Awaitable<PropPool> Make(IReadOnlyList<Layout> layouts, Transform solid, Func<bool> gone)
        {
            var pool = new PropPool();
            var places = new Dictionary<PropDef, List<PropPlace>>();
            foreach (var l in layouts)
            {
                var missing = new Dictionary<string, int>();
                foreach (var p in l.Props)
                {
                    var def = Catalog.Find(p.Id);
                    if (def == null)
                    {
                        missing[p.Id] = missing.TryGetValue(p.Id, out var n) ? n + 1 : 1;
                        continue;
                    }
                    if (!places.TryGetValue(def, out var list)) places[def] = list = new List<PropPlace>();
                    list.Add(p);
                    Furnish(l, p, def);
                }
                foreach (var m in missing) Debug.LogError($"{l.Key} 的布局里摆了 {m.Value} 件「{m.Key}」，哪份 catalog.json 里都没有");
            }

            var loads = new List<(PropDef Def, ResourceRequest Near, ResourceRequest Far)>();
            foreach (var def in places.Keys)
            {
                var path = LayoutReader.Root + def.Folder + "/" + def.Id;
                loads.Add((def, Resources.LoadAsync<GameObject>(path), Resources.LoadAsync<GameObject>(path + "_far")));
            }
            foreach (var (def, near, far) in loads)
            {
                if (!pool.books.TryGetValue(def.Folder, out var book)) pool.books[def.Folder] = book = await LookBook.Take(def.Folder);
                await Awaitable.FromAsyncOperation(near);
                await Awaitable.FromAsyncOperation(far);
                if (gone()) return pool;
                if (near.asset is not GameObject model)
                {
                    Debug.LogError($"找不到道具模型 Resources/{LayoutReader.Root}{def.Folder}/{def.Id}.fbx");
                    continue;
                }
                var kind = new Kind { Def = def, Near = Pieces(model, book, out var box), Far = far.asset is GameObject plain ? Pieces(plain, book, out _) : null };
                kind.Box = box;
                // 多远看不出差别、多远小得看不见，都按大小算。
                var size = Mathf.Max(def.Size.x, def.Size.y, def.Size.z);
                kind.Swap = kind.Far != null ? Mathf.Clamp(size * 9f, 28f, 75f) : float.MaxValue;
                kind.Gone = kind.Far != null ? Mathf.Clamp(size * 110f, 90f, 650f) : Mathf.Clamp(size * 65f, 45f, 220f);
                pool.kinds[def.Id] = kind;
                pool.Scatter(kind, places[def]);
            }

            // 碰撞体一件一个小物体，几千件分几帧放。
            var holder = new GameObject("Props").transform;
            holder.SetParent(solid, false);
            var done = 0;
            foreach (var (def, list) in places)
            {
                if (def.Collider == "none") continue;
                foreach (var p in list)
                {
                    var go = new GameObject(def.Id) { layer = WorldLayer };
                    go.transform.SetParent(holder, false);
                    go.transform.SetLocalPositionAndRotation(p.Pos, Quaternion.Euler(0f, p.Yaw, 0f));
                    Harden(go, def, p.Scale);
                    if (++done % 400 != 0) continue;
                    await Awaitable.NextFrameAsync();
                    if (gone()) return pool;
                }
            }
            return pool;
        }

        // 道具自带的座位和灯并进布局，和场景自己的一样用。
        static void Furnish(Layout l, PropPlace p, PropDef def)
        {
            var turn = Quaternion.Euler(0f, p.Yaw, 0f);
            for (var i = 0; i < def.Sits.Length; i++)
                l.Spots.Add(new Spot { Id = $"{p.Id}_{p.Pos.x:0}_{p.Pos.z:0}_{i}", Kind = "sit", Name = "", Pos = p.Pos + turn * (def.Sits[i].Pos * p.Scale), Yaw = Mathf.Repeat(p.Yaw + def.Sits[i].Yaw, 360f), Area = l.Key });
            l.Lamps.AddRange(Lit(p, def));
        }

        // 这样摆着的时候，它自带的灯在哪。
        public static Lamp[] Lit(PropPlace p, PropDef def)
        {
            if (p.Dark) return Array.Empty<Lamp>();
            var turn = Quaternion.Euler(0f, p.Yaw, 0f);
            return Array.ConvertAll(def.Lamps, l => new Lamp { Pos = p.Pos + turn * (l.Pos * p.Scale), Color = l.Color, Range = l.Range * p.Scale, Kind = l.Kind });
        }

        static Piece[] Pieces(GameObject model, LookBook book, out Bounds box)
        {
            var list = new List<Piece>();
            box = default;
            var any = false;
            foreach (var f in model.GetComponentsInChildren<MeshFilter>(true))
            {
                if (f.sharedMesh == null || !f.TryGetComponent<MeshRenderer>(out var r)) continue;
                var at = model.transform.worldToLocalMatrix * f.transform.localToWorldMatrix;
                var own = Around(at, f.sharedMesh.bounds);
                if (any) box.Encapsulate(own);
                else box = own;
                any = true;
                var slots = r.sharedMaterials;
                for (var i = 0; i < f.sharedMesh.subMeshCount && i < slots.Length; i++)
                {
                    if (slots[i] == null) continue;
                    var look = book.Of(slots[i].name);
                    if (look != null) list.Add(new Piece { Mesh = f.sharedMesh, Sub = i, Look = look, At = at, Moved = !at.isIdentity, Casts = look.renderQueue < (int)RenderQueue.Transparent - 200 });
                }
            }
            return list.ToArray();
        }

        static Bounds Around(Matrix4x4 at, Bounds b)
        {
            var e = b.extents;
            Vector3 x = at.MultiplyVector(new Vector3(e.x, 0f, 0f)), y = at.MultiplyVector(new Vector3(0f, e.y, 0f)), z = at.MultiplyVector(new Vector3(0f, 0f, e.z));
            var reach = new Vector3(Mathf.Abs(x.x) + Mathf.Abs(y.x) + Mathf.Abs(z.x), Mathf.Abs(x.y) + Mathf.Abs(y.y) + Mathf.Abs(z.y), Mathf.Abs(x.z) + Mathf.Abs(y.z) + Mathf.Abs(z.z));
            return new Bounds(at.MultiplyPoint3x4(b.center), reach * 2f);
        }

        void Scatter(Kind kind, List<PropPlace> all)
        {
            var cells = new Dictionary<Vector2Int, List<PropPlace>>();
            foreach (var p in all)
            {
                var c = new Vector2Int(Mathf.FloorToInt(p.Pos.x / Cell), Mathf.FloorToInt(p.Pos.z / Cell));
                if (!cells.TryGetValue(c, out var list)) cells[c] = list = new List<PropPlace>();
                list.Add(p);
            }
            foreach (var list in cells.Values)
            {
                var patch = new Patch { Kind = kind, At = new Matrix4x4[list.Count], Pos = new Vector3[list.Count] };
                for (var i = 0; i < list.Count; i++)
                {
                    var p = list[i];
                    patch.At[i] = Matrix4x4.TRS(p.Pos, Quaternion.Euler(0f, p.Yaw, 0f), Vector3.one * p.Scale);
                    patch.Pos[i] = p.Pos;
                    var box = Around(patch.At[i], kind.Box);
                    if (i == 0) patch.Box = box;
                    else patch.Box.Encapsulate(box);
                }
                patch.Box.Expand(0.6f);          // 树叶会随风摆出去一点
                patch.Radius = patch.Box.extents.magnitude;
                patches.Add(patch);
            }
            Count += all.Count;
        }

        // 按 catalog 给一件道具加碰撞体。圆柱用胶囊，往地下多伸一截，免得底下的圆头把人垫起来。
        internal static void Harden(GameObject go, PropDef def, float scale)
        {
            var size = def.Size * scale;
            if (def.Collider == "box")
            {
                var box = go.AddComponent<BoxCollider>();
                box.size = size;
                box.center = Vector3.up * (size.y / 2f);
                go.layer = WorldLayer;
                return;
            }
            if (def.Collider == "boxes")
            {
                foreach (var (at, wide, yaw) in def.Boxes)
                {
                    var part = new GameObject(def.Id) { layer = WorldLayer };
                    part.transform.SetParent(go.transform, false);
                    part.transform.SetLocalPositionAndRotation(at * scale, Quaternion.Euler(0f, yaw, 0f));
                    part.AddComponent<BoxCollider>().size = wide * scale;
                }
                return;
            }
            if (def.Collider != "cylinder") return;
            var pole = go.AddComponent<CapsuleCollider>();
            pole.radius = def.Trunk > 0f ? def.Trunk * scale : Mathf.Min(size.x, size.z) / 2f;
            pole.height = size.y + pole.radius;
            pole.center = Vector3.up * ((size.y - pole.radius) / 2f);
            go.layer = WorldLayer;
        }

        // ---------------------------------------------------------------- 画

        internal void Draw(Camera camera)
        {
            GeometryUtility.CalculateFrustumPlanes(camera, frustum);
            var eye = camera.transform.position;
            foreach (var kind in kinds.Values)
                foreach (var h in kind.Heaps) h.Count = 0;
            foreach (var p in patches)
            {
                var kind = p.Kind;
                var away = Mathf.Sqrt(p.Box.SqrDistance(eye));
                if (away > kind.Gone) continue;
                var seen = GeometryUtility.TestPlanesAABB(frustum, p.Box);
                if (!seen && away > ShadowReach) continue;
                Heap near = kind.Heaps[(int)(seen ? Use.Near : Use.NearHidden)], far = kind.Heaps[(int)(!seen ? Use.FarHidden : away > ShadowReach ? Use.Distant : Use.Far)];
                if (away > kind.Swap) far.Add(p);
                else if (Vector3.Distance(p.Box.center, eye) + p.Radius < kind.Swap) near.Add(p);
                else
                    for (var i = 0; i < p.At.Length; i++)
                        ((p.Pos[i] - eye).sqrMagnitude < kind.Swap * kind.Swap ? near : far).Add(p, i);
            }
            Drawn = Batches = 0;
            foreach (var kind in kinds.Values)
            {
                Send(camera, kind, Use.Near, kind.Near, ShadowCastingMode.On);
                Send(camera, kind, Use.NearHidden, kind.Near, ShadowCastingMode.ShadowsOnly);
                Send(camera, kind, Use.Far, kind.Far, ShadowCastingMode.On);
                Send(camera, kind, Use.FarHidden, kind.Far, ShadowCastingMode.ShadowsOnly);
                Send(camera, kind, Use.Distant, kind.Far ?? kind.Near, ShadowCastingMode.Off);
            }
        }

        void Send(Camera camera, Kind kind, Use use, Piece[] pieces, ShadowCastingMode shadows)
        {
            var heap = kind.Heaps[(int)use];
            if (heap.Count == 0 || pieces == null) return;
            // 脚边的草和小东西不投影，影子只有几个像素。
            if (kind.Def.Size.y < 0.4f)
            {
                if (shadows == ShadowCastingMode.ShadowsOnly) return;
                shadows = ShadowCastingMode.Off;
            }
            if (shadows != ShadowCastingMode.ShadowsOnly) Drawn += heap.Count;
            foreach (var piece in pieces)
            {
                if (!piece.Casts && shadows == ShadowCastingMode.ShadowsOnly) continue;
                var at = heap.At;
                if (piece.Moved)
                {
                    if (scratch.Length < heap.Count) scratch = new Matrix4x4[heap.At.Length];
                    for (var i = 0; i < heap.Count; i++) scratch[i] = heap.At[i] * piece.At;
                    at = scratch;
                }
                var how = new RenderParams(piece.Look)
                {
                    camera = camera, worldBounds = heap.Box, shadowCastingMode = piece.Casts ? shadows : ShadowCastingMode.Off, receiveShadows = true,
                    lightProbeUsage = LightProbeUsage.Off, reflectionProbeUsage = ReflectionProbeUsage.Off, motionVectorMode = MotionVectorGenerationMode.ForceNoMotion,
                };
                for (var from = 0; from < heap.Count; from += Batch)
                {
                    Graphics.RenderMeshInstanced(how, piece.Mesh, piece.Sub, at, Mathf.Min(Batch, heap.Count - from), from);
                    Batches++;
                }
            }
        }

        public void Dispose()
        {
            foreach (var book in books.Values) book.Drop();
            books.Clear();
            kinds.Clear();
            patches.Clear();
        }
    }
}
