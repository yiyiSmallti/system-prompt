using System;
using System.Collections.Generic;
using System.Linq;
using SystemPrompt.Battle;
using UnityEngine;

namespace SystemPrompt.World
{
    public enum GearSlot { Weapon, Outfit, Plugin }

    // 一件装备（design/items.md 装备）。没写的数就是没有这个效果；战斗按 Loadout 读，界面用 Summary 和 Equipment.Preview。
    public sealed class GearDef
    {
        public string Id, Name, Note = "";
        public GearSlot Slot;
        public string Who;                              // 只有谁能装，空是谁都行
        public int Price;                               // 0 是店里没有

        public int Attack, Accuracy;                    // 武器：普通攻击的威力和基础命中
        public int Defence, Evade;                      // 外装：受到的伤害 ×100/(100+防御)，回避加在响应上
        public int Hp, Sp;                              // 最大值
        public int Strength, Magic, Endurance, Agility, Luck;
        public float Crit;                              // 暴击率加几个百分点
        public float Hit;                               // 命中率 ×(1+Hit)
        public float Preemptive;                        // 先制的战斗里伤害 ×(1+Preemptive)
        public float Physical, Healing;                 // 物理技能的威力、回复技能的回复量
        public float Regen;                             // 每回合回复最大 HP 的几成
        public int RegenSp;                             // 每回合回复几点 SP
        public bool SureShot;                           // 截图必定命中
        public bool Firewall;                           // 开战时自动获得防御增益
        public float Mirage = 1f;                       // 中幻觉的几率 ×
        public Element? Boosts, Shields;                // 一种属性打出去的伤害 ×(1+Boost)、受到的 ×(1-Shield)
        public float Boost, Shield;
        public string Skill;                            // 只对一个技能起作用的
        public float SkillPower, SkillCrit;
        public bool SkillSteady;                        // 这个技能自带的命中惩罚取消
        public string Trait = "";                       // 特性，界面上的一句话

        public string Summary
        {
            get
            {
                var parts = new List<string>();
                if (Attack > 0) parts.Add($"攻击 {Attack}　命中 {Accuracy}");
                if (Slot == GearSlot.Outfit) parts.Add($"防御 {Defence}" + (Evade > 0 ? $"　回避 {Evade}" : ""));
                if (Trait.Length > 0) parts.Add(Trait);
                return string.Join("　", parts);
            }
        }

        public ItemDef AsItem() => new ItemDef { Id = Id, Name = Name, Kind = ItemKind.Gear, Folder = "gear", Price = Price, Description = Summary, Note = Note };
    }

    // 一个人身上的三件合起来。没装武器时是空手的默认值（Skills.WeaponAttack），所以序章的数不变。
    public sealed class Loadout
    {
        public readonly GearDef Weapon, Outfit, Plugin;
        readonly List<GearDef> worn = new List<GearDef>();
        readonly string who;

        public Loadout(string who, GearDef weapon, GearDef outfit, GearDef plugin)
        {
            this.who = who;
            Weapon = weapon;
            Outfit = outfit;
            Plugin = plugin;
            foreach (var g in new[] { weapon, outfit, plugin })
                if (g != null) worn.Add(g);
        }

        public int Attack => Weapon?.Attack ?? Skills.WeaponAttack(who);
        public int Accuracy => Weapon?.Accuracy ?? Skills.WeaponAccuracy(who);
        public int Defence => worn.Sum(g => g.Defence);
        public int Evade => worn.Sum(g => g.Evade);
        public int Hp => worn.Sum(g => g.Hp);
        public int Sp => worn.Sum(g => g.Sp);
        public int Strength => worn.Sum(g => g.Strength);
        public int Magic => worn.Sum(g => g.Magic);
        public int Endurance => worn.Sum(g => g.Endurance);
        public int Agility => worn.Sum(g => g.Agility);
        public int Luck => worn.Sum(g => g.Luck);
        public float Crit => worn.Sum(g => g.Crit);
        public float Hit => 1f + worn.Sum(g => g.Hit);
        public float Preemptive => 1f + worn.Sum(g => g.Preemptive);
        public float Physical => 1f + worn.Sum(g => g.Physical);
        public float Healing => 1f + worn.Sum(g => g.Healing);
        public float Regen => worn.Sum(g => g.Regen);
        public int RegenSp => worn.Sum(g => g.RegenSp);
        public bool SureShot => worn.Any(g => g.SureShot);
        public bool Firewall => worn.Any(g => g.Firewall);
        public float Mirage => Times(g => g.Mirage);

