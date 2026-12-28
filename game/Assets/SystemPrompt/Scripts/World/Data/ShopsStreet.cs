using System.Linq;
using P = SystemPrompt.World.CityPlan;

namespace SystemPrompt.World
{
    // 街边的摊位、小店和售货机：Id 是场景里那个点的「街区:名字」，走到跟前就能买。摊主没有名字，直接写怎么称呼。
    // 当天第一次走近，先念 LooksPlaces.cs 里写给这个点的那一段，再开货架（Shops.cs 的 Counter）。
    public static partial class WorldContent
    {
        public static readonly ShopDef[] ShopsStreet =
        {
            // ---------------------------------------------------------------- 学校
            new ShopDef
            {
                Id = "campus_main:bread", Name = "午间面包车", Keeper = "面包车师傅", Hello = "圆的快没了！方的管够！", Slots = new[] { P.Lunch },
                Stock = CityGoods.Shelf("bread_melon", "bread_curry", "milk_tea").Prepend(CityGoods.Few("bread_croissant", 2)).ToArray(),
            },

            // ---------------------------------------------------------------- 樱花道
            new ShopDef
            {
                Id = "sakura:shop_station", Name = "蓝格子文具", Keeper = "文具店老板", Hello = "试笔的纸在那边。写什么都行，别写自己名字，都写满了。", Slots = P.OpenHours,
                Stock = CityGoods.Shelf("brass_bookmark", "leather_planner", "book_dictionary").Prepend(CityGoods.Few("note_pad", 2)).ToArray(),
            },
            new ShopDef
            {
                Id = "sakura:shop_gacha", Name = "扭蛋机", Keeper = "扭蛋机", Hello = "转出来都是鲸鱼。隔壁街那台也是。",
                Stock = CityGoods.Shelf("whale_keychain"),
            },
            new ShopDef
            {
                Id = "sakura:stall_flower", Name = "小花车", Keeper = "推花车的姐姐", Hello = "今天的都在这儿了。明天的还没开。", Slots = P.Daytime,
                Stock = CityGoods.Shelf("white_roses"),
            },

            // ---------------------------------------------------------------- 商店街
            new ShopDef
            {
                Id = "shopping:crepe_stall", Name = "可丽饼窗口", Keeper = "可丽饼店员", Hello = "台上的是样品！样品不能咬！", Slots = P.CafeHours, Hot = true,
                Stock = CityGoods.Shelf("crepe", "parfait"),
            },
            new ShopDef
            {
                Id = "shopping:tako_stall", Name = "丸子君章鱼烧", Keeper = "丸子君", Hello = "等一下，这一面还没圆。……好，圆了。", Slots = P.CafeHours, Hot = true,
                Stock = CityGoods.Shelf("takoyaki", "ice_soda"),
            },
            new ShopDef
            {
                Id = "shopping:florist_stall", Name = "花时花店", Keeper = "花店店员", Hello = "送人的话，说说那个人。不说也行，我猜。", Slots = P.OpenHours,
                Stock = CityGoods.Shelf("white_roses"),
            },
            new ShopDef
            {
                Id = "shopping:fruit_stall", Name = "甜度满分鲜果铺", Keeper = "鲜果铺大叔", Hello = "西瓜不卖，看着就甜。别的随便挑。", Slots = P.OpenHours,
                Stock = CityGoods.Shelf("parfait", "candy_apple", "popsicle"),
            },
            new ShopDef
            {
                Id = "shopping:chicken_stall", Name = "咔嚓炸鸡", Keeper = "炸鸡店员", Hello = "刚出锅，小心烫。我说的是您身后那位，已经咬了。", Slots = P.CafeHours, Hot = true,
                Stock = CityGoods.Shelf("yakitori", "ice_soda"),
            },

            // ---------------------------------------------------------------- 镜原站
            new ShopDef
            {
                Id = "station:flower_stall", Name = "花车「花时间」", Keeper = "花车老板", Hello = "接人还是送人？接人的，拿这边开了的。", Slots = P.Daytime,
                Stock = CityGoods.Shelf("white_roses"),
            },
            new ShopDef
            {
                Id = "station:market_books", Name = "春日市集 旧书摊", Keeper = "旧书摊主", Hello = "价钱？……你等我看完这一段。", Slots = P.Daytime,
                Stock = CityGoods.Shelf("book_hard", "book_dictionary", "brass_bookmark"),
            },
            new ShopDef
            {
                Id = "station:market_craft", Name = "春日市集 手作铺", Keeper = "手作铺的姐姐", Hello = "歪的那只不是没缝好，是它在听你说话。", Slots = P.Daytime,
                Stock = CityGoods.Shelf("whale_keychain", "pillow", "hand_warmer"),
            },
            new ShopDef
            {
                Id = "station:kiosk", Name = "小镜便利", Keeper = "小镜便利的阿姨", Hello = "几点的车？来得及，来得及。", Slots = new[] { P.Morning, P.InClass, P.Lunch, P.AfterSchool, P.Evening },
                Stock = CityGoods.Shelf("onigiri", "bento", "canned_coffee", "mints", "hand_warmer", "sim_card"),
            },
            new ShopDef
            {
                Id = "station:bakery_door", Name = "车票面包房", Keeper = "面包房店员", Hello = "给您装袋。上车再吃，别掉在闸机里。", Slots = new[] { P.Morning, P.InClass, P.Lunch, P.AfterSchool, P.Evening },
                Stock = CityGoods.Shelf("bread_melon", "bread_curry", "bread_croissant", "cake_slice"),
            },
            new ShopDef
            {
                Id = "station:coffee", Name = "豆与云", Keeper = "豆与云店员", Hello = "靠窗那位坐三个钟头了。您要不要也来一杯？", Slots = P.OpenHours,
                Stock = CityGoods.Shelf("latte", "espresso", "cake_slice"),
            },
            new ShopDef
            {
                Id = "station:diner", Name = "家庭餐厅「太阳蛋」", Keeper = "太阳蛋的店员", Hello = "请问几位？……好的，一位，靠窗，不用不好意思。", Slots = P.CafeHours,
                Stock = CityGoods.Shelf("omurice", "curry_rice", "set_meal", "parfait"),
            },

            // ---------------------------------------------------------------- 老街
            new ShopDef
            {
                Id = "oldtown:shop_cat", Name = "猫主任小卖部", Keeper = "看店的爷爷", Hello = "猫说了算。它没叫，就是同意了。",
                Slots = new[] { P.Morning, P.InClass, P.Lunch, P.AfterSchool, P.Evening }, Stock = CityGoods.Shelf("popsicle", "ice_soda", "spicy_strip", "mints", "energy_drink"),
            },
            CityGoods.Cook("oden", "关东煮摊", "汤随便加。锅会走，我跟着走。", "oden"),
            CityGoods.Stall("haw", "糖葫芦摊", "最高那串也卖。你够得着就行。", "candy_apple"),
            CityGoods.Stall("wheel", "风车摊", "没风的时候，买这个，自己给它吹。", "hand_fan"),

            // ---------------------------------------------------------------- 住宅区、神社
            new ShopDef
            {
                Id = "residential:flower", Name = "转角花店", Keeper = "转角花店的老板娘", Hello = "带一枝回去吧，家里有人没人都行。", Slots = P.OpenHours,
                Stock = CityGoods.Shelf("white_roses"),
            },
            new ShopDef
            {
                Id = "shrine:booth", Name = "鲸鱼烧小摊", Keeper = "烤鲸鱼烧的大叔", Hello = "「就看一眼」是吧？看吧。那边排队。", Slots = P.Daytime, Hot = true,
                Stock = CityGoods.Shelf("taiyaki"),
            },
            new ShopDef
            {
                Id = "shrine:juyosho", Name = "授与所", Keeper = "授与所的巫女", Hello = "「不掉线」的在左边。「早睡」的不用抢，还有很多。", Slots = P.Daytime,
                Stock = CityGoods.Shelf("reconnect", "sim_card", "mints", "hand_warmer"),
            },

            // ---------------------------------------------------------------- 售货机，全天
            CityGoods.Machine("sakura:shop_vending", "canned_coffee", "ice_soda", "energy_drink"),
            CityGoods.Machine("campus_sports:shop_vending", "ice_soda", "energy_drink", "popsicle"),
            CityGoods.Machine("station:vending_park", "canned_coffee", "ice_soda"),
            CityGoods.Machine("station:vending_platform", "canned_coffee", "espresso", "hand_warmer"),
            CityGoods.Machine("residential:vending_apt", "canned_coffee", "ice_soda", "energy_drink", "dry_cell"),
            CityGoods.Machine("riverside:vending", "ice_soda", "canned_coffee", "popsicle"),
            CityGoods.Machine("roads:vending_1", "ice_soda", "energy_drink"),
            CityGoods.Machine("roads:vending_3", "canned_coffee", "ice_soda"),
            CityGoods.Machine("roads:vending_5", "canned_coffee", "energy_drink"),
            CityGoods.Machine("roads:vending_6", "canned_coffee", "ice_soda"),
            CityGoods.Machine("roads:vending_7", "canned_coffee", "espresso"),
            CityGoods.Machine("roads:vending_9", "ice_soda", "energy_drink"),
        };
    }
}
