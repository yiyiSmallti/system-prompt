using System;
using System.Collections.Generic;
using Unity.Profiling;
using UnityEngine;
using Random = System.Random;

namespace SystemPrompt.World
{
    // 城市里的活物：路人、有名字的人、车流电车、猫狗鸽子、头顶的短句，都从这里进出。core 这样用：
    //   life = new CityLife(world);                 造世界时一次。人物和短句的内容自己去 WorldContent 里收
    //   life.Quests = 任务引擎; life.NodeFor = …;    短句的条件、任务插队的对话；没有就按平时的来
    //   await life.Ready(); life.Settle();          换了场所、传送、睡醒、跳了时段，画面还盖着的时候：读好模型，一次摆满
    //   life.Step(dt);                              每帧，玩家和镜头都动完以后。对话时也要调；开菜单、战斗时不调
    //   life.Dispose();                             离开大世界
    // 场所换没换它自己看 world.Place 和 world.Root：城里的人跟着城市的根一起藏起来、留着；室内的出门就散。
    // 玩家的身子要和第 9 层（人、近处的车）相碰，相机不碰。
    public sealed class CityLife : IDisposable
    {
        // 找模型：路人用轻量的，有名字的人用完整的。钥匙是「模型id」或「模型id:配色」。
        public Func<string, IFigure> Passer;
        public Func<string, float, IFigure> Someone;       // 哪个样子、多高
        // 任务要让某人说别的话时给出节点（npc id -> 节点），null 用他平时的。
        public Func<string, string> NodeFor;
        // 跟着玩家的同伴：路人和车会让她，走路时不会被挤开。没有是 null。
        public Func<IFigure> Companion;
        public IQuests Quests { get; set; }
        // 按喇叭了：在哪。没有这个音效，声音归接的人。
        public event Action<Vector3> Honked;
        // 别的动静：什么声音、在哪。meow 猫叫、purr 打呼噜、bark 狗叫、caw 乌鸦、wings 一群鸟起飞、doors 公交和电车的车门开始
        // 开或关、train 电车开近（六十米内）或开走，要一阵轰隆声。
        public event Action<string, Vector3> Sounded;

        static readonly ProfilerMarker crowdTime = new ProfilerMarker("CityLife.Crowd"), npcTime = new ProfilerMarker("CityLife.Npcs"),
            roadTime = new ProfilerMarker("CityLife.Roads"), animalTime = new ProfilerMarker("CityLife.Animals"), barkTime = new ProfilerMarker("CityLife.Barks");

        readonly List<Overhead> overheads = new List<Overhead>();
        readonly Person hero = new Person { Free = true, Who = "" }, friend = new Person { Free = true, Who = "" };
        readonly Barks barks;
        Life city, here;

        public CityLife(IWorld world)
        {
            World = world;
            Passer = key => CrowdFigure.Get(Wardrobe.Look(key), World.Root, Wardrobe.Variant(key));
            Someone = (key, tall) => new Figure(Wardrobe.Look(key), World.Root, tall, Wardrobe.Variant(key));
            barks = new Barks(this);
        }

        public IWorld World { get; }

        // 有名字的人多高写在 NpcDef 里；0 是照模型原来的。
        internal static float HeightOf(string look)
        {
            foreach (var npc in Content.Npcs) if (npc.Look == look || Outfits.Cool(npc.Look) == look) return npc.Height;
            return 0f;
        }

        // 眼前这个场所里的人，测试要点一点。
        internal Town Town => here?.Town;

        // 这一帧头顶上要画的名牌和短句。
        public IReadOnlyList<Overhead> Overheads => overheads;

        // 眼前这个场所里的人，找不到是 null。who 是 npc id 或名字，对话给镜头和表情找人用。
        public IFigure Find(string who) => here?.Npcs.Find(who)?.Figure;

        // 剧情叫来、叫走的人（<<bring>>、<<away>>）。
        public async Awaitable Bring(string who, string spot, string pose)
        {
            if (here != null) await here.Npcs.Bring(who, spot, pose);
        }

        public void SendAway(string who) => here?.Npcs.SendAway(who);
        public void Walk(string who, string spot, string pose, string carry) => here?.Npcs.Walk(who, spot, pose, carry);
        public void Hold(string who, string pose) => here?.Npcs.Hold(who, pose);
        public void Heed(IFigure who) => here?.Npcs.Heed(who);
        public (Vector3 At, float Yaw, bool Sit, string Way)? Post(string who, string spot, string pose) => here?.Npcs.Post(who, spot, pose);
        public void Linger(string who, string word, string mood) => here?.Npcs.Linger(who, word, mood);
        public void Clear(Vector3 at) => here?.Crowd.Clear(at);
        public void Empty(Vector3 from, float within) => here?.Crowd.Empty(from, within);
        public string Haunt(IFigure who) => here?.Npcs.Haunt(who);
        // 剧情里让站台边的电车停着、开走（<<train stay|go>>），说完话照常。
        public void Train(bool stay) => city?.Streets?.Order(stay);

        public void Release()
        {
            here?.Npcs.Release();
            here?.Crowd.Reopen();
            city?.Streets?.Order(null);
        }
        public void Loud() => here?.Loud();

        // 主线这一场台上的人不归这里管，只让大家知道有人站在那里：路人绕开走，他们占着的位子不再给别人坐。
        readonly List<Person> stage = new List<Person>();
        readonly List<Crowd.Post> kept = new List<Crowd.Post>();

        public void Cast(IFigure figure)
        {
            if (here == null || stage.Exists(p => p.Figure == figure)) return;
            var p = new Person { Free = true, Who = "", Figure = figure, At = figure.Root.position };
            stage.Add(p);
            here.Town.People.Add(p);
        }

        public void Keep(Vector3 at)
        {
            if (here == null) return;
            here.Crowd.Clear(at);
            while (here.Crowd.Claim(at, 0.7f, null) is Crowd.Post post) kept.Add(post);
        }

        public void Uncast(IFigure figure)
        {
            var i = stage.FindIndex(p => p.Figure == figure);
            if (i < 0) return;
            here?.Town.People.Remove(stage[i]);
            stage.RemoveAt(i);
        }

        // 这一场散了。
        public void Strike()
        {
            foreach (var p in stage) here?.Town.People.Remove(p);
            stage.Clear();
            foreach (var post in kept) post.Claimed = false;
            kept.Clear();
        }

        // 去哪找这个人；站在柜台里面的给柜台前面那一点，在别的场所时给通往那里的门。地图标记用。
        public Vector3? Where(string npc) => here?.Npcs.Where(npc);
        public Vector3? Across(string who) => here?.Npcs.Across(who);

        // 电车正停在站里开着门：站台上 train_inside 的门这时才能进。
        public bool TrainWaiting => city?.Streets != null && city.Streets.TrainWaiting;
        public float TrainDoors => city?.Streets != null ? city.Streets.TrainDoors : 0f;

        // 这个场所里要用的模型都读好了。城里的路人一共就那些模型，头一次进城要几秒。
        public async Awaitable Ready()
        {
            Follow();
            if (here == null) return;
            Look();
            Stand();
            await here.Ready();
        }

        public void Settle()
        {
            Follow();
            if (here == null) return;
            Look();
            Stand();
            here.Settle();
            overheads.Clear();
        }

        public void Step(float dt)
        {
            dt = Mathf.Min(dt, 0.05f);
            Follow();
            overheads.Clear();
            if (here == null || dt <= 0f) return;
            Look();
            Meet(hero, World.Player?.Figure, World.Player != null ? World.Player.Position : Vector3.zero, dt);
            var other = Companion?.Invoke();
            if (other != null) Meet(friend, other, other.Root.position, dt);
            friend.Radius = other != null ? 0.26f : 0f;
            here.Town.Friend = other != null ? friend : null;
            foreach (var p in stage) if (p.Figure.Root != null) Meet(p, p.Figure, p.Figure.Root.position, dt);

            if (here.Streets != null)
                using (roadTime.Auto()) here.Streets.Step(dt);
            using (crowdTime.Auto()) here.Crowd.Step(dt);
            using (npcTime.Auto()) here.Npcs.Step(dt, overheads);
            here.Umbrellas?.Step(dt);
            using (animalTime.Auto()) here.Animals.Step(dt, overheads);
            here.Town.Bang = null;
            using (barkTime.Auto()) barks.Step(here, dt, overheads);
        }

        internal void Honk(Vector3 at) => Honked?.Invoke(at);
        internal void Hear(string what, Vector3 at) => Sounded?.Invoke(what, at);

        static void Meet(Person p, IFigure figure, Vector3 at, float dt)
        {
            // 传送时别算成一步几十米。
            var v = (at - p.At) / dt;
            p.Velocity = v.sqrMagnitude > 100f ? Vector3.zero : Vector3.Lerp(p.Velocity, v, 0.5f);
            p.At = at;
            p.Figure = figure;
        }

        void Look()
        {
            var town = here.Town;
            town.Eye.Read(World.Camera);
            town.Eye.Focus = (World as OpenWorld)?.Lens?.Focus ?? 0f;
            var clock = World.Clock;
            town.Slot = clock.Slot;
            town.Minutes = clock.Minutes;
            town.Night = clock.Night;
            var state = World.Game.State;
            town.Day = state.month * 31 + state.day;
            var weekday = new DateTime(GameData.Year, state.month, state.day).DayOfWeek;
            town.Weekend = weekday == DayOfWeek.Saturday || weekday == DayOfWeek.Sunday;
            town.Raining = town.City && WorldSky.Current != null && WorldSky.Current.Rain > (town.Raining ? 0.05f : 0.2f);
        }

        // 画面盖着、每帧那一步还没走时，先认准玩家站在哪。
        void Stand()
        {
            hero.At = World.Player != null ? World.Player.Position : here.Town.Eye.At;
            hero.Velocity = Vector3.zero;
        }

        // 换了场所就换一套人。
        void Follow()
        {
            var place = World.Place;
            var root = World.Root;
            if (here != null && place == here.Place && root == here.Root) return;
            if (here != null)
            {
                here.Leave();
                if (here != city) here.Dispose();
                here = null;
            }
            if (city != null && (city.Root == null || place != null && place.Kind == PlaceKind.City && root != city.Root))
            {
                city.Dispose();
                city = null;
            }
            // 迷宫和缓存海里没有路人。
            if (place == null || root == null || place.Kind is PlaceKind.Maze or PlaceKind.Sea || World.Layouts.Count == 0) return;
            if (place.Kind == PlaceKind.City) here = city ??= new Life(this, place, root, hero);
            else here = new Life(this, place, root, hero);
            here.Come();
        }

        public void Dispose()
        {
            here?.Leave();
            if (here != city) here?.Dispose();
            city?.Dispose();
            here = city = null;
            overheads.Clear();
        }
    }

    // 一个场所里的那一套。
    sealed class Life : IDisposable
    {
        public readonly PlaceDef Place;
        public readonly Transform Root;
        public readonly Town Town;
        public readonly Crowd Crowd;
        public readonly Npcs Npcs;
        public readonly Animals Animals;
        public readonly Streets Streets;       // 室内没有
        public readonly Umbrellas Umbrellas;

        public Life(CityLife owner, PlaceDef place, Transform root, Person hero)
        {
            Place = place;
            Root = root;
            var world = owner.World;
            Town = new Town { Id = place.Id, City = place.Kind == PlaceKind.City, Layouts = world.Layouts, Hero = hero, Ground = new Ground(), Holds = when => owner.Quests.Holds(when) };
            if (Town.City)
            {
                var net = new RoadNet(world.Layouts);
                foreach (var p in net.Problems) Debug.LogError("路网：" + p);
                Town.Roads = new RoadTraffic(net, 20270408);
            }
            Town.Map = new WalkMap(world.Walk, Town.Roads?.Net, Town.City);
            Crowd = new Crowd(Town, new Wardrobe(People.Crowd, CrowdFigure.Preload, () => Outfits.Thin(world)), key => Dress(owner.Passer(key), root));
            Npcs = new Npcs(owner, this);
            Animals = new Animals(owner, this);
            if (!Town.City) return;
            Streets = new Streets(owner, this);
            Umbrellas = new Umbrellas(Town);
        }

        static IFigure Dress(IFigure figure, Transform root)
        {
            if (figure != null && figure.Root.parent != root) figure.Root.SetParent(root, false);
            return figure;
        }

        public async Awaitable Ready()
        {
            await Crowd.Wardrobe.All();
            if (Root != null) await Npcs.Ready();
            if (Root != null) await Animals.Ready();
            if (Root != null && Streets != null) await Streets.Ready();
        }

        public void Settle()
        {
            Streets?.Settle();
            Crowd.Settle();
            Npcs.Settle();
            Animals.Settle();
            Umbrellas?.Settle();
        }

        // 主角那里响了一声：近处的人都看过来，落着的鸟飞走。
        public void Loud()
        {
            Town.Bang = Town.Hero.At;
            foreach (var p in Town.People)
                if (p.Figure != null && !Motions.Asleep(p.Posing) && Track.Flat(p.At - Town.Hero.At).sqrMagnitude < 256f) p.Jolt = Town.Now + Town.Roll(0.05f, 0.5f);
        }

        public void Come() { Npcs.Come(); Animals.Come(); }
        public void Leave() { Npcs.Leave(); Animals.Leave(); Umbrellas?.Fold(); }

        public void Dispose()
        {
            Npcs.Dispose();
            Animals.Dispose();
            Streets?.Dispose();
            Crowd.Dispose();
        }
    }

    // ---------------------------------------------------------------- 大家共用的

    // 走法和车流只认这里，不碰场景物体。
    sealed class Town
    {
        public static readonly string[] Slots = { "morning", "class", "lunchtime", "after_school", "evening", "late_night" };

        public string Id = "city";
        public bool City = true;
        public IReadOnlyList<Layout> Layouts;
        public WalkMap Map;
        public RoadTraffic Roads;
        public IGround Ground;
        public readonly Eye Eye = new Eye();
        public readonly List<Person> People = new List<Person>();   // 路人、站着的、有名字的；玩家和同伴另放
        public Person Hero, Friend;
        public readonly Random Dice = new Random();
        public float Now, Night;
        public string Slot = "morning";
        public int Minutes = 480, Day;
        public bool Weekend, Raining;
        public Vector3? Bang;                      // 这一帧哪里响了一声
        public Func<string, bool> Holds;           // 写在位子上的条件（Stand.When）现在成不成立

