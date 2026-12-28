#if UNITY_EDITOR || SP_E2E
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using System.Text;
using SystemPrompt.Battle;
using SystemPrompt.UI;
using SystemPrompt.World;
using Unity.Profiling;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.UIElements;
using Engine = SystemPrompt.World.Quests;
using Pointer = UnityEngine.InputSystem.Pointer;

namespace SystemPrompt.E2E
{
    // 大世界端到端：`-e2eWorld <输出目录>`（game/Tools/e2e.sh world）。从标题开始玩：登记时选「直接进城」，在教室里开始，把几本册子翻一遍，
    // 跟着追踪栏做完第一条委托，走到站前的便利店买东西，存档回标题再继续，回家等到凌晨三点，下云端回廊打一场再回来；
    // 最后每个地方落一次脚，拍照，记帧时间和绘制量。全是按键，只有走路时镜头由这里转，等于横着挪鼠标。
    // 一段没走通就记下来，把手上的事收掉，接着跑下一段：打一次包要半个多小时，一趟要看到尽量多。
    public sealed class WorldRun : MonoBehaviour
    {
        const float RunTimeout = 2700f;         // 真实时间，整趟的头
        const int Solid = 1 << OpenWorld.WorldLayer;
        const string FirstQuest = "chopsticks", Player = "测试员";

        string outDir;
        string[] only;
        GameRoot game;
        VisualElement ui;
        Keyboard kb;
        float began, clock;
        bool finished, blocked;                                 // blocked：刚才那段路走不过去
        string part = "";
        int shots;
        readonly List<string> passes = new List<string>(), failures = new List<string>(), pictures = new List<string>(), stats = new List<string>();
        readonly Dictionary<string, int> errors = new Dictionary<string, int>(), warnings = new Dictionary<string, int>();

        // 画面走过的时间：一帧最多算 0.05 秒，和世界里的步子一样。帧数低的机器跟着多等一会儿。
        float Now => clock;
        static float Tick => Mathf.Min(Time.unscaledDeltaTime, 0.05f);
        OpenWorld World => OpenWorld.Current;
        GameState State => game.State;
        Engine Book => Engine.Of(game);
        WorldTalk Talk => game.City.Talk;
        Vector3 Me => World.Hero.Position;
        bool Standing => World != null && World.Place != null && !World.Gone;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            var args = Environment.GetCommandLineArgs();
            var i = Array.IndexOf(args, "-e2eWorld");
            if (i < 0 || i + 1 >= args.Length) return;
            var go = new GameObject("E2E World Run");
            DontDestroyOnLoad(go);
            var run = go.AddComponent<WorldRun>();
            run.outDir = args[i + 1];
            var j = Array.IndexOf(args, "-parts");
            if (j >= 0 && j + 1 < args.Length) run.only = args[j + 1].Split(new[] { ',', ' ' }, StringSplitOptions.RemoveEmptyEntries);
            // -spare 兆数：没人穿的外观只留这么多，走开就收，看收走再读回来的人对不对。
            var k = Array.IndexOf(args, "-spare");
            if (k >= 0 && k + 1 < args.Length) (PersonModel.Spare, PersonModel.Rested) = (long.Parse(args[k + 1]) << 20, 0f);
        }

        IEnumerator Start()
        {
            Directory.CreateDirectory(outDir);
            began = Time.realtimeSinceStartup;
            Application.logMessageReceived += OnLog;
            InputSystem.settings.backgroundBehavior = InputSettings.BackgroundBehavior.IgnoreFocus;
            kb = InputSystem.AddDevice<Keyboard>("E2E World Keyboard");
            foreach (var d in InputSystem.devices.ToList())
                if (d is Pointer || d is Gamepad || d is Keyboard && d != kb) InputSystem.DisableDevice(d);
            kb.MakeCurrent();
            AudioListener.volume = 0f;
            UnityEngine.Random.InitState(3101);
            Measure();
            while (GameRoot.Instance == null) yield return null;
            game = GameRoot.Instance;
            ui = game.GetComponent<UIDocument>().rootVisualElement;

            yield return Part("title", Title());
            if (!Standing && !finished)
            {
                // 登记那几步没走通：照「直接进城」开局，后面的照样跑。
                game.StartInCity(Player, "female");
                yield return Until(() => Standing && (World.Exploring || World.Talking), 240f, "进大世界");
            }
            if (Standing)
            {
                yield return Part("pages", Pages());
                yield return Part("quest", Quest());
                yield return Part("shop", Errand());
                yield return Part("save", SaveAndReturn());
                yield return Part("rain", Rain());
                yield return Part("night", Night());
                yield return Part("maze", Maze());
                yield return Part("tour", Tour());
            }
            Finish();
        }

        void Update()
        {
            // 游戏的设置会把垂直同步开回来：窗口被盖住时画面按几分之一的帧率出，游戏里的时间也跟着慢下来。
            QualitySettings.vSyncCount = 0;
            Application.targetFrameRate = 60;
            clock += Tick;
            if (sampling) Sample();
            if (!finished && began > 0f && Time.realtimeSinceStartup - began > RunTimeout)
            {
                Fail($"整趟超时（{RunTimeout:0} 秒）");
                Finish();
            }
        }

        // ------------------------------------------------------------------ 一段一段

