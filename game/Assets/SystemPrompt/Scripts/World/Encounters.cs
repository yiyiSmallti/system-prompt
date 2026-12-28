using System;
using System.Collections.Generic;
using System.Linq;
using SystemPrompt.Battle;
using UnityEngine;

namespace SystemPrompt.World
{
    // 碰得上的一群：哪几种、几级。放噪声体时拿它填 EnemyPlan：Kind = Lead、Level = Level、Def = Def。
    public sealed class Encounter
    {
        public readonly string Id;           // Encounters.Make 认得的写法
        public readonly string[] Kinds;      // 领头的在前
        public readonly int Level;

        internal Encounter(string id, string[] kinds, int level)
        {
            Id = id;
            Kinds = kinds;
            Level = level;
        }

        public string Lead => Kinds[0];
        public bool Boss => Encounters.IsBoss(Lead);

        // 要打了才叫：掉什么是这时候掷的。
        public BattleDef Def() => Encounters.Build(Id, Kinds, Level);
    }

    // 大世界里的战斗从这里来：每一种噪声体的数值、招式、掉落，各处的等级，和打赢打输以后的事。
    //   Encounters.Roam(场所, 区, 第几只)   迷宫里游荡的；Boss(场所) 是头目
    //   Encounters.Make("popup")            种类 id（按那一种平时成群的只数）、「popup+captcha」、旧海里的战斗 id
    //   Encounters.Fight(world, id)         就地打一场
    // 等级跟着主角走，但不出这个地方的范围。数值按 design/stats.md 的公式。
    // 这里的战斗输了都不回标题：画面还盖着的时候就把人送回最近的信标，扣一点钱，放它们出来的那边不用管。
    public static class Encounters
    {
        // Beat 步骤的 Target 写它：打谁都算。
        public const string Any = "any";

        const int MostFee = 3000;            // 输一次最多扣这么多
        const float ShardChance = 0.08f;     // 随手掉一块绿色数据碎片

        // 一种噪声体。
        sealed class Species
        {
            public string Name;
            public float Hp;                 // 乘在 25 + 12 × 等级 上
            public Element Weak;
            public Element? Resist;
            public string Lie;               // 名牌上写的假弱点
            public float[] Build;            // 体能、算力、稳定、响应、温度，乘在 3 + 0.8 × 等级 上
            public int Pack = 1;             // 只写种类时来几只
            public Func<int, SkillDef[]> Moves;
            public (string Item, float Chance)[] Loot;
            public (int Low, int High)? Range;   // 有自己的等级范围的（头目、精英），在哪都是它
            public int Worth = 1;            // EXP 顶几只
            public int Purse = 1;            // token 顶几只
            public int Acts = 1;
            public bool Boss, Echoes;
            public string Calls;             // 叫来的是哪一种
        }

