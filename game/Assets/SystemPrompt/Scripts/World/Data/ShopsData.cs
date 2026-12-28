using System.Linq;
using P = SystemPrompt.World.CityPlan;

namespace SystemPrompt.World
{
    // 全城的店（写手乙）：店名、谁看店、进门听见的一句、货架、营业时段。
    // Id 和场景里的点对得上就会自己接上柜台：屋里的店写房间 id，街上的摊写「街区:名字」；二手摊跟着摊主走。
    // Keeper 写人物 id；没有名字的摊主直接写怎么称呼。
    public static partial class WorldContent
    {
        public static readonly ShopDef[] ShopList =
        {
            // ---------------------------------------------------------------- 学校
            new ShopDef
            {
                Id = "canteen", Name = "食堂", Keeper = "canteen_aunt", Hello = "几两？说实话。",
                Slots = new[] { P.Morning, P.InClass, P.Lunch, P.AfterSchool, P.Evening },
                Stock = CityGoods.Shelf("set_meal", "curry_rice", "omurice").Prepend(CityGoods.Few("white_rice", 3)).ToArray(),
            },
            new ShopDef
            {
                Id = "campus_main:vending", Name = "售货机角", Keeper = "售货机", Hello = "请投币。本机只会说这一句。",
                Stock = CityGoods.Shelf("canned_coffee", "ice_soda", "energy_drink"),
            },

            // ---------------------------------------------------------------- 商店街
            // 白班夜班是两个人，进门先开口的是收银机。
            new ShopDef
            {
                Id = "conbini", Name = "缓存便利店", Keeper = "收银机", Hello = "欢迎光临。您上次看过的商品，已经为您留在原处。",
                Stock = CityGoods.Shelf("onigiri", "bento", "bento_deluxe", "oden", "canned_coffee", "espresso", "energy_drink", "mints", "hand_warmer", "sim_card",
                    "first_aid", "backup_drive", "spicy_strip", "spicy_pack", "ice_soda", "dry_cell", "hand_fan", "mute_mode", "reconnect"),
            },
            new ShopDef
            {
                Id = "bookshop", Name = "断章书店", Keeper = "book_owner", Hello = "随便翻。价钱写在最后一页，你自己看，别念出来。", Slots = P.OpenHours,
                Stock = CityGoods.Shelf("book_hard", "book_dictionary", "book_encyclopedia", "note_pad", "brass_bookmark", "leather_planner"),
            },
            new ShopDef
            {
                Id = "phone_shop", Name = "满格通讯", Keeper = "phone_master", Hello = "先重启一下。……不是来修的？那看看镜头。", Slots = P.OpenHours,
                Stock = CityGoods.Shelf("lens_wide", "lens_macro", "lens_tele", "lens_night", "sim_card"),
            },
            new ShopDef
            {
                Id = "homeware", Name = "锅碗瓢盆生活馆", Keeper = "homeware_boss", Hello = "敲敲看！声音对了再谈价钱！", Slots = P.OpenHours,
                Stock = CityGoods.Shelf("ladle_steel", "ladle_large", "ladle_thermo", "rice_sack", "lunchbox_xl", "pillow"),
            },
            new ShopDef
            {
                Id = "accessory", Name = "星屑饰品", Keeper = "accessory_owner", Hello = "慢慢看。成对的都卖，单只的不卖，它们在等人。",
                Slots = new[] { P.Lunch, P.AfterSchool, P.Evening },
                Stock = CityGoods.Shelf("chain_amethyst", "chain_tassel", "plug_ram", "plug_context", "plug_thermostat", "plug_heatpad", "whale_keychain"),
            },
            new ShopDef
            {
                Id = "boutique", Name = "换季 WARDROBE", Keeper = "boutique_staff", Hello = "夏装到齐了。加绒的那件，您就当提前买明年的。", Slots = P.OpenHours,
                Stock = CityGoods.Shelf("wear_sport", "wear_runner", "wear_windbreaker", "wear_raincoat", "wear_flame", "wear_hoodie", "wear_bluelight"),
            },
            new ShopDef
            {
                Id = "arcade", Name = "像素乐园", Keeper = "arcade_staff", Hello = "代币在左边，吃的在右边！投币之前先擦手！", Slots = P.CafeHours,
                Stock = CityGoods.Shelf("popsicle", "ice_soda", "energy_drink", "spicy_strip", "whale_keychain"),
            },
            new ShopDef
            {
                Id = "shopping:tea_stall", Name = "奶茶铺", Keeper = "奶茶铺店员", Hello = "三分糖。珍珠先喝完的，别回来找我。", Slots = new[] { P.Lunch, P.AfterSchool, P.Evening },
                Stock = CityGoods.Shelf("milk_tea", "crepe"),
            },
            new ShopDef
            {
                Id = "shopping:gacha", Name = "扭蛋机角", Keeper = "扭蛋机", Hello = "转出来都是鲸鱼。想要别的，也是鲸鱼。",
                Stock = CityGoods.Shelf("whale_keychain"),
            },

            // ---------------------------------------------------------------- 樱花道
            new ShopDef
            {
                Id = "cafe", Name = "三点咖啡", Keeper = "cafe_owner", Hello = "喝什么？奶泡上那个是鲸，不是叶子。", Slots = P.CafeHours,
                Stock = CityGoods.Shelf("latte", "espresso", "cake_slice", "parfait", "omurice"),
            },
            // 可颂早上七点出炉，八点就没了。
            new ShopDef
            {
                Id = "bakery", Name = "麦田面包房", Keeper = "baker", Hello = "左边的刚出炉！右边的再等三分钟！",
                Slots = new[] { P.Morning, P.InClass, P.Lunch, P.AfterSchool, P.Evening },
                Stock = CityGoods.Shelf("bread_melon", "bread_curry", "cake_slice").Prepend(CityGoods.Few("bread_croissant", 3)).ToArray(),
            },
            new ShopDef
            {
                Id = "sakura:shop_florist", Name = "四月花铺", Keeper = "花铺老板", Hello = "白玫瑰就剩这些。送谁不用告诉我，我看得出来。",
                Slots = new[] { P.Morning, P.InClass, P.Lunch, P.AfterSchool, P.Evening },
                Stock = CityGoods.Shelf("white_roses"),
            },

            // ---------------------------------------------------------------- 老街夜市
            new ShopDef
            {
                Id = "ramen", Name = "深夜拉面 鲸", Keeper = "ramen_uncle", Hello = "先喝汤。", Slots = new[] { P.Evening, P.LateNight },
                Stock = CityGoods.Shelf("ramen_bowl"),
            },
            // 「今晚的新菜」做完以后，和鲸井说话打开的是这一张：黑板上多了米饭。
            new ShopDef
            {
                Id = "ramen_rice", Name = "深夜拉面 鲸", Keeper = "ramen_uncle", Hello = "先喝汤，先吃饭，都行。", Slots = new[] { P.Evening, P.LateNight },
                Stock = CityGoods.Shelf("ramen_bowl", "white_rice"),
            },
            new ShopDef
            {
                Id = "scrap", Name = "二手电子摊", Keeper = "scrap_seller", Hello = "能亮的都在这儿。不亮的别急，我还没修到它。", Slots = P.Market,
                Stock = CityGoods.Shelf("dry_cell", "hand_fan", "sim_card", "backup_drive"),
            },
            CityGoods.Cook("skewer", "烤串摊", "盐的酱的各一串。别跟我说只要一种。", "yakitori"),
            CityGoods.Cook("tako", "章鱼烧摊", "里面真的有章鱼。不信你先咬一个。", "takoyaki"),
            CityGoods.Cook("syrup", "糖水摊", "糖水熬过头了。正好，裹苹果。", "candy_apple"),
            CityGoods.Cook("chick", "炸鸡摊", "炸鸡卖完了。配炸鸡的还有。", "ice_soda", "spicy_strip", "spicy_pack"),
            CityGoods.Cook("iron", "铁板面摊", "面没了，铁板还热着。给你煎个蛋包饭？", "omurice"),
            CityGoods.Cook("tofu", "豆花摊", "甜的咸的一个价。要吵去隔壁桌吵。", "tofu_pudding"),
            CityGoods.Stall("sugar", "糖画摊", "一笔画完，中间不能停。别逗我笑。", "sugar_whale"),
            CityGoods.Cook("potato", "烤红薯摊", "先捂手，再剥皮。急着吃的都烫过嘴。", "sweet_potato"),
            CityGoods.Stall("ice", "水果冰摊", "慢点吃。吃快了，太阳穴会来找你。", "popsicle", "parfait"),

            // ---------------------------------------------------------------- 河堤和神社
            new ShopDef
            {
                Id = "riverside:coffee_truck", Name = "流动咖啡车", Keeper = "咖啡车老板", Hello = "今天停这儿。明天停哪儿，看风。", Slots = P.Daytime, Hot = true,
                Stock = CityGoods.Shelf("latte", "espresso", "canned_coffee"),
            },
            new ShopDef
            {
                Id = "shrine:teahouse", Name = "茶屋", Keeper = "茶屋的婆婆", Hello = "坐哪儿都行。茶不要钱，点心要。", Slots = P.Daytime,
                Stock = CityGoods.Shelf("taiyaki", "onigiri"),
            },
            new ShopDef
            {
                Id = "shrine:omikuji", Name = "神签处", Keeper = "miko", Hello = "签每人三支，周边不限量。都不算供品。", Slots = P.Daytime,
                Stock = CityGoods.Shelf("whale_keychain", "hand_warmer", "mints"),
            },
        };
    }

