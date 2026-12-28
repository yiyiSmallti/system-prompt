using System;
using System.Collections.Generic;
using UnityEngine;

namespace SystemPrompt.World
{
    // 灯。布局里的灯都收在这里，离玩家最近的十二盏喂给着色器一盏盏算（CityCommon.cginc 的 CityLampLight）；再远的烤进一张俯视图，
    // 远处的地上、墙根也有一摊摊光。亮度只看离玩家多远：第十二盏正好降到 0，走动时换灯看不出来。
    // 会动的灯（车头、信标、手机）用 Add 放进来，返回的灯改 Pos、Color、Range 就行，不要了 Remove。
    public sealed class WorldLamps : IDisposable
    {
        public const int Near = 12;
        const int MapSize = 512;
        const float Strength = 1.7f;

        readonly List<Lamp> fixedLamps = new List<Lamp>(), loose = new List<Lamp>();
        readonly Dictionary<Vector2Int, List<Lamp>> grid = new Dictionary<Vector2Int, List<Lamp>>();
        const float Cell = 16f;
        readonly List<(float Away, Lamp Lamp, bool Loose)> close = new List<(float, Lamp, bool)>();
        readonly Vector4[] at = new Vector4[Near], color = new Vector4[Near];
        Texture2D map;
        Rect area;
        float reach;             // 灯的影响最远到哪，找灯时格子要翻几圈

        static readonly int AtId = Shader.PropertyToID("_CityLampAt"), ColorId = Shader.PropertyToID("_CityLampColor"), CountId = Shader.PropertyToID("_CityLamps"),
            MapId = Shader.PropertyToID("_CityMap"), MapAt = Shader.PropertyToID("_CityMapAt"), MapGlow = Shader.PropertyToID("_CityMapGlow");

        static Vector2Int Key(Vector3 p) => new Vector2Int(Mathf.FloorToInt(p.x / Cell), Mathf.FloorToInt(p.z / Cell));

        // 这样加的灯颜色原样用：黑的就是灭着，过 1 就更亮；不按种类调色，也不管全城停不停电。城里白天看不见，天黑一点点显出来。
        // 换场所（WorldSky.Enter）时全部清掉；还在同一个场所里，不要了就自己 Remove。
        public Lamp Add(Vector3 pos, Color c, float range, string kind = "indoor")
        {
            var lamp = new Lamp { Pos = pos, Color = c, Range = range, Kind = kind };
            loose.Add(lamp);
            return lamp;
        }

        public void Remove(Lamp lamp) => loose.Remove(lamp);

        // 剧情里点上的灯，颜色照布局里那些灯的规矩收过；换场所以后回来，同一盏可以再挂上。
        public void Hang(Lamp lamp)
        {
            if (!loose.Contains(lamp)) loose.Add(lamp);
        }

        // 这一处的灯平均是什么颜色，室内的底光用它：便利店是白的，家里是黄的。
        public Color Tint { get; private set; } = Color.white;

        internal void Load(IReadOnlyList<Layout> layouts, PlaceKind kind)
        {
            var sum = Vector4.zero;
            fixedLamps.Clear();
            loose.Clear();
            grid.Clear();
            reach = 0f;
            foreach (var l in layouts)
                foreach (var lamp in l.Lamps)
                {
                    fixedLamps.Add(lamp);
                    if (!grid.TryGetValue(Key(lamp.Pos), out var list)) grid[Key(lamp.Pos)] = list = new List<Lamp>();
                    list.Add(lamp);
                    reach = Mathf.Max(reach, lamp.Range);
                    sum += (Vector4)lamp.Color * lamp.Range;
                }
            Tint = sum.w > 0f ? (Color)(sum / Mathf.Max(sum.x, Mathf.Max(sum.y, sum.z))) : Color.white;
            Bake(layouts, kind);
        }

        // ---------------------------------------------------------------- 俯视图