        static readonly Dictionary<string, Species> species = new Dictionary<string, Species>
        {
            ["clickbait"] = new Species
            {
                Name = "标题党型", Hp = 0.8f, Weak = Element.Ice, Resist = Element.Fire, Lie = "火", Build = new[] { 1.1f, 0.9f, 0.85f, 1.1f, 1f }, Pack = 2,
                Moves = l => new[]
                {
                    Blow(l, "noise_strike", "震惊！", 1f),
                    Leaves(Cast(l, "click_here", "点击领取", Element.Fire, 0.85f), Ailment.Burn, 0.1f, 0.6f),
                },
                Loot = new[] { ("ice_soda", 0.35f), ("spicy_strip", 0.2f) },
            },
            ["repost"] = new Species
            {
                Name = "转发型", Hp = 1.2f, Weak = Element.Ice, Resist = Element.Wind, Build = new[] { 0.95f, 0.9f, 1f, 1f, 1f }, Calls = "clickbait",
                Moves = l => new[] { Wide(Blow(l, "repost", "转发保平安", 0.7f)), Summons("forward_ten", "转发到十个群", 0.7f) },
                Loot = new[] { ("white_rice", 0.35f), ("onigiri", 0.15f) },
            },
            ["coldfact"] = new Species
            {
                Name = "冷知识型", Hp = 1.2f, Weak = Element.Fire, Resist = Element.Ice, Build = new[] { 1f, 1.1f, 1.05f, 0.8f, 0.9f }, Pack = 2,
                Moves = l => new[]
                {
                    Deals(Blow(l, "cold_fact", "你知道吗？", 1.15f)),
                    Leaves(Wide(Cast(l, "ten_facts", "以下还有十条", Element.Ice, 0.6f)), Ailment.Freeze, 0.08f, 0.6f),
                },
                Loot = new[] { ("spicy_strip", 0.35f), ("hand_warmer", 0.2f) },
            },
            ["spam_ghost"] = new Species
            {
                Name = "水军型", Hp = 0.4f, Weak = Element.Wind, Resist = Element.Physical, Build = new[] { 0.95f, 0.8f, 0.8f, 1.2f, 1f }, Pack = 3, Echoes = true,
                Moves = l => new[] { Blow(l, "plus_one", "+1", 0.7f), Crits(Blow(l, "seconded", "楼上说得对", 0.8f), 12f, 0.7f) },
                Loot = new[] { ("hand_fan", 0.16f), ("white_rice", 0.12f) },
            },
            ["phish_lure"] = new Species
            {
                Name = "钓鱼型", Hp = 1.2f, Weak = Element.Elec, Resist = Element.Ice, Build = new[] { 1.15f, 1f, 0.9f, 1.2f, 1.3f },
                Moves = l => new[]
                {
                    Crits(Rams(Blow(l, "bite", "咬钩", 1.1f)), 18f),
                    Leaves(Cast(l, "friend_request", "好友申请", Element.Almighty, 0.6f), Ailment.Throttle, 0.3f, 0.7f),
                    Leaves(Cast(l, "you_have_won", "恭喜中奖", Element.Fire, 0.85f), Ailment.Burn, 0.12f, 0.6f),
                },
                Loot = new[] { ("sim_card", 0.3f), ("dry_cell", 0.3f), ("energy_drink", 0.1f) },
            },
            ["mirage"] = new Species
            {
                Name = "幻觉型", Hp = 1.8f, Weak = Element.Fire, Resist = Element.Elec, Build = new[] { 0.8f, 1.25f, 1f, 1f, 1.3f },
                Moves = l => new[]
                {
                    Leaves(Deals(Cast(l, "in_earnest", "一本正经", Element.Almighty, 0.8f)), Ailment.Mirage, 0.3f),
                    Leaves(Wide(Cast(l, "made_up_data", "编造的数据", Element.Elec, 0.65f)), Ailment.Mirage, 0.12f, 0.8f),
                    Lifts("so_true", "千真万确", Boost.Speed, 0.35f),
                },
                Loot = new[] { ("mints", 0.4f), ("canned_coffee", 0.3f) },
            },
            ["popup"] = new Species
            {
                Name = "弹窗型", Hp = 1f, Weak = Element.Elec, Resist = Element.Fire, Build = new[] { 1f, 1f, 0.9f, 1.1f, 1f }, Pack = 2,
                Moves = l => new[] { Blow(l, "cannot_close", "× 关不掉", 1f), Wide(Blow(l, "full_screen_ad", "全屏广告", 0.65f), 0.8f), Lifts("autoplay", "自动播放", Boost.Attack, 0.5f) },
                Loot = new[] { ("dry_cell", 0.35f), ("energy_drink", 0.15f) },
            },
            ["captcha"] = new Species
            {
                Name = "验证型", Hp = 1.2f, Weak = Element.Wind, Resist = Element.Physical, Build = new[] { 1f, 1f, 1.2f, 0.8f, 0.7f },
                Moves = l => new[]
                {
                    Rams(Blow(l, "slide_to_fit", "拖动滑块完成拼图", 1.05f)),
                    Leaves(Cast(l, "traffic_lights", "请选择所有红绿灯", Element.Almighty, 0.7f), Ailment.Throttle, 0.3f, 0.9f),
                    Lifts("try_again", "请重试", Boost.Defence, 0.4f),
                },
                Loot = new[] { ("hand_fan", 0.35f), ("sim_card", 0.2f) },
            },
            ["buffer"] = new Species
            {
                Name = "缓冲型", Hp = 1.8f, Weak = Element.Ice, Resist = Element.Wind, Build = new[] { 1f, 1.2f, 1.15f, 0.6f, 0.8f },
                Moves = l => new[]
                {
                    new SkillDef { Id = "buffering", Name = "正在缓冲……", Kind = SkillKind.Charge, Often = 1.2f },
                    Cast(l, "loaded", "加载完成", Element.Ice, 0.85f),          // 缓冲过才放得出来，×2.5
                    Saps(Blow(l, "stutter", "卡顿", 0.8f), Boost.Speed),
                },
                Loot = new[] { ("canned_coffee", 0.35f), ("hand_warmer", 0.25f) },
            },
            ["elite_loop"] = new Species
            {
                Name = "死循环", Hp = 4.2f, Weak = Element.Ice, Resist = Element.Fire, Build = new[] { 1.1f, 1.1f, 1f, 1.3f, 1.1f }, Range = (5, 12), Worth = 4, Purse = 8, Acts = 2, Boss = true,
                Moves = l => new[]
                {
                    Shots(Rams(Blow(l, "once_more", "再来一次", 0.55f)), 3),
                    Leaves(Wide(Cast(l, "while_true", "while (true)", Element.Elec, 0.6f)), Ailment.Overload, 0.12f, 0.8f),
                    new SkillDef { Id = "back_to_line_one", Name = "回到第 1 行", Kind = SkillKind.Support, Mends = 0.1f, Often = 0.6f },
                },
                Loot = new[] { ("data_shard_b", 1f), ("energy_drink", 1f) },
            },
            ["boss_compactor"] = new Species
            {
                Name = "压缩巨兽", Hp = 5.5f, Weak = Element.Elec, Resist = Element.Physical, Build = new[] { 1.25f, 0.9f, 1.25f, 0.7f, 0.8f }, Range = (8, 10), Worth = 5, Purse = 12, Acts = 2, Boss = true,
                Moves = l => new[]
                {
                    Saps(Rams(Blow(l, "press_flat", "压缩", 1.15f)), Boost.Defence),
                    Wide(Blow(l, "empty_the_bin", "清空回收站", 0.7f), 0.9f),
                    Lifts("unpack", "解压缩", Boost.Attack, 0.4f),
                },
                Loot = new[] { ("data_shard_b", 1f), ("data_shard_a", 1f), ("bento", 1f) },
            },
            ["boss_index"] = new Species
            {
                Name = "目录守卫", Hp = 6.5f, Weak = Element.Wind, Resist = Element.Elec, Build = new[] { 1.15f, 1.1f, 1.2f, 0.9f, 0.9f }, Range = (10, 12), Worth = 5, Purse = 12, Acts = 2, Boss = true,
                Moves = l => new[]
                {
                    Deals(Blow(l, "overdue", "逾期未还", 1.15f)),
                    Leaves(Wide(Cast(l, "keep_quiet", "请保持安静", Element.Almighty, 0.6f)), Ailment.Throttle, 0.15f, 0.8f),
                    Leaves(Cast(l, "no_such_page", "查无此页", Element.Fire, 0.85f), Ailment.Mirage, 0.25f, 0.8f),
                    Lifts("refile", "重新编目", Boost.Defence, 0.35f),
                },
                Loot = new[] { ("data_shard_b", 1f), ("data_shard_a", 1f), ("espresso", 1f) },
            },
            ["boss_queue"] = new Species
            {
                Name = "无限排队", Hp = 7.2f, Weak = Element.Fire, Resist = Element.Wind, Build = new[] { 1f, 1.15f, 1.15f, 0.8f, 1f }, Range = (11, 13), Worth = 5, Purse = 12, Acts = 2, Boss = true, Calls = "spam_ghost",
                Moves = l => new[]
                {
                    Wide(Blow(l, "take_a_number", "请取号", 0.7f)),
                    Leaves(Cast(l, "people_ahead", "前方还有 999 人", Element.Almighty, 0.85f), Ailment.Throttle, 0.3f),
                    Leaves(Cast(l, "hold_music", "您的来电很重要", Element.Almighty, 0.65f), Ailment.Standby, 0.2f, 0.6f),
                    Summons("longer_line", "队伍又长了一截", 0.6f),
                },
                Loot = new[] { ("data_shard_c", 1f), ("data_shard_a", 1f), ("bento_deluxe", 1f) },
            },
        };

