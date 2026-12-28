using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

namespace SystemPrompt.World
{
    // 一个场所的全部资产：模型、碰撞、布局、道具。OpenWorld 每个场所开一个：
    //   var set = await PlaceAssets.Open(place, parent, near);   回来就能走了：碰撞全在；城市有道路、远景、各街区的简模和
    //                                                            near 所在街区的正式模型，其余街区在后台按远近接着装
    //   set.Layouts                 读好的布局，坐标是场所里的；道具自带的座位和灯已经并进 Spots（kind=sit）和 Lamps
    //   set.Step(camera)            每帧，相机摆好之后：简模和正式模型的切换、画道具
    //   set.Shown = false / true    进室内、进战斗时连碰撞一起藏起来，不卸载，后台装载照常
    //   set.Dispose()               不要了
    public sealed class PlaceAssets : IDisposable
    {
        const int WorldLayer = 8;                // 和 OpenWorld.WorldLayer 一样：静态碰撞
        const float FarFrom = 170f, FarSlack = 12f;   // 离街区多远换成简模；来回踩线时不换
        const float Quietly = 2f, Hurried = 12f;      // 后台、转场盖着时每帧最多花多少毫秒把物体放进场景

        public PlaceDef Place { get; }
        public Transform Root { get; }
        public IReadOnlyList<Layout> Layouts => layouts;
        public IReadOnlyList<WorldPiece> Pieces => pieces;
        public IReadOnlyList<MovingPart> Movers => movers;       // 街区后装好的，活动件到那时才加进来（PieceReady 之后）
        public PropPool Props { get; private set; }
        public Renderer Ceiling { get; private set; }            // 室内的天花板，相机太近时藏掉；没有是 null
        public bool Complete { get; private set; }               // 全部正式模型都装完了
        public event Action<WorldPiece> PieceReady;              // 一件正式模型装好了

        readonly List<Layout> layouts = new List<Layout>();
        readonly List<WorldPiece> pieces = new List<WorldPiece>();
        readonly List<MovingPart> movers = new List<MovingPart>();
        readonly Transform solid, bench;         // 全部碰撞体；bench 关着，刚复制出来的东西在里面换好材质再拿出去
        readonly List<(string Path, ResourceRequest Load)> taken = new List<(string, ResourceRequest)>();
        static readonly Dictionary<string, int> held = new Dictionary<string, int>();   // 每个模型文件现在几处在用
        Vector3 eye;
        bool disposed, shown = true;

        bool Gone => disposed || Root == null;

        PlaceAssets(PlaceDef place, Transform parent)
        {
            Place = place;
            Root = Child(parent, "Assets");
            solid = Child(Root, "Solid");
            bench = Child(Root, "Bench");
            bench.gameObject.SetActive(false);
        }

        static Transform Child(Transform parent, string name)
        {
            var t = new GameObject(name).transform;
            t.SetParent(parent, false);
            return t;
        }

        // ---------------------------------------------------------------- 打开

        public static async Awaitable<PlaceAssets> Open(PlaceDef place, Transform parent, Vector3 near)
        {
            var set = new PlaceAssets(place, parent) { eye = near };
            Hurry();
            try { await set.Build(near); }
            finally { Slow(); }
            if (!set.Gone && !set.Complete) set.Rest().Forget();
            return set;
        }

        // 场景不是这边装的（缓存海）：布局只有剧情的站位和机位，碰撞体由 harden 往里放。
        public static async Awaitable<PlaceAssets> Stage(PlaceDef place, Transform parent, Action<Transform> harden)
        {
            var set = new PlaceAssets(place, parent);
            if (LayoutReader.Stage(place.Id) is Layout l) set.layouts.Add(l);
            harden(set.solid);
            set.Props = await PropPool.Make(set.layouts, set.solid, () => set.Gone);
            if (set.Gone) set.Props?.Dispose();
            else set.Complete = true;
            return set;
        }

        static int opening;                      // 正在打开的有几处，全开完了才慢下来
        static (ThreadPriority Read, int Upload) usual;

        static void Hurry()
        {
            if (opening++ > 0) return;
            usual = (Application.backgroundLoadingPriority, QualitySettings.asyncUploadTimeSlice);
            Application.backgroundLoadingPriority = ThreadPriority.Normal;      // 每帧最多 10 毫秒：盖着的转场还在动
            QualitySettings.asyncUploadTimeSlice = 8;
            AsyncInstantiateOperation.SetIntegrationTimeMS(Hurried);
        }

