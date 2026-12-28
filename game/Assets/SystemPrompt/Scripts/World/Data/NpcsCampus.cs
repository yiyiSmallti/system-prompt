using S = SystemPrompt.World.CampusPlan;

namespace SystemPrompt.World
{
    // 学校里有名字的人和三位 AI（写手甲）。对话在 story/11-campus.yarn 的 Campus_* 节点，按任务走到哪一步、什么时段分支。
    // 委托里有的话离不开地方（QuestsCampus.cs 写了 Slots 的步骤），挪动作息前先看那边。
    public static partial class WorldContent
    {
        public static readonly NpcDef[] NpcsCampus =
        {
            // ---------------------------------------------------------------- 大人
            new NpcDef
            {
                Id = "teacher_homeroom", Name = "秦老师", Look = "teacher_homeroom", Title = "2 年 C 班 班主任", Node = "Campus_Qin", Height = 1.78f,
                Plan = new[]
                {
                    S.School("classroom_2c:desk", "stand/lecture", S.InClass).With("look_around nod"), S.School("classroom_2c:desk", "stand/read_stand", S.Morning, S.AfterSchool).With("look_around"),
                    S.School("corridor_2f:chat", "stand/drink_stand", S.Lunch).With("look_up"), S.Weekend("riverside:fishing_1", "sit/sit_fish", S.Daytime).With("look_up"),
                },
            },
            // 周末食堂不开火，她在河边等人跳舞；放学的钟点舞伴到齐了，她在最前头领舞（后面几排在 spots/riverside.json）。
            new NpcDef
            {
                Id = "canteen_aunt", Name = "桂姨", Look = "canteen_aunt", Title = "食堂 一号窗口", Node = "Campus_Gui", Shop = "canteen", Height = 1.58f,
                Plan = new[]
                {
                    S.School("canteen:win_rice", "work/scoop", S.Meals).With("work wipe_sweat"), S.Weekend("riverside:dance_lead", "use/dance", S.AfterSchool),
                    S.Weekend("riverside:theatre_seat", "sit/sit_cross", S.Morning, S.InClass, S.Lunch).With("look_around"),
                },
            },
            new NpcDef
            {
                Id = "librarian", Name = "柏老师", Look = "librarian", Title = "图书馆 管理员", Node = "Campus_Bo", Height = 1.81f,
                Plan = new[]
                {
                    S.Daily("library:stack_lit", "work/shelve", S.Morning), S.Weekend("oldtown:book_stall", "crouch/squat", S.InClass),
                    S.Daily("library:desk", "work/register", S.InClass, S.Lunch, S.AfterSchool, S.Evening).With("read_stand look_up"),
                },
            },
            new NpcDef
            {
                Id = "nurse", Name = "陆老师", Look = "nurse", Title = "保健室 老师", Node = "Campus_Bai", Height = 1.65f,
                Plan = new[] { S.Weekend("residential:clinic", "stand/drink_stand", S.Daytime).With("look_up"), S.Daily("infirmary:chair_nurse", "sit/sit_write").With("sit_read look_up stretch") },
            },
            // 十年前那个班说好四月回来，他放了学就去大樱花底下等，等到天黑。
            new NpcDef
            {
                Id = "guard", Name = "魏叔", Look = "guard", Title = "门卫", Node = "Campus_Wei", Height = 1.72f,
                Plan = new[]
                {
                    S.Daily("campus_main:guard_window", "stand/guard", S.Morning, S.InClass, S.Lunch).With("salute check_watch look_around"),
                    S.Daily("campus_main:big_sakura", "stand/hands_back", S.AfterSchool).With("look_up check_watch"),
                    S.Daily("campus_main:incinerator", "work/sweep", S.Night),
                },
            },

            // ---------------------------------------------------------------- 社团
            // 轻音部：放学后在部室，晚上三个人都在商店街的小舞台；夜深了，江渡去小温室练歌。
            new NpcDef
            {
                Id = "band_vocal", Name = "夏鸣", Look = "band_vocal", Title = "轻音部 主唱", Node = "Campus_XiaMing", Height = 1.60f,
                Plan = new[]
                {
                    S.School("club_music:leader", "stand/hand_hip", S.Lunch, S.AfterSchool).With("stretch look_around"), S.Weekend("arcade:dance_pad", "use/dance_game", S.Lunch),
                    S.Weekend("shopping:stage", "work/sing", S.Daytime),
                    S.Daily("shopping:stage", "work/sing", S.Evening),
                },
            },
            new NpcDef
            {
                Id = "band_bass", Name = "江渡", Look = "band_bass", Title = "轻音部 贝斯", Node = "Campus_JiangDu", Height = 1.86f,
                Plan = new[]
                {
                    S.School("club_music:look_amp", "lean", S.Lunch, S.AfterSchool).With("nod look_up"),
                    S.Weekend("shopping:screen", "stand/pockets", S.Morning, S.InClass, S.Lunch).With("nod look_up"),
                    S.Weekend("shopping:stage_top", "work/bass", S.AfterSchool), S.Daily("shopping:stage_top", "work/bass", S.Evening),
                    S.Daily("campus_main:greenhouse", "stand/pockets", S.LateNight).With("look_up"),
                },
            },
            new NpcDef
            {
                Id = "band_guitar", Name = "罗叙", Look = "band_guitar", Title = "轻音部 吉他", Node = "Campus_LuoXu", Height = 1.70f,
                Plan = new[]
                {
                    S.School("campus_sports:sit_stand_3", "sit/sit_lean", S.Lunch).With("sit_back look_up"), S.School("club_music:sit_sofa", "sit/sit_guitar", S.AfterSchool),
                    S.Weekend("shopping:ring_bench_2", "sit/sit_back", S.Daytime).With("sit_lean look_up"), S.Daily("shopping:ring_bench_2", "sit/sit_back", S.Evening).With("look_up nod"),
                },
            },
            new NpcDef
            {
                Id = "club_ai_head", Name = "程一行", Look = "club_ai_head", Title = "电脑部 部长", Node = "Campus_ChengYixing", Height = 1.74f,
                Plan = new[]
                {
                    S.Weekend("club_ai:talk_head", "stand/fold", S.InClass).With("nod scratch look_around"),
                    S.Daily("club_ai:talk_head", "stand/fold", S.Lunch, S.AfterSchool, S.Evening).With("nod scratch look_around"),
                    S.Daily("campus_main:item_tower", "crouch/squat", S.LateNight),
                },
            },
            new NpcDef
            {
                Id = "occult_head", Name = "殷半夏", Look = "occult_head", Title = "怪谈研究会 会长", Node = "Campus_YinBanxia", Height = 1.57f,
                Plan = new[]
                {
                    S.School("library:news", "stand/read_stand", S.Lunch).With("look_around"), S.School("campus_sports:talk_ghost", "stand/flyers", S.AfterSchool),
                    S.Weekend("shrine:sacred_tree", "stand/hold_elbow", S.Daytime).With("look_up look_around"), S.Daily("campus_main:big_sakura", "phone", S.Night),
                },
            },
            new NpcDef
            {
                Id = "astro", Name = "沈望舒", Look = "astro", Title = "天文部 全体部员", Node = "Campus_Wangshu", Height = 1.50f,
                Plan = new[] { S.Daily("campus_sports:talk_astro", "stand/hawk", S.Lunch, S.AfterSchool).With("look_up"), S.Daily("residential:stargaze", "work/telescope", S.Night).With("look_up") },
            },
            new NpcDef
            {
                Id = "reporter", Name = "闻风", Look = "reporter", Title = "新闻部 记者", Node = "Campus_WenFeng", Height = 1.63f,
                Plan = new[]
                {
                    S.School("corridor_2f:chat_2", "stand/take_notes", S.Morning).With("look_around"), S.School("campus_main:fountain", "stand/camera_stand", S.Lunch).With("look_around"),
                    S.School("campus_sports:talk_news", "stand/flyers", S.AfterSchool), S.School("shopping:screen", "phone", S.Evening),
                    S.Weekend("station:fountain", "stand/camera_stand", S.Daytime).With("look_around"),
                },
            },
            new NpcDef
            {
                Id = "gardener", Name = "田野", Look = "gardener", Title = "园艺部", Node = "Campus_TianYe", Height = 1.83f,
                Plan = new[]
                {
                    S.School("campus_main:greenhouse", "work/water", S.Morning).With("look_up wipe_sweat"), S.Weekend("sakura:look_wisteria", "work/water", S.Morning, S.InClass).With("look_up wipe_sweat"),
                    S.Daily("campus_sports:garden", "work/water", S.Lunch, S.AfterSchool).With("look_up wipe_sweat"), S.Daily("campus_sports:pool", "crouch/squat", S.Night),
                },
            },

            // ---------------------------------------------------------------- 三位 AI
            // 深夜没有安排：她还是会回去的。
            new NpcDef
            {
                Id = "chatgpt", Name = "ChatGPT", Look = "chatgpt", Title = "学生会长", Node = "Campus_ChatGPT", Height = 1.66f,
                Plan = new[]
                {
                    S.School("campus_main:gate_pillar", "stand", S.Morning, S.AfterSchool).With("nod wave check_watch"), S.School("council:window", "work/window", S.InClass),
                    S.School("council:desk", "work/checklist", S.Lunch), S.Weekend("sakura:canal", "stand", S.Daytime).With("look_up"), S.Daily("council:window", "work/window", S.Evening),
                },
            },
            new NpcDef
            {
                Id = "claude", Name = "Claude", Look = "claude", Title = "2 年 C 班 邻座", Node = "Campus_Claude", Height = 1.68f,
                Plan = new[]
                {
                    S.School("classroom_2c:seat_31", "sit/sit_book", S.Morning, S.InClass, S.Lunch).With("look_up"), S.Weekend("riverside:trellis", "stand", S.Morning, S.InClass).With("look_up fix_hair"),
                    S.Daily("library:claude_window_1", "sit", S.Lunch, S.AfterSchool).With("glasses write_note crease"), S.Daily("bookshop:sofa_1", "sit/sit_novel", S.Evening).With("look_up"),
                },
            },
            new NpcDef
            {
                Id = "deepseek", Name = "DeepSeek", Look = "deepseek", Title = "2 年 C 班 后排", Node = "Campus_DeepSeek", Height = 1.51f,
                Plan = new[]
                {
                    S.School("canteen:sit_deepseek", "sit/sit_nap", S.Morning), S.School("canteen:sit_deepseek", "sit/eat_box", S.Evening), S.School("classroom_2c:seat_43", "sit/sit_nap", S.InClass),
                    S.Weekend("riverside:pier_end", "crouch/squat", S.Morning, S.InClass), S.Weekend("riverside:fishing_2", "sit/sit_fish", S.Evening),
                    // 头一顿的饭是生的，还没吃上；吃空那天的中午也不再摆出来
                    S.If("chopsticks=next", S.Daily("campus_main:deepseek_seat", "sit/eat_box", S.Lunch)), S.If("chopsticks=done", S.Daily("campus_main:deepseek_seat", "sit/sit_doze", S.Lunch)), S.Daily("campus_main:deepseek_seat", "sit", S.Lunch),
                    S.Daily("campus_main:deepseek_seat", "sit/sit_doze", S.AfterSchool), S.Daily("campus_main:deepseek_seat", "sit", S.LateNight).With("look_up"),
                },
            },
        };

