using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

// 大世界的光：时刻、天气、室内和迷宫各是一张调好的表，这里插值后写进 _City* 全局量（CityCommon.cginc），画的事全在着色器里。
namespace SystemPrompt.World
{
    public enum Weather { Clear, Cloudy, Rain }

    // materials.json 的一项做成材质（City*.shader）。kind：opaque ground cutout glass window sign lamp water，另有两种材质表里没有、
    // 按材质名认的（KindOf）：backdrop 室内窗外那块背景板，跟着时间变亮变暗；film 热气、光柱的软贴片，holo 终端投出来的光屏，
    // 这两样表里写的是 glass。
    public static class CityLook
    {
        static readonly string[] Kinds = { "opaque", "ground", "window", "sign", "lamp", "cutout", "backdrop" };
        static readonly string[] BackdropNames = { "backdrop", "outside", "outdoor", "skyboard", "sky_board", "windowview", "window_view", "window_scroll", "scenery" };
        static readonly string[] HoloNames = { "holo" };                                    // 手腕终端投出来的光屏
        static readonly string[] FilmNames = { "steam", "smoke", "vapor", "mist", "beam", "shaft", "godray", "sunray", "lightray", "haze" };
        static readonly string[] Views = { "m_back", "m_view", "m_city" };                  // 教学楼、特别教室和家里窗外的那几张，名字太短，只认整名

        static readonly int Color = Shader.PropertyToID("_Color"), ShadeColor = Shader.PropertyToID("_ShadeColor"), NightId = Shader.PropertyToID("_Night"),
            AlphaId = Shader.PropertyToID("_Alpha"), FilmId = Shader.PropertyToID("_Film"), KindId = Shader.PropertyToID("_Kind"), Cull = Shader.PropertyToID("_Cull"), ToMask = Shader.PropertyToID("_AlphaToMask");

        public static string KindOf(string material, string kind)
        {
            var name = material.ToLowerInvariant();
            if (kind == "glass") return Array.Exists(HoloNames, name.Contains) ? "holo" : Array.Exists(FilmNames, name.Contains) ? "film" : kind;
            return Array.Exists(BackdropNames, name.Contains) || name.EndsWith("sky", StringComparison.Ordinal) || Array.IndexOf(Views, name) >= 0 ? "backdrop" : kind;
        }

        public static Material Make(string kind, Color color, Color shade, Texture tex, float night = 0f, float alpha = 1f)
        {
            var shader = kind is "glass" or "film" or "holo" ? "CityGlass" : kind == "water" ? "CityWater" : "City";
            var s = Resources.Load<Shader>("Shaders/" + shader);
            if (s == null)
            {
                Debug.LogError($"找不到着色器 Resources/Shaders/{shader}");
                return null;
            }
            var m = new Material(s) { enableInstancing = true };
            m.SetColor(Color, color);
            m.SetColor(ShadeColor, shade);
            if (tex != null) m.mainTexture = tex;
            m.SetFloat(NightId, night);
            if (shader != "City")
            {
                m.SetFloat(AlphaId, alpha);
                if (kind != "glass" && shader == "CityGlass") m.SetFloat(FilmId, kind == "holo" ? 2f : 1f);
                if (kind == "holo") m.SetFloat(Cull, (float)CullMode.Off);
                return m;
            }
            var k = Array.IndexOf(Kinds, kind);
            if (k < 0) Debug.LogError($"materials.json 里不认识的 kind：{kind}");
            m.SetFloat(KindId, Mathf.Max(k, 0));
            if (kind != "cutout") return m;
            m.EnableKeyword("CITY_CUTOUT");
            m.SetFloat(Cull, (float)CullMode.Off);
            m.SetFloat(ToMask, 1f);
            m.renderQueue = (int)RenderQueue.AlphaTest;
            m.SetOverrideTag("RenderType", "TransparentCutout");
            return m;
        }
    }

    // 一个时刻的画面。颜色都是 Gamma 空间里直接乘上去的，可以过 1。
    sealed class Tone
    {
        public float At;                                 // 几点，当天的分钟
        public Color Lit, Shade, Fill, Bounce;           // 亮面、背光面乘的颜色；背光面里朝上的再乘天光，朝下的再乘地面反弹
        public Color Top, Mid, Horizon, Anti;            // 天顶、半空、朝太阳那边的地平线、背着太阳那边的
        public Color Halo;                               // 太阳周围的光晕，a 是收得多紧的指数
        public Color CloudLit, CloudMid, CloudDark;
        public Color Low = new Color(0.1f, 0.12f, 0.3f, 0f), High = new Color(1f, 1f, 1f, 0f);   // 调色：暗部、亮部往哪偏，a 偏多少
        public float Fog = 0.0012f, Mist = 0.25f;
        public float Exposure = 1f, Saturation = 1.06f, Contrast = 0.08f, Bloom = 0.55f, Soft = 0.13f;

        public Tone Mix(Tone a, Tone b, float t)
        {
            At = Mathf.Lerp(a.At, b.At, t);
            Lit = Color.LerpUnclamped(a.Lit, b.Lit, t);
            Shade = Color.LerpUnclamped(a.Shade, b.Shade, t);
            Fill = Color.LerpUnclamped(a.Fill, b.Fill, t);
            Bounce = Color.LerpUnclamped(a.Bounce, b.Bounce, t);
            Top = Color.LerpUnclamped(a.Top, b.Top, t);
            Mid = Color.LerpUnclamped(a.Mid, b.Mid, t);
            Horizon = Color.LerpUnclamped(a.Horizon, b.Horizon, t);
            Anti = Color.LerpUnclamped(a.Anti, b.Anti, t);
            Halo = Color.LerpUnclamped(a.Halo, b.Halo, t);
            CloudLit = Color.LerpUnclamped(a.CloudLit, b.CloudLit, t);
            CloudMid = Color.LerpUnclamped(a.CloudMid, b.CloudMid, t);
            CloudDark = Color.LerpUnclamped(a.CloudDark, b.CloudDark, t);
            Low = Color.LerpUnclamped(a.Low, b.Low, t);
            High = Color.LerpUnclamped(a.High, b.High, t);
            Fog = Mathf.Lerp(a.Fog, b.Fog, t);
            Mist = Mathf.Lerp(a.Mist, b.Mist, t);
            Exposure = Mathf.Lerp(a.Exposure, b.Exposure, t);
            Saturation = Mathf.Lerp(a.Saturation, b.Saturation, t);
            Contrast = Mathf.Lerp(a.Contrast, b.Contrast, t);
            Bloom = Mathf.Lerp(a.Bloom, b.Bloom, t);
            Soft = Mathf.Lerp(a.Soft, b.Soft, t);
            return this;
        }
    }

    // 天空、太阳、天气、雾、调色和灯的总入口。core 模块的用法：
    //   sky = WorldSky.Create(世界的根, 相机);        建一次；相机的天空、阴影、镜头后处理都由它装
    //   sky.Enter(place, layouts, root);             每次换场所，资产装好之后：城市按时间，室内用窗光和灯，迷宫各有各的气氛
    //   sky.Step(dt, clock, player.Position);        每帧，相机摆好之后
    //   sky.Show(false) / sky.Show(true);            进战斗和旧迷宫前关掉，回来再开
    public sealed class WorldSky : MonoBehaviour
    {
        // 四月中旬的日出日落（分钟）。
        const float SunRise = 5f * 60 + 20, SunSet = 18f * 60 + 20, MoonRise = 18f * 60 + 30, MoonSet = 5f * 60 + 30;
        const float SunHigh = 58f, MoonHigh = 44f;       // 一天里最高到多少度
        const float ShadowDistance = 90f;

        public static WorldSky Current { get; private set; }

        public float Minutes { get; private set; } = 12 * 60;      // 天空现在画的时刻，跟着钟平滑走；跳着走时一两秒里赶上
        public float Night { get; private set; }                   // 0 白天 – 1 夜里
        public Vector3 ToSun { get; private set; } = Vector3.up;   // 指向太阳（夜里是月亮），人物的影子射线用
        public float Direct { get; private set; }                  // 直射光多分明，0 是没有影子的时候
        public WorldLamps Lamps { get; private set; }
        public WorldFx Fx { get; private set; }

        public float Rain => rain;                                 // 雨下得多大，0–1
        // 不写就按日期来（Forecast）；写了就定住，直到 FollowForecast()。
        public Weather Weather { get => weather; set { weather = value; pinned = true; } }
        public void FollowForecast() => pinned = false;
        public void Pour() { Weather = Weather.Rain; cloudy = Mathf.Max(cloudy, 0.62f); }      // 说下就下，不等云慢慢合上

