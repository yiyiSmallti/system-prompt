using S = SystemPrompt.World.NightPlan;

namespace SystemPrompt.World
{
    // 住在夜里的六个人（写手丙），还有千早的爷爷奶奶：长桌饭那晚从温泉镇赶来，以后周末常上山。对话在 story/13-night.yarn 的 *_Daily 节点，按任务走到哪一步、什么时段分支。
    public static partial class WorldContent
    {
        public static readonly NpcDef[] NpcsNight =
        {
            // 便利店白天归朝仓（NpcsCity.cs），她从晚上看到天亮；下了班在店门口晒一会儿太阳再回去睡。
            new NpcDef
            {
                Id = "clerk_night", Name = "深町", Look = "clerk_night", Title = "缓存便利店 夜班", Node = "Clerk_Daily", Shop = "conbini", Height = 1.64f,
                Plan = new[]
                {
                    S.In("conbini", "counter", "work/register", S.Evening, S.LateNight).With("work stretch"),
                    S.At("shopping:conbini_side", "lean", S.Morning).With("look_up"),
                },
            },
            new NpcDef
            {
                Id = "miko", Name = "千早", Look = "miko", Title = "镜原神社 巫女", Node = "Miko_Daily", Height = 1.60f,
                Plan = new[]
                {
                    S.If(Feast, S.At("shrine:feast_desk", "stand/take_notes", S.Evening, S.LateNight).With("look_around")),
                    S.At("shrine:miko", "stand", S.Morning).With("bow look_up"),
                    S.At("shrine:ema", "work/sweep", S.InClass, S.Lunch, S.AfterSchool),
                    S.At("shrine:relay_steps", "stand/hold_broom", S.Evening).With("look_up"),
                },
            },
            new NpcDef
            {
                Id = "shrine_grandpa", Name = "千早的爷爷", Look = "crowd_grandpa", Title = "第零基站 早就退休了", Node = "Grandpa_Daily", Height = 1.62f,
                Plan = new[]
                {
                    S.If(Feast, S.At("shrine:feast_grandpa", "stand/hands_back", S.Evening, S.LateNight).With("laugh look_around")),
                    S.If("mirror_coins=next", S.On("weekend", "shrine:water", "work/sweep", S.Morning, S.InClass)),
                },
            },
            new NpcDef
            {
                Id = "shrine_granny", Name = "千早的奶奶", Look = "crowd_granny", Title = "周末上山来坐坐", Node = "Granny_Daily", Height = 1.50f,
                Plan = new[]
                {
                    S.If(Feast, S.At("shrine:feast_granny", "stand/hold_elbow", S.Evening, S.LateNight).With("look_around nod")),
                    S.If("mirror_coins=next", S.On("weekend", "shrine:pond", "sit/sit_knit", S.InClass, S.Lunch)),
                },
            },
            new NpcDef
            {
                Id = "fortune", Name = "真昼", Look = "fortune", Title = "提示词占卜 摊主", Node = "Fortune_Daily", Height = 1.70f,
                Plan = new[] { S.At("oldtown:stall_oracle", "sit/fortune", S.Evening, S.LateNight) },
            },
            new NpcDef
            {
                Id = "station_staff", Name = "远野", Look = "station_staff", Title = "镜原站 站员", Node = "Staff_Daily", Height = 1.72f,
                Plan = new[]
                {
                    S.At("station:staff", "stand/guard", S.Morning, S.InClass, S.Lunch, S.AfterSchool, S.Evening).With("salute pocket_watch point_call"),
                    S.At("station:platform_staff", "stand/guard", S.LateNight).With("point_call pocket_watch"),
                },
            },
            new NpcDef
            {
                Id = "landlord", Name = "汐见阿姨", Look = "landlord", Title = "汐见公寓 房东", Node = "Landlord_Daily", Height = 1.55f,
                Plan = new[]
                {
                    S.At("residential:board_side", "stand/fold", S.Morning).With("nod look_around"),
                    S.On("weekday", "residential:garbage", "work/sweep", S.InClass, S.Lunch),
                    S.On("weekend", "residential:bike_shed", "work/sweep", S.InClass, S.Lunch),
                    S.At("residential:mailbox", "stand/read_stand", S.AfterSchool, S.Evening).With("look_up"),
                },
            },
            new NpcDef
            {
                Id = "cap_kid", Name = "瓶盖", Look = "cap_kid", Title = "汽水侦探团 团长", Node = "CapKid_Daily", Height = 1.35f,
                Plan = new[] { S.At("residential:slide", "crouch/squat", S.AfterSchool, S.Evening).With("look_around") },
            },
        };

        // 后院那顿长桌饭，从傍晚摆桌子到散席。
        const string Feast = "mirror_coins>dinner !mirror_coins=done";

        // 新说话人的显示名，并进 GameData.ReservedNames，免得玩家取成同名。第二行起是只在一两段对话里出现的人。
        public static readonly string[] SpeakersNight =
        {
            "深町", "千早", "真昼", "远野", "汐见阿姨", "瓶盖",
            "千早的爷爷", "千早的奶奶", "骑车的父亲", "学骑车的女孩",
        };
    }

    // 作息和时段的简写。单独一个类，免得和别的写手在 WorldContent 里的同名成员撞上。
    static class NightPlan
    {
        public const string Morning = "morning", InClass = "class", Lunch = "lunchtime", AfterSchool = "after_school", Evening = "evening", LateNight = "late_night";

        // 室外：spot 写「街区:名字」。
        public static NpcPlan At(string spot, string pose, params string[] slots) => new NpcPlan { Slots = slots, Spot = spot, Pose = pose };

        // 只在平日（weekday）或周末（weekend）。
        public static NpcPlan On(string days, string spot, string pose, params string[] slots) => new NpcPlan { Slots = slots, Days = days, Spot = spot, Pose = pose };

        // 委托走到哪一步才这样安排（条件的写法见 Quests.Holds）。
        public static NpcPlan If(string when, NpcPlan plan)
        {
            plan.When = when;
            return plan;
        }

        // 室内：逻辑名是「房间:名字」。
        public static NpcPlan In(string room, string spot, string pose, params string[] slots) => new NpcPlan { Slots = slots, Place = room, Spot = $"{room}:{spot}", Pose = pose };
    }
}
