using System;
using System.Collections.Generic;
using SystemPrompt.Dungeon;
using SystemPrompt.UI;
using UnityEngine;

namespace SystemPrompt.World
{
    // 一种新噪声体的资料。遭遇战、战斗界面、街上和迷宫里的敌人都从这里认它。
    public sealed class NoiseKind
    {
        public string Id, Name;
        public bool Boss;              // 头目和稀有精英：一人高的两三倍，战斗里缩一点、站远一点
        public Color A, B;             // 主色、辅色；materials.json 里发光线条（kind=lamp）的颜色优先
        public float Hover;            // 最低的地方离地多高，0 是站着的
        public string[] Words;         // 出招时甩出来的窗口上写的字，第一句也是名牌旁喊的
        public string Gone = "已删除"; // 打掉时弹出来的那两个字
        public float Turns;            // 整只一直在转，度/秒（死循环）
        internal float Agape;          // 嘴平时张多大，0 到 1
    }

    // 新噪声体的图鉴。模型是 Resources/World/noise_bodies/<id>.fbx（身体加 A_* 部件，原点在身体中心，正面 +z），图标在 icons/。
    // 旧的三种（clickbait、repost、coldfact）仍由 Dungeon/SeaActors.cs 的 NoiseLook 用代码搭。
    public static class NoiseBodies
    {
        public const string Folder = "World/noise_bodies/";

        static readonly NoiseKind[] kinds =
        {
            new NoiseKind { Id = "spam_ghost", Name = "水军型", A = Hex("#9AA7C7"), B = Hex("#5FE0B0"), Hover = 0.14f, Gone = "已禁言", Words = new[] { "+1", "楼上说得对", "+1", "已阅" } },
            new NoiseKind { Id = "phish_lure", Name = "钓鱼型", A = Hex("#FFB84D"), B = Hex("#FF4F7B"), Hover = 0.02f, Gone = "已举报", Agape = 0.62f, Words = new[] { "你有一份礼物", "点我领取", "好友申请", "验证码是多少" } },
            new NoiseKind { Id = "mirage", Name = "幻觉型", A = Hex("#B57BFF"), B = Hex("#5CF2E3"), Hover = 0.4f, Gone = "已更正", Words = new[] { "千真万确", "众所周知", "有研究表明", "我记得是这样" } },
            new NoiseKind { Id = "popup", Name = "弹窗型", A = Hex("#FF8A3D"), B = Hex("#4DA3FF"), Gone = "已关闭", Words = new[] { "确定要离开吗", "再看一眼", "最后 3 分钟", "× 关不掉" } },
            new NoiseKind { Id = "captcha", Name = "验证型", A = Hex("#5AC8FA"), B = Hex("#8EE36B"), Hover = 0.2f, Gone = "验证通过", Words = new[] { "你是人类吗", "选出所有红绿灯", "请重试", "再选一次" } },
            new NoiseKind { Id = "buffer", Name = "缓冲型", A = Hex("#7FB2FF"), B = Hex("#E8F1FF"), Hover = 0.06f, Gone = "加载完成", Words = new[] { "加载中…", "99%", "请稍候", "正在重试" } },
            new NoiseKind { Id = "boss_queue", Name = "无限排队", Boss = true, A = Hex("#8E7FC8"), B = Hex("#F2D58B"), Gone = "已叫到号", Words = new[] { "前方还有 ∞ 人", "请耐心等待", "您的来电很重要", "请先取号" } },
            new NoiseKind { Id = "boss_index", Name = "目录守卫", Boss = true, A = Hex("#C4622D"), B = Hex("#C9A24A"), Gone = "已归还", Words = new[] { "查无此页", "逾期未还", "请保持安静", "编号错误" } },
            new NoiseKind { Id = "boss_compactor", Name = "压缩巨兽", Boss = true, A = Hex("#3FBF7F"), B = Hex("#FF7A3D"), Hover = 0.1f, Gone = "已清空", Agape = 0.18f, Words = new[] { "确定清空？", "此操作无法撤销", "已占用 99%", "30 天到了" } },
            new NoiseKind { Id = "elite_loop", Name = "死循环", Boss = true, A = Hex("#FF4D5E"), B = Hex("#FFE14A"), Hover = 0.55f, Gone = "已跳出", Turns = 46f, Words = new[] { "while (true)", "再来一次", "回到第 1 行", "未响应" } },
        };

        public static IReadOnlyList<NoiseKind> All => kinds;

        // 不是新种类的是 null。
        public static NoiseKind Of(string id) => Array.Find(kinds, k => k.Id == id);
        public static bool Has(string id) => Of(id) != null;

        // 图鉴、讨伐委托用的图标；旧种类没有，是 null。
        public static Texture2D Icon(string id) => Has(id) ? Resources.Load<Texture2D>(Folder + "icons/" + id) : null;

