# hair_elders：成年女性二、老人、小孩的发型

模块 `kit/cuts_elder.py`，代替 `hair` 用：`closet.outfit(cuts_elder=dict(st=cuts_elder.WEAR["baker"]), ear={}, ...)`。部件 `hair_cap`、`hair`、`hair_wisp`、`hair_prop`（没有的不出），材质键 `hair`、`hair_prop`，都跟头。

- 十个人都在 `WEAR`；`crowd_granny`、`crowd_kid_f` 各三种发色在 `COLORS`。
- `Style.cut` 七种剪法：`perm` 短烫、`updo` 发髻、`tucked` 收进帽子、`braids` 麻花辫、`slant` 一长一短、`buns` 丸子、`bowl` 齐刘海短发。其余参数：八个颜色、`puff`（各高度往前侧后蓬多少）、`raise_`（头顶抬高）、`hairline`、短烫的 `curl turn low fringe ear spill seed`、发髻的 `buns messy`、`prop`（`brush` 毛笔、`stick` 木簪、`tie` 发圈）、`drop`（`buns`、`bowl` 的发尾长短）。
- 短烫：一卷一片，从下往上几圈互相搭着，弯处内侧收回圆心以内（`unfold`），撒完再打一遍光把漏底的地方补上（`patch`）；`ear=1` 把左耳让出来夹铅笔。
- 戴帽子的（baker、arcade_staff、canteen_aunt、crowd_kid_f）头顶已经压平，发片最高离头皮 2.3–3.5 厘米，`crown(st, z)` 可以量；组装时先 `headwear.build`，再 `headwear.wear(帽子, 头发部件, WEAR[id])` 压一次。mask_seller 的面具也要过 `wear`，才贴着发面。
- 不用 `tuck`、`ride`。麻花辫静止时离 `blouse` 的泡泡袖上衣至少 0.7 厘米；围裙背带没有量过。毛笔、木簪由这里做，`gear` 不用再做；耳环、铅笔、老花镜不在这里。
- 飘动链：短烫三条（自带偏硬的手感，整团微晃）；baker 两条辫子加两鬓；短发三条加两鬓；发髻和收进帽子的只有两鬓。

三角面：homeware_boss 13.8k，landlord 14.0k，lost_child 12.6k，arcade_staff 11.5k，crowd_granny 11.4k，mask_seller 10.5k，baker 9.9k，crowd_kid_f 9.1k，cat_granny 6.9k，canteen_aunt 3.4k。贴图一张 1024，有小件的再加一张 256。`lint` 全部清零。

预览：-1、-2 总表（左四列模型，右三列设定图，路人没有设定图），-3 特写，-4 不戴帽子的样子、路人换色、动作。总表里的脸、衣服、帽子来自各自的模块，只作参照。

还差：短烫的下沿不如设定图翘得碎；发髻是绕着轴一圈圈盘的，比设定图里随手挽的整齐；帽子以下的发量由 `headwear.wear` 压过，换帽子要重看；飘动只看了静态动作，没有模拟。
