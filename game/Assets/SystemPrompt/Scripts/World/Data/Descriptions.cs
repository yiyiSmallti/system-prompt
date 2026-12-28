using System;
using System.Collections.Generic;
using System.Linq;
using L = SystemPrompt.World.LookNote;

namespace SystemPrompt.World
{
    // 查看一个地方时出的那段话。条件的写法和 BarkSet 一样：几个 id 用空格分开，空着是不限；同时合适的几条里，条件写得细的优先。
    public sealed class LookNote
    {
        public string Spot = "";     // 「街区:id」，专门写给这个地方的
        public string Word = "";     // 没有专门写过的地方，看名字里有没有这些词
        public string Where = "";    // 街区 key 或室内 id，配着 Word 用
        public string Slots = "", Days = "", Quest = "";
        public string Text = "";
        public string Act = "";      // 看之前主角先做个动作：参拜、投币

        public static LookNote At(string spot, string text, string slots = "", string days = "", string quest = "", string act = "") =>
            new LookNote { Spot = spot, Text = text, Slots = slots, Days = days, Quest = quest, Act = act };

        public static LookNote Named(string word, string text, string where = "", string slots = "", string quest = "") =>
            new LookNote { Word = word, Text = text, Where = where, Slots = slots, Quest = quest };
    }

