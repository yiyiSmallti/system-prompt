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
using Pointer = UnityEngine.InputSystem.Pointer;

namespace SystemPrompt.E2E
{
    // 迷宫玩法跑一趟：从「直接进城」开始，三座迷宫各从进门走到头目厅再走出来——点信标、扳机关、办终端、踩压板、开宝箱、读字条，
    // 路上碰到噪声体就打；再单独看发现和偷袭、维护进度和存读档、新身体在大世界和战斗里的样子、夜里街上的几只、每帧花多少。
    // 键盘和手柄是虚拟设备，走的是和玩家一样的路。每一步拍照，该发生的事逐条核对，写进 report.txt。
    // 用法：HOME=<空目录> CFFIXED_USER_HOME=<同一个> SP_LAB_HOME=<同一个> <测试版> -maze <输出目录> [-mazeOnly recycle,foes,...]
    //       -screen-fullscreen 0 -screen-width 1600 -screen-height 900
    // 存档目录不在 SP_LAB_HOME 里就不跑，免得动到真的存档。退出码 0 = 都核对上、没有错误日志。
    public sealed class MazeLab : MonoBehaviour
    {
        const BindingFlags Any = BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic;
        const int Solid = 1 << OpenWorld.WorldLayer;

        string outDir;
        string[] only;
        GameRoot game;
        VisualElement ui;
        Keyboard kb;
        Gamepad pad;
        OpenWorld watched;
        readonly StringBuilder report = new StringBuilder();
        readonly HashSet<string> logged = new HashSet<string>();
        int failed, shots, fights;
        string group = "start";

        // 和游戏里一样，一帧最多算 0.05 秒：机器忙、帧率低的时候，等的时间跟着放长。
        float Now { get; set; }
        static float Tick => Mathf.Min(Time.unscaledDeltaTime, 0.05f);
        OpenWorld World => OpenWorld.Current;
        WorldSave Save => game.State.world;
        Vector3 Me => World.Hero.Position;
        MazeEnemies Noise => MazeEnemies.On(World);

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            var args = Environment.GetCommandLineArgs();
            var i = Array.IndexOf(args, "-maze");
            if (i < 0 || i + 1 >= args.Length) return;
            var go = new GameObject("Maze Lab");
            DontDestroyOnLoad(go);
            var lab = go.AddComponent<MazeLab>();
            lab.outDir = args[i + 1];
            var j = Array.IndexOf(args, "-mazeOnly");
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
            foreach (var device in InputSystem.devices.ToList())
                if (device is Pointer || device is Keyboard && device != kb || device is Gamepad && device != pad) InputSystem.DisableDevice(device);
            pad.MakeCurrent();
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
            game.StartInCity("测试员", "female");
            yield return Until(() => World != null && World.Exploring, 120f, "进大世界");

            var groups = new (string Id, Func<IEnumerator> Body)[]
            {
                ("recycle", Recycle), ("library", () => Dive("maze_library")), ("cloud", () => Dive("maze_cloud")), ("foes", Foes), ("stuck", Stuck), ("late", Late), ("saves", Saves),
                ("bodies", Bodies), ("battles", Fights), ("street", Street), ("cost", Cost),
            };
            if (World != null)
                foreach (var (id, body) in groups)
                {
                    if (only != null && Array.IndexOf(only, id) < 0) continue;
                    group = id;
                    shots = 0;
                    var from = Now;
                    Grade(40);
                    yield return Guard(body());
                    yield return Clear();
                    Note($"用了 {Now - from:0} 秒，打了 {fights} 场");
                    fights = 0;
                }
            Finish(failed > 0 || logged.Count > 0 ? 1 : 0);
        }

        // 换了一份大世界（开局、读档）就接上迷宫。GameRoot 里接了以后这里多调一次也没关系。
        void Update()
        {
            Now += Tick;
            if (game == null || World == null || World == watched || World.Gone || !game.InWorld) return;
            watched = World;
            MazeRun.Watch(World);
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
            report.Insert(0, $"{failed} 处没通过，{logged.Count} 种错误日志\n\n");
            File.WriteAllText(Path.Combine(outDir, "report.txt"), report.ToString());
            Application.Quit(code);
        }

        // 全队定在几级，体力算力回满。
        void Grade(int level)
        {
            foreach (var id in game.State.party)
            {
                var m = game.State.Member(id);
                m.level = level;
                m.exp = CombatStats.ExpForLevel(level);
                var s = CombatStats.Of(m);
                (m.hp, m.sp) = (s.MaxHp, s.MaxSp);
            }
        }

        // ------------------------------------------------------------------ 三座迷宫从头走到尾

        IEnumerator Recycle()
        {
            if (!Engine.Of(game).Done("station_zero")) Engine.Of(game).Finish("station_zero");
            yield return Go(Places.City, Relay.Gate);
            yield return Wait(4f);
            var gate = World.Things.OfType<Relay>().FirstOrDefault();
            if (!Check(gate != null && gate.Available, "神社后山的中继器能进")) yield break;
            yield return Use(gate, "中继器");
            yield return Until(() => World.Place.Id == Relay.Maze, 60f, "进回收站");
            yield return Through(true);
            Check(World.Place.Id == Places.City && World.District == "shrine", $"出来在神社后山（{World.Place.Id}，{World.District}）");
        }

        // 云端回廊、静默书库：凌晨三点从床头的手机潜进去。
        IEnumerator Dive(string place)
        {
            yield return Go(Bed.Home, "bed");
            World.Time.Advance(World.Time.Until(WorldClock.Maintenance));
            yield return Wait(1.5f);
            var bed = World.Things.OfType<Bed>().FirstOrDefault();
            if (!Check(bed != null, "床头有手机")) yield break;
            yield return Use(bed, "床头的手机");
            yield return Options();
            yield return Shot("phone");
            yield return Pick(Texts().FindIndex(t => t.Contains(Places.Find(place).Name)));
            yield return Until(() => World.Place.Id == place, 60f, "潜进 " + place);
            yield return Through(false);
            Check(World.Place.Id == Bed.Home, $"出来回到自己房间（{World.Place.Id}）");
        }

