using System;
using System.Collections.Generic;
using SystemPrompt.World;
using UnityEngine;

namespace SystemPrompt.UI
{
    // 界面要知道的世界：委托在哪、谁托的、去那里走哪道门、店几点开、地图上标什么、相机里认得出什么。
    // 大世界那几页只从这里读任务、人物、商店的数据，自己不去翻。
    public static partial class Guide
    {
        // ------------------------------------------------------------------ 接上、摘下

        static Action<string> watching;
        static IQuests watched;

        // 进大世界时接上：别的模块要开的界面都指到这里，委托有变化时告诉 changed。
        public static void Bind(WorldScreen screen, OpenWorld world, Action<string> changed)
        {
            Hook(screen, world);
            watched = Quests(world.Game);
            watching = changed;
            watched.Changed += watching;
        }

        public static void Release(OpenWorld world)
        {
            if (watched != null) watched.Changed -= watching;
            watched = null;
            watching = null;
            stillFor = default;
            Unhook(world);
        }

        // ------------------------------------------------------------------ 委托

        public static QuestDef Def(string id) => Content.Quest(id);

        // 手上的：追踪的在最前，今天的小委托在最后，其余新接的在前。
        public static List<QuestDef> Under(GameRoot game)
        {
            var quests = Quests(game);
            var list = quests.Under;
            var tracked = quests.Tracked;
            var main = list.FindAll(q => q.Id != tracked && !q.Daily);
            var daily = list.FindAll(q => q.Id != tracked && q.Daily);
            list.RemoveAll(q => q.Id != tracked);
            list.AddRange(main);
            list.AddRange(daily);
            return list;
        }

        // 可以去接的：前面的都做完了。时段没到的也算，委托册里写着什么时候去；自己会开始的和委托板上的不算。
        public static List<QuestDef> Open(GameRoot game)
        {
            var quests = Quests(game);
            var list = new List<QuestDef>();
            foreach (var q in AllQuests)
                if (!q.Daily && !string.IsNullOrEmpty(q.StartNode) && !quests.Active(q.Id) && !quests.Done(q.Id) && Array.TrueForAll(q.Needs, quests.Done)) list.Add(q);
            return list;
        }

        public static List<QuestDef> Finished(GameRoot game) => Quests(game).Finished;

        // 第几步，从 0 数。
        public static int StepIndex(GameRoot game, QuestDef q) => Quests(game).Index(q.Id);

        // 追踪中的那一步；没有是 null。
        public static QuestStep Tracked(GameRoot game, out QuestDef def)
        {
            var quests = Quests(game);
            def = Def(quests.Tracked);
            return def != null ? quests.Now(def.Id) : null;
        }

        // 新接的、新能接的，还没在委托册里看过；小红点用。
        const string Read = "guide/";
        public static bool HasNew(GameRoot game)
        {
            if (Quests(game).HasNew) return true;
            var once = game.State.world.once;
            foreach (var q in Open(game))
                if (!once.Contains(Read + q.Id)) return true;
            return false;
        }

        public static void Seen(GameRoot game)
        {
            Quests(game).Seen();
            foreach (var q in Open(game)) WorldSave.Mark(game.State.world.once, Read + q.Id);
        }

        // ------------------------------------------------------------------ 人

        public static NpcDef Npc(string id) => Content.Npc(id);

        // 委托人叫什么：人用名字，地方（公告、招领处……）用地点的名字。
        public static string NpcName(string id)
        {
            if (string.IsNullOrEmpty(id)) return "";
            var name = Content.NameOf(id);
            return name == id && id.IndexOf(':') > 0 ? OpenWorld.Current?.FindSpot(id)?.Name ?? PlaceName(id.Substring(0, id.IndexOf(':'))) : name;
        }

        // 名牌上的身份：这个显示名是哪位。
        public static string RoleOf(string speaker)
        {
            foreach (var n in AllNpcs)
                if (n.Name == speaker) return n.Title;
            return null;
        }

        public static string StatName(string id) => GameData.StatLabel(id);