        Weather weather;
        bool pinned, shown, fresh = true;
        PlaceDef place;
        Camera view;
        Light sun;
        CityLens lens;
        Material skyLook, cloudLook;
        Mesh cloudMesh;
        GameObject clouds;
        Skybox box;
        readonly Tone tone = new Tone(), scratch = new Tone();
        float seconds, cloudy, rain, wet, power = 1f, gust = 1f;
        Vector4 window;          // 室内窗光从哪边来：xz 朝窗外的方向，y 那面墙的坐标，w 有没有窗
        Texture2D openings;      // 那面墙上哪里是玻璃
        (ShadowQuality, float, int, Vector3, ShadowResolution, ShadowProjection) before;

        // ---------------------------------------------------------------- 时刻表

        static Color Hex(string hex, float k = 1f)
        {
            var c = Palette.Hex(hex);
            return new Color(c.r * k, c.g * k, c.b * k, c.a);
        }

        static Color Halo(string hex, float k, float tight) => Hex(hex, k).WithAlpha(tight);

        static readonly Tone[] Day =
        {
            new Tone
            {
                At = 0, Lit = Hex("#5F75CA"), Shade = Hex("#424F9C"), Fill = Hex("#F2F6FF"), Bounce = Hex("#D8D2F0"),
                Top = Hex("#0B1746"), Mid = Hex("#1A2F74"), Horizon = Hex("#3C5196"), Anti = Hex("#2E4286"), Halo = Halo("#000000", 1f, 40f),
                CloudLit = Hex("#6E86CC"), CloudMid = Hex("#43579E"), CloudDark = Hex("#25356F"),
                Fog = 0.0014f, Mist = 0.4f, Exposure = 1f, Saturation = 1.08f, Bloom = 0.9f, Soft = 0.20f, Low = new Color(0.07f, 0.10f, 0.30f, 0.12f),
            },
            new Tone
            {
                At = 3 * 60, Lit = Hex("#5E74CA"), Shade = Hex("#43519E"), Fill = Hex("#F2F6FF"), Bounce = Hex("#D8D2F0"),
                Top = Hex("#081038"), Mid = Hex("#142560"), Horizon = Hex("#2F4384"), Anti = Hex("#253876"), Halo = Halo("#000000", 1f, 40f),
                CloudLit = Hex("#6078C0"), CloudMid = Hex("#384B90"), CloudDark = Hex("#1E2D64"),
                Fog = 0.0014f, Mist = 0.5f, Exposure = 1f, Saturation = 1.08f, Bloom = 0.9f, Soft = 0.22f, Low = new Color(0.06f, 0.09f, 0.28f, 0.12f),
            },
            new Tone
            {
                At = 4 * 60 + 40, Lit = Hex("#7788D4"), Shade = Hex("#5663B0"), Fill = Hex("#F4F4FF"), Bounce = Hex("#DCD2EC"),
                Top = Hex("#1B3080"), Mid = Hex("#4A66B4"), Horizon = Hex("#D9A0A8"), Anti = Hex("#6276B8"), Halo = Halo("#C07060", 0.4f, 12f),
                CloudLit = Hex("#A9A2D4"), CloudMid = Hex("#6E78B8"), CloudDark = Hex("#43528F"),
                Fog = 0.0017f, Mist = 0.9f, Exposure = 1f, Bloom = 0.8f, Soft = 0.22f, Low = new Color(0.10f, 0.12f, 0.32f, 0.10f),
            },
            new Tone
            {
                At = 5 * 60 + 45, Lit = Hex("#FFD9C2", 1.02f), Shade = Hex("#CCC8F0"), Fill = Hex("#F2F4FF"), Bounce = Hex("#FCE6E2"),
                Top = Hex("#3E6FCB"), Mid = Hex("#9DB9E6"), Horizon = Hex("#FFD0A4"), Anti = Hex("#CDC6E6"), Halo = Halo("#FF9A5C", 0.75f, 18f),
                CloudLit = Hex("#FFE3D2"), CloudMid = Hex("#D9C3DE"), CloudDark = Hex("#8F9CD0"),
                Fog = 0.0017f, Mist = 1.3f, Exposure = 1f, Bloom = 0.65f, Soft = 0.20f, Low = new Color(0.16f, 0.16f, 0.36f, 0.06f),
            },
            new Tone
            {
                At = 7 * 60, Lit = Hex("#FFF0DC", 1.04f), Shade = Hex("#E0E7FC"), Fill = Hex("#F4FAFF", 1.02f), Bounce = Hex("#FFF2EA", 1.02f),
                Top = Hex("#2F7CDC"), Mid = Hex("#7FBDF0"), Horizon = Hex("#FBEFDD"), Anti = Hex("#CFE3F5"), Halo = Halo("#FFD9A0", 0.45f, 26f),
                CloudLit = Hex("#FFFAF0"), CloudMid = Hex("#DFE8F6"), CloudDark = Hex("#A8BEE4"),
                Fog = 0.0015f, Mist = 0.8f, Bloom = 0.55f,
            },
            new Tone
            {
                At = 9 * 60 + 30, Lit = Hex("#FFFBF1", 1.02f), Shade = Hex("#E2EAFC"), Fill = Hex("#F2FAFF", 1.02f), Bounce = Hex("#FFF6EE", 1.02f),
                Top = Hex("#2376E2"), Mid = Hex("#64B4F4"), Horizon = Hex("#D9EFFA"), Anti = Hex("#C6E4F8"), Halo = Halo("#FFF2D2", 0.30f, 36f),
                CloudLit = Hex("#FFFFFF"), CloudMid = Hex("#DFECFA"), CloudDark = Hex("#A9C6EC"),
            },
            new Tone
            {
                At = 12 * 60, Lit = Hex("#FFFDF6", 1.02f), Shade = Hex("#E5EDFD"), Fill = Hex("#F0FAFF", 1.04f), Bounce = Hex("#FFF8F0", 1.03f),
                Top = Hex("#1F70E0"), Mid = Hex("#58AEF4"), Horizon = Hex("#CDEBFB"), Anti = Hex("#BFE2F9"), Halo = Halo("#FFF8E4", 0.26f, 42f),
                CloudLit = Hex("#FFFFFF"), CloudMid = Hex("#DCEBFB"), CloudDark = Hex("#A2C4EE"),
            },
            new Tone
            {
                At = 15 * 60 + 15, Lit = Hex("#FFF8E8", 1.03f), Shade = Hex("#E1E7FA"), Fill = Hex("#F2F8FF", 1.02f), Bounce = Hex("#FFF4E8", 1.02f),
                Top = Hex("#2674DA"), Mid = Hex("#66B0EE"), Horizon = Hex("#E8EFE6"), Anti = Hex("#C8E2F6"), Halo = Halo("#FFEFC8", 0.32f, 30f),
                CloudLit = Hex("#FFFEF8"), CloudMid = Hex("#E2EAF6"), CloudDark = Hex("#A8C0E6"),
            },
            new Tone
            {
                At = 17 * 60 + 5, Lit = Hex("#FFE6C2", 1.06f), Shade = Hex("#FAF2EC", 1.07f), Fill = Hex("#ECF4FF"), Bounce = Hex("#FFE8D6", 1.04f),
                Top = Hex("#3C7AD2"), Mid = Hex("#98BEE8"), Horizon = Hex("#FFE2AE"), Anti = Hex("#DAD8EE"), Halo = Halo("#FFBE70", 0.48f, 16f),
                CloudLit = Hex("#FFF2D8"), CloudMid = Hex("#EDD4D8"), CloudDark = Hex("#A9AAD6"),
                Fog = 0.0014f, Mist = 0.5f, Exposure = 1.02f, Saturation = 1.06f, Bloom = 0.65f, Soft = 0.16f, High = new Color(1f, 0.97f, 0.89f, 0.3f),
            },
            new Tone
            {
                At = 17 * 60 + 50, Lit = Hex("#FFD2A4", 1.07f), Shade = Hex("#EFE2E0", 1.06f), Fill = Hex("#EAEEFF"), Bounce = Hex("#FFDCCA", 1.02f),
                Top = Hex("#3F68BE"), Mid = Hex("#B4A2D0"), Horizon = Hex("#FFC284"), Anti = Hex("#CFB0D2"), Halo = Halo("#FFA25C", 0.55f, 14f),
                CloudLit = Hex("#FFD6AA"), CloudMid = Hex("#EAA6AE"), CloudDark = Hex("#8A80C0"),
                Fog = 0.0015f, Mist = 0.6f, Exposure = 1.04f, Saturation = 1.07f, Bloom = 0.75f, Soft = 0.18f, High = new Color(1f, 0.95f, 0.87f, 0.35f),
                Low = new Color(0.20f, 0.12f, 0.36f, 0.05f),
            },
            new Tone
            {
                At = 18 * 60 + 20, Lit = Hex("#FFD3B8", 1.07f), Shade = Hex("#CCC8F4", 1.07f), Fill = Hex("#EEF0FF"), Bounce = Hex("#F6D6DE"),
                Top = Hex("#2C4EA6"), Mid = Hex("#8C84C8"), Horizon = Hex("#FF9E74"), Anti = Hex("#A890CA"), Halo = Halo("#FF8858", 0.5f, 10f),
                CloudLit = Hex("#FFB498"), CloudMid = Hex("#CC86AC"), CloudDark = Hex("#6660A8"),
                Fog = 0.0018f, Mist = 0.6f, Exposure = 1.05f, Saturation = 1.09f, Bloom = 0.8f, Soft = 0.18f, Low = new Color(0.16f, 0.12f, 0.38f, 0.08f),
            },
            new Tone
            {
                At = 18 * 60 + 50, Lit = Hex("#98A3EC"), Shade = Hex("#7480D4"), Fill = Hex("#EEF2FF"), Bounce = Hex("#E8D4EC"),
                Top = Hex("#1D3A92"), Mid = Hex("#5C6FC4"), Horizon = Hex("#EE9C98"), Anti = Hex("#7484CC"), Halo = Halo("#E0705C", 0.35f, 8f),
                CloudLit = Hex("#C89CC4"), CloudMid = Hex("#7E78BC"), CloudDark = Hex("#434E98"),
                Fog = 0.0016f, Mist = 0.5f, Exposure = 1f, Saturation = 1.07f, Bloom = 0.9f, Soft = 0.20f, Low = new Color(0.10f, 0.12f, 0.36f, 0.10f),
            },
            new Tone
            {
                At = 19 * 60 + 40, Lit = Hex("#6B81D6"), Shade = Hex("#4C5AAC"), Fill = Hex("#F0F4FF"), Bounce = Hex("#DCD2EE"),
                Top = Hex("#0F1F5C"), Mid = Hex("#26408E"), Horizon = Hex("#5A6CB0"), Anti = Hex("#3C529C"), Halo = Halo("#000000", 1f, 20f),
                CloudLit = Hex("#7E92D4"), CloudMid = Hex("#4C60A8"), CloudDark = Hex("#2B3C7C"),
                Fog = 0.0014f, Mist = 0.4f, Exposure = 1f, Saturation = 1.08f, Bloom = 0.9f, Soft = 0.20f, Low = new Color(0.08f, 0.11f, 0.32f, 0.12f),
            },
            new Tone
            {
                At = 24 * 60, Lit = Hex("#5F75CA"), Shade = Hex("#424F9C"), Fill = Hex("#F2F6FF"), Bounce = Hex("#D8D2F0"),
                Top = Hex("#0B1746"), Mid = Hex("#1A2F74"), Horizon = Hex("#3C5196"), Anti = Hex("#2E4286"), Halo = Halo("#000000", 1f, 40f),
                CloudLit = Hex("#6E86CC"), CloudMid = Hex("#43579E"), CloudDark = Hex("#25356F"),
                Fog = 0.0014f, Mist = 0.4f, Exposure = 1f, Saturation = 1.08f, Bloom = 0.9f, Soft = 0.20f, Low = new Color(0.07f, 0.10f, 0.30f, 0.12f),
            },
        };

