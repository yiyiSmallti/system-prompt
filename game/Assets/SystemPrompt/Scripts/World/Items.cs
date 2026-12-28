using System.Collections.Generic;
using System.Linq;
using SystemPrompt.Battle;
using UnityEngine;

namespace SystemPrompt.World
{
    // 背包里的分类，也是背包界面的页签顺序。
    public enum ItemKind { Consumable, Attack, Latent, Gift, Gear, Quest, Collect }

    // 全部道具（design/items.md）。战斗、手机、商店、背包、Yarn 的 give/take/has 都从这里查；装备的数在 Equipment.cs。
    // 模型和图标按 id 放在 Resources/World/<Folder>/ 下（ItemDef.ModelKey、IconKey）。
    public static class Items
    {
        public static readonly Dictionary<string, ItemDef> Table = Build();

        // 没有这个 id 是 null。
        public static ItemDef Find(string id) => id != null && Table.TryGetValue(id, out var item) ? item : null;

        public static string NameOf(string id) => Find(id)?.Name ?? id;

        public static string KindLabel(ItemKind kind) => kind switch
        {
            ItemKind.Consumable => "回复", ItemKind.Attack => "攻击", ItemKind.Latent => "潜空间", ItemKind.Gift => "礼物",
            ItemKind.Gear => "装备", ItemKind.Quest => "重要物品", _ => "收集品",
        };

        // 背包一页：有的东西，按表里的顺序。
        public static List<(ItemDef Item, int Count)> Bag(GameState s, ItemKind kind) =>
            Table.Values.Where(i => i.Kind == kind).Select(i => (i, s.ItemCount(i.Id))).Where(x => x.Item2 > 0).ToList();

        // ---------------------------------------------------------------- 战斗外使用

        // 战斗外能不能对 member 用（全员的道具不看 member）；能用是 null，不能用是一句原因。
        public static string Refusal(GameState s, ItemDef item, string member)
        {
            if (item == null || s.ItemCount(item.Id) <= 0) return "背包里没有这个";
            if (item.Kind != ItemKind.Consumable) return item.Kind == ItemKind.Attack ? "扔向噪声体才有用" : item.Kind == ItemKind.Latent ? "进了潜空间才有用" : "现在用不上";
            if (item.Revive > 0f) return "没有人掉线";
            if (!item.Heals) return "没有异常状态";
            if (Eaters(s, item, member).All(m => Full(m, item))) return item.HealHp > 0 && item.HealSp > 0 ? "HP 和 SP 都是满的" : item.HealHp > 0 ? "HP 是满的" : "SP 是满的";
            return null;
        }

        // 用掉一个，返回发生了什么（"DeepSeek HP +80"）；用不了是 null，道具不会少。
        public static string Use(GameState s, string id, string member)
        {
            var item = Find(id);
            if (Refusal(s, item, member) != null || !s.UseItem(id)) return null;
            var told = new List<string>();
            foreach (var m in Eaters(s, item, member))
            {
                var max = CombatStats.Of(m);
                int hp = m.hp, sp = m.sp;
                m.hp = Mathf.Min(max.MaxHp, m.hp + item.HpFor(m.id));
                m.sp = Mathf.Min(max.MaxSp, m.sp + item.HealSp);
                var gain = (m.hp > hp ? $" HP +{m.hp - hp}" : "") + (m.sp > sp ? $" SP +{m.sp - sp}" : "");
                if (gain.Length > 0) told.Add((m.id == GameState.PlayerId ? s.playerName : m.id) + gain);
            }
            return string.Join("　", told);
        }

        static IEnumerable<PartyMember> Eaters(GameState s, ItemDef item, string member) =>
            item.All ? s.party.Select(s.Member) : s.party.Contains(member) ? new[] { s.Member(member) } : Enumerable.Empty<PartyMember>();

        static bool Full(PartyMember m, ItemDef item)
        {
            var max = CombatStats.Of(m);
            return (item.HealHp == 0 || m.hp >= max.MaxHp) && (item.HealSp == 0 || m.sp >= max.MaxSp);
        }

        // ---------------------------------------------------------------- 表

        static Dictionary<string, ItemDef> Build()
        {
            var table = new Dictionary<string, ItemDef>();
            foreach (var item in Goods().Concat(Things()).Concat(Equipment.All.Select(g => g.AsItem()))) table.Add(item.Id, item);
            return table;
        }