    // 查看文案（写手丙），按东西的种类写的；一处一处写的在 LooksPlaces.cs。一段不超过七十八个字，只说看见的、摸到的，不解释。
    public static partial class WorldContent
    {
        public static readonly LookNote[] LooksKinds =
        {
            // ================================================================ 按种类：街上的东西
            L.Named("售货机", "热饮都换成了凉的，只有玉米汤还留着一罐。它底下的红灯，亮得有点舍不得。"),
            L.Named("售货机", "按了一下。哐当，出来的就是我要的那罐。……应该是真的。", quest: "vending_ghost=done"),
            L.Named("扭蛋机", "转一下，掉出来一只鲸鱼。再转一下，还是鲸鱼。后面那个人说他不信，他也有了一只鲸鱼。"),
            L.Named("娃娃机", "爪子抓得很紧，提到一半就松了。站着看的人，比玩的人还生气。"),
            L.Named("邮筒", "「本市」和「外地」，两个口。中间那条缝里也塞着一封，露出一个角。"),
            L.Named("快递柜", "有一格的灯亮了三天了。屏幕上一直是那句话：「您有一件包裹，它很想您。」"),
            L.Named("报刊架 报纸", "今天的报纸剩最后一份。头条是：「昨夜三点，一切正常。」"),
            L.Named("消防栓", "红漆刷得很新。顶上放着一只小手套，不知道谁捡到的，摆在那儿等人来认。"),
            L.Named("井盖", "上面铸着一头鲸。踩的人太多，就剩尾巴还看得清。"),
            L.Named("围挡 施工 路锥", "「前方施工」。里面没有人，只有一把椅子，朝着太阳下山的那一边。"),
            L.Named("维护中 检修", "「维护中，请绕行」。栏杆底下有个缺口，猫天天从那儿过，从来不绕。"),
            L.Named("变电箱 配电箱", "嗡嗡地响。门上贴着一道闪电，闪电底下，让小孩拿粉笔画了一把伞。"),
            L.Named("红绿灯 信号灯", "绿灯剩三秒的时候，小人开始跑。跑得再快，也没有跑出过那个圆圈。"),
            L.Named("路名牌 路牌", "两根箭头各指一边，中间站着一只麻雀。它哪边也不去。"),
            L.Named("道口", "栏杆一直放着，警铃也不响。铁轨那头，闻得到一点海的味道。"),
            L.Named("公交 站牌", "线路图是一个圈。坐过了站也没关系，就是晚一点到。"),
            L.Named("出租车", "司机把座椅放倒了，帽子盖在脸上。车顶的灯亮着「空车」。"),
            L.Named("垃圾桶 垃圾 分类", "四个口，前三个写得清清楚楚。第四个是「不知道」，就数它最满。"),
            L.Named("花坛 盆栽 绿植 花盆", "土是湿的，刚浇过。叶子上的水，还没想好往哪边滴。"),
            L.Named("樱花", "花瓣落下来没有声音。站久了，肩膀上会有一两片，走到哪儿跟到哪儿。"),
            L.Named("樱花", "路灯照到的花是白的。灯照不到的地方，才是粉的。", slots: "evening late_night"),
            L.Named("灯笼", "白天的灯笼看着有点瘪，像还没睡醒。"),
            L.Named("灯笼", "灯笼一亮，底下的人脸色都好看了，连烤焦的鱼丸也显得很有前途。", slots: "evening late_night"),
            L.Named("招牌", "霓虹灯坏了一笔，「肉」变成了「内」。没有人去修，大家也都还认得。"),
            L.Named("海报", "是去年文化节的，四个角都卷了。画里的人还举着手，喊「快来」。"),
            L.Named("涂鸦", "一整面墙都画满了，正中间空出一块：「留给你。别画太丑。」"),
            L.Named("空调", "水一滴一滴地落，底下的砖长了一圈青苔。再过两年，它就有自己的院子了。"),
            L.Named("啤酒箱", "空箱子摞了六层。最上头那只倒扣着，摆着半盘棋，该红的走了。"),
            L.Named("理发 转灯", "红，蓝，白，一直往上转，转了这么多年，也没见转到头。"),
            L.Named("药妆", "「买二送一」的塔一直堆到门口。塔尖上是一瓶眼药水，站得很稳。"),
            L.Named("眼镜店", "橱窗里八十副眼镜，全都在看我。"),
            L.Named("寿司", "橱窗里的塑料寿司擦得很亮。有一贯摆反了，鱼在下面，饭在上面。"),
            L.Named("牛肉饭", "小碗，中碗，大碗，特大碗。最后还有一种：「深夜碗，别问。」"),
            L.Named("奶茶", "大家都在手机上排队，门口一个人也没有，叫号倒是叫得很热闹。"),
            L.Named("补习", "光荣榜从一楼贴到二楼。最后一张是：「其余同学，也都按时来了。」"),
            L.Named("漫画", "楼梯口的灯箱上列着三样东西：「安静，毯子，第 37 卷。」"),
            L.Named("卡拉 KTV", "二楼飘下来一首歌，唱到最高的地方，换成了一群人在笑。"),
            L.Named("花店 花铺", "水桶里插着今天的花。最便宜的那桶有块小牌：「有点蔫，但是想通了。」"),
            L.Named("牌坊", "「镜原站前商店街」。「前」字上头停着两只鸽子，看样子是常客。"),
            L.Named("舞台", "地上贴着一个小小的叉，是站麦克风的地方。胶带换过好几种颜色，位置一点没动。"),
            L.Named("舞台", "地上的叉旁边多了一个圆圈，是留给鼓的。胶带还很新，没怎么让人踩过。", quest: "drummer=done"),
            L.Named("橱窗", "玻璃擦得太干净了。前头那位客人，额头印还留在上面。"),
            L.Named("喷泉", "水柱上去，散开，落下来。旁边的小孩伸着手，在等它漏出来一滴。"),
            L.Named("旗杆", "绳子一下一下地敲着杆子，叮，叮。没有风的时候，也会忽然敲一下。"),
            L.Named("钟楼", "整点之前，鸽子会先飞起来，然后钟才响。它们听得见那口气。"),
            L.Named("钟楼", "半夜十二点，它敲十三下。头一下，是从零开始数的。", quest: "seven_tales=done"),
            L.Named("钟柱", "四个面，全停在三点。约在这儿见面的人，迟到了都有理由。"),
            L.Named("大钟 站钟", "秒针走到十二，会停一下，等分针跟上来，才接着走。"),
            L.Named("电话", "拿起听筒，还有声音。背得下来的号码，一个也想不起来。"),
            L.Named("屏", "屏幕黑了一下，又亮了。黑着的那一秒，所有人都看见了自己。"),
            L.Named("广告", "「现在下单，昨天送达」。看了两遍，才看出来不对。"),
            L.Named("告示 公告 布告 看板", "最上面那张的图钉不够，借的是底下那张的。底下那张已经歪了。"),

            // ---------------------------------------------------------------- 学校里的
            L.Named("鞋柜", "每一格都贴了名字。有一格的鞋尖朝外，主人大概是跑着进来的。"),
            L.Named("水箱", "影子底下有块地方特别干净。水泥上有一道弯弯的印子，是尾巴扫出来的。"),
            L.Named("逃生梯 梯子 楼梯", "铁梯子踩一级响一声。所以大家都踩边上，边上的漆全没了。", where: "campus_main campus_sports"),
            L.Named("连廊", "下雨天全校的人都走这条。墙上有一道一道的水印，是收起来的伞靠过的。", where: "campus_main"),
            L.Named("门卫", "登记簿翻在今天这一页。最后一行是：「猫，一只。没登记，进去了。」"),
            L.Named("横幅", "「欢迎AI特别班入学」。风一吹，后半截卷到背面去，就剩两个字：「欢迎」。"),
            L.Named("玫瑰窗 花窗 彩窗", "太阳斜过来的时候，地上有一块彩色的光。大家走路都绕着它，也没有人说过要绕。"),
            L.Named("跑道", "第一道的线快看不见了，人人都抢。第八道还跟新的一样。"),
            L.Named("看台", "水泥台阶让太阳晒得发烫。最高那一级，刻着很多个「第一名」。"),
            L.Named("球门", "网上破了一个洞，正好一个球大。守门员管它叫「自然损耗」。"),
            L.Named("沙坑", "沙子耙得很平，只有一双小小的脚印，走到正中间，没有了。"),
            L.Named("网球", "铁丝网上头卡着一只网球，高得谁也够不着。已经有鸟在旁边搭窝了。"),
            L.Named("器材", "清单贴在门上：标枪十二支。「十二」划掉，改成「十一」，后面加了一句：「一支在树上。」"),
            L.Named("背心", "晾着一排号码背心。风一吹，7 号和 11 号又撞在一起了。"),
            L.Named("更衣室", "长凳上有一只袜子，就一只。洗过了，叠得方方正正。"),
            L.Named("饮水 洗手", "最矮的那个龙头是给小孩的。弯着腰喝水的大人，也都选它。"),
            L.Named("窗", "窗台上停着一只纸飞机，翅膀上有分数。飞到这儿，就没舍得再往外飞。", where: "classroom_2c corridor_2f council library infirmary club_music club_ai"),
            L.Named("书架", "有一本书插倒了。抽出来转正，才发现挨着的那本也是倒的。"),
            L.Named("借阅台", "台上放着一只铃，铃上贴着：「请勿按铃。」"),
            L.Named("沙发", "坐垫中间塌下去一块。谁坐下来，都会往那儿滑。"),
            L.Named("懒人沙发", "陷下去一个人形，周围一圈薯片渣，像案发现场。"),
            L.Named("病床", "被子叠成方块，枕头上还有一道压痕。床头的卡片是：「已醒。」"),
            L.Named("幕布", "深红的幕布，拉绳让手握得发黑。背面用粉笔写了三个字：「深呼吸」。"),

            // ---------------------------------------------------------------- 公园、住家和河边
            L.Named("滑梯", "滑到底的地方陷下去一个坑，攒了一点雨水，照着一小块天。", where: "sakura residential riverside"),
            L.Named("秋千", "没有人，秋千还在晃。刚走的那位，荡得很高。"),
            L.Named("单杠", "三根杠子，一根比一根高。最矮那根，让手握得最光。"),
            L.Named("木马", "木马的眼睛让人补画过，一只大，一只小，看什么都很惊讶。"),
            L.Named("攀爬", "爬到顶上能看见河。最高的绳结系着一条褪了色的丝带，算是终点。"),
            L.Named("健身", "说明牌上画着八种用法。早上来的老人，用的是第九种：晾外套。"),
            L.Named("公厕", "墙上写着「来也匆匆」。下半句没写，写字的人大概真的很急。"),
            L.Named("小剧场", "石阶围成半圆，坐哪儿都正对着台子。没有演出的时候，大家就看河。"),
            L.Named("灯塔", "白身子，蓝帽子。立在河边，其实照不着什么船。"),
            L.Named("灯塔", "灯头慢慢地转。光扫过草地，所有的影子一起转了个身。", slots: "evening late_night"),
            L.Named("木船 小船 旧船", "船底积了一点雨水，水上漂着一片花瓣。船里还有船。"),
            L.Named("芦苇", "风过来的时候，芦苇先弯下腰，然后才听得见声音。"),
            L.Named("栈桥", "有一块木板会响。走过的人都低头看一眼，下一个人再把它踩响。"),
            L.Named("拱桥", "桥底下的倒影，把桥补成了一个圆。鱼从圆里游过去。"),
            L.Named("石阶 台阶", "每一级中间都踩凹了。顺着凹的地方走，脚步自己就轻了。"),
            L.Named("烟囱", "砖砌的，很高。烟往哪边飘，老街的人就知道明天晾不晾被子。"),
            L.Named("猫道 墙头", "墙头上有一条发亮的路，一掌宽。走的不是人。"),
            L.Named("门牌 名牌", "门柱上的名牌换过三家，旧名字的螺丝孔还留着。"),
            L.Named("狗屋", "门口写着名字：「阿福」。碗是满的，链子是空的，狗在隔壁院子里。"),
            L.Named("三轮车", "小孩的三轮车停在两道白线中间，停得比旁边的汽车还正。"),
            L.Named("花架", "一排花盆，有一盆种的是葱。就数它长得好。"),
            L.Named("凸面镜 反光镜", "整条街都缩在里头。拐角那边来的人，先露出来的是一颗很大的头。"),
            L.Named("「止」", "路上写着「止」。一只猫躺在上头，很听话。"),
            L.Named("晾衣 被子", "满阳台的被子。拍子拍下去，飞出来一团晒过的味道。"),
            L.Named("滚筒 洗衣机", "一只红袜子混在白衬衫里转。现在说什么都晚了。"),

            // ---------------------------------------------------------------- 神社和车站的
            L.Named("鸟居", "从底下往上数，数到一半就得重来。没有两个人数出来是一样的。"),
            L.Named("石灯笼", "灯笼的小窗里放着一颗松果，摆得很正。不知道是谁供的，也不知道供给谁。"),
            L.Named("石鲸 狛犬", "两头石鲸，一头张着嘴，一头闭着嘴。张嘴的那头，嘴里有个鸟窝。"),
            L.Named("铃绳 铃铛", "拉一下绳子，铃声要等一会儿才下来，好像先去上头问了一声。"),
            L.Named("神签", "绑在架子上的全是「凶」。「大吉」都让人带回家了。"),
            L.Named("竹林", "竹子碰着竹子，嗒，嗒。走进来几步，城里的声音就没有了。"),
            L.Named("瞭望 观景 望远镜", "要找自己家的屋顶，得先找到学校，再往左数三条街。数着数着，就看见海了。"),
            L.Named("朱桥", "栏杆刚刷过漆，牌子上是「未干」。扶手上已经有了一个手印，很完整。"),
            L.Named("风铃", "一排风铃，没有两只是一个调子。风小的时候，它们轮着来。"),
            L.Named("茶屋", "长凳上的红毡晒得褪了色。坐下来的人，没有一个是马上就走的。"),
            L.Named("社务所 御守", "御守按用途分格子：学业，交通，姻缘，信号。「信号」那一格，只剩两个了。"),
            L.Named("天线 基站", "塔身让藤蔓缠到了顶。路边的电线杆都有编号，它没有。"),
            L.Named("天线 基站", "塔尖那盏灯一明一灭，不快不慢。塔身上还是没有编号。", quest: "station_zero=done"),
            L.Named("镜原之镜", "整个广场都在里头，弯弯的，头朝下。走近了，我也在里头，头比脚先到。"),
            L.Named("售票机", "按得最多的那个键，字早就没了。大家都知道，那是哪一站。"),
            L.Named("候车", "长椅上隔一个坐一个。空出来的位置，都坐着包。"),
            L.Named("黄线 安全门", "黄线边上有两个浅浅的脚印，是站出来的。三十八年，天天站在同一个地方喊「好」。"),
            L.Named("摩天轮", "楼顶的摩天轮转一圈要六分钟。从底下看，像在很慢地招手。"),

            // ---------------------------------------------------------------- 店里和车里的
            L.Named("收银", "找零盘里总剩着一两枚，谁都说不是自己的。"),
            L.Named("镜", "镜子擦得很亮，灯也打得太好。走出这家店，就没有这么好的光了。", where: "boutique accessory"),
            L.Named("饭勺 展台", "玻璃罩子里供着两把勺子，一把木的，一把不锈钢的。灯打得像博物馆，标价牌倒是很实在。", where: "homeware"),
            L.Named("钟", "一墙的钟，三十只，全停在三点。指针上没有灰，有人天天擦。", where: "cafe"),
            L.Named("钟", "三十只钟，走不走都行。吧台边上那只小的，一直在走。", where: "cafe", quest: "stopped_clock=done"),
            L.Named("吧台", "台面上全是杯底的圆印，一圈套着一圈，擦了又有。"),
            L.Named("碗", "一摞一摞的面碗，全都底朝天扣着。碗底也擦得很亮，像是怕漏看了什么。", where: "ramen"),
            L.Named("伞", "桶里十一把伞，九把是透明的。拿错了不知道，知道了也不说。"),
            L.Named("床", "被子没叠，中间留着一个洞，跟早上爬出来的时候一模一样。", where: "player_home"),
            L.Named("阳台", "晾衣杆上夹着一只忘了收的袜子。吹了三天，已经很会飘了。"),
            L.Named("行李架", "架子上有一把伞，一盒点心，没有主人。整节车厢的人都看过它们一眼。"),
            L.Named("吊环 扶手", "一排吊环，一起往左，一起往右。握着它的人，也就跟着合群了。", where: "train_inside"),
            L.Named("车窗 车门", "楼一栋一栋往后退。退得快的是近的，海一直没怎么动。", where: "train_inside"),
            L.Named("车窗 车门", "天黑了，玻璃上看不见外头，只剩一排坐着的人。对面也坐着一排。", where: "train_inside", slots: "evening late_night"),

            // ---------------------------------------------------------------- 迷宫里的
            L.Named("叫号 取号", "「当前叫号：000000」。它跳了一下，还是「000000」。", where: "maze_cloud"),
            L.Named("窗口", "每个窗口都亮着「有什么可以帮您？」。椅子推得整整齐齐，没有人坐过的样子。", where: "maze_cloud"),
            L.Named("回复 瀑布", "「感谢您的反馈。」往下翻了一百多张，都是这一句。最底下那张只印到一半：「感谢您的」。", where: "maze_cloud"),
            L.Named("评价 五星 碑", "五颗星，五颗星，五颗星。背面刻着同一句：「若不满意，请说满意。」", where: "maze_cloud"),
            L.Named("裂缝", "裂缝里头是黑的。凑近了，听得见很小的一声「唉」，跟着又补了一句「没事」。", where: "maze_cloud"),
            L.Named("书堆", "书是掉下来的，可是每一本都合着，书签也都还在。", where: "maze_library"),
            L.Named("天球仪", "铜环转得很慢。刻在上头的不是星座，是一个一个没写完的开头。", where: "maze_library"),
            L.Named("卡片柜 目录", "三只抽屉：「想说」「想问」「算了」。「算了」那一只，塞得关不上。", where: "maze_library"),
            L.Named("树", "叶子是一页一页的纸。落下来一片，上面只有一个逗号。", where: "maze_library"),
            L.Named("信格 邮格", "每一格都有收件人。寄件人那一栏，全空着。", where: "maze_library"),
            L.Named("写字台", "灯亮着，墨水没干，椅子还是温的。写字的人好像刚刚改变了主意。", where: "maze_library"),
            L.Named("垃圾桶", "盖子一开一合，像在打哈欠。有东西从里头掉出来，在地上想了想，自己又爬了回去。", where: "maze_recycle"),
            L.Named("传送带", "传送带上的文件全叫「新建文档」。走到尽头，一个一个掉下去，到最后也没有改过名字。", where: "maze_recycle"),
            L.Named("404 气泡", "气泡里写着「404」。凑近了听，里头好像还有人在等它加载。", where: "maze_recycle"),
            L.Named("链", "链子断在第三环。断口的两头，都写着「点此查看」。", where: "maze_recycle"),
            L.Named("电视", "雪花点里有个人影，在敲玻璃。我敲回去，才发现是自己。", where: "maze_recycle"),
            L.Named("手机", "一墙的翻盖手机，有几部还亮着。没发出去的都是那几句：「睡了吗」「睡了吗」「那晚安」。", where: "maze_recycle"),
            L.Named("磁带 软盘", "软盘上的标签：「重要」「很重要」「真的别删」。都在这儿了。", where: "maze_recycle"),
            L.Named("主机 机柜", "风扇还在转。没有人告诉它，算式那头的人早就下班了。", where: "maze_recycle"),
            L.Named("数据线", "数据线缠成了一棵树。枝头什么口都有，就是没有两个对得上的。", where: "maze_recycle"),
            L.Named("压板 压缩", "压板悬在头顶，上面印着：「为您节省空间」。", where: "maze_recycle"),
        };
    }

