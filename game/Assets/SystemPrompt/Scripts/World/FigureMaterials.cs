using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace SystemPrompt.World
{
    // 能用的人物外观，读自 Resources/World/People/<look>/<look>.json。
    public sealed class PersonLook
    {
        public string id, name, gender;       // gender：female male
        public string[] who;                  // 属于哪类人：student adult elder child staff
        public bool crowd;                    // 可以当路人（json 的 tags 里有 crowd）
        public string[] variants;             // 配色变体的名字
        public float height;                  // 米
    }

    public static class People
    {
        static readonly string[] Kinds = { "student", "adult", "elder", "child", "staff" };
        static List<PersonLook> all;

        public static IReadOnlyList<PersonLook> All
        {
            get
            {
                if (all != null) return all;
                all = new List<PersonLook>();
                foreach (var json in Resources.LoadAll<TextAsset>(PersonModel.Folder.TrimEnd('/')))
                {
                    var data = JsonUtility.FromJson<PersonData>(json.text);
                    if (data == null || string.IsNullOrEmpty(data.look)) continue;
                    var tags = data.tags ?? Array.Empty<string>();
                    all.Add(new PersonLook
                    {
                        id = data.look,
                        name = string.IsNullOrEmpty(data.name) ? data.look : data.name,
                        gender = data.sex == "m" ? "male" : "female",
                        who = Array.FindAll(tags, t => Array.IndexOf(Kinds, t) >= 0),
                        crowd = Array.IndexOf(tags, "crowd") >= 0,
                        variants = data.variants == null ? Array.Empty<string>() : Array.ConvertAll(data.variants, v => v.name),
                        height = data.height,
                    });
                }
                return all;
            }
        }

        public static PersonLook Find(string id)
        {
            foreach (var look in All)
                if (look.id == id) return look;
            return null;
        }

        // 能当路人的外观；who 是 any 或空就全要。一个都没有时是空表。
        public static List<PersonLook> Crowd(string who)
        {
            var found = new List<PersonLook>();
            foreach (var look in All)
                if (look.crowd && (string.IsNullOrEmpty(who) || who == "any" || Array.IndexOf(look.who, who) >= 0)) found.Add(look);
            return found;
        }
    }

    // 人身上要从外面知道的几件事，WorldSky 每帧写。
    public static class FigureLight
    {
        public static Camera View;                                   // 远近分级按它算；空着用 Camera.main
        public static Vector3 ToSun = Vector3.up;                    // 指向太阳（夜里是月亮），看人站没站在影子里
        public static Vector3 Wind = new Vector3(0.5f, 0f, 0.3f);    // 米/秒，头发和裙摆用
        public static bool Indoors;                                  // 室内：头顶的天花板不算挡住太阳
        public static Func<Vector3, float?> Water;                   // 这一点底下的水面多高，钓线垂到那儿；没有水是 null
        // 着色器改从 _City… 全局量取光以后用不上了；WorldSky.Figures 还在写，那边删了这里就能删。
        public static Color Sun = Color.white, Shade = Color.gray;

        static int frame = -1;
        static Vector3 eye;
        static bool seen;

        // 每帧头一个要用的人算一次。
        static void Refresh()
        {
            if (frame == Time.frameCount) return;
            frame = Time.frameCount;
            var camera = View != null ? View : Camera.main;
            seen = camera != null;
            if (seen) eye = camera.transform.position;
        }

        // 离镜头多远；没有镜头就当在跟前。
        internal static float Away(Vector3 at) { Refresh(); return seen ? Vector3.Distance(at, eye) : 0f; }
        internal static Vector3 Eye { get { Refresh(); return eye; } }
    }

    // 一个外观一种配色的全部材质，穿成这样的人共用。每个人自己的（在不在影子里、头在哪、贴近镜头淡出）走属性块。
    sealed class PersonSkin
    {
        static readonly string[] Kinds = { "cloth", "skin", "face", "eye", "hair", "leather", "metal", "flat" };
        static readonly int Base = Shader.PropertyToID("_Base"), Shade = Shader.PropertyToID("_Shade"), Ink = Shader.PropertyToID("_Ink"),
            Edge = Shader.PropertyToID("_Edge"), Soft = Shader.PropertyToID("_Soft"), InkWidth = Shader.PropertyToID("_InkWidth"),
            Gloss = Shader.PropertyToID("_Gloss"), Kind = Shader.PropertyToID("_Kind"), Through = Shader.PropertyToID("_Through"),
            Cutoff = Shader.PropertyToID("_Cutoff"), Cull = Shader.PropertyToID("_Cull"), SrcBlend = Shader.PropertyToID("_SrcBlend"),
            DstBlend = Shader.PropertyToID("_DstBlend"), ZWrite = Shader.PropertyToID("_ZWrite"), ToMask = Shader.PropertyToID("_ToMask"),
            Under = Shader.PropertyToID("_Under"), Near = Shader.PropertyToID("_Near"), Sheer = Shader.PropertyToID("_Sheer"), Weave = Shader.PropertyToID("_Weave"),
            Pitch = Shader.PropertyToID("_Pitch"), Grain = Shader.PropertyToID("_Grain"), Sheen = Shader.PropertyToID("_Sheen"),
            SheenNarrow = Shader.PropertyToID("_SheenNarrow"), SheenAcross = Shader.PropertyToID("_SheenAcross"), Glow = Shader.PropertyToID("_Glow"),
            Relief = Shader.PropertyToID("_Relief"), Yarn = Shader.PropertyToID("_Yarn"), Two = Shader.PropertyToID("_Two"), Wide = Shader.PropertyToID("_Wide");
        // 同一个着色器少几遍的两个版本：一个人二十来种材质，一遍就是一次绘制，用不着的不画。
        static Shader whole, plain, detail, strand;
        // 六七米外看不出来的小件：那一档网格上不画。
        static readonly HashSet<string> Fine = new HashSet<string> { "face_teeth", "face_tongue", "face_crease", "face_lower", "face_lipline", "face_line", "face_shine" };
        static Material nothing;
        // 穿的材质由 PersonModel 管：没人穿久了连贴图一起收（Drop），别处的 UnloadUnusedAssets 不许动。
        const HideFlags Kept = HideFlags.DontUnloadUnusedAsset;

        readonly PersonModel model;
        readonly PersonVariant variant;
        readonly Dictionary<string, Material> made = new Dictionary<string, Material>();
        readonly Dictionary<StrandSet, Material> strands = new Dictionary<StrandSet, Material>();
        readonly Dictionary<Renderer, Material[]> worn = new Dictionary<Renderer, Material[]>(), coarse = new Dictionary<Renderer, Material[]>();
        Texture2D palette;                                       // 变体重涂的那张 flat

        public PersonSkin(PersonModel model, string variant)
        {
            this.model = model;
            if (string.IsNullOrEmpty(variant)) return;
            this.variant = Array.Find(model.Data.variants ?? Array.Empty<PersonVariant>(), v => v.name == variant);
            if (this.variant == null) Debug.LogError($"人物 {model.Data.look} 没有配色变体 {variant}");
        }

        public void Drop()
        {
            foreach (var m in made.Values)
                if (m != null) UnityEngine.Object.Destroy(m);
            foreach (var m in strands.Values)
                if (m != null) UnityEngine.Object.Destroy(m);
            if (palette != null) UnityEngine.Object.Destroy(palette);
        }

        // 模型里这一件（预制体上的）该穿的材质，次序跟着材质槽。
        public Material[] For(Renderer part)
        {
            if (worn.TryGetValue(part, out var set)) return set;
            return worn[part] = Array.ConvertAll(part.sharedMaterials, m => Make(m == null ? "" : m.name));
        }

        // 同一件离远一点时穿的：小件换成什么也不画的材质。
        public Material[] Coarse(Renderer part)
        {
            if (coarse.TryGetValue(part, out var set)) return set;
            var full = For(part);
            var names = part.sharedMaterials;
            set = Array.ConvertAll(full, m => m);
            for (var i = 0; i < set.Length; i++)
                if (names[i] != null && Fine.Contains(names[i].name)) set[i] = Nothing();
            return coarse[part] = set;
        }

        static Material Nothing()
        {
            if (nothing != null) return nothing;
            nothing = new Material(detail) { name = "不画", hideFlags = Kept };
            nothing.SetShaderPassEnabled("ForwardBase", false);
            nothing.SetShaderPassEnabled("Always", false);
            return nothing;
        }

        // 长在这种材质上的丝用的材质：颜色跟着底下的走，配色变体也是。
        public Material Strand(StrandSet set)
        {
            if (strands.TryGetValue(set, out var material)) return material;
            var under = Make(set.Data.material);
            if (strand == null) strand = Resources.Load<Shader>("Shaders/PersonStrands");
            if (under == null || strand == null)
            {
                Debug.LogError($"人物 {model.Data.look} 的丝 {set.Data.name} 画不了：缺材质 {set.Data.material} 或着色器 PersonStrands");
                return strands[set] = null;
            }
            material = new Material(strand) { name = $"{under.name} 丝", hideFlags = Kept };
            foreach (var id in new[] { Base, Shade, Under }) material.SetColor(id, under.GetColor(id));
            material.SetFloat(Edge, under.GetFloat(Edge));
            material.SetFloat(Soft, set.Data.soft);
            material.SetFloat(Relief, set.Data.relief);
            material.SetFloat(Yarn, set.Data.yarn ? 1f : 0f);
            material.SetFloat(Two, set.Data.two ? 1f : 0f);
            material.SetFloat(Wide, set.Data.wide);
            return strands[set] = material;
        }

        // 三个版本备齐，缺一个都不行。
        static bool Ready()
        {
            if (whole != null) return true;
            plain = Resources.Load<Shader>("Shaders/PersonPlain");
            detail = Resources.Load<Shader>("Shaders/PersonDetail");
            whole = Resources.Load<Shader>("Shaders/Person");
            if (whole != null && plain != null && detail != null) return true;
            Debug.LogError("找不到着色器 Resources/Shaders/ 里的 Person、PersonPlain、PersonDetail");
            whole = null;
            return false;
        }

        Material Make(string name)
        {
            if (made.TryGetValue(name, out var material)) return material;
            var data = Array.Find(model.Data.materials, m => m.name == name);
            if (data == null)
            {
                Debug.LogError($"人物 {model.Data.look}：{model.Data.look}.json 里没有材质 {name}");
                return made[name] = null;
            }
            if (!Ready()) return made[name] = null;
            var paint = variant?.set == null ? null : Array.Find(variant.set, p => p.material == name);
            string Pick(string mine, string theirs) => string.IsNullOrEmpty(mine) ? theirs : mine;
            // 画在脸上的线条、眼珠不描边、不投影；补洞的（眼白、口腔）要留在深度图里，不然洞边会描出一道亮边。
            bool inked = data.inkWidth > 0f, peeks = data.through > 0f, painted = data.blend == "blend" || data.kind == "flat" && name != "face_mouth";
            material = new Material(painted && !inked ? detail : peeks ? whole : plain) { name = $"{model.Data.look} {name}{(variant == null ? "" : " " + variant.name)}", hideFlags = Kept };
            var tex = Pick(paint?.tex, data.tex);
            if (name == PersonModel.Flat && variant != null) material.mainTexture = Palette();
            else if (!string.IsNullOrEmpty(tex)) material.mainTexture = model.Texture(tex);
            material.SetColor(Base, Hex(Pick(paint?.@base, data.@base)));
            material.SetColor(Shade, Hex(Pick(paint?.shade, data.shade)));
            material.SetColor(Ink, Hex(data.ink));
            var under = Pick(paint?.under, data.under);
            if (!string.IsNullOrEmpty(under)) material.SetColor(Under, Hex(under));
            material.SetFloat(Near, data.near);
            if (!string.IsNullOrEmpty(data.sheer)) material.SetColor(Sheer, Hex(data.sheer));       // Hex 的 alpha 是 1：料子是薄的
            if (!string.IsNullOrEmpty(data.weave))
            {
                material.SetTexture(Weave, PersonModel.Weave(data.weave));
                material.SetFloat(Pitch, data.pitch);
                material.SetFloat(Grain, data.grain);
            }
            if (data.sheenPower > 0f)
            {
                var sheen = Hex(data.sheen);
                sheen.a = data.sheenPower;
                material.SetColor(Sheen, sheen);
                material.SetFloat(SheenNarrow, data.sheenNarrow);
                material.SetFloat(SheenAcross, data.sheenAcross ? 1f : 0f);
            }
            material.SetFloat(Edge, data.edge);
            material.SetFloat(Soft, data.soft);
            material.SetFloat(InkWidth, data.inkWidth);
            material.SetFloat(Gloss, data.gloss);
            material.SetFloat(Through, data.through);
            material.SetFloat(Glow, data.glow);
            if (!inked && !peeks) material.SetShaderPassEnabled("Always", false);
            var kind = Array.IndexOf(Kinds, data.kind);
            if (kind < 0) Debug.LogError($"人物 {model.Data.look} 的材质 {name}：不认识的种类 {data.kind}");
            material.SetFloat(Kind, Mathf.Max(0, kind));
            if (data.kind == "hair") material.SetFloat(Cull, (float)CullMode.Off);
            switch (data.blend)
            {
                case "blend":
                    material.SetFloat(SrcBlend, (float)BlendMode.SrcAlpha);
                    material.SetFloat(DstBlend, (float)BlendMode.OneMinusSrcAlpha);
                    material.SetFloat(ZWrite, 0f);
                    material.renderQueue = (int)RenderQueue.AlphaTest + data.order;
                    break;
                case "cutout":
                    material.SetFloat(Cutoff, 0.5f);
                    material.SetFloat(ToMask, 1f);
                    material.renderQueue = (int)RenderQueue.AlphaTest;
                    break;
            }
            // 要透过头发看见的（眉毛、睫毛）排在头发和发丝后面画（StrandPainter 在半透明的东西之前）。
            if (peeks) material.renderQueue = (int)RenderQueue.Transparent - 300 + data.order;
            return made[name] = material;
        }

        // 远处那张并好的模型一种材质一格颜色，变体照材质的新颜色重涂。格子的排法见 kit/person.py 的 lods。
        Texture Palette()
        {
            var from = model.Texture(PersonModel.Flat) as Texture2D;
            if (from == null) return null;
            if (!from.isReadable)
            {
                Debug.LogError($"人物 {model.Data.look}：tex/flat.png 读不了，配色变体的远景上不了色");
                return from;
            }
            const int Cells = 8;
            var size = from.width / Cells;
            palette = new Texture2D(from.width, from.height, TextureFormat.RGBA32, false) { name = $"{model.Data.look} flat {variant.name}", filterMode = FilterMode.Point };
            var pixels = from.GetPixels32();
            for (var i = 0; i < model.Data.materials.Length; i++)
            {
                var data = model.Data.materials[i];
                var paint = data.name == PersonModel.Flat || variant.set == null ? null : Array.Find(variant.set, p => p.material == data.name);
                if (paint == null) continue;
                Color was = Hex(data.@base), now = string.IsNullOrEmpty(paint.@base) ? was : Hex(paint.@base);
                Color mean = Color.white, own = Color.white;
                if (!string.IsNullOrEmpty(paint.tex))
                {
                    mean = Mean(model.Texture(paint.tex));
                    own = string.IsNullOrEmpty(data.tex) ? Color.white : Mean(model.Texture(data.tex));
                }
                int x0 = i % Cells * size, y0 = (Cells - 1 - i / Cells) * size;
                for (var y = y0; y < y0 + size; y++)
                    for (var x = x0; x < x0 + size; x++)
                    {
                        Color c = pixels[y * from.width + x];
                        for (var k = 0; k < 3; k++) c[k] = Mathf.Clamp01(c[k] / Mathf.Max(0.02f, was[k] * own[k]) * now[k] * mean[k]);
                        pixels[y * from.width + x] = c;
                    }
            }
            palette.SetPixels32(pixels);
            palette.Apply(false, true);
            return palette;
        }

        // 一张贴图不透明处的平均颜色。
        static Color Mean(Texture texture)
        {
            if (texture == null) return Color.white;
            const int Size = 16;
            var target = RenderTexture.GetTemporary(Size, Size, 0, RenderTextureFormat.ARGB32);
            var was = RenderTexture.active;
            Graphics.Blit(texture, target);
            RenderTexture.active = target;
            var read = new Texture2D(Size, Size, TextureFormat.RGBA32, false);
            read.ReadPixels(new Rect(0, 0, Size, Size), 0, 0);
            RenderTexture.active = was;
            RenderTexture.ReleaseTemporary(target);
            var sum = Color.clear;
            foreach (var p in read.GetPixels())
            {
                sum += new Color(p.r * p.a, p.g * p.a, p.b * p.a, p.a);
            }
            UnityEngine.Object.Destroy(read);
            return sum.a > 0.01f ? new Color(sum.r / sum.a, sum.g / sum.a, sum.b / sum.a) : Color.white;
        }

        public static Color Hex(string text) => ColorUtility.TryParseHtmlString(text, out var color) ? color : Color.magenta;
    }
}