        // 走完当前这一座。full：宝箱和字条全拿，不然每样挑几个。
        IEnumerator Through(bool full)
        {
            var place = World.Place.Id;
            yield return Until(() => World.Exploring, 60f, "站到迷宫里");
            var run = MazeRun.Current;
            if (!Check(run != null && run.Place == place, "进门以后 MazeRun 接上了")) yield break;
            Check(World.Companion?.Id == "DeepSeek", $"DeepSeek 跟着（{World.Companion?.Id}）");
            var layout = World.Layouts[0];
            yield return Wait(0.8f);
            yield return Shot("title");
            yield return Wait(3.6f);
            yield return Shot("entry");
            Note($"{layout.Enemies.Count} 只噪声体，场上摆了 {Noise.All.Count} 只；机关 {layout.Switches.Count}，宝箱 {layout.Chests.Count}，字条 {layout.Notes.Count}，近路 {run.ShortcutCount}");
            Check(run.ShortcutCount == layout.Switches.Count(s => s.Id.Contains("short") || s.Opens.Any(o => o.Contains("Short") || o.Contains("Pass") || o.Contains("Cloud_Bridge"))), $"认出了近路（{run.ShortcutCount}）");
            var from = (Now, Meter: run.Meter);
            var walked = 0f;
            var last = Me;
            // 线索还有够不着的字条，这台目录柜先放着。
            bool Early(Switch s) => s.Clues.Any(c => !Save.notes.Contains(WorldSave.Key(place, c)) && Way(Me, layout.Notes.First(n => n.Id == c).Pos) == null);

            for (var round = 0; round < 12; round++)
            {
                yield return Gather(run, layout, full);
                var target = Chief();
                if (target == null || Way(Me, target.Position) != null) break;
                var next = layout.Switches.Where(s => !run.IsOn(s.Id)).Select(s => (Def: s, Way: Way(Me, s.Pos))).Where(x => x.Way != null).OrderBy(x => Early(x.Def)).ThenBy(x => Length(x.Way)).FirstOrDefault();
                if (next.Def == null)
                {
                    Fail("走不到头目那儿，也没有够得着的机关了");
                    yield return Shot("lost");
                    break;
                }
                yield return Flip(run, layout, next.Def);
                walked += Vector3.Distance(last, Me);
                last = Me;
            }
            if (full)
                foreach (var s in layout.Switches.Where(s => !run.IsOn(s.Id)).ToList())
                    if (Way(Me, s.Pos) != null) yield return Flip(run, layout, s);
            Note($"到头目厅前：维护进度 {run.Meter:0.0}%（进门时 {from.Meter:0.0}%），{Now - from.Now:0} 秒，打了 {fights} 场，近路 {run.ShortcutsOpen}/{run.ShortcutCount}");
            if (full)
            {
                Check(layout.Chests.All(c => Save.chests.Contains(WorldSave.Key(place, c.Id))), $"宝箱全开了（{layout.Chests.Count(c => Save.chests.Contains(WorldSave.Key(place, c.Id)))}/{layout.Chests.Count}）");
                Check(layout.Notes.All(n => Save.notes.Contains(WorldSave.Key(place, n.Id))), "字条全读了");
            }
            yield return Showdown(run);
        }

        MazeEnemy Chief() => Noise.All.FirstOrDefault(e => e.Alive && e.Plan.Habit == EnemyHabit.Boss);

        // 够得着的信标、宝箱、字条。
        IEnumerator Gather(MazeRun run, Layout layout, bool full)
        {
            var given = new HashSet<Interactable>();
            for (var i = 0; i < 40; i++)
            {
                int Tier(MazeChest c) => layout.Chests.First(x => x.Pos == c.At).Tier;
                bool Wants(Interactable t) => t switch
                {
                    MazeBeacon b => !Save.Lit(run.Place, b.Id),
                    MazeChest c => c.Available && (full || !opened.Contains(run.Place + Tier(c))),
                    MazeNote n => !Save.notes.Contains(NoteKey(run, layout, n)) && (full || Save.notes.Count(k => k.StartsWith(run.Place, StringComparison.Ordinal)) < 2),
                    _ => false,
                };
                var next = World.Things.Where(t => !given.Contains(t) && Wants(t)).Select(t => (It: t, Way: Way(Me, t.At))).Where(x => x.Way != null).OrderBy(x => Length(x.Way)).FirstOrDefault();
                if (next.It == null) yield break;
                given.Add(next.It);
                switch (next.It)
                {
                    case MazeBeacon b: yield return Light(run, b); break;
                    case MazeChest c: yield return Loot(run, c, Tier(c)); break;
                    case MazeNote n: yield return Read(run, layout, n); break;
                }
            }
        }

        static string NoteKey(MazeRun run, Layout layout, MazeNote n) => WorldSave.Key(run.Place, layout.Notes.OrderBy(x => (x.Pos - n.At).sqrMagnitude).First().Id);

        readonly HashSet<string> opened = new HashSet<string>();
        readonly HashSet<string> seen = new HashSet<string>();

        bool First(string what) => seen.Add(what);

        IEnumerator Light(MazeRun run, MazeBeacon b)
        {
            yield return Walk(b.At, 2.2f);
            yield return Wait(0.45f);
            var first = First("beacon " + run.Place);
            if (first) yield return Shot("beacon");
            Check(Save.Lit(run.Place, b.Id), $"走近信标 {b.Id} 就亮了");
            if (!first) yield break;
            yield return Wait(1f);
            yield return Use(b, "信标");
            yield return Options();
            yield return Shot("beacon-menu");
            yield return Pick(Texts().Count - 1);
            yield return Free();
        }

        IEnumerator Loot(MazeRun run, MazeChest c, int tier)
        {
            yield return Use(c, $"{tier} 档宝箱");
            var first = opened.Add(run.Place + tier);
            if (first)
                foreach (var at in tier == 1 ? new[] { 0.7f, 0.5f, 0.5f } : tier == 2 ? new[] { 0.7f, 0.8f, 0.8f } : new[] { 0.9f, 1.1f, 0.5f, 1.2f })
                {
                    yield return Wait(at);
                    yield return Shot($"chest{tier}");
                }
            yield return Until(() => !World.Busy || game.InBattle, 15f, "开箱演完");
            yield return Free();
            Check(!c.Available, $"{tier} 档宝箱开了");
            if (first) yield return Shot($"chest{tier}-after");
        }

        IEnumerator Read(MazeRun run, Layout layout, MazeNote n)
        {
            var note = layout.Notes.OrderBy(x => (x.Pos - n.At).sqrMagnitude).First();
            var first = First("note " + run.Place);
            yield return Walk(n.At, 2.4f);
            if (first)
            {
                yield return Wait(0.3f);
                yield return Shot("note-there");
            }
            yield return Use(n, "字条 " + note.Id);
            yield return Until(() => game.ModalOpen, 4f, "字条打开");
            yield return Wait(0.5f);
            if (first) yield return Shot("note");
            yield return Press(Key.Enter);
            yield return Until(() => !game.ModalOpen, 3f, "字条收起来");
            yield return Free();
        }

        IEnumerator Flip(MazeRun run, Layout layout, Switch s)
        {
            var before = Edges().Where(e => run.Passable(e.A, e.B)).ToHashSet();
            if (s.Kind == "plate") yield return Walk(s.Pos, 0.3f, false, () => run.Moving);
            else
            {
                var device = World.Things.OfType<MazeDevice>().FirstOrDefault(d => d.Def == s);
                if (!Check(device != null, $"机关 {s.Id} 登记了")) yield break;
                foreach (var note in layout.Notes.Where(n => s.Clues.Contains(n.Id) && !Save.notes.Contains(WorldSave.Key(run.Place, n.Id))).ToList())
                {
                    var it = World.Things.OfType<MazeNote>().OrderBy(n => (n.At - note.Pos).sqrMagnitude).First();
                    if (Way(Me, it.At) == null) Fail($"{s.Id} 的线索 {note.Id} 走不到");
                    else yield return Read(run, layout, it);
                }
                yield return Walk(device.At, 3f);
                if (First(s.Kind + run.Place))
                {
                    yield return Wait(0.3f);
                    yield return Shot(s.Kind);
                }
                yield return Use(device, "机关 " + s.Id);
                if (s.Kind == "terminal") yield return Solve(run, s);
            }
            yield return Until(() => run.Moving, 5f, $"{s.Id} 的门动起来");
            yield return Until(() => s.Opens.Any(o => World.Assets.Mover(o)?.Open > 0.45f), 6f, "门开到一半");
            yield return Shot("gate-" + s.Id);
            yield return Until(() => !run.Moving, 12f, "开门演完");
            yield return Free();
            Check(run.IsOn(s.Id), $"{s.Id} 扳过了");
            Check(s.Opens.All(o => World.Assets.Mover(o)?.Open > 0.99f), $"{string.Join("、", s.Opens)} 全开");
            // 说走得通的路真的没东西挡着，说堵上的真的过不去。
            foreach (var e in Edges().Where(e => run.Passable(e.A, e.B) != before.Contains(e)).ToList())
            {
                var (a, b) = (World.Walk.Nodes[e.A], World.Walk.Nodes[e.B]);
                var open = run.Passable(e.A, e.B);
                Check(Unblocked(a, b) == open, $"{a} 到 {b} {(open ? "通了" : "堵上了")}");
            }

            // 坡道也算：只看胸口的高度上有没有东西。
            bool Unblocked(Vector3 a, Vector3 b)
            {
                var way = b - a;
                return !Physics.SphereCast(a + Vector3.up * 0.95f, 0.2f, way.normalized, out _, way.magnitude, Solid, QueryTriggerInteraction.Ignore)
                    && !Physics.SphereCast(b + Vector3.up * 0.95f, 0.2f, -way.normalized, out _, way.magnitude, Solid, QueryTriggerInteraction.Ignore);
            }
        }

