namespace SystemPrompt.World
{
    // 路人短句（写手丙）。都是路过时听见的半句话：一句不超过二十二个字，不解释前因后果。
    // 带「｜」的是两个人一人一句，只放在 Doing = "chat" 的组里。孩子对大人说的话写成单句，免得两个孩子互相喊妈妈。
    // Who 空着，柜台后面当班的也会说，顾客的话要写明是谁说的。任务做完的传闻会一直说下去，别写「昨晚」。
    // 传闻一类写在最后面，按任务状态放；里面提到的事都在 story/1x-*.yarn 里发生过，改剧情时一起看。
    public static partial class WorldContent
    {
        public static readonly BarkSet[] Barks =
        {
            // ================================================================ 樱花道
            new BarkSet
            {
                Where = "sakura", Slots = "morning", Days = "weekday", Who = "student",
                Lines = new[]
                {
                    "跑起来跑起来，花放学再看。",
                    "我七点醒了一次，八点又醒了一次。",
                    "点名点到我，就说我在来的路上。",
                    "书包怎么这么轻，我作业呢？",
                    "从这儿到校门口三百一十步，昨天跑的。",
                },
            },
            new BarkSet
            {
                Where = "sakura", Slots = "morning", Days = "weekday", Who = "student", Doing = "chat",
                Lines = new[]
                {
                    "英语作业写了吗？｜你说的是哪一天的？",
                    "那根钟柱还停在三点。｜它一次都没迟到过。",
                    "你闻见没有，面包出炉了。｜我闻见的是迟到。",
                    "今天谁值日？｜一问「谁」，就是你。",
                },
            },
            new BarkSet
            {
                Where = "sakura", Slots = "morning", Days = "weekday", Who = "adult",
                Lines = new[]
                {
                    "四分钟以后有一班，跑还是不跑。",
                    "花瓣掉进咖啡里了，算了，喝了。",
                    "会提前半小时开，怎么没人通知早饭。",
                },
            },
            new BarkSet
            {
                Where = "sakura", Who = "elder",
                Lines = new[]
                {
                    "这棵栽下去的时候，还没我的拐杖高。",
                    "年年说明年不来了，年年又来了。",
                    "扫花瓣的，歇会儿吧，它不急着走。",
                    "从前这水渠里捞虾，现在只能捞花。",
                },
            },
            new BarkSet { Where = "sakura", Slots = "class lunchtime", Days = "weekday", Who = "adult", Lines = new[] { "趁学生还没放学，赶紧把长椅坐热。" } },
            new BarkSet { Where = "sakura", Slots = "lunchtime", Days = "weekday", Who = "adult", Lines = new[] { "午休还剩十一分钟，先发三分钟的呆。" } },
            new BarkSet { Where = "sakura", Slots = "class lunchtime after_school", Who = "adult", Lines = new[] { "快门声小一点，那只猫在睡。" } },
            new BarkSet
            {
                Where = "sakura", Slots = "morning class lunchtime", Days = "weekend", Who = "student adult",
                Lines = new[] { "起了个大早，长椅还是没抢到。", "今天谁都不赶，花落得也慢。", "帮我拍一张。不用拍花，拍我。" },
            },
            new BarkSet
            {
                Where = "sakura", Days = "weekend", Who = "student", Doing = "chat",
                Lines = new[] { "今天不上学，怎么还走这条路？｜腿自己走的。", "说好一起写作业的。｜这不是一起没写吗。" },
            },
            new BarkSet
            {
                Where = "sakura", Slots = "after_school", Who = "student",
                Lines = new[]
                {
                    "先买面包，再想为什么没考好。",
                    "文具店又进新笔了，我的作业配不上。",
                    "这条路今天走了四趟，一趟都没碰上。",
                    "借我五百，下周还，连上周那五百一起。",
                },
            },
            new BarkSet
            {
                Where = "sakura", Slots = "lunchtime after_school", Who = "student adult", Doing = "chat",
                Lines = new[]
                {
                    "你是拍花还是拍自己？｜花帮我挡一下脸。",
                    "去三点咖啡坐坐？｜一屋子停着的钟，我紧张。",
                    "她跟我说「再说吧」。｜「再说」就是还会说，好事。",
                    "橱窗那张照片里是你吧？｜后脑勺是我。",
                },
            },
            new BarkSet
            {
                Where = "sakura", Slots = "lunchtime after_school", Who = "student", Doing = "chat",
                Lines = new[] { "一节数学课能掉多少片？｜四百零七，我数了。", "AI 也会花粉过敏吗？｜会长说不会，鼻子是红的。" },
            },
            new BarkSet
            {
                Where = "sakura", Who = "child",
                Lines = new[]
                {
                    "我抓到一片！它自己掉我手里的！",
                    "秋千是我先看见的！",
                    "再玩五分钟，昨天那五分钟我没用完！",
                    "妈妈，花掉光了，它还回得来吗？",
                },
            },
            new BarkSet
            {
                Where = "sakura", Slots = "evening", Who = "adult student",
                Lines = new[] { "路灯一亮，花像还没加载完。", "他说他在路上了，也不说是哪条路。", "补习班出来天都黑了，花还开着。" },
            },
            new BarkSet
            {
                Where = "sakura", Slots = "evening", Doing = "chat",
                Lines = new[] { "你今天走得好慢。｜灯好看。", "明天还走这条路吗？｜绕远。走。", "谁在荡秋千？｜没人，它自己再晃一会儿。" },
            },
            new BarkSet
            {
                Where = "sakura", Slots = "late_night", Who = "student adult",
                Lines = new[] { "再走一圈就回家，这是第四圈。", "花瓣落在耳机上，居然听见了。", "公用电话刚才响了一声，没人接。" },
            },
            new BarkSet
            {
                Where = "sakura", Who = "student adult elder", Doing = "phone",
                Lines = new[] { "我到了。好吧，我刚出门。", "喂？听不清，我这边花有点吵。", "不用来接，真不用。……你到哪儿了？" },
            },
            new BarkSet { Where = "sakura", Who = "staff", Lines = new[] { "扫完这头，那头又落满了。", "送人的话，我给您多绕一圈丝带。" } },
            new BarkSet { Where = "sakura", Slots = "after_school evening", Who = "staff", Lines = new[] { "今天的花都想早点回家，便宜拿走吧。" } },
            new BarkSet { Where = "sakura", Who = "student adult elder", Doing = "queue", Lines = new[] { "可颂还剩几个？前面那位拿了几个？", "排队这工夫，够我自己发一盆面了。" } },
            new BarkSet { Where = "sakura", Who = "student adult elder", Doing = "sit", Lines = new[] { "野餐垫带了，饭忘了。", "坐五分钟就走。长椅，你监督我。" } },

            // ================================================================ 教学区
            new BarkSet
            {
                Where = "campus_main", Slots = "morning", Days = "weekday", Who = "student",
                Lines = new[]
                {
                    "还有两分钟，校门会等我的，它人最好了。",
                    "会长怎么知道我叫什么？我上周才来。",
                    "今天鞋带系好了，看她还说什么。",
                },
            },
            new BarkSet
            {
                Where = "campus_main", Slots = "morning", Days = "weekday", Who = "student", Doing = "chat",
                Lines = new[]
                {
                    "昨晚钟楼是不是多敲了一下？｜别数，数了睡不着。",
                    "你怎么喘成这样？｜追校车，追到学校了。",
                    "AI 同学也要签到吗？｜要，字还比你好看。",
                    "我的早饭呢？｜刚才在你书包里，现在不在了。",
                },
            },
            new BarkSet
            {
                Where = "campus_main", Slots = "class", Days = "weekday", Who = "student",
                Lines = new[] { "我去保健室。保健室是往左还是往右？", "老师让我出来醒一醒，醒了，再站会儿。", "走廊的砖我数过了，一共两百一十四块。" },
            },
            new BarkSet
            {
                Where = "campus_main", Slots = "lunchtime", Days = "weekday", Who = "student",
                Lines = new[] { "占座占座！同学对不起，占错桌了。", "饭团掉地上了，三秒之内，三秒之内。", "今天要是有炸鸡，我就原谅这个星期。" },
            },
            new BarkSet
            {
                Where = "campus_main", Slots = "lunchtime", Days = "weekday", Who = "student", Doing = "chat",
                Lines = new[]
                {
                    "你看天台，有条尾巴。｜旗子吧。……旗子会甩？",
                    "她吃到第几碗了？｜别数，数了她会看你。",
                    "下午第一节是什么？｜是我睡觉的时间。",
                    "你说 AI 会做梦吗？｜我问过会长，她想了两秒。",
                },
            },
            new BarkSet
            {
                Where = "campus_main", Slots = "after_school", Days = "weekday", Who = "student",
                Lines = new[] { "值日表上怎么又是我，它是不是认识我。", "谁都别留我，我今天准时走。没人留啊？", "带了伞，没下雨。明天肯定下。" },
            },
            new BarkSet
            {
                Where = "campus_main", Slots = "after_school", Days = "weekday", Who = "student", Doing = "chat",
                Lines = new[]
                {
                    "社团选了吗？｜怪谈研究会追了我两层楼。",
                    "那排窗户谁关的？｜会长，一扇一扇关的。",
                    "我书里多了张便签。｜留着，那是 Claude 的字。",
                    "校刊又登会长的步数了。｜今天两万零三百。",
                    "转学生怎么叫「鱼片」？｜别问，一问就饿。",
                    "她真是 AI？｜刚才借我橡皮，忘了要回去。",
                    "电脑部说他们能修好钟楼。｜就是他们弄坏的吧？",
                },
            },
            new BarkSet
            {
                Where = "campus_main", Slots = "evening", Who = "student",
                Lines = new[] { "我就回来拿本子，拿了就走，真的。", "学生会那间还亮着灯，又是她。" },
            },
            new BarkSet
            {
                Where = "campus_main", Slots = "evening", Who = "student", Doing = "chat",
                Lines = new[] { "小温室晚上真的有人唱歌？｜十一点以后。我没去过。", "刚才敲了几下？｜你数的，别问我。" },
            },
            new BarkSet { Where = "campus_main", Slots = "morning", Days = "weekday", Who = "staff", Lines = new[] { "跑什么跑，门又不会……哎，今天真关了。" } },
            new BarkSet { Where = "campus_main", Who = "staff", Lines = new[] { "走路看路，别看手机。地图也不行。", "这块玻璃我擦过了，手印是谁的？" } },
            new BarkSet
            {
                Where = "campus_main", Who = "staff", Doing = "chat",
                Lines = new[] { "水箱边上又有饭粒。｜扫了。明天还有。", "学生会那层几点锁？｜得看她走不走。", "今年的花是不是落得早？｜年年都这么觉得。" },
            },
            new BarkSet
            {
                Where = "campus_main", Slots = "evening", Who = "staff",
                Lines = new[] { "还有人没有？没人我锁门了啊。", "每间都锁了，三遍了，再看一遍。", "水箱那边有人。……算了，让她坐会儿。" },
            },
            new BarkSet { Where = "campus_main", Who = "student", Doing = "phone", Lines = new[] { "妈，我在图书馆。旁边是食堂，旁边。", "我看见你了，你别招手，招反了。" } },
            new BarkSet { Where = "campus_main", Who = "student", Doing = "queue", Lines = new[] { "热的还是冰的？我站了三分钟了。", "前面那位在跟售货机商量。" } },
            new BarkSet { Where = "campus_main", Days = "weekend", Who = "student", Lines = new[] { "周末来学校的，就我和那只猫。", "空教室借我睡一觉，回家睡不着。" } },

            // ================================================================ 运动区
            new BarkSet
            {
                Where = "campus_sports", Slots = "morning", Who = "student",
                Lines = new[] { "晨跑第一天。明天算不算第二天？", "有雾，看不见球。看见了，在脸上。" },
            },
            new BarkSet
            {
                Where = "campus_sports", Slots = "lunchtime", Days = "weekday", Who = "student",
                Lines = new[] { "吃饱了就跑，跑完又饿了，白吃。", "食堂排到门外了，今天有炸鸡。" },
            },
            new BarkSet
            {
                Where = "campus_sports", Slots = "after_school", Who = "student",
                Lines = new[]
                {
                    "防守！防守！那是咱们自己人！",
                    "再进一个就走，这话我说九遍了。",
                    "水！谁的水？谁的都行！",
                    "跑到第六圈，我和影子并列第一。",
                    "裁判说出界，裁判是他弟弟。",
                },
            },
            new BarkSet
            {
                Where = "campus_sports", Who = "student", Doing = "chat",
                Lines = new[]
                {
                    "泳池里那只鸭子在巡逻。｜嘘，它叫教导主任。",
                    "菜地的黄瓜是谁的？｜谁浇水就是谁的。",
                    "球又卡在灯架上了。｜上面有三年的球呢。",
                    "你们队缺人吗？｜缺守门员，缺两年了。",
                    "轻音部今天在一个调上？｜碰巧。",
                    "天文部就一个人？｜她说天上人多。",
                    "电脑部的灯又亮了一夜。｜loss 没降，人不许走。",
                    "看台上有人弹吉他。｜你听错了，是他肚子叫。",
                },
            },
            new BarkSet { Where = "campus_sports", Who = "staff", Lines = new[] { "拉伸！不拉伸明天下不了楼！", "跑完别坐下！走两步！说的就是你！" } },
            new BarkSet
            {
                Where = "campus_sports", Slots = "evening", Who = "student",
                Lines = new[] { "球场关灯了，谁的手机照一下。", "看台的风真好，好到不想写作业。", "夜跑的都戴耳机，谁也不认识谁。", "泳池里刚才是不是嘎了一声？" },
            },
            new BarkSet { Where = "campus_sports", Who = "student", Doing = "phone", Lines = new[] { "在跑步呢，你听我喘。嗯，刚开始跑。" } },
            new BarkSet { Where = "campus_sports", Days = "weekend", Who = "student", Lines = new[] { "比赛几点？九点？现在几点？", "周末的操场，球比人多。" } },

            // ================================================================ 站前商店街
            new BarkSet
            {
                Where = "shopping", Slots = "morning", Who = "student adult elder",
                Lines = new[] { "卷帘门都没开，广告先醒了。", "昨天是促销最后一天，今天也是。", "早点来，店家还没睡醒，好讲价。" },
            },
            new BarkSet { Where = "shopping", Slots = "lunchtime", Days = "weekday", Who = "adult", Lines = new[] { "午饭十分钟，排队占了九分钟。" } },
            new BarkSet { Where = "shopping", Slots = "class lunchtime after_school", Who = "adult", Lines = new[] { "买锅送铲，我家已经有四把铲了。" } },
            new BarkSet
            {
                Where = "shopping", Slots = "after_school", Who = "student",
                Lines = new[]
                {
                    "说好只逛不买，这袋是它自己跟来的。",
                    "新手机壳，配我这台开不了机的手机。",
                    "再扭一次，是手说的，不是我说的。",
                    "那台机器吞了我六百，我认得它。",
                    "巷口那只猫今天理我了！理了一下！",
                },
            },
            new BarkSet
            {
                Where = "shopping", Slots = "class lunchtime after_school evening", Who = "student adult elder", Doing = "chat",
                Lines = new[]
                {
                    "奶茶几分糖？｜你先别问，让我骗自己一会儿。",
                    "巷口那只猫认识我。｜它认识的是火腿肠。",
                    "第二件半价。｜那第一件你买，第二件我买。",
                    "大屏又在放「幻觉险」。｜说错包赔，价格先念错了。",
                    "这件好看吗？｜你上次买的那件，也叫这件。",
                    "你买了什么？｜不知道，打折的。",
                },
            },
            new BarkSet
            {
                Where = "shopping", Who = "child",
                Lines = new[] { "我不买！我就用手看看！", "我的币掉进机器底下了！", "它说「再来一次」，它让我再来一次的！" },
            },
            new BarkSet
            {
                Where = "shopping", Who = "elder",
                Lines = new[] { "锅底要厚，人也是。我说锅呢。", "这条街从前卖鱼，猫都还记得。" },
            },
            new BarkSet
            {
                Where = "shopping", Slots = "evening", Who = "adult",
                Lines = new[] { "路过路过，怎么就进来了。", "给孩子买的书，我先看完了。", "上一本还没拆封，你又来了。" },
            },
            new BarkSet
            {
                Where = "shopping", Slots = "evening", Who = "student adult", Doing = "chat",
                Lines = new[] { "先吃饭还是先逛？｜先逛。吃饱了就只想回家。", "小舞台今晚唱什么？｜「喂，喂」，唱半小时了。" },
            },
            new BarkSet
            {
                Where = "shopping", Slots = "late_night", Who = "student adult",
                Lines = new[] { "整条街就便利店亮着，那就饿吧。", "灯箱嗡嗡响，像在打呼噜。", "自动门自己开了。谢谢，我不进去。" },
            },
            new BarkSet { Where = "shopping", Slots = "late_night", Doing = "chat", Lines = new[] { "卷帘门上写着「明天见」。｜那就明天见。" } },
            new BarkSet
            {
                Where = "shopping", Slots = "class lunchtime after_school evening", Who = "staff",
                Lines = new[] { "看看不要钱！买才要钱！", "今天第十四个问厕所在哪儿的了。", "新品新品！昨天刚到的新品！" },
            },
            new BarkSet { Where = "shopping", Who = "student adult elder", Doing = "phone", Lines = new[] { "牌坊底下见。哪个？就一个牌坊。", "要几号电池？你翻过来看一眼。" } },
            new BarkSet { Where = "shopping", Who = "student adult elder", Doing = "queue", Lines = new[] { "前面六个人，六个人都在改糖。", "不急，我正好想想要不要戒。" } },
            new BarkSet { Where = "shopping", Slots = "class lunchtime after_school evening", Days = "weekend", Doing = "chat", Lines = new[] { "周末怎么这么多人。｜他们也在问这句。" } },

            // ================================================================ 镜原站
            new BarkSet
            {
                Where = "station", Slots = "morning", Days = "weekday", Who = "adult",
                Lines = new[]
                {
                    "挤上去就赢了，赢什么再说。",
                    "四号门上车，下来正对楼梯，我研究过。",
                    "闸机比我清醒，它还会说早。",
                    "那位站员指着我说「好」，我哪儿好？",
                },
            },
            new BarkSet { Where = "station", Slots = "morning", Days = "weekday", Who = "student", Lines = new[] { "坐过站了。环线嘛，再坐一圈就到。", "单词背到第三站，回程再忘。" } },
            new BarkSet { Where = "station", Who = "elder", Lines = new[] { "我不赶车，我就来看看车。", "退休头一天，我还是六点五十到的站。" } },
            new BarkSet
            {
                Where = "station", Slots = "class lunchtime after_school", Who = "adult",
                Lines = new[] { "这面大镜子，怎么拍都有别人。", "导览图上「您在此处」，此处是哪儿？" },
            },
            new BarkSet
            {
                Where = "station", Who = "student adult elder", Doing = "chat",
                Lines = new[]
                {
                    "在镜子那儿集合。｜哪边？它两边都照得见。",
                    "坐几站？｜坐到说完为止。",
                    "你家方向反了吧？｜环线哪有反的。",
                    "这喷泉能许愿吗？｜你看水底，都是交过钱的。",
                },
            },
            new BarkSet { Where = "station", Who = "child", Lines = new[] { "它叫了！它刚才在叫我！", "妈妈，车晚上睡哪儿？", "我要坐能看见司机的那个位子！" } },
            new BarkSet
            {
                Where = "station", Slots = "evening", Who = "adult",
                Lines = new[] { "礼物买好了，话还没想好。", "今天这张脸，闸机差点没认出来。" },
            },
            new BarkSet
            {
                Where = "station", Slots = "evening", Who = "student adult", Doing = "chat",
                Lines = new[] { "到家说一声。｜你每次都先睡着。", "你先走。｜你先走，我看着你走。", "加班费够打车吗？｜够打到下个路口。" },
            },
            new BarkSet
            {
                Where = "station", Slots = "late_night", Who = "student adult",
                Lines = new[] { "末班车上就我，和一个睡着的人。", "三点停运五分钟，三点谁坐车啊。", "师傅，去……您等我想想。" },
            },
            new BarkSet { Where = "station", Who = "staff", Lines = new[] { "黄线后面，后面，是您的后面。", "末班车后头还有一趟，是洗车的。" } },
            new BarkSet { Where = "station", Who = "student adult elder", Doing = "phone", Lines = new[] { "哪个出口？每个出口都写着出口。", "我在镜子这儿。你也在镜子这儿？" } },
            new BarkSet { Where = "station", Who = "student adult elder", Doing = "queue", Lines = new[] { "别催，它在跟我讲道理。", "前面那位在跟售票机道谢。" } },

            // ================================================================ 老街夜市
            new BarkSet
            {
                Where = "oldtown", Slots = "morning class lunchtime", Who = "student adult elder child",
                Lines = new[] { "白天的夜市，就是一排睡着的桌子。", "从修表铺门口一过，脚步都跟着滴答。" },
            },
            new BarkSet { Where = "oldtown", Doing = "chat", Lines = new[] { "土地庙那只猫又胖了。｜供品少了，它多了。", "这条巷子通哪儿？｜通刚才那条巷子。" } },
            new BarkSet { Where = "oldtown", Slots = "after_school", Who = "staff", Lines = new[] { "炭先点上，人一会儿就来了。", "摊子还没支好呢，他就坐下了。" } },
            new BarkSet
            {
                Where = "oldtown", Slots = "evening", Who = "adult",
                Lines = new[]
                {
                    "老板，多放葱！那是香菜。",
                    "一串盐的一串酱的，谁都不得罪。",
                    "站着吃的，就是比坐着吃的香。",
                    "我就闻闻，闻完就走。……再闻闻。",
                    "减肥减了三天，今晚一顿还回去。",
                },
            },
            new BarkSet { Where = "oldtown", Slots = "evening", Who = "student", Lines = new[] { "还剩四百，够听一声糖壳响。", "说好只吃一样，一样一份。" } },
            new BarkSet
            {
                Where = "oldtown", Slots = "evening late_night", Doing = "chat",
                Lines = new[]
                {
                    "甜豆花还是咸豆花？｜先说好，说完还是朋友。",
                    "那个占卜的准不准？｜她说我今天出过门。",
                    "金鱼捞到了吗？｜老板送我一条，求我别捞了。",
                    "套圈套中什么了？｜老板的鞋。",
                    "那张显卡还转吗？｜三个风扇转两个，算转。",
                    "拉面排到哪儿了？｜排到能闻见汤了。",
                    "你脸上有糖。｜先别管，前面还有三家。",
                },
            },
            new BarkSet
            {
                Where = "oldtown", Slots = "evening", Who = "child",
                Lines = new[] { "戴上面具妈妈就认不出我！妈妈你看！", "木鱼花在动！它是活的！", "我就吃一口。我这一口比较大。" },
            },
            new BarkSet { Where = "oldtown", Who = "elder", Lines = new[] { "这座桥比我岁数大，站得比我直。", "灯笼换成电的了，蛾子都不来了。" } },
            new BarkSet { Where = "oldtown", Slots = "evening late_night", Who = "staff", Lines = new[] { "刚出锅的！不烫不要钱！", "趁热！凉了我可不认！", "找您三百，别又换成糖了。" } },
            new BarkSet { Where = "oldtown", Slots = "late_night", Days = "weekday", Who = "adult", Lines = new[] { "明天还上班呢。……再来一串。" } },
            new BarkSet { Where = "oldtown", Slots = "late_night", Who = "adult", Lines = new[] { "第三摊了。我说的是第三个摊子。" } },
            new BarkSet { Where = "oldtown", Slots = "late_night", Who = "staff", Lines = new[] { "收摊收摊！剩两串，谁要？", "炭还红着，我先困了。" } },
            new BarkSet { Where = "oldtown", Slots = "late_night", Doing = "chat", Lines = new[] { "灯笼怎么还不关？｜关了你就真得回家了。" } },
            new BarkSet { Where = "oldtown", Slots = "after_school evening late_night", Who = "student adult elder", Doing = "phone", Lines = new[] { "你闻得到吗？哦，电话闻不到。" } },
            new BarkSet { Where = "oldtown", Who = "student adult elder", Doing = "queue", Lines = new[] { "快了，前面那桌在喝汤了。", "他们家的凳子会记仇，别抢。" } },
            new BarkSet { Where = "oldtown", Slots = "evening late_night", Who = "student adult elder", Doing = "sit", Lines = new[] { "坐下就别起来，后头有人盯这张凳子半天了。" } },

            // ================================================================ 汐见住宅区
            new BarkSet
            {
                Where = "residential", Slots = "morning", Who = "adult student",
                Lines = new[] { "今天收瓶子还是收纸？先都拎着。", "坡这么长，学校怎么不建在我家楼下。", "不知道谁家的闹钟，把整栋楼都叫醒了。" },
            },
            new BarkSet
            {
                Where = "residential", Slots = "morning class lunchtime", Who = "elder",
                Lines = new[]
                {
                    "房东阿姨起得比鸡早，扫得比风快。",
                    "三楼新搬来那孩子，灯亮到后半夜。",
                    "被子晒三个钟头，晚上一股太阳味。",
                    "一，二，三……这只刚才数过没有？",
                },
            },
            new BarkSet { Where = "residential", Who = "elder", Lines = new[] { "告示栏又贴了什么，字这么小。", "坡没变，是我的膝盖变了。" } },
            new BarkSet
            {
                Where = "residential", Slots = "after_school", Who = "child",
                Lines = new[] { "滑梯是本部！口令！", "你踩着我影子了，换你抓！", "我妈说五点回家，五点是几点？" },
            },
            new BarkSet
            {
                Where = "residential", Slots = "after_school", Who = "child", Doing = "chat",
                Lines = new[] { "秋千借我坐一下。｜等我飞完这一圈。", "你的汽水中奖了没？｜中了「谢谢」。" },
            },
            new BarkSet { Where = "residential", Slots = "after_school", Who = "student", Lines = new[] { "坡顶看得见整座城，就是看不见我家。", "先不回家，回家就得说考了多少。" } },
            new BarkSet
            {
                Where = "residential", Slots = "evening", Who = "student adult",
                Lines = new[] { "谁家炒辣椒，我在三楼打喷嚏。", "电饭煲说还有八分钟，我能等八分钟。", "家里灯亮着。哦，是我早上忘了关。" },
            },
            new BarkSet
            {
                Where = "residential", Who = "student adult elder", Doing = "chat",
                Lines = new[]
                {
                    "你家昨天做咖喱了吧？｜整栋楼都知道了。",
                    "今天倒垃圾了吗？｜倒了，倒错日子了。",
                    "晚饭吃什么？｜你先猜冰箱里有什么。",
                },
            },
            new BarkSet
            {
                Where = "residential", Slots = "late_night", Who = "student adult",
                Lines = new[] { "楼上又没睡。我也没睡，没资格说。", "钥匙，钥匙……在门上。", "洗衣房还亮着，有人在等最后一分钟。" },
            },
            new BarkSet { Where = "residential", Slots = "late_night", Doing = "chat", Lines = new[] { "轻点，楼下睡了。｜楼下刚给我点了个赞。" } },
            new BarkSet { Where = "residential", Who = "staff", Lines = new[] { "三楼，没电梯，汤一滴没洒。", "地址写「有猫的那家」，家家都有猫。", "快递写着「放门口」，哪个门口？" } },
            new BarkSet { Where = "residential", Who = "student adult", Doing = "phone", Lines = new[] { "没什么事。妈，真的没什么事。", "我在楼下了，你往下看。不是这扇窗。" } },

            // ================================================================ 潜川河堤公园
            new BarkSet { Where = "riverside", Slots = "morning", Who = "student adult elder", Lines = new[] { "跑步第三天，今天改成走路。", "雾散了再走，桥还没出来呢。" } },
            new BarkSet
            {
                Where = "riverside", Who = "elder",
                Lines = new[]
                {
                    "先支杆子，再支凳子，再支耳朵。",
                    "水比昨天清。昨天我也这么说。",
                    "钓上来一只鞋，左脚的，等右脚呢。",
                    "跑一段，歇三段。加起来也是四段。",
                    "我就占一张长椅，最里边那张。",
                },
            },
            new BarkSet { Where = "riverside", Slots = "class lunchtime", Days = "weekday", Who = "adult", Lines = new[] { "请了半天假，专门来看水。" } },
            new BarkSet { Where = "riverside", Slots = "lunchtime", Who = "student adult", Lines = new[] { "便当配河风，吃一口，飞一片海苔。" } },
            new BarkSet
            {
                Where = "riverside", Slots = "after_school", Who = "student",
                Lines = new[] { "书包先躺平，我随后就到。", "夕阳就三分钟，作业还有三张。", "铜牌上写「迷路的包」，包怎么迷路？" },
            },
            new BarkSet
            {
                Where = "riverside", Doing = "chat",
                Lines = new[]
                {
                    "上鱼了没有？｜鱼今天也休息。",
                    "五个水漂！你看见了吗！｜四个半。",
                    "你看那朵云。｜像你的卷子，一片白。",
                    "别看脚！看前面！｜你别松手！你松了没有？！",
                    "不说话也行。｜嗯。",
                },
            },
            new BarkSet { Where = "riverside", Who = "child", Lines = new[] { "风筝飞起来了！线呢？线呢？", "爸爸睡着了，我给他盖了一片叶子。" } },
            new BarkSet
            {
                Where = "riverside", Slots = "evening", Who = "student adult",
                Lines = new[]
                {
                    "河对面的灯，数到三十就数乱了。",
                    "耳机没电了，这才听见水声。",
                    "灯塔亮一下，我走三步。",
                    "天都黑了还钓鱼，他在等我先走吧。",
                    "桥洞底下唱歌，回声会替我补完。",
                    "吹完这阵风就回去。这阵是哪阵？",
                },
            },
            new BarkSet { Where = "riverside", Who = "staff", Lines = new[] { "今天的豆子有脾气，多等三十秒。", "热的拿好，风大，先喝一口再走。" } },
            new BarkSet { Where = "riverside", Who = "student adult elder", Doing = "phone", Lines = new[] { "没干什么，在河边。对，就是看看。" } },
            new BarkSet { Where = "riverside", Slots = "evening", Who = "student adult", Doing = "phone", Lines = new[] { "我看得见你那边的灯，你开关一下。" } },
            new BarkSet { Where = "riverside", Who = "student adult elder", Doing = "lean", Lines = new[] { "栏杆靠热了，先别换人。" } },
            new BarkSet { Where = "riverside", Days = "weekend", Doing = "chat", Lines = new[] { "说好野餐，怎么只带了薯片？｜薯片也是餐。" } },

            // ================================================================ 镜原神社
            new BarkSet { Where = "shrine", Who = "elder", Lines = new[] { "四十九，五十，这台阶年年在长。", "跟神明说声早。祂不回，我知道祂听见了。", "锦鲤比我上回来，又胖了一圈。" } },
            new BarkSet
            {
                Where = "shrine", Slots = "class lunchtime after_school", Who = "adult",
                Lines = new[] { "问问要不要换工作。末吉。……那先不换。", "石鲸背上是干的，嘴边怎么是湿的？" },
            },
            new BarkSet
            {
                Where = "shrine", Who = "student",
                Lines = new[] { "求了学业又求早睡，会不会打架？", "愿望太长，写到牌子背面去了。", "摇铃要摇几下？我摇了，没数。" },
            },
            new BarkSet
            {
                Where = "shrine", Who = "student adult elder child", Doing = "chat",
                Lines = new[]
                {
                    "你许了什么？｜说出来就不灵了。想吃烤肉。",
                    "她在我绘马上盖了「已读」。｜好歹有人读了。",
                    "末吉算好算坏？｜算还没想好。",
                    "投五百，许三个？｜神明不找零。",
                },
            },
            new BarkSet { Where = "shrine", Who = "child", Lines = new[] { "它张嘴了！鱼张嘴了！", "大鲸鱼，你的水呢？" } },
            new BarkSet
            {
                Where = "shrine", Slots = "evening", Who = "student adult elder",
                Lines = new[] { "风铃响了一声，没有风。走吧走吧。", "下山比上山快，腿说的。", "后山那间小房子，以前有吗？", "拜殿的灯一直留着，给谁留的？" },
            },
            new BarkSet { Where = "shrine", Slots = "evening", Who = "student adult", Doing = "chat", Lines = new[] { "你怕黑吗？｜我怕你说完就不说话了。" } },
            new BarkSet { Where = "shrine", Who = "staff", Lines = new[] { "绘马又挂满了，笔又少了两支。", "防掉线的御守，只剩三个了。" } },
            new BarkSet { Where = "shrine", Who = "student adult elder", Doing = "phone", Lines = new[] { "在求签呢，别打断神明。" } },
            new BarkSet { Where = "shrine", Days = "weekend", Who = "student adult child", Doing = "chat", Lines = new[] { "爬上来了，然后呢？｜然后爬下去。" } },

            // ================================================================ 室内
            new BarkSet
            {
                Where = "canteen", Who = "student",
                Lines = new[] { "桂姨今天多给了一块肉，我不敢出声。", "三两五。别问，在长身体。", "看一眼墙上那句话，剩饭都不敢剩。" },
            },
            new BarkSet
            {
                Where = "canteen", Who = "student", Doing = "chat",
                Lines = new[]
                {
                    "那个碗怎么这么大？｜DeepSeek 的，别坐那儿。",
                    "备餐屏又算错了？｜没错，是有人吃五碗。",
                    "你怎么吃这么快？｜慢了就没有第二碗了。",
                },
            },
            new BarkSet { Where = "canteen", Slots = "lunchtime", Who = "student", Doing = "queue", Lines = new[] { "排到我的时候，炸鸡一定没了。", "前面的快点，米饭看着我们呢。" } },
            new BarkSet { Where = "canteen", Slots = "lunchtime", Who = "staff", Lines = new[] { "下一位！几两？「随便」不卖。", "我手没抖，是勺子自己抖的。" } },
            new BarkSet
            {
                Where = "library", Who = "student",
                Lines = new[] { "全馆翻书最响的那个人，是我。", "柏老师说了句话，没听见，我懂了。", "借了七本，看了一页，还是前言。" },
            },
            new BarkSet { Where = "library", Who = "student", Doing = "chat", Lines = new[] { "你带笔了吗？｜嘘。……带了。", "看到第几页了？｜你一问，我又得从头看。" } },
            new BarkSet { Where = "classroom_2c", Who = "student", Lines = new[] { "「调试中」那张桌子，今天也空着。", "黑板擦呢？谁又拿去当枕头了。", "粉笔短得都捏不住了，他还在写。" } },
            new BarkSet
            {
                Where = "classroom_2c", Who = "student", Doing = "chat",
                Lines = new[] { "下节什么课？｜你先告诉我上节是什么课。", "后排有人睡着了。｜头顶上还转着圈呢。", "作业借我看一眼。｜看吧，我也没写。" },
            },
            new BarkSet { Where = "corridor_2f", Who = "student", Lines = new[] { "走廊不许跑。会长在看，走，走。", "饮水机前面五个人，没一个在喝水。", "公告栏天天路过，今天才看见字。" } },
            new BarkSet
            {
                Where = "corridor_2f", Who = "student", Doing = "chat",
                Lines = new[] { "提示词委员是干什么的？｜帮老师把问题问清楚。", "你怎么站这儿？｜罚站。自愿的，里面太热。" },
            },
            new BarkSet { Where = "council", Who = "student", Lines = new[] { "第七项改到明天，明天那项改到今天。", "印章呢？谁盖完没放回去？" } },
            new BarkSet { Where = "council", Who = "student", Doing = "chat", Lines = new[] { "会长吃午饭了吗？｜她说吃了，没说是哪天。", "白板上那条写了三个月了。｜「第三，休息」那条？" } },
            new BarkSet { Where = "gym", Who = "student", Lines = new[] { "看球！……我是说，躲球！", "跳箱我可以，是跳箱觉得我不行。" } },
            new BarkSet { Where = "gym", Who = "student", Doing = "chat", Lines = new[] { "横幅上写「第一期」。｜那第二期是谁？", "你投了几个？｜三十个。你别问进了几个。" } },
            new BarkSet { Where = "club_music", Who = "student", Lines = new[] { "再来一遍，从「喂喂」开始。", "谱子在谁那儿？……在谁屁股底下？" } },
            new BarkSet { Where = "club_music", Who = "student", Doing = "chat", Lines = new[] { "副歌谁唱？｜谁声音小谁唱，练胆子。", "刚才那个音准吗？｜准，就是不对。" } },
            new BarkSet { Where = "club_ai", Who = "student", Lines = new[] { "loss 没降，泡面降了三箱。", "别碰那台风扇，它一停我们都得停。" } },
            new BarkSet { Where = "club_ai", Who = "student", Doing = "chat", Lines = new[] { "训练到哪儿了？｜训练到我该回家了。", "它怎么不动了？｜别催，它在想。" } },
            new BarkSet { Where = "infirmary", Who = "student", Lines = new[] { "我真的头疼。看见床，好一点了。", "体温 36.5，陆老师让我回去上课。" } },
            new BarkSet { Where = "infirmary", Who = "student", Doing = "chat", Lines = new[] { "你哪儿不舒服？｜困。她说这也算。" } },
            new BarkSet
            {
                Where = "conbini", Who = "student adult elder",
                Lines = new[] { "饭团就剩梅子的了。梅子也挺好。", "加热，都加热。……沙拉不用。", "冰柜前面想了五分钟，脸先冻僵了。" },
            },
            new BarkSet
            {
                Where = "conbini", Who = "student adult", Doing = "chat",
                Lines = new[] { "「仅限缓存命中」是什么意思？｜你昨天也买过，就半价。", "她问我要不要加热。｜你买的是瓶水。" },
            },
            new BarkSet { Where = "conbini", Slots = "late_night", Who = "student adult", Lines = new[] { "就等三点这碗半价的关东煮。", "本来想买什么来着。……先站会儿。" } },
            new BarkSet { Where = "bookshop", Who = "student adult elder", Lines = new[] { "买一本看一本，床头还有十一本。", "书皮上写「一口气读完」，我换气呢。" } },
            new BarkSet { Where = "bookshop", Slots = "after_school evening", Who = "student adult elder", Lines = new[] { "站着看不要钱，我站一下午了。" } },
            new BarkSet { Where = "bookshop", Who = "student adult", Doing = "chat", Lines = new[] { "你哭了？｜书里灰大。", "结局怎么样？｜嘘，老板在听。" } },
            new BarkSet
            {
                Where = "phone_shop", Who = "student adult elder",
                Lines = new[] { "它是自己关机的。……我也想。", "相册满了，一张都舍不得删。", "师傅说没坏，是没电。我白哭了。" },
            },
            new BarkSet { Where = "phone_shop", Who = "student adult", Doing = "chat", Lines = new[] { "你手机哪儿坏了？｜对方不回。", "修好要几天？｜师傅说，先重启一下。" } },
            new BarkSet
            {
                Where = "homeware", Who = "student adult elder",
                Lines = new[] { "电饭煲有二十种模式，我就会一种。", "老板娘让我敲敲看，敲了，没听懂。", "我就买个杯子，怎么拎了两袋。" },
            },
            new BarkSet { Where = "homeware", Who = "student adult elder", Doing = "chat", Lines = new[] { "你不是来买碗的吗？｜这口锅的声音好听。" } },
            new BarkSet
            {
                Where = "accessory", Who = "student adult",
                Lines = new[] { "送人的。……我自己也是人。", "再看一圈，就一圈，这圈刚开始。", "戴上好看。看一眼价签，摘下来也好看。" },
            },
            new BarkSet
            {
                Where = "accessory", Who = "student adult", Doing = "chat",
                Lines = new[] { "这个显脸小。｜耳环怎么显脸小？", "那面墙上怎么全是单只的？｜另一只还没回来。" },
            },
            new BarkSet
            {
                Where = "boutique", Who = "student adult",
                Lines = new[] { "试衣间的灯会骗人，再照照外面的。", "它挂在那儿的时候，明明不是这样的。", "店员说这件在等我，它等得挺贵的。" },
            },
            new BarkSet { Where = "boutique", Who = "student adult", Doing = "chat", Lines = new[] { "这两件有区别吗？｜有，一件是我想要的。", "怎么四月就卖泳衣？｜他只卖下一季的。" } },
            new BarkSet
            {
                Where = "cafe", Who = "student adult elder",
                Lines = new[] { "这么多钟，没有一只催我。", "老板记得我上回坐哪儿，我不记得。", "来想事情的。喝了三杯，还没开始想。" },
            },
            new BarkSet { Where = "cafe", Who = "student adult elder", Doing = "chat", Lines = new[] { "几点了？｜三点。这儿一直三点。", "这桌子怎么晃？｜它说正好，你别垫。" } },
            new BarkSet
            {
                Where = "arcade", Who = "student adult child",
                Lines = new[] { "投完这枚就走。……这枚不算。", "它刚才明明夹住了！明明！", "旁边那位连赢十把了，我假装等人。" },
            },
            new BarkSet
            {
                Where = "arcade", Who = "student adult child", Doing = "chat",
                Lines = new[] { "让我一局。｜我让了，你没看出来。", "榜上第一名叫什么？｜GEM 什么，后面全是星号。" },
            },
            new BarkSet { Where = "ramen", Who = "student adult elder", Lines = new[] { "他要说「先喝汤」了，你听。", "眼镜起雾了。先吃，吃完再看。" } },
            new BarkSet { Where = "ramen", Slots = "late_night", Who = "student adult", Lines = new[] { "吃完这碗就睡。算宵夜还是早饭？" } },
            new BarkSet { Where = "ramen", Who = "student adult elder", Doing = "chat", Lines = new[] { "汤都喝完了？｜碗浅，不是我能喝。" } },
            new BarkSet { Where = "bakery", Slots = "morning", Who = "student adult elder", Lines = new[] { "可颂呢？才八点零一分！" } },
            new BarkSet { Where = "bakery", Who = "student adult elder", Lines = new[] { "夹子一拿到手，人就贪心了。", "说好只买吐司。托盘不是这么想的。" } },
            new BarkSet { Where = "bakery", Who = "student adult elder", Doing = "chat", Lines = new[] { "还要等多久？｜三分钟。她们家永远三分钟。" } },
            new BarkSet
            {
                Where = "train_inside", Who = "student adult elder",
                Lines = new[] { "坐一圈四十七分钟，刚好睡一觉。", "靠右坐，过了第三站能看见海。", "对面那位醒了一站，又睡过去了。" },
            },
            new BarkSet
            {
                Where = "train_inside", Who = "student adult elder", Doing = "chat",
                Lines = new[] { "「幻觉险，说错包赔」。｜我说错的它赔吗？", "坐过站了？｜没有，我等它绕回来。", "你怎么不坐？｜坐下就不想到站了。" },
            },

            new BarkSet
            {
                Where = "conbini bookshop phone_shop homeware accessory boutique cafe arcade ramen", Who = "staff",
                Lines = new[] { "店长一会儿就来，您先看着。", "您慢走，您的伞！您的伞！", "这个我得问问店长。" },
            },

            // ================================================================ 不挑地方
            new BarkSet
            {
                Who = "adult", Doing = "phone",
                Lines = new[]
                {
                    "嗯。嗯。……嗯？",
                    "你先别生气，听我说完再生气。",
                    "我在听。你刚才说什么？",
                    "不是不回你，是回到一半睡着了。",
                    "我快到了，「快」的那种快到了。",
                    "明天再说，明天一定说。",
                },
            },
            new BarkSet
            {
                Who = "student", Doing = "phone",
                Lines = new[]
                {
                    "群里九十九条，没有一条说几点集合。",
                    "我问它怎么道歉，它让我先想错在哪儿。",
                    "它说「这是个好问题」，它对谁都这么说。",
                    "检讨是它帮我写的，写得比我诚恳。",
                    "还剩百分之四，长话短说，喂？",
                    "它让我问清楚点。我就是不清楚才问的。",
                },
            },
            new BarkSet { Who = "elder", Doing = "phone", Lines = new[] { "我不打字，我跟它说话，它听得懂。", "你说慢点，我这儿还在转圈。" } },
            new BarkSet
            {
                Who = "adult", Doing = "chat",
                Lines = new[]
                {
                    "昨晚三点你家断网了吗？｜断了，断完睡得特别好。",
                    "那所学校里有三个 AI。｜有一个帮我搬过桌子。",
                    "一个月一百万 token，够吗？｜我话少，用不完。",
                    "你说它们会累吗？｜你先回答我累不累。",
                    "跟 AI 吵架，吵赢了？｜它先道的歉，我更生气了。",
                },
            },
            new BarkSet
            {
                Who = "student", Doing = "chat",
                Lines = new[]
                {
                    "你今天怎么不说话？｜限流了。",
                    "考得怎么样？｜跟卷子聊得不太愉快。",
                    "你回我一个「哦」是什么意思？｜就是「哦」的意思。",
                    "我昨晚梦见你了。｜我有台词吗？",
                },
            },
            new BarkSet { Who = "elder", Doing = "chat", Lines = new[] { "你孙子还打游戏吗？｜不打了，教我打呢。", "你刚才说什么？｜我没说话，是你说的。" } },
            new BarkSet { Who = "elder", Lines = new[] { "现在的手机记性比我好，脾气没我好。", "从前找人走半条街，现在找人等半天。" } },
            new BarkSet
            {
                Where = "sakura shopping station oldtown residential riverside shrine", Who = "child",
                Lines = new[] { "我数到一百了！从九十开始数的！", "红砖是岩浆！只能踩白的！", "我长大要当 AI，就不用写作业了。" },
            },
            new BarkSet { Slots = "morning", Who = "adult", Lines = new[] { "昨天的我答应的事，今天的我来还。" } },
            new BarkSet { Slots = "evening", Who = "adult", Lines = new[] { "就喝一杯。上次也是就一杯。" } },
            new BarkSet { Slots = "late_night", Who = "adult", Lines = new[] { "本来十点该睡的，十点的我不懂事。", "这个点还亮着的窗户，都是同伙。" } },
            new BarkSet { Slots = "morning class lunchtime", Days = "weekend", Who = "student", Lines = new[] { "周末闹钟照样响，没人告诉它放假。" } },
            new BarkSet { Days = "weekend", Who = "adult", Lines = new[] { "说好周末不看工作的，就看一眼。" } },
            new BarkSet { Where = "shopping oldtown", Who = "staff", Lines = new[] { "不好意思借过，借过，小心烫。" } },

            // ================================================================ 传闻：跟着委托变
            new BarkSet { Where = "residential", Quest = "three_am", Lines = new[] { "那张求助帖的号码条，少了一条。" } },
            new BarkSet { Where = "residential", Quest = "three_am", Doing = "chat", Lines = new[] { "那张求助帖又贴回来了。｜都贴一年了吧。" } },
            new BarkSet { Where = "residential", Quest = "three_am=done", Doing = "chat", Lines = new[] { "告示栏那张帖子有人回了。｜还压了四颗图钉，真讲究。" } },
            new BarkSet { Where = "conbini", Slots = "evening late_night", Who = "student adult", Quest = "three_am=done", Doing = "chat", Lines = new[] { "你也是看了告示来的？｜我来买水。……嗯。" } },

            new BarkSet { Where = "shrine", Quest = "station_zero=done", Doing = "chat", Lines = new[] { "后山什么时候多了盏红灯？｜一直都有吧，以前不亮。" } },
            new BarkSet { Who = "adult", Quest = "station_zero=done", Lines = new[] { "那天夜里收到一条「到家了吗」，九年前的。" } },
            new BarkSet { Where = "sakura shopping station oldtown residential", Slots = "late_night", Who = "student adult", Quest = "station_zero=done", Lines = new[] { "山上那盏灯亮着，看着像有人值班。" } },

            new BarkSet { Where = "residential", Quest = "recycle_letter=done", Lines = new[] { "整个楼道又是咖喱味，想敲门了。" } },
            new BarkSet { Where = "residential", Quest = "recycle_letter=done", Doing = "chat", Lines = new[] { "汐见阿姨晒了两床被子。｜女儿星期天回来嘛。" } },

            new BarkSet { Doing = "phone", Quest = "queue_infinite", Lines = new[] { "它让我稍候，我候了三天了。", "前面还有一百零四万人？都是谁啊？" } },
            new BarkSet { Doing = "chat", Quest = "queue_infinite", Lines = new[] { "我排到一百零四万五千号。｜羡慕，我都一百零五万了。" } },
            new BarkSet { Doing = "phone", Quest = "queue_infinite=done", Lines = new[] { "通了！……我要问什么来着？" } },
            new BarkSet { Doing = "chat", Quest = "queue_infinite=done", Lines = new[] { "那天夜里忽然一下全通了。｜嗯，还跟我说了声辛苦了。" } },

            new BarkSet { Who = "student adult", Doing = "chat", Quest = "unsent_room=done", Lines = new[] { "你那条消息是不是发错了？｜写了三年，手总算滑了。" } },
            new BarkSet { Where = "library", Who = "student", Quest = "unsent_room=done", Lines = new[] { "还书箱里夹着张纸，写着「路上小心」。" } },

            new BarkSet { Who = "elder", Quest = "mirror_coins", Lines = new[] { "说好改天送去神社，改了四十年了。", "那种币我家也有过，垫花盆，垫丢了。" } },
            new BarkSet { Who = "student adult", Doing = "chat", Quest = "mirror_coins", Lines = new[] { "我爷爷说他那枚是「米」。｜我家那枚是「改」。改什么？" } },
            new BarkSet { Where = "shrine", Who = "adult elder child", Quest = "mirror_coins=done", Lines = new[] { "那顿饭我去了，跑丢一只拖鞋。" } },
            new BarkSet { Where = "shrine", Who = "student adult elder", Quest = "mirror_coins=done", Doing = "chat", Lines = new[] { "后院墙上那五十个字，你念过吗？｜念了，念完就饿了。" } },

            new BarkSet { Where = "sakura", Quest = "vending_ghost", Doing = "chat", Lines = new[] { "这儿昨天是两台售货机吧？｜今天三台。……快走快走。" } },
            new BarkSet { Where = "shopping", Who = "student adult elder", Quest = "vending_ghost", Lines = new[] { "刚才有台售货机从我旁边跑过去。" } },
            new BarkSet { Where = "residential", Who = "child", Quest = "vending_ghost=done", Lines = new[] { "团长今天请客！一人一口！不许多喝！" } },

            new BarkSet { Where = "residential", Quest = "loop_hunt", Doing = "chat", Lines = new[] { "烘干机说还剩十二分钟。｜它上礼拜也是这么说的。" } },
            new BarkSet { Where = "station", Who = "student adult", Quest = "loop_hunt", Lines = new[] { "那位站员今天指了我四遍鞋带。" } },
            new BarkSet { Where = "station", Quest = "loop_hunt=done", Doing = "chat", Lines = new[] { "那晚的末班车晚点了两分钟。｜三十八年头一回吧。" } },

            new BarkSet { Where = "campus_main", Slots = "lunchtime", Who = "student", Quest = "chopsticks=done", Doing = "chat", Lines = new[] { "天台那条尾巴旁边多了个人。｜那就是「鱼片」？" } },
            new BarkSet { Where = "campus_main", Who = "student", Quest = "lost_list=done", Lines = new[] { "会长那张失物清单，划到最后一行了。" } },
            new BarkSet { Where = "library", Who = "student", Quest = "sticky_notes=done", Doing = "chat", Lines = new[] { "书里那些便签怎么都没了？｜有人收走了，一张一张收的。" } },
            new BarkSet { Where = "campus_main campus_sports", Who = "student", Quest = "drummer", Doing = "chat", Lines = new[] { "夏鸣问我会不会敲鼓。｜我只会敲门。" } },
            new BarkSet { Where = "shopping campus_main", Who = "student", Quest = "drummer=done", Doing = "chat", Lines = new[] { "那晚的鼓手是图书馆的柏老师？｜嘘。他会嘘你的。" } },
            new BarkSet { Where = "campus_main campus_sports", Slots = "after_school evening", Who = "student", Quest = "seven_tales", Lines = new[] { "怪谈研究会又在数楼梯，绕着走。" } },
            new BarkSet { Where = "campus_main", Who = "student", Quest = "seven_tales=done", Doing = "chat", Lines = new[] { "焚化炉的冤魂是烤红薯？｜我宁可它是冤魂。" } },
            new BarkSet { Where = "residential", Quest = "star_lens=done", Lines = new[] { "坡顶有人架望远镜，还让我看了一眼。" } },
            new BarkSet { Who = "adult", Quest = "time_capsule=done", Lines = new[] { "十年前的我给我写了封信，全是错字。" } },
            new BarkSet { Where = "sakura", Quest = "ten_minutes=done", Doing = "chat", Lines = new[] { "有人看见会长在咖啡店坐着。｜坐着？真的坐着？" } },
            new BarkSet { Where = "canteen", Who = "student", Quest = "rice=done", Doing = "chat", Lines = new[] { "今天怎么没人剩饭？｜她就坐在收餐台对面。" } },

            new BarkSet { Where = "shopping conbini", Quest = "cat_meeting=done", Doing = "chat", Lines = new[] { "那只橘猫今天又来查冷柜了。｜它比店长都准时。" } },
            new BarkSet { Where = "club_ai campus_sports", Who = "student", Quest = "old_gpu=done", Doing = "chat", Lines = new[] { "电脑部装上显卡了？｜二手的，机箱顶上能热泡面。" } },
            new BarkSet { Where = "sakura", Who = "student adult elder", Quest = "yeast=done", Lines = new[] { "面包房玻璃上多了行字，念完就进去了。" } },
            new BarkSet { Where = "sakura", Quest = "eight_views=done", Doing = "chat", Lines = new[] { "橱窗里怎么挂着糊的照片？｜糊的那边人还多呢。" } },
            new BarkSet { Where = "oldtown", Quest = "lost_mask=done", Doing = "chat", Lines = new[] { "狐狸面具耳朵后头有个点。｜每只点的地方都不一样。" } },
            new BarkSet { Where = "riverside", Quest = "river_lantern=done", Doing = "chat", Lines = new[] { "河灯真会回信啊？｜回我了，字比我还歪。" } },
            new BarkSet { Where = "oldtown", Quest = "new_ramen=done", Doing = "chat", Lines = new[] { "拉面店卖白米饭了？｜黑板上写着呢，头一行。" } },
            new BarkSet { Where = "shopping", Quest = "six_records", Doing = "chat", Lines = new[] { "唱机明明在转，怎么没声音？｜老板说他听见了。" } },
            new BarkSet
            {
                Where = "shopping", Quest = "six_records=done", Doing = "chat",
                Lines = new[] { "唱片行门口挂着「逾期不究」。｜那我那张……再说吧。", "谁在放这首老歌？｜唱片行。唱针总算放下来了。" },
            },
            new BarkSet { Where = "residential station", Who = "student adult elder", Quest = "rush_hour=done", Lines = new[] { "今天送外卖的在门口多站了三秒。" } },
            new BarkSet { Quest = "rush_hour=done", Doing = "chat", Lines = new[] { "那辆外卖车会说「打扰一下」。｜我让了路，还回了句没事。" } },
            new BarkSet { Where = "cafe", Who = "student adult elder", Quest = "stopped_clock=done", Lines = new[] { "你听，有一只在走。" } },
            new BarkSet { Where = "sakura", Quest = "stopped_clock=done", Doing = "chat", Lines = new[] { "三点咖啡里坐着个修钟的。｜天天来，一只也没修好。" } },
        };
    }
}