        // 此刻他按日程该在哪；不出门的时段是 null。
        static NpcPlan PlanOf(OpenWorld world, NpcDef npc) => Content.PlanOf(npc, world.Time.Slot, world.Time.Weekend, world.Life?.Quests);

        public static IReadOnlyList<Overhead> Overheads(OpenWorld world) => world.Life?.Overheads;

        // ------------------------------------------------------------------ 时段

        public static string SlotLabels(string[] slots) => slots.Length == 0 ? "全天" : string.Join("、", Array.ConvertAll(slots, GameData.SlotLabel));

        // ------------------------------------------------------------------ 地名

        static readonly Dictionary<string, string> Tags = new Dictionary<string, string>
        {
            ["sakura"] = "SAKURA AVENUE", ["campus_main"] = "KISAGAWA HIGH SCHOOL", ["campus_sports"] = "SPORTS GROUND", ["shopping"] = "SHOPPING STREET", ["station"] = "KAGAMIHARA STATION",
            ["oldtown"] = "OLD TOWN NIGHT MARKET", ["residential"] = "SHIOMI RESIDENCE", ["riverside"] = "RIVERSIDE PARK", ["shrine"] = "KAGAMIHARA SHRINE",
            ["maze_cloud"] = "CLOUD CLOISTER", ["maze_library"] = "SILENT STACKS", ["maze_recycle"] = "RECYCLE BIN",
        };

        public static string PlaceName(string key) => string.IsNullOrEmpty(key) ? "" : Places.District(key)?.Name ?? Places.Find(key)?.Name ?? key;

        // 大标题上面那行小英文；屋里的没有单独起名。
        public static string PlaceTag(string key) => Tags.TryGetValue(key, out var tag) ? tag : Places.Find(key)?.Kind == PlaceKind.Maze ? "LATENT SPACE" : "INDOORS";

        // 站在哪一片：布局里写的小地名，套着的取小的那块。没有是 ""。
        public static string ZoneAt(OpenWorld world, Vector3 at)
        {
            var name = "";
            var size = float.MaxValue;
            var p = new Vector2(at.x, at.z);
            foreach (var l in world.Layouts)
                foreach (var z in l.Zones)
                {
                    var s = z.Area.width * z.Area.height;
                    if (s >= size || !z.Area.Contains(p)) continue;
                    size = s;
                    name = z.Name;
                }
            return name;
        }

        // ------------------------------------------------------------------ 怎么去

        const string DiveRoom = Bed.Home, BaseStation = Relay.Gate, RecycleBin = Relay.Maze;

        // 外面一层是哪里：屋子的门开在哪，迷宫从哪进。城市外面没有了。
        static string Outside(string place)
        {
            if (place == Places.City) return null;
            if (place == RecycleBin) return Places.City;
            var def = Places.Find(place);
            return def == null ? null : def.Kind == PlaceKind.Maze ? DiveRoom : def.Out;
        }

        // 下一站：to 一层层往外退，退到 place 的里面一层就进那道门；退不到就先从 place 出去。
        static string Hop(string place, string to)
        {
            if (place == to) return null;
            for (var at = to; at != null; at = Outside(at))
                if (Outside(at) == place) return at;
            return Outside(place);
        }

        // 这一点正好是道门：门那边是哪个场所；不是门是 null。
        static string Beyond(string place, IReadOnlyList<Layout> layouts, Vector3 at)
        {
            foreach (var l in layouts)
                foreach (var d in l.Doors)
                    if ((d.Pos - at).sqrMagnitude < 0.01f) return Places.Through(place, d.Id).Place;
            return null;
        }