    // 货架的简写。价钱就是道具表里的价（design/items.md）；id 写错时价钱是 0，Content.Check 会报出来。
    static class CityGoods
    {
        // 每天只有这么多份的。
        public static ShopItem Few(string item, int perDay) => new ShopItem { Item = item, Price = Items.Find(item)?.Price ?? 0, PerDay = perDay };

        public static ShopItem[] Shelf(params string[] items) => items.Select(i => Few(i, 0)).ToArray();

        // 街上的售货机。每一台说的都是同一句。
        public static ShopDef Machine(string id, params string[] items) =>
            new ShopDef { Id = id, Name = "自动售货机", Keeper = "售货机", Hello = "请投币。本机只会说这一句。", Stock = Shelf(items) };

        // 夜市的摊子，放学后摆到深夜。id 是场景里 stall_ 后面那截。
        public static ShopDef Stall(string id, string name, string hello, params string[] items) =>
            new ShopDef { Id = "oldtown:stall_" + id, Name = name, Keeper = name.Substring(0, name.Length - 1) + "摊主", Hello = hello, Slots = P.Market, Stock = Shelf(items) };

        // 开着火的摊子。
        public static ShopDef Cook(string id, string name, string hello, params string[] items)
        {
            var stall = Stall(id, name, hello, items);
            stall.Hot = true;
            return stall;
        }
    }
}
