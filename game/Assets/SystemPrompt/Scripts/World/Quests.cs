using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using SystemPrompt.Battle;
using SystemPrompt.Story;
using SystemPrompt.UI;
using UnityEngine;

namespace SystemPrompt.World
{
    // 任务、人物、商店的内容由写手分文件写在 World/Data/ 下，都是这个类的一部分；数组叫什么名字随他们，Content 按类型收。
    public static partial class WorldContent { }

    // 内容的目录：WorldContent 里所有的 QuestDef[]、NpcDef[]、ShopDef[]；(string, string)[] 里 Spot 开头的是地名和说明，
    // Speakers 开头的 string[] 是只在对话里出现的说话人。
    public static class Content
    {
        static readonly List<QuestDef> quests = new List<QuestDef>();
        static readonly List<NpcDef> npcs = new List<NpcDef>();
        static readonly List<ShopDef> shops = new List<ShopDef>();
        static readonly Dictionary<string, QuestDef> questById = new Dictionary<string, QuestDef>();
        static readonly Dictionary<string, NpcDef> npcById = new Dictionary<string, NpcDef>(StringComparer.OrdinalIgnoreCase);
        static readonly Dictionary<string, ShopDef> shopById = new Dictionary<string, ShopDef>();
        static readonly Dictionary<string, string> spots = new Dictionary<string, string>();
        static readonly HashSet<string> speakers = new HashSet<string>();
        static readonly Dictionary<string, HashSet<string>> charted = new Dictionary<string, HashSet<string>>();   // 街区或场所 -> 布局里有哪些名字
        static bool looked;

        public static IReadOnlyList<QuestDef> Quests => quests;
        public static IReadOnlyList<NpcDef> Npcs => npcs;
        public static IReadOnlyList<ShopDef> Shops => shops;
        public static IReadOnlyDictionary<string, string> Spots => spots;     // 任务里用的逻辑地名 -> 一句话说明

        // 没有这个 id 都是 null。
        public static QuestDef Quest(string id) => id != null && questById.TryGetValue(id, out var q) ? q : null;
        public static NpcDef Npc(string id) => id != null && npcById.TryGetValue(id, out var n) ? n : null;
        public static ShopDef Shop(string id) => id != null && shopById.TryGetValue(id, out var s) ? s : null;

        // 界面上怎么叫这个人：有名字的人用名字，AI 用角色名。
        public static string NameOf(string who) => Npc(who)?.Name ?? GameData.Character(who)?.Id ?? who ?? "";

        // 主角不能和街上的人重名：对白是按显示名认人的。
        public static bool Taken(string name) => speakers.Contains(name) || npcs.Exists(n => n.Name == name);

        // 照作息，他这个时段该在哪；不出门是 null。写在前面的先算。
        public static NpcPlan PlanOf(NpcDef npc, string slot, bool weekend, IQuests quests) =>
            npc?.Plan == null ? null : Array.Find(npc.Plan, p => (p.Slots.Length == 0 || Array.IndexOf(p.Slots, slot) >= 0) && (p.Days == "" || p.Days == "weekend" == weekend) && (p.When == "" || quests.Holds(p.When)));

        // 布局里有没有这个点，只在编辑器里查。「街区:名字」，没写街区的说不准，算有。
        static bool Drawn(string name)
        {
            var colon = name.IndexOf(':');
            if (colon < 0) return true;
            var area = name.Substring(0, colon);
            if (!charted.TryGetValue(area, out var names))
            {
                charted[area] = names = new HashSet<string>();
                var place = Places.Find(area);
                var l = Places.District(area) is DistrictDef d ? LayoutReader.Read(d.Key, "layout", d.Centre, d.Key)
                    : place != null ? LayoutReader.Read(place.Folder, place.LayoutFile(), Vector3.zero, place.Id) : null;
                if (l == null) return false;
                names.UnionWith(l.Spots.Select(s => s.Id).Concat(l.Doors.Select(x => x.Id)).Concat(l.Spawns.Select(x => x.Id)).Concat(l.Beacons.Select(x => x.Id)).Concat(l.Marks.Select(x => x.Id)));
            }
            return names.Contains(name.Substring(colon + 1));
        }

        static Content()
        {
            const BindingFlags all = BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic;
            foreach (var f in typeof(WorldContent).GetFields(all))
                if (f.Name[0] != '<') Take(f.Name, f.GetValue(null));
            foreach (var p in typeof(WorldContent).GetProperties(all))
                if (p.CanRead && p.GetIndexParameters().Length == 0) Take(p.Name, p.GetValue(null));
        }

        static void Take(string name, object value)
        {
            bool Is(string head) => name.StartsWith(head, StringComparison.Ordinal);
            switch (value)
            {
                case IEnumerable<QuestDef> list:
                    foreach (var q in list)
                        if (q.Steps == null || q.Steps.Length == 0) Debug.LogError($"内容 {name}：委托「{q.Id}」没有步骤");
                        else Add(quests, questById, q, q.Id, name);
                    break;
                case IEnumerable<NpcDef> list: foreach (var n in list) Add(npcs, npcById, n, n.Id, name); break;
                case IEnumerable<ShopDef> list: foreach (var s in list) Add(shops, shopById, s, s.Id, name); break;
                case IEnumerable<(string, string)> list when Is("Spot"): foreach (var (id, what) in list) spots[id] = what; break;
                case IEnumerable<string> list when Is("Speakers"): speakers.UnionWith(list); break;
            }
        }

        static void Add<T>(List<T> list, Dictionary<string, T> byId, T def, string id, string from)
        {
            if (string.IsNullOrEmpty(id) || byId.ContainsKey(id)) Debug.LogError($"内容 {from}：id「{id}」{(string.IsNullOrEmpty(id) ? "是空的" : "重复了")}");
            else
            {
                byId.Add(id, def);
                list.Add(def);
            }
        }

        // 内容写错的地方一次说完：进大世界时查一遍，不等玩家走到那一步才发现卡住。
        public static void Check()
        {
            if (looked) return;
            looked = true;
            var bad = new List<string>();
            void Item(string where, string id) { if (Items.Find(id) == null) bad.Add($"{where}：没有道具「{id}」"); }
            void Node(string where, string node) { if (!string.IsNullOrEmpty(node) && !Coops.HasNode(node)) bad.Add($"{where}：剧本里没有节点「{node}」"); }
            void Slots(string where, string[] slots) { foreach (var s in slots) if (!GameData.TimeSlots.ContainsKey(s)) bad.Add($"{where}：没有时段「{s}」"); }
            // 地名要把布局全读一遍，只在编辑器里查。
            void At(string where, string name)
            {
                if (!Application.isEditor || string.IsNullOrEmpty(name) || name.IndexOf(':') < 0 || Drawn(name)) return;
                bad.Add($"{where}：布局里没有「{name}」{(spots.TryGetValue(name, out var what) ? $"（{what}）" : "")}");
            }
            foreach (var q in quests)
            {
                var at = $"委托 {q.Id}";
                if (!string.IsNullOrEmpty(q.StartNode))
                {
                    Node(at, q.StartNode);
                    if (string.IsNullOrEmpty(q.Giver)) bad.Add($"{at}：有 StartNode，却没说和谁（Giver）说话才放");
                    if (Coops.HasNode(q.StartNode) && !StoryScript.Starts(q.StartNode, q.Id)) bad.Add($"{at}：{q.StartNode} 里没有 <<quest_start {q.Id}>>，接不下来");
                }
                Slots(at, q.Slots);
                foreach (var need in q.Needs) if (Quest(need) == null) bad.Add($"{at}：要先完成的「{need}」不存在");
                foreach (var (id, _) in q.Reward.Items) Item(at + " 的奖励", id);
                foreach (var (who, _) in q.Reward.Coop) if (GameData.Character(who)?.Arcana == null) bad.Add($"{at} 的奖励：没有角色「{who}」");
                foreach (var (stat, _) in q.Reward.Stats) if (GameData.StatLabel(stat) == null) bad.Add($"{at} 的奖励：没有能力「{stat}」");
                foreach (var s in q.Steps)
                {
                    var step = $"{at} 的步骤 {s.Id}";
                    if (string.IsNullOrEmpty(s.Id) || q.Steps.Count(x => x.Id == s.Id) > 1) bad.Add($"{step}：id 是空的或重复");
                    Node(step, s.Node);
                    Slots(step, s.Slots);
                    At(step, s.Target);
                    At(step, s.Spot);
                    if (Places.Find(s.Place) == null) bad.Add($"{step}：没有场所「{s.Place}」");
                    foreach (var drop in s.Drops)
                    {
                        var cut = drop.IndexOf('@');
                        if (cut <= 0) bad.Add($"{step}：Drops「{drop}」要写成 道具id@地点");
                        else
                        {
                            Item(step, drop.Substring(0, cut));
                            At(step, drop.Substring(cut + 1));
                        }
                    }
                    if (s.Kind == StepKind.Beat && !string.IsNullOrEmpty(s.Target) && !Encounters.Has(s.Target)) bad.Add($"{step}：没有敌人「{s.Target}」");
                    if (s.Kind == StepKind.Buy) Item(step, s.Target);
                    if (string.IsNullOrEmpty(s.Target) && s.Kind is StepKind.Talk or StepKind.Give or StepKind.Reach) bad.Add($"{step}：没写 Target，不知道要找谁、去哪");
                    if (s.Kind == StepKind.Script && string.IsNullOrEmpty(s.Node) && string.IsNullOrEmpty(s.Target)) bad.Add($"{step}：Script 步骤没有 Node 也没有 Target，只能靠别处的 <<quest_step>> 推进");
                }
            }
            foreach (var s in shops)
            {
                Slots($"商店 {s.Id}", s.Slots);
                foreach (var x in s.Stock)
                {
                    Item($"商店 {s.Id}", x.Item);
                    if (x.Price <= 0) bad.Add($"商店 {s.Id}：{x.Item} 没有价格");
                }
            }
            foreach (var n in npcs)
            {
                Node($"人物 {n.Id}", n.Node);
                if (!string.IsNullOrEmpty(n.Shop) && Shop(n.Shop) == null) bad.Add($"人物 {n.Id}：没有商店「{n.Shop}」");
                foreach (var p in n.Plan ?? Array.Empty<NpcPlan>())
                {
                    Slots($"人物 {n.Id}", p.Slots);
                    At($"人物 {n.Id}", p.Spot);
                }
            }
            if (bad.Count > 0) Debug.LogError($"大世界的内容有 {bad.Count} 处对不上：\n" + string.Join("\n", bad));
        }
    }

