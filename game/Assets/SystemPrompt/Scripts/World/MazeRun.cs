using System;
using System.Collections.Generic;
using System.Linq;
using SystemPrompt.Battle;
using SystemPrompt.Dungeon;
using SystemPrompt.UI;
using UnityEngine;
using UnityEngine.UIElements;

namespace SystemPrompt.World
{
    // 在一座潜空间迷宫里的全部流程：维护进度、信标、机关和闸门、宝箱、字条、噪声体、头目厅。挂在 world.Root 下，场所清掉它也没了。
    //   MazeRun.Watch(world)               大世界造好以后调一次，进出迷宫它自己管
    //   MazeRun.Current                    正在的这一座，不在迷宫里是 null；Meter、BossDown、Leave()、Changed
    //   MazeRun.Refusal(id) / Use(id)      背包里用潜空间道具：静音模式、断线重连、延时补丁
    // 规则沿用旧的缓存海（UI/Dungeon/DungeonScreen.cs）：走路、打架、转机关都涨维护进度，80% 提醒一次，100% 被扔回最后点亮的信标，
    // 退回 60%，打倒的噪声体又聚起来；宝箱和机关不变。新迷宫大得多，所以走路按全部路加起来的长度算、打架按噪声体的多少算：
    // 每条路走一遍约六成半，把噪声体全打掉四成。直奔头目用不着赶；样样都要拿，中间会被扔回去一次。宝箱、机关、字条、信标存在 WorldSave 里，噪声体每次进来都重新聚起来。
    [DefaultExecutionOrder(55)]
    public sealed class MazeRun : MonoBehaviour
    {
        const float WalkShare = 65f, FightShare = 40f, Warning = 80f, Fallback = 60f;
        const float SafeAfter = 3f, QuietFor = 60f;
        const string In = "in", Down = "down", MeterKey = "meter", Beaten = "boss";
        const int Solid = 1 << OpenWorld.WorldLayer;

        public static MazeRun Current { get; private set; }

        public OpenWorld World { get; private set; }
        public string Place { get; private set; }
        public float Meter { get; private set; }                  // 维护进度 0–100
        public bool BossDown { get; private set; }                // 头目不在了：打赢过，也没有任务还要打它
        public bool Moving { get; private set; }                  // 正在演开门，这时候不能再扳
        public event Action Changed;                              // 进度、宝箱、字条、近路有变化

        internal MazeTheme Theme { get; private set; }
        internal bool Bright => Place != "maze_cloud";            // 暗的迷宫用亮的颜色，云端回廊的白地上用深的
        internal int NoteCount => layout.Notes.Count;
        internal readonly List<MazeBeacon> Beacons = new List<MazeBeacon>();

        Layout layout;
        WorldSave save;
        MazeEnemies noise;
        MazeHud hud;
        MazeEnemy boss;
        MazeDoor door;
        readonly List<MazeChest> chests = new List<MazeChest>();
        readonly List<MazeNote> notes = new List<MazeNote>();
        readonly List<MazeDevice> devices = new List<MazeDevice>();
        readonly List<MazePlate> plates = new List<MazePlate>();
        readonly List<MazeTrail> trails = new List<MazeTrail>();
        readonly Dictionary<string, Gate> gates = new Dictionary<string, Gate>();

        float perMetre, perFight;
        Vector3 stood;
        string zone = "";
        float nextZone;
        readonly HashSet<string> named = new HashSet<string>();
        bool warned, catching, over;

        // ---------------------------------------------------------------- 进出

        static readonly HashSet<OpenWorld> watched = new HashSet<OpenWorld>();

        public static void Watch(OpenWorld world)
        {
            watched.RemoveWhere(w => w == null || w.Gone);
            if (!watched.Add(world)) return;
            world.PlaceChanged += _ => Arrive(world);
            Arrive(world);
        }

        static void Arrive(OpenWorld world)
        {
            if (world.Gone || world.Place == null) return;
            var inside = world.Place.Kind == PlaceKind.Maze;
            // 离开以后再进来算新的一趟；读档读在迷宫里接着原来的那趟。
            foreach (var c in world.Save.counters)
                if (c.id.EndsWith("/" + In, StringComparison.Ordinal) && !(inside && c.id == WorldSave.Key(world.Place.Id, In))) c.value = 0;
            if (inside && world.Root.Find("MazeRun") == null) Parts.Node("MazeRun", world.Root).gameObject.AddComponent<MazeRun>().Begin(world);
            if (world.Place.Kind == PlaceKind.City) StreetNoise.Watch(world);
            Outfits.Change(world).Forget();
        }

        void Begin(OpenWorld to)
        {
            World = to;
            Current = this;
            Place = to.Place.Id;
            Theme = MazeTheme.Of(Place);
            save = to.Save;
            layout = to.Layouts[0];
            noise = MazeEnemies.On(to);
            MazeShapes.Expose(to);

            var fresh = save.Count(Key(In)) == 0;
            if (fresh)
            {
                save.SetCount(Key(In), 1);
                save.SetCount(Key(MeterKey), 0);
                save.SetCount(Key(Down), 0);
                WifiBeacon.Heal(to.Game.State);
            }
            Meter = save.Count(Key(MeterKey));
            warned = Meter >= Warning;

            Clear();
            Rig();
            if (fresh) Unjam();
            Furnish();
            // 头目这一趟已经倒了（打完存的档）：潜层是空的，不再聚起来。
            over = save.Count(Key(Down)) > 0;
            if (!over) Haunt();
            SetBoss();

            hud = new MazeHud(this);
            noise.Beaten += OnBeaten;
            Quests.Of(to.Game).Changed += OnQuest;
            stood = to.Hero.Position;
            zone = ZoneAt(stood);
            named.Add(zone);
            if (WorldSave.Mark(save.once, "maze_hint")) Explain().Forget();
        }

        void OnDestroy()
        {
            if (Current == this) Current = null;
            hud?.Dispose();
            if (noise != null) noise.Beaten -= OnBeaten;
            if (World == null) return;
            Quests.Of(World.Game).Changed -= OnQuest;
            foreach (var d in devices) d.Dispose();
            foreach (var p in plates) p.Dispose();
            foreach (var c in chests) c.Dispose();
            foreach (var n in notes) n.Dispose();
            foreach (var b in Beacons) b.Dispose();
            foreach (var t in trails) t.Dispose();
            door?.Dispose();
        }