        IEnumerable<(int A, int B)> Edges()
        {
            var net = World.Walk;
            for (var a = 0; a < net.Nodes.Count; a++)
                foreach (var (b, _) in net.Links[a])
                    if (b > a) yield return (a, b);
        }

        IEnumerator Solve(MazeRun run, Switch s)
        {
            yield return Until(() => game.ModalOpen, 5f, "终端的页面");
            yield return Wait(0.6f);
            yield return Shot("terminal-page");
            switch (run.Place)
            {
                case "maze_cloud":
                    yield return Press(Key.Enter);
                    yield return Wait(1.3f);
                    yield return Shot("terminal-bot");
                    yield return Press(Key.DownArrow);
                    yield return Press(Key.Enter);
                    yield return Wait(1.2f);
                    yield return Press(Key.DownArrow);
                    yield return Press(Key.Enter);
                    yield return Wait(1.1f);
                    yield return Shot("terminal-print");
                    yield return Wait(1.05f);
                    yield return Shot("terminal-stamp");
                    break;
                case "maze_library":
                    Check(run.CluesOf(s).Count == s.Clues.Length, $"{s.Clues.Length} 张线索都抄在柜门上了");
                    var (card, right) = (0, Array.IndexOf(s.Options, s.Answer));
                    if (right == 0)
                    {
                        yield return Press(Key.RightArrow);
                        card = 1;
                    }
                    yield return Press(Key.Enter);
                    yield return Wait(0.35f);
                    yield return Shot("terminal-wrong");
                    for (; card != right; card = (card + 1) % s.Options.Length) yield return Press(Key.RightArrow);
                    yield return Wait(1.2f);
                    yield return Shot("terminal-set");
                    yield return Press(Key.Enter);
                    yield return Wait(0.6f);
                    yield return Shot("terminal-open");
                    break;
                default:
                    yield return Press(Key.RightArrow);
                    yield return Press(Key.Enter);
                    yield return Wait(0.35f);
                    yield return Shot("terminal-denied");
                    yield return Press(Key.LeftArrow);
                    yield return Press(Key.Enter);
                    yield return Wait(0.9f);
                    yield return Shot("terminal-99");
                    break;
            }
            yield return Until(() => !game.ModalOpen, 8f, "办成了，页面自己关上");
        }

        IEnumerator Showdown(MazeRun run)
        {
            var boss = Chief();
            if (!Check(boss != null, "头目在厅里")) yield break;
            Grade(24);
            yield return Walk(boss.Position, 11f);
            yield return Face(boss.Position);
            yield return Wait(1.2f);
            yield return Shot("hall");
            yield return Walk(boss.Position, 1f, false, () => World.Nearest == boss);
            yield return Wait(0.5f);
            yield return Shot("boss");
            if (!Check(World.Nearest == boss, "够得着头目")) yield break;
            yield return Press(Key.F);
            yield return Wait(1.6f);
            yield return Shot("boss-tell");
            yield return Options();
            yield return Shot("boss-ask");
            yield return Pick(0);
            yield return Wait(0.3f);
            yield return Shot("boss-strike");
            yield return Until(() => game.InBattle, 6f, "头目战开始");
            yield return Fight(true);
            var record = game.Battle.Records.LastOrDefault();
            Check(record != null && record.Outcome == "胜利", $"打赢了头目（{record?.Outcome}，{record?.Turns} 回合）");
            yield return Until(() => !game.Transitions.Busy && !game.InBattle, 10f, "回到迷宫");
            yield return Shot("fall");
            yield return Wait(0.5f);
            yield return Shot("fall");
            yield return Wait(1f);
            yield return Shot("quiet");
            yield return Free();
            Check(run.BossDown, "头目不在了");
            Check(Noise.All.Count == 0, "别的噪声体也散了");
            Grade(40);
            var door = World.Things.OfType<MazeDoor>().FirstOrDefault();
            if (!Check(door != null && door.Available, "没有把手的门亮了")) yield break;
            yield return Walk(door.At, 4.5f);
            yield return Face(door.At);
            yield return Wait(0.8f);
            yield return Shot("white-door");
            yield return Use(door, "没有把手的门");
            yield return Wait(1.6f);
            yield return Shot("door-text");
            yield return Options();
            yield return Shot("door-ask");
            var before = World.Place.Id;
            yield return Pick(0);
            yield return Until(() => World.Place.Id != before && World.Exploring, 60f, "离开潜空间");
            yield return Wait(1.5f);
            yield return Shot("out");
            Check(MazeRun.Current == null, "出来以后 MazeRun 没了");
            Check(World.Companion == null, $"DeepSeek 没跟到外面来（{World.Companion?.Id}）");
        }

        // ------------------------------------------------------------------ 发现、偷袭、先制、会合

