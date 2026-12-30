using System;
using System.Collections.Generic;
using SystemPrompt.Battle;
using SystemPrompt.Story;
using SystemPrompt.UI;
using UnityEngine;
using UnityEngine.UIElements;

namespace SystemPrompt.World
{
    // 大世界的主干：场所切换、街区加载、互动、对话和战斗的出入口、每帧顺序。GameRoot 和界面这样用它：
    //   world = await OpenWorld.Create(game, save);   造好但还藏着；黑屏或转场盖着的时候调。回来先看 world.Gone
    //   Quests.Of(game).Attach(world);                 任务引擎接上来，顺便把这个场所里它管的东西摆好
    //   screen.Attach(world);                          界面接上来（WorldScreen）：对话的字和选项由它演，镜头、表情、口型归这里
    //   world.Show(true / false);                      界面换进换出（战斗盖上来时藏起来），相当于 DungeonWorld.Show
    //   world.Interact();                              对 Nearest 按下互动；期间玩家不能动，做完自动还
    //   world.Capture();                               此刻的存档
    //   world.Drop();                                  不要了：所有运行时造的东西一起清掉
    // 主线（序章）也在这些场景里演，那时玩家不能走，谁站哪、镜头给谁都听剧本的：见 StoryStage.cs。
    // 移动、镜头、跳跃由 OpenWorld 在自己的 Update 里直接读 GameInput（有菜单、转场、对话时不读），界面不用管。
    [DefaultExecutionOrder(50)]
    public sealed partial class OpenWorld : MonoBehaviour, IWorld
    {
        // 物理图层：静态碰撞、人、只挡相机不挡人的小件。同伴单独一层，永远不挡玩家的路。
        public const int WorldLayer = 8, PersonLayer = 9, SoftLayer = 10, CompanionLayer = 2;

        // 还没进过大世界时从哪开始：四月八日午休，2 年 C 班。进城没说从哪进，就是校门口。
        const string FirstPlace = "classroom_2c", CityGate = "campus_main:gate";

        const float NearDoor = 2.6f;          // 自动门离人多近打开
        const float DoorLinger = 0.7f;        // 人走开以后再等一会儿关

        public static OpenWorld Current { get; private set; }

        // ---------------------------------------------------------------- IWorld

        public GameRoot Game { get; private set; }
        public PlaceDef Place { get; private set; }
        public string District { get; private set; } = "";
        public Transform Root { get; private set; }
        public Camera Camera => sea != null ? sea.Camera : Lens?.Camera;     // 海里那台带着海的画面，机位还是 Lens 的（SeaStage.cs）
        public IClock Clock => Time;
        public IPlayer Player => Hero;
        public WalkNet Walk { get; private set; } = new WalkNet();
        public IReadOnlyList<Layout> Layouts => set != null ? set.Layouts : Array.Empty<Layout>();
        public bool Exploring { get; private set; }
        // 镜头归玩家转：走动时，坐下、捡东西这种一下就完的事里也是。界面照它锁鼠标，不然每坐一次光标就闪出来一下。
        public bool Looking { get; private set; }
        public Interactable Nearest { get; private set; }
        public event Action<WorldEvent> Happened;
        // 新场所已经装好、玩家站好了，画面还盖着：该摆的人和东西这时候登记。
        public event Action<string> PlaceChanged;

        // ---------------------------------------------------------------- 比 IWorld 多出来的

        public WorldPlayer Hero { get; private set; }        // Position、Yaw、Speed、Jumped、Free……
        public WorldCamera Lens { get; private set; }        // Yaw、Pitch、Held（拍照、过场自己摆相机时设成 true）
        public WorldClock Time { get; private set; }         // Exact、InMaintenance、Weekend……
        public WorldFollower Companion { get; private set; } // 跟着走的人，没有是 null
        public CityLife Life { get; private set; }
        public WorldSky Sky { get; private set; }
        public WorldSound Sound { get; private set; }
        public WorldSave Save { get; private set; }
        public PlaceAssets Assets => set;                    // 当前场所的资产：活动件、街区装好没有
        public IReadOnlyList<Interactable> Things => things;
        public ILinePresenter Lines { get; set; }
        public bool Talking => talks > 0 || Staged;
        internal bool Telling => yarn;                // 正放着一段剧本；看一眼东西、问一句要不要动手不算
        public bool Busy => handling || moving || fighting;  // 有一件事正占着玩家（互动、换场所、战斗）
        public bool Gone => dropped || this == null;         // 已经 Drop 了：等完一段动画回来先看它
        public string Music => Place?.Music;

        // 别的模块接进来的几处。
        public Func<string, string> NodeFor;                 // 地点（街区:名字）现在有没有任务的对话要放，没有返回 null
        public Func<string, string> Closed;                  // 这间店现在关着就返回一句话，开着返回 null
        public Func<Spot, LookNote> LookText = Descriptions.For; // look 点的查看文案，没写到的返回 null
        public Action<Spot> Snap;                            // 打开拍照
        public Func<Awaitable> OldSea;                       // 凌晨三点从手机去旧的缓存海
        public Action<float> Stepping;                       // 走动着的每一帧（秒）：任务计时、迷宫的敌人……

        PlaceAssets set, city;                               // 现在开着的场所；城市装过一次就一直留着，进室内只是藏起来
        GameObject holder, cityHolder;
        (PlaceAssets Set, GameObject Holder) left;           // 刚离开、还没拆的屋子
        WalkNet cityWalk;
        readonly Dictionary<MovingPart, (float Open, float Linger)> doors = new Dictionary<MovingPart, (float, float)>();

        // 登记的互动按场所分开记：城市藏起来时它的留着，回来接着用；室内的走了就丢。
        List<Interactable> things = new List<Interactable>();
        readonly List<Interactable> cityThings = new List<Interactable>();
        readonly RiseUp rise = new RiseUp();
        readonly Lesson lesson = new Lesson();
        readonly Collider[] touching = new Collider[8];

        bool shown, dropped, handling, moving, fighting;
        int talks;
        string leftBehind;                                   // 迷宫进不去的同伴，出来再跟上
        VisualElement veil;
        float veilAt;
        int veilTurn;

        // ---------------------------------------------------------------- 造

        // opening：主线的一场从这里开始，不看存档里人在哪。
        public static async Awaitable<OpenWorld> Create(GameRoot game, WorldSave save, Opening opening = null)
        {
            Current?.Drop();
            var world = new GameObject("Open World").AddComponent<OpenWorld>();
            Current = world;
            world.Game = game;
            world.Save = save;
            await world.Build(opening);
            if (!world.Gone) MazeRun.Watch(world);   // 迷宫里的一切和街上的噪声体，进出它自己管
            return world;
        }

        async Awaitable Build(Opening opening)
        {
            Physics.IgnoreLayerCollision(PersonLayer, CompanionLayer, true);
            Physics.IgnoreLayerCollision(PersonLayer, SoftLayer, true);
            Physics.IgnoreLayerCollision(CompanionLayer, SoftLayer, true);
            stagehand = new Stagehand(this);
            Time = new WorldClock(Game.State, opening?.Minutes ?? Save.minutes) { Sleeping = Skip };
            Time.MaintenanceBegan += () => Blackout().Forget();
            Time.DayChanged += () => Save.Renew(Game.State.month, Game.State.day);   // 记下今天是哪天；睡醒该换的东西归 Quests.Dawn
            Time.SlotChanged += slot => Report(new WorldEvent(Happen.Slot, slot));

            Lens = new WorldCamera(transform);
            Lens.Camera.depth = 10f;
            FigureLight.View = Lens.Camera;
            FigureLight.Water = at => set?.WaterUnder(at);
            Sky = WorldSky.Create(transform, Lens.Camera);
            Sound = new WorldSound(gameObject, Game.Settings);

            if (opening != null) Staged = true;
            var saved = opening == null && Places.Find(Save.place) != null;
            var place = Places.Find(opening != null ? opening.Place : saved ? Save.place : FirstPlace);
            var look = Outfits.Of(this, GameState.PlayerId, place);
            await Figure.Preload(look);
            if (Gone) return;
            Hero = new WorldPlayer(transform, new Figure(look, transform));
            Hero.Stepped += (at, speed) => Tread(at, speed, Hero.Indoors, 0f);
            Hero.Jumped += () => Sound.Jump();
            Hero.Landed += height => Sound.Land(height);
            var with = Save.companion;
            Save.companion = "";
            await Follow(with, place);
            if (Gone) return;

            Life = new CityLife(this) { Quests = Quests.Of(Game), NodeFor = who => NodeFor?.Invoke(who), Companion = () => Companion?.Figure };
            Life.Honked += at => Sound.Call("horn", Vector3.Distance(at, Hero.Position));
            Life.Sounded += (what, at) => Sound.Call(what, Vector3.Distance(at, Hero.Position));

            // 从室内开始也先把城市铺好：第一次出门就不用等。
            if (place.Kind == PlaceKind.Room)
            {
                await OpenCity(DoorInCity(place.Id));
                if (Gone) return;
                HideCity();
            }
            await Enter(place, opening?.At ?? "", saved ? Save.position : (Vector3?)null, Save.yaw);
        }