        public int SlotIndex => Mathf.Max(0, Array.IndexOf(Slots, Slot));
        public float Roll(float from, float to) => from + (to - from) * (float)Dice.NextDouble();
        public bool Luck(float chance) => Dice.NextDouble() < chance;

        // 只看几个数、每次都一样的随机数 0–1：同一天同一时段，同一个位置上有没有人不会变来变去。
        public static float Fixed(int a, int b, int c = 0)
        {
            unchecked
            {
                var h = (uint)(a * 374761393 + b * 668265263 + c * 1274126177);
                h = (h ^ (h >> 13)) * 1274126177u;
                h ^= h >> 16;
                h *= 2246822519u;
                return (h ^ (h >> 13)) / 4294967296f;
            }
        }
    }

    // 街上的一个人。避让、斑马线、猫狗和短句都看这个。
    class Person
    {
        public Vector3 At;                         // 脚底；坐着时是坐面
        public Vector3 Velocity;
        public float Yaw, Speed;                   // Speed 是给动作用的，抹平过
        public float Radius = 0.26f;
        public bool Still;                         // 站着坐着不挪，别人绕开他
        public bool Free;                          // 玩家和同伴：不一定走斑马线，车在哪里都让
        public string Who = "adult";               // student adult elder child staff
        public string Doing = "walk";              // walk stand sit lean phone queue work chat
        public string Posing;                      // 具体摆的哪一种（翘着腿、插着兜、提着袋子走），见 Crowd.Ways；空是照 Doing
        public Vector3 Off;                        // 身子画在离 At 多远：刚起身的人路已经从椅子跟前算起，身子还在椅子上
        public float Fidget;                       // 多久以后做个小动作
        public string Look = "";
        public IFigure Figure;
        public Chat Chat;                          // 正和谁聊
        public Person Gaze;                        // 正看着谁
        public float GazeTill, GazeNext, Jolt;     // Jolt：听见一声响，到这时候看过去
        public float Unseen;                       // 多久没进过画面
        public float Spoke = -99f;                 // 上次头顶冒短句
        public float Lift, LiftTo, LiftNext;       // 脚下的地面比路网高多少
        public bool Hid;
        public string Umbrella;                    // 自己的伞是哪一把，头一回撑的时候定
        public float Soak;                         // 多久以后再看看淋不淋得着
        public bool Slow = true;                   // 看出来该撑该收了，正磨蹭着；刚来的已经磨蹭过了

        public Vector3 Head => Figure != null ? Figure.Eyes : At + Vector3.up * 1.5f;
        public Vector3 Forward => new Vector3(Mathf.Sin(Yaw * Mathf.Deg2Rad), 0f, Mathf.Cos(Yaw * Mathf.Deg2Rad));
    }

    // 凑在一起说话的几个人：轮着说，听的人看着说的人。
    sealed class Chat
    {
        public readonly List<Person> With = new List<Person>();
        public Person Speaker;
        public float Next;
        public bool Hushed;                        // 头顶正冒短句，由短句管谁在说

        public void Step(Town town, float dt)
        {
            if (With.Count < 2 || Hushed || (Next -= dt) > 0f) return;
            Next = town.Roll(1.8f, 5f);
            Say(town.Luck(0.22f) ? null : With[town.Dice.Next(With.Count)]);
        }

        public void Say(Person who)
        {
            if (Speaker?.Figure != null) Speaker.Figure.Talking = false;
            Speaker = who;
            if (who == null) return;
            if (who.Figure != null) who.Figure.Talking = true;
            foreach (var p in With)
            {
                p.Gaze = p == who ? With[0] == who ? With[1] : With[0] : who;
                p.GazeTill = 0f;                   // 由下面按走路还是站着决定看多久
            }
        }
    }

    // 脚下的地、挡路的墙。
    interface IGround
    {
        bool Floor(Vector3 at, out float y);                       // at 上下半米多的地面
        bool Clear(Vector3 from, Vector3 to);                      // 两点之间没有墙
        float Wall(Vector3 from, Vector3 way, float reach);        // 朝这边多远有墙，没有是 -1
        bool Open(Vector3 at);                                     // 头顶上什么都没有，下雨淋得着
    }

    sealed class Ground : IGround
    {
        const int Mask = 1 << OpenWorld.WorldLayer;

        public bool Floor(Vector3 at, out float y)
        {
            var hit = Physics.Raycast(at + Vector3.up * 0.7f, Vector3.down, out var h, 1.7f, Mask, QueryTriggerInteraction.Ignore);
            y = h.point.y;
            return hit;
        }

        public bool Clear(Vector3 from, Vector3 to) => !Physics.Linecast(from, to, Mask, QueryTriggerInteraction.Ignore);

        public float Wall(Vector3 from, Vector3 way, float reach) =>
            Physics.Raycast(from, way, out var h, reach, Mask, QueryTriggerInteraction.Ignore) && Mathf.Abs(h.normal.y) < 0.3f ? h.distance : -1f;

        // 和雨点落在哪量的是同一样东西（WorldFx.Survey）：从天上往下，碰到头顶之前有没有挡住的。
        public bool Open(Vector3 at) => !Physics.Raycast(at + Vector3.up * 26f, Vector3.down, 24f, Mask, QueryTriggerInteraction.Ignore);
    }

    // 镜头看得见哪里。
    sealed class Eye
    {
        public Vector3 At, Forward = Vector3.forward, Right = Vector3.right, Up = Vector3.up;
        public float TanX = 1f, TanY = 0.6f;
        public float Focus;                        // 说话、看戏时镜头对着的人有多远，平时是 0

        public void Read(Camera camera)
        {
            if (camera == null) return;
            var t = camera.transform;
            At = t.position;
            Forward = t.forward;
            Right = t.right;
            Up = t.up;
            TanY = Mathf.Tan(camera.fieldOfView * 0.5f * Mathf.Deg2Rad);
            TanX = TanY * camera.aspect;
        }

        // 在画面里（不管有没有东西挡着）。radius 是这东西多大。
        public bool Sees(Vector3 p, float radius)
        {
            var d = p - At;
            var z = Vector3.Dot(d, Forward);
            if (z < -radius) return false;
            z = Mathf.Max(z, 0f);
            return Mathf.Abs(Vector3.Dot(d, Right)) < z * TanX + radius * 1.3f && Mathf.Abs(Vector3.Dot(d, Up)) < z * TanY + radius * 1.3f;
        }

        // 一个站在 feet 的人看不看得见：不在画面里，或者从头到腰都给挡着。
        public bool Hidden(Vector3 feet, IGround ground) =>
            !Sees(feet + Vector3.up * 0.9f, 1.1f) || !ground.Clear(At, feet + Vector3.up * 1.6f) && !ground.Clear(At, feet + Vector3.up * 0.9f);
    }

    // ---------------------------------------------------------------- 路网

    // WalkNet 摊成数组：每条边两个方向各一个号，找路不产生垃圾。
    sealed class WalkMap
    {
        public readonly WalkNet Net;
        public readonly int Seen;                  // 摊开时有几个节点，变了要重来
        public readonly Vector3[] At;
        public readonly int[] First;               // 节点 n 的边是 First[n] 到 First[n + 1]
        public readonly int[] From, To, Twin;
        public readonly float[] Width, Length;
        public readonly Vector3[] Dir;
        public readonly Zebra[] Zebra;             // 这条边走的斑马线
        public readonly bool[] Bare;               // 横穿车道，但没有斑马线
        public readonly int[] Area;                // 节点在第几个街区；室内都是 0
        public readonly List<int>[] InArea;
        public readonly float[] Size;              // 每个街区的路有多少，宽的算多些
        // 每条边每隔半米，横着哪一段走得过去（x 到 y，右为正）：树、灯杆、招牌凸进来的地方窄一截，长椅摆在正中就从一边绕。
        // 走到附近才量，两个方向各存一份。
        public readonly Vector2[][] Room;
        public readonly bool[] Shut;               // 量出来有一截完全堵死了：能绕就绕
        const float Step = 0.5f, Body = 0.36f;

        readonly float[] cost, rank;
        readonly int[] via, mark, heap;
        int run, count;

        public WalkMap(WalkNet net, RoadNet roads, bool city)
        {
            Net = net;
            var n = Seen = net.Nodes.Count;
            At = net.Nodes.ToArray();
            First = new int[n + 1];
            for (var i = 0; i < n; i++) First[i + 1] = First[i] + net.Links[i].Count;
            var m = First[n];
            From = new int[m];
            To = new int[m];
            Twin = new int[m];
            Width = new float[m];
            Length = new float[m];
            Dir = new Vector3[m];
            Zebra = new Zebra[m];
            Bare = new bool[m];
            Room = new Vector2[m][];
            Shut = new bool[m];
            Area = new int[n];
            InArea = new List<int>[city ? Places.Districts.Length : 1];
            Size = new float[InArea.Length];
            for (var i = 0; i < InArea.Length; i++) InArea[i] = new List<int>();
            for (var i = 0; i < n; i++)
            {
                Area[i] = city ? Array.IndexOf(Places.Districts, Places.DistrictAt(At[i])) : 0;
                InArea[Area[i]].Add(i);
                for (var k = 0; k < net.Links[i].Count; k++)
                {
                    var l = First[i] + k;
                    var (to, width) = net.Links[i][k];
                    From[l] = i;
                    To[l] = to;
                    Width[l] = width;
                    var d = Track.Flat(At[to] - At[i]);
                    Length[l] = Mathf.Max(d.magnitude, 0.01f);
                    Dir[l] = d / Length[l];
                    Size[Area[i]] += Weight(l) * 0.5f;
                }
            }
            for (var l = 0; l < m; l++)
                for (var k = First[To[l]]; k < First[To[l] + 1]; k++)
                    if (To[k] == From[l]) Twin[l] = k;
            if (roads != null) Cross(roads);
            cost = new float[n];
            rank = new float[n * 4 + 8];
            heap = new int[n * 4 + 8];
            via = new int[n];
            mark = new int[n];
        }

        public float Weight(int l) => Length[l] * Mathf.Clamp(Width[l], 1.5f, 7f);

        void Cross(RoadNet roads)
        {
            for (var l = 0; l < From.Length; l++)
            {
                Vector3 a = At[From[l]], b = At[To[l]];
                foreach (var z in roads.Zebras)
                {
                    float ua = z.Offset(a), ub = z.Offset(b);
                    if (ua * ub >= 0f || Mathf.Abs(ua - ub) < z.Reach) continue;
                    if (Mathf.Abs(z.Aside(Vector3.Lerp(a, b, ua / (ua - ub)))) < z.Half + 1.5f) { Zebra[l] = z; break; }
                }
                if (Zebra[l] != null || l > Twin[l]) continue;
                foreach (var t in roads.Tracks)
                {
                    if (!Bare[l] && Hits(t, a, b)) Bare[l] = Bare[Twin[l]] = true;
                    if (Bare[l]) break;
                }
            }
        }

        static bool Hits(Track t, Vector3 a, Vector3 b)
        {
            for (var i = 0; i < t.P.Length - 1; i++)
            {
                Vector3 p = t.P[i], q = t.P[i + 1];
                if (Mathf.Max(p.x, q.x) < Mathf.Min(a.x, b.x) || Mathf.Min(p.x, q.x) > Mathf.Max(a.x, b.x) || Mathf.Max(p.z, q.z) < Mathf.Min(a.z, b.z) || Mathf.Min(p.z, q.z) > Mathf.Max(a.z, b.z)) continue;
                float s1 = Side(a, b, p), s2 = Side(a, b, q), s3 = Side(p, q, a), s4 = Side(p, q, b);
                if (s1 * s2 < 0f && s3 * s4 < 0f) return true;
            }
            return false;
        }

        static float Side(Vector3 a, Vector3 b, Vector3 p) => (b.x - a.x) * (p.z - a.z) - (b.z - a.z) * (p.x - a.x);

        public void Measure(int l, IGround ground)
        {
            var n = Mathf.Max(2, Mathf.CeilToInt(Length[l] / Step) + 1);
            Vector2[] there = new Vector2[n], back = new Vector2[n];
            for (var i = 0; i < n; i++)
            {
                var free = Free(ground, Vector3.Lerp(At[From[l]], At[To[l]], i / (n - 1f)), Right(Dir[l]), Width[l] * 0.5f, out var shut);
                if (shut) Shut[l] = Shut[Twin[l]] = true;
                there[i] = free;
                back[n - 1 - i] = new Vector2(-free.y, -free.x);
            }
            Room[l] = there;
            Room[Twin[l]] = back;
        }

        // 膝盖高和胸口高各打一趟射线：从中线往两边，再从两边往中线。
        static Vector2 Free(IGround ground, Vector3 at, Vector3 side, float half, out bool shut)
        {
            float lo = -half, hi = half;
            for (var h = 0.45f; h < 1.3f; h += 0.7f)
            {
                var mid = at + Vector3.up * h;
                float right = ground.Wall(mid, side, half), left = ground.Wall(mid, -side, half);
                if (right < 0f && left < 0f)
                {
                    // 从中间看不见，从边上看得见：正中有东西，从宽的那边过。
                    float fromRight = ground.Wall(mid + side * half, -side, half), fromLeft = ground.Wall(mid - side * half, side, half);
                    if (fromRight >= 0f || fromLeft >= 0f)
                    {
                        if (fromRight >= fromLeft) lo = Mathf.Max(lo, half - fromRight);
                        else hi = Mathf.Min(hi, fromLeft - half);
                    }
                    continue;
                }
                if (right >= 0f) hi = Mathf.Min(hi, right);
                if (left >= 0f) lo = Mathf.Max(lo, -left);
            }
            shut = hi - lo < Mathf.Min(0.5f, half);
            lo += Body;
            hi -= Body;
            return lo <= hi ? new Vector2(lo, hi) : Vector2.one * ((lo + hi) * 0.5f);
        }

        // s 前后一米里，横着能走的一段。离得越远越不碍事，绕过去的线才是弯的，不是折的。
        public void Span(int l, float s, out float left, out float right)
        {
            right = Mathf.Max(0f, Width[l] * 0.5f - Body);
            left = -right;
            var room = Room[l];
            if (room == null) return;
            var k = s / Length[l] * (room.Length - 1);
            int a = Mathf.Clamp(Mathf.FloorToInt(k - 2.6f), 0, room.Length - 1), b = Mathf.Clamp(Mathf.CeilToInt(k + 2.6f), 0, room.Length - 1);
            for (var i = a; i <= b; i++)
            {
                var off = Mathf.Max(0f, Mathf.Abs(i - k) - 0.6f);
                off *= off * 0.3f;
                left = Mathf.Max(left, room[i].x - off);
                right = Mathf.Min(right, room[i].y + off);
            }
            if (left > right) left = right = (left + right) * 0.5f;
        }