        // 亮着灯的窗占多少，按钟点。
        static readonly AnimationCurve Homes = Line((0, 0.28f), (90, 0.14f), (180, 0.08f), (270, 0.10f), (345, 0.24f), (400, 0.16f), (1050, 0.10f), (1110, 0.40f), (1200, 0.66f), (1320, 0.58f), (1440, 0.28f));

        // 迷宫不看钟点，各一张。云端回廊：云海上的晴天；静默书库：地底的暖灯和冷雾；回收站：发绿的工业照明。
        static readonly Tone MazeCloud = new Tone
        {
            Lit = Hex("#FFFDF8", 1.02f), Shade = Hex("#FCFFF8", 1.06f), Fill = Hex("#F2FAFF", 1.03f), Bounce = Hex("#F2F6FF", 1.05f),
            Top = Hex("#2C62D8"), Mid = Hex("#6FB6F8"), Horizon = Hex("#EAF6FF"), Anti = Hex("#DCEBFF"), Halo = Halo("#FFF4DC", 0.34f, 24f),
            CloudLit = Hex("#FFFFFF"), CloudMid = Hex("#E2EEFF"), CloudDark = Hex("#A8C2F4"),
            Fog = 0.0065f, Mist = 1.6f, Bloom = 0.7f, Soft = 0.24f,
        };
        static readonly Tone MazeLibrary = new Tone
        {
            Lit = Hex("#C2CAF0"), Shade = Hex("#8A86C2"), Fill = Hex("#ECF0FF"), Bounce = Hex("#F2D8D2"),
            Top = Hex("#10163C"), Mid = Hex("#1F2A60"), Horizon = Hex("#3A4684"), Anti = Hex("#33407C"), Halo = Halo("#000000", 1f, 20f),
            CloudLit = Hex("#5A68A8"), CloudMid = Hex("#3C4A88"), CloudDark = Hex("#222E60"),
            Fog = 0.011f, Mist = 0.8f, Saturation = 1.08f, Bloom = 0.95f, Soft = 0.24f, Low = new Color(0.09f, 0.08f, 0.26f, 0.12f),
        };
        static readonly Tone MazeRecycle = new Tone
        {
            Lit = Hex("#E6F2EC"), Shade = Hex("#A6BACC"), Fill = Hex("#E6F6F0"), Bounce = Hex("#F2E0C6"),
            Top = Hex("#10242E"), Mid = Hex("#234650"), Horizon = Hex("#4C7470"), Anti = Hex("#3E6468"), Halo = Halo("#000000", 1f, 20f),
            CloudLit = Hex("#6E8E92"), CloudMid = Hex("#486870"), CloudDark = Hex("#284650"),
            Fog = 0.012f, Mist = 1.2f, Saturation = 1.04f, Bloom = 0.9f, Soft = 0.2f, Low = new Color(0.05f, 0.14f, 0.20f, 0.12f),
        };

        static AnimationCurve Line(params (float At, float Value)[] keys)
        {
            var curve = new AnimationCurve();
            foreach (var (at, value) in keys) curve.AddKey(new Keyframe(at, value));
            for (var i = 0; i < curve.length; i++) curve.SmoothTangents(i, 0f);
            return curve;
        }

        // 这个时刻的画面，写进 into。
        static Tone At(float minutes, Tone into)
        {
            var i = 1;
            while (i < Day.Length - 1 && Day[i].At <= minutes) i++;
            return into.Mix(Day[i - 1], Day[i], Mathf.InverseLerp(Day[i - 1].At, Day[i].At, minutes));
        }

        // 从东边升起、偏南越过、西边落下的一个斜圆；夜里在地平线以下接着走，日月共用。
        static Vector3 Arc(float minutes, float rise, float set, float high)
        {
            float length = Mathf.Repeat(set - rise, 1440f), since = Mathf.Repeat(minutes - rise, 1440f);
            var a = since < length ? since / length * 180f : 180f + (since - length) / (1440f - length) * 180f;
            float c = Mathf.Cos(a * Mathf.Deg2Rad), s = Mathf.Sin(a * Mathf.Deg2Rad), h = high * Mathf.Deg2Rad;
            return new Vector3(c, s * Mathf.Sin(h), -s * Mathf.Cos(h));
        }

        public static float NightAt(float minutes) => WorldClock.NightAt(minutes);

        // ---------------------------------------------------------------- 天气预报

        // 自由行动那四周哪几天不是晴天，写死，读档回来还是同一场雨。From–To 之间下雨（一样就是只阴），前后各阴一阵。
        static readonly (int Month, int Day, int From, int To)[] Skies =
        {
            (4, 11, 0, 0), (4, 12, 13 * 60 + 30, 18 * 60), (4, 15, 0, 0), (4, 18, 19 * 60, 23 * 60 + 30), (4, 21, 0, 0),
            (4, 23, 7 * 60, 12 * 60 + 30), (4, 27, 16 * 60, 20 * 60 + 30), (4, 30, 0, 0), (5, 2, 9 * 60, 15 * 60),
        };