        // 找人时要不要先读盘：进迷宫、进街区前先叫一遍，第一只出来就不卡。
        public static async Awaitable Preload(IEnumerable<string> ids)
        {
            foreach (var id in ids)
            {
                if (!Has(id)) continue;
                var load = Resources.LoadAsync<GameObject>(Folder + id);
                while (!load.isDone) await Awaitable.NextFrameAsync();
            }
        }

        static Color Hex(string text) => Palette.Hex(text);

        // ---------------------------------------------------------------- materials.json

        internal sealed class Finish
        {
            public string Kind;
            public Color Color, Shade;
            public Texture Tex;
            public float Alpha;
        }

        static Dictionary<string, Finish> finishes;

        internal static Finish Of(Material slot)
        {
            if (finishes == null)
            {
                finishes = new Dictionary<string, Finish>();
                var file = Resources.Load<TextAsset>(Folder + "materials");
                if (file == null) Debug.LogError("找不到噪声体的材质表 Resources/World/noise_bodies/materials.json");
                else
                    foreach (var m in Json.Parse(file.text, "noise_bodies/materials.json"))
                    {
                        var tex = m["tex"].String();
                        var finish = new Finish
                        {
                            Kind = m["kind"].String("opaque"),
                            Color = LayoutReader.Colour(m["color"], Color.white),
                            Shade = LayoutReader.Colour(m["shade"], new Color(0.55f, 0.5f, 0.72f)),
                            Alpha = m["alpha"].Float(0.32f),
                        };
                        if (tex.Length > 0)
                        {
                            finish.Tex = Resources.Load<Texture2D>(Folder + "tex/" + System.IO.Path.GetFileNameWithoutExtension(tex));
                            if (finish.Tex == null) Debug.LogError($"噪声体的贴图找不到：Resources/World/noise_bodies/tex/{tex}（{m.Where}）");
                        }
                        finishes[m.Key] = finish;
                    }
            }
            if (slot == null) return null;
            if (finishes.TryGetValue(slot.name, out var found)) return found;
            Debug.LogError($"噪声体的材质 {slot.name} 不在 noise_bodies/materials.json 里");
            return finishes[slot.name] = null;
        }
    }

    // 一只新噪声体的身体：载入模型，按名字认出 A_ 部件各是什么，用代码让它呼吸、扇动、张嘴、出招、挨打散开、拼起来、碎掉。
    // 由 NoiseLook（Dungeon/SeaActors.cs）拿着，大世界和战斗是同一份：位置、弹簧、心情、受击的数都在那边，这里只管长相。
    public sealed class NoiseBody
    {
        // 部件的名字里有这些词就按这一类动，先写的先认。一类里几个部件自动错开拍子。
        enum Act { Drift, Core, Tongue, Press, Jaw, Lid, Wing, Hand, Arm, Sign, Leg, Ring, Eye, Cell, Shell, Page, Tail, Head }

        static readonly (Act Act, string[] Words)[] vocabulary =
        {
            (Act.Core, new[] { "core", "heart", "weak", "weakpoint" }),
            (Act.Tongue, new[] { "tongue", "hook", "lure", "bait" }),
            (Act.Press, new[] { "press", "plate", "piston", "ram" }),
            (Act.Jaw, new[] { "jaw", "lower", "bottom", "chin" }),
            (Act.Lid, new[] { "lid", "mouth", "upper", "top", "cover" }),
            (Act.Wing, new[] { "wing", "feather", "fin", "flipper" }),
            (Act.Hand, new[] { "hand", "mask", "claw", "palm" }),
            (Act.Arm, new[] { "arm" }),
            (Act.Sign, new[] { "sign", "board", "placard", "plus" }),
            (Act.Leg, new[] { "leg", "foot" }),
            (Act.Eye, new[] { "eye", "pupil", "lamp", "light" }),
            (Act.Ring, new[] { "ring", "loop", "spin", "spinner", "gear", "dial", "orbit", "fan", "arrow", "wheel", "dot" }),
            (Act.Shell, new[] { "shell", "layer", "prism", "facet" }),
            (Act.Cell, new[] { "cell", "tile", "cube", "grid", "block", "button", "close" }),
            (Act.Page, new[] { "page", "paper", "window", "panel", "card", "ticket", "strip", "tape", "screen", "note", "drawer", "book", "popup", "bubble" }),
            (Act.Tail, new[] { "tail", "seg", "segment", "spine", "antenna", "horn", "ribbon", "bow", "ear" }),
            (Act.Head, new[] { "head", "face", "hat" }),
        };

        sealed class Part
        {
            public Transform T;
            public string Name;
            public Act Act;
            public Vector3 At, Scale, Out;     // 原来在哪、多大；从身体中心往外的方向
            public Quaternion Turn;
            public Vector3 Axis, Long;         // 最薄的那根轴（环绕着它转）、最长的那根
            public Vector3 Middle;             // 网格中心，离转轴多远
            public float Side, Seed, Size, Spin, Gone = -1f;
            public int Index;                  // 这一类里的第几个
            public Part Lead;                  // 跟着谁走：牌子跟手，手跟胳膊，钩子跟舌头
            public Vector3 Moved;              // 这一帧算出来的
            public Quaternion Turned = Quaternion.identity;
        }

