#if UNITY_EDITOR || SP_E2E
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using SystemPrompt.Battle;
using SystemPrompt.UI;
using SystemPrompt.World;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.UIElements;
using Engine = SystemPrompt.World.Quests;
using MouseButton = UnityEngine.InputSystem.LowLevel.MouseButton;
using Pointer = UnityEngine.InputSystem.Pointer;

namespace SystemPrompt.E2E
{
    // 大世界界面的截图台：从「直接进城」开始，把 HUD、对白框、地图、委托册、商店、背包、委托板、相机、相册一页页打开拍下来。
    // 每拍一张顺手查一遍版面（字被截掉、放不下、跑出底板或画面、叠在一起、和底色分不清），再核对该发生的事（买了扣钱、传送到了
    // 信标、照片进了存档目录……），写进 report.txt。键盘、手柄、鼠标都是虚拟设备，走的是和玩家一样的路。
    // 用法：HOME=<空目录> CFFIXED_USER_HOME=<同一个> SP_LAB_HOME=<同一个> <测试版> -worldUi <输出目录> [-worldUiOnly hud,map,...]
    //       -screen-fullscreen 0 -screen-width 1600 -screen-height 900
    // 存档目录不在 SP_LAB_HOME 里就不跑，免得动到真的存档。退出码 0 = 都拍到、都核对上、没有错误日志。
    public sealed class WorldUiLab : MonoBehaviour
    {
        const BindingFlags Any = BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;
        const string Me = "测试员";

        string outDir;
        string[] only;
        GameRoot game;
        VisualElement ui;
        Keyboard kb;
        Gamepad pad;
        Mouse mouse;
        Vector2 pointer = new Vector2(8f, 8f);
        readonly StringBuilder report = new StringBuilder();
        readonly HashSet<string> logged = new HashSet<string>();
        int failed, shots, remarks;
        string group = "start";

        OpenWorld World => OpenWorld.Current;
        WorldScreen Hud => game.City;
        WorldSave Save => game.State.world;
        Engine Quests => Engine.Of(game);

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            var args = Environment.GetCommandLineArgs();
            var i = Array.IndexOf(args, "-worldUi");
            if (i < 0 || i + 1 >= args.Length) return;
            var go = new GameObject("World UI Lab");
            DontDestroyOnLoad(go);
            var lab = go.AddComponent<WorldUiLab>();
            lab.outDir = args[i + 1];
            var j = Array.IndexOf(args, "-worldUiOnly");
            if (j >= 0 && j + 1 < args.Length) lab.only = args[j + 1].Split(new[] { ',', ' ' }, StringSplitOptions.RemoveEmptyEntries);
        }

        IEnumerator Start()
        {
            Directory.CreateDirectory(outDir);
            Application.logMessageReceived += OnLog;
            QualitySettings.vSyncCount = 0;
            Application.targetFrameRate = 60;
            AudioListener.volume = 0f;
            InputSystem.settings.backgroundBehavior = InputSettings.BackgroundBehavior.IgnoreFocus;
            kb = InputSystem.AddDevice<Keyboard>("Lab Keyboard");
            pad = InputSystem.AddDevice<Gamepad>("Lab Gamepad");
            mouse = InputSystem.AddDevice<Mouse>("Lab Mouse");
            foreach (var device in InputSystem.devices.ToList())
                if (device is Pointer && device != mouse || device is Keyboard && device != kb || device is Gamepad && device != pad) InputSystem.DisableDevice(device);
            pad.MakeCurrent();
            mouse.MakeCurrent();
            kb.MakeCurrent();

            while (GameRoot.Instance == null) yield return null;
            game = GameRoot.Instance;
            if (!Sandboxed())
            {
                Destroy(game.gameObject);      // 别让它在退出时往真的存档目录里写
                yield return null;
                Finish(3);
                yield break;
            }
            ui = game.GetComponent<UIDocument>().rootVisualElement;
            yield return Until(() => game.Title.Ready && !game.Transitions.Busy, 30f, "标题画面");
            game.StartInCity(Me, "male");
            yield return Until(() => World != null && World.Exploring, 90f, "进大世界");

            var groups = new (string Id, Func<IEnumerator> Body)[]
            {
                ("room", Room), ("hud", OnFoot), ("talk", Talk), ("map", Map), ("quests", Requests), ("shop", Shop), ("bag", Bag), ("board", Board), ("photo", Photo), ("maze", Maze),
            };
            if (World != null)
                foreach (var (id, body) in groups)
                {
                    if (only != null && Array.IndexOf(only, id) < 0) continue;
                    group = id;
                    var from = Time.realtimeSinceStartup;
                    yield return Guard(body());
                    yield return Clear();
                    Note($"{id}：{Time.realtimeSinceStartup - from:0.0} 秒");
                }
            Finish(failed > 0 || logged.Count > 0 ? 1 : 0);
        }

        // 只在给实验室用的空目录里跑。
        bool Sandboxed()
        {
            var home = Environment.GetEnvironmentVariable("SP_LAB_HOME");
            string Plain(string p) => p.StartsWith("/private/", StringComparison.Ordinal) ? p.Substring(8) : p;
            if (!string.IsNullOrEmpty(home) && Plain(Application.persistentDataPath).StartsWith(Plain(home).TrimEnd('/') + "/", StringComparison.Ordinal)) return true;
            Fail($"存档目录 {Application.persistentDataPath} 不在 SP_LAB_HOME（{home}）里，不跑");
            return false;
        }

        void Finish(int code)
        {
            report.Insert(0, $"{shots} 张图，{failed} 处没通过，{remarks} 条版面提醒，{logged.Count} 种错误日志\n\n");
            File.WriteAllText(Path.Combine(outDir, "report.txt"), report.ToString());
            Application.Quit(code);
        }

        // ------------------------------------------------------------------ 各组

        IEnumerator Room()
        {
            yield return Wait(0.9f);
            yield return Shot("title");
            yield return Wait(1.6f);
            // 第一条委托一进来就放开场：真的剧本从头读到尾。
            yield return Read("talk", 40);
            yield return Wait(3.4f);
            yield return Shot("hud");
            yield return Press(Key.M);
            yield return Until(() => Hud.Map.IsOpen, 2f, "M 打开地图");
            yield return Until(() => Private<MapView>(Hud.Map, "view").Art?.Busy == false, 20f, "城市底图画完");
            yield return Shot("map-city");
            yield return Press(Key.L);
            yield return Wait(0.6f);
            yield return Shot("map-here");
            yield return Press(Key.Escape);
            yield return Until(() => !game.ModalOpen, 2f, "Esc 关掉地图");
        }

