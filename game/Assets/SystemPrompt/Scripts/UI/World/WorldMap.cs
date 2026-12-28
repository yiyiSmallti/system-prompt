using System;
using System.Collections.Generic;
using SystemPrompt.World;
using UnityEngine;
using UnityEngine.UIElements;

namespace SystemPrompt.UI
{
    // 地图上的一个标记，小地图和全屏地图共用，由 Guide.Marks 照布局、任务和信标列出来。
    public sealed class MapMark
    {
        public string Id = "";              // 隔一会儿重新列一遍也认得出是同一个
        public Vector3 At;
        public Glyph Icon;
        public Color Color = Palette.Paper;
        public float Size = 26f;            // 全屏地图上几个像素，小地图上照比例小一号
        public float From;                  // 放大到一米几个像素才画出来；小地图只画 0 的和离得近的
        public int Rank;                    // 大的先占地方写名字，Tab 也先选到它
        public string Name = "", Sub = "", Text = "";
        public string By = "";              // 目标在门那边：这道门怎么说
        public QuestDef Quest;
        public ShopDef Shop;
        public bool Beacon, Lit, Tracked, Giver;
    }

    // 全屏地图：一张从上往下画的城市，街区名大字写在上面，拖动和滚轮看细处；选中的标记在右边说明白：委托走到哪一步、
    // 店几点开门、信标能不能传送过去。在屋里时可以换成这间屋子的平面图；迷宫里只画走过的地方。
    // 底图（MapArt）也归它管：小地图用的是同一张。
    public sealed class WorldMap : Modal
    {
        public override bool OwnStick => true;

        const float CityLeast = 1.75f, CityMost = 11f, CityFirst = 3.4f;     // 一米几个像素
        const float MazeFirst = 8f, MazeNear = 4f;                           // 迷宫打开时放多大；离走过的地方多近（米）的东西才标出来
        const float ArtScale = 4f, Edge = 24f, RoomCut = 2.25f;
        const float Snap = 46f;                                              // 准星离标记多近就算指着它，像素
        static readonly Rect Free = Rect.MinMaxRect(520f, 30f, 1890f, 1000f);     // 左边一列委托和下面的按键说明让出来的地方，像素

        // 一张图：城市一直留着，屋子和迷宫换一处就重做。
        sealed class Sheet
        {
            public PlaceDef Place;
            public IReadOnlyList<Layout> Layouts;
            public MapArt Art;
            public Rect Area;
            public float Least, Most, First;
        }

        sealed class Tag
        {
            public VisualElement Root;
            public Vector3 At;
            public string Mark;                // 是哪个标记的名字
            public float From, To, Drop;       // 哪一段缩放里看得见；往下挪多少像素
            public int Rank, Aside;            // 街区名让开标记时挪到哪一格（Dodge）
            public bool Middle, Shown;
        }

        const int District = 100;
        // 街区名压着标记时往旁边让，单位是字宽的一半、字高。
        static readonly Vector2[] Dodge =
        {
            Vector2.zero, new Vector2(0f, -1f), new Vector2(0f, 1f), new Vector2(0f, -2f), new Vector2(0f, 2f), new Vector2(-1f, 0f), new Vector2(1f, 0f), new Vector2(-1f, -1f), new Vector2(1f, -1f), new Vector2(-1f, 1f),
            new Vector2(1f, 1f), new Vector2(0f, -3f), new Vector2(0f, 3f),
        };

        readonly WorldScreen screen;
        readonly MapView view;
        readonly VisualElement tagLayer, side, list, card, cardFacts, cardButton, reticle, tabs, head, foot;
        readonly Label where, when, cardName, cardSub, cardText, buttonText;
        readonly GlyphIcon cardIcon;
        readonly List<MapMark> marks = new List<MapMark>();
        readonly List<Tag> tags = new List<Tag>();
        readonly List<Rect> taken = new List<Rect>(), pinned = new List<Rect>();
        readonly HashSet<int> walked = new HashSet<int>();
        string walkedIn = "";

        Sheet city, here, now;
        PlaceAssets listening;
        int laid;                           // 人在屋里时：城市那边装好了几件正式模型
        MapMark chosen;
        QuestDef wanted;
        Vector2 goal, pointer;
        float goalScale;
        bool dragging, moved, byHand;
        float again;

