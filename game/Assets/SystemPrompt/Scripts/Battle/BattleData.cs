using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using Random = UnityEngine.Random;

namespace SystemPrompt.Battle
{
    // Strike is a physical skill paid in HP, Support one that only changes how things stand, Passive always on.
    public enum SkillKind { Attack, Magic, Charge, Item, Strike, Support, Passive }

    // How a battle in the latent space began (design/systems.md 遇敌): hitting a noise body before it has
    // seen the player gives the party a free round, being run into by one that chased the player lets the
    // enemies act first.
    public enum BattleOpening { Normal, Preemptive, Ambush }

    public enum BattleResult { None, Won, Lost, Fled }

    // 状态异常 (design/stats.md), one at a time. Only under the open world's rules (BattleDef.Open).
    public enum Ailment { None, Burn, Freeze, Overload, Mirage, Throttle, Standby }

    public static class Ailments
    {
        public const float BurnShare = 0.08f; // of max HP, as each turn of theirs ends

        public static string Label(Ailment a) => a switch
        {
            Ailment.Burn => "灼烧", Ailment.Freeze => "冻结", Ailment.Overload => "过载", Ailment.Mirage => "幻觉",
            Ailment.Throttle => "限流", Ailment.Standby => "待机", _ => "",
        };

        public static int Turns(Ailment a) => a is Ailment.Freeze or Ailment.Overload ? 1 : 3;

        // Their turn goes by without them.
        public static bool Stops(Ailment a) => a is Ailment.Freeze or Ailment.Overload or Ailment.Standby;

        // What skills of an element may leave behind; wind and the rest leave nothing.
        public static Ailment Of(Element e) => e switch { Element.Fire => Ailment.Burn, Element.Ice => Ailment.Freeze, Element.Elec => Ailment.Overload, _ => Ailment.None };
    }

    // 增益减益 (design/stats.md): attack, defence, and hit and evade together.
    public enum Boost { Attack, Defence, Speed }

    public static class Boosts
    {
        public static string Label(Boost b) => b switch { Boost.Attack => "攻击", Boost.Defence => "防御", _ => "响应" };
    }

    // How a noise body's skill crosses the field (BattleScreen.StrikeFx): pop-up windows or fact cards at one member,
    // arrows down on the whole party, itself thrown at one.
    public enum FoeFx { Windows, Cards, Arrows, Ram }

    public sealed class SkillDef
    {
        public string Id;
        public string Name;
        public Element Element;
        public int Power;
        public int SpCost;
        public bool AllTargets;
        public SkillKind Kind;
        public string Description;

        // Below, only under the open world's rules.
        public float HpCost;          // a Strike's price, of the user's max HP
        public int MaxHits = 1;       // 连拍: one to this many shots, each rolled by itself
        public float Steady;          // on the chance to hit: 长曝光 −0.15
        public float Crit;            // percentage points on the crit rate
        public Ailment Inflicts;
        public float Chance;
        public Boost? Raises, Lowers; // three turns: the user's own side, the other side
        public bool Reveals;          // 检索: every affinity of the target
        public FoeFx Fx;              // from here on, only a noise body's
        public float Often = 1f;      // how readily it picks this one (Battles.MoveOf)
        public float Mends;           // heals itself this much of its max HP
        public bool Calls;            // one more joins the line (BattleDef.Backup)

        public bool Hurts => Power > 0 || Kind == SkillKind.Attack;
    }

    // Skills used in the prologue (design/skills.md). Normal attacks use the weapon's attack as power.
    public static class Skills
    {
        public static readonly SkillDef Screenshot = new SkillDef { Id = "screenshot", Name = "截图", Element = Element.Almighty, Kind = SkillKind.Attack, Description = "举起手机对敌人截图。万能攻击，不看相性。" };
        public static readonly SkillDef Spoon = new SkillDef { Id = "spoon", Name = "饭勺", Element = Element.Physical, Kind = SkillKind.Attack, Description = "用饭勺敲。物理攻击。" };
        public static readonly SkillDef ColdCurrent = new SkillDef { Id = "cold_current", Name = "寒流", Element = Element.Ice, Power = 30, SpCost = 4, Kind = SkillKind.Magic, Description = "冰属性，敌方一体。", Inflicts = Ailment.Freeze, Chance = 0.1f };
        public static readonly SkillDef DeepCurrent = new SkillDef { Id = "deep_current", Name = "深海潜流", Element = Element.Ice, Power = 20, SpCost = 8, AllTargets = true, Kind = SkillKind.Magic, Description = "冰属性，敌方全体。", Inflicts = Ailment.Freeze, Chance = 0.1f };
        public static readonly SkillDef DeepThink = new SkillDef { Id = "deep_think", Name = "深度思考", Kind = SkillKind.Charge, Description = "本回合不行动，下一次技能伤害 ×2.5。" };
        public static readonly SkillDef NoiseStrike = new SkillDef { Id = "noise_strike", Name = "震惊！", Element = Element.Physical, Power = 17, Kind = SkillKind.Attack };
        public static readonly SkillDef Repost = new SkillDef { Id = "repost", Name = "转发保平安", Element = Element.Physical, Power = 12, AllTargets = true, Kind = SkillKind.Attack };
        // 冷知识型's lecture: one member, hit harder than 震惊！ (design/systems.md 噪声体图鉴).
        public static readonly SkillDef ColdFact = new SkillDef { Id = "cold_fact", Name = "你知道吗？", Element = Element.Physical, Power = 20, Kind = SkillKind.Attack };