        // 从 place 去 to，在 place 这张图上先到哪；up 是要去的那一点在学校天台上。
        static Vector3? Gate(OpenWorld world, string place, IReadOnlyList<Layout> layouts, string to, bool up = false)
        {
            var hop = Hop(place, to);
            if (hop == null) return null;
            if (hop == RecycleBin) return Find(world, layouts, BaseStation);
            if (place == DiveRoom && Places.Find(hop)?.Kind == PlaceKind.Maze)
            {
                foreach (var l in layouts)
                    foreach (var s in l.Spots)
                        if (s.Kind == "phone") return s.Pos;
                return null;
            }
            if (Places.Find(to)?.Kind == PlaceKind.Maze) to = Outside(to);
            var high = place == Places.City && world.Place.Id == place && Places.OnRoof(world.Hero.Position);
            return Places.DoorTo(place, high, layouts, to, up)?.Pos;
        }

        // 「街区:名字」在这几份布局里的哪里。
        static Vector3? Find(OpenWorld world, IReadOnlyList<Layout> layouts, string id)
        {
            if (string.IsNullOrEmpty(id)) return null;
            var colon = id.IndexOf(':');
            string area = colon < 0 ? "" : id.Substring(0, colon), name = colon < 0 ? id : id.Substring(colon + 1);
            foreach (var l in layouts)
            {
                if (area != "" && l.Key != area) continue;
                foreach (var s in l.Spots) if (s.Id == name) return s.Pos;
                foreach (var d in l.Doors) if (d.Id == name) return d.Pos;
                foreach (var s in l.Spawns) if (s.Id == name) return s.Pos;
                foreach (var b in l.Beacons) if (b.Id == name) return b.Pos;
                foreach (var c in l.Chests) if (c.Id == name) return c.Pos;
                foreach (var s in l.Switches) if (s.Id == name) return s.Pos;
                foreach (var n in l.Notes) if (n.Id == name) return n.Pos;
                if (l.Boss.HasValue && (name == "boss" || name.StartsWith("boss_", StringComparison.Ordinal))) return l.Boss.Value.Pos;
            }
            return null;
        }

        // 这个人在 place 这张图的哪里；不在就给去找他的那道门，这个时段不出来是 null。
        static Vector3? WhereIs(OpenWorld world, string place, IReadOnlyList<Layout> layouts, NpcDef npc)
        {
            if (world.Place.Id == place && world.Life?.Where(npc.Id) is Vector3 seen) return seen;
            var plan = PlanOf(world, npc);
            if (plan == null) return null;
            return plan.Place == place ? Find(world, layouts, plan.Spot) : Gate(world, place, layouts, plan.Place, world.OnRoof(plan.Spot));
        }

        // 委托人在 place 这张图的哪里：人、AI、或者一个地点。
        static Vector3? Asker(OpenWorld world, string place, IReadOnlyList<Layout> layouts, string giver)
        {
            var npc = Npc(giver);
            if (npc != null) return WhereIs(world, place, layouts, npc);
            if (GameData.Character(giver) == null) return PlaceOf(giver, Places.City) is var home && home == place ? Find(world, layouts, giver) : Gate(world, place, layouts, home, world.OnRoof(giver));
            return world.Place.Id == place && world.FindFigure(giver) is IFigure f && f.Root != null ? f.Root.position : (Vector3?)null;
        }

        // 「conbini:counter」在便利店里，「sakura:look_clock」在城里；没写街区的照 fallback。
        static string PlaceOf(string name, string fallback)
        {
            var colon = name?.IndexOf(':') ?? -1;
            var area = colon < 0 ? name : name.Substring(0, colon);
            return Places.District(area) != null ? Places.City : Places.Find(area)?.Id ?? fallback;
        }