        public WorldMap(GameRoot game, WorldScreen screen) : base(game, "sp-wpage sp-map", decorated: false)
        {
            this.screen = screen;
            view = new MapView("sp-map__view", Root) { Dark = false, Ground = Palette.Hex("#D3D5CC"), MySize = 17f, Under = Grid };
            view.pickingMode = PickingMode.Position;
            tagLayer = Ui.El("sp-map__tags", Root);
            tagLayer.pickingMode = PickingMode.Ignore;
            reticle = Ui.El("sp-map__reticle", Root);
            reticle.pickingMode = PickingMode.Ignore;
            reticle.generateVisualContent += Cross;

            head = Ui.El("sp-map__head", Root);
            WorldUi.Heading(head, "地图", "MAP");
            var time = Ui.El("sp-map__where", head);
            Shape.Backdrop(time, Shape.Slant(12), Palette.Ink.WithAlpha(0.92f));
            where = Ui.Text("", "sp-map__where-name", time, FontKind.Black);
            when = Ui.Text("", "sp-map__where-time", time, FontKind.MonoBold);
            tabs = Ui.El("sp-map__tabs", head);
            new KeyCap("L", "LB", "sp-tabs__key", tabs);
            for (var i = 0; i < 2; i++)
            {
                var index = i;
                var tab = Ui.El("sp-tab", tabs);
                Shape.Backdrop(tab, Shape.Slant(12), Palette.Ink.WithAlpha(0.9f));
                Ui.Text("", "sp-tab__text", tab, FontKind.Black);
                tab.RegisterCallback<ClickEvent>(e =>
                {
                    e.StopPropagation();
                    if (index == 0 != (now == city)) Flip();
                });
            }

            side = Ui.El("sp-map__side", Root);
            list = Ui.El("sp-map__list", side);

            card = Ui.El("sp-map__card", Root);
            Shape.Backdrop(card, Shape.Crooked(14), Palette.Paper).Stroke(Palette.Ink, 4).Shadow(new Vector2(12, 12), Palette.Green);
            var top = Ui.El("sp-map__card-top", card);
            cardIcon = new GlyphIcon(Glyph.Target, "sp-map__card-icon", top, Palette.Ink);
            var words = Ui.El("sp-map__card-words", top);
            cardName = Ui.Text("", "sp-map__card-name", words, FontKind.Black);
            cardSub = Ui.Text("", "sp-map__card-sub", words, FontKind.Bold);
            cardFacts = Ui.El("sp-facts", card);
            cardText = Ui.Text("", "sp-map__card-text", card);
            cardButton = ModalParts.Button(card, "", "sp-map__go");
            buttonText = cardButton.Q<Label>();
            cardButton.AddToClassList("is-selected");
            cardButton.RegisterCallback<ClickEvent>(e =>
            {
                e.StopPropagation();
                Act();
            });

            foot = Ui.El("sp-map__foot", Root);
            Shape.Backdrop(foot, Shape.Slant(20), Palette.Ink.WithAlpha(0.92f));
            WorldUi.Hints(foot, "WASD／拖动 移动　滚轮 Q E 缩放　Tab 下一个标记　Enter 选定　Esc 返回", "左摇杆 移动　右摇杆 缩放　十字键 跳到标记　A 选定　B 返回");

            view.RegisterCallback<PointerDownEvent>(e =>
            {
                if (e.button != 0) return;
                dragging = true;
                moved = false;
                pointer = e.localPosition;
                view.CapturePointer(e.pointerId);
                e.StopPropagation();
            });
            view.RegisterCallback<PointerMoveEvent>(e =>
            {
                Vector2 at = e.localPosition;
                if (dragging)
                {
                    var by = at - pointer;
                    if (moved || by.magnitude > 5f)
                    {
                        moved = true;
                        byHand = false;
                        goal -= new Vector2(by.x, -by.y) / view.Scale;
                        Hold();
                        view.Centre = goal;
                        pointer = at;
                    }
                }
                else pointer = at;
            });
            view.RegisterCallback<PointerUpEvent>(e =>
            {
                if (!dragging) return;
                dragging = false;
                view.ReleasePointer(e.pointerId);
                if (!moved) Point(e.localPosition);
            });
            Root.schedule.Execute(Glide).Every(0);
        }

        protected override bool OwnEntrance => true;
        protected override float OwnExit => 0.16f;

        // ------------------------------------------------------------------ 底图，给小地图用

        public MapArt ArtOf(OpenWorld world) => SheetOf(world)?.Art;

        Sheet SheetOf(OpenWorld world)
        {
            var place = world?.Place;
            if (place == null || world.Layouts.Count == 0) return null;
            if (place.Kind == PlaceKind.City)
            {
                if (listening == world.Assets && city != null) return city;
                Listen(world.Assets);
                city ??= CitySheet();
                city.Layouts = new List<Layout>(world.Layouts);
                city.Art.Take(Models(world.Assets), city.Layouts);
                city.Art.Renew();
                return city;
            }
            if (here != null && here.Place == place) return here;
            here?.Art?.Dispose();
            return here = Survey(world);
        }

        // 从屋里读档进来的：城市已经铺好、只是藏着（OpenWorld.OpenCity 把它放在自己下面的 city/Assets），照着那一份先画出来，
        // 第一次出门再接上正主。后台还在一件件换正式模型，每次打开地图看看多了没有。没有铺（在迷宫里）就先没有城市图。
        void Prepare(OpenWorld world, bool again)
        {
            if (listening != null || city != null && !again || world.Place == null || world.Place.Kind != PlaceKind.Room) return;
            if (!(world.transform.Find(Places.City + "/Assets") is Transform assets)) return;
            var models = new List<MeshRenderer>();
            var ready = 0;
            foreach (Transform piece in assets)
            {
                if (Places.District(piece.name) == null && piece.name != Places.Roads && piece.name != Places.CityEdge) continue;
                if (piece.Find("Model") != null) ready++;
                models.AddRange(piece.GetComponentsInChildren<MeshRenderer>(true));
            }
            if (city != null && ready == laid) return;
            laid = ready;
            if (city == null)
            {
                city = CitySheet();
                var layouts = new List<Layout>();
                foreach (var d in Places.Districts)
                    if (LayoutReader.Read(d.Key, "layout", d.Centre, d.Key) is Layout l) layouts.Add(l);
                if (LayoutReader.Read(Places.Roads, "layout", Vector3.zero, Places.Roads) is Layout roads) layouts.Add(roads);
                city.Layouts = layouts;
            }
            city.Art.Take(models, city.Layouts);
            city.Art.Renew();
        }