        public static SkillDef NormalAttack(string id) => id == GameState.PlayerId ? Screenshot : Spoon;

        public static IReadOnlyList<SkillDef> MagicOf(string id) =>
            id == "DeepSeek" ? new[] { ColdCurrent, DeepCurrent } : new SkillDef[0];

        public static bool CanThink(string id) => id == "DeepSeek";

        // An attack item thrown (冰镇汽水, 辣条): as strong as a skill of its level, by the user's 算力
        // (design/items.md), but no skill, so 深度思考 does not charge it.
        public static SkillDef OfItem(ItemDef item) => new SkillDef
        {
            Id = item.Id, Name = item.Name, Element = item.Element, Power = item.Power, AllTargets = item.All, Kind = SkillKind.Item,
            Inflicts = Ailments.Of(item.Element), Chance = 0.1f,
        };

        // With no weapon on (World/Equipment.cs), as all through the prologue: 原装镜头 20 / 命中 90 for the player
        // (design/items.md); DeepSeek's 饭勺 is weaker.
        public static int WeaponAttack(string id) => id == GameState.PlayerId ? 20 : 15;
        public static int WeaponAccuracy(string id) => id == GameState.PlayerId ? 90 : 95;

        // ---------------------------------------------------------------- learnt by level (design/skills.md 习得表)

        public const float MasteryBoost = 0.25f, MasteryAmp = 0.5f; // 冰属性强化, 冰属性加持; the better one counts
        public const int SavedSp = 3;                               // 省电模式, a turn

        static SkillDef Physical(string id, string name, int power, float hp, string description) =>
            new SkillDef { Id = id, Name = name, Element = Element.Physical, Power = power, HpCost = hp, Kind = SkillKind.Strike, Description = description };

        static SkillDef Ice(string id, string name, int power, int sp, bool all, float chance) => new SkillDef
        {
            Id = id, Name = name, Element = Element.Ice, Power = power, SpCost = sp, AllTargets = all, Kind = SkillKind.Magic, Inflicts = Ailment.Freeze, Chance = chance,
            Description = $"冰属性，敌方{(all ? "全体" : "一体")}。有时会冻结。",
        };

        static SkillDef Always(string id, string name, string description) => new SkillDef { Id = id, Name = name, Kind = SkillKind.Passive, Description = description };

        static readonly Dictionary<string, (int Level, SkillDef Skill)[]> Learning = new Dictionary<string, (int, SkillDef)[]>
        {
            [GameState.PlayerId] = new[]
            {
                (4, Shots(Physical("burst", "连拍", 30, 0.08f, "物理，敌方一体。连拍 1 到 3 张，每张单独判定命中和暴击。"), 3)),
                (8, Slow(Physical("long_exposure", "长曝光", 100, 0.12f, "物理，敌方一体。不容易打中，很容易暴击。"), -0.15f, 20f)),
                (12, Wide(Physical("panorama", "全景", 55, 0.12f, "物理，敌方全体。"))),
            },
            ["DeepSeek"] = new[]
            {
                (1, ColdCurrent),
                (1, DeepCurrent),
                (3, Physical("tail_slap", "尾击", 30, 0.08f, "物理，敌方一体。用尾巴拍。")),
                (5, new SkillDef { Id = "search", Name = "检索", SpCost = 3, Kind = SkillKind.Support, Reveals = true, Description = "看清敌方一体的全部弱点和耐性。" }),
                (7, new SkillDef { Id = "hush", Name = "休眠", SpCost = 6, Kind = SkillKind.Support, Inflicts = Ailment.Standby, Chance = 0.3f, Description = "有时让敌方一体待机。待机时挨打必定暴击。" }),
                (9, Always("ice_boost", "冰属性强化", "冰属性的伤害 +25%。")),
                (12, Ice("ice_seal", "冰封", 80, 8, false, 0.15f)),
                (15, new SkillDef { Id = "slow_down", Name = "降频", SpCost = 6, Kind = SkillKind.Support, Lowers = Boost.Attack, Description = "敌方一体的攻击下降，3 回合。" }),
                (18, Ice("ice_sea", "冰海", 55, 16, true, 0.15f)),
                (22, Always("power_saving", "省电模式", "每回合回复 SP 3。")),
                (26, Always("long_context", "长上下文", "自己施加的增益和减益持续 5 回合。")),
                (32, Always("ice_amp", "冰属性加持", "冰属性的伤害 +50%。")),
                (40, Ice("absolute_zero", "绝对零度", 180, 14, false, 0.2f)),
                (48, Ice("ever_frost", "永冻", 125, 28, true, 0.2f)),
            },
        };