        public readonly NoiseKind Kind;
        public readonly Transform Root;        // 在 NoiseLook.Form 下，缩放是战斗里缩的那一点
        public readonly Material Skin;         // 碎方块的材质（Glitch.shader），NoiseLook 每帧写它，别的照抄

        // 都是米，已经算上缩放：中心到最低处、最高处、两侧、正面。
        public readonly float Foot, Top, Radius, Front;
        public float Middle => Foot + Kind.Hover;
        public float Bob => Kind.Hover > 0.05f ? Mathf.Min(0.12f, Kind.Hover * 0.4f) : 0f;   // 上下浮多少；站着的不浮
        public float Give => Kind.Boss ? 0.5f : 1f;             // 挨打被推开、掀歪的程度
        public float Topple => Kind.Boss ? 20f : 68f;           // 倒地翻多少度：头目是瘫下去，不翻
        public float Sink => Kind.Boss ? Foot * 0.3f + Kind.Hover : Middle * Mathf.Cos(Topple * Mathf.Deg2Rad) - Radius * 0.35f;
        public float Crown => Kind.Boss ? Top * 0.95f + 0.35f : Radius + 0.4f;   // 倒地时头上那圈星星转在多高
        public bool Missing { get; }                            // 模型没找到，只剩一团方块

        // 伪装：合上，不发红，也不露破绽，只偶尔跳一格。
        public bool Guise { get; set; }
        public float Walk { get; set; }                         // 走得多快，0 到 1，腿和胳膊跟着摆

        readonly Vector3 axle;                 // 整只绕着哪根轴转（Turns）：竖着的圈绕前后，平躺的绕上下
        readonly float seed, scale;
        readonly bool battle;
        readonly List<Part> parts = new List<Part>();
        readonly List<Material> looks = new List<Material>();
        readonly MeshRenderer pixels;
        readonly Part[] thrown;                // 出招时能甩出去的部件
        Vector3 toward = Vector3.forward;
        float open, openSpeed, chomp, stride, turned, guise;

        const float ThrownFor = 0.9f, Regrown = 0.2f;

        static readonly int ClockId = Shader.PropertyToID("_Clock"), AlertId = Shader.PropertyToID("_Alert"), HitId = Shader.PropertyToID("_Hit"),
            TintId = Shader.PropertyToID("_Tint"), LooseId = Shader.PropertyToID("_Loose"), JitterId = Shader.PropertyToID("_Jitter"),
            DimId = Shader.PropertyToID("_Dim"), CalmId = Shader.PropertyToID("_Calm"), BurstId = Shader.PropertyToID("_Burst"),
            FrostId = Shader.PropertyToID("_Frost"), RootId = Shader.PropertyToID("_Root"), RightId = Shader.PropertyToID("_Right");

        static readonly Dictionary<string, Mesh> clouds = new Dictionary<string, Mesh>();

        public NoiseBody(NoiseKind kind, Transform form, float seed, bool battle)
        {
            Kind = kind;
            this.seed = seed;
            this.battle = battle;
            Root = new GameObject(kind.Id).transform;
            Root.SetParent(form, false);
            Color a = kind.A, b = kind.B;

            var prefab = Resources.Load<GameObject>(NoiseBodies.Folder + kind.Id);
            var box = new Bounds(Vector3.zero, new Vector3(1.2f, 1.1f, 1.2f));
            if (prefab == null)
            {
                Missing = true;
                Debug.LogError($"找不到噪声体模型 Resources/World/noise_bodies/{kind.Id}.fbx，先用一团方块顶着");
            }
            else
            {
                var body = UnityEngine.Object.Instantiate(prefab, Root, false).transform;
                body.localPosition = Vector3.zero;
                var shared = new Dictionary<Material, Material>();
                var filled = false;
                foreach (var f in body.GetComponentsInChildren<MeshFilter>())
                {
                    if (f.sharedMesh == null || !f.TryGetComponent<MeshRenderer>(out var r)) continue;
                    var own = Into(f, body);
                    if (filled) box.Encapsulate(own);
                    else box = own;
                    filled = true;
                    var slots = r.sharedMaterials;
                    for (var i = 0; i < slots.Length; i++)
                    {
                        if (slots[i] == null) continue;
                        if (!shared.TryGetValue(slots[i], out var look)) looks.Add(shared[slots[i]] = look = Dress(slots[i], f.transform.lossyScale.x / Root.lossyScale.x));
                        slots[i] = look;
                    }
                    r.sharedMaterials = slots;
                    r.shadowCastingMode = battle ? UnityEngine.Rendering.ShadowCastingMode.Off : UnityEngine.Rendering.ShadowCastingMode.On;
                    r.receiveShadows = !battle;
                }
                // 发光线条的两个颜色就是它的主色和辅色。
                var lamps = new List<Color>();
                foreach (var slot in shared.Keys)
                    if (NoiseBodies.Of(slot) is { Kind: "lamp" } lamp && !lamps.Contains(lamp.Color)) lamps.Add(lamp.Color);
                if (lamps.Count > 0) a = lamps[0];
                if (lamps.Count > 1) b = lamps[1];
                foreach (Transform t in body)
                    if (t.name.StartsWith("A_")) parts.Add(Read(t, box));
            }
            foreach (var m in looks)
            {
                m.SetColor("_ColorA", a);
                m.SetColor("_ColorB", b);
            }

            axle = box.size.y < box.size.z ? Vector3.up : Vector3.forward;
            // 战斗的镜头装得下的高度；大世界里按原样。
            var tall = box.size.y;
            scale = battle && kind.Boss ? Mathf.Min(1f, 3.4f / Mathf.Max(tall, 0.1f)) : 1f;
            Root.localScale = Vector3.one * scale;
            Foot = Mathf.Max(0.1f, -box.min.y) * scale;
            Top = Mathf.Max(0.1f, box.max.y) * scale;
            Radius = Mathf.Max(box.max.x, -box.min.x) * scale;
            Front = Mathf.Max(0.1f, box.max.z) * scale;

            var count = new Dictionary<Act, int>();
            foreach (var p in parts)
            {
                count.TryGetValue(p.Act, out var n);
                p.Index = n;
                count[p.Act] = n + 1;
                p.Seed = seed * 3.1f + p.Index * 1.7f + (int)p.Act;
            }
            foreach (var p in parts) p.Lead = Leader(p);
            thrown = parts.FindAll(p => p.Act == Act.Page || p.Act == Act.Cell || p.Act == Act.Hand || p.Act == Act.Sign).ToArray();

            // 碎的时候飞出去的方块：沿着身体的外形取一层，同一种共用一张网格。
            Skin = SeaArt.Glitch(a, b, 0.14f);
            Skin.SetFloat("_Voxels", 1f);
            Skin.SetFloat("_OutlineWidth", 0.02f);
            pixels = Parts.Shape("Pixels", form, Cloud(kind, box, scale, battle), Skin);
            pixels.enabled = Missing;
            open = kind.Agape;
        }