        static Sheet CitySheet()
        {
            var a = Places.Districts[0].Area;
            foreach (var d in Places.Districts)
                a = Rect.MinMaxRect(Mathf.Min(a.xMin, d.Area.xMin), Mathf.Min(a.yMin, d.Area.yMin), Mathf.Max(a.xMax, d.Area.xMax), Mathf.Max(a.yMax, d.Area.yMax));
            a = Grown(a, Edge);
            return new Sheet { Place = Places.Find(Places.City), Area = a, Least = CityLeast, Most = CityMost, First = CityFirst, Art = new MapArt(a, ArtScale, 1000f) };
        }

        Sheet Survey(OpenWorld world)
        {
            var place = world.Place;
            var sheet = new Sheet { Place = place, Layouts = new List<Layout>(world.Layouts) };
            var bounds = new Bounds();
            var any = false;
            void Hold(Vector3 at)
            {
                if (!any) bounds = new Bounds(at, Vector3.zero);
                else bounds.Encapsulate(at);
                any = true;
            }
            foreach (var l in sheet.Layouts)
            {
                foreach (var n in l.Nodes) Hold(n);
                foreach (var d in l.Doors) Hold(d.Pos);
            }
            if (place.Kind == PlaceKind.Room)
                foreach (var r in Models(world.Assets))
                {
                    Hold(r.bounds.min);
                    Hold(r.bounds.max);
                }
            sheet.Area = Grown(Rect.MinMaxRect(bounds.min.x, bounds.min.z, bounds.max.x, bounds.max.z), place.Kind == PlaceKind.Room ? 0.6f : 8f);
            // 屋子一眼看全；迷宫大，先看自己周围。
            var whole = Mathf.Min(1180f / sheet.Area.width, 760f / sheet.Area.height);
            sheet.Least = whole * 0.7f;
            sheet.Most = Mathf.Max(whole * 3f, 14f);
            sheet.First = place.Kind == PlaceKind.Maze ? Mathf.Clamp(MazeFirst, sheet.Least, sheet.Most) : whole;
            if (place.Kind == PlaceKind.Room)
            {
                sheet.Art = new MapArt(sheet.Area, Mathf.Clamp(1500f / Mathf.Max(sheet.Area.width, sheet.Area.height), 12f, 72f), RoomCut);
                sheet.Art.Take(Models(world.Assets), sheet.Layouts);
                sheet.Art.Renew();
            }
            return sheet;
        }

        static Rect Grown(Rect r, float by) => new Rect(r.x - by, r.y - by, r.width + by * 2f, r.height + by * 2f);

        static IEnumerable<MeshRenderer> Models(PlaceAssets set)
        {
            foreach (var piece in set.Pieces)
                foreach (var r in piece.Root.GetComponentsInChildren<MeshRenderer>(true)) yield return r;
        }

        // 街区的正式模型在后台一块块装好，哪块好了就把那块重画一遍。
        void Listen(PlaceAssets set)
        {
            if (listening != null) listening.PieceReady -= Ready;
            listening = set;
            if (set != null) set.PieceReady += Ready;
        }

        void Ready(WorldPiece piece)
        {
            if (city == null) return;
            city.Art.Take(Models(listening), city.Layouts);
            var d = Places.District(piece.Area);
            city.Art.Renew(d != null ? Grown(d.Area, 12f) : (Rect?)null);
        }

        // 离开大世界：图、监听都放掉。
        public void Forget()
        {
            Listen(null);
            city?.Art?.Dispose();
            here?.Art?.Dispose();
            city = here = now = null;
            chosen = null;
            wanted = null;
            marks.Clear();
            view.Art = null;
            view.Pins.Clear();
            walked.Clear();
            walkedIn = "";
        }

        // 走动时每帧：底图接着画一格；迷宫里走近过的节点记下来（存档里按位存，读档后图还在）。
        public void Walked(OpenWorld world)
        {
            var at = world.Player.Position;
            Prepare(world, false);
            var art = SheetOf(world)?.Art;
            if (art != null && art.Busy) art.Step(new Vector2(at.x, at.z));
            else city?.Art.Step(city.Area.center);
            if (world.Place == null || world.Place.Kind != PlaceKind.Maze || world.Layouts.Count == 0) return;
            var place = world.Place.Id;
            var save = Game.State.world;
            var nodes = world.Layouts[0].Nodes;
            if (walkedIn != place)
            {
                walkedIn = place;
                walked.Clear();
                for (var i = 0; i < nodes.Count; i++)
                    if ((save.Count(Mask(place, i)) >> (i % 30) & 1) != 0) walked.Add(i);
            }
            for (var i = 0; i < nodes.Count; i++)
            {
                if (walked.Contains(i)) continue;
                var d = nodes[i] - at;
                if (Mathf.Abs(d.y) > 3f || d.x * d.x + d.z * d.z > 169f) continue;
                walked.Add(i);
                save.SetCount(Mask(place, i), save.Count(Mask(place, i)) | 1 << (i % 30));
            }
        }