        IEnumerator Foes()
        {
            yield return Enter("maze_recycle");
            var run = MazeRun.Current;
            if (run == null) yield break;
            Noise.Calm(1f);
            var patrol = Noise.All.Where(e => e.Plan.Habit == EnemyHabit.Patrol && e.Plan.Route.Length > 1).OrderBy(e => (e.Position - Me).sqrMagnitude).ToList();
            Note("种类：" + string.Join("、", Noise.All.GroupBy(e => e.Plan.Kind).Select(g => $"{g.Key}×{g.Count()}")) + "；习惯：" + string.Join("、", Noise.All.GroupBy(e => e.Plan.Habit).Select(g => $"{g.Key}×{g.Count()}")));

            // 从背后靠近：看它的视野，先制。
            var prey = patrol.FirstOrDefault(e => Behind(e, 6f, out _));
            if (Check(prey != null, "找得到一只背后有地方站的"))
            {
                Behind(prey, 6f, out var spot);
                Put(spot, prey.Position);
                yield return Wait(1.2f);
                yield return Shot("behind");
                for (var t = 0f; t < 25f && World.Nearest != prey && World.Exploring && !prey.Alerted; t += Tick)
                {
                    Steer(prey.Position - prey.Yaw.Forward() * 1.2f - Me, false, 0.38f);
                    yield return null;
                }
                Release();
                Check(!prey.Alerted && World.Nearest == prey, $"从背后慢慢走近没被发现（起疑 {prey.Suspicion:0.00}）");
                yield return Shot("sneak");
                Check(prey.OpeningFor(true) == BattleOpening.Preemptive, "这时候动手是先制");
                yield return Press(Key.F);
                yield return Wait(0.12f);
                yield return Shot("preempt");
                yield return Wait(0.16f);
                yield return Shot("preempt");
                yield return Until(() => game.InBattle, 6f, "先制的战斗开始");
                yield return Fight(true);
                Check(game.Battle.Records.Last().Opening == BattleOpening.Preemptive, "战斗记的是先制");
                yield return Shot("beaten");
                yield return Wait(0.35f);
                yield return Shot("beaten");
                yield return Free();
                Check(!prey.Alive, "打掉的不在了");
            }

            // 站在它前面：问号、感叹号、追上来、偷袭。
            var hunter = patrol.FirstOrDefault(e => e.Alive && InFront(e, 8.2f, out _));
            if (Check(hunter != null, "找得到一只前面有地方站的"))
            {
                yield return Until(() => !Noise.Safe, 6f, "安全时间过去");
                InFront(hunter, 8.2f, out var spot);
                Put(spot, hunter.Position);
                var clock = Now;
                var asked = false;
                while (Now - clock < 8f && !hunter.Alerted && World.Exploring)
                {
                    if (!asked && hunter.Suspicion > 0.35f)
                    {
                        asked = true;
                        yield return Shot("ask");
                    }
                    yield return null;
                }
                Check(hunter.Alerted, $"站在前面 {Now - clock:0.0} 秒被认出来");
                yield return Wait(0.08f);
                yield return Shot("cry");
                yield return Wait(0.6f);
                yield return Shot("chase");
                yield return Until(() => Noise.Fighting || game.InBattle, 12f, "它追上来");
                yield return Wait(0.2f);
                yield return Shot("ambush");
                yield return Until(() => game.InBattle, 6f, "偷袭的战斗开始");
                Note($"会合：场上 {game.Battle.FoeKinds.Count} 只（{string.Join("、", game.Battle.FoeKinds)}）");
                yield return Fight(true);
                Check(game.Battle.Records.Last().Opening == BattleOpening.Ambush, $"战斗记的是被偷袭（{game.Battle.Records.Last().Opening}）");
                yield return Free();
            }

            // 两只一起追：并成一场，最多四只。
            Noise.ReviveAll();
            Noise.Calm(2f);
            var pair = patrol.Where(e => e.Alive).SelectMany(a => patrol.Where(b => b != a && b.Alive).Select(b => (a, b))).OrderBy(p => Vector3.Distance(p.a.Position, p.b.Position)).FirstOrDefault();
            if (pair.a != null && InFront(pair.a, 5f, out var meet))
            {
                yield return Wait(2.4f);
                Put(meet, pair.a.Position);
                pair.a.Alert(Me);
                pair.b.Alert(Me);
                yield return Wait(0.8f);
                yield return Shot("two");
                yield return Until(() => game.InBattle, 25f, "两只追上来的战斗");
                yield return Until(() => game.Battle.FoeKinds.Count > 0, 5f, "战斗摆好");
                var count = game.Battle.FoeKinds.Count;
                Check(count >= 2 && count <= Battles.MaxFoes, $"会合成 {count} 只（{string.Join("、", game.Battle.FoeKinds)}）");
                yield return Fight(true);
                yield return Free();
            }

            // 打盹的、装成礼物盒的。
            var nap = Noise.All.FirstOrDefault(e => e.Alive && e.Plan.Habit == EnemyHabit.Nap);
            if (nap != null && Behind(nap, 3.2f, out var beside))
            {
                Noise.Calm(4f);
                Put(beside, nap.Position);
                yield return Wait(1.4f);
                yield return Shot("nap");
            }
            var box = Noise.All.FirstOrDefault(e => e.Alive && e.Disguised);
            if (box == null)
            {
                var at = layoutNode(run);
                box = Noise.Add(new EnemyPlan { Id = "lab/box", Kind = "phish_lure", Def = Encounters.Find("phish_lure").Def, Route = new[] { at }, Habit = EnemyHabit.Disguise, Level = 9 });
                Note("这座迷宫里没有排到钓鱼型，自己放了一只");
            }
            if (InFront(box, 4.5f, out var gift) || Around(box.Position, 4.5f, out gift))
            {
                Noise.Calm(5f);
                Put(gift, box.Position);
                yield return Wait(1.2f);
                yield return Shot("gift-far");
                yield return Walk(box.Position, 2.4f);
                yield return Wait(0.3f);
                yield return Shot("gift");
                Check(World.Nearest == box, "礼物盒够得着");
                yield return Until(() => !Noise.Safe, 6f, "安全时间过去");
                yield return Press(Key.F);
                yield return Wait(0.15f);
                yield return Shot("gift-spring");
                yield return Wait(0.35f);
                yield return Shot("gift-spring");
                yield return Until(() => game.InBattle, 6f, "礼物盒的战斗");
                yield return Fight(true);
                yield return Free();
            }
            yield return Leave();

            Vector3 layoutNode(MazeRun r) => World.Walk.Nodes.OrderBy(n => Mathf.Abs((n - Me).magnitude - 10f)).First();
        }

        // 在它背后（或前面）几米的地方，要站得下人、中间没有墙。
        bool Behind(MazeEnemy e, float far, out Vector3 at) => Stands(e.Position - e.Yaw.Forward() * far, e.Position, out at);
        bool InFront(MazeEnemy e, float far, out Vector3 at) => Stands(e.Position + e.Yaw.Forward() * far, e.Position, out at);

        bool Around(Vector3 what, float far, out Vector3 at)
        {
            at = what;
            for (var a = 0f; a < 360f; a += 30f) if (Stands(what + a.Forward() * far, what, out at)) return true;
            return false;
        }

        static bool Stands(Vector3 p, Vector3 seen, out Vector3 at)
        {
            at = p;
            if (!Physics.Raycast(p + Vector3.up * 1.2f, Vector3.down, out var floor, 2f, Solid, QueryTriggerInteraction.Ignore) || !WorldPlayer.Fits(floor.point)) return false;
            at = floor.point;
            return !Physics.Linecast(at + Vector3.up * 1.2f, seen + Vector3.up * 1.2f, Solid, QueryTriggerInteraction.Ignore);
        }

        // ------------------------------------------------------------------ 转向闸

        // 回收站的分拣道岔扳过去以后，又从入口重来：桶前的栅门还关着时拉杆够不着，道岔要自己转回去，不然再也走不出入口；栅门开着就留着不动。
        IEnumerator Stuck()
        {
            const string place = "maze_recycle";
            yield return Enter(place);
            var lever = World.Layouts[0].Switches.First(s => MazeRun.Current.TwoWay(s));
            foreach (var gate in new[] { null, "sw_short_plaza" })
            {
                if (gate != null) WorldSave.Mark(Save.switches, WorldSave.Key(place, gate));
                WorldSave.Mark(Save.switches, WorldSave.Key(place, lever.Id));
                yield return Leave();
                yield return Enter(place);
                Check(MazeRun.Current.IsOn(lever.Id) == (gate != null), gate == null ? "栅门没开：道岔自己转回去了" : "栅门开着：道岔留着不动");
                Check(Way(Me, lever.Pos) != null, "从入口走得到拉杆");
                yield return Shot(gate ?? "stuck");
            }
            yield return Leave();
        }

        // ------------------------------------------------------------------ 维护进度、道具、传送、战败