        public float Along(int l, Vector3 p) => Vector3.Dot(p - At[From[l]], Dir[l]);
        public float Aside(int l, Vector3 p) => Vector3.Dot(p - At[From[l]], Right(Dir[l]));
        public static Vector3 Right(Vector3 d) => new Vector3(d.z, 0f, -d.x);

        // 靠右走的人从边 l 拐进 k：自己那条线（离中线 out）和下一条线（离中线 into）在哪相交。early 是该早多少收住 l
        // （左拐要走过头，是负的），begin 是落在 k 上离开头多远。
        public void Corner(int l, int k, float out_, float into, out float early, out float begin)
        {
            Vector3 a = Dir[l], b = Dir[k];
            float cos = a.x * b.x + a.z * b.z, sin = a.z * b.x - a.x * b.z;       // 右拐为正
            early = begin = 0f;
            if (cos < -0.85f) return;                                             // 掉头
            if (Mathf.Abs(sin) < 0.35f && cos > 0f) early = begin = into * sin / (1f + cos);
            else
            {
                early = (into - out_ * cos) / sin;
                begin = (out_ - into * cos) / sin;
            }
            early = Mathf.Clamp(early, -3f, Length[l] * 0.45f);
            begin = Mathf.Clamp(begin, -3f, Length[k] * 0.45f);
        }

        // A*，把经过的边接到 way 后面。seed 让每个人有自己偏爱的路；back 是不想马上走回头的那条边。
        public bool Find(int from, int to, int seed, int back, List<int> way)
        {
            run++;
            count = 0;
            cost[from] = 0f;
            via[from] = -1;
            mark[from] = run;
            Push(from, 0f);
            while (count > 0)
            {
                var n = Pop(out var f);
                if (n == to) break;
                if (f > cost[n] + Vector3.Distance(At[n], At[to]) + 0.01f) continue;     // 旧的，已经有更近的走法
                for (var l = First[n]; l < First[n + 1]; l++)
                {
                    var taste = 1f + 0.45f * Town.Fixed(seed, Mathf.Min(l, Twin[l]));
                    var g = cost[n] + Length[l] * taste + (Zebra[l] != null ? 7f : 0f) + (l == back ? 40f : 0f) + (Shut[l] ? 80f : 0f);
                    var next = To[l];
                    if (mark[next] == run && cost[next] <= g) continue;
                    mark[next] = run;
                    cost[next] = g;
                    via[next] = l;
                    Push(next, g + Vector3.Distance(At[next], At[to]));
                }
            }
            if (mark[to] != run || from == to) return false;
            var start = way.Count;
            for (var n = to; via[n] >= 0; n = From[via[n]]) way.Add(via[n]);
            way.Reverse(start, way.Count - start);
            return true;
        }

        void Push(int n, float f)
        {
            if (count >= heap.Length) return;
            var i = count++;
            while (i > 0)
            {
                var up = (i - 1) / 2;
                if (rank[up] <= f) break;
                heap[i] = heap[up];
                rank[i] = rank[up];
                i = up;
            }
            heap[i] = n;
            rank[i] = f;
        }

        int Pop(out float f)
        {
            var top = heap[0];
            f = rank[0];
            var n = heap[--count];
            var r = rank[count];
            var i = 0;
            while (true)
            {
                var k = i * 2 + 1;
                if (k >= count) break;
                if (k + 1 < count && rank[k + 1] < rank[k]) k++;
                if (rank[k] >= r) break;
                heap[i] = heap[k];
                rank[i] = rank[k];
                i = k;
            }
            heap[i] = n;
            rank[i] = r;
            return top;
        }
    }

    // ---------------------------------------------------------------- 穿什么

    // 路人的模型和配色：按身份挑，眼前尽量不重样。没读进来的先不给，排队在后台读。
    sealed class Wardrobe
    {
        readonly Func<string, List<PersonLook>> cast;
        readonly Func<string, Awaitable> load;
        readonly Func<float> thin;                 // 学生里几成换了夏季校服
        readonly HashSet<string> wanted = new HashSet<string>();
        readonly Dictionary<string, List<string>> racks = new Dictionary<string, List<string>>();
        readonly Dictionary<string, int> worn = new Dictionary<string, int>();
        readonly HashSet<string> ready = new HashSet<string>();
        readonly List<string> queue = new List<string>();
        bool loading;

        public Wardrobe(Func<string, List<PersonLook>> cast, Func<string, Awaitable> load, Func<float> thin)
        {
            this.cast = cast;
            this.load = load;
            this.thin = thin;
        }

        public static string Look(string key) => key.IndexOf(':') is var i && i < 0 ? key : key.Substring(0, i);
        public static string Variant(string key) => key.IndexOf(':') is var i && i < 0 ? null : key.Substring(i + 1);

        List<string> Rack(string who)
        {
            if (racks.TryGetValue(who, out var rack)) return rack;
            racks[who] = rack = new List<string>();
            var looks = cast(who);
            if (looks == null || looks.Count == 0) Debug.LogError($"没有「{who}」身份的路人模型（Resources/World/People/ 里 crowd 为真、who 含 {who} 的）：街上不会有这种人");
            else
                foreach (var l in looks)
                {
                    if (l.variants == null || l.variants.Length == 0) rack.Add(l.id);
                    else foreach (var v in l.variants) rack.Add(l.id + ":" + v);          // 头一套就是本来的样子，不另算
                    Want(l.id);
                }
            return rack;
        }

        void Want(string look)
        {
            if (wanted.Add(look)) queue.Add(look);
        }

        // 同一个人的夏季校服，换色照旧；没有就是原来那身。
        static string Cool(string key) => Outfits.Cool(Look(key)) + key.Substring(Look(key).Length);
        static string Whom(string key) => Outfits.Who(Look(key));

        public async Awaitable All()
        {
            foreach (var who in Crowd.Kinds)
                foreach (var key in Rack(who))
                    if (thin() > 0f) Want(Look(Cool(key)));
            while (queue.Count > 0 || loading)
                if (loading) await Awaitable.NextFrameAsync();
                else await Next();
        }

        async Awaitable Next()
        {
            var look = queue[0];
            queue.RemoveAt(0);
            loading = true;
            try { await load(look); }
            catch (Exception e) { Debug.LogException(e); }
            loading = false;
            ready.Add(look);
        }

        async void Fetch() => await Next();

        // 挑一身；都没读好返回 null。near 里正穿着的先不用。
        public string Pick(string who, Town town, Vector3 at)
        {
            var rack = Rack(who);
            var part = thin();
            var cool = part > 0f && town.Luck(part);
            if (cool) foreach (var key in rack) Want(Look(Cool(key)));
            if (queue.Count > 0 && !loading) Fetch();
            string best = null;
            var least = float.MaxValue;
            foreach (var plain in rack)
            {
                var key = cool ? Cool(plain) : plain;
                if (!ready.Contains(Look(key))) continue;
                worn.TryGetValue(key, out var used);
                var score = used * 3f + town.Roll(0f, 2f);
                foreach (var p in town.People)
                    if (p.Figure != null && p.Look.Length > 0 && (p.At - at).sqrMagnitude < 900f && Whom(p.Look) == Whom(key)) score += p.Look == key ? 3f : 1f;
                if (score >= least) continue;
                least = score;
                best = key;
            }
            if (best != null) worn[best] = worn.TryGetValue(best, out var n) ? n + 1 : 1;
            return best;
        }

        public void Back(string key)
        {
            if (worn.TryGetValue(key, out var n)) worn[key] = Mathf.Max(0, n - 1);
        }
    }

    // ---------------------------------------------------------------- 路人

    // 几个人（或一个人）走的一条路。
    sealed class Route
    {
        public readonly List<int> Links = new List<int>();
        public readonly List<Walker> Party = new List<Walker>();
        public int Pass = -1;                      // 放行到第几段：红绿灯、斑马线
        public float Asked = -1f, Delay;           // 什么时候到的路边；看到能走以后慢几拍
        public int Seed;
        public bool Lost;                          // 走到头了，等着再给一段
        public bool Errand;                        // 有名字的人去办事：到了就到了，不再给路
        public Walker Lead => Party[0];
    }

    class Walker : Person
    {
        public Route Route;
        public int Leg;                            // 走在第几段上
        public int Place;                          // 结伴时第几个
        public float Pace = 1.35f, Side = 0.6f, Margin;   // 走多快、靠右多少（0 正中 1 贴边）、等灯时离路沿多远
        public float Rest, RestYaw, NextRest = 30f;       // 还要停多久、停下时朝哪、多久以后再停
        public float Dash, NextDash = 20f;                // 小孩跑两步
        public readonly List<Person> Blocks = new List<Person>();    // 前面站着不动的人，隔一会儿看一次
        public float BlocksNext;
        public Vector3 Mark;                       // 上次还在动的时候在哪；一直挤不出去（Jam 秒）就不再让站着的人挡住
        public float Jam, Squeeze;
        public Vector3? Final;                     // 路网走完以后直走到这里
        public bool Arrived;
    }

    sealed class Crowd : IDisposable
    {
        public static readonly string[] Kinds = { "student", "adult", "elder", "child", "staff" };
        const string Letters = "saecw";

        const int MostWalkers = 54, MostPosts = 26;
        const float Far = 78f, Gone = 96f;                     // 在这么近里放人；再远就收掉
        const float Open = 62f, OpenStill = 56f;               // 这么远的地方，在画面里出现也看不出来；站着的更不显眼
        const float Stay = 72f;                                // 位子上的人到这么远

        // 平日每个街区（160 米见方）里走动的人数，依次是早晨、上课、午休、放学后、晚上、深夜：s 学生 a 大人 e 老人 c 小孩 w 当班的。
        static readonly string[] Walking =
        {
            "sakura:        s16 a5 e3 c2 / a4 e4 c1 w2 / a7 s5 e3 / s16 a5 c3 e2 / a6 s3 / a1",
            "campus_main:   s16 w1 / s2 w1 / s18 w1 / s11 w1 / s1 w1 / ",
            "campus_sports: s7 / s6 / s12 / s14 / s2 / ",
            "shopping:      a6 s3 w4 e2 / a12 e5 c2 w4 / a16 e3 s2 w4 c2 / s18 a12 c4 e2 w4 / a18 s8 w4 c1 / a3 w1",
            "station:       a14 s8 w2 / a10 e3 w1 / a12 e2 w1 / s10 a14 w2 / a18 s4 w2 / a3",
            "oldtown:       e4 a3 w3 / e6 a5 w3 / a8 e4 w4 / s6 a7 e3 w5 / a20 s8 w6 e4 c3 / a6 w3",
            "residential:   s7 a7 e4 c4 / e5 a4 c3 w1 / a4 e4 c3 / s6 a6 c6 e4 / a8 e2 s3 / a1",
            "riverside:     e6 a4 s2 / e6 a3 c3 / a6 e4 c3 / s8 c6 e4 a4 / a6 e2 s3 / ",
            "shrine:        e4 a1 / e4 a4 / e3 a4 / s5 a3 e3 / a2 / ",
        };

        // 往哪去：每种人每个时段想去的街区和分量。没写的就在本街区转。
        static readonly string[] Heading =
        {
            "student: campus_main 8 campus_sports 1 / campus_main 3 campus_sports 1 / campus_main 6 campus_sports 3 sakura 1 / shopping 5 station 3 residential 2 riverside 1.5 oldtown 1 sakura 1 shrine 0.5 / residential 4 station 3 oldtown 2 shopping 1 / residential 1",
            "adult: station 5 shopping 3 residential 1 / shopping 4 station 3 oldtown 1 sakura 1 riverside 1 / shopping 4 station 2 oldtown 2 sakura 1 riverside 1 / shopping 3 station 2 residential 2 / residential 4 oldtown 4 station 2 shopping 2 / residential 2 station 1",
            "elder: riverside 4 shrine 2 residential 2 / riverside 3 shrine 2 oldtown 2 residential 1 / oldtown 2 riverside 2 residential 2 / residential 3 riverside 2 shrine 1 / residential 2 / residential 1",
            "child: sakura 4 residential 2 / residential 3 riverside 2 / riverside 3 residential 2 / residential 4 riverside 3 shopping 1 / residential 1 oldtown 1 / residential 1",
        };

        // 室内各时段位子上坐了几成。没写的房间按 0.35 算。
        static readonly string[] Indoors =
        {
            "corridor_2f:  0.7 0.05 0.8 0.6 0 0", "classroom_2c: 0.5 0.95 0.5 0.3 0 0", "council: 0.2 0 0.4 0.8 0.1 0", "library: 0.1 0.15 0.4 0.6 0 0",
            "infirmary: 0.2 0.3 0.3 0.2 0 0", "canteen: 0.1 0.05 0.95 0.15 0 0", "gym: 0.2 0.7 0.3 0.8 0.1 0", "club_music: 0 0 0.3 0.9 0.1 0", "club_ai: 0 0 0.4 0.9 0.2 0",
            "conbini: 0.6 0.3 0.7 0.7 0.5 0.3", "bookshop: 0 0.3 0.4 0.6 0.3 0", "phone_shop: 0 0.4 0.4 0.6 0.4 0", "homeware: 0 0.4 0.4 0.5 0.3 0", "accessory: 0 0.3 0.4 0.7 0.4 0",
            "boutique: 0 0.3 0.4 0.6 0.4 0", "cafe: 0.4 0.4 0.6 0.7 0.5 0.3", "arcade: 0 0.2 0.3 0.9 0.8 0.1", "ramen: 0 0.2 0.8 0.5 0.95 0.8", "bakery: 0.8 0.4 0.6 0.6 0.2 0",
            "player_home: 0 0 0 0 0 0", "train_inside: 0.95 0.4 0.4 0.8 0.8 0.2",
        };