        static string Mask(string place, int node) => $"map/{place}/{node / 30}";

        public bool SeenNode(int node) => walked.Contains(node);

        // 迷宫里走到跟前的东西才上图；点亮的信标、委托和见过的一直在。
        bool Known(MapMark m)
        {
            if (m.Quest != null || m.Lit || Game.State.world.seen.Contains(m.Id)) return true;
            var nodes = now.Layouts[0].Nodes;
            foreach (var i in walked)
                if ((nodes[i] - m.At).sqrMagnitude < MazeNear * MazeNear) return true;
            return false;
        }

        // ------------------------------------------------------------------ 委托册里那张小地图

        // 这条委托在城里的哪里，画在 into 上；要进哪道门写在 by 里。城市图还没有、说不出位置时是 false。
        public bool Preview(MapView into, QuestDef quest, out string by)
        {
            by = "";
            var world = screen.World;
            Prepare(world, false);
            if (world.Place.Kind == PlaceKind.City) SheetOf(world);
            if (city == null || !(Guide.InCity(world, city.Layouts, quest, out by) is Vector3 at)) return false;
            var asking = !Guide.Quests(Game).Active(quest.Id);
            into.Art = city.Art;
            into.Centre = new Vector2(at.x, at.z);
            into.Me = Mine(city);
            into.MyYaw = world.Player.Yaw;
            into.Pins.Clear();
            into.Pins.Add(new MapPin { At = at, Icon = asking ? Glyph.Quest : Glyph.Target, Color = asking ? Palette.Hex("#FFD23F") : Palette.Green, Size = 34f, Badge = asking, On = true, Alpha = 1f });
            into.Refresh();
            return true;
        }

        // 委托册开着时底图接着画，near 先画。
        public void Paint(Vector2 near) => city?.Art.Step(near);

        // ------------------------------------------------------------------ 打开

        // 打开就停在这条委托要去的地方。
        public void OpenAt(QuestDef quest)
        {
            wanted = quest;
            Open();
        }

        protected override void OnOpen()
        {
            var world = screen.World;
            Prepare(world, true);
            var place = SheetOf(world);
            // 屋里先给城市图，看得出自己在哪条街。
            Turn(place != null && place.Place.Kind == PlaceKind.Room && city != null && wanted == null ? city : place);
            var pick = wanted;
            wanted = null;
            if (now != null)
            {
                Begin();
                if (pick != null)
                {
                    var mark = marks.Find(m => m.Quest == pick);
                    if (mark == null && city != null && now != city)
                    {
                        Turn(city);
                        Begin();
                        mark = marks.Find(m => m.Quest == pick);
                    }
                    if (mark != null) Choose(mark, true);
                }
                Hold();
                view.Centre = goal;
            }
            dragging = false;
            byHand = GameInput.OnPad;
            Enter().Forget();
        }

        async Awaitable Enter()
        {
            var calm = Game.Settings.reduceFlash;
            await PlayMotion(0.3f, time =>
            {
                var t = time / 0.3f;
                view.style.opacity = Mathf.Clamp01(t * 3f);
                tagLayer.style.opacity = Mathf.Clamp01(t * 2f - 0.6f);
                Ui.Zoom(view, Mathf.Lerp(calm ? 1f : 1.08f, 1f, Ease.OutCubic(t)));
                var k = Ease.OutBack(t);
                Ui.Offset(head, (k - 1f) * 420f, 0f);
                Ui.Offset(side, (k - 1f) * 420f, 0f);
                Ui.Offset(card, (1f - k) * 460f, 0f);
                Ui.Offset(foot, 0f, (1f - k) * 90f);
            });
        }

        protected override void OnClose()
        {
            dragging = false;
            Exit().Forget();
        }

        async Awaitable Exit()
        {
            await PlayMotion(0.16f, time =>
            {
                var t = time / 0.16f;
                foreach (var e in new[] { view, tagLayer, head, side, card, foot, reticle }) e.style.opacity = 1f - t;
            });
        }

        void Turn(Sheet to)
        {
            foreach (var e in new VisualElement[] { head, side, card, foot, reticle }) e.style.opacity = StyleKeyword.Null;
            now = to;
            chosen = null;
            var both = city != null && here != null && screen.World?.Place != null && screen.World.Place.Kind == PlaceKind.Room;
            Ui.Show(tabs, both);
            var i = 0;
            foreach (var t in tabs.Children())
            {
                if (!t.ClassListContains("sp-tab")) continue;
                var on = i == 0 == (now == city);
                t.Q<Label>().text = i == 0 ? "镜原市" : here?.Place.Name ?? "";
                t.EnableInClassList("is-on", on);
                t.Q<Shape>().Fill(on ? Palette.Green : Palette.Ink.WithAlpha(0.9f));
                i++;
            }
            view.Art = now?.Art;
            view.Framed = now == city;
            view.Ways = now != null && now.Place.Kind == PlaceKind.Maze ? now.Layouts[0] : null;
            view.Seen = view.Ways != null ? SeenNode : (Func<int, bool>)null;
            // 迷宫没有底图，走道是浅色的，底要深。
            view.Ground = view.Ways != null ? Palette.Hex("#2A2E3A") : Palette.Hex("#D3D5CC");
            tagLayer.EnableInClassList("is-dark", view.Ways != null);
            List();
            Label();
            Show(null);
            again = 0f;
        }