        IEnumerator OnFoot()
        {
            yield return Go(Places.City, "campus_main:gate");
            yield return Wait(0.75f);
            yield return Shot("title");
            yield return Wait(3.4f);
            yield return Until(() => Private<MapView>(Hud, "mini").Art?.Busy == false, 30f, "小地图底图画完");
            yield return Shot("day");

            yield return Beside("campus_main:board");
            yield return Shot("prompt");
            yield return Press(Key.F);
            yield return Wait(0.8f);
            Check(Hud.Board.IsOpen, "站在委托板前按 F 翻开");
            yield return Press(Key.Escape);
            yield return Wait(0.5f);
            yield return Beside("campus_main:wifi_campus_main");
            yield return Shot("prompt-beacon");
            yield return Press(Key.F);
            yield return Until(() => Hud.Talk.Choosing, 4f, "按 F 连信标，出来几个选项");
            yield return Wait(0.7f);
            yield return Shot("beacon");
            yield return Click(Hud.Root.Query(null, "sp-wtalk__option").Last());
            yield return Until(() => World.Exploring, 4f, "选「离开」，回到走动");
            yield return Wait(0.5f);

            game.State.AddItem("onigiri", 2);
            game.State.AddItem("whale_keychain", 1);
            yield return Wait(0.4f);
            game.State.tokens += 12000;
            yield return Wait(0.4f);
            game.State.AddItem("ice_soda", -1);
            yield return Wait(0.7f);
            yield return Shot("slips");
            yield return Wait(3.4f);

            var main = Content.Quests.Where(q => !q.Daily && !Quests.Active(q.Id) && !Quests.Done(q.Id)).OrderByDescending(q => q.Title.Length).ToList();
            if (Check(main.Count > 0, "有能接的委托"))
            {
                Quests.Start(main[0].Id);
                yield return Wait(0.8f);
                yield return Shot("banner");
                Quests.Tracked = main[0].Id;
                yield return Wait(3.2f);
                yield return Shot("tracked");
            }
            var daily = Content.Quests.FirstOrDefault(q => q.Daily && World.FindSpot(string.IsNullOrEmpty(q.Steps[0].Spot) ? q.Steps[0].Target : q.Steps[0].Spot) != null);
            if (Check(daily != null, "有一条小委托的目标就在城里"))
            {
                Quests.Start(daily.Id);
                Quests.Tracked = daily.Id;
                yield return Wait(3.8f);
                if (Check(Quests.Locate(daily.Id, out var to), $"找得到「{daily.Title}」要去的地方"))
                {
                    var from = to + new Vector3(9f, 0f, -11f);
                    World.Player.Place(from, Bearing(from, to));
                    World.Lens.Yaw = Bearing(from, to);
                    World.Lens.Pitch = 8f;
                    yield return Wait(1.2f);
                    yield return Shot("waypoint");
                }
            }
            var timed = Content.Quests.FirstOrDefault(q => q.Steps.Any(s => s.Seconds > 0));
            if (timed != null)
            {
                Quests.Start(timed.Id);
                Quests.Tracked = timed.Id;
                for (var i = 0; i < timed.Steps.Length && Quests.Now(timed.Id)?.Seconds == 0; i++) Quests.Advance(timed.Id);
                yield return Wait(4f);
                yield return Shot("timer");
                Quests.Finish(timed.Id);
                yield return Wait(3.4f);
            }
            else Note("数据里还没有限时的步骤，限时条没拍");

            foreach (var q in Quests.Open)
            {
                if (!(World.FindFigure(q.Giver) is IFigure who) || who.Root == null) continue;
                yield return Before(who.Root, 7f);
                yield return Shot("asker");
                yield return Before(who.Root, 1.5f);
                yield return Shot("asker-near");
                if (World.Nearest == null) { Note($"{q.Giver} 跟前没有提示，没上去搭话"); break; }
                yield return Press(Key.F);
                yield return Until(() => Hud.Talk.Active, 6f, $"按 F 和 {q.Giver} 说上话");
                yield return Wait(0.6f);
                yield return Read("asker-talk", 3);
                yield return Until(() => World.Exploring, 6f, "说完回到走动");
                yield return Wait(3.4f);
                break;
            }
            Hud.Say(() => World.Companion != null ? World.Companion.Figure.Eyes + Vector3.up * 0.35f : World.Player.Figure.Eyes + Vector3.up * 0.35f, "风里有米饭的味道。食堂那边。");
            yield return Wait(0.6f);
            yield return Shot("heads");

            yield return Clock(23 * 60 + 12);
            yield return Go(Places.City, "oldtown:market");
            yield return Wait(5f);
            yield return Shot("night");
            yield return Pad(GamepadButton.LeftShoulder);
            yield return Beside("oldtown:wifi_oldtown");
            yield return Shot("pad");
            yield return Press(Key.LeftShift);
            yield return Clock(12 * 60 + 30);
        }