    // 任务引擎。状态在 GameState.world（WorldSave），所以跟着存档走；这里只有规则和世界里临时摆出来的东西。
    //
    // 一步怎么算做完（QuestStep 的字段见 WorldData.cs）：
    //   Talk、Give、Script  和 Target 说话；有 Node 就放 Node，说完算一次。Script 没写 Node 时，凡是碰到 Target 的事都算一次
    //   Reach              走到 Target 跟前，或者进了那个街区、场所；有 Node 就放，放完才算完
    //   Collect            Target 是道具：这一步摆出来的 Drops 够数就数捡了几个，不够就看背包里有几个
    //   Beat               打倒 Target（种类、几种连写，或者 "any"）。Node 里自己有 <<fight>> 的，走到 Spot 说话，打赢说完就算
    //   Photo              拍到 Target
    //   Buy                买到 Target，背包里本来就有的也算
    //   Wait               写了 Seconds 是过这么久（写了 Target 就要待在那里才算）；写了 Slots 是等到那个时段；都没写是等到第二天
    // Collect 到 Wait 这几种也有 Node 的话，是条件满足以后的收尾：Spot 写着人就等玩家去找他，不然手一空就放，说完才算完。
    // Node 或它跳去的节点里自己写了 <<quest_step>>、<<quest_done>> 时完全听它的：说完了没推进，就是没谈成，下次还放。
    // 限时（Seconds，Wait 除外）只在走动时走；时间到了可以从这一步开始的地方再来，也可以先放着，回到那里再重新开始。
    public sealed class Quests : IQuests
    {
        const float ArriveAt = 3.2f, LeaveAt = 7f;      // 走到多近算到了；没谈成以后要走开这么远，再回来才又放
        const float Look = 0.2f;                        // 隔多久看一遍条件
        const int Board = 4;                            // 委托板一天贴几张
        const int Allowance = 50000;                    // 每月的生活费

        static Quests current;

        // 界面接进来的：打开委托板。
        public static Action BoardOpener;

        // 每个 GameRoot 一份，换存档、重进大世界都是它。
        public static Quests Of(GameRoot game) => current != null && current.game == game ? current : current = new Quests(game);

        readonly GameRoot game;
        OpenWorld world;
        // 替委托摆出来的东西 -> 怎么收走。城市藏起来时它的留着，屋里的离开就收。
        readonly Dictionary<string, Action> inCity = new Dictionary<string, Action>(), inRoom = new Dictionary<string, Action>();
        readonly List<Pickup> lying = new List<Pickup>();
        readonly List<Lamp> hung = new List<Lamp>();                                   // 城里替委托点着的灯：进了屋，天空那边全清掉，回来要再挂上
        readonly HashSet<string> claimed = new HashSet<string>();                       // 委托要往那儿摆东西的点
        readonly List<(string Quest, int Step)> hearing = new List<(string, int)>();   // 这场对话里放过了哪些步骤的 Node
        readonly HashSet<string> settled = new HashSet<string>();                      // 刚在对话里往前走过的，紧跟着报上来的 Talk、Read 不再算一次
        readonly Dictionary<string, Vector3> shy = new Dictionary<string, Vector3>();   // 没谈成的，和当时人在哪
        readonly List<string> told = new List<string>();                                // 放过的节点，越近的越靠后
        bool dressed, talking, busy;
        float next;

        Quests(GameRoot game) { this.game = game; }

        GameState State => game.State;
        WorldSave Save => game.State.world;

        // ---------------------------------------------------------------- IQuests

        public event Action<string> Changed;
        public int Changes { get; private set; }

        public bool Active(string id) => Save.Quest(id) is QuestEntry e && !e.done && Content.Quest(id) != null;
        public bool Done(string id) => Save.Quest(id)?.done ?? false;
        // 做完几天了：当天是 0，没做完是 -1。
        public int Since(string id) => Save.Quest(id) is QuestEntry e && e.done ? Save.days - e.day : -1;

        // 「任务id」进行中，「任务id=done」做完以后，「任务id=next」做完的第二天起，「任务id>步骤id」走到这一步以后（做完也算），「@时段|时段」是这几个时段里，
        // 前面加 ! 是反过来。空格隔开的几条都要对。
        public bool Holds(string when)
        {
            foreach (var one in when.Split(' '))
            {
                var not = one.StartsWith("!", StringComparison.Ordinal);
                var q = not ? one.Substring(1) : one;
                if (q == "@weekend" || q == "@weekday")
                {
                    if (world == null || world.Time.Weekend == (q == "@weekend") == not) return false;
                    continue;
                }
                if (q.StartsWith("@", StringComparison.Ordinal))
                {
                    var slots = q.Substring(1).Split('|');
                    foreach (var slot in slots) if (!GameData.TimeSlots.ContainsKey(slot)) Debug.LogError($"条件「{when}」里没有「{slot}」这个时段");
                    if (Allows(slots) == not) return false;
                    continue;
                }
                var cut = q.IndexOfAny(new[] { '=', '>' });
                var id = cut < 0 ? q : q.Substring(0, cut);
                if (Content.Quest(id) == null) Debug.LogError($"条件「{when}」里没有「{id}」这条委托");
                if ((cut < 0 ? Active(id) : q[cut] == '>' ? Reached(id, q.Substring(cut + 1)) : q.Substring(cut + 1) == "next" ? Since(id) > 0 : Done(id)) == not) return false;
            }
            return true;
        }

        bool Reached(string id, string step)
        {
            if (!(Save.Quest(id) is QuestEntry e) || !(Content.Quest(id) is QuestDef q)) return false;
            var at = Array.FindIndex(q.Steps, s => s.Id == step);
            if (at < 0) Debug.LogError($"委托 {id} 没有步骤「{step}」");
            return e.done || at >= 0 && e.step >= at;
        }
        public string StepOf(string id) => Now(id)?.Id ?? "";

        // 这一步做了几个，收集类数的是手里有几个。
        public int CountOf(string id) => Now(id) is QuestStep s ? Mathf.Min(s.Count, Progress(Save.Quest(id), s)) : 0;

        public string Tracked
        {
            get => Active(Save.tracked) ? Save.tracked : "";
            set
            {
                Save.tracked = value ?? "";
                Changed?.Invoke(Save.tracked);
            }
        }

        public void Start(string id)
        {
            var q = Content.Quest(id);
            if (q == null)
            {
                Debug.LogError($"没有「{id}」这个委托");
                return;
            }
            if (Save.Quest(id) != null) return;
            var e = new QuestEntry { id = id };
            Save.quests.Add(e);
            Enter(e, q, 0);
            if (Tracked == "") Save.tracked = id;
            HasNew = true;
            JustStarted = id;
            Changed?.Invoke(id);
            JustStarted = "";
        }

        public void Advance(string id)
        {
            var q = Content.Quest(id);
            if (q == null || !Active(id))
            {
                Debug.LogError($"委托「{id}」{(q == null ? "不存在" : Done(id) ? "已经做完了" : "还没接")}，推进不了");
                return;
            }
            var e = Save.Quest(id);
            if (e.step + 1 >= q.Steps.Length)
            {
                Finish(id);
                return;
            }
            Enter(e, q, e.step + 1);
            Changed?.Invoke(id);
        }