        IEnumerator Late()
        {
            yield return Enter("maze_library");
            var run = MazeRun.Current;
            if (run == null) yield break;
            var first = run.Beacons.OrderBy(b => Length(Way(Me, b.At) ?? new List<Vector3> { Me, Me + Vector3.one * 999f })).First();
            yield return Walk(first.At, 2f);
            yield return Wait(0.5f);
            yield return Free();
            Check(Save.Lit(run.Place, first.Id) && Save.beacon == first.Id, "存档点记到了刚点亮的信标");

            var before = run.Meter;
            yield return Walk(World.Walk.Nodes.OrderBy(n => Mathf.Abs((n - Me).magnitude - 25f)).First(n => Way(Me, n) != null), 1f);
            Check(run.Meter > before, $"走路涨维护进度（{before:0.00}% → {run.Meter:0.00}%）");

            run.Stir(81f - run.Meter);
            yield return Wait(0.8f);
            yield return Shot("late");
            game.State.AddItem("delay_patch", 1);
            game.State.AddItem("mute_mode", 1);
            game.State.AddItem("reconnect", 1);
            yield return Wait(1f);
            foreach (var id in new[] { "delay_patch", "mute_mode", "reconnect" })
            {
                var had = game.State.ItemCount(id);
                var no = MazeRun.Refusal(id);
                var told = MazeRun.Use(id);
                Check(no == null && told != null && game.State.ItemCount(id) == had - 1, $"{id}：{told ?? no}");
                yield return Wait(id == "reconnect" ? 1.6f : 0.2f);
            }
            Check(Mathf.Abs(run.Meter - 71f) < 2f, $"延时补丁退了十个点（{run.Meter:0.0}%）");
            yield return Free();
            Check(Vector3.Distance(Me, first.At) < 4f, $"断线重连回到信标（差 {Vector3.Distance(Me, first.At):0.0} 米）");

            var gone = Noise.All.FirstOrDefault(e => e.Plan.Habit == EnemyHabit.Patrol);
            run.Stir(100f);
            yield return Wait(0.35f);
            yield return Shot("caught");
            yield return Until(() => run.Meter <= 60.5f && World.Exploring, 12f, "被扔回信标");
            yield return Shot("caught-back");
            Check(Vector3.Distance(Me, first.At) < 4f, $"维护满了回到信标（差 {Vector3.Distance(Me, first.At):0.0} 米）");
            Check(game.State.party.All(id => game.State.Member(id).hp == CombatStats.Of(game.State.Member(id)).MaxHp), "体力回满");

            // 输给它们：回到信标，扣钱，不回标题。
            Grade(1);
            foreach (var id in game.State.party) game.State.Member(id).hp = 1;
            game.State.tokens = 10000;
            yield return Until(() => !Noise.Safe, 6f, "安全时间过去");
            if (gone != null && gone.Alive)
            {
                Noise.Engage(gone, false).Forget();
                yield return Until(() => game.InBattle, 8f, "这一场开始");
                yield return Fight(false);
                yield return Until(() => !game.Transitions.Busy, 20f, "输完");
                yield return Wait(2f);
                yield return Shot("lost-fight");
                var outcome = game.Battle.Records.Last().Outcome;
                Note($"战斗结果 {outcome}，InWorld {game.InWorld}，钱 {game.State.tokens}");
                if (outcome == "落败" && !game.InWorld)
                {
                    Fail("在迷宫里打输了被扔回标题：BattleScreen.Defeat 还没有走 BattleDef.OnLost");
                    yield break;
                }
                yield return Free();
                if (outcome == "落败") Check(MazeRun.Current != null && Vector3.Distance(Me, first.At) < 4f, "打输了回到最近的信标");
            }
            Grade(40);
            yield return Leave();
        }

        // ------------------------------------------------------------------ 在信标存档，读回来

        IEnumerator Saves()
        {
            yield return Enter("maze_cloud");
            var run = MazeRun.Current;
            if (run == null) yield break;
            Check(!game.CanSave, "不在信标跟前不能存");
            var layout = World.Layouts[0];
            var chest = World.Things.OfType<MazeChest>().Where(c => c.Available && Way(Me, c.At) != null).OrderBy(c => Length(Way(Me, c.At))).FirstOrDefault();
            if (chest != null) yield return Loot(run, chest, 1);
            var beacon = run.Beacons.Where(b => Way(Me, b.At) != null).OrderBy(b => Length(Way(Me, b.At))).First();
            yield return Walk(beacon.At, 2f);
            yield return Wait(0.6f);
            yield return Free();
            run.Stir(23f);
            yield return Use(beacon, "信标");
            yield return Options();
            yield return Pick(0);
            yield return Until(() => game.ModalOpen, 4f, "存档页打开");
            Check(game.CanSave, "连着信标能存");
            yield return Wait(0.7f);
            yield return Shot("page");
            yield return Press(Key.Enter);
            yield return Wait(1f);
            yield return Press(Key.Escape);
            yield return Until(() => !game.ModalOpen, 4f, "存档页关上");
            yield return Free();
            var slot = SaveSystem.ReadAll().FirstOrDefault(s => s.Data != null && s.Data.InWorld);
            if (!Check(slot != null, "存进去了")) yield break;
            var (meter, chests, at) = (Mathf.FloorToInt(run.Meter), Save.chests.Count, Me);
            var old = World;
            game.LoadGame(SaveSystem.Read(slot.Slot).Data);
            yield return Until(() => World != null && World != old && World.Exploring, 90f, "读档读回迷宫");
            yield return Wait(1f);
            run = MazeRun.Current;
            if (!Check(run != null && run.Place == "maze_cloud", "读回来在迷宫里，MazeRun 接上了")) yield break;
            Check(Mathf.FloorToInt(run.Meter) == meter, $"维护进度接着原来的（{meter}% → {run.Meter:0}%）");
            Check(Save.chests.Count == chests, "开过的宝箱还是开的");
            Check(Vector3.Distance(Me, at) < 1.5f, $"还站在原来的地方（差 {Vector3.Distance(Me, at):0.0} 米）");
            Check(Noise.All.Count(e => e.Alive) > 0, $"噪声体聚回来了（{Noise.All.Count}）");
            yield return Shot("loaded");
            yield return Leave();
            yield return Enter("maze_cloud");
            Check(MazeRun.Current != null && MazeRun.Current.Meter < 2f, $"出去再进来是新的一趟（{MazeRun.Current?.Meter:0.0}%）");
            yield return Shot("again");
            yield return Leave();
        }

        // ------------------------------------------------------------------ 新身体：大世界里

        IEnumerator Bodies()
        {
            yield return Enter("maze_recycle");
            if (MazeRun.Current == null) yield break;
            Noise.Clear();
            Noise.ShowSight = false;
            // 找一块四周六米空的地方。
            var stage = World.Walk.Nodes.OrderByDescending(n => Mathf.Min(6f, Room(n))).ThenBy(n => (n - Me).sqrMagnitude).First();
            Note($"摆在 {stage}，四周空 {Room(stage):0.0} 米");
            foreach (var kind in NoiseBodies.All.Select(k => k.Id).Concat(new[] { "clickbait", "repost", "coldfact" }))
            {
                var boss = NoiseBodies.Of(kind)?.Boss == true;
                var e = Noise.Add(new EnemyPlan { Id = "lab/" + kind, Kind = kind, Def = () => null, Route = new[] { stage }, Yaw = 180f, Habit = EnemyHabit.Boss, Level = 9 });
                Put(stage + new Vector3(-0.6f, 0f, boss ? -5.2f : -3.2f), stage);
                World.Lens.Pitch = 4f;
                yield return Until(() => e.Look != null, 20f, kind + " 的身体读好");
                yield return Wait(1.3f);
                yield return Shot(kind + "-calm");
                e.Look.SetMood(SystemPrompt.Dungeon.NoiseMood.Angry, 3f);
                World.Lens.Yaw += 38f;
                yield return Wait(1f);
                yield return Shot(kind + "-angry");
                Noise.Remove(e);
                yield return null;
            }
            var box = Noise.Add(new EnemyPlan { Id = "lab/box", Kind = "phish_lure", Def = () => null, Route = new[] { stage }, Yaw = 180f, Habit = EnemyHabit.Disguise });
            Put(stage + new Vector3(-0.6f, 0f, -3.4f), stage);
            yield return Wait(1.5f);
            yield return Shot("phish_lure-box");
            Noise.Remove(box);
            Noise.ShowSight = true;
            yield return Leave();
        }