        public static Weather Forecast(int month, int day, int minutes)
        {
            foreach (var s in Skies)
            {
                if (s.Month != month || s.Day != day) continue;
                if (s.From == s.To) return Weather.Cloudy;
                if (minutes >= s.From && minutes < s.To) return Weather.Rain;
                return minutes >= s.From - 150 && minutes < s.To + 90 ? Weather.Cloudy : Weather.Clear;
            }
            return Weather.Clear;
        }

        // ---------------------------------------------------------------- 建和换场所

        public static WorldSky Create(Transform parent, Camera camera)
        {
            var go = new GameObject("Sky");
            go.transform.SetParent(parent, false);
            var sky = go.AddComponent<WorldSky>();
            sky.Build(camera);
            sky.Show(true);
            return Current = sky;
        }

        void Build(Camera camera)
        {
            view = camera;
            sun = new GameObject("Sun").AddComponent<Light>();
            sun.transform.SetParent(transform, false);
            sun.type = LightType.Directional;
            sun.renderMode = LightRenderMode.ForcePixel;
            sun.shadowBias = 0.04f;
            sun.shadowNormalBias = 0.35f;
            sun.shadowNearPlane = 0.2f;
            sun.shadowResolution = LightShadowResolution.VeryHigh;

            skyLook = Load("CitySky");
            camera.clearFlags = CameraClearFlags.Skybox;
            camera.depthTextureMode |= DepthTextureMode.Depth;
            camera.allowHDR = true;
            box = camera.gameObject.AddComponent<Skybox>();
            box.material = skyLook;
            lens = camera.gameObject.AddComponent<CityLens>();

            var atlas = Resources.Load<Texture2D>("World/Sky/clouds");
            if (atlas == null) Debug.LogError("缺云的图集 Resources/World/Sky/clouds.png");
            cloudLook = Load("CityCloud");
            cloudLook.mainTexture = atlas;
            clouds = new GameObject("Clouds", typeof(MeshFilter), typeof(MeshRenderer));
            clouds.transform.SetParent(transform, false);
            clouds.GetComponent<MeshFilter>().sharedMesh = cloudMesh = CloudMesh();
            var r = clouds.GetComponent<MeshRenderer>();
            r.sharedMaterial = cloudLook;
            r.shadowCastingMode = ShadowCastingMode.Off;
            r.receiveShadows = false;
            clouds.SetActive(atlas != null);

            Lamps = new WorldLamps();
            Fx = new WorldFx(transform, camera);
        }

        internal static Material Load(string shader)
        {
            var s = Resources.Load<Shader>("Shaders/" + shader);
            if (s == null) Debug.LogError($"找不到着色器 Resources/Shaders/{shader}");
            return new Material(s) { hideFlags = HideFlags.HideAndDontSave };
        }

        // root 是这个场所的模型，室内用它找窗在哪（glass、window 两种材质）；不给就没有窗光。
        public void Enter(PlaceDef to, IReadOnlyList<Layout> layouts, Transform root = null)
        {
            place = to;
            fresh = true;
            LightsOff = false;
            Lamps.Load(layouts, to.Kind);
            Fx.Enter(to, layouts);
            FindWindows(to.Kind == PlaceKind.Room ? root : null);
        }

        // 室内的模型按材质并成一大块，从网格上分不出一扇扇窗，就站到屋外往里看：四面墙各画一张小图，最先看见的是玻璃的地方就是窗洞，
        // 玻璃最多的那面是窗。太阳照进来的形状（着色器沿光线倒推回这张图）、哪些东西算窗外，都认它。
        void FindWindows(Transform root)
        {
            window = Vector4.zero;
            Destroy(openings);
            openings = null;
            if (root == null) return;
            var pieces = new List<(Mesh Mesh, Matrix4x4 At, int Sub, bool Glass)>();
            var all = new Bounds();
            foreach (var r in root.GetComponentsInChildren<MeshRenderer>())
            {
                var mesh = r.GetComponent<MeshFilter>()?.sharedMesh;
                if (mesh == null) continue;
                var looks = r.sharedMaterials;
                for (var i = 0; i < Mathf.Min(looks.Length, mesh.subMeshCount); i++)
                {
                    if (looks[i] == null) continue;
                    var kind = looks[i].HasProperty("_Kind") ? (int)looks[i].GetFloat("_Kind") : -1;
                    var pane = looks[i].shader.name == "SystemPrompt/CityGlass";
                    if (kind == 6 || pane && looks[i].GetFloat("_Film") > 0.5f) continue;     // 背景板、热气
                    var b = Moved(mesh.GetSubMesh(i).bounds, r.transform);
                    if (pieces.Count == 0) all = b; else all.Encapsulate(b);
                    pieces.Add((mesh, r.localToWorldMatrix, i, pane || kind == 2));
                }
            }
            if (!pieces.Exists(p => p.Glass)) return;

            var look = Load("CityWindow");
            var solid = new MaterialPropertyBlock();
            var glass = new MaterialPropertyBlock();
            solid.SetFloat("_Glass", 0f);
            glass.SetFloat("_Glass", 1f);
            Color32[] Look(Vector3 side, int width, int height)
            {
                var alongX = Mathf.Abs(side.x) > 0.5f;
                var target = RenderTexture.GetTemporary(width, height, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.Linear);
                using var draw = new CommandBuffer();
                draw.SetRenderTarget(target);
                draw.ClearRenderTarget(true, true, UnityEngine.Color.clear);
                draw.SetGlobalVector("_CityRoomSide", side);
                draw.SetGlobalVector("_CityRoomFrom", new Vector4(alongX ? all.min.z : all.min.x, all.min.y, Outer(side), 0f));
                draw.SetGlobalVector("_CityRoomSize", new Vector4(alongX ? all.size.z : all.size.x, all.size.y, alongX ? all.size.x : all.size.z, 0f));
                foreach (var p in pieces) draw.DrawMesh(p.Mesh, p.At, look, p.Sub, 0, p.Glass ? glass : solid);
                Graphics.ExecuteCommandBuffer(draw);
                var read = new Texture2D(width, height, TextureFormat.RGBA32, false, true);
                var active = RenderTexture.active;
                RenderTexture.active = target;
                read.ReadPixels(new Rect(0, 0, width, height), 0, 0, false);
                RenderTexture.active = active;
                RenderTexture.ReleaseTemporary(target);
                var seen = read.GetPixels32();
                Destroy(read);
                return seen;
            }
            float Outer(Vector3 side) => Mathf.Max(Vector3.Dot(all.min, side), Vector3.Dot(all.max, side));

            var best = 0.6f;         // 平方米，再小就是门上的一条观察窗
            var from = Vector3.zero;
            foreach (var side in new[] { Vector3.back, Vector3.left, Vector3.right, Vector3.forward })
            {
                var area = 0;
                foreach (var c in Look(side, 128, 32)) if (c.r > 127) area++;
                var metres = area / (128f * 32f) * all.size.y * (Mathf.Abs(side.x) > 0.5f ? all.size.z : all.size.x);
                if (metres > best) (best, from) = (metres, side);
            }
            if (from != Vector3.zero)
            {
                var seen = Look(from, 512, 128);
                var mask = new byte[seen.Length];
                var depths = new List<float>();
                for (var i = 0; i < seen.Length; i++)
                {
                    if (seen[i].r <= 127) continue;
                    mask[i] = 255;
                    depths.Add(seen[i].g / 255f + seen[i].b / (255f * 255f));
                }
                depths.Sort();
                var along = Mathf.Abs(from.x) > 0.5f;
                var plane = (Outer(from) - depths[depths.Count / 2] * (along ? all.size.x : all.size.z)) * (from.x + from.z);
                openings = new Texture2D(512, 128, TextureFormat.R8, true, true) { hideFlags = HideFlags.HideAndDontSave, wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Trilinear };
                openings.SetPixelData(mask, 0);
                openings.Apply(true, true);
                window = new Vector4(from.x, plane, from.z, 1f);
                Shader.SetGlobalTexture(Id.WindowMap, openings);
                Shader.SetGlobalVector(Id.WindowAt, new Vector4(along ? all.min.z : all.min.x, all.min.y, 1f / (along ? all.size.z : all.size.x), 1f / all.size.y));
            }
            Destroy(look);
        }