        public void Finish(string id)
        {
            var q = Content.Quest(id);
            if (q == null)
            {
                Debug.LogError($"没有「{id}」这个委托");
                return;
            }
            var e = Save.Quest(id);
            if (e == null) Save.quests.Add(e = new QuestEntry { id = id });
            if (e.done) return;
            e.done = true;
            e.day = Save.days;
            e.paused = false;
            e.left = 0f;
            e.got.Clear();
            shy.Remove(id);
            if (Save.tracked == id) Save.tracked = Under.FirstOrDefault()?.Id ?? "";
            Pay(q.Reward);
            Follow();
            Stock();
            Changed?.Invoke(id);
        }

        // ---------------------------------------------------------------- 给界面和别的模块看的

        // 现在这一步，没接、做完了是 null。
        public QuestStep Now(string id) => Active(id) ? StepAt(Content.Quest(id), Save.Quest(id)) : null;

        // 第几步，从 0 数；没接是 -1，做完是步数。
        public int Index(string id) => Active(id) ? Save.Quest(id).step : Done(id) ? Content.Quest(id)?.Steps.Length ?? 0 : -1;

        // 手上的，新接的在前。
        public List<QuestDef> Under => Save.quests.Where(e => !e.done).Select(e => Content.Quest(e.id)).Where(q => q != null).Reverse().ToList();

        // 现在就能去接的：先完成的都完成了，时段也对。自己会开始的、委托板上的不算在内。
        public List<QuestDef> Open => Content.Quests.Where(q => !q.Daily && !string.IsNullOrEmpty(q.StartNode) && Save.Quest(q.Id) == null && Ready(q) && Allows(q.Slots)).ToList();

        // 做完的，最近的在前。
        public List<QuestDef> Finished => Save.quests.Where(e => e.done).Select(e => Content.Quest(e.id)).Where(q => q != null).Reverse().ToList();

        // Changed 正在报的是不是刚接下的那条。
        public string JustStarted { get; private set; } = "";

        // 接了新委托，还没翻开过委托册。
        public bool HasNew { get; private set; }
        public void Seen() => HasNew = false;

        // 正在倒数的那一条：剩几秒、一共几秒。
        public bool Timed(out QuestDef def, out float left, out float whole)
        {
            foreach (var e in Save.quests)
            {
                if (e.done || e.paused || e.left <= 0f || !(Content.Quest(e.id) is QuestDef q) || !Races(StepAt(q, e))) continue;
                def = q;
                left = e.left;
                whole = StepAt(q, e).Seconds;
                return true;
            }
            def = null;
            left = whole = 0f;
            return false;
        }

        // 眼下为什么做不了这一步："要等到晚上"；做得了是空的。
        public string Hint(string id)
        {
            if (!(Now(id) is QuestStep step)) return "";
            if (Save.Quest(id).paused) return "回到出发的地方重新开始";
            if (!Allows(step.Slots)) return "要等到" + string.Join("、", step.Slots.Select(GameData.SlotLabel));
            if (world == null || !(Content.Npc(Partner(step)) is NpcDef who) || who.Plan == null || world.FindFigure(who.Name) != null || PlanNow(who) != null) return "";
            var there = GameData.TimeSlots.Keys.Where(slot => who.Plan.Any(p => p.Slots.Length == 0 || p.Slots.Contains(slot))).Select(GameData.SlotLabel);
            return $"{who.Name}{string.Join("、", there)}才在";
        }

        // 哪条委托里用到这件东西，背包里写一句；没有是空的。
        public string UsedIn(string item)
        {
            bool Uses(QuestDef q) => q.Steps.Any(s => s.Target == item || s.Drops.Any(d => d.StartsWith(item + "@", StringComparison.Ordinal)));
            var going = Under.Find(Uses);
            if (going != null) return $"委托「{going.Title}」里用到。";
            var past = Finished.Find(Uses);
            return past != null ? $"委托「{past.Title}」留下的。" : "";
        }

        // 手上的委托正要打这一种：打倒过的头目也得在那里等着（迷宫）。
        public bool Hunts(string foe) => Going().Exists(r => r.Step.Kind == StepKind.Beat && r.Step.Target == foe && !Met(r));

        // 手上的委托这一步要进 place：关着门的店也会让进去。
        public bool Expected(string place) =>
            Going().Exists(r => Allows(r.Step.Slots) && (r.Step.Place == place || PlaceOf(!string.IsNullOrEmpty(r.Step.Spot) ? r.Step.Spot : r.Step.Target, "") == place));

        // ---------------------------------------------------------------- 往哪走

        // 这条委托现在该往哪走：还没接的是委托人，接了的是这一步的目标（捡东西时是最近的那个）。在别的场所就给眼前该走的那道门。
        // 说不出位置（人现在不在、这一步不用去哪）是 false。
        public bool Locate(string id, out Vector3 at)
        {
            if (!Goal(id, out at)) return false;
            // 隔着天台和地面这一层，先指楼梯。
            return world.Place.Kind != PlaceKind.City || Places.OnRoof(at) == High || Toward(Places.City, out at, !High);
        }

        // 人在学校天台上。
        bool High => world.Place.Kind == PlaceKind.City && Places.OnRoof(world.Hero.Position);

        bool Goal(string id, out Vector3 at)
        {
            at = default;
            var q = Content.Quest(id);
            if (q == null || world == null || world.Gone || world.Place == null || Done(id)) return false;
            var e = Save.Quest(id);
            if (e == null) return Find(q.Giver, Places.City, out at);
            if (e.paused)
            {
                if (e.fromPlace != world.Place.Id) return Toward(e.fromPlace, out at, e.fromPlace == Places.City && Places.OnRoof(e.from));
                at = e.from;
                return true;
            }
            var step = StepAt(q, e);
            string elsewhere = null;
            var up = false;
            var near = float.MaxValue;
            foreach (var drop in Left(e, step))
            {
                var where = Cut(drop).Spot;
                var place = PlaceOf(where, step.Place);
                if (place != world.Place.Id)
                {
                    if (elsewhere == null) (elsewhere, up) = (place, world.OnRoof(where));
                    continue;
                }
                if (!(world.FindSpot(where) is Spot s)) continue;
                var far = (s.Pos - world.Hero.Position).sqrMagnitude;
                if (far >= near) continue;
                near = far;
                at = s.Pos;
            }
            if (near < float.MaxValue) return true;
            if (elsewhere != null) return Toward(elsewhere, out at, up);
            if (step.Kind == StepKind.Buy && string.IsNullOrEmpty(step.Spot)) return Sold(step.Target, out at);
            return Find(!string.IsNullOrEmpty(step.Spot) ? step.Spot : step.Target, step.Place, out at) || Toward(step.Place, out at);
        }

        // 人、地点、街区、场所，在哪。
        bool Find(string name, string place, out Vector3 at)
        {
            at = default;
            if (string.IsNullOrEmpty(name)) return false;
            if (IsPerson(name))
            {
                if (Seen(name) is Vector3 seen)
                {
                    at = seen;
                    return true;
                }
                var plan = PlanNow(Content.Npc(name));
                return plan != null && Find(plan.Spot, plan.Place, out at);
            }
            place = PlaceOf(name, place);
            if (place != world.Place.Id) return Toward(place, out at, world.OnRoof(name));
            if (Places.District(name) is DistrictDef d)
            {
                at = d.Centre;
                return world.District != name;
            }
            if (!(world.FindSpot(name) is Spot s)) return false;
            at = s.Pos;
            return true;
        }

        // 去哪找这个人；跟在主角旁边的就是她站的地方。
        Vector3? Seen(string who) => world.Life?.Where(who) ?? (world.FindFigure(who) is IFigure f && f.Root != null ? f.Root.position : (Vector3?)null);

        NpcPlan PlanNow(NpcDef who) => Content.PlanOf(who, world.Time.Slot, world.Time.Weekend, this);

        // 最近的一家卖这个的：眼前的柜台，或者通往那家店的门；开着的优先。
        bool Sold(string item, out Vector3 at)
        {
            at = default;
            var near = float.MaxValue;
            foreach (var shop in Content.Shops)
            {
                if (!Array.Exists(shop.Stock, x => x.Item == item)) continue;
                var counter = world.Things.OfType<Counter>().FirstOrDefault(c => c.Shop == shop);
                Vector3 where;
                if (counter != null) where = counter.At;
                else if (!Toward(shop.Id, out where)) continue;
                var far = (where - world.Hero.Position).sqrMagnitude + (Shops.IsOpen(shop, world.Clock.Slot) ? 0f : 1e8f);
                if (far >= near) continue;
                near = far;
                at = where;
            }
            return near < float.MaxValue;
        }