        static float Room(Vector3 at)
        {
            var least = 20f;
            for (var a = 0f; a < 360f; a += 30f)
                least = Mathf.Min(least, Physics.Raycast(at + Vector3.up, a.Forward(), out var wall, 20f, Solid, QueryTriggerInteraction.Ignore) ? wall.distance : 20f);
            return least;
        }

        // ------------------------------------------------------------------ 新身体：战斗里

        IEnumerator Fights()
        {
            yield return Enter("maze_recycle");
            if (MazeRun.Current == null) yield break;
            foreach (var kind in NoiseBodies.All.Select(k => k.Id).Concat(new[] { "clickbait", "repost", "coldfact" }))
            {
                Grade(12);
                var who = Encounters.Find(kind);
                if (!Check(who != null, $"{kind} 有战斗")) continue;
                Begin(who.Def()).Forget();
                yield return Until(() => game.InBattle && Visible(ui.Q(className: "sp-battle__menu")), 20f, kind + " 的第一道指令");
                yield return Wait(0.5f);
                yield return Shot(kind + "-menu");
                // 主角拍一张，看它受击；然后都防御，看它出手。
                var struck = false;
                var strip = 0;
                var begun = Now;
                while (game.InBattle && Now - begun < 40f && strip < 9)
                {
                    if (game.Battle.Aiming)
                    {
                        yield return Shutter();
                        yield return Wait(0.12f);
                        yield return Shot(kind + "-hit");
                        struck = true;
                    }
                    else if (Visible(ui.Q(className: "sp-battle__menu")))
                    {
                        var want = struck ? "防御" : "攻击";
                        for (var i = 0; i < 6 && !Commanding(want); i++) yield return Press(Key.DownArrow);
                        yield return Press(Key.Enter);
                        yield return Wait(0.25f);
                        if (!struck) yield return Press(Key.Enter);
                    }
                    else if (struck && ui.Q<Label>(className: "sp-battle__banner-text")?.text.EndsWith("的回合") == true && !Mine())
                    {
                        yield return Shot($"{kind}-act{strip++}");
                        yield return Wait(0.3f);
                    }
                    else yield return null;
                }
                Grade(60);
                yield return Fight(false);
                yield return Until(() => !game.InBattle && World.Exploring, 20f, kind + " 打完");
            }
            yield return Leave();

            async Awaitable Begin(BattleDef def) => await World.Fight(def, BattleOpening.Normal);

            bool Mine()
            {
                var t = ui.Q<Label>(className: "sp-battle__banner-text").text;
                return t == "我的回合" || t == "DeepSeek 的回合";
            }
        }

        bool Commanding(string label) =>
            ui.Query(className: "sp-command").ToList().Any(c => c.ClassListContains("is-selected") && c.Q<Label>(className: "sp-command__text")?.text.StartsWith(label, StringComparison.Ordinal) == true);

        // ------------------------------------------------------------------ 夜里街上

        IEnumerator Street()
        {
            yield return Go(Places.City, "oldtown:market");
            World.Time.Advance((13 * 60 - World.Time.Minutes + 1440) % 1440);
            yield return Wait(4f);
            var street = World.Root.GetComponentInChildren<StreetNoise>();
            if (!Check(street != null, "城市里挂上了 StreetNoise")) yield break;
            var quiet = Private<IList>(street, "quiet").Cast<object>().Select(o => ((Layout Layout, List<int> Nodes))o).ToList();
            Note("背静的路口：" + string.Join("，", quiet.Select(q => $"{q.Layout.Key} {q.Nodes.Count}")));
            Note("白天：" + Posts(street));
            Check(Noise.All.All(e => e.Plan.Kind == "phish_lure"), "白天只有礼物盒");
            yield return Visit("day");

            World.Time.Advance((22 * 60 + 40 - World.Time.Minutes + 1440) % 1440);
            yield return Go(Places.City, "campus_main:gate");
            yield return Wait(5f);
            Note("夜里：" + Posts(street));
            Check(Noise.All.Count(e => e.Plan.Habit == EnemyHabit.Patrol) >= 3, $"夜里街上有几处（{Noise.All.Count(e => e.Plan.Habit == EnemyHabit.Patrol)}）");
            yield return Visit("night");

            // 打掉一只，今晚不再来。
            var prey = Noise.All.FirstOrDefault(e => e.Alive && e.Plan.Habit == EnemyHabit.Patrol);
            if (prey != null)
            {
                Noise.Engage(prey, true).Forget();
                yield return Until(() => game.InBattle, 8f, "街上的战斗");
                yield return Fight(true);
                yield return Free();
                yield return Go(Places.City, "sakura:center");
                yield return Wait(5f);
                Check(Save.did.Any(d => d.StartsWith("noise:", StringComparison.Ordinal)) && !Noise.All.Any(e => e != prey && e.Plan.Id == prey.Plan.Id), "打掉的今晚不再来");
            }

            IEnumerator Visit(string when)
            {
                var n = 0;
                foreach (var e in Noise.All.Where(e => e.Alive).ToList())
                {
                    if (!Around(e.Position, 11f, out var at) && !Around(e.Position, 6f, out at)) { Fail($"{e.Plan.Id} 周围没地方站"); continue; }
                    Noise.Calm(6f);
                    Put(at, e.Position);
                    yield return Wait(2.6f);
                    yield return Shot($"{when}-{n++}-{e.Plan.Kind}");
                }
            }

            string Posts(StreetNoise s) => string.Join("；", Noise.All.Select(e => $"{e.Plan.Id} {e.Plan.Kind} Lv.{e.Plan.Level} 路线 {e.Plan.Route.Length} 点 @{e.Plan.Route[0]:0}"));
        }

        // ------------------------------------------------------------------ 每帧花多少

        IEnumerator Cost()
        {
            foreach (var place in new[] { "maze_recycle", "maze_library", "maze_cloud" })
            {
                yield return Enter(place);
                if (MazeRun.Current == null) yield break;
                yield return Wait(4f);
                Noise.Calm(60f);
                yield return Measure(place + " 站在入口");
                var middle = Noise.All.Where(e => e.Plan.Habit == EnemyHabit.Patrol).OrderByDescending(e => Noise.All.Count(o => (o.Position - e.Position).sqrMagnitude < 25f * 25f)).First();
                if (Around(middle.Position, 9f, out var at)) Put(at, middle.Position);
                yield return Wait(3f);
                Note($"{Noise.All.Count(e => (e.Position - Me).sqrMagnitude < 46f * 46f)} 只在 46 米内");
                yield return Measure(place + " 噪声体最密的地方");
                yield return Leave();
            }
            yield return Go(Places.City, "campus_main:gate");
            yield return Wait(4f);
            yield return Measure("城市（白天）");
        }