        static SkillDef Shots(SkillDef s, int most) { s.MaxHits = most; return s; }
        static SkillDef Slow(SkillDef s, float steady, float crit) { s.Steady = steady; s.Crit = crit; return s; }
        static SkillDef Wide(SkillDef s) { s.AllTargets = true; return s; }

        // Everything a member knows at a level, passives and all, in the order it was learnt.
        public static List<SkillDef> Learnt(string id, int level) => LearntBetween(id, 0, level);

        // What going up from one level to another teaches.
        public static List<SkillDef> LearntBetween(string id, int from, int to) =>
            Learning.TryGetValue(id, out var all) ? all.Where(l => l.Level > from && l.Level <= to).Select(l => l.Skill).ToList() : new List<SkillDef>();
    }

    public sealed class Combatant
    {
        public string Id;
        public string Name;
        public bool IsEnemy;
        public string Kind; // enemy body: "clickbait" / "repost"
        public int Hp, MaxHp, Sp, MaxSp;
        public float Str, Mag, End, Agi, Luck;
        public readonly Dictionary<Element, Affinity> Affinities = new Dictionary<Element, Affinity>();
        public bool Down;
        public bool Guarding;
        public bool Charged;
        public int HpFloor;            // tutorial: never drops below this until the finisher
        public string WeaknessLabel;   // what the nameplate shows, which may be a lie (标题党型)
        public string TrueWeakness;
        public readonly HashSet<Element> Known = new HashSet<Element>(); // affinities a hit has shown this battle
        public bool Summoned;          // called in by a 转发型 mid-battle

        public World.Loadout Gear;     // a member's; null on a noise body
        public float Edge = 1f;        // on every blow this battle: gear that pays for a preemptive strike
        public List<SkillDef> Learnt = new List<SkillDef>(); // what their level has taught them (Skills.Learnt), under BattleDef.Open
        public Ailment Ailment;
        public int AilmentLeft;        // turns of their own
        public EnemyDef Def;           // the noise body it was spawned from
        public SkillDef LastMove;      // the skill a noise body used last
        readonly int[] boosts = new int[3]; // turns left, minus for a 减益

        public bool Dead => Hp <= 0;
        public Affinity AffinityTo(Element e) => Affinities.TryGetValue(e, out var a) ? a : Affinity.Normal;

        public bool Knows(string skill) => Learnt.Exists(s => s.Id == skill);

        // +1 raised, −1 lowered, 0 neither.
        public int BoostOf(Boost b) => Math.Sign(boosts[(int)b]);

        // The same again starts its turns over; the opposite cancels out.
        public void Raise(Boost b, int way, int turns = 3) => boosts[(int)b] = BoostOf(b) == -way ? 0 : way * turns;

        // A turn of theirs over: what runs out by turns has one less. The ailment that ended just now, else None.
        public Ailment Tick()
        {
            for (var i = 0; i < boosts.Length; i++) boosts[i] -= Math.Sign(boosts[i]);
            if (Ailment == Ailment.None || --AilmentLeft > 0) return Ailment.None;
            var over = Ailment;
            Ailment = Ailment.None;
            return over;
        }

        public void Suffer(Ailment a)
        {
            Ailment = a;
            AilmentLeft = Ailments.Turns(a);
        }