        // 标题 → 登记 → 直接进城 → 2 年 C 班。
        IEnumerator Title()
        {
            yield return Until(() => game.Title.Ready && !game.ModalOpen && !game.Transitions.Busy, 60f, "标题菜单出现");
            yield return Wait(1.2f);
            yield return Snap("title", "标题");
            yield return Press(Key.Enter);
            yield return Until(() => game.NewGame.IsOpen, 10f, "登记界面打开");
            yield return Wait(0.6f);
            ui.Q<TextField>(className: "sp-newgame__field").value = Player;     // 输入法不在这里测
            yield return Press(Key.Enter);          // 写完名字，跳到「登记」
            yield return Press(Key.UpArrow);
            yield return Press(Key.RightArrow);     // 从哪里开始：直接进城
            yield return Press(Key.UpArrow);
            yield return Press(Key.RightArrow);     // 女生制服
            yield return Snap("newgame", "登记：直接进城");
            yield return Press(Key.DownArrow);
            yield return Press(Key.DownArrow);
            yield return Press(Key.Enter);
            yield return Until(() => game.Confirm.IsOpen, 10f, "登记确认");
            yield return Wait(0.4f);
            yield return Snap("newgame-confirm", "登记确认");
            var from = Time.realtimeSinceStartup;
            yield return Press(Key.Enter);
            yield return Until(() => Standing && (World.Exploring || World.Talking), 240f, "进大世界");
            if (!Standing) yield break;
            Pass($"从登记到能动用了 {Time.realtimeSinceStartup - from:0.0} 秒");
            Check(World.Place.Id == "classroom_2c" && World.Time.Slot == "lunchtime", $"4 月 8 日午休，2 年 C 班（实际 {State.DateLabel} {World.Time.Slot}，{World.Place.Id}）");
            Check(State.playerName == Player && State.playerGender == "female", $"登记的名字和制服（{State.playerName}，{State.playerGender}）");
            yield return Wait(1f);
            yield return Snap("classroom", "开场：2 年 C 班");
            yield return Free(2);
        }

        // 地图、委托册、背包、手机、拍照、菜单，各开一次。
        IEnumerator Pages()
        {
            yield return Free();
            yield return Wait(0.8f);   // 对话框退场那几帧，按键还归它
            foreach (var (key, id, what) in new[]
            {
                (Key.M, "map", "地图"), (Key.J, "quests", "委托册"), (Key.B, "bag", "背包"), (Key.Tab, "phone", "手机"), (Key.C, "photo", "拍照"), (Key.Escape, "menu", "菜单"),
            })
            {
                yield return Press(key);
                yield return Until(() => game.ModalOpen, 6f, what + "打开");
                yield return Wait(1f);
                yield return Snap(id, what);
                for (var i = 0; i < 4 && game.ModalOpen; i++)
                {
                    yield return Press(Key.Escape);
                    yield return Wait(0.35f);
                }
                Check(!game.ModalOpen, what + "关得掉");
                yield return Until(() => World.Exploring, 6f, what + "关上以后能走");
            }
        }

        // 第一条委托：追踪栏指到哪就走到哪，跟前的提示是什么就按什么。
        IEnumerator Quest()
        {
            if (!Book.Active(FirstQuest) && !Book.Done(FirstQuest))
            {
                Fail($"「{Content.Quest(FirstQuest).Title}」没有自己接下");
                yield break;
            }
            var (till, was, tries) = (Now + 900f, "", 0);
            while (!Book.Done(FirstQuest))
            {
                if (Now > till)
                {
                    Fail($"十五分钟没做完，停在「{Book.Now(FirstQuest)?.Text}」");
                    yield return Snap("quest-late", "没做完的那一步");
                    yield break;
                }
                yield return Free(1);
                if (blocked) tries += 4;
                blocked = false;
                if (Book.Done(FirstQuest)) break;
                var step = Book.Now(FirstQuest);
                if (step.Id != was)
                {
                    if (was != "") Pass($"第一条委托走到「{step.Text}」");
                    (was, tries) = (step.Id, 0);
                }
                else if (++tries > 12)
                {
                    Fail($"「{step.Text}」试了 {tries} 次都没有进展");
                    yield return Snap("quest-stuck", step.Text);
                    yield break;
                }
                if (!Book.Locate(FirstQuest, out var at))
                {
                    yield return Later($"「{step.Text}」现在没有去处");
                    continue;
                }
                // 和看店的人说话、在柜台买东西，站的是同一个地方：和游戏里一样，要紧的先来。
                var it = World.Things.Where(t => t.Available && (t.At - at).sqrMagnitude < 6f).OrderByDescending(t => t.Priority * 3f - Vector3.Distance(t.At, at)).FirstOrDefault();
                if (tries > 1) Debug.Log($"[e2e] {part}　「{step.Text}」第 {tries} 次：人在 {World.Place.Id} {Me:0.0}，要去 {at:0.0}，那里最近的是「{it?.Verb} {it?.Label}」{it?.At:0.0}");
                if (it == null) yield return Walk(at, 1f, true);
                else yield return Use(it, step.Text);
            }
            yield return Free(1);
            Pass("第一条委托做完了");
            yield return Wait(1f);
            yield return Snap("quest-done", "第一条委托做完");
        }

        // 出校门，沿樱花道走到站前，进便利店买一样东西。
        IEnumerator Errand()
        {
            yield return Travel("conbini");
            if (World.Place.Id != "conbini") yield break;
            var counter = World.Things.OfType<Counter>().FirstOrDefault();
            if (counter == null)
            {
                Fail("便利店里没有柜台");
                yield break;
            }
            yield return Use(counter, "便利店的柜台", false);
            var till = Now + 30f;
            while (!game.ModalOpen && Now < till)
            {
                if (World.Talking) yield return Press(Key.Enter);     // 头一项就是「买东西」
                else yield return null;
            }
            if (!Check(game.City.Shop.IsOpen, "货架打开了")) yield break;
            yield return Wait(1f);
            yield return Snap("shop", "便利店的货架");
            var (tokens, things) = (State.tokens, State.inventory.Sum(s => s.count));
            yield return Press(Key.Enter);
            yield return Wait(0.5f);
            Check(State.tokens < tokens && State.inventory.Sum(s => s.count) == things + 1, $"买了一样：{tokens:N0} → {State.tokens:N0}，背包 {things} → {State.inventory.Sum(s => s.count)}");
            yield return Press(Key.Escape);
            yield return Until(() => !game.ModalOpen, 6f, "关上货架");
        }