        // 这条委托现在要去的地方在 place 这张图的哪里。人就在这张图上时问任务引擎；看的是别处的图（在屋里翻城市地图）时自己找。
        static Vector3? Where(OpenWorld world, string place, IReadOnlyList<Layout> layouts, QuestDef q)
        {
            var quests = Quests(world.Game);
            if (world.Place.Id == place) return quests.Locate(q.Id, out var here) ? here : (Vector3?)null;
            var step = quests.Now(q.Id);
            if (step == null) return null;
            var entry = world.Game.State.world.Quest(q.Id);
            if (entry.paused) return entry.fromPlace == place ? entry.from : Gate(world, place, layouts, entry.fromPlace, entry.fromPlace == Places.City && Places.OnRoof(entry.from));
            var spot = string.IsNullOrEmpty(step.Spot) ? step.Target : step.Spot;
            foreach (var drop in step.Drops)
            {
                if (entry.got.Contains(drop)) continue;
                spot = drop.Substring(drop.IndexOf('@') + 1);
                break;
            }
            if (Npc(spot) is NpcDef npc) return WhereIs(world, place, layouts, npc);
            if (step.Kind == StepKind.Buy && string.IsNullOrEmpty(step.Spot)) return Sold(world, place, layouts, step.Target);
            var to = PlaceOf(spot, step.Place);
            return to == place ? Find(world, layouts, spot) : Gate(world, place, layouts, to, world.OnRoof(spot));
        }

        // 哪家店卖这个，开着的先说。
        static Vector3? Sold(OpenWorld world, string place, IReadOnlyList<Layout> layouts, string item)
        {
            Vector3? shut = null;
            foreach (var shop in Content.Shops)
            {
                if (!Array.Exists(shop.Stock, x => x.Item == item)) continue;
                var to = PlaceOf(shop.Id, Places.City);
                if (!((to == place ? Find(world, layouts, shop.Id) : Gate(world, place, layouts, to)) is Vector3 at)) continue;
                if (IsOpen(shop, world.Clock.Slot)) return at;
                shut ??= at;
            }
            return shut;
        }

        // 眼前这个场所里，头顶该画记号的委托人：人在就给人，不在场的不算；托付写在某个地方的给那个点。
        public static void Askers(OpenWorld world, List<(IFigure Who, Vector3 At)> into)
        {
            into.Clear();
            if (world.Place == null) return;
            var asked = new HashSet<string>();
            foreach (var q in Quests(world.Game).Open)
            {
                if (string.IsNullOrEmpty(q.Giver) || !asked.Add(q.Giver)) continue;
                if (world.FindFigure(q.Giver) is IFigure who && who.Root != null) into.Add((who, default));
                else if (Npc(q.Giver) == null && PlaceOf(q.Giver, "") == world.Place.Id && world.FindSpot(q.Giver) is Spot spot) into.Add((null, spot.Pos));
            }
        }

        // ------------------------------------------------------------------ 地图上标什么

        static readonly Color Gold = Palette.Hex("#FFD23F"), Beacon = Palette.Hex("#6FA5FF"), Unlit = Palette.Hex("#AEB4BF"), Room = Palette.Hex("#F6F6F0"),
            Trade = Palette.Hex("#FFB36B"), Sight = Palette.Hex("#F7A8C4"), Other = Palette.Hex("#9ED8B9");

        // 位置不会变的那些，换场所、点亮信标、开了宝箱才重新列。
        static readonly List<MapMark> still = new List<MapMark>();
        static (string Place, int Layouts, int Changes) stillFor;

