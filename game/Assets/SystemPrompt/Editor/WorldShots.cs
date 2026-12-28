using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using SystemPrompt.World;
using Unity.Profiling;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Debug = UnityEngine.Debug;
using Object = UnityEngine.Object;

namespace SystemPrompt.EditorTools
{
    // 大世界资产的定妆照：城市俯视、街道人眼高度、几间室内、三座迷宫，走的就是游戏里那套装载（PlaceAssets）和天光（WorldSky）。
    //   菜单 System Prompt/大世界截图；或者
    //   Unity -batchmode -projectPath game -executeMethod SystemPrompt.EditorTools.WorldShots.Run [-shots 名字,名字] [-shotDir 目录]
    // 名字是下面 All 里的，或者任何一个场所的 id（站在门口往里看），或者 rooms（所有房间）。图和一份 report.txt（装载用时、最长的一帧、画了多少）写进目录，默认 game/E2E/world。
    public static class WorldShots
    {
        // 场所、几点、相机位置和朝向（低于 3 米的都是人眼，高度按脚下的地算）；Size 大于 0 是正交俯视，数是半个画面高多少米。
        sealed class Shot
        {
            public string Name, Place = Places.City;
            public Vector3 At;
            public float Yaw, Pitch, Hour = 13.5f, Size, Fov = 55f;
        }

        static readonly Shot[] All =
        {
            new Shot { Name = "city_top", At = new Vector3(0f, 110f, 0f), Pitch = 90f, Size = 250f },
            new Shot { Name = "city_bird", At = new Vector3(-40f, 95f, -300f), Yaw = 10f, Pitch = 24f, Fov = 60f },
            Street("sakura", 3.5f, -64f, 0f), Street("sakura_gate", 0f, 78f, 0f), Street("campus_yard", 14f, 104f, 340f), Street("sports", 150f, 98f, 20f),
            Street("shopping", 2f, -92f, 180f), Street("station", 150f, -98f, 170f), Street("oldtown", -160f, -100f, 185f), Street("residential", -152f, 60f, 200f),
            Street("riverside", 176f, 40f, 160f), Street("shrine", -160f, 96f, 0f), Street("crossing", -70f, -72f, 60f),
            Street("shopping_dusk", 2f, -92f, 180f, 18.4f), Street("shopping_night", 2f, -92f, 180f, 20.5f), Street("oldtown_night", -160f, -100f, 185f, 21f),
            Room("classroom_2c", 1.5f, 1.4f, 20f), Room("corridor_2f", 0f, 1.6f, 90f), Room("library", 0f, 1.4f, 10f), Room("canteen", 0f, 1.4f, 0f), Room("conbini", 0f, .9f, 0f), Room("ramen", 0f, .8f, 0f), Room("player_home", 0f, .8f, 0f), Room("train_inside", 0f, -7f, 0f),
            Room("maze_cloud", 0f, 1f, 0f), Room("maze_library", 0f, 1f, 0f), Room("maze_recycle", 0f, 1f, 0f),
        };

        static Shot Street(string name, float x, float z, float yaw, float hour = 13.5f) => new Shot { Name = name, At = new Vector3(x, 1.62f, z), Yaw = yaw, Pitch = -2f, Hour = hour };
        static Shot Room(string place, float x, float z, float yaw) => new Shot { Name = place, Place = place, At = new Vector3(x, 1.62f, z), Yaw = yaw, Pitch = 2f, Fov = 68f };

        static Shot[] Pick(string[] names)
        {
            var list = new List<Shot>();
            foreach (var name in names)
            {
                var shot = Array.Find(All, s => s.Name == name);
                if (shot != null) list.Add(shot);
                else if (Places.Find(name) != null) list.Add(Room(name, 0f, 0.8f, 0f));
                else if (name == "rooms")
                {
                    foreach (var p in Places.All) if (p.Kind == PlaceKind.Room) list.Add(Array.Find(All, s => s.Name == p.Id) ?? Room(p.Id, 0f, 0.8f, 0f));
                }
                else Debug.LogError($"没有叫「{name}」的镜头，也没有这个场所");
            }
            return list.ToArray();
        }

        const string Asked = "WorldShots";