        // 快速存档，从菜单回标题，点「继续」，人还在原处。
        IEnumerator SaveAndReturn()
        {
            yield return Free();
            var (place, at, tokens, bag) = (World.Place.Id, Me, State.tokens, State.inventory.Sum(s => s.count));
            yield return Press(Key.F5);
            yield return Wait(0.8f);
            yield return Snap("saved", "快速存档");
            Check(SaveSystem.Read(SaveSystem.QuickSlot).Data != null, "快速存档写进去了");
            yield return Press(Key.Escape);
            yield return Until(() => game.ModalOpen, 6f, "菜单打开");
            yield return Wait(0.5f);
            for (var i = 0; i < 6; i++) yield return Press(Key.DownArrow);
            yield return Press(Key.Enter);
            yield return Until(() => game.Confirm.IsOpen, 6f, "问要不要回标题");
            yield return Press(Key.LeftArrow);      // 默认停在「取消」上
            yield return Press(Key.Enter);
            yield return Until(() => World == null && game.Title.Ready && !game.Transitions.Busy, 40f, "回到标题");
            yield return Wait(1f);
            yield return Snap("title-continue", "标题，有存档可以继续");
            var from = Time.realtimeSinceStartup;
            yield return Press(Key.Enter);
            yield return Until(() => Standing && (World.Exploring || World.Talking), 240f, "从存档继续");
            if (!Standing) yield break;
            Pass($"读档用了 {Time.realtimeSinceStartup - from:0.0} 秒");
            yield return Wait(0.8f);
            yield return Snap("continued", "继续");
            Check(World.Place.Id == place && Vector3.Distance(Me, at) < 1f, $"还在原处（{place} {at:0.0} → {World.Place.Id} {Me:0.0}）");
            Check(State.tokens == tokens && State.inventory.Sum(s => s.count) == bag, $"钱和东西都在（{State.tokens:N0}，{State.inventory.Sum(s => s.count)} 件）");
        }

        // 回家，拿起床头的手机等到凌晨三点，潜入云端回廊。
        IEnumerator Night()
        {
            yield return Travel(Bed.Home);
            if (World.Place.Id != Bed.Home) yield break;
            yield return Wait(0.6f);
            yield return Snap("home", "自己的房间");
            var bed = World.Things.OfType<Bed>().FirstOrDefault();
            if (bed == null)
            {
                Fail("房间里没有床头的手机");
                yield break;
            }
            yield return Use(bed, "床头的手机", false);
            yield return Choose("等到凌晨三点");
            yield return Until(() => Talk.Choosing, 30f, "三点了，手机问去哪一层");
            Check(World.Time.InMaintenance, $"手机上是三点（{WorldClock.Label(World.Time.Minutes)}）");
            yield return Snap("three", "凌晨三点");
            yield return Choose("潜入：云端回廊");
            yield return Until(() => World.Place.Id == "maze_cloud" && World.Exploring, 90f, "潜进云端回廊");
        }

        // 站在街上下起雨来：几秒里淋得着的都撑开伞，檐下的不撑；雨停了都收起来。
        IEnumerator Rain()
        {
            var first = true;
            foreach (var d in Places.Districts.Where(d => d.Key is "shopping" or "campus_main" or "oldtown"))
            {
                yield return Jump(Places.City, d.Key + ":");
                if (first) yield return Skip(WorldClock.StartOf("after_school") + 20);
                yield return Wait(0.6f);
                World.Sky.Pour();
                if (first)
                {
                    yield return Until(() => World.Life.Town.Raining, 20f, "雨落下来");
                    yield return Wait(2.2f);
                    yield return Snap("rain-start", d.Name + "刚下起雨");
                }
                yield return Wait(first ? 6f : 3f);
                first = false;
                var town = World.Life.Town;
                var all = town.People.Append(town.Hero).Where(p => p.Figure != null).ToList();
                var wet = all.Where(p => town.Ground.Open(p.At)).ToList();
                var bare = wet.Where(p => p.Figure.Umbrella == null && !p.Slow).ToList();
                var under = all.Except(wet).Where(p => p.Figure.Umbrella != null && !p.Slow && p.Still).ToList();
                Check(bare.Count == 0, $"{d.Name}：淋得着的 {wet.Count} 人都撑着伞" + Names(bare));
                Check(under.Count == 0, $"{d.Name}：檐下的 {all.Count - wet.Count} 人没有撑" + Names(under));
                yield return Snap("rain-" + d.Key, d.Name + "下着雨");
                World.Lens.Yaw += 140f;
                yield return Wait(1f);
                yield return Snap("rain-" + d.Key + "-2", d.Name + "下着雨，转过身");
                // 撑着走一段。
                var to = World.Walk.Nodes.Where(n => Mathf.Abs(n.y - Me.y) < 1f && Flat(n - Me) is > 10f and < 18f && Straight(Me, Vector3.MoveTowards(Me, n, 8f))).DefaultIfEmpty(Me).First();
                yield return Walk(to, 1.2f, false, film: true);
            }
            World.Sky.Weather = Weather.Clear;
            yield return Until(() => !World.Life.Town.Raining, 40f, "雨停了");
            yield return Wait(4f);
            var left = World.Life.Town.People.Append(World.Life.Town.Hero).Where(p => p.Figure?.Umbrella != null && !p.Slow).ToList();
            Check(left.Count == 0, "雨停了，伞都收起来" + Names(left));
            yield return Snap("rain-over", "雨停了");
            World.Sky.FollowForecast();

            static string Names(List<Person> who) => who.Count == 0 ? "" : "，除了 " + string.Join("、", who.Take(8).Select(p => $"{(p.Look != "" ? p.Look : (p.Figure as Figure)?.Look)}（{p.Posing ?? p.Doing} {p.At:0}）"));
        }

