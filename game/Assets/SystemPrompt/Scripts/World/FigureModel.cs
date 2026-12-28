using System;
using System.Collections.Generic;
using UnityEngine;

namespace SystemPrompt.World
{
    // <look>.json。由 art/characters/kit/person.py 写出，字段的意思见那边的说明。
    [Serializable]
    sealed class PersonData
    {
        public string look, name, sex;
        public float height, top, eye, hip;
        public PersonMaterial[] materials;
        public PersonSpring[] springs;
        public PersonCollider[] colliders;
        public PersonFace[] faces;
        public PersonVariant[] variants;
        public string[] tags;
        public PersonGusset[] gussets;                          // 腋下骨（FigureArmpits.cs）
        public PersonStrand[] strands;                          // 头发丝、毛线（FigureStrands.cs）
    }

    [Serializable]
    sealed class PersonMaterial
    {
        public string name, kind, tex, @base, shade, ink, blend, under;       // under：被别的头发压住的地方再乘的颜色
        public float edge = 0.5f, soft = 0.015f, inkWidth, gloss, through, near, glow;    // near：往镜头方向提前几米画；glow：自己发多少光
        public int order;
        // 布：薄料子底下透出来的颜色；织纹的名字、一块多宽（米）、深浅；顺着纱的反光的颜色、多强、多窄、发亮的纱是不是横着的
        public string sheer, weave, sheen;
        public float pitch, grain, sheenPower, sheenNarrow;
        public bool sheenAcross;
    }

    [Serializable]
    sealed class PersonSpring
    {
        public string name, kind, parent;
        public string[] bones;                                  // 从根到梢，末端是 <name>_end
        public float stiff, drag, gravity, radius, limit;
        public bool hinge;                                      // 只在自己朝外的那个竖直面里摆，裙片不会从大腿侧面滑下去
        public float inner;                                     // 这样的链子每节往身体里最多几度，往外按 limit
    }

    // 手指的一种手势：左手拇指到小指每指三节，每节相对上一节转多少，模型坐标的四元数 xyzw 连着排；右手是它的镜像。

    [Serializable]
    sealed class PersonCollider
    {
        public string bone;
        public float[] world, to;                               // T 姿时的模型坐标；to 空着是球
        public float radius;
    }

    // 腋下骨，坐标是 Blender 的（见 art/characters/kit/gusset.py）。
    [Serializable] sealed class PersonGusset { public string bone; public float[] shoulder, hem, along; public float tight, most; }
    [Serializable] sealed class PersonFace { public string name; public string[] keys; public float[] weights; }
    [Serializable] sealed class PersonVariant { public string name; public PersonPaint[] set; }
    [Serializable] sealed class PersonPaint { public string material, @base, shade, under, tex; }

    // 骨头的编号，父在子前。前 22 根是身子，后 30 根是手指。
    static class Bone
    {
        public const int Hips = 0, Spine = 1, Chest = 2, Upper = 3, Neck = 4, Head = 5;
        public const int LeftShoulder = 6, LeftArm = 7, LeftFore = 8, LeftHand = 9, RightShoulder = 10, RightArm = 11, RightFore = 12, RightHand = 13;
        public const int LeftThigh = 14, LeftCalf = 15, LeftFoot = 16, LeftToes = 17, RightThigh = 18, RightCalf = 19, RightFoot = 20, RightToes = 21;
        public const int Body = 22, LeftFingers = 22, RightFingers = 37, All = 52;

        public static readonly int[] Parent = new int[All];
        public static readonly string[] Name = new string[All];

        static Bone()
        {
            var body = new[]
            {
                ("Hips", -1), ("Spine", Hips), ("Spine1", Spine), ("Spine2", Chest), ("Neck", Upper), ("Head", Neck),
                ("LeftShoulder", Upper), ("LeftArm", LeftShoulder), ("LeftForeArm", LeftArm), ("LeftHand", LeftFore),
                ("RightShoulder", Upper), ("RightArm", RightShoulder), ("RightForeArm", RightArm), ("RightHand", RightFore),
                ("LeftUpLeg", Hips), ("LeftLeg", LeftThigh), ("LeftFoot", LeftCalf), ("LeftToeBase", LeftFoot),
                ("RightUpLeg", Hips), ("RightLeg", RightThigh), ("RightFoot", RightCalf), ("RightToeBase", RightFoot),
            };
            for (var i = 0; i < Body; i++)
            {
                Name[i] = PersonModel.Prefix + body[i].Item1;
                Parent[i] = body[i].Item2;
            }
            var at = Body;
            foreach (var (side, hand) in new[] { ("Left", LeftHand), ("Right", RightHand) })
                foreach (var finger in new[] { "Thumb", "Index", "Middle", "Ring", "Pinky" })
                    for (var joint = 1; joint <= 3; joint++, at++)
                    {
                        Name[at] = $"{PersonModel.Prefix}{side}Hand{finger}{joint}";
                        Parent[at] = joint == 1 ? hand : at - 1;
                    }
        }

