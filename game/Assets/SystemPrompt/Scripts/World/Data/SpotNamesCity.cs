namespace SystemPrompt.World
{
    // 写手乙用到的逻辑地名：人站的地方、委托要去的地方。
    public static partial class WorldContent
    {
        // 名字和一句话说明：给绑坐标的人看，委托里的地点找不到时报错也念这一句。
        public static readonly (string Id, string Where)[] SpotNamesCity =
        {
            // ---------------------------------------------------------------- 店里（柜台归看店的人，站到收银台后面）
            ("conbini:counter", "缓存便利店的收银台。白天是朝仓，晚上起是深町"),
            ("bookshop:counter", "断章书店的柜台，铺着一块猫垫子"),
            ("phone_shop:counter", "满格通讯的柜台"),
            ("homeware:counter", "锅碗瓢盆生活馆的柜台"),
            ("accessory:counter", "星屑饰品的玻璃柜台"),
            ("boutique:boutique_counter", "换季 WARDROBE 的柜台"),
            ("arcade:arcade_prize", "像素乐园的代币柜台，送外卖也放这里"),
            ("arcade:dance_pad", "像素乐园的跳舞机，夏鸣周末中午在上面跳"),
            ("arcade:arcade_shooter", "像素乐园靠墙那台最老的弹幕机，猫奶奶中午站在它前面"),
            ("cafe:cafe_order", "三点咖啡的吧台"),
            ("bakery:bakery_cashier", "麦田面包房的柜台"),
            ("bakery:bakery_breadwall", "刚出炉的面包架子前面，时任早上站在这里"),
            ("ramen:ramen_order", "深夜拉面的吧台"),
            ("library:window_b_1", "图书馆靠窗的位子，外卖放在这里"),

            // ---------------------------------------------------------------- 街上的人
            ("shopping:record_shop", "旧唱片行门口的唱机旁边"),
            ("sakura:shop_photo", "照相馆的橱窗前面，挂着八只相框"),
            ("oldtown:book_stall", "旧书摊前面，末次早上蹲在这里翻书"),
            ("oldtown:clock_shop", "钟表修理铺的橱窗，里面全是钟"),
            ("oldtown:clock_bench", "钟表铺门前的修表台，时任白天坐在台子后面"),
            ("oldtown:stall_mask", "面具摊"),
            ("oldtown:mask_stool", "面具摊后面的小板凳，小满在这里写作业。点放在凳面上"),
            ("oldtown:stall_chip", "二手电子摊，正中间铺着一块红布"),
            ("oldtown:bridge", "老街的石拱桥正中间，小满坐的那段栏杆。点放在栏杆顶上"),
            ("station:ring_bench_2", "站前广场的花坛座椅，旁边停着外卖摩托"),
            ("riverside:grandpa", "堤上的长椅，渡边白天坐这里"),
            ("riverside:boat_seat", "小码头边倒扣着的旧船。渡边晚上坐在船底板上"),
            ("residential:cat_corner", "洗衣房后面的空地，猫奶奶的小板凳在这里"),
            ("residential:cat_feed", "同一块空地，水管边那只橘猫跟前。猫奶奶早晨放罐头、晚上逗猫"),
            ("residential:laundry", "自助洗衣房。三号洗衣机后头塞着一张唱片"),
            ("residential:sit_laundry", "自助洗衣房靠墙的长椅，猫奶奶上课时坐在这里"),

            // ---------------------------------------------------------------- 委托要去的地方
            ("oldtown:cat_end", "屋顶猫道的尽头，晒得到太阳的平台，放得下一只木箱"),
            ("oldtown:mask_fox", "土地庙的供桌旁边，狐狸面具藏在这里"),
            ("riverside:water", "亲水平台最底下那级台阶"),
            ("riverside:reed", "跳石尽头的芦苇滩，河灯都搁浅在这里"),
            ("campus_main:pond", "学校中庭的水池，抬头看得见二楼学生会室的窗户"),
            ("residential:player_home", "汐见公寓三楼，303 门口"),

            // 八景
            ("sakura:look_clock", "停在三点的钟柱"),
            ("campus_main:big_sakura", "中庭的大樱花"),
            ("shrine:guard_whale", "拜殿前面的石鲸"),
            ("residential:photo_view", "坡顶的观景平台"),
            ("oldtown:night_view", "老街坡上，俯瞰夜市的平台"),
            ("station:mirror_photo", "镜原之镜，站前的大圆环"),
            ("riverside:lighthouse_stone", "小灯塔背风的一面，唱片压在石头底下"),
            ("riverside:photo_lighthouse", "水边的平台上，回头往上拍灯塔"),

            // 藏唱片的地方，灯塔见上
            ("station:item_hall", "候车椅底下，靠墙的一头"),
            ("shrine:teahouse_bench", "茶屋左边第二条长凳底下"),
            ("oldtown:bath", "澡堂门口的木屐柜"),
        };
    }
}