        string Key(string id) => WorldSave.Key(Place, id);

        // 头一回进迷宫，规矩说两句。
        async Awaitable Explain()
        {
            await Anim.Wait(3.5f, () => this == null);
            foreach (var text in new[] { "维护进度走到 100%，会被扔回最后点亮的信标", "从噪声体背后先动手，它来不及反应" })
            {
                while (this != null && (World.Talking || World.Game.ModalOpen || World.Game.InBattle)) await Awaitable.NextFrameAsync();
                if (this == null) return;
                World.Game.Notice(text);
                await Anim.Wait(4f, () => this == null);
            }
        }

        // 门和「没有把手的门」布局里也有，OpenWorld 按普通的门和「看一看」登记了：换成迷宫自己的。
        void Clear()
        {
            foreach (var t in World.Things.Where(t => t is DoorWay || t is LookSpot && layout.Spots.Exists(s => s.Id == "sealed_door" && s.Pos == t.At)).ToList()) World.Remove(t);
        }

        // 离开潜空间：回到进来的地方。
        public async Awaitable Leave()
        {
            if (Place == Relay.Maze) await World.Go(Places.City, Relay.Gate);
            else await World.Go(Bed.Home, "bed");
        }

        // ---------------------------------------------------------------- 摆东西

        void Furnish()
        {
            foreach (var d in layout.Doors) World.Add(new MazeExit(this, d));
            foreach (var (id, pos) in layout.Beacons)
            {
                var b = new MazeBeacon(this, id, pos);
                Beacons.Add(b);
                World.Add(b);
            }
            var seen = new int[4];
            foreach (var c in layout.Chests)
            {
                var chest = new MazeChest(this, c, seen[Mathf.Clamp(c.Tier, 1, 3)]++);
                chests.Add(chest);
                World.Add(chest);
            }
            for (var i = 0; i < layout.Notes.Count; i++)
            {
                var note = new MazeNote(this, layout.Notes[i], i);
                notes.Add(note);
                World.Add(note);
            }
            var white = layout.Spots.Find(s => s.Id == "sealed_door");
            if (white == null) Debug.LogError($"{Place} 的布局里没有「没有把手的门」（spot sealed_door）");
            else World.Add(door = new MazeDoor(this, white));
        }

        // 噪声体：哪几种、几级由 Encounters 按区排好，这里只定它们怎么待着。
        void Haunt()
        {
            var inZone = new Dictionary<int, int>();
            var plans = new List<EnemyPlan>();
            foreach (var e in layout.Enemies)
            {
                inZone.TryGetValue(e.Zone, out var number);
                inZone[e.Zone] = number + 1;
                var route = e.Route.Where(n => n >= 0 && n < layout.Nodes.Count).Select(n => layout.Nodes[n]).ToArray();
                var who = Encounters.Roam(Place, e.Zone, number);
                if (who == null || route.Length == 0)
                {
                    if (route.Length == 0) Debug.LogError($"{Place} 的噪声体 {e.Id} 没有路线");
                    continue;
                }
                // 钓鱼型装成礼物盒等在路边；每五只有一只在打盹。
                var habit = who.Lead == "phish_lure" ? EnemyHabit.Disguise : plans.Count % 5 == 3 ? EnemyHabit.Nap : EnemyHabit.Patrol;
                var facing = route.Length > 1 ? route[1] - route[0] : Vector3.back;
                plans.Add(new EnemyPlan
                {
                    Id = $"{Place}/{e.Id}", Kind = who.Lead, Level = who.Level, Def = who.Def, Habit = habit,
                    Route = habit == EnemyHabit.Patrol ? route : new[] { MazeEnemies.Aside(route[0], facing) },
                    Loop = route.Length > 2 && route[0] == route[route.Length - 1],
                    Yaw = Mathf.Atan2(facing.x, facing.z) * Mathf.Rad2Deg,
                });
            }
            foreach (var p in plans) noise.Add(p);
            perFight = plans.Count > 0 ? FightShare / plans.Count : 0f;
        }

        // ---------------------------------------------------------------- 机关和闸门

        // 一处由机关管的东西：闸门、书架、云桥、道闸。谁管它，现在开着还是关着。
        sealed class Gate
        {
            public MovingPart Part;
            public readonly List<Switch> By = new List<Switch>();
            public HashSet<(int A, int B)> Shut = new HashSet<(int, int)>(), Open = new HashSet<(int, int)>();   // 关着、开着时路网的哪几段走不过去
            public Vector3 At;              // 它管的那段路，地面上
            public bool Bridge;             // 开了是脚下的路
            public bool Tall;               // 碰撞体比门高，门收进地里它还露着一截：开完就关掉
            public bool Shortcut;           // 近路：不开它也走得通，只是绕
            public float From, To, T = 1f;
            public bool Blocks => Part.Block != null;
            public bool Swaps => Open.Count > 0;    // 开这边就堵那边：转向闸
        }

        // 机关每帧都要问这两样，进来时算好，扳动时改。
        readonly HashSet<string> flipped = new HashSet<string>(), twoWay = new HashSet<string>();

        internal bool IsOn(string id) => flipped.Contains(id);

        // 能来回扳的：转向闸，还有几处机关共管的一座桥。
        internal bool TwoWay(Switch s) => twoWay.Contains(s.Id);

        bool Wants(Gate g)
        {
            var on = false;
            for (var i = 0; i < g.By.Count; i++) on ^= IsOn(g.By[i].Id);
            return on;
        }

        // 现在走不过去的几段，扳动时重算：追人的噪声体、同伴找路时每一步都要问。
        readonly HashSet<(int, int)> closed = new HashSet<(int, int)>();

        void Reclose()
        {
            closed.Clear();
            foreach (var g in gates.Values) closed.UnionWith(Wants(g) ? g.Open : g.Shut);
        }

        // 路网的这一段现在走不走得过去。
        internal bool Passable(int a, int b) => !closed.Contains(Pair(a, b));

        static (int, int) Pair(int a, int b) => a < b ? (a, b) : (b, a);