        // 从这里去 place，眼前该走哪道门；up 是要去的那一点在学校天台上。迷宫没有门：回收站从神社后山的第零基站进，
        // 别的从自己房间的手机进。
        bool Toward(string place, out Vector3 at, bool up = false)
        {
            at = default;
            var here = world.Place.Id;
            var to = Places.Find(place);
            if (to == null) return false;
            if (to.Kind == PlaceKind.Maze && place != here)
            {
                var gate = place == Relay.Maze ? Places.City : Bed.Home;
                if (here != gate) return Toward(gate, out at);
                var s = place == Relay.Maze ? world.FindSpot(Relay.Gate) : world.Layouts.SelectMany(l => l.Spots).FirstOrDefault(x => x.Kind == "phone");
                if (s != null) at = s.Pos;
                return s != null;
            }
            var door = Places.DoorTo(here, High, world.Layouts, place, up);
            if (door != null) at = door.Pos;
            return door != null;
        }

        // ---------------------------------------------------------------- 接上世界

        // 大世界造好以后叫一次（画面还盖着的时候）：接上所有的钩子，把这个场所该摆的摆好。换世界时直接再叫。
        public void Attach(OpenWorld to)
        {
            Detach();
            world = to;
            Content.Check();
            Encounters.Forget();
            hearing.Clear();
            settled.Clear();
            told.Clear();
            dressed = talking = busy = HasNew = false;
            to.NodeFor = NodeFor;
            to.Closed = place => Shops.Shut(to, place);
            to.Happened += On;
            to.PlaceChanged += Arrive;
            to.Stepping += Step;
            to.Clock.DayChanged += Dawn;
            Begin();
            Arrive(to.Place.Id);
        }

        public void Detach()
        {
            if (world == null) return;
            world.Happened -= On;
            world.PlaceChanged -= Arrive;
            world.Stepping -= Step;
            if (world.Clock != null) world.Clock.DayChanged -= Dawn;
            Clear(inRoom);
            Clear(inCity);
            world = null;
        }

        // 第一次进大世界：手机放进背包，生活费到账。每次进来都看一眼有没有新入队、还空着手的人。
        void Begin()
        {
            if (!Save.begun)
            {
                Save.begun = true;
                if (State.ItemCount("phone_player") == 0) State.AddItem("phone_player", 1);
            }
            foreach (var who in State.party)
                if (WorldSave.Mark(Save.once, "outfit/" + who)) Equipment.Outfit(State, who);
            Save.Renew(State.month, State.day);
            Pension();
            Post();
            Follow();
        }

        // 四月的生活费补在自由行动开始那天，五月的一日到账。
        void Pension()
        {
            if (!WorldSave.Mark(Save.once, "allowance/" + State.month)) return;
            State.tokens += Allowance;
            game.Notice($"{State.month} 月生活费到账　+{Allowance:N0}");
        }

        // 早上六点：昨天的小委托撤下来，板上换一批。最后一天每天醒来日期不变，也照样换。
        void Dawn()
        {
            Save.NewDay();
            var gone = Save.quests.Where(e => Content.Quest(e.id)?.Daily ?? false).ToList();
            foreach (var e in gone)
            {
                Save.quests.Remove(e);
                shy.Remove(e.id);
                if (!e.done) Recall(e);
            }
            if (Save.tracked != "" && Tracked == "") Save.tracked = Under.FirstOrDefault()?.Id ?? "";
            Pension();
            Post();
            Follow();
            Stock();
            foreach (var e in gone)
                if (!e.done) Changed?.Invoke(e.id);
        }

        // 没做完就撤下来的小委托，替它拿着的东西也收回去，免得包里越攒越多。
        void Recall(QuestEntry e)
        {
            var q = Content.Quest(e.id);
            for (var i = 0; i <= e.step && i < q.Steps.Length; i++)
                foreach (var drop in q.Steps[i].Drops)
                {
                    var item = Cut(drop).Item;
                    if ((i < e.step || e.got.Contains(drop)) && Items.Find(item)?.Kind == ItemKind.Quest && State.ItemCount(item) > 0) State.UseItem(item);
                }
        }

        // 贴今天的小委托：所有的小委托洗一次牌，一天发几张，发完一轮再洗，所以几天之内不会重样。
        void Post()
        {
            if (Save.dailies.Count > 0) return;
            var pool = Content.Quests.Where(q => q.Daily && Ready(q)).ToList();
            if (pool.Count == 0) return;
            var rounds = Mathf.Max(1, pool.Count / Board);
            var deck = new System.Random(Save.days / rounds * 7919 + 17);
            for (var i = pool.Count - 1; i > 0; i--)
            {
                var j = deck.Next(i + 1);
                (pool[i], pool[j]) = (pool[j], pool[i]);
            }
            Save.dailies.AddRange(pool.Skip(Save.days % rounds * Board).Take(Board).Select(q => q.Id));
        }

        // 没有接任务的对话的委托：前面的做完、时段到了，自己就开始。
        void Follow()
        {
            foreach (var q in Content.Quests)
                if (!q.Daily && string.IsNullOrEmpty(q.StartNode) && Save.Quest(q.Id) == null && Ready(q) && Allows(q.Slots)) Start(q.Id);
        }

        bool Ready(QuestDef q) => q.Needs.All(Done);
        bool Allows(string[] slots) => slots == null || slots.Length == 0 || Array.IndexOf(slots, world != null ? world.Clock.Slot : State.slot) >= 0;

        // ---------------------------------------------------------------- 对话

        // 这个人（npc id）或这个地方（街区:名字）现在有没有任务的对话要放，没有是 null，放平时的。
        // 说完就能往前走的最先。说完也不一定往前走的（委托要不要接、谈崩了能再谈的、Coop 升级）轮着来，哪一个不答应都不会挡住别的。
        public string NodeFor(string id)
        {
            if (world == null || string.IsNullOrEmpty(id)) return null;
            string loose = null;
            var last = int.MaxValue;
            void Maybe(string node)
            {
                var at = told.IndexOf(node);
                if (at >= last) return;
                last = at;
                loose = node;
            }
            foreach (var r in Going())
            {
                if (!Offers(r) || !Same(Partner(r.Step), id)) continue;
                if (!StoryScript.Drives(r.Step.Node, r.Entry.id)) return r.Step.Node;
                Maybe(r.Step.Node);
            }
            foreach (var q in Open)
                if (Same(q.Giver, id)) Maybe(q.StartNode);
            if (Coops.Scene(State, id) is string scene) Maybe(scene);
            return loose;
        }

        // 现在去找这一步的目标，能放它的 Node。
        bool Offers(Run r) => !string.IsNullOrEmpty(r.Step.Node) && !r.Entry.paused && !r.Entry.heard && Allows(r.Step.Slots) && (Leads(r.Step) || Met(r));

        // Node 说完就是做完的那几种；别的种类 Node 是条件满足以后的收尾。
        static bool Leads(QuestStep s) =>
            Spoken(s.Kind) || s.Kind == StepKind.Reach || s.Kind == StepKind.Beat && !string.IsNullOrEmpty(s.Node) && StoryScript.Fights(s.Node);

        static bool Spoken(StepKind kind) => kind == StepKind.Talk || kind == StepKind.Give || kind == StepKind.Script;

        // 这一步要去碰的是谁、哪里：Target 是道具或敌人时看 Spot。
        static string Partner(QuestStep s) =>
            string.IsNullOrEmpty(s.Target) || Items.Find(s.Target) != null || Encounters.Has(s.Target) ? s.Spot : s.Target;

        static bool IsPerson(string name) => Content.Npc(name) != null || GameData.Character(name) != null;

        // 下面几个由 StoryCommands 从对话那边叫：开始了、放到哪个节点了、说完了、中途断了（战斗输了）。
        public void TalkBegan()
        {
            hearing.Clear();
            talking = true;
        }

        public void TalkEntered(string node)
        {
            told.Remove(node);
            told.Add(node);
            if (world == null) return;
            foreach (var r in Going())
                if (r.Step.Node == node && Offers(r) && !hearing.Contains((r.Entry.id, r.Entry.step))) hearing.Add((r.Entry.id, r.Entry.step));
        }

        public void TalkEnded()
        {
            talking = false;
            var heard = hearing.ToArray();
            hearing.Clear();
            if (world == null) return;
            foreach (var (id, step) in heard)
            {
                if (!Active(id) || Save.Quest(id).step != step) continue;
                var r = new Run(Save.Quest(id), Content.Quest(id));
                if (StoryScript.Drives(r.Step.Node, id)) continue;
                settled.Add(id);
                if (Leads(r.Step)) r.Entry.count = Spoken(r.Step.Kind) ? r.Entry.count + 1 : r.Step.Count;
                r.Entry.heard = r.Entry.count >= r.Step.Count || !Leads(r.Step);
                Settle(r);
            }
        }