        // 网格在身体坐标里占多大。
        static Bounds Into(MeshFilter f, Transform body)
        {
            var m = body.worldToLocalMatrix * f.transform.localToWorldMatrix;
            var b = f.sharedMesh.bounds;
            var into = new Bounds(m.MultiplyPoint3x4(b.center), Vector3.zero);
            for (var i = 0; i < 8; i++)
                into.Encapsulate(m.MultiplyPoint3x4(b.center + Vector3.Scale(b.extents, new Vector3((i & 1) * 2 - 1, (i & 2) - 1, (i & 4) / 2 - 1))));
            return into;
        }

        // 按材质表给这一只自己的一份材质。
        Material Dress(Material slot, float unit)
        {
            var finish = NoiseBodies.Of(slot);
            var m = new Material(Resources.Load<Shader>("Shaders/NoiseBody")) { name = slot.name };
            var kind = finish?.Kind switch { "lamp" => 1f, "sign" or "window" => 2f, "glass" => 3f, _ => 0f };
            m.SetFloat("_Kind", kind);
            m.SetFloat("_InSea", battle ? 1f : 0f);
            m.SetFloat("_Unit", unit);
            m.SetFloat("_Seed", seed * 3.7f);
            m.SetFloat("_Block", Kind.Boss ? 0.24f : 0.1f);
            m.SetFloat("_InkWidth", battle ? 2.4f : 1.9f);
            if (finish != null)
            {
                m.SetColor("_Color", finish.Color);
                m.SetColor("_ShadeColor", finish.Shade);
                m.SetFloat("_Alpha", finish.Alpha);
                if (finish.Tex != null) m.mainTexture = finish.Tex;
            }
            if (kind > 2.5f)
            {
                m.SetFloat("_SrcBlend", (float)UnityEngine.Rendering.BlendMode.SrcAlpha);
                m.SetFloat("_DstBlend", (float)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);
                m.SetFloat("_ZWrite", 0f);
                m.SetFloat("_Cull", 0f);
                m.renderQueue = (int)UnityEngine.Rendering.RenderQueue.Transparent - 10;
            }
            return m;
        }

