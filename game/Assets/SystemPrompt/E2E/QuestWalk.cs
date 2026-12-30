#if UNITY_EDITOR || SP_E2E
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using SystemPrompt.Battle;
using SystemPrompt.Story;
using SystemPrompt.UI;
using SystemPrompt.World;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace SystemPrompt.E2E
{
    // QuestLab 的后一半：旧的缓存海、商店送礼打工、存读档、限时，还有把写好的委托一条一条做完。
    public sealed partial class QuestLab
    {
        // 去图书馆钟楼那边问失物的四个人，按清单上的先后。
        static readonly string[] Losers = { "band_bass", "gardener", "astro", "reporter" };
        static readonly string[] DaySlots = { "morning", "class", "lunchtime", "after_school", "evening", "late_night" };

        // ------------------------------------------------------------------ 旧的缓存海

        // 大世界开始以后，旧的缓存海也按新规则打：有断开连接，输了不回标题，在来时的入口或最近的信标醒来，扣一成。
        IEnumerator OldSea()
        {
            Grade(14);
            State.tokens = 8000;
            var sea = game.Dungeon;
            var home = World.Place.Id;
            var up = false;
            Down().Forget();
            yield return Dive(() => sea.Exploring, 120f, "下到旧的缓存海");
            if (!sea.Exploring) yield break;
            yield return Wait(1f);
            yield return Shot("down");
            var way = sea.World.PlayerPosition;

            var all = sea.World.Enemies.Count(e => e.Active);
            yield return Bump();
            Check(Get<BattleDef>(Battle, "def").Open, "这里的战斗是新规则");
            yield return Shot("battle");
            yield return Fight();
            yield return Dive(() => sea.Exploring && !game.InBattle, 60f, "打完回到缓存海");
            Check(Battle.Result == BattleResult.Won && sea.World.Enemies.Count(e => e.Active) < all, $"赢了一场：{Battle.Result}，噪声体 {all} → {sea.World.Enemies.Count(e => e.Active)}");

            foreach (var id in State.party) State.Member(id).hp = 1;
            State.tokens = 8000;
            all = sea.World.Enemies.Count(e => e.Active);
            yield return Bump();
            foreach (var c in Party) c.Unit.Hp = 1;
            outcome = null;                      // 这里的战斗不经过 Open，留着上一场的结果 Pass 会马上返回
            yield return Pass(() => Party.Any(c => c.Unit.Dead) || !game.InBattle, 60f, "倒下");
            yield return Film("lost", 4f, 0.4f);
            yield return Dive(() => sea.Exploring && !game.InBattle, 60f, "醒过来");
            yield return Wait(0.4f);
            yield return Shot("woke");
            var me = State.Member(GameState.PlayerId);
            Check(Battle.Result == BattleResult.Lost && game.InDungeon && sea.World != null, $"输了还在缓存海里（{Battle.Result}）");
            Check(State.tokens == 7200, $"扣了 {8000 - State.tokens}");
            Check(me.hp == CombatStats.Of(me).MaxHp, $"血回满（{me.hp}）");
            Check(sea.World.Enemies.Count(e => e.Active) == all, "打输的那一只还在");
            Note($"入口 {way:0.0}，醒在 {sea.World.PlayerPosition:0.0}");

            typeof(DungeonScreen).GetMethod("Finish", Any).Invoke(sea, null);
            yield return Until(() => up && World.Exploring, 40f, "回到大世界");
            yield return Shot("back");
            Check(World.Place.Id == home && !game.InDungeon, $"上来还在 {World.Place.Id}");

            async Awaitable Down()
            {
                await World.OldSea();
                up = true;
            }

            // 站到一只跟前先动手。
            IEnumerator Bump()
            {
                var w = sea.World;
                var foe = w.Enemies.First(e => e.Active);
                for (var i = 0; i < 8; i++)
                {
                    w.Place(foe.Position + Quaternion.Euler(0f, i * 45f, 0f) * Vector3.back * 1.4f, i * 45f);
                    if (w.EnemyInReach(2f) == foe) break;
                }
                yield return null;
                yield return Press(Key.Enter);
                yield return Dive(() => Choosing, 60f, "缓存海里打起来");
            }

            // 缓存海里等着，有话就往下翻。
            IEnumerator Dive(Func<bool> done, float seconds, string what)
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
                    if (sea.Talking) yield return Press(Key.Enter);
                    else yield return null;
                }
            }
        }

        // ------------------------------------------------------------------ 买卖、送礼、打工、Coop

        IEnumerator Trade()
        {
            Grade(20);
            foreach (var shop in Content.Shops)
            {
                var told = new List<string>();
                foreach (var stock in shop.Stock)
                {
                    State.tokens = stock.Price - 1;
                    var poor = !Shops.Buy(State, shop, stock);
                    State.tokens = 9000000;
                    int had = State.ItemCount(stock.Item), money = State.tokens;
                    var ok = poor && Shops.Buy(State, shop, stock) && State.ItemCount(stock.Item) == had + 1 && State.tokens == money - stock.Price;
                    if (stock.PerDay > 1) ok &= !Shops.Buy(State, shop, stock, stock.PerDay) && Shops.Buy(State, shop, stock, stock.PerDay - 1);
                    if (stock.PerDay > 0) ok &= Shops.Left(State, shop, stock) == 0 && !Shops.Buy(State, shop, stock);
                    told.Add($"{Items.NameOf(stock.Item)} {stock.Price:N0}{(stock.PerDay > 0 ? $"（一天 {stock.PerDay}）" : "")}{(ok ? "" : " ×")}");
                    if (!ok) Fail($"{shop.Name} 的 {Items.NameOf(stock.Item)} 买卖不对");
                }
                Note($"{shop.Name}（{Shops.Hours(shop)}）：{string.Join("、", told)}");
            }
            foreach (var shop in Content.Shops)
                foreach (var stock in shop.Stock)
                    if (Shops.SellPrice(Items.Find(stock.Item)) is var back && back >= stock.Price) Fail($"{shop.Name} 的 {Items.NameOf(stock.Item)} {stock.Price} 买进，{back} 就能卖掉");

            // 卖：每家收的各卖一件；穿在身上的不卖。
            foreach (var shop in Content.Shops)
            {
                var takes = Shops.Sellable(State, shop);
                foreach (var (item, price) in takes)
                {
                    int had = State.ItemCount(item.Id), money = State.tokens;
                    if (Shops.Spare(State, item) <= 0) continue;
                    if (!Shops.Sell(State, shop, item) || State.ItemCount(item.Id) != had - 1 || State.tokens != money + price) Fail($"{shop.Name} 收 {item.Name} 不对");
                }
                Note($"{shop.Name} 收：{string.Join("、", takes.Select(t => $"{t.Item.Name} {t.Price:N0}"))}");
            }
            var gear = Equipment.All.First(g => g.Price > 0 && g.Slot == GearSlot.Plugin && g.Who == null);
            var house = Content.Shops.First(s => s.Stock.Any(x => x.Item == gear.Id));
            while (State.ItemCount(gear.Id) > 1) State.UseItem(gear.Id);
            if (State.ItemCount(gear.Id) == 0) State.AddItem(gear.Id, 1);
            Check(Equipment.Equip(State, GameState.PlayerId, gear.Id) && !Shops.Sell(State, house, Items.Find(gear.Id)), $"穿着的 {gear.Name} 卖不掉");

            // 过一天，限量的又有了。
            yield return Skip(World.Time.Until(WorldClock.Wake) + 30);
            Check(Content.Shops.All(s => s.Stock.All(x => x.PerDay <= 0 || Shops.Left(State, s, x) == x.PerDay)), "过了一天，限量的都补上了");

            // 每家都有柜台，不开门的时候门上有话。
            foreach (var shop in Content.Shops)
            {
                var place = Places.Find(shop.Id);
                if (shop.Slots.Length > 0)
                {
                    yield return Hour((slot, _) => !shop.Slots.Contains(slot), shop.Name + " 关门");
                    if (place != null) Check(!string.IsNullOrEmpty(Shops.Shut(World, shop.Id)), $"关门时：{Shops.Shut(World, shop.Id)}");
                    yield return Hour((slot, _) => shop.Slots.Contains(slot), shop.Name + " 开门");
                }
                if (place != null) Check(Shops.Shut(World, shop.Id) == null, $"{shop.Name} 开着门（{GameData.SlotLabel(World.Time.Slot)}）");
                yield return Go(place != null ? shop.Id : Places.City, "");
                var counter = World.Things.OfType<Counter>().FirstOrDefault(c => c.Shop == shop);
                if (counter == null)
                {
                    Note($"{shop.Name}（{shop.Id}）没有自己的柜台，只能从 {shop.Keeper} 的对话里买");
                    continue;
                }
                yield return Beside(counter.At, 0f, 1.3f, it => it == counter);
                Note($"{shop.Name} 的柜台：站过去提示是「{World.Nearest?.Verb} {World.Nearest?.Label}」");
                yield return Shot("counter-" + shop.Id);
                if (World.Nearest != counter) continue;
                World.Interact();
                yield return Until(() => game.ModalOpen || World.Talking, 10f, shop.Name + " 打开");
                yield return Lines();
                if (Shops.Hires(shop))
                {
                    yield return Wait(0.6f);
                    yield return Shot("conbini-ask");
                    yield return Press(Key.Enter);
                }
                yield return Until(() => game.ModalOpen, 10f, shop.Name + " 的货架");
                yield return Wait(0.7f);
                yield return Shot("shop-" + shop.Id);
                yield return Press(Key.Escape);
                yield return Until(() => !game.ModalOpen, 5f, "关上货架");
                yield return Free();
            }

            // 打工：四个小时，八千，一天一次。
            yield return Hour((slot, _) => slot == "after_school", "放学后");
            yield return Go("conbini", "");
            var till = World.Things.OfType<Counter>().First();
            yield return Beside(till.At, 0f, 1.3f, it => it == till);
            var (tokens, at) = (State.tokens, World.Time.Minutes);
            World.Interact();
            yield return Until(() => World.Talking, 10f, "柜台问要做什么");
            yield return Wait(0.5f);
            yield return Press(Key.DownArrow);
            yield return Press(Key.Enter);
            yield return Until(() => State.tokens != tokens, 30f, "发工钱");
            yield return Wait(1f);
            yield return Shot("worked");
            yield return Free();
            Check(State.tokens == tokens + Shops.Wage && World.Time.Minutes >= at + Shops.ShiftMinutes && World.Time.Minutes < at + Shops.ShiftMinutes + 15, $"打工：+{State.tokens - tokens}，{WorldClock.Label(at)} → {WorldClock.Label(World.Time.Minutes)}");
            Check(Shops.WorkRefusal(World) != null, "第二班：" + Shops.WorkRefusal(World));

            // 送礼：一人一天一份；点数满了停在满格，多的记在账上。
            var coop = State.Coop(Her);
            foreach (var gift in Items.Table.Values.Where(i => i.Kind == ItemKind.Gift))
            {
                State.AddItem(gift.Id, 1);
                Save.did.RemoveAll(d => d.StartsWith("gift:", StringComparison.Ordinal));
                var points = Gifts.Points(Her, gift.Id);
                var before = coop.points + Save.Count("coop/" + Her);
                var said = Gifts.Give(game, gift.Id, Her);
                Check(said != null && coop.points + Save.Count("coop/" + Her) == before + points && Gifts.Given(State, Her), $"送她 {gift.Name}（+{points}）：{said}");
                Check(Gifts.Give(game, gift.Id, Her) == null, "同一天第二份不收");
            }
            yield return Wait(0.5f);
            yield return Shot("coop-notices");
            Check(coop.rank == 1 && coop.points == GameData.PointsToNextRank(1), $"没有升级剧情，停在 RANK {coop.rank}　{coop.points}/{GameData.PointsToNextRank(coop.rank)}，账上还有 {Save.Count("coop/" + Her)}");
            Check(Coops.Scene(State, Her) == null && Book.NodeFor("deepseek") != "Coop_DeepSeek_2", "没写的升级剧情不会冒出来");
            Note($"Coop 写到哪了：DeepSeek 2 级{(Coops.HasNode("Coop_DeepSeek_2") ? "有" : "没有")}，ChatGPT 1 级{(Coops.HasNode("Coop_ChatGPT_1") ? "有" : "没有")}，Claude 1 级{(Coops.HasNode("Coop_Claude_1") ? "有" : "没有")}");

            // 战斗外吃东西、装备换上。
            var me = State.Member(GameState.PlayerId);
            me.hp = 1;
            State.AddItem("onigiri", 1);
            Check(Items.Use(State, "onigiri", GameState.PlayerId) != null && me.hp > 1, $"街上吃饭团：HP 1 → {me.hp}");
            foreach (var who in State.party)
                foreach (GearSlot slot in Enum.GetValues(typeof(GearSlot)))
                {
                    foreach (var g in Equipment.All.Where(g => g.Slot == slot && Equipment.Fits(g, who))) if (State.ItemCount(g.Id) == 0) State.AddItem(g.Id, 2);
                    var best = Equipment.Choices(State, who, slot).LastOrDefault();
                    if (best == null) continue;
                    var was = CombatStats.Of(State.Member(who));
                    var (stats, load) = Equipment.Preview(State.Member(who), slot, best.Id);
                    Equipment.Equip(State, who, best.Id);
                    var now = CombatStats.Of(State.Member(who));
                    Check(stats.MaxHp == now.MaxHp && stats.Strength == now.Strength && Equipment.Of(State.Member(who)).Attack == load.Attack,
                        $"{who} 换上 {best.Name}（{best.Summary}）：HP 上限 {was.MaxHp} → {now.MaxHp}，攻击 {load.Attack}，防御 {load.Defence}");
                }
            Grade(20);
            yield return Open(Encounters.Make("popup", 20));
            if (outcome != null) yield break;
            foreach (var c in Party) Note($"{c.Unit.Name} 进战斗：HP {c.Unit.Hp}/{c.Unit.MaxHp}，SP {c.Unit.Sp}/{c.Unit.MaxSp}，武器 {c.Unit.Gear?.Weapon?.Name} 攻击 {c.Unit.Gear?.Attack}");
            Check(Party.All(c => c.Unit.Gear != null && c.Unit.MaxHp == CombatStats.Of(State.Member(c.Unit.Id)).MaxHp), "装备带进了战斗");
            yield return Leave();
        }

        // ------------------------------------------------------------------ 存读档

        IEnumerator Saves()
        {
            // 攒一点什么都有的状态。
            yield return Go(Places.City, "campus_main:gate");
            Grade(17);
            State.tokens = 45678;
            State.AddItem("plug_gpu", 1);
            Equipment.Equip(State, Her, "plug_gpu");
            if (!Book.Done("chopsticks")) Book.Finish("chopsticks");
            Book.Start("daily_poster");
            WorldSave.Mark(Save.chests, "maze_recycle/lab");
            WorldSave.Mark(Save.switches, "maze_recycle/lab");
            WorldSave.Mark(Save.notes, "maze_recycle/lab");
            Save.SetCount("lab", 3);
            Save.quests.Last().got.Add("lab@lab");
            yield return Wait(0.5f);
            Check(game.SaveTo(3), "存到第三格");
            var kept = JsonUtility.ToJson(SaveSystem.Read(3).Data.state, true);
            File.WriteAllText(Path.Combine(outDir, "save.json"), kept);
            var (place, at) = (World.Place.Id, World.Hero.Position);

            yield return Go("classroom_2c", "");
            State.tokens = 1;
            Save.quests.Clear();
            game.LoadGame(SaveSystem.Read(3).Data);
            yield return Return();
            yield return Shot("loaded");
            var now = JsonUtility.ToJson(State, true);
            Check(Same(kept, now, out var apart), "读回来和存的时候一样" + apart);
            Check(World.Place.Id == place && (World.Hero.Position - at).magnitude < 0.6f, $"人在原地（差 {(World.Hero.Position - at).magnitude:0.00} 米）");
            Check(Equipment.On(State.Member(Her), GearSlot.Plugin)?.Id == "plug_gpu", "装备还穿着");
            Check(Book.Active("daily_poster") && Book.StepOf("daily_poster") == "take", "委托还在那一步");

            // 委托的内容改过以后的旧档：没有的委托、超出去的步骤，都不能把读档弄坏。
            var odd = SaveSystem.Read(3).Data;
            odd.state.world.quests.Add(new QuestEntry { id = "gone_quest", step = 2 });
            odd.state.world.quests.Find(q => q.id == "daily_poster").step = 99;
            odd.state.world.tracked = "gone_quest";
            odd.state.inventory.Add(new ItemStack { id = "gone_item", count = 2 });
            game.LoadGame(odd);
            yield return Return();
            Check(Book.Tracked == "" && Book.Now("daily_poster") != null && Book.Under.Count == 1, "委托改过的旧档读得进来");
            yield return Free();

            // 没有大世界那一部分的旧存档（序章里存的）。
            var old = Strip(File.ReadAllText(Directory.GetFiles(Path.Combine(Application.persistentDataPath, "saves"), "slot_03.json")[0]), "\"world\"", "\"weapon\"", "\"outfit\"", "\"plugin\"");
            old = old.Replace("\"node\": \"World_Free\"", "\"node\": \"Prologue_Classroom\"");
            File.WriteAllText(Path.Combine(outDir, "old-save.json"), old);
            var data = JsonUtility.FromJson<SaveData>(old);
            Check(!old.Contains("beacons") && !data.InWorld && data.state.world != null && data.state.world.quests != null, "旧存档读得懂，不算在大世界里");
            Check(Equipment.Of(data.state.Member(Her)).Attack > 0 && CombatStats.Of(data.state.Member(Her)).MaxHp > 0, "没有装备栏的队员也算得出数值");
            game.LoadGame(data);
            yield return Until(() => World == null && !game.InWorld && !game.Transitions.Busy, 40f, "旧存档读回序章");
            yield return Wait(2f);
            yield return Shot("old-save");
            Check(!game.InWorld && State.world.quests.Count == 0, "回到了序章那一节，大世界还没开始");

            // 再从旧档走进大世界：该发的发一次。
            data = SaveSystem.Read(3).Data;
            data.state.world = new WorldSave { active = true };
            game.LoadGame(data);
            yield return Return();
            Check(Save.begun && State.ItemCount("phone_player") == 1 && Save.dailies.Count == 4 && Save.quests.Any(q => q.id == "chopsticks"), $"头一回进大世界：手机 {State.ItemCount("phone_player")}，小委托 {Save.dailies.Count} 条，开场委托接下了");
            yield return Free();
            SaveSystem.Delete(3);

            // 等新的世界起来，有话先不翻。
            IEnumerator Return()
            {
                var was = World;
                yield return Until(() => World != null && World != was && World.Place != null && (World.Exploring || World.Talking), 120f, "读档");
                yield return Wait(0.6f);
            }

            // 钟会走一点，刚醒来那一句对话会标记几样；别的都该一样。
            bool Same(string a, string b, out string apart)
            {
                string[] Lines(string s) => s.Split('\n').Where(l => !l.Contains("\"minutes\"") && !l.Contains("\"x\"") && !l.Contains("\"y\"") && !l.Contains("\"z\"") && !l.Contains("\"yaw\"")).ToArray();
                var (x, y) = (Lines(a), Lines(b));
                apart = "";
                for (var i = 0; i < Mathf.Max(x.Length, y.Length); i++)
                    if (i >= x.Length || i >= y.Length || x[i] != y[i])
                    {
                        apart = $"：第 {i} 行「{(i < x.Length ? x[i].Trim() : "")}」成了「{(i < y.Length ? y[i].Trim() : "")}」";
                        return false;
                    }
                return true;
            }
        }

        // 从 JSON 里拿掉几个键和它们的值。
        static string Strip(string json, params string[] keys)
        {
            foreach (var key in keys)
                for (var at = json.IndexOf(key, StringComparison.Ordinal); at >= 0; at = json.IndexOf(key, StringComparison.Ordinal))
                {
                    var end = json.IndexOf(':', at) + 1;
                    var (deep, quoted) = (0, false);
                    for (; end < json.Length; end++)
                    {
                        var c = json[end];
                        if (c == '"' && json[end - 1] != '\\') quoted = !quoted;
                        if (quoted) continue;
                        if (c == '{' || c == '[') deep++;
                        if ((c == '}' || c == ']') && --deep < 0) break;
                        if (c == ',' && deep == 0) break;
                    }
                    // 后面有逗号就连它一起拿掉，不然拿前面那个。
                    if (json[end] == ',') json = json.Remove(at, end + 1 - at);
                    else
                    {
                        var comma = json.LastIndexOf(',', at);
                        json = json.Remove(comma, end - comma);
                    }
                }
            return json;
        }

        // ------------------------------------------------------------------ 换季

        // 四月都穿春秋校服；拨到五月一日，伙伴全换、学生换一部分；衣柜前挑的那身出门照穿，存档读得回来；周末穿便服；再回到平日。
        IEnumerator Seasons()
        {
            var shown = World.Lines;
            var hand = new Picker { Shown = shown };
            var spoken = true;
            World.Lines = hand;
            var me = "player_" + State.playerGender;
            string Worn() => World.Hero.Look;
            (int Cool, int All) Students()
            {
                var looks = World.Life.Town.People.Where(p => p.Figure != null && p.Look.StartsWith("crowd_", StringComparison.Ordinal) && (p.Look.Contains("_girl_") || p.Look.Contains("_boy_"))).Select(p => p.Look).ToList();
                return (looks.Count(l => l.Contains("_summer")), looks.Count);
            }

            yield return Wait(1.5f);
            yield return Free();                               // 开场的话先说完
            yield return Hour((slot, weekend) => !weekend && slot == "lunchtime", "四月的午休");
            yield return Visit(Places.City, "campus_main:gate");
            yield return Wait(4f);
            Check(State.month == 4 && Worn() == me && Students().Cool == 0, $"四月 {State.day} 日：主角穿 {Worn()}，路人学生夏装 {Students().Cool}/{Students().All}");

            // 四月就想穿夏季的：衣柜前挑，当场换上，出门还是它。
            yield return Visit(Bed.Home, "");
            Check(Worn() == me + "_lounge", "在家穿 " + Worn());
            yield return Choose(2);
            Check(Worn() == me + "_summer" && Save.wear == Outfits.Light, "挑了夏季的，身上是 " + Worn());
            yield return Shot("closet-summer");
            yield return Visit(Places.City, "campus_main:gate");
            Check(Worn() == me + "_summer", "出门穿 " + Worn());
            yield return Visit(Bed.Home, "");
            yield return Choose(0);
            Check(Worn() == me && Save.wear == "", "改回看日子，身上是 " + Worn());

            var (from, to) = (new DateTime(GameData.Year, State.month, State.day), new DateTime(GameData.Year, 5, 1));
            yield return Skip((to - from).Days * WorldClock.DayLength + 12 * 60 + 5 - World.Time.Minutes);
            yield return Free();
            Check(State.month == 5 && State.day == 1, $"拨到 {State.month} 月 {State.day} 日 {World.Time.Slot}");
            yield return Visit(Places.City, "campus_main:gate");
            yield return Wait(8f);
            Check(Worn() == me + "_summer", "五月一日出门穿 " + Worn());
            var (cool, all) = Students();
            Check(all > 3 && cool > 0 && cool < all, $"路人学生夏装 {cool}/{all}");
            yield return Shot("may-gate");
            foreach (var spot in new[] { "campus_main:gate", "campus_sports:gate", "campus_main:plaza" }.Skip(1))
                if (World.Layouts.Any(l => l.Spots.Any(x => OpenWorld.NameOf(x) == spot)))
                {
                    yield return Go(Places.City, spot);
                    yield return Wait(5f);
                    yield return Shot("may-" + spot.Replace(':', '-'));
                }

            // 三位伙伴：跟着走的和站在自己位置上的都换了。
            foreach (var id in new[] { "ChatGPT", "Claude", "DeepSeek" })
            {
                var look = id.ToLowerInvariant();
                Check(Outfits.Of(World, id, World.Place) == look + "_summer" && Content.Npcs.Where(n => n.Look == look).All(n => Outfits.Out(n, World) == look + "_summer"), id + " 穿夏季校服");
                World.Follow(id).Forget();
                yield return Until(() => World.Companion != null && World.Companion.Id == id, 30f, id + " 跟上来");
                yield return Wait(2.5f);
                Check(World.Companion.Look == look + "_summer", $"跟着走的 {id} 穿 {World.Companion.Look}");
                yield return Shot("may-with-" + look);
            }
            World.Follow("").Forget();
            yield return Wait(0.5f);

            // 五月了还想穿春秋的，存一次读回来还是它。
            yield return Visit(Bed.Home, "");
            yield return Choose(1);
            Check(Worn() == me && Save.wear == Outfits.Uniform, "五月挑春秋的，身上是 " + Worn());
            yield return Visit(Places.City, "campus_main:gate");
            Check(Worn() == me && game.SaveTo(3), "出门穿 " + Worn() + "，存了档");
            var was = World;
            game.LoadGame(SaveSystem.Read(3).Data);
            yield return Until(() => World != null && World != was && World.Place != null && (World.Exploring || World.Talking), 120f, "读档");
            yield return Free();
            Check(World.Hero.Look == me && Save.wear == Outfits.Uniform, "读回来穿 " + World.Hero.Look);
            SaveSystem.Delete(3);
            shown = World.Lines;
            World.Lines = hand = new Picker { Shown = shown };
            Save.wear = "";

            yield return Skip(WorldClock.DayLength);
            yield return Visit(Bed.Home, "");
            yield return Visit(Places.City, "campus_main:gate");
            Check(World.Time.Weekend && Worn() == me + "_casual", $"五月 {State.day} 日周末出门穿 {Worn()}");
            yield return Skip(3 * WorldClock.DayLength);
            yield return Visit(Bed.Home, "");
            yield return Visit(Places.City, "campus_main:gate");
            Check(State.day == 5 && Worn() == me + "_summer", $"五月 {State.day} 日出门穿 {Worn()}");

            // 穿着便服进门，一到就开始说话：等换好校服才开口。
            if (Save.Quest("rice") == null) Book.Start("rice");
            yield return Swap(me + "_casual");
            hand.Heard.Clear();
            hand.Look = Worn;
            World.Go("canteen", "").Forget();
            yield return Until(() => World.Place.Id == "canteen", 60f, "进食堂");
            Speak("Rice_Window").Forget();
            yield return Until(() => spoken, 120f, "食堂那场说完");
            var early = hand.Heard.FindIndex(h => h.Look != me + "_summer");
            Check(hand.Heard.Count > 5 && early < 0, $"食堂那场 {hand.Heard.Count} 句，都是换好衣服说的{(early < 0 ? "" : $"；第 {early} 句还穿着 {hand.Heard[early].Look}")}");
            yield return Free();

            // 话说到一半换一身：镜头接得住，后面的话一句不少。
            yield return Go(Places.City, "campus_main:gate");
            hand.Heard.Clear();
            Speak("RiverLantern_Reeds").Forget();
            yield return Until(() => hand.Heard.Count >= 4, 60f, "河灯说到第四句");
            hand.Halt = true;
            yield return Swap(me + "_casual");
            hand.Halt = false;
            yield return Until(() => spoken, 120f, "河灯那场说完");
            Check(hand.Heard.Count > 20 && hand.Heard.Last().Look == me + "_casual", $"说到一半换了衣服，河灯那场照样说完，{hand.Heard.Count} 句");
            yield return Free();
            World.Lines = shown;

            IEnumerator Swap(string look)
            {
                var done = false;
                Wear().Forget();
                yield return Until(() => done, 30f, "换上 " + look);

                async Awaitable Wear()
                {
                    try { await World.Wear(look); }
                    finally { done = true; }
                }
            }

            async Awaitable Speak(string node)
            {
                spoken = false;
                try { await World.Talk(node); }
                finally { spoken = true; }
            }

            // 到了以后等衣服换好。
            IEnumerator Visit(string place, string spawn)
            {
                yield return Go(place, spawn);
                yield return Wait(0.2f);
                yield return Until(() => !Outfits.Busy, 30f, "换好衣服");
            }

            IEnumerator Choose(int pick)
            {
                hand.Pick = pick;
                hand.Asked = "";
                var at = World.Layouts.SelectMany(l => l.Spots).First(x => OpenWorld.NameOf(x) == SystemPrompt.World.Closet.Place);
                yield return Beside(at.Pos, at.Yaw + 180f, 0.3f, i => i is Closet);
                if (!Check(World.Nearest is Closet, "走近衣柜有提示")) yield break;
                yield return Press(Key.F);
                yield return Until(() => hand.Asked != "", 20f, "衣柜的选项");
                Note("衣柜：" + hand.Asked);
                yield return Wait(1.2f);
                yield return Free();
            }
        }

        // 台词一闪而过，选项照 Pick 选。
        sealed class Picker : ILinePresenter
        {
            public ILinePresenter Shown;
            public int Pick;
            public string Asked = "";
            public bool Halt;                                          // 停在这一句
            public Func<string> Look;
            public readonly List<(string Text, string Look)> Heard = new List<(string, string)>();     // 听到的话，那时主角穿着什么

            public async Awaitable PresentLine(LineInfo line, Func<bool> nextRequested, Func<bool> hurryRequested)
            {
                Heard.Add((line.Text, Look?.Invoke()));
                do await Awaitable.NextFrameAsync();
                while (Halt);
            }

            public async Awaitable<int> PresentOptions(string[] texts, bool[] available, Func<bool> cancelled)
            {
                await Awaitable.NextFrameAsync();
                Asked = string.Join("｜", texts);
                return Pick < texts.Length ? Pick : 0;
            }
        }

        // ------------------------------------------------------------------ 限时

        // 没赶上：马上再来回到起跑的地方；先放一放就在那里留一个「重新开始」。
        IEnumerator Timed()
        {
            const string id = "rush_hour";
            yield return Go(Places.City, "station:mirror_photo");
            Settle(id);
            Save.quests.RemoveAll(q => q.id == id);
            Book.Start(id);
            Book.Tracked = id;
            var from = World.Hero.Position;
            yield return Wait(1.2f);
            yield return Shot("running");
            Check(Book.Timed(out var def, out var left, out var whole) && def.Id == id && left > 90f && whole == 100f, $"在倒数：{left:0.0}/{whole:0}");
            var item = Save.Quest(id);
            // 开着菜单不走。
            game.Menu.Open();
            yield return Wait(0.5f);
            var before = item.left;
            yield return Wait(1f);
            Check(Mathf.Approximately(before, item.left), $"开着菜单不走表（{before:0.0} → {item.left:0.0}）");
            yield return Press(Key.Escape);
            yield return Free();

            World.Hero.Place(WorldPlayer.Around(from, 0f, 12f), 0f);
            item.left = 0.1f;
            yield return Until(() => World.Talking, 10f, "时间到");
            yield return Wait(1.2f);
            yield return Shot("late");
            yield return Lines();
            yield return Shot("late-ask");
            yield return Press(Key.Enter);
            yield return Until(() => World.Exploring && (World.Hero.Position - from).magnitude < 1f, 20f, "马上再来一次");
            Check(!item.paused && item.left > 95f && (World.Hero.Position - from).magnitude < 1f, $"回到起跑的地方（差 {(World.Hero.Position - from).magnitude:0.0} 米），剩 {item.left:0} 秒");
            yield return Shot("again");

            World.Hero.Place(WorldPlayer.Around(from, 90f, 14f), 0f);
            item.left = 0.1f;
            yield return Until(() => World.Talking, 10f, "又到时间");
            yield return Lines();
            yield return Press(Key.DownArrow);
            yield return Press(Key.Enter);
            yield return Until(() => World.Exploring, 20f, "先放一放");
            Check(item.paused && !Book.Timed(out _, out _, out _), "先放着，不倒数");
            Check(Book.Hint(id) != "" && Book.Locate(id, out var where) && (where - from).magnitude < 0.5f, $"标记指着起跑的地方：{Book.Hint(id)}");
            yield return Beside(from, 0f, 1.2f, it => it.Verb == "重新开始");
            yield return Shot("restart");
            Check(World.Nearest?.Verb == "重新开始", $"提示是「{World.Nearest?.Verb} {World.Nearest?.Label}」");
            World.Interact();
            yield return Until(() => World.Exploring && !item.paused, 10f, "重新开始");
            Check(item.left > 90f, $"又开始倒数：{item.left:0}");
            Save.quests.Remove(item);
            Book.Tracked = "";
        }

        // 前面那些都算做完了，好单独做这一条。
        void Settle(string id, List<QuestDef> walked = null)
        {
            foreach (var need in Content.Quest(id).Needs)
            {
                if (walked?.Contains(Content.Quest(need)) == true) continue;
                Settle(need, walked);
                if (Book.Done(need)) continue;
                Save.quests.RemoveAll(q => q.id == need);
                Save.quests.Add(new QuestEntry { id = need, done = true });
            }
        }

        // ------------------------------------------------------------------ 委托，一条一条做完

        Reader reader;

        IEnumerator Walkthrough(string asked)
        {
            reader = new Reader();
            yield return Anew();
            Grade(60);
            State.tokens = 200000;
            var ids = asked?.Split('+');
            var list = new List<QuestDef>();
            void Put(QuestDef q)
            {
                if (q == null || list.Contains(q)) return;
                foreach (var need in q.Needs) Put(Content.Quest(need));
                list.Add(q);
            }
            foreach (var q in Content.Quests.Where(q => !q.Daily)) Put(q);
            list.AddRange(Content.Quests.Where(q => q.Daily));
            if (ids != null)
            {
                var group = ids.Contains("dailies") ? list.Where(q => q.Daily) : list.Where(q => ids.Contains(q.Id) || ids.Contains(q.Area));
                list = group.ToList();
                foreach (var q in list) Settle(q.Id, list);
            }
            var done = 0;
            foreach (var q in list)
            {
                if (World == null) yield break;
                yield return Carry(q);
                if (Book.Done(q.Id)) done++;
            }
            Check(done == list.Count, $"{list.Count} 条里做完了 {done} 条");
            Note($"最后：token {State.tokens:N0}，等级 {string.Join("、", State.party.Select(p => $"{p} Lv{State.Member(p).level}"))}，{string.Join("、", State.coops.Select(c => $"{c.character} RANK {c.rank} {c.points} 账上 {Save.Count("coop/" + c.character)}"))}，{State.month}/{State.day}");
            if (World != null && reader.Shown != null) World.Lines = reader.Shown;
        }

        // 从头进一次大世界，对话交给 reader。
        IEnumerator Anew()
        {
            var was = World;
            game.StartInCity("测试员", "female");
            var till = Now + 180f;
            while (World == null || World == was || World.Lines == null)
            {
                if (Now > till)
                {
                    Fail("进不了大世界");
                    yield break;
                }
                yield return null;
            }
            reader.Shown = World.Lines;
            World.Lines = reader;
            yield return Until(() => World.Place != null && (World.Exploring || World.Talking), 120f, "进大世界");
        }

        IEnumerator Carry(QuestDef q)
        {
            var (from, money) = (Now, State.tokens);
            reader.Forget();
            if (Save.Quest(q.Id) == null)
            {
                if (q.Daily) Book.Start(q.Id);
                else if (string.IsNullOrEmpty(q.StartNode))
                {
                    yield return Hour((slot, _) => q.Slots.Length == 0 || q.Slots.Contains(slot), q.Id);
                    yield return Until(() => Save.Quest(q.Id) != null, 10f, q.Id + " 自己开始");
                }
                else
                {
                    var blurb = Book.Locate(q.Id, out var giver) ? $"委托人在 {giver:0}" : "说不出委托人在哪";
                    for (var i = 0; i < 40 && Save.Quest(q.Id) == null; i++)
                    {
                        reader.Begin(i == 0);
                        yield return Attend(q.Giver, q.Slots, q.Id + "-start");
                        if (!Ask(q.Giver)) break;
                        yield return Through(q.Id + "-start");
                        Tell(q.Id + "/接");
                        if (Save.Quest(q.Id) == null && !reader.Next()) break;
                    }
                    Note($"{q.Title}：{blurb}");
                }
            }
            if (Save.Quest(q.Id) == null)
            {
                Fail($"{q.Id}「{q.Title}」接不下来");
                yield break;
            }
            Book.Tracked = q.Id;
            for (var guard = 0; Book.Active(q.Id) && guard < 40; guard++)
            {
                var i = Book.Index(q.Id);
                yield return Step(q, i);
                if (World == null) yield break;
                if (!Book.Active(q.Id) || Book.Index(q.Id) != i) continue;
                Fail($"{q.Id}/{q.Steps[i].Id}「{q.Steps[i].Text}」过不去");
                yield return Shot($"{q.Id}-{q.Steps[i].Id}-stuck");
                Book.Advance(q.Id);
            }
            yield return Free();
            Check(Book.Done(q.Id), $"{q.Id}「{q.Title}」做完了：{q.Steps.Length} 步，{Now - from:0} 秒，token {State.tokens - money:+#,0;-#,0;0}");
        }

        IEnumerator Step(QuestDef q, int index)
        {
            var s = q.Steps[index];
            var name = $"{q.Id}-{s.Id}";
            var e = Save.Quest(q.Id);
            bool On() => Book.Active(q.Id) && e.step == index;
            var whom = !string.IsNullOrEmpty(s.Target) && Content.Npc(s.Target) != null ? s.Target : !string.IsNullOrEmpty(s.Spot) && Content.Npc(s.Spot) != null ? s.Spot : null;
            var goal = !string.IsNullOrEmpty(s.Target) && Items.Find(s.Target) == null && !Encounters.Has(s.Target) ? s.Target : s.Spot;
            reader.Forget();
            yield return Free();
            var hint = Book.Hint(q.Id);
            if (hint != "") Note($"{name}：界面上写「{hint}」");
            if (s.Kind != StepKind.Wait && hint == "" && !Book.Locate(q.Id, out _)) Fail($"{name}：说不出往哪走");
            for (var i = 0; On() && i < 40; i++)
            {
                reader.Begin(i == 0);
                if (s.Seconds > 0) e.left = s.Seconds;
                yield return Hour((slot, weekend) => (s.Slots.Length == 0 || s.Slots.Contains(slot)) && (whom == null || Content.PlanOf(Content.Npc(whom), slot, weekend, Book) != null), name);
                if (!On()) break;
                // 这一步摆出来的先捡完。
                foreach (var drop in s.Drops)
                    if (On() && !e.got.Contains(drop)) yield return Fetch(q, e, drop, i == 0);
                if (!On()) break;
                if (s.Kind == StepKind.Wait)
                {
                    if (s.Seconds > 0) e.left = 0.2f;
                    else yield return Skip(World.Time.Until(WorldClock.Wake) + 60);
                    yield return Until(() => !On(), 6f, name + " 等到了");
                }
                else if (s.Kind == StepKind.Buy)
                {
                    var (shop, stock) = Content.Shops.SelectMany(x => x.Stock.Select(y => (x, y))).FirstOrDefault(x => x.y.Item == s.Target);
                    if (stock == null) Fail($"{name}：没有店卖 {s.Target}");
                    else for (var n = 0; n < s.Count; n++) Shops.Buy(State, shop, stock);
                    yield return Until(() => !On() || World.Talking, 3f, name + " 买到了");
                }
                else if (s.Kind == StepKind.Beat) yield return Slay(s, name);
                else if (s.Kind == StepKind.Photo)
                {
                    yield return Go(PlaceOf(s.Target, s.Place), s.Target);
                    yield return Near(q, s, name, s.Target);
                    World.Report(new WorldEvent(Happen.Photo, s.Target));
                }
                if (!On()) break;
                if (whom != null && (string.IsNullOrEmpty(s.Node) || !World.Talking))
                {
                    yield return Attend(whom, s.Slots, name);
                    if (On() && i == 0) yield return Near(q, s, name, null);
                    if (On() && !Ask(whom)) break;
                }
                else if (s.Kind == StepKind.Reach || s.Kind == StepKind.Talk || s.Kind == StepKind.Give || s.Kind == StepKind.Script)
                {
                    var place = Places.Find(goal) != null ? goal : PlaceOf(goal, s.Place);
                    // 没谈成的要走开再回来。
                    if (i > 0 && World.Place.Id == place && s.Kind == StepKind.Reach)
                    {
                        World.Hero.Place(WorldPlayer.Around(World.Hero.Position, 0f, 9f), 0f);
                        if (Places.Find(goal) == null) yield return Wait(0.5f);
                        else yield return Go(place == Places.City ? "classroom_2c" : Places.City, "");
                    }
                    yield return Go(place, Places.Find(goal) != null ? "" : goal, false, true);
                    if (On() && i == 0) yield return Near(q, s, name, goal);
                    if (On() && s.Kind != StepKind.Reach && World.FindSpot(goal) is Spot spot)
                    {
                        yield return Beside(spot.Pos, spot.Yaw, 1.3f, it => (it.At - spot.Pos).magnitude < 1.6f);
                        if (World.Nearest == null) Fail($"{name}：{goal} 跟前没有能碰的");
                        World.Interact();
                    }
                    else yield return Until(() => !On() || !World.Exploring, 8f, name + " 走到了");
                }
                yield return Settled(() => !On());
                yield return Through(name);
                Tell(name);
                if (On() && q.Id == "lost_list" && s.Id == "search") yield return Losses(On);
                if (On() && !reader.Next()) break;
            }
        }

        // 走到以后，标记该指在眼前；头一回到，拍一张。
        IEnumerator Near(QuestDef q, QuestStep s, string name, string goal)
        {
            if (goal != null && Places.Find(goal) == null && World.FindSpot(goal) is Spot spot && s.Kind != StepKind.Reach) yield return Beside(spot.Pos, spot.Yaw, 1.5f, null);
            if (World.Exploring && !Book.Locate(q.Id, out var at) && s.Kind != StepKind.Reach) Fail($"{name}：到了跟前，标记没了");
            else if (World.Exploring && Book.Locate(q.Id, out at) && (at - World.Hero.Position).magnitude > 9f && Places.Find(goal) == null) Fail($"{name}：人到了，标记还指着 {(at - World.Hero.Position).magnitude:0} 米外");
            if (World.Exploring) yield return Shot(name);
        }

        // 失物清单：四件东西问到对的人为止。
        IEnumerator Losses(Func<bool> on)
        {
            foreach (var who in Losers)
            {
                reader.Forget();
                for (var i = 0; i < 24 && on(); i++)
                {
                    var had = State.inventory.Where(x => Items.Find(x.id)?.Kind == ItemKind.Quest).Sum(x => x.count);
                    reader.Begin(i == 0);
                    yield return Attend(who, Array.Empty<string>(), "lost_list-" + who);
                    if (!Ask(who)) break;
                    yield return Through("lost_list-" + who);
                    Tell("lost_list/" + who);
                    if (State.inventory.Where(x => Items.Find(x.id)?.Kind == ItemKind.Quest).Sum(x => x.count) < had || !reader.Next()) break;
                }
            }
            reader.Forget();
        }

        // 去捡一样。
        IEnumerator Fetch(QuestDef q, QuestEntry e, string drop, bool shot)
        {
            var cut = drop.IndexOf('@');
            var (item, where) = (drop.Substring(0, cut), drop.Substring(cut + 1));
            var at = e.step;
            yield return Go(PlaceOf(where, q.Steps[at].Place), where);
            if (!Book.Active(q.Id) || e.step != at || e.got.Contains(drop)) yield break;
            if (!(World.FindSpot(where) is Spot spot))
            {
                Fail($"{q.Id}：没有 {where} 这个地方");
                yield break;
            }
            if (shot)
            {
                // 离远一点看得见在哪。
                yield return Beside(spot.Pos, spot.Yaw + 25f, 5f, null);
                yield return Wait(0.3f);
                yield return Shot($"{q.Id}-{item}-far");
            }
            yield return Beside(spot.Pos, spot.Yaw, 1.2f, it => it is Pickup && (it.At - spot.Pos).magnitude < 0.5f);
            if (!(World.Nearest is Pickup))
            {
                Fail($"{q.Id}：{where} 的 {Items.NameOf(item)} 捡不到，提示是「{World.Nearest?.Verb} {World.Nearest?.Label}」");
                yield return Shot($"{q.Id}-{item}-missing");
                yield break;
            }
            if (shot)
            {
                yield return Wait(0.6f);
                yield return Shot($"{q.Id}-{item}");
            }
            World.Interact();
            yield return Settled(() => !Book.Active(q.Id) || e.step != at);
            yield return Through($"{q.Id}-{item}");
        }

        // 刚做完一件事，接着的话晚几帧才开始：等它开始，或者这一步过去。
        IEnumerator Settled(Func<bool> over)
        {
            var till = Now + 1.2f;
            while (Now < till && World.Exploring && !over()) yield return null;
        }

        // 去把头目打了。
        IEnumerator Slay(QuestStep s, string name)
        {
            yield return Go(s.Place, "");
            var noise = MazeEnemies.On(World);
            MazeEnemy foe = null;
            yield return Until(() => (foe = noise.All.FirstOrDefault(x => x.Alive && x.Plan.Kind == s.Target)) != null, 10f, $"{name}：{Encounters.NameOf(s.Target)} 在那里");
            if (foe == null) yield break;
            yield return Beside(foe.Position, foe.Yaw, 3f, null);
            yield return Wait(0.4f);
            yield return Shot(name + "-boss");
            Grade(60);
            noise.Engage(foe, true).Forget();
            yield return Until(() => game.InBattle, 20f, name + " 打起来");
            yield return Until(() => Choosing || !game.InBattle, 30f, name + " 的第一道指令");
            yield return Shot(name + "-battle");
            yield return Fight();
            yield return Until(() => !game.InBattle && !noise.Fighting, 30f, name + " 打完");
            yield return Through(name + "-after");
        }

        // ------------------------------------------------------------------ 找人、找地方、拨钟

        static string PlaceOf(string name, string fallback)
        {
            var colon = name?.IndexOf(':') ?? -1;
            var area = colon < 0 ? name : name.Substring(0, colon);
            return Places.District(area) != null ? Places.City : Places.Find(area)?.Id ?? fallback;
        }

        // 到一个人跟前。他现在不出门就等到他出门。
        IEnumerator Attend(string who, string[] slots, string name)
        {
            var npc = Content.Npc(who);
            if (npc == null)
            {
                Fail($"{name}：没有「{who}」这个人");
                yield break;
            }
            yield return Hour((slot, weekend) => (slots.Length == 0 || slots.Contains(slot)) && Content.PlanOf(npc, slot, weekend, Book) != null, $"{name}：{npc.Name}在");
            var plan = Content.PlanOf(npc, World.Time.Slot, World.Time.Weekend, Book);
            if (plan == null) yield break;
            var place = PlaceOf(plan.Spot, plan.Place);
            var figure = World.FindFigure(npc.Name);
            if (World.Place.Id != place || figure?.Root == null || (figure.Root.position - World.Hero.Position).magnitude > 40f) yield return Go(place, plan.Spot);
            yield return Until(() => (figure = World.FindFigure(npc.Name))?.Root != null, 25f, $"{name}：{npc.Name}出现在 {plan.Spot}");
            if (figure?.Root == null) yield break;
            // 摊子、柜台里的人隔着台面说话：站到客人站的那一点上。
            if (World.Life.Across(npc.Name) is Vector3 front)
            {
                var way = figure.Root.position - front;
                Station(front, Mathf.Atan2(way.x, way.z) * Mathf.Rad2Deg);
                for (var till = Now + 6f; Now < till && World.Exploring && World.Nearest?.Label != npc.Name;) yield return Wait(0.1f);
                if (World.Nearest?.Label == npc.Name || !World.Exploring || film != null) yield break;      // 拍片时不看提示，客人就站在柜台外面
            }
            yield return Beside(figure.Root.position, figure.Root.eulerAngles.y, 1.4f, it => it.Label == npc.Name);
        }

        // 和跟前的人开口。
        bool Ask(string who)
        {
            var npc = Content.Npc(who);
            if (npc != null && World.Nearest?.Label == npc.Name)
            {
                World.Interact();
                return true;
            }
            var near = World.Things.Where(t => (t.At - World.Hero.Position).magnitude < t.Radius + 0.5f).OrderBy(t => (t.At - World.Hero.Position).magnitude);
            Fail($"和{npc?.Name ?? who}说不上话，提示是「{World.Nearest?.Verb} {World.Nearest?.Label}」，人在 {World.FindFigure(npc?.Name)?.Root?.position:0.0}，我在 {World.Hero.Position:0.0}；跟前有"
                + string.Join("、", near.Select(t => $"{t.Verb} {t.Label}（{(t.At - World.Hero.Position).magnitude:0.0}/{t.Radius:0.0} 米，优先 {t.Priority}{(t.Available ? "" : "，用不了")}）")));
            return false;
        }

        // 主角一下子站到那里，跟着的人也一起过去。
        void Station(Vector3 at, float yaw)
        {
            World.Hero.Place(at, yaw);
            World.Companion?.Join();
            World.Lens.Snap(World.Hero, yaw);
        }

        // 站到 at 旁边对着它，换几个方向，直到提示是要的那个。
        IEnumerator Beside(Vector3 at, float yaw, float far, Func<Interactable, bool> want)
        {
            for (var i = 0; i < 16; i++)
            {
                var stand = WorldPlayer.Around(at, yaw + i % 8 * 45f, i < 8 ? far : far * 0.6f);
                var way = at - stand;
                var face = way.x * way.x + way.z * way.z > 0.01f ? Mathf.Atan2(way.x, way.z) * Mathf.Rad2Deg : yaw + 180f;
                Station(stand, face);
                yield return Wait(0.2f);
                if (want == null || World.Nearest != null && want(World.Nearest) || !World.Exploring) yield break;
            }
        }

        // 一句一句按过去，到出现选项、打开界面或者话说完为止。
        IEnumerator Lines()
        {
            yield return Wait(0.6f);
            for (var i = 0; i < 12 && World.Talking && !game.ModalOpen && ui.Q(className: "sp-wtalk__option") == null; i++)
            {
                yield return Press(Key.Enter);
                yield return Wait(0.6f);
            }
        }

        // 刚开了头的一件事（对话、战斗、商店、换场所），等它完全过去。
        IEnumerator Through(string name)
        {
            var till = Now + 400f;
            while (!World.Exploring)
            {
                if (Now > till)
                {
                    Fail($"{name} 卡住了：Busy {World.Busy} Talking {World.Talking} Modal {game.ModalOpen} Battle {game.InBattle}；最后一句「{reader.Told.LastOrDefault()}」");
                    yield return Shot(name + "-jammed");
                    yield break;
                }
                if (reader.Posed)
                {
                    yield return Wait(0.5f);
                    yield return Shot(name + "-talk");
                    reader.Posed = false;
                }
                else if (game.InBattle) yield return Fight();
                else if (game.ModalOpen) yield return Press(Key.Escape);
                else yield return null;
            }
        }

        // 这一场话记一行：几句，选了什么。
        void Tell(string name)
        {
            if (reader.Told.Count == 0) return;
            Note($"{name}：{reader.Lines} 句{string.Concat(reader.Told.Where(t => t.StartsWith("→", StringComparison.Ordinal)).Select(t => "　" + t))}");
            foreach (var line in reader.Told.Where(t => t.Contains("{") || t.Contains("[") || t.Contains("<<") || t.Contains("$"))) Fail($"{name}：没处理的标记「{line}」");
        }

        // 把钟拨到 ok 的时段开头。
        IEnumerator Hour(Func<string, bool, bool> ok, string what)
        {
            var clock = World.Time;
            if (ok(clock.Slot, clock.Weekend)) yield break;
            var (minutes, at, day) = (0, clock.Minutes, new DateTime(GameData.Year, State.month, State.day));
            for (var i = 0; i < 90; i++)
            {
                var next = DaySlots.Select(s => WorldClock.StartOf(s)).Min(m => (m - at + 2 * WorldClock.DayLength - 1) % WorldClock.DayLength + 1);
                minutes += next;
                at = (at + next) % WorldClock.DayLength;
                if (at == WorldClock.Wake && (day.Month, day.Day) != (5, 5)) day = day.AddDays(1);
                if (!ok(WorldClock.SlotAt(at), day.DayOfWeek is DayOfWeek.Saturday or DayOfWeek.Sunday)) continue;
                yield return Skip(minutes);
                yield break;
            }
            Fail($"{what}：半个月里没有这样的时段");
        }

        IEnumerator Skip(int minutes)
        {
            var over = false;
            Run().Forget();
            yield return Until(() => over, 60f, $"跳过 {minutes} 分钟");
            yield return Free();

            async Awaitable Run()
            {
                await World.Skip(() => World.Time.Advance(minutes));
                over = true;
            }
        }

        // 对话自己往下翻。选项头一趟都选第一个，没走通就从最后一个岔口起换一条，像把每条路都走一遍；
        // 一场里又问到同一组选项（问完还能再问的），就往下选一个，不然出不来。
        sealed class Reader : ILinePresenter
        {
            readonly List<(int From, int Step, int Of)> path = new List<(int, int, int)>();
            readonly Dictionary<string, int> last = new Dictionary<string, int>();
            int at;

            public ILinePresenter Shown;            // 真的对话框
            public bool Posed;                      // 头一句正用真的对话框摆着，等拍照
            bool pose;
            public int Lines { get; private set; }
            public readonly List<string> Told = new List<string>();

            public void Begin(bool show)
            {
                at = 0;
                Lines = 0;
                last.Clear();
                Told.Clear();
                pose = show;
            }

            public void Forget() => path.Clear();

            // 换一条没走过的；都走过了是 false。
            public bool Next()
            {
                while (path.Count > 0)
                {
                    var (from, step, of) = path[path.Count - 1];
                    path.RemoveAt(path.Count - 1);
                    if (step + 1 >= of) continue;
                    path.Add((from, step + 1, of));
                    return true;
                }
                return false;
            }

            public async Awaitable PresentLine(LineInfo line, Func<bool> nextRequested, Func<bool> hurryRequested)
            {
                Lines++;
                Told.Add((line.Speaker != null ? line.Speaker + "：" : "") + line.Text);
                if (!pose)
                {
                    await Awaitable.NextFrameAsync();
                    return;
                }
                pose = false;
                Posed = true;
                await Shown.PresentLine(line, () => !Posed, () => true);
                Posed = false;
            }

            public async Awaitable<int> PresentOptions(string[] texts, bool[] available, Func<bool> cancelled)
            {
                await Awaitable.NextFrameAsync();
                var can = Enumerable.Range(0, texts.Length).Where(i => available[i]).ToList();
                if (can.Count == 0) return -1;
                var key = string.Join("|", texts);
                if (at >= path.Count) path.Add((last.TryGetValue(key, out var was) ? was + 1 : 0, 0, can.Count));
                var (from, step, _) = path[at++];
                var pick = (from + step) % can.Count;
                last[key] = pick;
                Told.Add("→ " + texts[can[pick]]);
                return can[pick];
            }
        }
    }
}
#endif