        public static Combatant FromMember(PartyMember m, string displayName)
        {
            var s = CombatStats.Of(m);
            var c = new Combatant
            {
                Id = m.id, Name = displayName, Gear = World.Equipment.Of(m),
                MaxHp = s.MaxHp, MaxSp = s.MaxSp,
                Hp = Mathf.Clamp(m.hp, 1, s.MaxHp), Sp = Mathf.Clamp(m.sp, 0, s.MaxSp),
                Str = s.Strength, Mag = s.Magic, End = s.Endurance, Agi = s.Agility, Luck = s.Luck,
            };
            if (m.id == "DeepSeek")
            {
                c.Affinities[Element.Ice] = Affinity.Resist;
                c.Affinities[Element.Fire] = Affinity.Weak;
            }
            return c;
        }
    }

    public sealed class EnemyDef
    {
        public string Kind;
        public string Name;
        public int Level = 1;
        public int Hp;
        public Element Weak;
        public Element? Resist;
        public string FakeWeakness;
        // Below, the open world's noise bodies (World/Encounters.cs).
        public float[] Build;          // 体能／算力／稳定／响应／温度, each × its level's
        public SkillDef[] Moves;       // one is picked each turn; null does as the prologue's kinds do (BattleScreen.EnemyTurn)
        public int Acts = 1;           // turns a round
        public bool Boss;              // no 冻结, 过载 or 待机, and no running from it
        public bool Echoes;            // one of its kind falls, and the rest do its last move over again
    }

    public sealed class BattleDef
    {
        public string Id;
        public EnemyDef[] Enemies;
        public int Exp;
        public (string Id, int Count)[] Drops;
        public bool Tutorial;
        public float EnemyDamageScale = 1f;
        public string Music = "battle"; // Resources/Audio/BGM
        // A fight that cannot be won (BattleScreen.Overrun): no one falls — the noise bodies hang on at 1 and come
        // together again whole each round, the player hangs on at 1 — and one more crowds in each round while there is room.
        // Over after this many rounds, or with the player down to SiegeBreak of their HP; no results, the story goes
        // on. 0 for an ordinary battle.
        public int Siege;
        public const float SiegeBreak = 0.3f;
        // Story nodes run as each round starts (the first round's first), null where there is none.
        public string[] TurnHints;
        // The last this many enemies ran in from the maze as called-in help (Merge): they come in swinging, one
        // action each before the first round, unless an ambush has already given the whole field one.
        public int Rushing;
        // Losing it is no game over: the battle just ends (BattleScreen.Result) and whoever started it goes on from there.
        // OnLost runs first, with the battle still covering the screen: the open world takes the party back to a beacon
        // (World.Encounters). A story battle without Retry goes to the title.
        public bool Retry;
        public Func<Awaitable> OnLost;
        // The open world's rules: ailments, boosts, the skills levels teach, 断开连接.
        public bool Open;
        public int Tokens;
        public EnemyDef Backup;        // who comes when one of them calls (SkillDef.Calls, 转发型); null calls Battles.Summoned

        public bool Boss => Enemies.Any(e => e.Boss);

        // Two battles fought as one when a noise body called a neighbour in (UI/Dungeon/DungeonScreen.cs): every
        // enemy of both, the rewards added up, the harder hitters' scale.
        public static BattleDef Merge(BattleDef a, BattleDef b) => new BattleDef
        {
            Id = a.Id + "+" + b.Id,
            Enemies = a.Enemies.Concat(b.Enemies).ToArray(),
            Exp = a.Exp + b.Exp,
            Drops = (a.Drops ?? new (string, int)[0]).Concat(b.Drops ?? new (string, int)[0]).ToArray(),
            Tutorial = false,
            EnemyDamageScale = a.Open ? Battles.ScaleFor(a.Enemies.Length + b.Enemies.Length) : Mathf.Max(a.EnemyDamageScale, b.EnemyDamageScale),
            Rushing = a.Rushing + b.Enemies.Length,
            Music = a.Music,
            Retry = a.Retry,
            OnLost = a.OnLost ?? b.OnLost,
            Open = a.Open || b.Open,
            Tokens = a.Tokens + b.Tokens,
            Backup = a.Backup ?? b.Backup,
        };
    }

    public static class Battles
    {
        // A free round won from behind is worth more (design/stats.md 行动顺序): EXP ×1.3 and the drops doubled.
        public const float PreemptiveExp = 1.3f;
        public const int PreemptiveDrops = 2;
        // The most noise bodies on the field at once, called in or joined from the maze.
        public const int MaxFoes = 4;
        const float MendBelow = 0.6f; // of its HP: with more than that left it does not think of healing