        public void TalkBroken()
        {
            foreach (var (id, step) in hearing)
                if (Active(id) && Save.Quest(id).step == step) Shun(new Run(Save.Quest(id), Content.Quest(id)));
            hearing.Clear();
        }

        // 这段话白说了（没谈成，或者中间那场打输了）。自己会放的得走开再回来才又放，不然站着不动会一直放。
        void Shun(Run r)
        {
            if (world == null || world.Gone) return;
            if (r.Step.Kind == StepKind.Reach) r.Entry.count = 0;
            shy[r.Entry.id] = world.Hero.Position;
        }

        // ---------------------------------------------------------------- 推进

        // 手上的一条。
        readonly struct Run
        {
            public readonly QuestEntry Entry;
            public readonly QuestDef Def;
            public QuestStep Step => StepAt(Def, Entry);
            public Run(QuestEntry entry, QuestDef def) { Entry = entry; Def = def; }
        }

        static QuestStep StepAt(QuestDef q, QuestEntry e) => q.Steps[Mathf.Clamp(e.step, 0, q.Steps.Length - 1)];

        // 抄一份：处理的时候清单会变。追踪中的在最前面。
        List<Run> Going()
        {
            var list = new List<Run>();
            foreach (var e in Save.quests)
            {
                if (e.done || !(Content.Quest(e.id) is QuestDef q)) continue;
                if (e.id == Save.tracked) list.Insert(0, new Run(e, q));
                else list.Add(new Run(e, q));
            }
            return list;
        }

        void Enter(QuestEntry e, QuestDef q, int step)
        {
            e.step = step;
            e.count = 0;
            e.heard = e.paused = false;
            e.got.Clear();
            e.day = Save.days;
            var s = StepAt(q, e);
            e.left = s.Seconds;
            if (Races(s) && world != null)
            {
                e.fromPlace = world.Place.Id;
                e.from = world.Hero.Position;
                e.fromYaw = world.Hero.Yaw;
            }
            shy.Remove(e.id);
            if (talking) settled.Add(e.id);
            Stock();
        }

        static bool Races(QuestStep s) => s.Seconds > 0 && s.Kind != StepKind.Wait;

        int Progress(QuestEntry e, QuestStep s)
        {
            if (Items.Find(s.Target) == null) return e.count;
            if (s.Kind == StepKind.Buy) return Mathf.Max(e.count, State.ItemCount(s.Target));
            if (s.Kind != StepKind.Collect) return e.count;
            var drops = s.Drops.Where(d => Cut(d).Item == s.Target).ToList();
            return drops.Count >= s.Count ? drops.Count(e.got.Contains) : State.ItemCount(s.Target);
        }

        bool Met(Run r)
        {
            var (e, s) = (r.Entry, r.Step);
            if (s.Kind != StepKind.Wait) return Progress(e, s) >= s.Count;
            return s.Seconds > 0 ? e.left <= 0f : s.Slots.Length > 0 ? Allows(s.Slots) : Save.days != e.day;
        }

        // 条件满足了就往下走；还有一段话没说的，等 Step 找个空放。
        void Settle(Run r)
        {
            if (Met(r) && (string.IsNullOrEmpty(r.Step.Node) || r.Entry.heard)) Advance(r.Entry.id);
        }

        void On(WorldEvent e)
        {
            if (e.Kind == Happen.Slot)
            {
                Follow();
                Stock();
            }
            foreach (var r in Going())
            {
                var s = r.Step;
                if (!Active(r.Entry.id) || r.Entry.paused || !Allows(s.Slots) || !Fits(s, e)) continue;
                if ((e.Kind == Happen.Talk || e.Kind == Happen.Read) && settled.Contains(r.Entry.id)) continue;
                r.Entry.count = Mathf.Min(s.Count, r.Entry.count + Mathf.Max(1, e.Count));
                Settle(r);
                if (Active(r.Entry.id) && r.Step == s) Changed?.Invoke(r.Entry.id);
            }
        }

        // 这件事算不算在这一步上。
        bool Fits(QuestStep s, WorldEvent e)
        {
            var kind = s.Kind switch
            {
                StepKind.Talk => e.Kind == Happen.Talk || e.Kind == Happen.Read || e.Kind == Happen.Pet,
                StepKind.Give => e.Kind == Happen.Gave || e.Kind == Happen.Talk,
                StepKind.Collect => Items.Find(s.Target) == null && (e.Kind == Happen.Got || e.Kind == Happen.Open || e.Kind == Happen.Read),
                StepKind.Reach => e.Kind == Happen.Reach || e.Kind == Happen.Enter || e.Kind == Happen.Sit,
                StepKind.Beat => e.Kind == Happen.Beat,
                StepKind.Photo => e.Kind == Happen.Photo,
                StepKind.Buy => e.Kind == Happen.Buy,
                StepKind.Script => !string.IsNullOrEmpty(s.Target),
                _ => false,
            };
            // Node 说完才算的那几种只认那场对话，平时的闲聊、路过不算；Reach 走到跟前由 Step 看。
            if (!kind || Leads(s) && !string.IsNullOrEmpty(s.Node)) return false;
            if (string.IsNullOrEmpty(s.Target)) return s.Kind != StepKind.Talk && s.Kind != StepKind.Reach;
            return Same(s.Target, e.Target) || s.Kind == StepKind.Beat && s.Target == Encounters.Any && Encounters.IsKind(e.Target);
        }

        // 走动着的每一帧。
        void Step(float dt)
        {
            settled.Clear();
            if (busy) return;
            Encounters.Tell(world);
            Coops.Step(world, dt);
            for (var i = 0; i < Save.quests.Count; i++)
            {
                var e = Save.quests[i];
                if (e.done || e.paused || e.left <= 0f || !(Content.Quest(e.id) is QuestDef q)) continue;
                var s = StepAt(q, e);
                if (s.Kind == StepKind.Wait && !AtHand(s)) continue;
                e.left = Mathf.Max(0f, e.left - dt);
                if (e.left > 0f || s.Kind == StepKind.Wait) continue;
                Late(new Run(e, q)).Forget();
                return;
            }
            if ((next -= dt) > 0f) return;
            next = Look;
            var hero = world.Hero.Position;
            foreach (var p in lying)
                if (p.Place == world.Place.Id) p.Watch(hero);
            foreach (var r in Going())
            {
                var s = r.Step;
                if (r.Entry.paused || !Allows(s.Slots)) continue;
                if (shy.TryGetValue(r.Entry.id, out var from))
                {
                    if ((hero - from).sqrMagnitude < LeaveAt * LeaveAt) continue;
                    shy.Remove(r.Entry.id);
                }
                if (s.Kind == StepKind.Reach && AtHand(s, ArriveAt)) r.Entry.count = s.Count;
                if (Spoken(s.Kind) || !Met(r)) continue;
                if (string.IsNullOrEmpty(s.Node) || r.Entry.heard)
                {
                    Advance(r.Entry.id);
                    return;
                }
                // 收尾的话要对着一个人说：等玩家去找他。
                if (!Leads(s) && !string.IsNullOrEmpty(Partner(s)) && IsPerson(Partner(s))) continue;
                Play(r).Forget();
                return;
            }
        }

        // 人在不在这一步的地方。没写 Target 和 Spot 的不挑地方。
        bool AtHand(QuestStep s, float within = 6f)
        {
            var name = !string.IsNullOrEmpty(s.Target) ? s.Target : s.Spot;
            if (string.IsNullOrEmpty(name)) return s.Kind == StepKind.Wait || s.Place == world.Place.Id;
            if (Same(name, world.Place.Id) || world.District != "" && Same(name, world.District)) return true;
            if (IsPerson(name)) return world.FindFigure(name) != null && Seen(name) is Vector3 at && Near(at, within);
            return PlaceOf(name, s.Place) == world.Place.Id && world.FindSpot(name) is Spot spot && Near(spot.Pos, within);
        }

        bool Near(Vector3 at, float within)
        {
            var way = at - world.Hero.Position;
            return Mathf.Abs(way.y) < 2.6f && way.x * way.x + way.z * way.z < within * within;
        }

        async Awaitable Play(Run r)
        {
            var w = world;
            var (id, step) = (r.Entry.id, r.Entry.step);
            busy = true;
            try { await w.Talk(r.Step.Node); }
            finally { busy = false; }
            if (w == world && !w.Gone && Active(id) && Save.Quest(id) == r.Entry && r.Entry.step == step && !r.Entry.heard) Shun(r);
        }