        // rgb 灯光落在地上的样子，a 樱花瓣落得多密（树下最密，顺风拖出去一截）。室内用不着，十二盏够了。
        void Bake(IReadOnlyList<Layout> layouts, PlaceKind kind)
        {
            if (map != null) UnityEngine.Object.Destroy(map);
            map = null;
            Shader.SetGlobalVector(MapAt, Vector4.zero);
            if (kind == PlaceKind.Room) return;
            area = kind == PlaceKind.City ? Rect.MinMaxRect(-256f, -256f, 256f, 256f) : Around();
            var light = new Vector3[MapSize * MapSize];
            var petals = new float[MapSize * MapSize];
            var step = area.width / MapSize;
            foreach (var lamp in fixedLamps)
            {
                var c = Tuned(lamp);
                var high = Mathf.Clamp(lamp.Pos.y, 1.2f, 6f);
                Splat(lamp.Pos, lamp.Range, (i, d2) =>
                {
                    var a = 1f - (d2 + high * high) / (lamp.Range * lamp.Range);
                    if (a <= 0f) return;
                    // 和着色器里近处那十二盏同一个算法。
                    float edge = Mathf.Clamp01(a * 1.4f), k = a * a * a * (0.8f * high / Mathf.Sqrt(d2 + high * high) + 0.2f);
                    light[i] += new Vector3(c.r * Mathf.Lerp(Mathf.Min(c.r, 1f), 1f, edge), c.g * Mathf.Lerp(Mathf.Min(c.g, 1f), 1f, edge), c.b * Mathf.Lerp(Mathf.Min(c.b, 1f), 1f, edge)) * k;
                });
            }
            foreach (var l in layouts)
                foreach (var p in l.Props)
                {
                    if (!p.Id.StartsWith("sakura", StringComparison.Ordinal)) continue;
                    var wide = 5.2f * p.Scale * (p.Id == "sakura_young" ? 0.55f : 1f);
                    foreach (var (off, thick) in new[] { (0f, 1f), (wide * 0.8f, 0.5f), (wide * 1.7f, 0.2f) })
                        Splat(p.Pos + new Vector3(0.86f, 0f, 0.51f) * off, wide * 1.5f, (i, d2) =>
                        {
                            var k = Mathf.Clamp01(1.5f - Mathf.Sqrt(d2) / wide) * thick;
                            petals[i] = petals[i] + k * (1f - petals[i]) * 0.9f;
                        });
                }
            var pixels = new Color32[light.Length];
            for (var i = 0; i < pixels.Length; i++)
            {
                byte B(float v) => (byte)Mathf.RoundToInt(Mathf.Clamp01(v * 0.5f) * 255f);
                pixels[i] = new Color32(B(light[i].x), B(light[i].y), B(light[i].z), (byte)Mathf.RoundToInt(Mathf.Clamp01(petals[i]) * 255f));
            }
            map = new Texture2D(MapSize, MapSize, TextureFormat.RGBA32, false, true) { name = "City map", wrapMode = TextureWrapMode.Clamp, hideFlags = HideFlags.HideAndDontSave };
            map.SetPixels32(pixels);
            map.Apply(false, true);
            Shader.SetGlobalTexture(MapId, map);
            Shader.SetGlobalVector(MapAt, new Vector4(area.xMin, area.yMin, 1f / area.width, 1f / area.height));

            void Splat(Vector3 pos, float range, Action<int, float> put)
            {
                int x0 = Mathf.Max(0, Mathf.FloorToInt((pos.x - range - area.xMin) / step)), x1 = Mathf.Min(MapSize - 1, Mathf.CeilToInt((pos.x + range - area.xMin) / step));
                int z0 = Mathf.Max(0, Mathf.FloorToInt((pos.z - range - area.yMin) / step)), z1 = Mathf.Min(MapSize - 1, Mathf.CeilToInt((pos.z + range - area.yMin) / step));
                for (var z = z0; z <= z1; z++)
                    for (var x = x0; x <= x1; x++)
                    {
                        float dx = area.xMin + (x + 0.5f) * step - pos.x, dz = area.yMin + (z + 0.5f) * step - pos.z;
                        put(z * MapSize + x, dx * dx + dz * dz);
                    }
            }
        }

        Rect Around()
        {
            if (fixedLamps.Count == 0) return new Rect(-80f, -20f, 160f, 160f);
            Vector2 low = new Vector2(fixedLamps[0].Pos.x, fixedLamps[0].Pos.z), high = low;
            foreach (var l in fixedLamps)
            {
                low = Vector2.Min(low, new Vector2(l.Pos.x, l.Pos.z));
                high = Vector2.Max(high, new Vector2(l.Pos.x, l.Pos.z));
            }
            var size = Mathf.Max(high.x - low.x, high.y - low.y) + 30f;
            var mid = (low + high) * 0.5f;
            return new Rect(mid.x - size * 0.5f, mid.y - size * 0.5f, size, size);
        }