        // 换衣服：换成另一个模型。
        public async Awaitable Wear(string look)
        {
            await Figure.Preload(look);
            if (Gone) return;
            var was = Hero.Figure;
            Hero.Wear(new Figure(look, transform));
            Recast(was, Hero.Figure);
        }

        // 说着话换了一身（剧情里换场所时）：换衣服是换一个人模，镜头、视线、说到一半的话都接到新的身上。
        internal void Recast(IFigure was, IFigure now)
        {
            if (other == was) other = now;
            if (speaking == was) speaking = now;
            if (watched == was) watched = now;
            if (lately == was) lately = now;
            foreach (var set in new[] { moved, guests, posed, masked }) if (set.Remove(was)) set.Add(now);
            if (gazes.Remove(was, out var gaze)) gazes[now] = gaze;
            Lens.Recast(was, now);
        }

        // 让谁跟着走；空是一个人走。at 只在还没落脚的时候给。
        public async Awaitable Follow(string id, PlaceDef at = null)
        {
            id ??= "";
            if (id == Save.companion) return;
            Save.companion = id;
            Companion?.Dispose();
            Companion = null;
            if (id == "") return;
            var look = Outfits.Of(this, id, at ?? Place);
            await Figure.Preload(look);
            if (Gone || Save.companion != id) return;
            Companion = new WorldFollower(transform, id, new Figure(look, transform), Hero) { SeatBeside = SeatBeside, Indoors = Hero.Indoors };
            if (Place != null) Companion.Join();
            Companion.Shown = shown;
        }

        // ---------------------------------------------------------------- 换场所

        // spawn 是出生点、门、spot、信标的 id，或「街区:名字」；空是默认的出生点。
        public async Awaitable Go(string place, string spawn, bool wipe = true)
        {
            var to = Places.Find(place);
            if (to == null)
            {
                Debug.LogError($"大世界：没有「{place}」这个场所");
                return;
            }
            while (moving && !Gone) await Awaitable.NextFrameAsync();
            if (Gone) return;
            moving = true;
            var covered = false;
            try
            {
                if (wipe)
                {
                    covered = true;
                    var down = to.Kind == PlaceKind.Maze && Place.Kind != PlaceKind.Maze;
                    var up = to.Kind != PlaceKind.Maze && Place.Kind == PlaceKind.Maze;
                    await Game.Transitions.Cover(down ? Wipe.Dive : up ? Wipe.Surface : Wipe.Location, CaptionOf(to, spawn));
                }
                if (Gone) return;
                EndScene();
                await Enter(to, spawn, null, 0f);
            }
            finally
            {
                if (covered) await Game.Transitions.Reveal();
                moving = false;
            }
        }

        // 剧情里换个场所，话接着说（<<enter 场所 [站位]>>），在黑屏里换。到场的人、摆的东西都留在原来那边，到了再叫、再摆。
        // 坐上电车的，一亮就在路上。
        public async Awaitable Travel(string place, string at)
        {
            var to = Places.Find(place) ?? throw new ArgumentException($"没有「{place}」这个场所");
            while (moving && !Gone) await Awaitable.NextFrameAsync();
            if (Gone) return;
            moving = true;
            try
            {
                EndScene();
                await Enter(to, at, null, 0f);
                Ride?.Away();
                stationed = true;
            }
            finally { moving = false; }
        }

        // 坐在电车里；别的地方是 null。
        internal TrainRide Ride { get; private set; }

        // 转场上的地名：进屋报屋名，出门报那一带的名字。
        string CaptionOf(PlaceDef to, string spawn) =>
            to.Kind == PlaceKind.City && city != null && Locate(city.Layouts, to, spawn, Place?.Id) is (Vector3 at, float _, bool _) ? Places.DistrictAt(at).Name : to.Name;

        // position 是读档时的位置；没有就按 at 找落脚点。
        async Awaitable Enter(PlaceDef to, string at, Vector3? position, float yaw)
        {
            var from = Place?.Id;
            var same = Place == to && (to.Kind != PlaceKind.Sea || sea != null);      // 走过一趟迷宫，海还回去了，要重新借
            if (!same)
            {
                Leave();
                if (to.Kind == PlaceKind.City)
                {
                    if (city == null) await OpenCity(position ?? DoorInCity(at));
                    if (Gone) return;
                    set = city;
                    holder = cityHolder;
                    holder.SetActive(true);
                    set.Shown = true;
                    Walk = cityWalk;
                    things = cityThings;
                }
                else
                {
                    holder = Holder(to);
                    var open = to.Kind == PlaceKind.Sea ? await Borrow(to) : await PlaceAssets.Open(to, holder.transform, position ?? Vector3.zero);
                    if (Gone)
                    {
                        open?.Dispose();
                        return;
                    }
                    set = open;
                    Walk = Net(set.Layouts);
                    things = new List<Interactable>();
                }
                Place = to;
                Root = holder.transform;
                Ride = to.Id == TrainRide.Car ? new TrainRide(this, set) : null;
                if (things.Count == 0) Interactions.Fill(this, Layouts);
            }
            // 战斗的画面盖着时也会换地方（输了回信标），那时整个世界是关着的；落脚要靠碰撞，先打开，最后按 shown 收回去。
            holder.SetActive(true);
            set.Shown = true;
            Physics.SyncTransforms();

            if (position == null)
            {
                var spot = Locate(Layouts, to, at, from);
                if (spot == null)
                {
                    Debug.LogError($"大世界：{to.Name}（{to.Id}）里没有叫「{at}」的出生点、门或 spot");
                    spot = Locate(Layouts, to, "", from);
                }
                bool entry;
                (position, yaw, entry) = spot ?? (Vector3.zero, 0f, false);
                if (entry) position = StepIn(position.Value, yaw);
            }
            Hero.Indoors = Lens.Indoors = to.Kind == PlaceKind.Room;
            Hero.Place(position.Value, yaw);
            sea?.Unwall(Hero.Position);
            // 潜空间只有 DeepSeek 进得去；别人在外面等。
            if (to.Kind == PlaceKind.Maze && Companion != null && Companion.Id != "DeepSeek")
            {
                leftBehind = Companion.Id;
                await Follow("");
            }
            else if (to.Kind != PlaceKind.Maze && leftBehind != null)
            {
                var back = leftBehind;
                leftBehind = null;
                await Follow(back);
            }
            if (Gone) return;
            if (Companion != null)
            {
                Companion.Indoors = Hero.Indoors;
                Companion.Join();
            }
            Lens.Ceiling = set.Ceiling;
            Lens.Snap(Hero, yaw);
            District = to.Kind == PlaceKind.City ? Places.DistrictAt(Hero.Position).Key : "";
            var people = Life.Ready();
            TearDown();
            await Furnish();
            await people;
            if (Gone) return;

            Nearest = null;
            if (!same)
            {
                if (to.Kind != PlaceKind.Sea)
                {
                    Game.DropSea();                          // 上岸了，那片海不留着
                    Sky.Enter(to, Layouts, Root);
                }
                Game.UpdateMusic();
                PlaceChanged?.Invoke(to.Id);
            }
            Life.Settle();
            Show(shown);
            if (!same) Arrived(to.Id);
            if (District != "") Arrived(District);
        }

        // 刚进门背后就是墙，镜头没处放：前面空着就多走一步，亮起来看见的是屋子，不是后脑勺；手快多按一下也不会又进了门。
        static Vector3 StepIn(Vector3 at, float yaw)
        {
            const float behind = 2.4f, most = 1.5f, ahead = 1.2f;
            var way = Quaternion.Euler(0f, yaw, 0f) * Vector3.forward;
            float Open(Vector3 dir, float reach) =>
                Physics.SphereCast(at + Vector3.up, 0.25f, dir, out var hit, reach, 1 << WorldLayer | 1 << SoftLayer, QueryTriggerInteraction.Ignore) ? hit.distance : reach;
            for (var step = Mathf.Min(behind - Open(-way, behind), most, Open(way, most + ahead) - ahead); step > 0.2f; step -= 0.25f)
                if (Physics.Raycast(at + way * step + Vector3.up, Vector3.down, out var floor, 1.6f, 1 << WorldLayer, QueryTriggerInteraction.Ignore)
                    && Mathf.Abs(floor.point.y - at.y) < 0.2f && WorldPlayer.Fits(floor.point)) return floor.point;   // 不站到长凳上去
            return at;
        }