        // 另一边的同一根；正中的是自己。
        public static int Mirror(int b) => b < LeftShoulder ? b : b < LeftThigh ? (b < RightShoulder ? b + 4 : b - 4) : b < Body ? (b < RightThigh ? b + 4 : b - 4) : b < RightFingers ? b + 15 : b - 15;
    }

    // 一个外观的模型：预制体、json、骨架的量法，大家共用。量法读一次就留着；贴图、网格、发丝没人穿久了会收走，再要重新读。
    sealed class PersonModel
    {
        public const string Folder = "World/People/", Weaves = "World/Weave/", Prefix = "mixamorig:", Flat = "flat";
        static readonly Dictionary<string, PersonModel> loaded = new Dictionary<string, PersonModel>();

        public readonly PersonData Data;
        public readonly GameObject Prefab;
        public readonly bool Male;
        public readonly float Grasp;                             // 手有多大：0 是女生的手，1 是 1.7 米男生的手，拿东西的位置按它在两套拿法之间取
        public readonly int[] Index = new int[Bone.All];                 // 每根骨头在 GetComponentsInChildren 的次序里排第几，没有是 -1
        public readonly Vector3[] Offset = new Vector3[Bone.All];        // T 姿时离父骨的位置，父骨的坐标
        public readonly Quaternion[] Rest = new Quaternion[Bone.All];
        // 胯的父节点在模型坐标里的样子（FBX 换轴可能留在这一层）。
        public readonly Vector3 BaseAt;
        public readonly Quaternion BaseTurn;
        public readonly float BaseScale;
        // T 姿时各骨头在模型坐标里的位置和朝向。
        public readonly Vector3[] RestAt = new Vector3[Bone.All];
        public readonly Quaternion[] RestTurn = new Quaternion[Bone.All];
        public readonly float Size;                                      // 比 K 动作用的 1.62 米的身材大多少倍，照胯的高低算
        public readonly float Ankle, Ball;                               // 脚踝、前脚掌的关节平放时离地多高
        public readonly Vector3[] Instep = new Vector3[2], Tread = new Vector3[2];   // T 姿时脚踝到前脚掌、鞋跟底到前脚掌
        public readonly float Leg;                                       // 大腿加小腿
        public readonly Vector3 HeadToEyes;                              // 头骨到两眼中间，模型坐标，T 姿
        public readonly ClipBank Clips;

        static readonly Dictionary<string, Texture> weaves = new Dictionary<string, Texture>();      // 织纹，全部人共用
        readonly Dictionary<string, Texture> textures = new Dictionary<string, Texture>();
        StrandSet[] strands;
        readonly Dictionary<string, PersonSkin> skins = new Dictionary<string, PersonSkin>();

        // 一个主角的贴图五十来兆，一个配角十几兆，全城六十来个人都留着要一个多 G。场上没人穿的最多留这么多字节，
        // 读新的人时从走得最早的收起；刚走开的不收，转个身又要。
        internal static long Spare = 200L << 20;
        internal static float Rested = 30f;
        int worn;                                                        // 场上有几个人是这个外观
        float left;                                                      // 最后一个是什么时候走的
        bool kept;                                                       // 路人随时会挑到，一直留着

        public void Come() => worn++;

        public void Go()
        {
            worn--;
            left = Time.realtimeSinceStartup;
        }

        public static void Keep(string look)
        {
            if (loaded.TryGetValue(StandIns.For(look), out var model) && model != null) model.kept = true;
        }

        // 现在穿上不用等。模型都没有的人也没什么可等。
        public static bool Ready(string look) => loaded.TryGetValue(StandIns.For(look), out var model) && (model == null || model.fetched);

        long Weight
        {
            get
            {
                long sum = 0;
                foreach (var t in textures.Values)
                    if (t != null) sum += (long)t.width * t.height * 4 / 3;     // 压缩后一字节一像素，加上小图
                return sum;
            }
        }

        static void Trim()
        {
            var idle = new List<PersonModel>();
            long all = 0;
            foreach (var m in loaded.Values)
            {
                if (m == null || m.kept || m.worn > 0 || !m.fetched) continue;
                idle.Add(m);
                all += m.Weight;
            }
            idle.Sort((a, b) => a.left.CompareTo(b.left));
            foreach (var m in idle)
            {
                if (all <= Spare || Time.realtimeSinceStartup - m.left < Rested) return;
                all -= m.Weight;
                m.Empty();
            }
        }