        void Rig()
        {
            foreach (var s in layout.Switches)
            {
                if (save.switches.Contains(Key(s.Id))) flipped.Add(s.Id);
                foreach (var name in s.Opens)
                {
                    if (!gates.TryGetValue(name, out var g))
                    {
                        var part = World.Assets.Mover(name);
                        if (part == null)
                        {
                            Debug.LogError($"{Place} 的机关 {s.Id} 要开的 {name} 不在布局的 movers 里，开不了");
                            continue;
                        }
                        gates[name] = g = new Gate { Part = part, At = part.At };
                        if (g.Blocks) Measure(g, name);
                    }
                    g.By.Add(s);
                }
            }
            foreach (var g in gates.Values)
                if (g.By.Count > 1 || g.Swaps) foreach (var s in g.By) twoWay.Add(s.Id);
            Reclose();
            World.Walk.Shut = (a, b) => !Passable(a, b);

            // 趁闸门都还关着量路：一共多长，哪几扇只是近路。
            var entry = layout.Spawns.Count > 0 ? layout.Spawns[0].Pos : World.Hero.Position;
            var end = layout.Boss?.Pos ?? entry;
            var length = 0f;
            Flood(entry, g => false, far => length += far);
            perMetre = WalkShare / Mathf.Max(400f, length);
            // 近路：一直不碰它的机关，把别的够得着的机关都扳了，照样走得到头目。不能拿「别的门都开着」来量：有近路绕过去的主路闸门也会算成近路。
            var goal = World.Walk.Near(end);
            bool Spare(Switch skip)
            {
                var on = new HashSet<Switch>();
                while (true)
                {
                    var reach = Flood(entry, x => !(x.Swaps && x.Part.Def.Kind == "turn") && !x.By.Exists(on.Contains));
                    if (reach.Contains(goal)) return true;
                    var more = layout.Switches.Where(s => s != skip && !on.Contains(s) && reach.Contains(World.Walk.Near(s.Pos))).ToList();
                    if (more.Count == 0) return false;
                    on.UnionWith(more);
                }
            }
            var spare = layout.Switches.Where(Spare).ToList();
            foreach (var g in gates.Values.Where(g => g.Blocks && !(g.Swaps && g.Part.Def.Kind == "turn"))) g.Shortcut = g.By.TrueForAll(spare.Contains);
            foreach (var s in layout.Switches)
                if (Place == "maze_library" && s.Kind == "terminal" && Array.IndexOf(s.Options, s.Answer) < 0) Debug.LogError($"{Place} 的目录柜 {s.Id} 没有题目，或者对的那张不在 options 里：打不开");

            foreach (var g in gates.Values)
            {
                g.From = g.To = Wants(g) ? 1f : 0f;
                g.Part.Set(g.To);
                Settle(g);
            }
            foreach (var s in layout.Switches)
            {
                World.Assets.Mover("A_" + s.Id)?.Set(IsOn(s.Id) ? 1f : 0f);
                if (s.Kind == "plate") plates.Add(new MazePlate(this, s));
                else
                {
                    if (s.Kind != "lever" && s.Kind != "terminal") Debug.LogError($"{Place} 的机关 {s.Id} 是没见过的种类「{s.Kind}」，当拉杆用");
                    var d = s.Kind == "terminal" ? (MazeDevice)new MazeTerminal(this, s) : new MazeLever(this, s);
                    devices.Add(d);
                    World.Add(d);
                }
                if (IsOn(s.Id)) Light(s, true);
            }
            foreach (var g in gates.Values.Where(g => g.Blocks && !g.Bridge)) World.Add(new MazeGate(World, g.Part, g.At, g.Shortcut ? Theme.Inside : Theme.Shut));
            Physics.SyncTransforms();
        }

        // 布局只写了怎么动，没写挡着哪儿：关着、开着各摆一次，看碰撞体压在路网的哪几段上。
        void Measure(Gate g, string name)
        {
            var part = g.Part;
            var shut = Cut(part.Block);
            var box = part.Block.bounds;
            var door = box;
            var looks = part.T.GetComponentsInChildren<MeshRenderer>(true);
            for (var i = 0; i < looks.Length; i++)
                if (i == 0) door = looks[i].bounds;
                else door.Encapsulate(looks[i].bounds);

            part.Set(1f);
            Physics.SyncTransforms();
            var open = Cut(part.Block);
            var moved = part.Block.bounds;
            door.center += moved.center - box.center;
            var under = shut.Count > 0 ? new List<(int, int)>() : Edges(moved, 0.4f, -0.1f).Where(e => Footing(e, part.Block)).ToList();
            part.Set(0f);
            Physics.SyncTransforms();

            under.RemoveAll(e => !Footing(e, null));
            if (under.Count > 0)
            {
                g.Bridge = true;
                shut = new HashSet<(int, int)>(under);
                open.ExceptWith(shut);      // 开了就是脚下的路，自己的坡面不算挡路
            }
            else if (open.Overlaps(shut))
            {
                // 墙和门的碰撞体常常比看得见的高出一大截，免得从上面翻过去；门沉进地里，它就还露在外面。
                if (Edges(door, 0f, 0.9f).Any(shut.Contains)) Debug.LogError($"{Place} 的 {name} 打开以后还挡在原来的路上，布局里的 amount（{part.Def.Amount}）不够");
                else g.Tall = true;
                open.ExceptWith(shut);
            }
            (g.Shut, g.Open) = (shut, open);

            var middle = g.Bridge ? moved.center : box.center;
            var near = float.MaxValue;
            g.At = new Vector3(middle.x, g.Bridge ? moved.max.y : box.min.y, middle.z);
            foreach (var (a, b) in shut)
            {
                var (from, way) = (World.Walk.Nodes[a], World.Walk.Nodes[b] - World.Walk.Nodes[a]);
                var at = from + way * Mathf.Clamp01(Vector3.Dot(middle - from, way) / Mathf.Max(0.01f, way.sqrMagnitude));
                var far = (at - middle).sqrMagnitude;
                if (far >= near) continue;
                near = far;
                g.At = at;
            }
        }

