using S = SystemPrompt.World.NightPlan;

namespace SystemPrompt.World
{
    // 小委托里当面说话的人（写手丙）：没有名字，名牌上就是一句称呼。照着委托出来——接了那一条，他们就在说好的地方等着，做完了留在原地，
    // 主角走远了才散。站位是各区 spots/*.json 里 daily_、loop_ 开头的那些点。Mute 的只是陪着，不能搭话。
    // 没有 Plan 的平时不出来，等剧情用 <<bring>> 叫。对话在 story/13-night.yarn 的 Daily*_Wait（东西还没送到）和 Daily*_End。
    public static partial class WorldContent
    {
        public static readonly NpcDef[] NpcsDaily =
        {
            // ---------------------------------------------------------------- 樱花道
            new NpcDef
            {
                Id = "balloon_kid", Name = "小朋友", Look = "crowd_kid_m", Title = "没有哭", Node = "DailyBalloon_Wait", Height = 1.20f,
                Plan = new[] { S.If("daily_balloon", S.At("sakura:swing", "sit").With("look_up")) },
            },
            new NpcDef
            {
                Id = "petal_sweeper", Name = "扫花瓣的人", Look = "crowd_grandpa", Title = "水渠边 每天早上", Node = "DailyBouquet_Wait", Height = 1.64f,
                Plan = new[] { S.If("daily_bouquet", S.At("sakura:daily_sweep", "work/sweep").With("wipe_sweat look_up")) },
            },
            new NpcDef
            {
                Id = "picnic_sleeper", Name = "躺着的人", Look = "crowd_casual_m", Title = "还差两千步", Node = "DailySteps_Wait", Height = 1.73f,
                Plan = new[] { S.If("daily_steps", S.At("sakura:daily_picnic", "crouch/lie_grass")) },
            },

            // ---------------------------------------------------------------- 学园
            new NpcDef
            {
                Id = "shuttle_a", Name = "穿西装的人", Look = "crowd_office_m", Title = "毕业三年", Node = "DailyShuttle_Wait", Height = 1.75f,
                Plan = new[] { S.If("daily_shuttle", S.At("campus_main:daily_shuttle_a", "stand/racket_hand").With("look_up look_around")) },
            },
            new NpcDef
            {
                Id = "shuttle_b", Name = "他的对手", Look = "crowd_office_m", Title = "也毕业三年", Node = "DailyShuttle_Wait", Height = 1.71f,
                Plan = new[] { S.If("daily_shuttle", S.At("campus_main:daily_shuttle_b", "stand/racket_hand").With("look_around")) },
            },
            new NpcDef
            {
                Id = "basket_a", Name = "打球的学生", Look = "crowd_boy_a", Title = "渴", Node = "DailySoda_Wait", Height = 1.74f,
                Plan = new[] { S.If("daily_soda", S.At("campus_sports:daily_ball_a", "stand").With("wipe_sweat stretch")) },
            },
            new NpcDef { Id = "basket_b", Name = "坐着的学生", Look = "crowd_boy_b", Height = 1.78f, Mute = true, Plan = new[] { S.If("daily_soda", S.At("campus_sports:daily_ball_b", "crouch/sit_ground")) } },
            new NpcDef { Id = "basket_c", Name = "坐着的学生", Look = "crowd_girl_b", Height = 1.65f, Mute = true, Plan = new[] { S.If("daily_soda", S.At("campus_sports:daily_ball_c", "crouch/sit_ground")) } },
            new NpcDef { Id = "basket_d", Name = "坐着的学生", Look = "crowd_girl_a", Height = 1.60f, Mute = true, Plan = new[] { S.If("daily_soda", S.At("campus_sports:daily_ball_d", "crouch/sit_ground")) } },
            new NpcDef { Id = "basket_e", Name = "坐着的学生", Look = "crowd_boy_a", Height = 1.72f, Mute = true, Plan = new[] { S.If("daily_soda", S.At("campus_sports:daily_ball_e", "crouch/sit_ground")) } },

            // ---------------------------------------------------------------- 车站
            new NpcDef
            {
                Id = "taxi_driver", Name = "出租车司机", Look = "crowd_casual_m", Title = "空车", Node = "DailyBento_Wait", Height = 1.70f,
                Plan = new[] { S.If("daily_bento", S.At("station:daily_taxi", "stand/eat_snack").With("look_around")) },
            },
            new NpcDef
            {
                Id = "tourist_a", Name = "游客甲", Look = "crowd_casual_f", Title = "第一次来镜原", Node = "DailyPhoto_Wait", Height = 1.60f,
                Plan = new[] { S.If("daily_photo", S.At("station:daily_tour_a", "sit/sit_phone").With("giggle")) },
            },
            new NpcDef
            {
                Id = "tourist_b", Name = "游客乙", Look = "crowd_mother", Title = "也是第一次来", Node = "DailyPhoto_Wait", Height = 1.62f,
                Plan = new[] { S.If("daily_photo", S.At("station:daily_tour_b", "sit/sit_chat").With("look_up")) },
            },

            // ---------------------------------------------------------------- 老街
            // 豆花摊放学后摆到深夜，摊主平时也在。
            new NpcDef
            {
                Id = "pudding_boss", Name = "豆花摊主", Look = "crowd_granny", Title = "甜的咸的一个价", Node = "Pudding_Daily", Shop = "oldtown:stall_tofu", Height = 1.52f,
                Plan = new[] { S.At("oldtown:stall_tofu", "work/scoop", S.AfterSchool, S.Evening, S.LateNight).With("work hawk") },
            },
            new NpcDef
            {
                Id = "queue_man", Name = "排队的人", Look = "crowd_office_m", Title = "真的五分钟", Node = "DailyQueue_End", Height = 1.74f,
                Plan = new[] { S.If("daily_queue", S.At("oldtown:daily_queue_man", "sit/sit_phone", S.Evening, S.LateNight).With("check_watch")) },
            },
            new NpcDef
            {
                Id = "bridge_tall", Name = "高个子的女生", Look = "crowd_girl_b", Title = "那我走了", Node = "Loop_Bridge", Height = 1.68f,
                Plan = new[] { S.If("loop_hunt>bridge !loop_hunt>river", S.At("oldtown:loop_girl_a", "chat/chat_bag", S.Evening)) },
            },
            new NpcDef
            {
                Id = "bridge_short", Name = "扎辫子的女生", Look = "crowd_girl_c", Title = "嗯", Node = "Loop_Bridge", Height = 1.55f,
                Plan = new[] { S.If("loop_hunt>bridge !loop_hunt>river", S.At("oldtown:loop_girl_b", "chat/cup_hand", S.Evening)) },
            },
            new NpcDef { Id = "mask_kid_a", Name = "戴狐狸面具的小孩", Look = "crowd_kid_f", Node = "LostMask_Bridge", Height = 1.20f },
            new NpcDef { Id = "mask_kid_b", Name = "戴狐狸面具的小孩", Look = "crowd_kid_m", Node = "LostMask_Bridge", Height = 1.25f },
            new NpcDef { Id = "mask_kid_c", Name = "戴狐狸面具的小孩", Look = "crowd_kid_f", Node = "LostMask_Bridge", Height = 1.15f },

            // ---------------------------------------------------------------- 住宅区
            new NpcDef { Id = "flat_203", Name = "203 住户", Look = "crowd_casual_m", Title = "八点才起", Node = "DailyCroissant_End", Height = 1.72f },
            new NpcDef
            {
                Id = "vaccine_girl", Name = "等打针的女孩", Look = "crowd_kid_f", Title = "不怕", Node = "DailyTeddy_Wait", Height = 1.18f,
                Plan = new[] { S.If("daily_teddy", S.At("residential:daily_clinic", "stand/hold_elbow").With("look_around")) },
            },
            new NpcDef
            {
                Id = "bike_fixer", Name = "修车的大叔", Look = "crowd_staff_m", Title = "就差一把螺丝刀", Node = "DailyToolbox_Wait", Height = 1.72f,
                Plan = new[] { S.If("daily_toolbox", S.At("residential:daily_fix", "crouch/squat").With("scratch look_around")) },
            },
            new NpcDef
            {
                Id = "dryer_man", Name = "等烘干机的人", Look = "crowd_office_m", Title = "就剩十二分钟", Node = "Loop_Laundry", Height = 1.73f,
                Plan = new[] { S.If("loop_hunt>laundry !loop_hunt>bridge", S.At("residential:laundry_bench", "sit/sit_novel", S.Evening, S.LateNight)) },
            },

            // ---------------------------------------------------------------- 河堤
            new NpcDef
            {
                Id = "kite_uncle", Name = "放风筝的大叔", Look = "crowd_casual_m", Title = "线断了", Node = "DailyKite_Wait", Height = 1.74f,
                Plan = new[] { S.If("daily_kite", S.At("riverside:daily_kite", "stand/hands_back").With("look_up look_around")) },
            },
            new NpcDef
            {
                Id = "lotus_grandpa", Name = "老先生", Look = "crowd_grandpa", Title = "写了前半本", Node = "DailyNotebook_Wait", Height = 1.63f,
                Plan = new[] { S.If("daily_notebook", S.At("riverside:daily_lotus_a", "sit/sit_chat").With("sigh look_around")) },
            },
            new NpcDef
            {
                Id = "lotus_granny", Name = "老太太", Look = "crowd_granny", Title = "后半本还空着", Node = "DailyNotebook_Wait", Height = 1.50f,
                Plan = new[] { S.If("daily_notebook", S.At("riverside:daily_lotus_b", "sit/sit_knit")) },
            },
            new NpcDef
            {
                Id = "poster_lady", Name = "遛狗的阿姨", Look = "crowd_mother", Title = "狗想停就停", Node = "DailyPoster_End", Height = 1.60f,
                Plan = new[] { S.If("daily_poster>trellis !daily_poster=done", S.At("riverside:daily_poster_lady", "stand/hold_elbow")) },
            },

            // ---------------------------------------------------------------- 三点咖啡
            new NpcDef { Id = "cafe_runner", Name = "路人学生B", Look = "crowd_girl_c", Node = "TenMinutes_Cafe", Height = 1.55f },
        };
    }
}