        [MenuItem("System Prompt/大世界截图")]
        public static void Run()
        {
            SessionState.SetString(Asked, (Arg("-shotDir") ?? "E2E/world") + "|" + (Arg("-shots") ?? ""));
            if (!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene);
            EditorApplication.EnterPlaymode();
        }

        static string Arg(string name)
        {
            var args = Environment.GetCommandLineArgs();
            var i = Array.IndexOf(args, name);
            return i >= 0 && i + 1 < args.Length ? args[i + 1] : null;
        }

        [InitializeOnLoadMethod]
        static void Listen() => EditorApplication.playModeStateChanged += state =>
        {
            var asked = SessionState.GetString(Asked, "");
            if (state != PlayModeStateChange.EnteredPlayMode || asked == "") return;
            SessionState.EraseString(Asked);
            var parts = asked.Split('|');
            Shoot(parts[0], parts[1].Split(new[] { ',' }, StringSplitOptions.RemoveEmptyEntries)).Forget();
        };

        static async Awaitable Shoot(string dir, string[] only)
        {
            var failed = false;
            try
            {
                // 按下播放整个游戏就会自己启动：让它停在标题画面，这里另搭一个相机往贴图里画，互不相干；只是别出声。
                AudioListener.volume = 0f;
                Directory.CreateDirectory(dir);
                await Tour(dir, only.Length == 0 ? All : Pick(only));
            }
            catch (Exception e)
            {
                Debug.LogException(e);
                failed = true;
            }
            if (Application.isBatchMode) EditorApplication.Exit(failed ? 1 : 0);
            else EditorApplication.ExitPlaymode();
        }

        static async Awaitable Tour(string dir, Shot[] shots)
        {
            var report = new List<string>();
            var stage = new GameObject("World Shots").transform;
            var camera = new GameObject("Shot Camera").AddComponent<Camera>();
            camera.transform.SetParent(stage, false);
            camera.nearClipPlane = 0.1f;
            camera.farClipPlane = 2500f;
            camera.enabled = false;
            var sky = WorldSky.Create(stage, camera);
            var clock = new Still();
            var target = new RenderTexture(1920, 1080, 24, RenderTextureFormat.ARGB32) { antiAliasing = 4 };
            var picture = new Texture2D(target.width, target.height, TextureFormat.RGB24, false);
            using var draws = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Draw Calls Count");
            using var tris = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Triangles Count");

            PlaceAssets set = null;
            GameObject holder = null;
            foreach (var shot in shots)
            {
                clock.At = shot.Hour * 60f;
                camera.transform.SetPositionAndRotation(shot.At, Quaternion.Euler(shot.Pitch, shot.Yaw, 0f));
                camera.fieldOfView = shot.Fov;
                camera.orthographic = shot.Size > 0f;
                camera.orthographicSize = Mathf.Max(shot.Size, 1f);
                if (set == null || set.Place.Id != shot.Place)
                {
                    set?.Dispose();
                    if (holder != null) Object.Destroy(holder);
                    holder = new GameObject(shot.Place);
                    var watch = Stopwatch.StartNew();
                    set = await PlaceAssets.Open(Places.Find(shot.Place), holder.transform, shot.At);
                    var open = watch.ElapsedMilliseconds;
                    // 边走边装：记下最长的一帧。
                    double worst = 0, last = watch.Elapsed.TotalMilliseconds;
                    while (!set.Complete)
                    {
                        set.Step(camera);
                        await Awaitable.NextFrameAsync();
                        worst = Math.Max(worst, watch.Elapsed.TotalMilliseconds - last);
                        last = watch.Elapsed.TotalMilliseconds;
                    }
                    report.Add($"{shot.Place}: 打开 {open} ms，全部装完 {watch.ElapsedMilliseconds} ms，后台最长一帧 {worst:0} ms；布局 {set.Layouts.Count}，道具 {set.Props?.Count}，活动件 {set.Movers.Count}，灯 {Sum(set, l => l.Lamps.Count)}，座位 {Sum(set, l => l.Spots.FindAll(s => s.Kind == "sit").Count)}，碰撞体 {set.Root.GetComponentsInChildren<Collider>(true).Length}");
                    if (set.Place.Id == Places.City) Doors(set, report);
                }
                // 重新进一次，天光直接跳到这一刻；灯、雾、云慢慢亮起来，多走几帧让它们到位。
                sky.Enter(set.Place, set.Layouts, set.Root);
                var at = camera.transform.position = shot.At.y < 3f ? Stand(set, shot.At) : shot.At;
                for (var i = 0; i < 30; i++)
                {
                    set.Step(camera);
                    sky.Step(0.05f, clock, at);
                    await Awaitable.NextFrameAsync();
                }
                set.Step(camera);
                sky.Step(0.05f, clock, at);
                camera.targetTexture = target;
                var draw = Stopwatch.StartNew();
                camera.Render();
                var cpu = draw.Elapsed.TotalMilliseconds;
                camera.targetTexture = null;
                RenderTexture.active = target;
                picture.ReadPixels(new Rect(0, 0, target.width, target.height), 0, 0);
                RenderTexture.active = null;
                File.WriteAllBytes(Path.Combine(dir, shot.Name + ".jpg"), picture.EncodeToJPG(88));
                await Awaitable.NextFrameAsync();
                report.Add(string.Format(CultureInfo.InvariantCulture, "{0}: 画 {1:0.0} ms，绘制 {2}，三角面 {3:0.00} M；道具画了 {4} 件、{5} 批", shot.Name, cpu, draws.LastValue, tris.LastValue / 1e6, set.Props?.Drawn, set.Props?.Batches));
            }
            set?.Dispose();
            File.WriteAllLines(Path.Combine(dir, "report.txt"), report);
            foreach (var line in report) Debug.Log("[shots] " + line);
        }