        // 路网里穿过这个框的几段；up 是离地多高量。
        IEnumerable<(int, int)> Edges(Bounds box, float slack, float up)
        {
            var net = World.Walk;
            box.Expand(new Vector3(slack * 2f, slack * 0.5f, slack * 2f));
            for (var a = 0; a < net.Nodes.Count; a++)
                foreach (var (b, _) in net.Links[a])
                {
                    if (b < a) continue;
                    var from = net.Nodes[a] + Vector3.up * up;
                    var way = net.Nodes[b] + Vector3.up * up - from;
                    if (box.Contains(from) || way.sqrMagnitude > 1e-4f && box.IntersectRay(new Ray(from, way), out var far) && far <= way.magnitude) yield return (a, b);
                }
        }

        // 这块碰撞体挡住的几段：框是正的，门可能是斜的，再照着碰撞体本身量一遍。节点有时正好在门里面，所以两头都量。
        HashSet<(int, int)> Cut(Collider block)
        {
            var found = new HashSet<(int, int)>();
            foreach (var (a, b) in Edges(block.bounds, 0.3f, 0.9f).ToList())
            {
                var from = World.Walk.Nodes[a] + Vector3.up * 0.9f;
                var way = World.Walk.Nodes[b] + Vector3.up * 0.9f - from;
                var side = Vector3.Cross(Vector3.up, way).normalized * 0.28f;
                for (var i = -1; i <= 1; i++)
                    if (block.Raycast(new Ray(from + side * i, way), out _, way.magnitude) || block.Raycast(new Ray(from + side * i + way, -way), out _, way.magnitude)) found.Add((a, b));
            }
            return found;
        }

        // 这一段路上有没有哪一步是踩在 on 上的；on 是空的话，问有没有哪一步脚下是空的。
        bool Footing((int A, int B) edge, Collider on)
        {
            var (from, to) = (World.Walk.Nodes[edge.A], World.Walk.Nodes[edge.B]);
            var steps = Mathf.Max(1, Mathf.CeilToInt(Vector3.Distance(from, to)));
            for (var i = 0; i <= steps; i++)
            {
                var down = new Ray(Vector3.Lerp(from, to, i / (float)steps) + Vector3.up * 0.8f, Vector3.down);
                if (on != null ? on.Raycast(down, out _, 1.4f) : !Physics.Raycast(down, 1.8f, Solid, QueryTriggerInteraction.Ignore)) return true;
            }
            return false;
        }

        static void Settle(Gate g)
        {
            if (g.Tall) g.Part.Block.enabled = !(g.T >= 1f && g.To > 0f);
        }

        // 从入口重新走的时候，扳过去的转向闸可能正好堵着去扳它的路，再也拨不回来：够不着拉杆的，都自己转回原来那边。
        internal void Unjam()
        {
            while (true)
            {
                var reach = Flood(World.Hero.Position, Passable);
                var stuck = layout.Switches.Where(s => IsOn(s.Id) && !reach.Contains(World.Walk.Near(s.Pos))
                    && gates.Values.Any(g => g.Swaps && g.Part.Def.Kind == "turn" && g.By.Contains(s))).ToList();
                if (stuck.Count == 0) return;
                foreach (var s in stuck)
                {
                    flipped.Remove(s.Id);
                    save.switches.Remove(Key(s.Id));
                    World.Assets.Mover("A_" + s.Id)?.Set(0f);
                }
                Reclose();
                foreach (var g in gates.Values.Where(g => g.By.Exists(stuck.Contains)))
                {
                    g.From = g.To = Wants(g) ? 1f : 0f;
                    g.T = 1f;
                    g.Part.Set(g.To);
                    Settle(g);
                }
                Physics.SyncTransforms();
                Changed?.Invoke();
            }
        }

        // 从 from 沿路网走得到的节点；shut 里的闸门当作关着。每多走到一个就叫一次 further，给它接进来的那一段多长。
        HashSet<int> Flood(Vector3 from, Func<Gate, bool> shut, Action<float> further = null)
        {
            var closed = gates.Values.Where(g => g.Blocks && shut(g)).ToArray();
            return Flood(from, (a, b) => !Array.Exists(closed, g => g.Shut.Contains(Pair(a, b))), further);
        }

        HashSet<int> Flood(Vector3 from, Func<int, int, bool> open, Action<float> further = null)
        {
            var net = World.Walk;
            var start = net.Near(from);
            var seen = new HashSet<int>();
            if (start < 0) return seen;
            var ahead = new Stack<int>();
            ahead.Push(start);
            seen.Add(start);
            while (ahead.Count > 0)
            {
                var n = ahead.Pop();
                foreach (var (next, _) in net.Links[n])
                {
                    if (seen.Contains(next) || !open(n, next)) continue;
                    seen.Add(next);
                    ahead.Push(next);
                    further?.Invoke(Vector3.Distance(net.Nodes[n], net.Nodes[next]));
                }
            }
            return seen;
        }

        // 从 from 去 to 现在走得通的路，绕开关着的门；到不了就停在离它最近的地方。
        List<Vector3> Route(Vector3 from, Vector3 to)
        {
            var net = World.Walk;
            var start = net.Near(from);
            if (start < 0) return new List<Vector3> { to };
            var cost = new Dictionary<int, float> { [start] = 0f };
            var back = new Dictionary<int, int>();
            var open = new SortedSet<(float Far, int Node)> { (0f, start) };
            var (end, best) = (start, float.MaxValue);
            while (open.Count > 0)
            {
                var top = open.Min;
                open.Remove(top);
                var n = top.Node;
                var left = (net.Nodes[n] - to).sqrMagnitude;
                if (left < best - 0.01f) (end, best) = (n, left);
                foreach (var (next, _) in net.Links[n])
                {
                    var far = top.Far + Vector3.Distance(net.Nodes[n], net.Nodes[next]);
                    var known = cost.TryGetValue(next, out var had);
                    if (known && had <= far || !Passable(n, next)) continue;
                    if (known) open.Remove((had, next));
                    cost[next] = far;
                    back[next] = n;
                    open.Add((far, next));
                }
            }
            var way = new List<Vector3> { net.Nodes[end] };
            for (var n = end; back.TryGetValue(n, out n);) way.Add(net.Nodes[n]);
            way.Reverse();
            // 最近的节点在门的另一面：别走过头再折回来。
            if (way.Count > 1 && Vector3.Dot(way[way.Count - 1] - to, way[way.Count - 2] - to) < 0f) way.RemoveAt(way.Count - 1);
            way.Add(to);
            return way;
        }

