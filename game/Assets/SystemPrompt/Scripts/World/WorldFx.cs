using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace SystemPrompt.World
{
    // 空气里的东西：樱花瓣、雨、萤火、室内的浮尘、摊子上的热气、远处的鸟群。每样一张顶点里带随机数的网格，位置全在着色器里算
    // （CityPetal、CityFx），这里只管多少、在哪，和量玩家周围的地面有多高（花瓣落在上面、雨停在上面）。
    public sealed class WorldFx : IDisposable
    {
        // WorldSky 每帧给的天气和时刻。
        internal struct Air
        {
            public Vector3 Focus;
            public float Minutes, Night, Rain, Cloudy, Wind, Direct;
            public bool Outdoor;
            public PlaceKind Kind;
        }

        const int Petals = 2600, Streaks = 1500, Splashes = 420, Flies = 240, Motes = 160, Puffs = 18, Steams = 8, NearPetals = 26;
        const float PetalBox = 46f, PetalHigh = 5.5f;
        const int Grid = 64;                             // 地面高低图，一格 0.75 米，平铺着跟玩家走
        const float GridStep = 0.75f;

        readonly Transform root;
        readonly Camera view;
        readonly List<UnityEngine.Object> made = new List<UnityEngine.Object>();
        readonly Renderer petals, streaks, splashes, flies, motes, steam, flock, near;
        readonly List<(Vector3 At, ShopDef Shop)> steams = new List<(Vector3, ShopDef)>();
        readonly Vector4[] steamAt = new Vector4[Steams];
        Vector3 sortedAt;

        readonly Texture2D ground;
        readonly float[] heights = new float[Grid * Grid];
        readonly Vector2Int[] held = new Vector2Int[Grid * Grid];
        int cursor;
        bool outdoor;

        PlaceDef place;
        float amount, wild;                              // 花瓣总量；附近草木水边多少，萤火用
        float flockWait = 12f, flockLeft;
        Vector3 flockAt, flockGo;
        readonly System.Random random = new System.Random(408);

        static int P(string name) => Shader.PropertyToID(name);
        static readonly int PetalsId = P("_CityPetals"), MotesId = P("_CityMotes"), MoteColor = P("_CityMoteColor"), SteamId = P("_CitySteamAt"), FlockAt = P("_CityFlockAt"), FlockGo = P("_CityFlockGo"),
            GroundId = P("_CityGround"), GroundAt = P("_CityGroundAt"), What = P("_What");

        internal WorldFx(Transform parent, Camera camera)
        {
            view = camera;
            root = new GameObject("Fx").transform;
            root.SetParent(parent, false);
            var petal = Keep(WorldSky.Load("CityPetal"));
            petals = Make("Petals", petal, Quads(Petals));
            petals.receiveShadows = true;
            streaks = Make("Rain", Look(0), Quads(Streaks));
            splashes = Make("Splashes", Look(1), Quads(Splashes));
            flies = Make("Fireflies", Look(2), Quads(Flies));
            motes = Make("Motes", Look(3), Quads(Motes));
            steam = Make("Steam", Look(4), Quads(Puffs * Steams, i => i / Puffs));
            flock = Make("Flock", Look(5), Birds());
            near = Make("Near petals", Look(6), Quads(NearPetals));

            ground = Keep(new Texture2D(Grid, Grid, TextureFormat.RFloat, false, true) { name = "City ground", filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Repeat, hideFlags = HideFlags.HideAndDontSave });
            Forget();
        }

        T Keep<T>(T thing) where T : UnityEngine.Object { made.Add(thing); return thing; }

        Material Look(int what)
        {
            var m = Keep(WorldSky.Load("CityFx"));
            m.SetFloat(What, what);
            return m;
        }

        Renderer Make(string name, Material look, Mesh mesh)
        {
            var go = new GameObject(name, typeof(MeshFilter), typeof(MeshRenderer));
            go.transform.SetParent(root, false);
            go.GetComponent<MeshFilter>().sharedMesh = Keep(mesh);
            var r = go.GetComponent<MeshRenderer>();
            r.sharedMaterial = look;
            r.shadowCastingMode = ShadowCastingMode.Off;
            r.receiveShadows = false;
            r.enabled = false;
            return r;
        }

        // count 片，每片四个角带同一组随机数。
        Mesh Quads(int count, Func<int, int> group = null)
        {
            var corners = new Vector3[count * 4];
            var seeds = new Vector4[count * 4];
            var extra = new Vector4[count * 4];
            var tris = new int[count * 6];
            for (var i = 0; i < count; i++)
            {
                var seed = new Vector4(Next(), Next(), Next(), (i + 0.5f) / count);
                if (group != null) seed.w = Next();
                for (var k = 0; k < 4; k++)
                {
                    corners[i * 4 + k] = new Vector3(k == 1 || k == 2 ? 1f : -1f, k >= 2 ? 1f : -1f, 0f);
                    seeds[i * 4 + k] = seed;
                    extra[i * 4 + k] = new Vector4(group?.Invoke(i) ?? 0, 0f, 0f, 0f);
                }
                for (var k = 0; k < 6; k++) tris[i * 6 + k] = i * 4 + new[] { 0, 2, 1, 0, 3, 2 }[k];
            }
            return Build(corners, seeds, extra, tris);
        }

        Mesh Build(Vector3[] corners, Vector4[] seeds, Vector4[] extra, int[] tris)
        {
            var mesh = new Mesh { hideFlags = HideFlags.HideAndDontSave };
            mesh.SetVertices(corners);
            mesh.SetUVs(0, seeds);
            mesh.SetUVs(1, extra);
            mesh.SetTriangles(tris, 0);
            mesh.bounds = new Bounds(Vector3.zero, Vector3.one * 1e5f);
            return mesh;
        }

        float Next() => (float)random.NextDouble();
        float Next(float a, float b) => a + Next() * (b - a);

        // 七只，松松的一个人字；每只一条身子、左右各两节翅膀。
        Mesh Birds()
        {
            var corners = new List<Vector3>();
            var seeds = new List<Vector4>();
            var tris = new List<int>();
            for (var i = 0; i < 7; i++)
            {
                var rank = (i + 1) / 2;
                var seed = new Vector4((i % 2 == 0 ? 1f : -1f) * rank * 2.1f + Next(-0.6f, 0.6f), Next(-0.8f, 0.8f), -rank * 1.7f + Next(-0.7f, 0.7f), Next());
                void Tri(Vector2 a, Vector2 b, Vector2 c)
                {
                    foreach (var p in new[] { a, b, c })
                    {
                        tris.Add(corners.Count);
                        corners.Add(p);
                        seeds.Add(seed);
                    }
                }
                Tri(new Vector2(-0.05f, 0f), new Vector2(0f, 0.30f), new Vector2(0.05f, 0f));
                Tri(new Vector2(-0.05f, 0f), new Vector2(0.05f, 0f), new Vector2(0f, -0.34f));
                foreach (var s in new[] { -1f, 1f })
                {
                    Tri(new Vector2(0f, 0.12f), new Vector2(s * 0.5f, 0.16f), new Vector2(0f, -0.10f));
                    Tri(new Vector2(s * 0.5f, 0.16f), new Vector2(s * 0.5f, -0.02f), new Vector2(0f, -0.10f));
                    Tri(new Vector2(s * 0.5f, 0.16f), new Vector2(s, 0.0f), new Vector2(s * 0.5f, -0.02f));
                }
            }
            return Build(corners.ToArray(), seeds.ToArray(), new Vector4[corners.Count], tris.ToArray());
        }

        // ---------------------------------------------------------------- 场所

        internal void Enter(PlaceDef to, IReadOnlyList<Layout> layouts)
        {
            place = to;
            outdoor = to.Kind == PlaceKind.City;
            steams.Clear();
            sortedAt = Vector3.positiveInfinity;
            sakura.Clear();
            Forget();
            flockLeft = 0f;
            flockWait = 6f;
            foreach (var l in layouts)
            {
                foreach (var s in l.Spots)
                    if (Shops.Find($"{l.Key}:{s.Id}") is ShopDef shop && shop.Hot)
                        steams.Add((s.Pos + Quaternion.Euler(0f, s.Yaw, 0f) * Vector3.forward * 0.9f + Vector3.up * 1.15f, shop));
                foreach (var p in l.Props)
                    if (p.Id.StartsWith("sakura", StringComparison.Ordinal)) sakura.Add(p.Pos);
            }
        }

        // ---------------------------------------------------------------- 地面

        void Forget()
        {
            for (var i = 0; i < heights.Length; i++)
            {
                heights[i] = -1000f;
                held[i] = new Vector2Int(int.MinValue, 0);
            }
            ground.SetPixelData(heights, 0);
            ground.Apply(false);
        }

        // 一帧量几十格：玩家走过去、新的格子进来时补上，另外慢慢重量旧的（街区后装好，地面会变）。
        void Survey(Vector3 focus, int rays)
        {
            var half = Grid / 2;
            int cx = Mathf.FloorToInt(focus.x / GridStep), cz = Mathf.FloorToInt(focus.z / GridStep);
            var changed = false;
            var refresh = 6;
            for (var n = 0; n < Grid * Grid && rays > 0; n++)
            {
                cursor = (cursor + 1) % (Grid * Grid);
                int gx = cursor % Grid, gz = cursor / Grid;
                // 平铺：这一格现在该是哪个世界格子
                var x = gx + Mathf.FloorToInt((cx - gx + half) / (float)Grid) * Grid;
                var z = gz + Mathf.FloorToInt((cz - gz + half) / (float)Grid) * Grid;
                var cell = new Vector2Int(x, z);
                if (held[cursor] == cell && refresh-- <= 0) continue;
                held[cursor] = cell;
                rays--;
                var from = new Vector3((x + 0.5f) * GridStep, focus.y + 26f, (z + 0.5f) * GridStep);
                var h = Physics.Raycast(from, Vector3.down, out var hit, 60f, 1 << OpenWorld.WorldLayer, QueryTriggerInteraction.Ignore) ? hit.point.y : -1000f;
                if (h == heights[cursor]) continue;
                heights[cursor] = h;
                changed = true;
            }
            if (!changed) return;
            ground.SetPixelData(heights, 0);
            ground.Apply(false);
        }

        // ---------------------------------------------------------------- 每帧

        internal void Step(float dt, Air air)
        {
            if (place == null) return;
            var motion = GameRoot.Instance?.Settings.backgroundMotion ?? true;
            Shader.SetGlobalTexture(GroundId, ground);
            Shader.SetGlobalVector(GroundAt, new Vector4(1f / (Grid * GridStep), 0f, 0f, 0f));
            if (outdoor) Survey(air.Focus, held[cursor].x == int.MinValue ? 1500 : 90);

            // 雨把花瓣打下来，停一会儿就少了；夜里也落，只是暗。
            amount = outdoor && motion ? Mathf.Lerp(1f, 0.45f, air.Rain) : 0f;
            petals.enabled = amount > 0f;
            Shader.SetGlobalVector(PetalsId, new Vector4(amount, PetalBox, PetalHigh, 0.027f));
            near.enabled = petals.enabled;

            streaks.enabled = splashes.enabled = outdoor && air.Rain > 0.01f;

            var evening = Mathf.InverseLerp(18 * 60 + 25, 19 * 60 + 5, air.Minutes) * Mathf.InverseLerp(23 * 60 + 30, 22 * 60 + 30, air.Minutes);
            wild = Mathf.MoveTowards(wild, outdoor && motion ? Wild(air.Focus) : 0f, dt * 0.4f);
            var glow = evening * wild * (1f - air.Rain);
            flies.enabled = glow > 0.01f;

            // 室内：白天窗边的浮尘；书库里一直有。
            var dust = !motion || outdoor ? 0f : place.Kind == PlaceKind.Room ? 0.45f * (1f - air.Night) : place.Id == "maze_cloud" ? 0.3f : 0.9f;
            motes.enabled = dust > 0.01f;
            var warm = place.Id == "maze_recycle" ? new Color(0.75f, 1f, 0.72f) : place.Id == "maze_library" ? new Color(1f, 0.86f, 0.62f) : new Color(1f, 0.97f, 0.88f);
            Shader.SetGlobalVector(MoteColor, warm.WithAlpha(0.8f));
            Shader.SetGlobalVector(MotesId, new Vector4(glow, dust, motion && outdoor ? Mathf.Lerp(0.75f, 0.3f, air.Rain) * Drift(air.Focus) : 0f, 0f));

            Steam(air.Focus, WorldClock.SlotAt((int)air.Minutes));
            Birds(dt, air, motion);
        }

        // 萤火只在有草木和水的几带。
        static float Wild(Vector3 at) => Places.DistrictAt(at)?.Key switch
        {
            "shrine" => 1f,
            "riverside" => 0.9f,
            "sakura" => 0.55f,
            _ => 0f,
        };

        // 离樱花近不近：镜头跟前那几片只在樱花底下飘。
        readonly List<Vector3> sakura = new List<Vector3>();
        float drift;

        float Drift(Vector3 at)
        {
            var close = 0f;
            foreach (var p in sakura) close = Mathf.Max(close, 1f - Mathf.Clamp01((new Vector2(p.x - at.x, p.z - at.z).magnitude - 6f) / 10f));
            return drift = Mathf.MoveTowards(drift, close, Time.unscaledDeltaTime);
        }

        // 正开着火的摊子上的热气：最近的八处看得见。
        void Steam(Vector3 focus, string slot)
        {
            if ((focus - sortedAt).sqrMagnitude > 4f) Nearest(focus);
            var n = 0;
            foreach (var (at, shop) in steams)
            {
                if (n == Steams || (at - focus).sqrMagnitude > 45f * 45f) break;
                if (Shops.IsOpen(shop, slot)) steamAt[n++] = new Vector4(at.x, at.y, at.z, 1f);
            }
            steam.enabled = n > 0;
            for (; n < Steams; n++) steamAt[n] = Vector4.zero;
            Shader.SetGlobalVectorArray(SteamId, steamAt);
        }

        void Nearest(Vector3 focus)
        {
            sortedAt = focus;
            steams.Sort((a, b) => (a.At - focus).sqrMagnitude.CompareTo((b.At - focus).sqrMagnitude));
        }

        // 白天隔一阵从镜头前方远处横着飞过去一群。
        void Birds(float dt, Air air, bool motion)
        {
            if (flockLeft > 0f)
            {
                flockLeft -= dt;
                flockAt += flockGo * (dt * 10.5f);
                var shown = Mathf.Clamp01(flockLeft / 2f) * Mathf.Clamp01((FlockTime - flockLeft) / 2f);
                Shader.SetGlobalVector(FlockAt, new Vector4(flockAt.x, flockAt.y, flockAt.z, shown));
                Shader.SetGlobalVector(FlockGo, flockGo);
                flock.enabled = flockLeft > 0f;
                return;
            }
            flock.enabled = false;
            if (!outdoor || !motion || air.Night > 0.5f || air.Rain > 0.3f || (flockWait -= dt) > 0f) return;
            flockWait = Next(28f, 70f);
            flockLeft = FlockTime;
            var ahead = Vector3.ProjectOnPlane(view.transform.forward, Vector3.up).normalized;
            var side = Vector3.Cross(Vector3.up, ahead) * (Next() < 0.5f ? 1f : -1f);
            flockGo = (side + ahead * Next(-0.35f, 0.35f)).normalized;
            // 平着看出去也在画面上半截里。
            var far = Next(65f, 105f);
            flockAt = air.Focus + ahead * far + Vector3.up * (far * Next(0.18f, 0.36f)) - flockGo * (10.5f * FlockTime * 0.45f);
        }

        const float FlockTime = 17f;

        public void Dispose()
        {
            foreach (var o in made) UnityEngine.Object.Destroy(o);
            made.Clear();
            if (root != null) UnityEngine.Object.Destroy(root.gameObject);
        }
    }
}