        static void Slow()
        {
            if (--opening > 0) return;
            (Application.backgroundLoadingPriority, QualitySettings.asyncUploadTimeSlice) = usual;
            AsyncInstantiateOperation.SetIntegrationTimeMS(Quietly);
        }

        async Awaitable Build(Vector3 near)
        {
            if (Place.Kind == PlaceKind.City)
            {
                Add(Places.Roads, Places.Roads, Vector3.zero, null);
                foreach (var d in Places.ByDistance(near)) Add(d.Key, d.Key, d.Centre, d);
                Add(Places.CityEdge, Places.CityEdge, Vector3.zero, null);
            }
            else Add(Place.Folder, Place.File, Vector3.zero, null);

            // 读盘全部一起排队，下面再一件件等。
            var solids = pieces.ConvertAll(p => Asset(p, "_col"));
            var fars = pieces.ConvertAll(p => p.District != null ? Asset(p, "_far") : null);
            var reads = new List<Awaitable<Layout>>();
            foreach (var p in pieces)
                if (p.File != Places.CityEdge) reads.Add(LayoutReader.ReadAsync(p.Folder, Place.Kind == PlaceKind.City ? "layout" : Place.LayoutFile(), p.Origin, p.Area));
            var read = 0;
            foreach (var p in pieces)
            {
                if (p.File == Places.CityEdge) continue;
                p.Layout = await reads[read++];
                if (p.Layout != null) layouts.Add(p.Layout);
            }
            if (Gone) return;

            for (var i = 0; i < pieces.Count; i++)
            {
                await Awaitable.FromAsyncOperation(solids[i]);
                if (Gone) return;
                await Harden(pieces[i], solids[i].asset as GameObject);
                if (Gone) return;
            }

            // 道路、远景和脚下的街区直接上正式模型；其余街区先上简模。
            var here = Place.Kind == PlaceKind.City ? Places.DistrictAt(near).Key : Place.Id;
            foreach (var p in pieces)
            {
                if (p.District != null && p.Area != here) continue;
                await Furnish(p);
                if (Gone) return;
            }
            for (var i = 0; i < pieces.Count; i++)
            {
                if (fars[i] == null) continue;
                await Awaitable.FromAsyncOperation(fars[i]);
                if (Gone) return;
                await Outline(pieces[i], fars[i].asset as GameObject);
                if (Gone) return;
            }

            Props = await PropPool.Make(layouts, solid, () => Gone);
            if (Gone)
            {
                Props?.Dispose();
                return;
            }
            Complete = pieces.TrueForAll(p => p.Ready);
        }

        void Add(string folder, string file, Vector3 origin, DistrictDef district)
        {
            var area = district != null || Place.Kind == PlaceKind.City ? file : Place.Id;
            var root = Child(Root, area);
            root.localPosition = origin;
            pieces.Add(new WorldPiece { Area = area, Folder = folder, File = file, Origin = origin, District = district, Root = root });
        }

        // 其余街区：离镜头近的先装，一次一件。
        async Awaitable Rest()
        {
            while (!Gone)
            {
                WorldPiece next = null;
                var near = float.MaxValue;
                foreach (var p in pieces)
                {
                    if (p.Ready) continue;
                    var away = p.District != null ? Places.Away(p.District, eye) : 0f;
                    if (away >= near) continue;
                    near = away;
                    next = p;
                }
                if (next == null) break;
                try { await Furnish(next); }
                catch (Exception e)
                {
                    // 一件坏了不耽误别的街区。
                    Debug.LogException(e);
                    next.Ready = true;
                }
                await Awaitable.NextFrameAsync();
            }
            Complete = !Gone;
        }

        // ---------------------------------------------------------------- 一件

        static string PathOf(WorldPiece p, string kind) => LayoutReader.Root + p.Folder + "/" + p.File + kind;

        ResourceRequest Asset(WorldPiece p, string kind)
        {
            var path = PathOf(p, kind);
            held[path] = held.TryGetValue(path, out var n) ? n + 1 : 1;
            var load = Resources.LoadAsync<GameObject>(path);
            taken.Add((path, load));
            return load;
        }

        static void Lost(WorldPiece p, string kind) => Debug.LogError($"找不到模型 Resources/{PathOf(p, kind)}.fbx");