        // 扳过一处机关：该开的开，该关的关。看不见的地方开了，镜头切过去看一眼。
        internal async Awaitable Flip(Switch s)
        {
            var key = Key(s.Id);
            if (flipped.Remove(s.Id)) save.switches.Remove(key);
            else
            {
                flipped.Add(s.Id);
                save.switches.Add(key);
            }
            Reclose();
            Stir(1f);
            if (World.Assets.Mover("A_" + s.Id) is MovingPart handle) Glide(handle, IsOn(s.Id) ? 1f : 0f).Forget();
            var moved = gates.Values.Where(g => g.By.Contains(s) && g.To != (Wants(g) ? 1f : 0f)).ToList();
            World.Report(new WorldEvent(Happen.Open, Place + ":" + s.Id));
            Changed?.Invoke();
            if (moved.Count == 0) return;

            Moving = true;
            try
            {
                await Anim.Wait(0.3f);
                if (World.Gone) return;
                var gate = moved.Find(g => g.Blocks && Wants(g)) ?? moved.Find(g => g.Blocks) ?? moved[0];
                var at = gate.At + Vector3.up * (gate.Bridge ? 0.6f : 2.1f);
                var shot = new MazeShot(World);
                var away = Vector3.Distance(World.Hero.Position, at);
                var far = away > 15f || Physics.Linecast(World.Hero.Position + Vector3.up * 1.4f, Vector3.MoveTowards(at, World.Hero.Position + Vector3.up * 1.4f, 1.2f), Solid, QueryTriggerInteraction.Ignore);
                if (far && Watchpoint(gate, at, s.Pos, out var eye))
                {
                    await shot.Cut(eye, at, 48f);
                    if (World.Gone) return;
                    shot.Drift((at - eye).normalized * 0.9f, 2.6f).Forget();
                    await Anim.Wait(0.15f);
                }
                else
                {
                    World.Hero.Face(at);
                    if (!InView(at)) await Glance(at);
                    if (World.Gone) return;
                }
                foreach (var g in moved) Run(g);
                Light(s, false);
                World.Game.Audio.Sfx("slam", 0.55f);
                while (!World.Gone && this != null && moved.Exists(g => g.T < 1f)) await Awaitable.NextFrameAsync();
                if (World.Gone || this == null) return;
                World.Game.Audio.Sfx("slam", 0.8f);
                MazeJolt.Shake(World, 5f, 0.18f);
                await Anim.Wait(0.35f);
                await shot.Back();
                if (World.Gone) return;
                if (moved.Exists(g => g.Shortcut && g.To > 0f)) World.Game.Notice($"近路打开了（{ShortcutsOpen} / {ShortcutCount}）");
                // 门转过来正好压着人：回到刚才站得住的地方。
                if (!WorldPlayer.Fits(World.Hero.Position)) World.Hero.Place(World.Hero.SafePosition, World.Hero.Yaw);
            }
            finally
            {
                Moving = false;
                if (this == null && !World.Gone) World.Lens.Held = false;    // 演到一半场所换掉了，镜头得还回去
            }
        }

        bool InView(Vector3 at)
        {
            var p = World.Camera.WorldToViewportPoint(at);
            return p.z > 1f && p.x > 0.18f && p.x < 0.82f && p.y > 0.1f && p.y < 0.95f;
        }

        // 门就在旁边，可是不在画面里：镜头绕着人转过去，偏一点，人不挡在正中间。
        async Awaitable Glance(Vector3 at)
        {
            var lens = World.Lens;
            var way = at - World.Hero.Position;
            var (from, to) = (lens.Yaw, Mathf.Atan2(way.x, way.z) * Mathf.Rad2Deg);
            to += Mathf.DeltaAngle(from, to) > 0f ? -14f : 14f;
            await Anim.Tween(0.55f, t =>
            {
                if (!World.Gone) lens.Yaw = Mathf.LerpAngle(from, to, t);
            }, Ease.InOutCubic, () => World.Gone);
        }

        // 看这扇门站哪儿好：从机关走过来的那一侧，退开几米。
        bool Watchpoint(Gate g, Vector3 at, Vector3 from, out Vector3 eye)
        {
            var way = Route(from, g.At);
            var ahead = (way.Count > 1 ? way[way.Count - 2] : from) - at;
            for (var i = way.Count - 1; i >= 0 && new Vector2(ahead.x, ahead.z).sqrMagnitude < 4f; i--) ahead = way[i] - at;
            return MazeShot.Perch(at, ahead, 8.5f, 1.1f, 2.4f, out eye, 16f, -16f, 38f, -38f, 0f, 62f, -62f, 164f, -164f);
        }

        void Run(Gate g)
        {
            g.From = g.Part.Open;
            g.To = Wants(g) ? 1f : 0f;
            g.T = 0f;
            Settle(g);
        }

        async Awaitable Glide(MovingPart part, float to)
        {
            var from = part.Open;
            await Anim.Tween(Mathf.Max(0.15f, part.Def.Seconds), t =>
            {
                if (!World.Gone && part.T != null) part.Set(Mathf.LerpUnclamped(from, to, t));
            }, Ease.OutBack, () => World.Gone);
        }

        // 书库的目录柜解开以后，地上亮一条光，一直铺到开了的那扇门。
        void Light(Switch s, bool now)
        {
            if (Place != "maze_library" || s.Kind != "terminal") return;
            foreach (var name in s.Opens)
                if (gates.TryGetValue(name, out var g) && g.Blocks) trails.Add(new MazeTrail(World.Root, Route(s.Pos, g.At), Theme.Light, now));
        }

        // 一处近路常常是一座桥加两道栏杆，或者左右两扇门：按机关数，不按活动件数。
        public int ShortcutCount => layout.Switches.Count(s => gates.Values.Any(g => g.Shortcut && g.By.Contains(s)));
        public int ShortcutsOpen => layout.Switches.Count(s => gates.Values.Any(g => g.Shortcut && g.By.Contains(s) && Wants(g)));