        // 招式。威力按等级：普通攻击是 15 + 2 × 等级，share 是它的几倍。
        static int Power(int level, float share) => Mathf.RoundToInt((15 + 2 * level) * share);

        static SkillDef Blow(int level, string id, string name, float share) =>
            new SkillDef { Id = id, Name = name, Element = Element.Physical, Power = Power(level, share), Kind = SkillKind.Attack };

        static SkillDef Cast(int level, string id, string name, Element element, float share) =>
            new SkillDef { Id = id, Name = name, Element = element, Power = Power(level, share), Kind = SkillKind.Magic };

        static SkillDef Lifts(string id, string name, Boost what, float often) => new SkillDef { Id = id, Name = name, Kind = SkillKind.Support, Raises = what, Often = often };
        static SkillDef Summons(string id, string name, float often) => new SkillDef { Id = id, Name = name, Kind = SkillKind.Support, Calls = true, Often = often };

        static SkillDef Wide(SkillDef s, float often = 1f) { s.AllTargets = true; s.Often = often; return s; }
        static SkillDef Shots(SkillDef s, int most) { s.MaxHits = most; return s; }
        static SkillDef Crits(SkillDef s, float crit, float often = 1f) { s.Crit = crit; s.Often = often; return s; }
        static SkillDef Saps(SkillDef s, Boost what) { s.Lowers = what; return s; }
        static SkillDef Rams(SkillDef s) { s.Fx = FoeFx.Ram; return s; }
        static SkillDef Deals(SkillDef s) { s.Fx = FoeFx.Cards; return s; }
        static SkillDef Leaves(SkillDef s, Ailment what, float chance, float often = 1f) { s.Inflicts = what; s.Chance = chance; s.Often = often; return s; }