        readonly Town town;
        readonly Func<string, IFigure> dress;
        readonly float[][][] walking;              // 街区、时段、身份
        readonly (int Area, float Part)[][][] heading;   // 身份、时段
        readonly float[] indoors;
        readonly List<Walker> walkers = new List<Walker>();
        readonly List<Post> posts = new List<Post>();
        readonly List<Route> waiting = new List<Route>();
        readonly List<int> active = new List<int>();          // 玩家附近的边，只记一个方向
        readonly float[] have, want, near;                    // 街区 x 身份；near 每个街区有多少路在附近
        readonly List<int> scratch = new List<int>(), unmeasured = new List<int>();
        float tally, tend;
        int turn;
        bool settling;

        public readonly Wardrobe Wardrobe;
        public IReadOnlyList<Walker> Walkers => walkers;

        public Crowd(Town town, Wardrobe wardrobe, Func<string, IFigure> dress)
        {
            this.town = town;
            this.dress = dress;
            Wardrobe = wardrobe;
            var areas = town.Map.InArea.Length;
            have = new float[areas * Kinds.Length];
            want = new float[areas * Kinds.Length];
            near = new float[areas];
            walking = new float[areas][][];
            heading = new (int, float)[Kinds.Length][][];
            indoors = new float[Town.Slots.Length];
            if (town.City) Tables();
            else
            {
                for (var i = 0; i < indoors.Length; i++) indoors[i] = 0.35f;
                foreach (var row in Indoors)
                    if (row.StartsWith(town.Id + ":", StringComparison.Ordinal))
                        for (var i = 0; i < indoors.Length; i++) indoors[i] = Number(row.Substring(town.Id.Length + 1).Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries)[i]);
            }
            Posts();
        }

        static float Number(string text) => float.Parse(text, System.Globalization.CultureInfo.InvariantCulture);