        // 这台目录柜的线索里读过的几张，照布局写的先后。
        internal List<string> CluesOf(Switch s) =>
            s.Clues.Where(id => save.notes.Contains(Key(id))).Select(id => layout.Notes.Find(n => n.Id == id)?.Text).Where(t => !string.IsNullOrEmpty(t)).ToList();

        // ---------------------------------------------------------------- 头目

        string BossId => Encounters.Boss(Place)?.Lead;

        // 有任务正等着打它。
        bool Wanted
        {
            get
            {
                var id = BossId;
                var quests = Quests.Of(World.Game);
                return save.quests.Exists(q => !q.done && quests.Now(q.id) is QuestStep s && s.Kind == StepKind.Beat && s.Target == id);
            }
        }

        // 头一回打赢以前一直在；打赢过的这一趟不再来，下一趟只有任务要打它时才回来。
        void SetBoss()
        {
            var beaten = save.Count(Key(Down)) > 0 || save.once.Contains(Key(Beaten)) && !Wanted;
            BossDown = beaten;
            if (beaten || boss != null) return;
            var who = Encounters.Boss(Place);
            if (who == null || layout.Boss == null)
            {
                Debug.LogError($"{Place} 没有头目：{(who == null ? "Encounters 没排" : "布局里没有 boss")}");
                return;
            }
            var (pos, yaw, _) = layout.Boss.Value;
            boss = noise.Add(new EnemyPlan { Id = $"{Place}/{Beaten}", Kind = who.Lead, Level = who.Level, Def = who.Def, Habit = EnemyHabit.Boss, Route = new[] { pos }, Yaw = yaw, Ask = "动手", Tell = Theme.Boss });
        }

        // 任务走到「打倒它」这一步，而它已经不在了：重新聚起来。
        void OnQuest(string id)
        {
            if (!BossDown || !Wanted) return;
            save.SetCount(Key(Down), 0);
            boss = null;
            over = false;
            SetBoss();
            Changed?.Invoke();
        }

        void OnBeaten(MazeEnemy enemy, IReadOnlyList<MazeEnemy> all, BattleOpening opening)
        {
            if (enemy == boss) Fallen().Forget();
            else Stir(perFight * all.Count);
        }

        // 头目倒下：这一趟的维护停了，别的噪声体也散了，厅后面那扇门亮起来。
        async Awaitable Fallen()
        {
            WorldSave.Mark(save.once, Key(Beaten));
            save.SetCount(Key(Down), 1);
            boss = null;
            var hero = World.Hero;
            noise.Calm(60f);
            // 这时候还在 Engage 里，它收尾会把人放开：等它放完再按住。任务正好在这一刻接着说话的，也等说完。
            while (this != null && !World.Gone && (noise.Fighting || World.Talking)) await Awaitable.NextFrameAsync();
            if (this == null || World.Gone) return;
            hero.Free = false;
            try
            {
                await Anim.Wait(1.1f);
                if (World.Gone || this == null) return;
                noise.Clear();
                BossDown = over = true;
                Changed?.Invoke();
                World.Game.Audio.Sfx("levelup", 0.8f);
                (World.Lines as WorldScreen)?.Banner("潜层安静了", World.Place.Name, Theme.Light);
                if (door != null) MazeSparks.Pop(World.Root, door.At + Vector3.up * 1.6f, new[] { Color.white, Theme.Light }, 48, 2.6f, true);
                await World.Look((door != null ? door.At : hero.Position) + Vector3.up * 1.5f, Theme.Down);
            }
            finally
            {
                if (!World.Gone) hero.Free = true;
            }
            if (World.Gone || this == null) return;
            World.Game.Notice("厅的最里面，那扇白色的门透出光来");
        }

        // ---------------------------------------------------------------- 维护进度

        // 涨（负的是退）多少个百分点。
        internal void Stir(float by)
        {
            if (over || catching) return;
            var was = Meter;
            Meter = Mathf.Clamp(Meter + by, 0f, 100f);
            if (Mathf.FloorToInt(was) != Mathf.FloorToInt(Meter)) save.SetCount(Key(MeterKey), Mathf.FloorToInt(Meter));
            if (Meter < Warning) warned = false;
            else if (!warned)
            {
                warned = true;
                World.Game.Audio.Sfx("glitch", 0.5f);
                World.Game.Notice(Theme.Late);
            }
            if (by >= 0.5f || by < 0f) Changed?.Invoke();
        }

        // 到点了：黑一下，回到最后点亮的信标。
        async Awaitable Catch()
        {
            catching = true;
            var hero = World.Hero;
            hero.Free = false;
            World.Game.Audio.Sfx("glitch");
            MazeJolt.Shake(World, 16f, 0.35f);
            var stamp = Fx.Stamp(World.Game.Frame, "系统维护中", Palette.Red, 120f, -4f, new Vector2(960f, 420f));
            await World.Fade(1f, 0.5f);
            if (World.Gone) return;
            if (this != null)
            {
                Reset();
                Return();
            }
            await Anim.Wait(0.5f);
            Fx.Dismiss(stamp).Forget();
            if (World.Gone) return;
            await World.Fade(0f, 0.6f);
            if (World.Gone) return;
            hero.Free = true;
            catching = false;
            World.Game.Notice("维护进度退回 60%，打倒的噪声体又聚了起来");
        }

        void Reset()
        {
            Meter = Fallback;
            save.SetCount(Key(MeterKey), (int)Fallback);
            warned = false;
            noise.ReviveAll();
            noise.Calm(SafeAfter);
            WifiBeacon.Heal(World.Game.State);
            Changed?.Invoke();
        }

        // 回到最后用过的信标，一座都没点过就回入口。
        void Return()
        {
            var last = save.beaconPlace == Place ? Beacons.Find(b => b.Id == save.beacon) : null;
            if (last != null) Put(last);
            else
            {
                var entry = layout.Spawns.Count > 0 ? layout.Spawns[0] : new SpawnPoint();
                Put(entry.Pos, entry.Yaw);
                Unjam();
            }
        }

        // ---------------------------------------------------------------- 信标

        internal string NameOf(MazeBeacon b)
        {
            var name = ZoneAt(b.At);
            var same = Beacons.FindAll(o => ZoneAt(o.At) == name);
            return same.Count > 1 ? $"{name} {same.IndexOf(b) + 1}" : name;
        }