        void Flip()
        {
            Game.Audio.Sfx("whoosh", 0.4f);
            Turn(now == city ? here : city);
            Begin();
        }

        // 刚换上一张图：从自己站的地方看起。
        void Begin()
        {
            goalScale = view.Scale = now.First;
            goal = Mine(now) is Vector3 me ? new Vector2(me.x, me.z) : now.Area.center;
            Hold();
            view.Centre = goal;
        }

        // 我在这张图上的哪里：在屋里看城市图，就是那间屋子的门口。
        Vector3? Mine(Sheet on)
        {
            var world = screen.World;
            if (on == null || world?.Place == null) return null;
            if (world.Place == on.Place) return world.Player.Position;
            return Places.DoorTo(on.Place.Id, false, on.Layouts, world.Place.Id, false)?.Pos;
        }

        // 标记重新列一遍，委托的进度、人走到哪都是新的。
        void List()
        {
            marks.Clear();
            view.Pins.Clear();
            if (now == null) return;
            Guide.Marks(screen.World, now.Place.Id, now.Layouts, marks);
            if (now.Place.Kind == PlaceKind.Maze) marks.RemoveAll(m => !Known(m));
            if (chosen != null) chosen = marks.Find(m => m.Id == chosen.Id);
            var world = screen.World;
            var s = Game.State;
            where.text = world.Place.Kind == PlaceKind.City ? Guide.PlaceName(world.District) : world.Place.Name;
            when.text = $"{WorldClock.Label(world.Clock.Minutes)}　{s.DateLabel}　{GameData.SlotLabel(world.Clock.Slot)}";
            list.Clear();
            var quests = marks.FindAll(m => m.Quest != null);
            quests.Sort((a, b) => b.Rank.CompareTo(a.Rank));
            Ui.Show(side, quests.Count > 0);
            for (var i = 0; i < quests.Count && i < 7; i++)
            {
                var m = quests[i];
                var row = Ui.El("sp-map__row", list);
                Shape.Backdrop(row, Shape.Slant(10), Palette.Ink.WithAlpha(0.9f));
                new GlyphIcon(m.Icon, "sp-map__row-icon", row, m.Color);
                var words = Ui.El("sp-map__row-words", row);
                Ui.Text(m.Quest.Title, "sp-map__row-name", words, FontKind.Black);
                Ui.Text(WorldUi.Lines(m.Giver ? $"找{Guide.NpcName(m.Quest.Giver)}聊聊" : m.Text, 18f), "sp-map__row-text", words, FontKind.Bold);
                row.userData = m.Id;
                row.RegisterCallback<ClickEvent>(e =>
                {
                    e.StopPropagation();
                    Game.Audio.Sfx("cursor");
                    var mark = marks.Find(x => x.Id == (string)row.userData);
                    if (mark != null) Choose(mark, true);
                });
            }
        }

        // ------------------------------------------------------------------ 字

        void Label()
        {
            tagLayer.Clear();
            tags.Clear();
            if (now == null) return;
            void Put(string text, string classes, FontKind font, Vector3 at, float from, float to, int rank, float drop, bool middle, Color? plate, string mark = null)
            {
                if (string.IsNullOrEmpty(text)) return;
                var root = Ui.El("sp-map__tag " + classes, tagLayer);
                if (plate.HasValue) Shape.Backdrop(root, Shape.Slant(rank == District ? 14 : 5), plate.Value);
                Ui.Text(text, "sp-map__tag-text", root, font);
                Ignore(root);
                root.style.opacity = 0f;
                tags.Add(new Tag { Root = root, At = at, From = from, To = to, Rank = rank, Drop = drop, Middle = middle, Mark = mark });
            }
            Color paper = Palette.Paper.WithAlpha(0.9f), ink = Palette.Ink.WithAlpha(0.88f);
            if (now == city)
                foreach (var d in Places.Districts)
                {
                    var at = new Vector3(d.Area.center.x, 0f, d.Area.center.y);
                    Put(d.Name, "is-district", FontKind.Black, at, 0f, 5.2f, District, 0f, true, ink);
                }
            var maze = now.Place.Kind == PlaceKind.Maze;
            foreach (var l in now.Layouts)
                foreach (var z in l.Zones)
                {
                    var at = new Vector3(z.Area.center.x, 0f, z.Area.center.y);
                    if (maze && !Reached(l, z.Area, out at)) continue;
                    Put(z.Name, "is-zone", FontKind.Bold, at, now == city ? 4.2f : 0f, 99f, 10, 0f, true, maze ? (Color?)null : Palette.Paper.WithAlpha(0.6f));
                }
            foreach (var m in marks)
                Put(m.Name, m.Quest != null ? "is-quest" : "is-place", FontKind.Bold, m.At, Mathf.Max(m.From, now == city ? m.Quest != null || m.Beacon ? 2.6f : 3.8f : 0f), 99f, Mathf.Min(20 + m.Rank, District - 1), m.Size * 0.5f + 5f, false, m.Quest != null ? ink : paper, m.Id);
            tags.Sort((a, b) => b.Rank.CompareTo(a.Rank));
        }