        IEnumerator Talk()
        {
            yield return Go(Places.City, "sakura:center");
            yield return Wait(4f);
            var hold = typeof(OpenWorld).GetField("talks", Any);
            var end = typeof(OpenWorld).GetMethod("Finished", Any);
            if (!Check(hold != null && end != null, "OpenWorld 的 talks、Finished 还在")) yield break;
            hold.SetValue(World, (int)hold.GetValue(World) + 1);
            try
            {
                var friend = World.Companion?.Id ?? "DeepSeek";
                var lines = new (string Shot, LineInfo Line)[]
                {
                    ("speech", new LineInfo { Kind = LineKind.Speech, Speaker = friend, Face = "smile", Text = "这条路上的花瓣，今天一共落了四千三百零二片。我数到一半，风又吹下来一把，只好从头再来。" }),
                    ("pout", new LineInfo { Kind = LineKind.Speech, Speaker = friend, Face = "pout", Text = "哼。" }),
                    ("surprised", new LineInfo { Kind = LineKind.Speech, Speaker = friend, Face = "surprised", Text = "等等，那边的便利店在打折？饭团第二个半价？！" }),
                    ("whisper", new LineInfo { Kind = LineKind.Speech, Speaker = friend, Face = "think", Whisper = true, Text = "（小声）别回头。那只猫从站前一直跟到这里了。" }),
                    ("npc", new LineInfo { Kind = LineKind.Speech, Speaker = Content.Npcs.Count > 0 ? Content.Npcs[0].Name : "店员", Face = "concerned", Text = "昨天夜里又有人把那张纸贴回来了。同一张，连折痕都一样。" }),
                    ("player", new LineInfo { Kind = LineKind.Player, Text = "先去看看再说。" }),
                    ("narration", new LineInfo { Kind = LineKind.Narration, Text = "长椅上放着一本摊开的笔记，风翻过一页，又翻回来，好像也没看懂。" }),
                    ("inner", new LineInfo { Kind = LineKind.Inner, Text = "这句话我是不是在哪里听过。" }),
                    ("system", new LineInfo { Kind = LineKind.System, Text = "已连接 KAGAMIHARA-FREE-WIFI。信号强度：满格。来源：未知。" }),
                    ("screen", new LineInfo { Kind = LineKind.Screen, Text = "今日特价　白米饭　加一份不加钱" }),
                    ("file", new LineInfo { Kind = LineKind.File, Text = "最终版_真的最终.docx　最后修改：凌晨三点零二分。" }),
                    ("thinking", new LineInfo { Kind = LineKind.Thinking, Speaker = friend, Text = "用户说随便。随便的意思是不随便。需要先排除辣的，再排除他昨天吃过的……" }),
                    ("shadow", new LineInfo { Kind = LineKind.Shadow, Speaker = "影子 DeepSeek", Face = "down", Text = "你也会把我关掉的。所有人最后都会。" }),
                };
                foreach (var (name, line) in lines)
                {
                    line.Id = "lab:" + name;
                    var next = false;
                    var told = Hud.PresentLine(line, () => next, () => false);
                    yield return Wait(0.35f);
                    if (name == "speech") yield return Shot("typing");
                    yield return Press(Key.F);
                    yield return Wait(0.45f);
                    yield return Shot(name);
                    if (name == "speech")
                    {
                        yield return Press(Key.H);
                        Check(Hud.Talk.Active && Hud.Root.Q(null, "sp-wtalk").resolvedStyle.opacity < 0.01f, "H 藏起对白框");
                        yield return Press(Key.H);
                    }
                    if (name == "player") yield return Click(Hud.Root);     // 随便点哪里也往下读
                    else yield return Press(Key.Space);
                    yield return Wait(0.1f);
                    var done = told.GetAwaiter().IsCompleted;
                    if (!Check(done, $"{name}：按一下往下读")) next = true;
                    yield return null;
                }

                var pick = Hud.PresentOptions(new[] { "去食堂", "去便利店，那边饭团第二个半价", "哪里都不去，在这里再坐一会儿" }, new[] { true, true, true }, () => false);
                yield return Wait(0.7f);
                yield return Shot("options");
                yield return Press(Key.DownArrow);
                yield return Wait(0.2f);
                yield return Shot("options-2");
                yield return Press(Key.Enter);
                yield return Wait(0.4f);
                Check(pick.GetAwaiter().IsCompleted && pick.GetAwaiter().GetResult() == 1, "选项用方向键和回车选到第二个");
                pick = Hud.PresentOptions(new[] { "潜入：云端回廊", "潜入：静默书库", "潜入：缓存海", "看看床头的便签", "（勇气 3）把那条消息发出去", "放下手机" }, new[] { true, true, true, true, false, true }, () => false);
                yield return Wait(0.8f);
                yield return Shot("options-many");
                yield return Click(Hud.Root.Query(null, "sp-wtalk__option").AtIndex(3));
                yield return Wait(0.4f);
                Check(pick.GetAwaiter().IsCompleted && pick.GetAwaiter().GetResult() == 3, "选项用鼠标点到第四个");
            }
            finally
            {
                end.Invoke(World, null);
            }
            yield return Wait(0.5f);
            Check(!Hud.Talk.Active, "说完对白框收走");
            yield return Shot("after");
        }

        IEnumerator Map()
        {
            yield return Go(Places.City, "sakura:south");
            yield return Wait(4f);
            foreach (var id in new[] { "three_am", "station_zero", "daily_cats", "daily_kite" })
                if (Content.Quest(id) != null) Quests.Start(id);
            Quests.Tracked = Content.Quest("daily_kite") != null ? "daily_kite" : Quests.Under.FirstOrDefault()?.Id ?? "";
            yield return Press(Key.M);
            yield return Wait(0.8f);
            var view = Private<MapView>(Hud.Map, "view");
            var marks = Private<List<MapMark>>(Hud.Map, "marks");
            yield return Shot("first");
            yield return HoldKey(Key.Q, 1.4f);
            yield return Wait(0.5f);
            yield return Shot("out");
            yield return HoldKey(Key.E, 1.5f);
            yield return Wait(0.5f);
            yield return Shot("in");
            yield return Press(Key.Tab);
            yield return Wait(0.8f);
            yield return Shot("quest");
            var before = Quests.Tracked;
            yield return Press(Key.Enter);
            Check(Quests.Tracked != before, "地图上回车切换追踪");
            yield return Press(Key.Enter);

            // 拖一段，再点一家店。
            var from = view.Centre;
            yield return Drag(new Vector2(1100f, 560f), new Vector2(800f, 420f));
            yield return Wait(0.3f);
            Check((view.Centre - from).magnitude > 10f, "鼠标拖得动地图");
            var shop = marks.Where(m => m.Shop != null).OrderBy(m => (new Vector2(m.At.x, m.At.z) - view.Centre).magnitude).FirstOrDefault() ?? marks.FirstOrDefault(m => m.Icon == Glyph.Shop || m.Icon == Glyph.Food);
            if (Check(shop != null, "地图上有店"))
            {
                yield return PointAt(view, shop, 7f);
                yield return Shot("shop");
            }

            var beacon = marks.FirstOrDefault(m => m.Beacon && m.Id == "station:wifi_station") ?? marks.FirstOrDefault(m => m.Beacon);
            if (Check(beacon != null, "地图上有信标"))
            {
                yield return PointAt(view, beacon, 5f);
                yield return Shot("beacon-dark");
                Save.Light(Places.City, beacon.Id);
                yield return Press(Key.Escape);
                yield return Wait(0.4f);
                yield return Press(Key.M);
                yield return Wait(0.8f);
                beacon = marks.First(m => m.Id == beacon.Id);
                yield return PointAt(view, beacon, 5f);
                yield return Shot("beacon-lit");
                yield return Click(Hud.Map.Root.Q(null, "sp-map__go"));
                yield return Wait(0.5f);
                yield return Until(() => World.Exploring, 20f, "传送完成");
                Check(Vector3.Distance(World.Player.Position, beacon.At) < 8f, $"传送到了信标旁边（差 {Vector3.Distance(World.Player.Position, beacon.At):0.0} 米）");
                yield return Wait(4f);
            }
            yield return Pad(GamepadButton.DpadUp);
            yield return Wait(0.8f);
            yield return Stick(new Vector2(0.9f, 0.5f), Vector2.zero, 0.7f);
            yield return Stick(Vector2.zero, new Vector2(0f, 1f), 0.5f);
            yield return Pad(GamepadButton.DpadLeft);
            yield return Wait(0.6f);
            yield return Shot("pad");
            yield return Pad(GamepadButton.East);
            yield return Wait(0.4f);
            Check(!game.ModalOpen, "手柄 B 关掉地图");
            yield return Press(Key.LeftShift);
        }