        // 找最近的噪声体先动手，打赢，从入口回现实。
        IEnumerator Maze()
        {
            if (World.Place.Id != "maze_cloud") yield return Jump("maze_cloud", "");
            yield return Free();
            yield return Wait(1f);
            yield return Snap("maze", "云端回廊");
            Check(World.Companion?.Id == "DeepSeek" || State.party.Contains("DeepSeek"), "DeepSeek 一起下来了");
            MazeEnemy Near() => MazeEnemies.On(World).All.Where(e => e.Alive).Select(e => (Foe: e, Far: Length(Way(Me, e.Position)))).Where(e => e.Far < float.MaxValue).OrderBy(e => e.Far).Select(e => e.Foe).FirstOrDefault();
            yield return Unlock(() => Near() != null);
            var foe = Near();
            if (foe == null)
            {
                Fail("回廊里没有走得到的噪声体");
                yield break;
            }
            var (tokens, name) = (State.tokens, foe.Name);
            yield return Use(foe, name, false);
            yield return Until(() => game.InBattle, 25f, $"和{name}打起来");
            if (game.InBattle)
            {
                yield return Wait(3.5f);
                yield return Snap("battle", $"迷宫里的战斗：{name}");
                yield return Fight();
                Check(game.Battle.Result == BattleResult.Won, $"打赢了（{game.Battle.Result}），token {tokens:N0} → {State.tokens:N0}");
            }
            yield return Free();
            yield return Snap("maze-after", "打完以后");
            var way = World.Things.FirstOrDefault(t => t is MazeExit);
            if (way == null)
            {
                Fail("回廊里没有出口");
                yield break;
            }
            yield return Use(way, "回廊的入口", false);
            yield return Choose("回到现实");
            yield return Until(() => World.Place.Id == Bed.Home && World.Exploring, 60f, "回到自己房间");
        }

        // 路被闸门挡着：去扳走得到的机关里最近的那一处，门开了再看，直到 done。
        IEnumerator Unlock(Func<bool> done)
        {
            for (var tries = 0; tries < 4 && !finished && !done(); tries++)
            {
                var device = World.Things.OfType<MazeDevice>().Where(d => d.Available).Select(d => (Device: d, Far: Length(Way(Me, d.Def.Pos)))).Where(d => d.Far < float.MaxValue).OrderBy(d => d.Far).Select(d => d.Device).FirstOrDefault();
                if (device == null)
                {
                    Fail("路被闸门挡着，走得到的地方又没有机关");
                    yield break;
                }
                var name = $"{device.Verb}{device.Label}";
                yield return Use(device, name, false);
                if (device is MazeTerminal)
                {
                    // 前两项是客服，办不成事；第三项「我只是路过」才吐号。
                    yield return Until(() => game.ModalOpen, 8f, name);
                    yield return Wait(0.6f);
                    yield return Press(Key.DownArrow);
                    yield return Press(Key.DownArrow);
                    yield return Press(Key.Enter);
                    yield return Wait(1.6f);
                    yield return Snap("ticket", name);
                    yield return Until(() => !game.ModalOpen, 12f, "取到号");
                }
                bool Flipped() => MazeRun.Current.IsOn(device.Def.Id) || MazeRun.Current.Moving;
                yield return Until(Flipped, 4f, $"{name}以后，它管的门开了");
                if (!Flipped()) yield break;
                yield return Until(() => World.Exploring && !MazeRun.Current.Moving, 20f, "闸门开完");
                yield return Snap("gate-open", "闸门开了");
            }
        }

        // 每个地方落一次脚：街区站到取景点上，屋里和迷宫站在门口。白天一圈，城里再来一圈晚上的。
        IEnumerator Tour()
        {
            yield return Skip(WorldClock.StartOf("class"));
            foreach (var d in Places.Districts) yield return Visit(Places.City, d.Key, d.Name, 3);
            foreach (var p in Places.All)
                if (p.Kind != PlaceKind.City) yield return Visit(p.Id, "", p.Name, 1);
            yield return Jump(Places.City, "campus_main:");
            yield return Skip(WorldClock.StartOf("evening") + 75);
            foreach (var d in Places.Districts) yield return Visit(Places.City, d.Key, d.Name + "（晚上）", 1, "-night");
        }

        IEnumerator Visit(string place, string district, string name, int views, string tail = "")
        {
            var spots = new List<string>();
            if (district != "")
            {
                // 城里的布局进城以后才有。
                if (World.Place.Id != place) yield return Jump(place, "");
                var l = World.Layouts.FirstOrDefault(x => x.Key == district);
                if (l == null)
                {
                    Fail($"{name} 没有布局");
                    yield break;
                }
                spots.AddRange(l.Spots.Where(s => s.Kind == "photo").Select(s => district + ":" + s.Id).Take(views));
                if (spots.Count == 0) spots.AddRange(l.Spawns.Select(s => district + ":" + s.Id).Take(1));
            }
            else spots.Add("");
            for (var i = 0; i < spots.Count && !finished; i++)
            {
                yield return Jump(place, spots[i]);
                if (World.Place.Id != place) yield break;
                yield return Wait(0.6f);
                samples.Clear();
                sampling = true;
                yield return Wait(2f);
                sampling = false;
                stats.Add(Tell(spots.Count > 1 ? $"{name} {i + 1}" : name));
                yield return Snap((district != "" ? district : place) + (spots.Count > 1 ? $"-{i + 1}" : "") + tail, name);
            }
        }

        // ------------------------------------------------------------------ 走路

