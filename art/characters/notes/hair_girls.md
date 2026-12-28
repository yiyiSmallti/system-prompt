# hair_girls：女学生的发型

`kit/cuts_girl.py`。`build(b=None, st=Style())` 给 `hair_cap hair hair_tail hair_ahoge hair_wisp hair_tie`（没有的不在列表里），`mats(texdir, st)` 给 `cuts_girl`（一张 1024 发束图集）和 `cuts_girl_tie`（发圈，扎起来的才有）。
`WEAR`：band_vocal astro occult_head reporter crowd_girl_a crowd_girl_b crowd_girl_c。`COLORS`：三个路人各三种发色，第一个就是 `WEAR` 里的那身，换色只换 `cuts_girl` 这张贴图，网格不变。

组装：`closet.outfit(cuts_girl=dict(st=cuts_girl.WEAR["astro"]), ear={}, ...)`，不要再放 `hair`。不需要 `tuck`、`ride`；发饰用 `headwear.wear(parts, 头发部件, 样式)` 贴到发面上，头发里不带发夹、符纸。

三个基础款靠 `Style.cut` 选，其余都是参数（`Style` 继承 `hair.Style`，颜色、`volume`、`hairline`、`ink_w` 照旧）：
- `bob` 短发：`flip` 上层和中层的（起翘高度、发尾长、度数），`snap` 翘得多急，`over` 搭在外面的短束，`cowlick` loop 头顶弯一根 / tuft 后脑勺睡翘一撮。
- `long` 长直发：`low` 发尾高度，`blunt` 齐尾加公主切，`drape` 垂下来的面离背多远（`_BACK` 配校服加开衫，`_CAPE` 配披到手肘的斗篷），`front` 耳前垂下来的一束，`bins`、`joints` 链的条数和节数。
- `tied` 扎起来：`tight=True`，`tie` 扎在哪，`axis`、`girth` 马尾或辫子的中线和粗细，`tail` 每束，`wave` 波浪，`braid=True` 变两条低辫，`tie_r`、`tie_color` 发圈。
- `fringe` 刘海：messy droop sharp blunt swept airy round。

| | 三角面 | 飘动链 |
| --- | --- | --- |
| band_vocal / astro | 12.4k / 12.6k | 9 条 / 11 条，各 3 节 |
| occult_head | 11.1k | 后面 5 条 7 节，两鬓 2 条 3 节 |
| reporter / crowd_girl_b | 10.9k / 9.9k | 马尾 1 条 6 / 5 节，两鬓 2 条 3 节 |
| crowd_girl_a | 10.3k | 后面 5 条 4 节，两鬓 2 条 3 节 |
| crowd_girl_c | 12.6k | 辫子 2 条 6 节，两鬓 2 条 3 节 |

体检全部清零；站姿下头发不碰衣服，辫子离衬衫肩头最近 6 毫米。预览里的脸、外套、斗篷、背心、发饰来自别的模块，只用来试穿。

还差：
- 闻风正面看比设定图窄一点，马尾只偏向她左边三厘米半（设定图正面偏得更多，和它自己的背面图对不上，取了中间）。
- 殷半夏的头发按斗篷的厚度往外推过，不穿斗篷时会离背四五厘米；只穿校服请把 `drape` 换成 `_BACK`。
- 刘海的尖落在上眼皮附近，眼睛画得高的脸会被遮住一点睫毛。
- 垂到背后的长发静止时跟着头：身体前倾、头抬着跑的时候（crowd_girl_a 的 run1）发片会陷进背里，要靠游戏里飘动链避让身体；预览图不模拟，看得到这个穿插。