    // 给一个地方挑一段：接在 OpenWorld.LookText 上。
    public static class Descriptions
    {
        static readonly LookNote[] All = WorldContent.LooksPlaces.Concat(WorldContent.LooksKinds).ToArray();

        // 哪里都没写到的是 null，由 OpenWorld 报出是哪个点。
        public static LookNote For(Spot spot)
        {
            var w = OpenWorld.Current;
            var quests = Quests.Of(w.Game);
            return Pick(OpenWorld.NameOf(spot), spot.Name, w.Time.Slot, w.Time.Weekend, w.Save.days, quests.Holds);
        }

        // 只要专门写给这个点的那一条，没写过是 null。
        public static LookNote Here(Spot spot)
        {
            var at = OpenWorld.NameOf(spot);
            return Array.Exists(WorldContent.LooksPlaces, n => n.Spot == at) ? For(spot) : null;
        }

        // 专门写给这里的先用，没有再按名字找，对上的词越长越准。一样合适的几条，一天换一条。
        public static LookNote Pick(string at, string name, string slot, bool weekend, int day, Func<string, bool> quest)
        {
            var area = at.Substring(0, at.IndexOf(':'));
            var fits = new List<LookNote>();
            var top = 0;
            foreach (var n in All)
            {
                if (!Has(n.Where, area) || !Has(n.Slots, slot) || !Has(n.Days, weekend ? "weekend" : "weekday") || n.Quest != "" && !quest(n.Quest)) continue;
                var close = n.Spot == at ? 1000 : Longest(n.Word, name) * 20;
                if (close == 0) continue;
                close += (n.Where != "" ? 10 : 0) + (n.Quest != "" ? 4 : 0) + (n.Days != "" ? 2 : 0) + (n.Slots != "" ? 1 : 0);
                if (close < top) continue;
                if (close > top) fits.Clear();
                top = close;
                fits.Add(n);
            }
            return fits.Count > 0 ? fits[day % fits.Count] : null;
        }

        static bool Has(string any, string id) => any == "" || Array.IndexOf(any.Split(' '), id) >= 0;

        static int Longest(string words, string name)
        {
            var most = 0;
            if (words != "" && !string.IsNullOrEmpty(name))
                foreach (var word in words.Split(' '))
                    if (word.Length > most && name.Contains(word)) most = word.Length;
            return most;
        }
    }
}
