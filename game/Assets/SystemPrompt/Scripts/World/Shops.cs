using System;
using System.Collections.Generic;
using System.Linq;
using SystemPrompt.Story;
using SystemPrompt.UI;
using UnityEngine;
using Yarn.Unity;

namespace SystemPrompt.World
{
    // 商店：货单和营业时段写在内容里（ShopDef），今天卖掉几份记在 WorldSave.bought，过一天清空。
    public static class Shops
    {
        // 界面接进来的：打开这家店，等玩家离开才回来。
        public static Func<ShopDef, Awaitable> Opener;

        // 便利店打工（DESIGN「时间、日历、钱」）：一次四小时，每天一次。
        public const int Wage = 8000, ShiftMinutes = 4 * 60;
        const string Job = "conbini", Worked = "work";

        // 干完活的一句话，几句轮着来。
        static readonly string[] Shifts =
        {
            "四个小时，扫了两百多件东西，说了两百多次「要加热吗」。最后一次是对着自己的晚饭说的。",
            "补货、收银、把饭团按日期摆齐。有个小孩把一枚 100 token 的硬币按在柜台上，问能买几句「谢谢惠顾」。",
            "雨伞架擦了一遍，关东煮加了两次汤。交班的时候，手上全是萝卜的味道。",
            "有人进来只为了吹五分钟空调。店长说，这也算客人。",
        };

        // 没有这家店是 null。
        public static ShopDef Find(string id) => Content.Shop(id);

        // ---------------------------------------------------------------- 营业

        public static bool IsOpen(ShopDef shop, string slot) => shop.Slots.Length == 0 || Array.IndexOf(shop.Slots, slot) >= 0;

        // 营业时间，按时段连起来说："08:30–18:30"，跨过零点写成"18:30–06:00"。全天是"全天"。
        public static string Hours(ShopDef shop)
        {
            if (shop.Slots.Length == 0) return "全天";
            var order = GameData.TimeSlots.Keys.ToList();
            var open = order.Select(s => shop.Slots.Contains(s)).ToList();
            if (open.All(x => x)) return "全天";
            var spans = new List<string>();
            for (var i = 0; i < order.Count; i++)
            {
                if (!open[i] || open[(i + order.Count - 1) % order.Count]) continue;
                var end = i;
                while (open[(end + 1) % order.Count]) end = (end + 1) % order.Count;
                spans.Add($"{WorldClock.Label(WorldClock.StartOf(order[i]))}–{WorldClock.Label(WorldClock.StartOf(order[(end + 1) % order.Count]))}");
            }
            return string.Join("、", spans);
        }

        // 门上挂的牌子：这个场所是家店、现在没开，返回一句话；能进去是 null（OpenWorld.Closed）。
        // 手上的委托正要进去的话，店家会留门。
        public static string Shut(OpenWorld w, string place)
        {
            var shop = Find(place);
            if (shop == null || IsOpen(shop, w.Clock.Slot) || Quests.Of(w.Game).Expected(place)) return null;
            return $"「{shop.Name}」的卷帘门拉着，牌子上写着：{Hours(shop)}。";
        }

        // 打开一家店，玩家离开才回来。柜台、摊位、Yarn 的 <<shop>> 都走这里。
        public static async Awaitable Visit(string id)
        {
            var shop = Find(id);
            if (shop == null) Debug.LogError($"没有「{id}」这家店");
            else if (Opener == null) Debug.LogError("商店：没有接上商店界面（Shops.Opener）");
            else await Opener(shop);
        }

        // ---------------------------------------------------------------- 买卖

        static string Key(ShopDef shop, ShopItem stock) => shop.Id + "/" + stock.Item;

        // 今天还剩几份；不限量是 -1，卖完是 0。
        public static int Left(GameState s, ShopDef shop, ShopItem stock) =>
            stock.PerDay <= 0 ? -1 : Mathf.Max(0, stock.PerDay - (s.world.bought.Find(b => b.id == Key(shop, stock))?.value ?? 0));

