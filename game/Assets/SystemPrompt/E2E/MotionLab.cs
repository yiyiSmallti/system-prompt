#if UNITY_EDITOR || SP_E2E
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using SystemPrompt.World;
using UnityEngine;

namespace SystemPrompt.E2E
{
    // 动作逐段试一遍：登记表（motions.json）里每个姿势、每个动作，挑出用得上那几份动作的人，配好它要的椅子、桌子、台面、床、墙，按固定步长放一整圈。
    // 一段一张图：上排斜前方，下排侧面，从左到右是时间。量得出来的毛病（浮空、陷地、手插进桌面、关节跳开、东西没拿出来）和错误日志写进 report.json，
    // 图由 game/Tools/motion_sheets.py 拼成带标题的大张。
    // 用法：HOME=<空目录> CFFIXED_USER_HOME=<同一个> <测试版> -motions <输出目录> [-people 外观,外观] [-only 名字,名字] [-kinds pose,walk,act,over]
    // -rain <伞的 id>：人人撑着这把伞做，看举伞的胳膊盖在各种姿势、动作上对不对。
    // -look <度>：右手边这么多度、一米四开外站着个人，边做边看着他，看眼睛什么时候放开、贴着脸的手跟不跟头。
    // -reel <单子.json>：不量毛病，照单子（Reel）演一段给人看，每秒三十张图存进输出目录，再用 ffmpeg 连成片子。
    // 不进标题，不碰存档。退出码 0 = 都找得到，没有错误日志。
    public sealed class MotionLab : MonoBehaviour
    {
        const BindingFlags Any = BindingFlags.Static | BindingFlags.NonPublic;
        const float Dt = 1f / 60f, Apart = 14f, Stroll = 1.35f;
        const int Wide = 240, High = 340, Fine = 2, Solid = 1 << 8;
        const string Lent = "energy_drink";                      // 递出去、捡起来的那件

        [Serializable] sealed class Row { public string file, kind, name, look, clip, on; public float length; public int shots; public List<string> faults = new List<string>(); }
        [Serializable] sealed class Report { public Row[] rows; }

        // 坐着、走着、拿着东西的时候再做这些动作，看叠得上叠不上。
        static readonly string[] Common = { "wave", "nod", "think", "give", "consume", "laugh", "surprise", "photo" };

        string outDir, reel, rain;
        string[] people, only, kinds;
        float? mate;
        Camera lens;
        RenderTexture canvas, small;
        Texture2D cell;
        Material floorLook, woodLook, topLook, clothLook;
        readonly List<Row> rows = new List<Row>();
        readonly List<Color32[]> cells = new List<Color32[]>();
        readonly HashSet<string> logged = new HashSet<string>();
        Row current;
        float spot;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            var args = Environment.GetCommandLineArgs();
            string After(string key)
            {
                var i = Array.IndexOf(args, key);
                return i >= 0 && i + 1 < args.Length ? args[i + 1] : null;
            }
            string[] List(string key) => After(key)?.Split(new[] { ',' }, StringSplitOptions.RemoveEmptyEntries);
            if (After("-motions") is not string to) return;
            var go = new GameObject("Motion Lab");
            DontDestroyOnLoad(go);
            var lab = go.AddComponent<MotionLab>();
            (lab.outDir, lab.reel, lab.rain, lab.people, lab.only, lab.kinds) = (to, After("-reel"), After("-rain"), List("-people"), List("-only"), List("-kinds"));
            if (After("-look") is string side) lab.mate = float.Parse(side, System.Globalization.CultureInfo.InvariantCulture);
        }

        async void Start()
        {
            var broken = false;
            try { await Run(); }
            catch (Exception e)
            {
                broken = true;
                Debug.LogException(e);
            }
            File.WriteAllText(Path.Combine(outDir, "report.json"), JsonUtility.ToJson(new Report { rows = rows.ToArray() }, true));
            Application.Quit(broken || logged.Count > 0 ? 1 : 0);
        }