        public float Deals(Element e) => Times(g => g.Boosts == e ? 1f + g.Boost : 1f);
        public float Takes(Element e) => Times(g => g.Shields == e ? 1f - g.Shield : 1f) * 100f / (100f + Defence);
        public float PowerOf(string skill) => Times(g => g.Skill == skill ? 1f + g.SkillPower : 1f);
        public float CritOf(string skill) => Crit + worn.Where(g => g.Skill == skill).Sum(g => g.SkillCrit);
        public bool Steadies(string skill) => worn.Any(g => g.SkillSteady && g.Skill == skill);

        float Times(Func<GearDef, float> of) => worn.Aggregate(1f, (all, g) => all * of(g));
    }

    // 装备栏：每人一件武器、一件外装、一个插件，穿着的那件仍在背包里。只改数值，不改外观。
    public static class Equipment
    {
        const string Player = GameState.PlayerId;

        public static readonly GearDef[] All =
        {
            // 主角：手机镜头
            Lens("lens_stock", "原装镜头", 0, 20, 90, "手机自带的那颗。拍什么都凑合，拍谁都清楚。"),
            Lens("lens_wide", "广角镜头", 30000, 40, 92, "站在教室后门，能把全班都装进去。", g => { g.Skill = "panorama"; g.SkillPower = 0.2f; g.Trait = "全景的威力 +20%"; }),
            Lens("lens_macro", "微距镜头", 80000, 60, 95, "贴得够近，连噪声体的像素都在发抖。", g => { g.Crit = 10f; g.Trait = "暴击率 +10%"; }),
            Lens("lens_tele", "长焦镜头", 180000, 90, 93, "从学园天台拍得到车站的时刻表。", g => { g.Skill = "long_exposure"; g.SkillSteady = true; g.Trait = "长曝光不再减命中"; }),
            Lens("lens_night", "夜视镜头", 350000, 120, 95, "凌晨三点的专用镜头。它看得见你，你看得见它，但它不知道。", g => { g.Preemptive = 0.3f; g.Trait = "先制攻击时伤害 +30%"; }),
            Lens("viewfinder", "取景框", 0, 150, 97, "浮在手机前面的一圈绿光。框住了，就跑不掉。", g => { g.SureShot = true; g.Trait = "截图必定命中"; }),

            // DeepSeek：饭勺
            Ladle("ladle_wood", "木饭勺", 0, 15, 92, "盛饭用的。她说打噪声体只是顺便。"),
            Ladle("ladle_steel", "不锈钢饭勺", 25000, 35, 92, "食堂同款。敲在噪声体头上，声音特别清脆。"),
            Ladle("ladle_large", "大号饭勺", 60000, 55, 88, "一勺顶三勺。用来盛饭，用来打架，都是。", g => { g.Physical = 0.1f; g.Trait = "物理技能的威力 +10%"; }),
            Ladle("ladle_thermo", "保温饭勺", 150000, 80, 92, "勺底有一盏恒温灯，贴着它的手一直是暖的。", g => { g.Regen = 0.03f; g.Trait = "每回合回复最大 HP 的 3%"; }),
            Ladle("ladle_whalebone", "鲸骨饭勺", 0, 110, 94, "刻纹里有淡蓝色的光，跟着潮水一明一暗。", g => { g.Boosts = Element.Ice; g.Boost = 0.15f; g.Trait = "冰属性伤害 +15%"; }),

            // ChatGPT：水晶链
            Chain("chain_silver", "银链", 0, 20, 94, "每一环都一样大，她数过。"),
            Chain("chain_amethyst", "紫水晶链", 40000, 45, 94, "水晶是淡紫色的，和她的眼睛差一点点。", g => { g.Sp = 10; g.Trait = "最大 SP +10"; }),
            Chain("chain_tassel", "流苏银链", 120000, 70, 96, "走路时流苏不会缠在一起，因为她走得很稳。", g => { g.Healing = 0.1f; g.Trait = "回复量 +10%"; }),
            Chain("chain_dragon", "龙鳞链", 0, 100, 95, "鳞片碰在一起像风铃。她说这是「行政用品」。", g => { g.Boosts = Element.Wind; g.Boost = 0.15f; g.Trait = "风属性伤害 +15%"; }),

            // Claude：书
            Book("book_pocket", "文库本", 0, 18, 95, "口袋大小，页边夹满了便签，比原来厚了一倍。"),
            Book("book_hard", "精装书", 35000, 42, 93, "书角很硬。她每次都会先道歉。", g => { g.Skill = "book_corner"; g.SkillCrit = 10f; g.Trait = "书角的暴击率 +10%"; }),
            Book("book_dictionary", "辞典", 90000, 70, 88, "两千页，查一个词的时间够喝一杯茶。"),
            Book("book_encyclopedia", "百科全书", 200000, 100, 85, "只有第七卷。断章书店的老板说，缺的才是最想看的。", g => { g.Physical = 0.15f; g.Trait = "物理技能的威力 +15%"; }),
            Book("book_chrysanthemum", "菊纹皮面书", 0, 120, 95, "深棕色皮面，烫着一朵金线菊花。里面是空白的，等人写。", g => { g.Boosts = Element.Fire; g.Boost = 0.15f; g.Trait = "火属性伤害 +15%"; }),

            // 外装
            Wear("wear_inner", "普通内衬", 0, 5, 0, "穿在校服里面，没有人看得见。"),
            Wear("wear_sport", "运动外套", 30000, 15, 2, "拉链拉到最上面，刚好挡住半张脸。"),
            Wear("wear_runner", "轻量跑步服", 70000, 20, 8, "轻得像没穿。早上赶第一节课的人都需要一件。"),
            Wear("wear_hoodie", "加绒卫衣", 70000, 25, 0, "帽子里塞得下一个小枕头。", g => Shield(g, Element.Ice, 0.2f, "受到的冰属性伤害 −20%")),
            Wear("wear_flame", "阻燃工装", 70000, 25, 0, "袖口有一小块烧焦的痕迹，是出厂前试的。", g => Shield(g, Element.Fire, 0.2f, "受到的火属性伤害 −20%")),
            Wear("wear_raincoat", "绝缘雨衣", 70000, 25, 3, "明黄色，下雨天在人群里一眼能找到。", g => Shield(g, Element.Elec, 0.2f, "受到的电属性伤害 −20%")),
            Wear("wear_windbreaker", "防风夹克", 70000, 25, 3, "领子立起来的时候，走路会不自觉变快。", g => Shield(g, Element.Wind, 0.2f, "受到的风属性伤害 −20%")),
            Wear("wear_bluelight", "防蓝光外套", 160000, 40, 3, "衬里是淡琥珀色的，隔着它看，屏幕上的字会老实很多。", g => { g.Mirage = 0.5f; g.Trait = "中幻觉的几率减半"; }),

            // 插件
            Plug("badge_companion", "陪伴生徽章", 0, "终端绿的小方块，别在左胸口袋上。到了潜空间，它会自己亮起来。", "五项能力值各 +2",
                g => { g.Who = Player; g.Strength = g.Magic = g.Endurance = g.Agility = g.Luck = 2; }),
            Plug("plug_ram", "内存条", 50000, "挂在包上当挂饰的人比真拿来用的人多。", "最大 HP +40", g => g.Hp = 40),
            Plug("plug_context", "长上下文插件", 60000, "一小卷胶片，越拉越长，前面的内容都还在。", "最大 SP +30", g => g.Sp = 30),
            Plug("plug_gpu", "显卡", 0, "迷你的，风扇真的会转。", "算力 +5", g => g.Magic = 5),
            Plug("plug_boost", "加速器", 0, "一枚小小的箭头，永远指着前面。", "响应 +5", g => g.Agility = 5),
            Plug("plug_thermostat", "温控插件", 80000, "一颗旋钮。往右一格，说话会大胆一点。", "温度 +5", g => g.Luck = 5),
            Plug("plug_heatpad", "散热贴", 40000, "银色的，贴上去以后，连着急都会慢半拍。", "受到的火属性伤害减半", g => Shield(g, Element.Fire, 0.5f, "受到的火属性伤害减半")),
            Plug("plug_net", "联网插件", 0, "一小截天线，对着哪边，哪边的消息就先到。", "命中 +10%", g => g.Hit = 0.1f),
            Plug("plug_firewall", "防火墙插件", 0, "一块砖形的小吊坠，烫手，但不烧人。", "战斗开始时自动获得防御增益", g => g.Firewall = true),
            Plug("plug_saver", "省电插件", 0, "一片叶子形状的指示灯，亮着就代表还能再撑一会儿。", "每回合回复 SP 2", g => g.RegenSp = 2),
        };