        static List<MapMark> Still(OpenWorld world, string place, IReadOnlyList<Layout> layouts)
        {
            var save = world.Game.State.world;
            var now = (place, layouts.Count, save.beacons.Count + save.chests.Count * 1000 + save.switches.Count * 1000000);
            if (stillFor == now) return still;
            stillFor = now;
            still.Clear();
            var maze = Places.Find(place).Kind == PlaceKind.Maze;
            foreach (var l in layouts)
            {
                foreach (var d in l.Doors)
                {
                    var to = Places.Through(place, d.Id).Place;
                    var def = Places.Find(to);
                    var shop = ShopIn(to);
                    var icon = RoomGlyph(to);
                    still.Add(new MapMark
                    {
                        Id = "door/" + l.Key + ":" + d.Id, At = d.Pos, Icon = icon, Color = shop != null ? Trade : Room, Size = 25f, From = place == Places.City ? 2.5f : 0f, Rank = shop != null ? 34 : 30,
                        Name = d.Name != "" ? d.Name : def?.Name ?? "", Sub = def != null && def.Name != d.Name ? def.Name : "", Shop = shop,
                    });
                }
                foreach (var s in l.Spots)
                {
                    var name = OpenWorld.NameOf(s);
                    switch (s.Kind)
                    {
                        case "wifi":
                            var lit = save.Lit(place, name);
                            still.Add(new MapMark { Id = name, At = s.Pos, Icon = Glyph.Wifi, Color = lit ? Beacon : Unlit, Size = 30f, Rank = 60, Name = "信标", Sub = l.Key == Places.Roads ? s.Name : PlaceName(l.Key), Beacon = true, Lit = lit });
                            break;
                        case "board" when NoticeBoard.Posts(Places.Find(place), s):      // 只标贴小委托的那几块
                            still.Add(new MapMark { Id = name, At = s.Pos, Icon = Glyph.Board, Color = Gold, Size = 26f, From = 2.2f, Rank = 45, Name = s.Name != "" ? s.Name : "委托板", Text = "每天贴新的小委托。" });
                            break;
                        case "stall":
                            var stall = ShopAt(world, place, s);
                            still.Add(new MapMark { Id = name, At = s.Pos, Icon = Glyph.Stall, Color = Trade, Size = 23f, From = 3.6f, Rank = 24, Name = stall?.Name ?? s.Name, Shop = stall });
                            break;
                        case "shop":
                            if (place != Places.City) break;      // 屋里的柜台不用标，门口已经写了
                            var counter = ShopAt(world, place, s);
                            still.Add(new MapMark { Id = name, At = s.Pos, Icon = Glyph.Shop, Color = Trade, Size = 24f, From = 3.2f, Rank = 26, Name = counter?.Name ?? s.Name, Shop = counter });
                            break;
                        case "photo":
                            still.Add(new MapMark { Id = name, At = s.Pos, Icon = Glyph.Camera, Color = Sight, Size = 23f, From = 4f, Rank = 16, Name = s.Name, Text = "站在这里拍出来好看。" });
                            break;
                        case "cat":
                            still.Add(new MapMark { Id = name, At = s.Pos, Icon = Glyph.Cat, Color = Sight, Size = 23f, From = 5f, Rank = 12, Name = s.Name });
                            break;
                        case "phone":
                            if (place == DiveRoom) still.Add(new MapMark { Id = name, At = s.Pos, Icon = Glyph.Phone, Color = Beacon, Size = 26f, Rank = 40, Name = s.Name != "" ? s.Name : "手机" });
                            break;
                    }
                }
                if (!maze) continue;
                foreach (var (id, at) in l.Beacons)
                {
                    var lit = save.Lit(place, id);
                    still.Add(new MapMark { Id = id, At = at, Icon = Glyph.Wifi, Color = lit ? Beacon : Unlit, Size = 30f, Rank = 60, Name = "信标", Beacon = true, Lit = lit });
                }
                foreach (var c in l.Chests)
                    if (!save.chests.Contains(WorldSave.Key(place, c.Id))) still.Add(new MapMark { Id = "chest/" + c.Id, At = c.Pos, Icon = Glyph.Chest, Color = Gold, Size = 24f, Rank = 30, Name = "还没开的箱子" });
                foreach (var s in l.Switches)
                    if (!save.switches.Contains(WorldSave.Key(place, s.Id))) still.Add(new MapMark { Id = "switch/" + s.Id, At = s.Pos, Icon = Glyph.Lever, Color = Room, Size = 24f, Rank = 28, Name = "机关" });
                if (l.Boss is (Vector3 lair, float _, float _)) still.Add(new MapMark { Id = "boss", At = lair, Icon = Glyph.Boss, Color = Palette.Red, Size = 32f, Rank = 50, Name = "最深处" });
            }
            return still;
        }