        async Awaitable Run()
        {
            Directory.CreateDirectory(outDir);
            aimed = Motions.Standing;
            Application.logMessageReceived += OnLog;
            QualitySettings.vSyncCount = 0;
            Application.targetFrameRate = -1;
            Time.captureDeltaTime = Dt;                          // 踩着拍子的动作看的是 Time.time
            AudioListener.volume = 0f;
            Light();
            if (reel != null)
            {
                await Show(JsonUtility.FromJson<Reel>(File.ReadAllText(reel)));
                return;
            }

            var poses = (Dictionary<string, PoseDef>)typeof(Motions).GetField("poses", Any).GetValue(null);
            var acts = (Dictionary<string, ActDef>)typeof(Motions).GetField("acts", Any).GetValue(null);
            var styles = (Dictionary<string, string>)typeof(Motions).GetField("styles", Any).GetValue(null);
            var looks = new List<string>();
            foreach (var look in people ?? new[] { "crowd_girl_a", "crowd_boy_a", "player_female", "player_male" }.Concat(styles.Keys).Distinct())
            {
                if (Resources.Load<TextAsset>($"{PersonModel.Folder}{look}/{look}") == null) continue;
                await Figure.Preload(look);
                looks.Add(look);
            }

            Rota();
            if (Doing("pose"))
                foreach (var (def, names) in Same(poses))
                    foreach (var on in Needs(names[0], def))
                        foreach (var look in Wearers(looks, def.Clip, def.Rest, def.Say, on == "desk" ? Motions.AtDesk(def.Clip) : null))
                            await Pose(look, names[0], def, on);
            if (Doing("walk"))
            {
                foreach (var look in Wearers(looks, Motions.Walk, Motions.Run, Motions.Sprint)) await Walk(look, null);
                foreach (var (def, names) in Same(poses))
                    if (def.Walks)
                        foreach (var look in Wearers(looks, def.Clip)) await Walk(look, names[0]);
            }
            if (Doing("act"))
                foreach (var (def, names) in Same(acts))
                    foreach (var look in Wearers(looks, def.Clip)) await Act(look, names[0], def, Under(def, poses), null);
            if (Doing("over"))
                foreach (var name in Common)
                    foreach (var (look, pose, on) in new[] { ("player_female", "sit", "desk"), ("player_male", "sit", "chair"), ("player_female", "walk", "") })
                        if (looks.Contains(look)) await Act(look, name, Motions.Act(name), pose, on);
        }

        // 有名字的人排班里的姿势，本人那副身子都得有动作（有几段只给男生 K 过）。
        static void Rota()
        {
            foreach (var npc in Content.Npcs)
            {
                if (npc.Plan == null || Resources.Load<TextAsset>($"{PersonModel.Folder}{npc.Look}/{npc.Look}") == null) continue;
                var bank = PersonModel.Get(npc.Look).Clips;
                foreach (var way in npc.Plan.Select(p => p.Pose.Substring(p.Pose.IndexOf('/') + 1)).Distinct())
                    if (Motions.Pose(way) is var def && Lacks(bank, def.Clip, def.Rest, def.Say) is string clip) Debug.LogError($"{npc.Name}（{npc.Look}）摆不出「{way}」：没有 {clip}");
            }
        }

        static string Lacks(ClipBank bank, params string[] clips) => clips.FirstOrDefault(c => c != null && !bank.Has(c));

        bool Doing(string kind) => kinds == null || Array.IndexOf(kinds, kind) >= 0;

        // 几个名字叫的是同一个动作，试一遍就够。
        IEnumerable<(T Def, string[] Names)> Same<T>(Dictionary<string, T> table) => table.GroupBy(p => p.Value).Select(g => (g.Key, g.Select(p => p.Key).ToArray()))
            .Where(g => only == null || g.Item2.Any(n => Array.IndexOf(only, n) >= 0)).ToArray();

        // 这几段动作各人用的可能是自己那份：每一份挑头一个用它的人，缺了哪段的不算。
        static IEnumerable<string> Wearers(List<string> looks, params string[] clips)
        {
            var seen = new HashSet<string>();
            foreach (var look in looks)
            {
                var bank = PersonModel.Get(look).Clips;
                if (Lacks(bank, clips) != null) continue;
                var fresh = false;
                foreach (var clip in clips)
                    if (clip != null) fresh |= seen.Add(bank.Get(clip).Name);
                if (fresh) yield return look;
            }
        }

        // ------------------------------------------------------------------ 要什么家具