        // 碰撞体：网格先在后台线程烘好，挂上去就不卡。挡路的活动件（C_*）记下来，等模型来了跟着它动。
        async Awaitable Harden(WorldPiece p, GameObject prefab)
        {
            if (prefab == null)
            {
                Lost(p, "_col");
                return;
            }
            var filters = prefab.GetComponentsInChildren<MeshFilter>(true);
            var ids = new List<int>();
            foreach (var f in filters)
                if (f.sharedMesh != null) ids.Add(f.sharedMesh.GetInstanceID());
            await Awaitable.BackgroundThreadAsync();
            foreach (var id in ids) Physics.BakeMesh(id, false);
            await Awaitable.MainThreadAsync();
            if (Gone) return;
            var holder = Child(solid, p.Area);
            holder.localPosition = p.Origin;
            foreach (var f in filters)
            {
                if (f.sharedMesh == null) continue;
                var at = prefab.transform.worldToLocalMatrix * f.transform.localToWorldMatrix;
                var go = new GameObject(f.name) { layer = WorldLayer };
                go.transform.SetParent(holder, false);
                go.transform.SetLocalPositionAndRotation(at.GetPosition(), at.rotation);
                go.transform.localScale = at.lossyScale;
                var c = go.AddComponent<MeshCollider>();
                c.sharedMesh = f.sharedMesh;
                if (f.name != "C_static") p.blocks[f.name] = c;
            }
        }

        // 简模，正式模型来之前放在这件自己的根下面（地图照着它画），来了以后挪到一边，只在远处露面。
        async Awaitable Outline(WorldPiece p, GameObject prefab)
        {
            if (prefab == null)
            {
                Lost(p, "_far");
                return;
            }
            if (!await Borrow(p)) return;
            var model = await Copy(prefab, p);
            if (Gone) return;
            p.Far = model;
            model.name = "Far";
            model.GetComponentsInChildren(true, p.farLooks);
            model.SetParent(p.Ready ? Root : p.Root, false);
            if (p.Ready) model.localPosition = p.Origin;
            p.Swap(!p.Ready);
        }

        // 正式模型：换好材质，认出活动件，和挡路的碰撞体配上对。没有模型也算完，报过错了。
        async Awaitable Furnish(WorldPiece p)
        {
            var load = Asset(p, "");
            if (!await Borrow(p)) return;
            await Awaitable.FromAsyncOperation(load);
            if (Gone) return;
            var prefab = load.asset as GameObject;
            if (prefab == null) Lost(p, "");
            else
            {
                var model = await Copy(prefab, p);
                if (Gone) return;
                model.name = "Model";
                foreach (var t in model.GetComponentsInChildren<Transform>(true))
                {
                    if (t.name.StartsWith("A_", StringComparison.Ordinal)) p.parts[t.name] = t;
                    if (Place.Kind != PlaceKind.City && t.name == "Ceiling") Ceiling = t.GetComponent<Renderer>();
                }
                model.GetComponentsInChildren(true, p.looks);
                model.SetParent(p.Root, false);
                if (p.Layout != null)
                    foreach (var def in p.Layout.Movers) Hinge(p, def);
            }
            p.Ready = true;
            if (p.Far != null)
            {
                p.Far.SetParent(Root, false);
                p.Far.localPosition = p.Origin;
            }
            p.Swap(p.Far != null && Places.Away(p.District, eye) > FarFrom);
            PieceReady?.Invoke(p);
        }

        // 等材质和贴图；等的时候这个场所关了就还回去。
        async Awaitable<bool> Borrow(WorldPiece p)
        {
            if (p.book != null) return !Gone;
            var book = await LookBook.Take(p.Folder);
            if (Gone) book.Drop();
            else p.book = book;
            return !Gone;
        }

        // 复制一份放在关着的 bench 里，换好材质。
        async Awaitable<Transform> Copy(GameObject prefab, WorldPiece p)
        {
            var made = Object.InstantiateAsync(prefab, bench);
            await Awaitable.FromAsyncOperation(made);
            if (Gone)
            {
                // bench 没了，正在复制的那份多半也没做出来。
                if (made.Result != null)
                    foreach (var stray in made.Result) if (stray != null) Object.Destroy(stray);
                return null;
            }
            var model = made.Result[0].transform;
            foreach (var r in model.GetComponentsInChildren<MeshRenderer>(true)) p.book.Dress(r);
            return model;
        }