        internal async Awaitable Travel(MazeBeacon to)
        {
            World.Game.Audio.Sfx("whoosh", 0.6f);
            await World.Game.Transitions.Play(Wipe.Location, () =>
            {
                if (World.Gone || this == null) return;
                save.Light(Place, to.Id);
                WifiBeacon.Heal(World.Game.State);
                noise.Calm(SafeAfter);
                Put(to);
            }, NameOf(to));
        }

        // 站在信标跟前，背对着它，朝路那边。
        void Put(MazeBeacon b)
        {
            var node = World.Walk.Near(b.At);
            var toward = node >= 0 ? World.Walk.Nodes[node] - b.At : Vector3.back;
            var yaw = Mathf.Atan2(toward.x, toward.z) * Mathf.Rad2Deg;
            foreach (var turn in new[] { 0f, 40f, -40f, 80f, -80f, 130f, -130f, 180f })
            {
                var way = Quaternion.Euler(0f, yaw + turn, 0f) * Vector3.forward;
                if (!Physics.Raycast(b.At + way * 1.7f + Vector3.up * 1.2f, Vector3.down, out var floor, 2.4f, Solid, QueryTriggerInteraction.Ignore) || !WorldPlayer.Fits(floor.point)) continue;
                Put(floor.point, yaw + turn);
                return;
            }
            Debug.LogError($"{Place} 的信标 {b.Id} 周围没有站得下人的地方");
            Put(b.At, yaw);
        }

        void Put(Vector3 at, float yaw)
        {
            World.Hero.Place(at, yaw);
            World.Lens.Snap(World.Hero, yaw);
            World.Companion?.Join();
            stood = at;
        }

        // ---------------------------------------------------------------- 背包里的潜空间道具

        // 能用是 null，不能用是一句原因。
        public static string Refusal(string item)
        {
            var run = Current;
            if (run == null || run.World.Gone) return "进了潜空间才有用";
            return item switch
            {
                "delay_patch" => run.over ? "维护已经停了" : run.Meter < 1f ? "维护进度还没怎么走" : null,
                "mute_mode" => run.noise.Quiet > 0f ? "静音模式还开着" : null,
                "reconnect" => null,
                _ => "现在用不上",
            };
        }

        // 用掉一个，返回发生了什么；用不了是 null，道具不会少。断线重连等背包关上才走。
        public static string Use(string item)
        {
            if (Refusal(item) != null || !Current.World.Game.State.UseItem(item)) return null;
            var run = Current;
            switch (item)
            {
                case "delay_patch":
                    run.Stir(-10f);
                    return $"维护进度退回 {Mathf.FloorToInt(run.Meter)}%";
                case "mute_mode":
                    run.noise.Quiet = QuietFor;
                    return $"{QuietFor:0} 秒里不容易被噪声体发现";
                default:
                    run.Recall().Forget();
                    return "断线重连";
            }
        }

        async Awaitable Recall()
        {
            while (this != null && World.Game.ModalOpen) await Awaitable.NextFrameAsync();
            if (this == null || World.Gone) return;
            World.Hero.Free = false;
            World.Game.Audio.Sfx("whoosh");
            await World.Fade(1f, 0.25f);
            if (World.Gone) return;
            if (this != null)
            {
                noise.Calm(SafeAfter);
                Return();
            }
            await Anim.Wait(0.2f);
            if (World.Gone) return;
            await World.Fade(0f, 0.35f);
            if (!World.Gone) World.Hero.Free = true;
        }

        // ---------------------------------------------------------------- 每帧

        void Update()
        {
            if (World == null || World.Gone) return;
            var dt = Mathf.Min(Time.unscaledDeltaTime, 0.05f);
            hud.Step(dt);
            if (World.Game.ModalOpen && !World.Lens.Held) return;
            var live = World.Exploring && !noise.Fighting && !catching;
            var eye = World.Camera.transform.position;

            var pushed = false;
            foreach (var g in gates.Values)
            {
                if (g.T >= 1f) continue;
                g.T = Mathf.Min(1f, g.T + dt / Mathf.Max(0.1f, g.Part.Def.Seconds));
                g.Part.Set(Mathf.Lerp(g.From, g.To, Mathf.SmoothStep(0f, 1f, g.T)));
                Settle(g);
                pushed |= g.Blocks;
            }
            if (pushed) Physics.SyncTransforms();

            for (var i = 0; i < chests.Count; i++) chests[i].Step(dt, eye);
            for (var i = 0; i < notes.Count; i++) notes[i].Step(dt, eye);
            for (var i = 0; i < devices.Count; i++) devices[i].Step(dt, eye);
            for (var i = 0; i < Beacons.Count; i++) Beacons[i].Step(dt, eye, live);
            for (var i = 0; i < trails.Count; i++) trails[i].Step(dt);
            door?.Step(dt, eye);
            for (var i = 0; i < plates.Count; i++)
                if (plates[i].Step(dt, eye, live && !Moving)) Press(plates[i].Def).Forget();

            var at = World.Hero.Position;
            var step = new Vector2(at.x - stood.x, at.z - stood.z).magnitude;
            stood = at;
            if (!live) return;
            // 一步迈出去好几米的是传送，不算走路。
            if (step < 1.2f) Stir(step * perMetre);
            if ((nextZone -= dt) <= 0f) Whereabouts(at);
            Squash(at);
            if (Meter >= 100f && !over) Catch().Forget();
        }

        // 踩上压板：人停一下，看着门开。
        async Awaitable Press(Switch s)
        {
            World.Game.Audio.Sfx("slam", 0.7f);
            World.Hero.Free = false;
            try { await Flip(s); }
            finally
            {
                if (!World.Gone) World.Hero.Free = true;
            }
        }

        public string ZoneAt(Vector3 at)
        {
            // 头目厅的框压在三区的框上面，小的算数。
            Zone best = null;
            foreach (var z in layout.Zones)
                if (z.Area.Contains(new Vector2(at.x, at.z)) && (best == null || z.Area.width * z.Area.height < best.Area.width * best.Area.height)) best = z;
            return best?.Name ?? World.Place.Name;
        }