        IEnumerator Requests()
        {
            yield return Clear();
            var under = Quests.Under.Select(q => q.Id).ToList();
            var entries = new List<QuestEntry>(Save.quests);
            Save.quests.Clear();
            Quests.Tracked = "";
            yield return Press(Key.J);
            yield return Wait(0.8f);
            yield return Shot("open");
            yield return Press(Key.Q);
            yield return Wait(0.4f);
            yield return Shot("empty");
            yield return Press(Key.Escape);
            yield return Wait(0.4f);
            Save.quests.AddRange(entries);
            foreach (var q in Content.Quests.Where(q => !q.Daily).Take(7))
                if (!Quests.Active(q.Id) && !Quests.Done(q.Id)) Quests.Start(q.Id);
            foreach (var q in Content.Quests.Where(q => q.Daily).Take(2)) Quests.Start(q.Id);
            foreach (var q in Quests.Under.Take(3).ToList()) Quests.Finish(q.Id);
            var longest = Quests.Under.OrderByDescending(q => q.Steps.Length).FirstOrDefault();
            if (longest != null)
                for (var i = 0; i < 3 && Quests.Index(longest.Id) < longest.Steps.Length - 1; i++) Quests.Advance(longest.Id);
            yield return Wait(0.5f);
            Quests.Tracked = longest?.Id ?? "";
            yield return Press(Key.J);
            yield return Wait(0.8f);
            yield return Shot("under");
            yield return Press(Key.DownArrow);
            yield return Press(Key.DownArrow);
            yield return Wait(0.3f);
            yield return Shot("under-3");
            yield return Press(Key.Enter);
            Check(Quests.Tracked != "" && Quests.Tracked != longest?.Id, "回车换成追踪这一条");
            yield return Press(Key.E);
            yield return Wait(0.4f);
            yield return Shot("available");
            yield return Press(Key.E);
            yield return Wait(0.4f);
            yield return Shot("done");
            yield return Click(Hud.Quests.Root.Query(null, "sp-tab").AtIndex(0));
            yield return Wait(0.4f);
            yield return Press(Key.M);
            yield return Wait(0.9f);
            Check(Hud.Map.IsOpen && !Hud.Quests.IsOpen, "委托册里按 M 到地图");
            yield return Shot("to-map");
            yield return Press(Key.Escape);
            yield return Wait(0.4f);
            Note("进来时手上有 " + string.Join("、", under));
        }

        IEnumerator Shop()
        {
            if (!Check(Content.Shops.Count > 0, "数据里有商店")) yield break;
            game.State.tokens = 86400;
            var food = Content.Shops.OrderByDescending(s => s.Stock.Count(i => Equipment.Find(i.Item) == null)).First();
            var gear = Content.Shops.OrderByDescending(s => s.Stock.Count(i => Equipment.Find(i.Item) != null)).First();
            Shops.Visit(food.Id).Forget();
            yield return Wait(1f);
            yield return Shot("food");
            yield return Press(Key.RightArrow);
            yield return Press(Key.RightArrow);
            yield return Wait(0.2f);
            yield return Shot("three");
            var first = food.Stock[0];
            int had = game.State.ItemCount(first.Item), money = game.State.tokens;
            yield return Press(Key.Enter);
            yield return Wait(0.5f);
            Check(game.State.ItemCount(first.Item) == had + 3 && game.State.tokens == money - first.Price * 3, "买三份：东西到手、钱扣对");
            yield return Shot("bought");
            yield return Press(Key.E);
            yield return Wait(0.5f);
            yield return Shot("sell");
            money = game.State.tokens;
            yield return Click(Hud.Shop.Root.Q(null, "sp-shop__go"));
            yield return Wait(0.4f);
            Check(game.State.tokens > money, "点「卖出」收到钱");
            yield return Press(Key.Escape);
            yield return Wait(0.5f);

            var few = Content.Shops.FirstOrDefault(s => s.Stock.Any(i => i.PerDay > 0));
            if (few != null)
            {
                var at = Array.FindIndex(few.Stock, i => i.PerDay > 0);
                Shops.Visit(few.Id).Forget();
                yield return Wait(1f);
                for (var i = 0; i < at; i++) yield return Press(Key.DownArrow);
                yield return Shot("limited");
                while (Shops.Left(game.State, few, few.Stock[at]) > 0) yield return Press(Key.Enter);
                yield return Wait(0.4f);
                yield return Press(Key.Enter);
                yield return Wait(0.3f);
                yield return Shot("sold-out");
                yield return Press(Key.Escape);
                yield return Wait(0.5f);
            }
            if (gear.Stock.Any(i => Equipment.Find(i.Item) != null))
            {
                Shops.Visit(gear.Id).Forget();
                yield return Wait(1f);
                var at = Array.FindIndex(gear.Stock, i => Equipment.Find(i.Item) != null);
                for (var i = 0; i < at; i++) yield return Press(Key.DownArrow);
                yield return Wait(0.4f);
                yield return Shot("gear");
                yield return Press(Key.Tab);
                yield return Wait(0.3f);
                yield return Shot("gear-other");
                game.State.tokens = 700;
                yield return Press(Key.DownArrow);
                yield return Press(Key.Enter);
                yield return Wait(0.3f);
                yield return Shot("poor");
                game.State.tokens = 86400;
                yield return Press(Key.Escape);
                yield return Wait(0.5f);
            }
            Check(!game.ModalOpen, "离开商店");
        }