        static IEnumerable<string> Needs(string name, PoseDef def)
        {
            if (def.Lie) yield return "bed";
            else if (def.Astride) yield return "scooter";
            else if (def.Seat)
            {
                if (Motions.Suits(name, false)) yield return def.Ground ? "ground" : name.Contains("stool") ? "stool" : name.Contains("step") ? "step" : "chair";
                if (Motions.Suits(name, true)) yield return "desk";
            }
            else yield return def.Counter ? "counter" : def.Wall > 0f ? "wall" : "";
        }

        // 动作是从哪种姿势里做的：坐着、躺着 K 的得先坐着、躺着，在台面上干活的先站到台面后头。
        static string Under(ActDef def, Dictionary<string, PoseDef> poses)
        {
            if (def.Counter) return poses.First(p => p.Value.Counter).Key;
            return def.Lie ? "lie" : def.Seat ? "sit" : null;
        }

        // 尺寸和 K 动作时用的家具一样。人站在（坐在）返回的这一点上，朝 +z。
        Transform Furnish(string on, out Vector3 at)
        {
            var stage = new GameObject($"stage {on}").transform;
            stage.position = new Vector3(spot += Apart, 0f, 0f);
            at = stage.position;
            Box(new Vector3(0f, -0.05f, 1f), new Vector3(Apart - 2f, 0.1f, 14f), floorLook);
            switch (on)
            {
                case "chair": Seat(0.43f, 0.42f, 0.4f); break;
                case "stool": Seat(0.43f, 0.34f, 0.34f); break;
                case "step": Seat(0.36f, 1.4f, 0.5f); break;
                case "scooter": Seat(0.745f, 0.26f, 0.5f); break;
                case "desk":
                    Seat(0.43f, 0.42f, 0.4f);
                    Box(new Vector3(0f, 0.705f, 0.55f), new Vector3(0.7f, 0.03f, 0.45f), topLook);
                    break;
                case "bed": Seat(0.5f, 1.05f, 2.1f, clothLook); break;
                case "counter": Box(new Vector3(0f, 0.45f, 0.525f), new Vector3(1.4f, 0.9f, 0.45f), topLook); break;
                case "wall": Box(new Vector3(0f, 1.2f, -0.32f), new Vector3(2.4f, 2.4f, 0.1f), clothLook); break;
            }
            if (on is "chair" or "stool" or "step" or "scooter" or "desk") at += Vector3.up * stage.GetChild(1).localScale.y;
            if (on == "bed") at += Vector3.up * 0.5f;
            Physics.SyncTransforms();
            return stage;

            void Seat(float high, float wide, float deep, Material look = null) => Box(new Vector3(0f, high / 2f, 0f), new Vector3(wide, high, deep), look != null ? look : woodLook);
            void Box(Vector3 middle, Vector3 size, Material look)
            {
                var box = GameObject.CreatePrimitive(PrimitiveType.Cube);
                box.layer = OpenWorld.WorldLayer;
                box.transform.SetParent(stage, false);
                box.transform.localPosition = middle;
                box.transform.localScale = size;
                box.GetComponent<Renderer>().sharedMaterial = look;
            }
        }

        // ------------------------------------------------------------------ 一段一段

        // 姿势：先放主要的那段，有歇着的接着看歇着的，有说话的最后开口说两句。
        async Awaitable Pose(string look, string name, PoseDef def, string on)
        {
            var clips = PersonModel.Get(look).Clips;
            var clip = clips.Get(on == "desk" ? Motions.AtDesk(def.Clip) : def.Clip);
            if (clip == null) return;
            var row = Begin("pose", look, name, clip.Name, on, def);
            var stage = Furnish(on, out var at);
            var f = Put(look, at);
            f.Pose(name);
            await Go(f, 50, 0f);
            row.length = clip.Length;
            var watch = new Watch(f, def, on);
            await Take(f, watch, Mathf.RoundToInt(clip.Length * 60f), def.Say == null ? 8 : 6, 0f);
            if (def.Say != null)
            {
                f.Talking = true;
                await Go(f, 70, 0f, watch);
                await Take(f, watch, 150, 2, 0f);
            }
            foreach (var held in def.Held)
                if (held.Always && f.Prop(held.Id == HandProp.Own ? Motions.PhoneOf(look) : held.Id) == null) row.faults.Add($"没拿出来：{held.Id}");
            watch.Tell(row);
            End(row);
            f.Dispose();
            Destroy(stage.gameObject);
        }

