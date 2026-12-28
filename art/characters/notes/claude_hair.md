# claude_hair：Claude 的橙红长卷发和麻花辫

`kit/cut_claude.py`，厘米坐标和 `hair.py` 相同。头顶、刘海、八字、后脑勺用 `hair.solid`；三股辫、长束、呆毛和细丝是自己的实心发带（`ribbon` + 圈卷 `coil`）。

- `build(b=None, st=None)` 返回 `claude_hair_cap`、`claude_hair`、`claude_hair_braid`、`claude_hair_long`、`claude_hair_wisp`；`mats(texdir, st=None)` 返回一个材质 `claude_hair`（一张 2048，kind=hair）。
- `Style`：颜色 `main dark root tip gloss line warm shade ink`，`ink_w` 墨线，`ring` 天使环（高度、齿长），`curl` 圈卷大小，`swing` 打圈前往外甩几厘米（剪影花边有多凸），`braid_pitch` 辫子一转多长，`has_ahoge`，`seed`，`size`。换颜色只改颜色；整体外形改文件头的 `HULL`，每一束从哪里垂到哪里、圈朝哪边改 `SIDE`、`OVER` 两张表（A 外层、B 中层、C 里层、O 搭在最外面、F 剪影细束），每层离外壳多远改 `LAYER`。
- 组装：`closet.outfit(cut_claude={}, …)`，代替 `hair={}`；`Look(shape=stage.CLAUDE)`。不需要 `tuck`、`ride`。长发自己绕开 `skirt` 默认裙长和垂手的袖子（`KEEP` 表，按设定图那样站着量的）；裙子更蓬或袖子更宽时把 `KEEP` 往后调。
- 三角面 39696：底帽 1000、头顶 6872、辫子 4068、长发 27264、呆毛细丝 492。
- 飘动链 13 条：`hair_s0/s1/s2_l/r` 两侧、`hair_c_l/r` 背后两挂、`hair_g_l/r` 垫底到膝上的（各 7 节），`side_l/r` 胸前（5 节），`ahoge`（5 节）。父骨都是 Head，用现成手感。圈卷跟最后一节整个走。
- 花和丝带：左耳上方头发表面大约在 (x 9.5, d -1, z 15.5)，辫子从这里开始往后走，花直接压在辫子头上。耳朵两侧都露着。
- `lint` 全清。和 `knit` 的 Claude 背心、宽袖衬衫、`charms_claude` 一起穿过：站着时背后的长发离背心、衬衫 3.8 厘米以上，胸前两缕离背心 1.6 厘米；待机低头时胸前那缕离背心只剩 3 毫米，靠飘动链推开；花和丝带落得住；只有耳后几个点离耳朵 1.5 厘米左右，头发本来就别在耳后。
- 动作图里没有飘动模拟，长发按「第一节保持竖直、跑步往后拖」摆的；整头跟着头骨硬转时，跑步前倾会让长发压进背，靠飘动链和身体碰撞解决，进引擎后要看一眼。坐着时发尾会低过座面，坐具有实心靠背的话会穿。
- 设定图背面画的是腿挡住最底下的圈卷，立体里圈卷在腿后面，所以背面看会挡住一点袜口。