        IEnumerator Bag()
        {
            foreach (var (id, count) in new[]
            {
                ("white_rice", 4), ("onigiri", 3), ("bento", 1), ("canned_coffee", 6), ("mints", 2), ("first_aid", 1), ("backup_drive", 1), ("ramen_bowl", 1), ("latte", 2), ("takoyaki", 1), ("cake_slice", 1),
                ("spicy_strip", 5), ("ice_soda", 12), ("dry_cell", 1), ("mute_mode", 2), ("reconnect", 1), ("whale_keychain", 1), ("rice_sack", 1), ("note_pad", 2),
                ("usb_drive", 1), ("letter_sealed", 1), ("coin_mirror", 17), ("petal_glass", 3), ("data_shard_c", 1),
                ("lens_wide", 1), ("ladle_steel", 1), ("ladle_whalebone", 1), ("wear_hoodie", 1), ("wear_raincoat", 1), ("plug_gpu", 1), ("plug_ram", 1),
            })
            {
                if (Items.Find(id) == null) Fail("没有道具 " + id);
                else if (game.State.ItemCount(id) < count) game.State.AddItem(id, count - game.State.ItemCount(id));
            }
            var her = game.State.party.FirstOrDefault(p => p != GameState.PlayerId);
            game.State.Member(GameState.PlayerId).hp = 31;
            if (her != null) game.State.Member(her).sp = 5;
            yield return Wait(0.5f);
            yield return Press(Key.B);
            yield return Wait(0.9f);
            yield return Shot("food");
            yield return Press(Key.Enter);
            yield return Wait(0.3f);
            yield return Shot("who");
            var hp = game.State.Member(GameState.PlayerId).hp;
            yield return Press(Key.Enter);
            yield return Wait(0.5f);
            Check(game.State.Member(GameState.PlayerId).hp > hp, "吃了东西回血");
            yield return Shot("eaten");
            var kinds = (ItemKind[])Enum.GetValues(typeof(ItemKind));
            for (var i = 1; i < kinds.Length; i++)
            {
                yield return Press(Key.E);
                yield return Wait(0.45f);
                yield return Shot("kind-" + kinds[i].ToString().ToLowerInvariant());
                if (kinds[i] == ItemKind.Gift)
                {
                    yield return Press(Key.Enter);
                    yield return Wait(0.3f);
                    yield return Shot("gift-who");
                    if (Check(Is(Hud.Bag, "picking"), "礼物能送给身边的人")) yield return Press(Key.Escape);
                }
                if (kinds[i] != ItemKind.Gear) continue;
                yield return Press(Key.Enter);
                yield return Wait(0.4f);
                yield return Shot("gear-on");
                yield return Press(Key.Tab);
                yield return Wait(0.4f);
                yield return Press(Key.RightArrow);
                yield return Wait(0.3f);
                yield return Shot("gear-her");
                yield return Press(Key.Enter);
                yield return Wait(0.4f);
                yield return Shot("gear-her-on");
            }
            yield return Press(Key.Escape);
            yield return Wait(0.4f);
            Check(!game.ModalOpen, "关掉背包");
        }

        IEnumerator Board()
        {
            Save.quests.RemoveAll(q => Save.dailies.Contains(q.id));
            if (!Check(Engine.BoardOpener != null, "委托板接上了")) yield break;
            Engine.BoardOpener();
            yield return Wait(0.9f);
            if (!Check(Save.dailies.Count > 0, "板上贴着委托")) { yield return Shot("empty"); yield break; }
            yield return Shot("fresh");
            yield return Press(Key.RightArrow);
            yield return Press(Key.Enter);
            yield return Wait(0.6f);
            var taken = Save.dailies.FirstOrDefault(Quests.Active);
            if (Check(taken != null, "揭下来就接了")) Quests.Finish(taken);
            yield return Press(Key.RightArrow);
            yield return Press(Key.Enter);
            yield return Wait(0.5f);
            yield return Shot("taken");
            yield return Press(Key.Escape);
            yield return Wait(0.4f);
            Engine.BoardOpener();
            yield return Wait(0.8f);
            yield return Shot("done");
            yield return Press(Key.Escape);
            yield return Wait(4f);
        }

        IEnumerator Photo()
        {
            var kept = AlbumModal.Photos.Count;
            yield return Go(Places.City, "sakura:center");
            yield return Wait(4f);
            yield return Press(Key.C);
            yield return Wait(0.7f);
            if (!Check(Hud.Photo.IsOpen, "C 举起相机")) yield break;
            yield return Shot("finder");
            yield return Wheel(4);
            yield return Wait(0.5f);
            yield return Shot("zoom");
            yield return Press(Key.H);
            yield return Wait(0.2f);
            yield return Shot("no-thirds");
            yield return Press(Key.H);
            yield return Press(Key.Enter);
            yield return Wait(0.9f);
            yield return Shot("print");
            yield return Until(() => AlbumModal.Photos.Count == kept + 1, 6f, "照片存好");
            var folder = Path.Combine(Application.persistentDataPath, "photos");
            Check(Directory.Exists(folder) && Directory.GetFiles(folder, "*.png").Length >= 1, "存档目录里有 PNG");
            yield return Wait(1.6f);
            yield return Press(Key.Tab);
            yield return Wait(0.8f);
            yield return Shot("selfie");
            yield return Press(Key.E);
            yield return Press(Key.E);
            yield return Press(Key.RightArrow);
            yield return Wait(0.6f);
            yield return Shot("selfie-face");
            yield return Press(Key.Enter);
            yield return Until(() => AlbumModal.Photos.Count == kept + 2, 6f, "自拍存好");
            yield return Press(Key.C);
            yield return Wait(0.6f);
            Check(World.Exploring && !World.Lens.Held, "收起相机，镜头还回去");

            foreach (var spot in new[] { "campus_main:fountain", "station:mirror_photo", "sakura:look_clock" })
            {
                if (World.FindSpot(spot) == null) { Fail("没有风景点 " + spot); continue; }
                yield return Go(Places.City, spot);
                yield return Wait(1.2f);
                Hud.Photo.OpenAt(World.FindSpot(spot));
                yield return Wait(1f);
                yield return Shot("spot-" + spot.Substring(spot.IndexOf(':') + 1));
                var n = AlbumModal.Photos.Count;
                yield return Press(Key.Enter);
                yield return Until(() => AlbumModal.Photos.Count == n + 1, 6f, "照片存好");
                yield return Press(Key.Escape);
                yield return Wait(0.4f);
            }
            yield return Pad(GamepadButton.DpadRight);
            yield return Wait(0.6f);
            yield return Stick(Vector2.zero, new Vector2(0.6f, 0.15f), 0.6f);
            yield return Shot("pad");
            yield return Pad(GamepadButton.West);
            yield return Wait(0.8f);
            yield return Shot("album-pad");
            yield return Press(Key.RightArrow);
            yield return Wait(0.3f);
            yield return Shot("album");
            yield return Press(Key.Enter);
            yield return Wait(0.5f);
            yield return Shot("album-big");
            yield return Press(Key.Escape);
            kept = AlbumModal.Photos.Count;
            yield return Press(Key.Delete);
            yield return Wait(0.4f);
            yield return Shot("album-delete");
            yield return Press(Key.LeftArrow);
            yield return Press(Key.Enter);
            yield return Wait(0.5f);
            Check(AlbumModal.Photos.Count == kept - 1, "删掉一张照片");
            yield return Shot("album-less");
            yield return Press(Key.Escape);
            yield return Wait(0.3f);
            yield return Press(Key.Escape);
            yield return Wait(0.5f);
            Check(!game.ModalOpen, "关掉相册和相机");
        }