        async Awaitable Walk(string look, string name)
        {
            foreach (var speed in name == null ? new[] { 1.35f, 4.6f, 6.6f } : new[] { Stroll })
            {
                var row = Begin("walk", look, name ?? $"{speed:0.0} 米每秒", PersonModel.Get(look).Clips.Get(name == null ? speed < 2f ? Motions.Walk : speed < 6f ? Motions.Run : Motions.Sprint : Motions.Pose(name).Clip).Name, "", Motions.Standing);
                var stage = Furnish("", out var at);
                stage.GetChild(0).localScale = new Vector3(Apart - 2f, 0.1f, 90f);
                Physics.SyncTransforms();
                var f = Put(look, at + Vector3.back * 6f);
                f.Pose(name);
                await Go(f, 90, speed);
                var watch = new Watch(f, Motions.Standing, "") { Walking = true };
                row.length = 1f;
                await Take(f, watch, 60, 8, speed);
                watch.Tell(row);
                End(row);
                f.Dispose();
                Destroy(stage.gameObject);
            }
        }

        // pose 是从什么姿势里做，walk 是走着；on 空着按姿势自己要的来。
        async Awaitable Act(string look, string name, ActDef act, string pose, string on)
        {
            var clip = act == null ? null : PersonModel.Get(look).Clips.Get(act.Clip);
            if (clip == null) return;
            var (walking, def) = (pose == "walk", Motions.Pose(pose == "walk" ? null : pose));
            on ??= act.Seat && Motions.OnDesk(act.Clip) ? "desk" : Needs(pose ?? "stand", def).First();
            var row = Begin(pose == null ? "act" : "over", look, pose == null ? name : $"{name} {pose}", clip.Name, on, def);
            var stage = Furnish(on, out var at);
            var f = Put(look, walking ? at + Vector3.back * 6f : at);
            f.Pose(walking ? null : pose);
            await Go(f, 60, walking ? Stroll : 0f);
            var watch = new Watch(f, def, on) { Walking = walking, Whole = !act.Upper };
            var length = f.Play(name, act.Lent.y < float.MaxValue ? Lent : null);
            row.length = length;
            // 碰到东西的那一下一定截到，剩下的均匀取。
            await Take(f, watch, Mathf.RoundToInt((length + 0.3f) * 60f), 8, walking ? Stroll : 0f, act.Hits.Length > 0 ? act.Hits[0] / act.Rate : -1f);
            watch.Tell(row);
            End(row);
            f.Dispose();
            Destroy(stage.gameObject);
        }

        Figure Put(string look, Vector3 at)
        {
            var f = new Figure(look, null) { Umbrella = rain };
            f.Root.position = at;
            f.Placed();
            return f;
        }

        async Awaitable Go(Figure f, int frames, float speed, Watch watch = null)
        {
            for (var i = 0; i < frames; i++) await Step(f, speed, watch);
        }

        async Awaitable Step(Figure f, float speed, Watch watch)
        {
            f.Root.position += Vector3.forward * (speed * Dt);
            if (mate is float side) f.LookAt(f.Root.position + Quaternion.Euler(0f, side, 0f) * Vector3.forward * 1.4f + Vector3.up * 1.5f);
            Aim(f, 0);                                           // 远近分级看镜头在哪
            f.Animate(Dt, speed);
            watch?.Look();
            await Awaitable.NextFrameAsync();
        }

        async Awaitable Take(Figure f, Watch watch, int frames, int shots, float speed, float hit = -1f)
        {
            var at = Enumerable.Range(0, shots).Select(i => Mathf.RoundToInt((i + 0.5f) * frames / shots)).ToArray();
            if (hit >= 0f)
            {
                var frame = Mathf.RoundToInt(hit * 60f);
                at[Array.IndexOf(at, at.OrderBy(a => Mathf.Abs(a - frame)).First())] = frame;
            }
            for (var i = 0; i <= frames; i++)
            {
                await Step(f, speed, watch);
                foreach (var a in at)
                    if (a == i)
                        for (var side = 0; side < 2; side++) Shoot(f, side);
            }
        }