        static readonly Dictionary<string, GearDef> byId = All.ToDictionary(g => g.Id);

        // 没有这个 id 是 null。
        public static GearDef Find(string id) => !string.IsNullOrEmpty(id) && byId.TryGetValue(id, out var g) ? g : null;

        public static string SlotLabel(GearSlot slot) => slot switch { GearSlot.Weapon => "武器", GearSlot.Outfit => "外装", _ => "插件" };

        public static GearDef On(PartyMember m, GearSlot slot) => Find(slot switch { GearSlot.Weapon => m.weapon, GearSlot.Outfit => m.outfit, _ => m.plugin });

        public static Loadout Of(PartyMember m) => new Loadout(m.id, On(m, GearSlot.Weapon), On(m, GearSlot.Outfit), On(m, GearSlot.Plugin));

        public static bool Fits(GearDef g, string member) => g.Who == null || g.Who == member;

        // 背包里这个人能装的，表里的顺序就是从差到好。
        public static List<GearDef> Choices(GameState s, string member, GearSlot slot) =>
            All.Where(g => g.Slot == slot && Fits(g, member) && s.ItemCount(g.Id) > 0).ToList();

        // 正穿着这件的人（同一件买了两份时可能不止一个）。
        public static List<string> WornBy(GameState s, string gear) =>
            s.members.Where(m => m.weapon == gear || m.outfit == gear || m.plugin == gear).Select(m => m.id).ToList();