        // 头一回走进一个区，报它的名字。
        void Whereabouts(Vector3 at)
        {
            nextZone = 0.25f;
            var now = ZoneAt(at);
            if (now == zone) return;
            zone = now;
            if (!named.Add(now)) return;
            // 布局里的小地名很多，也不按深浅排：只认头目厅，别的报迷宫的名字。
            (World.Lines as WorldScreen)?.Announce(now, layout.Boss.HasValue && ZoneAt(layout.Boss.Value.Pos) == now ? $"{World.Place.Name}  最深处" : World.Place.Name);
        }

        // ---------------------------------------------------------------- 压板节奏门

        Vector3 clear;
        bool cleared;
        List<(MovingPart Part, Bounds Sweep)> presses;
        readonly Collider[] touching = new Collider[8];

        // 自己一直动、又挡路的东西会压到人：压着了就退回没有危险的地方，进度涨一点。
        void Squash(Vector3 at)
        {
            if (presses == null)
            {
                presses = new List<(MovingPart, Bounds)>();
                foreach (var m in World.Assets.Movers.Where(m => m.Def.On == "loop" && m.Block != null && (m.Def.Kind != "turn" || Mathf.Abs(m.Def.Amount) < 359f)))
                {
                    var now = m.Open;
                    var sweep = m.Block.bounds;
                    for (var i = 0; i <= 6; i++)
                    {
                        m.Set(i / 6f);
                        Physics.SyncTransforms();
                        sweep.Encapsulate(m.Block.bounds);
                    }
                    m.Set(now);
                    Physics.SyncTransforms();
                    // 站在上面跟着走的（云桥）不算压人的。
                    if (Mathf.Abs(m.Def.Axis.y) > 0.5f || sweep.size.y > 2f) presses.Add((m, sweep));
                }
            }
            if (presses.Count == 0) return;
            var inside = false;
            foreach (var (_, sweep) in presses)
            {
                var b = sweep;
                b.Expand(new Vector3(0.9f, 2f, 0.9f));
                inside |= b.Contains(at + Vector3.up);
            }
            if (!inside)
            {
                if (World.Hero.Grounded) (clear, cleared) = (at, true);
                return;
            }
            var count = Physics.OverlapCapsuleNonAlloc(at + Vector3.up * 0.55f, at + Vector3.up * 1.35f, 0.16f, touching, Solid, QueryTriggerInteraction.Ignore);
            for (var i = 0; i < count; i++)
            {
                if (!presses.Exists(p => p.Part.Block == touching[i])) continue;
                World.Game.Audio.Sfx("slam", 0.9f);
                MazeJolt.Shake(World, 14f, 0.25f);
                Fx.Flash(World.Game.Frame, Palette.Red.WithAlpha(0.6f), 0.25f);
                World.Hero.Place(cleared ? clear : World.Hero.SafePosition, World.Hero.Yaw);
                stood = World.Hero.Position;
                Stir(2f);
                World.Game.Notice("被压了一下，退回来重新看准再过");
                return;
            }
        }

        // ---------------------------------------------------------------- 右上角

        // 维护进度，下面一行是这座迷宫还剩多少东西没拿。样式用旧缓存海的那一套。
        sealed class MazeHud : IDisposable
        {
            readonly MazeRun run;
            readonly VisualElement root, fill;
            readonly Label value, tally;
            float shown = -1f;
            bool stale = true;

            public MazeHud(MazeRun run)
            {
                this.run = run;
                root = Ui.El("sp-dungeon__meter");
                root.pickingMode = PickingMode.Ignore;
                root.style.top = 118f;
                root.style.right = 28f;
                root.style.width = 340f;
                root.style.paddingBottom = 12f;
                Shape.Backdrop(root, Shape.Slant(14), Palette.Ink.WithAlpha(0.9f));
                var head = Ui.El("sp-dungeon__meter-head", root);
                Ui.Text("维护进度", "sp-dungeon__meter-label", head, FontKind.Black);
                value = Ui.Text("", "sp-dungeon__meter-value", head, FontKind.MonoBold);
                fill = Ui.El("sp-dungeon__meter-fill", Ui.El("sp-dungeon__meter-track", root));
                tally = Ui.Text("", null, root, FontKind.Bold);
                tally.style.fontSize = 18f;
                tally.style.color = Palette.Paper.WithAlpha(0.75f);
                tally.style.marginTop = 8f;
                run.Changed += Stale;
            }

            void Stale() => stale = true;

            public void Step(float dt)
            {
                // 读档读在迷宫里时，界面比这里晚一步接上。压在对白、横幅下面。
                if (root.parent == null && run.World.Lines is WorldScreen screen) screen.Root.Insert(1, root);
                var game = run.World.Game;
                var on = !run.World.Talking && !game.ModalOpen && !game.InBattle && !run.World.Lens.Held;
                Ui.Show(root, on);
                if (!on)
                {
                    stale = true;      // 看字条、开箱子、打架回来都重新数一遍
                    return;
                }
                if (stale || shown < 0f)
                {
                    stale = false;
                    int Done(List<string> list, IEnumerable<string> ids) => ids.Count(id => list.Contains(run.Key(id)));
                    tally.text = $"宝箱 {Done(run.save.chests, run.layout.Chests.Select(c => c.Id))}/{run.layout.Chests.Count}　字条 {Done(run.save.notes, run.layout.Notes.Select(n => n.Id))}/{run.layout.Notes.Count}"
                        + (run.ShortcutCount > 0 ? $"　近路 {run.ShortcutsOpen}/{run.ShortcutCount}" : "");
                }
                var to = run.over ? 0f : run.Meter;
                if (Mathf.Approximately(to, shown)) return;
                shown = shown < 0f ? to : Mathf.MoveTowards(shown, to, Mathf.Max(8f, Mathf.Abs(to - shown) * 5f) * dt);
                value.text = run.over ? "已停止" : $"{Mathf.FloorToInt(shown)}%";
                fill.style.width = Length.Percent(shown);
                root.EnableInClassList("is-late", shown >= Warning && !run.over);
            }

            public void Dispose()
            {
                run.Changed -= Stale;
                root.RemoveFromHierarchy();
            }
        }
    }
}
