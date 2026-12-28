using System;
using System.Collections.Generic;
using UnityEngine;

// 大世界各部分共用的类型。资产格式见 art/world/SPEC.md：layout.json 里的坐标是 Unity 坐标，相对本件原点；
// 读进来时加上街区中心，所以这里的坐标都已经是所在场所（Place）里的坐标。
namespace SystemPrompt.World
{
    // ---------------------------------------------------------------- 场所

    public enum PlaceKind { City, Room, Maze, Sea }   // Sea：旧的缓存海，只有主线在里面演（SeaStage.cs）

    // 能进去的一个场所。全部室外算一个场所 city，每间室内、每座迷宫各是一个；同一时间只有一个是开着的。
    public sealed class PlaceDef
    {
        public string Id;            // city / classroom_2c / maze_recycle ...
        public string Name;
        public PlaceKind Kind;
        public string Folder;        // Resources/World/<Folder>/
        public string File;          // <File>.fbx、<File>_col.fbx、<File>.json（街区和迷宫的布局文件叫 layout.json）
        public string Music;
        public string Sound;         // 环境声种类
        public string Out = "city";  // 出门回到哪个场所；回到那边 id 相同的门口
    }

    public sealed class DistrictDef
    {
        public string Key, Name, Sound;
        public Vector3 Centre;
        public Rect Area;            // 世界 x,z 范围，判断玩家在哪个街区
    }

    // ---------------------------------------------------------------- layout.json

    public sealed class SpawnPoint { public string Id; public Vector3 Pos; public float Yaw; public bool Sit; }   // Sit：Pos 在坐面上，人到了那里坐下

    public sealed class Door { public string Id, Name; public Vector3 Pos; public float Yaw, Width; }   // Yaw 朝门外

    public sealed class Spot
    {
        public string Id, Kind, Name;   // talk shop sit look item photo stall board cat wifi phone
        public Vector3 Pos;
        public float Yaw;
        public string Area;             // 所在街区或场所
    }

    // Way 是指定摆成哪一种（空是 Crowd.Ways 里挑），When 是什么时候才有人（Quests.Holds，空是照人流来）。
    public sealed class Stand { public Vector3 Pos; public float Yaw; public string Pose, Who, Area, Way = "", When = ""; }

    // When 是什么时候才有（Quests.Holds），空是一直在。
    public sealed class PropPlace
    {
        public string Id, When;
        public Vector3 Pos;
        public float Yaw, Scale;
        public bool Dark;                // 自带的灯不照亮周围：一排灯笼挨着，光由布局另外点
        public Vector3[] Way;            // 顺着这条线一直漂（河灯），带 When 的才行；null 是不动
        public float Pace;               // 每秒漂几米
        public bool Once;                // 漂到头就没了，不从头再来
        public string Trail = "";        // 不是漂，是一颠一颠地跑掉，一路留下这样东西（会说谎的售货机和它的脚印）
        public Vector2 Blink;            // 露出来几秒、藏起来几秒，轮着来（盖在塔灯上的暗灯罩，藏起来那会儿灯就亮了），也要带 When；0 是一直露着
    }

    public sealed class Lamp { public Vector3 Pos; public Color Color; public float Range; public string Kind, When = ""; }

    public sealed class SoundPoint { public string Kind; public Vector3 Pos; public float Radius; }

    public sealed class Mover
    {
        public string Object, Kind, On;  // slide turn / near switch loop
        public Vector3 Axis;
        public float Amount, Seconds;
        public bool Repeat;              // 循环的走到头从头来，不来回摆
    }

    public sealed class Zone { public string Name; public Rect Area; }

    public sealed class Lane { public string Id; public Vector3[] Points; public string[] Next; }

    public sealed class Crossing { public Vector3 Pos; public float Yaw, Width; public string Light; }

    public sealed class Chest { public string Id; public Vector3 Pos; public float Yaw; public int Tier; }

    public sealed class EnemyRoute { public string Id; public int Zone; public int[] Route; }

    public sealed class Switch
    {
        public string Id, Kind;
        public Vector3 Pos;
        public Vector3? Model;                        // 机器在哪；写了它，Pos 就是人站的地方
        public float Yaw;
        public string[] Opens;
        public string Prompt = "", Answer = "";       // 目录柜：查什么，哪张卡片是对的
        public string[] Options = Array.Empty<string>(), Clues = Array.Empty<string>();   // 有哪几张卡片，线索在哪几张字条上
    }