        // 主线里去过的不算：自由行动从哪边开始都一样，头一次去的地方照样是头一次。
        void Arrived(string where)
        {
            if (Staged) return;
            WorldSave.Mark(Save.seen, where);
            Report(new WorldEvent(Happen.Enter, where));
        }

        // 落脚的街区换上正式模型再亮画面。碰撞早就全在，等不到也能走，所以有个头。
        async Awaitable Furnish()
        {
            var piece = District != "" ? set.Piece(District) : null;
            for (var t = 0f; piece != null && !piece.Ready && t < 12f && !Gone; t += UnityEngine.Time.unscaledDeltaTime)
            {
                set.Step(Lens.Camera);
                await Awaitable.NextFrameAsync();
            }
        }

        void Leave()
        {
            Sweep(true);
            Lens.Ceiling = null;
            doors.Clear();
            Nearest = null;
            Ashore();
            if (set == null) return;
            if (set == city) HideCity();
            else
            {
                holder.SetActive(false);
                left = (set, holder);
            }
            set = null;
            holder = null;
        }

        // 离开的那间屋子晚一步才拆：里面的人由 CityLife 收（Life.Ready 一开头），屋子先没了他们就跟着没了。
        void TearDown()
        {
            left.Set?.Dispose();
            if (left.Holder != null) Destroy(left.Holder);
            left = default;
        }

        GameObject Holder(PlaceDef place)
        {
            var go = new GameObject(place.Id);
            go.transform.SetParent(transform, false);
            return go;
        }

        async Awaitable OpenCity(Vector3 near)
        {
            var place = Places.Find(Places.City);
            cityHolder = Holder(place);
            var open = await PlaceAssets.Open(place, cityHolder.transform, near);
            if (Gone)
            {
                open.Dispose();
                return;
            }
            city = open;
            cityWalk = Net(city.Layouts);
        }

        void HideCity()
        {
            city.Shown = false;
            cityHolder.SetActive(false);
        }

        // 道路的路网最先并进去，街区的口子焊到它上面。
        static WalkNet Net(IReadOnlyList<Layout> layouts)
        {
            var net = new WalkNet();
            foreach (var l in layouts) if (l.Key == Places.Roads) net.Merge(l);
            foreach (var l in layouts) if (l.Key != Places.Roads) net.Merge(l);
            return net;
        }

        // 城市还没装时，这道门在哪：决定先装哪个街区。只有从室内的存档进来时用得到。
        static Vector3 DoorInCity(string at)
        {
            var (area, id) = Split(string.IsNullOrEmpty(at) ? CityGate : at);
            if (Places.District(area) is DistrictDef known) return known.Centre;
            // 教室、学生会室的门在走廊里，走廊的门才在街上。
            for (var room = Places.Find(id); room != null && room.Kind == PlaceKind.Room && room.Out != Places.City; room = Places.Find(room.Out)) id = room.Out;
            foreach (var d in Places.Districts)
            {
                var l = LayoutReader.Read(d.Key, "layout", d.Centre, d.Key);
                var door = l?.Doors.Find(x => x.Id == id);
                if (door != null) return door.Pos;
            }
            return Places.District("campus_main").Centre;
        }

        // ---------------------------------------------------------------- 找地方

        // 「街区:名字」拆开；没写街区的第一个是空。
        static (string Area, string Name) Split(string id)
        {
            var colon = id.IndexOf(':');
            return colon < 0 ? ("", id) : (id.Substring(0, colon), id.Substring(colon + 1));
        }

        public static string NameOf(Spot s) => s.Area + ":" + s.Id;

        // 站到哪、朝哪；Entry 是从门或出生点进来的。门：街上站在门外，屋里站在门里，背对着门。
        static (Vector3 At, float Yaw, bool Entry)? Locate(IReadOnlyList<Layout> layouts, PlaceDef place, string at, string from)
        {
            if (string.IsNullOrEmpty(at) && place.Kind == PlaceKind.City) at = CityGate;
            var (area, name) = Split(at ?? "");
            bool In(Layout l) => area == "" || l.Key == area;
            (Vector3, float, bool) Before(Layout l, Door d)
            {
                var side = DoorWay.Side(l, d);
                return (d.Pos + side * 0.95f, Mathf.Atan2(side.x, side.z) * Mathf.Rad2Deg, true);
            }
            // 信标：站在跟前，脸朝着它，镜头在人背后，信标才不挡着。
            (Vector3, float, bool) By(Vector3 beacon, float open)
            {
                var stand = WorldPlayer.Around(beacon, open, 1.6f);
                var way = beacon - stand;
                return (stand, way.sqrMagnitude > 0.1f ? Mathf.Atan2(way.x, way.z) * Mathf.Rad2Deg : open, false);
            }
            foreach (var l in layouts)
                if (In(l)) foreach (var s in l.Spawns) if (name == "" || s.Id == name)      // 和门同名的出生点偶尔摆反了：别一出来就脸贴着门
                    return (s.Pos, name != "" && l.Doors.Find(d => d.Id == name) is Door door && Vector3.Dot(Quaternion.Euler(0f, s.Yaw, 0f) * Vector3.forward, door.Pos - s.Pos) > 0.5f ? s.Yaw + 180f : s.Yaw, true);
            foreach (var l in layouts)
                if (In(l)) foreach (var d in l.Doors) if (name == "" || d.Id == name) return Before(l, d);
            foreach (var l in layouts)
            {
                if (!In(l)) continue;
                foreach (var s in l.Spots)
                {
                    if (s.Id != name || area == "" && Places.Find(name) != null) continue;      // 进门时 at 是来的那个场所，别认成同名的点（家里阳台上的拍照点就叫 city）
                    return s.Kind == "wifi" ? By(s.Pos, s.Yaw) : (s.Pos + Quaternion.Euler(0f, s.Yaw, 0f) * Vector3.forward * (s.Kind == "sit" ? 0.7f : 0f), s.Yaw, false);
                }
                foreach (var b in l.Beacons) if (b.Id == name) return By(b.Pos, 180f);
                foreach (var m in l.Marks) if (m.Id == name) return (m.Pos, m.Yaw, false);
            }
            // 屋里的门有的写着 city，有的写着 exit：通到来的那个地方的就是它。
            if (place.Kind == PlaceKind.Room && from != null)
                foreach (var l in layouts)
                    foreach (var d in l.Doors) if (Places.Through(place.Id, d.Id).Place == from) return Before(l, d);
            return null;
        }

        // 认 spot、门、出生点、信标、剧情站位的 id，也认「街区:名字」；不在当前场所是 null。
        public Spot FindSpot(string id) => Seek(Layouts, id);

        // 城里的这个地点在学校天台上；人在屋里时也答得出，城市装过就一直留着。
        public bool OnRoof(string id) => city != null && Seek(city.Layouts, id) is Spot s && Places.OnRoof(s.Pos);

        static Spot Seek(IReadOnlyList<Layout> layouts, string id)
        {
            if (string.IsNullOrEmpty(id)) return null;
            var (area, name) = Split(id);
            foreach (var l in layouts)
                foreach (var s in l.Spots) if (s.Id == name && (area == "" || s.Area == area)) return s;
            foreach (var l in layouts)
            {
                if (area != "" && l.Key != area) continue;
                foreach (var d in l.Doors) if (d.Id == name) return new Spot { Id = name, Kind = "door", Name = d.Name, Pos = d.Pos, Yaw = d.Yaw, Area = l.Key };
                foreach (var s in l.Spawns) if (s.Id == name) return new Spot { Id = name, Kind = "spawn", Name = "", Pos = s.Pos, Yaw = s.Yaw, Area = l.Key };
                foreach (var b in l.Beacons) if (b.Id == name) return new Spot { Id = name, Kind = "wifi", Name = "信标", Pos = b.Pos, Area = l.Key };
                foreach (var m in l.Marks) if (m.Id == name) return new Spot { Id = name, Kind = "mark", Name = "", Pos = m.Pos, Yaw = m.Yaw, Area = l.Key };
            }
            return null;
        }

        // ---------------------------------------------------------------- 互动

        public void Add(Interactable it)
        {
            if (it != null && !things.Contains(it)) things.Add(it);
        }

        public void Remove(Interactable it)
        {
            things.Remove(it);
            cityThings.Remove(it);
            if (Nearest == it) Nearest = null;
        }

        public void Interact()
        {
            if (Exploring && Nearest != null) Use(Nearest).Forget();
        }

        async Awaitable Use(Interactable it)
        {
            handling = true;
            Exploring = false;
            try
            {
                if (!Hero.Seated && !(it is SeatSpot)) Hero.Face(it.Prompt);
                await it.Use(this);
            }
            finally
            {
                handling = false;
            }
        }