        IEnumerator Measure(string where)
        {
            Application.targetFrameRate = -1;
            yield return Wait(0.5f);
            var frames = new List<float>();
            var till = Now + 3f;
            while (Now < till)
            {
                frames.Add(Time.unscaledDeltaTime * 1000f);
                yield return null;
            }
            Application.targetFrameRate = 60;
            frames.Sort();
            Note($"{where}：每帧中位 {frames[frames.Count / 2]:0.0} 毫秒，95% {frames[(int)(frames.Count * 0.95f)]:0.0}");
            foreach (var part in new Component[] { MazeRun.Current, Noise, World.Root.GetComponentInChildren<StreetNoise>() })
            {
                if (part == null) continue;
                var tick = part.GetType().GetMethod("Update", Any);
                const int times = 240;
                tick.Invoke(part, null);
                GC.Collect();
                var bytes = GC.GetTotalMemory(false);
                var watch = System.Diagnostics.Stopwatch.StartNew();
                for (var i = 0; i < times; i++) tick.Invoke(part, null);
                watch.Stop();
                bytes = GC.GetTotalMemory(false) - bytes;
                Note($"    {part.GetType().Name}.Update {watch.Elapsed.TotalMilliseconds / times:0.000} 毫秒，每次分配 {Mathf.Max(0, bytes) / (float)times:0} 字节");
                yield return null;
            }
        }

        // ------------------------------------------------------------------ 去哪、怎么走

        IEnumerator Go(string place, string spawn)
        {
            World.Go(place, spawn).Forget();
            yield return null;
            yield return null;
            yield return Until(() => World.Place.Id == place && !game.Transitions.Busy, 90f, $"到 {place} {spawn}");
            yield return Free();             // 任务会在落脚的时候自己开一段对话
        }

        IEnumerator Enter(string place)
        {
            yield return Go(place, "");
            yield return null;
            Check(MazeRun.Current != null && MazeRun.Current.Place == place, "进了 " + place);
            yield return Wait(0.6f);
        }

        IEnumerator Leave()
        {
            var place = World.Place.Id;
            if (MazeRun.Current == null) yield break;
            MazeRun.Current.Leave().Forget();
            yield return Until(() => World.Place.Id != place && World.Exploring, 90f, "离开 " + place);
        }

        void Put(Vector3 at, Vector3 look)
        {
            var way = look - at;
            var yaw = Mathf.Atan2(way.x, way.z) * Mathf.Rad2Deg;
            World.Hero.Place(at, yaw);
            World.Lens.Snap(World.Hero, yaw);
            World.Companion?.Join();
        }

        static float Flat(Vector3 v) => new Vector2(v.x, v.z).magnitude;

        static float Length(List<Vector3> way)
        {
            var l = 0f;
            for (var i = 1; i < way.Count; i++) l += Vector3.Distance(way[i - 1], way[i]);
            return l;
        }