        // 迷宫里的地名：到过那一片才写，写在走过的那部分上头。
        bool Reached(Layout l, Rect area, out Vector3 at)
        {
            float sum = 0f, top = float.MinValue;
            var n = 0;
            foreach (var i in walked)
            {
                var p = l.Nodes[i];
                if (!area.Contains(new Vector2(p.x, p.z))) continue;
                sum += p.x;
                top = Mathf.Max(top, p.z);
                n++;
            }
            at = n == 0 ? default : new Vector3(sum / n, 0f, top + 4.5f);
            return n > 0;
        }

        static void Ignore(VisualElement e)
        {
            e.pickingMode = PickingMode.Ignore;
            foreach (var c in e.Children()) c.pickingMode = PickingMode.Ignore;
        }

        // 字摆到标记下面；挤在一起时让重要的先写，其余的等放大了再出来。选中的那个总要写；面板底下不写。
        void Lay()
        {
            taken.Clear();
            pinned.Clear();
            foreach (var e in head.Children()) Cover(e);
            foreach (var e in list.Children()) Cover(e);
            Cover(card);
            Cover(foot);
            foreach (var m in marks)
                if (view.Scale >= m.From) pinned.Add(new Rect(view.ToLocal(m.At) - Vector2.one * m.Size * 0.42f, Vector2.one * m.Size * 0.84f));
            foreach (var t in tags)
                if (t.Mark != null && t.Mark == chosen?.Id) Lay(t, true);
            foreach (var t in tags)
                if (t.Mark == null || t.Mark != chosen?.Id) Lay(t, false);
        }

        void Cover(VisualElement panel)
        {
            if (panel.resolvedStyle.display == DisplayStyle.None || panel.layout.width <= 0f) return;
            taken.Add(tagLayer.WorldToLocal(panel.worldBound));
        }

        void Lay(Tag t, bool picked)
        {
            var box = t.Root.layout.size;
            if (float.IsNaN(box.x) || box.x <= 0f) return;
            var at = view.ToLocal(t.At);
            at = t.Middle ? at - box * 0.5f : at + new Vector2(-box.x * 0.5f, t.Drop + (picked ? 9f : 0f));
            var size = view.contentRect.size;
            Rect Body(Vector2 by) => new Rect(at + by + new Vector2(2f, 3f), box - new Vector2(4f, 6f));
            var on = picked || view.Scale >= t.From && view.Scale <= t.To;
            if (on && t.Rank == District)
            {
                // 街区名一定要在：挑一个不压别的字、又最少压标记的位置，上次的位置还空着就不动。
                Vector2 By(int i) => new Vector2(Dodge[i].x * box.x * 0.5f, Dodge[i].y * box.y * 0.95f);
                var least = float.MaxValue;
                var best = -1;
                for (var n = -1; n < Dodge.Length && least > 0f; n++)
                {
                    var i = n < 0 ? t.Aside : n;
                    var r = Body(By(i));
                    if (Hits(taken, r) > 0f) continue;
                    var cost = Hits(pinned, r);
                    if (cost >= least) continue;
                    least = cost;
                    best = i;
                }
                on = best >= 0;
                if (on) at += By(t.Aside = best);
            }
            else if (on) on = Hits(taken, Body(Vector2.zero)) <= 0f && (picked || Hits(pinned, Body(Vector2.zero)) <= 0f);
            var whole = Body(Vector2.zero);
            on &= whole.xMax > 0f && whole.yMax > 0f && whole.x < size.x && whole.y < size.y;
            if (on) taken.Add(whole);
            t.Root.style.translate = new Translate(Mathf.Round(at.x), Mathf.Round(at.y));
            if (on == t.Shown) return;
            t.Shown = on;
            t.Root.style.opacity = on ? 1f : 0f;
        }

        // 压着多少平方像素。
        static float Hits(List<Rect> of, Rect r)
        {
            var sum = 0f;
            foreach (var o in of)
            {
                float x = Mathf.Min(o.xMax, r.xMax) - Mathf.Max(o.xMin, r.xMin), y = Mathf.Min(o.yMax, r.yMax) - Mathf.Max(o.yMin, r.yMin);
                if (x > 0f && y > 0f) sum += x * y;
            }
            return sum;
        }

        // 五十米一格的淡线，空着的地方也看得出远近。
        static void Grid(Painter2D p, MapView v)
        {
            if (v.Ways != null) return;
            var r = v.contentRect;
            var step = v.Scale > 14f ? 5f : 50f;
            Vector2 a = v.ToWorld(new Vector2(r.xMin, r.yMax)), b = v.ToWorld(new Vector2(r.xMax, r.yMin));
            p.strokeColor = Palette.Ink.WithAlpha(0.07f);
            p.lineWidth = 2f;
            p.BeginPath();
            for (var x = Mathf.Ceil(a.x / step) * step; x < b.x; x += step)
            {
                p.MoveTo(v.ToLocal(new Vector2(x, a.y)));
                p.LineTo(v.ToLocal(new Vector2(x, b.y)));
            }
            for (var y = Mathf.Ceil(a.y / step) * step; y < b.y; y += step)
            {
                p.MoveTo(v.ToLocal(new Vector2(a.x, y)));
                p.LineTo(v.ToLocal(new Vector2(b.x, y)));
            }
            p.Stroke();
        }