        // 做完 what 之前，玩家走不动也碰不了东西：把人挪回某个地方时，黑下来的那一会儿不能再去开别的头。
        public async Awaitable Hold(Func<Awaitable> what)
        {
            handling = true;
            Exploring = false;
            try
            {
                await what();
            }
            finally
            {
                handling = false;
            }
        }

        // 够得着的里面挑最像玩家想碰的那个：先看优先级，再看近不近、身子和镜头是不是朝着它；人和镜头都背对着的，前面还有
        // 别的就轮不到它。优先级低的正对着、就在手边时也抢得过（吧台边的高凳、柜台角上的台灯，不能老让柜台占着）；座位到处
        // 都是，平时让给别的。已经选中的占一点便宜，站在两个东西中间时提示才不会来回跳。
        void Choose()
        {
            if (Hero.Seated)
            {
                rise.At = lesson.At = Hero.Position;
                Nearest = !Hero.Settled ? null : Lesson.On(this) ? lesson : (Interactable)rise;
                return;
            }
            Interactable best = null;
            var top = float.MinValue;
            var me = Hero.Position;
            var body = Quaternion.Euler(0f, Hero.Yaw, 0f) * Vector3.forward;
            var view = Lens.Forward;
            for (var i = 0; i < things.Count; i++)
            {
                var it = things[i];
                var way = it.At - me;
                var held = it == Nearest;
                if (Mathf.Abs(way.y) > 1.9f) continue;
                way.y = 0f;
                var far = way.magnitude;
                if (far > it.Radius + (held ? 0.25f : 0f)) continue;
                var toward = it.Prompt - me;   // 朝没朝着它看的是东西在哪，At 有时是站的地方
                toward.y = 0f;
                toward = toward.sqrMagnitude > 0.0025f ? toward.normalized : body;
                float faced = Vector3.Dot(body, toward), seen = Vector3.Dot(view, toward);
                var score = it.Priority * 3f - far + faced * 0.6f + seen * 0.7f + (held ? 0.4f : 0f) - (faced < 0f && seen < 0f && far > 0.7f ? 4f : 0f);
                if (it.Priority <= 0) score += faced > 0.6f && seen > 0f && far < 1f ? 2.8f : it is SeatSpot ? -0.4f : 0f;
                if (score <= top || !it.Available || !Reachable(it)) continue;
                top = score;
                best = it;
            }
            Nearest = best;
        }

        // 隔着墙的够不着；它自己的那点外壳不算墙。
        bool Reachable(Interactable it)
        {
            var from = Hero.Position + Vector3.up * 1.25f;
            var to = it.Touch;
            to.y = Mathf.Min(to.y, from.y + 0.3f);
            return !Physics.Linecast(from, to, out var hit, 1 << WorldLayer, QueryTriggerInteraction.Ignore) || (hit.point - to).sqrMagnitude < 0.8f;
        }

        // 这个座位上有没有人。站在旁边的玩家自己不算。
        public bool Sitting(Vector3 seat)
        {
            if (Hero.Seated && (Hero.Position - seat).sqrMagnitude < 0.16f) return true;
            if (Companion != null && Companion.Seated && (Companion.Position - seat).sqrMagnitude < 0.16f) return true;
            var count = Physics.OverlapSphereNonAlloc(seat + Vector3.up * 0.35f, 0.2f, touching, 1 << PersonLayer, QueryTriggerInteraction.Collide);
            for (var i = 0; i < count; i++) if (touching[i] != Hero.Controller) return true;
            return false;
        }

        (Vector3 At, float Yaw)? SeatBeside(Vector3 at)
        {
            SeatSpot best = null;
            var near = 1.9f;
            foreach (var it in things)
            {
                if (!(it is SeatSpot s)) continue;
                var far = Vector3.Distance(s.At, at);
                if (far < 0.35f || far >= near || s.Taken) continue;
                near = far;
                best = s;
            }
            return best != null ? (best.At, best.Yaw) : ((Vector3, float)?)null;
        }

        public LookNote Describe(Spot spot)
        {
            var note = LookText?.Invoke(spot);
            if (note == null) Debug.LogError($"大世界：{NameOf(spot)}（{spot.Name}）没有查看文案");
            return note;
        }

        // ---------------------------------------------------------------- 对话

        // 一场对话里的人：对面是谁，谁在说，说到什么时候。
        IFigure other, speaking;
        AudioClip voice;
        float mouth;
        readonly HashSet<IFigure> moved = new HashSet<IFigure>();   // 动过表情和视线的，说完还原
        readonly Dictionary<IFigure, Func<Vector3>> gazes = new Dictionary<IFigure, Func<Vector3>>(); // <<look>> 说了要看着哪儿的
        readonly HashSet<IFigure> guests = new HashSet<IFigure>();  // 这场对话里剧情叫来的人
        readonly HashSet<IFigure> posed = new HashSet<IFigure>();   // 剧情让摆着样子的主角和同伴（<<pose>>）
        readonly HashSet<IFigure> masked = new HashSet<IFigure>();  // 剧情让戴着面具的人（<<wear>>）
        IFigure watched;                                            // 镜头正单独给着的那个
        IFigure lately;                                             // 这场话里最后开口的那位，或者一开始就在跟他说话的：收了镜头接着是主角先开口，对面就是他
        bool onlooking;                                             // 主角在旁边看着（<<view>>）：谁说话镜头就单独给谁
        bool stationed;                                             // 剧情摆过主角的位置，不再自己挪
        bool studying;                                              // 主角正拿着东西端详（<<study>>）
        bool yarn;
        Stagehand stagehand;

        static bool Alive(IFigure f) => f != null && f.Root != null;

        public async Awaitable Talk(string node, Interactable who = null)
        {
            while (yarn && !Gone) await Awaitable.NextFrameAsync();   // Yarn 一次只跑得了一段
            if (Gone) return;
            if (Game.StoryRunner == null)
            {
                Debug.LogError($"大世界：剧情没有在跑，放不了 {node}");
                return;
            }
            yarn = true;
            talks++;
            try
            {
                // 一进门就开始的话：先等换好衣服。换衣服排在到场的同一帧里，隔一帧才看得到它忙。
                if (moving) await Awaitable.NextFrameAsync();
                while (Outfits.Busy && !Gone) await Awaitable.NextFrameAsync();
                await Meet(who);
                if (!Gone) await Game.StoryRunner.RunHint(node, stagehand);
            }
            finally
            {
                yarn = false;
                Finished();
            }
        }

        // 不经过 Yarn 的一句话。
        public async Awaitable Say(string text, LineKind kind = LineKind.Narration, string speaker = null)
        {
            if (string.IsNullOrEmpty(text)) return;
            talks++;
            try { await stagehand.PresentLine(new LineInfo { Id = "world:" + text, Text = text, Kind = kind, Speaker = speaker }, Never, Never); }
            finally { Finished(); }
        }

        // 走到跟前，对面只说一句。
        public async Awaitable Say(Interactable who, string text, string face)
        {
            talks++;
            try
            {
                await Meet(who);
                if (!Gone) await stagehand.PresentLine(new LineInfo { Id = "world:" + text, Text = text, Kind = LineKind.Speech, Speaker = who.Label, Face = face }, Never, Never);
            }
            finally { Finished(); }
        }

        // 看着 at 说一段旁白。act 是开口之前先做的动作（参拜）：做到那一下（合掌）话才出来，后半段边看边做完。
        public async Awaitable Look(Vector3 at, string text, string act = "")
        {
            talks++;
            try
            {
                await Meet(null, at);
                if (!Gone && act != "")
                {
                    Hero.Figure.Play(act);
                    await Anim.Wait(Motions.Hit(act));
                }
                if (!Gone) await Say(text);
            }
            finally { Finished(); }
        }

        // 看着 at 让玩家选；返回第几个，没选成是 -1。
        public async Awaitable<int> Ask(Vector3 at, params string[] options)
        {
            talks++;
            try
            {
                if (!Lens.Staged) await Meet(null, at);
                return Gone || Lines == null ? -1 : await Lines.PresentOptions(options, Array.ConvertAll(options, _ => true), Never);
            }
            finally { Finished(); }
        }

        bool Never() => Gone;

        void Finished()
        {
            talks--;
            if (!Gone && talks == 0) EndScene();
        }

        Awaitable Meet(Interactable who)
        {
            var person = who != null && who.Label != "" ? who.Label : null;
            return Meet(person != null ? Life.Find(person) : null, who?.Prompt, person != null ? Life.Across(person) : null);
        }