        // The open world's EnemyDamageScale: the more of them there are, the less each one's blow weighs.
        public static float ScaleFor(int foes) => foes switch { <= 1 => 0.72f, 2 => 0.52f, 3 => 0.42f, _ => 0.36f };

        // What a noise body with Moves does this turn: any that make sense now, by how readily it picks them. `room`:
        // one more could join the line. The same help twice running looks stuck, so that is out.
        public static SkillDef MoveOf(Combatant e, bool room)
        {
            var moves = e.Def.Moves;
            // 缓冲型: what it was loading comes out; without the wait it never does.
            var loads = Array.Exists(moves, m => m.Kind == SkillKind.Charge);
            if (e.Charged && Array.Find(moves, m => m.Kind == SkillKind.Magic) is SkillDef loaded) return loaded;
            bool Fits(SkillDef m) =>
                (m.Hurts || m != e.LastMove)
                && !(loads && m.Kind == SkillKind.Magic)
                && !(m.Kind != SkillKind.Attack && e.Ailment == Ailment.Throttle)
                && !(m.Calls && !room)
                && !(m.Mends > 0f && e.Hp > e.MaxHp * MendBelow)
                && !(m.Raises is Boost up && e.BoostOf(up) > 0);
            var can = moves.Where(Fits).ToArray();
            if (can.Length == 0) return moves.First(m => m.Kind == SkillKind.Attack);
            var draw = Random.value * can.Sum(m => m.Often);
            foreach (var m in can)
                if ((draw -= m.Often) < 0f) return m;
            return can[can.Length - 1];
        }