        static void Cross(MeshGenerationContext mgc)
        {
            var c = mgc.visualElement.contentRect.center;
            var p = mgc.painter2D;
            for (var pass = 0; pass < 2; pass++)
            {
                p.strokeColor = pass == 0 ? Palette.Paper : Palette.Ink;
                p.lineWidth = pass == 0 ? 8f : 3.5f;
                p.lineCap = LineCap.Round;
                for (var i = 0; i < 4; i++)
                {
                    var d = new Vector2(i == 0 ? 1f : i == 1 ? -1f : 0f, i == 2 ? 1f : i == 3 ? -1f : 0f);
                    p.BeginPath();
                    p.MoveTo(c + d * 12f);
                    p.LineTo(c + d * 26f);
                    p.Stroke();
                }
            }
        }

        // ------------------------------------------------------------------ 选中

        void Choose(MapMark mark, bool go)
        {
            chosen = mark;
            Show(mark);
            if (!go || mark == null) return;
            goal = new Vector2(mark.At.x, mark.At.z);
            goalScale = Mathf.Max(goalScale, Mathf.Max(mark.From, now == city ? 4f : now.First));
            Hold();
        }

        void Show(MapMark m)
        {
            Ui.Show(card, m != null);
            if (m == null) return;
            cardIcon.Kind = m.Icon;
            cardIcon.Tint = m.Icon == Glyph.Target ? Palette.Hex("#1F9D5B") : Palette.Ink;
            cardName.text = m.Name != "" ? m.Name : m.Quest?.Title ?? "";
            cardSub.text = m.Sub;
            Ui.Show(cardSub, m.Sub != "");
            cardFacts.Clear();
            if (m.Shop != null)
            {
                var open = Guide.IsOpen(m.Shop, screen.World.Clock.Slot);
                WorldUi.Fact(cardFacts, Glyph.Clock, Guide.Hours(m.Shop));
                WorldUi.Fact(cardFacts, open ? Glyph.Check : Glyph.Lock, open ? "营业中" : "没开门", open ? "is-good" : "is-bad");
            }
            if (m.Beacon) WorldUi.Fact(cardFacts, m.Lit ? Glyph.Check : Glyph.Lock, m.Lit ? "已点亮" : "还没点亮", m.Lit ? "is-good" : "is-bad");
            var world = screen.World;
            if (world.Place == now.Place)
            {
                var d = Vector3.Distance(m.At, world.Player.Position);
                if (d > 3f) WorldUi.Fact(cardFacts, Glyph.Body, $"{Mathf.RoundToInt(d)} m");
            }
            if (m.By != "") WorldUi.Fact(cardFacts, Glyph.Door, m.By);
            Ui.Show(cardFacts, cardFacts.childCount > 0);
            cardText.text = WorldUi.Lines(m.Text, 17f);
            Ui.Show(cardText, m.Text != "");
            var verb = Verb(m);
            Ui.Show(cardButton, verb != null);
            if (verb == null) return;
            buttonText.text = verb;
            ModalParts.StyleButton(cardButton, true);
        }

        string Verb(MapMark m)
        {
            if (m == null) return null;
            if (m.Beacon) return m.Lit && CanGo ? "传送过去" : null;
            if (m.Quest != null && !m.Giver) return m.Tracked ? "取消追踪" : "追踪";
            return null;
        }

        // 迷宫里不能直接跳回城里，要自己走出去。
        bool CanGo => screen.World != null && screen.World.Place.Kind != PlaceKind.Maze && now == city;

        void Act()
        {
            var m = chosen;
            if (Verb(m) == null)
            {
                if (m != null) Game.Audio.Sfx("crack", 0.4f);
                return;
            }
            Game.Audio.Sfx("confirm");
            if (m.Beacon)
            {
                var world = screen.World;
                Close();
                world.Go(Places.City, m.Id).Forget();
                return;
            }
            var quests = Guide.Quests(Game);
            quests.Tracked = m.Tracked ? "" : m.Quest.Id;
            List();
            Label();
            Show(chosen);
        }

        // 鼠标点在哪：离得最近的那个标记。
        void Point(Vector2 at)
        {
            byHand = false;
            var best = Near(at, 34f);
            if (best != null) Game.Audio.Sfx("cursor");
            Choose(best, false);
        }

        MapMark Near(Vector2 at, float within)
        {
            MapMark best = null;
            foreach (var m in marks)
            {
                if (view.Scale < m.From) continue;
                var d = (view.ToLocal(m.At) - at).magnitude - m.Rank * 0.05f;
                if (d >= within) continue;
                within = d;
                best = m;
            }
            return best;
        }

        // 顺着数下一个：委托、信标在前，店和别的在后。
        void Next()
        {
            if (marks.Count == 0) return;
            var order = new List<MapMark>(marks);
            order.Sort((a, b) => a.Rank != b.Rank ? b.Rank.CompareTo(a.Rank) : string.CompareOrdinal(a.Id, b.Id));
            var i = chosen == null ? -1 : order.IndexOf(chosen);
            Game.Audio.Sfx("cursor");
            Choose(order[(i + 1) % order.Count], true);
        }

