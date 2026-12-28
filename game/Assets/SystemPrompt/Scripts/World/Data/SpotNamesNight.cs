using System.Linq;

namespace SystemPrompt.World
{
    // 写手丙用到的逻辑地名。
    public static partial class WorldContent
    {
        // 名字和一句话说明：给绑坐标的人看，委托里的地点找不到时报错也念这一句。
        public static readonly (string Id, string Where)[] SpotNamesNight = NightSpots.All;
    }

    static class NightSpots
    {
        public static readonly (string Id, string Where)[] All =
        {
            // ---------------------------------------------------------------- 人站的地方
            ("conbini:counter", "缓存便利店的收银台。白天是朝仓，晚上起是深町"),
            ("shopping:conbini_side", "缓存便利店门外靠墙的一侧，别挡住自动门。深町早晨在这里晒太阳"),
            ("shrine:miko", "社务所窗口前"),
            ("shrine:ema", "绘马架前面，千早白天在这里盖章"),
            ("shrine:relay_steps", "第零基站门前的石阶，离门最远的那一级；别挡住进回收站的门（shrine:relay）"),
            ("oldtown:stall_oracle", "夜市头一排的占卜摊，真昼的位置"),
            ("station:staff", "检票口旁边的站员室窗口"),
            ("station:platform_staff", "站台中段的黄线后面，远野深夜在这里"),
            ("residential:board_side", "社区告示栏旁边，看得见告示、不挡住告示"),
            ("residential:garbage", "公寓楼下的垃圾投放点，纸类回收箱也在这里"),
            ("residential:bike_shed", "汐见公寓楼下的自行车棚，最里面停着一辆红色自行车"),
            ("residential:mailbox", "汐见公寓楼下，信箱旁边"),
            ("residential:slide", "小公园滑梯底下，瓶盖蹲着数瓶盖的地方。看得见秋千，秋千旁边留得下一台售货机"),

            // ---------------------------------------------------------------- 委托要去的地方
            ("riverside:reed", "河堤公园跳石尽头的芦苇滩"),
            ("riverside:levee", "堤顶的自行车道，往前能一直骑到灯塔底下"),
            ("shrine:lookout", "后山瞭望台，看得见第零基站的塔尖"),
            ("shrine:backyard", "拜殿后面的院子，要摆得下一长条桌子，边上有石墙。长桌饭那晚主角站在桌子这头"),
            ("shrine:feast_desk", "长桌这头，千早拿着夹板登记谁带了什么菜"),
            ("shrine:feast_grandpa", "长桌那头的大饭锅边上，隔着八张桌子喊得到"),
            ("shrine:feast_granny", "碗筷边上，伸手就能把人按到凳子上"),
            ("sakura:shop_vending", "樱花道边上那排售货机前面"),
            ("shopping:alley_a_look", "商店街后巷尽头，垃圾桶后面藏得下一台售货机"),
            ("residential:laundry", "自助洗衣房门口"),
            ("oldtown:bridge", "老街的石拱桥正中间"),

            // ---------------------------------------------------------------- 迷宫里
            ("maze_recycle:sp_phones", "回收站第三段「旧机坟场」，进来就看得见的那面手机墙前"),
            ("maze_recycle:sealed_door", "压缩仓头目后面，没有把手的门"),
            ("maze_cloud:ticket_hall", "云端回廊第一段「取号大厅」，看得见大钟和取号机"),
            ("maze_cloud:sealed_door", "总服务台头目后面，没有把手的门"),
            ("maze_library:look_dome", "静默书库第一段「开架阅览」，点着绿灯罩台灯的长桌边"),
            ("maze_library:look_orrery", "静默书库第二段「目录深井」的井边"),
            ("maze_library:sealed_door", "未寄出室头目后面，没有把手的门"),

            // ---------------------------------------------------------------- 小委托的东西和交货的地方
            ("sakura:balloon_tree", "樱花道小公园里一棵够得着的樱花树，气球挂在上面"),
            ("sakura:swing", "樱花道小公园的秋千"),
            ("sakura:shop_florist", "四月花铺门口"),
            ("sakura:canal", "樱花道水渠边，花瓣最多的一段"),
            ("sakura:daily_sweep", "水渠边的步道上，扫花瓣的人每天早上从这里扫起"),
            ("sakura:daily_picnic", "野餐草坡的格子布上，躺得下一个人"),
            ("sakura:cat_studio", "花坛边的猫"),
            ("sakura:sit_picnic", "野餐草坡"),
            ("riverside:kite_pier", "小码头的护栏，断线的风筝挂在这里"),
            ("riverside:pier_box", "小码头的木板上，落下的工具箱"),
            ("riverside:pier_whale", "小码头最靠水的那块木板，小石鲸在这里"),
            ("riverside:trellis", "藤架长廊"),
            ("riverside:trellis_book", "藤架长廊的长椅上，落下的笔记本"),
            ("riverside:lotus", "荷花池边的长椅前"),
            ("riverside:lighthouse", "堤顶小灯塔底下，能看见整片夕阳"),
            ("oldtown:cable_box", "二手电子摊脚边装线的纸箱"),
            ("oldtown:bath", "澡堂外墙，贴得了海报"),
            ("oldtown:stall_tofu", "豆花摊"),
            ("oldtown:ramen_queue", "深夜拉面门口的长凳"),
            ("station:bear_seat", "站台长椅上，坐着一只玩具熊"),
            ("station:ring_bench_1", "站前花坛座椅，两位游客在等照片"),
            ("station:mirror_photo", "镜原之镜，站前的大圆环"),
            ("station:diner", "家庭餐厅的出餐口"),
            ("station:taxi_stand", "出租车候车处"),
            ("residential:clinic", "小诊所门口"),
            ("residential:daily_window", "小诊所最边上那扇拉着窗帘的窗户，朝北"),
            ("campus_main:daily_gate", "校门外面，两根门柱中间"),
            ("residential:cat_corner", "猫的集会空地"),
            ("shopping:alley_cat", "商店街后门那盏灯底下"),
            ("shrine:temizuya", "手水舍边上，被水打湿的神签"),
            ("shrine:omikuji", "神签处的绳架"),
            ("shrine:whale_base", "两头石鲸中间的底座"),
            ("campus_main:gate", "校门外侧"),
            ("campus_main:greenhouse_can", "小温室门口，漏水的水壶"),
            ("campus_main:courtyard_envelope", "中庭环形长椅上，粉色信封"),
            ("campus_sports:garden", "菜地"),
            ("campus_sports:talk_basket", "篮球场边"),
            ("campus_sports:photo_finish", "跑道"),
            ("gym:under_light", "体育馆场地中间，灯架正下方，掉下来的羽毛球"),
            ("library:desk", "图书馆借阅台"),
            ("club_ai:look_rack", "电脑部自己攒的机柜"),
            ("arcade:arcade_claw_1", "像素乐园的抓娃娃机"),

            // ---------------------------------------------------------------- 镜原币，一共五十枚，全在室外；藏得住，但是站在旁边低头就看得见
            ("sakura:coin_1", "紫藤架最里面那根柱子脚下"),
            ("sakura:coin_2", "水渠边的石沿上"),
            ("sakura:coin_3", "公用电话的退币口底下"),
            ("sakura:coin_4", "野餐草坡，野餐布压过的草里"),
            ("sakura:coin_5", "文具店门口的台阶缝里"),
            ("sakura:coin_6", "水渠小桥的桥墩边"),
            ("campus_main:coin_1", "中庭水池的池沿"),
            ("campus_main:coin_2", "后院焚化炉背面"),
            ("campus_main:coin_3", "小温室的花盆底下"),
            ("campus_main:coin_4", "天台护栏边的水泥墩上"),
            ("campus_main:coin_5", "前庭喷泉的石座后面"),
            ("campus_main:coin_6", "售货机角，两台机器中间的缝里"),
            ("campus_sports:coin_1", "看台最上面一排的座位底下"),
            ("campus_sports:coin_2", "锁着的泳池，铁门外面的地上"),
            ("campus_sports:coin_3", "菜地的田埂上"),
            ("campus_sports:coin_4", "器材小屋后面，猫趴过的地方"),
            ("campus_sports:coin_5", "跑道尽头的沙坑边上"),
            ("shopping:coin_1", "扭蛋机角的地上，滚到了最里面"),
            ("shopping:coin_2", "后巷尽头的水管旁边"),
            ("shopping:coin_3", "商店街牌坊的石墩上"),
            ("shopping:coin_4", "电话亭背面"),
            ("shopping:coin_5", "小广场花坛的边沿上"),
            ("station:coin_1", "镜原之镜的底座旁边"),
            ("station:coin_2", "站前喷泉边上"),
            ("station:coin_3", "站台长椅后面"),
            ("station:coin_4", "潜川百货橱窗的窗台下"),
            ("station:coin_5", "售票机的找零口底下"),
            ("station:coin_6", "出租车候车处的路沿上"),
            ("oldtown:coin_1", "土地庙供桌的桌脚边"),
            ("oldtown:coin_2", "澡堂外面的鞋柜底下"),
            ("oldtown:coin_3", "猫道尽头的屋檐边上"),
            ("oldtown:coin_4", "俯瞰夜市的那段矮墙上"),
            ("oldtown:coin_5", "捞金鱼摊的水盆旁边"),
            ("residential:coin_1", "坡顶观景长椅底下"),
            ("residential:coin_2", "自助洗衣房门外的地垫边上"),
            ("residential:coin_3", "小诊所门口的伞桶后面"),
            ("residential:coin_4", "猫的集会空地，箱子旁边"),
            ("residential:item_sand", "小公园秋千旁边的沙坑里"),
            ("riverside:coin_1", "堤顶那块铜牌底下"),
            ("riverside:coin_2", "小码头的系船柱旁边"),
            ("riverside:coin_3", "荷花池的石沿上"),
            ("riverside:coin_4", "露天小剧场最后一排"),
            ("riverside:coin_5", "最边上的钓鱼位，小水桶旁边"),
            ("riverside:coin_6", "流动咖啡车的轮子后面"),
            ("shrine:coin_1", "手水舍的石台脚下"),
            ("shrine:coin_2", "锦鲤池边"),
            ("shrine:coin_3", "神木的树根中间"),
            ("shrine:coin_4", "瞭望台的石凳底下"),
            ("shrine:coin_5", "茶屋门口，垫在伞脚下面的那一枚"),
            ("shrine:coin_6", "左边那头石鲸的嘴边"),
        };

        static readonly string[] coins = All.Where(s => s.Id.Contains(":coin_") || s.Id == "residential:item_sand").Select(s => s.Id).ToArray();

        public static int CoinCount => coins.Length;

        public static string[] CoinDrops() => coins.Select(id => "coin_mirror@" + id).ToArray();
    }
}