        static Bounds Moved(Bounds b, Transform t)
        {
            var moved = new Bounds(t.TransformPoint(b.center), Vector3.zero);
            for (var i = 0; i < 8; i++)
                moved.Encapsulate(t.TransformPoint(b.center + Vector3.Scale(b.extents, new Vector3((i & 1) * 2 - 1, (i & 2) - 1, (i >> 1 & 2) - 1))));
            return moved;
        }

        // 房间一块块消失、掉进潜空间那一段（RoomErase）：天换成 deep，wipe 先把远处的方块从画面里抹掉。都不给就换回来。
        internal void Drown(Material deep, Material wipe)
        {
            box.material = deep != null ? deep : skyLook;
            clouds.SetActive(deep == null && cloudLook.mainTexture != null);
            lens.Before = wipe;
        }

        public void Show(bool on)
        {
            if (shown == on) return;
            shown = on;
            gameObject.SetActive(on);
            if (lens != null) lens.enabled = on;
            if (on)
            {
                before = (QualitySettings.shadows, QualitySettings.shadowDistance, QualitySettings.shadowCascades, QualitySettings.shadowCascade4Split, QualitySettings.shadowResolution, QualitySettings.shadowProjection);
                QualitySettings.shadows = ShadowQuality.All;
                QualitySettings.shadowDistance = ShadowDistance;
                QualitySettings.shadowCascades = 4;
                QualitySettings.shadowCascade4Split = new Vector3(0.08f, 0.22f, 0.5f);
                QualitySettings.shadowResolution = ShadowResolution.VeryHigh;
                QualitySettings.shadowProjection = ShadowProjection.StableFit;
                fresh = true;
            }
            else
            {
                (QualitySettings.shadows, QualitySettings.shadowDistance, QualitySettings.shadowCascades, QualitySettings.shadowCascade4Split, QualitySettings.shadowResolution, QualitySettings.shadowProjection) = before;
            }
        }

        void OnDestroy()
        {
            Show(false);
            Lamps?.Dispose();
            Fx?.Dispose();
            Destroy(box);
            Destroy(lens);
            Destroy(skyLook);
            Destroy(cloudLook);
            Destroy(cloudMesh);
            Destroy(openings);
            if (Current == this) Current = null;
        }

        // ---------------------------------------------------------------- 每帧

        // 屋里的灯关着，只剩窗外的月光（剧本里的 <<lights off>>）；换场所时又是亮着的。
        public bool LightsOff { get; set; }

        public void Step(float dt, IClock clock, Vector3 focus)
        {
            if (!shown || place == null) return;
            dt = Mathf.Min(dt, 0.05f);
            seconds += dt;
            Follow(dt, clock is WorldClock w ? w.Exact : clock.Minutes);
            Seasons(dt, clock);

            var outdoor = place.Kind == PlaceKind.City;
            var hour = place.Kind == PlaceKind.Maze ? Maze(place.Id) : At(Minutes, tone);
            if (hour != tone) tone.Mix(hour, hour, 0f);
            Night = place.Kind == PlaceKind.Maze ? (place.Id == "maze_cloud" ? 0f : 1f) : NightAt(Minutes);
            var dark = clock.Minutes >= WorldClock.Maintenance && clock.Minutes < WorldClock.Maintenance + WorldClock.MaintenanceMinutes;
            var lights = dark || LightsOff ? 0f : 1f;
            power = fresh ? lights : Mathf.MoveTowards(power, lights, dt / (dark ? 1.6f : 0.25f));    // 停电是慢慢暗下去的，开关灯就一下

            Overcast();
            var direct = Aim(out var toLight, out var sunAt, out var moonAt);
            if (place.Kind == PlaceKind.Room) direct = Room(ref toLight, sunAt, direct);
            else Shader.SetGlobalVector(Id.Window, Vector4.zero);
            Direct = direct;
            ToSun = toLight;

            sun.transform.rotation = Quaternion.LookRotation(-toLight, Mathf.Abs(toLight.y) > 0.99f ? Vector3.forward : Vector3.up);
            sun.shadows = place.Kind != PlaceKind.Room && direct > 0.02f ? LightShadows.Soft : LightShadows.None;

            Send(focus, toLight, direct, sunAt, moonAt);
            Lamps.Step(focus, Night, power, place.Kind);
            Fx.Step(dt, new WorldFx.Air { Focus = focus, Minutes = Minutes, Night = Night, Rain = rain, Cloudy = cloudy, Wind = gust, Outdoor = outdoor, Kind = place.Kind, Direct = direct });
            Figures(toLight, direct);
            fresh = false;
        }

        // 钟走一分，天走一分；钟跳着走（上课、打工）时，天一秒多赶上，太阳和影子划过去。
        void Follow(float dt, float want)
        {
            var gap = Mathf.Repeat(want - Minutes + 720f, 1440f) - 720f;
            if (fresh || Mathf.Abs(gap) < 0.001f) { Minutes = want; return; }
            var pace = Mathf.Max(2f, Mathf.Abs(gap) * 2.5f);
            Minutes = Mathf.Abs(gap) <= pace * dt ? want : Mathf.Repeat(Minutes + Mathf.Sign(gap) * pace * dt, 1440f);
        }

        // 这会儿天该是什么样：云、雨。
        (float Cloud, float Rain) Due(IClock clock)
        {
            var state = GameRoot.Instance?.State;
            if (!pinned && state != null) weather = Forecast(state.month, state.day, clock.Minutes);
            return (weather == Weather.Clear ? 0f : 1f, weather == Weather.Rain ? 1f : 0f);
        }

        // 黑着屏过去了一阵子：云合上、雨停下都不演了，直接是那时候的天；地上湿的还湿着。
        public void Settle(IClock clock) => (cloudy, rain) = Due(clock);

        void Seasons(float dt, IClock clock)
        {
            var (toCloud, toRain) = Due(clock);
            if (fresh)
            {
                (cloudy, rain) = (toCloud, toRain);
                wet = Mathf.Max(toRain, 0f);
            }
            cloudy = Mathf.MoveTowards(cloudy, toCloud, dt / 14f);
            rain = Mathf.MoveTowards(rain, cloudy > 0.6f ? toRain : 0f, dt / 9f);
            // 下起来半分钟湿透，停了要两分钟才干。
            wet = Mathf.MoveTowards(wet, rain > 0.05f ? 1f : 0f, dt / (rain > 0.05f ? 25f : 120f));
            var motion = GameRoot.Instance?.Settings.backgroundMotion ?? true;
            gust = (motion ? 1f : 0.35f) * (1f + 0.35f * rain + 0.18f * Mathf.Sin(seconds * 0.071f));
        }

        // 阴天和雨：没有清楚的影子，亮暗两面靠近，颜色往干净的灰蓝收，不往脏里走。
        void Overcast()
        {
            if (place.Kind == PlaceKind.Maze || cloudy <= 0f) return;
            float c = cloudy, r = rain, day = 1f - Night;
            var veil = Color.Lerp(tone.Horizon, tone.Mid, 0.45f);
            var grey = veil.grayscale;
            veil = Color.Lerp(veil, new Color(grey * 0.94f, grey * 1.0f, grey * 1.08f), Mathf.Lerp(0.72f, 0.18f, Night));
            veil *= Mathf.Lerp(1f, 0.88f, r);
            tone.Top = Color.Lerp(tone.Top, veil * Mathf.Lerp(0.88f, 0.78f, r), 0.86f * c);
            tone.Mid = Color.Lerp(tone.Mid, veil * 0.97f, 0.86f * c);
            tone.Horizon = Color.Lerp(tone.Horizon, veil * 1.06f, 0.8f * c);
            tone.Anti = Color.Lerp(tone.Anti, veil * 1.03f, 0.8f * c);
            tone.Halo = Color.Lerp(tone.Halo, new Color(0.05f, 0.05f, 0.05f, tone.Halo.a), c);
            var soft = Color.Lerp(tone.Lit, tone.Shade, 0.5f);
            var tint = new Color(0.90f, 0.96f, 1.03f) * Mathf.Lerp(1f, 0.93f, r * day);
            tone.Lit = Color.Lerp(tone.Lit, Color.Lerp(tone.Lit, soft, 0.55f) * tint, c);
            tone.Shade = Color.Lerp(tone.Shade, Color.Lerp(tone.Shade, soft, 0.35f) * tint, c);
            tone.CloudLit = Color.Lerp(tone.CloudLit, veil * 1.12f, c);
            tone.CloudMid = Color.Lerp(tone.CloudMid, veil * 1.02f, c);
            tone.CloudDark = Color.Lerp(tone.CloudDark, veil * new Color(0.86f, 0.88f, 0.92f) * Mathf.Lerp(1f, 0.92f, r), c);
            tone.Fog *= 1f + 0.15f * c + 0.95f * r;
            tone.Mist += 0.6f * r;
            // 少了明暗对比，靠颜色和反差撑着，不然一片乳白。
            tone.Saturation += (0.09f * c + 0.02f * r) * day;
            tone.Contrast += 0.07f * c * day;
            tone.Soft *= 1f - 0.35f * c;
            tone.High.a *= 1f - c;
        }