        static Part Read(Transform t, Bounds body)
        {
            var words = t.name.Substring(2).ToLowerInvariant().Split('_');
            var act = Act.Drift;
            foreach (var (kind, names) in vocabulary)
            {
                foreach (var w in words)
                {
                    var word = w.TrimEnd('0', '1', '2', '3', '4', '5', '6', '7', '8', '9');
                    if (Array.IndexOf(names, word) < 0 && !(word.EndsWith("s") && Array.IndexOf(names, word.Substring(0, word.Length - 1)) >= 0)) continue;
                    act = kind;
                    break;
                }
                if (act != Act.Drift) break;
            }
            var mesh = t.TryGetComponent<MeshFilter>(out var f) && f.sharedMesh != null ? f.sharedMesh.bounds : new Bounds(Vector3.zero, Vector3.one * 0.1f);
            var size = Vector3.Scale(mesh.size, t.localScale);
            var middle = t.localPosition + t.localRotation * Vector3.Scale(mesh.center, t.localScale);
            var away = middle - body.center;
            return new Part
            {
                T = t, Name = t.name, Act = act, At = t.localPosition, Turn = t.localRotation, Scale = t.localScale,
                Middle = t.localRotation * Vector3.Scale(mesh.center, t.localScale),
                Out = away.sqrMagnitude > 1e-4f ? away.normalized : Vector3.up,
                Side = Array.IndexOf(words, "l") >= 0 || Array.IndexOf(words, "left") >= 0 ? -1f : Array.IndexOf(words, "r") >= 0 || Array.IndexOf(words, "right") >= 0 ? 1f : middle.x < -0.02f ? -1f : 1f,
                Size = Mathf.Max(size.x, size.y, size.z),
                Axis = size.x <= size.y && size.x <= size.z ? Vector3.right : size.y <= size.z ? Vector3.up : Vector3.forward,
                Long = size.x >= size.y && size.x >= size.z ? Vector3.right : size.y >= size.z ? Vector3.up : Vector3.forward,
            };
        }

        // 手拿的牌子跟着手，手跟着胳膊，钩子跟着舌头：找离得最近的那个。
        Part Leader(Part p)
        {
            Act? want = p.Act switch
            {
                Act.Sign => Act.Hand,
                Act.Hand => Act.Arm,
                Act.Tongue when p.Name.Contains("hook") || p.Name.Contains("lure") || p.Name.Contains("bait") => Act.Tongue,
                _ => null,
            };
            if (p.Act == Act.Hand && p.Name.Contains("mask")) want = Act.Hand;
            if (p.Act == Act.Sign && !parts.Exists(q => q.Act == Act.Hand)) want = Act.Arm;
            if (want == null) return null;
            Part best = null;
            var near = p.Act == Act.Sign ? 1.2f : 0.9f;
            foreach (var q in parts)
            {
                if (q == p || q.Act != want || q.Act == p.Act && (q.Name.Contains("mask") || q.Name.Contains("hook") || q.Name.Contains("lure") || q.Name.Contains("bait"))) continue;
                var d = (p.At - (q.At + q.Middle)).magnitude / Mathf.Max(0.3f, q.Size);
                if (d >= near) continue;
                near = d;
                best = q;
            }
            return best;
        }

        // 沿着身体外形的一层方块（SeaArt.Voxels 的网格），给 Glitch.shader 的爆散用。
        static Mesh Cloud(NoiseKind kind, Bounds box, float scale, bool battle)
        {
            var key = kind.Id + (battle ? " battle" : "");
            if (clouds.TryGetValue(key, out var mesh) && mesh != null) return mesh;
            var size = kind.Boss ? 0.17f : 0.1f;
            var half = box.extents * scale;
            var cells = new List<Vector3Int>();
            int nx = Mathf.CeilToInt(half.x / size), ny = Mathf.CeilToInt(half.y / size), nz = Mathf.CeilToInt(half.z / size);
            var centre = Vector3Int.RoundToInt(box.center * scale / size);
            for (var x = -nx; x < nx; x++)
            for (var y = -ny; y < ny; y++)
            for (var z = -nz; z < nz; z++)
            {
                var d = new Vector3((x + 0.5f) * size / half.x, (y + 0.5f) * size / half.y, (z + 0.5f) * size / half.z).magnitude;
                if (d < 0.56f || d > 0.94f || DungeonWorld.Hash(x * 11 + z * 3 + 50, y * 7 - z * 13 + 50) > (kind.Boss ? 0.3f : 0.42f)) continue;
                cells.Add(centre + new Vector3Int(x, y, z));
            }
            mesh = SeaArt.Voxels(cells, size, size * 0.05f);
            mesh.bounds = new Bounds(mesh.bounds.center, mesh.bounds.size + Vector3.one * 7f); // 飞开以后还在画面里就别剔掉
            mesh.hideFlags = HideFlags.DontUnloadUnusedAsset;
            return clouds[key] = mesh;
        }

        // ---------------------------------------------------------------- 出招

        public void Windup(Vector3 toward) => this.toward = toward;

        // 甩出去的第 i 件：从身上某个部件那里走，那件少一会儿再长回来；没有能甩的就从嘴边或正面出去。
        public NoiseLook.Thrown Throw(Transform body, int i)
        {
            chomp = 1f;
            var words = Kind.Words[i % Kind.Words.Length];
            var face = Quaternion.LookRotation(-Root.forward, Root.up);
            if (thrown.Length == 0 || i >= thrown.Length) return new NoiseLook.Thrown(body, Mouth, face, 0.45f, words);
            var p = thrown[(i * 5 + 1) % thrown.Length];
            if (p.Gone >= 0f) return new NoiseLook.Thrown(body, Mouth, face, 0.45f, words);
            p.Gone = 0f;
            return new NoiseLook.Thrown(body, p.T.TransformPoint(Vector3.zero), face, Mathf.Clamp(p.Size * scale, 0.35f, 1f), words);
        }