        // 去别的场所：下一道门由游戏自己的指路（Guide）给，走到门口按一下。
        IEnumerator Travel(string to)
        {
            var name = Places.Find(to).Name;
            for (var hops = 0; hops < 6 && World.Place.Id != to; hops++)
            {
                yield return Free();
                var from = World.Place.Id;
                var door = Places.DoorTo(from, from == Places.City && Places.OnRoof(Me), World.Layouts, to, false);
                var way = door == null ? null : World.Things.OfType<DoorWay>().FirstOrDefault(d => (d.At - door.Pos).sqrMagnitude < 0.01f);
                if (way == null)
                {
                    Fail($"{World.Place.Name}里找不到去「{name}」的门");
                    yield break;
                }
                yield return Use(way, $"从{World.Place.Name}去「{name}」的门", film: true);
                yield return Until(() => World.Place.Id != from && World.Exploring, 60f, $"离开{Places.Find(from).Name}");
                if (World.Place.Id == from) yield break;
                yield return Wait(0.8f);
                yield return Snap(World.Place.Id, "走到了：" + WorldEntry.Where(World));
            }
        }

        // 走到跟前，等提示落在它身上，按下去。settle：办完它引出来的事再回来。film：一路拍几张。
        IEnumerator Use(Interactable it, string what, bool settle = true, bool film = false)
        {
            var place = World.Place.Id;
            for (var tries = 0; tries < 8; tries++)
            {
                yield return Walk(it.At, Mathf.Clamp(it.Radius * 0.65f, 0.9f, 1.5f), true, () => World.Nearest == it && Flat(it.At - Me) < it.Radius * 0.8f, film);
                if (finished || !Standing || blocked || World.Place.Id != place) yield break;
                if (!World.Exploring) yield return Free();
                if (!World.Things.Contains(it) || !it.Available) yield break;      // 走过去的时候已经不在了：由上面重新问该去哪
                yield return Face(it.At);
                yield return Wait(0.12f);
                if (World.Nearest != it && !(World.Nearest is MazeEnemy)) continue;
                yield return Press(Key.F);
                if (!settle) yield break;
                yield return Wait(0.3f);
                yield return Free(1);
                yield break;
            }
            Fail($"够不着：{what}（跟前是「{World.Nearest?.Verb} {World.Nearest?.Label}」，离它 {Flat(it.At - Me):0.0} 米）");
            yield return Snap("cannot-reach", what);
        }

        IEnumerator Walk(Vector3 to, float near, bool sprint, Func<bool> stop = null, bool film = false)
        {
            var path = Way(Me, to);
            var place = World.Place.Id;
            var (step, tries) = (0, 0);
            blocked = false;
            var (from, stuck, last, next) = (Now, 0f, Me, Now + 6f);
            while (!finished && Now - from < 240f)
            {
                if (stop != null && stop()) break;
                if (!World.Exploring)
                {
                    Keys();
                    var paused = Now;
                    yield return Free();
                    if (!Standing || World.Place.Id != place) yield break;     // 走到门边自己就进去了
                    from += Now - paused;
                    (path, step, last) = (Way(Me, to), 0, Me);
                    continue;
                }
                var left = to - Me;
                if (Flat(left) < near && Mathf.Abs(left.y) < 1.6f) break;
                if (path == null)
                {
                    Keys();
                    blocked = true;
                    Fail($"{World.Place.Name}：没有路从 {Me:0.0} 走到 {to:0.0}");
                    yield return Snap("no-way", "没有路");
                    yield break;
                }
                while (step < path.Count - 1 && (Flat(path[step] - Me) < 0.9f || Straight(Me, path[step + 1]))) step++;
                Steer(path[Mathf.Min(step, path.Count - 1)] - Me, sprint);
                yield return null;
                if (film && Now > next)
                {
                    next = Now + 9f;
                    yield return Snap("street", "路上：" + WorldEntry.Where(World));
                }
                stuck = Vector3.Distance(Me, last) < 0.6f * Tick ? stuck + Tick : 0f;
                last = Me;
                if (stuck < 1.2f) continue;
                // 顶住了：往旁边让一步，重新算路。
                stuck = 0f;
                var ahead = path[Mathf.Min(step, path.Count - 1)] - Me;
                if (++tries > 6)
                {
                    Keys();
                    ahead.y = 0f;
                    var walls = Physics.OverlapCapsule(Me + Vector3.up * 0.5f, Me + Vector3.up * 1.2f + ahead.normalized * 0.4f, 0.4f, Solid, QueryTriggerInteraction.Ignore)
                        .Select(c => $"{c.name} {c.bounds.min:0.0}~{c.bounds.max:0.0}");
                    blocked = true;
                    Fail($"{World.Place.Name}：在 {Me:0.0} 卡住了，要去 {to:0.0}，下一步 {path[Mathf.Min(step, path.Count - 1)]:0.0}，挨着 {string.Join("；", walls)}");
                    yield return Snap("stuck", "卡住了");
                    yield break;
                }
                var aside = Quaternion.Euler(0f, tries % 2 == 0 ? 80f : -80f, 0f) * ahead;
                for (var t = 0f; t < 0.5f && World.Exploring; t += Tick)
                {
                    Steer(aside, false);
                    yield return null;
                }
                (path, step) = (Way(Me, to), 0);
            }
            Keys();
            yield return null;
        }

        // 把镜头转向要去的方向，按着 W 走；还没转过来时按最接近的方向键。
        void Steer(Vector3 toward, bool sprint)
        {
            toward.y = 0f;
            if (toward.sqrMagnitude < 1e-4f) return;
            var want = Mathf.Atan2(toward.x, toward.z) * Mathf.Rad2Deg;
            World.Lens.Yaw = Mathf.MoveTowardsAngle(World.Lens.Yaw, want, 240f * Tick);
            var off = Mathf.DeltaAngle(World.Lens.Yaw, want);
            var keys = new List<Key>();
            if (Mathf.Abs(off) < 67.5f) keys.Add(Key.W);
            else if (Mathf.Abs(off) > 112.5f) keys.Add(Key.S);
            if (off > 22.5f && off < 157.5f) keys.Add(Key.D);
            else if (off < -22.5f && off > -157.5f) keys.Add(Key.A);
            if (sprint) keys.Add(Key.LeftShift);
            Keys(keys.ToArray());
        }