    public sealed class Note { public string Id, Text; public Vector3 Pos; public float Yaw; }

    // 剧情点名用的机位：站在 Pos 看着 Look，Fov 是竖直视角，Roll 是镜头往左歪几度。写了 To、Turn 就在 Seconds 秒里推过去、转过去。
    public sealed class CameraShot
    {
        public string Id;
        public Vector3 Pos, Look;
        public Vector3? To, Turn;
        public float Fov, Seconds, Roll;
    }

    // 一处窄地方自带的机位：帐篷里、桥栏杆边、铺子橱窗前，临时找机位总有东西挡着。补充文件里 talk_<地点名> 这个站位是主角站的
    // 地方（带 sit 的坐下说），机位 talk_<地点名>_two 拍两个人，_you 拍守在那里的人，_me 拍主角；少写哪样，那样还照平常的找。
    public sealed class Booth
    {
        public SpawnPoint Stand;
        public CameraShot Two, You, Me;
    }

    public sealed class Layout
    {
        public string Key;
        public Vector3 Origin;                        // 已经加进下面所有坐标
        public List<SpawnPoint> Spawns = new List<SpawnPoint>();
        public List<Door> Doors = new List<Door>();
        public List<Spot> Spots = new List<Spot>();
        public List<Stand> Stands = new List<Stand>();
        public List<Vector3> Nodes = new List<Vector3>();
        public List<(int A, int B, float Width)> Edges = new List<(int, int, float)>();
        public List<PropPlace> Props = new List<PropPlace>();
        public List<PropPlace> Staged = new List<PropPlace>();     // 跟着委托出现和收走的，由 Quests 摆
        public List<SpawnPoint> Marks = new List<SpawnPoint>();    // 剧情里谁站在哪，只有剧本用，不出互动
        public List<Lamp> Kindled = new List<Lamp>();              // 跟着委托点上和熄掉的灯，也由 Quests 管
        public List<CameraShot> Shots = new List<CameraShot>();    // 剧情点名的机位
        public string Train = "";                                  // 什么时候电车停在站里开着门不走（Quests.Holds），空是照常跑；只有车站有
        public List<Lamp> Lamps = new List<Lamp>();
        public List<SoundPoint> Sounds = new List<SoundPoint>();
        public List<Mover> Movers = new List<Mover>();
        public List<Zone> Zones = new List<Zone>();
        // 只有 roads / station 有
        public List<Lane> Lanes = new List<Lane>();
        public List<Crossing> Crossings = new List<Crossing>();
        public List<(Vector3 Pos, float Yaw)> BusBays = new List<(Vector3, float)>();
        public List<(Vector3 Pos, float Yaw)> TaxiBays = new List<(Vector3, float)>();
        // 只有迷宫有
        public List<(string Id, Vector3 Pos)> Beacons = new List<(string, Vector3)>();
        public List<Chest> Chests = new List<Chest>();
        public List<EnemyRoute> Enemies = new List<EnemyRoute>();
        public List<Switch> Switches = new List<Switch>();
        public List<Note> Notes = new List<Note>();
        public (Vector3 Pos, float Yaw, float Radius)? Boss;
    }

    // ---------------------------------------------------------------- 互动

    // 世界里能按键互动的东西：人、门、柜台、座位、道具、机关、信标。登记到 IWorld 后由 WorldScreen 统一出提示和触发。
    public abstract class Interactable
    {
        public Vector3 At;
        public float Radius = 2.2f;
        public string Verb = "查看";      // 提示上的动作：对话 / 进入 / 购买 / 坐下 / 拾取 / 查看
        public string Label = "";
        public int Priority;             // 几个都够得着时先选大的
        public virtual bool Available => true;
        public virtual Vector3 Prompt => At + Vector3.up * 1.2f;   // 提示浮在哪
        public virtual Vector3 Touch => Prompt;                    // 玩家和这一点之间没有墙，才够得着
        public abstract Awaitable Use(IWorld world);               // 期间玩家不能动；结束后自动还给玩家
    }

    // ---------------------------------------------------------------- 时间