        // 时间到：从这一步开始的地方再来，或者先放着。
        async Awaitable Late(Run r)
        {
            var w = world;
            busy = true;
            try
            {
                game.Audio.Sfx("glitch", 0.6f);
                await w.Say($"没赶上。……「{r.Def.Title}」得从头再来。");
                if (w.Gone) return;
                var pick = await w.Ask(w.Hero.Position + Vector3.up * 1.4f, "马上再来一次", "先放一放");
                if (w.Gone) return;
                // 这一趟捡的放回原处。
                foreach (var drop in r.Step.Drops)
                    if (r.Entry.got.Remove(drop)) State.UseItem(Cut(drop).Item);
                r.Entry.count = 0;
                r.Entry.heard = false;
                r.Entry.left = r.Step.Seconds;
                r.Entry.paused = pick != 0;
                if (pick == 0) await w.Hold(async () =>
                {
                    await w.Fade(1f, 0.4f);
                    if (w.Gone) return;
                    if (w.Place.Id != r.Entry.fromPlace) await w.Go(r.Entry.fromPlace, "", false);
                    if (w.Gone) return;
                    w.Hero.Place(r.Entry.from, r.Entry.fromYaw);
                    w.Lens.Snap(w.Hero, r.Entry.fromYaw);
                    w.Companion?.Join();
                    w.Life.Settle();
                    Stock();
                    await w.Fade(0f, 0.5f);
                });
                else Stock();
                if (w.Gone) return;
                Changed?.Invoke(r.Entry.id);
            }
            finally { busy = false; }
        }

        // 放着的限时步骤，回到出发的地方重新开始。
        void Again(QuestEntry e)
        {
            e.paused = false;
            Stock();
            Changed?.Invoke(e.id);
        }

        void Pay(Reward r)
        {
            State.tokens += r.Tokens;
            foreach (var (item, count) in r.Items)
            {
                State.AddItem(item, count);
                world?.Report(new WorldEvent(Happen.Got, item, count));
            }
            foreach (var (stat, by) in r.Stats) game.Notice($"{GameData.StatLabel(stat)} +{by}（{State.RaiseStat(stat, by)}）");
            foreach (var (who, points) in r.Coop) Coops.Add(game, who, points);
            if (r.Exp <= 0) return;
            foreach (var who in State.party)
            {
                var m = State.Member(who);
                if (CombatStats.Gain(m, r.Exp) > 0) game.Notice($"{(who == GameState.PlayerId ? State.playerName : who)} 升到 Lv{m.level}");
            }
        }

        // ---------------------------------------------------------------- 名字和地方

        static (string Item, string Spot) Cut(string drop)
        {
            var at = drop.IndexOf('@');
            return at < 0 ? (drop, "") : (drop.Substring(0, at), drop.Substring(at + 1));
        }

        // 这一步还没捡走的。
        static IEnumerable<string> Left(QuestEntry e, QuestStep s) => s.Drops.Where(d => !e.got.Contains(d));

        // 「conbini:counter」在便利店里，「sakura:look_clock」在城里；没写街区的照 fallback。
        static string PlaceOf(string name, string fallback)
        {
            var colon = name?.IndexOf(':') ?? -1;
            var area = colon < 0 ? name : name.Substring(0, colon);
            return Places.District(area) != null ? Places.City : Places.Find(area)?.Id ?? fallback;
        }

        // 两个名字说的是不是同一处：写没写街区都算。
        static bool Same(string a, string b)
        {
            if (string.IsNullOrEmpty(a) || string.IsNullOrEmpty(b)) return false;
            if (string.Equals(a, b, StringComparison.OrdinalIgnoreCase)) return true;
            if (IsPerson(a) || IsPerson(b)) return false;
            int i = a.IndexOf(':'), j = b.IndexOf(':');
            return i < 0 != j < 0 && a.Substring(i + 1) == b.Substring(j + 1);
        }

        // ---------------------------------------------------------------- 摆在世界里的东西

        void Arrive(string place)
        {
            Clear(inRoom);
            shy.Clear();
            if (claimed.Count == 0)
                foreach (var q in Content.Quests)
                    foreach (var s in q.Steps)
                        foreach (var d in s.Drops) claimed.Add(Cut(d).Spot);
            if (place != Places.City || !dressed) Dress();
            dressed |= place == Places.City;
            if (place == Places.City) foreach (var lamp in hung) world.Sky.Lamps.Hang(lamp);
            Stock();
        }

        // 场所里一直都在的：柜台和摊位、委托板和别的牌子、去回收站的基站。
        void Dress()
        {
            var boards = 0;
            foreach (var l in world.Layouts)
                foreach (var s in l.Spots)
                {
                    if (NoticeBoard.Posts(world.Place, s))
                    {
                        world.Add(new NoticeBoard(s));
                        boards++;
                    }
                    else if (s.Kind == "shop" || s.Kind == "stall" || s.Kind == "board")
                        world.Add(s.Kind != "board" && Counter.ShopAt(world, s) is ShopDef shop ? new Counter(s, shop) : (Interactable)new LookSpot(s));
                }
            if (world.Place.Kind != PlaceKind.City) return;
            if (boards == 0) Debug.LogError("城里没有委托板：NoticeBoard.Posts 里那六块板的名字对不上布局");
            if (world.FindSpot(Relay.Gate) is Spot gate) world.Add(new Relay(gate));
        }

        // 照手上的委托把当前场所里该有的补上、不该有的收走：这一步的掉落物、本来没有互动的地点、放着的限时步骤的起点、
        // 讨伐的目标、写在某个地方的委托，还有散在街上的玻璃花瓣。
        void Stock()
        {
            Changes++;
            if (world == null || world.Gone || world.Place == null) return;
            var here = world.Place.Id;
            var placed = here == Places.City ? inCity : inRoom;
            var want = new Dictionary<string, Func<Action>>();
            foreach (var r in Going())
            {
                var (e, s) = (r.Entry, r.Step);
                if (e.paused)
                {
                    if (e.fromPlace == here) want[$"{e.id}|again"] = () => Put(new QuestSpot(e.from, "重新开始", r.Def.Title, null, () => Again(e)));
                    continue;
                }
                if (!Allows(s.Slots)) continue;
                foreach (var drop in Left(e, s))
                {
                    var (item, where) = Cut(drop);
                    if (PlaceOf(where, s.Place) != here) continue;
                    want[$"{e.id}|{s.Id}|{drop}"] = () => Spotted(where, e.id) is Spot at ? Put(new Pickup(world, item, at.Pos, () =>
                    {
                        e.got.Add(drop);
                        Stock();
                        Changed?.Invoke(e.id);
                        return s.Count > 1 ? $"{Mathf.Min(s.Count, Progress(e, s))}/{s.Count}" : "";
                    })) : null;
                }
                if (s.Kind == StepKind.Beat && !Leads(s))
                {
                    // 迷宫里的由 MazeRun 摆；城里和屋里写了 Spot 的，在那儿等着。
                    if (!string.IsNullOrEmpty(s.Spot) && Encounters.Has(s.Target) && world.Place.Kind != PlaceKind.Maze && PlaceOf(s.Spot, s.Place) == here)
                        want[$"{e.id}|{s.Id}|{e.count}"] = () => Prowl(s, e.id);
                }
                else if (s.Kind != StepKind.Reach && Leads(s) && Offers(r)) Invite(want, Partner(s), s.Place, e.id, s.Node);
            }
            foreach (var q in Open) Invite(want, q.Giver, here, q.Id, q.StartNode);
            foreach (var l in world.Layouts)
            {
                foreach (var p in l.Staged)
                    if (Holds(p.When)) want[$"prop|{p.Id}|{p.Pos}"] = () => Stage(p);
                foreach (var lamp in l.Kindled)
                    if (Holds(lamp.When)) want[$"lamp|{lamp.Pos}"] = () => Kindle(new Lamp { Pos = lamp.Pos, Color = lamp.Color, Range = lamp.Range, Kind = lamp.Kind });
            }
            if (here == Places.City)
                foreach (var l in world.Layouts)
                    foreach (var s in l.Spots)
                    {
                        var name = OpenWorld.NameOf(s);
                        var key = WorldSave.Key(here, name);
                        if (s.Kind != "item" || claimed.Contains(name) || Save.picked.Contains(key)) continue;
                        want["petal|" + name] = () => Put(new Pickup(world, "petal_glass", s.Pos, () =>
                        {
                            WorldSave.Mark(Save.picked, key);
                            Stock();
                            return "";
                        }));
                    }

            foreach (var key in placed.Keys.Where(k => !want.ContainsKey(k)).ToList())
            {
                placed[key]?.Invoke();
                placed.Remove(key);
            }
            foreach (var w in want)
                if (!placed.ContainsKey(w.Key)) placed[w.Key] = w.Value();          // 找不到地方的（null）也记下，免得每次都报
        }

        static void Clear(Dictionary<string, Action> placed)
        {
            foreach (var away in placed.Values) away?.Invoke();
            placed.Clear();
        }