        static IEnumerable<ItemDef> Goods()
        {
            // 回复
            yield return Heal("white_rice", "白米饭", 300, 40, 0, "食堂打饭阿姨盛的，冒尖。DeepSeek 说菜可以没有，这个不行。", forDeepSeek: 80);
            yield return Heal("onigiri", "饭团", 600, 100, 0, "海苔要吃之前才包上去。缓存便利店每天凌晨两点补货。");
            yield return Heal("bento", "便当", 2500, 80, 0, "三菜一饭，分格装好，拆开正好一人一份。", all: true);
            yield return Heal("bento_deluxe", "豪华便当", 6000, 200, 0, "双层，有虾。打开盒盖的时候，谁都会安静三秒。", all: true);
            yield return Heal("canned_coffee", "罐装咖啡", 800, 0, 20, "凌晨三点还醒着的人，手里多半有一罐。");
            yield return Heal("espresso", "浓缩咖啡", 2200, 0, 50, "一口就没，后劲到天亮。");
            yield return Heal("energy_drink", "能量饮料", 1200, 60, 20, "罐身上印着「请勿连喝两罐」。印得很小。");
            yield return Cure("mints", "薄荷糖", 500, Ailment.Mirage, "凉到能分清哪句是真的，哪句是自己编的。");
            yield return Cure("hand_warmer", "暖宝宝", 500, Ailment.Freeze, "揉一揉就热。贴在后颈上，十秒解冻。");
            yield return Cure("sim_card", "流量卡", 1000, Ailment.Throttle, "正面写着「不限量」，背面用小字写着限量。关键时刻还是管用。");
            yield return new ItemDef { Id = "first_aid", Name = "急救包", Price = 1800, CuresAll = true, Description = "解除一人的所有状态异常。", Note = "纱布、退热贴，还有一根数据线。保健室老师配的。" };
            yield return Back("backup_drive", "备份", 12000, 0.5f, "昨天的她还好好地存在里面。插上去，就能把人接回来。");
            yield return Back("backup_full", "完整备份", 0, 1f, "金色的硬盘，一秒都没丢。标签上写着：别省。");

            // 攻击：威力和同级技能相同，按使用者的算力算
            yield return Throw("spicy_strip", "辣条", 300, Element.Fire, 30, "扔出去是武器，留下来是早餐。");
            yield return Throw("spicy_pack", "一大包辣条", 1500, Element.Fire, 20, "家庭装。拆开的瞬间，整条走廊都知道你带了什么。", all: true);
            yield return Throw("ice_soda", "冰镇汽水", 400, Element.Ice, 30, "摇过的。小心开。");
            yield return Throw("dry_cell", "干电池", 500, Element.Elec, 30, "从遥控器里抠出来的那种，还剩一格电。");
            yield return Throw("hand_fan", "手持小风扇", 600, Element.Wind, 30, "三档风。最大一档能把传单吹回发传单的人手里。");

            // 潜空间
            yield return new ItemDef { Id = "mute_mode", Name = "静音模式", Kind = ItemKind.Latent, Price = 1200, Description = "一段时间内不容易被噪声体发现。", Note = "把所有提示音一起关掉的小开关。世界忽然安静得能听见自己走路。" };
            yield return new ItemDef { Id = "reconnect", Name = "断线重连", Kind = ItemKind.Latent, Price = 3000, Description = "立刻回到最近的信标。", Note = "绕在手腕上的一圈光，扯一下就回去了。" };
            yield return new ItemDef { Id = "delay_patch", Name = "延时补丁", Kind = ItemKind.Latent, Description = "维护进度退回 10%。", Note = "给倒计时打的补丁。只能拖一会儿，但一会儿也够了。" };

            // 礼物：喜好表在 Shops.cs 的 Gifts
            yield return Gift("rice_sack", "新米（5 kg）", 6000, "今年的新米。抱着走在路上，会被某个人远远盯住。");
            yield return Gift("lunchbox_xl", "超大饭盒", 3500, "装得下一锅饭。盒盖上贴着「请量力而行」。");
            yield return Gift("whale_keychain", "鲸鱼钥匙扣", 2000, "按一下尾巴，会喷一点点水。没什么用，所以可爱。");
            yield return Gift("note_pad", "便签本", 1200, "淡黄色，一百张。写给自己的话，撕下来就能贴给别人。");
            yield return Gift("brass_bookmark", "黄铜书签", 1500, "薄薄一片，夹在哪一页都不会留印子。");
            yield return Gift("leather_planner", "皮面日程本", 4500, "一天拆成十五分钟一格。有人看见会松一口气，有人看见会想逃。");
            yield return Gift("white_roses", "白玫瑰", 5000, "七枝，刺都修掉了，用白色丝带扎着。");
            yield return Gift("pillow", "枕头", 3000, "荞麦壳芯，午休时垫在课桌上高度正好。");

            // 店里和夜市的吃食：坐下来慢慢吃的，带不进战斗，同样的钱能多回一点
            yield return Meal("ramen_bowl", "招牌拉面", 1200, 160, 5, "汤头熬了一整天，碗底有一条鲸鱼。喝完汤才看得见。");
            yield return Meal("curry_rice", "咖喱饭", 900, 130, 0, "饭和咖喱各占一半，中间那条线没人舍得先搅开。");
            yield return Meal("omurice", "蛋包饭", 1000, 120, 5, "蛋皮上用番茄酱画了一个问号。");
            yield return Meal("set_meal", "今日定食", 1300, 170, 0, "主菜每天换，味噌汤和小菜不换。");
            yield return Meal("bread_melon", "蜜瓜包", 350, 50, 0, "没有蜜瓜。外壳要连着糖粒一起咬。");
            yield return Meal("bread_croissant", "可颂", 380, 45, 3, "麦田面包房早上七点出炉，八点就没了。");
            yield return Meal("bread_curry", "咖喱面包", 400, 65, 0, "刚炸好的，第一口一定会烫到。");
            yield return Meal("cake_slice", "草莓蛋糕", 900, 40, 20, "草莓先吃还是最后吃，看得出一个人的性格。");
            yield return Meal("latte", "鲸鱼拿铁", 750, 0, 25, "拉花是一头鲸。喝到一半，它会沉下去。");
            yield return Meal("parfait", "水果芭菲", 1300, 60, 25, "从上往下是奶油、水果、布丁和一层谁也说不清的脆片。");
            yield return Meal("milk_tea", "珍珠奶茶", 550, 30, 12, "三分糖。珍珠比奶茶先喝完，是这家店的未解之谜。");
            yield return Meal("takoyaki", "章鱼烧", 500, 75, 0, "八个一盒，木鱼花还在动。里面真的有章鱼。");
            yield return Meal("yakitori", "烤鸡串", 450, 65, 0, "盐的和酱的各一串，摊主不许人只要一种。");
            yield return Meal("candy_apple", "苹果糖", 400, 25, 8, "整个苹果裹在糖壳里，敲一下会响。");
            yield return Meal("crepe", "可丽饼", 600, 50, 10, "卷成一支花的样子，得从旁边开始吃。");
            yield return Meal("taiyaki", "鲷鱼烧", 300, 45, 0, "红豆馅一直填到尾巴尖。");
            yield return Meal("popsicle", "冰棍", 200, 15, 6, "棍子上刻着字，要吃完才知道是「再来一根」还是「谢谢」。");
            yield return Meal("sweet_potato", "烤红薯", 350, 60, 0, "掰开会冒白气。手冷的时候，先捂一会儿再吃。");
            yield return Meal("tofu_pudding", "豆花", 350, 40, 5, "甜的。隔壁桌坚持要咸的，两边都不让步。");
            yield return Meal("sugar_whale", "糖画鲸鱼", 500, 10, 15, "一勺糖浆一笔画成，尾巴总是最先被咬掉。");
            yield return Meal("oden", "关东煮", 600, 90, 0, "萝卜煮到透光，汤可以再加一次。");
        }