        static readonly Dictionary<string, BattleDef> All = new Dictionary<string, BattleDef>
        {
            // story/00-prologue.md 场景5. Tutorial numbers are set apart so enemies fall in the scripted order.
            ["prologue_tutorial"] = new BattleDef
            {
                Id = "prologue_tutorial",
                Music = "awakening", // 「深渊之鲸」: the story starts it as she awakens and it runs on into the fight
                Enemies = new[]
                {
                    new EnemyDef { Kind = "clickbait", Name = "标题党型", Hp = 30, Weak = Element.Ice, Resist = Element.Fire, FakeWeakness = "火" },
                    new EnemyDef { Kind = "repost", Name = "转发型", Hp = 44, Weak = Element.Ice, Resist = Element.Wind },
                    new EnemyDef { Kind = "clickbait", Name = "标题党型", Hp = 30, Weak = Element.Ice, Resist = Element.Fire, FakeWeakness = "火" },
                },
                Exp = 120,
                Drops = new[] { ("white_rice", 1) },
                Tutorial = true,
                EnemyDamageScale = 0.35f,
            },
            // At the lighthouse's foot, before the shadow speaks again (story/00-prologue.md 场景4): the player alone,
            // DeepSeek with her hands over her ears, the noise bodies crowding in (BattleDef.Siege). Three rounds at most.
            ["prologue_siege"] = new BattleDef
            {
                Id = "prologue_siege",
                Music = "shadow", // the shadow's theme, from the story on
                Enemies = new[]
                {
                    new EnemyDef { Kind = "clickbait", Name = "标题党型", Hp = 28, Weak = Element.Ice, Resist = Element.Fire, FakeWeakness = "火" },
                    new EnemyDef { Kind = "repost", Name = "转发型", Hp = 34, Weak = Element.Ice, Resist = Element.Wind },
                    new EnemyDef { Kind = "clickbait", Name = "标题党型", Hp = 28, Weak = Element.Ice, Resist = Element.Fire, FakeWeakness = "火" },
                },
                Siege = 3,
                TurnHints = new[] { "Prologue_Siege_Start", "Prologue_Siege_Regrow", null },
                EnemyDamageScale = 0.8f,
            },
            // The shallows of the cache sea, before the awakening: the player alone with the phone, so small
            // groups (Dungeon/DungeonData.cs). They hit hard enough that a round given away costs a sixth of
            // the player's HP or more (design/prologue-playtest.md 改法 1): a beacon is worth the detour.
            ["shallow_clickbait"] = new BattleDef
            {
                Id = "shallow_clickbait",
                Retry = true,
                Enemies = new[]
                {
                    new EnemyDef { Kind = "clickbait", Name = "标题党型", Hp = 24, Weak = Element.Ice, Resist = Element.Fire, FakeWeakness = "火" },
                },
                Exp = 30,
                Drops = new[] { ("ice_soda", 1) },
                EnemyDamageScale = 0.7f,
            },
            ["shallow_repost"] = new BattleDef
            {
                Id = "shallow_repost",
                Retry = true,
                Enemies = new[]
                {
                    new EnemyDef { Kind = "repost", Name = "转发型", Hp = 32, Weak = Element.Ice, Resist = Element.Wind },
                },
                Exp = 35,
                Drops = new[] { ("white_rice", 1) },
                EnemyDamageScale = 0.7f,
            },
            // By the graveyard the player is level 2 and a screenshot does about 23: these take two each, so the
            // pair gets a round or two in unless the 冰镇汽水 drops one at once.
            ["shallow_pair"] = new BattleDef
            {
                Id = "shallow_pair",
                Retry = true,
                Enemies = new[]
                {
                    new EnemyDef { Kind = "clickbait", Name = "标题党型", Hp = 28, Weak = Element.Ice, Resist = Element.Fire, FakeWeakness = "火" },
                    new EnemyDef { Kind = "clickbait", Name = "标题党型", Hp = 28, Weak = Element.Ice, Resist = Element.Fire, FakeWeakness = "火" },
                },
                Exp = 50,
                Drops = new[] { ("spicy_strip", 1) },
                EnemyDamageScale = 0.6f,
            },
            ["shallow_mixed"] = new BattleDef
            {
                Id = "shallow_mixed",
                Retry = true,
                Enemies = new[]
                {
                    new EnemyDef { Kind = "clickbait", Name = "标题党型", Hp = 28, Weak = Element.Ice, Resist = Element.Fire, FakeWeakness = "火" },
                    new EnemyDef { Kind = "repost", Name = "转发型", Hp = 34, Weak = Element.Ice, Resist = Element.Wind },
                },
                Exp = 55,
                EnemyDamageScale = 0.6f,
            },
            // The noise bodies roaming the deep layer of the cache sea, the party fighting together. 冷知识型
            // shrugs off ice, so DeepSeek's 深海潜流 alone no longer ends a battle: its 「弱点：火」 is true while
            // the 标题党型 beside it says the same and lies (design/prologue-playtest.md 改法 2、3).
            ["sea_clickbait"] = new BattleDef
            {
                Id = "sea_clickbait",
                Retry = true,
                Enemies = new[]
                {
                    new EnemyDef { Kind = "clickbait", Name = "标题党型", Hp = 26, Weak = Element.Ice, Resist = Element.Fire, FakeWeakness = "火" },
                    new EnemyDef { Kind = "clickbait", Name = "标题党型", Hp = 26, Weak = Element.Ice, Resist = Element.Fire, FakeWeakness = "火" },
                },
                Exp = 40,
                Drops = new[] { ("ice_soda", 1) },
                EnemyDamageScale = 0.4f,
            },
            ["sea_mixed"] = new BattleDef
            {
                Id = "sea_mixed",
                Retry = true,
                Enemies = new[]
                {
                    new EnemyDef { Kind = "clickbait", Name = "标题党型", Hp = 26, Weak = Element.Ice, Resist = Element.Fire, FakeWeakness = "火" },
                    new EnemyDef { Kind = "repost", Name = "转发型", Hp = 38, Weak = Element.Ice, Resist = Element.Wind },
                },
                Exp = 55,
                Drops = new[] { ("white_rice", 1) },
                EnemyDamageScale = 0.4f,
            },
            ["sea_coldfact"] = new BattleDef
            {
                Id = "sea_coldfact",
                Retry = true,
                Enemies = new[]
                {
                    new EnemyDef { Kind = "coldfact", Name = "冷知识型", Hp = 44, Weak = Element.Fire, Resist = Element.Ice },
                    new EnemyDef { Kind = "clickbait", Name = "标题党型", Hp = 26, Weak = Element.Ice, Resist = Element.Fire, FakeWeakness = "火" },
                },
                Exp = 60,
                Drops = new[] { ("spicy_strip", 1) },
                EnemyDamageScale = 0.4f,
            },
            ["sea_repost"] = new BattleDef
            {
                Id = "sea_repost",
                Retry = true,
                Enemies = new[]
                {
                    new EnemyDef { Kind = "clickbait", Name = "标题党型", Hp = 26, Weak = Element.Ice, Resist = Element.Fire, FakeWeakness = "火" },
                    new EnemyDef { Kind = "repost", Name = "转发型", Hp = 38, Weak = Element.Ice, Resist = Element.Wind },
                    new EnemyDef { Kind = "coldfact", Name = "冷知识型", Hp = 44, Weak = Element.Fire, Resist = Element.Ice },
                },
                Exp = 80,
                EnemyDamageScale = 0.4f,
            },
        };