        // 沿路网走得到的点，绕开关着的闸门；走不到是 null。
        List<Vector3> Way(Vector3 a, Vector3 b)
        {
            var net = World.Walk;
            var run = MazeRun.Current;
            int Door(Vector3 p) // 直着走得到的最近的节点
            {
                var best = -1;
                var near = 14f;
                for (var i = 0; i < net.Nodes.Count; i++)
                {
                    var d = Vector3.Distance(net.Nodes[i], p);
                    if (d >= near || Physics.Linecast(p + Vector3.up * 0.8f, net.Nodes[i] + Vector3.up * 0.8f, Solid, QueryTriggerInteraction.Ignore)) continue;
                    (near, best) = (d, i);
                }
                return best >= 0 ? best : net.Near(p);
            }
            int from = Door(a), to = Door(b);
            if (from < 0 || to < 0) return null;
            var cost = new Dictionary<int, float> { [from] = 0f };
            var back = new Dictionary<int, int>();
            var open = new List<int> { from };
            var done = new HashSet<int>();
            while (open.Count > 0)
            {
                var n = open[0];
                foreach (var o in open) if (cost[o] < cost[n]) n = o;
                open.Remove(n);
                if (n == to) break;
                if (!done.Add(n)) continue;
                foreach (var (next, _) in net.Links[n])
                {
                    if (done.Contains(next) || run != null && !run.Passable(n, next)) continue;
                    var c = cost[n] + Vector3.Distance(net.Nodes[n], net.Nodes[next]);
                    if (cost.TryGetValue(next, out var had) && had <= c) continue;
                    cost[next] = c;
                    back[next] = n;
                    if (!open.Contains(next)) open.Add(next);
                }
            }
            if (from != to && !back.ContainsKey(to)) return null;
            var path = new List<Vector3> { b };
            for (var n = to; ; n = back[n])
            {
                path.Add(net.Nodes[n]);
                if (n == from) break;
            }
            path.Reverse();
            return path;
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

        // 推着左摇杆走到 to；路上打起来、弹出东西就先办完再接着走。
        IEnumerator Walk(Vector3 to, float near, bool sprint = false, Func<bool> stop = null)
        {
            var path = Way(Me, to);
            var step = 0;
            var (begun, stuck, last) = (Now, 0f, Me);
            var tries = 0;
            while (Now - begun < 150f)
            {
                if (stop != null && stop()) break;
                if (!World.Exploring)
                {
                    Release();
                    var paused = Now;
                    yield return Free();
                    begun += Now - paused;
                    path = Way(Me, to);
                    step = 0;
                    last = Me;
                    continue;
                }
                var left = to - Me;
                if (Flat(left) < near && Mathf.Abs(left.y) < 1.6f) break;
                if (path == null)
                {
                    Release();
                    Fail($"没有路走到 {to}");
                    yield return Shot("no-way");
                    yield break;
                }
                while (step < path.Count - 1 && (Flat(path[step] - Me) < 0.9f || Straight(Me, path[step + 1]))) step++;
                Steer(path[Mathf.Min(step, path.Count - 1)] - Me, sprint);
                yield return null;
                stuck = Vector3.Distance(Me, last) < 0.6f * Tick ? stuck + Tick : 0f;
                last = Me;
                if (stuck < 1.2f) continue;
                // 顶住了：往旁边让一步，重新算路。
                stuck = 0f;
                if (++tries > 6)
                {
                    Release();
                    var ahead = path[Mathf.Min(step, path.Count - 1)] - Me;
                    ahead.y = 0f;
                    var walls = Physics.OverlapCapsule(Me + Vector3.up * 0.5f, Me + Vector3.up * 1.2f + ahead.normalized * 0.4f, 0.4f, Solid, QueryTriggerInteraction.Ignore)
                        .Select(c => $"{c.name} {c.bounds.min:0.0}~{c.bounds.max:0.0}");
                    Fail($"走到 {Me} 卡住了，要去 {to}，下一步 {path[Mathf.Min(step, path.Count - 1)]}，挨着 {string.Join("；", walls)}");
                    yield return Shot("stuck");
                    yield break;
                }
                var aside = Quaternion.Euler(0f, tries % 2 == 0 ? 80f : -80f, 0f) * (path[Mathf.Min(step, path.Count - 1)] - Me);
                for (var t = 0f; t < 0.5f && World.Exploring; t += Tick)
                {
                    Steer(aside, false);
                    yield return null;
                }
                path = Way(Me, to);
                step = 0;
            }
            Release();
            yield return null;
        }

        // 左摇杆朝世界里的这个方向推；镜头跟着慢慢转过去。
        void Steer(Vector3 toward, bool sprint, float push = 1f)
        {
            toward.y = 0f;
            if (toward.sqrMagnitude < 1e-4f) return;
            toward.Normalize();
            var yaw = World.Lens.Yaw * Mathf.Deg2Rad;
            var stick = new Vector2(toward.x * Mathf.Cos(yaw) - toward.z * Mathf.Sin(yaw), toward.x * Mathf.Sin(yaw) + toward.z * Mathf.Cos(yaw)) * push;
            var off = Mathf.DeltaAngle(World.Lens.Yaw, Mathf.Atan2(toward.x, toward.z) * Mathf.Rad2Deg);
            var turn = Mathf.Abs(off) < 14f ? 0f : Mathf.Clamp(off / 70f, -1f, 1f);
            InputSystem.QueueStateEvent(pad, new GamepadState { leftStick = stick, rightStick = new Vector2(turn, 0f), rightTrigger = sprint ? 1f : 0f });
        }

        void Release() => InputSystem.QueueStateEvent(pad, new GamepadState());

        // 原地转过去看着它，镜头也转过去。
        IEnumerator Face(Vector3 at)
        {
            var way = at - Me;
            var yaw = Mathf.Atan2(way.x, way.z) * Mathf.Rad2Deg;
            World.Hero.Face(at);
            for (var t = 0f; t < 1.2f && Mathf.Abs(Mathf.DeltaAngle(World.Lens.Yaw, yaw)) > 4f; t += Tick)
            {
                World.Lens.Yaw = Mathf.MoveTowardsAngle(World.Lens.Yaw, yaw, 240f * Tick);
                yield return null;
            }
        }

        // 走到跟前，等提示落在它身上，按下去。旁边有噪声体够得着时先把它打掉。
        IEnumerator Use(Interactable it, string what)
        {
            for (var tries = 0; tries < 8; tries++)
            {
                yield return Walk(it.At, Mathf.Clamp(it.Radius * 0.65f, 0.9f, 1.5f), false, () => World.Nearest == it && Flat(it.At - Me) < it.Radius * 0.8f);
                yield return Free();
                if (!World.Things.Contains(it) || !it.Available)
                {
                    Fail($"{what} 走到跟前已经不能用了");
                    yield break;
                }
                yield return Face(it.At);
                yield return Wait(0.12f);
                if (World.Nearest == it)
                {
                    yield return Press(Key.F);
                    yield break;
                }
                if (World.Nearest is MazeEnemy)
                {
                    yield return Press(Key.F);
                    yield return Wait(0.3f);
                    yield return Free();
                }
            }
            Fail($"{what} 够不着（跟前是 {World.Nearest?.Verb} {World.Nearest?.Label}，离它 {Flat(it.At - Me):0.0} 米）");
            yield return Shot("cannot-reach");
        }

        // ------------------------------------------------------------------ 打仗、对话、选项

        // 有别的事在演就先办完，能走动了才返回。
        IEnumerator Free()
        {
            var till = Now + 260f;
            while (!World.Exploring)
            {
                if (Now > till)
                {
                    Fail($"卡住了：Busy {World.Busy} Talking {World.Talking} Modal {game.ModalOpen} Battle {game.InBattle} Free {World.Hero.Free} Held {World.Lens.Held}");
                    yield return Shot("jammed");
                    yield break;
                }
                if (game.InBattle) yield return Fight(fights < 3);
                else if (World.Talking) yield return Press(Key.Enter);
                else yield return null;
            }
        }

        // 一场战斗自动打完：指令都用第一个，拍照对准了就按快门。pictured：第一道指令出来时拍一张。
        IEnumerator Fight(bool pictured)
        {
            fights++;
            var begun = Now;
            while (game.InBattle && Now - begun < 280f)
            {
                if (game.Battle.Aiming) yield return Shutter();
                else
                {
                    if (pictured && Visible(ui.Q(className: "sp-battle__menu")))
                    {
                        pictured = false;
                        yield return Wait(0.45f);
                        yield return Shot("battle-" + string.Join("+", game.Battle.FoeKinds.Distinct()));
                    }
                    yield return Press(Key.Enter);
                    yield return Wait(0.1f);
                }
            }
            if (game.InBattle) Fail("这一场打了五分钟还没完");
        }

        IEnumerator Shutter()
        {
            var t0 = Now;
            while (game.Battle.Aiming && !game.Battle.ShutterOpen && Now - t0 < 3f) yield return null;
            if (game.Battle.ShutterOpen) yield return Press(Key.Enter);
            while (game.Battle.Aiming && Now - t0 < 4f) yield return null;
        }

        List<string> Texts() => game.City.Root.Query(null, "sp-wtalk__option").ToList().Where(Visible).Select(o => string.Join("", o.Query<Label>().ToList().Select(l => l.text))).ToList();

        // 把话按完，等选项出来。
        IEnumerator Options()
        {
            var till = Now + 12f;
            while (Texts().Count == 0 && Now < till)
            {
                if (World.Talking) yield return Press(Key.Enter);
                else yield return null;
                yield return Wait(0.2f);
            }
            Check(Texts().Count > 0, "选项出来了：" + string.Join(" / ", Texts()));
            yield return Wait(0.5f);
        }

        IEnumerator Pick(int index)
        {
            if (index < 0)
            {
                Fail("没有这个选项");
                index = Mathf.Max(0, Texts().Count - 1);
            }
            for (var i = 0; i < index; i++) yield return Press(Key.DownArrow);
            yield return Press(Key.Enter);
            yield return Wait(0.15f);
        }

        static bool Visible(VisualElement e)
        {
            if (e == null || e.panel == null) return false;
            for (var p = e; p != null; p = p.hierarchy.parent)
                if (p.resolvedStyle.display == DisplayStyle.None || p.resolvedStyle.visibility == Visibility.Hidden || p.resolvedStyle.opacity < 0.05f) return false;
            return true;
        }

        // ------------------------------------------------------------------ 输入、等、记

        IEnumerator Press(Key key)
        {
            InputSystem.QueueStateEvent(kb, new KeyboardState(key));
            yield return null;
            yield return null;
            InputSystem.QueueStateEvent(kb, new KeyboardState());
            yield return null;
            yield return Wait(0.07f);
        }

        IEnumerator Clear()
        {
            InputSystem.QueueStateEvent(kb, new KeyboardState());
            Release();
            for (var i = 0; i < 8 && game.ModalOpen; i++) yield return Press(Key.Escape);
            if (World != null && MazeRun.Current != null)
            {
                yield return Free();
                yield return Leave();
            }
        }

        IEnumerator Wait(float seconds)
        {
            var till = Now + seconds;
            while (Now < till) yield return null;
        }

        IEnumerator Until(Func<bool> done, float seconds, string what)
        {
            var till = Now + seconds;
            while (!done())
            {
                if (Now > till)
                {
                    Fail($"等了 {seconds:0} 秒没等到：{what}");
                    yield return Shot("timeout");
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

        void Note(string text)
        {
            var line = $"[{group} {Now:0}] {text}";
            report.AppendLine(line);
            Debug.Log("MazeLab " + line);
        }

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
            if (logged.Add(message)) Note($"！{type}：{message}\n{string.Join("\n", stack.Split('\n').Take(5))}");
        }

        IEnumerator Shot(string name)
        {
            yield return new WaitForEndOfFrame();
            if ((game.Frame.worldBound.center - ui.worldBound.center).magnitude > 40f && First("frame")) Fail($"整个界面跑偏了：{game.Frame.worldBound}，屏幕是 {ui.worldBound}");
            var tex = ScreenCapture.CaptureScreenshotAsTexture();
            File.WriteAllBytes(Path.Combine(outDir, $"{group}-{++shots:000}-{name}.jpg"), tex.EncodeToJPG(90));
            Destroy(tex);
        }
    }

    static class MazeLabMath
    {
        public static Vector3 Forward(this float yaw) => Quaternion.Euler(0f, yaw, 0f) * Vector3.forward;
    }
}
#endif
