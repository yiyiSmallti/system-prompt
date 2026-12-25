# 精修任务单

每个会话一节（`sed -n '/^## 你的key$/,/^## /p' art/characters/REFINE.md`）。先读 `GUIDE.md` 的「开工」「坐标和接口」「面数和贴图」和整份 `LIKENESS.md`，再看 `preview/claude-1.jpg`、`-3.jpg`：做到这个程度算合格。

所有任务共同的几条：

- 先跑一遍 `compare.py full <look> … 0,90,180,270` 和 `port … bust`，自己列出差在哪，再动手。次序是身材站姿 → 脸 → 头发 → 发饰、角、尾巴 → 衣服；头发和脸最决定像不像，时间一半花在这里。
- 只改自己那一节点名的文件，加上 `kit/stage.py`、`kit/portraits.py` 里自己那一段、那一行。别的公共文件有毛病就在自己文件里绕开，写进说明。旧的实心发带发型整个换掉，不留两套。
- 看图省着点：先用 `width`、`fit`、`color` 的数字调，数字对了再看图；一张图宽 1600 以内；全程看图 60 张左右。不开子代理。两到三小时交付。
- 每做完一大步（身材和脸、头发、衣服）推一次，推到自己的分支；带图的推送不超过四次；最后跑 `lint.report(L.parts)`、`person.assemble`（报剔除后的面数，不超过 10 万）和 `person.sheet` 走跑坐举手各一格，穿帮的修掉。
- 分层原画（`kit/art/<look>/`，每张有什么毛病写在 `LAYERS.md`）里，`head_l head_r head_b` 是带全部头发的正侧背，`swept_*` 只是藏在下面的底层：短发和半扎发的外形照 `head_*` 做，别拿 `swept_*` 当最外面一层，不然就是一顶贴头皮的帽子。`swept_*` 前缘的圆弧不是发际线，藏到刘海和鬓发底下。
- 头发、毛线以后由主会话在引擎里换成一根根的高斯细丝，走向和颜色从你的贴图里读。所以发片贴图要留住清楚的发丝线条，别糊；同一块贴图别让两处叠着用；头发的部件名里带 `hair`。你自己不用做细丝。
- 人物是高中生：胸口和母版一样平，不做内衣和裸露的身体，裙子底下有安全裤，走跑坐下摆不翻起来。

## chatgpt

文件：`looks/chatgpt.py`、`kit/{who,cut,charms,art,wear}_chatgpt.py`、`kit/dragon.py`、`kit/blouse.py`、`kit/art/chatgpt/`。

现在的毛病：头发又平又碎，是一根根白带子，里侧太紫；图里是白里透淡紫、一大蓬连着的大波浪，正面从手臂两侧露出圆润的外轮廓，背面中间一大片垂到臀部，两侧更长更蓬，到小腿，外沿一圈圈往外翘的卷。影子是淡紫，不是灰。身材偏壮：肩、腰、腿都要收，腰线更高，裙子下摆更宽，是 A 字。衬衫一片白，要有从领结、腰头放射出来的折影，袖子在小臂蓬起来、收进宽袖口。袖章照 `mid_l`，黑底，上下白边带细蓝线，中间是画里那个小图案。尾巴现在直直垂着，图里从裙子后面往后荡出去，到地面往后翘起尖。角、尖耳、绳结花和珠链、小翼的线条和颜色从 `horns horn_side ears rose wings tail_*` 上取。左右两绺垂到胸前的细长发别漏（`fore`）。白头发用 `project.keyed` 抠绿底，边上不许带绿。

## deepseek

文件：`looks/deepseek.py`、`kit/{who,cut,charms,art,wear}_deepseek.py`、`kit/whale.py`、`kit/art/deepseek/`。

现在的毛病：背后的长发像一把粗面条，图里是一层层往外散的细密卷发，根部深靛蓝、到梢亮青蓝；正面两股搭在连帽衫前面的卷发没有做出来。眼睛要更大、更亮，虹膜上深下亮，带一点困。连帽衫太窄太平：图里落肩，袖子从肩到手腕一路宽，堆在罗纹袖口上两三道，锁骨前面一圈帽领堆着，衣身有软的折影和缝线，前襟白拉链。帽子的弧线、眼睛、小鳍的位置照 `hood_*` 对。鳍耳再大一点、往斜下伸。腿偏粗。鲸尾侧面看从裙子后面下来、到脚踝平着往后伸出尾叶。帽子里要装得下头发，头一转不许从帽子里戳出来。

头发从 `bangs sides long_b long_l long_r long_in` 直接贴画。脸写在 `who_deepseek.FACE`，战斗服那边也用它，名字别改；脸做好就先推一次。

## deepseek_battle

文件：`looks/deepseek_battle.py`、`kit/battle_deepseek*.py`、`kit/{cut,art,wear}_deepseek_battle.py`（新建）、`kit/art/deepseek_battle/`。脸用 `who_deepseek.FACE`，那个文件是另一个会话在改，要调就在 `looks` 里 `replace`；鳍耳用 `charms_deepseek` 现成的，尾巴用 `whale.BATTLE_TAIL`，要改形状就在自己文件里另做，不动 `whale.py`。