        public static BattleDef Get(string id) => All.TryGetValue(id, out var d) ? d : null;

        // What a 转发型 calls in every other turn (design/systems.md 转发型「每回合召唤一只新的标题党型」): a
        // weaker 标题党型, so killing the 转发型 first pays but leaving it is no wall.
        public static readonly EnemyDef Summoned = new EnemyDef { Kind = "clickbait", Name = "标题党型", Hp = 16, Weak = Element.Ice, Resist = Element.Fire, FakeWeakness = "火" };
        public const int SummonedExp = 10;

        public static Combatant Spawn(EnemyDef e)
        {
            var stat = 3f + 0.8f * e.Level;
            float Of(int i) => e.Build == null ? stat : stat * e.Build[i];
            var c = new Combatant
            {
                Id = e.Kind, Name = e.Name, Kind = e.Kind, IsEnemy = true, Def = e,
                Hp = e.Hp, MaxHp = e.Hp,
                Str = Of(0), Mag = Of(1), End = Of(2), Agi = Of(3), Luck = Of(4),
                TrueWeakness = ElementLabel(e.Weak),
            };
            c.Affinities[e.Weak] = Affinity.Weak;
            if (e.Resist.HasValue) c.Affinities[e.Resist.Value] = Affinity.Resist;
            c.WeaknessLabel = e.FakeWeakness ?? c.TrueWeakness;
            return c;
        }

        public static string ElementLabel(Element e) => e switch
        {
            Element.Physical => "物理", Element.Fire => "火", Element.Ice => "冰",
            Element.Elec => "电", Element.Wind => "风", _ => "万能",
        };
    }

    public struct Hit
    {
        public Element Element;
        public int Damage;
        public Affinity Affinity;
        public bool Critical;
        public bool Missed;
        public bool KnockedDown;
        public Ailment Inflicts; // took hold with the blow
    }

    // design/stats.md 伤害公式. The tutorial turns off misses and crits so nothing happens off script.
    public static class DamageCalc
    {
        public const float ChargeMultiplier = 2.5f;
        const float AttackBoost = 0.25f, DefenceBoost = 0.25f, SpeedBoost = 0.15f;

        // `snapped`: the player's screenshot taken as the viewfinder closed (BattleScreen.ScreenshotFx) — sure to hit,
        // and a crit unless the target nulls it.
        public static Hit Compute(Combatant a, Combatant t, SkillDef s, BattleDef battle, bool snapped = false)
        {
            var hit = new Hit { Element = s.Element, Affinity = t.AffinityTo(s.Element) };
            var tutorial = battle.Tutorial;
            var physical = s.Element == Element.Physical;
            // A normal attack counts as physical for hit and crit even when it is not (the screenshot is almighty).
            var struck = physical || s.Kind == SkillKind.Attack;
            var gear = a.Gear; // null on a noise body
            // Stopped where they stand: a crit for certain, the one on standby whatever hits it (design/stats.md).
            var helpless = t.Ailment == Ailment.Standby || struck && Ailments.Stops(t.Ailment);

            if (!tutorial && !snapped && !helpless && !(s == Skills.Screenshot && gear is { SureShot: true }))
            {
                var baseHit = struck && gear != null ? gear.Accuracy : 95f;
                if (s.Element == Element.Wind) baseHit += 5f;
                if (gear != null) baseHit *= gear.Hit * (gear.Steadies(s.Id) ? 1f : 1f + s.Steady);
                baseHit *= (1f + SpeedBoost * a.BoostOf(Boost.Speed)) * (1f - SpeedBoost * t.BoostOf(Boost.Speed));
                var chance = Mathf.Clamp(baseHit * (1f + (a.Agi - t.Agi - (t.Gear?.Evade ?? 0)) / 100f), 5f, 99f);
                if (Random.value * 100f >= chance)
                {
                    hit.Missed = true;
                    return hit;
                }
            }

            float amount;
            if (s.Kind == SkillKind.Attack && gear != null) amount = gear.Attack * Mathf.Sqrt(a.Str / Mathf.Max(1f, t.End));
            else if (physical) amount = s.Power * Mathf.Sqrt(a.Str / Mathf.Max(1f, t.End));
            else amount = s.Power * Mathf.Sqrt(a.Mag / Mathf.Max(1f, t.End));
            if (gear != null)
            {
                if (s.Kind == SkillKind.Strike) amount *= (1f + gear.Attack / 200f) * gear.Physical;
                amount *= gear.Deals(s.Element) * gear.PowerOf(s.Id) * a.Edge * Mastery(a, s.Element);
            }

            amount *= hit.Affinity switch { Affinity.Weak => 1.5f, Affinity.Resist => 0.5f, Affinity.Null => 0f, _ => 1f };

            if ((struck || helpless) && !tutorial && hit.Affinity != Affinity.Null)
            {
                var critRate = Mathf.Clamp(5f + (a.Luck - t.Luck) * 0.5f + s.Crit + (gear?.CritOf(s.Id) ?? 0f), 1f, 40f);
                hit.Critical = snapped || helpless || Random.value * 100f < critRate;
                if (hit.Critical) amount *= 1.5f;
            }
            amount *= (1f + AttackBoost * a.BoostOf(Boost.Attack)) * (1f - DefenceBoost * t.BoostOf(Boost.Defence));
            if (a.Charged && s.Kind == SkillKind.Magic) amount *= ChargeMultiplier;
            if (t.Guarding) amount *= 0.5f;
            if (t.Gear != null) amount *= t.Gear.Takes(s.Element);
            if (a.IsEnemy) amount *= battle.EnemyDamageScale;
            amount *= Random.Range(0.95f, 1.05f);

            hit.Damage = hit.Affinity == Affinity.Null ? 0 : Mathf.Max(1, Mathf.RoundToInt(amount));
            // Weakness or a crit knocks the target down; one already down gives no further One More.
            hit.KnockedDown = (hit.Affinity == Affinity.Weak || hit.Critical) && !t.Down;
            if (battle.Open && s.Inflicts != Ailment.None && hit.Affinity != Affinity.Null && TakesHold(a, t, s)) hit.Inflicts = s.Inflicts;
            return hit;
        }

