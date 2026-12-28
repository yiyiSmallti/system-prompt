using P = SystemPrompt.World.CityPlan;

namespace SystemPrompt.World
{
    // 城里有名字的人（写手乙）。对话在 story/12-city.yarn 的 City_* 节点。
    // 夜班店员、占卜摊主、巫女、站员、房东在 NpcsNight.cs。
    public static partial class WorldContent
    {
        public static readonly NpcDef[] NpcsCity =
        {
            // ---------------------------------------------------------------- 商店街
            new NpcDef
            {
                Id = "clerk_day", Name = "朝仓", Look = "clerk_day", Title = "缓存便利店 白班", Node = "City_ClerkDay", Shop = "conbini", Height = 1.58f,
                Plan = new[] { P.In("conbini", "counter", "work/register", P.Morning, P.InClass, P.Lunch, P.AfterSchool).With("work fix_hair") },
            },
            new NpcDef
            {
                Id = "book_owner", Name = "末次", Look = "book_owner", Title = "断章书店 店主", Node = "City_BookOwner", Shop = "bookshop", Height = 1.78f,
                Plan = new[] { P.At("oldtown:book_stall", "crouch/squat", P.Morning), P.In("bookshop", "counter", "work/read_stand", P.OpenHours).With("look_up") },
            },
            new NpcDef
            {
                Id = "phone_master", Name = "波多野", Look = "phone_master", Title = "满格通讯 师傅", Node = "City_PhoneMaster", Shop = "phone_shop", Height = 1.70f,
                Plan = new[] { P.In("phone_shop", "counter", "work/tinker", P.OpenHours).With("scratch") },
            },
            new NpcDef
            {
                Id = "homeware_boss", Name = "锅岛", Look = "homeware_boss", Title = "锅碗瓢盆生活馆 老板娘", Node = "City_HomewareBoss", Shop = "homeware", Height = 1.60f,
                Plan = new[] { P.In("homeware", "counter", "work/wipe", P.OpenHours).With("register look_around") },
            },
            new NpcDef
            {
                Id = "accessory_owner", Name = "星川", Look = "accessory_owner", Title = "星屑饰品 店主", Node = "City_AccessoryOwner", Shop = "accessory", Height = 1.67f,
                Plan = new[] { P.In("accessory", "counter", "work/tinker", P.Lunch, P.AfterSchool, P.Evening).With("register fix_hair") },
            },
            new NpcDef
            {
                Id = "boutique_staff", Name = "四月一日", Look = "boutique_staff", Title = "换季 WARDROBE 店员", Node = "City_BoutiqueStaff", Shop = "boutique", Height = 1.72f,
                Plan = new[] { P.In("boutique", "boutique_counter", "stand/hand_hip", P.OpenHours).With("invite look_around") },
            },
            new NpcDef
            {
                Id = "arcade_staff", Name = "八木", Look = "arcade_staff", Title = "像素乐园 店员", Node = "City_ArcadeStaff", Shop = "arcade", Height = 1.56f,
                Plan = new[] { P.In("arcade", "arcade_prize", "work", P.CafeHours).With("register beckon") },
            },
            new NpcDef
            {
                Id = "record_owner", Name = "音无", Look = "record_owner", Title = "旧唱片行 老板", Node = "City_RecordOwner", Height = 1.73f,
                Plan = new[] { P.At("shopping:record_shop", "lean", P.OpenHours).With("nod look_up") },
            },

            // ---------------------------------------------------------------- 樱花道
            new NpcDef
            {
                Id = "cafe_owner", Name = "三枝", Look = "cafe_owner", Title = "三点咖啡 店主", Node = "City_CafeOwner", Shop = "cafe", Height = 1.64f,
                Plan = new[] { P.In("cafe", "cafe_order", "work/coffee", P.CafeHours).With("wipe register") },
            },
            new NpcDef
            {
                Id = "baker", Name = "麦田", Look = "baker", Title = "麦田面包房 面包师", Node = "City_Baker", Shop = "bakery", Height = 1.62f,
                Plan = new[] { P.In("bakery", "bakery_cashier", "work/register").With("work wipe_sweat") },
            },
            new NpcDef
            {
                Id = "photographer", Name = "影山", Look = "photographer", Title = "照相馆 摄影师", Node = "City_Photographer", Height = 1.76f,
                Plan = new[] { P.At("sakura:shop_photo", "stand/camera_stand", P.Studio).With("photo_kneel look_up") },
            },

            // ---------------------------------------------------------------- 老街夜市
            new NpcDef
            {
                Id = "ramen_uncle", Name = "鲸井", Look = "ramen_uncle", Title = "深夜拉面 鲸 店主", Node = "City_RamenUncle", Shop = "ramen", Height = 1.74f,
                Plan = new[] { P.In("ramen", "ramen_order", "work/cook", P.Evening, P.LateNight).With("stir work") },
            },
            new NpcDef
            {
                Id = "clocksmith", Name = "时任", Look = "clocksmith", Title = "钟表修理铺", Node = "City_Clocksmith", Height = 1.71f,
                Plan = new[] { P.In("bakery", "bakery_breadwall", "stand/hands_back", P.Morning).With("pocket_watch"), P.At("oldtown:clock_bench", "work/tinker", P.OpenHours).With("look_up") },
            },
            new NpcDef
            {
                Id = "scrap_seller", Name = "古谷", Look = "scrap_seller", Title = "二手电子 摊主", Node = "City_ScrapSeller", Shop = "scrap", Height = 1.75f,
                Plan = new[] { P.At("oldtown:stall_chip", "work/tinker", P.Market).With("hawk") },
            },
            new NpcDef
            {
                Id = "mask_seller", Name = "葛叶", Look = "mask_seller", Title = "面具摊 摊主", Node = "City_MaskSeller", Height = 1.66f,
                Plan = new[] { P.At("oldtown:stall_mask", "work", P.Market).With("beckon") },
            },
            new NpcDef
            {
                Id = "lost_child", Name = "小满", Look = "lost_child", Title = "七岁零四个月", Node = "City_LostChild", Height = 1.19f,
                Plan = new[] { P.At("oldtown:mask_stool", "sit", P.AfterSchool).With("look_around"), P.At("oldtown:bridge", "sit", P.Evening).With("look_up look_around") },
            },

            // ---------------------------------------------------------------- 车站、河堤、住宅区
            new NpcDef
            {
                Id = "courier", Name = "飞田", Look = "courier", Title = "外卖骑手", Node = "City_Courier", Height = 1.77f,
                Plan = new[] { P.At("station:ring_bench_2", "sit/sit_phone", P.Lunch, P.AfterSchool, P.Evening).With("check_watch look_around") },
            },
            new NpcDef
            {
                Id = "river_grandpa", Name = "渡边", Look = "river_grandpa", Title = "小码头 船夫", Node = "City_RiverGrandpa", Height = 1.65f,
                Plan = new[]
                {
                    P.At("riverside:reed", "stand/hands_back", P.Morning, P.InClass).With("look_up"), P.At("riverside:grandpa", "sit/sit_fan", P.Lunch, P.AfterSchool),
                    P.At("riverside:boat_seat", "sit/sit_doze", P.Evening),
                },
            },
            new NpcDef
            {
                Id = "cat_granny", Name = "猫奶奶", Look = "cat_granny", Title = "猫的集会 主席", Node = "City_CatGranny", Height = 1.50f,
                Plan = new[]
                {
                    // 早晨在水管那只橘猫跟前放罐头，晚上逗它，放学后坐回小板凳上织毛衣。
                    P.At("residential:cat_feed", "stand/hands_back", P.Morning).With("feed_cat"), P.At("residential:sit_laundry", "sit/sit_doze", P.InClass),
                    P.At("residential:cat_corner", "sit/sit_knit", P.AfterSchool), P.At("residential:cat_feed", "stand/tease_cat", P.Evening),
                    P.In("arcade", "arcade_shooter", "use/play_arcade", P.Lunch),
                },
            },
        };