        // 没被谁穿着的有几件，卖的时候只能卖这些。
        public static int Spare(GameState s, string gear) => s.ItemCount(gear) - WornBy(s, gear).Count;

        // 换上一件；都被别人穿着的话从别人身上拿。背包里没有、不合身时返回 false。
        public static bool Equip(GameState s, string member, string gear)
        {
            var g = Find(gear);
            if (g == null || !Fits(g, member) || s.ItemCount(gear) <= 0) return false;
            var m = s.Member(member);
            if (On(m, g.Slot) == g) return true;
            if (Spare(s, gear) <= 0) TakeOff(s, WornBy(s, gear)[0], g.Slot);
            Put(m, g.Slot, gear);
            return true;
        }

        public static void TakeOff(GameState s, string member, GearSlot slot) => Put(s.Member(member), slot, "");

        static void Put(PartyMember m, GearSlot slot, string gear)
        {
            if (slot == GearSlot.Weapon) m.weapon = gear;
            else if (slot == GearSlot.Outfit) m.outfit = gear;
            else m.plugin = gear;
            // 最大值可能变小了。
            var max = CombatStats.Of(m);
            m.hp = Mathf.Min(m.hp, max.MaxHp);
            m.sp = Mathf.Min(m.sp, max.MaxSp);
        }

        // 换上这件以后的样子，不真的换：界面用它比前后。gear 空着是脱下来。
        public static (CombatStats Stats, Loadout Gear) Preview(PartyMember m, GearSlot slot, string gear)
        {
            var g = Find(gear);
            var load = new Loadout(m.id, slot == GearSlot.Weapon ? g : On(m, GearSlot.Weapon), slot == GearSlot.Outfit ? g : On(m, GearSlot.Outfit), slot == GearSlot.Plugin ? g : On(m, GearSlot.Plugin));
            return (CombatStats.With(m.id, m.level, load), load);
        }

        // 第一次进大世界时穿上的：设计里的初始装备。已经有的不再给。
        public static void Outfit(GameState s, string member)
        {
            var m = s.Member(member);
            void Start(GearSlot slot, string gear)
            {
                if (gear == null || On(m, slot) != null) return;
                s.AddItem(gear, 1);
                Put(m, slot, gear);
            }
            Start(GearSlot.Weapon, member switch { Player => "lens_stock", "DeepSeek" => "ladle_wood", "ChatGPT" => "chain_silver", "Claude" => "book_pocket", _ => null });
            Start(GearSlot.Outfit, "wear_inner");
            if (member == Player) Start(GearSlot.Plugin, "badge_companion");
        }

        // ---------------------------------------------------------------- 表的写法

        static GearDef Lens(string id, string name, int price, int attack, int accuracy, string note, Action<GearDef> more = null) => Arm(Player, id, name, price, attack, accuracy, note, more);
        static GearDef Ladle(string id, string name, int price, int attack, int accuracy, string note, Action<GearDef> more = null) => Arm("DeepSeek", id, name, price, attack, accuracy, note, more);
        static GearDef Chain(string id, string name, int price, int attack, int accuracy, string note, Action<GearDef> more = null) => Arm("ChatGPT", id, name, price, attack, accuracy, note, more);
        static GearDef Book(string id, string name, int price, int attack, int accuracy, string note, Action<GearDef> more = null) => Arm("Claude", id, name, price, attack, accuracy, note, more);

        static GearDef Arm(string who, string id, string name, int price, int attack, int accuracy, string note, Action<GearDef> more)
        {
            var g = new GearDef { Id = id, Name = name, Slot = GearSlot.Weapon, Who = who, Price = price, Attack = attack, Accuracy = accuracy, Note = note };
            more?.Invoke(g);
            return g;
        }

        static GearDef Wear(string id, string name, int price, int defence, int evade, string note, Action<GearDef> more = null)
        {
            var g = new GearDef { Id = id, Name = name, Slot = GearSlot.Outfit, Price = price, Defence = defence, Evade = evade, Note = note };
            more?.Invoke(g);
            return g;
        }

        static GearDef Plug(string id, string name, int price, string note, string trait, Action<GearDef> more)
        {
            var g = new GearDef { Id = id, Name = name, Slot = GearSlot.Plugin, Price = price, Note = note, Trait = trait };
            more(g);
            return g;
        }

        static void Shield(GearDef g, Element element, float by, string trait)
        {
            g.Shields = element;
            g.Shield = by;
            g.Trait = trait;
        }
    }
}