        // 站定，人和镜头都转过去。
        IEnumerator Face(Vector3 at)
        {
            var way = at - Me;
            if (Flat(way) < 0.05f) yield break;
            var yaw = Mathf.Atan2(way.x, way.z) * Mathf.Rad2Deg;
            World.Hero.Face(at);
            for (var t = 0f; t < 1.2f && World.Exploring && Mathf.Abs(Mathf.DeltaAngle(World.Lens.Yaw, yaw)) > 4f; t += Tick)
            {
                World.Lens.Yaw = Mathf.MoveTowardsAngle(World.Lens.Yaw, yaw, 240f * Tick);
                yield return null;
            }
        }

        // 沿路网走得到的点，绕开迷宫里关着的闸门；走不到是 null。
        List<Vector3> Way(Vector3 a, Vector3 b)
        {
            var net = World.Walk;
            var run = MazeRun.Current;
            int from = Door(a), to = Door(b);
            bool Off(int n, Vector3 p) => n < 0 || Mathf.Abs(net.Nodes[n].y - p.y) > 3f;
            if (Straight(a, b)) return new List<Vector3> { b };
            // 有一头那一层没有路网（楼上的走廊、屋顶）：在它附近找得到的那几个节点上接过去。
            if (Off(from, a) && Off(to, b) || Off(from, a) && Flat(b - a) < 12f || Off(to, b) && Flat(b - a) < 12f) return Feel(a, b);
            if (Off(from, a) || Off(to, b))
            {
                var end = Off(to, b) ? b : a;
                foreach (var n in Enumerable.Range(0, net.Nodes.Count).Where(i => Flat(net.Nodes[i] - end) < 30f).OrderBy(i => Flat(net.Nodes[i] - end)).Take(6))
                {
                    var climb = end == b ? Feel(net.Nodes[n], b) : Feel(a, net.Nodes[n]);
                    var rest = climb == null ? null : end == b ? Way(a, net.Nodes[n]) : Way(net.Nodes[n], b);
                    if (rest != null) return end == b ? rest.Concat(climb).ToList() : climb.Concat(rest).ToList();
                }
                return Feel(a, b);
            }
            var cost = new Dictionary<int, float> { [from] = 0f };
            var back = new Dictionary<int, int>();
            var open = new SortedSet<(float F, int N)> { (0f, from) };
            while (open.Count > 0)
            {
                var top = open.Min;
                open.Remove(top);
                var n = top.N;
                if (n == to)
                {
                    var path = new List<Vector3> { b };
                    for (; ; n = back[n])
                    {
                        path.Add(net.Nodes[n]);
                        if (n == from) break;
                    }
                    path.Reverse();
                    return path;
                }
                foreach (var (next, _) in net.Links[n])
                {
                    if (run != null && !run.Passable(n, next)) continue;
                    var c = cost[n] + Vector3.Distance(net.Nodes[n], net.Nodes[next]);
                    var ahead = Vector3.Distance(net.Nodes[next], net.Nodes[to]);
                    if (cost.TryGetValue(next, out var had))
                    {
                        if (had <= c) continue;
                        open.Remove((had + ahead, next));
                    }
                    cost[next] = c;
                    back[next] = n;
                    open.Add((c + ahead, next));
                }
            }
            return null;

            int Door(Vector3 p)     // 直着走得到的最近的节点
            {
                var (best, near) = (-1, 14f);
                for (var i = 0; i < net.Nodes.Count; i++)
                {
                    var d = Vector3.Distance(net.Nodes[i], p);
                    if (d < near && !Physics.Linecast(p + Vector3.up * 0.8f, net.Nodes[i] + Vector3.up * 0.8f, Solid, QueryTriggerInteraction.Ignore)) (best, near) = (i, d);
                }
                return best >= 0 ? best : net.Near(p);
            }
        }

        // 路网没到的地方（学校天台）：脚下铺一张格子，一格格问过去。
        static List<Vector3> Feel(Vector3 a, Vector3 b)
        {
            const float Cell = 0.6f;
            var at = new Dictionary<(int X, int Z), Vector3> { [(0, 0)] = a };
            var far = new Dictionary<(int X, int Z), float> { [(0, 0)] = 0f };
            var back = new Dictionary<(int X, int Z), (int X, int Z)>();
            var open = new SortedSet<(float F, int X, int Z)> { (Flat(b - a), 0, 0) };
            while (open.Count > 0 && at.Count < 3000)
            {
                var top = open.Min;
                open.Remove(top);
                var c = (top.X, top.Z);
                if (Flat(b - at[c]) < 1f && Mathf.Abs(b.y - at[c].y) < 1.6f)
                {
                    var path = new List<Vector3> { b };
                    for (; ; c = back[c])
                    {
                        path.Add(at[c]);
                        if (!back.ContainsKey(c)) break;
                    }
                    path.Reverse();
                    return path;
                }
                for (var x = -1; x <= 1; x++)
                    for (var z = -1; z <= 1; z++)
                    {
                        var n = (c.X + x, c.Z + z);
                        if (at.ContainsKey(n)) continue;
                        var p = at[c] + new Vector3(x, 0f, z) * Cell;
                        if (!Physics.Raycast(p + Vector3.up * 0.8f, Vector3.down, out var hit, 1.6f, Solid, QueryTriggerInteraction.Ignore)) continue;
                        p.y = hit.point.y;
                        if (!Straight(at[c], p)) continue;
                        at[n] = p;
                        back[n] = c;
                        far[n] = far[c] + Flat(p - at[c]);
                        open.Add((far[n] + Flat(b - p), n.Item1, n.Item2));
                    }
            }
            return null;
        }