        // Whether a skill's ailment takes hold (design/stats.md 状态异常命中率). A boss shrugs off what would stop it, and
        // no one is stopped twice running.
        public static bool TakesHold(Combatant a, Combatant t, SkillDef s)
        {
            if (Ailments.Stops(s.Inflicts) && (t.Def is { Boss: true } || Ailments.Stops(t.Ailment))) return false;
            var chance = s.Chance * (1f + (a.Luck - t.Luck) / 50f);
            if (s.Inflicts == Ailment.Mirage && t.Gear != null) chance *= t.Gear.Mirage;
            return Random.value < chance;
        }

        // 冰属性强化 and 加持: the better of the two.
        static float Mastery(Combatant a, Element e) =>
            e != Element.Ice ? 1f : a.Knows("ice_amp") ? 1f + Skills.MasteryAmp : a.Knows("ice_boost") ? 1f + Skills.MasteryBoost : 1f;
    }

    // What the tutorial lets each party member do on each turn (story/00-prologue.md 场景5).
    public sealed class TurnRule
    {
        public string[] Commands; // "attack", "skill", "think", "guard", "item"
        public string Skill;      // the only skill allowed, when "skill" is allowed
        public string Tip;
    }

    public static class Tutorial
    {
        public const string OneMoreHint = "Prologue_Battle_OneMore";
        public const string AllOutHint = "Prologue_Battle_AllOut";

        public static string HintAtTurnStart(int turn) => turn switch
        {
            1 => "Prologue_Battle_Turn1",
            2 => "Prologue_Battle_Turn2",
            3 => "Prologue_Battle_Turn3",
            _ => null,
        };

        public static TurnRule Rule(int turn, string actor, bool oneMore)
        {
            if (actor == GameState.PlayerId)
            {
                return turn == 1
                    ? new TurnRule { Commands = new[] { "attack" }, Tip = "选择「攻击」，对敌人截图" }
                    : new TurnRule { Commands = new[] { "attack", "guard", "item" } };
            }
            if (oneMore) return new TurnRule { Commands = new[] { "attack" }, Tip = "One More：再攻击一次" };
            return turn switch
            {
                1 => new TurnRule { Commands = new[] { "attack" }, Tip = "选择「攻击」" },
                2 => new TurnRule { Commands = new[] { "skill" }, Skill = Skills.ColdCurrent.Id, Tip = "技能 →「寒流」，瞄准标题党型的真弱点" },
                3 => new TurnRule { Commands = new[] { "think" }, Tip = "选择「深度思考」" },
                4 => new TurnRule { Commands = new[] { "skill" }, Skill = Skills.DeepCurrent.Id, Tip = "技能 →「深海潜流」，冰属性全体攻击" },
                _ => new TurnRule { Commands = new[] { "attack", "skill", "think", "guard", "item" } },
            };
        }
    }
}