        // 灯的颜色按种类收一收。给的多是灯罩的颜色，偏白；照在地上的暖光要浓一些才压得住夜里的蓝。白灯、绿灯照原样。
        public static Color Tuned(Lamp lamp)
        {
            Color.RGBToHSV(lamp.Color, out var h, out var s, out var v);
            if (h > 0.03f && h < 0.18f && lamp.Kind != "indoor") s = Mathf.Max(s * 1.35f, lamp.Kind == "lantern" ? 0.56f : 0.44f);
            var k = lamp.Kind switch { "lantern" => 1.1f, "neon" => 0.95f, _ => 1f };
            return Color.HSVToRGB(h, Mathf.Clamp01(s), Mathf.Max(v, 0.8f)) * k;
        }

        // ---------------------------------------------------------------- 每帧

        // 街灯天黑到一半起一盏盏亮，各差一点；凌晨三点跟着全城灭。室内和迷宫一直亮着。
        static float On(Lamp lamp, float night, float power, PlaceKind kind)
        {
            var seed = Mathf.Repeat(Mathf.Sin(lamp.Pos.x * 12.9898f + lamp.Pos.z * 78.233f) * 43758.5453f, 1f);
            var live = seed < power || power >= 1f ? 1f : 0f;
            if (kind == PlaceKind.Room) return live * Mathf.Lerp(0.10f, 0.36f, night);
            if (kind == PlaceKind.Maze) return 1.25f;
            var dusk = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.18f + seed * 0.3f, 0.3f + seed * 0.3f, night));
            return dusk * live;
        }

        internal void Step(Vector3 focus, float night, float power, PlaceKind kind)
        {
            close.Clear();
            var dark = kind == PlaceKind.City && night <= 0.15f;
            if (!dark)
            {
                foreach (var lamp in loose)
                    if (lamp.Color.maxColorComponent > 0.004f) close.Add((Vector3.Distance(lamp.Pos, focus), lamp, true));
                var c = Key(focus);
                // 一圈圈往外翻格子，够了十三盏、且下一圈不可能更近时停。
                for (var ring = 0; ring <= 6; ring++)
                {
                    for (var x = -ring; x <= ring; x++)
                        for (var y = -ring; y <= ring; y++)
                            if (Mathf.Max(Mathf.Abs(x), Mathf.Abs(y)) == ring && grid.TryGetValue(new Vector2Int(c.x + x, c.y + y), out var list))
                                foreach (var lamp in list) close.Add((Vector3.Distance(lamp.Pos, focus), lamp, false));
                    if (close.Count <= Near) continue;
                    close.Sort((a, b) => a.Away.CompareTo(b.Away));
                    if (close[Near].Away <= ring * Cell) break;
                }
                close.Sort((a, b) => a.Away.CompareTo(b.Away));
            }
            var count = Mathf.Min(close.Count, Near);
            var end = close.Count > Near ? close[Near].Away : 60f;
            for (var i = 0; i < Near; i++)
            {
                if (i >= count)
                {
                    at[i] = new Vector4(0f, -1000f, 0f, 1f);
                    color[i] = Vector4.zero;
                    continue;
                }
                var (away, lamp, mine) = close[i];
                var on = !mine ? On(lamp, night, power, kind) : kind switch { PlaceKind.City => Mathf.InverseLerp(0.15f, 0.5f, night), PlaceKind.Room => 0.4f, _ => 1.25f };
                var k = on * Strength * (1f - Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(end * 0.78f, end, away)));
                if (lamp.Kind == "lantern") k *= 0.94f + 0.06f * Mathf.PerlinNoise(Time.unscaledTime * 2.3f, lamp.Pos.x);
                at[i] = new Vector4(lamp.Pos.x, lamp.Pos.y, lamp.Pos.z, Mathf.Max(lamp.Range, 0.5f) * 1.15f);
                color[i] = (mine ? lamp.Color : Tuned(lamp)) * k;
            }
            Shader.SetGlobalVectorArray(AtId, at);
            Shader.SetGlobalVectorArray(ColorId, color);
            // y、z 是从离玩家多远起交给俯视图；没有图（室内）就永远归十二盏。w 见 CityCommon.cginc。
            var glow = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.2f, 0.6f, night)) * power * Strength;
            Shader.SetGlobalVector(CountId, new Vector4(count, map != null ? end * 0.62f : 1e6f, map != null ? end * 0.92f : 2e6f, kind == PlaceKind.City ? 0f : kind == PlaceKind.Room ? 1f : 2f));
            Shader.SetGlobalFloat(MapGlow, map == null ? 0f : kind == PlaceKind.Maze ? 2f * Strength : 2f * glow);
        }

        public void Dispose()
        {
            if (map != null) UnityEngine.Object.Destroy(map);
            map = null;
            Shader.SetGlobalVector(MapAt, Vector4.zero);
            Shader.SetGlobalVector(CountId, Vector4.zero);
        }
    }
}