        static Glyph RoomGlyph(string room)
        {
            switch (room)
            {
                case Places.City: return Glyph.Door;
                case DiveRoom: return Glyph.Home;
                case "train_inside": return Glyph.Train;
                case "cafe": case "ramen": case "bakery": case "canteen": return Glyph.Food;
                case "conbini": case "bookshop": case "phone_shop": case "homeware": case "accessory": case "boutique": case "arcade": return Glyph.Shop;
                default:
                    var folder = Places.Find(room)?.Folder ?? "";
                    return folder.StartsWith("campus", StringComparison.Ordinal) ? Glyph.School : Glyph.Door;
            }
        }

        // place 是哪张图（"city"，或眼前这间屋子、这座迷宫），layouts 是它的布局。
        public static void Marks(OpenWorld world, string place, IReadOnlyList<Layout> layouts, List<MapMark> into)
        {
            var game = world.Game;
            var quests = Quests(game);
            var tracked = quests.Tracked;
            foreach (var m in Still(world, place, layouts)) into.Add(m);
            // 屋里和迷宫里，别处的委托全都指着同一道门：只留追踪中的那条。
            var city = place == Places.City;
            foreach (var q in quests.Under)
            {
                if (!(Where(world, place, layouts, q) is Vector3 at)) continue;
                var on = q.Id == tracked;
                var by = Beyond(place, layouts, at);
                if (by != null && !city && !on) continue;
                into.Add(new MapMark
                {
                    Id = "quest/" + q.Id, At = at, Icon = Glyph.Target, Color = on ? Palette.Green : Other, Size = on ? 34f : 26f, Rank = on ? 100 : 80,
                    Name = q.Title, Sub = quests.Hint(q.Id), Text = quests.Now(q.Id).Text, Quest = q, Tracked = on, By = By(place, by),
                });
            }
            var asked = new HashSet<string>();
            foreach (var q in quests.Open)
            {
                if (string.IsNullOrEmpty(q.Giver) || !asked.Add(q.Giver) || !(Asker(world, place, layouts, q.Giver) is Vector3 at)) continue;
                var by = Beyond(place, layouts, at);
                if (by != null && !city) continue;
                into.Add(new MapMark
                {
                    Id = "ask/" + q.Id, At = at, Icon = Glyph.Quest, Color = Gold, Size = 28f, Rank = 70,
                    Name = NpcName(q.Giver), Sub = Npc(q.Giver)?.Title ?? "", Text = $"有事想托你：「{q.Title}」", Quest = q, Giver = true, By = By(place, by),
                });
            }
        }

        // 要穿过的那道门怎么说。
        static string By(string place, string to) => to == null ? "" : Outside(place) == to ? $"出去，到「{PlaceName(to)}」" : $"进「{PlaceName(to)}」";

        // 一条委托在城市图上的哪里：还没接的是委托人，接了的是眼前这一步。说不出来是 null。
        public static Vector3? InCity(OpenWorld world, IReadOnlyList<Layout> layouts, QuestDef q, out string by)
        {
            by = "";
            var at = Quests(world.Game).Active(q.Id) ? Where(world, Places.City, layouts, q) : Asker(world, Places.City, layouts, q.Giver);
            if (at.HasValue) by = By(Places.City, Beyond(Places.City, layouts, at.Value));
            return at;
        }

        static readonly List<MapMark> near = new List<MapMark>();

        // 小地图：只要看得到的那一圈，图标小一号，挤在一起时留要紧的；追踪中的那条在圈外也贴着边指方向。
        public static void Pins(OpenWorld world, GameRoot game, List<MapPin> pins, Vector3 at, float radius)
        {
            if (world.Place == null || world.Layouts.Count == 0) return;
            near.Clear();
            Marks(world, world.Place.Id, world.Layouts, near);
            near.Sort((a, b) => b.Rank.CompareTo(a.Rank));
            var city = world.Place.Kind == PlaceKind.City;
            var maze = world.Place.Kind == PlaceKind.Maze;
            foreach (var m in near)
            {
                var far = new Vector2(m.At.x - at.x, m.At.z - at.z).magnitude;
                if (!m.Tracked && far > radius || city && m.From > 3.7f) continue;
                // 迷宫里走到跟前才知道有什么。
                if (maze && m.Quest == null && !world.Game.State.world.seen.Contains(m.Id) && far > 13f) continue;
                var apart = city ? 11f : 2.2f;
                var crowded = false;
                if (!m.Tracked)
                    foreach (var p in pins)
                        if (Mathf.Abs(p.At.x - m.At.x) < apart && Mathf.Abs(p.At.z - m.At.z) < apart) { crowded = true; break; }
                if (crowded) continue;
                var main = m.Quest != null || m.Beacon;
                pins.Add(new MapPin { At = m.At, Icon = m.Icon, Color = m.Color, Size = m.Icon == Glyph.Target ? m.Size * 0.62f : main ? 21f : 17f, Badge = main && m.Icon != Glyph.Target, Edge = m.Tracked, Alpha = main ? 1f : 0.9f });
            }
            pins.Reverse();     // 要紧的画在上面
        }