        // ------------------------------------------------------------------ 演一段

        // 一场一场接着来。地方以这一场的原点算，人朝 yaw（0 是 +z，也就是朝镜头那边站）。
        [Serializable] sealed class Reel { public Scene[] scenes = Array.Empty<Scene>(); }

        // eye、look 是镜头在哪、看哪，to、turn 是这一场结束时的；follow 的镜头跟着头一个人往前走。on 是给头一个人的家具（Furnish）。
        [Serializable] sealed class Scene { public string on = ""; public float seconds = 4f, fov = 26f; public bool follow; public float[] eye, look, to, turn; public Player[] people = Array.Empty<Player>(); }

        [Serializable] sealed class Player { public string look, pose; public float[] at = { 0f, 0f, 0f }; public float yaw, speed; public Cue[] cues = Array.Empty<Cue>(); }

        // 第 at 秒：换个姿势、做个动作（item 是递出去的东西），或者说 say 秒的话。
        [Serializable] sealed class Cue { public float at, say; public string act, pose, item; }

        async Awaitable Show(Reel reel)
        {
            const int wide = 1280, high = 720;
            var film = new RenderTexture(wide, high, 24) { antiAliasing = 8 };
            var frame = new Texture2D(wide, high, TextureFormat.RGB24, false);
            var shot = 0;
            foreach (var look in reel.scenes.SelectMany(s => s.people).Select(p => p.look).Distinct()) await Figure.Preload(look);
            foreach (var scene in reel.scenes)
            {
                current = new Row { kind = "reel", name = $"第 {rows.Count + 1} 场", on = scene.on, length = scene.seconds };
                rows.Add(current);
                var stage = Furnish(scene.on, out var origin);
                stage.GetChild(0).localScale = new Vector3(60f, 0.1f, 90f);
                Physics.SyncTransforms();
                Vector3 At(float[] v) => new Vector3(v[0], v[1], v[2]);
                var ground = new Vector3(origin.x, 0f, origin.z);
                var cast = scene.people.Select((p, i) => Put(p.look, (i == 0 ? origin : ground) + At(p.at))).ToArray();
                for (var i = 0; i < cast.Length; i++)
                {
                    cast[i].Root.rotation = Quaternion.Euler(0f, scene.people[i].yaw, 0f);
                    cast[i].Placed();
                    cast[i].Pose(string.IsNullOrEmpty(scene.people[i].pose) ? null : scene.people[i].pose);
                }
                var began = cast[0].Root.position;
                var quiet = new float[cast.Length];
                lens.fieldOfView = scene.fov;
                Vector3 eye = At(scene.eye), look = At(scene.look), to = scene.to is { Length: 3 } ? At(scene.to) : eye, turn = scene.turn is { Length: 3 } ? At(scene.turn) : look;
                var frames = Mathf.RoundToInt(scene.seconds / Dt);
                for (var k = -60; k < frames; k++)                // 先站稳一秒再开拍
                {
                    var time = k * Dt;
                    var u = Mathf.SmoothStep(0f, 1f, Mathf.Clamp01(time / scene.seconds));
                    var with = scene.follow ? cast[0].Root.position - began : Vector3.zero;
                    lens.transform.position = ground + with + Vector3.Lerp(eye, to, u);
                    lens.transform.LookAt(ground + with + Vector3.Lerp(look, turn, u));
                    for (var i = 0; i < cast.Length; i++)
                    {
                        foreach (var cue in scene.people[i].cues)
                        {
                            if (Mathf.RoundToInt(cue.at / Dt) != k) continue;
                            if (!string.IsNullOrEmpty(cue.pose)) cast[i].Pose(cue.pose);
                            if (!string.IsNullOrEmpty(cue.act)) cast[i].Play(cue.act, string.IsNullOrEmpty(cue.item) ? null : cue.item);
                            if (cue.say > 0f) quiet[i] = cue.at + cue.say;
                        }
                        cast[i].Talking = time >= 0f && time < quiet[i];
                        cast[i].Root.position += cast[i].Root.forward * (scene.people[i].speed * Dt);
                        cast[i].Animate(Dt, scene.people[i].speed);
                    }
                    await Awaitable.NextFrameAsync();
                    if (k < 0 || k % 2 != 0) continue;
                    lens.targetTexture = film;
                    lens.Render();
                    lens.targetTexture = null;
                    RenderTexture.active = film;
                    frame.ReadPixels(new Rect(0, 0, wide, high), 0, 0);
                    RenderTexture.active = null;
                    File.WriteAllBytes(Path.Combine(outDir, $"{++shot:00000}.jpg"), frame.EncodeToJPG(93));
                }
                foreach (var f in cast) f.Dispose();
                Destroy(stage.gameObject);
            }
        }