        // 剧情里的摆设，返回怎么收走。自带的灯一起点上，漂在水上的跟着它走。
        Action Stage(PropPlace p)
        {
            var made = PropObject.Make(p.Id, world.Root, world.Root.InverseTransformPoint(p.Pos), p.Yaw, p.Scale, true);
            if (made == null) return null;
            var lamps = PropPool.Lit(p, made.Def);
            var off = Array.ConvertAll(lamps, Kindle);
            var trail = new List<PropObject>();
            if (p.Way != null && p.Trail != "")
            {
                var root = world.Root;
                made.Root.gameObject.AddComponent<Flee>().Go(world, p, lamps, made.Def.Size.x, (at, yaw) =>
                {
                    if (PropObject.Make(p.Trail, root, root.InverseTransformPoint(at), yaw) is PropObject print) trail.Add(print);
                });
            }
            else if (p.Way != null) made.Root.gameObject.AddComponent<Adrift>().Go(p, lamps);
            if (p.Blink != Vector2.zero) made.Root.gameObject.AddComponent<Blink>().Go(p.Blink);
            return () =>
            {
                foreach (var dark in off) dark();
                foreach (var print in trail) print.Dispose();
                made.Dispose();
            };
        }

        // 点一盏灯，返回怎么熄。
        Action Kindle(Lamp lamp)
        {
            var w = world;
            lamp.Color = WorldLamps.Tuned(lamp);
            w.Sky.Lamps.Hang(lamp);
            if (w.Place.Id == Places.City) hung.Add(lamp);
            return () =>
            {
                hung.Remove(lamp);
                w.Sky?.Lamps?.Remove(lamp);
            };
        }

        // 登记一样，返回怎么收走。
        Action Put(Interactable it)
        {
            var w = world;
            w.Add(it);
            if (it is Pickup p) lying.Add(p);
            return () =>
            {
                w.Remove(it);
                if (!(it is Pickup gone)) return;
                lying.Remove(gone);
                gone.Dispose();
            };
        }

        // 讨伐的目标在 Spot 等着；打倒了的由它自己倒下去。
        Action Prowl(QuestStep s, string quest)
        {
            var at = Spotted(s.Spot, quest);
            var foe = at != null ? Encounters.Find(s.Target == Encounters.Any ? "popup" : s.Target) : null;
            if (foe == null) return null;
            var noise = MazeEnemies.On(world);
            var it = noise.Add(new EnemyPlan
            {
                // 打倒的种类由 Encounters 报，一群的 id 由 MazeEnemies 报；两边不能报同一个。
                Id = Encounters.IsKind(s.Target) || s.Target == Encounters.Any ? $"{quest}/{s.Id}" : s.Target,
                Kind = foe.Lead, Level = foe.Level, Def = foe.Def, Route = new[] { at.Pos }, Yaw = at.Yaw,
                Habit = foe.Boss ? EnemyHabit.Boss : foe.Lead == "phish_lure" ? EnemyHabit.Disguise : EnemyHabit.Patrol, Ask = foe.Boss ? "动手" : null,
            });
            return () => { if (it != null && it.Alive) noise.Remove(it); };
        }

        // name 是地点、而那里的互动自己不会来问 NodeFor 时，补一个。
        void Invite(Dictionary<string, Func<Action>> want, string name, string place, string quest, string node)
        {
            if (string.IsNullOrEmpty(name) || IsPerson(name) || Places.Find(name) != null || PlaceOf(name, place) != world.Place.Id) return;
            want[$"{quest}|{node}"] = () =>
            {
                var spot = Spotted(name, quest);
                return spot == null || spot.Kind is "look" or "phone" or "shop" or "stall" or "board" ? null : Put(new QuestSpot(spot.Pos, "查看", spot.Name, node, null));
            };
        }

        Spot Spotted(string name, string quest)
        {
            var spot = world.FindSpot(name);
            if (spot == null) Debug.LogError($"委托 {quest}：{world.Place.Name}里没有「{name}」这个地点{(Content.Spots.TryGetValue(name, out var what) ? $"（{what}）" : "")}");
            return spot;
        }
    }

    // ---------------------------------------------------------------- 世界里的几样东西

    // 地上能捡的：浮着慢慢转，小东西放大一些，底下一束光，远处也看得见。模型走近了才造，由 Quests 隔一会儿叫 Watch。
    sealed class Pickup : Interactable
    {
        const float Least = 0.34f, Most = 6f;      // 最长的一边至少这么长，最多放大这么多倍
        const float Seen = 60f, Unseen = 74f;      // 多近了造出来，多远了收掉

        static Material gleam;

        public readonly string Place;
        readonly OpenWorld world;
        readonly Transform under;
        readonly ItemDef item;
        readonly Func<string> taken;
        Transform root;
        PropObject model;
        bool broken;

        // taken 在进了背包以后叫，返回提示里跟在名字后面的话（"3/12"）。
        public Pickup(OpenWorld world, string item, Vector3 at, Func<string> taken)
        {
            this.world = world;
            this.taken = taken;
            this.item = Items.Find(item);
            Place = world.Place.Id;
            under = world.Root;
            At = at;
            Radius = 1.9f;
            Verb = "拾取";
            Label = this.item?.Name ?? "";
            Priority = 2;
        }

        public override bool Available => item != null;
        public override Vector3 Prompt => At + Vector3.up * 0.7f;

        public void Watch(Vector3 hero)
        {
            var far = (At - hero).sqrMagnitude;
            if (root == null && !broken && item != null && far < Seen * Seen) Draw().Forget();
            else if (root != null && far > Unseen * Unseen) Dispose();
        }

        async Awaitable Draw()
        {
            var node = root = new GameObject("Pickup " + item.Id).transform;
            node.SetParent(under, false);
            node.position = At;
            Shine(node);
            var size = Catalog.Find(item.Id)?.Size ?? Vector3.one;
            var grow = Mathf.Clamp(Least / Mathf.Max(0.01f, size.x, size.y, size.z), 1f, Most);
            var made = await PropObject.MakeAsync(item.Id, node, Vector3.zero, 0f, grow);
            if (made == null)
            {
                broken |= node != null;     // 没有这个模型：报过一次了，光还在，照样能捡
                return;
            }
            if (root != node)
            {
                made.Dispose();
                return;
            }
            model = made;
            made.Root.gameObject.AddComponent<Afloat>();
        }

        void Shine(Transform node)
        {
            if (gleam == null) gleam = MazeShapes.Light(2f, new Color(1f, 0.82f, 0.3f, 0.55f));
            MazeShapes.Expose(world);
            gleam.SetFloat("_Glow", MazeShapes.Glow);
            var t = new GameObject("Gleam").transform;
            t.SetParent(node, false);
            t.localScale = new Vector3(0.16f, 1.5f, 0.16f);
            t.gameObject.AddComponent<MeshFilter>().sharedMesh = MazeShapes.Beam;
            var r = t.gameObject.AddComponent<MeshRenderer>();
            r.sharedMaterial = gleam;
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            r.receiveShadows = false;
        }

        public override async Awaitable Use(IWorld to)
        {
            world.Hero.Figure.Play("pickup", item.Id);
            await Anim.Wait(Motions.Hit("pickup"));             // 抓住了，地上的才没有
            if (world.Gone) return;
            world.Remove(this);
            Dispose();
            var game = world.Game;
            game.State.AddItem(item.Id, 1);
            var more = taken();
            if (more != "") game.Notice($"{item.Name}　{more}");      // 拿到了什么，世界的界面自己会报
            world.Report(new WorldEvent(Happen.Got, item.Id));
        }

        public void Dispose()
        {
            model?.Dispose();
            model = null;
            if (root != null) UnityEngine.Object.Destroy(root.gameObject);
            root = null;
        }
    }

    // 离地一点，上下浮，慢慢转。
    sealed class Afloat : MonoBehaviour
    {
        Vector3 rest;
        float phase;

        void Start()
        {
            rest = transform.localPosition;
            var at = transform.position;
            phase = Mathf.Repeat(at.x * 1.7f + at.z * 2.3f, Mathf.PI * 2f);
        }

        void Update()
        {
            var t = Time.unscaledTime;
            transform.localPosition = rest + Vector3.up * (0.22f + Mathf.Sin(t * 1.9f + phase) * 0.06f);
            transform.localRotation = Quaternion.Euler(0f, t * 48f + phase * 57f, 0f);
        }
    }

    // 顺着水漂：从摆着的地方往下游走，到头了小下去，又从上游来；自己的灯跟着走。摆在线的哪一侧，就一直在那一侧。
    sealed class Adrift : MonoBehaviour
    {
        const float Ease = 1.5f;        // 两头各这么长一段里长大、小下去

        PropPlace place;
        Lamp[] lamps;
        Vector3[] rest;                 // 灯相对这样东西
        float[] upto;                   // 走到每个点有多远
        float[] reach;                  // 每盏灯照多远
        float born, from, whole, phase;
        Vector3 aside;