        void Hinge(WorldPiece p, Mover def)
        {
            if (!p.parts.TryGetValue(def.Object, out var t))
            {
                Debug.LogError($"{p.Area} 的布局里有活动件 {def.Object}，模型 Resources/{PathOf(p, "")}.fbx 里没有");
                return;
            }
            Collider block = null;
            foreach (var name in new[] { "C_" + def.Object, "C_" + def.Object.Substring(def.Object.StartsWith("A_", StringComparison.Ordinal) ? 2 : 0) })
                if (p.blocks.TryGetValue(name, out block)) break;
            if (block != null) block.transform.SetParent(t, true);
            movers.Add(new MovingPart(p, def, t, block));
        }

        // ---------------------------------------------------------------- 每帧

        public void Step(Camera camera)
        {
            if (Gone || !shown || camera == null) return;
            eye = camera.transform.position;
            foreach (var p in pieces)
            {
                if (p.Far == null || !p.Ready) continue;
                var away = Places.Away(p.District, eye);
                if (p.Distant ? away < FarFrom - FarSlack : away > FarFrom) p.Swap(!p.Distant);
            }
            Props?.Draw(camera);
        }

        public bool Shown
        {
            get => shown;
            set
            {
                shown = value;
                if (!Gone) Root.gameObject.SetActive(value);
            }
        }

        public WorldPiece Piece(string area) => pieces.Find(p => p.Area == area);

        // 这一点正底下的水面多高，没有水是 null。
        public float? WaterUnder(Vector3 at)
        {
            float? found = null;
            foreach (var p in pieces)
            {
                if (!p.Ready) continue;
                foreach (var w in p.Waters)
                    if (w.center.y < at.y && at.x > w.min.x && at.x < w.max.x && at.z > w.min.z && at.z < w.max.z && !(found > w.center.y)) found = w.center.y;
            }
            return found;
        }
        public MovingPart Mover(string name) => movers.Find(m => m.Def.Object == name);   // "A_闸门名"
        public Layout LayoutOf(string area) => layouts.Find(l => l.Key == area);

        public void Dispose()
        {
            if (disposed) return;
            disposed = true;
            Props?.Dispose();
            foreach (var p in pieces) p.book?.Drop();
            if (Root != null) Object.Destroy(Root.gameObject);
            Unload(taken).Forget();
        }

        // 一间房、一座迷宫的网格不留在内存里。不用 Resources.UnloadUnusedAssets：它看不见异步方法手里正拿着的东西，
        // 会把别处刚读进来的模型、刚造的 RenderTexture 一起收走。
        static async Awaitable Unload(List<(string Path, ResourceRequest Load)> taken)
        {
            await Awaitable.NextFrameAsync();    // 场上的到这一帧末尾才真的没了
            foreach (var (path, load) in taken)
            {
                await Awaitable.FromAsyncOperation(load);
                if (--held[path] > 0) continue;
                held.Remove(path);
                if (load.asset is not GameObject prefab) continue;
                foreach (var f in prefab.GetComponentsInChildren<MeshFilter>(true))
                    if (f.sharedMesh != null) Resources.UnloadAsset(f.sharedMesh);
            }
        }
    }

    // 场所里的一件：一个街区、道路、城外远景、一间房、一座迷宫。
    public sealed class WorldPiece
    {
        public string Area { get; internal set; }                // 街区 key 或场所 id
        public Transform Root { get; internal set; }             // 在这件的原点；正式模型装好前下面是简模
        public Layout Layout { get; internal set; }              // city_edge 没有，是 null
        public bool Ready { get; internal set; }                 // 正式模型装好了
        public IReadOnlyDictionary<string, Transform> Parts => parts;   // 会动的东西，按名字（A_*）
        internal readonly Dictionary<string, Transform> parts = new Dictionary<string, Transform>();

        internal string Folder, File;
        internal Vector3 Origin;
        internal DistrictDef District;                           // 不是街区的是 null，永远用正式模型
        internal LookBook book;
        internal Transform Far;
        internal bool Distant;                                   // 现在露面的是简模
        internal readonly List<MeshRenderer> looks = new List<MeshRenderer>(), farLooks = new List<MeshRenderer>();
        internal readonly Dictionary<string, Collider> blocks = new Dictionary<string, Collider>();

        // 这件用的材质（"M_signal_red"），整件共用一份；没有是 null。
        public Material Look(string material) => book != null && book.Has(material) ? book.Of(material) : null;

        List<Bounds> waters;