        // ------------------------------------------------------------------ 拍

        void Light()
        {
            var sun = new Vector3(-0.55f, 0.62f, 0.60f).normalized;
            Shader.SetGlobalVector("_CityLight", new Vector4(sun.x, sun.y, sun.z, 1f));
            Shader.SetGlobalVector("_CityLit", new Color(1f, 0.99f, 0.965f));
            Shader.SetGlobalVector("_CityShade", new Color(1f, 1f, 1.02f));
            Shader.SetGlobalVector("_CityFill", new Color(0.98f, 1f, 1.05f));
            Shader.SetGlobalVector("_CityBounce", new Color(1.04f, 1f, 0.97f));
            Shader.SetGlobalVector("_CityFog", Vector4.zero);
            Shader.SetGlobalVector("_CityLamps", new Vector4(0f, 50f, 60f, 0f));
            Shader.SetGlobalFloat("_CitySamples", 4f);
            FigureLight.ToSun = sun;
            FigureLight.Wind = Vector3.zero;
            lens = new GameObject("Motion Lab Lens").AddComponent<Camera>();
            lens.clearFlags = CameraClearFlags.SolidColor;
            lens.backgroundColor = new Color(0.86f, 0.91f, 0.97f);
            lens.nearClipPlane = 0.05f;
            lens.farClipPlane = 60f;
            lens.fieldOfView = 22f;
            lens.allowHDR = false;
            lens.enabled = false;
            FigureLight.View = lens;
            FigureShadow.On(lens);
            canvas = new RenderTexture(Wide * Fine, High * Fine, 24) { antiAliasing = 4 };
            small = new RenderTexture(Wide, High, 0);
            cell = new Texture2D(Wide, High, TextureFormat.RGB24, false);
            Material Flat(float r, float g, float b) => CityLook.Make("opaque", new Color(r, g, b), new Color(r * 0.8f, g * 0.78f, b * 0.86f), null);
            (floorLook, woodLook, topLook, clothLook) = (Flat(0.84f, 0.85f, 0.88f), Flat(0.80f, 0.70f, 0.58f), Flat(0.76f, 0.58f, 0.40f), Flat(0.86f, 0.88f, 0.94f));
        }

        void Aim(Figure f, int side)
        {
            var seated = aimed.Seat || aimed.Lie;
            var at = f.Root.position + (seated ? new Vector3(0f, 0.30f, aimed.Lie ? 0f : 0.15f) : Vector3.up * (f.Height * 0.5f));
            var from = Quaternion.Euler(0f, side == 0 ? 28f : 90f, 0f) * Vector3.forward + Vector3.up * (aimed.Lie ? 0.55f : 0.16f);
            lens.transform.position = at + from.normalized * (aimed.Lie ? 6.4f : 5.4f);
            lens.transform.LookAt(at);
        }

        PoseDef aimed;                                          // 按站着、坐着、躺着取景

        void Shoot(Figure f, int side)
        {
            Aim(f, side);
            lens.targetTexture = canvas;
            lens.Render();
            lens.targetTexture = null;
            Graphics.Blit(canvas, small);
            RenderTexture.active = small;
            cell.ReadPixels(new Rect(0, 0, Wide, High), 0, 0);
            RenderTexture.active = null;
            cells.Add(cell.GetPixels32());
        }

        Row Begin(string kind, string look, string name, string clip, string on, PoseDef def)
        {
            cells.Clear();
            aimed = def;
            current = new Row { kind = kind, look = look, name = name, clip = clip, on = on, file = $"{rows.Count + 1:0000}-{kind}-{name.Replace(' ', '-')}-{look}.jpg" };
            rows.Add(current);
            return current;
        }