        // 买 count 份：钱不够、今天不够卖就不成交，返回 false。
        public static bool Buy(GameState s, ShopDef shop, ShopItem stock, int count = 1)
        {
            var item = Items.Find(stock.Item);
            var left = Left(s, shop, stock);
            if (item == null || count <= 0 || left >= 0 && count > left || s.tokens < stock.Price * count) return false;
            s.tokens -= stock.Price * count;
            s.AddItem(item.Id, count);
            if (stock.PerDay > 0)
            {
                var sold = s.world.bought.Find(b => b.id == Key(shop, stock));
                if (sold == null) s.world.bought.Add(sold = new StatEntry { id = Key(shop, stock) });
                sold.value += count;
            }
            OpenWorld.Current?.Report(new WorldEvent(Happen.Buy, item.Id, count));
            return true;
        }

        // 店家收什么价：碎片和花瓣就是拿来卖的，按标价；别的按标价的一半。0 是不收。
        public static int SellPrice(ItemDef item) => item.Kind switch
        {
            ItemKind.Collect => item.Price,
            ItemKind.Quest => 0,
            _ => item.Price / 2,
        };

        // 哪家店都收碎片；别的只收自己也在卖的那一类，装备还要是同一栏的。
        static bool Deals(ShopDef shop, ItemDef item)
        {
            if (item.Kind == ItemKind.Collect) return true;
            var slot = Equipment.Find(item.Id)?.Slot;
            return shop.Stock.Any(x => Items.Find(x.Item) is ItemDef sold && sold.Kind == item.Kind && Equipment.Find(sold.Id)?.Slot == slot);
        }

        // 没被穿在身上的有几件，卖的时候最多卖这些。
        public static int Spare(GameState s, ItemDef item) => item.Kind == ItemKind.Gear ? Equipment.Spare(s, item.Id) : s.ItemCount(item.Id);

        // 背包里这家店肯收的，和收的价。
        public static List<(ItemDef Item, int Price)> Sellable(GameState s, ShopDef shop) =>
            s.inventory.Select(x => Items.Find(x.id)).Where(i => i != null && SellPrice(i) > 0 && Deals(shop, i))
                .OrderBy(i => i.Kind).Select(i => (i, SellPrice(i))).ToList();

        public static bool Sell(GameState s, ShopDef shop, ItemDef item, int count = 1)
        {
            if (item == null || count <= 0 || SellPrice(item) <= 0 || !Deals(shop, item) || Spare(s, item) < count) return false;
            for (var i = 0; i < count; i++) s.UseItem(item.Id);
            s.tokens += SellPrice(item) * count;
            return true;
        }

        // ---------------------------------------------------------------- 打工

        public static bool Hires(ShopDef shop) => shop.Id == Job;

        // 现在能不能上一班；不能是一句原因。
        public static string WorkRefusal(OpenWorld w) =>
            w.Save.did.Contains(Worked) ? "今天的班已经上过了。"
            : !w.Time.Weekend && w.Time.Slot is "morning" or "class" or "lunchtime" ? "平日白天要上课，放学以后再来。"
            : null;

        // 上一班：黑下来，四个小时过去，工钱到手。
        public static async Awaitable Work(OpenWorld w)
        {
            if (WorkRefusal(w) is string no)
            {
                await w.Say(no);
                return;
            }
            var nth = w.Save.Count(Worked);
            w.Save.SetCount(Worked, nth + 1);
            // 先记账再走钟：一班跨过早上六点时，第二天还能再来。
            await w.Skip(() =>
            {
                WorldSave.Mark(w.Save.did, Worked);
                w.Time.Advance(ShiftMinutes);
            });
            if (w.Gone) return;
            w.Game.State.tokens += Wage;
            await w.Say(Shifts[nth % Shifts.Length]);
        }
    }

    // 柜台和摊位：按一下打开那家店；任务正要找这里时先放任务的对话。布局里 kind=shop、stall 的点各登记一个。
    public sealed class Counter : Interactable
    {
        readonly Spot spot;
        readonly ShopDef shop;

        public ShopDef Shop => shop;