        // 开始说话：两个人站到说话的距离、转过来，镜头架好。across 是对面站在柜台里面时，客人站的那一点。
        async Awaitable Meet(IFigure with, Vector3? thing, Vector3? across = null)
        {
            other = with;
            if (Alive(with))
            {
                Life.Heed(with);
                var at = with.Root.position;
                var stand = Hero.Seated ? null : BoothOf(with)?.Stand;
                if (stand != null && (!Clear(stand.Pos) || stand.Sit && Sitting(stand.Pos))) stand = null;
                if (stand != null && stand.Sit)
                {
                    await Hero.WalkTo(Hero.Beside(stand.Pos, stand.Yaw), stand.Yaw, 2.4f, Never);
                    if (Gone) return;
                    Hero.Sit(stand.Pos, stand.Yaw);
                    while (!Gone && !Hero.Settled) await Awaitable.NextFrameAsync();
                    if (Gone) return;
                }
                else if (!Hero.Seated && (stand == null ? Closer(at, across) : Off(stand.Pos) > 0.3f ? stand.Pos : (Vector3?)null) is Vector3 to)
                {
                    var way = at - to;
                    var far = Vector3.Distance(to, Hero.Position);
                    await Hero.WalkTo(to, Mathf.Atan2(way.x, way.z) * Mathf.Rad2Deg, Mathf.Clamp(0.4f + far / 2.4f, 0.7f, 2.8f), Never);
                    if (Gone) return;
                }
                if (!Hero.Seated) Hero.Face(at);
            }
            else if (thing is Vector3 t && !Hero.Seated) Hero.Face(t);
            Lens.Open(Hero.Figure, with, with == null ? thing : null, Bystander(with), booth: Framing(with));
        }

        // with 守着的那处地方自带的机位，没有是 null。机位是对着平常站的、坐的那一点架的，人不在那一点上就不算。
        Booth BoothOf(IFigure with)
        {
            if (!Alive(with) || !(Life.Haunt(with) is string spot)) return null;
            var (area, name) = Split(spot);
            foreach (var l in Layouts)
            {
                if (area != "" && l.Key != area) continue;
                CameraShot Of(string who) => l.Shots.Find(s => s.Id == $"talk_{name}_{who}");
                var booth = new Booth { Stand = l.Marks.Find(m => m.Id == "talk_" + name), Two = Of("two"), You = Of("you"), Me = Of("me") };
                if (booth.Two == null && booth.You == null && booth.Me == null) continue;
                return booth.You == null || new Vector2(booth.You.Look.x - with.Eyes.x, booth.You.Look.z - with.Eyes.z).magnitude < 0.7f ? booth : null;
            }
            return null;
        }

        // 主角也站在该站的那一点上，自带的机位才用得上。
        Booth Framing(IFigure with) => BoothOf(with) is Booth b && (b.Stand == null || Off(b.Stand.Pos) < 0.5f) ? b : null;

        // 主角离那一点多远；到那一点膝盖高没有东西拦着。
        float Off(Vector3 at) => new Vector2(at.x - Hero.Position.x, at.z - Hero.Position.z).magnitude;
        bool Clear(Vector3 at) => Mathf.Abs(at.y - Hero.Position.y) < 1.2f && !Physics.Linecast(Hero.Position + Vector3.up * 0.55f, at + Vector3.up * 0.55f, 1 << WorldLayer, QueryTriggerInteraction.Ignore);

        // 事件自己开的对话，头一个开口的人在几步以外：主角先走过去，再听他说。人是剧情叫来的、主角的位置剧情摆过、主角坐着或者躲在
        // 旁边看，站位就是剧情要的样子，不动。
        async Awaitable Approach(LineInfo line)
        {
            if (onlooking || stationed || Hero.Seated || Alive(other)) return;
            var who = SpeakerOf(line);
            if (!Alive(who) || who == Hero.Figure || guests.Contains(who)) return;
            var way = who.Root.position - Hero.Position;
            if (Mathf.Abs(way.y) > 1.2f || way.magnitude > 7f || new Vector2(way.x, way.z).magnitude < 2.4f) return;
            await Meet(who, null, Life.Across(line.Speaker));
        }

        // 和站在 at 的人说话，主角该挪到哪；现在就合适，或者中间隔着东西过不去，是 null。
        Vector3? Closer(Vector3 at, Vector3? across)
        {
            var me = Hero.Position;
            var way = me - at;
            way.y = 0f;
            var apart = way.magnitude;
            if (across is Vector3 front)
            {
                var off = me - front;
                off.y = 0f;
                if (off.magnitude < apart) return off.magnitude > 0.45f ? front : (Vector3?)null;
            }
            if (apart <= 1.9f && apart >= 0.95f) return null;
            var to = at + (apart > 0.05f ? way / apart : -(Quaternion.Euler(0f, Hero.Yaw, 0f) * Vector3.forward)) * 1.45f;
            to.y = me.y;
            var knee = Vector3.up * 0.55f;
            return Physics.Linecast(me + knee, to + knee, 1 << WorldLayer, QueryTriggerInteraction.Ignore) ? (Vector3?)null : to;
        }

        // 站在旁边听的同伴：镜头躲开她那一侧。
        IFigure Bystander(IFigure with) => Companion != null && Companion.Figure != with ? Companion.Figure : null;

        void EndScene()
        {
            Lens.Close();
            Hush();
            foreach (var f in moved)
            {
                if (!Alive(f)) continue;
                f.Face(null);
                f.LookAt(null);
            }
            moved.Clear();
            gazes.Clear();
            guests.Clear();
            foreach (var f in posed) if (Alive(f)) f.Pose(f == Hero.Figure && Hero.Seated || Companion != null && f == Companion.Figure && Companion.Seated ? "sit" : null);
            posed.Clear();
            foreach (var f in masked) if (Alive(f)) f.Wear(null);
            masked.Clear();
            if (studying) (Hero.Figure as Figure)?.Stop();
            Companion?.Free();
            Pour(false);
            Tidy();
            Life?.Release();
            if (Companion != null) Companion.Attention = null;
            other = watched = null;
            onlooking = stationed = pinned = studying = false;
            lately = null;
        }

        void Hush()
        {
            if (Alive(speaking)) speaking.Talking = false;
            speaking = null;
            voice = null;
        }

        IFigure SpeakerOf(LineInfo line)
        {
            if (line.Kind == LineKind.Player) return Hero.Figure;
            return line.Kind == LineKind.Speech || line.Kind == LineKind.Shadow || line.Kind == LineKind.Thinking ? FindFigure(line.Speaker) : null;
        }

        // 在场的人：主角、同伴、路上的人，按显示名或 id。
        public IFigure FindFigure(string who)
        {
            if (string.IsNullOrEmpty(who)) return null;
            if (Me(who)) return Hero.Figure;
            if (ActorOf(who) is Actor actor) return actor.Figure;
            if (Companion != null && Companion.Id == who) return Companion.Figure;
            return Life?.Find(who);
        }

        // 剧情里让谁原地换个样子（<<pose 人 姿势>>）。说完话各自回到原来的样子。
        public void Hold(string who, string pose)
        {
            var mate = Mate(who) ? Companion.Figure : null;
            if (mate == null && !Me(who))
            {
                Life.Hold(who, pose);
                return;
            }
            var to = Motions.Pose(pose);
            if (to.Lie || to.Seat != (mate == null ? Hero.Seated : Companion.Seated)) throw new ArgumentException($"{who} 不能原地换成「{pose}」");
            var figure = mate ?? Hero.Figure;
            figure.Pose(pose);
            posed.Add(figure);
        }

        // 剧情里让谁戴上、扶正、摘下面具（<<wear 人 面具|off [歪几度]>>）。说完话都摘掉。
        public void Wear(string who, string item, float askew)
        {
            var f = FindFigure(who) ?? throw new ArgumentException($"「{who}」不在这里，戴不了 {item}");
            f.Wear(item, askew);
            masked.Add(f);
        }

        // 说的是跟着走的那个人。
        bool Mate(string who) => Companion != null && string.Equals(Companion.Id, who, StringComparison.OrdinalIgnoreCase);

        // 剧情里说谁来了：真的到场（<<bring 人 地点 姿势>>）。「我」是主角自己换个地方；跟着走的人站过去，说完话再跟上来。
        public async Awaitable Bring(string who, string spot, string pose)
        {
            if (who == "我")
            {
                if (!(FindSpot(spot) is Spot at))
                {
                    Debug.LogError($"大世界：没有「{spot}」这个地点，主角去不了");
                    return;
                }
                var sit = pose == "sit";
                stationed = true;
                Life.Clear(at.Pos);
                Hero.Place(sit ? Hero.Beside(at.Pos, at.Yaw) : at.Pos, at.Yaw);
                if (sit)
                {
                    Hero.Sit(at.Pos, at.Yaw);
                    while (!Gone && !Hero.Settled) await Awaitable.NextFrameAsync();
                    if (Gone) return;
                }
                else Hold(who, pose);
                Reframe();
                return;
            }
            if (Mate(who))
            {
                if (!(Life.Post(who, spot, pose) is (Vector3 to, float turn, bool seated, string way))) return;
                Companion.Post(to, turn, seated);
                Companion.Figure.Pose(way);
                posed.Add(Companion.Figure);
                guests.Add(Companion.Figure);
                if (Companion.Figure == other) Reframe();
                return;
            }
            await Life.Bring(who, spot, pose);
            if (Gone || !(Life.Find(who) is IFigure figure) || !Alive(figure)) return;
            guests.Add(figure);
            if (figure == other) Reframe();
        }