        // 新说话人的显示名，并进 GameData.ReservedNames，免得玩家取成同名。
        public static readonly string[] SpeakersCity =
        {
            "朝仓", "末次", "波多野", "锅岛", "星川", "四月一日", "八木", "音无", "三枝", "麦田", "影山", "鲸井", "时任", "古谷", "葛叶", "小满", "飞田", "渡边", "猫奶奶",
        };
    }

    // 作息的简写。单独一个类，免得和别的写手在 WorldContent 里的同名成员撞上。
    static class CityPlan
    {
        public const string Morning = "morning", InClass = "class", Lunch = "lunchtime", AfterSchool = "after_school", Evening = "evening", LateNight = "late_night";

        // 常用的几段：有太阳的时候、照相馆、普通铺子、咖啡和游戏厅、夜市。
        public static readonly string[] Daytime = { Morning, InClass, Lunch, AfterSchool };
        public static readonly string[] Studio = { InClass, Lunch, AfterSchool };
        public static readonly string[] OpenHours = { InClass, Lunch, AfterSchool, Evening };
        public static readonly string[] CafeHours = { Lunch, AfterSchool, Evening, LateNight };
        public static readonly string[] Market = { AfterSchool, Evening, LateNight };

        // 室外：spot 写「街区:名字」。
        public static NpcPlan At(string spot, string pose, params string[] slots) => new NpcPlan { Slots = slots, Spot = spot, Pose = pose };

        // 室内：逻辑名是「房间:名字」。
        public static NpcPlan In(string room, string spot, string pose, params string[] slots) => new NpcPlan { Slots = slots, Place = room, Spot = $"{room}:{spot}", Pose = pose };
    }
}