        // 场景里平着的水面，世界坐标的盒子。导入模型时量好的（WaterBoxes），装好以后头一次问的时候换算。
        public IReadOnlyList<Bounds> Waters
        {
            get
            {
                if (waters != null) return waters;
                if (!Ready) return Array.Empty<Bounds>();
                waters = new List<Bounds>();
                foreach (var model in Root.GetComponentsInChildren<WaterBoxes>(true))
                    foreach (var b in model.Boxes)
                    {
                        var box = new Bounds(model.transform.TransformPoint(b.min), Vector3.zero);
                        box.Encapsulate(model.transform.TransformPoint(b.max));
                        waters.Add(box);
                    }
                return waters;
            }
        }

        // 只关渲染，物体都开着：活动件照常动，地图照常能拿去画。
        internal void Swap(bool distant)
        {
            Distant = distant;
            foreach (var r in looks) r.enabled = !distant;
            foreach (var r in farLooks) r.enabled = distant;
        }
    }

    // layout.movers 里的一项和它的物体。Set(0) 是关着的原样，Set(1) 走完全程；挡路的碰撞体（C_<同名>）跟着一起动。
    public sealed class MovingPart
    {
        public Mover Def { get; }
        public string Area { get; }
        public Transform T { get; }
        public Collider Block { get; }                           // 没有是 null
        public Vector3 At { get; }                               // 关着时的位置（场所坐标），判断 near 用
        public float Open { get; private set; }

        readonly Vector3 rest, axis;                             // 都在 T 的父物体的坐标里
        readonly Quaternion still;

        internal MovingPart(WorldPiece piece, Mover def, Transform t, Collider block)
        {
            Def = def;
            Area = piece.Area;
            T = t;
            Block = block;
            rest = t.localPosition;
            still = t.localRotation;
            axis = t.parent.InverseTransformDirection(piece.Root.TransformDirection(def.Axis)).normalized;
            // 推拉门的转轴点常常不在门的中间，按碰撞体或网格的中心算；城市藏着的时候也在装，那时 bounds 是空的，从网格自己算。
            var body = block != null ? block.transform : t;
            var mesh = block is MeshCollider wall ? wall.sharedMesh : t.TryGetComponent<MeshFilter>(out var f) ? f.sharedMesh : null;
            At = mesh != null ? body.TransformPoint(mesh.bounds.center) : t.position;
            At = new Vector3(At.x, t.position.y, At.z);
        }

        public void Set(float open)
        {
            Open = open;
            if (T == null) return;
            if (Def.Kind == "turn") T.localRotation = Quaternion.AngleAxis(Def.Amount * open, axis) * still;
            else T.localPosition = rest + axis * (Def.Amount * open);
        }
    }

    // 一个目录的 materials.json 和 tex/：材质名 -> 材质，同目录的几件（几间房、几十种道具）共用。道具的几本到处在用，一直留着；
    // 场所的没人用了先留最近的几本，再多就连贴图一起放掉。
    sealed class LookBook
    {
        const int Spare = 3;
        static readonly Dictionary<string, LookBook> books = new Dictionary<string, LookBook>();
        static readonly List<LookBook> idle = new List<LookBook>();

        readonly string folder;
        readonly Dictionary<string, Json> table = new Dictionary<string, Json>();
        readonly Dictionary<string, Texture2D> textures = new Dictionary<string, Texture2D>();
        readonly Dictionary<(string Name, Color32 Paint), Material> made = new Dictionary<(string, Color32), Material>();
        readonly HashSet<string> unknown = new HashSet<string>();
        int users;
        bool ready;

        LookBook(string folder) => this.folder = folder;

        // ---------------------------------------------------------------- 借、还

        public static async Awaitable<LookBook> Take(string folder)
        {
            var book = Claim(folder, out var fresh);
            if (fresh)
            {
                var file = Resources.LoadAsync<TextAsset>(book.File);
                await Awaitable.FromAsyncOperation(file);
                if (!book.ready)
                {
                    book.Read(file.asset as TextAsset);
                    var loads = new List<(string Name, ResourceRequest Load)>();
                    foreach (var name in book.TextureNames()) loads.Add((name, Resources.LoadAsync<Texture2D>(book.TexturePath(name))));
                    foreach (var (name, load) in loads)
                    {
                        await Awaitable.FromAsyncOperation(load);
                        book.Keep(name, load.asset as Texture2D);
                    }
                    book.ready = true;
                }
            }
            while (!book.ready) await Awaitable.NextFrameAsync();
            return book;
        }