        void Empty()
        {
            foreach (var skin in skins.Values) skin.Drop();
            skins.Clear();
            foreach (var t in textures.Values)
                if (t != null) Resources.UnloadAsset(t);
            textures.Clear();
            foreach (var s in strands ?? Array.Empty<StrandSet>()) s.Free();
            strands = null;
            foreach (var r in Prefab.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                if (r.sharedMesh != null) Resources.UnloadAsset(r.sharedMesh);
            fetched = false;
        }

        // 记给试跑看：读过几个外观，几个的贴图还在，一共多少兆。
        internal static string Tally
        {
            get
            {
                int all = 0, full = 0, on = 0;
                long sum = 0;
                foreach (var m in loaded.Values)
                {
                    if (m == null) continue;
                    all++;
                    if (m.worn > 0) on++;
                    if (m.textures.Count == 0) continue;
                    full++;
                    sum += m.Weight;
                }
                return $"人物读过 {all} 种，在场 {on} 种，贴图还在 {full} 种共 {sum / 1048576} MB";
            }
        }

        // 没有这个人就报错，返回 null。
        public static PersonModel Get(string look)
        {
            look = StandIns.For(look);
            if (loaded.TryGetValue(look, out var model)) return model;
            return loaded[look] = Make(look, Resources.Load<GameObject>($"{Folder}{look}/{look}"), Resources.Load<TextAsset>($"{Folder}{look}/{look}"));
        }

        public static async Awaitable<PersonModel> Load(string look)
        {
            look = StandIns.For(look);
            if (!loaded.TryGetValue(look, out var model))
            {
                var prefab = Resources.LoadAsync<GameObject>($"{Folder}{look}/{look}");
                while (!prefab.isDone) await Awaitable.NextFrameAsync();
                if (!loaded.TryGetValue(look, out model))                // 等的时候别人可能已经要过了
                    model = loaded[look] = Make(look, prefab.asset as GameObject, Resources.Load<TextAsset>($"{Folder}{look}/{look}"));
            }
            if (model != null) await model.Fetch();
            return model;
        }

        bool fetching, fetched;

        // 贴图、发丝也在后台读好：第一次穿上时才同步读的话，一个人四十来兆，走在街上会卡一下。
        async Awaitable Fetch()
        {
            while (fetching) await Awaitable.NextFrameAsync();
            if (fetched) return;
            fetching = true;
            try
            {
                Trim();
                var body = Resources.LoadAsync<GameObject>($"{Folder}{Data.look}/{Data.look}");      // 收走过的网格跟着它回来
                while (!body.isDone) await Awaitable.NextFrameAsync();
                var loads = new List<(string Name, ResourceRequest Job)>();
                void Want(string tex)
                {
                    if (!string.IsNullOrEmpty(tex) && !textures.ContainsKey(tex) && !loads.Exists(l => l.Name == tex))
                        loads.Add((tex, Resources.LoadAsync<Texture2D>($"{Folder}{Data.look}/tex/{tex}")));
                }
                foreach (var m in Data.materials) Want(m.tex);
                foreach (var v in Data.variants ?? Array.Empty<PersonVariant>())
                    foreach (var p in v.set ?? Array.Empty<PersonPaint>()) Want(p.tex);
                var fur = StrandPainter.Able ? Array.ConvertAll(Data.strands ?? Array.Empty<PersonStrand>(), s => Resources.LoadAsync<TextAsset>(StrandFile(s))) : Array.Empty<ResourceRequest>();
                foreach (var (name, job) in loads)
                {
                    while (!job.isDone) await Awaitable.NextFrameAsync();
                    if (job.asset is Texture2D texture) textures[name] = texture;      // 没有的留给 Texture() 报错
                }
                foreach (var job in fur)
                    while (!job.isDone) await Awaitable.NextFrameAsync();
                _ = Strands;
            }
            finally
            {
                fetching = false;
                fetched = true;
                left = Time.realtimeSinceStartup;                        // 读好了还没穿上，不能算歇了很久
            }
        }

        static PersonModel Make(string look, GameObject prefab, TextAsset json)
        {
            if (prefab == null || json == null)
            {
                Debug.LogError($"找不到人物 {look}：要有 Resources/{Folder}{look}/{look}.fbx 和 {look}.json");
                return null;
            }
            try
            {
                return new PersonModel(prefab, JsonUtility.FromJson<PersonData>(json.text));
            }
            catch (Exception e)
            {
                Debug.LogError($"人物 {look} 读不进来：{e.Message}");
                return null;
            }
        }

        PersonModel(GameObject prefab, PersonData data)
        {
            Prefab = prefab;
            Data = data;
            Male = data.sex == "m";
            var nodes = prefab.GetComponentsInChildren<Transform>(true);
            var named = new Dictionary<string, int>();
            for (var i = 0; i < nodes.Length; i++) named[nodes[i].name] = i;
            var root = prefab.transform;
            for (var b = 0; b < Bone.All; b++)
            {
                Index[b] = named.TryGetValue(Bone.Name[b], out var i) ? i : -1;
                if (Index[b] < 0)
                {
                    if (b < Bone.Body) throw new InvalidOperationException($"模型里没有骨头 {Bone.Name[b]}");
                    Rest[b] = Quaternion.identity;
                    continue;
                }
                var t = nodes[i];
                Offset[b] = t.localPosition;
                Rest[b] = t.localRotation;
                RestAt[b] = root.InverseTransformPoint(t.position);
                RestTurn[b] = Quaternion.Inverse(root.rotation) * t.rotation;
            }
            var hold = nodes[Index[Bone.Hips]].parent;
            BaseAt = root.InverseTransformPoint(hold.position);
            BaseTurn = Quaternion.Inverse(root.rotation) * hold.rotation;
            BaseScale = hold.lossyScale.x / root.lossyScale.x;
            Size = RestAt[Bone.Hips].y / 0.905f;
            Grasp = (Vector3.Distance(RestAt[Bone.RightHand], RestAt[Bone.RightFingers + 6]) - 0.0745f) / 0.0139f;      // 手腕到中指根
            Ankle = (RestAt[Bone.LeftFoot].y + RestAt[Bone.RightFoot].y) * 0.5f;
            Ball = (RestAt[Bone.LeftToes].y + RestAt[Bone.RightToes].y) * 0.5f;
            for (var f = 0; f < 2; f++)
            {
                var foot = f == 0 ? Bone.LeftFoot : Bone.RightFoot;
                Instep[f] = RestAt[foot + 1] - RestAt[foot];
                Tread[f] = Instep[f] + new Vector3(0f, Ankle, 0.035f * data.height / 1.62f);
            }
            Leg = Vector3.Distance(RestAt[Bone.LeftThigh], RestAt[Bone.LeftCalf]) + Vector3.Distance(RestAt[Bone.LeftCalf], RestAt[Bone.LeftFoot]);
            var head = RestAt[Bone.Head];
            HeadToEyes = new Vector3(0f, (data.eye > 0f ? data.eye : head.y + 0.06f) - head.y, 0.075f - head.z);
            Clips = ClipBank.For(this);
        }

        // 踩在地上的脚绕着低的那头转：脚跟或者前脚掌。turn 是脚离 T 姿转了多少；返回前脚掌比脚放平时多出去多少，y 是它离地多高。
        public Vector3 Pivot(int foot, Quaternion turn)
        {
            var now = turn * Tread[foot];
            if (now.y <= Ball) return new Vector3(0f, Ball, 0f);
            var ahead = turn * Vector3.forward;
            var k = 1f / Mathf.Max(0.1f, Mathf.Sqrt(ahead.x * ahead.x + ahead.z * ahead.z));
            float s = ahead.x * k, c = ahead.z * k;
            var t = Tread[foot];
            return new Vector3(now.x - (t.x * c + t.z * s), now.y, now.z - (t.z * c - t.x * s));
        }

        public Texture Texture(string name)
        {
            if (textures.TryGetValue(name, out var texture)) return texture;
            texture = Resources.Load<Texture2D>($"{Folder}{Data.look}/tex/{name}");
            if (texture == null) Debug.LogError($"人物 {Data.look} 缺贴图 Resources/{Folder}{Data.look}/tex/{name}.png");
            return textures[name] = texture;
        }

        public static Texture Weave(string name)
        {
            if (weaves.TryGetValue(name, out var texture)) return texture;
            texture = Resources.Load<Texture2D>(Weaves + name);
            if (texture == null) Debug.LogError($"缺织纹 Resources/{Weaves}{name}.png");
            return weaves[name] = texture;
        }

        string StrandFile(PersonStrand s) => $"{StrandSet.Folder}{Data.look}/{s.name}";

        // 身上的丝；没有的人、显卡画不了的机器上是空的。
        public StrandSet[] Strands
        {
            get
            {
                if (strands != null) return strands;
                if (!StrandPainter.Able) return strands = Array.Empty<StrandSet>();
                strands = Array.ConvertAll(Data.strands ?? Array.Empty<PersonStrand>(), s =>
                {
                    var file = Resources.Load<TextAsset>(StrandFile(s));
                    var set = StrandSet.Make(Data.look, s, file, Prefab);
                    if (file != null) Resources.UnloadAsset(file);                      // 数据已经在显卡上
                    return set;
                });
                strands = Array.FindAll(strands, s => s != null);
                Array.Sort(strands, (a, b) => b.Data.yarn.CompareTo(a.Data.yarn));      // 头发在衣服外面，后画：不然它边上散开的丝会被底下的毛线盖掉
                return strands;
            }
        }

        public PersonSkin Skin(string variant)
        {
            variant ??= "";
            if (!skins.TryGetValue(variant, out var skin)) skins[variant] = skin = new PersonSkin(this, variant);
            return skin;
        }
    }
}