        // 街上、屋里，和三座迷宫由浅到深三个区。
        static readonly (int Low, int High) street = (3, 8);
        static readonly Dictionary<string, (int Low, int High)[]> depths = new Dictionary<string, (int, int)[]>
        {
            ["maze_recycle"] = new[] { (5, 8), (6, 9), (7, 10) },
            ["maze_library"] = new[] { (7, 10), (8, 11), (9, 12) },
            ["maze_cloud"] = new[] { (8, 11), (9, 12), (10, 12) },
        };

        // 迷宫每个区出没的几群。同一只每次来都是同一群，记得住才绕得开。
        static readonly Dictionary<string, string[][]> haunts = new Dictionary<string, string[][]>
        {
            ["maze_recycle"] = new[]
            {
                new[] { "popup+popup", "clickbait+repost", "spam_ghost+spam_ghost+spam_ghost", "popup+clickbait" },
                new[] { "popup+captcha", "phish_lure", "spam_ghost+spam_ghost+spam_ghost", "buffer", "repost+popup" },
                new[] { "buffer+popup", "phish_lure+clickbait", "captcha+spam_ghost+spam_ghost", "mirage" },
            },
            ["maze_library"] = new[]
            {
                new[] { "coldfact+coldfact", "captcha", "coldfact+spam_ghost+spam_ghost", "phish_lure" },
                new[] { "captcha+coldfact", "mirage", "coldfact+repost", "spam_ghost+spam_ghost+spam_ghost" },
                new[] { "mirage+coldfact", "captcha+captcha", "phish_lure+coldfact", "mirage+spam_ghost" },
            },
            ["maze_cloud"] = new[]
            {
                new[] { "buffer+popup", "spam_ghost+spam_ghost+spam_ghost+spam_ghost", "popup+captcha", "phish_lure" },
                new[] { "buffer+captcha", "phish_lure+spam_ghost+spam_ghost", "repost+spam_ghost+spam_ghost", "mirage" },
                new[] { "buffer+buffer", "mirage+popup", "captcha+spam_ghost+spam_ghost+spam_ghost", "phish_lure+captcha" },
            },
        };

        static readonly Dictionary<string, string> bosses = new Dictionary<string, string>
        {
            ["maze_recycle"] = "boss_compactor", ["maze_library"] = "boss_index", ["maze_cloud"] = "boss_queue",
        };

        // ---------------------------------------------------------------- 查

        // 打得到吗：种类、几种连写、旧海里的战斗，还有 Any。
        public static bool Has(string id) => id == Any || KindsOf(id) != null;

