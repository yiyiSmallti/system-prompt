using D = SystemPrompt.World.DailySteps;
using S = SystemPrompt.World.NightPlan;

namespace SystemPrompt.World
{
    // 委托板上的小委托（写手丙），二十四种，每天早上贴四张。没有接任务的对话，正文就是板上那张纸条。
    // 要当面说话的那些人在 NpcsDaily.cs，接了委托才出来；其余写成一句称呼的委托人只在纸条上，由 story/13-night.yarn 里 Daily* 节点的旁白交代。
    // 隔几天会再贴出来，所以每一条都要能反复做：用到的东西交货时收走，买来的在路上吃掉了也有话说。
    public static partial class WorldContent
    {
        public static readonly QuestDef[] Dailies =
        {
            // ---------------------------------------------------------------- 樱花道
            new QuestDef
            {
                Id = "daily_balloon", Daily = true, Title = "气球在树上", Giver = "刚哭完的小朋友", Area = "sakura",
                Blurb = "我的气球在樱花树上。它自己上去的，不是我没拿稳。",
                Steps = new[]
                {
                    D.Pick("balloon", "sakura:balloon_tree", "去小公园的樱花树上，把气球摘下来"),
                    D.Go("give", "sakura:swing", "DailyBalloon_End", "拿到秋千那边"),
                },
                Reward = new Reward { Tokens = 3000, Exp = 30 },
            },
            new QuestDef
            {
                Id = "daily_bouquet", Daily = true, Title = "不知道该谢谁", Giver = "四月花铺", Area = "sakura",
                Blurb = "有人订了一束花，送给每天早上扫花瓣的那位。没留名字，卡片上就一个字。",
                Steps = new[]
                {
                    D.Go("take", "sakura:shop_florist", "DailyBouquet_Take", "去四月花铺取花"),
                    D.Go("give", "sakura:daily_sweep", "DailyBouquet_End", "送到水渠边，找扫花瓣的人"),
                },
                Reward = new Reward { Tokens = 3000, Exp = 30 },
            },
            new QuestDef
            {
                Id = "daily_steps", Daily = true, Title = "还差两千步", Giver = "躺着的人", Area = "sakura",
                Blurb = "手环借你戴着走一圈。我在野餐草坡躺着，替你加油。",
                Steps = new[]
                {
                    D.Go("track", "campus_sports:photo_finish", null, "戴着手环，先去跑道"),
                    D.Go("tower", "riverside:lighthouse", null, "再走到堤顶的小灯塔"),
                    D.Go("back", "sakura:sit_picnic", "DailySteps_End", "回野餐草坡还手环"),
                },
                Reward = new Reward { Tokens = 4000, Exp = 40 },
            },

            // ---------------------------------------------------------------- 学园
            new QuestDef
            {
                Id = "daily_envelope", Daily = true, Title = "粉色信封", Giver = "不敢捡的人", Area = "campus_main",
                Blurb = "中庭长椅上有个粉色信封，放了一上午，谁都不敢捡。求一个胆子大的。",
                Steps = new[]
                {
                    D.Pick("envelope_pink", "campus_main:courtyard_envelope", "去中庭，把那个信封捡起来"),
                    D.Room("give", "library", "desk", "DailyEnvelope_End", "看看背面写了什么，送过去"),
                },
                Reward = new Reward { Tokens = 3000, Exp = 30 },
            },
            new QuestDef
            {
                Id = "daily_shuttle", Daily = true, Title = "二十比二十", Giver = "毕业三年的人", Area = "campus_main",
                Blurb = "听说体育馆灯架上那只羽毛球，今天自己掉下来了。我毕业了，进不去。能不能捡给我？",
                Steps = new[]
                {
                    D.Pick("shuttlecock", "gym:under_light", "去体育馆的灯架底下找羽毛球", "gym"),
                    D.Go("give", "campus_main:daily_gate", "DailyShuttle_End", "拿到校门外面"),
                },
                Reward = new Reward { Tokens = 3000, Exp = 30 },
            },
            new QuestDef
            {
                Id = "daily_soda", Daily = true, Title = "三瓶冰的", Giver = "篮球场", Area = "campus_sports",
                Blurb = "三瓶冰汽水，送到篮球场。快。",
                Steps = new[]
                {
                    D.Buy("ice_soda", 3, "买三瓶冰镇汽水"),
                    D.Go("give", "campus_sports:talk_basket", "DailySoda_End", "送到篮球场，别在路上喝了"),
                },
                Reward = new Reward { Tokens = 4500, Exp = 30 },
            },
            new QuestDef
            {
                Id = "daily_water", Daily = true, Title = "漏水的水壶", Giver = "园艺部", Area = "campus_sports",
                Blurb = "菜地渴了。水壶在小温室门口，漏的，走快点。",
                Steps = new[]
                {
                    D.Pick("watering_can", "campus_main:greenhouse_can", "去小温室门口拿水壶"),
                    D.Go("give", "campus_sports:garden", "DailyWater_End", "趁水还没漏完，走到菜地"),
                },
                Reward = new Reward { Tokens = 3000, Exp = 30 },
            },
            new QuestDef
            {
                Id = "daily_cable", Daily = true, Title = "停产的接口", Giver = "电脑部", Area = "campus_sports",
                Blurb = "求一根老接口的线，二手摊脚边的纸箱里应该有。别问为什么不换机柜。",
                Steps = new[]
                {
                    D.Pick("cable_coil", "oldtown:cable_box", "去老街的二手摊翻翻纸箱"),
                    D.Room("give", "club_ai", "look_rack", "DailyCable_End", "拿到电脑部，插在机柜上"),
                },
                Reward = new Reward { Tokens = 5000, Exp = 40 },
            },

            // ---------------------------------------------------------------- 商店街和车站
            new QuestDef
            {
                Id = "daily_popup", Daily = true, Title = "第 999,999 位", Giver = "arcade_staff", Area = "shopping",
                Blurb = "抓娃娃机从昨天起就在弹窗，关掉一个出来两个。会关弹窗的人请来。",
                Steps = new[] { D.Room("close", "arcade", "arcade_claw_1", "DailyPopup_End", "去像素乐园，把弹窗关掉", S.Lunch, S.AfterSchool, S.Evening, S.LateNight) },
                Reward = new Reward { Tokens = 6000, Exp = 60 },
            },
            new QuestDef
            {
                Id = "daily_lamp", Daily = true, Title = "请勿直视", Giver = "后巷的住户", Area = "shopping",
                Blurb = "后门那盏灯，有人看它就灭，不看它就亮。电工来了三次，三次都是好的。",
                Steps = new[] { D.Go("lamp", "shopping:alley_cat", "DailyLamp_End", "天黑以后，去后门看看那盏灯", S.Evening, S.LateNight) },
                Reward = new Reward { Tokens = 4000, Exp = 40 },
            },
            new QuestDef
            {
                Id = "daily_bento", Daily = true, Title = "给爸爸", Giver = "家庭餐厅", Area = "station",
                Blurb = "有份便当放错了地方，在我们出餐口躺着。看条子，应该是给出租车司机的。",
                Steps = new[]
                {
                    D.Go("take", "station:diner", "DailyBento_Take", "去家庭餐厅的出餐口取便当"),
                    D.Go("give", "station:taxi_stand", "DailyBento_End", "送到出租车候车处"),
                },
                Reward = new Reward { Tokens = 3500, Exp = 30 },
            },
            new QuestDef
            {
                Id = "daily_photo", Daily = true, Title = "三、二、一", Giver = "两位游客", Area = "station",
                Blurb = "想在那个大圆环前面拍张合影。不会用自拍杆，也不想学。",
                Steps = new[]
                {
                    new QuestStep { Id = "shot", Text = "在镜原之镜前面拍一张", Kind = StepKind.Photo, Target = "station:mirror_photo" },
                    D.Go("show", "station:ring_bench_1", "DailyPhoto_End", "拿给花坛边的两位看看"),
                },
                Reward = new Reward { Tokens = 3500, Exp = 30 },
            },
            new QuestDef
            {
                Id = "daily_teddy", Daily = true, Title = "乘客一名，毛绒", Giver = "station_staff", Area = "station",
                Blurb = "乘客一名，毛绒，无票。在站台长椅上坐了一夜。请送回家。",
                Steps = new[]
                {
                    D.Pick("teddy_bear", "station:bear_seat", "去镜原站的站台，接一位乘客"),
                    D.Go("give", "residential:clinic", "DailyTeddy_End", "照脚底绣的地址，送到小诊所"),
                },
                Reward = new Reward { Tokens = 4000, Exp = 40 },
            },

            // ---------------------------------------------------------------- 老街夜市
            new QuestDef
            {
                Id = "daily_pudding", Daily = true, Title = "今日比分", Giver = "豆花摊", Area = "oldtown",
                Blurb = "甜的咸的吵了三年，今天就差一票。来投，管一碗。",
                Steps = new[] { D.Go("vote", "oldtown:stall_tofu", "DailyPudding_End", "晚上，去豆花摊投一票", S.Evening, S.LateNight) },
                Reward = new Reward { Tokens = 3000, Exp = 30 },
            },
            new QuestDef
            {
                Id = "daily_queue", Daily = true, Title = "替我排一会儿", Giver = "有急事的人", Area = "oldtown",
                Blurb = "拉面店门口，帮我占个位子。我去打个电话，五分钟。真的五分钟。",
                Steps = new[] { D.Go("wait", "oldtown:ramen_queue", "DailyQueue_End", "晚上，去深夜拉面门口坐着", S.Evening, S.LateNight) },
                Reward = new Reward { Tokens = 3500, Exp = 30 },
            },

            // ---------------------------------------------------------------- 住宅区
            new QuestDef
            {
                Id = "daily_poster", Daily = true, Title = "日期待定", Giver = "landlord", Area = "residential",
                Blurb = "社区运动会的海报，贴三处。日期空着没关系。没什么事，就空着。",
                Steps = new[]
                {
                    D.Go("take", "residential:mailbox", "DailyPoster_Take", "去公寓信箱取海报"),
                    D.Go("laundry", "residential:laundry", null, "第一张，贴在自助洗衣房"),
                    D.Go("bath", "oldtown:bath", null, "第二张，贴在老街的澡堂外面"),
                    D.Go("trellis", "riverside:trellis", "DailyPoster_End", "第三张，贴在河堤的藤架长廊"),
                },
                Reward = new Reward { Tokens = 6000, Exp = 50 },
            },
            new QuestDef
            {
                Id = "daily_croissant", Daily = true, Title = "起不来", Giver = "203 住户", Area = "residential",
                Blurb = "可颂八点就卖完，我八点才起。请解决这个矛盾。",
                Steps = new[]
                {
                    D.Buy("bread_croissant", 1, "去麦田面包房买一只可颂"),
                    D.Go("give", "residential:mailbox", "DailyCroissant_End", "放进公寓 203 的信箱"),
                },
                Reward = new Reward { Tokens = 3500, Exp = 30 },
            },
            new QuestDef
            {
                Id = "daily_sunset", Daily = true, Title = "朝北的窗户", Giver = "诊所靠窗的病人", Area = "residential",
                Blurb = "腿打了石膏，窗户朝北。麻烦替我看一眼今天的夕阳，回来说给我听。",
                Steps = new[]
                {
                    D.Go("look", "riverside:lighthouse", null, "傍晚，去堤顶的小灯塔看夕阳", S.AfterSchool, S.Evening),
                    D.Go("tell", "residential:daily_window", "DailySunset_End", "回小诊所，说给最边上那扇窗户听"),
                },
                Reward = new Reward { Tokens = 4000, Exp = 40 },
            },
            new QuestDef
            {
                Id = "daily_cats", Daily = true, Title = "今天有几只猫", Giver = "猫粮赞助人", Area = "residential",
                Blurb = "请数一数今天有几只猫。数仔细，上次有人多报了一只。",
                Steps = new[]
                {
                    D.Go("one", "sakura:cat_studio", null, "樱花道的花坛边"),
                    D.Go("two", "shopping:alley_cat", null, "商店街的后门灯下"),
                    D.Go("rest", "residential:cat_corner", "DailyCats_End", "住宅区，洗衣房后面的空地"),
                },
                Reward = new Reward { Tokens = 4000, Exp = 40 },
            },
            new QuestDef
            {
                Id = "daily_toolbox", Daily = true, Title = "最常用的那把", Giver = "修车的大叔", Area = "residential",
                Blurb = "工具箱落在小码头了，请送来公寓车棚。里面的螺丝刀少一把，我知道，不怪你。",
                Steps = new[]
                {
                    D.Pick("toolbox", "riverside:pier_box", "去河堤的小码头拿工具箱"),
                    D.Go("give", "residential:bike_shed", "DailyToolbox_End", "送到公寓楼下的车棚"),
                },
                Reward = new Reward { Tokens = 4000, Exp = 40 },
            },

            // ---------------------------------------------------------------- 河堤公园
            new QuestDef
            {
                Id = "daily_kite", Daily = true, Title = "再来一根", Giver = "放风筝的大叔", Area = "riverside",
                Blurb = "风筝断了线，往小码头那边去了。骨架是冰棍棍子接的，请轻拿。",
                Steps = new[]
                {
                    D.Pick("kite", "riverside:kite_pier", "去小码头把风筝摘下来"),
                    D.Go("give", "riverside:levee", "DailyKite_End", "拿回堤顶"),
                },
                Reward = new Reward { Tokens = 3000, Exp = 30 },
            },
            new QuestDef
            {
                Id = "daily_notebook", Daily = true, Title = "后半本", Giver = "荷花池边的老先生", Area = "riverside",
                Blurb = "丢了一本皮面笔记本。前半本有字，后半本没有。没有字的那半本更要紧。",
                Steps = new[]
                {
                    D.Pick("notebook_leather", "riverside:trellis_book", "去藤架长廊的长椅上找找"),
                    D.Go("give", "riverside:lotus", "DailyNotebook_End", "送到荷花池边"),
                },
                Reward = new Reward { Tokens = 3500, Exp = 30 },
            },

            // ---------------------------------------------------------------- 神社
            new QuestDef
            {
                Id = "daily_omikuji", Daily = true, Title = "大凶", Giver = "不敢回去的人", Area = "shrine",
                Blurb = "抽到大凶，吓得扔在手水舍就跑了。能不能帮我绑到神签架上？我不敢看第二眼。",
                Steps = new[]
                {
                    D.Pick("omikuji", "shrine:temizuya", "去手水舍边上，把神签捡起来"),
                    D.Go("tie", "shrine:omikuji", "DailyOmikuji_End", "绑到神签处的架子上"),
                },
                Reward = new Reward { Tokens = 3000, Exp = 30 },
            },
            new QuestDef
            {
                Id = "daily_whale", Daily = true, Title = "又不见了", Giver = "miko", Area = "shrine",
                Blurb = "供桌上的小石鲸又不见了。它总往水边跑，请在小码头附近找找。状态：处理中。",
                Steps = new[]
                {
                    D.Pick("stone_whale", "riverside:pier_whale", "去河堤的小码头找小石鲸"),
                    D.Go("give", "shrine:whale_base", "DailyWhale_End", "放回两头石鲸中间"),
                },
                Reward = new Reward { Tokens = 5000, Exp = 40 },
            },
        };
    }

    // 小委托的步骤都是这四种，写成一行一步。单独一个类，免得和别的写手在 WorldContent 里的同名成员撞上。
    static class DailySteps
    {
        // 捡一样东西；场所默认在城里。
        public static QuestStep Pick(string item, string spot, string text, string place = "city") =>
            new QuestStep { Id = "find", Text = text, Kind = StepKind.Collect, Target = item, Place = place, Drops = new[] { item + "@" + spot } };

        public static QuestStep Buy(string item, int count, string text) => new QuestStep { Id = "buy", Text = text, Kind = StepKind.Buy, Target = item, Count = count };

        // 走到城里的一个地方；node 是 null 就只是路过。
        public static QuestStep Go(string id, string spot, string node, string text, params string[] slots) =>
            new QuestStep { Id = id, Text = text, Kind = StepKind.Reach, Target = spot, Node = node, Slots = slots };

        // 走到一间屋子里的一个地方。
        public static QuestStep Room(string id, string room, string spot, string node, string text, params string[] slots) =>
            new QuestStep { Id = id, Text = text, Kind = StepKind.Reach, Target = $"{room}:{spot}", Place = room, Node = node, Slots = slots };
    }
}