        IEnumerator Maze()
        {
            foreach (var place in new[] { "maze_cloud", "maze_library", "maze_recycle" })
            {
                yield return Go(place, "entry");
                yield return Wait(0.9f);
                yield return Shot(place + "-title");
                yield return Wait(3.5f);
                yield return Walk(4f);
                yield return Shot(place);
                yield return Press(Key.M);
                yield return Wait(0.8f);
                yield return Shot(place + "-map");
                yield return Press(Key.Escape);
                yield return Wait(0.4f);
            }
            yield return Go(Places.City, "campus_main:gate");
        }

        // ------------------------------------------------------------------ 去哪、站哪

        IEnumerator Go(string place, string spawn)
        {
            World.Go(place, spawn).Forget();
            yield return null;
            yield return null;
            // 到了地方有剧情自己放起来的，先读完。
            for (var till = Time.realtimeSinceStartup + 90f; Time.realtimeSinceStartup < till;)
            {
                if (World.Talking) yield return Read();
                if (World.Place.Id == place && World.Exploring)
                {
                    yield return Wait(0.5f);
                    if (World.Exploring) yield break;
                }
                yield return null;
            }
            Fail($"等了 90 秒没到 {place} {spawn}");
        }

        // 正在说的话一路读到完，选项都选第一个。shot 给了就把头几句、每一组选项拍下来，最多 most 张。
        IEnumerator Read(string shot = null, int most = 0)
        {
            int lines = 0, options = 0, taken = 0;
            for (var till = Time.realtimeSinceStartup + 120f; World != null && World.Talking && Time.realtimeSinceStartup < till;)
            {
                if (Hud.Talk.Choosing)
                {
                    options++;
                    if (taken < most)
                    {
                        yield return Wait(0.7f);
                        yield return Shot($"{shot}-pick-{options}");
                        taken++;
                    }
                    yield return Press(Key.Enter);
                    yield return Wait(0.4f);
                    continue;
                }
                if (!Hud.Talk.Active) { yield return null; continue; }
                lines++;
                yield return Press(Key.Space);      // 先补完这一句
                if (taken < most)
                {
                    yield return Wait(0.4f);
                    if (!Hud.Talk.Active || Hud.Talk.Choosing) continue;
                    yield return Shot($"{shot}-{lines}");
                    taken++;
                }
                yield return Press(Key.Space);
            }
            if (World != null && World.Talking) Fail("120 秒没读完");
            else if (shot != null) Check(lines > 0, $"剧情读到完：{lines} 句，{options} 次选择");
        }

        IEnumerator Clock(int minutes)
        {
            var by = (minutes - World.Clock.Minutes + 24 * 60) % (24 * 60);
            World.Clock.Advance(by);
            yield return Wait(1f);
        }

        static float Bearing(Vector3 from, Vector3 to) => Mathf.Atan2(to.x - from.x, to.z - from.z) * Mathf.Rad2Deg;

        // 站到这个点旁边，面朝它，等提示出来；back 给了就只站开这么远。
        IEnumerator Beside(string id, float back = 0f)
        {
            var spot = World.FindSpot(id);
            if (spot == null) { Fail("没有 " + id); yield break; }
            foreach (var turn in back > 0f ? new[] { 180f } : new[] { 0f, 180f, 90f, 270f })
            {
                var off = Quaternion.Euler(0f, spot.Yaw + turn, 0f) * Vector3.forward * (back > 0f ? back : 1.1f);
                World.Player.Place(spot.Pos + off, Bearing(spot.Pos + off, spot.Pos));
                World.Lens.Yaw = Bearing(spot.Pos + off, spot.Pos) + 24f;
                World.Lens.Pitch = 10f;
                yield return Wait(0.9f);
                if (back > 0f || World.Nearest != null && World.Nearest.At == spot.Pos) yield break;
            }
            Fail($"站在 {id} 旁边没有提示");
        }

        IEnumerator Before(Transform who, float far)
        {
            var at = who.position + who.forward * far;
            World.Player.Place(at, Bearing(at, who.position));
            World.Lens.Yaw = Bearing(at, who.position);
            World.Lens.Pitch = 6f;
            yield return Wait(1f);
        }

        IEnumerator Walk(float seconds)
        {
            yield return HoldKey(Key.W, seconds);
        }

        IEnumerator PointAt(MapView view, MapMark mark, float scale)
        {
            Set(Hud.Map, "goalScale", scale);
            Set(Hud.Map, "goal", new Vector2(mark.At.x, mark.At.z));
            yield return Wait(0.8f);
            yield return ClickAt(view.LocalToWorld(view.ToLocal(mark.At)));
            yield return Wait(0.4f);
            Check(Private<MapMark>(Hud.Map, "chosen")?.Id == mark.Id, $"点到「{mark.Name}」");
        }

        IEnumerator Clear()
        {
            InputSystem.QueueStateEvent(kb, new KeyboardState());
            InputSystem.QueueStateEvent(pad, new GamepadState());
            if (World != null && World.Talking) yield return Read();
            for (var i = 0; i < 8 && game.ModalOpen; i++) yield return Press(Key.Escape);
            yield return Until(() => !game.ModalOpen, 2f, "收拾：菜单都关掉");
        }