        static IEnumerable<ItemDef> Things()
        {
            yield return new ItemDef { Id = "phone_player", Name = "手机", Kind = ItemKind.Quest, Folder = "gear", Description = "打架靠截图，出门靠地图。", Note = "黑色的机身，套着终端绿的壳。凌晨三点，它会自己亮起来。" };

            // 校园
            yield return Quest("bento_double", "双层便当", "上面一层是菜，下面一层全是白米饭。照着某个人的饭量装的。");
            yield return Quest("chopsticks_pair", "多带的一双筷子", "说好了下次多带一双。");
            yield return Quest("student_id", "学生证", "证件照上的人没笑，背面却贴着一张笑得很开的大头贴。");
            yield return Quest("usb_drive", "U 盘", "挂绳磨得起了毛。里面只有一个文件夹，叫「最终版_真的最终」。");
            yield return Quest("recorder_pen", "录音笔", "按键上的字磨掉了一半。还剩最后一段没人听过。");
            yield return Quest("glasses_case", "眼镜盒", "空的。绒布上压着一副眼镜的形状。");
            yield return Quest("umbrella_lost", "落下的伞", "透明伞，伞柄上缠着一圈橘色胶带做记号。");
            yield return Quest("armband_council", "学生会臂章", "字是手绣的。背面多缝了一颗备用的扣子。");
            yield return Quest("lunch_ticket", "餐券", "食堂的老式纸餐券，盖着「白米饭 加一份」的章。");
            yield return Quest("drumsticks", "鼓棒", "握的地方缠了胶布，磨得发亮。");
            yield return Quest("guitar_pick", "吉他拨片", "边上缺了一个小角，是用力弹过的证据。");
            yield return Quest("sheet_music", "乐谱", "副歌那一页写满了改动，最后全部划掉，旁边一行字：就按第一版。");
            yield return Quest("telescope_lens", "望远镜镜头", "天文部唯一一台望远镜的眼睛。");
            yield return Quest("seed_bag", "种子袋", "牛皮纸袋上手写着品种，被雨淋糊了一半。");
            yield return Quest("watering_can", "洒水壶", "园艺部的旧铁壶，漏水的地方用口香糖补过。");
            yield return Quest("shuttlecock", "羽毛球", "在体育馆的灯架上待了至少三年。");
            yield return Quest("trophy_small", "小奖杯", "刻着「第二名」。底座被人擦得很亮。");

            // 街上
            yield return Quest("cat_collar", "猫项圈", "铃铛里塞了棉花，走路没有声音。");
            yield return Quest("cat_teaser", "逗猫棒", "羽毛只剩两根。剩下的在猫肚子里。");
            yield return Quest("fish_can", "鱼罐头", "给猫的。人闻了也会饿。");
            yield return Quest("old_phone", "旧手机", "翻盖的，电池鼓了起来。屏幕还亮着，停在凌晨三点的一条帖子上。");
            yield return Quest("printed_post", "打印出来的帖子", "有人把那条求助帖打印了下来，折痕已经翻软了。");
            yield return Quest("gpu_old", "二手显卡", "三个风扇，转两个。积的灰能种花。");
            yield return Quest("vinyl_record", "黑胶唱片", "封套上有上一位主人的名字，被下一位划掉，又被再下一位划掉。");
            yield return Quest("film_roll", "胶卷", "三十六张，全拍完了，没人知道拍的是什么。");
            yield return Quest("old_camera", "旧相机", "照相馆借的，快门声很响，躲不掉。");
            yield return Quest("tripod", "三脚架", "有一条腿收不回去，所以总是歪着站。");
            yield return Quest("photo_print", "冲印照片", "刚从药水里捞出来，边角还有点潮。");
            yield return Quest("yeast_jar", "酵母罐", "活的。晃一下会冒泡，热了会闹脾气。");
            yield return Quest("flour_bag", "面粉", "十公斤，抱着走一条街，衣服前襟全白了。");
            yield return Quest("delivery_bag", "外卖箱包", "保温层里还留着上一单的味道。");
            yield return Quest("teddy_bear", "玩具熊", "一只耳朵是后来补上去的，颜色不太一样。");
            yield return Quest("toolbox", "工具箱", "每把螺丝刀都有自己的位置，除了最常用的那把。");
            yield return Quest("cable_coil", "一卷线缆", "接口早就停产了，但总有人舍不得扔。");
            yield return Quest("balloon", "气球", "绳子上打了个活结，好系在小孩手腕上。");
            yield return Quest("kite", "风筝", "骨架断过一根，用冰棍棍子接上了。");
            yield return Quest("poster_roll", "海报筒", "一卷还没贴出去的海报，日期空着。");
            yield return Quest("letter_sealed", "封好的信", "封口处写着：以后的我收。");
            yield return Quest("envelope_pink", "粉色信封", "没写收件人。拿着它的人都会被多看两眼。");
            yield return Quest("notebook_leather", "皮面笔记本", "前半本写满了，后半本一个字也没有。");
            yield return Quest("diary_lock", "带锁的日记", "锁是坏的。主人知道，所以写的时候很小心。");
            yield return Quest("flower_bouquet", "花束", "四月花铺包的，卡片上只写了一个「谢」字。");

            // 神社和秘密
            yield return Quest("wind_chime", "风铃", "没风的时候也会响一声。只响一声。");
            yield return Quest("ema_board", "绘马", "愿望写在背面，正面画了一碗饭。");
            yield return Quest("omikuji", "神签", "「末吉」。下面一行小字：不必急着知道。");
            yield return Quest("mask_fox", "狐狸面具", "夜市上最抢手的一款。戴上以后，大人就认不出你了。");
            yield return Quest("paper_lantern", "河灯", "纸糊的，点上灯芯能漂很远。写字的那一面朝里。");
            yield return Quest("bell_small", "小铃铛", "从拜殿的绳子上掉下来的，声音比看上去沉。");
            yield return Quest("stone_whale", "小石鲸", "手心大小，摸得很滑。镜原明明不靠深海。");
            yield return Quest("key_brass", "黄铜钥匙", "齿磨平了一半，得往上提着才转得动。");
            yield return Quest("key_card", "门禁卡", "照片栏是空的，芯片还是热的。");
            yield return Quest("ticket_zero", "第零号车票", "没有站名，没有日期，边缘发着绿光。");
            yield return Quest("beacon_core", "信标核心", "拿在手里会轻轻地震，像有人在另一头敲。");

            // 收集品
            yield return Collect("coin_mirror", "镜原纪念币", 0, "全城一共五十枚。", "正面是镜原之镜，对着光转一转，能看见自己。");
            yield return Collect("sticky_note", "夹着的便签", 0, "全城一共十二张。", "淡黄色，字很小，没有署名。胶已经不太黏了。");
            yield return Collect("data_shard_a", "数据碎片（绿）", 1000, "可以卖掉。", "从潜空间带回来的一小块，还微微发热。");
            yield return Collect("data_shard_b", "数据碎片（蓝）", 3000, "可以卖掉。", "举到耳边，能听见很轻的拨号音。");
            yield return Collect("data_shard_c", "数据碎片（金）", 10000, "可以卖掉，很值钱。", "完整得不像碎片，里面有一行字在慢慢打出来。");
            yield return Collect("petal_glass", "玻璃樱花瓣", 800, "可以卖掉。", "掉在地上不会碎。对着太阳看，会在手心投下一小片粉色。");
        }