        void Tables()
        {
            foreach (var row in Walking)
            {
                var colon = row.IndexOf(':');
                var area = Array.FindIndex(Places.Districts, d => d.Key == row.Substring(0, colon));
                var slots = row.Substring(colon + 1).Split('/');
                walking[area] = new float[slots.Length][];
                for (var i = 0; i < slots.Length; i++)
                {
                    walking[area][i] = new float[Kinds.Length];
                    foreach (var word in slots[i].Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries))
                        walking[area][i][Letters.IndexOf(word[0])] = Number(word.Substring(1));
                }
            }
            foreach (var row in Heading)
            {
                var colon = row.IndexOf(':');
                var slots = row.Substring(colon + 1).Split('/');
                var who = heading[Array.IndexOf(Kinds, row.Substring(0, colon))] = new (int, float)[slots.Length][];
                for (var i = 0; i < slots.Length; i++)
                {
                    var words = slots[i].Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries);
                    who[i] = new (int, float)[words.Length / 2];
                    for (var k = 0; k < who[i].Length; k++) who[i][k] = (Array.FindIndex(Places.Districts, d => d.Key == words[k * 2]), Number(words[k * 2 + 1]));
                }
            }
        }

        // ---------------------------------------------------------------- 每帧

        public void Step(float dt)
        {
            town.Now += dt;
            if (town.City)
            {
                if ((tally -= dt) <= 0f) { tally = 0.4f; Tally(); }
                Plan();
                Measure(1);
            }
            for (var i = 0; i < walkers.Count; i++) Walk(walkers[i], dt);
            Apart(dt);
            for (var i = 0; i < walkers.Count; i++) Finish(walkers[i], dt);
            if (town.City)
            {
                Cull();
                Usher();
                if (walkers.Count < MostWalkers) Fill(false);
            }
            if ((tend -= dt) <= 0f || settling) { tend = 0.3f; Tend(); }
            for (var i = 0; i < posts.Count; i++)
                if (posts[i].Who != null) Idle(posts[i], dt);
            settling = false;
        }

        // 一次摆满，不管镜头看不看得见。
        public void Settle()
        {
            settling = true;
            for (var i = walkers.Count - 1; i >= 0; i--)
                if (walkers[i].Place == 0 && !walkers[i].Route.Errand) Drop(walkers[i].Route);
            foreach (var p in posts) if (p.Who != null && !p.Claimed) Vacate(p);
            Tend();
            if (town.City)
            {
                Tally();
                Measure(unmeasured.Count);
                for (var i = 0; i < 160 && walkers.Count < MostWalkers; i++) Fill(true);
            }
            settling = false;
        }

        // ---------------------------------------------------------------- 该有多少人

        void Tally()
        {
            var map = town.Map;
            var focus = town.Hero.At + Track.Flat(town.Eye.Forward) * 10f;
            active.Clear();
            Array.Clear(near, 0, near.Length);
            Array.Clear(have, 0, have.Length);
            for (var l = 0; l < map.From.Length; l++)
            {
                if (l > map.Twin[l]) continue;
                var mid = (map.At[map.From[l]] + map.At[map.To[l]]) * 0.5f;
                if (Track.Flat(mid - focus).sqrMagnitude > (Far + 6f) * (Far + 6f)) continue;
                active.Add(l);
                if (map.Room[l] == null && Track.Flat(mid - town.Hero.At).sqrMagnitude < 2500f && !unmeasured.Contains(l)) unmeasured.Add(l);
                near[map.Area[map.From[l]]] += map.Weight(l);
            }
            foreach (var w in walkers)
                if (!w.Route.Errand) have[AreaOf(w) * Kinds.Length + Array.IndexOf(Kinds, w.Who)]++;
            var total = 0f;
            for (var a = 0; a < near.Length; a++)
            {
                var part = map.Size[a] > 0f ? near[a] / map.Size[a] : 0f;
                for (var k = 0; k < Kinds.Length; k++) total += want[a * Kinds.Length + k] = part * Density(a, k);
            }
            if (total <= MostWalkers) return;
            for (var i = 0; i < want.Length; i++) want[i] *= MostWalkers / total;
        }

        void Measure(int most)
        {
            for (; most > 0 && unmeasured.Count > 0; most--)
            {
                town.Map.Measure(unmeasured[unmeasured.Count - 1], town.Ground);
                unmeasured.RemoveAt(unmeasured.Count - 1);
            }
        }

        int AreaOf(Walker w) => town.Map.Area[town.Map.From[w.Route.Links[Mathf.Min(w.Leg, w.Route.Links.Count - 1)]]];

        float Density(int area, int kind)
        {
            if (walking[area] == null) return 0f;
            var n = walking[area][town.SlotIndex][kind];
            var who = Kinds[kind];
            if (town.Weekend)
            {
                var campus = Places.Districts[area].Key.StartsWith("campus", StringComparison.Ordinal);
                n *= who == "student" ? campus ? 0.2f : 0.45f : who == "adult" ? 1.25f : who == "child" ? 1.6f : 1f;
            }
            // 上课铃快响了，路上的学生越来越少；深夜一点以后几乎没人。
            if (who == "student" && !town.Weekend && town.Minutes > 500 && town.Minutes < 515) n *= 0.6f;
            if (town.Minutes >= 60 && town.Minutes < 300) n *= 0.4f;
            if (town.Raining) n *= who == "child" || who == "elder" ? 0.4f : 0.7f;
            return n;
        }

        // ---------------------------------------------------------------- 放人、收人

        // 找最缺的一种，在看不见的地方放一个（或一伙）。
        void Fill(bool anywhere)
        {
            var worst = -1;
            var lack = 0.5f;
            for (var i = 0; i < want.Length; i++)
            {
                var d = want[i] - have[i];
                if (d <= lack || near[i / Kinds.Length] <= 0f) continue;
                lack = d;
                worst = i;
            }
            if (worst < 0) return;
            int area = worst / Kinds.Length, kind = worst % Kinds.Length;
            var map = town.Map;
            for (var n = 0; n < (anywhere ? 12 : 5); n++)
            {
                var l = Pick(area);
                if (l < 0) return;
                var s = town.Roll(0f, map.Length[l]);
                var at = Vector3.Lerp(map.At[map.From[l]], map.At[map.To[l]], s / map.Length[l]);
                var away = Track.Flat(at - town.Hero.At).magnitude;
                if (map.Zebra[l] != null || map.Bare[l] || away > Far || away < (anywhere ? 3.5f : 16f)) continue;
                if (!anywhere && away < Open && !town.Eye.Hidden(at, town.Ground)) continue;
                if (Crowded(at) || closed && Inside(at)) continue;
                Begin(Kinds[kind], area, l, s);
                have[worst]++;                                                       // 没放成也算一个，不然每帧都挑同一种；Tally 每 0.4 秒会重数
                return;
            }
        }

        // 按路的宽窄长短挑一段；玩家身边的几条街多摊一些，不然一圈人都在隔壁楼后面。
        int Pick(int area)
        {
            var map = town.Map;
            var total = 0f;
            foreach (var l in active) if (map.Area[map.From[l]] == area) total += Pull(l);
            var r = town.Roll(0f, total);
            foreach (var l in active)
            {
                if (map.Area[map.From[l]] != area) continue;
                r -= Pull(l);
                if (r <= 0f) return l;
            }
            return -1;
        }

        float Pull(int l)
        {
            var map = town.Map;
            float x = (map.At[map.From[l]].x + map.At[map.To[l]].x) * 0.5f - town.Hero.At.x, z = (map.At[map.From[l]].z + map.At[map.To[l]].z) * 0.5f - town.Hero.At.z;
            return map.Weight(l) * (1f + 2.5f * Mathf.Clamp01((60f - Mathf.Sqrt(x * x + z * z)) / 40f));
        }

        bool Crowded(Vector3 at)
        {
            foreach (var p in town.People) if ((p.At - at).sqrMagnitude < 2.2f) return true;
            return false;
        }

        // 从边 l 的 s 处出发，带上路和同伴。
        bool Begin(string who, int area, int l, float s)
        {
            var map = town.Map;
            var route = new Route { Seed = town.Dice.Next() };
            var goal = Goal(who, area);
            scratch.Clear();
            // 一半人的路从玩家跟前过，街上才有来有往。
            var past = town.Luck(0.5f) ? map.Net.Near(town.Hero.At + Track.Flat(town.Eye.Forward) * 12f, 20f) : -1;
            if (past >= 0 && past != goal && map.Find(map.From[l], past, route.Seed, -1, scratch) && !map.Find(past, goal, route.Seed, map.Twin[scratch[scratch.Count - 1]], scratch)) scratch.Clear();
            if (scratch.Count == 0 && !map.Find(map.From[l], goal, route.Seed, -1, scratch)) return false;
            if (scratch[0] != l)
            {
                l = map.Twin[l];
                s = map.Length[l] - s;
                route.Links.Add(l);
            }
            route.Links.AddRange(scratch);
            var size = Company(who);
            for (var i = 0; i < size; i++)
            {
                var kind = i == 0 || who != "adult" && who != "elder" || !town.Luck(0.3f) || !Children ? who : "child";     // 大人牵着孩子
                var w = new Walker { Who = kind, Place = i, Route = route, Side = town.Roll(0.35f, 0.9f), Margin = town.Roll(0.05f, 0.7f) };
                w.Pace = Speed(kind);
                w.NextRest = town.Roll(10f, 70f);
                w.NextDash = town.Roll(5f, 25f);
                route.Party.Add(w);
                if (!Wear(w, map.At[map.From[l]] + map.Dir[l] * s)) { route.Party.Remove(w); break; }
                walkers.Add(w);
                town.People.Add(w);
            }
            if (route.Party.Count == 0) return false;
            var pace = route.Lead.Pace;
            foreach (var w in route.Party)
            {
                pace = Mathf.Min(pace, w.Pace);
                Set(w, 0, s);
                w.Posing = w.Pace > 2.5f ? null : Manner(route.Party.Count > 1 ? "stroll" : "walk", w, "");
                w.Figure?.Pose(w.Posing);
            }
            foreach (var w in route.Party) w.Pace = pace;
            if (route.Party.Count > 1)
            {
                var chat = new Chat { Next = town.Roll(0f, 3f) };
                foreach (var w in route.Party) { chat.With.Add(w); w.Chat = chat; }
            }
            return true;
        }

        bool Children => walking.Length > 1 && town.SlotIndex < 5;

        int Company(string who)
        {
            var chance = who == "student" ? town.SlotIndex >= 2 && town.SlotIndex <= 4 ? 0.45f : 0.32f : who == "staff" ? 0f : who == "child" ? 0.4f : 0.2f;
            if (!town.Luck(chance) || walkers.Count >= MostWalkers - 2) return 1;
            return town.Luck(who == "student" ? 0.35f : 0.1f) ? 3 : 2;
        }

        float Speed(string who)
        {
            switch (who)
            {
                case "elder": return town.Roll(0.82f, 1.02f);
                case "child": return town.Roll(1.15f, 1.45f);
                // 早上赶着上班上学，快迟到的学生用跑的。
                case "student": return !town.Weekend && town.Minutes > 498 && town.Minutes < 512 && town.Luck(0.6f) ? town.Roll(3.3f, 4.1f) : town.Roll(1.2f, 1.5f);
                case "adult": return town.Roll(1.22f, town.SlotIndex == 0 ? 1.72f : 1.52f);
                default: return town.Roll(1.2f, 1.45f);
            }
        }

        bool Wear(Person p, Vector3 at)
        {
            if (dress == null) return true;
            var key = Wardrobe.Pick(p.Who, town, at);
            if (key == null) return false;
            p.Figure = dress(key);
            if (p.Figure == null) { Wardrobe.Back(key); return false; }
            p.Look = key;
            p.Figure.Root.localScale = Vector3.one * town.Roll(0.965f, 1.035f);
            p.Figure.Shown = true;
            return true;
        }

        void Undress(Person p)
        {
            town.People.Remove(p);
            p.Chat?.With.Remove(p);
            if (p.Chat != null && p.Chat.Speaker == p) p.Chat.Speaker = null;
            if (p.Figure == null) return;
            p.Figure.Talking = false;
            p.Figure.LookAt(null);
            p.Figure.Pose(null);
            p.Figure.Root.localScale = Vector3.one;
            p.Figure.Dispose();
            p.Figure = null;
            Wardrobe.Back(p.Look);
        }

        void Drop(Route route)
        {
            foreach (var w in route.Party)
            {
                walkers.Remove(w);
                Undress(w);
            }
            waiting.Remove(route);
        }

        // 放到第 leg 段的 s 处。
        public void Set(Walker w, int leg, float s)
        {
            var map = town.Map;
            var l = w.Route.Links[leg];
            w.Leg = leg;
            w.At = Vector3.Lerp(map.At[map.From[l]], map.At[map.To[l]], s / map.Length[l]) + WalkMap.Right(map.Dir[l]) * Lane(w, l, s);
            w.Yaw = Mathf.Atan2(map.Dir[l].x, map.Dir[l].z) * Mathf.Rad2Deg;
            w.Velocity = map.Dir[l] * w.Pace;
            w.Speed = w.Pace;
            w.Lift = w.LiftTo = w.LiftNext = 0f;
            Settled(w);
        }

        void Settled(Person p)
        {
            if (p.Figure == null) return;
            p.Figure.Root.SetPositionAndRotation(p.At, Quaternion.Euler(0f, p.Yaw, 0f));
            if (p.Figure is CrowdFigure light) light.Placed();
            else if (p.Figure is Figure full) full.Placed();
        }

        // 走远了，或者在镜头外又多出来了：收掉。每帧看几个。
        void Cull()
        {
            if (walkers.Count == 0) return;
            for (var n = 0; n < 3; n++)
            {
                turn = (turn + 1) % walkers.Count;
                var route = walkers[turn].Route;
                if (route.Errand) continue;
                var nearest = float.MaxValue;
                var unseen = float.MaxValue;
                foreach (var w in route.Party)
                {
                    nearest = Mathf.Min(nearest, Track.Flat(w.At - town.Hero.At).magnitude);
                    unseen = Mathf.Min(unseen, w.Unseen);
                }
                if (nearest < Gone && (nearest < 46f || unseen < 1.5f) && !(nearest > 22f && unseen > 3f && Spare(route.Lead))) continue;
                Drop(route);
                if (walkers.Count == 0) return;
            }
        }

        bool Spare(Walker w)
        {
            var i = AreaOf(w) * Kinds.Length + Array.IndexOf(Kinds, w.Who);
            if (have[i] < want[i] + 1.5f) return false;
            have[i]--;
            return true;
        }

        // ---------------------------------------------------------------- 去哪

        int Goal(string who, int area)
        {
            var map = town.Map;
            var kind = Array.IndexOf(Kinds, who);
            var to = area;
            if (heading[kind] != null)
            {
                var list = heading[kind][town.SlotIndex];
                var total = 0f;
                foreach (var (_, part) in list) total += part;
                var r = town.Roll(0f, total * 1.15f);          // 有一点人哪也不去，就在附近
                foreach (var (a, part) in list)
                {
                    r -= part;
                    if (r > 0f) continue;
                    to = a;
                    break;
                }
            }
            if (map.InArea[to].Count == 0) to = area;
            return map.InArea[to][town.Dice.Next(map.InArea[to].Count)];
        }

        // 每帧给一条路接下一程。
        void Plan()
        {
            if (waiting.Count == 0) return;
            var route = waiting[0];
            waiting.RemoveAt(0);
            route.Lost = false;
            var map = town.Map;
            var last = route.Links[route.Links.Count - 1];
            var from = map.To[last];
            for (var i = 0; i < 3; i++)
                if (map.Find(from, Goal(route.Lead.Who, map.Area[from]), route.Seed + i, map.Twin[last], route.Links)) return;
            // 这一片和外面不通：能走几步是几步，走不动就掉头。
            for (var i = 0; i < 8; i++)
            {
                int n = map.To[route.Links[route.Links.Count - 1]], back = map.Twin[route.Links[route.Links.Count - 1]], many = map.First[n + 1] - map.First[n];
                var next = map.First[n] + town.Dice.Next(many);
                if (next == back && many > 1) next = map.First[n] + (next - map.First[n] + 1) % many;
                route.Links.Add(next);
            }
        }

        // ---------------------------------------------------------------- 走

        // 走在边 l 上时想离中线多远，右边为正。结伴的并排，路窄就前后走。
        float Offset(Walker w, int l)
        {
            var half = town.Map.Width[l] * 0.5f - 0.36f;
            if (half <= 0.05f) return 0f;
            var party = w.Route.Party.Count;
            if (party == 1 || !Abreast(w.Route, l)) return half * w.Route.Lead.Side;
            var right = Mathf.Min(half, half * w.Route.Lead.Side + (party - 1) * 0.36f);
            return Mathf.Max(-half, right - w.Place * 0.74f);
        }

        // 走到 s 处实际离中线多远：让开树和灯杆，绕过站着的人。
        float Lane(Walker w, int l, float s)
        {
            var map = town.Map;
            map.Span(l, s, out var left, out var right);
            var want = Mathf.Clamp(Offset(w, l), left, right);
            if (w.Blocks.Count == 0) return want;
            var best = want;
            var least = float.MaxValue;
            // 原来的位置、每个人的左边和右边，挑不挡路又偏得最少的。
            for (var i = -1; i < w.Blocks.Count * 2; i++)
            {
                var o = want;
                if (i >= 0 && !Beside(w, l, s, w.Blocks[i / 2], (i & 1) == 0, out o)) continue;
                var over = Mathf.Max(0f, Mathf.Max(o - right, left - o));
                var score = Mathf.Abs(o - want) + over * 6f;
                foreach (var p in w.Blocks)
                    if (Taper(l, s, p, w, out var at, out var room)) score += Mathf.Max(0f, room - Mathf.Abs(o - at) - 0.01f) * 8f;
                if (score >= least) continue;
                least = score;
                best = o;
            }
            return Mathf.Clamp(best, left - 0.15f, right + 0.15f);
        }

        // p 在边 l 的 s 附近占多宽；离开一截以后慢慢不算。
        bool Taper(int l, float s, Person p, Walker w, out float at, out float room)
        {
            at = town.Map.Aside(l, p.At);
            var far = Mathf.Abs(town.Map.Along(l, p.At) - s);
            room = (p.Radius + w.Radius + (p.Free ? 0.34f : 0.2f)) * Mathf.Clamp01((1.9f - far) / 1.1f);
            return room > 0.05f;
        }

        bool Beside(Walker w, int l, float s, Person p, bool right, out float o)
        {
            var near = Taper(l, s, p, w, out var at, out var room);
            o = at + (right ? room : -room);
            return near;
        }

        bool Abreast(Route r, int l) => town.Map.Width[l] > 1.1f + r.Party.Count * 0.72f;

        // 走到这一段离开头多远的地方该拐进下一段。
        float End(Walker w, int leg)
        {
            var map = town.Map;
            var l = w.Route.Links[leg];
            if (leg + 1 >= w.Route.Links.Count) return map.Length[l];
            var k = w.Route.Links[leg + 1];
            map.Corner(l, k, Offset(w, l), Offset(w, k), out var early, out _);
            return map.Length[l] - early;
        }

        float Start(Walker w, int leg)
        {
            if (leg == 0) return 0f;
            int l = w.Route.Links[leg - 1], k = w.Route.Links[leg];
            town.Map.Corner(l, k, Offset(w, l), Offset(w, k), out _, out var begin);
            return begin;
        }

        // 这一段走完了：到了该拐的地方，或者让人时抄了近路，在下一段上已经走出来一截。
        bool Turned(Walker w, float s)
        {
            var end = End(w, w.Leg);
            if (s >= end - 0.02f) return true;
            var map = town.Map;
            int l = w.Route.Links[w.Leg], k = w.Route.Links[w.Leg + 1];
            return s > end - 2.5f && Vector3.Dot(map.Dir[l], map.Dir[k]) > -0.85f && map.Along(k, w.At) > Start(w, w.Leg + 1) + 0.4f;
        }

        // 顺着自己那条线往前 reach 米的地方。
        Vector3 Ahead(Walker w, float s, float reach)
        {
            var map = town.Map;
            var links = w.Route.Links;
            var leg = w.Leg;
            while (true)
            {
                var l = links[leg];
                var end = End(w, leg);
                if (s + reach <= end || leg + 1 >= links.Count)
                {
                    if (s + reach > end && w.Final.HasValue && leg + 1 >= links.Count) return w.Final.Value;
                    return map.At[map.From[l]] + map.Dir[l] * Mathf.Min(s + reach, map.Length[l] + 4f) + WalkMap.Right(map.Dir[l]) * Lane(w, l, s + reach);
                }
                reach -= Mathf.Max(0f, end - s);
                leg++;
                s = Start(w, leg);
            }
        }

        public void Walk(Walker w, float dt)
        {
            var map = town.Map;
            var r = w.Route;
            if (w.Arrived) { w.Velocity = Vector3.zero; return; }
            var s = map.Along(r.Links[w.Leg], w.At);
            while (w.Leg + 1 < r.Links.Count && Turned(w, s))
            {
                w.Leg++;
                s = map.Along(r.Links[w.Leg], w.At);
            }
            var l = r.Links[w.Leg];
            var top = w.Rest > 0f ? 0f : w.Pace;
            var final = false;
            if (w.Leg + 1 >= r.Links.Count)
            {
                var left = map.Length[l] - s;
                if (r.Errand)
                {
                    final = w.Final.HasValue && left < 0.8f;
                    if (final || !w.Final.HasValue) left = Track.Flat((w.Final ?? map.At[map.To[l]]) - w.At).magnitude;
                    if (left < 0.12f) { w.Arrived = true; w.Velocity = Vector3.zero; return; }
                    top = Mathf.Min(top, 0.25f + left * 1.6f);
                }
                else
                {
                    if (left < 14f && !r.Lost && w.Place == 0) { r.Lost = true; waiting.Add(r); }
                    top = Mathf.Min(top, Mathf.Max(0f, left - 0.2f) * 1.5f);
                }
            }
            // 台阶、坡上慢一点。
            var grade = Mathf.Abs(map.At[map.To[l]].y - map.At[map.From[l]].y) / map.Length[l];
            top *= 1f - 0.5f * Mathf.Clamp01((grade - 0.08f) / 0.5f);

            if (r.Party.Count > 1) top = Together(w, s, top);
            if (w.Dash > 0f && w.Rest <= 0f) { w.Dash -= dt; top *= 2.1f; }
            top = Gate(w, s, top);

            if (town.Now > w.BlocksNext) Notice(w);
            var target = final ? w.Final.Value : Ahead(w, s, 1.15f + w.Speed * 0.3f);
            var way = Track.Flat(target - w.At);
            way = way.sqrMagnitude > 0.0025f ? way.normalized : map.Dir[l];
            var go = Vector3.zero;
            if (top > 0.02f)
            {
                // 正前方被挡住时往前迈不开，但往旁边那一步照走，不然就顶在那里。
                var side = Dodge(w, way, l, out var slow);
                go = way * (top * slow) + WalkMap.Right(way) * (side * Mathf.Min(1f, 0.45f + top));
                var most = Mathf.Max(top, 0.5f);
                if (go.sqrMagnitude > most * most) go = go.normalized * most;
            }
            Stuck(w, top, dt);
            w.Velocity = Vector3.MoveTowards(w.Velocity, go, (go.sqrMagnitude < w.Velocity.sqrMagnitude ? 5.5f : 3.6f) * dt * Mathf.Max(1f, w.Pace / 1.6f));
            w.At += w.Velocity * dt;

            // 别走到路外面去；拐角处两段路叠着，不夹。
            s = map.Along(l, w.At);
            var half = map.Width[l] * 0.5f;
            if (!final && s > half && s < map.Length[l] - half)
            {
                map.Span(l, s, out var left, out var right);
                var o = map.Aside(l, w.At);
                w.At += WalkMap.Right(map.Dir[l]) * Mathf.Clamp(Mathf.Clamp(o, left - 0.1f, right + 0.1f) - o, -1.6f * dt, 1.6f * dt);
            }
            w.At.y = Mathf.LerpUnclamped(map.At[map.From[l]].y, map.At[map.To[l]].y, Mathf.Clamp01(s / map.Length[l]));
            if (final) w.At.y = Mathf.Lerp(w.Final.Value.y, w.At.y, Mathf.Clamp01(Track.Flat(w.Final.Value - w.At).magnitude / 0.8f));
            Pause(w, s, dt);
        }

        // 想走却半天没挪窝：夹在两个聊天的人中间、被挤进了角落。侧着身子挤过去，不然会一直顶在那里。
        void Stuck(Walker w, float top, float dt)
        {
            w.Squeeze -= dt;
            if (top < 0.25f || (w.At - w.Mark).sqrMagnitude > 0.09f) { w.Mark = w.At; w.Jam = 0f; return; }
            if ((w.Jam += dt) < 1.6f) return;
            w.Jam = 0f;
            w.Squeeze = 1.4f;
        }

        // 前面有谁站着不动。
        void Notice(Walker w)
        {
            w.BlocksNext = town.Now + town.Roll(0.2f, 0.3f);
            w.Blocks.Clear();
            for (var i = -2; i < town.People.Count && w.Blocks.Count < 8; i++)
            {
                var p = i == -2 ? town.Hero : i == -1 ? town.Friend : town.People[i];
                if (p == null || p == w || !(p.Still || p.Velocity.sqrMagnitude < 0.05f) || p is Walker mate && (mate.Route == w.Route || !mate.Still)) continue;
                float dx = p.At.x - w.At.x, dz = p.At.z - w.At.z;
                if (dx * dx + dz * dz < 36f && Mathf.Abs(p.At.y - w.At.y) < 1.6f) w.Blocks.Add(p);
            }
        }

        // 结伴的：落后的赶两步，走在前头的等一等。
        float Together(Walker w, float s, float top)
        {
            var lead = w.Route.Lead;
            if (w.Place == 0)
            {
                var worst = 0f;
                for (var i = 1; i < w.Route.Party.Count; i++) worst = Mathf.Max(worst, Gap(w, s, w.Route.Party[i]));
                return worst > 1.6f ? top * Mathf.Clamp(1.6f / worst, 0.25f, 1f) : top;
            }
            if (lead.Rest > 0f && w.Rest <= 0f) return 0f;
            var gap = -Gap(w, s, lead) - (Abreast(w.Route, w.Route.Links[w.Leg]) ? 0f : w.Place * 0.95f);
            // 走在前头的慢下来，但不站死：他要是正好挡在领头的前面，两个人会一直等下去。
            return top * Mathf.Clamp(1f + gap * 0.55f, gap > -3f ? 0.3f : 0f, 1.45f);
        }

        // 我比 other 多走了多少。
        float Gap(Walker w, float s, Walker other)
        {
            var map = town.Map;
            var links = w.Route.Links;
            var d = s - map.Along(links[other.Leg], other.At);
            for (var i = other.Leg; i < w.Leg; i++) d += map.Length[links[i]];
            for (var i = w.Leg; i < other.Leg; i++) d -= map.Length[links[i]];
            return d;
        }

        // 前面是斑马线：没轮到就停在路边，轮到了一伙人一起走。
        float Gate(Walker w, float s, float top)
        {
            var map = town.Map;
            var r = w.Route;
            for (var i = w.Leg; i <= w.Leg + 1 && i < r.Links.Count; i++)
            {
                var l = r.Links[i];
                var z = map.Zebra[l];
                if (z == null) continue;
                var u = z.Offset(w.At);
                var way = z.Offset(map.At[map.To[l]]) > z.Offset(map.At[map.From[l]]) ? 1f : -1f;
                if (u * way > z.Reach) continue;                               // 已经过去了
                if (r.Pass >= i)
                {
                    if (Mathf.Abs(u) < z.Reach + 0.4f)
                    {
                        if (z.Blocked(u, way)) return 0f;
                        if (z.HasLight && z.Hurry) top *= 1.4f;
                    }
                    return top;
                }
                var line = -u * way - z.Reach - 0.45f - w.Margin * (w.Place == 0 ? 1f : 0.6f);
                if (line > 2.2f + w.Speed || i > w.Leg && map.Length[r.Links[w.Leg]] - s > 1.2f + w.Margin) continue;
                if (!z.HasLight) z.Ask(town.Roads.Now);
                var time = (-u * way + z.Reach + 0.5f) / Mathf.Max(w.Pace, 0.6f);
                if (r.Asked < 0f)
                {
                    if (line < 1.4f + w.Speed * 0.5f && z.Go(time)) { r.Pass = i; return top; }       // 正好能过，不用停
                    if (line < 0.25f) { r.Asked = town.Now; r.Delay = town.Roll(0.15f, 0.85f); }
                }
                else if (town.Now - r.Asked > r.Delay && z.Go(time))
                {
                    r.Pass = i;
                    r.Asked = -1f;
                    return top;
                }
                return Mathf.Min(top, Mathf.Max(0f, line) * 1.7f);
            }
            return top;
        }

        // 往旁边让多少（右为正，-1 到 1），来不及就放慢（slow 0–1）。对面来人先靠右让；同方向走得慢的从旁边超。
        float Dodge(Walker w, Vector3 way, int l, out float slow)
        {
            var push = 0f;
            slow = 1f;
            var speed = Mathf.Max(w.Speed, 0.4f);
            var here = town.Map.Aside(l, w.At);
            var half = town.Map.Width[l] * 0.5f - 0.3f;
            for (var i = -2; i < town.People.Count; i++)
            {
                var p = i == -2 ? town.Hero : i == -1 ? town.Friend : town.People[i];
                if (p == null || p == w) continue;
                float dx = p.At.x - w.At.x, dz = p.At.z - w.At.z;
                if (dx > 5f || dx < -5f || dz > 5f || dz < -5f || Mathf.Abs(p.At.y - w.At.y) > 1.6f) continue;
                var ahead = dx * way.x + dz * way.z;
                if (ahead < 0.05f || p is Walker mate && mate.Route == w.Route && (w.Place != 0 || ahead > 1.1f)) continue;
                var aside = dx * way.z - dz * way.x;                            // 它在我右手多远
                var closing = speed - (p.Velocity.x * way.x + p.Velocity.z * way.z);
                if (closing < 0.12f && ahead > 0.55f) continue;                 // 一样快，跟着走
                var time = ahead / Mathf.Max(closing, 0.25f);
                if (time > 2.6f) continue;
                var then = aside + (p.Velocity.x * way.z - p.Velocity.z * way.x) * time;
                var room = w.Radius + p.Radius + (p.Free ? 0.34f : 0.2f);
                var short_ = room - Mathf.Abs(then);
                if (short_ <= 0f) continue;
                if (ahead < room + 0.3f + speed * 0.3f && Mathf.Abs(aside) < room * 0.7f) slow = Mathf.Min(slow, Mathf.Clamp((ahead - room * 0.75f) / (0.5f + speed * 0.25f), 0.08f, 1f));
                if (w.Blocks.Contains(p) && ahead > room * 0.9f) continue;       // 站着的人，线已经绕开了
                var headOn = closing > speed + 0.3f;
                var right = then < (headOn ? 0.2f : 0f) ? 1f : -1f;
                // 那边没地方了就换一边。
                var left = right > 0f ? half - here : half + here;
                if (left < short_ * 0.6f && half * 2f > room * 1.5f) right = -right;
                var soon = 1f - time / 2.6f;
                push += right * short_ * (1.1f + 2.6f * soon);
            }
            return Mathf.Clamp(push, -1f, 1f);
        }

        // 挨得太近的推开。站着的和玩家不动，只推走路的；公交拐弯扫到路口的角上，站在那里的退一步。
        void Apart(float dt)
        {
            for (var i = 0; i < walkers.Count; i++)
            {
                var w = walkers[i];
                if (town.Roads != null) FromCars(w, dt);
                for (var k = -2; k < town.People.Count; k++)
                {
                    var p = k == -2 ? town.Hero : k == -1 ? town.Friend : town.People[k];
                    if (p == null || p == w || w.Squeeze > 0f && !p.Free) continue;
                    float dx = w.At.x - p.At.x, dz = w.At.z - p.At.z;
                    var reach = w.Radius + p.Radius + (p.Free ? 0.06f : 0f);
                    if (dx > reach || dx < -reach || dz > reach || dz < -reach || Mathf.Abs(p.At.y - w.At.y) > 1.6f) continue;
                    var d = Mathf.Sqrt(dx * dx + dz * dz);
                    if (d >= reach) continue;
                    if (d < 0.01f) { dx = 0.01f; dz = 0f; d = 0.01f; }
                    var both = p is Walker other && !other.Arrived && !p.Still;
                    var by = (reach - d) * (both ? 0.25f : 0.5f) / d;       // 两个人都会轮到，各推一半
                    w.At.x += dx * by;
                    w.At.z += dz * by;
                }
            }
        }

        void FromCars(Walker w, float dt)
        {
            var cars = town.Roads.Cars;
            for (var i = 0; i < cars.Count; i++)
            {
                var c = cars[i];
                float dx = w.At.x - c.At.x, dz = w.At.z - c.At.z;
                if (dx * dx + dz * dz > 45f) continue;
                float along = dx * c.Forward.x + dz * c.Forward.z, aside = dx * c.Forward.z - dz * c.Forward.x;
                var reach = c.Kind.Width / 2f + 0.34f;
                if (Mathf.Abs(along) > c.Length / 2f + 0.2f || Mathf.Abs(aside) > reach) continue;
                var by = Mathf.Min(reach - Mathf.Abs(aside), 2.4f * dt) * (aside < 0f ? -1f : 1f);
                w.At.x += c.Forward.z * by;
                w.At.z -= c.Forward.x * by;
            }
        }

        // ---------------------------------------------------------------- 停下来

        // 走着走着停一会儿：右手边是店面就看橱窗，不然靠边看手机；小孩跑两步。
        void Pause(Walker w, float s, float dt)
        {
            if (w.Rest > 0f)
            {
                w.Rest -= dt;
                if (w.Rest > 0f) return;
                w.Rest = 0f;
                w.Doing = "walk";
                w.Still = false;
                w.Radius = 0.26f;
                w.Figure?.Pose(w.Posing);
                w.NextRest = town.Roll(35f, 110f);
                return;
            }
            if (w.Place != 0 || w.Route.Errand || w.Pace > 2.5f) return;
            if (w.Who == "child" && (w.NextDash -= dt) <= 0f)
            {
                w.NextDash = town.Roll(8f, 26f);
                foreach (var mate in w.Route.Party) if (mate.Who == "child") mate.Dash = town.Roll(1f, 2.4f);
            }
            if ((w.NextRest -= dt) > 0f) return;
            var map = town.Map;
            var l = w.Route.Links[w.Leg];
            if (map.Zebra[l] != null || map.Bare[l] || map.Width[l] < 2.2f || s < 1.5f || s > map.Length[l] - 1.5f || Track.Flat(w.At - town.Hero.At).sqrMagnitude > 3600f) { w.NextRest = 1.5f; return; }
            var right = WalkMap.Right(map.Dir[l]);
            var wall = town.Ground.Wall(w.At + Vector3.up * 1.2f, right, 4.5f);
            var phone = wall < 0.55f || !town.Luck(0.6f);
            var most = 0f;
            foreach (var mate in w.Route.Party)
            {
                mate.Rest = most = Mathf.Max(most, phone ? town.Roll(5f, 13f) : town.Roll(4f, 10f));
                mate.RestYaw = Mathf.Atan2(right.x, right.z) * Mathf.Rad2Deg + (phone ? town.Roll(-150f, -60f) : town.Roll(-14f, 14f));
                mate.Doing = phone ? "phone" : "stand";
                mate.Still = true;
                if (Motions.Busy(mate.Posing)) continue;                                   // 手里提着东西的就提着看
                if (!phone) mate.Figure?.Pose(Manner("look", mate, ""));
                else if (mate.Place == 0 || town.Luck(0.4f)) mate.Figure?.Pose("phone");
            }
        }

        // ---------------------------------------------------------------- 落到身上

        void Finish(Walker w, float dt)
        {
            var speed = Mathf.Sqrt(w.Velocity.x * w.Velocity.x + w.Velocity.z * w.Velocity.z);
            w.Speed = Mathf.Lerp(w.Speed, speed, 1f - Mathf.Exp(-9f * dt));
            var yaw = w.Yaw;
            if (w.Rest > 0f && speed < 0.3f) yaw = w.RestYaw;
            else if (speed > 0.2f) yaw = Mathf.Atan2(w.Velocity.x, w.Velocity.z) * Mathf.Rad2Deg;
            else if (!w.Arrived)
            {
                var d = town.Map.Dir[w.Route.Links[w.Leg]];
                yaw = Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg;
            }
            w.Yaw = Turn(w.Yaw, yaw, (speed > 2f ? 420f : 260f) * dt);
            Body(w, dt, w.Speed < 0.06f ? 0f : w.Speed);
        }

        // 转身先快后慢，不是匀速的转盘。
        public static float Turn(float from, float to, float most)
        {
            var d = Mathf.Repeat(to - from + 180f, 360f) - 180f;
            return from + Mathf.Clamp(d, -most, most) * Mathf.Clamp(Mathf.Abs(d) / 40f, 0.12f, 1f);
        }

        // 看人、贴地、藏起贴着镜头的、交给动作。
        // cast 是这场戏里的人：近景、过肩的镜头就架在跟前，脸贴上镜头了才不画。
        public void Body(Person p, float dt, float speed, bool cast = false)
        {
            var eye = town.Eye;
            float dx = p.At.x - eye.At.x, dz = p.At.z - eye.At.z, away = dx * dx + dz * dz;
            var entering = p.Unseen > 0f || p.Hid;
            p.Unseen = eye.Sees(p.At + Vector3.up * 0.9f, 1f) ? 0f : p.Unseen + dt;
            if (p.Figure == null) return;
            if (p.Doing != "sit" && away < 1600f && (p.LiftNext -= dt) <= 0f)
            {
                p.LiftNext = p.Still ? 2f : town.Roll(0.12f, 0.2f);
                if (town.Ground.Floor(p.At, out var y)) p.LiftTo = Mathf.Clamp(y - p.At.y, -0.6f, 0.6f);
            }
            p.Lift = Mathf.Lerp(p.Lift, p.LiftTo, 1f - Mathf.Exp(-12f * dt));
            var close = away < (cast ? 0.1f : 0.42f) && Mathf.Abs(eye.At.y - p.At.y - 0.9f) < 1.1f;
            // 从画面外面走过来、要从镜头和说话的人中间穿过去的：走开以前不画他，不然整个画面都是他的后背。
            if (!cast && !close && entering && !p.Still && p.Unseen <= 0f && eye.Focus > 0f) close = Vector3.Dot(p.At - eye.At, eye.Forward) < eye.Focus - 0.4f;
            if (close != p.Hid) p.Figure.Shown = !(p.Hid = close);
            if (away < 900f) Look(p, dt);
            var at = p.At + p.Off;
            at.y += p.Lift;
            p.Figure.Root.SetPositionAndRotation(at, Quaternion.Euler(0f, p.Yaw, 0f));
            p.Figure.Animate(dt, speed);
        }

        // 眼睛：聊天的看着说话的人，走路的多半看路；玩家走近了瞥一眼。
        void Look(Person p, float dt)
        {
            if (p.Chat != null && p.Chat.With.Count > 0 && p.Chat.With[0] == p) p.Chat.Step(town, dt);
            if (p.Jolt > 0f && town.Now > p.Jolt)
            {
                p.Jolt = 0f;
                p.Gaze = town.Hero;
                p.GazeTill = town.Now + town.Roll(1.2f, 2.8f);
                p.GazeNext = p.GazeTill + town.Roll(6f, 18f);
            }
            if (p.Gaze != null && p.GazeTill == 0f) p.GazeTill = town.Now + (p.Still ? town.Roll(3f, 6f) : town.Roll(0.8f, 2.2f));
            if (p.Gaze == null && town.Now > p.GazeNext)
            {
                p.GazeNext = town.Now + town.Roll(0.5f, 1f);
                var d = Track.Flat(town.Hero.At - p.At);
                if (d.sqrMagnitude < 16f && Vector3.Dot(d.normalized, p.Forward) > 0.15f && p.Doing != "phone" && !Motions.Asleep(p.Posing) && town.Luck(0.3f))
                {
                    p.Gaze = town.Hero;
                    p.GazeTill = town.Now + town.Roll(0.7f, 1.8f);
                    p.GazeNext = town.Now + town.Roll(6f, 18f);
                }
            }
            if (p.Gaze == null) return;
            var to = p.Gaze.At - p.At;
            var ahead = Vector3.Dot(Track.Flat(to).normalized, p.Forward);
            if (town.Now < p.GazeTill && ahead > -0.25f && p.Gaze.Figure != null) { p.Figure.LookAt(p.Gaze.Head); return; }
            p.Gaze = null;
            p.Figure.LookAt(null);
        }

        // ---------------------------------------------------------------- 站着坐着的

        // 布局里的一个 stand。
        public sealed class Post
        {
            public Stand Stand;
            public Vector3 At;
            public float Yaw;
            public string Pose;
            public int Group;                      // 同一组一起来一起走
            public float Luck;                     // 每个时段重掷
            public bool Claimed;                   // 有名字的人占着
            public bool Extra;                     // 一个人的 chat 位：补出来的对面那位
            public bool Tried;                     // 去现场量过了：对面站不站得下、背后有没有墙
            public bool? Bare;                     // 头顶上没有遮的
            public Person Who;
            public GameObject Body;
        }

        public IReadOnlyList<Post> Seats => posts;

        void Posts()
        {
            foreach (var l in town.Layouts)
                foreach (var s in l.Stands)
                    if (OnRoad(s.Pos)) Debug.LogError($"{l.Key} 的站位 {s.Pos} 在车道上，车会一直等他，没有放人");
                    else posts.Add(new Post { Stand = s, At = s.Pos, Yaw = s.Yaw, Pose = s.Pose, Group = posts.Count });
            // 这几间布局里只有座位、没写谁坐着：挑一半坐上人，不然满屋子人站着，凳子全空。
            if (Array.IndexOf(new[] { "library", "cafe", "ramen", "bakery", "train_inside" }, town.Id) >= 0)
                foreach (var l in town.Layouts)
                    foreach (var s in l.Spots)
                    {
                        if (s.Kind != "sit" || Town.Fixed(Mathf.RoundToInt(s.Pos.x * 100f), Mathf.RoundToInt(s.Pos.z * 100f)) > 0.5f) continue;
                        if (posts.Exists(q => Mathf.Abs(q.At.y - s.Pos.y) < 1f && Track.Flat(q.At - s.Pos).sqrMagnitude < 0.36f)) continue;
                        var stand = new Stand { Pos = s.Pos, Yaw = s.Yaw, Pose = "sit", Who = town.Id == "library" ? "student" : "any", Area = l.Key };
                        posts.Add(new Post { Stand = stand, At = s.Pos, Yaw = s.Yaw, Pose = "sit", Group = posts.Count });
                    }
            // 挨着的 chat 位是一伙，都朝中间站。
            for (var i = 0; i < posts.Count; i++)
                for (var k = i + 1; k < posts.Count; k++)
                {
                    if (posts[i].Pose != "chat" || posts[k].Pose != "chat" || (posts[i].At - posts[k].At).sqrMagnitude > 5.3f) continue;
                    int a = posts[i].Group, b = posts[k].Group;
                    if (a != b) foreach (var p in posts) if (p.Group == b) p.Group = a;
                }
            for (var i = posts.Count - 1; i >= 0; i--)
            {
                var p = posts[i];
                if (p.Pose != "chat") continue;
                var mates = posts.FindAll(q => q.Group == p.Group);
                if (mates.Count == 1)
                {
                    var yaw = p.Yaw * Mathf.Deg2Rad;
                    var across = p.At + new Vector3(Mathf.Sin(yaw), 0f, Mathf.Cos(yaw)) * 0.95f;
                    // 对面本来就有别的位子时不补，不然两个人叠在一起。
                    if (!posts.Exists(q => q != p && Mathf.Abs(q.At.y - across.y) < 1f && Track.Flat(q.At - across).sqrMagnitude < 0.5f))
                        posts.Add(new Post { Stand = p.Stand, At = across, Yaw = p.Yaw + 180f, Pose = "chat", Group = p.Group, Extra = true });
                    continue;
                }
                var centre = Vector3.zero;
                foreach (var q in mates) centre += q.At / mates.Count;
                var d = centre - p.At;
                if (Track.Flat(d).sqrMagnitude > 0.01f && !p.Extra) p.Yaw = Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg;
            }
        }

        bool OnRoad(Vector3 at)
        {
            if (town.Roads == null) return false;
            foreach (var t in town.Roads.Net.Tracks)
                if (t.Nearest(at, out var away) >= 0f && away < 1.3f) return true;
            return false;
        }

        // 离这点最近、还没人占的位子；有名字的人站柜台用。
        public Post Claim(Vector3 at, float within, string who)
        {
            Post best = null;
            var least = within * within;
            foreach (var p in posts)
            {
                if (p.Claimed || p.Extra || who != null && p.Stand.Who != who || Mathf.Abs(p.At.y - at.y) > 1.5f) continue;
                var d = Track.Flat(p.At - at).sqrMagnitude;
                if (d >= least) continue;
                least = d;
                best = p;
            }
            if (best == null) return null;
            best.Claimed = true;                                                    // 上面有路人的话，Tend 等没人看着的时候收走
            return best;
        }

        // 有名字的人的位子上，原来那位还没走。
        public bool Busy(Vector3 at) => posts.Exists(p => p.Claimed && p.Who != null && Beside(p, at));

        // 剧情里马上要站人的地方：不等了，现在就空出来。
        public void Clear(Vector3 at)
        {
            foreach (var p in posts) if (p.Who != null && Beside(p, at)) Vacate(p);
        }

        // 剧情里说客人都走光了：这个时段这间屋里只剩店员和有名字的人。在街上是 from 跟前 within 米（0 是一整片，站台那么大），看摊的不走。
        public void Empty(Vector3 from, float within)
        {
            emptied = town.Day * Town.Slots.Length + town.SlotIndex;
            quiet = from;
            hush = within > 0f ? within : Hush;
            closed = town.City && within <= 0f;
            Usher();
            foreach (var p in posts) if (p.Who != null && Emptied(p)) Vacate(p);
        }

        // 一整片都清了的，这场话说完以前走路的也不从这里过；话说完照常。
        public void Reopen() => closed = false;

        void Usher()
        {
            if (!closed) return;
            for (var i = walkers.Count - 1; i >= 0; i--)
                if (i < walkers.Count && !walkers[i].Route.Errand && Inside(walkers[i].At)) Drop(walkers[i].Route);
        }

        bool Inside(Vector3 at) => Mathf.Abs(at.y - quiet.y) < 3f && Track.Flat(at - quiet).sqrMagnitude < hush * hush;

        const float Hush = 35f;
        bool closed;
        float hush;
        int emptied = -1;
        Vector3 quiet;

        bool Emptied(Post p) => emptied == town.Day * Town.Slots.Length + town.SlotIndex &&
            (town.City ? !Minds(p) && Inside(p.At) : p.Stand.Who != "staff");

        static bool Beside(Post p, Vector3 at) => Mathf.Abs(p.At.y - at.y) < 1.5f && Track.Flat(p.At - at).sqrMagnitude < 0.64f;

        // 这个时段这个位子上有没有人。
        float Chance(Post p)
        {
            if (p.Stand.When != "") return town.Holds(p.Stand.When) ? 1f : 0f;
            if (Emptied(p)) return 0f;
            var slot = town.SlotIndex;
            var who = p.Stand.Who;
            if (!town.City)
            {
                var full = indoors[slot];
                if ((Places.Find(town.Id)?.Folder ?? "").StartsWith("campus", StringComparison.Ordinal))
                {
                    var room = town.Id == "classroom_2c";
                    if (town.Weekend && room && who == "staff") return 0f;                                 // 周末没有课，讲台上没人
                    if (town.Weekend) full *= 0.2f;                                                        // 周末学校里没几个人，和外面校园一样
                    else if (room && slot == 1 && who != "staff" && p.Stand.Pose != "sit") return 0f;      // 正上着课，没人站着聊天看手机
                }
                return who == "staff" ? full > 0f || town.Id == "conbini" ? 1f : 0f : full;
            }
            // 写成函数不写成 new[]{…}[slot]：每次要看一遍全城的位子，每个都造一个数组。
            static float By(int i, float a, float b, float c, float d, float e, float f) => i == 0 ? a : i == 1 ? b : i == 2 ? c : i == 3 ? d : i == 4 ? e : f;
            float n;
            switch (who)
            {
                case "student": n = town.Weekend ? 0.3f : By(slot, 0.55f, 0.1f, 0.95f, 0.95f, 0.45f, 0f); break;
                case "elder": n = By(slot, 0.85f, 0.9f, 0.7f, 0.8f, 0.4f, 0.05f); break;
                case "child": n = town.Weekend ? 0.9f : By(slot, 0.2f, 0.35f, 0.5f, 0.95f, 0.4f, 0f); break;
                case "staff": n = By(slot, 0.5f, 0.9f, 1f, 1f, 1f, 0.3f); break;
                default: n = By(slot, 0.45f, 0.5f, 0.75f, 0.85f, 0.75f, 0.15f); break;
            }
            var area = p.Stand.Area ?? "";
            if (area.StartsWith("campus", StringComparison.Ordinal)) n *= town.Weekend ? 0.2f : slot >= 4 ? 0.12f : 1f;
            if (area == "oldtown") n *= slot == 4 ? 1.35f : slot == 5 ? 1.8f : slot < 3 ? 0.55f : 1f;      // 夜市
            if (area == "shrine" || area == "riverside") n *= slot == 5 ? 0f : 1f;
            return town.Minutes >= 60 && town.Minutes < 300 ? n * 0.4f : n;
        }

        // 街上看店的：店员，和干着活的（糖画、红薯、旧书摊的摊主写的是 elder、adult）。
        bool Minds(Post p) => town.City && (p.Stand.Who == "staff" || p.Stand.Pose == "work" || p.Stand.When != "");

        // 看店的、写明了什么时候在的（看演出、跳舞的）不和逛街的人抢名额：开着门就在，关了门就走。跟前没有写了营业时间的店，还按上面的表。
        float Keeps(Post p)
        {
            if (p.Stand.When != "") return Chance(p);
            if (!minding.TryGetValue(p, out var hours)) hours = minding[p] = HoursAt(p);
            return hours == null ? Chance(p) : Array.IndexOf(hours, town.Slot) >= 0 ? 1f : 0f;
        }

        readonly Dictionary<Post, string[]> minding = new Dictionary<Post, string[]>();

        // 4.5 米内最近的柜台或摊子哪几个时段开着；老街的摊子没写的也都是夜市。
        string[] HoursAt(Post p)
        {
            string[] hours = null;
            var least = 4.5f * 4.5f;
            foreach (var l in town.Layouts)
            {
                if (l.Key != p.Stand.Area) continue;
                foreach (var s in l.Spots)
                {
                    if (s.Kind != "shop" && s.Kind != "stall") continue;
                    var d = Track.Flat(s.Pos - p.At).sqrMagnitude;
                    if (d >= least) continue;
                    var open = Shops.Find($"{l.Key}:{s.Id}")?.Slots ?? (l.Key == "oldtown" && s.Kind == "stall" ? CityPlan.Market : Array.Empty<string>());
                    if (open.Length == 0) continue;
                    least = d;
                    hours = open;
                }
            }
            return hours;
        }

        // 该有人的位子补上，不该有的空出来，都在看不见的时候。
        void Tend()
        {
            var filled = 0;
            float wanted = 0f, keepers = 0f;
            foreach (var p in posts)
            {
                if (p.Who != null) filled++;
                p.Luck = Town.Fixed(p.Group, town.Day, town.SlotIndex);
                if (p.Claimed || Track.Flat(p.At - town.Hero.At).sqrMagnitude >= Stay * Stay) continue;
                if (Minds(p)) keepers += Mathf.Min(1f, Keeps(p));
                else wanted += Chance(p);
            }
            // 逛街的分剩下的名额，看店的再多也给他们留八个。
            var part = town.City ? Mathf.Min(1f, Mathf.Max(MostPosts - keepers, 8f) / Mathf.Max(wanted, 1f)) : 1f;
            foreach (var p in posts)
            {
                if (p.Claimed)
                {
                    // 有名字的人要来：原来那位等没人看着的时候再走。
                    if (p.Who != null && (settling || p.Who.Unseen > 1f)) { Vacate(p); filled--; }
                    continue;
                }
                var away = Track.Flat(p.At - town.Hero.At).magnitude;
                var minds = Minds(p);
                var on = p.Luck < (minds ? Keeps(p) : Chance(p) * part) && !(town.Raining && Soaks(p));
                if (p.Who != null)
                {
                    var unseen = settling || p.Who.Unseen > 1f || away > Far;
                    if (unseen && (!on || town.City && away > Stay + 10f) && (settling || away > 14f)) { Vacate(p); filled--; }
                    continue;
                }
                if (!on || town.City && (away > Stay || !minds && filled >= MostPosts + 6)) continue;
                if (!settling && away < OpenStill && !town.Eye.Hidden(p.At, town.Ground)) continue;
                if (away < 1.2f) continue;                                          // 玩家正占着这里
                if (p.Extra && !Opposite(p)) continue;
                if (!Occupy(p)) continue;                                            // 这种人还没有模型：看下一个位子
                filled++;
                if (!settling) return;                                               // 一次一个，不挤在一帧
            }
        }

        // 露天的椅子、摊子，下雨没人待；站着的撑着伞，照旧。
        bool Soaks(Post p) => p.Pose != "stand" && p.Pose != "phone" && p.Pose != "queue" && p.Pose != "chat" && (p.Bare ??= town.Ground.Open(p.At)) == true;

        // 补出来的对面那位：地方得站得下。
        bool Opposite(Post p)
        {
            if (p.Tried) return false;
            var partner = posts.Find(q => q.Group == p.Group && !q.Extra);
            if (partner?.Who == null) return false;
            if (town.Ground.Clear(partner.At + Vector3.up * 0.9f, p.At + Vector3.up * 0.9f) && town.Ground.Floor(p.At, out _)) return true;
            p.Tried = true;
            return false;
        }

        // 写着靠墙、背后却没有墙：转过去靠最近的那面；身边都没有墙就改成站着看手机。
        void Lean(Post p, string who)
        {
            p.Tried = true;
            var from = p.At + Vector3.up * 1.1f;
            if (town.Ground.Wall(from, Quaternion.Euler(0f, p.Yaw, 0f) * Vector3.back, 0.7f) >= 0f) return;
            var near = 1.3f;
            Vector3? wall = null;
            for (var turn = 0f; turn < 360f; turn += 15f)
            {
                var way = Quaternion.Euler(0f, turn, 0f) * Vector3.back;
                var far = town.Ground.Wall(from, way, near);
                if (far < 0f) continue;
                near = far;
                wall = way;
                p.Yaw = turn;
            }
            if (wall.HasValue) p.At += wall.Value * Mathf.Max(0f, near - 0.45f);
            else p.Pose = who == "elder" || who == "child" ? "stand" : "phone";
        }

        // 写着干活的：站到离台面一小臂远；面前没有台面的是扫地、浇花、发传单的。
        void Work(Post p)
        {
            p.Tried = true;
            if (Counter(town.Ground, p.At, p.Yaw, out var by)) p.At += by;
            else p.Pose = "chore";
        }

        // 面前一米以内有没有台面；by 是人该往前（往后）挪多少，沿正好在身前三十来厘米。
        public static bool Counter(IGround ground, Vector3 at, float yaw, out Vector3 by)
        {
            var ahead = Quaternion.Euler(0f, yaw, 0f) * Vector3.forward;
            by = Vector3.zero;
            for (var z = 0.1f; z < 1f; z += 0.04f)
            {
                if (!ground.Floor(at + ahead * z + Vector3.up * 0.6f, out var top) || top - at.y < 0.55f || top - at.y > 1.25f) continue;
                by = ahead * (z - 0.34f);
                if (z < 0.34f && !ground.Clear(at + Vector3.up * 0.9f, at + by - ahead * 0.22f + Vector3.up * 0.9f)) by = Vector3.zero;      // 背后就是墙，退不了
                return true;
            }
            return false;
        }

        bool Occupy(Post post)
        {
            var who = post.Stand.Who;
            if (who == "any") who = Anyone(post);
            if (post.Pose == "lean" && !post.Tried) Lean(post, who);
            if (post.Pose == "work" && !post.Tried) Work(post);
            var p = new Person { Who = who, At = post.At, Yaw = post.Yaw, Still = true, Doing = post.Pose == "chore" ? "work" : post.Pose, Radius = post.Pose == "sit" ? 0.35f : 0.28f, Velocity = Vector3.zero };
            if (!Wear(p, post.At)) return false;
            post.Who = p;
            town.People.Add(p);
            p.Posing = post.Stand.Way != "" ? post.Stand.Way : Manner(post.Pose, p, town.City ? post.Stand.Area : town.Id);
            p.Fidget = town.Roll(3f, 40f);
            if (p.Figure == null) return true;
            p.Figure.Pose(p.Posing);
            Settled(p);
            if (post.Pose == "chat")
            {
                foreach (var q in posts)
                    if (q != post && q.Group == post.Group && q.Who != null) p.Chat = q.Who.Chat ?? (q.Who.Chat = Start(q.Who));
                p.Chat?.With.Add(p);
            }
            // 玩家不能从他身上穿过去。
            var body = post.Body = new GameObject("Body") { layer = OpenWorld.PersonLayer };
            body.transform.SetParent(p.Figure.Root, false);
            var shape = body.AddComponent<CapsuleCollider>();
            shape.radius = 0.24f;
            shape.height = post.Pose == "sit" ? 0.9f : 1.5f;
            shape.center = Vector3.up * (post.Pose == "sit" ? 0.4f : 0.76f);
            return true;
        }

        static Chat Start(Person p)
        {
            var chat = new Chat();
            chat.With.Add(p);
            return chat;
        }

        // 位子上写的是 any：按这一带这时候都有些什么人来挑。
        string Anyone(Post p)
        {
            var area = town.City ? Array.FindIndex(Places.Districts, d => d.Key == p.Stand.Area) : -1;
            if (area < 0 && town.City) area = Array.IndexOf(Places.Districts, Places.DistrictAt(p.At));
            var total = 0f;
            for (var k = 0; k < 4; k++) total += area >= 0 ? Density(area, k) : new[] { 1f, 1.2f, 0.4f, 0.2f }[k];
            if (total <= 0f) return "adult";
            var r = town.Roll(0f, total);
            for (var k = 0; k < 4; k++)
                if ((r -= area >= 0 ? Density(area, k) : new[] { 1f, 1.2f, 0.4f, 0.2f }[k]) <= 0f) return Kinds[k];
            return "adult";
        }

        void Vacate(Post p)
        {
            if (p.Body != null) UnityEngine.Object.Destroy(p.Body);
            p.Body = null;
            Undress(p.Who);
            p.Who = null;
        }

        void Idle(Post post, float dt)
        {
            var p = post.Who;
            Fidget(p, dt);
            Body(p, dt, 0f);
        }

        // ---------------------------------------------------------------- 各人的样子

        // 同样是站着坐着，各人站法坐法不一样。冒号前面是位子上写的姿势（@ 后面限定在哪、# 后面限定时段，写在前面的先用），
        // 后面是摆成哪一种、几分机会；斜杠后面是给谁的：s 学生 a 大人 e 老人 c 小孩 w 当班的，f 女 m 男。
        // walk 是一个人走着，stroll 是结伴走着，look 是停下来看橱窗；要不要桌子由姿势自己定（Motions.Suits）。
        static readonly string[] Ways =
        {
            "walk: walk 9 bag_hand/saew 2.2 cup_hand/sa 0.8 cone_hand/cs 0.7 eat_snack/cs 0.4 phone/sa 0.6 call/a 0.6",
            "stroll: walk 9 bag_hand/saew 1.6 cup_hand/sa 0.8 cone_hand/cs 1 eat_snack/cs 0.6",
            "look: stand 3 pockets/sam 1.5 hold_elbow/saf 1.5 hands_back/e 3 hand_hip/a 1",
            "stand@train_inside: stand 1 hold_elbow/saf 1 pockets/sam 1 read_news/em 2",
            "stand@campus_sports: stretch_run/s 2 stand 1.5 pockets/sm 1 hold_elbow/sf 1 drink_stand/s 0.8 hands_back 0.6",
            "stand: stand 4 pockets/sam 2 hold_elbow/saf 1.6 hands_back/e 4 hands_back/sa 0.7 hand_hip/aw 1 hug_bag/sf 1 fold/a 1 drink_stand/sa 0.7 read_stand/sa 0.4 camera_stand/a 0.3 read_news/em 1.2 call/a 0.5 cone_hand/cs 0.7 eat_snack/cs 0.5 crouch/c 1",
            "chat: chat 3 chat_fold/a 1 chat_elbow/saf 1 chat_pockets/sam 1.4 chat_back/e 2 chat_bag/sf 0.8",
            "phone: phone 5 call/a 1.2",
            "queue: queue 3 phone/sa 1.4 fold/a 0.7 hold_elbow/saf 0.8 pockets/sam 0.9 hands_back/e 1.4",
            "lean: lean 2 lean_phone/sa 2",
            "work@campus_main,campus_sports,club_music,club_ai: flyers 2 hawk 1 work 2",
            "work@oldtown,station,shopping: work 3 wipe 1.5 hawk 1",
            "work: work 3 wipe 2 register/w 2",
            "chore@campus_main,campus_sports: water 2 sweep 2 flyers 2 hawk 0.6",
            "chore@club_ai: sit_game 0 stand 1 fold 1",
            "chore@shopping,station,oldtown,roads: flyers 2.5 sweep 2 hawk 1.2",
            "chore: sweep 2 water 1 flyers 0.6",
            "sit@classroom_2c#1: sit_class 3 sit_desk 2 sit_write 1.5 sit_chin 0.7",
            "sit@classroom_2c,canteen#2: sit_eat 3 sit 1.2 sit_chin 0.6 sit_phone 0.6 sit_back/sam 0.6",
            "sit@classroom_2c,library,council,corridor_2f: sit_read 3 sit_write 2 sit_chin 1 sit 1 sit_novel 2 sit_phone 0.6",
            "sit@cafe,bakery,canteen: sit_cup 3 sit_chin 1 sit_read 0.7 sit_write/s 0.6 sit 1 sit_phone 1 sit_cross/a 1",
            "sit@club_ai,arcade: sit_game 3 sit_phone 1 sit 1",
            "sit@gym: sit_lean/sm 2 sit 1.5 sit_cross 0.6 sit_phone 0.6",
            "sit@train_inside: sit_phone/sa 3 sit_doze 2 sit_bag/saf 2 sit_novel/sae 1 sit_lean/sam 0.7 sit 1.5",
            "sit: sit 2 sit_phone/sa 1.6 sit_cross/a 1.2 sit_back/sae 1 sit_doze/e 1 sit_fan/em 1 sit_knit/ef 0.8 sit_bag/saf 1 sit_novel/sae 0.7 sit_lean/sam 1 sit_chin 0.8 sit_cup/sae 1 sketch/sa 0.5",
        };

        // 待久了的小动作，写法同上。
        static readonly string[] Fidgets =
        {
            "stand@train_inside: look_around 1 look_up 1 check_watch/a 1 sigh/a 0.5",
            "stand: fix_hair/saf 2 check_watch/a 2 look_around 1 look_up 1 stretch 0.6 sigh/a 0.4 tie_shoe/sc 0.4",
            "queue: check_watch/sa 2 look_around 0.5 look_up 0.6 sigh 0.8 fix_hair/saf 1",
            "sit: fix_hair/saf 1.5 stretch 1 check_watch/a 1 look_around 0.5 look_up 0.5",
            "lean: check_watch/sa 1 look_around 1 look_up 1 fix_hair/saf 1",
            "chat: laugh 1.5 giggle/saf 1.5 nod 2 no_way 0.5",
        };

        sealed class Way
        {
            public string[] Places;                                   // 空是哪都行
            public string Slots = "";                                 // 时段的序号，空是全天
            public readonly List<(string Name, string Whom, float Part)> Kinds = new List<(string, string, float)>();
        }

        static readonly Dictionary<string, List<Way>> ways = Rows(Ways), fidgets = Rows(Fidgets);

        static Dictionary<string, List<Way>> Rows(string[] rows)
        {
            var all = new Dictionary<string, List<Way>>();
            foreach (var row in rows)
            {
                var colon = row.IndexOf(':');
                var head = row.Substring(0, colon);
                var way = new Way { Places = Array.Empty<string>() };
                var hash = head.IndexOf('#');
                if (hash >= 0) (way.Slots, head) = (head.Substring(hash + 1), head.Substring(0, hash));
                var at = head.IndexOf('@');
                if (at >= 0) (way.Places, head) = (head.Substring(at + 1).Split(','), head.Substring(0, at));
                var words = row.Substring(colon + 1).Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries);
                for (var i = 0; i < words.Length; i += 2)
                {
                    var cut = words[i].IndexOf('/');
                    way.Kinds.Add((cut < 0 ? words[i] : words[i].Substring(0, cut), cut < 0 ? "" : words[i].Substring(cut + 1), Number(words[i + 1])));
                }
                if (!all.TryGetValue(head, out var list)) all[head] = list = new List<Way>();
                list.Add(way);
            }
            return all;
        }

        // 这个人在这种位子上摆成什么样；走着的空着手是 null。
        string Manner(string pose, Person p, string area)
        {
            if (pose == "stand" && town.Raining && town.Luck(0.4f) && town.Ground.Open(p.At)) return "umbrella";      // 接接雨点，看看天
            var name = Draw(ways, pose, p, area) ?? pose;
            return name == "walk" || name == "stroll" ? null : name == "look" || name == "chore" ? "stand" : name;
        }

        string Draw(Dictionary<string, List<Way>> from, string key, Person p, string area)
        {
            if (!from.TryGetValue(key, out var rows)) return null;
            var way = rows.Find(r => (r.Places.Length == 0 || Array.IndexOf(r.Places, area) >= 0) && (r.Slots == "" || r.Slots.IndexOf((char)('0' + town.SlotIndex)) >= 0));
            if (way == null) return null;
            var kind = Letters[Array.IndexOf(Kinds, p.Who)];
            var sex = People.Find(Wardrobe.Look(p.Look))?.gender == "male" ? 'm' : 'f';
            var table = key == "sit" && from == ways && Table(p);
            float Part((string Name, string Whom, float Part) k)
            {
                var whom = k.Whom.TrimEnd('f', 'm');
                if (whom != "" && whom.IndexOf(kind) < 0 || whom.Length < k.Whom.Length && k.Whom.IndexOf(sex, whom.Length) < 0) return 0f;
                return key == "sit" && from == ways && !Motions.Suits(k.Name, table) ? 0f : k.Part;
            }
            var total = 0f;
            foreach (var k in way.Kinds) total += Part(k);
            var luck = town.Roll(0f, total);
            foreach (var k in way.Kinds)
                if (Part(k) is var part && part > 0f && (luck -= part) <= 0f) return k.Name;
            return null;
        }

        // 坐着的人面前有没有桌子：身前四十厘米、坐面往上一截到七十几厘米之间有没有台面。
        bool Table(Person p)
        {
            var at = p.At + p.Forward * 0.42f;
            return !town.Ground.Clear(at + Vector3.up * 0.75f, at + Vector3.up * 0.14f);
        }

        // 隔一会儿看看表、理理头发、伸个懒腰。手里拿着东西、睡着了的不动。
        void Fidget(Person p, float dt)
        {
            if ((p.Fidget -= dt) > 0f) return;
            p.Fidget = town.Roll(16f, 50f);
            if (p.Figure == null || p.Unseen > 0f || (p.At - town.Eye.At).sqrMagnitude > 900f || p.Chat != null && p.Chat.Speaker == p) return;
            if (Motions.Busy(p.Posing) || Motions.Asleep(p.Posing)) return;
            if (Draw(fidgets, p.Doing, p, town.City ? "" : town.Id) is string act && (p.Figure.Umbrella == null || act != "stretch" && act != "tie_shoe")) p.Figure.Play(act);
        }

        // ---------------------------------------------------------------- 有名字的人走路借用这里

        // 从现在的位置沿路网走到 to。没有路返回 false。
        public bool Send(Walker w, Vector3 to)
        {
            var map = town.Map;
            int from = town.Map.Net.Near(w.At), goal = town.Map.Net.Near(to);
            if (from < 0 || goal < 0 || from == goal) return false;
            var route = new Route { Seed = town.Dice.Next(), Errand = true };
            if (!map.Find(from, goal, route.Seed, -1, route.Links)) return false;
            // 已经走过了头一段的一截，别退回去。
            route.Party.Add(w);
            w.Route = route;
            w.Leg = 0;
            w.Arrived = false;
            w.Final = to;
            w.Still = false;
            w.Doing = "walk";
            if (!walkers.Contains(w)) walkers.Add(w);
            return true;
        }

        public void Recall(Walker w)
        {
            walkers.Remove(w);
            w.Route = null;
            w.Velocity = Vector3.zero;
            w.Speed = 0f;
        }

        public void Dispose()
        {
            while (walkers.Count > 0)
                if (walkers[0].Route.Errand) walkers.RemoveAt(0);
                else Drop(walkers[0].Route);
            foreach (var p in posts) if (p.Who != null) Vacate(p);
        }
    }
}