        // 直着走过去没有墙，脚下一直有地。
        static bool Straight(Vector3 a, Vector3 b)
        {
            var way = b - a;
            var far = way.magnitude;
            if (far > 9f || Mathf.Abs(way.y) > 0.6f) return false;
            // 球比人瘦一点：一开始就碰着墙的，SphereCast 会当它不存在。
            if (Physics.SphereCast(a + Vector3.up * 0.75f, 0.24f, way.normalized, out _, far, Solid, QueryTriggerInteraction.Ignore)) return false;
            if (Physics.SphereCast(b + Vector3.up * 0.75f, 0.24f, -way.normalized, out _, far, Solid, QueryTriggerInteraction.Ignore)) return false;
            for (var d = 0.6f; d < far; d += 0.6f)
                if (!Physics.Raycast(a + way * (d / far) + Vector3.up * 0.6f, Vector3.down, 1.2f, Solid, QueryTriggerInteraction.Ignore)) return false;
            return true;
        }

        static float Length(List<Vector3> way)
        {
            if (way == null) return float.MaxValue;
            var far = 0f;
            for (var i = 1; i < way.Count; i++) far += Vector3.Distance(way[i - 1], way[i]);
            return far;
        }

        static float Flat(Vector3 v) => new Vector2(v.x, v.z).magnitude;

        // 直接到一个地方，巡一圈时用。
        IEnumerator Jump(string place, string spawn)
        {
            yield return Free();
            var over = false;
            Go().Forget();
            yield return Until(() => over && World.Exploring, 120f, $"到 {place} {spawn}");
            yield return Free();

            async Awaitable Go()
            {
                await World.Go(place, spawn, false);
                over = true;
            }
        }

        // 把钟拨到 minutes 这一刻：黑一下，人和车按新的钟点摆好。
        IEnumerator Skip(int minutes)
        {
            yield return Free();
            var over = false;
            Go().Forget();
            yield return Until(() => over && World.Exploring, 60f, $"拨到 {WorldClock.Label(minutes % WorldClock.DayLength)}");

            async Awaitable Go()
            {
                await World.Skip(() => World.Time.Advance(World.Time.Until(minutes % WorldClock.DayLength)));
                over = true;
            }
        }

        // 现在等不到人：拨到下一个时段。
        IEnumerator Later(string why)
        {
            var slots = new[] { "morning", "class", "lunchtime", "after_school", "evening", "late_night" };
            var next = slots.Select(WorldClock.StartOf).OrderBy(m => World.Time.Until(m) == 0 ? WorldClock.DayLength : World.Time.Until(m)).First();
            Pass($"{why}，拨到 {WorldClock.Label(next)}");
            yield return Skip(next);
        }

        // ------------------------------------------------------------------ 对话、打仗

        // 有别的事在演就先办完，能走动了才返回。对话都选第一项；先拍 pictures 张。
        IEnumerator Free(int pictures = 0)
        {
            var till = Now + 260f;
            var choosing = false;
            while (!finished && (World == null || !World.Exploring))
            {
                if (Now > till)
                {
                    Fail($"动不了：忙 {World?.Busy}，说话 {World?.Talking}，窗口 {game.ModalOpen}，战斗 {game.InBattle}");
                    yield return Snap("jammed", "动不了");
                    yield break;
                }
                if (game.InBattle) yield return Fight();
                else if (game.ModalOpen) yield return Press(Key.Escape);
                else if (Standing && World.Talking)
                {
                    if (pictures > 0 && Talk.Active)
                    {
                        pictures--;
                        yield return Wait(0.9f);
                        yield return Snap("talk", "对话");
                    }
                    if (!choosing && Talk.Choosing)
                    {
                        choosing = true;
                        yield return Wait(0.5f);
                        yield return Snap("choice", "选项");
                    }
                    yield return Press(Key.Enter);
                }
                else yield return null;
            }
        }

        // 一直读到问话，选写着 text 的那一项。
        IEnumerator Choose(string text)
        {
            var till = Now + 60f;
            while (!Talk.Choosing && Now < till)
            {
                if (World.Talking && !Talk.Choosing) yield return Press(Key.Enter);
                else yield return null;
            }
            yield return Wait(0.4f);
            var texts = ui.Query<Label>(className: "sp-wtalk__option-text").ToList().Select(l => Regex.Replace(l.text, "<[^>]+>|[\n\u200b]", "")).ToList();
            var at = texts.FindIndex(t => t.Contains(text));
            if (at < 0)
            {
                Fail($"选项里没有「{text}」（{string.Join("／", texts)}）");
                yield return Snap("no-choice", text);
                yield break;
            }
            for (var i = 0; i < at; i++) yield return Press(Key.DownArrow);
            yield return Press(Key.Enter);
            yield return Until(() => !Talk.Choosing, 5f, $"选了「{text}」");
        }

        // 都用头一个指令打，拍照的框对准了就按快门。
        IEnumerator Fight()
        {
            var from = Now;
            while (game.InBattle && !finished && Now - from < 280f)
            {
                if (game.Battle.Aiming)
                {
                    var aim = Now;
                    while (game.Battle.Aiming && !game.Battle.ShutterOpen && Now - aim < 3f) yield return null;
                    if (game.Battle.ShutterOpen) yield return Press(Key.Enter);
                    while (game.Battle.Aiming && Now - aim < 4f) yield return null;
                }
                else
                {
                    yield return Press(Key.Enter);
                    yield return Wait(0.1f);
                }
            }
            if (game.InBattle) Fail("这一场打了将近五分钟还没完");
        }

        // ------------------------------------------------------------------ 帧时间、绘制量

        bool sampling;
        readonly List<float> samples = new List<float>();
        ProfilerRecorder draws, passes3, triangles, casters, memory;

