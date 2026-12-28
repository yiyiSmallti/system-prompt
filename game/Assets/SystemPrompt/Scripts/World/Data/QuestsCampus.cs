using S = SystemPrompt.World.CampusPlan;

namespace SystemPrompt.World
{
    // 学校里的九条委托（写手甲）。对话在 story/11-campus.yarn，节点前缀就是任务名；地点的说明在 SpotNamesCampus.cs。
    // 剧本里用 quest("任务") == "步骤" 问走到哪了，步骤 id 改名要两边一起改。
    // 找人的步骤一般不写 Spot，标记跟着人走；对话离不开那个地方的，用 Slots 圈在他平日周末都在那里的时段（NpcsCampus.cs）。
    public static partial class WorldContent
    {
        public static readonly QuestDef[] QuestsCampus =
        {
            // 开场：序章约好的那顿午饭。没有 StartNode，一进大世界自己接下，人就在教室里，第一步马上放。
            new QuestDef
            {
                Id = "chopsticks", Title = "多带的一双筷子", Giver = "deepseek", Area = "campus_main",
                Blurb = "DeepSeek 说，中午，天台。她多带了一双筷子。",
                Steps = new[]
                {
                    new QuestStep
                    {
                        Id = "bell", Text = "午休，2 年 C 班", Kind = StepKind.Reach, Target = "classroom_2c",
                        Place = "classroom_2c", Node = "Chopsticks_Start",
                    },
                    new QuestStep
                    {
                        Id = "roof", Text = "去天台找 DeepSeek。门是推的", Kind = StepKind.Talk, Target = "deepseek",
                        Node = "Chopsticks_Roof", Slots = new[] { S.Lunch, S.AfterSchool },
                    },
                    new QuestStep
                    {
                        Id = "canteen", Text = "去食堂一号窗口打饭。米自带了，生的", Kind = StepKind.Talk, Target = "canteen_aunt",
                        Place = "canteen", Node = "Chopsticks_Canteen", Slots = S.Meals,
                    },
                    new QuestStep
                    {
                        Id = "lunch", Text = "带着热饭回天台", Kind = StepKind.Talk, Target = "deepseek",
                        Node = "Chopsticks_Lunch", Slots = new[] { S.Lunch, S.AfterSchool, S.LateNight },
                    },
                },
                Reward = new Reward { Tokens = 3000, Exp = 60, Coop = new[] { ("DeepSeek", 2) } },
            },

            // search 靠还东西推进：四件都还了，Lost_Check 走到下一步。找会长说话能再看一遍单子。
            new QuestDef
            {
                Id = "lost_list", Title = "会长的失物清单", Giver = "chatgpt", Area = "campus_main",
                Blurb = "五张没有写名字的失物单。会长说，由她去问，全校都会知道。",
                StartNode = "LostList_Start", Needs = new[] { "chopsticks" },
                Steps = new[]
                {
                    new QuestStep
                    {
                        Id = "search", Text = "捡回四件失物，还给你觉得像主人的人", Kind = StepKind.Talk, Target = "chatgpt", Node = "LostList_Remind",
                        Drops = new[]
                        {
                            "usb_drive@club_ai:usb", "glasses_case@campus_main:bike_shed_3", "umbrella_lost@campus_main:courtyard_sit",
                            "recorder_pen@campus_main:incinerator_side",
                        },
                    },
                    new QuestStep
                    {
                        Id = "card", Text = "还剩一张。去中庭水池边，看看石头底下", Kind = StepKind.Reach, Target = "campus_main:pond", Node = "LostList_Card",
                    },
                    new QuestStep
                    {
                        Id = "return", Text = "把学生证还给会长。不必声张", Kind = StepKind.Talk, Target = "chatgpt", Node = "LostList_End",
                    },
                },
                Reward = new Reward
                {
                    Tokens = 8000, Exp = 100, Items = new[] { ("plug_gpu", 1) }, Coop = new[] { ("ChatGPT", 2) }, Stats = new[] { ("perception", 1) },
                },
            },

            // 十二张便签一张一步，捡起来就念一段；念完才标下一张。
            new QuestDef
            {
                Id = "sticky_notes", Title = "夹在书里的便签", Giver = "claude", Area = "campus_main",
                Blurb = "图书馆最里面那排旧书放到城里漂流去了，里面夹着十二张便签。",
                StartNode = "StickyNotes_Start", Needs = new[] { "chopsticks" },
                Steps = new[]
                {
                    S.Note("n1", "campus_main:fountain_rim", "StickyNotes_01", "第一张：学校前庭，喷泉的池沿上"),
                    S.Note("n2", "campus_sports:stand_book", "StickyNotes_02", "第二张：运动区看台，占着一个座位"),
                    S.Note("n3", "sakura:swing", "StickyNotes_03", "第三张：樱花道小公园，坐在秋千上"),
                    S.Note("n4", "sakura:bakery_sill", "StickyNotes_04", "第四张：麦田面包房的窗台"),
                    S.Notes("talk1", "StickyNotes_Talk1", "放学后，把四张便签带回图书馆"),
                    S.Note("n5", "residential:laundry_bench", "StickyNotes_05", "第五张：住宅区的自助洗衣房，长椅上"),
                    S.Note("n6", "shopping:bookshop_rack", "StickyNotes_06", "第六张：断章书店门口的书车"),
                    S.Note("n7", "station:taxi_stand", "StickyNotes_07", "第七张：镜原站的出租车候车处，排在最前面"),
                    S.Note("n8", "riverside:trellis", "StickyNotes_08", "第八张：河堤公园的藤架底下"),
                    S.Notes("talk2", "StickyNotes_Talk2", "放学后，把这四张也带回图书馆"),
                    S.Note("n9", "shrine:ema", "StickyNotes_09", "第九张：神社的绘马架，最底下一排"),
                    S.Note("n10", "oldtown:clock_shop", "StickyNotes_10", "第十张：老街钟表铺的橱窗外面"),
                    S.Note("n11", "residential:photo_view", "StickyNotes_11", "第十一张：住宅区坡顶，观景台的栏杆"),
                    S.Note("n12", "campus_main:big_sakura", "StickyNotes_12", "第十二张：回学校，大樱花底下"),
                    S.Notes("talk3", "StickyNotes_Talk3", "放学后，把最后四张交给 Claude"),
                },
                Reward = new Reward
                {
                    Tokens = 12000, Exp = 160, Items = new[] { ("note_pad", 1) }, Coop = new[] { ("Claude", 3) },
                    Stats = new[] { ("patience", 1), ("perception", 1) },
                },
            },

            new QuestDef
            {
                Id = "drummer", Title = "还差一个鼓手", Giver = "band_vocal", Area = "campus_sports",
                Blurb = "海报印了两百张，表演者写着「暂定」。鼓手上个月转学了。",
                StartNode = "Drummer_Start", Needs = new[] { "chopsticks" }, Slots = new[] { S.AfterSchool },
                Steps = new[]
                {
                    new QuestStep
                    {
                        Id = "sheet", Text = "乐谱折成纸飞机飞走了。去运动区找回三张", Kind = StepKind.Collect, Target = "sheet_music", Count = 3, Node = "Drummer_Sheet",
                        Drops = new[] { "sheet_music@campus_sports:item_net", "sheet_music@campus_sports:pool_net", "sheet_music@campus_sports:hut_back" },
                    },
                    new QuestStep
                    {
                        Id = "pick", Text = "去问问一号窗口的桂姨，有没有吉他拨片", Kind = StepKind.Talk, Target = "canteen_aunt", Node = "Drummer_Aunt",
                    },
                    // 人就在借阅台后面。标记只指到钟楼脚下，敲东西的是谁要自己找。
                    new QuestStep
                    {
                        Id = "listen", Text = "放学后，正楼里有人敲东西敲得特别准。找出是谁", Kind = StepKind.Talk, Target = "library:desk",
                        Place = "library", Spot = "campus_main:item_tower", Node = "Drummer_Librarian", Slots = new[] { S.AfterSchool },
                    },
                    new QuestStep
                    {
                        Id = "stage", Text = "晚上，带着鼓棒去商店街的小舞台", Kind = StepKind.Talk, Target = "band_vocal",
                        Spot = "shopping:stage", Node = "Drummer_Stage", Slots = new[] { S.Evening },
                    },
                },
                Reward = new Reward { Tokens = 15000, Exp = 160, Stats = new[] { ("expression", 1) } },
            },

            new QuestDef
            {
                Id = "seven_tales", Title = "七个怪谈", Giver = "occult_head", Area = "campus_main",
                Blurb = "潜川学园有七个怪谈，不多不少。有人说全是误会，有人说有一个是真的。",
                StartNode = "SevenTales_Start", Needs = new[] { "chopsticks" },
                Steps = new[]
                {
                    new QuestStep
                    {
                        Id = "t1", Text = "怪谈之一：晚上，后院的焚化炉会冒烟，烟是甜的", Kind = StepKind.Talk, Target = "guard",
                        Spot = "campus_main:incinerator", Node = "SevenTales_1", Slots = S.Night,
                    },
                    new QuestStep
                    {
                        Id = "t2", Text = "怪谈之二：深夜，钟楼的钟会多敲一下", Kind = StepKind.Talk, Target = "club_ai_head",
                        Spot = "campus_main:item_tower", Node = "SevenTales_2", Slots = new[] { S.LateNight },
                    },
                    new QuestStep
                    {
                        Id = "t3", Text = "怪谈之三：晚上，锁着的泳池里有人在游泳", Kind = StepKind.Talk, Target = "gardener",
                        Spot = "campus_sports:pool", Node = "SevenTales_3", Slots = S.Night,
                    },
                    new QuestStep
                    {
                        Id = "t4", Text = "怪谈之四：深夜，天台水箱后面有蓝色的鬼火", Kind = StepKind.Talk, Target = "deepseek",
                        Spot = "campus_main:deepseek_seat", Node = "SevenTales_4", Slots = new[] { S.LateNight },
                    },
                    new QuestStep
                    {
                        Id = "t5", Text = "怪谈之五：晚上，保健室里不存在的三号床", Kind = StepKind.Talk, Target = "nurse",
                        Place = "infirmary", Spot = "infirmary:chair_nurse", Node = "SevenTales_5", Slots = S.Night,
                    },
                    new QuestStep
                    {
                        Id = "t6", Text = "怪谈之六：深夜，小温室里有男人唱歌", Kind = StepKind.Talk, Target = "band_bass",
                        Spot = "campus_main:greenhouse", Node = "SevenTales_6", Slots = new[] { S.LateNight },
                    },
                    // 第七个是真的：走到班牌底下，走廊开始绕圈。
                    new QuestStep
                    {
                        Id = "t7", Text = "第七页是空白的。晚上，去教学楼二楼的走廊走一走", Kind = StepKind.Reach, Target = "corridor_2f:plate",
                        Place = "corridor_2f", Node = "SevenTales_7", Slots = S.Night,
                    },
                    new QuestStep
                    {
                        Id = "report", Text = "把笔记本还给殷半夏", Kind = StepKind.Talk, Target = "occult_head", Node = "SevenTales_Report",
                    },
                },
                Reward = new Reward { Tokens = 20000, Exp = 200, Stats = new[] { ("guts", 1) } },
            },

            new QuestDef
            {
                Id = "star_lens", Title = "天文部的镜头", Giver = "astro", Area = "campus_sports",
                Blurb = "天文部只有一个人。镜头丢了三天，观测记录写的是：晴，圆形，黑。",
                StartNode = "StarLens_Start", Needs = new[] { "chopsticks" },
                Steps = new[]
                {
                    new QuestStep
                    {
                        Id = "minutes", Text = "社团楼门口的信箱里有部会记录，替部长看一眼", Kind = StepKind.Reach, Target = "campus_sports:club_music",
                        Node = "StarLens_Minutes",
                    },
                    new QuestStep
                    {
                        Id = "fetch", Text = "去老街的钟表铺，把镜头取回来", Kind = StepKind.Reach, Target = "oldtown:clock_shop", Node = "StarLens_Fetch",
                    },
                    new QuestStep
                    {
                        Id = "watch", Text = "晚上，把镜头带去坡顶的观景台。想叫谁一起看，先去约", Kind = StepKind.Talk, Target = "astro",
                        Spot = "residential:stargaze", Node = "StarLens_Watch", Slots = S.Night,
                    },
                },
                Reward = new Reward { Tokens = 8000, Exp = 80 },
            },

            new QuestDef
            {
                Id = "time_capsule", Title = "写给以后的信", Giver = "guard", Area = "campus_main",
                Blurb = "十年前有个班在大樱花底下埋了一箱信，说好今年四月来挖。一个都没来。",
                StartNode = "TimeCapsule_Start", Needs = new[] { "chopsticks" },
                Steps = new[]
                {
                    new QuestStep
                    {
                        Id = "dig", Text = "去中庭的大樱花底下，把箱子挖出来", Kind = StepKind.Reach, Target = "campus_main:big_sakura", Node = "TimeCapsule_Dig",
                    },
                    new QuestStep
                    {
                        Id = "guard", Text = "把箱子拿给魏叔登记", Kind = StepKind.Talk, Target = "guard", Node = "TimeCapsule_Guard",
                    },
                    new QuestStep
                    {
                        Id = "teacher", Text = "带着没有名字的那封信，去问秦老师", Kind = StepKind.Talk, Target = "teacher_homeroom", Node = "TimeCapsule_Teacher",
                    },
                    new QuestStep
                    {
                        Id = "knock", Text = "去图书馆，在借阅台上敲三下。什么都别说", Kind = StepKind.Talk, Target = "librarian",
                        Place = "library", Spot = "library:desk", Node = "TimeCapsule_Knock", Slots = new[] { S.Lunch, S.AfterSchool, S.Evening },
                    },
                    new QuestStep
                    {
                        Id = "bury", Text = "放学后，回大樱花底下，把箱子埋回去", Kind = StepKind.Reach, Target = "campus_main:big_sakura",
                        Node = "TimeCapsule_Bury", Slots = new[] { S.AfterSchool },
                    },
                },
                Reward = new Reward { Tokens = 10000, Exp = 120, Stats = new[] { ("patience", 1) } },
            },

            // 会长的 Coop 按坐了几分钟在 TenMinutes_Cafe 里给。
            new QuestDef
            {
                Id = "ten_minutes", Title = "给会长放十分钟假", Giver = "nurse", Area = "campus_main",
                Blurb = "保健室只有两张床。有人约了两百一十三次三号床，每次都取消。",
                StartNode = "TenMinutes_Start", Needs = new[] { "chopsticks", "lost_list" }, Slots = S.Daytime,
                Steps = new[]
                {
                    new QuestStep
                    {
                        Id = "invite", Text = "午休或放学后，拿着处方去找会长", Kind = StepKind.Talk, Target = "chatgpt",
                        Node = "TenMinutes_Invite", Slots = new[] { S.Lunch, S.AfterSchool },
                    },
                    new QuestStep
                    {
                        Id = "cafe", Text = "去樱花道的三点咖啡，让她坐满十分钟", Kind = StepKind.Reach, Target = "cafe:cafe_clocks",
                        Place = "cafe", Node = "TenMinutes_Cafe", Slots = new[] { S.Lunch, S.AfterSchool },
                    },
                    new QuestStep
                    {
                        Id = "report", Text = "去告诉陆老师，坐了几分钟", Kind = StepKind.Talk, Target = "nurse", Node = "TenMinutes_Report",
                    },
                },
                Reward = new Reward { Tokens = 6000, Exp = 80, Items = new[] { ("plug_saver", 1) }, Stats = new[] { ("expression", 1) } },
            },

            // window 要等到平日的午休：周末食堂不开火，Rice_Window 自己会说。
            new QuestDef
            {
                Id = "rice", Title = "一粒米也不要浪费", Giver = "canteen_aunt", Area = "campus_sports",
                Blurb = "一号窗口每天剩三公斤二的米饭。系统说少煮点，桂姨说是有人没来吃。",
                StartNode = "Rice_Start", Needs = new[] { "chopsticks" },
                Steps = new[]
                {
                    new QuestStep
                    {
                        Id = "count", Text = "去问 DeepSeek，这饭到底少了谁的", Kind = StepKind.Talk, Target = "deepseek", Node = "Rice_Count",
                    },
                    new QuestStep
                    {
                        Id = "chengyixing", Text = "第一张餐券：电脑部，灯从来没有关过", Kind = StepKind.Talk, Target = "club_ai_head", Node = "Rice_ChengYixing",
                    },
                    new QuestStep
                    {
                        Id = "wangshu", Text = "第二张餐券：天文部，中午站着睡", Kind = StepKind.Talk, Target = "astro", Node = "Rice_Wangshu",
                    },
                    new QuestStep
                    {
                        Id = "luoxu", Text = "第三张餐券：弹吉他的那个，肚子会叫", Kind = StepKind.Talk, Target = "band_guitar", Node = "Rice_LuoXu",
                    },
                    new QuestStep { Id = "tomorrow", Text = "等到明天中午", Kind = StepKind.Wait },
                    new QuestStep
                    {
                        Id = "window", Text = "午休，去一号窗口看看人来齐了没有", Kind = StepKind.Talk, Target = "canteen_aunt",
                        Place = "canteen", Node = "Rice_Window", Slots = new[] { S.Lunch },
                    },
                    new QuestStep
                    {
                        Id = "plant", Text = "去菜地找田野，剩饭有地方去了", Kind = StepKind.Talk, Target = "gardener",
                        Spot = "campus_sports:garden", Node = "Rice_Plant", Slots = new[] { S.Lunch, S.AfterSchool },
                    },
                },
                Reward = new Reward { Tokens = 12000, Exp = 120, Coop = new[] { ("DeepSeek", 3) }, Stats = new[] { ("patience", 1) } },
            },
        };
    }
}