    public interface IClock
    {
        int Minutes { get; }             // 当天 0–1439
        string Slot { get; }             // GameData.TimeSlots 的 id
        float Night { get; }             // 0 白天 – 1 深夜，灯和窗户用
        bool Running { get; set; }
        event Action<string> SlotChanged;
        event Action DayChanged;
        void Advance(int minutes);
        Awaitable Sleep();               // 睡到第二天早上
    }

    // ---------------------------------------------------------------- 世界

    public interface IWorld
    {
        GameRoot Game { get; }
        PlaceDef Place { get; }
        string District { get; }                      // 玩家所在街区的 key，室内和迷宫里是 ""
        Transform Root { get; }                       // 当前场所的根，运行时造的东西挂这下面
        Camera Camera { get; }
        IClock Clock { get; }
        IPlayer Player { get; }
        WalkNet Walk { get; }                         // 当前场所合并后的路网
        IReadOnlyList<Layout> Layouts { get; }        // 当前场所用到的全部布局（城市是所有街区加 roads）
        bool Exploring { get; }                       // 玩家正在自由行动
        void Add(Interactable it);
        void Remove(Interactable it);
        Interactable Nearest { get; }
        Spot FindSpot(string id);
        bool OnRoof(string id);                       // 城里的这个地点在学校天台上
        Awaitable Go(string place, string spawn, bool wipe = true);   // spawn 是 spawn / door / spot 的 id
        Awaitable Talk(string node, Interactable who = null);         // 放一段 Yarn，带镜头和选项
        Awaitable<bool> Fight(SystemPrompt.Battle.BattleDef def, SystemPrompt.Battle.BattleOpening opening);   // true 打赢
        void Report(WorldEvent e);                                     // 任务、收集统计都听这个
        event Action<WorldEvent> Happened;
        event Action<string> PlaceChanged;
    }

    public interface IPlayer
    {
        Vector3 Position { get; }
        float Yaw { get; }
        float Speed { get; }
        bool Seated { get; }
        bool Free { get; set; }                       // 能不能操作
        IFigure Figure { get; }
        void Place(Vector3 pos, float yaw);
        void Sit(Vector3 seat, float yaw);
        void Stand();
    }

    // 一个会动的人。主角、同伴、有名字的 NPC 用完整版；路人用轻量版。
    public interface IFigure : IDisposable
    {
        Transform Root { get; }
        float Height { get; }
        Vector3 Eyes { get; }
        void Animate(float dt, float speed);          // 每帧调一次，speed 米/秒
        void Pose(string pose);                       // stand sit lean phone queue work chat，null 恢复
        float Play(string motion, string item = null);      // 一次性动作，返回秒数，没有这个动作返回 0；item 是递出去、捡起来的那件道具，放的时候拿在右手里
        void LookAt(Vector3? point);
        void Face(string expression);                 // neutral smile pout scared sleepy concerned hurt down think……；null 跟着动作带的走
        bool Talking { set; }
        bool Shown { set; }
        string Umbrella { get; set; }                 // 撑着哪一把伞（道具目录里的），null 收起来；坐着站着走着、说着话都行，手腾不出来时先收着
        void Wear(string item, float askew = 0f);     // 戴在脸上的面具（道具目录里的），null 摘下来；askew 歪几度，已经戴着的再说一次就是扶正
    }

    // ---------------------------------------------------------------- 事件

    public enum Happen { Talk, Got, Gave, Reach, Beat, Photo, Open, Buy, Sleep, Enter, Slot, Sit, Pet, Read }

    public readonly struct WorldEvent
    {
        public readonly Happen Kind;
        public readonly string Target;               // npc / 道具 / 地点 / 敌群 / 拍照对象的 id
        public readonly int Count;
        public WorldEvent(Happen kind, string target, int count = 1) { Kind = kind; Target = target; Count = count; }
        public override string ToString() => $"{Kind}:{Target}x{Count}";
    }

    // ---------------------------------------------------------------- 路网

    // 路人、敌人、引路线共用的图。节点按 4 米格子索引，A* 找路。
    public sealed class WalkNet
    {
        public readonly List<Vector3> Nodes = new List<Vector3>();
        public readonly List<List<(int To, float Width)>> Links = new List<List<(int, float)>>();
        readonly Dictionary<Vector2Int, List<int>> grid = new Dictionary<Vector2Int, List<int>>();
        const float Cell = 4f;