        void Measure()
        {
            draws = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Draw Calls Count");
            passes3 = ProfilerRecorder.StartNew(ProfilerCategory.Render, "SetPass Calls Count");
            triangles = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Triangles Count");
            casters = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Shadow Casters Count");
            memory = ProfilerRecorder.StartNew(ProfilerCategory.Memory, "System Used Memory");
        }

        void Sample() => samples.Add(Time.unscaledDeltaTime * 1000f);

        string Tell(string where)
        {
            samples.Sort();
            float At(float part) => samples.Count == 0 ? 0f : samples[Mathf.Min(samples.Count - 1, (int)(samples.Count * part))];
            return $"| {where} | {At(0.5f):0.0} | {At(0.95f):0.0} | {draws.LastValue:N0} | {passes3.LastValue:N0} | {triangles.LastValue / 1000:N0}k | {casters.LastValue:N0} | {memory.LastValue / 1048576:N0} MB | {PersonModel.Tally} |";
        }

        void OnDestroy()
        {
            foreach (var r in new[] { draws, passes3, triangles, casters, memory }) r.Dispose();
        }

        // ------------------------------------------------------------------ 按键、等、拍、记

        void Keys(params Key[] keys) => InputSystem.QueueStateEvent(kb, new KeyboardState(keys));

        IEnumerator Press(Key key)
        {
            Keys(key);
            yield return null;
            yield return null;
            Keys();
            yield return null;
            yield return Wait(0.05f);
        }

        IEnumerator Wait(float seconds)
        {
            var till = Now + seconds;
            while (Now < till) yield return null;
        }

        IEnumerator Until(Func<bool> done, float seconds, string what)
        {
            var till = Now + seconds;
            while (!finished && !done())
            {
                if (Now > till)
                {
                    Fail($"等了 {seconds:0} 秒没等到：{what}");
                    yield return Snap("timeout", what);
                    yield break;
                }
                yield return null;
            }
        }

        // 跑一段：哪一步抛了异常记下来；跑完把手上的事收掉，下一段从能走动开始。
        IEnumerator Part(string id, IEnumerator body)
        {
            if (finished || only != null && id != "title" && !only.Contains(id)) yield break;
            part = id;
            var from = Now;
            var stack = new Stack<IEnumerator>();
            stack.Push(body);
            while (stack.Count > 0 && !finished)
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
                    Fail("这一段断了：" + e);
                    break;
                }
                if (now is IEnumerator inner) stack.Push(inner);
                else yield return now;
            }
            Keys();
            if (Standing) yield return Free();
            Pass($"—— {id} 用了 {Now - from:0} 秒");
        }

        IEnumerator Snap(string id, string title)
        {
            var file = $"{++shots:000}-{id}.jpg";
            foreach (var c in Path.GetInvalidFileNameChars().Append(':')) file = file.Replace(c, '_');
            yield return new WaitForEndOfFrame();
            var tex = ScreenCapture.CaptureScreenshotAsTexture();
            File.WriteAllBytes(Path.Combine(outDir, file), tex.EncodeToJPG(88));
            Destroy(tex);
            pictures.Add($"| {part} | {title} | [{file}]({file}) |");
        }

        string Stamp => $"{part} {Now:0}s　";
        void Pass(string what)
        {
            passes.Add(Stamp + what);
            Debug.Log("[e2e] " + Stamp + what);
        }

        void Fail(string what)
        {
            failures.Add(Stamp + what);
            Debug.Log("[e2e] × " + Stamp + what);
        }

        bool Check(bool ok, string what)
        {
            if (ok) Pass(what);
            else Fail(what);
            return ok;
        }

        void OnLog(string message, string stack, LogType type)
        {
            if (type == LogType.Log) return;
            var kind = type == LogType.Warning ? warnings : errors;
            var line = type == LogType.Warning ? message : $"[{type}] {message}\n{string.Join("\n", stack.Split('\n').Take(6))}";
            kind[line] = kind.TryGetValue(line, out var n) ? n + 1 : 1;
        }

        void Finish()
        {
            if (finished) return;
            finished = true;
            Application.logMessageReceived -= OnLog;
            var ok = failures.Count == 0 && errors.Count == 0;
            var md = new StringBuilder($"# 大世界端到端验证\n\n- 结果：**{(ok ? "通过" : "未通过")}**，{failures.Count} 处没走通，{errors.Count} 种错误，用时 {Time.realtimeSinceStartup - began:0} 秒\n");
            md.AppendLine($"- {SystemInfo.graphicsDeviceName}，{SystemInfo.processorType}，{SystemInfo.systemMemorySize} MB，{Screen.width}×{Screen.height}\n");
            foreach (var f in failures) md.AppendLine("- ❌ " + f);
            foreach (var p in passes) md.AppendLine("- ✅ " + p);
            if (stats.Count > 0)
            {
                md.AppendLine("\n## 每个地方的帧\n\n| 地方 | 帧中位 ms | 95% ms | 绘制 | SetPass | 三角形 | 投影 | 内存 | 人物 |\n| --- | --- | --- | --- | --- | --- | --- | --- | --- |");
                foreach (var s in stats) md.AppendLine(s);
            }
            md.AppendLine("\n## 截图\n\n| 段 | 内容 | 文件 |\n| --- | --- | --- |");
            foreach (var p in pictures) md.AppendLine(p);
            md.AppendLine($"\n## 日志：{errors.Count} 种错误，{warnings.Count} 种警告\n");
            foreach (var kind in new[] { errors, warnings })
                foreach (var (line, times) in kind.Select(e => (e.Key, e.Value)).Take(60)) md.AppendLine($"    ×{times} " + line.TrimEnd().Replace("\n", "\n        "));
            File.WriteAllText(Path.Combine(outDir, "report.md"), md.ToString());
            Application.Quit(ok ? 0 : 1);
        }
    }
}
#endif