        public void Go(PropPlace p, Lamp[] lit)
        {
            (place, lamps) = (p, lit);
            born = Time.time;
            rest = Array.ConvertAll(lit, l => l.Pos - p.Pos);
            reach = Array.ConvertAll(lit, l => l.Range);
            upto = new float[p.Way.Length];
            var near = float.MaxValue;
            for (var i = 1; i < p.Way.Length; i++)
            {
                var (a, b) = (p.Way[i - 1], p.Way[i]);
                upto[i] = upto[i - 1] + Vector3.Distance(a, b);
                var t = Mathf.Clamp01(Vector3.Dot(p.Pos - a, b - a) / Mathf.Max((b - a).sqrMagnitude, 1e-4f));
                var foot = Vector3.Lerp(a, b, t);
                var far = (p.Pos - foot).sqrMagnitude;
                if (far >= near) continue;
                (near, aside, from) = (far, p.Pos - foot, Mathf.Lerp(upto[i - 1], upto[i], t));
            }
            whole = upto[upto.Length - 1];
            phase = Mathf.Repeat(p.Pos.x * 1.7f + p.Pos.z * 2.3f, Mathf.PI * 2f);
            Update();
        }

        void Update()
        {
            var t = Time.time - born;
            var gone = from + t * place.Pace;
            gone = place.Once ? Mathf.Min(gone, whole) : Mathf.Repeat(gone, whole);
            var i = 1;
            while (i < upto.Length - 1 && upto[i] < gone) i++;
            var at = Vector3.Lerp(place.Way[i - 1], place.Way[i], Mathf.InverseLerp(upto[i - 1], upto[i], gone)) + aside;
            // 刚放下的那一刻就在放下的地方，慢慢才左右漂开。
            var loose = 0.18f * Mathf.Clamp01(t / 6f);
            at += new Vector3(Mathf.Sin(t * 0.31f) * loose, Mathf.Sin(t * 1.3f + phase) * 0.012f, Mathf.Sin(t * 0.27f) * loose);
            var size = Mathf.SmoothStep(0f, 1f, Mathf.Min(place.Once ? whole : gone, whole - gone) / Ease);
            transform.SetPositionAndRotation(at, Quaternion.Euler(0f, place.Yaw + t * 5f, 0f));
            transform.localScale = Vector3.one * Mathf.Max(place.Scale * size, 0.001f);
            for (var k = 0; k < lamps.Length; k++) (lamps[k].Pos, lamps[k].Range) = (at + rest[k], reach[k] * size);
        }
    }

    // 一颠一颠地跑掉：原地转半圈，正面一直冲着后头，顺着线倒退着跑，到头就没了；隔几步留一个印子。
    // 不是当着人的面跑的（读档、从别处回来），那就早跑远了，只剩印子。
    sealed class Flee : MonoBehaviour
    {
        const float Turn = 0.9f, Ramp = 0.6f;       // 转身、起步各要几秒
        const float Step = 0.27f, Tip = 8f;         // 一步几秒、往两边歪几度
        const float Stride = 1.2f;                  // 隔几米一个印子

        OpenWorld world;
        PropPlace place;
        Lamp[] lamps;
        Vector3[] rest;                             // 灯在它身上的位置
        float[] upto;                               // 走到每个点有多远
        Action<Vector3, float> print;
        float born, half, marked;
        int steps;
        bool gone;

        float Whole => upto[upto.Length - 1];

        public void Go(OpenWorld w, PropPlace p, Lamp[] lit, float width, Action<Vector3, float> mark)
        {
            (world, place, lamps, print, half) = (w, p, lit, mark, width * p.Scale * 0.5f);
            born = Time.time;
            var back = Quaternion.Euler(0f, -p.Yaw, 0f);
            rest = Array.ConvertAll(lit, l => back * (l.Pos - p.Pos));
            upto = new float[p.Way.Length];
            for (var i = 1; i < upto.Length; i++) upto[i] = upto[i - 1] + Vector3.Distance(p.Way[i - 1], p.Way[i]);
            foreach (var c in GetComponentsInChildren<Collider>()) c.enabled = false;
            if (w.Talking) Update();
            else End();
        }

        Vector3 At(float along)
        {
            along = Mathf.Clamp(along, 0f, Whole);
            var i = 1;
            while (i < upto.Length - 1 && upto[i] < along) i++;
            return Vector3.Lerp(place.Way[i - 1], place.Way[i], Mathf.InverseLerp(upto[i - 1], upto[i], along));
        }

        float Heading(float along)
        {
            var way = At(along + 0.5f) - At(along - 0.5f);
            return Mathf.Atan2(way.x, way.z) * Mathf.Rad2Deg;
        }

        void Mark(float along)
        {
            for (; marked <= along; marked += Stride) print(At(marked), Heading(marked));
        }

        void Update()
        {
            if (gone) return;
            var t = Time.time - born;
            var run = Mathf.Max(0f, t - Turn);
            var along = place.Pace * (run < Ramp ? run * run / (2f * Ramp) : run - Ramp * 0.5f);
            if (along >= Whole)
            {
                End();
                return;
            }
            Mark(along);
            var beat = t / Step;
            if (beat >= steps + 1)
            {
                steps = (int)beat;
                world.Sound.Clank(Vector3.Distance(world.Hero.Position, transform.position));
            }
            var tip = Mathf.Sin(beat * Mathf.PI) * Tip;
            var yaw = place.Yaw + Mathf.DeltaAngle(place.Yaw, Heading(along) + 180f) * Mathf.SmoothStep(0f, 1f, t / Turn);
            var turn = Quaternion.Euler(0f, yaw, 0f) * Quaternion.Euler(0f, 0f, tip);
            var at = At(along) + Vector3.up * (Mathf.Abs(Mathf.Sin(tip * Mathf.Deg2Rad)) * half);    // 歪过去的那一边总有脚踩着地
            transform.SetPositionAndRotation(at, turn);
            for (var k = 0; k < lamps.Length; k++) lamps[k].Pos = at + turn * rest[k];
        }

        void End()
        {
            gone = true;
            Mark(Whole);
            foreach (var r in GetComponentsInChildren<Renderer>()) r.enabled = false;
            foreach (var l in lamps) l.Range = 0f;
        }
    }

    // 一会儿露出来，一会儿藏起来。
    sealed class Blink : MonoBehaviour
    {
        Vector2 span;
        Renderer[] parts;

        public void Go(Vector2 seconds) => (span, parts) = (seconds, GetComponentsInChildren<Renderer>());

        void Update()
        {
            var show = Mathf.Repeat(Time.time, span.x + span.y) < span.x;
            foreach (var r in parts) r.enabled = show;
        }
    }

    // 任务期间临时能碰的一点：放一段对话，或者做一件事。
    sealed class QuestSpot : Interactable
    {
        readonly string node;
        readonly Action then;

        public QuestSpot(Vector3 at, string verb, string label, string node, Action then)
        {
            this.node = node;
            this.then = then;
            At = at;
            Radius = 2.3f;
            Verb = verb;
            Label = label;
            Priority = 2;
        }

        public override async Awaitable Use(IWorld world)
        {
            if (node != null) await world.Talk(node, this);
            then?.Invoke();
        }
    }

    // 委托板。
    public sealed class NoticeBoard : Interactable
    {
        readonly Spot spot;

        public NoticeBoard(Spot spot)
        {
            this.spot = spot;
            At = spot.Pos;
            Radius = 2.2f;
            Label = spot.Name != "" ? spot.Name : "委托板";
        }

        // 贴小委托的板就这六块。布局里 kind=board 的还有站内地图、教室的黑板，那些只能看一看。
        public static bool Posts(PlaceDef place, Spot spot) =>
            place.Kind == PlaceKind.City && OpenWorld.NameOf(spot) is "campus_main:board_east" or "campus_main:board_west" or "sakura:board_pocket" or "shopping:plaza_board" or "oldtown:notice" or "residential:board";

        public override Vector3 Prompt => At + Vector3.up * 1.5f;

        public override async Awaitable Use(IWorld world)
        {
            var w = (OpenWorld)world;
            var node = w.NodeFor?.Invoke(OpenWorld.NameOf(spot));
            if (node != null)
            {
                await world.Talk(node, this);
                return;
            }
            if (Quests.BoardOpener == null)
            {
                Debug.LogError("委托板：没有接上界面（Quests.BoardOpener）");
                return;
            }
            Quests.BoardOpener();
            while (!w.Gone && w.Game.ModalOpen) await Awaitable.NextFrameAsync();
        }
    }

    // 神社后山的第零基站：做完那条支线以后，从这里进回收站。
    sealed class Relay : Interactable
    {
        public const string Maze = "maze_recycle", Gate = "shrine:relay";
        const string Opens = "station_zero";

        public Relay(Spot spot)
        {
            At = spot.Pos;
            Radius = 2.6f;
            Verb = "进入";
            Label = Places.Find(Maze).Name;
            Priority = 1;
        }

        public override bool Available => Quests.Of(GameRoot.Instance).Done(Opens);

        public override Awaitable Use(IWorld world) => world.Go(Maze, "");
    }
}