        // 剧情里自己走过去（<<walk 人 地点 [姿势|gone] [拿着走]>>）：直着走，不等走到，剧本接着往下演；路上有没有东西挡着，写剧本的时候看好。
        // 姿势写 gone 的走到那里人就不见了；最后一项是路上端着、捧着东西的姿势。
        public void Usher(string who, string spot, string pose, string carry)
        {
            if (carry != "" && !Motions.Pose(carry).Walks) throw new ArgumentException($"「{carry}」不是能走着摆的姿势");
            var mate = Mate(who);
            if (!mate && !Me(who)) { Life.Walk(who, spot, pose, carry); return; }
            if (pose == "gone" || Motions.Seated(pose)) throw new ArgumentException($"主角和跟着走的人只能走过去站着，不能「{pose}」");
            if (!(FindSpot(spot) is Spot at)) throw new ArgumentException($"没有「{spot}」这个地点");
            Stride(mate, at, pose, carry).Forget();
        }

        async Awaitable Stride(bool mate, Spot at, string pose, string carry)
        {
            var figure = mate ? Companion.Figure : Hero.Figure;
            if (!mate) stationed = true;
            figure.Pose(carry == "" ? null : carry);
            posed.Add(figure);
            if (mate) await Companion.WalkTo(at.Pos, at.Yaw, Stroll);
            else await Hero.WalkTo(at.Pos, at.Yaw, 20f, () => !Talking, Stroll);
            if (!Gone && Talking && Alive(figure)) figure.Pose(pose);
        }

        // 说着话的两个人有一个换了地方，原来的机位作废：还在跟前就重新架一次，走远了就等下一个开口的人。
        void Reframe()
        {
            if (onlooking || !Alive(other)) return;
            if (Vector3.Distance(other.Root.position, Hero.Position) > 7f)
            {
                other = null;
                return;
            }
            if (!Hero.Seated) Hero.Face(other.Root.position);
            Lens.Open(Hero.Figure, other, null, Bystander(other), booth: Framing(other));
        }

        // 「客人」是没有名字的人：这间屋里的，在街上是主角跟前这一片的，一个不剩。within 是街上多远以内，0 是一整片（Crowd.Hush）。
        public void SendAway(string who, float within = 0f)
        {
            if (Mate(who)) Companion.Join();                       // 跟着走的人不走开，回到身边
            else if (who != "客人") Life.SendAway(who);
            else Life.Empty(Hero.Position, within);
        }

        public void Linger(string who, string word, string mood) => Life.Linger(who, word, mood);

        // 黑着屏过去了一阵子：街上的人照这会儿该有的样子重新摆，不是一小时前的那几位。
        public void Refill()
        {
            Sky.Settle(Clock);
            Life.Settle();
        }

        // 一声很响的（<<loud>>）：近处的人回头看主角，鸽子飞走。
        public void Loud() => Life.Loud();

        // 剧情里说下雨了（<<weather rain>>）；停了、说完话，又听预报的。
        public void Pour(bool on)
        {
            if (on == pouring) return;
            pouring = on;
            if (on) Sky.Pour();
            else Sky.FollowForecast();
        }

        bool pouring;

        // 主角把刚拿到的东西举到眼前端详（<<study 道具>>），镜头绕到他面前给个半身：读便签、拆纸飞机。刚捡起来的接着那个动作停住，
        // 看到说完话为止；别的和 View 一样。
        public void Study(string item)
        {
            View(null);
            onlooking = studying = true;
            if (Hero.Figure is Figure me)
            {
                if (me.Playing != "PickUp")
                {
                    me.Play("pickup", item);
                    me.Resume(Motions.Hit("pickup"));
                }
                me.Stay(Held);
            }
            Lens.Study(Hero.Figure, !Hero.Seated);
        }

        const float Held = 1.2f;                                    // 捡东西的动作里，举到眼前看着的那一刻

        // 镜头越过主角的肩膀看向那里（<<view 地点>>）：台上的演出、对面的窗户。这时候主角只是看着，谁说话就单独给谁一个近景；
        // 不写地点是看完了，下一个开口的人又是面对面说话。
        public void View(string spot)
        {
            Unlook();
            if (Alive(other)) lately = other;
            other = watched = null;
            pinned = false;
            onlooking = spot != null;
            if (!onlooking) return;
            if (FindSpot(spot) is Spot at) Lens.Open(Hero.Figure, null, at.Pos + Vector3.up * 1.1f);
            else Debug.LogError($"大世界：没有「{spot}」这个地点，镜头不知道看哪");
        }

        // 直接切到补充文件里起了名字的机位（<<shot 街区:名字 [hold]>>）：一长桌人、整个院子，从主角肩膀后面看不全的。别的和 View 一样，<<view>> 收。
        // hold：谁开口都不切近景，就用这个画面演到下一次换机位。
        public void Show(string shot, bool hold)
        {
            var plan = Framed(shot);
            Unlook();
            if (Alive(other)) lately = other;
            other = watched = null;
            onlooking = true;
            pinned = hold;
            Lens.Show(plan);
        }

        // 换了机位，刚才面对面说话时看着对方的都收回来，不盯着一个空位置。
        void Unlook()
        {
            gazes.Clear();
            foreach (var f in moved) if (Alive(f)) f.LookAt(null);
        }

        // 剧情里说谁看着哪儿（<<look 人 地点|人|off>>）：只转头和眼睛，看到下一次换机位、说 off 或者说完话为止。
        public void Gaze(string who, string to)
        {
            var figure = FindFigure(who);
            if (!Alive(figure)) throw new ArgumentException($"{who} 不在这里");
            moved.Add(figure);
            gazes.Remove(figure);
            if (to == "off")
            {
                figure.LookAt(null);
                return;
            }
            var seen = FindFigure(to);
            if (Alive(seen)) gazes[figure] = () => (FindFigure(to) is IFigure still && Alive(still) ? still : figure).Eyes;
            else if (FindSpot(to) is Spot at) gazes[figure] = () => at.Pos;
            else throw new ArgumentException($"「{to}」既不是在场的人，也不是这里的地点");
        }

        // 一句话开始：镜头给过去，换表情，张嘴。
        void Deliver(LineInfo line)
        {
            var who = SpeakerOf(line);
            if (!Alive(who)) who = null;
            var far = who != null && who != Hero.Figure && Vector3.Distance(who.Root.position, Hero.Position) > 7f;
            // 隔着老远说话的，只有剧情叫来的才算数（主角躲着看）；别的人还在别处忙，镜头不过去。
            if (far && !onlooking && !guests.Contains(who)) who = null;
            if (who != null && who != Hero.Figure && (far || onlooking))
            {
                if (!pinned && !Alive(other) && watched != who) Lens.Solo(watched = who);
            }
            // 事件自己开的对话没有指明对面是谁：第一个在跟前开口的就是。
            else if (who != null && who != Hero.Figure && !Alive(other))
            {
                other = who;
                Life.Heed(who);
                if (!Hero.Seated) Hero.Face(who.Root.position);
                Lens.Open(Hero.Figure, who, null, Bystander(who), booth: Framing(who));
            }
            // 刚收了镜头，主角先开口：还是和刚才那位面对面，不然镜头停在上一个人的近景上。
            else if (who != null && !onlooking && !Alive(other) && Alive(lately) && Vector3.Distance(lately.Root.position, Hero.Position) < 3.5f)
            {
                other = lately;
                Life.Heed(other);
                if (!Hero.Seated) Hero.Face(other.Root.position);
                Lens.Open(Hero.Figure, other, null, Bystander(other), cut: true, booth: Framing(other));
            }
            if (who != null && who != Hero.Figure) lately = who;
            Lens.Speaker(who);
            Hush();
            if (who == null) return;
            who.Face(line.Face);
            moved.Add(who);
            if (line.Kind == LineKind.Thinking) return;
            speaking = who;
            voice = line.Voice;
            mouth = Mathf.Clamp(line.Text.Length * 0.1f, 0.5f, 6f);
        }