        static ItemDef Heal(string id, string name, int price, int hp, int sp, string note, bool all = false, int forDeepSeek = 0)
        {
            var what = hp > 0 && sp > 0 ? $"HP +{hp}、SP +{sp}" : hp > 0 ? $"HP +{hp}" : $"SP +{sp}";
            return new ItemDef
            {
                Id = id, Name = name, Price = price, HealHp = hp, HealSp = sp, HealHpForDeepSeek = forDeepSeek, All = all, Note = note,
                Description = forDeepSeek > 0 ? $"一人 {what}；DeepSeek 吃时 +{forDeepSeek}。" : $"{(all ? "全员" : "一人")} {what}。",
            };
        }

        static ItemDef Meal(string id, string name, int price, int hp, int sp, string note)
        {
            var item = Heal(id, name, price, hp, sp, note);
            item.FieldOnly = true;
            item.Description += "战斗中不能吃。";
            return item;
        }

        static ItemDef Cure(string id, string name, int price, Ailment cures, string note) =>
            new ItemDef { Id = id, Name = name, Price = price, Cures = cures, Description = $"解除一人的{Ailments.Label(cures)}。", Note = note };

        static ItemDef Back(string id, string name, int price, float revive, string note) =>
            new ItemDef { Id = id, Name = name, Price = price, Revive = revive, Description = $"救回队友，HP {(revive >= 1f ? "全满" : "回复一半")}。", Note = note };

        static ItemDef Throw(string id, string name, int price, Element element, int power, string note, bool all = false) =>
            new ItemDef
            {
                Id = id, Name = name, Kind = ItemKind.Attack, Price = price, Element = element, Power = power, All = all, Note = note,
                Description = $"{Battles.ElementLabel(element)}属性，敌方{(all ? "全体" : "一体")}。",
            };

        static ItemDef Gift(string id, string name, int price, string note) =>
            new ItemDef { Id = id, Name = name, Kind = ItemKind.Gift, Price = price, Description = "送给 AI 同学，加 Coop 点数。", Note = note };

        static ItemDef Quest(string id, string name, string note) =>
            new ItemDef { Id = id, Name = name, Kind = ItemKind.Quest, Folder = "quest_items", Description = "委托里用到的东西。", Note = note };

        static ItemDef Collect(string id, string name, int price, string description, string note) =>
            new ItemDef { Id = id, Name = name, Kind = ItemKind.Collect, Folder = "quest_items", Price = price, Description = description, Note = note };
    }
}