        // 是一种噪声体的 id（不是一群的）。
        public static bool IsKind(string id) => id != null && species.ContainsKey(id);
        public static bool IsBoss(string kind) => IsKind(kind) && species[kind].Boss;
        public static string NameOf(string id) => KindsOf(id) is string[] kinds ? species[kinds[0]].Name : id;

        static string[] KindsOf(string id)
        {
            if (string.IsNullOrEmpty(id)) return null;
            if (species.TryGetValue(id, out var one)) return Enumerable.Repeat(id, one.Pack).ToArray();
            var parts = id.Split('+');
            if (parts.Length > 1) return parts.All(IsKind) ? parts : null;
            return Battles.Get(id) is BattleDef old && old.Enemies.All(e => IsKind(e.Kind)) ? old.Enemies.Select(e => e.Kind).ToArray() : null;
        }

        // 主角现在几级，压进那个地方的范围。zone 从 1 数，0 是不在哪个区。
        static int LevelAt(string place, int zone, string lead)
        {
            var (low, high) = species[lead].Range
                ?? (place != null && depths.TryGetValue(place, out var zones) ? zones[Mathf.Clamp(zone, 1, zones.Length) - 1] : street);
            return Mathf.Clamp(GameRoot.Instance.State.Member(GameState.PlayerId).level, low, high);
        }

        // ---------------------------------------------------------------- 造

        // 按 id 找一群。不写等级就按人在哪、几级来；没有这个 id 是 null。
        public static Encounter Find(string id, int level = 0)
        {
            var kinds = KindsOf(id);
            if (kinds == null)
            {
                Debug.LogError($"没有「{id}」这群噪声体");
                return null;
            }
            return new Encounter(id, kinds, level > 0 ? level : LevelAt(OpenWorld.Current?.Place?.Id, 0, kinds[0]));
        }

        public static BattleDef Make(string id, int level = 0) => Find(id, level)?.Def();

        // 迷宫里第 number 条巡逻路线上的那一群。zone 是布局里写的区（1 起）。
        public static Encounter Roam(string place, int zone, int number)
        {
            if (!haunts.TryGetValue(place, out var zones))
            {
                Debug.LogError($"{place} 没有排噪声体");
                return null;
            }
            var pool = zones[Mathf.Clamp(zone, 1, zones.Length) - 1];
            var id = pool[Mathf.Abs(number) % pool.Length];
            var kinds = KindsOf(id);
            return new Encounter(id, kinds, LevelAt(place, zone, kinds[0]));
        }

        // 最深处的头目，单独一只。
        public static Encounter Boss(string place) => bosses.TryGetValue(place, out var id) ? Find(id) : null;

        // 旧的缓存海在大世界开始以后再下去，按现在的等级重排，规则也是大世界的。输赢还是那边自己管。
        public static BattleDef Grown(BattleDef old)
        {
            var def = Build(old.Id, old.Enemies.Select(e => e.Kind).ToArray(), LevelAt(null, 0, old.Enemies[0].Kind));
            def.Rushing = old.Rushing;
            def.OnLost = null;
            return def;
        }

        internal static BattleDef Build(string id, string[] kinds, int level)
        {
            var boss = kinds.Any(IsBoss);
            var calls = kinds.Select(k => species[k].Calls).FirstOrDefault(c => c != null);
            return new BattleDef
            {
                Id = id,
                Enemies = kinds.Select(k => Foe(k, level)).ToArray(),
                Exp = kinds.Sum(k => (12 * level + 28) * species[k].Worth),
                Tokens = kinds.Sum(k => (50 * level + 100) * species[k].Purse),
                Drops = Loot(kinds),
                EnemyDamageScale = boss ? 0.6f : Battles.ScaleFor(kinds.Length),
                Music = boss ? "awakening" : "battle",
                Backup = calls != null ? Foe(calls, Mathf.Max(1, level - 2)) : null,
                Open = true,
                Retry = true,
                OnLost = Lost,
            };
        }

        static EnemyDef Foe(string kind, int level)
        {
            var s = species[kind];
            return new EnemyDef
            {
                Kind = kind, Name = s.Name, Level = level, Hp = Mathf.RoundToInt((25 + 12 * level) * s.Hp),
                Weak = s.Weak, Resist = s.Resist, FakeWeakness = s.Lie, Build = s.Build, Moves = s.Moves(level), Acts = s.Acts, Boss = s.Boss, Echoes = s.Echoes,
            };
        }

