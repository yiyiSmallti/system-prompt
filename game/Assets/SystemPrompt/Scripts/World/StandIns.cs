using System.Collections.Generic;

namespace SystemPrompt.World
{
    // 模型还没做的配角先借谁的样子。做好一个就删掉这里的一行；表里没有、模型也没有的照样报错。
    static class StandIns
    {
        const string BoyA = "crowd_boy_a", BoyB = "crowd_boy_b", GirlA = "crowd_girl_a", GirlB = "crowd_girl_b", GirlC = "crowd_girl_c";

        static readonly Dictionary<string, string> Borrowed = new Dictionary<string, string>
        {
            // 校园
            ["teacher_homeroom"] = BoyA, ["librarian"] = BoyB, ["guard"] = BoyA, ["gardener"] = BoyB, ["nurse"] = GirlB, ["canteen_aunt"] = GirlC,
            // 城里
            ["clerk_day"] = GirlB, ["book_owner"] = BoyA, ["phone_master"] = BoyB, ["homeware_boss"] = GirlA, ["accessory_owner"] = GirlC, ["boutique_staff"] = BoyA,
            ["arcade_staff"] = GirlB, ["record_owner"] = BoyB, ["cafe_owner"] = GirlA, ["baker"] = GirlC, ["photographer"] = BoyA, ["ramen_uncle"] = BoyB,
            ["clocksmith"] = BoyA, ["scrap_seller"] = BoyB, ["mask_seller"] = GirlB, ["lost_child"] = GirlC, ["courier"] = BoyA, ["river_grandpa"] = BoyB, ["cat_granny"] = GirlA,
            // 夜里
            ["clerk_night"] = GirlC, ["miko"] = GirlB, ["fortune"] = GirlA, ["station_staff"] = BoyB, ["landlord"] = GirlB, ["cap_kid"] = BoyA,
            // 每日小委托里的路人
            ["crowd_office_f"] = GirlB, ["crowd_office_m"] = BoyA, ["crowd_casual_f"] = GirlA, ["crowd_casual_m"] = BoyB, ["crowd_mother"] = GirlA, ["crowd_granny"] = GirlC,
            ["crowd_grandpa"] = BoyB, ["crowd_kid_f"] = GirlC, ["crowd_kid_m"] = BoyA, ["crowd_staff_f"] = GirlB, ["crowd_staff_m"] = BoyA,
        };

        public static string For(string look) => look != null && Borrowed.TryGetValue(look, out var other) ? other : look;
    }
}