        // 往这个方向上最顺路的一个。
        void Jump(Vector2 dir)
        {
            var from = view.contentRect.center;
            if (chosen != null) from = view.ToLocal(chosen.At);
            MapMark best = null;
            var score = float.MaxValue;
            foreach (var m in marks)
            {
                if (m == chosen || view.Scale < m.From && m.Quest == null) continue;
                var by = view.ToLocal(m.At) - from;
                var along = Vector2.Dot(by, dir);
                if (along < 8f) continue;
                var off = Mathf.Abs(by.x * dir.y - by.y * dir.x);
                if (off > along * 1.6f) continue;
                var s = along + off * 1.8f;
                if (s >= score) continue;
                score = s;
                best = m;
            }
            if (best == null) return;
            Game.Audio.Sfx("cursor");
            Choose(best, true);
        }

        // ------------------------------------------------------------------ 每帧

        // 放大了随便拖，出不了图；缩到空着的地方放得下整张时，图就停在那块地方正中。迷宫不给看全长什么样，不停正中。
        void Hold()
        {
            if (now == null) return;
            goalScale = Mathf.Clamp(goalScale, now.Least, now.Most);
            var aside = Free.center - new Vector2(GameRoot.Width, GameRoot.Height) * 0.5f;
            goal = new Vector2(Rein(goal.x, now.Area.xMin, now.Area.xMax, Free.width, aside.x), Rein(goal.y, now.Area.yMin, now.Area.yMax, Free.height, -aside.y));
        }

        // aside：空地方的中心从屏幕中心往坐标变大的方向偏了多少像素。
        float Rein(float at, float min, float max, float room, float aside)
        {
            var still = now.Place.Kind == PlaceKind.Maze ? 0f : Mathf.InverseLerp(1.35f, 1f, (max - min) * goalScale / room);
            float loose = (max - min) * 0.5f * (1f - still), middle = (min + max) * 0.5f - aside / goalScale * still;
            return Mathf.Clamp(at, middle - loose, middle + loose);
        }

        void Glide()
        {
            if (!IsOpen || now == null) return;
            var dt = Mathf.Min(Time.unscaledDeltaTime, 0.05f);
            now.Art?.Step(goal);
            again -= dt;
            if (again <= 0f)
            {
                again = 0.5f;
                view.Me = Mine(now);
                view.MyYaw = view.LookYaw = screen.World.Player.Yaw;
                view.Cone = screen.World.Place == now.Place;
            }
            var k = 1f - Mathf.Exp(-14f * dt);
            view.Scale = Mathf.Lerp(view.Scale, goalScale, k);
            view.Centre = Vector2.Lerp(view.Centre, goal, k);
            view.Pins.Clear();
            foreach (var m in marks)
            {
                if (view.Scale < m.From) continue;
                view.Pins.Add(new MapPin { At = m.At, Icon = m.Icon, Color = m.Color, Size = m == chosen ? m.Size * 1.25f : m.Size, Badge = m.Icon != Glyph.Target, On = m == chosen, Alpha = 1f });
            }
            view.Refresh();
            Lay();
            Ui.Show(reticle, byHand);
        }

        public override void HandleInput()
        {
            if (GameInput.Consume(Btn.Cancel) || WorldUi.Again(Btn.Map)) { Close(); return; }
            if (now == null) return;
            if (GameInput.Consume(Btn.Log))
            {
                if (tabs.resolvedStyle.display != DisplayStyle.None) Flip();
                return;
            }
            var dt = Mathf.Min(Time.unscaledDeltaTime, 0.05f);
            var pad = GameInput.OnPad;
            var move = GameInput.Move;
            if (move.sqrMagnitude > 0.04f)
            {
                byHand = true;
                goal += move * (980f * dt / view.Scale);
                Hold();
                // 停在哪个标记上就选它。
                var under = Near(view.contentRect.center, Snap);
                if (under != null && under != chosen)
                {
                    Game.Audio.Sfx("cursor", 0.6f);
                    Choose(under, false);
                }
            }
            var zoom = pad ? GameInput.LookStick.y : GameInput.Turn;
            if (Mathf.Abs(zoom) > 0.15f)
            {
                goalScale *= Mathf.Exp(zoom * 1.9f * dt);
                Hold();
            }
            if (GameInput.ScrollY != 0f)
            {
                // 朝着鼠标指的地方放大。
                var at = view.ToWorld(pointer);
                var was = goalScale;
                goalScale *= GameInput.ScrollY > 0f ? 1.22f : 1f / 1.22f;
                Hold();
                goal = at + (goal - at) * (was / goalScale);
                Hold();
                byHand = false;
            }
            if (GameInput.Consume(Btn.Phone)) { Next(); return; }
            if (pad)
            {
                if (GameInput.Consume(Btn.Up)) Jump(new Vector2(0f, -1f));
                else if (GameInput.Consume(Btn.Down)) Jump(new Vector2(0f, 1f));
                else if (GameInput.Consume(Btn.Left)) Jump(new Vector2(-1f, 0f));
                else if (GameInput.Consume(Btn.Right)) Jump(new Vector2(1f, 0f));
            }
            if (GameInput.Consume(Btn.Confirm)) Act();
        }
    }
}