        // 正面偏上，说话、出招的地方。
        public Vector3 Mouth => Root.TransformPoint(new Vector3(0f, Top * 0.1f / scale, Front * 0.9f / scale));

        public void Restore()
        {
            foreach (var p in parts)
                if (p.Gone >= 0f) p.Gone = Mathf.Max(p.Gone, ThrownFor);
        }

        // ---------------------------------------------------------------- 每帧

        // step：它自己的钟走了多少（定格、倒地时慢）；heat 发红多少；down 倒了多少；wound 蓄势多少；fold 挨打时被撞进去又弹出来；
        // formed 拼好了多少；burst 碎了多少。
        public void Animate(float dt, float step, float clock, float heat, float down, float wound, float fold, float formed, float burst, NoiseMood mood)
        {
            guise = Mathf.MoveTowards(guise, Guise ? 1f : 0f, dt / (Guise ? 0.4f : 0.16f));
            var live = (1f - down) * (1f - 0.8f * guise) * (mood == NoiseMood.Asleep ? 0.35f : 1f);
            stride += step * (3f + 7f * Walk);

            // 嘴：蓄势张大，甩出东西的那一下咬合，用弹簧，张开会过头一点。
            chomp = Mathf.MoveTowards(chomp, 0f, dt / 0.22f);
            var want = guise > 0.5f ? 0f : mood == NoiseMood.Dizzy || mood == NoiseMood.Dying ? 0.9f
                : Mathf.Lerp(Mathf.Max(Kind.Agape + 0.06f * Mathf.Sin(clock * 1.9f), heat * 0.35f), 1f, wound) * (1f - chomp);
            var sub = Mathf.Min(dt, 0.05f) / 3f;
            for (var i = 0; i < 3; i++)
            {
                openSpeed += ((want - open) * 260f - openSpeed * 17f) * sub;
                open += openSpeed * sub;
            }

            var pace = 1f + heat + 1.6f * wound;
            if (Kind.Turns != 0f)
            {
                turned += step * Kind.Turns * pace * (1f - down * 0.9f);
                Root.localRotation = Quaternion.AngleAxis(turned, axle);
            }
            foreach (var p in parts) Move(p, dt, step, clock, live, heat, down, wound, fold, pace);
            foreach (var p in parts) Put(p, dt, down, fold, formed, burst);

            pixels.enabled = Missing || burst > 0f || formed < 1f || Skin.GetFloat(LooseId) > 0.02f;
            Paint(heat, burst, formed);
        }

