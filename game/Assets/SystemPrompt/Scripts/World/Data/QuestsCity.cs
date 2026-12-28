using P = SystemPrompt.World.CityPlan;
using Q = SystemPrompt.World.CitySteps;

namespace SystemPrompt.World
{
    // 城里的十条委托（写手乙）。对话在 story/12-city.yarn，节点前缀就是任务名；地点的说明在 SpotNamesCity.cs。
    // 人在屋里的步骤要写 Place：关着门的店会为这一步留门，标记也才知道该指哪道门。
    public static partial class WorldContent
    {
        public static readonly QuestDef[] QuestsCity =
        {
            new QuestDef
            {
                Id = "cat_meeting", Title = "猫的集会", Giver = "cat_granny", Area = "residential",
                Blurb = "洗衣房后面的空地上，有位老奶奶在给调料点名。应到四位，实到零位。",
                StartNode = "CatMeeting_Start", Slots = new[] { P.Morning, P.AfterSchool, P.Evening },
                Steps = new[]
                {
                    new QuestStep
                    {
                        Id = "conbini", Text = "橘的那只怕黑。去灯最亮的店里问问", Kind = StepKind.Reach, Target = "conbini:counter",
                        Place = "conbini", Node = "CatMeeting_Conbini",
                    },
                    new QuestStep
                    {
                        Id = "bookshop", Text = "黑的那只坐办公室。去断章书店找它", Kind = StepKind.Talk, Target = "book_owner",
                        Place = "bookshop", Node = "CatMeeting_Bookshop", Slots = P.OpenHours,
                    },
                    new QuestStep
                    {
                        Id = "shrine", Text = "白的那只有正式编制。去神社问千早", Kind = StepKind.Talk, Target = "miko",
                        Node = "CatMeeting_Shrine", Slots = P.Daytime,
                    },
                    new QuestStep
                    {
                        Id = "roof", Text = "三只都往西边的屋顶走了。去老街的猫道尽头", Kind = StepKind.Reach, Target = "oldtown:cat_end",
                        Node = "CatMeeting_Roof",
                    },
                    new QuestStep
                    {
                        Id = "report", Text = "会没散。回空地上告诉猫奶奶", Kind = StepKind.Talk, Target = "cat_granny",
                        Node = "CatMeeting_End", Slots = new[] { P.Morning, P.AfterSchool, P.Evening },
                    },
                },
                Reward = new Reward { Tokens = 5000, Exp = 80, Items = new[] { ("cat_teaser", 1) }, Stats = new[] { ("patience", 1) } },
            },

            // 砍价那一步谈崩了不算完，谈成了由 OldGpu_Haggle_Deal 自己推进。
            new QuestDef
            {
                Id = "old_gpu", Title = "二手显卡", Giver = "scrap_seller", Area = "oldtown",
                Blurb = "一整个摊子，只有一张转两个风扇的显卡标了价，八万八。摊主看着很怕有人买。",
                StartNode = "OldGpu_Start", Slots = P.Market,
                Steps = new[]
                {
                    new QuestStep
                    {
                        Id = "club", Text = "天天来叹气的那位，应该在学校的电脑部", Kind = StepKind.Talk, Target = "club_ai_head",
                        Place = "club_ai", Node = "OldGpu_Club", Slots = new[] { P.Lunch, P.AfterSchool, P.Evening },
                    },
                    new QuestStep
                    {
                        Id = "haggle", Text = "带着三千 token 和一箱泡面，回夜市砍价", Kind = StepKind.Script, Target = "scrap_seller",
                        Node = "OldGpu_Haggle", Slots = P.Market,
                    },
                    new QuestStep
                    {
                        Id = "install", Text = "把显卡送回电脑部", Kind = StepKind.Talk, Target = "club_ai_head",
                        Place = "club_ai", Node = "OldGpu_Install", Slots = new[] { P.Lunch, P.AfterSchool, P.Evening },
                    },
                    new QuestStep
                    {
                        Id = "seller", Text = "归还回执，要古谷签收", Kind = StepKind.Talk, Target = "scrap_seller",
                        Node = "OldGpu_End", Slots = P.Market,
                    },
                },
                Reward = new Reward { Tokens = 5000, Exp = 100, Items = new[] { ("plug_heatpad", 1) }, Stats = new[] { ("expression", 1) } },
            },

            // 早晨时任自己就站在面包房里，所以要等他回了钟表铺才接得到。
            new QuestDef
            {
                Id = "yeast", Title = "麦田的酵母", Giver = "baker", Area = "sakura",
                Blurb = "面包师在刮橱窗上的金字。四十年老酵母，三年前就死了，一个客人也没吃出来。",
                StartNode = "Yeast_Start", Slots = P.OpenHours,
                Steps = new[]
                {
                    new QuestStep
                    {
                        Id = "fetch", Text = "「别刮。我这儿有。」去老街，找门口全是钟的那家", Kind = StepKind.Talk, Target = "clocksmith",
                        Node = "Yeast_Fetch", Slots = P.OpenHours,
                    },
                    new QuestStep
                    {
                        Id = "run", Text = "两分半，把罐子送到麦田面包房。别晃，别停", Kind = StepKind.Talk, Target = "baker",
                        Place = "bakery", Node = "Yeast_Bakery", Seconds = 150,
                    },
                    new QuestStep
                    {
                        Id = "loaf", Text = "第一个面包，趁热带给时任", Kind = StepKind.Talk, Target = "clocksmith",
                        Node = "Yeast_End", Slots = P.OpenHours,
                    },
                },
                Reward = new Reward { Tokens = 5000, Exp = 80, Items = new[] { ("bread_croissant", 2), ("bread_melon", 2) }, Stats = new[] { ("knowledge", 1) } },
            },

            // 教拍照的一条：每一处影山教一招，绕城一圈。镜子、夜市和石鲸天黑以后也能拍，别的要有太阳。
            new QuestDef
            {
                Id = "eight_views", Title = "换一个角度看镜原", Giver = "photographer", Area = "sakura",
                Blurb = "照相馆橱窗里的「镜原八景」，七张全是糊的，第八只相框空着。相机里还有一卷胶卷，剩八格。",
                StartNode = "EightViews_Start", Slots = P.Studio,
                Steps = new[]
                {
                    Q.Shot("clock", "sakura:look_clock", "EightViews_Clock", "第一张，樱花道停在三点的钟柱（按拍照键取景）", P.Daytime),
                    Q.Shot("sakura", "campus_main:big_sakura", "EightViews_Sakura", "第二张，学校中庭的大樱花。别拍花", P.Daytime),
                    Q.Shot("whale", "shrine:guard_whale", "EightViews_Whale", "第三张，神社的石鲸"),
                    Q.Shot("hill", "residential:photo_view", "EightViews_Hill", "第四张，住宅区坡顶的观景平台", P.Daytime),
                    Q.Shot("market", "oldtown:night_view", "EightViews_Market", "第五张，从老街坡上俯瞰夜市"),
                    Q.Shot("mirror", "station:mirror_photo", "EightViews_Mirror", "第六张，站前的镜原之镜"),
                    Q.Shot("lighthouse", "riverside:photo_lighthouse", "EightViews_Lighthouse", "第七张，堤顶的小灯塔。下到水边，往上拍", P.Daytime),
                    Q.Shot("studio", "sakura:shop_photo", "EightViews_Studio", "第八张，标签上只写着「就在门口」", P.Studio),
                    new QuestStep
                    {
                        Id = "develop", Text = "把相机还给影山，进暗房", Kind = StepKind.Talk, Target = "photographer",
                        Node = "EightViews_End", Slots = P.Studio,
                    },
                },
                Reward = new Reward { Tokens = 5000, Exp = 120, Items = new[] { ("lens_wide", 1) }, Stats = new[] { ("perception", 1) } },
            },

            new QuestDef
            {
                Id = "lost_mask", Title = "夜市的狐狸面具", Giver = "lost_child", Area = "oldtown",
                Blurb = "石拱桥的栏杆上坐着个小女孩。她说走丢的不是她，是妈妈。",
                StartNode = "LostMask_Start", Slots = new[] { P.Evening },
                Steps = new[]
                {
                    new QuestStep
                    {
                        Id = "stall", Text = "去面具摊，找一只左耳朵缺角的白狐狸", Kind = StepKind.Talk, Target = "mask_seller",
                        Node = "LostMask_Stall", Slots = new[] { P.Evening },
                    },
                    new QuestStep
                    {
                        Id = "fortune", Text = "她说别去问算命的。去问问算命的", Kind = StepKind.Talk, Target = "fortune",
                        Node = "LostMask_Fortune", Slots = new[] { P.Evening, P.LateNight },
                    },
                    new QuestStep
                    {
                        Id = "temple", Text = "交给一个不会低头的人保管……去土地庙看看桌子底下", Kind = StepKind.Collect, Target = "mask_fox",
                        Node = "LostMask_Temple", Drops = new[] { "mask_fox@oldtown:mask_fox" }, Slots = new[] { P.AfterSchool, P.Evening },
                    },
                    new QuestStep
                    {
                        Id = "bridge", Text = "晚上，把面具带回石拱桥", Kind = StepKind.Talk, Target = "lost_child",
                        Node = "LostMask_Bridge", Slots = new[] { P.Evening },
                    },
                },
                Reward = new Reward { Tokens = 4000, Exp = 80, Stats = new[] { ("expression", 1) } },
            },

            new QuestDef
            {
                Id = "river_lantern", Title = "河灯", Giver = "river_grandpa", Area = "riverside",
                Blurb = "往灯里写一句，放进河里，第二天早上河会回信。字是歪的。",
                StartNode = "RiverLantern_Start", Slots = new[] { P.Evening },
                Steps = new[]
                {
                    new QuestStep
                    {
                        Id = "write", Text = "晚上，去亲水平台放灯。写字的那一面朝里", Kind = StepKind.Reach, Target = "riverside:water",
                        Node = "RiverLantern_Write", Slots = new[] { P.Evening, P.LateNight },
                    },
                    new QuestStep
                    {
                        Id = "reply", Text = "明天早上，去跳石那头的芦苇滩看回信", Kind = StepKind.Reach, Target = "riverside:reed",
                        Node = "RiverLantern_Reeds", Slots = new[] { P.Morning, P.InClass },
                    },
                    new QuestStep
                    {
                        Id = "pond", Text = "晚上，把河的回信放进学校中庭的水池", Kind = StepKind.Reach, Target = "campus_main:pond",
                        Node = "RiverLantern_Pond", Slots = new[] { P.Evening },
                    },
                    new QuestStep
                    {
                        Id = "tell", Text = "放学后，告诉渡边，信送到了", Kind = StepKind.Talk, Target = "river_grandpa",
                        Node = "RiverLantern_End", Slots = new[] { P.AfterSchool },
                    },
                },
                Reward = new Reward { Tokens = 4000, Exp = 100, Coop = new[] { ("ChatGPT", 2) }, Stats = new[] { ("patience", 1) } },
            },

            new QuestDef
            {
                Id = "new_ramen", Title = "今晚的新菜", Giver = "ramen_uncle", Area = "oldtown",
                Blurb = "拉面店的黑板空了两个礼拜。上次有位客人只要一碗白米饭，他说没有，她说「……哦」。",
                StartNode = "NewRamen_Start", Slots = new[] { P.Evening, P.LateNight },
                Steps = new[]
                {
                    new QuestStep
                    {
                        Id = "pot", Text = "去商店街借一口小锅。别说是鲸井要的", Kind = StepKind.Talk, Target = "homeware_boss",
                        Place = "homeware", Node = "NewRamen_Pot", Slots = P.OpenHours,
                    },
                    new QuestStep
                    {
                        Id = "fish", Text = "去河堤找渡边，要一点小鱼干", Kind = StepKind.Talk, Target = "river_grandpa",
                        Node = "NewRamen_Fish", Slots = new[] { P.Lunch, P.AfterSchool, P.Evening },
                    },
                    new QuestStep
                    {
                        Id = "bamboo", Text = "去神社挖一棵春笋。挖之前要先打招呼", Kind = StepKind.Talk, Target = "miko",
                        Node = "NewRamen_Bamboo", Slots = P.Daytime,
                    },
                    new QuestStep
                    {
                        Id = "taste", Text = "晚上，回店里试汤", Kind = StepKind.Talk, Target = "ramen_uncle",
                        Place = "ramen", Node = "NewRamen_Taste", Slots = new[] { P.Evening, P.LateNight },
                    },
                },
                Reward = new Reward { Tokens = 8000, Exp = 100, Coop = new[] { ("DeepSeek", 2) }, Stats = new[] { ("perception", 1) } },
            },

            new QuestDef
            {
                Id = "six_records", Title = "六张唱片", Giver = "record_owner", Area = "shopping",
                Blurb = "六张唱片逾期四年。借的人都来信说丢了，信里又把丢在哪儿写得一清二楚。",
                StartNode = "SixRecords_Start", Slots = P.OpenHours,
                Steps = new[]
                {
                    Q.Record("station", "station:item_hall", "SixRecords_Station", "「候车椅底下，靠墙一头，好。」去镜原站"),
                    Q.Record("lighthouse", "riverside:lighthouse_stone", "SixRecords_Lighthouse", "「灯塔背风那面，压了块石头。」去河堤"),
                    Q.Record("teahouse", "shrine:teahouse_bench", "SixRecords_Teahouse", "「长凳底下，离地三寸，防潮。」去神社的茶屋"),
                    Q.Record("laundry", "residential:laundry", "SixRecords_Laundry", "「三号洗衣机后头，我数过。丢了。」去住宅区的洗衣房"),
                    Q.Record("bath", "oldtown:bath", "SixRecords_Bath", "「没什么事，丢了。木屐柜，最底下一格。」去老街的澡堂"),
                    new QuestStep
                    {
                        Id = "return", Text = "五张了，先送回唱片行", Kind = StepKind.Talk, Target = "record_owner",
                        Node = "SixRecords_Return", Slots = P.OpenHours,
                    },
                    new QuestStep
                    {
                        Id = "cafe", Text = "最后一张在三点咖啡", Kind = StepKind.Talk, Target = "cafe_owner",
                        Place = "cafe", Node = "SixRecords_Cafe", Slots = P.CafeHours,
                    },
                    new QuestStep
                    {
                        Id = "close", Text = "第六张还不还，见了音无再说", Kind = StepKind.Talk, Target = "record_owner",
                        Node = "SixRecords_End", Slots = P.OpenHours,
                    },
                },
                Reward = new Reward { Tokens = 12000, Exp = 150, Stats = new[] { ("patience", 1) } },
            },

            new QuestDef
            {
                Id = "rush_hour", Title = "送餐高峰", Giver = "courier", Area = "station",
                Blurb = "骑手崴了脚，车在更新，还差三单满一万。九千九百九十七单，一单没超过时。",
                StartNode = "RushHour_Start", Slots = new[] { P.AfterSchool },
                Steps = new[]
                {
                    new QuestStep
                    {
                        Id = "arcade", Text = "第一单，商店街像素乐园的柜台", Kind = StepKind.Reach, Target = "arcade:arcade_prize",
                        Place = "arcade", Node = "RushHour_Arcade", Seconds = 100,
                    },
                    new QuestStep
                    {
                        Id = "library", Text = "第二单，学校图书馆的窗边", Kind = StepKind.Reach, Target = "library:window_b_1",
                        Place = "library", Node = "RushHour_Library", Seconds = 160,
                    },
                    new QuestStep
                    {
                        Id = "home", Text = "第三单，住宅区，汐见公寓 303", Kind = StepKind.Reach, Target = "residential:player_home",
                        Node = "RushHour_Home", Seconds = 120,
                    },
                    new QuestStep
                    {
                        Id = "report", Text = "三单都到了。回车站找飞田", Kind = StepKind.Talk, Target = "courier",
                        Node = "RushHour_End", Slots = new[] { P.Lunch, P.AfterSchool, P.Evening },
                    },
                },
                Reward = new Reward { Tokens = 9000, Exp = 100, Items = new[] { ("energy_drink", 2) }, Coop = new[] { ("DeepSeek", 1) }, Stats = new[] { ("guts", 1) } },
            },

            // 最后一步要在深夜去，一直等到凌晨三点零五分。
            new QuestDef
            {
                Id = "stopped_clock", Title = "停在三点的钟", Giver = "cafe_owner", Area = "sakura",
                Blurb = "三点咖啡的钟全停在三点。上个礼拜有一只自己走了起来，店主想请人把它弄停。",
                StartNode = "StoppedClock_Start", Slots = P.CafeHours,
                Steps = new[]
                {
                    new QuestStep
                    {
                        Id = "smith", Text = "「三点的那家」，把座钟送到老街的钟表铺", Kind = StepKind.Talk, Target = "clocksmith",
                        Node = "StoppedClock_Smith", Slots = P.OpenHours,
                    },
                    new QuestStep
                    {
                        Id = "her", Text = "回三点咖啡，告诉三枝弄不停", Kind = StepKind.Talk, Target = "cafe_owner",
                        Place = "cafe", Node = "StoppedClock_Her", Slots = P.CafeHours,
                    },
                    new QuestStep
                    {
                        Id = "again", Text = "带着那把小螺丝刀，再去一趟钟表铺", Kind = StepKind.Talk, Target = "clocksmith",
                        Node = "StoppedClock_Again", Slots = P.OpenHours,
                    },
                    new QuestStep
                    {
                        Id = "three", Text = "深夜，三点以前，把工具箱送到三点咖啡", Kind = StepKind.Talk, Target = "cafe_owner",
                        Place = "cafe", Node = "StoppedClock_Three", Slots = new[] { P.LateNight },
                    },
                },
                Reward = new Reward { Tokens = 10000, Exp = 180, Stats = new[] { ("expression", 1) } },
            },
        };
    }

    // 两种反复出现的步骤，写成一行一步。单独一个类，免得和别的写手在 WorldContent 里的同名成员撞上。
    static class CitySteps
    {
        // 拍一处景，拍完影山说一段。
        public static QuestStep Shot(string id, string spot, string node, string text, params string[] slots) =>
            new QuestStep { Id = id, Text = text, Kind = StepKind.Photo, Target = spot, Node = node, Slots = slots };

        // 捡回一张唱片，捡起来就看见夹着的纸条。
        public static QuestStep Record(string id, string spot, string node, string text) =>
            new QuestStep { Id = id, Text = text, Kind = StepKind.Collect, Target = "vinyl_record", Node = node, Drops = new[] { "vinyl_record@" + spot } };
    }
}