除了分层原画，`assets/characters/tpose/deepseek-4-battle-4k{,-left,-back}.jpg` 是这一身的 4K 三视图，衣服的花纹、扣子、金边看这几张。现在的毛病：头发同 deepseek 一节，图里是更亮的蓝，梢子发青；外裙和衬裙太直太平，图里三层都蓬起来，侧面看是一把撑开的伞：藏青外裙、蓝格内裙、白色荷叶边，边沿有起伏；围裙荷叶边要鼓；斗篷从肩膀张开，金边花纹清楚；靴子太粗，图里小腿收得瘦，扣带、方跟、鞋底亮蓝边；尾巴侧面看尾叶是平的一片，不是竖着的。

## player_female

文件：`looks/player_female.py`、`looks/player_female_battle.py`、`kit/who_player_female.py`（新建，放 `FACE`）、`kit/{cut,art,wear}_player_female.py`（新建）、`kit/cardigan.py`、`kit/battle_player_coat.py`、`kit/battle_player_inner.py`、`kit/art/player_female/`。`hair.py`、`ear.py`、`face.py` 是公用的，不改。

现在的毛病：头发像一顶平的头盔，图里是蓬松、凌乱的黑短发，刘海在两眼中间交叉，两鬓贴着脸到下巴以下，后面一层层往外翘的尖梢，黑里带一点紫灰的亮部，不是纯黑。脸没精神：睫毛、虹膜太淡，眼睛要更窄、更深、更有神（立绘 `player_female`，灰褐色虹膜）。开衫：图里从落肩到手腕一路宽，布堆在手腕上面两三道，现在小臂中间突然鼓一圈；衣身没有垂坠的折影。腿偏粗。绿色发夹、胸前徽章照图。头发最外层照 `head_* bangs sides tips_*` 贴，做出离开头皮的厚度。`cardigan.py` 男主角也用，`Style` 的字段只加不改名，默认值有变化写进说明。校服做完，把新头发和脸换进 `player_female_battle`，两身都要对照各自的设定图检查。衬衫 `shirt.py`、裙子 `skirt.py` 只用参数。

## player_male

文件：`looks/player_male.py`、`looks/player_male_battle.py`、`kit/who_player_male.py`、`kit/cut_boy.py`、`kit/{art,wear}_player_male.py`（新建）、`kit/trousers.py`、`kit/tie.py`、`kit/battle_player_legs.py`、`kit/battle_player_tools.py`、`kit/art/player_male/`。

现在的毛病：头发同样像头盔，图里是蓬乱的黑短发，刘海垂到眼皮、中间交叉，头顶和两侧、后脑勺都有往外翘的尖梢，耳朵露出来，后颈是短短的碎发尖。眼睛更窄更平，眉毛离眼睛近。裤子颜色偏紫偏亮（图里 `#34394C` 一带），胯太宽、膝盖后面两道横纹奇怪，要直、修长，前后一条中缝线，裤脚堆一两道盖住鞋口。两脚分开站（`stage.py` 那段第四个数）。鞋偏大。开衫 `cardigan.py` 由 player_female 那边改，这里只调参数（男款更长、肩更宽），改不动的写进说明。头发最外层照 `head_* bangs` 贴，`swept_l swept_r` 又平又贴，只当底层。校服做完，把新头发和脸换进 `player_male_battle` 检查。

## students

校园里的学生，做成一整个一整个的人：先 `crowd_girl_a crowd_girl_b crowd_girl_c crowd_boy_a crowd_boy_b`，再 `band_vocal band_bass band_guitar astro occult_head reporter club_ai_head`。设计在 `CAST.md`，三视图 `assets/characters/cast/<id>.jpg`，身材 `cast.SHAPE[id]`，脸 `faces.py`，各部件的 `WEAR[id]` 和装法在 `notes/*.md`。

文件：`kit/cuts_girl.py`、`kit/cuts_boys.py`、`kit/dress.py`（新建）、`looks/<id>.py`，以及 `tops jackets skirts capes gear headwear footwear jewels` 这几个模块里和这十二个人有关的毛病（这几个只有你在改；它们上次停在半路，先 `lint.report` 再用）。

- 头发重做：旧的是实心发带，用户否掉了。改用手绘发片：`locks.py` 的 `sheet`、`card` 把 `kit/sheets/*.png` 里画好的刘海、鬓发、后发贴在 `hair.Shell` 上，`dye` 换发色，`bury` 压出深浅。一个人 10–25 片，后脑勺先铺一整张再压发尾。每个人的剪影要不同，刘海、长短、扎法照三视图。
- `dress.person(id, "模块 模块 …", tuck=…, arms=…, tags=…, variants=…)`：按 id 取各模块的 `WEAR`、`faces.bearded(id)`、`cast.SHAPE[id]`，帽子发夹走 `headwear.wear`，返回 `person.Look`；`looks/<id>.py` 就几行。路人的 `tags` 带 `crowd student`，各给两三种换色 `variants`。
- 每人剔除后 3.5 万面以内，贴图 1024，导出后 5 MB 以内。`compare.py full <id> … ref=0` 看效果，再和三视图拼在一起比。
- 已知毛病：`skirts.py` 末尾的 `joints(st, t)` 和 `closet` 约定的 `joints()` 重名，改掉。
- 交付图一人一格：`preview/students-1..4.jpg`。
- 先把 `crowd_girl_a` 一个人从头到脚做完、对过三视图、推上去，再铺到其他人；时间不够就按上面的次序做几个交几个。