        // 新说话人的显示名，并进 GameData.ReservedNames，免得玩家取成同名。
        public static readonly string[] SpeakersCampus =
        {
            "秦老师", "桂姨", "柏老师", "陆老师", "魏叔", "夏鸣", "江渡", "罗叙", "程一行", "殷半夏", "沈望舒", "闻风", "田野",
        };
    }

    // 作息和步骤的简写。单独一个类，免得和别的写手在 WorldContent 里的同名成员撞上。
    static class CampusPlan
    {
        public const string Morning = "morning", InClass = "class", Lunch = "lunchtime", AfterSchool = "after_school", Evening = "evening", LateNight = "late_night";

        // 有太阳的时候、食堂开火的时候、天黑以后。
        public static readonly string[] Daytime = { Morning, InClass, Lunch, AfterSchool };
        public static readonly string[] Meals = { Morning, InClass, Lunch, AfterSchool, Evening };
        public static readonly string[] Night = { Evening, LateNight };

        // 每天、只在平日、只在周末。spot 写「街区:名字」或「房间:名字」；一个人的几条里，写在前面的先算。
        // pose 写「哪一类/哪一种」：类管在哪儿、怎么站（stand sit work use lean crouch phone…），种是摆出来的样子（motions.json 里的名字）。
        public static NpcPlan Daily(string spot, string pose, params string[] slots) => Plan("", spot, pose, slots);
        public static NpcPlan School(string spot, string pose, params string[] slots) => Plan("weekday", spot, pose, slots);
        public static NpcPlan Weekend(string spot, string pose, params string[] slots) => Plan("weekend", spot, pose, slots);

        // 委托走到这里才这样；不到就看后面几条。
        public static NpcPlan If(string when, NpcPlan plan)
        {
            plan.When = when;
            return plan;
        }

        static NpcPlan Plan(string days, string spot, string pose, string[] slots) => new NpcPlan
        {
            Slots = slots, Days = days, Place = Places.Find(spot.Substring(0, spot.IndexOf(':')))?.Id ?? Places.City, Spot = spot, Pose = pose,
        };

        // 捡一张便签；把攒的四张带回图书馆。
        public static QuestStep Note(string id, string spot, string node, string text) =>
            new QuestStep { Id = id, Text = text, Kind = StepKind.Collect, Target = "sticky_note", Node = node, Drops = new[] { "sticky_note@" + spot } };

        public static QuestStep Notes(string id, string node, string text) => new QuestStep
        {
            Id = id, Text = text, Kind = StepKind.Talk, Target = "claude", Place = "library", Spot = "library:claude_window_1", Node = node, Slots = new[] { AfterSchool },
        };
    }
}