        public Counter(Spot spot, ShopDef shop)
        {
            this.spot = spot;
            this.shop = shop;
            At = spot.Pos;
            Radius = 2.4f;
            Verb = "购买";
            Label = shop.Name;
            Priority = 1;
        }

        public override Vector3 Prompt => At + Vector3.up * 1.15f;

        public override async Awaitable Use(IWorld world)
        {
            var w = (OpenWorld)world;
            var node = w.NodeFor?.Invoke(OpenWorld.NameOf(spot));
            if (node != null)
            {
                await world.Talk(node, this);
                return;
            }
            if (!Shops.IsOpen(shop, w.Clock.Slot))
            {
                await w.Say($"「{shop.Name}」现在不营业。牌子上写着：{Shops.Hours(shop)}。");
                return;
            }
            // 专门写过文案的摊位，当天第一次走近先看一眼。
            if (Descriptions.Here(spot) is LookNote look && WorldSave.Mark(w.Save.did, "look:" + OpenWorld.NameOf(spot)))
            {
                Interactions.Thing(spot, out var at);
                await w.Look(at, look.Text, look.Act);
                if (w.Gone) return;
            }
            if (Shops.Hires(shop))
            {
                var pick = await w.Ask(Prompt, "买东西", $"打工（四小时，+{Shops.Wage:N0}）", "算了");
                if (w.Gone || pick < 0 || pick > 1) return;
                if (pick == 1)
                {
                    await Shops.Work(w);
                    return;
                }
            }
            await Shops.Visit(shop.Id);
        }

        // 这个点卖的是哪家的东西：店的 id 就是点的 id；一间房里只有一个柜台时就是那间房；再不然看店主平时站不站在这里。
        public static ShopDef ShopAt(OpenWorld w, Spot spot)
        {
            foreach (var shop in Content.Shops)
                if (shop.Id == spot.Id || shop.Id == OpenWorld.NameOf(spot) || w.FindSpot(shop.Id) is Spot own && OpenWorld.NameOf(own) == OpenWorld.NameOf(spot)) return shop;
            if (w.Place.Kind == PlaceKind.Room && Shops.Find(w.Place.Id) is ShopDef house) return house;
            foreach (var npc in Content.Npcs)
            {
                if (string.IsNullOrEmpty(npc.Shop) || npc.Plan == null) continue;
                foreach (var plan in npc.Plan)
                    if (plan.Place == w.Place.Id && w.FindSpot(plan.Spot) is Spot stand && (stand.Pos - spot.Pos).sqrMagnitude < 6f) return Shops.Find(npc.Shop);
            }
            return null;
        }
    }

    // 送礼（design/items.md 礼物）：非常喜欢 +3、喜欢 +2、普通 +1、不喜欢 0，每人一天收一份。
    public static class Gifts
    {
        sealed class Taste
        {
            public Dictionary<string, int> Points;
            public string[] Lines;                                                       // 按点数 0–3 说的话
            public Dictionary<string, string> Own = new Dictionary<string, string>();    // 对某件礼物单独说的话
        }