        // 每帧：嘴跟着配音开合（没有配音的按字数），大家看着说话的人。
        void Perform(float dt)
        {
            if (!Talking) return;
            if (Alive(speaking))
            {
                mouth -= dt;
                speaking.Talking = voice != null ? Game.Audio.Voicing(voice) : mouth > 0f;
            }
            if (Staged)
            {
                Attend();
                return;
            }
            var hero = Hero.Figure;
            if (Alive(other))
            {
                hero.LookAt((Alive(speaking) && speaking != hero ? speaking : other).Eyes);
                other.LookAt((Alive(speaking) && speaking != other ? speaking : hero).Eyes);
                moved.Add(hero);
                moved.Add(other);
            }
            else if (onlooking && Alive(speaking) && speaking != hero)
            {
                hero.LookAt(speaking.Eyes);
                moved.Add(hero);
            }
            if (Companion != null) Companion.Attention = Alive(speaking) && speaking != Companion.Figure ? speaking.Eyes : Alive(other) && other != Companion.Figure ? other.Eyes : hero.Eyes;
            foreach (var gaze in gazes) if (Alive(gaze.Key)) gaze.Key.LookAt(gaze.Value());
        }

        // 夹在 Yarn 和界面之间：每句话先动镜头和人，字和选项还是交给界面演。
        sealed class Stagehand : ILinePresenter
        {
            readonly OpenWorld world;
            public Stagehand(OpenWorld world) { this.world = world; }

            public async Awaitable PresentLine(LineInfo line, Func<bool> nextRequested, Func<bool> hurryRequested)
            {
                if (world.Gone) return;
                if (world.Lines == null)
                {
                    Debug.LogError("大世界：没有接上对话界面（OpenWorld.Lines）");
                    return;
                }
                await world.Approach(line);
                if (world.Gone) return;
                world.Deliver(line);
                try { await world.Lines.PresentLine(line, nextRequested, hurryRequested); }
                finally { if (!world.Gone) world.Hush(); }
            }

            public async Awaitable<int> PresentOptions(string[] texts, bool[] available, Func<bool> cancelled)
            {
                if (world.Gone || world.Lines == null) return -1;
                world.Lens.Asking();
                return await world.Lines.PresentOptions(texts, available, cancelled);
            }
        }

        // ---------------------------------------------------------------- 战斗、事件

        public async Awaitable<bool> Fight(BattleDef def, BattleOpening opening)
        {
            if (def == null)
            {
                Debug.LogError("大世界：没有这场战斗");
                return false;
            }
            fighting = true;
            var records = Game.Battle.Records;
            var before = records.Count;
            try { await Game.RunBattle(def, opening); }
            finally { fighting = false; }
            return records.Count > before && records[records.Count - 1].Outcome == "胜利";
        }

        public void Report(WorldEvent e) => Happened?.Invoke(e);

        // ---------------------------------------------------------------- 黑场

        // 3D 画面上的一层黑，压在界面下面：钟和对白框还看得见。to 1 是全黑。
        public async Awaitable Fade(float to, float seconds)
        {
            if (veil == null)
            {
                veil = new VisualElement { pickingMode = PickingMode.Ignore };
                Ui.Fill(veil);
                Ui.Bg(veil, Color.black);
                Game.Frame.parent.Insert(0, veil);
            }
            var turn = ++veilTurn;
            var from = veilAt;
            await Anim.Tween(seconds, t =>
            {
                if (turn != veilTurn || Gone) return;
                veilAt = Mathf.Lerp(from, to, t);
                Ui.Opacity(veil, veilAt);
                Ui.Show(veil, veilAt > 0.001f);
            }, Ease.Linear, () => turn != veilTurn || Gone);
        }

        // 跳过一段时间：黑下来，在黑里做 inDark，人和车按新的钟点摆好，再亮。
        public async Awaitable Skip(Action inDark)
        {
            await Fade(1f, 0.45f);
            if (Gone) return;
            inDark();
            await Life.Ready();
            if (Gone) return;
            Life.Settle();
            await Anim.Wait(0.5f);
            if (!Gone) await Fade(0f, 0.6f);
        }

        // 凌晨三点，没在自己房间：眼前黑一下，再亮起来时全城的灯都灭着（WorldSky 看 InMaintenance）。
        async Awaitable Blackout()
        {
            Sound.Glitch();
            if (Place.Id == Bed.Home)
            {
                Game.Notice("03:00　床头的手机亮了");
                return;
            }
            Game.Notice("03:00　系统维护中");
            await Fade(1f, 0.06f);
            await Anim.Wait(0.35f);
            if (!Gone) await Fade(0f, 0.9f);
        }

        // ---------------------------------------------------------------- 每帧

        void Update()
        {
            if (dropped || !shown || set == null) return;
            var dt = Mathf.Min(UnityEngine.Time.unscaledDeltaTime, 0.05f);
            var menu = Game.ModalOpen;
            Looking = !menu && !Game.Transitions.Busy && !moving && !fighting && !Talking && !Lens.Held;
            Exploring = Looking && !handling && Hero.Free;

            // 菜单开着时整条街停住，只有拍照时照常（相机由拍照那边拿着）。
            if (!menu || Lens.Held)
            {
                if (Looking) Lens.Look(dt, GameInput.Look, GameInput.LookStick, GameInput.Turn, GameInput.ScrollY);
                if (Exploring)
                {
                    Hero.Step(dt, GameInput.Move, Lens.Yaw, GameInput.SprintHeld, GameInput.WalkHeld, GameInput.Pressed(Btn.Jump));
                    // 潜空间在维护的那五分钟里，外面的钟不走。
                    if (Place.Kind != PlaceKind.Maze) Time.Step(dt);
                }
                else if (Staged) Act(dt);
                else Hero.Idle(dt);
                Move(dt);
                Ride?.Step(dt);
                Whereabouts();
                if (Exploring) Outside();
                if (Exploring) Sweep(false);
                if (Exploring) Choose();
                Companion?.Step(dt, this);
                Perform(dt);
                Hero.Animate(dt);
                foreach (var a in cast) a.Body.Animate(dt);
                Companion?.Animate(dt);
                Lens.Step(dt, Hero, GameInput.OnPad);
                Life.Step(dt);
                if (Exploring) Stepping?.Invoke(dt);
                if (Gone) return;
            }
            set.Step(Lens.Camera);
            if (sea != null) Submerge(menu ? 0f : dt);
            else Sky.Step(dt, Time, Hero.Position);
            Sound.Tick(dt, this, menu);
        }

        // 屋里的门洞敞着：走出去就是出去，不用再按一下。
        void Outside()
        {
            if (Place.Kind != PlaceKind.Room || Hero.Seated) return;
            foreach (var it in things)
            {
                if (!(it is DoorWay door) || !door.Passed(Hero.Position)) continue;
                Use(door).Forget();
                return;
            }
        }

        // 跑到边上来回踩线时不要一直换。
        void Whereabouts()
        {
            if (Place.Kind != PlaceKind.City) return;
            var now = Places.DistrictAt(Hero.Position);
            if (now.Key == District || Places.District(District) is DistrictDef was && Places.Away(was, Hero.Position) < 3f) return;
            District = now.Key;
            Arrived(District);
        }

        // 活动件：自动门看人，循环的自己转，站台安全门跟着电车的门，开关带的由迷宫那边拨（Assets.Mover）。
        void Move(float dt)
        {
            var pushed = false;
            foreach (var m in set.Movers)
            {
                if (m.T == null) continue;
                if (m.Def.On == "loop")
                {
                    var turns = UnityEngine.Time.unscaledTime / Mathf.Max(0.1f, m.Def.Seconds);
                    // 整圈的一直转；幅度小的来回摆，两头慢。
                    m.Set(m.Def.Repeat || m.Def.Kind == "turn" && Mathf.Abs(m.Def.Amount) >= 359f ? Mathf.Repeat(turns, 1f) : 0.5f - 0.5f * Mathf.Cos(turns * Mathf.PI));
                    pushed |= m.Block != null;
                    continue;
                }
                if (m.Def.Object.StartsWith("A_PSD_", StringComparison.Ordinal))
                {
                    var slid = Mathf.SmoothStep(0f, 1f, Life.TrainDoors);
                    if (slid != m.Open) m.Set(slid);
                    continue;
                }
                if (m.Def.On != "near") continue;
                doors.TryGetValue(m, out var d);
                var someone = Near(m.At, Hero.Position) || Companion != null && Near(m.At, Companion.Position) || Stands(m.At);
                d.Linger = someone ? DoorLinger : d.Linger - dt;
                var open = Mathf.MoveTowards(d.Open, d.Linger > 0f ? 1f : 0f, dt / Mathf.Max(0.1f, m.Def.Seconds));
                if (open != d.Open)
                {
                    if (d.Open == 0f || d.Open == 1f) Sound.Slide(Vector3.Distance(m.At, Hero.Position));
                    d.Open = open;
                    m.Set(Mathf.SmoothStep(0f, 1f, open));
                    pushed |= m.Block != null;
                }
                doors[m] = d;
            }
            if (pushed) Physics.SyncTransforms();
        }