        static Vector2Int Key(Vector3 p) => new Vector2Int(Mathf.FloorToInt(p.x / Cell), Mathf.FloorToInt(p.z / Cell));

        public int Add(Vector3 p)
        {
            Nodes.Add(p);
            Links.Add(new List<(int, float)>());
            if (!grid.TryGetValue(Key(p), out var list)) grid[Key(p)] = list = new List<int>();
            list.Add(Nodes.Count - 1);
            return Nodes.Count - 1;
        }

        public void Link(int a, int b, float width)
        {
            if (a == b || Links[a].Exists(l => l.To == b)) return;
            Links[a].Add((b, width));
            Links[b].Add((a, width));
        }

        // 把一份布局的路网并进来；离已有节点不到 weld 米的节点焊在一起，街区口子就这样接上道路。返回布局节点号 -> 全局节点号。
        public int[] Merge(Layout l, float weld = 1.6f)
        {
            var map = new int[l.Nodes.Count];
            var before = Nodes.Count;
            for (var i = 0; i < map.Length; i++)
            {
                var near = Near(l.Nodes[i], weld, before);
                map[i] = near >= 0 ? near : Add(l.Nodes[i]);
            }
            foreach (var e in l.Edges)
                if (e.A >= 0 && e.B >= 0 && e.A < map.Length && e.B < map.Length) Link(map[e.A], map[e.B], e.Width);
            return map;
        }

        public int Near(Vector3 p, float within = 30f, int below = int.MaxValue)
        {
            var best = -1;
            var bestSq = within * within;
            var reach = Mathf.CeilToInt(within / Cell);
            var c = Key(p);
            for (var ring = 0; ring <= reach; ring++)
            {
                for (var x = -ring; x <= ring; x++)
                    for (var y = -ring; y <= ring; y++)
                    {
                        if (Mathf.Max(Mathf.Abs(x), Mathf.Abs(y)) != ring) continue;
                        if (!grid.TryGetValue(new Vector2Int(c.x + x, c.y + y), out var list)) continue;
                        foreach (var i in list)
                        {
                            if (i >= below) continue;
                            var d = Nodes[i] - p;
                            d.y *= 2f;                 // 上下层不要串
                            if (d.sqrMagnitude < bestSq) { bestSq = d.sqrMagnitude; best = i; }
                        }
                    }
                if (best >= 0 && ring * Cell > Mathf.Sqrt(bestSq)) break;
            }
            return best;
        }

        // 这一段现在走不过去（迷宫里关着的门），由 MazeRun 接上；没有是 null。
        public Func<int, int, bool> Shut;

        // 到不了 to 时，停在走得到的地方里离它最近的那一点，不去顶关着的门。
        public List<Vector3> Path(Vector3 from, Vector3 to)
        {
            int a = Near(from), b = Near(to);
            if (a < 0 || b < 0) return new List<Vector3> { to };
            var way = Path(a, b);
            var points = way.ConvertAll(i => Nodes[i]);
            if (way[way.Count - 1] == b) points.Add(to);
            return points;
        }

        List<int> Path(int from, int to)
        {
            var cost = new Dictionary<int, float> { [from] = 0f };
            var back = new Dictionary<int, int>();
            var open = new SortedSet<(float F, int N)> { (0f, from) };
            var (end, left) = (from, float.MaxValue);
            while (open.Count > 0)
            {
                var top = open.Min;
                open.Remove(top);
                var n = top.N;
                var away = Vector3.Distance(Nodes[n], Nodes[to]);
                if (away < left) (end, left) = (n, away);
                if (n == to) break;
                foreach (var (next, _) in Links[n])
                {
                    if (Shut != null && Shut(n, next)) continue;
                    var g = cost[n] + Vector3.Distance(Nodes[n], Nodes[next]);
                    if (cost.TryGetValue(next, out var old) && old <= g) continue;
                    if (cost.ContainsKey(next)) open.Remove((old + Vector3.Distance(Nodes[next], Nodes[to]), next));
                    cost[next] = g;
                    back[next] = n;
                    open.Add((g + Vector3.Distance(Nodes[next], Nodes[to]), next));
                }
            }
            var way = new List<int> { end };
            for (var n = end; back.TryGetValue(n, out var p); n = p) way.Add(p);
            way.Reverse();
            return way;
        }
    }
}