        void Move(Part p, float dt, float step, float t, float live, float heat, float down, float wound, float fold, float pace)
        {
            if (p.Gone >= 0f && (p.Gone += dt) >= ThrownFor + Regrown) p.Gone = -1f;
            var s = p.Seed;
            var move = Vector3.zero;
            var turn = Quaternion.identity;
            switch (p.Act)
            {
                case Act.Core:
                    // 弱点：跳得比别处明显，倒地时往外露。
                    move = Vector3.forward * (0.1f * p.Size * down);
                    turn = Quaternion.AngleAxis(t * 40f, Vector3.up);
                    break;
                case Act.Lid:
                    turn = Quaternion.Euler(-68f * open, 0f, 3f * Mathf.Sin(t * 2.3f) * open);
                    break;
                case Act.Jaw:
                    // 有的模型动的是下巴，有的是上颚：看网格在转轴的哪一边。
                    turn = Quaternion.Euler(p.Middle.y >= 0f ? -34f * open : 30f * open, 0f, 0f);
                    break;
                case Act.Press:
                    // 压板：张嘴时提起来，咬合时砸到底。
                    move = Vector3.up * ((open - Kind.Agape) * 0.3f * p.Size);
                    break;
                case Act.Tongue:
                    move = Vector3.forward * ((0.12f * Mathf.Sin(t * 1.6f + s) + 0.55f * wound) * p.Size * open);
                    turn = Quaternion.Euler(8f * Mathf.Sin(t * 2.1f + s) * live, 14f * Mathf.Sin(t * 1.4f + s) * live, 0f);
                    break;
                case Act.Wing:
                    turn = Quaternion.Euler(0f, 0f, p.Side * (Mathf.Sin(t * (1.8f + 4f * heat)) * (9f + 12f * heat) * live + 24f * wound - 26f * down));
                    break;
                case Act.Hand:
                    move = new Vector3(Mathf.Sin(t * 0.9f + s), Mathf.Sin(t * 1.3f + s * 2f), 0f) * (0.05f * p.Size * live) + (toward * 0.5f + p.Out * 0.3f) * (wound * 0.45f * p.Size);
                    turn = Quaternion.Euler(-14f * wound, 0f, (7f * Mathf.Sin(t * 1.1f + s) + 10f * wound * p.Side) * live);
                    break;
                case Act.Arm:
                    turn = Quaternion.Euler(Mathf.Sin(stride + (p.Side > 0f ? 0f : Mathf.PI)) * (4f + 24f * Walk) * live - 70f * wound + 60f * chomp, 0f, p.Side * (4f * Mathf.Sin(t * 1.7f + s) * live - 10f * down));
                    break;
                case Act.Sign:
                    move = Vector3.up * (Mathf.Abs(Mathf.Sin(t * 2.6f + s)) * 0.05f * p.Size * live);
                    turn = Quaternion.Euler(0f, 0f, 7f * Mathf.Sin(t * 2.6f + s) * live);
                    break;
                case Act.Leg:
                    turn = Quaternion.Euler(Mathf.Sin(stride + p.Index * Mathf.PI * (p.Side > 0f ? 1f : 0.93f) + (p.Side > 0f ? 0f : Mathf.PI)) * 30f * Walk * live, 0f, -p.Side * 14f * down);
                    break;
                case Act.Eye:
                    move = new Vector3(Mathf.Sin(t * 0.7f + seed), 0.5f * Mathf.Sin(t * 0.9f + seed * 2f), 0f) * (0.04f * p.Size * live);
                    break;
                case Act.Ring:
                    // 加载环：一圈里先快后慢，不是匀速。
                    p.Spin += step * (50f + 45f * (1f + Mathf.Sin(t * 1.9f + s))) * pace * (p.Index % 2 == 0 ? 1f : -0.7f) * (1f - 0.85f * down) * (1f - guise);
                    turn = Quaternion.AngleAxis(p.Spin, p.Axis);
                    break;
                case Act.Cell:
                {
                    // 每隔一阵翻一次面；蓄势时一格一格往前顶。
                    var beat = Mathf.Repeat(t * 0.19f * pace + s * 0.37f, 1f);
                    var flip = beat < 0.1f ? Ease.InOutCubic(beat / 0.1f) : 0f;
                    turn = Quaternion.AngleAxis(360f * flip * (live > 0.3f ? 1f : 0f), Vector3.up);
                    move = Vector3.forward * (0.16f * p.Size * wound * (0.4f + 0.6f * Mathf.Abs(Mathf.Sin(t * 9f + s))));
                    break;
                }
                case Act.Shell:
                {
                    p.Spin += step * (14f + 9f * p.Index) * pace * (p.Index % 2 == 0 ? 1f : -1f);
                    // 每层各说各的：不时跳到别处去一下。
                    var tick = Mathf.FloorToInt(t * 3.2f + p.Index * 0.4f);
                    var jump = DungeonWorld.Hash(tick, p.Index * 7 + 3) > 0.86f - 0.2f * heat ? 1f : 0f;
                    move = new Vector3(DungeonWorld.Hash(tick, p.Index + 20) - 0.5f, DungeonWorld.Hash(p.Index + 31, tick) - 0.5f, 0f) * (jump * 0.22f * p.Size * live);
                    turn = Quaternion.AngleAxis(p.Spin, p.Index % 3 == 0 ? Vector3.up : p.Index % 3 == 1 ? new Vector3(0.5f, 0.86f, 0f) : new Vector3(-0.4f, 0.8f, 0.45f));
                    break;
                }
                case Act.Page:
                    move = new Vector3(Mathf.Sin(t * 0.8f + s), Mathf.Sin(t * 1.15f + s * 1.3f), 0.5f * Mathf.Sin(t * 0.6f + s * 0.7f)) * (0.035f * p.Size * live) + (p.Out * 0.22f + toward * 0.12f) * (wound * p.Size);
                    turn = Quaternion.Euler(4f * Mathf.Sin(t * 0.9f + s) * live, 5f * Mathf.Sin(t * 0.7f + s) * live, 5f * Mathf.Sin(t * 1.05f + s) * live + (DungeonWorld.Hash(p.Index, 4) - 0.5f) * 26f * wound);
                    break;
                case Act.Tail:
                {
                    // 横着的尾鳍上下拍（鲸），别的左右摆。
                    var swing = 9f * Mathf.Sin(t * 2f * (1f + 0.5f * Walk) - p.Index * 0.6f) * live;
                    turn = p.Long == Vector3.right ? Quaternion.Euler(swing, 0f, 0f) : Quaternion.Euler(3f * Mathf.Sin(t * 1.6f - p.Index * 0.5f) * live, swing, 0f);
                    break;
                }
                case Act.Head:
                    turn = Quaternion.Euler(-10f * wound + 12f * chomp + 14f * down, 7f * Mathf.Sin(t * 0.6f + s) * live, 3f * Mathf.Sin(t * 0.8f + s) * live);
                    break;
                default:
                    move = Vector3.up * (0.03f * p.Size * Mathf.Sin(t * 1.6f + s) * live);
                    turn = Quaternion.Euler(0f, 0f, 2.5f * Mathf.Sin(t * 1.2f + s) * live);
                    break;
            }
            // 倒着的时候各自往一边耷拉。
            if (down > 0f && p.Act != Act.Core && p.Act != Act.Ring) turn *= Quaternion.Euler((DungeonWorld.Hash(p.Index, 12) - 0.5f) * 18f * down, 0f, (DungeonWorld.Hash(p.Index, 14) - 0.5f) * 24f * down);
            p.Moved = move;
            p.Turned = turn;
        }