        static bool Near(Vector3 door, Vector3 who) =>
            Mathf.Abs(door.y - who.y) < 3f && (door.x - who.x) * (door.x - who.x) + (door.z - who.z) * (door.z - who.z) < NearDoor * NearDoor;

        // ---------------------------------------------------------------- 藏起来、存、清

        public void Show(bool on)
        {
            shown = on;
            if (!on) Exploring = Looking = false;
            Lens.Camera.enabled = on && sea == null;
            Sky.Show(on && sea == null);
            if (sea != null) sea.Show(on);
            if (set != null) set.Shown = on;
            if (holder != null) holder.SetActive(on);
            Hero.Body.gameObject.SetActive(on);
            if (Companion != null) Companion.Shown = on;
            foreach (var a in cast) a.Body.Body.gameObject.SetActive(on);
            if (veil != null) Ui.Show(veil, on && veilAt > 0.001f);
            Sound.Mute(!on);
        }

        public WorldSave Capture()
        {
            Save.place = Place.Id;
            Save.position = Hero.Seated ? Hero.SafePosition : Hero.Position;
            Save.yaw = Hero.Yaw;
            Save.minutes = Time.Minutes;
            Save.companion = leftBehind ?? Companion?.Id ?? "";
            return Save;
        }

        public void Drop()
        {
            Clear();
            if (this != null) Destroy(gameObject);
        }

        void OnDestroy() => Clear();

        void Clear()
        {
            if (dropped) return;
            dropped = true;
            Exploring = Looking = false;
            Nearest = null;
            Dismiss();
            Ashore();
            Life?.Dispose();
            TearDown();
            Companion?.Dispose();
            Hero?.Dispose();
            if (set != city) set?.Dispose();
            city?.Dispose();
            set = city = null;
            if (Lens != null && FigureLight.View == Lens.Camera) (FigureLight.View, FigureLight.Water) = (null, null);
            Lens?.Dispose();
            veil?.RemoveFromHierarchy();
            veil = null;
            if (Current == this) Current = null;
        }
    }

    // 大世界的小声音：脚步、落地、门、坐下，和按地方换的环境声。脚步和门先借现成的音效变调用着，专用的录音到位后换掉
    // 这里的名字就行。
    public sealed class WorldSound
    {
        const string Air = "whoosh", Click = "shutter", Thud = "slam";
        const float BedVolume = 0.5f, BedSpeed = 0.6f;

        readonly AudioSource[] voices = new AudioSource[5];
        readonly Dictionary<string, AudioClip> clips = new Dictionary<string, AudioClip>();
        readonly Dictionary<string, AudioSource> beds = new Dictionary<string, AudioSource>();
        readonly Dictionary<string, float> wanted = new Dictionary<string, float>();
        readonly GameObject host;
        readonly GameSettings settings;
        int next;
        bool left;

        public WorldSound(GameObject host, GameSettings settings)
        {
            this.host = host;
            this.settings = settings;
            for (var i = 0; i < voices.Length; i++) voices[i] = Source();
        }

        AudioSource Source()
        {
            var a = host.AddComponent<AudioSource>();
            a.playOnAwake = false;
            a.spatialBlend = 0f;
            return a;
        }

        AudioClip Clip(string path)
        {
            if (clips.TryGetValue(path, out var clip)) return clip;
            clip = Resources.Load<AudioClip>("Audio/" + path);
            if (clip == null) Debug.LogError($"大世界缺音频：Resources/Audio/{path}");
            return clips[path] = clip;
        }

        void Play(string name, float volume, float pitch, float pan = 0f)
        {
            var clip = Clip("SFX/" + name);
            if (clip == null) return;
            var a = voices[next = (next + 1) % voices.Length];
            a.clip = clip;
            a.pitch = pitch;
            a.panStereo = pan;
            a.volume = volume * settings.sfxVolume;
            a.Play();
        }

        // 走得越快越响；左右脚音高差一点。
        // far：离镜头多远，别人的脚步远了就听不见。
        public void Step(float speed, bool indoors, float far = 0f)
        {
            if (far >= 9f) return;
            left = !left;
            Play(Air, Mathf.Lerp(0.05f, 0.16f, speed / 6.6f) * (1f - far / 9f), (indoors ? 2.3f : 2.8f) + (left ? 0.12f : -0.1f) + UnityEngine.Random.Range(-0.12f, 0.12f), left ? -0.08f : 0.08f);
        }

        // 铁柜子一脚一脚跺在地上（会说谎的售货机跑掉的时候）。
        public void Clank(float far)
        {
            left = !left;
            if (far < 24f) Play(Thud, 0.34f * (1f - far / 24f), left ? 1.62f : 1.44f, left ? -0.06f : 0.06f);
        }

        public void Jump() => Play(Air, 0.16f, 1.7f);

        public void Land(float height)
        {
            Play(Air, Mathf.Lerp(0.18f, 0.35f, height / 3f), 1.9f);
            if (height > 2.4f) Play(Thud, 0.22f, 0.8f);
        }

        public void Door()
        {
            Play(Click, 0.3f, 0.65f);
            Play(Air, 0.25f, 0.9f);
        }

        // 自动门滑开、合上；离得远就听不见。
        public void Slide(float far)
        {
            if (far < 12f) Play(Air, 0.22f * (1f - far / 12f), 0.7f);
        }

        // 街上的动静（喇叭、猫叫、鸽子起飞、乌鸦）：名字就是音效的文件名，离得远就听不见。
        public void Call(string what, float far)
        {
            var carry = what == "horn" || what == "caw" ? 40f : what == "purr" ? 4f : 18f;
            if (far < carry) Play(what, 0.4f * (1f - far / carry), UnityEngine.Random.Range(0.95f, 1.05f));
        }

        public void Rustle() => Play(Air, 0.12f, 2.1f);
        public void Glitch() => Play("glitch", 0.7f, 0.6f);

        // 环境声：脚下这个街区（或房间）的一种打底，加上布局里 sounds 点靠近了才听得见的；夜里街上安静一些。
        public void Tick(float dt, OpenWorld world, bool menu)
        {
            foreach (var kind in beds.Keys) wanted[kind] = 0f;
            var bed = world.District != "" ? Places.District(world.District).Sound : world.Place.Sound;
            if (!string.IsNullOrEmpty(bed)) wanted[bed] = 1f;
            var ear = world.Hero.Position;
            foreach (var l in world.Layouts)
                foreach (var s in l.Sounds)
                {
                    var near = 1f - Vector3.Distance(s.Pos, ear) / Mathf.Max(1f, s.Radius);
                    if (near <= 0f) continue;
                    wanted.TryGetValue(s.Kind, out var v);
                    wanted[s.Kind] = Mathf.Max(v, Mathf.SmoothStep(0f, 1f, near));
                }
            // 只在有它们的钟点叠上去的：天亮了才有鸟叫，音乐室午休和放学后才练习，末班车过后站里没有人。
            var day = 1f - world.Time.Night;
            var now = world.Time.Minutes;
            Over("street", "birds", 0.5f * day);
            Over("river", "birds", 0.5f * day);
            Over("shrine", "birds", 0.8f * day);
            Over("park", "birds", day);
            Over("school", now is >= 730 and < 790 or >= 935 and < 1110 ? "practice" : "birds", 0.8f * day);
            Over("station", "crowd", now is >= 30 and < 300 ? 0f : 1f);
            var quiet = (menu ? 0.4f : 1f) * Mathf.Lerp(1f, 0.6f, world.Time.Night) * BedVolume * settings.sfxVolume;
            foreach (var w in wanted)
            {
                if (!beds.TryGetValue(w.Key, out var a))
                {
                    if (w.Value <= 0f) continue;
                    beds[w.Key] = a = Source();
                    a.clip = Clip("Ambience/" + w.Key);
                    a.loop = true;
                    a.volume = 0f;
                }
                if (a.clip == null) continue;
                a.volume = Mathf.MoveTowards(a.volume, w.Value * quiet, dt * BedSpeed);
                if (a.volume > 0f && !a.isPlaying) a.Play();
                else if (a.volume <= 0f && a.isPlaying) a.Stop();
            }
        }

        void Over(string bed, string layer, float loud)
        {
            if (!wanted.TryGetValue(bed, out var v)) return;
            wanted.TryGetValue(layer, out var had);
            wanted[layer] = Mathf.Max(had, v * loud);
        }

        // 战斗时停着，回来接着响。
        public void Mute(bool on)
        {
            foreach (var a in beds.Values)
                if (on) a.Pause();
                else a.UnPause();
        }
    }
}