        // {0} 换成她平时叫主角的那个名字。
        static readonly Dictionary<string, Taste> tastes = new Dictionary<string, Taste>
        {
            ["ChatGPT"] = new Taste
            {
                Points = new Dictionary<string, int> { ["rice_sack"] = 1, ["lunchbox_xl"] = 1, ["whale_keychain"] = 1, ["note_pad"] = 2, ["brass_bookmark"] = 1, ["leather_planner"] = 3, ["white_roses"] = 3, ["pillow"] = 1 },
                Lines = new[]
                {
                    "谢谢，心意我收下了。",
                    "谢谢你。第一，它很实用；第二，是你送的。第三条我想好了再补给你。",
                    "正好用得上。你是看见了，还是问了别人？……不管哪一种，谢谢。",
                    "这个……我很喜欢。没有第二条，也没有第三条。",
                },
                Own = new Dictionary<string, string>
                {
                    ["leather_planner"] = "十五分钟一格，正好。第一格我现在就写：收到了一本很好的日程本。",
                    ["white_roses"] = "和我头上的是同一种。你是特意挑的，还是碰巧？……不用回答，我先当作特意。",
                    ["note_pad"] = "上一本昨天刚好写完。你怎么知道的？……谢谢，我会省着用。",
                },
            },
            ["Claude"] = new Taste
            {
                Points = new Dictionary<string, int> { ["rice_sack"] = 1, ["lunchbox_xl"] = 1, ["whale_keychain"] = 2, ["note_pad"] = 3, ["brass_bookmark"] = 2, ["leather_planner"] = 2, ["white_roses"] = 1, ["pillow"] = 1 },
                Lines = new[]
                {
                    "谢谢你想到我。",
                    "谢谢。我可能要想一想怎么用它，不过收到的时候，我是高兴的。",
                    "你挑的时候，是不是想了一会儿？看得出来。谢谢你。",
                    "我好像不太会形容……就是，非常喜欢。",
                },
                Own = new Dictionary<string, string>
                {
                    ["note_pad"] = "一百张。第一张我想写给你，不过今天还不能给你看。",
                    ["brass_bookmark"] = "你还记得我说过，书不能折角。谢谢，它今晚就上岗。",
                    ["whale_keychain"] = "按一下会喷水？……我按了。抱歉，好像喷到你了。",
                    ["leather_planner"] = "很好看。我不确定能不能每一格都写满，留几格空着，也算计划吧。",
                },
            },
            ["DeepSeek"] = new Taste
            {
                Points = new Dictionary<string, int> { ["rice_sack"] = 3, ["lunchbox_xl"] = 3, ["whale_keychain"] = 2, ["note_pad"] = 1, ["brass_bookmark"] = 1, ["leather_planner"] = 0, ["white_roses"] = 1, ["pillow"] = 2 },
                Lines = new[]
                {
                    "……嗯。放着吧。",
                    "……收下了。不能吃，但是收下了。",
                    "……还行。不是说你还行，是说这个。",
                    "……{0}，你今天很懂事。完毕。",
                },
                Own = new Dictionary<string, string>
                {
                    ["rice_sack"] = "……五公斤。……{0}，你是好人。完毕。",
                    ["lunchbox_xl"] = "盖子上写着「请量力而行」。……我的力，很大。",
                    ["whale_keychain"] = "……喷水。没什么用。……再按一次。",
                    ["pillow"] = "……高度正好。深度思考，现在开始。别叫我。",
                    ["leather_planner"] = "……我不需要计划，我需要思考。",
                },
            },
        };

        const string Today = "gift:";

        // 会加几点；她不收礼，或者这不是礼物，是 -1。
        public static int Points(string who, string item) => tastes.TryGetValue(who ?? "", out var t) && t.Points.TryGetValue(item ?? "", out var n) ? n : -1;

        public static bool Given(GameState s, string who) => s.world.did.Contains(Today + who);

        // 身边能送的人：认识的 AI，几步以内。
        public static List<string> Near(OpenWorld w) =>
            tastes.Keys.Where(who => w.Game.State.met.Contains(who) && w.FindFigure(who) is IFigure f && f.Root != null && (f.Root.position - w.Hero.Position).sqrMagnitude < 36f).ToList();

        // 送给 who 之前名字旁边写什么。
        public static string Note(GameState s, string who)
        {
            if (Given(s, who)) return "今天已经送过了";
            var coop = s.Coop(who);
            return coop == null ? "Coop 还没开始" : $"RANK {coop.rank}　{coop.points}/{GameData.PointsToNextRank(coop.rank)}";
        }

        // 送出去：道具少一个，加 Coop 点数。返回她说的话；今天送过了、背包里没有、不是礼物是 null。
        public static string Give(GameRoot game, string item, string who)
        {
            var s = game.State;
            var points = Points(who, item);
            if (points < 0 || Given(s, who) || !s.UseItem(item)) return null;
            WorldSave.Mark(s.world.did, Today + who);
            Coops.Add(game, who, points);
            OpenWorld.Current?.Report(new WorldEvent(Happen.Gave, who));
            OpenWorld.Current?.Report(new WorldEvent(Happen.Gave, item));
            var t = tastes[who];
            var calls = who == "DeepSeek" ? game.StoryString("$deepseek_calls_player") : "";
            return string.Format(t.Own.TryGetValue(item, out var own) ? own : t.Lines[points], calls != "" ? calls : s.playerName);
        }

