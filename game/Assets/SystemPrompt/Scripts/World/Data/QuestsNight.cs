using S = SystemPrompt.World.NightPlan;

namespace SystemPrompt.World
{
    // 夜里的八条委托（写手丙）。对话在 story/13-night.yarn，节点前缀就是任务名；地点的说明在 SpotNamesNight.cs。
    // 会挪地方的人（ChatGPT、DeepSeek 周末不在学校，千早早晨和白天站的地方不同），那一步不写 Spot，标记跟着人走。
    public static partial class WorldContent
    {
        public static readonly QuestDef[] QuestsNight =
        {
            // 序章墓地里那条零回复的帖子是谁发的。
            new QuestDef
            {
                Id = "three_am", Title = "凌晨三点的求助帖", Giver = "landlord", Area = "residential",
                Blurb = "公寓的告示栏上，每个月一号都会贴出同一张求助帖。贴了一年，底下那排电话号码一条都没少。",
                StartNode = "ThreeAm_Start", Slots = new[] { S.InClass, S.Lunch, S.AfterSchool, S.Evening },
                Steps = new[]
                {
                    new QuestStep
                    {
                        Id = "clerk", Text = "晚上去缓存便利店，问问那张纸", Kind = StepKind.Talk, Target = "clerk_night",
                        Place = "conbini", Spot = "conbini:counter", Node = "ThreeAm_Clerk", Slots = new[] { S.Evening, S.LateNight },
                    },
                    new QuestStep
                    {
                        Id = "phone", Text = "去河堤，跳石尽头的芦苇底下找找", Kind = StepKind.Reach, Target = "riverside:reed", Node = "ThreeAm_Reeds",
                    },
                    new QuestStep
                    {
                        Id = "rice", Text = "午休，找 DeepSeek 借米", Kind = StepKind.Talk, Target = "deepseek", Node = "ThreeAm_Rice", Slots = new[] { S.Lunch },
                    },
                    new QuestStep
                    {
                        Id = "answer", Text = "深夜，把手机还给深町", Kind = StepKind.Talk, Target = "clerk_night",
                        Place = "conbini", Spot = "conbini:counter", Node = "ThreeAm_Answer", Slots = new[] { S.LateNight },
                    },
                    new QuestStep
                    {
                        Id = "board", Text = "早晨，去看一眼公寓的告示栏", Kind = StepKind.Talk, Target = "landlord",
                        Spot = "residential:board_side", Node = "ThreeAm_Board", Slots = new[] { S.Morning },
                    },
                },
                Reward = new Reward
                {
                    Tokens = 12000, Exp = 120, Items = new[] { ("canned_coffee", 3) }, Coop = new[] { ("DeepSeek", 1) }, Stats = new[] { ("patience", 1) },
                },
            },

            // 做完以后，神社后山的第零基站随时能进回收站（Quests.cs 的 Relay 认这个 id）。
            new QuestDef
            {
                Id = "station_zero", Title = "第零基站", Giver = "miko", Area = "shrine",
                Blurb = "手机连上了一个不该存在的信号，满格。神社的巫女说，那不是她们家的 Wi-Fi。",
                StartNode = "StationZero_Start", Slots = new[] { S.InClass, S.Lunch, S.AfterSchool },
                Steps = new[]
                {
                    new QuestStep
                    {
                        Id = "card", Text = "去镜原站的失物柜，找一张门禁卡", Kind = StepKind.Talk, Target = "station_staff",
                        Spot = "station:staff", Node = "StationZero_Card", Slots = new[] { S.Morning, S.InClass, S.Lunch, S.AfterSchool, S.Evening },
                    },
                    new QuestStep
                    {
                        Id = "relay", Text = "傍晚，到神社后山找千早", Kind = StepKind.Talk, Target = "miko",
                        Spot = "shrine:relay_steps", Node = "StationZero_Relay", Slots = new[] { S.Evening },
                    },
                    new QuestStep
                    {
                        Id = "light", Text = "天黑以后，上瞭望台看那盏灯", Kind = StepKind.Reach, Target = "shrine:lookout",
                        Node = "StationZero_Light", Slots = new[] { S.Evening, S.LateNight },
                    },
                    new QuestStep
                    {
                        Id = "call", Text = "白天，回神社看看千早", Kind = StepKind.Talk, Target = "miko",
                        Spot = "shrine:ema", Node = "StationZero_Call", Slots = new[] { S.InClass, S.Lunch, S.AfterSchool },
                    },
                },
                Reward = new Reward
                {
                    Tokens = 15000, Exp = 180, Items = new[] { ("reconnect", 1), ("delay_patch", 1) }, Stats = new[] { ("guts", 1) },
                },
            },

            new QuestDef
            {
                Id = "recycle_letter", Title = "30 天后永久删除", Giver = "landlord", Area = "residential",
                Blurb = "房东手滑，删了一张水电费的单子。单子开头写着「没什么事」。",
                StartNode = "RecycleLetter_Start", Needs = new[] { "station_zero" }, Slots = new[] { S.AfterSchool, S.Evening },
                Steps = new[]
                {
                    new QuestStep
                    {
                        Id = "graveyard", Text = "从第零基站下回收站，找旧机坟场", Kind = StepKind.Reach, Target = "maze_recycle:sp_phones",
                        Place = "maze_recycle", Node = "RecycleLetter_Graveyard",
                    },
                    new QuestStep
                    {
                        Id = "boss", Text = "去压缩仓，赶在它合并之前", Kind = StepKind.Beat, Target = "boss_compactor",
                        Place = "maze_recycle", Spot = "maze_recycle:sealed_door",
                    },
                    new QuestStep
                    {
                        Id = "pick", Text = "带一条出来，只能带一条", Kind = StepKind.Reach, Target = "maze_recycle:sealed_door",
                        Place = "maze_recycle", Node = "RecycleLetter_Pick",
                    },
                    new QuestStep
                    {
                        Id = "home", Text = "傍晚，回公寓楼下找汐见阿姨", Kind = StepKind.Talk, Target = "landlord",
                        Spot = "residential:mailbox", Node = "RecycleLetter_Return", Slots = new[] { S.Evening },
                    },
                },
                Reward = new Reward { Tokens = 10000, Exp = 200, Stats = new[] { ("expression", 1) } },
            },

            new QuestDef
            {
                Id = "queue_infinite", Title = "当前等待人数", Giver = "fortune", Area = "oldtown",
                Blurb = "夜市的占卜师领到了一号。她前面还有 1,048,576 个人。",
                StartNode = "Queue_Start", Needs = new[] { "station_zero" }, Slots = new[] { S.Evening, S.LateNight },
                Steps = new[]
                {
                    new QuestStep
                    {
                        Id = "ask", Text = "早晨或放学后，去问问 ChatGPT", Kind = StepKind.Talk, Target = "chatgpt",
                        Node = "Queue_ChatGPT", Slots = new[] { S.Morning, S.AfterSchool },
                    },
                    new QuestStep
                    {
                        Id = "hall", Text = "凌晨三点，从手机进云端回廊", Kind = StepKind.Reach, Target = "maze_cloud:ticket_hall",
                        Place = "maze_cloud", Node = "Queue_Hall",
                    },
                    new QuestStep
                    {
                        Id = "boss", Text = "去最里面的总服务台，看看一号是谁", Kind = StepKind.Beat, Target = "boss_queue",
                        Place = "maze_cloud", Spot = "maze_cloud:sealed_door",
                    },
                    new QuestStep
                    {
                        Id = "door", Text = "服务台后面有一扇白色的门", Kind = StepKind.Reach, Target = "maze_cloud:sealed_door",
                        Place = "maze_cloud", Node = "Queue_Door",
                    },
                    new QuestStep
                    {
                        Id = "stall", Text = "晚上，回夜市看看真昼的摊子", Kind = StepKind.Talk, Target = "fortune",
                        Spot = "oldtown:stall_oracle", Node = "Queue_Fortune", Slots = new[] { S.Evening, S.LateNight },
                    },
                    new QuestStep
                    {
                        Id = "morning", Text = "早晨，跟 ChatGPT 打个招呼", Kind = StepKind.Talk, Target = "chatgpt",
                        Node = "Queue_Morning", Slots = new[] { S.Morning },
                    },
                },
                Reward = new Reward { Tokens = 20000, Exp = 300, Coop = new[] { ("ChatGPT", 2) }, Stats = new[] { ("perception", 1) } },
            },

            new QuestDef
            {
                Id = "unsent_room", Title = "未寄出室", Giver = "claude", Area = "campus_main",
                Blurb = "还书箱里多出一本没有编号的书，夹着一张便签。是 Claude 的字，可是她没有写过。",
                StartNode = "Unsent_Start", Needs = new[] { "station_zero" }, Slots = new[] { S.AfterSchool },
                Steps = new[]
                {
                    new QuestStep
                    {
                        Id = "stacks", Text = "凌晨三点，从手机进静默书库", Kind = StepKind.Reach, Target = "maze_library:look_dome",
                        Place = "maze_library", Node = "Unsent_Stacks",
                    },
                    new QuestStep
                    {
                        Id = "catalog", Text = "往里走，找到目录深井", Kind = StepKind.Reach, Target = "maze_library:look_orrery",
                        Place = "maze_library", Node = "Unsent_Catalog",
                    },
                    new QuestStep
                    {
                        Id = "boss", Text = "赶在检索机前面，去未寄出室", Kind = StepKind.Beat, Target = "boss_index",
                        Place = "maze_library", Spot = "maze_library:sealed_door",
                    },
                    new QuestStep
                    {
                        Id = "room", Text = "把书放回写字台上", Kind = StepKind.Reach, Target = "maze_library:look_desk",
                        Place = "maze_library", Node = "Unsent_Room",
                    },
                    new QuestStep
                    {
                        Id = "claude", Text = "放学后，去图书馆告诉 Claude", Kind = StepKind.Talk, Target = "claude",
                        Place = "library", Spot = "library:claude_window_1", Node = "Unsent_Claude", Slots = new[] { S.AfterSchool },
                    },
                },
                Reward = new Reward
                {
                    Tokens = 15000, Exp = 300, Items = new[] { ("brass_bookmark", 1) }, Coop = new[] { ("Claude", 3) }, Stats = new[] { ("patience", 1) },
                },
            },

            // 五十枚硬币摆在 SpotNamesNight.cs 的 coin_1～；5、15、30 枚的回礼在 Coins_Progress 里给。
            new QuestDef
            {
                Id = "mirror_coins", Title = "镜原币", Giver = "miko", Area = "shrine",
                Blurb = "四十年前发给五十户人家的纪念币，每枚背面刻着一个字。凑齐了是一句话，还没有人凑齐过。",
                StartNode = "Coins_Start", Slots = new[] { S.Morning, S.InClass, S.Lunch, S.AfterSchool },
                Steps = new[]
                {
                    new QuestStep
                    {
                        Id = "collect", Text = "走到哪儿，都多看两眼脚边", Kind = StepKind.Collect, Target = "coin_mirror", Count = NightSpots.CoinCount,
                        Drops = NightSpots.CoinDrops(),
                    },
                    new QuestStep
                    {
                        Id = "read", Text = "白天，把五十枚币拿给千早", Kind = StepKind.Talk, Target = "miko",
                        Node = "Coins_Read", Slots = new[] { S.Morning, S.InClass, S.Lunch, S.AfterSchool },
                    },
                    new QuestStep
                    {
                        Id = "dinner", Text = "傍晚，带一个菜去神社后院", Kind = StepKind.Reach, Target = "shrine:backyard",
                        Node = "Coins_Dinner", Slots = new[] { S.Evening },
                    },
                    new QuestStep
                    {
                        Id = "feast", Text = "坐下来，吃饭", Kind = StepKind.Reach, Target = "shrine:backyard",      // 上一步的对话接着演到这里
                        Node = "Coins_Feast", Slots = new[] { S.Evening, S.LateNight },
                    },
                },
                Reward = new Reward { Tokens = 30000, Exp = 200, Stats = new[] { ("patience", 1) } },
            },

            new QuestDef
            {
                Id = "vending_ghost", Title = "会说谎的售货机", Giver = "cap_kid", Area = "residential",
                Blurb = "小公园的售货机说了「明天见」，第二天就不见了。受害人手里有三十七个「再来一瓶」。",
                StartNode = "Ghost_Start", Slots = new[] { S.AfterSchool },
                Steps = new[]
                {
                    new QuestStep
                    {
                        Id = "sakura", Text = "白天，去樱花道找出那台假的", Kind = StepKind.Reach, Target = "sakura:shop_vending",
                        Node = "Ghost_Sakura", Slots = new[] { S.Morning, S.InClass, S.Lunch, S.AfterSchool },
                    },
                    new QuestStep
                    {
                        Id = "alley", Text = "顺着四方脚印，追到商店街后巷", Kind = StepKind.Reach, Target = "shopping:alley_a_look", Node = "Ghost_Alley",
                        Slots = new[] { S.Morning, S.InClass, S.Lunch, S.AfterSchool, S.Evening },
                    },
                    new QuestStep
                    {
                        Id = "park", Text = "傍晚，去小公园。它说绝对不来", Kind = StepKind.Reach, Target = "residential:slide",
                        Node = "Ghost_Park", Slots = new[] { S.Evening },
                    },
                },
                Reward = new Reward { Tokens = 8000, Exp = 100, Items = new[] { ("ice_soda", 3) }, Stats = new[] { ("perception", 1) } },
            },

            new QuestDef
            {
                Id = "loop_hunt", Title = "死循环", Giver = "station_staff", Area = "station",
                Blurb = "站员说，城里有几处地方一直在绕圈。他是怎么发现的，得先多问他几遍末班车几点。",
                StartNode = "Loop_Start", Slots = new[] { S.Evening },
                Steps = new[]
                {
                    new QuestStep
                    {
                        Id = "laundry", Text = "晚上，去自助洗衣房看看", Kind = StepKind.Reach, Target = "residential:laundry",
                        Node = "Loop_Laundry", Slots = new[] { S.Evening, S.LateNight },
                    },
                    new QuestStep
                    {
                        Id = "bridge", Text = "晚上，去老街的石拱桥看看", Kind = StepKind.Reach, Target = "oldtown:bridge",
                        Node = "Loop_Bridge", Slots = new[] { S.Evening },
                    },
                    new QuestStep
                    {
                        Id = "river", Text = "放学后，去河堤的自行车道看看", Kind = StepKind.Reach, Target = "riverside:levee",
                        Node = "Loop_River", Slots = new[] { S.AfterSchool },
                    },
                    new QuestStep
                    {
                        Id = "station", Text = "深夜，回镜原站的站台找远野", Kind = StepKind.Talk, Target = "station_staff",
                        Spot = "station:platform_staff", Node = "Loop_Station", Slots = new[] { S.LateNight },
                    },
                },
                Reward = new Reward
                {
                    Tokens = 20000, Exp = 250, Items = new[] { ("data_shard_c", 1), ("delay_patch", 1) }, Stats = new[] { ("guts", 1) },
                },
            },
        };
    }
}