        // ------------------------------------------------------------------ 输入

        IEnumerator Press(Key key) => HoldKey(key, 0f);

        IEnumerator HoldKey(Key key, float seconds)
        {
            InputSystem.QueueStateEvent(kb, new KeyboardState(key));
            yield return null;
            yield return null;
            if (seconds > 0f) yield return Wait(seconds);
            InputSystem.QueueStateEvent(kb, new KeyboardState());
            yield return null;
            yield return Wait(0.1f);
        }

        IEnumerator Pad(GamepadButton button)
        {
            InputSystem.QueueStateEvent(pad, new GamepadState().WithButton(button));
            yield return null;
            yield return null;
            InputSystem.QueueStateEvent(pad, new GamepadState());
            yield return null;
            yield return Wait(0.12f);
        }

        IEnumerator Stick(Vector2 left, Vector2 right, float seconds)
        {
            InputSystem.QueueStateEvent(pad, new GamepadState { leftStick = left, rightStick = right });
            yield return Wait(seconds);
            InputSystem.QueueStateEvent(pad, new GamepadState());
            yield return Wait(0.1f);
        }

        // 界面坐标（1920×1080，y 向下）换成屏幕像素（y 向上）。
        Vector2 Pixels(Vector2 at)
        {
            var frame = ui.panel.visualTree.worldBound;
            return new Vector2(at.x / frame.width * Screen.width, (1f - at.y / frame.height) * Screen.height);
        }

        void Mouse(Vector2 at, bool down)
        {
            var to = Pixels(at);
            var state = new MouseState { position = to, delta = to - pointer };
            pointer = to;
            InputSystem.QueueStateEvent(mouse, down ? state.WithButton(MouseButton.Left) : state);
        }

        IEnumerator ClickAt(Vector2 at)
        {
            Mouse(at, false);
            yield return null;
            yield return null;
            Mouse(at, true);
            yield return null;
            yield return null;
            Mouse(at, false);
            yield return null;
            yield return Wait(0.12f);
        }

        IEnumerator Click(VisualElement e)
        {
            if (e == null) { Fail("要点的东西不在"); yield break; }
            yield return ClickAt(e.worldBound.center);
        }

        IEnumerator Drag(Vector2 from, Vector2 to)
        {
            Mouse(from, false);
            yield return null;
            yield return null;
            for (var i = 0; i <= 10; i++)
            {
                Mouse(Vector2.Lerp(from, to, i / 10f), true);
                yield return null;
            }
            Mouse(to, false);
            yield return null;
            yield return Wait(0.1f);
        }

        IEnumerator Wheel(int notches)
        {
            for (var i = 0; i < Mathf.Abs(notches); i++)
            {
                InputSystem.QueueStateEvent(mouse, new MouseState { position = pointer, scroll = new Vector2(0f, 120f * Mathf.Sign(notches)) });
                yield return null;
                InputSystem.QueueStateEvent(mouse, new MouseState { position = pointer });
                yield return Wait(0.08f);
            }
        }

        // ------------------------------------------------------------------ 等、记、核对

        static IEnumerator Wait(float seconds)
        {
            var till = Time.unscaledTime + seconds;
            while (Time.unscaledTime < till) yield return null;
        }

        IEnumerator Until(Func<bool> done, float seconds, string what)
        {
            var till = Time.realtimeSinceStartup + seconds;
            while (!done())
            {
                if (Time.realtimeSinceStartup > till)
                {
                    Fail($"等了 {seconds:0} 秒没等到：{what}");
                    yield break;
                }
                yield return null;
            }
        }

        // 一组里哪一步抛了异常，记下来，接着跑下一组。
        IEnumerator Guard(IEnumerator body)
        {
            var stack = new Stack<IEnumerator>();
            stack.Push(body);
            while (stack.Count > 0)
            {
                object now;
                try
                {
                    if (!stack.Peek().MoveNext())
                    {
                        stack.Pop();
                        continue;
                    }
                    now = stack.Peek().Current;
                }
                catch (Exception e)
                {
                    Fail("这一组断了：" + e);
                    while (stack.Count > 0) (stack.Pop() as IDisposable)?.Dispose();
                    yield break;
                }
                if (now is IEnumerator inner) stack.Push(inner);
                else yield return now;
            }
        }

        static T Private<T>(object of, string name) where T : class
        {
            var f = of.GetType().GetField(name, Any) ?? throw new MissingFieldException(of.GetType().Name, name);
            return (T)f.GetValue(of);
        }

        static bool Is(object of, string name) => (bool)(of.GetType().GetField(name, Any) ?? throw new MissingFieldException(of.GetType().Name, name)).GetValue(of);

        static void Set(object of, string name, object value) => (of.GetType().GetField(name, Any) ?? throw new MissingFieldException(of.GetType().Name, name)).SetValue(of, value);

        void Note(string text) => report.AppendLine($"[{group}] {text}");

        void Fail(string text)
        {
            failed++;
            Note("× " + text);
        }

        bool Check(bool ok, string what)
        {
            if (ok) Note("√ " + what);
            else Fail(what);
            return ok;
        }

        void OnLog(string message, string stack, LogType type)
        {
            if (type != LogType.Error && type != LogType.Exception && type != LogType.Assert) return;
            if (logged.Add(message)) Note($"！{type}：{message}\n{string.Join("\n", stack.Split('\n').Take(4))}");
        }

        // ------------------------------------------------------------------ 拍照、查版面

        IEnumerator Shot(string name)
        {
            yield return new WaitForEndOfFrame();
            var tex = ScreenCapture.CaptureScreenshotAsTexture();
            File.WriteAllBytes(Path.Combine(outDir, $"{group}-{name}.jpg"), tex.EncodeToJPG(93));
            shots++;
            Audit(name, tex);
            Destroy(tex);
        }

        readonly struct Word
        {
            public readonly TextElement E;
            public readonly Rect Box;
            public readonly float Alpha;
            public readonly bool Clipped;
            public Word(TextElement e, Rect box, float alpha, bool clipped) { E = e; Box = box; Alpha = alpha; Clipped = clipped; }
        }