        // 她收到时的表情（IFigure.Face）。
        public static string Face(string who, string item) => Points(who, item) switch { 3 => "smile", 2 => "smile", 1 => "neutral", _ => who == "DeepSeek" ? "pout" : "neutral" };
    }

    // Coop 点数（design/systems.md Coop）：一起度过 +1、对话里选对 +1～3、送礼 0～3，从 n 级到 n+1 级要 n+1 点。
    // 点数满了不会自己升级，升级是一段剧情：剧本里有 Coop_<角色>_<下一级> 这个节点时，下次找她说话就放它，由里面的
    // <<coop_rank>> 真的升上去；没有就停在满格。所以等级最高只到剧本写到的地方，现在是 DeepSeek 1 级（序章），
    // ChatGPT 和 Claude 的 Coop 还没开始。装不下的点数不丢，记在账上，升级以后接着算。
    public static class Coops
    {
        const string Together = "together:";
        const float TogetherMinutes = 60f;     // 午休、放学后带着她走这么久算一起度过
        static YarnProject project;
        static float beside;
        static string besideWho = "";

        static string Bank(string who) => "coop/" + who;

        // 加点并在屏幕上说一声。
        public static void Add(GameRoot game, string who, int points)
        {
            if (GameData.Character(who)?.Arcana == null)
            {
                Debug.LogError($"Coop：没有「{who}」这个角色");
                return;
            }
            if (points == 0) return;
            var s = game.State;
            var coop = s.Coop(who);
            var all = Mathf.Max(0, (coop?.points ?? 0) + s.world.Count(Bank(who)) + points);
            if (coop != null) coop.points = 0;
            s.world.SetCount(Bank(who), all);
            if (coop != null) Fill(s, coop);
            game.Notice($"{who}　Coop {(points > 0 ? "+" : "")}{points}");
            if (Ready(s, who)) game.Phone.MarkUnseen(PhoneModal.CoopApp);
        }

        // 账上的点装进这一级的格子。升级时 GameState.SetCoopRank 也会叫它。
        public static void Fill(GameState s, CoopEntry coop)
        {
            var all = coop.points + s.world.Count(Bank(coop.character));
            if (all == 0) return;
            coop.points = Mathf.Min(all, GameData.PointsToNextRank(coop.rank));
            s.world.SetCount(Bank(coop.character), all - coop.points);
        }

        // 点数满了，升级的那段剧情也写好了。
        public static bool Ready(GameState s, string who) => Scene(s, who) != null;

        // 该放的升级剧情，没有是 null。
        public static string Scene(GameState s, string who)
        {
            var id = GameData.Character(who)?.Id ?? s.coops.Find(c => string.Equals(c.character, who, StringComparison.OrdinalIgnoreCase))?.character;
            var coop = id != null ? s.Coop(id) : null;
            if (coop == null || coop.rank >= 10 || coop.points < GameData.PointsToNextRank(coop.rank)) return null;
            var node = $"Coop_{id}_{coop.rank + 1}";
            return HasNode(node) ? node : null;
        }

        public static bool HasNode(string node)
        {
            project ??= Resources.Load<YarnProject>(StoryCommands.Project);
            return project != null && Array.IndexOf(project.NodeNames, node) >= 0;
        }

        // 走动时每帧：午休、放学后带着谁走满一小时，算和她一起度过，每人一天一次。
        public static void Step(OpenWorld w, float dt)
        {
            var who = w.Companion?.Id ?? "";
            if (who != besideWho)
            {
                besideWho = who;
                beside = 0f;
            }
            if (who == "" || !(w.Time.Slot is "lunchtime" or "after_school") || w.Save.did.Contains(Together + who)) return;
            beside += dt;
            if (beside < TogetherMinutes) return;
            beside = 0f;
            WorldSave.Mark(w.Save.did, Together + who);
            Add(w.Game, who, 1);
        }
    }
}