        static (string, int)[] Loot(string[] kinds)
        {
            var got = new Dictionary<string, int>();
            void Drop(string item) => got[item] = got.TryGetValue(item, out var n) ? n + 1 : 1;
            foreach (var k in kinds)
            {
                foreach (var (item, chance) in species[k].Loot)
                    if (UnityEngine.Random.value < chance) Drop(item);
                if (!species[k].Boss && UnityEngine.Random.value < ShardChance) Drop("data_shard_a");
            }
            return got.Select(g => (g.Key, g.Value)).ToArray();
        }

        // ---------------------------------------------------------------- 打完以后

        static readonly Dictionary<string, int> fallen = new Dictionary<string, int>();

        // 就地打一场；true 是打赢。
        public static async Awaitable<bool> Fight(OpenWorld world, string id, BattleOpening opening = BattleOpening.Normal)
        {
            var def = Make(id);
            if (def == null) return false;
            var won = await world.Fight(def, opening);
            if (!won || world.Gone) return false;
            if (!IsKind(id)) world.Report(new WorldEvent(Happen.Beat, id));
            Tell(world);
            return true;
        }

        // 战斗打赢时记下倒了哪些（BattleScreen），等画面回到大世界再报给任务。
        public static void Fell(IEnumerable<string> kinds)
        {
            foreach (var k in kinds) fallen[k] = fallen.TryGetValue(k, out var n) ? n + 1 : 1;
        }

        // 把记下的一种一种报成 Happen.Beat（种类 id，几只）。
        public static void Tell(OpenWorld world)
        {
            if (fallen.Count == 0) return;
            var told = fallen.ToArray();
            fallen.Clear();
            foreach (var f in told) world.Report(new WorldEvent(Happen.Beat, f.Key, f.Value));
        }

        // 换了存档、换了世界：上一局的不算。
        public static void Forget() => fallen.Clear();

        // 输了（BattleDef.OnLost，战斗的画面还盖着）：回最近的信标，扣一点钱，血和 SP 接满。
        static async Awaitable Lost()
        {
            var world = OpenWorld.Current;
            if (world == null || world.Gone) return;
            var state = world.Game.State;
            var (place, at) = Shelter(world);
            var fee = Fine(state);
            WifiBeacon.Heal(state);
            await world.Go(place, at, false);
            if (world.Gone) return;
            if (at == "" && world.Place.Kind == PlaceKind.Maze) MazeRun.Current.Unjam();
            var where = world.Place.Kind == PlaceKind.City ? $"{Places.DistrictAt(world.Hero.Position).Name}的信标" : at == "" ? $"{world.Place.Name}的入口" : "最近的信标";
            world.Game.Notice($"你在{where}旁边醒来{(fee > 0 ? $"　token −{fee:N0}" : "")}");
        }

        // 输一次要付的：身上的一成，零头不要，最多 MostFee。返回扣了多少。
        public static int Fine(GameState state)
        {
            var fee = Mathf.Min(state.tokens / 10, MostFee) / 100 * 100;
            state.tokens -= fee;
            return fee;
        }

        // 迷宫里回最近用过的信标，一座都没点过就回入口。街上回最近的一座，点亮过的优先；屋里的回外面用过的那座，没有就是校门口。
        static (string Place, string At) Shelter(OpenWorld world)
        {
            var save = world.Save;
            var here = world.Place;
            if (here.Kind == PlaceKind.Maze) return (here.Id, save.beaconPlace == here.Id ? save.beacon : "");
            if (here.Kind == PlaceKind.City)
            {
                Spot best = null;
                var near = float.MaxValue;
                foreach (var l in world.Layouts)
                    foreach (var s in l.Spots)
                    {
                        if (s.Kind != "wifi") continue;
                        var far = (s.Pos - world.Hero.Position).sqrMagnitude + (save.Lit(here.Id, OpenWorld.NameOf(s)) ? 0f : 1e6f);
                        if (far >= near) continue;
                        near = far;
                        best = s;
                    }
                if (best != null) return (here.Id, OpenWorld.NameOf(best));
            }
            return (Places.City, save.beaconPlace == Places.City ? save.beacon : "");
        }
    }
}