        // 人眼高度：给的是平面上的位置，脚踩在哪按碰撞体；这里站不下（盖了楼、摆了东西）就挪到最近的走路点。
        static Vector3 Stand(PlaceAssets set, Vector3 at)
        {
            const float eyes = 1.62f;
            const int world = 1 << 8;
            Physics.SyncTransforms();
            var node = at;
            var near = float.MaxValue;
            foreach (var l in set.Layouts)
                foreach (var n in l.Nodes)
                {
                    var away = (n.x - at.x) * (n.x - at.x) + (n.z - at.z) * (n.z - at.z);
                    if (away >= near) continue;
                    near = away;
                    node = n;
                }
            if (near == float.MaxValue) return at;
            if (Physics.Raycast(new Vector3(at.x, node.y + 2.4f, at.z), Vector3.down, out var ground, 5f, world)
                && !Physics.CheckCapsule(ground.point + Vector3.up * 0.6f, ground.point + Vector3.up * eyes, 0.35f, world)) node = ground.point;
            return node + Vector3.up * eyes;
        }

        // 街上的门和房间对不对得上：这是几件资产之间的约定，单看一件看不出来。
        static void Doors(PlaceAssets set, List<string> report)
        {
            var open = new HashSet<string>();
            foreach (var l in set.Layouts)
                foreach (var d in l.Doors)
                {
                    var to = Places.Through(Places.City, d.Id).Place;
                    if (to == Places.City) report.Add($"对不上：{l.Key} 的门「{d.Id}」不通往任何房间");
                    else if (!open.Add(d.Id)) report.Add($"对不上：通往 {to} 的门「{d.Id}」不止一道");
                    else open.Add(to);
                }
            foreach (var p in Places.All)
                if (p.Kind == PlaceKind.Room && p.Out == Places.City && !open.Contains(p.Id)) report.Add($"对不上：街上没有通往 {p.Id}（{p.Name}）的门");
        }

        static int Sum(PlaceAssets set, Func<Layout, int> count)
        {
            var n = 0;
            foreach (var l in set.Layouts) n += count(l);
            return n;
        }

        // 停在某一刻的钟。
        sealed class Still : IClock
        {
            public float At = 13 * 60f;
            public int Minutes => Mathf.FloorToInt(At);
            public string Slot => WorldClock.SlotAt(Minutes);
            public float Night => WorldClock.NightAt(At);
            public bool Running { get; set; }
            public event Action<string> SlotChanged { add { } remove { } }
            public event Action DayChanged { add { } remove { } }
            public void Advance(int minutes) => At += minutes;
            public async Awaitable Sleep() => await Awaitable.NextFrameAsync();
        }
    }
}