        // cells 里一格正面一格侧面挨着放，拼成上下两排。
        void End(Row row)
        {
            row.shots = cells.Count / 2;
            var sheet = new Texture2D(row.shots * Wide, 2 * High, TextureFormat.RGB24, false);
            for (var i = 0; i < cells.Count; i++) sheet.SetPixels32(i / 2 * Wide, (1 - i % 2) * High, Wide, High, cells[i]);
            sheet.Apply();
            File.WriteAllBytes(Path.Combine(outDir, row.file), sheet.EncodeToJPG(88));
            Destroy(sheet);
            current = null;
        }

        void OnLog(string text, string trace, LogType type)
        {
            if (type is LogType.Log or LogType.Warning) return;
            if (logged.Add(text)) current?.faults.Add("错误日志：" + text.Split('\n')[0]);
        }

        // ------------------------------------------------------------------ 量

        // 一段动作里量得出来的毛病。脚看前脚掌的关节离地多高，手看指节在不在桌面里，跳看关节一帧挪多远。
        sealed class Watch
        {
            const float Sunk = 0.02f, Floating = 0.035f, Leap = 0.11f;
            static readonly int[] Joints = { Bone.Head, Bone.LeftHand, Bone.RightHand, Bone.LeftFoot, Bone.RightFoot };
            readonly Figure f;
            readonly PoseDef def;
            readonly PersonModel model;
            readonly string on;
            readonly Vector3[] was = new Vector3[Joints.Length];
            float deep, high, stab, leap;
            int frames, deepAt, highAt, stabAt, leapAt, leapOf, up;
            public bool Walking, Whole;

            public Watch(Figure f, PoseDef def, string on) => (this.f, this.def, this.on, model) = (f, def, on, PersonModel.Get(f.Look));

            public void Look()
            {
                var ball = model.Ball * f.Height / model.Data.height;
                if (!def.Seat && !def.Lie)
                {
                    float left = f.Joint(Bone.LeftToes).position.y - ball, right = f.Joint(Bone.RightToes).position.y - ball, low = Mathf.Min(left, right);
                    if (-low > deep) (deep, deepAt) = (-low, frames);
                    // 跪下、躺倒的脚本来就不踩地；全身的招式跳起来不超过半秒多。
                    up = low > Floating && f.Joint(Bone.Hips).position.y > 0.4f * f.Height ? up + 1 : 0;
                    if (up > (Whole ? 40 : 12) && low > high) (high, highAt) = (low, frames);
                }
                if (on is "desk" or "counter")
                {
                    var top = on == "desk" ? 0.72f : 0.90f;
                    for (var b = Bone.LeftFingers; b < Bone.All; b++)
                    {
                        var p = f.Joint(b).position;
                        if (Mathf.Abs(p.x - f.Root.position.x) > 0.34f || p.z < 0.34f || p.z > 0.74f || p.y < top - 0.12f) continue;
                        if (top - p.y > stab) (stab, stabAt) = (top - p.y, frames);
                    }
                }
                for (var i = 0; i < Joints.Length; i++)
                {
                    var p = f.Joint(Joints[i]).position - f.Root.position;
                    var step = Vector3.Distance(p, was[i]);
                    if (frames > 0 && step > leap) (leap, leapAt, leapOf) = (step, frames, Joints[i]);
                    was[i] = p;
                }
                frames++;
            }

            public void Tell(Row row)
            {
                string At(int frame) => $"{frame / 60f:0.00} 秒";
                if (deep > Sunk) row.faults.Add($"脚陷进地里 {deep * 100f:0.0} 厘米（{At(deepAt)}）");
                if (high > 0f && !Walking) row.faults.Add($"人浮着 {high * 100f:0.0} 厘米（{At(highAt)}）");
                if (stab > 0.004f) row.faults.Add($"手指插进桌面 {stab * 100f:0.0} 厘米（{At(stabAt)}）");
                if (leap > Leap && !Walking && !Whole) row.faults.Add($"{Bone.Name[leapOf].Substring(PersonModel.Prefix.Length)} 一帧挪了 {leap * 100f:0} 厘米（{At(leapAt)}）");
            }
        }
    }
}
#endif