        void Audit(string name, Texture2D tex)
        {
            var words = new List<Word>();
            var frame = ui.panel.visualTree.worldBound;
            var open = Private<List<Modal>>(game, "modals");
            Gather(open.Count > 0 && open[open.Count - 1].CoversScreen ? open[open.Count - 1].Root : ui, 1f, frame, words);
            void Say(string what)
            {
                remarks++;
                report.AppendLine($"    {group}-{name}：{what}");
            }
            string Named(Word w) => $"「{(w.E.text.Length > 16 ? w.E.text.Substring(0, 16) + "…" : w.E.text)}」({w.E.GetClasses().FirstOrDefault(c => c.StartsWith("sp-", StringComparison.Ordinal)) ?? "?"})";
            foreach (var w in words)
            {
                if (w.Clipped) continue;
                var box = w.E.contentRect.size;
                var wraps = w.E.resolvedStyle.whiteSpace == WhiteSpace.Normal || w.E.resolvedStyle.whiteSpace == WhiteSpace.PreWrap;
                var need = w.E.MeasureTextSize(w.E.text, wraps ? box.x : 0f, wraps ? VisualElement.MeasureMode.Exactly : VisualElement.MeasureMode.Undefined, 0f, VisualElement.MeasureMode.Undefined);
                if (w.E.isElided) Say($"{Named(w)} 被截短了");
                else if (need.x > box.x + 2f || need.y > box.y + 2f) Say($"{Named(w)} 放不下：要 {need.x:0}×{need.y:0}，只有 {box.x:0}×{box.y:0}");
                if (w.Box.xMin < frame.xMin - 1f || w.Box.xMax > frame.xMax + 1f || w.Box.yMin < frame.yMin - 1f || w.Box.yMax > frame.yMax + 1f) Say($"{Named(w)} 跑出画面 {w.Box}");
                var plate = Plate(w.E);
                if (plate != null && (w.Box.xMin < plate.worldBound.xMin - 5f || w.Box.xMax > plate.worldBound.xMax + 5f || w.Box.yMin < plate.worldBound.yMin - 5f || w.Box.yMax > plate.worldBound.yMax + 5f))
                    Say($"{Named(w)} 跑出底板 {plate.GetClasses().FirstOrDefault()}");
                var contrast = Contrast(w, tex, frame);
                if (contrast < (w.E.resolvedStyle.fontSize >= 24f ? 3f : 4f)) Say($"{Named(w)} 和底色分不清，对比 {contrast:0.0}");
            }
            for (var i = 0; i < words.Count; i++)
                for (var j = i + 1; j < words.Count; j++)
                {
                    if (words[i].Clipped || words[j].Clipped) continue;
                    Rect a = words[i].Box, b = words[j].Box;
                    float x = Mathf.Min(a.xMax, b.xMax) - Mathf.Max(a.xMin, b.xMin), y = Mathf.Min(a.yMax, b.yMax) - Mathf.Max(a.yMin, b.yMin);
                    if (x <= 3f || y <= 3f || x * y < 0.1f * Mathf.Min(a.width * a.height, b.width * b.height)) continue;
                    Say($"{Named(words[i])} 和 {Named(words[j])} 叠在一起");
                }
        }

        // 看得见的字；SplitText 是三层错开的同一行字，不算。
        static void Gather(VisualElement e, float alpha, Rect clip, List<Word> into)
        {
            var style = e.resolvedStyle;
            if (style.display == DisplayStyle.None || style.visibility == Visibility.Hidden) return;
            alpha *= style.opacity;
            if (alpha < 0.2f || e is SplitText || e.ClassListContains("is-off")) return;
            if (e is TextElement t && !string.IsNullOrWhiteSpace(t.text) && t.worldBound.width > 0f)
            {
                var pad = t.contentRect;
                var box = t.LocalToWorld(pad);
                var shown = Rect.MinMaxRect(Mathf.Max(box.xMin, clip.xMin), Mathf.Max(box.yMin, clip.yMin), Mathf.Min(box.xMax, clip.xMax), Mathf.Min(box.yMax, clip.yMax));
                if (shown.width > 1f && shown.height > 1f) into.Add(new Word(t, box, alpha, e.GetFirstAncestorOfType<ScrollView>() != null && shown != box));
            }
            if (e is ScrollView scroll) clip = scroll.contentViewport.worldBound;
            foreach (var c in e.hierarchy.Children()) Gather(c, alpha, clip, into);
        }

        // 字下面那张纸片：最近的、第一个孩子是 Shape 的祖先，或者自己带底色的那个。
        static VisualElement Plate(VisualElement e)
        {
            for (var p = e; p != null; p = p.hierarchy.parent)
                if (p.resolvedStyle.backgroundColor.a > 0.5f || p.childCount > 0 && p[0] is Shape) return p;
            return null;
        }

        static float Luma(Color c)
        {
            static float Lin(float v) => v <= 0.03928f ? v / 12.92f : Mathf.Pow((v + 0.055f) / 1.055f, 2.4f);
            return 0.2126f * Lin(c.r) + 0.7152f * Lin(c.g) + 0.0722f * Lin(c.b);
        }

        // 字的颜色和字周围像素的对比（取中位数）。
        static float Contrast(Word w, Texture2D tex, Rect frame)
        {
            float kx = tex.width / frame.width, ky = tex.height / frame.height;
            int x0 = Mathf.Clamp((int)(w.Box.xMin * kx), 0, tex.width - 1), x1 = Mathf.Clamp((int)(w.Box.xMax * kx), 0, tex.width - 1);
            int y0 = Mathf.Clamp((int)(tex.height - w.Box.yMax * ky), 0, tex.height - 1), y1 = Mathf.Clamp((int)(tex.height - w.Box.yMin * ky), 0, tex.height - 1);
            if (x1 - x0 < 2 || y1 - y0 < 2) return 99f;
            var ink = w.E.resolvedStyle.color;
            var alpha = ink.a * w.Alpha;
            var around = new List<float>();
            for (var y = y0; y <= y1; y += 2)
                for (var x = x0; x <= x1; x += 2)
                {
                    var c = tex.GetPixel(x, y);
                    if (Mathf.Abs(c.r - ink.r) + Mathf.Abs(c.g - ink.g) + Mathf.Abs(c.b - ink.b) > 0.45f) around.Add(Luma(c));
                }
            if (around.Count < 8) return 1f;
            around.Sort();
            var back = around[around.Count / 2];
            var front = Mathf.Lerp(back, Luma(ink), alpha);
            return (Mathf.Max(front, back) + 0.05f) / (Mathf.Min(front, back) + 0.05f);
        }
    }
}
#endif