        void Put(Part p, float dt, float down, float fold, float formed, float burst)
        {
            if (p.T == null) return;                     // 已经飞走（Scatter）
            var at = p.At + p.Moved;
            var turn = p.Turned * p.Turn;
            if (p.Lead != null)
            {
                // 绕着领头那件的转轴一起走。
                var pivot = p.Lead.At;
                at = pivot + p.Lead.Moved + p.Lead.Turned * (at - pivot);
                turn = p.Lead.Turned * turn;
            }
            at += p.Out * (0.16f * fold * Mathf.Max(0.25f, Radius / scale * 0.5f));
            turn = Quaternion.Slerp(Quaternion.identity, Quaternion.AngleAxis(24f, new Vector3(p.Out.y, -p.Out.x, 0.3f).normalized), Mathf.Abs(fold)) * turn;
            var size = p.Gone < 0f ? 1f : p.Gone < ThrownFor ? 0f : Ease.OutBack(Mathf.Clamp01((p.Gone - ThrownFor) / Regrown));
            if (p.Lead != null && p.Lead.Gone >= 0f) size = Mathf.Min(size, p.Lead.Gone < ThrownFor ? 0f : 1f);
            if (p.Act == Act.Core) size *= 1f + 0.05f * Mathf.Sin(Time.unscaledTime * 3.4f) + 0.14f * down;
            if (p.Act == Act.Tongue) size *= Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.08f, 0.35f, open));
            if (formed < 1f)
            {
                // 从四周飞拢过来，各有先后。
                var k = Mathf.Clamp01(formed * 1.5f - 0.5f * DungeonWorld.Hash(p.Index + 3, (int)p.Act + 9));
                at += p.Out * (1.4f / scale * (1f - Ease.OutCubic(k)));
                size *= Mathf.Clamp01(k * 1.4f);
            }
            var shape = p.Scale * size;
            if (p.Act == Act.Eye)
            {
                var blink = Mathf.Repeat(Time.unscaledTime * 0.29f + p.Seed * 0.31f, 1f) < 0.035f || down > 0.6f;
                shape.y *= blink ? 0.12f : 1f;
            }
            p.T.localPosition = at;
            p.T.localRotation = turn;
            p.T.localScale = shape;
        }

        // 每份材质照抄 NoiseLook 写在 Skin 上的那些数。
        void Paint(float heat, float burst, float formed)
        {
            var gone = Mathf.Max(burst, formed < 1f ? 1f - Ease.OutCubic(formed) : 0f);
            float clock = Skin.GetFloat(ClockId), jitter = Skin.GetFloat(JitterId), loose = Skin.GetFloat(LooseId), dim = Skin.GetFloat(DimId),
                calm = Skin.GetFloat(CalmId), frost = Skin.GetFloat(FrostId);
            Color hit = Skin.GetColor(HitId), tint = Skin.GetColor(TintId);
            var root = (Vector4)Root.position;
            root.w = Root.lossyScale.x;
            var right = (Vector4)Root.right;
            // 伪装着几乎不跳格；看得很仔细才会发现哪里不对。
            var alert = heat * (1f - guise);
            jitter *= 1f - 0.75f * guise;
            foreach (var m in looks)
            {
                m.SetFloat(ClockId, clock);
                m.SetFloat(AlertId, alert);
                m.SetFloat(JitterId, jitter);
                m.SetFloat(LooseId, loose);
                m.SetFloat(DimId, dim);
                m.SetFloat(CalmId, calm);
                m.SetFloat(FrostId, frost);
                m.SetFloat(BurstId, gone);
                m.SetColor(HitId, hit);
                m.SetColor(TintId, tint);
                m.SetVector(RootId, root);
                m.SetVector(RightId, right);
            }
        }

        // ---------------------------------------------------------------- 碎掉

        public Transform Pixels => pixels.transform;

        // 部件各自飞出去，落到 floor 上，挂到 keep 下；身体一格一格消掉（_Burst）。
        public void Scatter(Transform keep, Vector3 direction, float floor)
        {
            foreach (var p in parts)
            {
                if (p.T == null || !p.T.gameObject.activeSelf) continue;
                var part = p.T;
                p.T = null;
                var way = Root.rotation * p.Out;
                var v = way * UnityEngine.Random.Range(2.4f, 4.2f) + Vector3.up * UnityEngine.Random.Range(1.2f, 2.8f) + direction;
                var axis = UnityEngine.Random.onUnitSphere;
                var spin = UnityEngine.Random.Range(240f, 620f);
                var start = part.rotation;
                NoiseLook.Fly(part, keep, v, 8f, 0.4f, Kind.Boss ? 0.95f : 0.65f, 0.35f, (s, t) => part.rotation = Quaternion.AngleAxis(spin * s, axis) * start, floor).Forget();
            }
        }
    }
}