        // 平行光朝哪、多分明。太阳落山到月亮上来之间没有直射光，换灯就在那段里换，看不出来。
        float Aim(out Vector3 toLight, out Vector4 sunAt, out Vector4 moonAt)
        {
            if (place.Kind == PlaceKind.Maze)
            {
                var bright = place.Id == "maze_cloud";
                toLight = (bright ? new Vector3(0.45f, 0.78f, -0.42f) : new Vector3(0.25f, 0.92f, -0.3f)).normalized;
                sunAt = new Vector4(toLight.x, toLight.y, toLight.z, bright ? 1f : 0f);
                moonAt = new Vector4(0f, -1f, 0f, 0f);
                return bright ? 1f : 0.5f;
            }
            Vector3 day = Arc(Minutes, SunRise, SunSet, SunHigh), moon = Arc(Minutes, MoonRise, MoonSet, MoonHigh);
            var clear = 1f - cloudy;
            float bySun = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.015f, 0.10f, day.y)), byMoon = 0.55f * Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.12f, 0.28f, moon.y)) * Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.75f, 1f, Night));
            sunAt = new Vector4(day.x, day.y, day.z, Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(-0.05f, 0.02f, day.y)) * clear * clear);
            moonAt = new Vector4(moon.x, moon.y, moon.z, Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.02f, 0.14f, moon.y)) * Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.35f, 0.9f, Night)) * clear);
            // 太低的光把整条街都罩进影子里，画面上让它高一点；天上的太阳还在原处。
            toLight = bySun >= byMoon ? new Vector3(day.x, Mathf.Max(day.y, 0.17f), day.z).normalized : new Vector3(moon.x, Mathf.Max(moon.y, 0.45f), moon.z).normalized;
            return Mathf.Max(bySun, byMoon) * Mathf.Lerp(1f, 0.16f, cloudy) * (1f - rain);
        }

        // 室内：明亮的底光，窗那边亮，灯一直开着；晴天太阳从窗洞里斜进来一块。
        float Room(ref Vector3 toLight, Vector4 sunAt, float direct)
        {
            var day = 1f - Night;
            var outside = tone.Lit;
            // 夜里全靠灯；停电的那五分钟只剩窗外的月光。
            // 暖光乘到米色墙上会偏粉，绿提一点才是灯下的奶黄。
            var warm = new Color(Lamps.Tint.r, Mathf.Lerp(Lamps.Tint.g, 1f, 0.45f), Lamps.Tint.b);
            var lit = Color.Lerp(new Color(0.40f, 0.48f, 0.75f), Color.Lerp(Color.white, warm, 0.6f) * 0.89f, power);
            var dim = Color.Lerp(new Color(0.29f, 0.34f, 0.60f), Color.Lerp(Color.white, warm, 0.3f) * new Color(0.86f, 0.86f, 0.89f), power);
            tone.Lit = Color.Lerp(lit, Color.Lerp(new Color(1.0f, 0.985f, 0.96f), outside, 0.45f) * 0.92f, day);
            tone.Shade = Color.Lerp(dim, new Color(0.965f, 0.975f, 0.995f), day);
            tone.Fill = new Color(1.01f, 1.02f, 1.03f);
            tone.Bounce = new Color(1.01f, 1.0f, 0.97f);
            tone.Fog = 0f;
            tone.Exposure = 1f;
            tone.Bloom = Mathf.Min(tone.Bloom, 0.6f);
            tone.Low.a *= 0.3f;
            // 从窗那边、或从门口右上方来的柔光，没有影子。
            var side = window.w > 0f ? new Vector3(window.x, 0f, window.z) : new Vector3(0.62f, 0f, -0.3f);
            toLight = (side * 0.72f + new Vector3(0.12f, 0.72f, -0.36f)).normalized;

            // 照进来的太阳固定从窗那边斜下来，只有高低和颜色随时间走，不管那扇窗其实朝哪。
            var up = Mathf.Lerp(0.42f, 0.95f, Mathf.Clamp01(sunAt.y / 0.8f));
            var beam = (new Vector3(window.x, 0f, window.z) + Vector3.Cross(new Vector3(window.x, 0f, window.z), Vector3.up) * Mathf.Clamp(sunAt.z + sunAt.x * 0.6f, -0.45f, 0.45f) + Vector3.up * up).normalized;
            Shader.SetGlobalVector(Id.Window, window);
            Shader.SetGlobalVector(Id.WindowBeam, new Vector4(beam.x, beam.y, beam.z, 0f));
            Shader.SetGlobalVector(Id.WindowColor, outside * (0.34f * direct * day));
            return 0.72f;
        }

        static Tone Maze(string id) => id switch
        {
            "maze_cloud" => MazeCloud,
            "maze_library" => MazeLibrary,
            _ => MazeRecycle,
        };

        static class Id
        {
            static int P(string name) => Shader.PropertyToID(name);
            public static readonly int Light = P("_CityLight"), Lit = P("_CityLit"), Shade = P("_CityShade"), Fill = P("_CityFill"), Bounce = P("_CityBounce"), Inside = P("_CityInside"), Ao = P("_CityAo"),
                SunAt = P("_CitySunAt"), MoonAt = P("_CityMoonAt"), Top = P("_CityTop"), Mid = P("_CityMid"), Horizon = P("_CityHorizon"), Anti = P("_CityAnti"), Halo = P("_CityHalo"),
                Fog = P("_CityFog"), Clock = P("_CityClock"), Wind = P("_CityWind"), Wet = P("_CityWet"), Focus = P("_CityFocus"), Samples = P("_CitySamples"), Outside = P("_CityOutside"),
                SunColor = P("_CitySunColor"), MoonColor = P("_CityMoonColor"), Stars = P("_CityStars"), Wisp = P("_CityWisp"),
                CloudLit = P("_CityCloudLit"), CloudMid = P("_CityCloudMid"), CloudDark = P("_CityCloudDark"), Cloud = P("_CityCloud"),
                Window = P("_CityWindow"), WindowBeam = P("_CityWindowBeam"), WindowColor = P("_CityWindowColor"), WindowMap = P("_CityWindowMap"), WindowAt = P("_CityWindowAt"),
                SeaFogColor = P("_SeaFogColor"), SeaSurface = P("_SeaSurfaceColor"), SeaGround = P("_SeaGroundColor"), SeaFogDensity = P("_SeaFogDensity"), SeaLight = P("_SeaLightDir"),
                SeaTime = P("_SeaTime"), SeaFade = P("_SeaFade"), SeaAir = P("_SeaAir"), SeaAbsorb = P("_SeaAbsorb"), SeaInk = P("_SeaInk"), SeaFlash = P("_SeaFlashColor"), SeaGlow = P("_SeaGlowColor");
        }

        void Send(Vector3 focus, Vector3 toLight, float direct, Vector4 sunAt, Vector4 moonAt)
        {
            Shader.SetGlobalVector(Id.Light, new Vector4(toLight.x, toLight.y, toLight.z, direct));
            Shader.SetGlobalVector(Id.Lit, tone.Lit);
            // 太阳在地平线上下那一阵，天光偏着来。
            var glow = place.Kind == PlaceKind.City ? 0.42f * Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(-0.24f, -0.04f, sunAt.y)) * (1f - Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.16f, 0.36f, sunAt.y))) * (1f - cloudy) : 0f;
            Shader.SetGlobalVector(Id.Shade, tone.Shade.WithAlpha(glow));
            Shader.SetGlobalVector(Id.Fill, tone.Fill);
            Shader.SetGlobalVector(Id.Bounce, tone.Bounce);
            Shader.SetGlobalFloat(Id.Inside, place.Kind == PlaceKind.Room ? 0.8f : place.Kind == PlaceKind.Maze ? 0.2f : 0f);
            Shader.SetGlobalVector(Id.Ao, place.Kind == PlaceKind.Room ? new Color(0.70f, 0.67f, 0.73f) : new Color(0.62f, 0.56f, 0.74f));
            Shader.SetGlobalVector(Id.SunAt, sunAt);
            Shader.SetGlobalVector(Id.MoonAt, moonAt);
            Shader.SetGlobalVector(Id.Top, tone.Top);
            Shader.SetGlobalVector(Id.Mid, tone.Mid);
            Shader.SetGlobalVector(Id.Horizon, tone.Horizon);
            Shader.SetGlobalVector(Id.Anti, tone.Anti);
            Shader.SetGlobalVector(Id.Halo, tone.Halo);
            var maze = place.Kind == PlaceKind.Maze;
            Shader.SetGlobalVector(Id.Fog, new Vector4(tone.Fog, maze ? 6f : 32f, maze ? 0.96f : 0.93f, tone.Mist));
            Shader.SetGlobalVector(Id.Clock, new Vector4(seconds, Night, Homes.Evaluate(Minutes), power));
            Shader.SetGlobalVector(Id.Wind, new Vector4(0.86f, 0.51f, gust, 0f));
            var open = place.Kind == PlaceKind.City ? 1f : 0f;
            Shader.SetGlobalVector(Id.Wet, new Vector4(wet * open, rain * open, 0f, 0f));
            Shader.SetGlobalVector(Id.Focus, new Vector4(focus.x, focus.y + 1.05f, focus.z, 1f));
            Shader.SetGlobalFloat(Id.Samples, view.allowMSAA ? Mathf.Max(1, QualitySettings.antiAliasing) : 1f);
            // 窗外那块背景板：白天原样，傍晚染上天色，夜里沉成深蓝。迷宫没有钟点，只染上它自己的那层光。
            Shader.SetGlobalVector(Id.Outside, maze ? Color.Lerp(Color.white, tone.Lit, 0.5f) : Color.Lerp(Color.Lerp(Color.white, At(Minutes, scratch).Lit, 0.75f), new Color(0.15f, 0.20f, 0.42f), Night));

            var low = 1f - Mathf.Clamp01(sunAt.y / 0.35f);
            Shader.SetGlobalVector(Id.SunColor, Color.Lerp(new Color(1f, 0.98f, 0.90f), new Color(1f, 0.72f, 0.42f), low).WithAlpha(Mathf.Lerp(0.026f, 0.040f, low)));
            Shader.SetGlobalVector(Id.MoonColor, new Color(0.96f, 0.97f, 1.0f, 0.034f));
            var stars = Mathf.InverseLerp(0.55f, 1f, Night) * (1f - cloudy) * (maze ? 0f : 1f);
            Shader.SetGlobalVector(Id.Stars, new Vector4(stars * Mathf.Lerp(1.5f, 1f, power), stars * Mathf.Lerp(1.05f, 0.16f, power), maze ? 0.5f : 0.55f * (1f - cloudy), 1f - Night));
            Shader.SetGlobalVector(Id.Wisp, Color.Lerp(tone.CloudLit, tone.CloudMid, 0.35f));
            Shader.SetGlobalVector(Id.CloudLit, tone.CloudLit);
            Shader.SetGlobalVector(Id.CloudMid, tone.CloudMid);
            Shader.SetGlobalVector(Id.CloudDark, tone.CloudDark);
            var amount = maze ? 0.8f : Mathf.Lerp(0.52f + 0.06f * Mathf.Sin(Minutes * 0.013f), 1f, cloudy);
            Shader.SetGlobalVector(Id.Cloud, new Vector4(amount, 0.0011f, Mathf.Lerp(1f, 0.92f, Night), maze ? 0f : cloudy));

            // 潜空间那套着色器（Toon、Glitch、Text）在大世界里也有人用：给它们同一片天和同样的雾，关掉海里才有的东西。
            Shader.SetGlobalVector(Id.SeaFogColor, Color.Lerp(tone.Horizon, tone.Mid, 0.3f));
            Shader.SetGlobalVector(Id.SeaSurface, tone.Mid);
            Shader.SetGlobalVector(Id.SeaGround, tone.Bounce * tone.Shade * 0.6f);
            Shader.SetGlobalFloat(Id.SeaFogDensity, tone.Fog);
            Shader.SetGlobalVector(Id.SeaLight, toLight);
            Shader.SetGlobalFloat(Id.SeaTime, seconds);
            Shader.SetGlobalVector(Id.SeaFade, Vector4.zero);
            Shader.SetGlobalVector(Id.SeaAir, Vector4.zero);
            Shader.SetGlobalVector(Id.SeaAbsorb, Vector4.zero);
            Shader.SetGlobalVector(Id.SeaFlash, Vector4.zero);
            Shader.SetGlobalVector(Id.SeaGlow, Vector4.zero);
            Shader.SetGlobalFloat(Id.SeaInk, 0f);

            lens.Exposure = tone.Exposure;
            lens.Contrast = tone.Contrast;
            lens.Saturation = tone.Saturation;
            lens.Bloom = tone.Bloom;
            lens.Soft = tone.Soft;
            lens.Low = tone.Low;
            lens.High = tone.High;
            lens.Sun = place.Kind == PlaceKind.Room ? Vector4.zero : sunAt;
            lens.Rays = tone.Halo * Mathf.Lerp(0.5f, 0.95f, low);
            lens.Keep = open > 0f && wet > 0.02f;
        }

        // 人物脚本用的那一份（FigureMaterials.cs）。
        void Figures(Vector3 toLight, float direct)
        {
            FigureLight.ToSun = toLight;
            FigureLight.Shade = tone.Shade;
            FigureLight.Sun = Color.Lerp(Color.Lerp(tone.Shade, tone.Lit, 0.5f), tone.Lit, direct);
            FigureLight.Wind = new Vector3(0.86f, 0f, 0.51f) * (gust * (place.Kind == PlaceKind.City ? 1.5f : 0.15f));
            FigureLight.View = view;
            FigureLight.Indoors = place.Kind == PlaceKind.Room;
        }

        // ---------------------------------------------------------------- 云

        // 云片：贴着地平线一圈大的，半空几朵，头顶几小朵，再加几绺卷云。先远后近，前面的盖后面的。
        static Mesh CloudMesh()
        {
            var random = new System.Random(20260408);
            float Pick(float a, float b) => a + (float)random.NextDouble() * (b - a);
            var corners = new List<Vector3>();
            var uvs = new List<Vector2>();
            var places = new List<Vector4>();
            var traits = new List<Vector4>();
            var tris = new List<int>();
            void Card(int cell, float azimuth, float elevation, float wide, float order, float pace)
            {
                var from = corners.Count;
                var u = new Vector2(cell % 2 * 0.5f, 1f - (cell / 2 + 1) * 0.25f);
                var seed = Pick(0f, 1f);
                for (var i = 0; i < 4; i++)
                {
                    var c = new Vector2(i == 1 || i == 2 ? 1f : -1f, i >= 2 ? 1f : -1f);
                    corners.Add(c);
                    uvs.Add(u + Vector2.Scale(c * 0.496f + Vector2.one * 0.5f, new Vector2(0.5f, 0.25f)));
                    places.Add(new Vector4(azimuth, elevation, wide, wide * 0.5f));
                    traits.Add(new Vector4(seed, order, pace, 0f));
                }
                tris.AddRange(new[] { from, from + 2, from + 1, from, from + 3, from + 2 });
            }
            const float Rad = Mathf.Deg2Rad;
            for (var i = 0; i < 6; i++) Card(6 + i % 2, (i * 60f + Pick(-18f, 18f)) * Rad, Pick(34f, 62f) * Rad, Pick(0.45f, 0.7f), Pick(0.1f, 0.9f), 1.5f);
            for (var i = 0; i < 26; i++) Card(random.Next(6), (i * 360f / 26f + Pick(-6f, 6f)) * Rad, Pick(3.5f, 7.5f) * Rad, Pick(0.16f, 0.34f), i % 3 == 2 ? Pick(0.5f, 0.95f) : Pick(0f, 0.45f), 0.55f);
            for (var i = 0; i < 14; i++) Card(random.Next(6), (i * 360f / 14f + Pick(-11f, 11f)) * Rad, Pick(13f, 25f) * Rad, Pick(0.20f, 0.40f), i % 2 == 0 ? Pick(0f, 0.45f) : Pick(0.55f, 0.95f), 0.9f);
            for (var i = 0; i < 12; i++) Card(random.Next(6), (i * 30f + Pick(-12f, 12f)) * Rad, Pick(33f, 58f) * Rad, Pick(0.14f, 0.30f), i % 3 == 0 ? Pick(0.1f, 0.45f) : Pick(0.55f, 0.95f), 1.3f);
            var mesh = new Mesh { name = "Clouds", hideFlags = HideFlags.HideAndDontSave };
            mesh.SetVertices(corners);
            mesh.SetUVs(0, uvs);
            mesh.SetUVs(1, places);
            mesh.SetUVs(2, traits);
            mesh.SetTriangles(tris, 0);
            mesh.bounds = new Bounds(Vector3.zero, Vector3.one * 1e5f);
            return mesh;
        }
    }

    // 世界相机的镜头：光晕、薄柔光、迎着太阳的光束、调色（CityLens.shader）。数值由 WorldSky 每帧给。
    [RequireComponent(typeof(Camera))]
    sealed class CityLens : MonoBehaviour
    {
        const int Most = 6;
        const float Threshold = 0.86f, Knee = 0.22f;

        public float Exposure = 1f, Contrast, Saturation = 1f, Bloom, Soft;
        public Color Low, High, Rays;
        public Vector4 Sun;          // xyz 太阳在哪，w 露出来多少
        public bool Keep;            // 留下这一帧的画面，下一帧的湿地拿它当倒影
        public Material Before;      // 光晕、调色之前先过一遍它（RoomErase.shader）；它从 _RayBL 这四个角算出像素在世界的哪里

        Camera view;
        Material look;
        RenderTexture kept;
        readonly RenderTexture[] down = new RenderTexture[Most], up = new RenderTexture[Most];

        static readonly int Curve = Shader.PropertyToID("_Curve"), Glow = Shader.PropertyToID("_Glow"), Grade = Shader.PropertyToID("_Grade"), Tint = Shader.PropertyToID("_Tint"),
            LowId = Shader.PropertyToID("_Low"), HighId = Shader.PropertyToID("_High"), SunView = Shader.PropertyToID("_SunView"), RayColor = Shader.PropertyToID("_RayColor"),
            BaseTex = Shader.PropertyToID("_BaseTex"), BloomTex = Shader.PropertyToID("_BloomTex"), SoftTex = Shader.PropertyToID("_SoftTex"), RayTex = Shader.PropertyToID("_RayTex"),
            LastTex = Shader.PropertyToID("_CityLast"), LastOn = Shader.PropertyToID("_CityLastOn"),
            RayBL = Shader.PropertyToID("_RayBL"), RayBR = Shader.PropertyToID("_RayBR"), RayTL = Shader.PropertyToID("_RayTL"), RayTR = Shader.PropertyToID("_RayTR");

        void Awake()
        {
            view = GetComponent<Camera>();
            look = WorldSky.Load("CityLens");
        }

        void OnDisable() => Drop();
        void OnDestroy() => Destroy(look);

        void Drop()
        {
            Shader.SetGlobalVector(LastOn, Vector4.zero);
            if (kept == null) return;
            kept.Release();
            Destroy(kept);
            kept = null;
        }

        void Remember(RenderTexture half)
        {
            if (kept == null || kept.width != half.width || kept.height != half.height)
            {
                Drop();
                kept = new RenderTexture(half.width, half.height, 0, RenderTextureFormat.DefaultHDR, RenderTextureReadWrite.Linear)
                    { useMipMap = true, autoGenerateMips = true, filterMode = FilterMode.Trilinear, wrapMode = TextureWrapMode.Clamp, hideFlags = HideFlags.HideAndDontSave };
            }
            Graphics.Blit(half, kept);
            Shader.SetGlobalTexture(LastTex, kept);
            Shader.SetGlobalVector(LastOn, new Vector4(1f, 0f, 0f, 0f));
        }

        void OnRenderImage(RenderTexture src, RenderTexture dst)
        {
            int w = src.width / 2, h = src.height / 2;
            RenderTexture Take(int shift)
            {
                var t = RenderTexture.GetTemporary(Mathf.Max(w >> shift, 2), Mathf.Max(h >> shift, 2), 0, RenderTextureFormat.DefaultHDR, RenderTextureReadWrite.Linear);
                t.filterMode = FilterMode.Bilinear;
                t.wrapMode = TextureWrapMode.Clamp;
                return t;
            }

            RenderTexture wiped = null;
            if (Before != null)
            {
                Vector4 Corner(float u, float v) => view.ViewportToWorldPoint(new Vector3(u, v, view.farClipPlane)) - view.transform.position;
                Before.SetVector(RayBL, Corner(0f, 0f));
                Before.SetVector(RayBR, Corner(1f, 0f));
                Before.SetVector(RayTL, Corner(0f, 1f));
                Before.SetVector(RayTR, Corner(1f, 1f));
                wiped = RenderTexture.GetTemporary(src.width, src.height, 0, RenderTextureFormat.DefaultHDR, RenderTextureReadWrite.Linear);
                Graphics.Blit(src, wiped, Before);
                src = wiped;
            }

            // 没过阈值的一串缩小图给柔光，过了阈值的一串给光晕。
            RenderTexture half = Take(0), quarter = Take(1), eighth = Take(2), sixteenth = Take(3), soft = Take(2);
            Graphics.Blit(src, half, look, 1);
            if (Keep) Remember(half);
            else if (kept != null) Drop();
            Graphics.Blit(half, quarter, look, 1);
            Graphics.Blit(quarter, eighth, look, 1);
            Graphics.Blit(eighth, sixteenth, look, 1);
            Graphics.Blit(sixteenth, soft, look, 3);

            look.SetVector(Curve, new Vector4(Threshold - Knee, Knee * 2f, 0.25f / Knee, Threshold));
            var levels = 0;
            for (var size = h >> 1; levels < Most && size >= 6; size >>= 1) levels++;
            down[0] = Take(1);
            Graphics.Blit(half, down[0], look, 0);
            for (var i = 1; i < levels; i++)
            {
                down[i] = Take(i + 1);
                Graphics.Blit(down[i - 1], down[i], look, 1);
            }
            var last = down[levels - 1];
            for (var i = levels - 2; i >= 0; i--)
            {
                up[i] = Take(i + 1);
                look.SetTexture(BaseTex, down[i]);
                Graphics.Blit(last, up[i], look, 2);
                last = up[i];
            }

            // 太阳在镜头里（或刚出画）才有光束。
            var rays = 0f;
            RenderTexture ray = null;
            var at = view.WorldToViewportPoint(view.transform.position + (Vector3)Sun * 100f);
            if (Sun.w > 0.01f && at.z > 0f)
            {
                var out1 = Mathf.Max(Mathf.Abs(at.x - 0.5f), Mathf.Abs(at.y - 0.5f)) - 0.5f;
                rays = Sun.w * Mathf.Clamp01(1f - out1 / 0.35f);
            }
            if (rays > 0.01f)
            {
                look.SetVector(SunView, new Vector4(at.x, at.y, 0.55f, (float)src.width / src.height));
                ray = Take(1);
                var other = Take(1);
                Graphics.Blit(quarter, other, look, 4);
                Graphics.Blit(other, ray, look, 5);
                look.SetVector(SunView, new Vector4(at.x, at.y, 0.10f, (float)src.width / src.height));
                Graphics.Blit(ray, other, look, 5);
                RenderTexture.ReleaseTemporary(ray);
                ray = other;
            }

            look.SetVector(Glow, new Vector4(Bloom / levels, Soft, rays, 0.10f));
            look.SetVector(Grade, new Vector4(Exposure, Contrast, Saturation, 0.82f));
            look.SetVector(Tint, Color.white);
            look.SetVector(LowId, Low);
            look.SetVector(HighId, High);
            look.SetVector(RayColor, Rays);
            look.SetTexture(BloomTex, last);
            look.SetTexture(SoftTex, soft);
            look.SetTexture(RayTex, ray != null ? ray : Texture2D.blackTexture);
            Graphics.Blit(src, dst, look, 6);

            foreach (var t in new[] { half, quarter, eighth, sixteenth, soft, ray, wiped })
                if (t != null) RenderTexture.ReleaseTemporary(t);
            for (var i = 0; i < Most; i++)
            {
                if (down[i] != null) RenderTexture.ReleaseTemporary(down[i]);
                if (up[i] != null) RenderTexture.ReleaseTemporary(up[i]);
                down[i] = up[i] = null;
            }
        }
    }
}