        // ------------------------------------------------------------------ 拍照

        // 相机里可能认得出来的：委托要拍的、附近有名字的人、猫、能看的物件、风景点。看不看得见由 PhotoMode 判断。
        public static void Subjects(OpenWorld world, List<PhotoSubject> into)
        {
            into.Clear();
            var game = world.Game;
            var quests = Quests(game);
            var me = world.Player.Position;
            var place = world.Place.Id;
            foreach (var q in quests.Under)
            {
                var step = quests.Now(q.Id);
                var target = step.Target;
                if (step.Kind != StepKind.Photo || PlaceOf(target, step.Place) != place || quests.Hint(q.Id) != "") continue;      // 时段不对拍了也不算：别标成委托
                if (Npc(target) != null || GameData.Character(target) != null)
                {
                    var who = world.FindFigure(target);
                    if (who != null) into.Add(new PhotoSubject { Id = target, Name = NpcName(target), At = who.Eyes, Size = 0.9f, Wanted = true });
                    continue;
                }
                var spot = world.FindSpot(target);
                if (spot == null) continue;
                into.Add(Of(spot, target, true));
            }
            foreach (var n in AllNpcs)
            {
                if (into.Exists(s => s.Id == n.Id)) continue;
                var who = world.Life?.Find(n.Id);
                if (who == null || who.Root == null || (who.Root.position - me).sqrMagnitude > 1600f) continue;
                into.Add(new PhotoSubject { Id = n.Id, Name = n.Name, At = who.Eyes, Size = 0.9f });
            }
            if (world.Companion != null)
                into.Add(new PhotoSubject { Id = world.Companion.Id, Name = world.Companion.Id, At = world.Companion.Figure.Eyes, Size = 0.9f });
            foreach (var l in world.Layouts)
                foreach (var s in l.Spots)
                {
                    if (s.Kind != "look" && s.Kind != "photo" && s.Kind != "cat" && s.Kind != "wifi" && s.Kind != "board" || s.Name == "") continue;
                    if ((s.Pos - me).sqrMagnitude > 90000f) continue;
                    var name = OpenWorld.NameOf(s);
                    if (!into.Exists(x => x.At == Centre(s) || x.Id == name)) into.Add(Of(s, name, false));
                }
        }

        // 对焦的中心。能查看、能进店的点是人站的地方，东西在朝向的前面一步；风景点本身就是机位；猫和人就在点上。
        static Vector3 Centre(Spot s) => s.Kind switch
        {
            "photo" => s.Pos,
            "cat" => s.Pos + Vector3.up * 0.2f,
            "look" or "board" or "phone" or "shop" or "stall" => s.Pos + Vector3.up * 1.2f + Quaternion.Euler(0f, s.Yaw, 0f) * Vector3.forward * 1.3f,
            _ => s.Pos + Vector3.up * 1.2f,
        };

        static PhotoSubject Of(Spot s, string id, bool wanted) => new PhotoSubject
        {
            Id = id, Name = s.Name, At = Centre(s), Size = s.Kind == "cat" ? 0.5f : 2.4f, Wanted = wanted, Facing = s.Kind == "photo" ? s.Yaw : (float?)null,
        };
    }
}