        // 马上就要的：第一次用到这个目录会停下来读盘。
        public static LookBook TakeNow(string folder)
        {
            var book = Claim(folder, out _);
            if (book.ready) return book;
            if (book.table.Count == 0) book.Read(Resources.Load<TextAsset>(book.File));
            foreach (var name in book.TextureNames()) book.Keep(name, Resources.Load<Texture2D>(book.TexturePath(name)));
            book.ready = true;
            return book;
        }

        static LookBook Claim(string folder, out bool fresh)
        {
            fresh = !books.TryGetValue(folder, out var book);
            if (fresh) books[folder] = book = new LookBook(folder);
            if (book.users++ == 0) idle.Remove(book);
            return book;
        }

        public void Drop()
        {
            if (--users > 0 || Catalog.Has(folder)) return;
            idle.Add(this);
            if (idle.Count <= Spare) return;
            var old = idle[0];
            idle.RemoveAt(0);
            books.Remove(old.folder);
            old.Close().Forget();
        }

        async Awaitable Close()
        {
            foreach (var m in made.Values) if (m != null) Object.Destroy(m);
            await Awaitable.NextFrameAsync();
            if (books.ContainsKey(folder)) return;           // 这一帧里又有人要，贴图正给新的那本用着
            foreach (var t in textures.Values) Resources.UnloadAsset(t);
        }

        // ---------------------------------------------------------------- 读

        string File => LayoutReader.Root + folder + "/materials";
        string TexturePath(string name) => LayoutReader.Root + folder + "/tex/" + name;
        static string Plain(string file) => System.IO.Path.GetFileNameWithoutExtension(file);

        void Read(TextAsset file)
        {
            if (file == null)
            {
                Debug.LogError($"找不到材质表 Resources/{File}.json");
                return;
            }
            try
            {
                foreach (var m in Json.Parse(file.text, File + ".json")) table[m.Key] = m;
            }
            catch (FormatException e) { Debug.LogError("材质表读不懂：" + e.Message); }
        }

        IEnumerable<string> TextureNames()
        {
            var names = new HashSet<string>();
            foreach (var m in table.Values)
                if (m["tex"].String() is { Length: > 0 } tex) names.Add(Plain(tex));
            names.ExceptWith(textures.Keys);
            return names;
        }

        void Keep(string name, Texture2D tex)
        {
            if (tex == null) Debug.LogError($"找不到贴图 Resources/{TexturePath(name)}.png");
            else textures[name] = tex;
        }

        // ---------------------------------------------------------------- 用

        public bool Has(string name) => table.ContainsKey(name);

        // paint 换颜色（车漆），不给就是原样的那份。
        public Material Of(string name, Color? paint = null)
        {
            var key = (name, paint.HasValue ? (Color32)paint.Value : default);
            if (made.TryGetValue(key, out var m) && m != null) return m;
            if (!table.TryGetValue(name, out var j))
            {
                if (unknown.Add(name)) Debug.LogError($"材质 {name} 不在 Resources/{File}.json 里，先画成洋红色");
                m = CityLook.Make("opaque", Color.magenta, Color.magenta, null);
            }
            else
            {
                Color color = LayoutReader.Colour(j["color"], Color.white), shade = LayoutReader.Colour(j["shade"], color * new Color(0.68f, 0.63f, 0.8f));
                if (paint.HasValue)
                {
                    // 背光面跟着车漆走，保持原来那份材质里亮暗两面的比例。
                    var p = paint.Value;
                    shade = new Color(p.r * Ratio(shade.r, color.r), p.g * Ratio(shade.g, color.g), p.b * Ratio(shade.b, color.b));
                    color = p;
                }
                textures.TryGetValue(Plain(j["tex"].String()), out var tex);
                m = CityLook.Make(CityLook.KindOf(name, j["kind"].String("opaque")), color, shade, tex, j["night"].Float(), j["alpha"].Float(0.3f));
            }
            if (m != null) m.name = name;
            return made[key] = m;
        }

        static float Ratio(float shade, float color) => color < 0.02f ? 0.7f : Mathf.Min(shade / color, 1f);

        // FBX 里的材质只有名字，换成材质表里的；城里不用光照探针和反射探针。
        public void Dress(Renderer r)
        {
            var slots = r.sharedMaterials;
            for (var i = 0; i < slots.Length; i++)
                if (slots[i] != null) slots[i] = Of(slots[i].name);
            r.sharedMaterials = slots;
            r.lightProbeUsage = LightProbeUsage.Off;
            r.reflectionProbeUsage = ReflectionProbeUsage.Off;
            r.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion;
        }
    }
}
